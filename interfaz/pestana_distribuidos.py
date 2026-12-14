"""Pestaña del Módulo 7: diagrama de secuencia de mensajes entre nodos de facultades."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk

from modulo7_distribuidos.py.nodo import escenario_facultades

from .comun import (
    FUENTE_CHICA,
    ROJO,
    Formulario,
    Pestana,
    ancho,
    color_para,
    crear_tabla,
    escribir,
    leyenda,
    llenar_tabla,
    texto_desplazable,
    titulo,
    vincular,
)


class PestanaDistribuidos(Pestana):
    titulo_pestana = "7. Distribuidos"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        self.form = Formulario(self.panel)
        self.form.pack(fill="x")
        self.form.entrada("perdida", "Prob. de pérdida (0 a 0.9)", "0.2")
        self.form.numero("semilla", "Semilla", 7, 0, 9999)
        self.form.numero("latencia", "Latencia", 2, 1, 10)
        self.form.boton("Simular escenario de facultades", self.proteger(self.ejecutar))
        ttk.Separator(self.panel).pack(fill="x", pady=8)
        ttk.Label(self.panel, text="Procesos reales del SO", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(self.panel, text="Lanza dos procesos (multiprocessing):\nun servidor FIIS y un cliente FC\n"
                                   "que se comunican solo por colas.", justify="left").pack(anchor="w")
        self.boton_reales = ttk.Button(self.panel, text="Ejecutar con procesos reales",
                                       command=self.proteger(self.ejecutar_reales))
        self.boton_reales.pack(fill="x", pady=4)
        self.salida_reales = texto_desplazable(self.panel, alto=12)
        self.salida_reales.configure(width=42)
        self.salida_reales.marco.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self.area, background="white", highlightthickness=0, height=420)
        barra = ttk.Scrollbar(self.area, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        self.area.rowconfigure(0, weight=1)
        self.tabla_ops = crear_tabla(self.area, ("operación", "resultado"), alto=7,
                                     anchos={"operación": 260, "resultado": 520})
        self.tabla_ops.marco.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        self.resumen = ttk.Label(self.area, text="", wraplength=760, justify="left")
        self.resumen.grid(row=2, column=0, sticky="w")
        self.hilo: threading.Thread | None = None

    def ejecutar(self) -> None:
        try:
            perdida = float(str(self.form.valor("perdida")).replace(",", "."))
        except ValueError:
            raise ValueError("la probabilidad de pérdida debe ser un número entre 0 y 0.9") from None
        if not 0 <= perdida <= 0.9:
            raise ValueError("la probabilidad de pérdida debe estar entre 0 y 0.9")
        red, operaciones = escenario_facultades(perdida, self.form.entero("semilla", "semilla", 0),
                                                self.form.entero("latencia", "latencia", 1))
        self.red, self.operaciones = red, operaciones
        vincular(self.canvas, lambda: self.dibujar(red))
        llenar_tabla(self.tabla_ops, [(o["operacion"], ", ".join(f"{k}={v}" for k, v in o["resultado"].items()))
                                      for o in operaciones],
                     ["malo" if o["resultado"].get("ok") is False else "bueno" for o in operaciones])
        enviados = sum(e.accion == "enviado" for e in red.linea)
        perdidos = sum(e.accion == "perdido" for e in red.linea)
        relojes = ", ".join(f"{n.nombre}={n.reloj}" for n in red.nodos.values())
        self.resumen.configure(text=f"Mensajes enviados {enviados} · perdidos {perdidos} · reintentos "
                                    f"{sum(e.accion == 'reintento' for e in red.linea)} · tiempo {red.tiempo} · "
                                    f"relojes de Lamport: {relojes}")
        self.avisar(f"Red simulada: {enviados} envíos, {perdidos} perdidos y recuperados con reintentos")

    def dibujar(self, red) -> None:  # type: ignore[no-untyped-def]
        c = self.canvas
        c.delete("all")
        nombres = list(red.nodos)
        w = ancho(c)
        xs = {n: 110 + i * (w - 220) / max(len(nombres) - 1, 1) for i, n in enumerate(nombres)}
        titulo(c, "Diagrama de secuencia (tiempo hacia abajo)")
        y0 = 60
        for n, x in xs.items():
            c.create_rectangle(x - 40, y0 - 26, x + 40, y0 - 4, fill=color_para(n), outline="")
            c.create_text(x, y0 - 15, text=n, fill="white", font=("Segoe UI", 10, "bold"))
        y = y0 + 10
        enviados: dict[int, float] = {}
        for e in red.linea:
            m = e.mensaje
            x1, x2 = xs[m.origen], xs[m.destino]
            if e.accion == "enviado":
                enviados[m.id] = y
            elif e.accion == "recibido":
                ya = enviados.get(m.id, y)
                color = "#4C78A8" if m.tipo == "solicitud" else ("#54A24B" if m.tipo == "respuesta" else "#B279A2")
                c.create_line(x1, ya, x2, y + 14, arrow="last", fill=color, width=2)
                etiqueta = f"{m.operacion} [L={m.lamport}]"
                c.create_text((x1 + x2) / 2, (ya + y + 14) / 2 - 8, text=etiqueta, font=FUENTE_CHICA, fill=color)
                y += 30
            elif e.accion == "perdido":
                ya = enviados.get(m.id, y)
                xm = x1 + (x2 - x1) * 0.55
                c.create_line(x1, ya, xm, y + 10, fill=ROJO, width=2, dash=(4, 2))
                c.create_text(xm, y + 10, text="✖ perdido", fill=ROJO, font=FUENTE_CHICA, anchor="w")
                y += 24
            elif e.accion == "reintento":
                c.create_text(x1, y + 6, text=f"↻ reintento msg {m.id} (t={e.tiempo})", fill="#9D755D",
                              font=FUENTE_CHICA, anchor="w" if x1 < x2 else "e")
                y += 18
        for x in xs.values():
            c.tag_lower(c.create_line(x, y0, x, y + 10, fill="#AAA", dash=(3, 3)))
        leyenda(c, [("solicitud RPC", "#4C78A8"), ("respuesta", "#54A24B"), ("aviso (difusión)", "#B279A2"),
                    ("mensaje perdido", ROJO)], 20, int(y) + 20)
        c.configure(scrollregion=(0, 0, w, y + 50))

    def ejecutar_reales(self) -> None:
        if self.hilo and self.hilo.is_alive():
            return
        self.boton_reales.configure(state="disabled")
        escribir(self.salida_reales, "Lanzando procesos…")
        self.resultado_reales: object = None

        def trabajo() -> None:
            from modulo7_distribuidos.py.procesos_reales import ejecutar
            try:
                self.resultado_reales = ejecutar()
            except Exception as error:  # noqa: BLE001
                self.resultado_reales = error

        self.hilo = threading.Thread(target=trabajo, daemon=True)
        self.hilo.start()
        self.after(150, self._esperar_reales)

    def _esperar_reales(self) -> None:
        if self.hilo and self.hilo.is_alive():
            self.after(150, self._esperar_reales)
            return
        self.boton_reales.configure(state="normal")
        r = self.resultado_reales
        if isinstance(r, Exception):
            escribir(self.salida_reales, f"Error: {r}")
            self.avisar(f"Procesos reales: {r}", error=True)
            return
        lineas = [f"PID de la GUI:      {r.pid_principal}", f"PID servidor FIIS: {r.pid_servidor}",
                  f"PID cliente FC:    {r.pid_cliente}", ""]
        for m in r.respuestas:
            contenido = m.contenido
            estado = f"cupos={contenido['cupos']}" if contenido.get("ok") else contenido.get("error")
            lineas.append(f"{m.operacion}: {estado} (Lamport cliente {contenido['lamport_cliente']})")
        escribir(self.salida_reales, "\n".join(lineas))
        self.avisar(f"Tres procesos distintos (PID {r.pid_principal}, {r.pid_servidor}, {r.pid_cliente}) "
                    "intercambiaron mensajes")
