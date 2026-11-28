import base64
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

def descargar_imagen_base64(url):
    try:
        if not url or not url.startswith("http"):
            return ""
        resp = requests.get(url, headers=HEADERS, timeout=7)
        if resp.status_code == 200 and 3000 < len(resp.content) < 3_000_000:
            partes_tipo = resp.headers.get("Content-Type", "image/jpeg").split(";")
            tipo_mime = partes_tipo[0].strip().lower()
            if not tipo_mime.startswith("image/"):
                tipo_mime = "image/jpeg"
            b64 = base64.b64encode(resp.content).decode("utf-8")
            return f"data:{tipo_mime};base64,{b64}"
    except Exception:
        pass
    return ""

def extraer_texto_e_imagen_pagina(url, limite_caracteres=2200):
    texto = ""
    img_url = ""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=5)
        sopa = BeautifulSoup(resp.text, "html.parser")
        meta_img = sopa.find("meta", property="og:image")
        if meta_img and meta_img.get("content"):
            img_url = meta_img["content"]
        for etiqueta in sopa(["script", "style", "nav", "footer", "header"]):
            etiqueta.decompose()
        texto = " ".join(sopa.stripped_strings)[:limite_caracteres]
    except Exception:
        pass
    return texto, img_url

def buscar_imagen_web(consulta, urls_respaldo=None):
    # Intento 1: Buscador de imagenes
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.images(consulta, max_results=4))
            for r in resultados:
                img_b64 = descargar_imagen_base64(r.get("image", ""))
                if img_b64:
                    return img_b64
    except Exception:
        pass
    # Intento 2: Imagenes principales de los sitios leidos
    if urls_respaldo:
        for u in urls_respaldo:
            img_b64 = descargar_imagen_base64(u)
            if img_b64:
                return img_b64
    return ""

def buscar_en_internet(consulta, max_resultados=3):
    texto_encontrado = ""
    imagenes_candidatas = []
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(consulta, max_results=max_resultados))
            for i, r in enumerate(resultados, 1):
                titulo = r.get("title", "")
                url = r.get("href", "")
                resumen_corto = r.get("body", "")
                contenido_web, img_pag = extraer_texto_e_imagen_pagina(url) if url else ("", "")
                if img_pag:
                    imagenes_candidatas.append(img_pag)
                cuerpo_final = contenido_web if len(contenido_web) > 200 else resumen_corto
                texto_encontrado += f"--- FUENTE {i}: {titulo} ---\n{cuerpo_final}\n\n"
    except Exception:
        pass
    imagen_b64 = buscar_imagen_web(consulta, imagenes_candidatas)
    return texto_encontrado, imagen_b64
