"""Interfaz gráfica de SO-Sim.

Uso, desde la raíz del repositorio:

    python gui.py

Necesita Tkinter, que viene con Python en Windows y macOS. En Ubuntu/WSL se
instala con `sudo apt install python3-tk`.
"""

from __future__ import annotations

import multiprocessing
import sys


def main() -> int:
    try:
        from interfaz.app import principal
    except ImportError as error:
        print(f"No se pudo cargar Tkinter: {error}\nEn Ubuntu/WSL: sudo apt install python3-tk", file=sys.stderr)
        return 1
    principal()
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
