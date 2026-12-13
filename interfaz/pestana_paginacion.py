"""Pestaña del Módulo 3: paginación, reemplazo FIFO/LRU/Óptimo y traducción de direcciones."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from modulo3_paginacion.py.paginacion import dividir_direccion_logica, traducir_direccion
from modulo3_paginacion.py.simulacion import (
    POLITICAS,
    cargar_referencias,
    comparar,
    curva_fallos,
    parsear_referencias,
)

from .comun import (
    FUENTE_CHICA,
    ROJO,
    VERDE,
    Formulario,
    Pestana,
    ancho,
    crear_tabla,
    grafico_barras,
    grafico_lineas,
    llenar_tabla,
    titulo,
    vincular,
)

ESCENARIO = Path(__file__).resolve().parent.parent / "escenarios" / "accesos_cupos.csv"


class PestanaPaginacion(Pestana):
    titulo_pestana = "3. Paginación"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        self.form = Formulario(self.panel)
        self.form.pack(fill="x")
        inicial = " ".join(map(str, cargar_referencias(ESCENARIO)))
        self.form.entrada("referencias", "Referencias", inicial, 26)
        self.form.numero("marcos", "Marcos físicos", 3, 1, 10)
        self.form.numero("tamano", "Tamaño de página (B)", 256, 16, 8192)
        self.form.boton("Simular FIFO, LRU y Óptimo", self.proteger(self.ejecutar))
        self.form.boton("Usar escenario accesos_cupos.csv", lambda: self.form.poner("referencias", inicial))
        self.form.boton("Usar cadena de Belady", lambda: self.form.poner("referencias", "1 2 3 4 1 2 5 1 2 3 4 5"))

        ttk.Separator(self.panel).pack(fill="x", pady=8)
        ttk.Label(self.panel, text="Traducir dirección lógica (tabla final LRU)").pack(anchor="w")
        self.form_t = Formulario(self.panel)
        self.form_t.pack(fill="x")
        self.form_t.entrada("direccion", "Dirección lógica", "612")
        self.form_t.boton("Traducir", self.proteger(self.traducir))
        self.salida_t = ttk.Label(self.panel, text="", wraplength=260, justify="left")
        self.salida_t.pack(anchor="w", pady=4)

        self.libro = ttk.Notebook(self.area)
        self.libro.grid(row=0, column=0, sticky="nsew")
        self.area.rowconfigure(0, weight=1)
        self.canvas_marcos = tk.Canvas(self.libro, background="white", highlightthickness=0)
        self.libro.add(self.canvas_marcos, text="Marcos paso a paso")
        hoja = ttk.Frame(self.libro, padding=4)
        hoja.columnconfigure(0, weight=1)
        hoja.columnconfigure(1, weight=1)
        self.tabla = crear_tabla(hoja, ("política", "fallos", "aciertos", "tasa de fallos %"), alto=3)
        self.tabla.marco.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.canvas_barras = tk.Canvas(hoja, height=300, background="white", highlightthickness=0)
        self.canvas_barras.grid(row=1, column=0, sticky="nsew", pady=6)
        self.canvas_curva = tk.Canvas(hoja, height=300, background="white", highlightthickness=0)
        self.canvas_curva.grid(row=1, column=1, sticky="nsew", pady=6)
        self.libro.add(hoja, text="Comparación")

    def ejecutar(self) -> None:
        referencias = parsear_referencias(str(self.form.valor("referencias")))
        marcos = self.form.entero("marcos", "marcos", 1)
        self.resultados = comparar(referencias, marcos)
        vincular(self.canvas_marcos, self.dibujar_marcos)
        r = self.resultados
        mejor = min(POLITICAS, key=lambda p: r[p].fallos)
        llenar_tabla(self.tabla, [(p, r[p].fallos, r[p].aciertos, r[p].tasa_fallos) for p in POLITICAS],
                     ["bueno" if p == mejor else "" for p in POLITICAS])
        grafico_barras(self.canvas_barras, list(POLITICAS), {"fallos": [r[p].fallos for p in POLITICAS]},
                       f"Fallos de página con {marcos} marcos", formato="{:.0f}")
        maximo = max(marcos + 3, 6)
        curva = curva_fallos(referencias, maximo)
        grafico_lineas(self.canvas_curva, list(range(1, maximo + 1)), curva,
                       "Fallos según cantidad de marcos", "marcos")
        belady = any(b > a for a, b in zip(curva["FIFO"], curva["FIFO"][1:]))
        self.avisar(f"FIFO {r['FIFO'].fallos} · LRU {r['LRU'].fallos} · Óptimo {r['OPTIMO'].fallos} fallos"
                    + (" · ¡FIFO muestra la anomalía de Belady!" if belady else ""))
        self.traducir()

    def dibujar_marcos(self) -> None:
        c = self.canvas_marcos
        c.delete("all")
        y = 34
        for politica in POLITICAS:
            r = self.resultados[politica]
            titulo(c, f"{politica}: {r.fallos} fallos de {len(r.pasos)} referencias", y=y - 16)
            celda = max(22, min(44, (ancho(c) - 90) // max(len(r.pasos), 1)))
            x0 = 80
            c.create_text(x0 - 8, y + 10, text="ref", anchor="e", font=FUENTE_CHICA)
            for m in range(r.marcos):
                c.create_text(x0 - 8, y + 30 + m * 22, text=f"marco {m}", anchor="e", font=FUENTE_CHICA)
            for i, paso in enumerate(r.pasos):
                x = x0 + i * celda
                c.create_text(x + celda / 2, y + 10, text=str(paso.pagina), font=("Segoe UI", 9, "bold"))
                for m, pagina in enumerate(paso.marcos):
                    yy = y + 20 + m * 22
                    nueva = paso.fallo and pagina == paso.pagina
                    fondo = "#FDE2E2" if nueva else "#F2F2F2"
                    c.create_rectangle(x + 1, yy, x + celda - 1, yy + 20, fill=fondo, outline="#DDD")
                    if pagina is not None:
                        c.create_text(x + celda / 2, yy + 10, text=str(pagina), font=FUENTE_CHICA,
                                      fill=ROJO if nueva else "#333")
                marca_y = y + 22 + r.marcos * 22
                c.create_text(x + celda / 2, marca_y + 6, text="F" if paso.fallo else "✓",
                              fill=ROJO if paso.fallo else VERDE, font=FUENTE_CHICA)
                if paso.expulsada is not None:
                    c.create_text(x + celda / 2, marca_y + 18, text=f"−{paso.expulsada}", fill="#888", font=FUENTE_CHICA)
            y += 70 + r.marcos * 22
        c.create_text(80, y - 10, anchor="w", font=FUENTE_CHICA,
                      text="Rojo: página cargada por un fallo (F). ✓: acierto. −n: página expulsada.")

    def traducir(self) -> None:
        if not hasattr(self, "resultados"):
            self.ejecutar()
            return
        tamano = self.form.entero("tamano", "tamaño de página", 1)
        direccion = self.form_t.entero("direccion", "dirección lógica", 0)
        tabla = self.resultados["LRU"].tabla_paginas
        pagina, desplazamiento = dividir_direccion_logica(direccion, tamano)
        if pagina not in tabla:
            self.salida_t.configure(
                text=f"Dirección {direccion} → página {pagina}, desplazamiento {desplazamiento}.\n"
                     f"La página {pagina} no está en memoria: FALLO DE PÁGINA.\n"
                     f"Residentes: {', '.join(f'p{p}→m{m}' for p, m in sorted(tabla.items()))}",
                foreground=ROJO)
            return
        fisica = traducir_direccion(direccion, tamano, tabla)
        self.salida_t.configure(
            text=f"Dirección {direccion} → página {pagina}, desplazamiento {desplazamiento}.\n"
                 f"Página {pagina} está en el marco {tabla[pagina]}.\n"
                 f"Dirección física = {tabla[pagina]} × {tamano} + {desplazamiento} = {fisica}",
            foreground=VERDE)
