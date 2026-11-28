import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import requests

FIZZBUZZ = "\n".join(
    "FizzBuzz" if n % 15 == 0 else "Fizz" if n % 3 == 0 else "Buzz" if n % 5 == 0 else str(n)
    for n in range(1, 16)
)

TAREAS = [
    {
        "id": "suma_cuadrados",
        "tipo": "generar",
        "prompt": "Escribe un script de Python que calcule e imprima unicamente la suma de los cuadrados de los numeros del 1 al 10 inclusive.",
        "esperado": "385",
    },
    {
        "id": "fizzbuzz",
        "tipo": "generar",
        "prompt": "Escribe un script de Python que imprima los numeros del 1 al 15, uno por linea. Para multiplos de 3 imprime Fizz, para multiplos de 5 imprime Buzz y para multiplos de ambos imprime FizzBuzz.",
        "esperado": FIZZBUZZ,
    },
    {
        "id": "csv_total",
        "tipo": "generar",
        "prompt": 'Escribe un script de Python que parsee este texto CSV y calcule la suma de la columna precio, imprimiendo unicamente el numero total.\n\nnombre,precio\npan,10\nleche,25\nhuevos,25',
        "esperado": "60",
    },
    {
        "id": "contar_hola",
        "tipo": "generar",
        "prompt": 'Escribe un script de Python que cuente cuantas veces aparece la palabra "hola" en el texto "hola mundo hola python mundo hola" e imprima solo el numero.',
        "esperado": "3",
    },
    {
        "id": "rango_off_by_one",
        "tipo": "corregir",
        "prompt": 'Este script deberia imprimir 55 pero imprime 45:\n\n```python\nprint(sum(range(1, 10)))\n```\n\nCorregilo para que imprima exactamente 55.',
        "esperado": "55",
    },
    {
        "id": "default_mutable",
        "tipo": "corregir",
        "prompt": 'Este script imprime [1] y despues [1, 2], pero deberia imprimir [1] y [2], porque cada llamada sin lista debe empezar con una lista nueva:\n\n```python\ndef agregar(x, lista=[]):\n    lista.append(x)\n    return lista\n\nprint(agregar(1))\nprint(agregar(2))\n```\n\nCorregilo manteniendo dos print separados, con esa salida exacta.',
        "esperado": "[1]\n[2]",
    },
    {
        "id": "concatenar_int",
        "tipo": "corregir",
        "prompt": 'Este script falla con "TypeError: can only concatenate str (not \\"int\\") to str":\n\n```python\nedad = 30\nprint("Edad: " + edad)\n```\n\nCorregilo para que imprima exactamente "Edad: 30".',
        "esperado": "Edad: 30",
    },
    {
        "id": "promedio_vacio",
        "tipo": "corregir",
        "prompt": "Este script falla con ZeroDivisionError al llamar con una lista vacia:\n\n```python\ndef promedio(numeros):\n    return sum(numeros) / len(numeros)\n\nprint(promedio([]))\n```\n\nCorregilo para que con una lista vacia imprima 0 y siga funcionando con listas con datos. El script debe imprimir unicamente el resultado de promedio([]); no agregues llamadas de prueba.",
        "esperado": "0",
    },
    {
        "id": "explica_append",
        "tipo": "explicar",
        "prompt": "Explica en una sola frase que hace el metodo append de una lista en Python. No escribas codigo.",
        "claves": ["agrega", "final", "lista"],
    },
    {
        "id": "explica_tupla",
        "tipo": "explicar",
        "prompt": "Explica en una sola frase la diferencia entre una lista y una tupla en Python. No escribas codigo.",
        "claves": ["mutable", "inmutable", "modificar", "no cambia"],
    },
    {
        "id": "explica_dict",
        "tipo": "explicar",
        "prompt": "Explica en una sola frase que es un diccionario en Python. No escribas codigo.",
        "claves": ["clave", "valor", "par"],
    },
    {
        "id": "explica_try",
        "tipo": "explicar",
        "prompt": "Explica en una sola frase para que sirve try/except en Python. No escribas codigo.",
        "claves": ["error", "excepcion", "fallo"],
    },
]

INSTRUCCION_CODIGO = "\n\nResponde unicamente con un bloque ```python con la solucion completa y ejecutable. No agregues texto fuera del bloque."


def extraer_codigo(texto):
    bloques = re.findall(r"```(?:python)?[ \t]*\r?\n(.*?)```", texto, re.S)
    if bloques:
        return bloques[-1].strip()
    bloques = re.findall(r"```(?:python)?(.*?)```", texto, re.S)
    if bloques:
        return bloques[-1].strip()
    return texto.strip()


