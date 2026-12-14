"""Productor-consumidor con buffer acotado: semáforos `vacios`, `llenos` y un mutex.

Los productores son ventanillas que generan solicitudes de matrícula; los
consumidores son validadores que las procesan. El buffer tiene capacidad
fija. La traza guarda la ocupación del buffer después de cada operación, así
se ve que nunca baja de 0 ni pasa de la capacidad.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass

from .traza import Registro, Traza


@dataclass(frozen=True, slots=True)
class ResultadoProductorConsumidor:
    capacidad: int
    producidos: int
    consumidos: int
    max_ocupacion: int
    ocupacion: tuple[int, ...]
    registros: tuple[Registro, ...]
    violaciones: int


def simular(
    productores: int = 2,
    consumidores: int = 2,
    capacidad: int = 3,
    elementos_por_productor: int = 5,
    pausa_productor_ms: int = 4,
    pausa_consumidor_ms: int = 9,
) -> ResultadoProductorConsumidor:
    if min(productores, consumidores, capacidad, elementos_por_productor) < 1:
        raise ValueError("productores, consumidores, capacidad y elementos deben ser >= 1")

    total = productores * elementos_por_productor
    traza = Traza()
    buffer: deque[str] = deque()
    vacios = threading.Semaphore(capacidad)
    llenos = threading.Semaphore(0)
    mutex = threading.Lock()
    ocupacion: list[int] = []
    medidas = {"producidos": 0, "consumidos": 0, "violaciones": 0}
    restantes = {"por_consumir": total}

    def productor(numero: int) -> None:
        for k in range(1, elementos_por_productor + 1):
            time.sleep(pausa_productor_ms / 1000)
            item = f"S{numero}-{k}"
            vacios.acquire()
            with mutex:
                buffer.append(item)
                medidas["producidos"] += 1
                ocupacion.append(len(buffer))
                if len(buffer) > capacidad:
                    medidas["violaciones"] += 1
                traza.anotar(f"P{numero}", "produce", item=item, ocupacion=len(buffer))
            llenos.release()

    def consumidor(numero: int) -> None:
        while True:
            with mutex:
                if restantes["por_consumir"] == 0:
                    return
                restantes["por_consumir"] -= 1
            llenos.acquire()
            with mutex:
                item = buffer.popleft()
                medidas["consumidos"] += 1
                ocupacion.append(len(buffer))
                traza.anotar(f"C{numero}", "consume", item=item, ocupacion=len(buffer))
            vacios.release()
            time.sleep(pausa_consumidor_ms / 1000)

    hilos = [threading.Thread(target=productor, args=(i,), daemon=True) for i in range(1, productores + 1)]
    hilos += [threading.Thread(target=consumidor, args=(i,), daemon=True) for i in range(1, consumidores + 1)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=30)

    return ResultadoProductorConsumidor(
        capacidad=capacidad,
        producidos=medidas["producidos"],
        consumidos=medidas["consumidos"],
        max_ocupacion=max(ocupacion, default=0),
        ocupacion=tuple(ocupacion),
        registros=traza.registros,
        violaciones=medidas["violaciones"],
    )
