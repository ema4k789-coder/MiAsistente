import hashlib
import io
import os
import re
import sys

import requests

import memoria

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}
EXTENSIONES = (".txt", ".md", ".pdf", ".html", ".htm", ".py", ".json", ".csv", ".log", ".rst")
MAX_TEXTO = 4_000_000

SEMILLAS = [
    # --- Documentación oficial de programación ---
    ("Python - Tutorial oficial", "https://docs.python.org/es/3/tutorial/index.html"),
    ("Python - Estructuras de datos", "https://docs.python.org/es/3/tutorial/datastructures.html"),
    ("Python - Manejo de errores", "https://docs.python.org/es/3/tutorial/errors.html"),
    ("Python - Módulos y paquetes", "https://docs.python.org/es/3/tutorial/modules.html"),
    ("Python - Programación orientada a objetos", "https://docs.python.org/es/3/tutorial/classes.html"),
    ("SQLite - Tutorial oficial", "https://docs.python.org/es/3/library/sqlite3.html"),
    ("Flask - Inicio rápido", "https://flask.palletsprojects.com/en/latest/quickstart/"),
    ("FastAPI - Tutorial", "https://fastapi.tiangolo.com/es/tutorial/"),
    ("SQLAlchemy - Guía", "https://docs.sqlalchemy.org/en/20/tutorial/"),
    ("Pandas - 10 minutos", "https://pandas.pydata.org/docs/getting_started/intro_tutorials/10min.html"),
    ("Git - Libro oficial", "https://git-scm.com/book/es/v2"),
    ("Docker - Guía de inicio", "https://docs.docker.com/get-started/"),
    # --- Semillas existentes (Tauri, Flutter, Flet, PyWebView, PyInstaller, Android, GitHub Actions, FastAPI, SQLite FTS5, Python sqlite3) ---
    ("Tauri v2 - Primeros pasos", "https://v2.tauri.app/start/"),
    ("Tauri v2 - Arquitectura", "https://v2.tauri.app/concept/architecture/"),
    ("Tauri v2 - Desarrollo", "https://v2.tauri.app/develop/"),
    ("Flutter - Fundamentos", "https://docs.flutter.dev/get-started/fundamentals"),
    ("Flutter - Publicar en Android", "https://docs.flutter.dev/deployment/android"),
    ("Flet - Descripcion en PyPI", "https://pypi.org/project/flet/"),
    ("Flet - Documentacion", "https://flet.dev/docs/"),
    ("PyWebView - Descripcion en PyPI", "https://pypi.org/project/pywebview/"),
    ("PyWebView - Guia", "https://pywebview.flowrl.com/guide/"),
    ("PyInstaller - Uso", "https://pyinstaller.org/en/stable/usage.html"),
    ("Android - Firmar la aplicacion", "https://developer.android.com/studio/publish/app-signing"),
    ("GitHub Actions - Entender Actions", "https://docs.github.com/es/actions/learn-github-actions/understanding-github-actions"),
    ("GitHub Actions - Sintaxis de workflows", "https://docs.github.com/es/actions/using-workflows/workflow-syntax-for-github-actions"),
    ("FastAPI - Guia", "https://fastapi.tiangolo.com/es/"),
    ("SQLite FTS5", "https://www.sqlite.org/fts5.html"),
    ("Python sqlite3", "https://docs.python.org/es/3/library/sqlite3.html"),
]


