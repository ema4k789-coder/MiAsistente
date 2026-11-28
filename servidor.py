import json
import os
import socket
import threading
import time
import uuid

import uvicorn
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

import ajustes
import autonomia
import biblioteca
import memoria
import proveedores

MODELOS = {
    "idiomas": "mi-poliglota",
    "electronica": "mi-electronica",
    "programacion": "mi-programador",
    "musica": "mi-musica",
    "combinada": "mi-asistente",
}

BASES = {
    "idiomas": "idiomas.db",
    "electronica": "electronica.db",
    "programacion": "programacion.db",
    "musica": "musica.db",
    "combinada": ["idiomas.db", "electronica.db", "programacion.db", "musica.db", "conocimiento.db"],
}

MODELOS_OPENAI = (
    ("mi-poliglota", "idiomas"),
    ("mi-electronica", "electronica"),
    ("mi-programador", "programacion"),
    ("mi-musica", "musica"),
    ("mi-asistente", "combinada"),
)

ALIASES_MODELO = {}
for _nombre, _area in MODELOS_OPENAI:
    ALIASES_MODELO[_nombre] = _area
    ALIASES_MODELO[_area] = _area
ALIASES_MODELO["asistente"] = "combinada"
ALIASES_MODELO["poliglota"] = "idiomas"


def _normalizar_area(area):
    area = (area or "combinada").strip().lower()
    return area if area in BASES else "combinada"


def _ruta(nombre):
    return os.path.join(memoria.BASE_DIR, nombre)


def _rutas_area(area):
    area = _normalizar_area(area)
    valor = BASES[area]
    if isinstance(valor, list):
        return area, [_ruta(n) for n in valor if os.path.exists(_ruta(n))]
    ruta = _ruta(valor)
    if not os.path.exists(ruta):
        memoria.iniciar_memoria(ruta)
    return area, [ruta]


def _destino(area):
    if _normalizar_area(area) == "combinada":
        return _ruta("conocimiento.db")
    return _ruta(BASES[_normalizar_area(area)])


def _fragmentos(area, pregunta, limite):
    area, rutas = _rutas_area(area)
    if not rutas:
        return area, []
    if len(rutas) > 1:
        return area, memoria.buscar_fragmentos_en_bases(pregunta, rutas, limite=limite)
    return area, memoria.buscar_fragmentos(pregunta, limite=limite, ruta=rutas[0])


def _error_openai(mensaje, estado=400, tipo="invalid_request_error", codigo=None):
    return JSONResponse(
        status_code=estado,
        content={"error": {"message": mensaje, "type": tipo, "param": None, "code": codigo}},
    )


def _clave_invalida(request):
    token = ajustes.cargar()["api_token"]
    if not token:
        return None
    cabecera = request.headers.get("authorization", "")
    if cabecera.lower().startswith("bearer "):
        cabecera = cabecera[7:].strip()
    else:
        cabecera = request.headers.get("x-api-key", "")
    if cabecera == token:
        return None
    return _error_openai("Token invalido", 401, "invalid_request_error", "invalid_api_key")


def _contenido(mensaje):
    contenido = mensaje.get("content")
    if isinstance(contenido, list):
        return " ".join(
            str(parte.get("text") or "") for parte in contenido if isinstance(parte, dict)
        ).strip()
    return str(contenido or "").strip()


def _ultimo_usuario(mensajes):
    for mensaje in reversed(mensajes):
        if mensaje.get("role") == "user":
            texto = _contenido(mensaje)
            if texto:
                return texto[:2000]
    return ""


def _historial_previo(mensajes):
    lineas = []
    for mensaje in mensajes:
        if mensaje.get("role") in ("user", "assistant", "system"):
            texto = _contenido(mensaje)
            if texto:
                lineas.append("%s: %s" % (mensaje["role"], texto[:600]))
    return "\n".join(lineas[-6:-1]) if len(lineas) > 1 else ""


def _preparar_rag(pregunta, area, limite=4):
    area, fragmentos = _fragmentos(area, pregunta, limite)
    destino = _destino(area)
    if not fragmentos:
        autonomia.encolar(pregunta, "sin_fuentes", destino)
    partes = []
    fuentes = []
    for i, frag in enumerate(fragmentos, 1):
        etiqueta = frag["titulo"] or "Documento"
        if frag.get("base"):
            etiqueta += " · " + frag["base"]
        partes.append("[%d] %s (%s):\n%s" % (i, etiqueta, frag["origen"], frag["texto"][:1000]))
        fuentes.append("[%d] %s" % (i, etiqueta))
    contexto = "\n\n".join(partes)[:6000]
    mejor = fragmentos[0].get("puntaje", 0) if fragmentos else 0
    return contexto, fuentes, fragmentos, mejor, destino


