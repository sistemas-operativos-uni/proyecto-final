"""Registro de eventos compartido por los hilos de una demostración.

Cada hilo anota lo que hace en una `Traza`. El instante es un reloj lógico:
un contador global que avanza en uno por evento, protegido por un candado,
así que el orden de la traza es el orden real en que ocurrieron los hechos.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

MODULO = "sincronizacion"


@dataclass(frozen=True, slots=True)
class Registro:
    instante: int
    ms: float
    entidad: str
    accion: str
    datos: dict[str, object] = field(default_factory=dict)


class Traza:
    """Lista de registros segura para varios hilos."""

    def __init__(self) -> None:
        self._candado = threading.Lock()
        self._registros: list[Registro] = []
        self._inicio = time.perf_counter()

    def anotar(self, entidad: str, accion: str, **datos: object) -> None:
        with self._candado:
            ms = round((time.perf_counter() - self._inicio) * 1000, 2)
            self._registros.append(Registro(len(self._registros) + 1, ms, entidad, accion, dict(datos)))

    @property
    def registros(self) -> tuple[Registro, ...]:
        with self._candado:
            return tuple(self._registros)