def _html_a_texto(html, limite=MAX_TEXTO):
    from bs4 import BeautifulSoup
    sopa = BeautifulSoup(html[:limite], "html.parser")
    titulo = sopa.title.get_text(strip=True) if sopa.title else ""
    for etiqueta in sopa(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
        etiqueta.decompose()
    bloques = []
    for nodo in sopa.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre", "blockquote", "td", "th"]):
        texto = nodo.get_text(" ", strip=True)
        if len(texto) > 1:
            bloques.append(texto)
    if not bloques:
        bloques = [linea.strip() for linea in sopa.get_text("\n").splitlines() if linea.strip()]
    return titulo, "\n\n".join(bloques)


def chunkear(texto, max_chars=1100, solape=150):
    texto = re.sub(r"[ \t]+", " ", texto or "")
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip()
    if not texto:
        return []
    parrafos = [p.strip() for p in re.split(r"\n\s*\n", texto) if p.strip()]
    bloques = []
    actual = ""
    encabezado_actual = ""

    for parrafo in parrafos:
        if re.match(r"^#{1,4}\s+", parrafo):
            linea_enc = parrafo.splitlines()[0].lstrip("#").strip()
            if linea_enc:
                encabezado_actual = linea_enc

        if len(parrafo) > max_chars:
            if actual:
                bloques.append(actual)
                actual = ""
            frases = re.split(r"(?<=[.!?;:])\s+", parrafo)
            for frase in frases:
                if len(frase) > max_chars:
                    for i in range(0, len(frase), max_chars):
                        bloques.append(frase[i:i + max_chars])
                elif len(actual) + len(frase) + 1 <= max_chars:
                    actual = (actual + " " + frase).strip()
                else:
                    if actual:
                        bloques.append(actual)
                    actual = frase
        elif len(actual) + len(parrafo) + 2 <= max_chars:
            actual = (actual + "\n\n" + parrafo).strip()
        else:
            if actual:
                bloques.append(actual)
            actual = parrafo
    if actual:
        bloques.append(actual)

    salida = []
    for i, bloque in enumerate(bloques):
        if i and len(bloque) > 200:
            bloque = bloques[i - 1][-solape:] + "\n" + bloque
        salida.append(bloque.strip())
    return [b for b in salida if len(b) >= 60]


def chunkear_codigo(texto, max_chars=1100, solape=150):
    """Chunking especializado para código Python: respeta bloques def/class/import
    y no corta funciones ni clases a la mitad."""
    texto = re.sub(r"[ \t]+", " ", texto or "")
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip()
    if not texto:
        return []

    lineas = texto.splitlines()
    bloques = []
    actual = []
    actual_len = 0
    indent_base = None

    def flush():
        nonlocal actual, actual_len
        if actual:
            bloques.append("\n".join(actual))
            actual = []
            actual_len = 0

    es_bloque_codigo = re.compile(r"^\s*(def |async def |class |import |from |@)")
    es_continuacion = re.compile(r"^\s+")

    for linea in lineas:
        if not linea.strip():
            if actual:
                actual.append("")
                actual_len += 1
            continue

        # Detectar inicio de nuevo bloque atómico (def, class, import, decorador)
        if es_bloque_codigo.match(linea) and actual:
            flush()

        # Si la línea supera max_chars sola, la forzamos
        if len(linea) > max_chars:
            flush()
            for i in range(0, len(linea), max_chars):
                bloques.append(linea[i:i + max_chars])
            continue

        if actual_len + len(linea) + 1 > max_chars and actual:
            flush()

        actual.append(linea)
        actual_len += len(linea) + 1

    if actual:
        flush()

    salida = []
    for i, bloque in enumerate(bloques):
        if i and len(bloque) > 200:
            bloque = bloques[i - 1][-solape:] + "\n" + bloque
        salida.append(bloque.strip())
    return [b for b in salida if len(b) >= 60]


def extraer_texto(ruta):
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".pdf":
        return _texto_pdf(ruta)
    with open(ruta, "r", encoding="utf-8", errors="ignore") as archivo:
        contenido = archivo.read(MAX_TEXTO)
    if ext in (".html", ".htm"):
        titulo, texto = _html_a_texto(contenido)
        return texto
    return contenido


def _texto_pdf(fuente):
    try:
        from pypdf import PdfReader
        lector = PdfReader(fuente)
        return "\n\n".join((pagina.extract_text() or "") for pagina in lector.pages)
    except Exception:
        import fitz
        documento = fitz.open(fuente)
        return "\n\n".join(pagina.get_text() for pagina in documento)


def descargar_url(url):
    respuesta = requests.get(url, headers=HEADERS, timeout=25)
    respuesta.raise_for_status()
    tipo = respuesta.headers.get("Content-Type", "")
    if "application/pdf" in tipo:
        return url, _texto_pdf(io.BytesIO(respuesta.content))
    return _html_a_texto(respuesta.text)


def ingestar_texto(titulo, origen, tipo, texto, max_caracteres=None, progreso=None, base=None):
    texto = (texto or "").strip()
    if max_caracteres:
        texto = texto[:max_caracteres]
    if len(texto) < 80:
        return {"estado": "vacio", "fragmentos": 0}
    hash_texto = hashlib.sha256(texto.encode("utf-8", "ignore")).hexdigest()
    if memoria.documento_existe(hash_texto, base):
        return {"estado": "duplicado", "fragmentos": 0}

    fragmentos = chunkear(texto) if tipo != "py" else chunkear_codigo(texto)
    if not fragmentos:
        return {"estado": "vacio", "fragmentos": 0}
    estimado = len(texto.encode("utf-8", "ignore")) + len(fragmentos) * 3200
    if memoria.espacio_usado(base) + estimado > memoria.limite_bytes(base):
        raise ValueError("Limite de %d GB alcanzado. Borra documentos o exporta la base." % (memoria.limite_bytes(base) // (1024 ** 3)))

    if progreso:
        progreso("Calculando vectores de %d fragmentos..." % len(fragmentos))
    vectores = memoria.obtener_vectores(fragmentos, timeout=120)
    doc_id = memoria.insertar_documento(hash_texto, titulo or origen, origen, tipo, len(texto), base)
    if not doc_id:
        return {"estado": "duplicado", "fragmentos": 0}
    memoria.insertar_fragmentos(doc_id, fragmentos, vectores, base)
    return {
        "estado": "ok",
        "doc_id": doc_id,
        "fragmentos": len(fragmentos),
        "con_vector": bool(vectores),
    }


def importar_archivo(ruta, progreso=None, base=None):
    ext = os.path.splitext(ruta)[1].lower()
    if ext not in EXTENSIONES:
        raise ValueError("Formato no soportado: %s" % (ext or "sin extension"))
    if progreso:
        progreso("Leyendo %s..." % os.path.basename(ruta))
    texto = extraer_texto(ruta)
    return ingestar_texto(
        os.path.basename(ruta),
        os.path.abspath(ruta),
        ext.lstrip("."),
        texto,
        progreso=progreso,
        base=base,
    )


def listar_archivos(carpeta):
    rutas = []
    for raiz, _, archivos in os.walk(carpeta):
        for nombre in archivos:
            if nombre.lower().endswith(EXTENSIONES):
                rutas.append(os.path.join(raiz, nombre))
    return rutas


def importar_carpeta(carpeta, progreso=None, base=None):
    rutas = listar_archivos(carpeta)
    resumen = {"ok": 0, "duplicados": 0, "errores": 0, "total": len(rutas)}
    for i, ruta in enumerate(rutas, 1):
        if progreso:
            progreso("Importando %d/%d: %s" % (i, len(rutas), os.path.basename(ruta)))
        try:
            resultado = importar_archivo(ruta, base=base)
            if resultado["estado"] == "ok":
                resumen["ok"] += 1
            elif resultado["estado"] == "duplicado":
                resumen["duplicados"] += 1
        except Exception:
            resumen["errores"] += 1
    return resumen


def importar_url(url, progreso=None, base=None):
    if progreso:
        progreso("Descargando %s..." % url)
    titulo, texto = descargar_url(url)
    return ingestar_texto(titulo or url, url, "web", texto, progreso=progreso, base=base)


def _dir_corpus_idiomas():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "idiomas")


def _dir_corpus_electronica():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "electronica")


def _dir_corpus_musica():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "musica")


