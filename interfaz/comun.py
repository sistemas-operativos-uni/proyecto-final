"""Piezas compartidas por las pestañas: colores, tablas, gráficos y formularios.

Todo se dibuja con Tkinter puro (Canvas y ttk), sin matplotlib, para que la
GUI funcione con una instalación mínima de Python en Windows, Linux o WSL.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Iterable, Mapping, Sequence
from tkinter import ttk

PALETA = (
    "#4C78A8", "#F58518", "#54A24B", "#B279A2", "#E45756", "#72B7B2",
    "#EECA3B", "#9D755D", "#FF9DA6", "#BAB0AC", "#2F4B7C", "#A05195",
)
GRIS = "#D9D9D9"
TEXTO = "#222222"
ROJO = "#D62728"
VERDE = "#2CA02C"
FONDO = "#FFFFFF"
FUENTE = ("Segoe UI", 10)
FUENTE_CHICA = ("Segoe UI", 8)
FUENTE_TITULO = ("Segoe UI", 11, "bold")

_colores: dict[str, str] = {}


def color_para(nombre: str) -> str:
    """Color estable por nombre: el mismo proceso tiene el mismo color en toda la GUI."""
    if nombre not in _colores:
        _colores[nombre] = PALETA[len(_colores) % len(PALETA)]
    return _colores[nombre]


def ancho(canvas: tk.Canvas, minimo: int = 320) -> int:
    """Ancho real del canvas. Si aún no se muestra en pantalla, usa el de su contenedor."""
    w = canvas.winfo_width()
    if w <= 1:
        w = canvas.master.winfo_width() if canvas.master is not None else 0
    if w <= 1:
        w = 900
    return max(w, minimo)


def vincular(canvas: tk.Canvas, dibujo: Callable[[], None]) -> None:
    """Dibuja ahora y vuelve a dibujar cada vez que el canvas cambia de ancho.

    Así un gráfico creado en una pestaña oculta, o una ventana redimensionada,
    siempre ocupa el espacio real disponible.
    """
    canvas._dibujo = dibujo  # type: ignore[attr-defined]
    if not getattr(canvas, "_vinculado", False):
        def al_cambiar(evento: tk.Event) -> None:
            if evento.width != getattr(canvas, "_ultimo_ancho", None) and evento.width > 1:
                canvas._ultimo_ancho = evento.width  # type: ignore[attr-defined]
                canvas._dibujo()  # type: ignore[attr-defined]
        canvas.bind("<Configure>", al_cambiar, add="+")
        canvas._vinculado = True  # type: ignore[attr-defined]
    dibujo()


def escala_bonita(maximo: float, divisiones: int = 4) -> tuple[float, float]:
    """Devuelve (tope, paso) con pasos 1, 2, 2.5 o 5 × 10^k para etiquetas legibles."""
    if maximo <= 0:
        return 1.0, 0.25
    import math
    bruto = maximo / divisiones
    potencia = 10 ** math.floor(math.log10(bruto))
    for factor in (1, 2, 2.5, 5, 10):
        if factor * potencia >= bruto:
            paso = factor * potencia
            break
    return paso * divisiones, paso


def _etiqueta(valor: float) -> str:
    return f"{valor:.0f}" if float(valor).is_integer() else f"{valor:.2f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- tablas
def crear_tabla(padre: tk.Misc, columnas: Sequence[str], alto: int = 8, anchos: Mapping[str, int] | None = None
                ) -> ttk.Treeview:
    marco = ttk.Frame(padre)
    tabla = ttk.Treeview(marco, columns=list(columnas), show="headings", height=alto)
    for col in columnas:
        tabla.heading(col, text=col)
        tabla.column(col, width=(anchos or {}).get(col, 90), anchor="center", stretch=True)
    barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=barra.set)
    tabla.grid(row=0, column=0, sticky="nsew")
    barra.grid(row=0, column=1, sticky="ns")
    marco.columnconfigure(0, weight=1)
    marco.rowconfigure(0, weight=1)
    tabla.marco = marco  # type: ignore[attr-defined]
    tabla.tag_configure("malo", foreground=ROJO)
    tabla.tag_configure("bueno", foreground=VERDE)
    return tabla


def llenar_tabla(tabla: ttk.Treeview, filas: Iterable[Sequence[object]], etiquetas: Iterable[str] | None = None) -> None:
    tabla.delete(*tabla.get_children())
    etiquetas = list(etiquetas) if etiquetas is not None else None
    for i, fila in enumerate(filas):
        tag = (etiquetas[i],) if etiquetas and etiquetas[i] else ()
        tabla.insert("", "end", values=[_texto(v) for v in fila], tags=tag)


def _texto(valor: object) -> str:
    if isinstance(valor, float):
        return f"{valor:.2f}"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if valor is None:
        return "-"
    return str(valor)


def filas_tabla(tabla: ttk.Treeview) -> list[tuple[str, ...]]:
    return [tuple(tabla.item(i, "values")) for i in tabla.get_children()]


# ---------------------------------------------------------------- formularios
class Formulario(ttk.Frame):
    """Rejilla de etiqueta + control. `valor(clave)` devuelve el texto."""

    def __init__(self, padre: tk.Misc) -> None:
        super().__init__(padre)
        self.variables: dict[str, tk.Variable] = {}
        self.controles: dict[str, tk.Widget] = {}
        self._fila = 0

    def entrada(self, clave: str, etiqueta: str, inicial: object = "", ancho_: int = 14) -> ttk.Entry:
        var = tk.StringVar(value=str(inicial))
        control = ttk.Entry(self, textvariable=var, width=ancho_)
        self._colocar(clave, etiqueta, var, control)
        return control

    def numero(self, clave: str, etiqueta: str, inicial: int, desde: int, hasta: int) -> ttk.Spinbox:
        var = tk.StringVar(value=str(inicial))
        control = ttk.Spinbox(self, from_=desde, to=hasta, textvariable=var, width=8)
        self._colocar(clave, etiqueta, var, control)
        return control

    def opciones(self, clave: str, etiqueta: str, valores: Sequence[str], inicial: str | None = None) -> ttk.Combobox:
        var = tk.StringVar(value=inicial or valores[0])
        control = ttk.Combobox(self, textvariable=var, values=list(valores), state="readonly", width=14)
        self._colocar(clave, etiqueta, var, control)
        return control

    def casilla(self, clave: str, etiqueta: str, inicial: bool = False) -> ttk.Checkbutton:
        var = tk.BooleanVar(value=inicial)
        control = ttk.Checkbutton(self, text=etiqueta, variable=var)
        self.variables[clave] = var
        self.controles[clave] = control
        control.grid(row=self._fila, column=0, columnspan=2, sticky="w", pady=2)
        self._fila += 1
        return control

    def boton(self, texto: str, accion: Callable[[], None]) -> ttk.Button:
        control = ttk.Button(self, text=texto, command=accion)
        control.grid(row=self._fila, column=0, columnspan=2, sticky="ew", pady=(6, 2))
        self._fila += 1
        return control

    def _colocar(self, clave: str, etiqueta: str, var: tk.Variable, control: tk.Widget) -> None:
        ttk.Label(self, text=etiqueta).grid(row=self._fila, column=0, sticky="w", pady=2, padx=(0, 6))
        control.grid(row=self._fila, column=1, sticky="ew", pady=2)
        self.variables[clave] = var
        self.controles[clave] = control
        self._fila += 1

    def valor(self, clave: str) -> object:
        return self.variables[clave].get()

    def poner(self, clave: str, valor: object) -> None:
        self.variables[clave].set(valor)

    def entero(self, clave: str, nombre: str, minimo: int = 0) -> int:
        texto = str(self.valor(clave)).strip()
        try:
            numero = int(texto)
        except ValueError:
            raise ValueError(f"{nombre} debe ser un número entero, no {texto!r}") from None
        if numero < minimo:
            raise ValueError(f"{nombre} debe ser >= {minimo}")
        return numero


# ---------------------------------------------------------------- gráficos
def titulo(canvas: tk.Canvas, texto: str, x: int = 10, y: int = 12) -> None:
    canvas.create_text(x, y, text=texto, anchor="w", font=FUENTE_TITULO, fill=TEXTO)


def grafico_barras(canvas: tk.Canvas, categorias: Sequence[str], series: Mapping[str, Sequence[float]],
                   texto_titulo: str = "", alto: int | None = None, formato: str = "{:.2f}") -> None:
    """Barras agrupadas: una categoría por grupo, una serie por color."""
    categorias, series = list(categorias), {k: list(v) for k, v in series.items()}
    vincular(canvas, lambda: _grafico_barras(canvas, categorias, series, texto_titulo, alto, formato))


def _grafico_barras(canvas: tk.Canvas, categorias: Sequence[str], series: Mapping[str, Sequence[float]],
                    texto_titulo: str, alto: int | None, formato: str) -> None:
    canvas.delete("all")
    w = ancho(canvas)
    h = alto or int(canvas.cget("height"))
    titulo(canvas, texto_titulo)
    if not categorias or not series:
        return
    maximo, paso_y = escala_bonita(max((v for vals in series.values() for v in vals if v is not None), default=0))
    izq, der, arriba, abajo = 50, 20, 40, 45
    area_w, area_h = w - izq - der, h - arriba - abajo
    canvas.create_line(izq, arriba, izq, arriba + area_h, fill="#888")
    canvas.create_line(izq, arriba + area_h, izq + area_w, arriba + area_h, fill="#888")
    for k in range(5):
        y = arriba + area_h - area_h * k / 4
        canvas.create_line(izq - 3, y, izq + area_w, y, fill="#EEE")
        canvas.create_text(izq - 6, y, text=_etiqueta(paso_y * k), anchor="e", font=FUENTE_CHICA)
    grupo = area_w / len(categorias)
    n = len(series)
    barra = max(4, min(40, (grupo * 0.8) / n))
    for i, cat in enumerate(categorias):
        x0 = izq + i * grupo + (grupo - barra * n) / 2
        for j, (nombre, valores) in enumerate(series.items()):
            v = valores[i] if i < len(valores) and valores[i] is not None else 0
            y = arriba + area_h - area_h * v / maximo
            color = PALETA[j % len(PALETA)] if n > 1 else PALETA[i % len(PALETA)]
            canvas.create_rectangle(x0 + j * barra, y, x0 + (j + 1) * barra - 2, arriba + area_h, fill=color, outline="")
            canvas.create_text(x0 + j * barra + barra / 2, y - 7, text=formato.format(v), font=FUENTE_CHICA)
        canvas.create_text(izq + i * grupo + grupo / 2, arriba + area_h + 12, text=cat, font=FUENTE_CHICA)
    if n > 1:
        x = izq
        for j, nombre in enumerate(series):
            canvas.create_rectangle(x, h - 16, x + 10, h - 6, fill=PALETA[j % len(PALETA)], outline="")
            canvas.create_text(x + 14, h - 11, text=nombre, anchor="w", font=FUENTE_CHICA)
            x += 20 + 7 * len(nombre)


def grafico_lineas(canvas: tk.Canvas, xs: Sequence[float], series: Mapping[str, Sequence[float]],
                   texto_titulo: str = "", etiqueta_x: str = "", alto: int | None = None) -> None:
    xs, series = list(xs), {k: list(v) for k, v in series.items()}
    vincular(canvas, lambda: _grafico_lineas(canvas, xs, series, texto_titulo, etiqueta_x, alto))


def _grafico_lineas(canvas: tk.Canvas, xs: Sequence[float], series: Mapping[str, Sequence[float]],
                    texto_titulo: str, etiqueta_x: str, alto: int | None) -> None:
    canvas.delete("all")
    w = ancho(canvas)
    h = alto or int(canvas.cget("height"))
    titulo(canvas, texto_titulo)
    if not xs or not series:
        return
    izq, der, arriba, abajo = 50, 20, 40, 45
    area_w, area_h = w - izq - der, h - arriba - abajo
    maximo, paso_y = escala_bonita(max((v for vals in series.values() for v in vals), default=1))
    x_min, x_max = min(xs), max(xs)
    rango = (x_max - x_min) or 1

    def px(x: float) -> float:
        return izq + area_w * (x - x_min) / rango

    def py(y: float) -> float:
        return arriba + area_h - area_h * y / maximo

    canvas.create_line(izq, arriba, izq, arriba + area_h, fill="#888")
    canvas.create_line(izq, arriba + area_h, izq + area_w, arriba + area_h, fill="#888")
    for k in range(5):
        y = arriba + area_h - area_h * k / 4
        canvas.create_line(izq - 3, y, izq + area_w, y, fill="#EEE")
        canvas.create_text(izq - 6, y, text=_etiqueta(paso_y * k), anchor="e", font=FUENTE_CHICA)
    salto = max(1, len(xs) // 25)
    for x in xs[::salto]:
        canvas.create_text(px(x), arriba + area_h + 10, text=f"{x:g}", font=FUENTE_CHICA)
    canvas.create_text(izq + area_w / 2, arriba + area_h + 24, text=etiqueta_x, font=FUENTE_CHICA)
    for j, (nombre, valores) in enumerate(series.items()):
        color = PALETA[j % len(PALETA)]
        puntos = [(px(x), py(v)) for x, v in zip(xs, valores)]
        if len(puntos) > 1:
            canvas.create_line(*[c for p in puntos for c in p], fill=color, width=2)
        for x, y in puntos:
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="")
    x = izq
    for j, nombre in enumerate(series):
        canvas.create_rectangle(x, h - 14, x + 10, h - 4, fill=PALETA[j % len(PALETA)], outline="")
        canvas.create_text(x + 14, h - 9, text=nombre, anchor="w", font=FUENTE_CHICA)
        x += 24 + 7 * len(nombre)


def linea_de_tiempo(canvas: tk.Canvas, filas: Sequence[str], tramos: Sequence[tuple[str, float, float, str, str]],
                    fin: float, texto_titulo: str = "", y0: int = 30, alto_fila: int = 26,
                    etiqueta_ancho: int = 90) -> int:
    """Dibuja tramos (fila, inicio, fin, color, texto) en filas horizontales. Devuelve la y final."""
    w = ancho(canvas)
    if texto_titulo:
        titulo(canvas, texto_titulo, y=y0 - 14)
    area = w - etiqueta_ancho - 20
    escala = area / (fin or 1)
    for i, fila in enumerate(filas):
        y = y0 + i * alto_fila
        canvas.create_text(etiqueta_ancho - 6, y + alto_fila / 2, text=fila, anchor="e", font=FUENTE)
        canvas.create_rectangle(etiqueta_ancho, y + 3, etiqueta_ancho + area, y + alto_fila - 3, fill="#F4F4F4",
                                outline="")
    indice = {f: i for i, f in enumerate(filas)}
    for fila, ini, fin_, color, texto in tramos:
        if fila not in indice:
            continue
        y = y0 + indice[fila] * alto_fila
        x0, x1 = etiqueta_ancho + ini * escala, etiqueta_ancho + fin_ * escala
        canvas.create_rectangle(x0, y + 3, max(x1, x0 + 1), y + alto_fila - 3, fill=color, outline="white")
        if texto and x1 - x0 > 7 * len(texto) * 0.8:
            canvas.create_text((x0 + x1) / 2, y + alto_fila / 2, text=texto, font=FUENTE_CHICA,
                               fill="#555555" if _claro(color) else "white")
    y_eje = y0 + len(filas) * alto_fila + 2
    paso = max(1, round((fin or 1) / 20))
    t = 0
    while t <= fin:
        x = etiqueta_ancho + t * escala
        canvas.create_line(x, y_eje, x, y_eje + 4, fill="#888")
        canvas.create_text(x, y_eje + 12, text=f"{t:g}", font=FUENTE_CHICA)
        t += paso
    return y_eje + 24


def _claro(color: str) -> bool:
    if not color.startswith("#") or len(color) != 7:
        return False
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b > 186


def leyenda(canvas: tk.Canvas, elementos: Sequence[tuple[str, str]], x: int, y: int) -> None:
    for texto, color in elementos:
        canvas.create_rectangle(x, y, x + 12, y + 12, fill=color, outline="")
        canvas.create_text(x + 16, y + 6, text=texto, anchor="w", font=FUENTE_CHICA)
        x += 30 + 6 * len(texto)


def texto_desplazable(padre: tk.Misc, alto: int = 8) -> tk.Text:
    marco = ttk.Frame(padre)
    texto = tk.Text(marco, height=alto, wrap="word", font=("Consolas", 9), relief="flat", background="#FAFAFA")
    barra = ttk.Scrollbar(marco, orient="vertical", command=texto.yview)
    texto.configure(yscrollcommand=barra.set)
    texto.grid(row=0, column=0, sticky="nsew")
    barra.grid(row=0, column=1, sticky="ns")
    marco.columnconfigure(0, weight=1)
    marco.rowconfigure(0, weight=1)
    texto.marco = marco  # type: ignore[attr-defined]
    return texto


def escribir(texto: tk.Text, contenido: str) -> None:
    texto.configure(state="normal")
    texto.delete("1.0", "end")
    texto.insert("1.0", contenido)
    texto.configure(state="disabled")


class Pestana(ttk.Frame):
    """Base de las pestañas: panel de controles a la izquierda y área de resultados a la derecha."""

    titulo_pestana = ""

    def __init__(self, padre: tk.Misc, app: "object") -> None:
        super().__init__(padre, padding=6)
        self.app = app
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.panel = ttk.Frame(self, padding=(4, 4, 10, 4))
        self.panel.grid(row=0, column=0, sticky="ns")
        self.area = ttk.Frame(self)
        self.area.grid(row=0, column=1, sticky="nsew")
        self.area.columnconfigure(0, weight=1)

    def avisar(self, mensaje: str, error: bool = False) -> None:
        self.app.avisar(mensaje, error)  # type: ignore[attr-defined]

    def proteger(self, accion: Callable[[], None]) -> Callable[[], None]:
        """Envuelve una acción: un error de datos se muestra en la barra de estado, no tumba la GUI."""
        def envuelta() -> None:
            try:
                accion()
            except Exception as error:  # noqa: BLE001
                self.avisar(f"{type(error).__name__}: {error}", error=True)
        return envuelta
