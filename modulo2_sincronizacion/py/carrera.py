"""Condición de carrera sobre un contador compartido y cómo evitarla.

Equivale a `c/semaforos.c`. Varios validadores suman 1 al contador de
matriculados. La suma se hace en tres pasos (leer, ceder la CPU, escribir)
para que la carrera aparezca también con el GIL de CPython.

Modos:
  sin-sync  sin protección: se pierden incrementos.
  mutex     threading.Lock: un validador a la vez.
  binario   threading.Semaphore(1).
  contador  threading.Semaphore(V): hasta V validadores en la zona de
            atención; la suma va protegida por un mutex interno.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

MODOS = ("sin-sync", "mutex", "binario", "contador")


@dataclass(frozen=True, slots=True)
class ResultadoCarrera:
    modo: str
    hilos: int
    iteraciones: int
    esperado: int
    final: int
    perdidas: int
    max_en_zona: int
    limite_zona: int


def simular(modo: str, hilos: int = 4, iteraciones: int = 200, ventanillas: int = 2) -> ResultadoCarrera:
    if modo not in MODOS:
        raise ValueError(f"modo desconocido {modo!r}; válidos: {', '.join(MODOS)}")
    if min(hilos, iteraciones, ventanillas) < 1:
        raise ValueError("hilos, iteraciones y ventanillas deben ser >= 1")

    estado = {"contador": 0, "en_zona": 0, "max_en_zona": 0}
    mutex = threading.Lock()
    binario = threading.Semaphore(1)
    zona = threading.Semaphore(ventanillas)
    vigilancia = threading.Lock()

    def sumar_uno() -> None:
        valor = estado["contador"]
        time.sleep(0)  # cede la CPU entre leer y escribir
        estado["contador"] = valor + 1

    def medir(delta: int) -> None:
        with vigilancia:
            estado["en_zona"] += delta
            estado["max_en_zona"] = max(estado["max_en_zona"], estado["en_zona"])

    def validador() -> None:
        for _ in range(iteraciones):
            if modo == "sin-sync":
                medir(1)
                sumar_uno()
                medir(-1)
            elif modo == "mutex":
                with mutex:
                    medir(1)
                    sumar_uno()
                    medir(-1)
            elif modo == "binario":
                with binario:
                    medir(1)
                    sumar_uno()
                    medir(-1)
            else:
                with zona:
                    medir(1)
                    time.sleep(0)
                    with mutex:
                        sumar_uno()
                    medir(-1)

    trabajadores = [threading.Thread(target=validador, daemon=True) for _ in range(hilos)]
    for hilo in trabajadores:
        hilo.start()
    for hilo in trabajadores:
        hilo.join(timeout=60)

    esperado = hilos * iteraciones
    limite = {"sin-sync": hilos, "mutex": 1, "binario": 1, "contador": ventanillas}[modo]
    return ResultadoCarrera(
        modo=modo,
        hilos=hilos,
        iteraciones=iteraciones,
        esperado=esperado,
        final=estado["contador"],
        perdidas=esperado - estado["contador"],
        max_en_zona=estado["max_en_zona"],
        limite_zona=limite,
    )
