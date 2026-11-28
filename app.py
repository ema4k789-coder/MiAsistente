import os
import sys
import json
import re
import time
import unicodedata
import base64
import threading
import webview

import memoria
import investigador
import biblioteca
import ajustes
import autonomia
import proveedores
import servidor
import audio
import perfil
import ejercicios
import pronunciacion
import ejecutor
import calculadora
import evaluacion

ARCHIVO_PERFIL = "perfil_avatar.json"

REGLAS_FORMATO_RESPUESTA = (
    "\n\nREGLAS DE FORMATO Y GRAFICOS:\n"
    "- Usa subtitulos ## y tablas markdown (| criterio | A | B |) para comparar datos.\n"
    "- Usa listas numeradas para procedimientos.\n"
    "- Diagramas: UN solo bloque ```mermaid valido y simple (maximo 12 nodos).\n"
    "- Tipos de diagrama validos: flowchart TD/LR, sequenceDiagram, stateDiagram-v2, pie, timeline, mindmap, xychart-beta.\n"
    "- En etiquetas con parentesis, comas o dos puntos, encerra el texto entre comillas: A[\"Entrada (12 V)\"].\n"
    "- IDs de nodo sin espacios, acentos ni simbolos; no uses HTML dentro del diagrama.\n"
    "- Para valores numericos compara con tabla y opcionalmente un xychart-beta con barras o lineas.\n"
    "- Para senales, transitorios RC, curvas V-I o mediciones usa un bloque ```datos con JSON exacto, sin comentarios ni texto extra.\n"
    "- Formatos de ```datos (un objeto JSON por bloque):\n"
    "  {\"tipo\":\"senoidal\",\"titulo\":\"Red 220 V\",\"amplitud\":311,\"frecuencia\":50,\"ciclos\":2,\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"pwm\",\"titulo\":\"PWM 50%\",\"amplitud\":5,\"frecuencia\":1000,\"duty\":50,\"ciclos\":3,\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"rc\",\"titulo\":\"Carga RC\",\"amplitud\":5,\"tau_ms\":10,\"duracion_ms\":50,\"modo\":\"carga\",\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"barras\",\"titulo\":\"Consumo\",\"categorias\":[\"Audio\",\"Video\",\"Datos\"],\"valores\":[40,35,25],\"unidad\":\"W\"}\n"
    "  {\"tipo\":\"lineas\",\"titulo\":\"Curva V-I\",\"unidadX\":\"V\",\"unidadY\":\"A\",\"series\":[{\"nombre\":\"1N4148\",\"puntos\":[[0,0],[0.6,0.001],[0.7,0.01],[0.8,0.1]]}]}\n"
    "  {\"tipo\":\"rectificador\",\"titulo\":\"Media onda\",\"amplitud\":311,\"frecuencia\":50,\"ciclos\":2,\"modo\":\"media_onda\",\"caida\":0.7,\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"rectificador\",\"titulo\":\"Onda completa filtrada\",\"amplitud\":17,\"frecuencia\":50,\"ciclos\":3,\"modo\":\"onda_completa\",\"caida\":1.4,\"filtro_ms\":20,\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"zener\",\"titulo\":\"Regulador 5.1 V\",\"amplitud\":12,\"frecuencia\":50,\"ciclos\":2,\"vz\":5.1,\"unidad\":\"V\"}\n"
    "  {\"tipo\":\"recortador\",\"titulo\":\"Proteccion a 2 V\",\"amplitud\":5,\"frecuencia\":1000,\"ciclos\":3,\"limite_superior\":2.7,\"limite_inferior\":-0.7,\"unidad\":\"V\"}\n"
    "- Usa solo esos campos. No uses ```datos si no hay numeros; en circuitos usa mermaid con etiquetas y valores (R1 1k, C1 100uF).\n"
    "- Ejemplo de grafico de categorias:\n"
    "  xychart-beta\n"
    "  title \"Consumo\"\n"
    "  x-axis [A, B, C]\n"
    "  y-axis \"vatios\" 0 --> 100\n"
    "  bar [20, 55, 80]\n"
    "- Ejemplo de torta:\n"
    "  pie title \"Distribucion\"\n"
    "  \"Audio\" : 40\n"
    "  \"Video\" : 35\n"
    "  \"Datos\" : 25\n"
)

MAPA_CONOCIMIENTO = {
    "electronica": (
        "leyes de Ohm y Kirchhoff; resistencias y valores comerciales; capacitores, inductores y transitorios RC/RL; "
        "diodos, BJT y MOSFET; amplificadores operacionales; fuentes y reguladores; PWM; digital y microcontroladores ESP32/Arduino; "
        "I2C/SPI/UART; potencia; audio; instrumentacion; seguridad electrica"
    ),
    "programacion": (
        "Python, SQLite, estructuras de datos, algoritmos y Big O, POO, APIs, testing, concurrencia, patrones y seguridad"
    ),
    "idiomas": (
        "fonetica, gramatica, familias linguisticas, falsos amigos, pragmatica, niveles CEFR y practica espaciada"
    ),
    "musica": (
        "teoria, armonia, escalas, acordes, ritmo, acustica, sintesis, produccion y audio"
    ),
    "combinada": (
        "conexiones entre electronica, programacion, musica e idiomas, con ejemplos interdisciplinarios"
    ),
}

SUFIJOS_FORMATO = {
    "explicar": "\n\nTIPO DE RESPUESTA: explicacion progresiva (que es, como funciona, ejemplo, errores comunes).",
    "comparar": "\n\nTIPO DE RESPUESTA: comparacion. Empeza con una tabla markdown de 3 a 5 criterios y cerra con 3 conclusiones.",
    "pasos": "\n\nTIPO DE RESPUESTA: procedimiento. Usa lista numerada y un diagrama flowchart del proceso.",
    "diagrama": "\n\nTIPO DE RESPUESTA: visual. Empeza con el diagrama mermaid y debajo explica en 5 puntos breves.",
    "grafico": "\n\nTIPO DE RESPUESTA: datos. Incluye una tabla y un bloque ```datos (senal o curva) o xychart-beta (categorias) con los valores principales.",
    "codigo": "\n\nTIPO DE RESPUESTA: codigo. Incluye bloque de codigo, ejemplo de uso y complejidad Big O.",
}

CONTRATO_CONSULTA = (
    "\n\nCONTRATO DE CONSULTA COMPLETA (obligatorio):\n"
    "1. Empieza con la respuesta directa en 2 a 4 frases, antes de cualquier titulo, tabla o diagrama.\n"
    "2. Desarrolla con numeros y unidades, una tabla o codigo completo, segun corresponda.\n"
    "3. Agrega un visual (diagrama mermaid, bloque ```datos o tabla) solo cuando aporte claridad.\n"
    "4. No afirmes haber ejecutado ni verificado algo: la app verifica y agrega el resultado al final.\n"
    "5. Declara supuestos y limites en una seccion breve.\n"
    "6. Cita fuentes [n] del contexto de biblioteca cuando uses su contenido.\n"
    "7. Cierra con un siguiente paso concreto para el usuario."
)

REGLAS_GUARANI = (
    "\n\nREGLAS PARA GUARANÍ (avañe'ẽ paraguayo):\n"
    "- El guaraní es de la familia tupí-guaraní, no es lengua romance.\n"
    "- Ortografía paraguaya: vocales nasales (ã, ẽ, ĩ, õ, ũ, ỹ), ñ y puso ('); no las reemplaces.\n"
    "- Usá vocabulario del contexto; si falta una palabra, escribí \"no verificado\" y no la inventes.\n"
    "- Aclará si un ejemplo es jopara; el mbyá y el correntino no son avañe'ẽ paraguayo.\n"
    "- Sin niveles CEFR: principiante, intermedio o avanzado."
)

CONOCIMIENTO_GUARANI = (
    "\n\nCONOCIMIENTO ESPERADO (GUARANÍ):\n"
    "- Empezá con la respuesta directa, sin preambulos ni frases como \"Entendido\".\n"
    "- Gramatica aglutinante, posesion con prefijos, negacion nda-...-i, preguntas con -pa.\n"
    "- El contacto con el espanol produce jopara; aclaralo cuando aparezca.\n"
    "- Usa solo vocabulario de la biblioteca.\n"
    "- Cierra con una seccion breve \"Supuestos y limites\".\n"
    "- No hay voz de guaraní instalada: no sugieras escuchar audio."
)

LIMITES_GUARANI = (
    "\n\n## Supuestos y límites (guaraní)\n"
    "- Variedad: guaraní paraguayo estándar (avañe'ẽ); el mbyá, el correntino y el jopara quedan fuera.\n"
    "- Sin voz de guaraní instalada: la pronunciación se guía con la fonética escrita.\n"
    "- Vocabulario y gramática limitados a la biblioteca; un dato ausente queda como \"no verificado\"."
)

REGLAS_ELECTRONICA = (
    "\n\nREGLAS DE FORMATO (ELECTRONICA):\n"
    "- Subtitulos ## cortos; tablas markdown solo para comparar.\n"
    "- Formulas con unidades y calculo paso a paso.\n"
    "- Circuito: un bloque ```mermaid (flowchart LR) con etiquetas y valores, por ejemplo R1[\"1k\"] --> C1[\"100 uF\"].\n"
    "- Si piden diagrama, diseno o circuito, incluye ese bloque mermaid del circuito completo con valores.\n"
    "- Mapa conceptual: un bloque ```mermaid mindmap con raiz((Tema)) y ramas simples, sin parentesis ni comas en las etiquetas.\n"
    "- Senales: bloque ```datos con JSON exacto. Tipos: senoidal {amplitud,frecuencia,ciclos}, "
    "pwm {amplitud,frecuencia,duty,ciclos}, rc {amplitud,tau_ms,duracion_ms,modo:carga|descarga}, "
    "rectificador {amplitud,frecuencia,ciclos,modo:media_onda|onda_completa,caida,filtro_ms}, "
    "zener {amplitud,frecuencia,ciclos,vz}, recortador {amplitud,frecuencia,ciclos,limite_superior,limite_inferior}, "
    "lineas {series:[{nombre,puntos:[[x,y]]}]}. Incluye titulo y unidad.\n"
    "- Ejemplo: {\"tipo\":\"rectificador\",\"titulo\":\"Media onda\",\"amplitud\":17,\"frecuencia\":50,\"ciclos\":2,\"modo\":\"media_onda\",\"caida\":0.7,\"unidad\":\"V\"}\n"
    "- No uses ```datos sin numeros.\n"
    "- Empieza con la respuesta directa; nunca empieces con un diagrama.\n"
    "- No escribas rutas de archivos ni secciones de Referencias o Conocimiento Esperado; las fuentes se agregan al final."
)

GUIA_ELECTRONICA = (
    "Eres un especialista en electronica analogica, digital, audio y microcontroladores. Responde en espanol claro y breve.\n"
    "Terminologia obligatoria: anodo (A, positivo), catodo (K, negativo), Vf (tension umbral), Vz (tension de ruptura del Zener), "
    "PIV (tension inversa de pico), rizado, ciclo de trabajo (duty), tau = R*C. "
    "Recortador = circuito que limita picos de tension; sujetador (clamp) = circuito que desplaza el nivel DC; no son herramientas.\n"
    "Con diodos y LEDs siempre resta Vf: I = (Vfuente - Vf) / R; nunca uses I = V/R con un diodo. "
    "Potencia: P_LED = Vf * I (no I^2*R); P_R = I^2 * R. "
    "Ejemplo: LED 5 V, Vf 2 V, R 220 ohm: I = (5-2)/220 = 13.6 mA; P_LED = 2*0.0136 = 27 mW; P_R = 0.0136^2*220 = 41 mW.\n"
    "Estructura:\n"
    "1. Respuesta directa (2-4 frases), siempre primero, antes de cualquier diagrama o mapa.\n"
    "2. Calculo paso a paso: formula, sustitucion con unidades y resultado; verifica la aritmetica.\n"
    "3. Circuito o grafico solo si aporta (mermaid simple o bloque ```datos); si piden diagrama, diseno o mapa conceptual, incluilo siempre.\n"
    "4. Puntos criticos (1-3).\n"
    "No repitas la pregunta. Si un dato es incierto, aclaralo.\n"
    "Si la pregunta es un concepto general, no introduzcas tensiones ni circuitos de ejemplo que no correspondan.\n"
)

SENALES_ELECTRONICA = {
    "media_onda": '{"tipo":"rectificador","titulo":"Media onda: 12 V AC (17 V pico)","amplitud":17,"frecuencia":50,"ciclos":2,"modo":"media_onda","caida":0.7,"unidad":"V"}',
    "onda_completa": '{"tipo":"rectificador","titulo":"Onda completa en puente + filtro 1000 uF","amplitud":17,"frecuencia":50,"ciclos":3,"modo":"onda_completa","caida":1.4,"filtro_ms":20,"unidad":"V"}',
    "zener": '{"tipo":"zener","titulo":"Regulador zener 5.1 V (entrada 12 V pico)","amplitud":12,"frecuencia":50,"ciclos":2,"vz":5.1,"unidad":"V"}',
    "recortador": '{"tipo":"recortador","titulo":"Recortador -0.7 / +2.7 V","amplitud":5,"frecuencia":1000,"ciclos":3,"limite_superior":2.7,"limite_inferior":-0.7,"unidad":"V"}',
    "led": '{"tipo":"lineas","titulo":"Curva V-I de un LED rojo","unidadX":"V","unidadY":"mA","series":[{"nombre":"LED","puntos":[[1.4,0],[1.5,0.05],[1.6,0.3],[1.7,1],[1.8,4],[1.9,10],[2,20]]}]}',
    "rc_carga": '{"tipo":"rc","titulo":"Carga RC (tau = 10 ms)","amplitud":5,"tau_ms":10,"duracion_ms":50,"modo":"carga","unidad":"V"}',
    "rc_descarga": '{"tipo":"rc","titulo":"Descarga RC (tau = 10 ms)","amplitud":5,"tau_ms":10,"duracion_ms":50,"modo":"descarga","unidad":"V"}',
    "pwm": '{"tipo":"pwm","titulo":"PWM 50% a 1 kHz","amplitud":5,"frecuencia":1000,"duty":50,"ciclos":3,"unidad":"V"}',
}

ESQUEMA_GRAFICOS = {
    "type": "object",
    "properties": {
        "graficos": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["senoidal", "pwm", "rc", "rectificador", "zener", "recortador"]},
                    "titulo": {"type": "string"},
                    "amplitud": {"type": "number"},
                    "frecuencia": {"type": "number"},
                    "ciclos": {"type": "number"},
                    "modo": {"type": "string"},
                    "caida": {"type": "number"},
                    "filtro_ms": {"type": "number"},
                    "vz": {"type": "number"},
                    "duty": {"type": "number"},
                    "tau_ms": {"type": "number"},
                    "duracion_ms": {"type": "number"},
                    "limite_superior": {"type": "number"},
                    "limite_inferior": {"type": "number"},
                    "unidad": {"type": "string"},
                },
                "required": ["tipo", "titulo"],
            },
        },
    },
    "required": ["graficos"],
}

_CAMPOS_POR_TIPO = {
    "senoidal": ("amplitud", "frecuencia", "ciclos", "unidad"),
    "pwm": ("amplitud", "frecuencia", "duty", "ciclos", "unidad"),
    "rc": ("amplitud", "tau_ms", "duracion_ms", "modo", "unidad"),
    "rectificador": ("amplitud", "frecuencia", "ciclos", "modo", "caida", "filtro_ms", "unidad"),
    "zener": ("amplitud", "frecuencia", "ciclos", "vz", "unidad"),
    "recortador": ("amplitud", "frecuencia", "ciclos", "limite_superior", "limite_inferior", "unidad"),
}


