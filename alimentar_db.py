import sys
import os
import memoria

BASES = {
    "idiomas": ("Idiomas", "idiomas.db"),
    "electronica": ("Electronica", "electronica.db"),
    "programacion": ("Programacion", "programacion.db"),
    "musica": ("Musica", "musica.db"),
}

def main():
    if len(sys.argv) < 4:
        print("Uso: python alimentar_db.py <area> <tema> <resumen>")
        sys.exit(1)

    area = sys.argv[1].lower().strip()
    tema = sys.argv[2].strip()
    resumen = sys.argv[3].strip()

    if area not in BASES:
        print(f"Area invalida. Opciones: {', '.join(BASES.keys())}")
        sys.exit(1)

    nombre_esp, archivo_db = BASES[area]
    ruta_db = os.path.join(os.path.dirname(os.path.abspath(__file__)), archivo_db)

    memoria.cambiar_base(ruta_db)
    memoria.guardar_aprendizaje(tema, resumen, nombre_esp)
    print(f"OK: '{tema}' guardado con exito en {archivo_db}.")

if __name__ == "__main__":
    main()