def ejecutar(codigo):
    entorno = dict(os.environ)
    entorno["PYTHONIOENCODING"] = "utf-8"
    entorno["PYTHONUTF8"] = "1"
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "solucion.py")
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(codigo)
        try:
            proceso = subprocess.run(
                [sys.executable, ruta],
                cwd=carpeta,
                capture_output=True,
                text=True,
                timeout=30,
                env=entorno,
            )
        except subprocess.TimeoutExpired:
            return False, "timeout de 30 s", ""
        salida = (proceso.stdout or "").replace("\r\n", "\n").strip()
        if proceso.returncode != 0:
            error = (proceso.stderr or "").strip()
            return False, "error al ejecutar: " + error[-400:], salida
        return True, "", salida


def consultar(url, modelo, prompt, max_tokens, timeout=600):
    cuerpo = {
        "model": modelo,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": 4096,
            "num_predict": max_tokens,
        },
    }
    respuesta = requests.post(url.rstrip("/") + "/api/generate", json=cuerpo, timeout=timeout)
    respuesta.raise_for_status()
    datos = respuesta.json()
    tokens = datos.get("eval_count") or 0
    duracion = (datos.get("eval_duration") or 0) / 1e9
    return datos.get("response", ""), tokens, duracion


def evaluar(tarea, texto):
    if tarea["tipo"] == "explicar":
        bajo = texto.lower()
        encontradas = [clave for clave in tarea["claves"] if clave in bajo]
        ok = len(encontradas) >= 2
        detalle = "claves: " + ", ".join(encontradas) if encontradas else "sin claves esperadas"
        return ok, detalle, ""
    codigo = extraer_codigo(texto)
    ejecuto, detalle, salida = ejecutar(codigo)
    if not ejecuto:
        return False, detalle, codigo
    if salida != tarea["esperado"]:
        return False, "salida: %r (esperado %r)" % (salida[:200], tarea["esperado"]), codigo
    return True, "", codigo


def main():
    analizador = argparse.ArgumentParser()
    analizador.add_argument("--modelo", default="mi-programador")
    analizador.add_argument("--url", default="http://127.0.0.1:11434")
    analizador.add_argument("--salida", default="resultados_modelo.json")
    args = analizador.parse_args()

    resultados = []
    total_tokens = 0
    total_tiempo = 0.0
    aciertos = 0
    inicio = time.time()

    print("Modelo: %s | Tareas: %d" % (args.modelo, len(TAREAS)), flush=True)

    for indice, tarea in enumerate(TAREAS, 1):
        prompt = tarea["prompt"]
        max_tokens = 160 if tarea["tipo"] == "explicar" else 500
        if tarea["tipo"] != "explicar":
            prompt += INSTRUCCION_CODIGO
        arranque = time.time()
        try:
            texto, tokens, duracion = consultar(args.url, args.modelo, prompt, max_tokens)
            ok, detalle, codigo = evaluar(tarea, texto)
        except Exception as error:
            texto, tokens, duracion = "", 0, 0.0
            ok, detalle, codigo = False, "fallo de consulta: %s" % error, ""
        segundos = round(time.time() - arranque, 1)
        velocidad = round(tokens / duracion, 2) if duracion else 0.0
        aciertos += 1 if ok else 0
        total_tokens += tokens
        total_tiempo += segundos
        resultados.append(
            {
                "id": tarea["id"],
                "tipo": tarea["tipo"],
                "ok": ok,
                "detalle": detalle,
                "segundos": segundos,
                "tokens": tokens,
                "tokens_por_segundo": velocidad,
                "codigo": codigo,
                "respuesta": texto[:2000],
            }
        )
        print(
            "[%d/%d] %-18s %s %5.1fs %5.2f tok/s %s"
            % (indice, len(TAREAS), tarea["id"], "OK  " if ok else "FALLA", segundos, velocidad, detalle),
            flush=True,
        )
        with open(args.salida, "w", encoding="utf-8") as archivo:
            json.dump(
                {
                    "modelo": args.modelo,
                    "fecha": time.strftime("%Y-%m-%d %H:%M"),
                    "aciertos": aciertos,
                    "total": len(resultados),
                    "segundos": round(time.time() - inicio, 1),
                    "resultados": resultados,
                },
                archivo,
                ensure_ascii=False,
                indent=2,
            )

    resumen = {
        "modelo": args.modelo,
        "aciertos": aciertos,
        "total": len(TAREAS),
        "porcentaje": round(100.0 * aciertos / len(TAREAS), 1),
        "tokens": total_tokens,
        "segundos": round(total_tiempo, 1),
        "tokens_por_segundo": round(total_tokens / total_tiempo, 2) if total_tiempo else 0.0,
    }
    print("RESUMEN " + json.dumps(resumen, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