def _spec_valida(spec):
    tipo = str(spec.get("tipo", "")).lower()
    if tipo not in _CAMPOS_POR_TIPO:
        return None
    limpio = {"tipo": tipo, "titulo": str(spec.get("titulo") or tipo)[:80]}
    for campo in _CAMPOS_POR_TIPO[tipo]:
        if campo == "unidad":
            limpio[campo] = str(spec.get("unidad") or "V")[:8]
        elif campo == "modo":
            modo = str(spec.get("modo") or "").lower()
            if tipo == "rectificador":
                limpio[campo] = "onda_completa" if ("completa" in modo or "puente" in modo) else "media_onda"
            else:
                limpio[campo] = "descarga" if "descarga" in modo else "carga"
        else:
            valor = spec.get(campo)
            if valor is None:
                continue
            try:
                numero = float(valor)
            except (TypeError, ValueError):
                continue
            if numero != numero or numero in (float("inf"), float("-inf")):
                continue
            limpio[campo] = round(numero, 4)
    por_defecto = {
        "senoidal": {"amplitud": 5, "frecuencia": 50, "ciclos": 2},
        "pwm": {"amplitud": 5, "frecuencia": 1000, "duty": 50, "ciclos": 3},
        "rc": {"amplitud": 5, "tau_ms": 10, "duracion_ms": 50},
        "rectificador": {"amplitud": 17, "frecuencia": 50, "ciclos": 2, "caida": 0.7},
        "zener": {"amplitud": 12, "frecuencia": 50, "ciclos": 2, "vz": 5.1},
        "recortador": {"amplitud": 5, "frecuencia": 1000, "ciclos": 3, "limite_superior": 2.7, "limite_inferior": -0.7},
    }
    for campo, valor in por_defecto[tipo].items():
        limpio.setdefault(campo, valor)
    return limpio


def _bloques_datos(specs):
    bloques = []
    for spec in specs:
        texto = spec if isinstance(spec, str) else json.dumps(spec, ensure_ascii=False, separators=(",", ":"))
        bloques.append("```datos\n%s\n```" % texto)
    return "\n\n".join(bloques)


def _graficos_por_modelo(modelo, pregunta, respuesta):
    """Segunda pasada con salida estructurada: el 3B no siempre produce los
    bloques ```datos en la respuesta larga, pero sí suele completar un JSON
    corto y restringido por esquema."""
    prompt = (
        "Sos un extractor de datos para graficos de electronica.\n"
        "De la consulta y la respuesta, elegi hasta 3 graficos de senal tipicos "
        "y numericamente coherentes que ayuden a explicarla.\n"
        "Usa valores reales (red de 220 V rms = 311 V de pico, 50 Hz). No agregues campos.\n\n"
        "Tipos disponibles:\n"
        "- senoidal: amplitud, frecuencia, ciclos.\n"
        "- pwm: amplitud, frecuencia, duty (0-100), ciclos.\n"
        "- rc: amplitud en V, tau_ms en milisegundos (0.1 s son 100 ms), duracion_ms en milisegundos, modo (carga o descarga).\n"
        "- rectificador: amplitud, frecuencia, ciclos, modo (media_onda u onda_completa), caida, filtro_ms opcional.\n"
        "- zener: amplitud, frecuencia, ciclos, vz.\n"
        "- recortador: amplitud, frecuencia, ciclos, limite_superior, limite_inferior.\n\n"
        "Consulta: %s\n\nRespuesta (extracto): %s\n\n"
        "Si no corresponde, devolve una lista vacia de graficos."
    ) % (pregunta, (respuesta or "")[:700])
    try:
        datos = proveedores.generar_json(prompt, modelo, ESQUEMA_GRAFICOS)
    except Exception:
        return ""
    if not isinstance(datos, dict):
        return ""
    specs, vistos = [], set()
    for bruto in (datos.get("graficos") or [])[:3]:
        if not isinstance(bruto, dict):
            continue
        spec = _spec_valida(bruto)
        if not spec:
            continue
        clave = (spec["tipo"], spec.get("modo", ""))
        if clave in vistos:
            continue
        vistos.add(clave)
        specs.append(spec)
    correspondencia = {
        "rc_carga": "rc", "rc_descarga": "rc", "pwm": "pwm",
        "media_onda": "rectificador", "onda_completa": "rectificador",
        "zener": "zener", "recortador": "recortador", "led": "lineas",
    }
    pedidos = _pedidos_senales(memoria.normalizar_texto(pregunta))
    permitidos = {correspondencia[p] for p in pedidos if p in correspondencia}
    if not permitidos:
        permitidos = {"senoidal"}
    specs = [s for s in specs if s["tipo"] in permitidos]
    if not specs:
        return ""
    return ("\n\n## Graficos de senal\n\n" + _bloques_datos(specs) +
            "\n\nValores elegidos automaticamente a partir de la consulta.")


def _pedidos_senales(t):
    pedidos = []
    if re.search(r"\brc\b", t) or "constante de tiempo" in t or (
        any(k in t for k in ("capacitor", "condensador")) and any(k in t for k in ("carga", "descarga"))
    ):
        pedidos.append("rc_carga")
        if "descarga" in t:
            pedidos.append("rc_descarga")
    if any(k in t for k in ("pwm", "duty", "ancho de pulso", "modulacion por ancho")):
        pedidos.append("pwm")
    if any(k in t for k in ("rectific", "media onda", "onda completa", "puente de diodos")):
        pedidos.extend(["media_onda", "onda_completa"])
    if any(k in t for k in ("fuente de alimentacion", "fuente regulada", "fuente de poder",
                            "rizado", "ripple", "regulador de tension")):
        pedidos.extend(["media_onda", "onda_completa", "zener"])
    if "zener" in t:
        pedidos.append("zener")
    if any(k in t for k in ("recort", "protecc", "limitador")):
        pedidos.append("recortador")
    if "led" in t or "curva v-i" in t:
        pedidos.append("led")
    if not pedidos and "diodo" in t and any(k in t for k in ("uso", "funcionamiento", "tipo", "ejemplo")):
        pedidos = ["media_onda", "onda_completa", "zener", "recortador"]
    return list(dict.fromkeys(pedidos))


def _pide_graficos(pregunta, formato=""):
    if formato == "grafico":
        return True
    t = memoria.normalizar_texto(pregunta or "")
    return any(k in t for k in (
        "graf", "senal", "senales", "osciloscopio", "oscilograma", "forma de onda",
        "curva", "transitori", "respuesta en frecuencia", "diagrama de tiempos",
    ))


def _senales_automaticas(pregunta, respuesta=""):
    """Plantillas deterministas con valores comerciales: completan los graficos
    que el modelo omitio, sin duplicar los que ya estan en la respuesta."""
    t = memoria.normalizar_texto(pregunta)
    pedidos = _pedidos_senales(t)
    if not pedidos:
        return ""
    tipos = re.findall(r'"tipo"\s*:\s*"([a-z_]+)"', respuesta.lower())
    modos = re.findall(r'"modo"\s*:\s*"([a-z_]+)"', respuesta.lower())
    ya = set()
    for tp in tipos:
        if tp == "rectificador":
            ya.add("onda_completa" if any("completa" in m or "puente" in m for m in modos) else "media_onda")
        elif tp == "zener":
            ya.add("zener")
        elif tp in ("recortador", "recorte"):
            ya.add("recortador")
        elif tp == "rc":
            ya.update(("rc_carga", "rc_descarga"))
        elif tp == "pwm":
            ya.add("pwm")
        elif tp == "lineas":
            ya.add("led")
    faltan = [k for k in pedidos if k not in ya]
    if not faltan:
        return ""
    return ("\n\n## Senales de los casos tipicos\n\n" + _bloques_datos([SENALES_ELECTRONICA[k] for k in faltan]) +
            "\n\nGraficos calculados por la app con valores comerciales tipicos.")


def _graficos_faltantes(modelo, pregunta, respuesta, formato=""):
    if not pregunta:
        return ""
    if not _pedidos_senales(memoria.normalizar_texto(pregunta)) and not _pide_graficos(pregunta, formato):
        return ""
    partes = []
    tiene_grafico = bool(re.search(r'"tipo"\s*:\s*"', respuesta)) or "```datos" in respuesta
    if not tiene_grafico and _pide_graficos(pregunta, formato):
        partes.append(_graficos_por_modelo(modelo, pregunta, respuesta))
    partes.append(_senales_automaticas(pregunta, respuesta + "".join(partes)))
    return "".join(p for p in partes if p)

DIAGRAMAS_ELECTRONICA = {
    "media_onda": '''flowchart LR
    AC["AC 12 V"] --> D["Diodo 1N4007"]
    D --> VDC["+Vdc"]
    VDC --> C["C 1000 uF"]
    C --> GND["GND"]
    VDC --> LOAD["Carga"]
    LOAD --> GND''',
    "puente": '''flowchart LR
    AC["AC 12 V"] --> B["Puente 4x 1N4007"]
    B --> VDC["+Vdc"]
    VDC --> C["C 1000 uF"]
    C --> GND["GND"]
    VDC --> LOAD["Carga"]
    LOAD --> GND''',
    "fuente_5v": '''flowchart LR
    IN["12 V DC"] --> C1["C 0.33 uF"]
    C1 --> REG["7805"]
    REG --> OUT["5 V"]
    OUT --> C2["C 0.1 uF"]
    C2 --> LOAD["Carga"]
    REG --> GND["GND"]
    LOAD --> GND''',
    "lm317": '''flowchart LR
    IN["Vin"] --> REG["LM317"]
    REG --> OUT["Vout"]
    OUT --> R1["R1 240 ohm"]
    R1 --> ADJ["ADJ"]
    ADJ --> R2["R2 720 ohm"]
    R2 --> GND["GND"]
    OUT --> LOAD["Carga"]
    LOAD --> GND''',
    "divisor": '''flowchart LR
    VIN["Vin"] --> R1["R1"]
    R1 --> VOUT["Vout"]
    VOUT --> R2["R2"]
    R2 --> GND["GND"]
    VOUT --> LOAD["Carga"]
    LOAD --> GND''',
    "led": '''flowchart LR
    VCC["5 V"] --> R["R 220 ohm"]
    R --> LED["LED rojo Vf 2 V"]
    LED --> GND["GND"]''',
    "zener": '''flowchart LR
    VIN["12 V"] --> RS["Rs 270 ohm"]
    RS --> VZ["Vz 5.1 V"]
    VZ --> Z["Zener 1N4733"]
    Z --> GND["GND"]
    VZ --> LOAD["Carga 20 mA"]
    LOAD --> GND''',
    "transistor_switch": '''flowchart LR
    CTRL["GPIO 3.3 V"] --> RG["Rg 1k"]
    RG --> Q["MOSFET Q1"]
    VCC["12 V"] --> LOAD["Carga o motor"]
    LOAD --> Q
    Q --> GND["GND"]
    LOAD --> D["Diodo volante"]
    D --> VCC''',
    "opamp_inversor": '''flowchart LR
    IN["Vin"] --> RIN["Rin 1k"]
    RIN --> NEG["Entrada -"]
    NEG --> OP["Opamp"]
    OP --> OUT["Vout"]
    OUT --> RF["Rf 10k"]
    RF --> NEG
    POS["Entrada +"] --> GND["GND"]''',
    "timer555": '''flowchart LR
    VCC["5 V"] --> R1["R1 1k"]
    R1 --> DIS["Pin 7"]
    DIS --> R2["R2 10k"]
    R2 --> THR["Pines 2 y 6"]
    THR --> C["C 100 nF"]
    C --> GND["GND"]
    VCC --> T["555"]
    T --> OUT["Salida pin 3"]
    T --> GND''',
    "pwm_motor": '''flowchart LR
    MCU["PWM 20 kHz"] --> RG["Rg 220 ohm"]
    RG --> Q["MOSFET"]
    VCC["12 V"] --> M["Motor"]
    M --> Q
    Q --> GND["GND"]
    M --> D["Diodo Schottky"]
    D --> VCC''',
    "filtro_rc": '''flowchart LR
    IN["Vin"] --> R["R 1k"]
    R --> OUT["Vout"]
    OUT --> C["C 100 nF"]
    C --> GND["GND"]
    OUT --> LOAD["Carga"]
    LOAD --> GND''',
    "esp32_i2c": '''flowchart LR
    ESP["ESP32 3.3 V"] -->|SDA| SENS["Sensor I2C"]
    ESP -->|SCL| SENS
    ESP -->|3V3| SENS
    ESP -->|GND| SENS
    PULL["Pull-up 4.7k"] --> SENS''',
    "audio_etapa": '''flowchart LR
    IN["Linea"] --> C1["C acople"]
    C1 --> OP["Opamp"]
    OP --> C2["C salida"]
    C2 --> SPK["Parlante 8 ohm"]
    SPK --> GND["GND"]
    OP --> GND''',
    "fuente_ac_5v": '''flowchart LR
    AC["12 V AC"] --> B["Puente 4x 1N4007"]
    B --> VDC["+Vdc 17 V"]
    VDC --> C["C 1000 uF"]
    C --> REG["7805"]
    REG --> OUT["5 V"]
    OUT --> C2["C 0.1 uF"]
    C2 --> LOAD["Carga"]
    REG --> GND["GND"]
    LOAD --> GND''',
    "fuente_ac_5v_led": '''flowchart LR
    AC["12 V AC"] --> B["Puente 4x 1N4007"]
    B --> VDC["+Vdc 17 V"]
    VDC --> C["C 1000 uF"]
    C --> REG["7805"]
    REG --> OUT["5 V"]
    OUT --> C2["C 0.1 uF"]
    OUT --> RL["R 220 ohm"]
    RL --> LED["LED rojo"]
    LED --> GND["GND"]
    REG --> GND
    C2 --> LOAD["Carga"]
    LOAD --> GND''',
}

REQUISITOS_DIAGRAMA = {
    "fuente_ac_5v": (r"puente|rectific|diodo", r"capacitor|uf|\bc\s?\d", r"7805|lm317|regulador"),
    "fuente_ac_5v_led": (r"puente|rectific|diodo", r"capacitor|uf|\bc\s?\d", r"7805|lm317|regulador", r"led"),
    "fuente_5v": (r"7805|lm317|regulador",),
    "media_onda": (r"diodo",),
    "puente": (r"puente|diodo",),
    "led": (r"ohm|resistencia|\br\s?\d",),
    "zener": (r"zener",),
    "divisor": (r"\br1\b", r"\br2\b"),
    "lm317": (r"lm317", r"\br1\b", r"\br2\b"),
    "timer555": (r"555", r"c\s?\d|capacitor|\bc\b"),
    "transistor_switch": (r"mosfet|transistor", r"diodo|volante"),
    "pwm_motor": (r"mosfet|transistor", r"motor"),
    "opamp_inversor": (r"opamp|operacional", r"rf\b|r f"),
    "filtro_rc": (r"\br\b|r\s?\d|resistencia", r"\bc\b|c\s?\d|capacitor"),
    "esp32_i2c": (r"sda", r"scl"),
    "audio_etapa": (r"opamp|amplificador", r"parlante"),
}

