"""Adaptador del Módulo 3 al contrato común de SO-Sim.

Lee la traza de `escenarios/accesos_cupos.csv` (o la que indique la
configuración), corre FIFO, LRU y Óptimo con los mismos marcos y devuelve un
`ModuleResult` con un evento por referencia y la comparación de fallos.
"""

from __future__ import annotations

from pathlib import Path

from core.modelos import COMPLETADO, FALLIDO, Evento, ModuleResult, SimulationConfig

from .simulacion import POLITICAS, cargar_referencias, comparar, curva_fallos, traducir_ejemplos

NOMBRE = "paginacion"
ESCENARIO_POR_DEFECTO = Path(__file__).resolve().parents[2] / "escenarios" / "accesos_cupos.csv"


class ModuloPaginacion:
    """Paginación y reemplazo de páginas (Módulo 3) como módulo de SO-Sim."""

    nombre = NOMBRE

    def __init__(self, marcos: int = 3, tamano_pagina: int = 256, referencias: list[int] | None = None) -> None:
        self.marcos = marcos
        self.tamano_pagina = tamano_pagina
        self.referencias = referencias

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        escenario = config.escenario or ESCENARIO_POR_DEFECTO
        try:
            referencias = list(self.referencias) if self.referencias else cargar_referencias(escenario)
            if self.marcos < 1:
                raise ValueError("la cantidad de marcos debe ser >= 1")
            resultados = comparar(referencias, self.marcos)
        except (ValueError, OSError) as error:
            return ModuleResult(NOMBRE, FALLIDO, (), {"escenario": escenario.name}, (str(error),))

        eventos = []
        for politica, resultado in resultados.items():
            for paso in resultado.pasos:
                eventos.append(Evento(
                    paso.indice, NOMBRE, f"pagina {paso.pagina}", "fallo" if paso.fallo else "acierto",
                    {"politica": politica, "expulsada": paso.expulsada, "marcos": list(paso.marcos)},
                ))
        fallos = {p: r.fallos for p, r in resultados.items()}
        metricas = {
            "escenario": "cadena manual" if self.referencias else escenario.name,
            "referencias": len(referencias),
            "marcos": self.marcos,
            "politicas": {
                p: {"fallos": r.fallos, "aciertos": r.aciertos, "tasa_fallos_pct": r.tasa_fallos}
                for p, r in resultados.items()
            },
            "mejor": min(POLITICAS, key=lambda p: (fallos[p], POLITICAS.index(p))),
            "curva_fallos": curva_fallos(referencias, max(self.marcos + 3, 6)),
            "traduccion": traducir_ejemplos(resultados["LRU"], self.tamano_pagina),
        }
        return ModuleResult(NOMBRE, COMPLETADO, tuple(eventos), metricas)
