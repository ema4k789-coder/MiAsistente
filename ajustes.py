import json
import os
import threading

import memoria

RUTA = os.path.join(memoria.BASE_DIR, "ajustes.json")

DEFAULTS = {
    "proveedor": "ollama",
    "base_url": "http://localhost:11434",
    "api_key": "",
    "modelo_externo": "",
    "servidor": True,
    "puerto": 8765,
    "api_token": "",
    "autonomo": False,
    "presupuesto_diario": 2,
}

PERMITIDOS = tuple(DEFAULTS.keys())
_candado = threading.Lock()


def _entero(valor, minimo, maximo, defecto):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return defecto
    return numero if minimo <= numero <= maximo else defecto


def _texto(valor, defecto="", largo=300):
    return str(valor or "").strip()[:largo] or defecto


def _sanear(datos):
    cfg = dict(DEFAULTS)
    cfg.update({clave: datos[clave] for clave in PERMITIDOS if clave in datos})
    cfg["proveedor"] = cfg["proveedor"] if cfg["proveedor"] in ("ollama", "openai") else "ollama"
    url = str(cfg["base_url"] or "").strip().rstrip("/")
    cfg["base_url"] = url if url.startswith(("http://", "https://")) else DEFAULTS["base_url"]
    cfg["api_key"] = _texto(cfg["api_key"], "", 500)
    cfg["modelo_externo"] = _texto(cfg["modelo_externo"], "", 120)
    cfg["api_token"] = _texto(cfg["api_token"], "", 100)
    cfg["puerto"] = _entero(cfg["puerto"], 1024, 65535, DEFAULTS["puerto"])
    cfg["presupuesto_diario"] = _entero(cfg["presupuesto_diario"], 0, 12, DEFAULTS["presupuesto_diario"])
    cfg["servidor"] = bool(cfg["servidor"])
    cfg["autonomo"] = bool(cfg["autonomo"])
    return cfg


def cargar():
    with _candado:
        datos = {}
        if os.path.exists(RUTA):
            try:
                with open(RUTA, "r", encoding="utf-8") as archivo:
                    datos = json.load(archivo)
            except Exception:
                datos = {}
        return _sanear(datos if isinstance(datos, dict) else {})


def guardar(datos):
    cfg = _sanear(dict(cargar(), **(datos or {})))
    with _candado:
        temporal = RUTA + ".tmp"
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(cfg, archivo, ensure_ascii=False, indent=2)
        os.replace(temporal, RUTA)
    return cfg