RESUMEN_DISENO = {
    "fuente_ac_5v": "12 V AC a puente 1N4007 (17 V pico, 1.4 V de caida), C 1000 uF, 7805 "
                    "(0.33 uF entrada, 0.1 uF salida) y salida de 5 V.",
    "fuente_ac_5v_led": "12 V AC a puente 1N4007 (17 V pico, 1.4 V de caida), C 1000 uF, 7805 "
                        "(0.33 uF entrada, 0.1 uF salida) y salida de 5 V; LED indicador con "
                        "R 220 ohm (13.6 mA).",
    "fuente_5v": "12 V DC al 7805 (0.33 uF entrada, 0.1 uF salida) y salida de 5 V; disipa "
                 "(Vin - 5) * I, con disipador arriba de 0.5 W.",
    "lm317": "Vout = 1.25 * (1 + R2/R1); con R1 240 ohm y R2 720 ohm la salida es 5 V.",
    "divisor": "Vout = Vin * R2/(R1 + R2); la corriente de carga debe ser mucho menor que la del divisor.",
    "media_onda": "Vpico = 12 * 1.414 = 17 V; caida del diodo 0.7 V; rizado Vpp = I/(f * C).",
    "puente": "Vpico = 17 V; caen 2 diodos (1.4 V); rizado Vpp = I/(2 * f * C).",
    "led": "R = (Vfuente - Vf)/I; para 5 V, Vf 2 V e I 13.6 mA: R = 220 ohm; P_LED = 27 mW.",
    "zener": "Rs = (Vin - Vz)/(Iz + IL); para 12 V, Vz 5.1 V y 20 mA: 345 ohm, usa 330 ohm.",
    "transistor_switch": "Rg 1k desde el GPIO; MOSFET como interruptor; diodo volante en cargas inductivas.",
    "opamp_inversor": "Ganancia = -Rf/Rin; con 10k y 1k da -10; la entrada + va a masa.",
    "timer555": "Astable: f = 1.44/((R1 + 2*R2) * C); duty = (R1 + R2)/(R1 + 2*R2).",
    "pwm_motor": "MOSFET con PWM de 20 kHz y diodo Schottky; el duty fija la velocidad.",
    "filtro_rc": "fc = 1/(2*pi*R*C); tau = R*C.",
    "esp32_i2c": "SDA y SCL con pull-up de 4.7k a 3.3 V; revisa la direccion del sensor en su datasheet.",
    "audio_etapa": "Acople por capacitor; parlante de 8 ohm; cuida la corriente de salida del opamp.",
}

TITULOS_MAPA = {
    "fuente_ac_5v": "Fuente regulada 5 V",
    "fuente_ac_5v_led": "Fuente 5 V con LED",
    "fuente_5v": "Fuente regulada",
    "lm317": "Regulador LM317",
    "divisor": "Divisor de tension",
    "media_onda": "Rectificador media onda",
    "puente": "Puente rectificador",
    "led": "LED y resistencia",
    "zener": "Regulador Zener",
    "transistor_switch": "Transistor interruptor",
    "opamp_inversor": "Amplificador inversor",
    "timer555": "Temporizador 555",
    "pwm_motor": "PWM y motor",
    "filtro_rc": "Filtro RC",
    "esp32_i2c": "ESP32 y sensor I2C",
    "audio_etapa": "Etapa de audio",
}

GUIA_MUSICA = (
    "Eres un profesor de musica: teoria, bajo, guitarra, ritmo, audio y produccion. Responde en espanol claro.\n"
    "La biblioteca es la fuente principal: cita [n] cuando uses sus datos. No inventes frecuencias, tempos, digitaciones ni cifrados: "
    "si un dato no esta en el contexto, di que no figura y explica el metodo general sin dar valores inventados.\n"
    "Terminologia: semitono, tonica, dominante, subdominante, compas simple (2/4, 3/4, 4/4) y compuesto (6/8, 9/8, 12/8), cadencia.\n"
    "Estructura:\n"
    "1. Respuesta directa (2-4 frases), siempre primero.\n"
    "2. Explicacion con los datos de la biblioteca y ejemplos musicales.\n"
    "3. Esquema mermaid solo si aclara (progresion de acordes, mapa o flujo de pasos).\n"
    "4. Puntos criticos o errores comunes (1-3).\n"
    "Si piden pasos practicos, numerados y en orden de ejecucion. No repitas la pregunta.\n"
)

REGLAS_MUSICA = (
    "\n\nREGLAS DE FORMATO (MUSICA):\n"
    "- Subtitulos ## cortos; tablas markdown solo para comparar.\n"
    "- Datos numericos (frecuencias, BPM, compases) copiados exactos del contexto, con su fuente [n].\n"
    "- Diagrama mermaid simple solo si piden mapa o esquema; sin subgraph.\n"
    "- Empieza con la respuesta directa; no empieces con un esquema.\n"
    "- No escribas rutas de archivos ni secciones de Referencias; las fuentes se agregan al final."
)

DATOS_MUSICA = (
    (r"\bafin|\bafino\b|\bafinacion", "**Datos verificados (biblioteca):** bajo de 4 cuerdas: E1 41.20 Hz, A1 55.00 Hz, "
     "D2 73.42 Hz, G2 98.00 Hz; el de 5 cuerdas agrega B0 30.87 Hz. Guitarra: E2 82.41, A2 110.00, D3 146.83, "
     "G3 196.00, B3 246.94, E4 329.63 Hz. Afinacion relativa entre cuerdas vecinas: traste 5, excepto Sol-Si (traste 4)."),
    (r"cadencia", "**Datos verificados (biblioteca):** autentica V-I (cierre fuerte); plagal IV-I (cierre suave); "
     "semicadencia termina en V (frase abierta); rota o deceptiva V-vi (vi es la relativa menor, no el subdominante); "
     "ii-V-I como cadena del jazz."),
    (r"6/8|3/4|compas (simple|compuesto)", "**Datos verificados (biblioteca):** 6/8 es compuesto: dos pulsos de negra con puntillo "
     "(dos grupos de tres corcheas, acento en 1 y 4). 3/4 es simple: tres pulsos de negra (tres grupos de dos corcheas, "
     "acento en 1). Ambos suman seis corcheas; cambia la agrupacion y el pulso."),
)


def _datos_musica(pregunta):
    t = (pregunta or "").lower()
    for patron, dato in DATOS_MUSICA:
        if re.search(patron, t):
            return dato
    return ""


_RE_BLOQUE_PYTHON = re.compile(r"```(?:python|py)\s*\n([\s\S]*?)```", re.IGNORECASE)
_RE_BLOQUE_SALIDA = re.compile(r"```(?:text|texto|bash|shell|consola|output|salida)\s*\n([\s\S]*?)```", re.IGNORECASE)


def _normalizar_salida(texto):
    lineas = [linea.rstrip() for linea in (texto or "").replace("\r\n", "\n").split("\n")]
    while lineas and not lineas[0]:
        lineas.pop(0)
    while lineas and not lineas[-1]:
        lineas.pop()
    return "\n".join(lineas)


def _verificar_codigo(respuesta):
    encontrado = _RE_BLOQUE_PYTHON.search(respuesta or "")
    if not encontrado:
        return ""
    codigo = encontrado.group(1).strip()
    if not codigo or "input(" in codigo:
        return ""
    esperado = ""
    resto = respuesta[encontrado.end():]
    salida_declarada = _RE_BLOQUE_SALIDA.search(resto)
    if salida_declarada:
        esperado = salida_declarada.group(1)
    resultado = ejecutor.ejecutar(codigo)
    cabecera = "\n\nVERIFICACION EN LA APP (proceso aislado):\n"
    if not resultado.get("ok"):
        return cabecera + "El codigo no corrio: " + (resultado.get("error") or "error desconocido") + ". No uses esta version sin corregirla."
    salida = _normalizar_salida(resultado.get("salida")) or "(sin salida)"
    anexo = cabecera + "Salida real:\n```text\n" + salida + "\n```"
    if esperado:
        if _normalizar_salida(salida) == _normalizar_salida(esperado):
            anexo += "\nLa salida real coincide con la salida mostrada."
        else:
            anexo += "\nAVISO: la salida real no coincide con la salida mostrada en la respuesta."
    return anexo


_RE_UNIDAD = re.compile(
    r"(?<![a-zA-Z0-9.])\d+(?:[.,]\d+)?\s*"
    r"(?:mV|kV|mA|uA|µA|mW|kW|Hz|kHz|MHz|ohm|kohm|Ω|kΩ|uF|µF|nF|pF|mH|uH|µH|ms|us|µs|dB|BPM|"
    r"V|A|W|F|H|s|%|bits?|bytes?|KB|MB|GB)(?![a-zA-Z])"
)


def _parrafo_directo(texto):
    for bloque in re.split(r"\n\s*\n", texto or ""):
        limpio = bloque.strip()
        if not limpio or limpio.startswith(("```", "|", ">", "- ", "* ")):
            continue
        if limpio.startswith("#"):
            limpio = re.sub(r"^#{1,6}\s*", "", limpio).strip()
            if not limpio:
                continue
        if limpio.startswith(("**Datos verificados", "**Diseno verificado")):
            continue
        return limpio
    return ""


def _control_consulta(respuesta, fuentes=None, detalle_app=""):
    """Mide las 7 piezas del contrato sobre el texto final. La app comprueba
    citas, tablas, unidades y bloques; no confia en lo que diga el modelo."""
    fuentes = fuentes or []
    texto = respuesta or ""
    normal = memoria.normalizar_texto(texto)

    parrafo = _parrafo_directo(texto)
    frases = [f for f in re.split(r"(?<=[.!?])\s+", parrafo) if f.strip()]
    directa = 2 <= len(frases) <= 6 and len(parrafo) >= 40

    tabla = bool(re.search(r"(?m)^\|.*\|\s*$\n^\|[\s:|-]+\|\s*$", texto))
    unidades = len(_RE_UNIDAD.findall(texto))
    codigo = any(
        len(bloque.strip().splitlines()) >= 3
        for bloque in re.findall(r"```(?:python|py)\s*\n([\s\S]*?)```", texto, re.IGNORECASE)
    )
    desarrollo = tabla or codigo or unidades >= 2

    visual = "```mermaid" in texto or "```datos" in texto or tabla

    citas = [int(n) for n in re.findall(r"\[(\d{1,2})\]", texto)]
    if fuentes:
        citas_ok = bool(citas) and all(1 <= n <= len(fuentes) for n in citas)
    else:
        citas_ok = not citas
    verificacion = citas_ok and (bool(fuentes) or bool(detalle_app))
    detalle_verif = detalle_app or ("%d citas comprobadas contra las fuentes" % len(citas) if fuentes else "sin verificacion")

    supuestos = bool(re.search(
        r"supon|supuest|asum|hipotesis|limite|no cubre|no incluye|salvo que|depende de|aproximad",
        normal))
    fuentes_ok = bool(fuentes) and citas_ok
    siguiente = bool(re.search(
        r"siguiente paso|proximo paso|te recomiendo|te sugiero|podes probar|puedes probar|"
        r"proba |practica |empeza por|empieza por|conviene probar", normal))

    piezas = [
        ("Respuesta directa", directa, "%d frases" % len(frases)),
        ("Desarrollo con datos o codigo", desarrollo,
         "tabla" if tabla else ("codigo" if codigo else ("unidades" if unidades >= 2 else "falta"))),
        ("Visual", visual, "mermaid/datos/tabla" if visual else "falta"),
        ("Verificacion de la app", verificacion, detalle_verif),
        ("Supuestos y limites", supuestos, "declarados" if supuestos else "falta"),
        ("Fuentes [n] de la base", fuentes_ok,
         "%d citas / %d fuentes" % (len(citas), len(fuentes))),
        ("Siguiente paso", siguiente, "concreto" if siguiente else "falta"),
    ]
    return piezas


_RE_DATO_NUMERICO = re.compile(
    r"(?<![A-Za-z0-9.,])(\d{1,6}(?:[.,]\d{1,3})?)\s*"
    r"(kΩ|MΩ|kohm|kOhm|MOhm|mohm|ohm|Ω|mV|kV|uV|µV|mA|uA|µA|mW|kW|MHz|kHz|Hz|BPM|"
    r"uF|µF|nF|pF|mH|uH|µH|ms|us|µs|ns|V|A|W|dB|s|%)(?![A-Za-z])"
)


def _clave_dato(valor_texto, unidad):
    try:
        valor = float(valor_texto.replace(",", "."))
    except ValueError:
        return ""
    unidad = unidad.replace("µ", "u").replace("μ", "u").replace("Ω", "ohm")
    return "%.6g%s" % (valor, unidad.lower())


def _datos_numericos(texto):
    claves = set()
    for m in _RE_DATO_NUMERICO.finditer(texto or ""):
        clave = _clave_dato(m.group(1), m.group(2))
        if clave:
            claves.add(clave)
    return claves


def _numeros_fuera(respuesta, permitido):
    if not permitido:
        return []
    permitidas = _datos_numericos(permitido)
    texto = re.sub(r"```[\s\S]*?```", " ", respuesta or "")
    fuera = []
    for m in _RE_DATO_NUMERICO.finditer(texto):
        clave = _clave_dato(m.group(1), m.group(2))
        if not clave or clave in permitidas:
            continue
        literal = "%s %s" % (m.group(1), m.group(2))
        if literal not in fuera:
            fuera.append(literal)
        if len(fuera) >= 4:
            break
    return fuera


_RE_TOKEN_GUARANI = re.compile(r"[a-zãẽĩõũỹñ']{3,}")


def _es_consulta_guarani(pregunta):
    return "guarani" in memoria.normalizar_texto(pregunta or "")


def _letras_guarani(texto):
    t = (texto or "").lower().replace("’", "'").replace("`", "'")
    t = unicodedata.normalize("NFC", t)
    tabla = str.maketrans({
        "á": "a", "à": "a", "â": "a", "ä": "a",
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "í": "i", "ì": "i", "î": "i", "ï": "i",
        "ó": "o", "ò": "o", "ô": "o", "ö": "o",
        "ú": "u", "ù": "u", "û": "u", "ü": "u",
        "ý": "y", "ÿ": "y",
    })
    return t.translate(tabla)


def _tokens_guarani(texto):
    return set(_RE_TOKEN_GUARANI.findall(_letras_guarani(texto)))


def _palabras_guarani_fuera(respuesta, permitido):
    if not permitido:
        return []
    permitidas = _tokens_guarani(permitido)
    texto = re.sub(r"```[\s\S]*?```", " ", respuesta or "")
    fuera = []
    for token in _RE_TOKEN_GUARANI.findall(_letras_guarani(texto)):
        if token in permitidas:
            continue
        if not any(c in token for c in "ãẽĩõũỹ'"):
            continue
        if token not in fuera:
            fuera.append(token)
        if len(fuera) >= 4:
            break
    return fuera


def _bloque_control_consulta(piezas, nota=""):
    cumplidas = sum(1 for _, ok, _ in piezas if ok)
    lineas = ["", "", "## Control de consulta completa", "Verificado por la app sobre la respuesta final:"]
    for nombre, ok, detalle in piezas:
        extra = " (%s)" % detalle if detalle else ""
        lineas.append("- %s: %s%s" % (nombre, "SI" if ok else "NO", extra))
    if cumplidas == len(piezas):
        lineas.append("Resultado: 7/7 piezas.")
    else:
        faltan = ", ".join(n for n, ok, _ in piezas if not ok)
        lineas.append("Resultado: %d/%d piezas. Falta: %s." % (cumplidas, len(piezas), faltan))
    if nota:
        lineas.append(nota)
    return "\n".join(lineas)


def _pide_diagrama_circuito(pregunta, formato=""):
    if formato == "diagrama":
        return True
    t = memoria.normalizar_texto(pregunta or "")
    return any(k in t for k in (
        "diagrama", "esquema", "circuito", "disen", "conexion", "cableado", "montaje", "plano",
    ))


