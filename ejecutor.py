import io
import sys
import time

from multiprocessing import get_context

LIMITE_SEGUNDOS = 4.5
LIMITE_MEMORIA_MB = 256

_MODULOS_PERMITIDOS = (
    "math", "random", "statistics", "itertools", "functools", "collections",
    "datetime", "decimal", "fractions", "json", "re", "string", "unicodedata",
    "heapq", "bisect", "copy", "operator", "enum", "typing", "numbers",
)

_EVENTOS_BLOQUEADOS = {
    "open", "os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod",
    "os.chown", "os.link", "os.symlink", "os.utime", "os.truncate",
    "os.scandir", "os.listdir", "os.stat", "os.system", "os.exec", "os.spawn",
    "os.fork", "os.forkpty", "subprocess.Popen", "socket.__new__",
    "socket.connect", "socket.bind", "socket.getaddrinfo",
    "socket.gethostbyname", "ctypes.dlopen", "ctypes.dlsym", "ctypes.cdata",
    "winreg.OpenKey", "winreg.QueryValue", "shutil.copyfile",
    "tempfile.mkstemp", "urllib.Request", "ftplib.connect",
    "http.client.connect", "glob.glob", "pty.spawn",
}

# Los modulos permitidos se cargan antes de instalar el bloqueo, para que
# los import del usuario no necesiten abrir archivos.
for _nombre_modulo in _MODULOS_PERMITIDOS:
    try:
        __import__(_nombre_modulo)
    except Exception:
        pass

_import_original = __builtins__["__import__"] if isinstance(__builtins__, dict) else __import__

_NOMBRES_PERMITIDOS = (
    "abs", "all", "any", "ascii", "bin", "bool", "bytearray", "bytes",
    "callable", "chr", "classmethod", "complex", "dict", "dir", "divmod",
    "enumerate", "filter", "float", "format", "frozenset", "getattr",
    "hasattr", "hash", "hex", "id", "int", "isinstance", "issubclass",
    "iter", "len", "list", "map", "max", "memoryview", "min", "next",
    "object", "oct", "ord", "pow", "property", "range", "repr", "reversed",
    "round", "set", "setattr", "slice", "sorted", "staticmethod", "str",
    "sum", "super", "tuple", "type", "vars", "zip",
    "Exception", "ArithmeticError", "AssertionError", "AttributeError",
    "IndexError", "KeyError", "LookupError", "NameError",
    "NotImplementedError", "OverflowError", "RuntimeError",
    "StopIteration", "TypeError", "ValueError", "ZeroDivisionError",
    "__build_class__",
)


def _importar_permitido(nombre, globals=None, locals=None, fromlist=(), level=0):
    raiz = (nombre or "").split(".")[0]
    if raiz not in _MODULOS_PERMITIDOS:
        raise ImportError("modulo no permitido en el entorno aislado: %s" % nombre)
    return _import_original(nombre, globals, locals, fromlist, level)


def _construir_builtins(salida):
    def _print(*args, sep=" ", end="\n", **kwargs):
        texto = sep.join(str(a) for a in args) + end
        if salida.tell() < 20000:
            salida.write(texto)

    permitidos = {}
    import builtins
    for nombre in _NOMBRES_PERMITIDOS:
        if hasattr(builtins, nombre):
            permitidos[nombre] = getattr(builtins, nombre)
    for nombre in ("True", "False", "None", "Ellipsis", "NotImplemented"):
        permitidos[nombre] = getattr(builtins, nombre)
    permitidos["print"] = _print
    permitidos["__import__"] = _importar_permitido
    return permitidos


def _describir_error(exc):
    texto = str(exc)
    if "bloqueado por el ejecutor" in texto:
        return "Bloqueado: el entorno aislado no permite esa operacion (%s)." % texto
    return "%s: %s" % (type(exc).__name__, texto)


def _proceso_hijo(conexion, codigo):
    salida = io.StringIO()

    def _auditar(evento, args):
        if evento in _EVENTOS_BLOQUEADOS:
            raise RuntimeError("bloqueado por el ejecutor: %s" % evento)

    sys.addaudithook(_auditar)
    entorno = {"__builtins__": _construir_builtins(salida), "__name__": "__laboratorio__"}
    try:
        ejecutable = compile(codigo, "<laboratorio>", "exec")
        exec(ejecutable, entorno)
        conexion.send({"ok": True, "salida": salida.getvalue()})
    except BaseException as exc:
        try:
            detalle = _describir_error(exc)
        except BaseException:
            detalle = "Error en el codigo."
        conexion.send({"ok": False, "salida": salida.getvalue(), "error": detalle})
    finally:
        conexion.close()


def _memoria_mb(pid):
    try:
        import psutil
        return psutil.Process(pid).memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        return None


def ejecutar(codigo, limite_segundos=LIMITE_SEGUNDOS, limite_memoria_mb=LIMITE_MEMORIA_MB):
    codigo = codigo or ""
    if not codigo.strip():
        return {"ok": False, "salida": "", "error": "No hay codigo para ejecutar.", "motivo": "vacio"}
    if len(codigo) > 20000:
        return {"ok": False, "salida": "", "error": "El codigo supera los 20000 caracteres.", "motivo": "largo"}
    contexto = get_context("spawn")
    padre, hijo = contexto.Pipe(duplex=False)
    proceso = contexto.Process(target=_proceso_hijo, args=(hijo, codigo), daemon=True)
    inicio = time.monotonic()
    proceso.start()
    hijo.close()
    resultado = None
    motivo = None
    while time.monotonic() - inicio < limite_segundos:
        if padre.poll(0.05):
            try:
                resultado = padre.recv()
            except EOFError:
                resultado = None
            break
        if not proceso.is_alive():
            break
        memoria = _memoria_mb(proceso.pid)
        if memoria is not None and memoria > limite_memoria_mb:
            motivo = "memoria"
            proceso.terminate()
            break
    if resultado is None and proceso.is_alive():
        motivo = motivo or "tiempo"
        proceso.terminate()
    proceso.join(1)
    if proceso.is_alive():
        proceso.kill()
        proceso.join(1)
    padre.close()
    tiempo = round(time.monotonic() - inicio, 2)
    if motivo == "tiempo":
        return {"ok": False, "tiempo": tiempo, "salida": "",
                "error": "La ejecucion se corto a los %.1f s (limite de tiempo)." % tiempo,
                "motivo": "tiempo"}
    if motivo == "memoria":
        return {"ok": False, "tiempo": tiempo, "salida": "",
                "error": "La ejecucion se corto por superar %d MB de memoria." % limite_memoria_mb,
                "motivo": "memoria"}
    if resultado is None:
        return {"ok": False, "tiempo": tiempo, "salida": "",
                "error": "El proceso aislado termino sin devolver resultado.", "motivo": "sin_resultado"}
    resultado["tiempo"] = tiempo
    resultado["motivo"] = "ok" if resultado.get("ok") else "error"
    return resultado
