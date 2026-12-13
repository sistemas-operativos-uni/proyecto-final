"""Simulación paso a paso de FIFO, LRU y Óptimo sobre la misma traza.

Reusa `GestorPaginacion` y, después de cada referencia, copia el contenido de
los marcos. Esa foto por paso es lo que dibuja la GUI y lo que permite
explicar cada fallo de página.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .gestor_paginacion import GestorPaginacion
from .paginacion import traducir_direccion

POLITICAS = ("FIFO", "LRU", "OPTIMO")


@dataclass(frozen=True, slots=True)
class Paso:
    indice: int
    pagina: int
    fallo: bool
    expulsada: int | None
    marcos: tuple[int | None, ...]


@dataclass(frozen=True, slots=True)
class ResultadoPaginacion:
    politica: str
    marcos: int
    referencias: tuple[int, ...]
    pasos: tuple[Paso, ...]

    @property
    def fallos(self) -> int:
        return sum(p.fallo for p in self.pasos)

    @property
    def aciertos(self) -> int:
        return len(self.pasos) - self.fallos

    @property
    def tasa_fallos(self) -> float:
        return round(100 * self.fallos / len(self.pasos), 2) if self.pasos else 0.0

    @property
    def tabla_paginas(self) -> dict[int, int]:
        """Página -> marco al final de la traza (páginas residentes)."""
        final = self.pasos[-1].marcos if self.pasos else ()
        return {pagina: marco for marco, pagina in enumerate(final) if pagina is not None}


def cargar_referencias(ruta: str | Path) -> list[int]:
    """Lee `paso,proceso_id,referencia_pagina,curso_id` y devuelve las páginas en orden de paso."""
    filas = []
    with open(ruta, newline="", encoding="utf-8") as archivo:
        lector = csv.DictReader(archivo)
        if "referencia_pagina" not in (lector.fieldnames or ()):
            raise ValueError("el escenario debe tener la columna referencia_pagina")
        for numero, fila in enumerate(lector, start=2):
            try:
                paso, pagina = int(fila["paso"]), int(fila["referencia_pagina"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"línea {numero}: paso y referencia_pagina deben ser enteros") from error
            if pagina < 0:
                raise ValueError(f"línea {numero}: la página no puede ser negativa")
            filas.append((paso, pagina))
    if not filas:
        raise ValueError("el escenario no tiene referencias")
    return [pagina for _, pagina in sorted(filas)]


def parsear_referencias(texto: str) -> list[int]:
    """`"7 0 1 2"` o `"7,0,1,2"` -> [7, 0, 1, 2]."""
    partes = texto.replace(",", " ").split()
    if not partes:
        raise ValueError("la cadena de referencias está vacía")
    try:
        paginas = [int(p) for p in partes]
    except ValueError as error:
        raise ValueError("las referencias deben ser números enteros") from error
    if any(p < 0 for p in paginas):
        raise ValueError("las páginas no pueden ser negativas")
    return paginas


def simular(referencias: list[int], marcos: int, politica: str) -> ResultadoPaginacion:
    gestor = GestorPaginacion(marcos, politica)
    pasos = []
    for indice, pagina in enumerate(referencias):
        fallo = gestor.procesar_referencia(pagina, referencias[indice + 1:])
        evento = gestor.eventos[-1]
        pasos.append(Paso(indice + 1, pagina, fallo, evento.get("pagina_expulsada"), tuple(gestor.marcos.marcos)))
    return ResultadoPaginacion(politica, marcos, tuple(referencias), tuple(pasos))


def comparar(referencias: list[int], marcos: int) -> dict[str, ResultadoPaginacion]:
    """Las tres políticas con exactamente la misma traza y cantidad de marcos."""
    return {politica: simular(referencias, marcos, politica) for politica in POLITICAS}


def curva_fallos(referencias: list[int], max_marcos: int) -> dict[str, list[int]]:
    """Fallos por política para 1..max_marcos marcos (permite ver la anomalía de Belady en FIFO)."""
    return {
        politica: [simular(referencias, m, politica).fallos for m in range(1, max_marcos + 1)]
        for politica in POLITICAS
    }


def traducir_ejemplos(resultado: ResultadoPaginacion, tamano_pagina: int, desplazamiento: int = 100) -> list[dict]:
    """Traduce una dirección lógica de cada página residente con la tabla final."""
    tabla = resultado.tabla_paginas
    ejemplos = []
    for pagina, marco in sorted(tabla.items()):
        logica = pagina * tamano_pagina + desplazamiento % tamano_pagina
        ejemplos.append({
            "direccion_logica": logica,
            "pagina": pagina,
            "desplazamiento": desplazamiento % tamano_pagina,
            "marco": marco,
            "direccion_fisica": traducir_direccion(logica, tamano_pagina, tabla),
        })
    return ejemplos