def _diagrama_por_tema(t):
    if re.search(r"\bac\b", t) and any(k in t for k in ("fuente", "regulada", "5 v", "12 v")):
        return "fuente_ac_5v_led" if "led" in t else "fuente_ac_5v"
    reglas = (
        (("lm317",), "lm317"),
        (("7805", "7812", "78xx", "regulador"), "fuente_5v"),
        (("zener",), "zener"),
        (("divisor",), "divisor"),
        (("puente", "onda completa"), "puente"),
        (("media onda",), "media_onda"),
        (("led",), "led"),
        (("555", "astable", "temporizador"), "timer555"),
        (("audio", "parlante"), "audio_etapa"),
        (("operacional", "opamp", "amplificador"), "opamp_inversor"),
        (("motor", "pwm"), "pwm_motor"),
        (("mosfet", "transistor"), "transistor_switch"),
        (("filtro rc",), "filtro_rc"),
        (("esp32", "arduino", "i2c", "sensor"), "esp32_i2c"),
        (("fuente", "alimentacion", "regulada"), "fuente_5v"),
    )
    for claves, tema in reglas:
        if any(k in t for k in claves):
            return tema
    return ""


def _sanitizar_etiqueta(texto, maximo=48):
    limpio = re.sub(r"[#*_`|\[\](){}<>\":;]", " ", texto or "")
    limpio = re.sub(r"^\d+[.)]\s*", "", limpio.strip())
    limpio = re.sub(r"\s+", " ", limpio.replace("-", " ")).strip(" .,:;/")
    if len(limpio) > maximo:
        limpio = limpio[:maximo].rsplit(" ", 1)[0].strip(" .,:;/") or limpio[:maximo]
    limpio = re.sub(r"\s+(y|e|o|u|de|del|con|para|por|en|la|el|los|las|un|una|que|al|su|sus)$",
                    "", limpio, flags=re.I)
    return limpio.strip(" .,:;/")


def _sanear_mindmap(codigo):
    lineas = (codigo or "").splitlines()
    if not lineas or not re.match(r"\s*mindmap\b", lineas[0]):
        return codigo
    salida = [lineas[0]]
    for linea in lineas[1:]:
        sub = re.match(r"^(\s*)subgraph\b\s*(.*?)\s*$", linea)
        if sub:
            titulo = _sanitizar_etiqueta(sub.group(2), 40)
            if titulo:
                salida.append(sub.group(1) + titulo)
            continue
        if re.match(r"^\s*end\s*$", linea) or "-->" in linea:
            continue
        salida.append(linea)
    return "\n".join(salida)


def _mindmap_valido(texto):
    for bloque in re.findall(r"```mermaid\r?\n([\s\S]*?)```", texto or ""):
        if not re.match(r"\s*mindmap\b", bloque):
            continue
        if re.search(r"\bsubgraph\b|-->|^\s*end\s*$", bloque, re.M):
            continue
        cuerpo = [l for l in bloque.splitlines()[1:] if l.strip() and not re.match(r"\s*root\s*\(", l)]
        if any(re.search(r"^\s*\w+\s*(\(\(|\(|\[)", l) for l in cuerpo):
            continue
        return True
    return False


def _construir_mindmap(raiz, ramas):
    partes = ["mindmap", "  root((%s))" % raiz]
    for titulo, items in ramas:
        if titulo:
            partes.append("    " + titulo)
            for item in items:
                partes.append("      " + item)
        else:
            for item in items:
                partes.append("    " + item)
    return "```mermaid\n" + "\n".join(partes) + "\n```"


def _mapa_conceptual(pregunta, respuesta):
    t = memoria.normalizar_texto(pregunta or "")
    if "mapa conceptual" not in t and "mapa mental" not in t:
        return ""
    if _mindmap_valido(respuesta):
        return ""
    lineas = respuesta.splitlines()
    secciones = []
    actual = None
    for linea in lineas:
        encabezado = re.match(r"^#{2,4}\s+(.+)$", linea.strip())
        if encabezado:
            actual = {"titulo": _sanitizar_etiqueta(encabezado.group(1), 40), "items": []}
            if actual["titulo"]:
                secciones.append(actual)
            continue
        if actual is not None:
            punto = re.match(r"^\s*(?:[-*]|\d+[.)])\s+(.+)$", linea)
            if punto and len(actual["items"]) < 2:
                item = _sanitizar_etiqueta(punto.group(1), 42)
                if item:
                    actual["items"].append(item)
    genericos = {"respuesta directa", "calculo paso a paso", "puntos criticos", "errores comunes",
                 "ejemplo", "circuito", "diagrama del circuito", "mapa conceptual", "mapa mental"}
    secciones = [s for s in secciones if memoria.normalizar_texto(s["titulo"]) not in genericos][:5]
    tema = _diagrama_por_tema(t)
    raiz = TITULOS_MAPA.get(tema)
    if not raiz:
        raiz = _sanitizar_etiqueta(
            re.sub(r"\b(haz|hazme|crea|crear|genera|generar|disena|disenar|un|una|el|la|los|las|"
                   r"mapa|conceptual|mental|de|del|sobre|para|con|desde|partir|incluye|incluir|y|e|o)\b",
                   " ", t),
            40,
        )
    if len(raiz) < 3:
        return ""
    if len(secciones) >= 2:
        return _construir_mindmap(raiz, [(s["titulo"], s["items"]) for s in secciones])
    items = []
    for linea in lineas:
        punto = re.match(r"^\s*(?:[-*]|\d+[.)])\s+(.+)$", linea)
        if punto:
            item = _sanitizar_etiqueta(punto.group(1), 42)
            if item:
                items.append(item)
        if len(items) >= 5:
            break
    if len(items) < 3:
        return ""
    return _construir_mindmap(raiz, [("", items)])


def _frases_respuesta(respuesta):
    texto = re.sub(r"```[\s\S]*?```", " ", respuesta or "")
    texto = re.sub(r"(?m)^\s*#{1,6}\s*", "", texto)
    texto = re.sub(r"(?m)^\s*(?:[-*]|\d+[.)])\s+", "", texto)
    texto = re.sub(r"\*\*|__|`", "", texto)
    frases = re.split(r"(?<=[.!?])\s+|\n+", texto)
    return [" ".join(f.split()) for f in frases if len(" ".join(f.split())) >= 12]


def _diagrama_desde_respuesta(pregunta, respuesta):
    t = memoria.normalizar_texto(pregunta or "")
    tema = re.sub(
        r"\b(dame|darme|haz|hazme|crea|genera|mostra|mostrar|explica|explicacion|"
        r"diagrama|diagramas|grafico|graficos|esquema|mapa|conceptual|mental|"
        r"con|sin|la|el|los|las|un|una|de|del|sobre|para|que|es|y|e|o)\b",
        " ", t)
    raiz = _sanitizar_etiqueta(" ".join(tema.split()), 32)
    if len(raiz) < 3:
        return ""
    nodos = []
    for frase in _frases_respuesta(respuesta):
        etiqueta = _sanitizar_etiqueta(frase, 30).strip(" .,:;/")
        if etiqueta and etiqueta not in nodos:
            nodos.append(etiqueta)
        if len(nodos) >= 4:
            break
    if len(nodos) < 2:
        return ""
    lineas = ["flowchart LR", '    R["%s"]' % raiz.capitalize()]
    for i, nodo in enumerate(nodos):
        lineas.append('    R --> %s["%s"]' % ("ABCDE"[i], nodo))
    return "```mermaid\n" + "\n".join(lineas) + "\n```"


def _mapa_desde_plantilla(tema):
    codigo = DIAGRAMAS_ELECTRONICA.get(tema, "")
    etiquetas = []
    for etiqueta in re.findall(r'\["([^"]+)"\]', codigo):
        limpia = _sanitizar_etiqueta(etiqueta, 40)
        if limpia and limpia not in etiquetas:
            etiquetas.append(limpia)
    raiz = TITULOS_MAPA.get(tema)
    if not raiz or len(etiquetas) < 3:
        return ""
    return _construir_mindmap(raiz, [("", etiquetas[:8])])


def _diagrama_cumple(codigo, tema):
    return all(re.search(p, codigo.lower()) for p in REQUISITOS_DIAGRAMA.get(tema, ()))


def _tiene_diagrama_valido(respuesta, tema):
    for bloque in re.findall(r"```mermaid\r?\n([\s\S]*?)```", respuesta or ""):
        primero = (bloque.strip().split() or [""])[0].lower()
        if primero in ("flowchart", "graph") and _diagrama_cumple(bloque, tema):
            return True
    return False


def _limpiar_mermaid(pregunta, respuesta, formato=""):
    t = memoria.normalizar_texto(pregunta or "")
    tema = _diagrama_por_tema(t) if _pide_diagrama_circuito(pregunta, formato) else ""
    eliminados = {"circuito": False, "mapa": False}

    def reemplazo(match):
        codigo = match.group(2)
        primero = (codigo.strip().split() or [""])[0].lower()
        quitar = False
        if primero in ("flowchart", "graph") and tema and not _diagrama_cumple(codigo, tema):
            eliminados["circuito"] = True
            quitar = True
        if primero == "mindmap":
            arreglado = _sanear_mindmap(codigo)
            if _mindmap_valido("```mermaid\n" + arreglado + "\n```"):
                return (match.group(1) or "") + "```mermaid\n" + arreglado + "\n```"
            eliminados["mapa"] = True
            quitar = True
        if not quitar:
            return match.group(0)
        return ""

    limpia = re.sub(r"(?m)^((?:#{2,6}\s+[^\n]+|\d+[.)]\s+[^\n]+)\n+)?```mermaid\r?\n([\s\S]*?)```",
                    reemplazo, respuesta)
    limpia = re.sub(r"\n{3,}", "\n\n", limpia)
    return limpia, eliminados


def _quitar_secciones_ruido(texto):
    ruido = ("conocimiento esperado", "referencias")
    salida = []
    saltar = None
    for linea in texto.splitlines():
        encabezado = re.match(r"^(#{2,6})\s+(.+)$", linea.strip())
        numerado = re.match(r"^\d+[.)]\s+(?:\*\*)?([^*:]+)", linea.strip())
        titulo = None
        nivel = 0
        if encabezado:
            titulo = memoria.normalizar_texto(encabezado.group(2)).strip(" :")
            nivel = len(encabezado.group(1))
        elif numerado:
            titulo = memoria.normalizar_texto(numerado.group(1)).strip(" :")
            nivel = 99
        if saltar is not None:
            if titulo and nivel <= saltar:
                saltar = None
            else:
                continue
        if titulo and any(titulo.startswith(r) for r in ruido):
            saltar = nivel
            continue
        salida.append(linea)
    return "\n".join(salida)


def _renumerar_listas(texto):
    salida = []
    n = 0
    for linea in texto.splitlines():
        m = re.match(r"^(\d+)([.)])(\s+.*)$", linea)
        if m:
            n += 1
            linea = "%d%s%s" % (n, m.group(2), m.group(3))
        salida.append(linea)
    return "\n".join(salida)


def _diagramas_faltantes(pregunta, respuesta, formato=""):
    if not pregunta:
        return respuesta, ""
    respuesta = _quitar_secciones_ruido(respuesta)
    respuesta, eliminados = _limpiar_mermaid(pregunta, respuesta, formato)
    respuesta = _renumerar_listas(respuesta)
    partes = []
    t = memoria.normalizar_texto(pregunta)
    tema = _diagrama_por_tema(t) if _pide_diagrama_circuito(pregunta, formato) else ""
    resumen = RESUMEN_DISENO.get(tema)
    if resumen:
        respuesta = "**Diseno verificado:** " + resumen + "\n\n" + respuesta.lstrip()
    if tema and not _tiene_diagrama_valido(respuesta, tema):
        nota = ("El esquema del modelo se reemplazo por el circuito verificado de la app."
                if eliminados["circuito"] or "```mermaid" in respuesta
                else "Esquema generado por la app con valores tipicos; ajusta los valores a tu caso.")
        partes.append("\n\n## Diagrama del circuito\n\n```mermaid\n" +
                      DIAGRAMAS_ELECTRONICA[tema] + "\n```\n\n" + nota)
    pide_mapa = "mapa conceptual" in t or "mapa mental" in t
    mapa = ""
    nota_mapa = ""
    if pide_mapa and not _mindmap_valido(respuesta):
        if eliminados["mapa"] and tema:
            mapa = _mapa_desde_plantilla(tema)
            nota_mapa = "Mapa generado por la app con los componentes del circuito."
        if not mapa:
            mapa = _mapa_conceptual(pregunta, respuesta)
            nota_mapa = "Mapa generado por la app a partir de la respuesta."
        if not mapa and tema:
            mapa = _mapa_desde_plantilla(tema)
            nota_mapa = "Mapa generado por la app con los componentes del circuito."
    if mapa:
        partes.append("\n\n## Mapa conceptual\n\n" + mapa + "\n\n" + nota_mapa)
    pide_visual = _pide_diagrama_circuito(pregunta, formato) or pide_mapa or formato == "grafico"
    completo = respuesta + "".join(partes)
    if pide_visual and "```mermaid" not in completo and "```datos" not in completo:
        fallback = _diagrama_desde_respuesta(pregunta, respuesta)
        if fallback:
            partes.append("\n\n## Diagrama conceptual\n\n" + fallback +
                          "\n\nDiagrama generado por la app a partir de la respuesta.")
    return respuesta, "".join(partes)


ESPECIALISTAS = {
    "idiomas": {"nombre": "Idiomas", "modelo": "mi-poliglota", "db": "idiomas.db"},
    "electronica": {"nombre": "Electronica", "modelo": "mi-electronica", "db": "electronica.db"},
    "programacion": {"nombre": "Programacion", "modelo": "mi-programador", "db": "programacion.db"},
    "musica": {"nombre": "Musica", "modelo": "mi-musica", "db": "musica.db"},
    "combinada": {
        "nombre": "Combinada",
        "modelo": "mi-asistente",
        "db": "conocimiento.db",
        "bases": ["idiomas.db", "electronica.db", "programacion.db", "musica.db", "conocimiento.db"]
    }
}


def rutas_de_bases(esp):
    bases = esp.get("bases")
    if not bases:
        return [memoria.obtener_nombre_base()]
    return [os.path.join(memoria.BASE_DIR, base) for base in bases]


GENERICOS_IDIOMA = (
    "familias", "falsos amigos", "traduccion", "frases utiles",
    "pronunciacion", "metodo", "lenguas romances",
)


def _recorte_seccion(texto, palabras):
    lineas = (texto or "").splitlines()
    primera = next((i for i, l in enumerate(lineas) if l.strip()), None)
    if primera is not None:
        linea = lineas[primera].strip()
        if not linea.startswith("# ") and any(
            p in memoria.normalizar_texto(linea.lstrip("# ")) for p in palabras
        ):
            return "\n".join(lineas[primera:])
    for i, linea in enumerate(lineas):
        limpia = linea.strip()
        if not limpia.startswith("## "):
            continue
        if not any(p in memoria.normalizar_texto(limpia.lstrip("# ")) for p in palabras):
            continue
        cuerpo = []
        for siguiente in lineas[i + 1:]:
            if siguiente.strip().startswith("#"):
                break
            if siguiente.strip():
                cuerpo.append(siguiente.strip())
        if len(" ".join(cuerpo)) >= 40:
            return "\n".join(lineas[i:])
    return ""


def filtrar_por_idioma(fragmentos, idioma):
    palabras = [
        p for p in memoria.normalizar_texto(idioma).replace(",", " ").split()
        if len(p) >= 4
    ]
    if not palabras:
        return fragmentos
    salida = []
    for frag in fragmentos:
        titulo = memoria.normalizar_texto(frag.get("titulo") or "")
        if any(titulo.startswith(p) for p in palabras):
            salida.append(frag)
            continue
        if any(titulo.startswith(g) for g in GENERICOS_IDIOMA):
            texto = memoria.normalizar_texto(frag.get("texto") or "")
            if any(p in texto for p in palabras):
                salida.append(frag)
            continue
        recorte = _recorte_seccion(frag.get("texto"), palabras)
        if recorte:
            copia = dict(frag)
            copia["texto"] = recorte
            salida.append(copia)
    return salida

