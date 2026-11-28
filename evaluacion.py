# -*- coding: utf-8 -*-
"""Evaluacion final con puntaje: banco fijo por area, corregido en la app."""
import datetime
import random

import autonomia
import perfil

BANCO = {
    "idiomas": [
        {"id": "idiomas-1", "pregunta": "En ingles, ¿cual es el pasado simple de «go»?",
         "opciones": ["goed", "went", "gone", "going"], "correcta": 1,
         "explicacion": "«go» es irregular: go - went - gone."},
        {"id": "idiomas-2", "pregunta": "¿Que es un falso amigo?",
         "opciones": ["Una palabra igual en dos idiomas con el mismo significado",
                      "Una palabra parecida en dos idiomas con significado distinto",
                      "Un error de ortografia", "Una expresion coloquial"], "correcta": 1,
         "explicacion": "El falso amigo se parece a una palabra del otro idioma pero significa otra cosa."},
        {"id": "idiomas-3", "pregunta": "¿Como se llama el marco de niveles A1 a C2 para lenguas?",
         "opciones": ["TOEFL", "MCER (Marco Comun Europeo de Referencia)", "IELTS", "DELE"], "correcta": 1,
         "explicacion": "El MCER define los niveles A1, A2, B1, B2, C1 y C2."},
        {"id": "idiomas-4", "pregunta": "En portugues, ¿que significa «nao»?",
         "opciones": ["si", "no", "nunca", "tal vez"], "correcta": 1,
         "explicacion": "«nao» es la negacion basica en portugues."},
        {"id": "idiomas-5", "pregunta": "En frances, ¿que articulo acompana a «maison» (casa)?",
         "opciones": ["le", "la", "les", "un"], "correcta": 1,
         "explicacion": "«maison» es femenino: la maison."},
    ],
    "electronica": [
        {"id": "electronica-1", "pregunta": "LED de 5 V con Vf 2 V y R 220 ohm: ¿que corriente circula?",
         "opciones": ["9.1 mA", "13.6 mA", "22.7 mA", "3.0 mA"], "correcta": 1,
         "explicacion": "I = (5 - 2) / 220 = 13.6 mA."},
        {"id": "electronica-2", "pregunta": "¿Cual es la ley de Ohm?",
         "opciones": ["V = I / R", "V = I * R", "R = V * I", "I = V * R"], "correcta": 1,
         "explicacion": "La tension es corriente por resistencia: V = I * R."},
        {"id": "electronica-3", "pregunta": "¿Como se calcula la potencia en la resistencia de un LED?",
         "opciones": ["P = Vf * I", "P = I^2 * R", "P = V / R", "P = R / I"], "correcta": 1,
         "explicacion": "En la resistencia P = I^2 * R; en el LED P = Vf * I."},
        {"id": "electronica-4", "pregunta": "R = 1 kohm y C = 10 uF: ¿cuanto vale tau?",
         "opciones": ["1 ms", "10 ms", "100 ms", "1 s"], "correcta": 1,
         "explicacion": "tau = R * C = 1000 * 0.000010 = 0.01 s = 10 ms."},
        {"id": "electronica-5", "pregunta": "¿Que tension mantiene un diodo zener en polarizacion inversa?",
         "opciones": ["0.7 V", "Vf", "Vz (tension de ruptura)", "5 V siempre"], "correcta": 2,
         "explicacion": "El zener regula cerca de su tension de ruptura Vz."},
    ],
    "programacion": [
        {"id": "programacion-1", "pregunta": "¿Que devuelve sum([1, 2, 3])?",
         "opciones": ["3", "6", "123", "Error"], "correcta": 1,
         "explicacion": "sum recorre la lista y acumula: 1 + 2 + 3 = 6."},
        {"id": "programacion-2", "pregunta": "¿Cual es la complejidad de la busqueda binaria?",
         "opciones": ["O(n)", "O(n^2)", "O(log n)", "O(1)"], "correcta": 2,
         "explicacion": "Cada paso descarta la mitad de los elementos: O(log n)."},
        {"id": "programacion-3", "pregunta": "¿Que devuelve len('hola')?",
         "opciones": ["3", "4", "5", "Error"], "correcta": 1,
         "explicacion": "La cadena tiene cuatro caracteres."},
        {"id": "programacion-4", "pregunta": "¿Que estructura guarda pares clave-valor?",
         "opciones": ["lista", "tupla", "diccionario", "conjunto"], "correcta": 2,
         "explicacion": "El diccionario asocia cada clave con un valor."},
        {"id": "programacion-5", "pregunta": "¿Cuanto vale 7 // 2 en Python 3?",
         "opciones": ["3.5", "3", "4", "1"], "correcta": 1,
         "explicacion": "// es division entera: 7 // 2 = 3."},
    ],
    "musica": [
        {"id": "musica-1", "pregunta": "En afinacion estandar del bajo (E-A-D-G), ¿que nota tiene la tercera cuerda desde la mas grave?",
         "opciones": ["A1", "D2", "G2", "E1"], "correcta": 1,
         "explicacion": "La tercera cuerda del bajo estandar es D2 (73.42 Hz)."},
        {"id": "musica-2", "pregunta": "El compas 6/8 es...",
         "opciones": ["simple de tres pulsos", "compuesto de dos pulsos con puntillo",
                      "compuesto de tres pulsos", "simple de dos pulsos"], "correcta": 1,
         "explicacion": "6/8 agrupa dos pulsos de negra con puntillo (acentos en 1 y 4)."},
        {"id": "musica-3", "pregunta": "La cadencia V-I se llama...",
         "opciones": ["plagal", "autentica", "rota", "semicadencia"], "correcta": 1,
         "explicacion": "V-I es la cadencia autentica, el cierre mas firme."},
        {"id": "musica-4", "pregunta": "¿A que frecuencia se afina A1 en el bajo?",
         "opciones": ["41.20 Hz", "55.00 Hz", "73.42 Hz", "98.00 Hz"], "correcta": 1,
         "explicacion": "A1 se afina en 55.00 Hz; E1 en 41.20 Hz y D2 en 73.42 Hz."},
        {"id": "musica-5", "pregunta": "Doce semitonos equivalen a...",
         "opciones": ["una quinta", "una octava", "una cuarta", "una sexta"], "correcta": 1,
         "explicacion": "La octava son doce semitonos."},
    ],
    "combinada": [
        {"id": "combinada-1", "pregunta": "¿Que protocolo conecta sintetizadores, teclados y computadoras?",
         "opciones": ["USB audio", "MIDI", "I2S", "SPI"], "correcta": 1,
         "explicacion": "MIDI transporta notas y control entre instrumentos y programas."},
        {"id": "combinada-2", "pregunta": "¿Que periferico del ESP32 entrega audio digital de calidad?",
         "opciones": ["ADC", "I2S con DAC", "UART", "GPIO analogico"], "correcta": 1,
         "explicacion": "I2S con DAC externo o interno permite audio de calidad."},
        {"id": "combinada-3", "pregunta": "En el repaso espaciado de este asistente, el primer repaso llega a los...",
         "opciones": ["2 dias", "7 dias", "30 dias", "3 dias"], "correcta": 0,
         "explicacion": "La cola de estudio agenda repasos a 2 dias, 1 semana y 1 mes."},
        {"id": "combinada-4", "pregunta": "La constante tau = R*C pertenece a...",
         "opciones": ["idiomas", "electronica", "musica", "programacion"], "correcta": 1,
         "explicacion": "tau es la constante de tiempo de un circuito RC."},
        {"id": "combinada-5", "pregunta": "¿Que lenguaje usa este asistente para automatizar MIDI y datos?",
         "opciones": ["JavaScript", "Python", "C#", "PHP"], "correcta": 1,
         "explicacion": "Los puentes de la base combinada usan Python."},
    ],
}
AREAS = tuple(BANCO)


