"""Pestaña del Módulo 1: planificación de CPU con Gantt, métricas y comparación."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from core.cargador_escenarios import cargar_procesos
from core.modelos import Proceso, SimulationConfig
from modulo1_procesos.py.metricas_planificacion import ComparacionAlgoritmos
from modulo1_procesos.py.planificador import ALGORITMOS, comparar, planificar

from .comun import (
    GRIS,
    Formulario,
    Pestana,
    color_para,
    crear_tabla,
    filas_tabla,
    grafico_barras,
    leyenda,
    linea_de_tiempo,
    llenar_tabla,
    vincular,
)

RAIZ = Path(__file__).resolve().parent.parent
ESCENARIOS = {"lote_pequeno.csv": RAIZ / "escenarios" / "lote_pequeno.csv",
              "lote_grande.csv": RAIZ / "escenarios" / "lote_grande.csv"}
COLUMNAS = ("id", "llegada", "rafaga", "prioridad", "memoria_kb", "cursos")


class PestanaPlanificacion(Pestana):
    titulo_pestana = "1. Planificación"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        self.form = Formulario(self.panel)
        self.form.pack(fill="x")
        self.form.opciones("escenario", "Escenario", list(ESCENARIOS)).bind(
            "<<ComboboxSelected>>", lambda _e: self.cargar_escenario())
        self.form.opciones("algoritmo", "Algoritmo", ["TODOS", *ALGORITMOS])
        self.form.numero("quantum", "Quantum (RR)", 2, 1, 20)
        self.form.numero("cambio", "Cambio de contexto", 0, 0, 10)
        self.form.boton("Ejecutar planificación", self.proteger(self.ejecutar))
        self.form.boton("Abrir CSV de procesos…", self.proteger(self.abrir_csv))

        ttk.Label(self.panel, text="Procesos (editables)").pack(anchor="w", pady=(10, 2))
        self.tabla_procesos = crear_tabla(self.panel, COLUMNAS, alto=8,
                                          anchos={c: 55 for c in COLUMNAS} | {"cursos": 95})
        self.tabla_procesos.marco.pack(fill="both", expand=True)
        nuevo = Formulario(self.panel)
        nuevo.pack(fill="x", pady=4)
        nuevo.entrada("fila", "Nuevo (id,lleg,ráf,prio)", "P005,3,4,1", 18)
        self.nuevo = nuevo
        botones = ttk.Frame(self.panel)
        botones.pack(fill="x")
        ttk.Button(botones, text="Agregar", command=self.proteger(self.agregar_proceso)).pack(side="left", expand=True, fill="x")
        ttk.Button(botones, text="Quitar seleccionado", command=self.quitar_proceso).pack(side="left", expand=True, fill="x")

        self.canvas_gantt = tk.Canvas(self.area, height=300, background="white", highlightthickness=0)
        self.canvas_gantt.grid(row=0, column=0, sticky="nsew")
        self.area.rowconfigure(0, weight=2)
        self.tabla_metricas = crear_tabla(self.area, ("algoritmo", "espera media", "retorno medio", "respuesta media",
                                                      "utilización CPU %", "throughput", "cambios contexto"), alto=5)
        self.tabla_metricas.marco.grid(row=1, column=0, sticky="ew", pady=6)
        self.canvas_barras = tk.Canvas(self.area, height=210, background="white", highlightthickness=0)
        self.canvas_barras.grid(row=2, column=0, sticky="nsew")
        self.area.rowconfigure(2, weight=1)
        self.cargar_escenario()

    # ------------------------------------------------------------ datos
    def cargar_escenario(self, ruta: Path | None = None) -> None:
        ruta = ruta or ESCENARIOS[str(self.form.valor("escenario"))]
        procesos = cargar_procesos(ruta)
        llenar_tabla(self.tabla_procesos, [(p.id, p.llegada, p.rafaga, p.prioridad, p.memoria_kb, ";".join(p.cursos))
                                           for p in procesos])
        self.avisar(f"Escenario {ruta.name}: {len(procesos)} procesos cargados")

    def abrir_csv(self) -> None:
        ruta = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")], initialdir=RAIZ / "escenarios")
        if ruta:
            self.cargar_escenario(Path(ruta))

    def procesos(self) -> list[Proceso]:
        procesos = []
        for fila in filas_tabla(self.tabla_procesos):
            id_, llegada, rafaga, prioridad, memoria, cursos = (list(fila) + [""] * 6)[:6]
            procesos.append(Proceso(str(id_), int(llegada), int(rafaga), int(prioridad), int(memoria or 64),
                                    tuple(c for c in str(cursos).split(";") if c and c != "-")))
        if not procesos:
            raise ValueError("no hay procesos para planificar")
        if len({p.id for p in procesos}) != len(procesos):
            raise ValueError("hay procesos con el mismo id")
        return procesos

    def agregar_proceso(self) -> None:
        partes = [p.strip() for p in str(self.nuevo.valor("fila")).split(",")]
        if len(partes) < 4:
            raise ValueError("escriba id,llegada,ráfaga,prioridad (por ejemplo P005,3,4,1)")
        if p_id := partes[0]:
            if p_id in {f[0] for f in filas_tabla(self.tabla_procesos)}:
                raise ValueError(f"ya existe un proceso {p_id}")
        memoria = int(partes[4]) if len(partes) > 4 and partes[4] else 64
        p = Proceso(partes[0], int(partes[1]), int(partes[2]), int(partes[3]), memoria)
        self.tabla_procesos.insert("", "end", values=(p.id, p.llegada, p.rafaga, p.prioridad, p.memoria_kb, ""))
        self.avisar(f"Proceso {p.id} agregado")

    def quitar_proceso(self) -> None:
        for item in self.tabla_procesos.selection():
            self.tabla_procesos.delete(item)

    # ------------------------------------------------------------ simulación
    def ejecutar(self) -> None:
        procesos = self.procesos()
        config = SimulationConfig(quantum=self.form.entero("quantum", "quantum", 1),
                                  cambio_contexto=self.form.entero("cambio", "cambio de contexto", 0))
        elegido = str(self.form.valor("algoritmo"))
        resultados = comparar(procesos, config) if elegido == "TODOS" else {elegido: planificar(elegido, procesos, config)}
        self.resultados = resultados
        vincular(self.canvas_gantt, lambda: self.dibujar_gantt(resultados))
        comparacion = ComparacionAlgoritmos.desde_resultados(resultados.values())
        filas = [(m.algoritmo, m.espera_media, m.retorno_medio, m.respuesta_media, m.utilizacion_cpu,
                  m.throughput, m.cambios_contexto) for m in comparacion.metricas]
        mejor = comparacion.mejor("espera_media") if len(resultados) > 1 else None
        llenar_tabla(self.tabla_metricas, filas, ["bueno" if f[0] == mejor else "" for f in filas])
        grafico_barras(self.canvas_barras, [m.algoritmo for m in comparacion.metricas],
                       {"espera media": [m.espera_media or 0 for m in comparacion.metricas],
                        "retorno medio": [m.retorno_medio or 0 for m in comparacion.metricas],
                        "respuesta media": [m.respuesta_media or 0 for m in comparacion.metricas]},
                       "Comparación de tiempos medios (menor es mejor)")
        extra = f" · menor espera media: {mejor}" if mejor else ""
        self.avisar(f"Planificación de {len(procesos)} procesos con {', '.join(resultados)}{extra}")

    def dibujar_gantt(self, resultados: dict) -> None:
        c = self.canvas_gantt
        c.delete("all")
        fin = max((s.fin for r in resultados.values() for s in r.segmentos), default=1)
        y = 30
        for nombre, r in resultados.items():
            tramos = []
            for s in r.segmentos:
                if s.pid:
                    tramos.append((nombre, s.inicio, s.fin, color_para(s.pid), s.pid))
                elif s.cambio_contexto:
                    tramos.append((nombre, s.inicio, s.fin, "#555555", "cc"))
                else:
                    tramos.append((nombre, s.inicio, s.fin, GRIS, ""))
            y = linea_de_tiempo(c, [nombre], tramos, fin, "Diagrama de Gantt de la CPU" if y == 30 else "",
                                y0=y, alto_fila=28, etiqueta_ancho=90) + 4
        pids = sorted({s.pid for r in resultados.values() for s in r.segmentos if s.pid})
        leyenda(c, [(p, color_para(p)) for p in pids] + [("ociosa", GRIS), ("cambio de contexto", "#555555")], 90, y)
        c.configure(scrollregion=(0, 0, 0, y + 30))
