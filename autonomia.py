import datetime
import sqlite3

import memoria

TABLAS = (
    '''
    CREATE TABLE IF NOT EXISTS consultas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        area TEXT,
        pregunta TEXT,
        fuentes INTEGER DEFAULT 0,
        puntaje REAL DEFAULT 0,
        util INTEGER,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''',
    '''
    CREATE TABLE IF NOT EXISTS cola_estudio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pregunta TEXT UNIQUE,
        motivo TEXT,
        estado TEXT DEFAULT 'pendiente',
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        hecho TIMESTAMP
    )
    ''',
    '''
    CREATE TABLE IF NOT EXISTS tareas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT,
        detalle TEXT,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''',
    '''
    CREATE TABLE IF NOT EXISTS lecciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        area TEXT,
        tema TEXT,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''',
)

META_SEMANA = 5


def _migrar(conn):
    columnas = {fila[1] for fila in conn.execute("PRAGMA table_info(cola_estudio)")}
    for nombre, sql in (
        ("area", "ALTER TABLE cola_estudio ADD COLUMN area TEXT"),
        ("etapa", "ALTER TABLE cola_estudio ADD COLUMN etapa INTEGER DEFAULT 0"),
        ("vencimiento", "ALTER TABLE cola_estudio ADD COLUMN vencimiento TEXT"),
    ):
        if nombre not in columnas:
            try:
                conn.execute(sql)
            except sqlite3.OperationalError:
                pass


def _con(ruta=None):
    conn = memoria.conectar(ruta)
    for sql in TABLAS:
        conn.execute(sql)
    _migrar(conn)
    conn.commit()
    return conn


def registrar_consulta(pregunta, area, fuentes=0, puntaje=0.0, ruta=None):
    conn = _con(ruta)
    cur = conn.execute(
        "INSERT INTO consultas (area, pregunta, fuentes, puntaje) VALUES (?, ?, ?, ?)",
        (area, (pregunta or "")[:2000], int(fuentes), float(puntaje)),
    )
    conn.commit()
    nuevo = cur.lastrowid
    conn.close()
    return nuevo


def feedback(consulta_id, util, ruta=None):
    conn = _con(ruta)
    fila = conn.execute(
        "SELECT id, pregunta, area FROM consultas WHERE id = ?", (int(consulta_id),)
    ).fetchone()
    if not fila:
        conn.close()
        return None
    conn.execute("UPDATE consultas SET util = ? WHERE id = ?", (1 if util else 0, int(consulta_id)))
    conn.commit()
    conn.close()
    return {"id": fila["id"], "pregunta": fila["pregunta"] or "", "area": fila["area"] or ""}


def encolar(pregunta, motivo="sin_fuentes", ruta=None):
    pregunta = (pregunta or "").strip()[:500]
    if not pregunta:
        return False
    conn = _con(ruta)
    try:
        cur = conn.execute(
            "INSERT OR IGNORE INTO cola_estudio (pregunta, motivo) VALUES (?, ?)",
            (pregunta, motivo),
        )
        nuevo = cur.rowcount > 0
    except sqlite3.OperationalError:
        nuevo = False
    conn.commit()
    conn.close()
    return nuevo


