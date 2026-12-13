"""Pestaña de inicio: el caso, los módulos y el recorrido integral."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from orquestador import MODULOS, ejecutar

from .comun import Pestana, crear_tabla, llenar_tabla

TEXTO = (
    "SO-Sim simula los mecanismos de un sistema operativo sobre un caso ficticio: la matrícula de una "
    "universidad. Cada solicitud de matrícula es un proceso que compite por la CPU, por el padrón compartido, "
    "por memoria, por el disco y por la red entre facultades.\n\n"
    "Cada pestaña es un módulo. Cambie los parámetros a la izquierda y pulse el botón de ejecutar. "
    "Los errores de datos aparecen en la barra inferior, sin cerrar la aplicación.\n\n"
    "El botón de abajo corre los siete módulos con sus escenarios por defecto, igual que "
    "«python main.py integral»."
)


class PestanaInicio(Pestana):
    titulo_pestana = "Inicio"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        ttk.Label(self.panel, text="SO-Sim", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(self.panel, text="Simulador educativo de un\nsistema operativo · SW407 UNI", justify="left").pack(
            anchor="w", pady=(0, 10))
        self.boton = ttk.Button(self.panel, text="▶ Ejecutar recorrido integral", command=self.proteger(self.ejecutar))
        self.boton.pack(fill="x")
        ttk.Label(self.area, text=TEXTO, wraplength=820, justify="left", font=("Segoe UI", 11)).grid(
            row=0, column=0, sticky="w", pady=(0, 12))
        self.tabla = crear_tabla(self.area, ("n.°", "módulo", "estado", "eventos", "resumen"), alto=7,
                                 anchos={"n.°": 40, "módulo": 260, "estado": 170, "eventos": 70, "resumen": 380})
        self.tabla.marco.grid(row=1, column=0, sticky="nsew")
        llenar_tabla(self.tabla, [(r.numero, r.titulo, "pendiente", "", "") for r in MODULOS.values()])

    def ejecutar(self) -> None:
        filas, etiquetas = [], []
        for clave, registro in MODULOS.items():
            self.app.avisar(f"Ejecutando módulo {registro.numero}: {registro.titulo}…")  # type: ignore[attr-defined]
            self.update_idletasks()
            r = ejecutar(clave)
            filas.append((registro.numero, registro.titulo, r.estado, len(r.eventos), _resumen(clave, r.metricas)
                          if not r.errores else r.errores[0]))
            etiquetas.append("bueno" if r.estado == "completado" else "malo")
        llenar_tabla(self.tabla, filas, etiquetas)
        ok = etiquetas.count("bueno")
        self.avisar(f"Recorrido integral: {ok} de {len(filas)} módulos completados sin errores", ok != len(filas))


def _resumen(clave: str, m: dict) -> str:
    try:
        if clave == "procesos":
            return f"mejor espera media: {m['mejor']['espera_media']}"
        if clave == "sincronizacion":
            return f"violaciones con semáforos: {m['lectores_escritores']['violaciones']}"
        if clave == "paginacion":
            return ", ".join(f"{p} {v['fallos']} fallos" for p, v in m["politicas"].items())
        if clave == "memoria":
            return ", ".join(f"{e}: ext. máx {v['max_fragmentacion_externa_pct']}%" for e, v in m["estrategias"].items())
        if clave == "archivos":
            return f"CPU libre con DMA {m['tecnicas_es']['dma']['cpu_libre_pct']}%"
        if clave == "seguridad":
            return f"{m['control_acceso']['denegadas']} accesos denegados, alteración detectada"
        if clave == "distribuidos":
            return f"{m['mensajes_perdidos']} mensajes perdidos y reenviados"
    except (KeyError, TypeError):
        pass
    return ""