def _dir_corpus_conocimiento():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "conocimiento")


def _titulo_markdown(texto, ruta):
    for linea in texto.splitlines():
        if linea.startswith("# "):
            return linea[2:].strip()
    return os.path.splitext(os.path.basename(ruta))[0].replace("_", " ")


def _sembrar_carpeta(carpeta, etiqueta, progreso=None, base=None):
    if not os.path.isdir(carpeta):
        raise ValueError("No se encontro la carpeta de %s." % etiqueta)
    rutas = sorted(
        os.path.join(carpeta, nombre)
        for nombre in os.listdir(carpeta)
        if nombre.lower().endswith(".md")
    )
    resumen = {"ok": 0, "duplicados": 0, "errores": 0, "total": len(rutas)}
    for i, ruta in enumerate(rutas, 1):
        if progreso:
            progreso("Sembrando %s %d/%d: %s" % (etiqueta, i, len(rutas), os.path.basename(ruta)))
        try:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as archivo:
                texto = archivo.read(MAX_TEXTO)
            resultado = ingestar_texto(
                _titulo_markdown(texto, ruta),
                os.path.abspath(ruta),
                "md",
                texto,
                progreso=progreso,
                base=base,
            )
            if resultado["estado"] == "ok":
                resumen["ok"] += 1
            elif resultado["estado"] == "duplicado":
                resumen["duplicados"] += 1
        except Exception:
            resumen["errores"] += 1
    return resumen


def sembrar_idiomas(progreso=None, base=None):
    return _sembrar_carpeta(_dir_corpus_idiomas(), "idiomas", progreso, base)


def sembrar_electronica(progreso=None, base=None):
    return _sembrar_carpeta(_dir_corpus_electronica(), "electronica", progreso, base)


def sembrar_musica(progreso=None, base=None):
    return _sembrar_carpeta(_dir_corpus_musica(), "musica", progreso, base)


def sembrar_conocimiento(progreso=None, base=None):
    return _sembrar_carpeta(_dir_corpus_conocimiento(), "conocimiento", progreso, base)


def sembrar(progreso=None, base=None):
    resumen = {"ok": 0, "duplicados": 0, "errores": 0, "total": len(SEMILLAS)}
    for i, (titulo, url) in enumerate(SEMILLAS, 1):
        if progreso:
            progreso("Sembrando %d/%d: %s" % (i, len(SEMILLAS), titulo))
        try:
            _, texto = descargar_url(url)
            resultado = ingestar_texto(titulo, url, "web", texto, max_caracteres=40000, progreso=progreso, base=base)
            if resultado["estado"] == "ok":
                resumen["ok"] += 1
            elif resultado["estado"] == "duplicado":
                resumen["duplicados"] += 1
        except Exception:
            resumen["errores"] += 1
    return resumen
