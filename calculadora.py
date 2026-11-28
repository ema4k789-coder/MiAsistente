import math


def _numero(datos, clave, nombre):
    valor = datos.get(clave)
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        raise ValueError("Falta un numero valido en %s." % nombre)
    return valor


def _resultado(nombre, texto):
    return {"nombre": nombre, "texto": texto}


def led(datos):
    vs = _numero(datos, "vs", "Vs")
    vf = _numero(datos, "vf", "Vf")
    r = _numero(datos, "r", "R")
    if r <= 0:
        raise ValueError("La resistencia debe ser mayor que cero.")
    if vs <= vf:
        raise ValueError("Vs debe ser mayor que Vf para que el LED encienda.")
    corriente = (vs - vf) / r
    p_led = vf * corriente
    p_r = (vs - vf) * corriente
    return {
        "formula": "i = (Vs - Vf) / R; P_LED = Vf * i; P_R = (Vs - Vf) * i",
        "resultados": [
            _resultado("Corriente", "%.1f mA" % (corriente * 1000)),
            _resultado("Potencia en el LED", "%d mW" % round(p_led * 1000)),
            _resultado("Potencia en la resistencia", "%d mW" % round(p_r * 1000)),
        ],
    }


def rizado(datos):
    corriente = _numero(datos, "corriente", "corriente de carga")
    capacitancia = _numero(datos, "capacitancia", "capacitancia")
    frecuencia = _numero(datos, "frecuencia", "frecuencia de linea")
    onda = str(datos.get("onda") or "completa").lower()
    if corriente <= 0 or capacitancia <= 0 or frecuencia <= 0:
        raise ValueError("Corriente, capacitancia y frecuencia deben ser positivas.")
    factor = 2.0 if onda.startswith("comp") else 1.0
    vrizado = corriente / (factor * frecuencia * capacitancia)
    return {
        "formula": "Vr = I / (n * f * C), con n = 2 en onda completa y n = 1 en media onda",
        "resultados": [
            _resultado("Tension de rizado", "%.2f V" % vrizado),
            _resultado("Frecuencia del rizado", "%.0f Hz" % (factor * frecuencia)),
            _resultado("Factor usado", "n = %d" % int(factor)),
        ],
    }


def zener(datos):
    vin = _numero(datos, "vin", "Vin")
    vz = _numero(datos, "vz", "Vz")
    iz = _numero(datos, "iz", "Iz")
    il = _numero(datos, "il", "IL")
    if vin <= vz:
        raise ValueError("Vin debe ser mayor que Vz.")
    if iz + il <= 0:
        raise ValueError("La suma de Iz e IL debe ser mayor que cero.")
    r = (vin - vz) / (iz + il)
    p_z = vz * iz
    p_r = (vin - vz) * (iz + il)
    return {
        "formula": "R = (Vin - Vz) / (Iz + IL); P_Z = Vz * Iz; P_R = (Vin - Vz) * (Iz + IL)",
        "resultados": [
            _resultado("Resistencia serie", "%.0f ohm" % r),
            _resultado("Potencia en el zener", "%.1f mW" % (p_z * 1000)),
            _resultado("Potencia en la resistencia", "%.1f mW" % (p_r * 1000)),
        ],
    }


def divisor(datos):
    vin = _numero(datos, "vin", "Vin")
    r1 = _numero(datos, "r1", "R1")
    r2 = _numero(datos, "r2", "R2")
    if r1 <= 0 or r2 <= 0:
        raise ValueError("R1 y R2 deben ser mayores que cero.")
    total = r1 + r2
    vout = vin * r2 / total
    corriente = vin / total
    return {
        "formula": "Vout = Vin * R2 / (R1 + R2); I = Vin / (R1 + R2)",
        "resultados": [
            _resultado("Tension de salida", "%.2f V" % vout),
            _resultado("Corriente por el divisor", "%.3f mA" % (corriente * 1000)),
            _resultado("Resistencia total", "%.1f kOhm" % (total / 1000.0)),
        ],
    }


def tau(datos):
    r = _numero(datos, "r", "R")
    c = _numero(datos, "c", "C")
    if r <= 0 or c <= 0:
        raise ValueError("R y C deben ser mayores que cero.")
    constante = r * c
    frecuencia = 1.0 / (2 * math.pi * constante)
    return {
        "formula": "tau = R * C; fc = 1 / (2 * pi * tau)",
        "resultados": [
            _resultado("Constante de tiempo", "%.3f s" % constante),
            _resultado("Frecuencia de corte", "%.2f Hz" % frecuencia),
            _resultado("Tiempo de carga a 63 por ciento", "%.3f s" % constante),
        ],
    }


def lm317(datos):
    r1 = _numero(datos, "r1", "R1")
    r2 = _numero(datos, "r2", "R2")
    if r1 <= 0 or r2 < 0:
        raise ValueError("R1 debe ser mayor que cero y R2 no puede ser negativa.")
    vout = 1.25 * (1 + r2 / r1)
    return {
        "formula": "Vout = 1.25 V * (1 + R2 / R1)",
        "resultados": [
            _resultado("Tension de salida", "%.2f V" % vout),
            _resultado("Caida en R1", "1.25 V fijos"),
            _resultado("Nota", "Vout debe quedar al menos 2 V por debajo de Vin"),
        ],
    }


CALCULOS = {
    "led": led,
    "rizado": rizado,
    "zener": zener,
    "divisor": divisor,
    "tau": tau,
    "lm317": lm317,
}


def calcular(tipo, datos):
    funcion = CALCULOS.get((tipo or "").strip().lower())
    if not funcion:
        return {"ok": False, "error": "Calculo desconocido: %s." % (tipo or "")}
    try:
        resultado = funcion(datos or {})
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    resultado["ok"] = True
    resultado["tipo"] = tipo
    return resultado
