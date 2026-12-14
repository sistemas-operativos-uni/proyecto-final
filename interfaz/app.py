"""Ventana principal de SO-Sim: una pestaña por módulo y una barra de estado."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .pestana_archivos import PestanaArchivos
from .pestana_distribuidos import PestanaDistribuidos
from .pestana_inicio import PestanaInicio
from .pestana_memoria import PestanaMemoria
from .pestana_paginacion import PestanaPaginacion
from .pestana_planificacion import PestanaPlanificacion
from .pestana_seguridad import PestanaSeguridad
from .pestana_sincronizacion import PestanaSincronizacion

PESTANAS = (PestanaInicio, PestanaPlanificacion, PestanaSincronizacion, PestanaPaginacion, PestanaMemoria,
            PestanaArchivos, PestanaSeguridad, PestanaDistribuidos)


class Aplicacion(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("SO-Sim · Simulador educativo de un sistema operativo")
        self.geometry("1320x860")
        self.minsize(1100, 700)
        estilo = ttk.Style(self)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("Treeview", rowheight=22)
        estilo.configure("TNotebook.Tab", padding=(10, 4))
        self.mensajes: list[tuple[str, bool]] = []

        self.estado = ttk.Label(self, text="Listo. Elija una pestaña y pulse ejecutar.", anchor="w", padding=(8, 4),
                                relief="sunken")
        self.estado.pack(fill="x", side="bottom")
        self.libro = ttk.Notebook(self)
        self.libro.pack(fill="both", expand=True, padx=6, pady=(6, 0))
        self.pestanas = {}
        for clase in PESTANAS:
            pestana = clase(self.libro, self)
            self.libro.add(pestana, text=clase.titulo_pestana)
            self.pestanas[clase.__name__] = pestana

    def avisar(self, mensaje: str, error: bool = False) -> None:
        self.mensajes.append((mensaje, error))
        self.estado.configure(text=("⚠ " if error else "✔ ") + mensaje, foreground="#D62728" if error else "#1B5E20")


def principal() -> None:
    Aplicacion().mainloop()
