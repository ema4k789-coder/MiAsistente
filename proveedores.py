import json

import requests

import ajustes


def _url_generar(base):
    base = base.rstrip("/")
    return base + "/generate" if base.endswith("/api") else base + "/api/generate"


def _url_chat(base):
    base = base.rstrip("/")
    return base + "/chat/completions" if base.endswith("/v1") else base + "/v1/chat/completions"


def _lineas(respuesta):
    for linea in respuesta.iter_lines():
        if linea:
            yield linea.decode("utf-8", "ignore")


def generar(prompt, modelo, timeout=180):
    cfg = ajustes.cargar()
    if cfg["proveedor"] == "ollama":
        url = _url_generar(cfg["base_url"])
        respuesta = requests.post(
            url,
            json={"model": modelo, "prompt": prompt, "stream": False, "keep_alive": "5m"},
            timeout=timeout,
        )
        respuesta.raise_for_status()
        return respuesta.json().get("response", "Sin respuesta.")

    if not cfg["modelo_externo"]:
        raise ValueError("Configura el modelo externo en Ajustes IA")
    url = _url_chat(cfg["base_url"])
    cabeceras = {"Content-Type": "application/json"}
    if cfg["api_key"]:
        cabeceras["Authorization"] = "Bearer " + cfg["api_key"]
    cuerpo = {
        "model": cfg["modelo_externo"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    respuesta = requests.post(url, json=cuerpo, headers=cabeceras, timeout=timeout)
    respuesta.raise_for_status()
    datos = respuesta.json()
    return datos["choices"][0]["message"]["content"]


def generar_stream(prompt, modelo, timeout=180):
    cfg = ajustes.cargar()
    if cfg["proveedor"] == "ollama":
        url = _url_generar(cfg["base_url"])
        with requests.post(
            url,
            json={"model": modelo, "prompt": prompt, "stream": True, "keep_alive": "5m"},
            stream=True,
            timeout=timeout,
        ) as respuesta:
            respuesta.raise_for_status()
            for linea in _lineas(respuesta):
                try:
                    dato = json.loads(linea)
                except ValueError:
                    continue
                fragmento = dato.get("response") or ""
                if fragmento:
                    yield fragmento
                if dato.get("done"):
                    return
        return

    if not cfg["modelo_externo"]:
        raise ValueError("Configura el modelo externo en Ajustes IA")
    url = _url_chat(cfg["base_url"])
    cabeceras = {"Content-Type": "application/json"}
    if cfg["api_key"]:
        cabeceras["Authorization"] = "Bearer " + cfg["api_key"]
    with requests.post(
        url,
        json={
            "model": cfg["modelo_externo"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "stream": True,
        },
        headers=cabeceras,
        stream=True,
        timeout=timeout,
    ) as respuesta:
        respuesta.raise_for_status()
        for linea in _lineas(respuesta):
            if not linea.startswith("data:"):
                continue
            carga = linea[5:].strip()
            if carga == "[DONE]":
                return
            try:
                dato = json.loads(carga)
            except ValueError:
                continue
            if dato.get("error"):
                raise ValueError(str(dato["error"]))
            opciones = dato.get("choices") or []
            if not opciones:
                continue
            fragmento = (opciones[0].get("delta") or {}).get("content")
            if fragmento:
                yield fragmento


def generar_json(prompt, modelo, esquema, timeout=120):
    cfg = ajustes.cargar()
    if cfg["proveedor"] != "ollama":
        return None
    url = _url_generar(cfg["base_url"])
    respuesta = requests.post(
        url,
        json={
            "model": modelo,
            "prompt": prompt,
            "stream": False,
            "format": esquema,
            "keep_alive": "5m",
            "options": {"temperature": 0.1, "num_predict": 400},
        },
        timeout=timeout,
    )
    respuesta.raise_for_status()
    crudo = respuesta.json().get("response", "")
    return json.loads(crudo)


def descripcion():
    cfg = ajustes.cargar()
    if cfg["proveedor"] == "ollama":
        return "Ollama (%s)" % cfg["base_url"]
    modelo = cfg["modelo_externo"] or "modelo por defecto"
    return "OpenAI-compatible (%s, %s)" % (cfg["base_url"], modelo)
