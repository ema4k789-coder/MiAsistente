# -*- coding: utf-8 -*-
import json
import os
import threading
from datetime import datetime

import memoria

RUTA = os.path.join(memoria.BASE_DIR, "perfil_alumno.json")
AREAS = ("idiomas", "electronica", "programacion", "musica", "combinada")
NIVELES = ("principiante", "intermedio", "avanzado")
_candado = threading.Lock()


def _area(area):
    area = str(area or "").strip().lower()
    return area if area in AREAS else "idiomas"


def _vacio():
    return {
        "nivel": "principiante",
        "objetivo": "",
        "temas": [],
        "errores": [],
        "evaluaciones": [],
        "version": 0,
        "actualizado": "",
    }


def _limpiar_lista(valor, maximo=40, largo=90):
    if isinstance(valor, str):
        valor = valor.replace("\r", "\n").split("\n")
    salida = []
    for item in valor or []:
        texto = str(item or "").strip()[:largo]
        if texto and texto not in salida:
            salida.append(texto)
        if len(salida) >= maximo:
            break
    return salida


def _normalizar(datos):
    perfil = _vacio()
    datos = datos if isinstance(datos, dict) else {}
    nivel = str(datos.get("nivel") or "").strip().lower()
    perfil["nivel"] = nivel if nivel in NIVELES else "principiante"
    perfil["objetivo"] = str(datos.get("objetivo") or "").strip()[:300]
    perfil["temas"] = _limpiar_lista(datos.get("temas"))
    perfil["errores"] = _limpiar_lista(datos.get("errores"))
    evaluaciones = []
    for item in datos.get("evaluaciones") or []:
        if not isinstance(item, dict):
            continue
        try:
            puntaje = max(0, min(100, int(item.get("puntaje") or 0)))
            aciertos = max(0, int(item.get("aciertos") or 0))
            total = max(0, int(item.get("total") or 0))
        except (TypeError, ValueError):
            continue
        evaluaciones.append({
            "fecha": str(item.get("fecha") or "")[:20],
            "puntaje": puntaje,
            "aciertos": aciertos,
            "total": total,
        })
    perfil["evaluaciones"] = evaluaciones[-20:]
    try:
        perfil["version"] = max(0, int(datos.get("version") or 0))
    except (TypeError, ValueError):
        perfil["version"] = 0
    perfil["actualizado"] = str(datos.get("actualizado") or "")[:40]
    return perfil


def _leer_todo():
    if not os.path.exists(RUTA):
        return {}
    try:
        with open(RUTA, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, dict) else {}
    except Exception:
        return {}


def _escribir_todo(datos):
    carpeta = os.path.dirname(RUTA)
    if carpeta and not os.path.isdir(carpeta):
        os.makedirs(carpeta, exist_ok=True)
    with open(RUTA, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=1)


def obtener(area):
    area = _area(area)
    with _candado:
        return _normalizar(_leer_todo().get(area))


def actualizar(area, datos, version=None, forzar=False):
    area = _area(area)
    with _candado:
        todo = _leer_todo()
        actual = _normalizar(todo.get(area))
        if version is not None and not forzar:
            try:
                vista = int(version)
            except (TypeError, ValueError):
                vista = -1
            if vista != actual["version"]:
                return {"ok": False, "conflicto": True, "actual": actual}
        datos = datos if isinstance(datos, dict) else {}
        if "nivel" in datos:
            nivel = str(datos.get("nivel") or "").strip().lower()
            actual["nivel"] = nivel if nivel in NIVELES else actual["nivel"]
        if "objetivo" in datos:
            actual["objetivo"] = str(datos.get("objetivo") or "").strip()[:300]
        if "temas" in datos:
            actual["temas"] = _limpiar_lista(datos.get("temas"))
        if "errores" in datos:
            actual["errores"] = _limpiar_lista(datos.get("errores"))
        if "evaluaciones" in datos:
            actual["evaluaciones"] = _normalizar({"evaluaciones": datos.get("evaluaciones")})["evaluaciones"]
        actual["version"] += 1
        actual["actualizado"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        todo[area] = actual
        _escribir_todo(todo)
        return {"ok": True, "perfil": actual}


def resumen(area, max_errores=5, max_temas=8):
    perfil = obtener(area)
    partes = []
    if perfil["objetivo"]:
        partes.append("objetivo: %s" % perfil["objetivo"])
    if perfil["temas"]:
        partes.append("temas vistos: %s" % ", ".join(perfil["temas"][-max_temas:]))
    if perfil["errores"]:
        partes.append("errores frecuentes: %s" % "; ".join(perfil["errores"][:max_errores]))
    if perfil["evaluaciones"]:
        ultima = perfil["evaluaciones"][-1]
        partes.append("ultima evaluacion: %d%% (%d/%d)" % (ultima["puntaje"], ultima["aciertos"], ultima["total"]))
    if not partes:
        return ""
    return "PERFIL DEL ALUMNO (nivel %s): %s." % (perfil["nivel"], "; ".join(partes))