def _prompt_rag(area, contexto, historial, pregunta):
    return (
        "Eres Mi Asistente, experto en %s con una biblioteca local.\n"
        "Responde en espanol. Usa el contexto cuando alcance y cita las fuentes como [n]; "
        "si no alcanza, responde con tu conocimiento y aclara que no viene de la biblioteca.\n\n"
        "Contexto de biblioteca:\n%s\n\nConversacion:\n%s\n\nUsuario: %s\nAsistente:"
    ) % (area, contexto or "(sin datos locales)", historial or "(nueva)", pregunta)


def _flujo_chat(ident, modelo, modelo_interno, area, pregunta, prompt, fuentes, fragmentos, mejor, destino):
    creado = int(time.time())

    def evento(delta, fin=None):
        cuerpo = {
            "id": ident,
            "object": "chat.completion.chunk",
            "created": creado,
            "model": modelo,
            "choices": [{"index": 0, "delta": delta, "finish_reason": fin}],
        }
        return "data: " + json.dumps(cuerpo, ensure_ascii=False) + "\n\n"

    yield evento({"role": "assistant", "content": ""})
    try:
        for trozo in proveedores.generar_stream(prompt, modelo_interno):
            yield evento({"content": trozo})
    except Exception as e:
        yield evento({"content": "\n\n[Error del modelo: %s]" % e})
    if fuentes:
        yield evento({"content": "\n\nFuentes:\n" + "\n".join(fuentes)})
    yield evento({}, "stop")
    try:
        autonomia.registrar_consulta(pregunta, area, len(fragmentos), mejor, destino)
    except Exception:
        pass
    yield "data: [DONE]\n\n"


