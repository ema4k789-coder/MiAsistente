import os
import sys
import json
import math
import re
import hashlib
import struct
import sqlite3
import threading
import unicodedata

import requests

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
DB_ACTUAL = os.path.join(BASE_DIR, "conocimiento.db")
URL_EMBED = "http://localhost:11434/api/embed"
URL_EMBED_UNO = "http://localhost:11434/api/embeddings"
MODELO_EMBED = "bge-m3"
LIMITE_GB_POR_DEFECTO = 10
_CACHE_VECTORES = {}
_CACHE_CANDADO = threading.Lock()
_CACHE_MAX = 1024


def cambiar_base(nueva_ruta):
    global DB_ACTUAL
    if nueva_ruta and not os.path.isabs(nueva_ruta):
        nueva_ruta = os.path.join(BASE_DIR, nueva_ruta)
    DB_ACTUAL = nueva_ruta
    iniciar_memoria()


def obtener_nombre_base():
    return DB_ACTUAL


def _con(ruta=None):
    conn = sqlite3.connect(ruta or DB_ACTUAL, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def conectar(ruta=None):
    return _con(ruta)


def iniciar_memoria(ruta=None):
    conn = _con(ruta)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS aprendizajes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            especialista TEXT,
            tema TEXT,
            resumen TEXT,
            imagen TEXT DEFAULT '',
            fuente TEXT DEFAULT '',
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    columnas = [fila[1] for fila in cur.execute("PRAGMA table_info(aprendizajes)")]
    faltantes = [
        ("especialista", "TEXT"),
        ("imagen", "TEXT DEFAULT ''"),
        ("fuente", "TEXT DEFAULT ''"),
    ]
    for nombre, tipo in faltantes:
        if nombre not in columnas:
            try:
                cur.execute("ALTER TABLE aprendizajes ADD COLUMN %s %s" % (nombre, tipo))
            except sqlite3.OperationalError:
                pass

    cur.execute('''
        CREATE TABLE IF NOT EXISTS aprendizaje_vectores (
            aprendizaje_id INTEGER PRIMARY KEY,
            vector BLOB NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS documentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hash TEXT UNIQUE,
            titulo TEXT,
            origen TEXT,
            tipo TEXT,
            caracteres INTEGER DEFAULT 0,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS fragmentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER NOT NULL REFERENCES documentos(id) ON DELETE CASCADE,
            orden INTEGER,
            texto TEXT NOT NULL,
            vector BLOB
        )
    ''')
    cur.execute("CREATE INDEX IF NOT EXISTS idx_frag_doc ON fragmentos(doc_id)")
    cur.execute('''
        CREATE VIRTUAL TABLE IF NOT EXISTS fragmentos_fts USING fts5(
            texto,
            content='fragmentos',
            content_rowid='id',
            tokenize="unicode61 remove_diacritics 2"
        )
    ''')
    cur.execute('''
        CREATE TRIGGER IF NOT EXISTS frag_ai AFTER INSERT ON fragmentos BEGIN
            INSERT INTO fragmentos_fts(rowid, texto) VALUES (new.id, new.texto);
        END
    ''')
    cur.execute('''
        CREATE TRIGGER IF NOT EXISTS frag_ad AFTER DELETE ON fragmentos BEGIN
            INSERT INTO fragmentos_fts(fragmentos_fts, rowid, texto) VALUES ('delete', old.id, old.texto);
        END
    ''')
    cur.execute('''
        CREATE TRIGGER IF NOT EXISTS frag_au AFTER UPDATE ON fragmentos BEGIN
            INSERT INTO fragmentos_fts(fragmentos_fts, rowid, texto) VALUES ('delete', old.id, old.texto);
            INSERT INTO fragmentos_fts(rowid, texto) VALUES (new.id, new.texto);
        END
    ''')
    cur.execute("CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT)")
    cur.execute("INSERT OR IGNORE INTO config(clave, valor) VALUES ('limite_gb', ?)", (str(LIMITE_GB_POR_DEFECTO),))
    cur.execute('''
        CREATE TABLE IF NOT EXISTS consultas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT,
            pregunta TEXT,
            fuentes INTEGER DEFAULT 0,
            puntaje REAL DEFAULT 0,
            util INTEGER,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS cola_estudio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pregunta TEXT UNIQUE,
            motivo TEXT,
            estado TEXT DEFAULT 'pendiente',
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            hecho TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS tareas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT,
            detalle TEXT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS mensajes_chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT,
            remitente TEXT,
            texto TEXT,
            imagen TEXT DEFAULT '',
            consulta_id INTEGER,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS conceptos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT,
            nombre TEXT UNIQUE,
            definicion TEXT,
            principios TEXT DEFAULT '',
            analogias TEXT DEFAULT '',
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cur.execute("CREATE INDEX IF NOT EXISTS idx_concepto_nombre ON conceptos(nombre)")
    cur.execute('''
        CREATE TABLE IF NOT EXISTS relaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origen TEXT NOT NULL,
            tipo TEXT NOT NULL,
            destino TEXT NOT NULL,
            explicacion TEXT DEFAULT '',
            area_origen TEXT DEFAULT '',
            area_destino TEXT DEFAULT '',
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(origen, tipo, destino)
        )
    ''')
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rel_origen ON relaciones(origen)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_rel_destino ON relaciones(destino)")
    conn.commit()
    _migrar_vectores(cur, columnas)
    conn.commit()
    conn.close()


def _migrar_vectores(cur, columnas):
    if "vector" not in columnas:
        return
    try:
        filas = cur.execute('''
            SELECT a.id, a.vector FROM aprendizajes a
            LEFT JOIN aprendizaje_vectores v ON v.aprendizaje_id = a.id
            WHERE v.aprendizaje_id IS NULL AND a.vector IS NOT NULL AND a.vector != ''
            LIMIT 500
        ''').fetchall()
    except sqlite3.OperationalError:
        return
    for fila in filas:
        try:
            vector = json.loads(fila["vector"])
        except Exception:
            continue
        if vector:
            cur.execute(
                "INSERT OR REPLACE INTO aprendizaje_vectores(aprendizaje_id, vector) VALUES (?, ?)",
                (fila["id"], _a_blob(vector)),
            )


def _a_blob(vector):
    return struct.pack("%df" % len(vector), *[float(x) for x in vector])


def _de_blob(blob):
    if not blob:
        return []
    return list(struct.unpack("%df" % (len(blob) // 4), blob))


def _config_embed():
    ruta = os.path.join(BASE_DIR, "ajustes.json")
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"proveedor": "ollama", "base_url": "http://localhost:11434"}


def _clave_vector(texto):
    return hashlib.sha256((MODELO_EMBED + "|" + texto).encode("utf-8", "ignore")).hexdigest()


def obtener_vectores(textos, timeout=30):
    textos = [t for t in textos if t and t.strip()]
    if not textos:
        return []
    claves = [_clave_vector(t) for t in textos]
    with _CACHE_CANDADO:
        en_cache = [_CACHE_VECTORES.get(c) for c in claves]
    if all(en_cache):
        return [list(v) for v in en_cache]
    faltantes = [i for i, v in enumerate(en_cache) if v is None]
    nuevos = _embeber_textos([textos[i] for i in faltantes], timeout)
    if len(nuevos) != len(faltantes):
        return []
    with _CACHE_CANDADO:
        for i, vector in zip(faltantes, nuevos):
            if len(_CACHE_VECTORES) >= _CACHE_MAX:
                _CACHE_VECTORES.pop(next(iter(_CACHE_VECTORES)))
            _CACHE_VECTORES[claves[i]] = vector
    salida = list(en_cache)
    for i, vector in zip(faltantes, nuevos):
        salida[i] = vector
    return salida


def _embeber_textos(textos, timeout=30):
    if not textos:
        return []
    cfg = _config_embed()
    base_url = (cfg.get("base_url") or "http://localhost:11434").rstrip("/")
    proveedor = cfg.get("proveedor", "ollama")

    if proveedor == "ollama":
        url_embed = base_url + "/api/embed"
        url_uno = base_url + "/api/embeddings"
        try:
            salida = []
            for i in range(0, len(textos), 16):
                lote = textos[i:i + 16]
                resp = requests.post(
                    url_embed,
                    json={"model": MODELO_EMBED, "input": lote, "keep_alive": "2m"},
                    timeout=timeout,
                )
                datos = resp.json().get("embeddings")
                if not datos or len(datos) != len(lote):
                    salida = []
                    break
                salida.extend(datos)
            if salida:
                return salida
        except Exception:
            pass
        if len(textos) <= 8:
            salida = []
            for texto in textos:
                try:
                    resp = requests.post(
                        url_uno,
                        json={"model": MODELO_EMBED, "prompt": texto, "keep_alive": "2m"},
                        timeout=min(timeout, 8),
                    )
                    vector = resp.json().get("embedding")
                    if vector:
                        salida.append(vector)
                    else:
                        return []
                except Exception:
                    return []
            return salida
        return []

    if proveedor == "openai":
        url_embed = base_url + "/v1/embeddings" if not base_url.endswith("/v1") else base_url + "/embeddings"
        headers = {"Content-Type": "application/json"}
        if cfg.get("api_key"):
            headers["Authorization"] = "Bearer " + cfg["api_key"]
        modelo = "text-embedding-3-small"
        try:
            salida = []
            for i in range(0, len(textos), 16):
                lote = textos[i:i + 16]
                resp = requests.post(url_embed, json={"model": modelo, "input": lote}, headers=headers, timeout=timeout)
                datos = resp.json().get("data", [])
                if not datos:
                    return []
                salida.extend([item["embedding"] for item in datos])
            return salida
        except Exception:
            return []

    return []


def guardar_mensaje_chat(area, remitente, texto, imagen="", consulta_id=None, ruta=None):
    conn = _con(ruta)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO mensajes_chat (area, remitente, texto, imagen, consulta_id) VALUES (?, ?, ?, ?, ?)",
        (area or "general", remitente, texto, imagen or "", int(consulta_id) if consulta_id else None),
    )
    nuevo_id = cur.lastrowid
    conn.commit()
    conn.close()
    return nuevo_id


def obtener_mensajes_chat(area=None, limite=60, ruta=None):
    conn = _con(ruta)
    try:
        if area:
            filas = conn.execute(
                "SELECT id, area, remitente, texto, imagen, consulta_id, fecha FROM mensajes_chat WHERE area = ? ORDER BY id DESC LIMIT ?",
                (area, limite),
            ).fetchall()
        else:
            filas = conn.execute(
                "SELECT id, area, remitente, texto, imagen, consulta_id, fecha FROM mensajes_chat ORDER BY id DESC LIMIT ?",
                (limite,),
            ).fetchall()
    except sqlite3.OperationalError:
        filas = []
    conn.close()
    return [dict(f) for f in reversed(filas)]


def limpiar_mensajes_chat(area=None, ruta=None):
    conn = _con(ruta)
    try:
        if area:
            conn.execute("DELETE FROM mensajes_chat WHERE area = ?", (area,))
        else:
            conn.execute("DELETE FROM mensajes_chat")
        conn.commit()
    except Exception:
        pass
    conn.close()
    return True


def obtener_vector(texto):
    vectores = obtener_vectores([texto], timeout=15)
    return vectores[0] if vectores else []


def similitud_coseno(v1, v2):
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    punto = sum(a * b for a, b in zip(v1, v2))
    mag1 = math.sqrt(sum(a * a for a in v1))
    mag2 = math.sqrt(sum(b * b for b in v2))
    return punto / (mag1 * mag2) if mag1 and mag2 else 0.0


def guardar_aprendizaje(tema, resumen, especialista="General", imagen="", fuente="", ruta=None):
    vectores = obtener_vectores(["%s: %s" % (tema, resumen)], timeout=30)
    conn = _con(ruta)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO aprendizajes (especialista, tema, resumen, imagen, fuente) VALUES (?, ?, ?, ?, ?)",
        (especialista, tema, resumen, imagen or "", fuente or ""),
    )
    nuevo_id = cur.lastrowid
    if vectores:
        cur.execute(
            "INSERT OR REPLACE INTO aprendizaje_vectores(aprendizaje_id, vector) VALUES (?, ?)",
            (nuevo_id, _a_blob(vectores[0])),
        )
    conn.commit()
    conn.close()
    return nuevo_id


def buscar_en_memoria(pregunta, umbral=0.68, ruta=None, vector_pregunta=None):
    if vector_pregunta is None:
        consulta = obtener_vectores([pregunta], timeout=5)
        vector_pregunta = consulta[0] if consulta else []
    terminos = [p for p in re.findall(r"\w{4,}", pregunta.lower())]
    conn = _con(ruta)
    try:
        filas = conn.execute('''
            SELECT a.id, a.tema, a.resumen, a.imagen, v.vector
            FROM aprendizajes a
            LEFT JOIN aprendizaje_vectores v ON v.aprendizaje_id = a.id
        ''').fetchall()
    except sqlite3.OperationalError:
        filas = []
    conn.close()

    coincidencias = []
    for fila in filas:
        vector_guardado = _de_blob(fila["vector"]) if fila["vector"] else []
        if vector_pregunta and vector_guardado:
            puntaje = similitud_coseno(vector_pregunta, vector_guardado)
        else:
            tema = (fila["tema"] or "").lower()
            resumen = (fila["resumen"] or "").lower()
            puntaje = 0.5 if any(t in tema or t in resumen for t in terminos) else 0.0
        if puntaje >= umbral:
            coincidencias.append({
                "id": fila["id"],
                "tema": fila["tema"] or "",
                "resumen": fila["resumen"] or "",
                "imagen": fila["imagen"] or "",
                "puntaje": round(puntaje, 3),
            })
    coincidencias.sort(key=lambda x: -x["puntaje"])
    return coincidencias


def obtener_todo_el_conocimiento(ruta=None):
    conn = _con(ruta)
    try:
        filas = conn.execute('''
            SELECT id, especialista, tema, resumen, imagen, fecha
            FROM aprendizajes ORDER BY id DESC
        ''').fetchall()
    except sqlite3.OperationalError:
        filas = []
    conn.close()
    return [dict(fila) for fila in filas]


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", (texto or "").lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


GENERICOS_TITULO = {
    "idioma", "idiomas", "nivel", "principiante", "intermedio", "avanzado",
    "dame", "explica", "panorama", "familia", "familias", "escritura",
    "fonetica", "clave", "gramatica", "esencial", "dificultad",
    "hispanohablantes", "ejemplo", "ejemplos", "biblioteca", "fuente",
    "principal", "frases", "traduccion", "pronunciacion", "lengua",
    "lenguas", "metodo", "estudio", "falsos", "amigos", "errores",
    "tipicos", "comparar", "plan", "ocho", "semanas", "cero", "minutos",
    "diarios", "recursos", "gratuitos", "practica", "oral", "utiles",
    "diez",
}


def buscar_fragmentos(pregunta, limite=6, ruta=None, vector_pregunta=None):
    terminos = list(dict.fromkeys(re.findall(r"\w{3,}", pregunta.lower())))[:12]
    if not terminos:
        return []
    terminos_fuertes = {normalizar_texto(t) for t in terminos} - GENERICOS_TITULO
    expresion = " OR ".join('"%s"*' % t for t in terminos)
    conn = _con(ruta)
    try:
        filas = conn.execute('''
            SELECT f.id, f.texto, d.titulo, d.origen, bm25(fragmentos_fts) AS rango
            FROM fragmentos_fts
            JOIN fragmentos f ON f.id = fragmentos_fts.rowid
            JOIN documentos d ON d.id = f.doc_id
            WHERE fragmentos_fts MATCH ?
            ORDER BY rango
            LIMIT 200
        ''', (expresion,)).fetchall()
    except sqlite3.OperationalError:
        filas = []
    if not filas:
        try:
            filas = conn.execute('''
                SELECT f.id, f.texto, d.titulo, d.origen, 0 AS rango
                FROM fragmentos f JOIN documentos d ON d.id = f.doc_id
                WHERE f.texto LIKE ?
                LIMIT 50
            ''', ("%" + terminos[0] + "%",)).fetchall()
        except sqlite3.OperationalError:
            filas = []
    if not filas:
        conn.close()
        return []

    ids = [fila["id"] for fila in filas]
    marcas = ",".join("?" * len(ids))
    vectores = {}
    try:
        for fila in conn.execute(
            "SELECT id, vector FROM fragmentos WHERE id IN (%s) AND vector IS NOT NULL" % marcas, ids
        ):
            vectores[fila["id"]] = _de_blob(fila["vector"])
    except sqlite3.OperationalError:
        pass
    conn.close()

    if vector_pregunta is None:
        consulta = obtener_vectores([pregunta], timeout=5)
        vector_pregunta = consulta[0] if consulta else []
    rangos = [fila["rango"] for fila in filas]
    rango_min, rango_max = min(rangos), max(rangos)

    resultados = []
    for fila in filas:
        lexical = 1 - ((fila["rango"] - rango_min) / (rango_max - rango_min)) if rango_max > rango_min else 0.5
        semantico = None
        if vector_pregunta and fila["id"] in vectores:
            semantico = similitud_coseno(vector_pregunta, vectores[fila["id"]])
        puntaje = 0.65 * semantico + 0.35 * lexical if semantico is not None else lexical
        palabras_titulo = set(re.findall(r"\w{3,}", normalizar_texto(fila["titulo"])))
        if terminos_fuertes & palabras_titulo:
            puntaje = min(1.0, puntaje + 0.2)
        resultados.append({
            "texto": fila["texto"],
            "titulo": fila["titulo"] or "",
            "origen": fila["origen"] or "",
            "puntaje": round(puntaje, 3),
        })
    resultados.sort(key=lambda x: -x["puntaje"])
    return resultados[:limite]


def _variaciones_pregunta(pregunta):
    """Genera variaciones de la consulta para mejorar la recuperación (Query Expansion)."""
    p = pregunta.strip()
    variaciones = [p]
    pl = p.lower()

    # Variación 1: forma interrogativa -> afirmativa y viceversa
    interrogativos = ("que ", "cual ", "como ", "por que ", "cuales ", "que es ", "como se ")
    if any(pl.startswith(i) for i in interrogativos):
        variaciones.append(pl[pl.find(" ") + 1:].strip() if " " in pl else p)
    else:
        variaciones.append("Que es " + p)

    # Variación 2: sinónimos técnicos para programación
    sinonimos_prog = {
        "funcion": "procedimiento metodo",
        "clase": "tipo objeto",
        "variable": "identificador dato",
        "bucle": "ciclo iteracion",
        "error": "excepcion fallo bug",
        "base de datos": "sql almacenamiento persistencia",
        "api": "interfaz endpoint servicio",
        "clase": "tipo objeto",
    }
    for clave, valor in sinonimos_prog.items():
        if clave in pl:
            variaciones.append(pl.replace(clave, valor))
            break

    # Variación 3: para idiomas, agregar nombre del idioma en español e inglés
    idiomas_nombres = {
        "ingles": "english", "frances": "french", "aleman": "german",
        "italiano": "italian", "portugues": "portuguese", "ruso": "russian",
        "japones": "japanese", "chino": "chinese", "coreano": "korean",
        "arabes": "arabic", "griego": "greek", "latino": "latin",
    }
    for esp, ing in idiomas_nombres.items():
        if esp in pl:
            variaciones.append(pl.replace(esp, ing))
            variaciones.append(ing + " " + pl.replace(esp, ""))
            break

    # Eliminar duplicados y vacíos, limitar a 4
    vistos = set()
    salida = []
    for v in variaciones:
        v = v.strip()
        if v and v not in vistos:
            vistos.add(v)
            salida.append(v)
    return salida[:4]


def buscar_fragmentos_expandido(pregunta, limite=6, ruta=None, area="combinada"):
    """Búsqueda RAG con Query Expansion y Re-ranking híbrido.
    
    1. Genera variaciones de la consulta (sinónimos, formas interrogativas, idiomas).
    2. Busca fragmentos para cada variación.
    3. Re-ranking combinado: puntuación semántica + léxica + coincidencia de título.
    4. Devuelve los mejores fragmentos deduplicados.
    """
    variaciones = _variaciones_pregunta(pregunta)
    vector_consulta = obtener_vectores([pregunta], timeout=5)
    vector_pregunta = vector_consulta[0] if vector_consulta else []

    candidatos = {}
    for variacion in variaciones:
        vector_var = obtener_vectores([variacion], timeout=5)
        vec_var = vector_var[0] if vector_var else []
        for frag in buscar_fragmentos(variacion, limite=30, ruta=ruta, vector_pregunta=vec_var):
            clave = frag["texto"][:120]
            if clave not in candidatos:
                candidatos[clave] = dict(frag)
                candidatos[clave]["variaciones"] = 1
            else:
                # Si aparece en múltiples variaciones, subir su puntaje
                candidatos[clave]["puntaje"] = min(1.0, candidatos[clave]["puntaje"] + 0.1)
                candidatos[clave]["variaciones"] += 1

    # Re-ranking final: bonus por aparecer en múltiples variaciones
    resultados = []
    for clave, frag in candidatos.items():
        bonus = 0.05 * (frag.pop("variaciones", 1) - 1)
        frag["puntaje"] = round(min(1.0, frag["puntaje"] + bonus), 3)
        resultados.append(frag)

    resultados.sort(key=lambda x: -x["puntaje"])
    return resultados[:limite]


def buscar_fragmentos_en_bases_expandido(pregunta, rutas, limite=6):
    """Versión expandida para múltiples bases de datos."""
    variaciones = _variaciones_pregunta(pregunta)
    vector_consulta = obtener_vectores([pregunta], timeout=5)
    vector_pregunta = vector_consulta[0] if vector_consulta else []

    candidatos = {}
    for ruta in _bases_existentes(rutas):
        for variacion in variaciones:
            vector_var = obtener_vectores([variacion], timeout=5)
            vec_var = vector_var[0] if vector_var else []
            for frag in buscar_fragmentos(variacion, limite=40, ruta=ruta, vector_pregunta=vec_var):
                frag["base"] = os.path.basename(ruta)
                clave = frag["texto"][:120]
                if clave not in candidatos:
                    candidatos[clave] = dict(frag)
                    candidatos[clave]["variaciones"] = 1
                else:
                    candidatos[clave]["puntaje"] = min(1.0, candidatos[clave]["puntaje"] + 0.1)
                    candidatos[clave]["variaciones"] += 1

    resultados = []
    for clave, frag in candidatos.items():
        bonus = 0.05 * (frag.pop("variaciones", 1) - 1)
        frag["puntaje"] = round(min(1.0, frag["puntaje"] + bonus), 3)
        resultados.append(frag)

    resultados.sort(key=lambda x: -x["puntaje"])
    return resultados[:limite]


def documento_existe(hash_texto, ruta=None):
    conn = _con(ruta)
    try:
        fila = conn.execute("SELECT 1 FROM documentos WHERE hash = ? LIMIT 1", (hash_texto,)).fetchone()
        return fila is not None
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


def insertar_documento(hash_texto, titulo, origen, tipo, caracteres, ruta=None):
    conn = _con(ruta)
    try:
        cur = conn.execute(
            "INSERT INTO documentos (hash, titulo, origen, tipo, caracteres) VALUES (?, ?, ?, ?, ?)",
            (hash_texto, titulo, origen, tipo, caracteres),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def insertar_fragmentos(doc_id, textos, vectores, ruta=None):
    if not vectores or len(vectores) != len(textos):
        vectores = [None] * len(textos)
    conn = _con(ruta)
    cur = conn.cursor()
    for orden, (texto, vector) in enumerate(zip(textos, vectores)):
        blob = _a_blob(vector) if vector else None
        cur.execute(
            "INSERT INTO fragmentos (doc_id, orden, texto, vector) VALUES (?, ?, ?, ?)",
            (doc_id, orden, texto, blob),
        )
    conn.commit()
    conn.close()


def listar_documentos(ruta=None):
    conn = _con(ruta)
    try:
        filas = conn.execute('''
            SELECT d.id, d.titulo, d.origen, d.tipo, d.caracteres, d.fecha,
                   (SELECT count(*) FROM fragmentos f WHERE f.doc_id = d.id) AS fragmentos
            FROM documentos d ORDER BY d.id DESC
        ''').fetchall()
    except sqlite3.OperationalError:
        filas = []
    conn.close()
    return [dict(fila) for fila in filas]


def eliminar_documento(doc_id, ruta=None):
    conn = _con(ruta)
    conn.execute("DELETE FROM documentos WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()


def limite_bytes(ruta=None):
    conn = _con(ruta)
    try:
        fila = conn.execute("SELECT valor FROM config WHERE clave = 'limite_gb'").fetchone()
    except sqlite3.OperationalError:
        fila = None
    conn.close()
    gb = int(fila["valor"]) if fila else LIMITE_GB_POR_DEFECTO
    return gb * 1024 * 1024 * 1024


def espacio_usado(ruta=None):
    ruta = ruta or DB_ACTUAL
    if not os.path.exists(ruta):
        return 0
    total = os.path.getsize(ruta)
    for sufijo in ("-wal", "-shm"):
        adjunto = ruta + sufijo
        if os.path.exists(adjunto):
            total += os.path.getsize(adjunto)
    return total


def _contar(cur, sql, parametros=()):
    try:
        return cur.execute(sql, parametros).fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def estadisticas(ruta=None):
    conn = _con(ruta)
    cur = conn.cursor()
    aprendizajes = _contar(cur, "SELECT count(*) FROM aprendizajes")
    documentos = _contar(cur, "SELECT count(*) FROM documentos")
    fragmentos = _contar(cur, "SELECT count(*) FROM fragmentos")
    con_vector = _contar(cur, "SELECT count(*) FROM fragmentos WHERE vector IS NOT NULL")
    conn.close()
    usados = espacio_usado(ruta)
    return {
        "aprendizajes": aprendizajes,
        "documentos": documentos,
        "fragmentos": fragmentos,
        "con_vector": con_vector,
        "bytes": usados,
        "mb": round(usados / (1024 * 1024), 2),
        "limite_gb": limite_bytes(ruta) // (1024 * 1024 * 1024),
    }


def _bases_existentes(rutas):
    return [ruta for ruta in rutas if ruta and os.path.exists(ruta)]


def buscar_fragmentos_en_bases(pregunta, rutas, limite=6):
    consulta = obtener_vectores([pregunta], timeout=5)
    vector = consulta[0] if consulta else []
    encontrados = []
    for ruta in _bases_existentes(rutas):
        for frag in buscar_fragmentos(pregunta, limite=60, ruta=ruta, vector_pregunta=vector):
            frag["base"] = os.path.basename(ruta)
            encontrados.append(frag)
    encontrados.sort(key=lambda x: -x["puntaje"])
    vistos = set()
    salida = []
    for frag in encontrados:
        clave = frag["texto"][:120]
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append(frag)
        if len(salida) >= limite:
            break
    return salida


def buscar_en_memoria_en_bases(pregunta, rutas, umbral=0.68):
    consulta = obtener_vectores([pregunta], timeout=5)
    vector = consulta[0] if consulta else []
    salida = []
    for ruta in _bases_existentes(rutas):
        for recuerdo in buscar_en_memoria(pregunta, umbral, ruta=ruta, vector_pregunta=vector):
            recuerdo["base"] = os.path.basename(ruta)
            salida.append(recuerdo)
    salida.sort(key=lambda x: -x["puntaje"])
    return salida


def obtener_temas_en_bases(rutas):
    salida = []
    for ruta in _bases_existentes(rutas):
        for tema in obtener_todo_el_conocimiento(ruta=ruta):
            tema["base"] = os.path.basename(ruta)
            salida.append(tema)
    salida.sort(key=lambda x: x.get("fecha") or "", reverse=True)
    return salida


def listar_documentos_en_bases(rutas):
    salida = []
    for ruta in _bases_existentes(rutas):
        for documento in listar_documentos(ruta=ruta):
            documento["base"] = os.path.basename(ruta)
            salida.append(documento)
    salida.sort(key=lambda x: x.get("fecha") or "", reverse=True)
    return salida


def estadisticas_en_bases(rutas):
    total = {"aprendizajes": 0, "documentos": 0, "fragmentos": 0, "con_vector": 0, "bytes": 0, "mb": 0.0, "limite_gb": 0}
    for ruta in _bases_existentes(rutas):
        datos = estadisticas(ruta=ruta)
        for clave in ("aprendizajes", "documentos", "fragmentos", "con_vector", "bytes"):
            total[clave] += datos[clave]
        total["limite_gb"] = max(total["limite_gb"], datos["limite_gb"])
    total["mb"] = round(total["bytes"] / (1024 * 1024), 2)
    return total


def exportar_base(ruta_destino):
    conn = _con()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    import shutil
    shutil.copy2(DB_ACTUAL, ruta_destino)


def guardar_concepto(nombre, area, definicion, principios="", analogias="", ruta=None):
    nombre = (nombre or "").strip()[:150]
    if not nombre:
        return None
    conn = _con(ruta)
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO conceptos (area, nombre, definicion, principios, analogias) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(nombre) DO UPDATE SET definicion=excluded.definicion, principios=excluded.principios, analogias=excluded.analogias",
            (area or "general", nombre, definicion or "", principios or "", analogias or ""),
        )
        conn.commit()
        nuevo_id = cur.lastrowid
    except Exception:
        nuevo_id = None
    finally:
        conn.close()
    return nuevo_id


def guardar_relacion(origen, tipo, destino, explicacion="", area_origen="", area_destino="", ruta=None):
    origen = (origen or "").strip()[:150]
    destino = (destino or "").strip()[:150]
    tipo = (tipo or "se_relaciona_con").strip()[:60]
    if not origen or not destino:
        return False
    conn = _con(ruta)
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT OR REPLACE INTO relaciones (origen, tipo, destino, explicacion, area_origen, area_destino) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (origen, tipo, destino, explicacion or "", area_origen or "", area_destino or ""),
        )
        conn.commit()
        ok = True
    except Exception:
        ok = False
    finally:
        conn.close()
    return ok


def buscar_grafo_conceptos(pregunta, limite=5, ruta=None):
    terminos = [p for p in re.findall(r"\w{4,}", pregunta.lower())][:10]
    if not terminos:
        return {"conceptos": [], "relaciones": []}
    conn = _con(ruta)
    condiciones = " OR ".join(["nombre LIKE ?" for _ in terminos])
    params = ["%" + t + "%" for t in terminos]
    try:
        filas_conceptos = conn.execute(
            "SELECT id, area, nombre, definicion, principios, analogias FROM conceptos WHERE %s LIMIT %d" % (condiciones, limite),
            params,
        ).fetchall()
        nombres = [f["nombre"] for f in filas_conceptos]
        relaciones = []
        if nombres:
            marcas = ",".join("?" * len(nombres))
            filas_rel = conn.execute(
                "SELECT origen, tipo, destino, explicacion, area_origen, area_destino FROM relaciones WHERE origen IN (%s) OR destino IN (%s) LIMIT %d" % (marcas, marcas, limite * 3),
                nombres + nombres,
            ).fetchall()
            relaciones = [dict(r) for r in filas_rel]
        conceptos = [dict(c) for c in filas_conceptos]
    except Exception:
        conceptos = []
        relaciones = []
    finally:
        conn.close()
    return {"conceptos": conceptos, "relaciones": relaciones}


def formatear_grafo_para_prompt(grafo):
    if not grafo or (not grafo.get("conceptos") and not grafo.get("relaciones")):
        return ""
    lineas = []
    if grafo.get("conceptos"):
        lineas.append("Conceptos clave de la red:")
        for c in grafo["conceptos"]:
            desc = c["nombre"] + ": " + (c["definicion"] or "")
            if c.get("principios"):
                desc += " [Principio: " + c["principios"][:120] + "]"
            lineas.append("- " + desc)
    if grafo.get("relaciones"):
        lineas.append("\nRelaciones del grafo de conocimiento:")
        for r in grafo["relaciones"]:
            rel_txt = "- %s --(%s)--> %s" % (r["origen"], r["tipo"], r["destino"])
            if r.get("explicacion"):
                rel_txt += " (%s)" % r["explicacion"][:100]
            lineas.append(rel_txt)
    return "\n".join(lineas)
