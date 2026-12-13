"""Pestaña del Módulo 2: lectores-escritores, contador compartido y productor-consumidor."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from modulo2_sincronizacion.py import carrera, lectores_escritores, productor_consumidor

from .comun import (
    ROJO,
    Formulario,
    Pestana,
    ancho,
    crear_tabla,
    escribir,
    grafico_barras,
    grafico_lineas,
    leyenda,
    linea_de_tiempo,
    llenar_tabla,
    texto_desplazable,
    vincular,
)

COLOR_LECTOR = "#4C78A8"
COLOR_ESCRITOR = "#F58518"
COLOR_ESPERA = "#E8E8E8"


class PestanaSincronizacion(Pestana):
    titulo_pestana = "2. Sincronización"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        ttk.Label(self.panel, text="Lectores-escritores", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.form_le = Formulario(self.panel)
        self.form_le.pack(fill="x")
        self.form_le.entrada("orden", "Orden (L/E)", "LLELEEL")
        self.form_le.numero("llegada", "Llegada cada (ms)", 5, 0, 200)
        self.form_le.numero("duracion", "Duración (ms)", 30, 1, 500)
        self.form_le.casilla("sync", "Usar semáforos (sincronizado)", True)
        self.form_le.boton("Ejecutar lectores-escritores", self.proteger(self.ejecutar_lectores_escritores))

        ttk.Separator(self.panel).pack(fill="x", pady=8)
        ttk.Label(self.panel, text="Contador compartido", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.form_c = Formulario(self.panel)
        self.form_c.pack(fill="x")
        self.form_c.numero("hilos", "Hilos", 4, 1, 32)
        self.form_c.numero("iteraciones", "Iteraciones", 200, 1, 5000)
        self.form_c.numero("ventanillas", "Ventanillas (sem. contador)", 2, 1, 16)
        self.form_c.boton("Comparar los 4 modos", self.proteger(self.ejecutar_carrera))

        ttk.Separator(self.panel).pack(fill="x", pady=8)
        ttk.Label(self.panel, text="Productor-consumidor", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.form_pc = Formulario(self.panel)
        self.form_pc.pack(fill="x")
        self.form_pc.numero("productores", "Productores", 2, 1, 8)
        self.form_pc.numero("consumidores", "Consumidores", 2, 1, 8)
        self.form_pc.numero("capacidad", "Capacidad del buffer", 3, 1, 20)
        self.form_pc.numero("elementos", "Elementos por productor", 5, 1, 50)
        self.form_pc.boton("Ejecutar productor-consumidor", self.proteger(self.ejecutar_productor_consumidor))

        self.libro = ttk.Notebook(self.area)
        self.libro.grid(row=0, column=0, sticky="nsew")
        self.area.rowconfigure(0, weight=1)

        hoja_le = ttk.Frame(self.libro, padding=4)
        hoja_le.columnconfigure(0, weight=1)
        hoja_le.rowconfigure(0, weight=1)
        self.canvas_le = tk.Canvas(hoja_le, height=330, background="white", highlightthickness=0)
        self.canvas_le.grid(row=0, column=0, sticky="nsew")
        self.resumen_le = ttk.Label(hoja_le, text="", font=("Segoe UI", 10))
        self.resumen_le.grid(row=1, column=0, sticky="w", pady=4)
        self.traza_le = texto_desplazable(hoja_le, alto=9)
        self.traza_le.marco.grid(row=2, column=0, sticky="nsew")
        self.libro.add(hoja_le, text="Lectores-escritores")

        hoja_c = ttk.Frame(self.libro, padding=4)
        hoja_c.columnconfigure(0, weight=1)
        self.tabla_c = crear_tabla(hoja_c, ("modo", "esperado", "final", "perdidas", "máx. en zona", "límite"), alto=4)
        self.tabla_c.marco.grid(row=0, column=0, sticky="ew")
        self.canvas_c = tk.Canvas(hoja_c, height=300, background="white", highlightthickness=0)
        self.canvas_c.grid(row=1, column=0, sticky="nsew", pady=6)
        self.libro.add(hoja_c, text="Contador compartido")

        hoja_pc = ttk.Frame(self.libro, padding=4)
        hoja_pc.columnconfigure(0, weight=1)
        self.canvas_pc = tk.Canvas(hoja_pc, height=300, background="white", highlightthickness=0)
        self.canvas_pc.grid(row=0, column=0, sticky="nsew")
        self.resumen_pc = ttk.Label(hoja_pc, text="")
        self.resumen_pc.grid(row=1, column=0, sticky="w", pady=4)
        self.traza_pc = texto_desplazable(hoja_pc, alto=10)
        self.traza_pc.marco.grid(row=2, column=0, sticky="nsew")
        self.libro.add(hoja_pc, text="Productor-consumidor")

    # ------------------------------------------------------------ acciones
    def ejecutar_lectores_escritores(self) -> None:
        ops = lectores_escritores.operaciones_desde_orden(
            str(self.form_le.valor("orden")), self.form_le.entero("llegada", "llegada", 0),
            self.form_le.entero("duracion", "duración", 1))
        sync = bool(self.form_le.valor("sync"))
        r = lectores_escritores.simular(ops, sincronizar=sync)
        self.resultado_le = r
        self.libro.select(0)
        vincular(self.canvas_le, lambda: self._dibujar_le(ops, r, sync))
        estado = "correcto" if r.violaciones == 0 and r.integridad else "con errores"
        self.resumen_le.configure(
            text=f"Lecturas {r.lecturas} · escrituras {r.escrituras} · máx. lectores juntos "
                 f"{r.max_lectores_simultaneos} · violaciones {r.violaciones} · padrón "
                 f"{'íntegro' if r.integridad else 'DAÑADO (se perdieron matrículas)'} → {estado}",
            foreground="#2CA02C" if estado == "correcto" else ROJO)
        escribir(self.traza_le, "instante  ms        entidad   acción           datos\n" + "\n".join(
            f"{x.instante:>8}  {x.ms:>8.2f}  {x.entidad:<8}  {x.accion:<15}  "
            + ", ".join(f"{k}={v}" for k, v in x.datos.items()) for x in r.registros))
        self.avisar(f"Lectores-escritores {'sincronizado' if sync else 'sin sincronizar'}: "
                    f"{r.violaciones} violaciones")

    def _dibujar_le(self, ops, r, sync) -> None:  # type: ignore[no-untyped-def]
        c = self.canvas_le
        c.delete("all")
        llegada, inicio, tramos = {}, {}, []
        violaciones = []
        tipo = {o.id: o.tipo for o in ops}
        for reg in r.registros:
            if reg.accion == "llegada":
                llegada[reg.entidad] = reg.ms
            elif reg.accion == "inicio_seccion":
                inicio[reg.entidad] = reg.ms
                tramos.append((reg.entidad, llegada.get(reg.entidad, reg.ms), reg.ms, COLOR_ESPERA, "espera"))
            elif reg.accion == "fin_seccion":
                color = COLOR_LECTOR if tipo.get(reg.entidad) == "lector" else COLOR_ESCRITOR
                tramos.append((reg.entidad, inicio.get(reg.entidad, reg.ms), reg.ms, color,
                               "lee" if color == COLOR_LECTOR else "escribe"))
            elif reg.accion == "violacion":
                violaciones.append((reg.entidad, reg.ms))
        fin = max((t[2] for t in tramos), default=1)
        filas = [o.id for o in ops]
        titulo = "Sección crítica sobre el padrón (" + ("con semáforos" if sync else "SIN sincronización") + ")"
        y = linea_de_tiempo(c, filas, tramos, fin, titulo, y0=34, alto_fila=30, etiqueta_ancho=50)
        escala = (ancho(c) - 70) / (fin or 1)
        for entidad, ms in violaciones:
            fila = filas.index(entidad)
            x, yy = 50 + ms * escala, 34 + fila * 30 + 15
            c.create_text(x, yy, text="✖", fill=ROJO, font=("Segoe UI", 14, "bold"))
        leyenda(c, [("lector en sección", COLOR_LECTOR), ("escritor en sección", COLOR_ESCRITOR),
                    ("esperando semáforo", "#C8C8C8"), ("✖ violación", ROJO)], 50, y)

    def ejecutar_carrera(self) -> None:
        h = self.form_c.entero("hilos", "hilos", 1)
        it = self.form_c.entero("iteraciones", "iteraciones", 1)
        v = self.form_c.entero("ventanillas", "ventanillas", 1)
        resultados = [carrera.simular(m, h, it, v) for m in carrera.MODOS]
        self.resultados_carrera = resultados
        self.libro.select(1)
        llenar_tabla(self.tabla_c, [(r.modo, r.esperado, r.final, r.perdidas, r.max_en_zona, r.limite_zona)
                                    for r in resultados],
                     ["malo" if r.perdidas else "bueno" for r in resultados])
        grafico_barras(self.canvas_c, [r.modo for r in resultados],
                       {"esperado": [r.esperado for r in resultados], "final": [r.final for r in resultados]},
                       "Incrementos esperados vs. obtenidos (sin-sync pierde actualizaciones)", formato="{:.0f}")
        self.avisar(f"Contador: sin-sync perdió {resultados[0].perdidas} de {resultados[0].esperado} incrementos")

    def ejecutar_productor_consumidor(self) -> None:
        r = productor_consumidor.simular(
            self.form_pc.entero("productores", "productores", 1), self.form_pc.entero("consumidores", "consumidores", 1),
            self.form_pc.entero("capacidad", "capacidad", 1), self.form_pc.entero("elementos", "elementos", 1))
        self.resultado_pc = r
        self.libro.select(2)
        grafico_lineas(self.canvas_pc, list(range(1, len(r.ocupacion) + 1)),
                       {"ocupación": list(r.ocupacion), "capacidad": [r.capacidad] * len(r.ocupacion)},
                       "Ocupación del buffer después de cada operación", "operación")
        self.resumen_pc.configure(text=f"Producidos {r.producidos} · consumidos {r.consumidos} · ocupación máxima "
                                       f"{r.max_ocupacion} de {r.capacidad} · desbordes {r.violaciones}")
        escribir(self.traza_pc, "\n".join(f"{x.instante:>4}  {x.ms:>8.2f} ms  {x.entidad:<4} {x.accion:<8} "
                                          f"{x.datos['item']:<6} buffer={x.datos['ocupacion']}" for x in r.registros))
        self.avisar("Productor-consumidor terminado: el buffer nunca superó su capacidad"
                    if r.violaciones == 0 else "Productor-consumidor desbordó el buffer", r.violaciones > 0)