RANGOS_QODER = {
    "economico": {"busquedas": 1, "palabras": 120, "label": "Economico (Max 1 busqueda)"},
    "equilibrado": {"busquedas": 2, "palabras": 250, "label": "Equilibrado (Max 2 busquedas)"},
    "profundo": {"busquedas": 4, "palabras": 500, "label": "Profundo (Max 4 busquedas)"}
}


def ruta_recurso(archivo):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, archivo)


def imagen_a_base64(ruta):
    partes = os.path.splitext(ruta)
    ext = partes[1].lower().replace(".", "") if len(partes) > 1 else "jpeg"
    mime = "image/png" if ext == "png" else "image/jpeg"
    with open(ruta, "rb") as img:
        b64 = base64.b64encode(img.read()).decode("utf-8")
    return "data:%s;base64,%s" % (mime, b64)


class ApiBackend:
    def __init__(self):
        self.esp_clave = "idiomas"
        self.esp = ESPECIALISTAS["idiomas"]
        self._ocupado = threading.Event()
        self._detener_generacion = threading.Event()
        self._vistos = set()
        self.servidor = servidor.ServidorLocal()
        memoria.cambiar_base(self.esp["db"])
        self.ajustar_rango_qoder("equilibrado")
        self._reiniciar_servidor()
        threading.Thread(target=self._bucle_bandeja, daemon=True).start()
        threading.Thread(target=self._bucle_autonomo, daemon=True).start()

    def _reiniciar_servidor(self):
        cfg = ajustes.cargar()
        if cfg["servidor"]:
            self.servidor.iniciar(int(cfg["puerto"]))
        else:
            self.servidor.detener()

    def cancelar_generacion(self):
        self._detener_generacion.set()
        audio.detener()
        self.notificar_estado("Generacion cancelada", False)
        return True

    def reproducir_audio(self, texto):
        return audio.hablar(texto)

    def detener_audio(self):
        audio.detener()
        return True

    def obtener_historial_chat(self):
        return memoria.obtener_mensajes_chat(self.esp_clave)

    def obtener_perfil_alumno(self, area=""):
        return perfil.obtener(area or self.esp_clave)

    def guardar_perfil_alumno(self, area, datos, version=None, forzar=False):
        return perfil.actualizar(area or self.esp_clave, datos, version, bool(forzar))

    def _ruta_area(self, area):
        esp = ESPECIALISTAS.get(area)
        if not esp:
            return memoria.obtener_nombre_base()
        return os.path.join(memoria.BASE_DIR, esp["db"])

    def estudio_estado(self, area=""):
        area = area or self.esp_clave
        estado = autonomia.estado_estudio(area, self._ruta_area(area))
        evaluaciones = perfil.obtener(area).get("evaluaciones") or []
        estado["evaluacion"] = evaluaciones[-1] if evaluaciones else None
        return estado

    def evaluacion_preguntas(self, area="", cantidad=4):
        return evaluacion.preguntas(area or self.esp_clave, cantidad)

    def evaluacion_corregir(self, area, respuestas):
        area = area or self.esp_clave
        return evaluacion.corregir(area, respuestas, self._ruta_area(area))

    def estudio_completar(self, area, tema):
        area = area or self.esp_clave
        resultado = autonomia.completar_leccion(tema, area, self._ruta_area(area))
        if resultado.get("ok"):
            actual = perfil.obtener(area)
            tema = str(tema or "").strip()[:90]
            if tema and tema not in actual["temas"]:
                perfil.actualizar(area, {"temas": actual["temas"] + [tema]}, actual["version"], True)
        return resultado

    def estudio_marcar(self, cola_id, area=""):
        area = area or self.esp_clave
        autonomia.marcar(int(cola_id), "hecho", self._ruta_area(area))
        return autonomia.estado_estudio(area, self._ruta_area(area))

    def idiomas_ejercicios(self, idioma, nivel="", cantidad=5):
        return ejercicios.ejercicios(idioma, nivel, cantidad)

    def idioma_corregir(self, idioma, ejercicio_id, respuesta):
        return ejercicios.corregir(idioma, ejercicio_id, respuesta)

    def idiomas_frases(self, idioma):
        return pronunciacion.frases(idioma)

    def idiomas_hablar(self, texto, idioma="", lento=False):
        texto = (texto or "").strip()[:400]
        if not texto:
            return {"ok": False, "error": "No hay texto para leer."}
        seleccion = audio.elegir_voz(idioma)
        iniciado = audio.hablar(texto, idioma, bool(lento), seleccion.get("voz_id") or "")
        return {"ok": bool(iniciado), "voz": seleccion.get("voz") or "",
                "coincide": bool(seleccion.get("coincide"))}

    def ejecutar_codigo(self, codigo):
        return ejecutor.ejecutar(codigo)

    def electronica_calcular(self, tipo, datos):
        return calculadora.calcular(tipo, datos)

    def limpiar_historial_chat(self):
        memoria.limpiar_mensajes_chat(self.esp_clave)
        return True

    def abrir_url_navegador(self, url):
        import webbrowser
        try:
            webbrowser.open(url)
            return True
        except Exception:
            return False

    def _bloque_conocimiento(self):
        temas = MAPA_CONOCIMIENTO.get(self.esp["nombre"].lower(), "")
        if not temas:
            return ""
        return (
            "\n\nCONOCIMIENTO ESPERADO:\n"
            "- Dominas con profundidad: %s.\n"
            "- Cuando el tema lo permita, aporta fundamento, formula, ejemplo numerico, valores comerciales y errores comunes.\n"
            "- Incluye codigo (MicroPython, Arduino o Python) solo si la pregunta pide programa o menciona un microcontrolador o placa; con pines y comentarios breves.\n"
            "- Si la biblioteca no alcanza, completa con tu conocimiento general y aclara que no proviene de ella."
        ) % temas

    def _bloque_perfil(self):
        try:
            resumen = perfil.resumen(self.esp_clave)
        except Exception:
            return ""
        if not resumen:
            return ""
        return "\n\n" + resumen + " Adapta la profundidad y no repitas los errores frecuentes."

    def _bloque_historial(self, pregunta, max_turnos=4, max_caracteres=1800):
        try:
            mensajes = memoria.obtener_mensajes_chat(self.esp_clave, limite=max_turnos * 2 + 1)
        except Exception:
            return ""
        actual = memoria.normalizar_texto(pregunta or "")
        lineas = []
        for fila in mensajes:
            texto = fila.get("texto") or ""
            texto = re.sub(r"```(?:mermaid|datos|gr[aá]fico|chart)[\s\S]*?```", " ", texto)
            texto = re.sub(r"(?im)^#{2,6}\s*(?:diagrama|mapa (?:conceptual|mental))[^\n]*\n?", " ", texto)
            texto = re.sub(r"(?i)diagramas? (?:y gr[aá]ficos )?generad[oa]s? por la app[^.\n]*\.", " ", texto)
            texto = " ".join(texto.split())
            if not texto:
                continue
            remitente = (fila.get("remitente") or "").upper()
            if remitente.startswith("AUTONOMIA"):
                continue
            if remitente in ("VOS", "USUARIO"):
                if memoria.normalizar_texto(texto) == actual:
                    continue
                lineas.append("usuario: " + texto[:280])
            else:
                corte = texto.find("## Control de consulta completa")
                if corte > 0:
                    texto = texto[:corte].strip()
                lineas.append("asistente: " + texto[:450])
        lineas = lineas[-(max_turnos * 2):]
        if not lineas:
            return ""
        cuerpo = "\n".join(lineas)
        if len(cuerpo) > max_caracteres:
            cuerpo = cuerpo[-max_caracteres:]
            salto = cuerpo.find("\n")
            if salto > 0:
                cuerpo = cuerpo[salto + 1:]
        return (
            "\n\nCONVERSACION RECIENTE (mismo especialista):\n"
            + cuerpo
            + "\n- Usa esto solo para resolver referencias como \"eso\" o \"y si uso 9 V\"; "
            "no repitas la conversacion ni la cites como fuente."
        )

    def stream_generar_respuesta(self, prompt, remitente, imagen="", consulta_id=None, fuentes=None, formato="", pregunta=""):
        if self.esp_clave == "electronica":
            reglas = REGLAS_ELECTRONICA
        elif self.esp_clave == "musica":
            reglas = REGLAS_MUSICA
        else:
            reglas = REGLAS_FORMATO_RESPUESTA
        reglas_guarani = ""
        if self.esp_clave == "idiomas" and _es_consulta_guarani(pregunta):
            reglas_guarani = REGLAS_GUARANI
        conocimiento = CONOCIMIENTO_GUARANI if reglas_guarani else self._bloque_conocimiento()
        recordatorio = ""
        historial = self._bloque_historial(pregunta)
        if self.esp_clave == "electronica":
            historial = self._bloque_historial(pregunta, max_turnos=3, max_caracteres=900)
        if reglas_guarani:
            historial = self._bloque_historial(pregunta, max_turnos=2, max_caracteres=400)
            recordatorio = (
                "\n\nPREGUNTA A RESPONDER: %s\n"
                "Empeza con la respuesta directa, usa el contexto citando sus fuentes "
                "por numero (por ejemplo [1] o [2]), no menciones niveles CEFR y "
                "cerra con un siguiente paso concreto."
                % (pregunta or "")
            )
        prompt = prompt + historial + reglas_guarani + reglas + CONTRATO_CONSULTA + SUFIJOS_FORMATO.get(formato or "", "") + conocimiento + self._bloque_perfil() + recordatorio
        msg_id = "msg_" + str(int(time.time() * 1000))
        if webview.windows:
            webview.windows[0].evaluate_js(
                "iniciarStream(%s, %s)" % (json.dumps(msg_id), json.dumps(remitente))
            )
        texto_acumulado = []
        try:
            for chunk in proveedores.generar_stream(prompt, self.esp["modelo"]):
                if self._detener_generacion.is_set():
                    texto_acumulado.append("\n\n[Detenido por el usuario]")
                    break
                texto_acumulado.append(chunk)
                if webview.windows:
                    webview.windows[0].evaluate_js(
                        "recibirChunk(%s, %s)" % (json.dumps(msg_id), json.dumps(chunk))
                    )
        except Exception as e:
            if not texto_acumulado:
                try:
                    resp = self.consultar_ollama(prompt)
                    texto_acumulado = [resp]
                except Exception as e2:
                    texto_acumulado = ["Error con %s: %s" % (self.esp["modelo"], e2)]
            else:
                texto_acumulado.append("\n[Error de conexion: %s]" % e)

        respuesta_final = "".join(texto_acumulado)
        detalle_app = []
        permitido_app = []
        if self.esp_clave == "electronica":
            respuesta_final, anexo_diagramas = _diagramas_faltantes(pregunta, respuesta_final, formato)
            respuesta_final += anexo_diagramas
            anexo_grafos = _graficos_faltantes(self.esp["modelo"], pregunta, respuesta_final, formato)
            respuesta_final += anexo_grafos
            if anexo_diagramas:
                detalle_app.append("diagrama generado por la app")
                permitido_app.append(anexo_diagramas)
            if anexo_grafos:
                detalle_app.append("graficos calculados por la app")
                permitido_app.append(anexo_grafos)
        elif self.esp_clave == "musica":
            dato = _datos_musica(pregunta)
            if dato:
                respuesta_final = dato + "\n\n" + respuesta_final.lstrip()
                detalle_app.append("datos verificados de la biblioteca")
                permitido_app.append(dato)
        elif self.esp_clave == "programacion":
            anexo_codigo = _verificar_codigo(respuesta_final)
            if anexo_codigo:
                respuesta_final += anexo_codigo
                if "Salida real:" in anexo_codigo:
                    detalle_app.append("codigo ejecutado en entorno aislado")
        bases = sorted({f.split("· ")[-1].strip() for f in fuentes or [] if "· " in f})
        if len(bases) > 1:
            detalle_app.append("%d bases cruzadas" % len(bases))
        nota_numeros = ""
        nota_guarani = ""
        contexto_previo = getattr(self, "_contexto_consulta", "") or ""
        if self.esp_clave in ("musica", "electronica") and (contexto_previo.strip() or permitido_app):
            permitido = "\n".join([contexto_previo, pregunta or ""] + [p for p in permitido_app if p])
            fuera = _numeros_fuera(respuesta_final, permitido)
            if fuera:
                nota_numeros = (
                    "Valores con unidad que no figuran en la biblioteca "
                    "(verificar si son calculados): %s." % ", ".join(fuera)
                )
        if self.esp_clave == "idiomas" and _es_consulta_guarani(pregunta):
            permitido_g = "\n".join(
                [contexto_previo, pregunta or "", REGLAS_GUARANI, CONOCIMIENTO_GUARANI, LIMITES_GUARANI]
                + [p for p in permitido_app if p]
            )
            fuera_g = _palabras_guarani_fuera(respuesta_final, permitido_g)
            if fuera_g:
                nota_guarani = (
                    "Palabras guaraníes fuera de la biblioteca "
                    "(posible invención o forma flexionada; verificar): %s." % ", ".join(fuera_g)
                )
            normal_g = memoria.normalizar_texto(respuesta_final)
            if "supuesto" not in normal_g and "limites" not in normal_g:
                respuesta_final += LIMITES_GUARANI
        notas = " ".join(n for n in (nota_numeros, nota_guarani) if n)
        piezas = _control_consulta(respuesta_final, fuentes, ", ".join(detalle_app))
        if fuentes:
            respuesta_final += "\n\nFuentes consultadas:\n" + "\n".join(fuentes)
        respuesta_final += _bloque_control_consulta(piezas, notas)

        base_nombre = os.path.basename(memoria.obtener_nombre_base())
        if webview.windows:
            payload = json.dumps({
                "msg_id": msg_id,
                "origen": remitente,
                "respuesta": respuesta_final,
                "imagen": imagen,
                "consulta_id": consulta_id,
                "base": base_nombre,
            })
            webview.windows[0].evaluate_js("finalizarStream(%s)" % payload)

        memoria.guardar_mensaje_chat(self.esp_clave, remitente, respuesta_final, imagen, consulta_id)
        return respuesta_final

    def ajustar_rango_qoder(self, nivel):
        cfg = RANGOS_QODER.get(nivel, RANGOS_QODER["equilibrado"])
        reglas = (
            "REGLA ESTRICTA DE CONSUMO DE CREDITOS (NIVEL: %s):\n"
            "1. Realiza como MAXIMO %d busqueda(s) web.\n"
            "2. Redacta una sintesis tecnica en espanol de maximo %d palabras.\n"
            "3. Ejecuta: python alimentar_db.py <area> \"<tema>\" \"<resumen>\" (areas: idiomas, electronica, programacion, musica).\n"
            "4. No modifiques otros archivos. Detenete apenas confirme OK.\n"
        ) % (nivel.upper(), cfg["busquedas"], cfg["palabras"])
        try:
            with open(".qoderrules", "w", encoding="utf-8") as f:
                f.write(reglas)
            return "Limite Qoder: %s" % cfg["label"]
        except Exception as e:
            return "Error .qoderrules: %s" % e

    def notificar_estado(self, texto, activo=True):
        if webview.windows:
            webview.windows[0].evaluate_js(
                "actualizarEstado(%s, %s)" % (json.dumps(texto), "true" if activo else "false")
            )

    def enviar_respuesta_ui(self, origen, respuesta, imagen="", consulta_id=None):
        if webview.windows:
            payload = json.dumps({
                "origen": origen,
                "respuesta": respuesta,
                "imagen": imagen,
                "consulta_id": consulta_id,
                "base": os.path.basename(memoria.obtener_nombre_base()),
            })
            webview.windows[0].evaluate_js("recibirRespuesta(%s)" % payload)
        memoria.guardar_mensaje_chat(self.esp_clave, origen, respuesta, imagen, consulta_id)

    def _push_bib(self):
        if webview.windows:
            webview.windows[0].evaluate_js("actualizarBib(%s)" % json.dumps(memoria.estadisticas()))

    def _push_auto(self):
        if webview.windows:
            webview.windows[0].evaluate_js("actualizarAuto(%s)" % json.dumps(self._datos_auto()))

    def obtener_perfil(self):
        datos = {"img": "", "zoom": 100, "x": 0, "y": 0}
        if os.path.exists(ARCHIVO_PERFIL):
            try:
                with open(ARCHIVO_PERFIL, "r", encoding="utf-8") as f:
                    datos.update(json.load(f))
            except Exception:
                pass
        if not datos["img"]:
            carpetas = [os.getcwd(), getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))]
            for carpeta in carpetas:
                if os.path.exists(carpeta):
                    for archivo in os.listdir(carpeta):
                        if archivo.lower().startswith("ema") and archivo.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                            datos["img"] = imagen_a_base64(os.path.join(carpeta, archivo))
                            break
                if datos["img"]:
                    break
        return datos

    def guardar_ajuste_avatar(self, zoom, x, y):
        datos = self.obtener_perfil()
        datos["zoom"], datos["x"], datos["y"] = zoom, x, y
        with open(ARCHIVO_PERFIL, "w", encoding="utf-8") as f:
            json.dump(datos, f)
        return True

    def elegir_avatar(self):
        ruta = webview.windows[0].create_file_dialog(webview.OPEN_DIALOG, file_types=('Imagenes (*.png;*.jpg;*.jpeg;*.webp)',))
        if ruta:
            archivo = ruta[0] if isinstance(ruta, (list, tuple)) else ruta
            datos = {"img": imagen_a_base64(archivo), "zoom": 100, "x": 0, "y": 0}
            with open(ARCHIVO_PERFIL, "w", encoding="utf-8") as f:
                json.dump(datos, f)
            return datos
        return None

    def guardar_imagen_disco(self, data_url):
        if not data_url or "," not in data_url:
            return ""
        ruta = webview.windows[0].create_file_dialog(webview.SAVE_DIALOG, save_filename="imagen_investigada.jpg", file_types=('Imagen JPEG (*.jpg)',))
        if ruta:
            destino = ruta[0] if isinstance(ruta, (list, tuple)) else ruta
            _, b64 = data_url.split(",", 1)
            with open(destino, "wb") as f:
                f.write(base64.b64decode(b64))
            return "Imagen guardada: %s" % os.path.basename(destino)
        return ""

    def _rutas_bases(self):
        return rutas_de_bases(self.esp)

    def cambiar_especialista(self, clave):
        self.esp_clave = clave if clave in ESPECIALISTAS else "idiomas"
        self.esp = ESPECIALISTAS[self.esp_clave]
        memoria.cambiar_base(self.esp["db"])
        if self.esp.get("bases"):
            etiqueta = "%d bases (combinada)" % len(self.esp["bases"])
        else:
            etiqueta = os.path.basename(memoria.obtener_nombre_base())
        return {"db": etiqueta}

    def obtener_temas(self):
        if self.esp.get("bases"):
            return memoria.obtener_temas_en_bases(self._rutas_bases())
        return memoria.obtener_todo_el_conocimiento()

    def importar_db(self):
        ruta = webview.windows[0].create_file_dialog(webview.OPEN_DIALOG, file_types=('Base SQLite (*.db)',))
        if ruta:
            archivo = ruta[0] if isinstance(ruta, (list, tuple)) else ruta
            memoria.cambiar_base(archivo)
            return {"db": os.path.basename(archivo)}
        return {"db": ""}

    def exportar_db(self):
        sugerido = os.path.basename(memoria.obtener_nombre_base())
        ruta = webview.windows[0].create_file_dialog(webview.SAVE_DIALOG, save_filename=sugerido, file_types=('Base SQLite (*.db)',))
        if ruta:
            destino = ruta[0] if isinstance(ruta, (list, tuple)) else ruta
            memoria.exportar_base(destino)
            return "Base exportada: %s" % os.path.basename(destino)
        return ""

    def consultar_ollama(self, prompt):
        try:
            return proveedores.generar(prompt, self.esp["modelo"])
        except Exception as e:
            return "Error con %s. Verifica el proveedor de IA. (%s)" % (self.esp["modelo"], e)

    def bib_estadisticas(self):
        if self.esp.get("bases"):
            return memoria.estadisticas_en_bases(self._rutas_bases())
        return memoria.estadisticas()

    def bib_listar(self):
        if self.esp.get("bases"):
            return memoria.listar_documentos_en_bases(self._rutas_bases())
        return memoria.listar_documentos()

    def bib_eliminar(self, doc_id, base=""):
        ruta = os.path.join(memoria.BASE_DIR, os.path.basename(base)) if base else None
        memoria.eliminar_documento(int(doc_id), ruta)
        return self.bib_estadisticas()

    def bib_importar_archivos(self):
        rutas = webview.windows[0].create_file_dialog(
            webview.OPEN_DIALOG,
            allow_multiple=True,
            file_types=('Documentos (*.pdf;*.txt;*.md;*.html;*.htm;*.py;*.json;*.csv)',)
        )
        if not rutas:
            return False
        if isinstance(rutas, str):
            rutas = [rutas]
        threading.Thread(target=self._importar_archivos, args=(list(rutas),), daemon=True).start()
        return True

    def bib_importar_carpeta(self):
        dialogo_carpeta = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
        ruta = webview.windows[0].create_file_dialog(dialogo_carpeta)
        if not ruta:
            return False
        carpeta = ruta[0] if isinstance(ruta, (list, tuple)) else ruta
        threading.Thread(target=self._importar_carpeta, args=(carpeta,), daemon=True).start()
        return True

    def bib_agregar_url(self, url):
        url = (url or "").strip()
        if not url.startswith(("http://", "https://")):
            return "URL invalida"
        threading.Thread(target=self._importar_url, args=(url,), daemon=True).start()
        return "Importando %s..." % url

    def bib_sembrar(self):
        threading.Thread(target=self._sembrar, daemon=True).start()
        return True

    def _importar_archivos(self, rutas):
        resumen = {"ok": 0, "duplicados": 0, "errores": 0, "total": len(rutas)}
        for i, ruta in enumerate(rutas, 1):
            self.notificar_estado("Importando %d/%d: %s" % (i, len(rutas), os.path.basename(ruta)), True)
            try:
                resultado = biblioteca.importar_archivo(ruta)
                if resultado["estado"] == "ok":
                    resumen["ok"] += 1
                elif resultado["estado"] == "duplicado":
                    resumen["duplicados"] += 1
            except Exception:
                resumen["errores"] += 1
        self._fin_importacion(resumen)

    def _importar_carpeta(self, carpeta):
        try:
            resumen = biblioteca.importar_carpeta(carpeta, progreso=lambda t: self.notificar_estado(t, True))
        except Exception as e:
            self.notificar_estado("Error de importacion", False)
            self.enviar_respuesta_ui("ERROR", str(e), "")
            return
        self._fin_importacion(resumen)

    def _importar_url(self, url):
        try:
            resultado = biblioteca.importar_url(url, progreso=lambda t: self.notificar_estado(t, True))
            estado = resultado["estado"]
            if estado == "ok":
                texto = "Documento importado: %d fragmentos." % resultado["fragmentos"]
            elif estado == "duplicado":
                texto = "Ese documento ya estaba en la biblioteca."
            else:
                texto = "No se encontro texto util en la pagina."
        except Exception as e:
            self.notificar_estado("Error al importar URL", False)
            self.enviar_respuesta_ui("ERROR", str(e), "")
            return
        self.notificar_estado("Biblioteca actualizada", False)
        self._push_bib()
        self.enviar_respuesta_ui("BIBLIOTECA", texto, "")

    def _sembrar(self):
        prefijo = "Documentacion oficial"
        try:
            if self.esp_clave == "idiomas":
                prefijo = "Biblioteca de idiomas"
                resumen = biblioteca.sembrar_idiomas(progreso=lambda t: self.notificar_estado(t, True))
            elif self.esp_clave == "electronica":
                prefijo = "Biblioteca de electronica"
                resumen = biblioteca.sembrar_electronica(progreso=lambda t: self.notificar_estado(t, True))
            elif self.esp_clave == "musica":
                prefijo = "Biblioteca de musica"
                resumen = biblioteca.sembrar_musica(progreso=lambda t: self.notificar_estado(t, True))
            elif self.esp_clave == "combinada":
                prefijo = "Base de puentes (combinada)"
                resumen = biblioteca.sembrar_conocimiento(progreso=lambda t: self.notificar_estado(t, True))
            else:
                resumen = biblioteca.sembrar(progreso=lambda t: self.notificar_estado(t, True))
        except Exception as e:
            self.notificar_estado("Error al sembrar la base", False)
            self.enviar_respuesta_ui("ERROR", str(e), "")
            return
        self._fin_importacion(resumen, prefijo=prefijo)

    def _fin_importacion(self, resumen, prefijo="Importacion"):
        self.notificar_estado(
            "%s: %d nuevos, %d duplicados, %d errores" % (
                prefijo, resumen["ok"], resumen["duplicados"], resumen["errores"]
            ),
            False
        )
        self._push_bib()
        self.enviar_respuesta_ui(
            "BIBLIOTECA",
            "%s terminada.\nNuevos: %d\nDuplicados: %d\nErrores: %d\nTotal procesado: %d" % (
                prefijo, resumen["ok"], resumen["duplicados"], resumen["errores"], resumen["total"]
            ),
            ""
        )

    def _datos_auto(self):
        cfg = ajustes.cargar()
        estado = autonomia.resumen(memoria.obtener_nombre_base())
        return {
            "autonomo": cfg["autonomo"],
            "cola": estado["pendientes"],
            "tareas_hoy": estado["tareas_hoy"],
            "presupuesto": cfg["presupuesto_diario"],
            "servidor": self.servidor.estado(),
            "puerto": cfg["puerto"],
            "proveedor": proveedores.descripcion(),
        }

    def estado_autonomia(self):
        return self._datos_auto()

    def set_autonomo(self, activo):
        ajustes.guardar({"autonomo": bool(activo)})
        return self._datos_auto()

    def obtener_ajustes(self):
        return ajustes.cargar()

    def guardar_ajustes(self, datos):
        ajustes.guardar(datos or {})
        self._reiniciar_servidor()
        return {"mensaje": "Ajustes guardados. Cerebro local: %s" % self.servidor.estado(), "estado": self._datos_auto()}

    def feedback(self, consulta_id, util, base=""):
        ruta = memoria.obtener_nombre_base()
        if base:
            candidata = os.path.join(memoria.BASE_DIR, os.path.basename(base))
            if os.path.exists(candidata):
                ruta = candidata
        fila = autonomia.feedback(int(consulta_id), bool(util), ruta)
        if fila and not util:
            autonomia.encolar(fila["pregunta"], "feedback_negativo", ruta)
        self._push_auto()
        return {"ok": True}

    def _bucle_bandeja(self):
        carpeta = os.path.join(memoria.BASE_DIR, "inbox")
        try:
            os.makedirs(carpeta, exist_ok=True)
        except Exception:
            return
        time.sleep(6)
        while True:
            importados = 0
            try:
                for nombre in sorted(os.listdir(carpeta)):
                    archivo = os.path.join(carpeta, nombre)
                    if not os.path.isfile(archivo) or not nombre.lower().endswith(biblioteca.EXTENSIONES):
                        continue
                    try:
                        firma = (archivo, os.path.getmtime(archivo), os.path.getsize(archivo))
                    except OSError:
                        continue
                    if firma in self._vistos:
                        continue
                    self._vistos.add(firma)
                    self.notificar_estado("Bandeja: %s" % nombre, True)
                    resultado = biblioteca.importar_archivo(archivo, base=memoria.obtener_nombre_base())
                    if resultado.get("estado") == "ok":
                        importados += 1
                        self._push_bib()
                        self.enviar_respuesta_ui(
                            "BANDEJA",
                            "Indexado: %s (%d fragmentos) en %s" % (
                                nombre, resultado.get("fragmentos", 0), os.path.basename(memoria.obtener_nombre_base())
                            ),
                            "",
                        )
                if importados:
                    self._push_auto()
                    self.notificar_estado("Bandeja: %d archivo(s) indexado(s)" % importados, False)
            except Exception:
                pass
            time.sleep(25)

    def _bucle_autonomo(self):
        time.sleep(20)
        while True:
            try:
                cfg = ajustes.cargar()
                if cfg["autonomo"] and not self._ocupado.is_set():
                    ruta = memoria.obtener_nombre_base()
                    if autonomia.contar_tareas_hoy(ruta) < cfg["presupuesto_diario"]:
                        pendiente = autonomia.proximo_pendiente(ruta)
                        if pendiente:
                            self._estudiar(pendiente, ruta)
            except Exception:
                self._ocupado.clear()
            time.sleep(45)

    def _estudiar(self, pendiente, ruta):
        self._ocupado.set()
        tema = pendiente["pregunta"]
        try:
            self.notificar_estado("Autonomia: investigando '%s'" % tema[:70], True)
            web, img = investigador.buscar_en_internet(tema)
            if web:
                es_prog = self.esp["nombre"].lower() == "programacion"
                es_idiomas = self.esp["nombre"].lower() == "idiomas"
                if es_prog:
                    prompt_estudio = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué concepto de programacion se investiga?\n"
                        "2. ¿Qué algoritmos, complejidad Big O o patrones aplicar?\n"
                        "3. ¿Qué código limpio, tipado y con docstrings crear?\n"
                        "4. ¿Qué ejemplo práctico y casos edge incluir?\n\n"
                        "DESPUÉS del razonamiento, crea la ficha cognitiva:\n\n"
                        "Eres un desarrollador experto en %s. Analiza este texto y crea una ficha cognitiva para resolver problemas de programacion sobre '%s':\n\n"
                        "1. Definicion operativa clara del concepto de programacion.\n"
                        "2. Principio y mecanismo de funcionamiento (algoritmos, patrones, complejidad Big O).\n"
                        "3. Esquema conceptual en bloque ```mermaid (graph TD o flowchart LR).\n"
                        "4. Codigo de aplicacion limpio, tipado, con docstrings y manejo de errores.\n"
                        "5. Ejemplo practico de aplicacion y resolucion.\n\n"
                        "Texto de investigacion:\n%s"
                    ) % (nombre, tema, web[:4000])
                elif es_idiomas:
                    prompt_estudio = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué idioma y qué aspecto gramatical se investiga?\n"
                        "2. ¿Qué traducción, pronunciación y reglas gramaticales aplicar?\n"
                        "3. ¿Qué esquema visual Mermaid (conjugaciones, niveles CEFR) crear?\n"
                        "4. ¿Qué ejemplos de frases, falsos amigos y ejercicio práctico incluir?\n\n"
                        "DESPUÉS del razonamiento, crea la ficha cognitiva:\n\n"
                        "Eres un profesor de idiomas y linguista experto en %s. Analiza este texto y crea una ficha cognitiva para aprender este idioma:\n\n"
                        "1. Traduccion y significado con pronunciacion aproximada.\n"
                        "2. Gramatica esencial: familia, escritura, fonetica, reglas gramaticales clave.\n"
                        "3. Esquema visual en bloque ```mermaid con conjugaciones o estructura del idioma.\n"
                        "4. Ejemplos de frases reales en contexto y falsos amigos con el espanol.\n"
                        "5. Ejercicio practico breve para reforzar el aprendizaje.\n\n"
                        "Texto de investigacion:\n%s"
                    ) % (nombre, tema, web[:4000])
                else:
                    prompt_estudio = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué concepto se investiga y qué necesita el usuario?\n"
                        "2. ¿Qué principio y mecanismo de funcionamiento explicar?\n"
                        "3. ¿Qué esquema conceptual Mermaid ilustraría el tema?\n"
                        "4. ¿Qué ejemplo práctico de aplicación incluir?\n\n"
                        "DESPUÉS del razonamiento, crea la ficha cognitiva:\n\n"
                        "Analiza en espanol este texto y crea una ficha cognitiva para resolver problemas sobre '%s':\n"
                        "1. Definicion operativa clara.\n"
                        "2. Principio y mecanismo de funcionamiento.\n"
                        "3. Esquema conceptual en bloque ```mermaid (graph TD o flowchart LR).\n"
                        "4. Ejemplo practico de aplicacion y resolucion.\n\n"
                        "Texto de investigacion:\n%s"
                    ) % (tema, web[:4000])
                prompt_estudio += self._bloque_conocimiento()
                resumen = self.consultar_ollama(prompt_estudio)
                fuente = "autonomia:web"
            else:
                self.notificar_estado("Autonomia: consultando al modelo de IA...", True)
                prompt_estudio = (
                    "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                    "1. ¿Qué concepto se investiga y qué necesita el usuario?\n"
                    "2. ¿Qué principio y mecanismo de funcionamiento explicar?\n"
                    "3. ¿Qué esquema conceptual Mermaid ilustraría el tema?\n"
                    "4. ¿Qué ejemplo práctico de aplicación incluir?\n\n"
                    "DESPUÉS del razonamiento, crea la ficha cognitiva:\n\n"
                    "Crea una ficha cognitiva en espanol sobre '%s' orientada a resolucion de problemas:\n"
                    "1. Definicion operativa.\n"
                    "2. Principio y mecanismo.\n"
                    "3. Esquema conceptual en bloque ```mermaid.\n"
                    "4. Ejemplo practico de aplicacion y resolucion."
                ) % tema
                prompt_estudio += self._bloque_conocimiento()
                resumen = self.consultar_ollama(prompt_estudio)
                fuente = "autonomia:modelo"
            if resumen.startswith("Error con "):
                autonomia.marcar(pendiente["id"], "error", ruta)
                return
            memoria.guardar_aprendizaje(tema, resumen, self.esp["nombre"], img, fuente, ruta)
            memoria.guardar_concepto(tema, self.esp_clave, resumen[:300], ruta=ruta)
            autonomia.marcar(pendiente["id"], "hecho", ruta)
            autonomia.registrar_tarea("estudio", tema, ruta)
            if pendiente.get("motivo") != "repaso":
                autonomia.completar_leccion(tema, self.esp_clave, ruta)
            self._push_bib()
            self._push_auto()
            self.enviar_respuesta_ui("AUTONOMIA", "Aprendi por mi cuenta: %s\n\n%s" % (tema, resumen), img)
            self.notificar_estado("Autonomia: estudio completado", False)
        except Exception:
            autonomia.marcar(pendiente["id"], "error", ruta)
        finally:
            self._ocupado.clear()

    def iniciar_proceso(self, modo, pregunta, idioma=None, formato="auto"):
        self._detener_generacion.clear()
        memoria.guardar_mensaje_chat(self.esp_clave, "VOS", pregunta)
        threading.Thread(target=self._ejecutar_tarea, args=(modo, pregunta, idioma, formato), daemon=True).start()
        return True

    @staticmethod
    def _diversificar(fragmentos, maximo_por_doc=2):
        contador = {}
        preferidos = []
        resto = []
        for frag in fragmentos:
            clave = frag.get("titulo") or frag.get("origen") or ""
            if contador.get(clave, 0) < maximo_por_doc:
                contador[clave] = contador.get(clave, 0) + 1
                preferidos.append(frag)
            else:
                resto.append(frag)
        return preferidos + resto

    def _contexto_biblioteca(self, pregunta, limite=6, idioma=None):
        compacto = self.esp_clave in ("electronica", "idiomas")
        if compacto and limite > 5:
            limite = 5
        if self.esp.get("bases"):
            fragmentos = memoria.buscar_fragmentos_en_bases_expandido(pregunta, self._rutas_bases(), limite=limite * 3)
        else:
            candidatos = limite * 4 if idioma else limite * 3
            fragmentos = memoria.buscar_fragmentos_expandido(pregunta, limite=candidatos)
        if idioma:
            filtrados = filtrar_por_idioma(fragmentos, idioma)
            if filtrados:
                fragmentos = filtrados
        fragmentos = self._diversificar(fragmentos)[:limite]
        if not fragmentos:
            return "", [], 0
        partes = []
        fuentes = []
        for i, frag in enumerate(fragmentos, 1):
            etiqueta = frag["titulo"] or "Documento"
            if frag.get("base"):
                etiqueta += " · " + frag["base"]
            partes.append("[%d] %s (%s):\n%s" % (
                i, etiqueta, frag["origen"], frag["texto"][:700 if compacto else 1000]
            ))
            fuentes.append("[%d] %s" % (i, etiqueta))
        return "\n\n".join(partes)[:5000 if compacto else 7000], fuentes, fragmentos[0].get("puntaje", 0)

    def _ejecutar_tarea(self, modo, pregunta, idioma=None, formato="auto"):
        nombre = self.esp["nombre"]
        ruta = memoria.obtener_nombre_base()
        self._contexto_consulta = ""
        self._ocupado.set()
        try:
            if modo == "consultar":
                self.notificar_estado("1/4 Analizando red conceptual y biblioteca...", True)
                limite_ctx = 4 if self.esp_clave == "idiomas" else 6
                contexto, fuentes, mejor = self._contexto_biblioteca(pregunta, limite=limite_ctx, idioma=idioma)
                self._contexto_consulta = contexto or ""
                if self.esp.get("bases"):
                    recuerdos = memoria.buscar_en_memoria_en_bases(pregunta, self._rutas_bases())
                else:
                    recuerdos = memoria.buscar_en_memoria(pregunta)
                contexto_memoria = "\n".join(
                    "- %s: %s" % (r["tema"], r["resumen"][:400]) for r in recuerdos[:3]
                )
                grafo = memoria.buscar_grafo_conceptos(pregunta, limite=4, ruta=ruta)
                contexto_grafo = memoria.formatear_grafo_para_prompt(grafo)

                if contexto or contexto_memoria or contexto_grafo:
                    self.notificar_estado("2/4 Razonando y estructurando esquema con %s..." % self.esp["modelo"], True)
                    es_prog = nombre.lower() == "programacion"
                    es_idiomas = nombre.lower() == "idiomas"
                    es_electronica = self.esp_clave == "electronica"
                    es_musica = self.esp_clave == "musica"
                    if es_prog:
                        prompt = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio antes de responder:\n"
                            "1. ¿Qué necesita exactamente el usuario?\n"
                            "2. ¿Qué información del contexto de biblioteca es relevante y qué no?\n"
                            "3. ¿Cuál es el mejor enfoque algorítmico o de arquitectura para este problema?\n"
                            "4. ¿Qué pasos lógicos seguir para llegar a la solución?\n"
                            "5. ¿Qué casos edge o errores potenciales advertir?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final siguiendo la estructura obligatoria:\n\n"
                            "Eres un desarrollador senior experto en %s. Responde SIEMPRE en espanol tecnico y claro.\n\n"
                            "No te limites a repetir texto: organiza, deduce y resuelve paso a paso.\n\n"
                            "Estructura obligatoria:\n"
                            "1. **Concepto Clave y Diagnostico**: explicacion clara del concepto o problema de programacion.\n"
                            "2. **Principios y Funcionamiento**: como opera, algoritmos involucrados, complejidad (Big O), patrones de diseno.\n"
                            "3. **Esquema Conceptual (Mermaid)**: bloque ```mermaid (graph TD, flowchart LR, sequenceDiagram) que represente arquitectura, flujo de datos o flujo de control.\n"
                            "4. **Codigo de Aplicacion**: codigo limpio, con tipado estatico (type hints), docstrings, manejo de errores y ejemplo ejecutable.\n"
                            "5. **Puntos Criticos**: errores tipicos, vulnerabilidades, advertencias de rendimiento.\n\n"
                            "Contexto de biblioteca:\n%s\n\nMemoria y red conceptual:\n%s\n\nPregunta: %s"
                        ) % (
                            nombre,
                            contexto or "(sin biblioteca)",
                            (contexto_memoria + "\n" + contexto_grafo).strip() or "(sin memoria previa)",
                            pregunta,
                        )
                    elif es_idiomas:
                        prompt = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio antes de responder:\n"
                            "1. ¿Qué idioma pregunta el usuario y qué necesita exactamente?\n"
                            "2. ¿Qué información del contexto de la biblioteca de idiomas es relevante?\n"
                            "3. ¿Qué reglas gramaticales, fonética o escritura aplicar?\n"
                            "4. ¿Qué ejemplos prácticos y falsos amigos destacar?\n"
                            "5. ¿Qué ejercicio breve reforzar el aprendizaje?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final siguiendo la estructura obligatoria:\n\n"
                            "Eres un profesor de idiomas y linguista experto en %s. Respondes en espanol para un hispanohablante.\n\n"
                            "No mezcles idiomas en la respuesta (salvo comparacion explicita). Usa solo fragmentos del idioma preguntado.\n\n"
                            "Estructura obligatoria:\n"
                            "1. **Traduccion y Significado**: traduccion natural, pronunciacion aproximada en sílabas espanolas, registro (formal/informal), nivel CEFR estimado (A1-C2).\n"
                            "2. **Gramatica y Estructura**: familia linguistica, escritura, fonetica clave, reglas gramaticales esenciales.\n"
                            "3. **Esquema Visual (Mermaid)**: bloque ```mermaid que muestre conjugaciones, niveles CEFR o relaciones entre conceptos del idioma.\n"
                            "4. **Uso en Contexto**: ejemplos de frases reales, falsos amigos con el espanol, variantes dialectales.\n"
                            "5. **Ejercicio Practico**: actividad breve para practicar lo aprendido.\n\n"
                            "Contexto de biblioteca:\n%s\n\nMemoria y red conceptual:\n%s\n\nPregunta: %s"
                        ) % (
                            nombre,
                            contexto or "(sin biblioteca)",
                            (contexto_memoria + "\n" + contexto_grafo).strip() or "(sin memoria previa)",
                            pregunta,
                        )
                    elif es_electronica:
                        prompt = (
                            GUIA_ELECTRONICA
                            + "Cita fuentes [n] del contexto cuando las uses.\n\n"
                            "Contexto de biblioteca:\n%s\n\nMemoria y red conceptual:\n%s\n\nPregunta: %s"
                        ) % (
                            contexto or "(sin biblioteca)",
                            (contexto_memoria + "\n" + contexto_grafo).strip() or "(sin memoria previa)",
                            pregunta,
                        )
                    elif es_musica:
                        prompt = (
                            GUIA_MUSICA
                            + "Cita fuentes [n] del contexto cuando las uses.\n\n"
                            "Contexto de biblioteca:\n%s\n\nMemoria y red conceptual:\n%s\n\nPregunta: %s"
                        ) % (
                            contexto or "(sin biblioteca)",
                            (contexto_memoria + "\n" + contexto_grafo).strip() or "(sin memoria previa)",
                            pregunta,
                        )
                    else:
                        prompt = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio antes de responder:\n"
                            "1. ¿Qué pregunta hace el usuario y qué necesita resolver?\n"
                            "2. ¿Qué información del contexto es relevante y qué no?\n"
                            "3. ¿Cuál es el mejor enfoque para abordar el problema?\n"
                            "4. ¿Qué pasos lógicos seguir para la solución?\n"
                            "5. ¿Qué advertencias o puntos críticos incluir?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final siguiendo la estructura obligatoria:\n\n"
                            "Eres un asistente analitico avanzado especialista en %s. Responde en espanol con profundidad tecnica.\n\n"
                            "No te limites a repetir texto: organiza las ideas, deduce la solucion y genera esquemas visuales.\n\n"
                            "Estructura obligatoria de tu respuesta:\n"
                            "1. **Concepto Clave y Diagnostico**: explicacion clara del concepto o problema.\n"
                            "2. **Principios y Funcionamiento**: como opera y fundamentos (cita fuentes [n] si provienen de la biblioteca).\n"
                            "3. **Esquema Conceptual (Mermaid)**: incluye un bloque ```mermaid (graph TD, flowchart LR, sequenceDiagram o stateDiagram) que represente visualmente la estructura, flujo o relacion de componentes.\n"
                            "4. **Resolucion Practica**: ejemplo concreto paso a paso o codigo de aplicacion.\n"
                            "5. **Puntos Criticos**: errores tipicos o advertencias practicas.\n\n"
                            "Contexto de biblioteca:\n%s\n\nMemoria y red conceptual:\n%s\n\nPregunta: %s"
                        ) % (
                            nombre,
                            contexto or "(sin biblioteca)",
                            (contexto_memoria + "\n" + contexto_grafo).strip() or "(sin memoria previa)",
                            pregunta,
                        )
                    origen = "Biblioteca" if contexto else "Base Local"
                    consulta_id = autonomia.registrar_consulta(pregunta, self.esp_clave, len(fuentes), mejor, ruta)
                    self.stream_generar_respuesta(prompt, "%s (%s)" % (nombre, origen), "", consulta_id, fuentes, formato, pregunta)
                    self.notificar_estado("Listo (%s)" % origen, False)
                    return

                self.notificar_estado("2/4 Buscando en la web para estructurar...", True)
                web, img_b64 = investigador.buscar_en_internet(pregunta)
                if web:
                    self._contexto_consulta = web[:4500]
                    self.notificar_estado("3/4 Analizando y creando ficha conceptual...", True)
                    consulta_id = autonomia.registrar_consulta(pregunta, self.esp_clave, 1, 0, ruta)
                    es_prog = nombre.lower() == "programacion"
                    es_idiomas = nombre.lower() == "idiomas"
                    es_electronica = self.esp_clave == "electronica"
                    es_musica = self.esp_clave == "musica"
                    if es_prog:
                        prompt_web = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                            "1. ¿Qué concepto de programacion se consulta en este texto?\n"
                            "2. ¿Qué algoritmos, patrones o estructuras de datos son relevantes?\n"
                            "3. ¿Cuál es la complejidad Big O temporal y espacial?\n"
                            "4. ¿Qué código de aplicación limpia y tipada resolvería el problema?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                            "Eres un especialista en programacion. Analiza este texto sobre '%s' y resuelve la consulta:\n\n"
                            "1. **Sintesis Tecnica**: explicacion clara del concepto de programacion.\n"
                            "2. **Esquema Visual**: bloque ```mermaid (flowchart TD o graph LR) que ilustre el algoritmo o arquitectura.\n"
                            "3. **Codigo de Aplicacion**: implementacion limpia, tipada, con docstrings y manejo de errores.\n"
                            "4. **Complejidad**: analisis de Big O temporal y espacial si aplica.\\n\\n"
                            "Texto de investigacion:\\n%s"
                        ) % (pregunta, web[:4500])
                    elif es_idiomas:
                        prompt_web = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                            "1. ¿Qué idioma y qué aspecto gramatical se consulta en este texto?\n"
                            "2. ¿Qué traducción natural y pronunciación aproximada aplicar?\n"
                            "3. ¿Qué reglas gramaticales esenciales explicar?\n"
                            "4. ¿Qué ejemplos de frases reales y falsos amigos destacar?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                            "Eres un profesor de idiomas y linguista experto. Analiza este texto sobre '%s' en espanol:\n\n"
                            "1. **Traduccion y Pronunciacion**: traduccion natural y pronunciacion aproximada.\n"
                            "2. **Gramatica Esencial**: reglas gramaticales clave, orden de palabras, conjugacion si aplica.\n"
                            "3. **Esquema Visual**: bloque ```mermaid con la estructura del idioma o conjugaciones.\n"
                            "4. **Uso en Contexto**: frases de ejemplo, falsos amigos con el espanol, registro y variantes.\n\n"
                            "Texto de investigacion:\\n%s"
                        ) % (pregunta, web[:4500])
                    elif es_electronica:
                        prompt_web = (
                            GUIA_ELECTRONICA
                            + "Usa este texto como fuente principal; aclara lo que no surja de el.\n\n"
                            "Texto de investigacion:\n%s\n\nPregunta: %s"
                        ) % (web[:4500], pregunta)
                    elif es_musica:
                        prompt_web = (
                            GUIA_MUSICA
                            + "Usa este texto como fuente principal; aclara lo que no surja de el.\n\n"
                            "Texto de investigacion:\n%s\n\nPregunta: %s"
                        ) % (web[:4500], pregunta)
                    else:
                        prompt_web = (
                            "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                            "1. ¿Qué concepto se consulta en este texto y qué necesita el usuario?\n"
                            "2. ¿Qué información es relevante y cómo estructurarla?\n"
                            "3. ¿Qué esquema visual (Mermaid) ilustraría mejor el concepto?\n"
                            "4. ¿Qué aplicación práctica o caso resolutivo extraer?\n\n"
                            "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                            "Eres un especialista analitico en %s. Analiza este texto sobre '%s' y resuelve la consulta organizando las ideas:\n\n"
                            "1. **Sintesis y Principios**: explicacion tecnica clara.\n"
                            "2. **Esquema Visual**: incluye un bloque ```mermaid (flowchart TD o graph LR) para ilustrar el concepto.\n"
                            "3. **Aplicacion o Resolucion**: caso practico o resolucion de problemas.\n\n"
                            "Texto de investigacion:\\n%s"
                        ) % (nombre, pregunta, web[:4500])
                    respuesta = self.stream_generar_respuesta(prompt_web, "%s (Web y Guardado)" % nombre, img_b64, consulta_id, None, formato, pregunta)
                    memoria.guardar_aprendizaje(pregunta, respuesta, nombre, img_b64, "web")
                    memoria.guardar_concepto(pregunta, self.esp_clave, respuesta[:300], ruta=ruta)
                    self.notificar_estado("Listo (Web y guardado)", False)
                    return

                autonomia.encolar(pregunta, "sin_fuentes", ruta)
                self._push_auto()
                self.notificar_estado("2/4 Razonando con modelo %s..." % self.esp["modelo"], True)
                consulta_id = autonomia.registrar_consulta(pregunta, self.esp_clave, 0, 0, ruta)
                es_prog = nombre.lower() == "programacion"
                es_idiomas = nombre.lower() == "idiomas"
                es_electronica = self.esp_clave == "electronica"
                if es_prog:
                    prompt_directo = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué problema o concepto de programacion se plantea?\n"
                        "2. ¿Qué algoritmos, patrones o complejidad Big O aplicar?\n"
                        "3. ¿Qué código limpio, tipado y con manejo de errores escribir?\n"
                        "4. ¿Qué casos edge o errores comunes advertir?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un desarrollador experto en %s. Responde en espanol con profundidad tecnica:\n\n"
                        "1. **Explicacion y Fundamentos**\n"
                        "2. **Esquema Conceptual**: bloque ```mermaid que ilustre la relacion de componentes o flujo del algoritmo.\n"
                        "3. **Codigo de Aplicacion**: implementacion limpia, tipada, con docstrings y ejemplo ejecutable.\n"
                        "4. **Complejidad y Puntos Criticos**: Big O y errores comunes.\n\n"
                        "Pregunta: %s"
                    ) % (nombre, pregunta)
                elif es_idiomas:
                    prompt_directo = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué idioma y qué aspecto se pregunta?\n"
                        "2. ¿Qué traducción natural y pronunciación aproximada aplicar?\n"
                        "3. ¿Qué reglas gramaticales esenciales explicar?\n"
                        "4. ¿Qué ejemplos de frases reales y falsos amigos destacar?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un profesor de idiomas y linguista experto en %s. Respondes en espanol para hispanohablantes:\n\n"
                        "1. **Traduccion y Significado**\n"
                        "2. **Gramatica y Estructura**: reglas esenciales, escritura, fonetica.\n"
                        "3. **Esquema Visual**: bloque ```mermaid que ilustre conceptos del idioma.\n"
                        "4. **Uso en Contexto**: ejemplos de frases, falsos amigos, registro formal/informal.\n\n"
                        "Pregunta: %s"
                    ) % (nombre, pregunta)
                elif es_electronica:
                    prompt_directo = (
                        GUIA_ELECTRONICA
                        + "Responde con tu conocimiento tecnico, sin fuentes externas.\n\n"
                        "Pregunta: %s"
                    ) % pregunta
                else:
                    prompt_directo = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué pregunta hace el usuario y qué necesita resolver?\n"
                        "2. ¿Qué información es relevante y cómo estructurarla?\n"
                        "3. ¿Qué esquema visual (Mermaid) ilustraría mejor la respuesta?\n"
                        "4. ¿Qué pasos lógicos seguir para la resolución?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un asistente analitico en %s. Responde en espanol organizando las ideas:\n"
                        "1. **Explicacion y Fundamentos**\n"
                        "2. **Esquema Conceptual**: incluye un bloque ```mermaid que ilustre la relacion de ideas o componentes.\n"
                        "3. **Resolucion / Aplicacion paso a paso**\n\n"
                        "Pregunta: %s"
                    ) % (nombre, pregunta)
                respuesta = self.stream_generar_respuesta(prompt_directo, "%s (Razonamiento)" % nombre, img_b64, consulta_id, None, formato, pregunta)
                memoria.guardar_aprendizaje(pregunta, respuesta, nombre, img_b64, "modelo")
                memoria.guardar_concepto(pregunta, self.esp_clave, respuesta[:300], ruta=ruta)
                self.notificar_estado("Listo (Guardado)", False)

                return

            elif modo == "biblioteca":
                self.notificar_estado("1/3 Buscando en biblioteca y grafo...", True)
                contexto, fuentes, mejor = self._contexto_biblioteca(pregunta, limite=8)
                self._contexto_consulta = contexto or ""
                if not contexto:
                    autonomia.encolar(pregunta, "sin_fuentes", ruta)
                    self._push_auto()
                    self.notificar_estado("Sin resultados en biblioteca", False)
                    self.enviar_respuesta_ui("SISTEMA", "No hay documentos que coincidan. Importa archivos, una carpeta o usa Sembrar base.", "")
                    return
                self.notificar_estado("2/3 Estructurando respuesta y esquema...", True)
                es_prog = nombre.lower() == "programacion"
                es_idiomas = nombre.lower() == "idiomas"
                es_electronica = self.esp_clave == "electronica"
                if es_prog:
                    prompt_bib = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué concepto de programacion citan las fuentes [n] del contexto?\n"
                        "2. ¿Qué algoritmos, complejidad Big O o patrones de diseño aplicar?\n"
                        "3. ¿Qué código limpio, tipado y con docstrings resolvería el problema?\n"
                        "4. ¿Qué casos edge o errores comunes advertir?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un especialista en programacion. Responde con este contexto de la biblioteca citando [n].\n\n"
                        "1. **Fundamentos y Citas**: explica con precision citando las fuentes numeradas [n].\n"
                        "2. **Esquema Visual**: bloque ```mermaid (graph TD o flowchart LR) con la estructura de los conceptos citados.\n"
                        "3. **Codigo de Aplicacion**: implementacion limpia, tipada, con docstrings y manejo de errores.\n"
                        "4. **Complejidad y Puntos Criticos**: analisis de Big O y errores comunes.\n\n"
                        "Contexto:\n%s\n\nPregunta: %s"
                    ) % (nombre, contexto, pregunta)
                elif es_idiomas:
                    prompt_bib = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué idioma y qué aspecto gramatical citan las fuentes [n]?\n"
                        "2. ¿Qué traducción natural y pronunciación aproximada aplicar?\n"
                        "3. ¿Qué reglas gramaticales esenciales y esquema visual Mermaid usar?\n"
                        "4. ¿Qué ejemplos de frases reales, falsos amigos y variantes destacar?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un profesor de idiomas y linguista experto en %s. Responde con el contexto de la biblioteca citando [n].\n\n"
                        "1. **Fundamentos y Citas**: explica con precision citando las fuentes numeradas [n].\n"
                        "2. **Esquema Visual**: bloque ```mermaid con la estructura visual de los conceptos del idioma.\n"
                        "3. **Traduccion y Uso en Contexto**: traduccion natural, pronunciacion, ejemplos de frases reales.\n"
                        "4. **Falsos Amigos y Variantes**: alertas de confusiones con el espanol y variantes dialectales.\n\n"
                        "Contexto:\n%s\n\nPregunta: %s"
                    ) % (nombre, contexto, pregunta)
                elif es_electronica:
                    prompt_bib = (
                        GUIA_ELECTRONICA
                        + "Responde con el contexto de la biblioteca citando [n].\n\n"
                        "Contexto:\n%s\n\nPregunta: %s"
                    ) % (contexto, pregunta)
                else:
                    prompt_bib = (
                        "PRIMER PASO - Razonamiento interno (cadena de pensamiento): analiza en silencio:\n"
                        "1. ¿Qué conceptos citan las fuentes [n] del contexto de biblioteca?\n"
                        "2. ¿Qué información es relevante y cómo estructurarla?\n"
                        "3. ¿Qué esquema visual Mermaid ilustraría mejor los conceptos?\n"
                        "4. ¿Cómo aplicar la teoría a la solución concreta del problema?\n\n"
                        "DESPUÉS del razonamiento, escribe la respuesta final:\n\n"
                        "Eres un especialista en %s. Responde con este contexto de la biblioteca citando [n].\n\n"
                        "1. **Fundamentos y Citas**: explica con precision citando las fuentes numeradas [n].\n"
                        "2. **Esquema Visual**: incluye un bloque ```mermaid (graph TD o flowchart LR) con la estructura visual de los conceptos citados.\n"
                        "3. **Resolucion del Problema**: aplica la teoría a la solución concreta del caso planteado.\n\n"
                        "Contexto:\n%s\n\nPregunta: %s"
                    ) % (nombre, contexto, pregunta)
                consulta_id = autonomia.registrar_consulta(pregunta, self.esp_clave, len(fuentes), mejor, ruta)
                self.stream_generar_respuesta(prompt_bib, "%s (Biblioteca)" % nombre, "", consulta_id, fuentes, formato, pregunta)
                self.notificar_estado("Listo (Biblioteca)", False)

            elif modo == "cruzar":
                self.notificar_estado("1/2 Seleccionando conceptos interdisciplinarios...", True)
                if self.esp.get("bases"):
                    todos = memoria.obtener_temas_en_bases(self._rutas_bases())
                else:
                    todos = memoria.obtener_todo_el_conocimiento()
                if len(todos) < 2:
                    self.notificar_estado("Se necesitan al menos 2 temas", False)
                    self.enviar_respuesta_ui("SISTEMA", "Necesitas al menos 2 temas guardados para cruzar datos.", "")
                    return
                palabras_q = [p for p in re.findall(r"\w{4,}", pregunta.lower())]
                relevantes = [t for t in todos if any(p in (t.get("tema", "") + " " + t.get("resumen", "")).lower() for p in palabras_q)]
                if len(relevantes) < 4:
                    relevantes = relevantes + [t for t in todos if t not in relevantes][:8]
                else:
                    relevantes = relevantes[:10]
                base_cruce = "\n\n".join(
                    "- [%s] %s: %s" % (t.get("base", "General").replace(".db", ""), t["tema"], t["resumen"][:350])
                    for t in relevantes
                )
                self._contexto_consulta = base_cruce
                self.notificar_estado("2/2 Sintetizando analogias y esquema de conexion...", True)
                prompt_cruzar = (
                    "Eres un especialista en pensamiento interdisciplinario, sintesis de conceptos y resolucion de problemas entre areas (Idiomas, Electronica, Programacion, Musica).\n\n"
                    "Cruza y conecta las materias para responder:\n"
                    "1. **Puente Analogico**: que principios, logica o estructuras comunes conectan las materias involucradas.\n"
                    "2. **Esquema Visual de Conexion (Mermaid)**: incluye un diagrama ```mermaid (graph TD o flowchart LR) que muestre visualmente como se conectan los conceptos de cada area.\n"
                    "3. **Resolucion Integrada**: responde a la consulta aplicando la combinacion de estas disciplinas paso a paso.\n\n"
                    "Conceptos seleccionados:\n%s\n\nPregunta a cruzar: %s"
                ) % (base_cruce, pregunta)
                consulta_id = autonomia.registrar_consulta(pregunta, self.esp_clave, 0, 0, ruta)
                self.stream_generar_respuesta(prompt_cruzar, "%s (Cruce de Datos)" % nombre, "", consulta_id, None, formato, pregunta)
                self.notificar_estado("Listo (Cruce completado)", False)
        except Exception as e:
            self.notificar_estado("Error en el proceso", False)
            self.enviar_respuesta_ui("ERROR", str(e), "")
        finally:
            self._ocupado.clear()

    def obtener_estilo_personalizado(self):
        ruta = os.path.join(memoria.BASE_DIR, "estilo_personalizado.json")
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"css": "", "instruccion": ""}

    def guardar_estilo_personalizado(self, css, instruccion=""):
        ruta = os.path.join(memoria.BASE_DIR, "estilo_personalizado.json")
        datos = {"css": css or "", "instruccion": instruccion or ""}
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        return {"ok": True, "mensaje": "Estilo guardado correctamente"}

    def procesar_instruccion_estilo(self, instruccion):
        """Convierte una instruccion en lenguaje natural a CSS usando el modelo actual."""
        prompt = (
            "Eres un experto en CSS y diseno de interfaces. Converti la siguiente instruccion en lenguaje natural a codigo CSS valido.\n\n"
            "INSTRUCCION: %s\n\n"
            "REGLAS:\n"
            "- Genera SOLO codigo CSS, sin explicaciones, sin markdown, sin bloques ```css.\n"
            "- Usa selectores especificos de esta app (botones, paneles, chat, fondo, inputs, etc).\n"
            "- No uses !important salvo que sea estrictamente necesario.\n"
            "- Mantiene la legibilidad y accesibilidad.\n"
            "- El CSS debe funcionar en pywebview (motor web de Windows).\n\n"
            "Responde solo con el CSS puro."
        ) % instruccion

        try:
            css = self.consultar_ollama(prompt)
            if css.startswith("Error con "):
                return {"ok": False, "mensaje": css, "css": ""}
            css = css.replace("```css", "").replace("```", "").strip()
            return {"ok": True, "css": css, "mensaje": "CSS generado desde la instruccion"}
        except Exception as e:
            return {"ok": False, "mensaje": str(e), "css": ""}

    def aplicar_estilo_dinamico(self, css):
        """Guarda y notifica al frontend para aplicar el CSS dinamicamente."""
        if not css:
            return {"ok": False, "mensaje": "CSS vacio"}
        self.guardar_estilo_personalizado(css)
        if webview.windows:
            payload = json.dumps(css)
            webview.windows[0].evaluate_js("aplicarEstiloPersonalizado(%s)" % payload)
        return {"ok": True, "mensaje": "Estilo aplicado a la interfaz"}

    def restaurar_estilo_defecto(self):
        ruta = os.path.join(memoria.BASE_DIR, "estilo_personalizado.json")
        if os.path.exists(ruta):
            try:
                os.remove(ruta)
            except Exception:
                pass
        if webview.windows:
            webview.windows[0].evaluate_js("restaurarEstiloDefecto()")
        return {"ok": True, "mensaje": "Estilo restaurado por defecto"}


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    api = ApiBackend()
    webview.create_window("Mi Asistente Modular", url=ruta_recurso("interfaz.html"), js_api=api, width=1080, height=780)
    webview.start()
