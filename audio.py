import re
import threading
import unicodedata

import pyttsx3

_candado = threading.Lock()
_motor = None
_hilo_actual = None
_detener = False

_CODIGOS_IDIOMA = {
    "espanol": "es", "ingles": "en", "portugues": "pt", "frances": "fr",
    "italiano": "it", "catalan": "ca", "gallego": "gl", "rumano": "ro",
    "aleman": "de", "ruso": "ru", "griego": "el", "arabe": "ar",
    "chino mandarin": "zh", "japones": "ja", "coreano": "ko",
}


def _codigo_idioma(idioma):
    texto = unicodedata.normalize("NFD", (idioma or "").strip().lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return _CODIGOS_IDIOMA.get(texto, "")


def _lenguaje_de_voz(voz):
    idiomas = getattr(voz, "languages", None) or []
    if idiomas:
        primero = idiomas[0]
        if isinstance(primero, bytes):
            primero = primero.decode("utf-8", "ignore")
        return str(primero).split("-")[0].lower()
    identificador = (getattr(voz, "id", "") or "").lower()
    for marca in ("es-es", "es_es", "en-us", "en_us", "en-gb", "es-", "en-"):
        if marca in identificador:
            return marca.split("-")[0].split("_")[0]
    return ""


def elegir_voz(idioma=""):
    codigo = _codigo_idioma(idioma)
    seleccion = {"idioma": idioma, "codigo": codigo, "voz": "", "voz_id": "",
                 "coincide": True, "disponibles": []}
    try:
        motor = pyttsx3.init()
        voces = motor.getProperty("voices") or []
    except Exception:
        return seleccion
    try:
        seleccion["disponibles"] = [v.name for v in voces]
        candidata = None
        for voz in voces:
            if codigo and _lenguaje_de_voz(voz) == codigo:
                candidata = voz
                break
        if candidata is None:
            for voz in voces:
                nombre = (voz.name or "").lower()
                if "spanish" in nombre or "es-es" in (voz.id or "").lower():
                    candidata = voz
                    break
        if candidata is None and voces:
            candidata = voces[0]
        if candidata is not None:
            seleccion["voz"] = candidata.name
            seleccion["voz_id"] = candidata.id
            seleccion["coincide"] = (not codigo) or _lenguaje_de_voz(candidata) == codigo
    finally:
        motor = None
    return seleccion


def _limpiar_para_voz(texto):
    if not texto:
        return ""
    # Quitar bloques de codigo ```...```
    texto = re.sub(r"```[\s\S]*?```", " [bloque de codigo omitido] ", texto)
    # Quitar codigo en linea `...`
    texto = re.sub(r"`([^`]+)`", r"\1", texto)
    # Quitar URLs
    texto = re.sub(r"https?://\S+", "", texto)
    # Quitar corchetes de fuentes como [1], [2]
    texto = re.sub(r"\[\d+\]", "", texto)
    # Quitar sintaxis markdown de titulos y listas
    texto = re.sub(r"[#*_~>|]", " ", texto)
    # Espacios multiples
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto[:2500]


def _reproducir_hilo(texto_limpio, voz_id="", lento=False):
    global _motor, _detener
    with _candado:
        try:
            motor = pyttsx3.init()
            motor.setProperty("rate", 110 if lento else 165)
            if voz_id:
                try:
                    motor.setProperty("voice", voz_id)
                except Exception:
                    pass
            else:
                try:
                    voces = motor.getProperty("voices")
                    for voz in voces:
                        if "spanish" in voz.name.lower() or "es" in voz.id.lower() or "sabina" in voz.name.lower() or "helena" in voz.name.lower():
                            motor.setProperty("voice", voz.id)
                            break
                except Exception:
                    pass
            _motor = motor
            _detener = False
        except Exception:
            return

    try:
        motor.say(texto_limpio)
        motor.runAndWait()
    except Exception:
        pass
    finally:
        with _candado:
            _motor = None


def hablar(texto, idioma="", lento=False, voz_id=""):
    global _hilo_actual, _detener
    detener()
    texto_limpio = _limpiar_para_voz(texto)
    if not texto_limpio:
        return False
    _hilo_actual = threading.Thread(
        target=_reproducir_hilo, args=(texto_limpio, voz_id, bool(lento)), daemon=True
    )
    _hilo_actual.start()
    return True


def detener():
    global _motor
    with _candado:
        if _motor:
            try:
                _motor.stop()
            except Exception:
                pass
            _motor = None
