"""Pestaña del Módulo 5: sondeo, interrupciones y DMA; sistema de archivos con permisos."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from modulo5_es_archivos.py.entrada_salida import TECNICAS, ParametrosES, comparar, comparar_buffering
from modulo5_es_archivos.py.permisos import PermisoDenegado, Usuario
from modulo5_es_archivos.py.sistema_archivos import METODOS, ErrorArchivo, SistemaArchivos

from .comun import (
    FUENTE_CHICA,
    ROJO,
    VERDE,
    Formulario,
    Pestana,
    color_para,
    crear_tabla,
    escribir,
    grafico_barras,
    leyenda,
    linea_de_tiempo,
    llenar_tabla,
    texto_desplazable,
    titulo,
    vincular,
)

COLORES_TRAMO = {"sondeo": "#E45756", "copia": "#F58518", "isr": "#B279A2", "programar": "#9D755D",
                 "util": "#54A24B", "transferencia": "#4C78A8"}
USUARIOS = {"registro (secretaria)": Usuario("registro", "secretaria"),
            "alumno01 (alumnos)": Usuario("alumno01", "alumnos"),
            "docente01 (secretaria)": Usuario("docente01", "secretaria"),
            "root": Usuario("root", "root")}


class PestanaArchivos(Pestana):
    titulo_pestana = "5. E/S y archivos"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        ttk.Label(self.panel, text="Técnicas de E/S", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.form_es = Formulario(self.panel)
        self.form_es.pack(fill="x")
        self.form_es.numero("palabras", "Palabras a transferir", 6, 1, 40)
        self.form_es.numero("t_dispositivo", "Tiempo del dispositivo", 4, 1, 20)
        self.form_es.numero("t_isr", "Coste de la ISR", 2, 1, 10)
        self.form_es.numero("t_programar_dma", "Programar DMA", 3, 1, 10)
        self.form_es.boton("Comparar sondeo, interrupciones y DMA", self.proteger(self.ejecutar_es))

        ttk.Separator(self.panel).pack(fill="x", pady=8)
        ttk.Label(self.panel, text="Sistema de archivos", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.form_fs = Formulario(self.panel)
        self.form_fs.pack(fill="x")
        self.form_fs.opciones("usuario", "Usuario", list(USUARIOS))
        self.form_fs.entrada("nombre", "Archivo", "boleta_P001.txt", 18)
        self.form_fs.entrada("contenido", "Contenido", "P001: SO101, BD202. Total 8 creditos.", 18)
        self.form_fs.opciones("metodo", "Asignación", list(METODOS))
        self.form_fs.entrada("permisos", "Permisos (octal)", "640")
        acciones = ttk.Frame(self.panel)
        acciones.pack(fill="x", pady=4)
        for texto, accion in (("Crear", self.crear), ("Leer", self.leer), ("Eliminar", self.eliminar),
                              ("chmod", self.chmod)):
            ttk.Button(acciones, text=texto, command=self.proteger(accion)).pack(side="left", expand=True, fill="x")
        ttk.Button(self.panel, text="Reiniciar disco con la demostración", command=self.proteger(self.demo)).pack(fill="x")
        self.salida_fs = ttk.Label(self.panel, text="", wraplength=270, justify="left")
        self.salida_fs.pack(anchor="w", pady=6)

        self.libro = ttk.Notebook(self.area)
        self.libro.grid(row=0, column=0, sticky="nsew")
        self.area.rowconfigure(0, weight=1)
        hoja_es = ttk.Frame(self.libro, padding=4)
        hoja_es.columnconfigure(0, weight=1)
        hoja_es.columnconfigure(1, weight=1)
        self.canvas_es = tk.Canvas(hoja_es, height=360, background="white", highlightthickness=0)
        self.canvas_es.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.tabla_es = crear_tabla(hoja_es, ("técnica", "tiempo total", "CPU en E/S", "CPU libre %",
                                              "interrupciones", "consultas"), alto=3)
        self.tabla_es.marco.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        self.canvas_cpu = tk.Canvas(hoja_es, height=200, background="white", highlightthickness=0)
        self.canvas_cpu.grid(row=2, column=0, sticky="nsew")
        self.canvas_buffer = tk.Canvas(hoja_es, height=200, background="white", highlightthickness=0)
        self.canvas_buffer.grid(row=2, column=1, sticky="nsew")
        self.libro.add(hoja_es, text="Técnicas de E/S")

        hoja_fs = ttk.Frame(self.libro, padding=4)
        hoja_fs.columnconfigure(0, weight=1)
        self.canvas_disco = tk.Canvas(hoja_fs, height=230, background="white", highlightthickness=0)
        self.canvas_disco.grid(row=0, column=0, sticky="nsew")
        self.tabla_dir = crear_tabla(hoja_fs, ("archivo", "método", "bytes", "bloques", "índice", "dueño", "permisos",
                                               "accesos bloque 2"), alto=5)
        self.tabla_dir.marco.grid(row=1, column=0, sticky="ew", pady=4)
        self.bitacora = texto_desplazable(hoja_fs, alto=8)
        self.bitacora.marco.grid(row=2, column=0, sticky="nsew")
        self.libro.add(hoja_fs, text="Sistema de archivos")
        self.recorrido: list[int] = []
        self.demo()

    # ------------------------------------------------------------ E/S
    def ejecutar_es(self) -> None:
        p = ParametrosES(palabras=self.form_es.entero("palabras", "palabras", 1),
                         t_dispositivo=self.form_es.entero("t_dispositivo", "tiempo del dispositivo", 1),
                         t_isr=self.form_es.entero("t_isr", "coste de la ISR", 1),
                         t_programar_dma=self.form_es.entero("t_programar_dma", "programar DMA", 1))
        r = comparar(p)
        self.resultados_es = r
        self.libro.select(0)
        vincular(self.canvas_es, lambda: self._dibujar_es(r))
        llenar_tabla(self.tabla_es, [(t, x.tiempo_total, x.cpu_en_es, x.cpu_libre_pct, x.interrupciones, x.consultas)
                                     for t, x in r.items()])
        grafico_barras(self.canvas_cpu, list(TECNICAS), {"CPU libre %": [r[t].cpu_libre_pct for t in TECNICAS]},
                       "CPU disponible para otros procesos (%)")
        buf = comparar_buffering(bloques=p.palabras, t_lectura=p.t_dispositivo, t_proceso=3)
        grafico_barras(self.canvas_buffer, list(buf), {"tiempo": list(buf.values())},
                       "Leer y procesar bloques: efecto del buffering", formato="{:.0f}")
        self.avisar(f"E/S: DMA deja la CPU libre {r['dma'].cpu_libre_pct}% del tiempo; sondeo, "
                    f"{r['sondeo'].cpu_libre_pct}%")

    def _dibujar_es(self, r) -> None:  # type: ignore[no-untyped-def]
        c = self.canvas_es
        c.delete("all")
        fin = max(x.tiempo_total for x in r.values())
        y = 34
        for tecnica in TECNICAS:
            res = r[tecnica]
            filas = ["CPU", "Dispositivo"] + (["DMA"] if tecnica == "dma" else [])
            tramos = [(t.actor, t.inicio, t.fin, COLORES_TRAMO[t.tipo], t.tipo if t.tipo != "transferencia" else "")
                      for t in res.tramos]
            y = linea_de_tiempo(c, filas, tramos, fin, f"{tecnica} · total {res.tiempo_total} · CPU libre "
                                f"{res.cpu_libre_pct}%", y0=y, alto_fila=22, etiqueta_ancho=90) + 18
        leyenda(c, [("sondeo (espera activa)", COLORES_TRAMO["sondeo"]), ("copia", COLORES_TRAMO["copia"]),
                    ("ISR", COLORES_TRAMO["isr"]), ("programar DMA", COLORES_TRAMO["programar"]),
                    ("CPU libre para otros procesos", COLORES_TRAMO["util"]),
                    ("dispositivo trabajando", COLORES_TRAMO["transferencia"])], 10, y - 10)

    # ------------------------------------------------------------ sistema de archivos
    def demo(self) -> None:
        from modulo5_es_archivos.py.adaptador import recorrido_demo
        self.fs = SistemaArchivos(32, 16)
        recorrido_demo(self.fs)
        self.recorrido = []
        self.refrescar_fs()
        self.avisar("Disco reiniciado: 32 bloques de 16 bytes con la demostración de boletas")

    def _usuario(self) -> Usuario:
        return USUARIOS[str(self.form_fs.valor("usuario"))]

    def _intentar(self, accion: str, funcion) -> None:  # type: ignore[no-untyped-def]
        try:
            mensaje = funcion()
            self.salida_fs.configure(text=mensaje, foreground=VERDE)
            self.avisar(mensaje.splitlines()[0])
        except (ErrorArchivo, PermisoDenegado, ValueError) as error:
            self.salida_fs.configure(text=f"{accion}: {error}", foreground=ROJO)
            self.avisar(f"{accion} rechazado: {error}", error=True)
        self.refrescar_fs()

    def crear(self) -> None:
        def hacer() -> str:
            a = self.fs.crear(self._usuario(), str(self.form_fs.valor("nombre")).strip(),
                              str(self.form_fs.valor("contenido")), str(self.form_fs.valor("metodo")),
                              str(self.form_fs.valor("permisos")))
            self.recorrido = a.bloques_ocupados
            return f"Creado {a.nombre} ({a.metodo}) en los bloques {a.bloques}" + (
                f", índice en {a.bloque_indice}" if a.bloque_indice is not None else "")
        self._intentar("Crear", hacer)

    def leer(self) -> None:
        def hacer() -> str:
            contenido, recorrido = self.fs.leer(self._usuario(), str(self.form_fs.valor("nombre")).strip())
            self.recorrido = recorrido
            return f"Leído con {len(recorrido)} accesos a disco, recorrido {recorrido}:\n«{contenido}»"
        self._intentar("Leer", hacer)

    def eliminar(self) -> None:
        def hacer() -> str:
            nombre = str(self.form_fs.valor("nombre")).strip()
            self.fs.eliminar(self._usuario(), nombre)
            self.recorrido = []
            return f"Eliminado {nombre}: sus bloques quedan libres"
        self._intentar("Eliminar", hacer)

    def chmod(self) -> None:
        def hacer() -> str:
            nombre = str(self.form_fs.valor("nombre")).strip()
            self.fs.chmod(self._usuario(), nombre, str(self.form_fs.valor("permisos")))
            return f"Permisos de {nombre}: {self.fs.directorio[nombre].permisos.simbolico}"
        self._intentar("chmod", hacer)

    def refrescar_fs(self) -> None:
        vincular(self.canvas_disco, self._dibujar_disco)
        fs = self.fs
        filas = []
        for a in fs.directorio.values():
            accesos = fs.accesos_para_bloque(a.nombre, 2) if len(a.bloques) > 2 else "-"
            filas.append((a.nombre, a.metodo, a.tamano, a.bloques, a.bloque_indice, f"{a.propietario}:{a.grupo}",
                          a.permisos.simbolico, accesos))
        llenar_tabla(self.tabla_dir, filas)
        escribir(self.bitacora, "\n".join(
            f"{o.numero:>3}  {o.usuario:<10} {o.accion:<8} {o.archivo:<20} {o.resultado:<9} "
            + ", ".join(f"{k}={v}" for k, v in o.datos.items()) for o in fs.bitacora))
        self.bitacora.see("end")

    def _dibujar_disco(self) -> None:
        c = self.canvas_disco
        c.delete("all")
        fs = self.fs
        titulo(c, f"Disco: {fs.total_bloques} bloques de {fs.tamano_bloque} B · libres {len(fs.libres)} · "
                  f"fragmentación externa {fs.fragmentacion_externa_pct()}%")
        por_fila, lado = 16, 40
        indices = {a.bloque_indice for a in fs.directorio.values() if a.bloque_indice is not None}
        for b, dueno in enumerate(fs.mapa()):
            x, y = 20 + (b % por_fila) * (lado + 4), 34 + (b // por_fila) * (lado + 22)
            color = color_para(dueno) if dueno else "#F2F2F2"
            ancho_borde = 3 if b in self.recorrido else 1
            c.create_rectangle(x, y, x + lado, y + lado, fill=color, outline=ROJO if b in self.recorrido else "#BBB",
                               width=ancho_borde, stipple="gray50" if b in indices else "")
            c.create_text(x + lado / 2, y + lado / 2, text=str(b), font=FUENTE_CHICA,
                          fill="white" if dueno else "#777")
            if fs.siguiente[b] is not None and dueno:
                c.create_text(x + lado / 2, y + lado + 8, text=f"→{fs.siguiente[b]}" if fs.siguiente[b] >= 0 else "fin",
                              font=FUENTE_CHICA, fill="#555")
        leyenda(c, [(n, color_para(n)) for n in fs.directorio] + [("libre", "#F2F2F2")], 20, 190)
        c.create_text(20, 214, anchor="w", font=FUENTE_CHICA,
                      text="Borde rojo: bloques del último recorrido. Tramado: bloque índice. →n: puntero enlazado.")