def crear_app():
    app = FastAPI(title="Mi Asistente - Cerebro local", version="1.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/estado")
    def estado(area: str = "combinada"):
        area, rutas = _rutas_area(area)
        if not rutas:
            raise HTTPException(404, "El area no tiene bases disponibles")
        datos = memoria.estadisticas_en_bases(rutas) if len(rutas) > 1 else memoria.estadisticas(rutas[0])
        datos.update({"area": area, "modelo": MODELOS[area], "proveedor": proveedores.descripcion()})
        datos["autonomia"] = autonomia.resumen(_destino(area))
        return datos

    @app.post("/buscar")
    def buscar(datos: dict = Body(...)):
        pregunta = str(datos.get("q") or "").strip()
        if not pregunta or len(pregunta) > 2000:
            raise HTTPException(400, "Consulta vacia o demasiado larga")
        try:
            limite = min(max(int(datos.get("limite") or 6), 1), 20)
        except (TypeError, ValueError):
            limite = 6
        area, fragmentos = _fragmentos(datos.get("area"), pregunta, limite)
        return {"area": area, "fragmentos": fragmentos}

    @app.post("/aprender")
    def aprender(datos: dict = Body(...)):
        texto = str(datos.get("texto") or "").strip()
        if len(texto) < 40 or len(texto) > 400000:
            raise HTTPException(400, "El texto debe tener entre 40 y 400000 caracteres")
        area = _normalizar_area(datos.get("area"))
        titulo = str(datos.get("titulo") or "Aprendizaje via API").strip()[:200]
        fuente = str(datos.get("fuente") or "api").strip()[:300]
        ruta = _destino(area)
        memoria.iniciar_memoria(ruta)
        resultado = biblioteca.ingestar_texto(
            titulo, fuente, "api", texto, max_caracteres=400000, base=ruta
        )
        resultado["area"] = area
        resultado["base"] = os.path.basename(ruta)
        return resultado

    @app.post("/preguntar")
    def preguntar(datos: dict = Body(...)):
        pregunta = str(datos.get("pregunta") or "").strip()
        if not pregunta or len(pregunta) > 2000:
            raise HTTPException(400, "Pregunta vacia o demasiado larga")
        area, fragmentos = _fragmentos(datos.get("area"), pregunta, 3)
        destino = _destino(area)
        if not fragmentos:
            autonomia.encolar(pregunta, "sin_fuentes", destino)
            return {"area": area, "respuesta": "No tengo datos suficientes en la biblioteca.", "fuentes": []}
        partes = []
        fuentes = []
        for i, frag in enumerate(fragmentos, 1):
            etiqueta = frag["titulo"] or "Documento"
            if frag.get("base"):
                etiqueta += " · " + frag["base"]
            partes.append("[%d] %s (%s):\n%s" % (i, etiqueta, frag["origen"], frag["texto"][:1000]))
            fuentes.append("[%d] %s" % (i, etiqueta))
        contexto = "\n\n".join(partes)[:5000]
        prompt = (
            "Usa solo este contexto y responde en espanol citando [n]:\n%s\n\nPregunta: %s"
            % (contexto, pregunta)
        )
        try:
            respuesta = proveedores.generar(prompt, MODELOS[area])
        except Exception as e:
            raise HTTPException(502, "No se pudo consultar el modelo: %s" % e)
        consulta_id = autonomia.registrar_consulta(
            pregunta, area, len(fragmentos), fragmentos[0].get("puntaje", 0), destino
        )
        return {
            "area": area,
            "consulta_id": consulta_id,
            "respuesta": respuesta,
            "fuentes": fuentes,
        }

    @app.post("/feedback")
    def feedback(datos: dict = Body(...)):
        try:
            consulta_id = int(datos.get("consulta_id"))
        except (TypeError, ValueError):
            raise HTTPException(400, "consulta_id invalido")
        util = bool(datos.get("util"))
        destino = _destino(datos.get("area"))
        fila = autonomia.feedback(consulta_id, util, destino)
        if not fila:
            raise HTTPException(404, "Consulta no encontrada")
        if not util:
            autonomia.encolar(fila["pregunta"], "feedback_negativo", destino)
        return {"ok": True, "consulta_id": consulta_id, "util": util}

    @app.get("/v1/models")
    def listar_modelos(request: Request):
        fallo = _clave_invalida(request)
        if fallo:
            return fallo
        return {
            "object": "list",
            "data": [
                {"id": nombre, "object": "model", "created": 1760000000, "owned_by": "mi-asistente"}
                for nombre, _ in MODELOS_OPENAI
            ],
        }

    @app.get("/v1/models/{modelo}")
    def ver_modelo(modelo: str, request: Request):
        fallo = _clave_invalida(request)
        if fallo:
            return fallo
        if modelo.lower() not in ALIASES_MODELO:
            return _error_openai("Modelo desconocido: %s" % modelo, 404, "invalid_request_error", "model_not_found")
        return {"id": modelo, "object": "model", "created": 1760000000, "owned_by": "mi-asistente"}

    @app.post("/v1/chat/completions")
    def chat_completions(request: Request, datos: dict = Body(...)):
        fallo = _clave_invalida(request)
        if fallo:
            return fallo
        modelo = str(datos.get("model") or "").strip()
        area = ALIASES_MODELO.get(modelo.lower())
        if not area:
            return _error_openai("Modelo desconocido: %s" % modelo, 404, "invalid_request_error", "model_not_found")
        mensajes = datos.get("messages")
        if not isinstance(mensajes, list) or not mensajes:
            return _error_openai("Falta el campo messages", 400)
        pregunta = _ultimo_usuario(mensajes)
        if not pregunta:
            return _error_openai("No hay mensaje de usuario", 400)
        contexto, fuentes, fragmentos, mejor, destino = _preparar_rag(pregunta, area)
        prompt = _prompt_rag(area, contexto, _historial_previo(mensajes), pregunta)
        ident = "chatcmpl-" + uuid.uuid4().hex
        if datos.get("stream"):
            return StreamingResponse(
                _flujo_chat(
                    ident, modelo, MODELOS[area], area, pregunta, prompt,
                    fuentes, fragmentos, mejor, destino,
                ),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
            )
        try:
            respuesta = proveedores.generar(prompt, MODELOS[area])
        except Exception as e:
            return _error_openai("No se pudo consultar el modelo: %s" % e, 502, "api_error")
        if fuentes:
            respuesta += "\n\nFuentes:\n" + "\n".join(fuentes)
        consulta_id = autonomia.registrar_consulta(pregunta, area, len(fragmentos), mejor, destino)
        entrada = len(prompt) // 4
        salida = max(1, len(respuesta) // 4)
        return {
            "id": ident,
            "object": "chat.completion",
            "created": int(time.time()),
            "model": modelo,
            "choices": [
                {"index": 0, "message": {"role": "assistant", "content": respuesta}, "finish_reason": "stop"}
            ],
            "usage": {"prompt_tokens": entrada, "completion_tokens": salida, "total_tokens": entrada + salida},
            "x_consulta_id": consulta_id,
        }

    return app


def _puerto_libre(puerto):
    prueba = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        prueba.bind(("127.0.0.1", puerto))
        return True
    except OSError:
        return False
    finally:
        prueba.close()


class ServidorLocal:
    def __init__(self):
        self._servidor = None
        self._hilo = None
        self._puerto = None
        self._error = ""
        self._candado = threading.Lock()

    def iniciar(self, puerto):
        with self._candado:
            if self._servidor and self._puerto == puerto:
                return
            self._detener_sin_bloqueo()
            self._error = ""
            if not _puerto_libre(puerto):
                self._error = "puerto %d ocupado" % puerto
                return
            config = uvicorn.Config(
                crear_app(),
                host="127.0.0.1",
                port=puerto,
                log_level="warning",
                access_log=False,
            )
            self._servidor = uvicorn.Server(config)
            self._puerto = puerto
            self._hilo = threading.Thread(target=self._servidor.run, daemon=True)
            self._hilo.start()

    def _detener_sin_bloqueo(self):
        if self._servidor:
            self._servidor.should_exit = True
            if self._hilo and self._hilo.is_alive():
                self._hilo.join(timeout=3)
        self._servidor = None
        self._hilo = None
        self._puerto = None

    def detener(self):
        with self._candado:
            self._detener_sin_bloqueo()
            self._error = ""

    def estado(self):
        if self._error:
            return "error: " + self._error
        if self._servidor and self._puerto:
            return "activo"
        return "detenido"
