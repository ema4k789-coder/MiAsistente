"""Recalcula los vectores de todas las bases locales con el modelo de embeddings actual.

Uso: python reindexar_embeddings.py
"""

import os

import memoria

BASES = ("idiomas.db", "electronica.db", "programacion.db", "musica.db", "conocimiento.db")
LOTE = 8


def _lotes(lista, tamano):
    for i in range(0, len(lista), tamano):
        yield lista[i:i + tamano]


def reindexar(ruta):
    nombre = os.path.basename(ruta)
    if not os.path.exists(ruta):
        print("Sin base:", nombre)
        return
    memoria.iniciar_memoria(ruta)
    conn = memoria.conectar(ruta)
    filas = conn.execute(
        "SELECT id, texto FROM fragmentos WHERE texto IS NOT NULL AND texto != ''"
    ).fetchall()
    total = len(filas)
    hechos = 0
    for lote in _lotes(filas, LOTE):
        vectores = memoria.obtener_vectores([f["texto"] for f in lote], timeout=120)
        if len(vectores) != len(lote):
            print("  [%s] error de embeddings, lote omitido" % nombre)
            continue
        for fila, vector in zip(lote, vectores):
            conn.execute(
                "UPDATE fragmentos SET vector = ? WHERE id = ?",
                (memoria._a_blob(vector), fila["id"]),
            )
        conn.commit()
        hechos += len(lote)
        print("  [%s] fragmentos %d/%d" % (nombre, hechos, total), flush=True)

    aprendizajes = conn.execute("SELECT id, tema, resumen FROM aprendizajes").fetchall()
    hechos = 0
    total = len(aprendizajes)
    for lote in _lotes(aprendizajes, LOTE):
        textos = ["%s: %s" % (a["tema"] or "", a["resumen"] or "") for a in lote]
        vectores = memoria.obtener_vectores(textos, timeout=120)
        if len(vectores) != len(lote):
            print("  [%s] error de embeddings, lote omitido" % nombre)
            continue
        for fila, vector in zip(lote, vectores):
            conn.execute(
                "INSERT OR REPLACE INTO aprendizaje_vectores(aprendizaje_id, vector) VALUES (?, ?)",
                (fila["id"], memoria._a_blob(vector)),
            )
        conn.commit()
        hechos += len(lote)
        print("  [%s] aprendizajes %d/%d" % (nombre, hechos, total), flush=True)
    conn.close()


def main():
    print("Modelo de embeddings:", memoria.MODELO_EMBED)
    for nombre in BASES:
        print("==>", nombre)
        reindexar(os.path.join(memoria.BASE_DIR, nombre))
    print("Reindexacion terminada.")


if __name__ == "__main__":
    main()
