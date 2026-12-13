"""Pestaña del Módulo 4: asignación contigua (primer, mejor y peor ajuste) y fragmentación."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from modulo4_memoria.py.adaptador import recorrer
from modulo4_memoria.py.asignacion_contigua import ESTRATEGIAS
from modulo4_memoria.py.fragmentacion import medir
from modulo4_memoria.py.gestor_memoria import Solicitud, cargar_solicitudes

from .comun import (
    FUENTE_CHICA,
    ROJO,
    Formulario,
    Pestana,
    ancho,
    color_para,
    crear_tabla,
    filas_tabla,
    grafico_barras,
    llenar_tabla,
    titulo,
    vincular,
)

ESCENARIO = Path(__file__).resolve().parent.parent / "escenarios" / "solicitudes_memoria.csv"


class PestanaMemoria(Pestana):
    titulo_pestana = "4. Memoria contigua"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        self.form = Formulario(self.panel)
        self.form.pack(fill="x")
        self.form.numero("total", "Memoria total (KB)", 512, 64, 8192)
        self.form.numero("unidad", "Unidad de asignación (KB)", 64, 1, 1024)
        self.form.boton("Simular las 3 estrategias", self.proteger(self.ejecutar))

        ttk.Label(self.panel, text="Solicitudes (paso, proceso, operación, KB)").pack(anchor="w", pady=(10, 2))
        self.tabla_sol = crear_tabla(self.panel, ("paso", "proceso", "operación", "KB"), alto=9,
                                     anchos={"paso": 45, "proceso": 70, "operación": 80, "KB": 55})
        self.tabla_sol.marco.pack(fill="both", expand=True)
        nuevo = Formulario(self.panel)
        nuevo.pack(fill="x", pady=4)
        nuevo.entrada("proceso", "Proceso", "P005")
        nuevo.opciones("operacion", "Operación", ["asignar", "liberar"])
        nuevo.entrada("kb", "Tamaño (KB)", "200")
        self.nuevo = nuevo
        botones = ttk.Frame(self.panel)
        botones.pack(fill="x")
        ttk.Button(botones, text="Agregar", command=self.proteger(self.agregar)).pack(side="left", expand=True, fill="x")
        ttk.Button(botones, text="Quitar", command=self.quitar).pack(side="left", expand=True, fill="x")
        ttk.Button(botones, text="Restaurar", command=self.restaurar).pack(side="left", expand=True, fill="x")

        barra = ttk.Frame(self.area)
        barra.grid(row=0, column=0, sticky="ew")
        ttk.Label(barra, text="Paso:").pack(side="left")
        self.paso = tk.IntVar(value=1)
        self.deslizador = ttk.Scale(barra, from_=1, to=1, orient="horizontal",
                                    command=lambda v: self._mover(int(float(v))))
        self.deslizador.pack(side="left", fill="x", expand=True, padx=6)
        self.etiqueta_paso = ttk.Label(barra, text="", width=60)
        self.etiqueta_paso.pack(side="left")
        self.canvas_mapa = tk.Canvas(self.area, height=330, background="white", highlightthickness=0)
        self.canvas_mapa.grid(row=1, column=0, sticky="nsew", pady=4)
        self.area.rowconfigure(1, weight=1)
        self.tabla_res = crear_tabla(self.area, ("estrategia", "asignados", "rechazos", "máx. frag. externa %",
                                                 "frag. interna final KB"), alto=3)
        self.tabla_res.marco.grid(row=2, column=0, sticky="ew")
        self.canvas_barras = tk.Canvas(self.area, height=190, background="white", highlightthickness=0)
        self.canvas_barras.grid(row=3, column=0, sticky="nsew", pady=4)
        self.restaurar()

    def restaurar(self) -> None:
        llenar_tabla(self.tabla_sol, [(s.paso, s.proceso_id, s.operacion, s.tamano_kb)
                                      for s in cargar_solicitudes(ESCENARIO)])

    def agregar(self) -> None:
        filas = filas_tabla(self.tabla_sol)
        paso = max((int(f[0]) for f in filas), default=0) + 1
        kb = self.nuevo.entero("kb", "tamaño", 1)
        proceso = str(self.nuevo.valor("proceso")).strip()
        if not proceso:
            raise ValueError("escriba el id del proceso")
        self.tabla_sol.insert("", "end", values=(paso, proceso, self.nuevo.valor("operacion"), kb))

    def quitar(self) -> None:
        for item in self.tabla_sol.selection():
            self.tabla_sol.delete(item)

    def solicitudes(self) -> list[Solicitud]:
        solicitudes = [Solicitud(int(p), str(pr), str(op), int(kb)) for p, pr, op, kb in filas_tabla(self.tabla_sol)]
        if not solicitudes:
            raise ValueError("no hay solicitudes")
        return solicitudes

    def ejecutar(self) -> None:
        total = self.form.entero("total", "memoria total", 1)
        unidad = self.form.entero("unidad", "unidad", 1)
        if unidad > total:
            raise ValueError("la unidad no puede ser mayor que la memoria total")
        solicitudes = self.solicitudes()
        self.total = total
        self.recorridos = {e: recorrer(solicitudes, e, total, unidad) for e in ESTRATEGIAS}
        n = len(solicitudes)
        self.deslizador.configure(to=n)
        self.deslizador.set(n)
        self._mover(n)
        filas, externas = [], []
        for e, pasos in self.recorridos.items():
            maxima = max(ev.datos["fragmentacion"]["fragmentacion_externa_pct"] for ev, _ in pasos)
            externas.append(maxima)
            filas.append((e, sum(ev.accion == "asignado" for ev, _ in pasos),
                          sum(ev.accion == "rechazado" for ev, _ in pasos), maxima,
                          medir(pasos[-1][1]).como_diccionario()["fragmentacion_interna_kb"]))
        llenar_tabla(self.tabla_res, filas, ["malo" if f[2] else "" for f in filas])
        grafico_barras(self.canvas_barras, list(ESTRATEGIAS),
                       {"máx. fragmentación externa %": externas,
                        "rechazos": [f[2] for f in filas]}, "Comparación de estrategias")
        rechazos = sum(f[2] for f in filas)
        self.avisar(f"{n} solicitudes simuladas con primer, mejor y peor ajuste · rechazos totales: {rechazos}")

    def _mover(self, paso: int) -> None:
        if not hasattr(self, "recorridos"):
            return
        paso = max(1, paso)
        vincular(self.canvas_mapa, lambda: self._dibujar(paso))

    def _dibujar(self, paso: int) -> None:
        c = self.canvas_mapa
        c.delete("all")
        w = ancho(c)
        izq, area = 90, w - 110
        y = 40
        for estrategia, pasos in self.recorridos.items():
            evento, bloques = pasos[min(paso, len(pasos)) - 1]
            frag = evento.datos["fragmentacion"]
            titulo(c, f"{estrategia} ajuste", y=y - 14)
            for b in bloques:
                x0 = izq + area * b.inicio_kb / self.total
                x1 = izq + area * b.fin_kb / self.total
                if b.libre:
                    c.create_rectangle(x0, y, x1, y + 40, fill="#F2F2F2", outline="#999", dash=(2, 2))
                    c.create_text((x0 + x1) / 2, y + 20, text=f"libre\n{b.tamano_kb}", font=FUENTE_CHICA,
                                  justify="center")
                else:
                    usado = x0 + (x1 - x0) * b.solicitado_kb / b.tamano_kb
                    c.create_rectangle(x0, y, usado, y + 40, fill=color_para(b.proceso_id), outline="white")
                    if b.desperdicio_kb:
                        c.create_rectangle(usado, y, x1, y + 40, fill=color_para(b.proceso_id), stipple="gray50",
                                           outline="white")
                    c.create_text((x0 + x1) / 2, y + 20, text=f"{b.proceso_id}\n{b.solicitado_kb}/{b.tamano_kb}",
                                  font=FUENTE_CHICA, fill="white", justify="center")
                c.create_text(x0, y + 50, text=str(b.inicio_kb), font=FUENTE_CHICA)
            c.create_text(izq + area, y + 50, text=str(self.total), font=FUENTE_CHICA)
            accion = evento.accion + (" ✖" if evento.accion in ("rechazado", "error") else "")
            c.create_text(izq - 8, y + 20, anchor="e", text=accion, font=FUENTE_CHICA,
                          fill=ROJO if "✖" in accion else "#333")
            c.create_text(izq, y + 64, anchor="w", font=FUENTE_CHICA,
                          text=f"interna {frag['fragmentacion_interna_kb']} KB · externa "
                               f"{frag['fragmentacion_externa_pct']}% · huecos {frag['cantidad_huecos']} · "
                               f"hueco mayor {frag['hueco_mayor_kb']} KB"
                               + (f" · {evento.datos['error']}" if "error" in evento.datos else ""))
            y += 100
        c.create_text(izq, y - 14, anchor="w", font=FUENTE_CHICA,
                      text="Parte rayada = fragmentación interna (asignado − solicitado). Huecos punteados = libres.")
        ev = self.recorridos["primer"][min(paso, len(self.recorridos["primer"])) - 1][0]
        self.etiqueta_paso.configure(text=f"{paso}: {ev.entidad} {('asigna' if ev.accion != 'liberado' else 'libera')} "
                                          f"{ev.datos['tamano_kb']} KB")
