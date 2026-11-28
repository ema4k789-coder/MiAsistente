import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import biblioteca
import memoria

BASE = (
    os.path.abspath(sys.argv[1])
    if len(sys.argv) > 1
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), "idiomas.db")
)
memoria.iniciar_memoria(BASE)
resumen = biblioteca.sembrar_idiomas(progreso=print, base=BASE)
print(resumen)
print(memoria.estadisticas(BASE))