def _area(area):
    area = str(area or "").strip().lower()
    return area if area in BANCO else "idiomas"


def preguntas(area, cantidad=4):
    area = _area(area)
    items = BANCO[area]
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        cantidad = 4
    cantidad = max(1, min(cantidad, len(items)))
    seleccion = random.sample(items, cantidad)
    return {
        "area": area,
        "preguntas": [
            {"id": q["id"], "pregunta": q["pregunta"], "opciones": list(q["opciones"])}
            for q in seleccion
        ],
    }


def corregir(area, respuestas, ruta=None):
    area = _area(area)
    por_id = {q["id"]: q for q in BANCO[area]}
    if isinstance(respuestas, dict):
        pares = list(respuestas.items())
    else:
        pares = [
            (item.get("id"), item.get("opcion"))
            for item in respuestas or []
            if isinstance(item, dict)
        ]
    detalle = []
    errores = []
    aciertos = 0
    for qid, opcion in pares:
        q = por_id.get(qid)
        try:
            elegida = int(opcion)
        except (TypeError, ValueError):
            elegida = -1
        if not q or not 0 <= elegida < len(q["opciones"]):
            continue
        bien = elegida == q["correcta"]
        if bien:
            aciertos += 1
        else:
            errores.append(q["explicacion"])
        detalle.append({
            "id": qid,
            "pregunta": q["pregunta"],
            "elegida": q["opciones"][elegida],
            "correcta": q["opciones"][q["correcta"]],
            "ok": bien,
            "explicacion": q["explicacion"],
        })
    total = len(detalle)
    if not total:
        return {"ok": False, "error": "No hay respuestas validas para corregir."}
    puntaje = int(round(aciertos * 100.0 / total))
    actual = perfil.obtener(area)
    evaluaciones = actual.get("evaluaciones") or []
    evaluaciones.append({
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "puntaje": puntaje,
        "aciertos": aciertos,
        "total": total,
    })
    cambios = {"evaluaciones": evaluaciones[-20:]}
    if errores:
        cambios["errores"] = (actual.get("errores") or []) + errores
    perfil.actualizar(area, cambios, forzar=True)
    autonomia.registrar_tarea(
        "evaluacion", "%s: %d%% (%d/%d)" % (area, puntaje, aciertos, total), ruta
    )
    return {
        "ok": True,
        "area": area,
        "aciertos": aciertos,
        "total": total,
        "puntaje": puntaje,
        "detalle": detalle,
    }
