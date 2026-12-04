"""
CENTRAL DE EMERGENCIAS — Programación 3
Punto de entrada:   py main.py
Autoprueba:         py main.py --autotest 25   (recorre todas las funciones y cierra)
Pantalla chica:     py main.py --ventana 1366x768
"""

from __future__ import annotations

import argparse
import sys

VERSION_MINIMA = (3, 8)


def verificar_entorno() -> None:
    """Explica qué falta en vez de mostrar un error largo (útil en otra computadora)."""
    if sys.version_info < VERSION_MINIMA:
        sys.exit(f"Este programa necesita Python {VERSION_MINIMA[0]}.{VERSION_MINIMA[1]} o más nuevo "
                 f"(está corriendo con {sys.version.split()[0]}). Instalalo desde https://www.python.org")
    try:
        __import__("tkinter")            # solo verificamos que exista
    except ImportError:
        sys.exit("Falta Tkinter, la parte de Python que dibuja ventanas.\n"
                 "En Windows: reinstalá Python desde https://www.python.org y dejá tildado "
                 "'tcl/tk and IDLE'.\nEn Linux: sudo apt install python3-tk")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # tildes en cualquier consola
    parser = argparse.ArgumentParser(description="Simulador de despacho de ambulancias (Programación 3)")
    parser.add_argument("--autotest", type=float, default=0,
                        help="ejecuta una demo automática durante N segundos y cierra")
    parser.add_argument("--ventana", default=None,
                        help="tamaño fijo de ventana, ej. 1366x768 (para probar cómo se ve en un proyector)")
    args = parser.parse_args()
    verificar_entorno()

    from interfaz import App
    app = App(autotest=args.autotest, geometria=args.ventana)
    app.mainloop()
    if args.autotest and app.errores:
        sys.exit(1)


if __name__ == "__main__":
    main()