def proximo_pendiente(ruta=None):
    conn = _con(ruta)
    fila = conn.execute(
        "SELECT id, pregunta, motivo FROM cola_estudio WHERE estado = 'pendiente' "
        "AND (vencimiento IS NULL OR date(vencimiento) <= date('now', 'localtime')) "
        "ORDER BY CASE WHEN vencimiento IS NULL THEN 1 ELSE 0 END, vencimiento, id LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(fila) if fila else None


def marcar(cola_id, estado="hecho", ruta=None):
    conn = _con(ruta)
    conn.execute(
        "UPDATE cola_estudio SET estado = ?, hecho = CURRENT_TIMESTAMP WHERE id = ?",
        (estado, int(cola_id)),
    )
    conn.commit()
    conn.close()


ETAPAS_REPASO = ((1, 2, "2 dias"), (2, 7, "1 semana"), (3, 30, "1 mes"))


def agendar_repasos(tema, area, ruta=None, hoy=None):
    tema = (tema or "").strip()[:300]
    if not tema:
        return []
    base = hoy or datetime.date.today()
    conn = _con(ruta)
    salida = []
    for etapa, dias, etiqueta in ETAPAS_REPASO:
        vencimiento = (base + datetime.timedelta(days=dias)).isoformat()
        pregunta = "Repaso %d (%s): %s" % (etapa, etiqueta, tema)
        cur = conn.execute(
            "INSERT OR IGNORE INTO cola_estudio (pregunta, motivo, area, etapa, vencimiento) "
            "VALUES (?, 'repaso', ?, ?, ?)",
            (pregunta, area, etapa, vencimiento),
        )
        salida.append({"etapa": etapa, "etiqueta": etiqueta, "vencimiento": vencimiento,
                       "nuevo": cur.rowcount > 0})
    conn.commit()
    conn.close()
    return salida


def completar_leccion(tema, area, ruta=None, hoy=None):
    tema = (tema or "").strip()[:300]
    if not tema:
        return {"ok": False, "error": "Falta el tema"}
    conn = _con(ruta)
    base = hoy or datetime.date.today()
    repetida = conn.execute(
        "SELECT 1 FROM lecciones WHERE area = ? AND tema = ? "
        "AND date(fecha, 'localtime') = date(?)",
        (area, tema, base.isoformat()),
    ).fetchone()
    if not repetida:
        conn.execute("INSERT INTO lecciones (area, tema) VALUES (?, ?)", (area, tema))
    conn.commit()
    conn.close()
    repasos = agendar_repasos(tema, area, ruta, hoy)
    return {"ok": True, "repasos": repasos, "estado": estado_estudio(area, ruta)}


def estado_estudio(area, ruta=None):
    conn = _con(ruta)
    try:
        semana = conn.execute(
            "SELECT count(*) FROM lecciones WHERE area = ? "
            "AND date(fecha, 'localtime') >= date('now', 'localtime', '-6 days')",
            (area,),
        ).fetchone()[0]
    except sqlite3.OperationalError:
        semana = 0
    vencidos = [
        dict(fila) for fila in conn.execute(
            "SELECT id, pregunta, vencimiento FROM cola_estudio WHERE estado = 'pendiente' "
            "AND area = ? AND vencimiento IS NOT NULL AND date(vencimiento) <= date('now', 'localtime') "
            "ORDER BY vencimiento, id LIMIT 20",
            (area,),
        )
    ]
    proximos = [
        dict(fila) for fila in conn.execute(
            "SELECT id, pregunta, vencimiento FROM cola_estudio WHERE estado = 'pendiente' "
            "AND area = ? AND vencimiento IS NOT NULL AND date(vencimiento) > date('now', 'localtime') "
            "ORDER BY vencimiento, id LIMIT 10",
            (area,),
        )
    ]
    conn.close()
    return {
        "area": area,
        "lecciones_semana": semana,
        "meta": META_SEMANA,
        "porcentaje": min(100, int(round(semana * 100.0 / META_SEMANA))),
        "vencidos": vencidos,
        "proximos": proximos,
    }


def registrar_tarea(tipo, detalle, ruta=None):
    conn = _con(ruta)
    conn.execute("INSERT INTO tareas (tipo, detalle) VALUES (?, ?)", (tipo, (detalle or "")[:500]))
    conn.commit()
    conn.close()


def contar_tareas_hoy(ruta=None):
    conn = _con(ruta)
    try:
        total = conn.execute(
            "SELECT count(*) FROM tareas WHERE date(fecha, 'localtime') = date('now', 'localtime')"
        ).fetchone()[0]
    except sqlite3.OperationalError:
        total = 0
    conn.close()
    return total


def resumen(ruta=None):
    conn = _con(ruta)
    def _n(sql):
        try:
            return conn.execute(sql).fetchone()[0]
        except sqlite3.OperationalError:
            return 0
    datos = {
        "pendientes": _n("SELECT count(*) FROM cola_estudio WHERE estado = 'pendiente'"),
        "consultas": _n("SELECT count(*) FROM consultas"),
        "utiles": _n("SELECT count(*) FROM consultas WHERE util = 1"),
        "inutiles": _n("SELECT count(*) FROM consultas WHERE util = 0"),
        "tareas_hoy": _n(
            "SELECT count(*) FROM tareas WHERE date(fecha, 'localtime') = date('now', 'localtime')"
        ),
        "aprendido": _n("SELECT count(*) FROM tareas WHERE tipo = 'estudio'"),
    }
    conn.close()
    return datos
