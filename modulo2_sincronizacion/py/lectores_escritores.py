"""Lectores y escritores sobre el padrón de matrícula, con hilos reales.

Es la versión Python del programa `c/lectores_escritores.c` y usa el mismo
protocolo (tercer problema clásico, sin inanición):

* `cola_servicio` (semáforo binario): fila única. Un escritor que espera no
  es rebasado por lectores que llegan después.
* `acceso_padron` (semáforo binario): el primer lector lo toma por todo el
  grupo y el último lo suelta; el escritor lo toma en exclusiva.
* `mutex_lectores` (Lock): protege el contador de lectores.

Con `sincronizar=False` los hilos entran sin protocolo. Sirve para ver en la
traza la violación: un escritor dentro a la vez que otro hilo.

Detección: aparte del protocolo, unos contadores protegidos por su propio
candado miden cuántos lectores y escritores hay dentro. Si un escritor
convive con alguien más, se anota un evento `violacion`.
"""

from __future__ import annotations

import csv
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .traza import Registro, Traza

LECTOR = "lector"
ESCRITOR = "escritor"
CURSOS = ("SO101", "BD202", "ARQ110", "RED301")
CUPOS_POR_CURSO = 30


@dataclass(frozen=True, slots=True)
class Operacion:
    id: str
    tipo: str
    llegada_ms: int
    duracion_ms: int

    def __post_init__(self) -> None:
        if self.tipo not in (LECTOR, ESCRITOR):
            raise ValueError(f"{self.id}: tipo debe ser lector o escritor, no {self.tipo!r}")
        if self.llegada_ms < 0 or self.duracion_ms < 0:
            raise ValueError(f"{self.id}: los tiempos no pueden ser negativos")


@dataclass(frozen=True, slots=True)
class ResultadoLectoresEscritores:
    sincronizado: bool
    registros: tuple[Registro, ...]
    lecturas: int
    escrituras: int
    max_lectores_simultaneos: int
    violaciones: int
    padron: dict[str, int]
    integridad: bool


def operaciones_desde_orden(orden: str, llegada_cada_ms: int = 4, duracion_ms: int = 25) -> list[Operacion]:
    """`"LLELE"` -> L1, L2, E3, L4, E5 con llegadas escalonadas."""
    operaciones = []
    for indice, letra in enumerate(orden.strip().upper(), start=1):
        if letra not in "LE":
            raise ValueError(f"el orden solo admite L y E, recibió {letra!r}")
        tipo = LECTOR if letra == "L" else ESCRITOR
        operaciones.append(Operacion(f"{letra}{indice}", tipo, (indice - 1) * llegada_cada_ms, duracion_ms))
    return operaciones


def cargar_operaciones(ruta: str | Path) -> list[Operacion]:
    """Lee un CSV `id,tipo,llegada_ms,duracion_ms` (mismo formato que el programa en C)."""
    operaciones = []
    with open(ruta, newline="", encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            operaciones.append(
                Operacion(fila["id"].strip(), fila["tipo"].strip(), int(fila["llegada_ms"]), int(fila["duracion_ms"]))
            )
    return operaciones


class Padron:
    """Recurso compartido: cupos y matriculados por curso."""

    def __init__(self) -> None:
        self.cupos = {curso: CUPOS_POR_CURSO for curso in CURSOS}
        self.matriculados = {curso: 0 for curso in CURSOS}
        self.version = 0

    def consultar(self) -> int:
        return sum(self.cupos.values())

    def matricular(self, curso: str, pausa_s: float) -> None:
        # Leer, esperar y escribir a propósito: sin exclusión mutua, otro
        # escritor puede intercalarse y una de las dos matrículas se pierde.
        cupos = self.cupos[curso]
        matriculados = self.matriculados[curso]
        version = self.version
        time.sleep(pausa_s)
        self.cupos[curso] = cupos - 1
        self.matriculados[curso] = matriculados + 1
        self.version = version + 1

    def integro(self) -> bool:
        return all(self.cupos[c] + self.matriculados[c] == CUPOS_POR_CURSO for c in CURSOS)


def simular(operaciones: list[Operacion], sincronizar: bool = True) -> ResultadoLectoresEscritores:
    """Lanza un hilo por operación y devuelve la traza y las métricas."""
    if not operaciones:
        raise ValueError("no hay operaciones para simular")
    if len({o.id for o in operaciones}) != len(operaciones):
        raise ValueError("hay identificadores de operación repetidos")

    traza = Traza()
    padron = Padron()
    cola_servicio = threading.Semaphore(1)
    acceso_padron = threading.Semaphore(1)
    mutex_lectores = threading.Lock()
    lectores = 0

    vigilancia = threading.Lock()
    dentro = {LECTOR: 0, ESCRITOR: 0}
    medidas = {"max_lectores": 0, "violaciones": 0, "lecturas": 0, "escrituras": 0}

    def entrar(op: Operacion) -> None:
        with vigilancia:
            dentro[op.tipo] += 1
            medidas["max_lectores"] = max(medidas["max_lectores"], dentro[LECTOR])
            conflicto = dentro[ESCRITOR] > 1 or (dentro[ESCRITOR] == 1 and dentro[LECTOR] > 0)
            if conflicto:
                medidas["violaciones"] += 1
        traza.anotar(op.id, "inicio_seccion", tipo=op.tipo, lectores=dentro[LECTOR], escritores=dentro[ESCRITOR])
        if conflicto:
            traza.anotar(op.id, "violacion", lectores=dentro[LECTOR], escritores=dentro[ESCRITOR])

    def salir(op: Operacion, **datos: object) -> None:
        traza.anotar(op.id, "fin_seccion", tipo=op.tipo, **datos)
        with vigilancia:
            dentro[op.tipo] -= 1

    def lector(op: Operacion) -> None:
        nonlocal lectores
        if sincronizar:
            cola_servicio.acquire()
            with mutex_lectores:
                lectores += 1
                if lectores == 1:
                    acceso_padron.acquire()
            cola_servicio.release()
        entrar(op)
        total = padron.consultar()
        time.sleep(op.duracion_ms / 1000)
        with vigilancia:
            medidas["lecturas"] += 1
        salir(op, cupos_totales=total)
        if sincronizar:
            with mutex_lectores:
                lectores -= 1
                if lectores == 0:
                    acceso_padron.release()

    def escritor(op: Operacion, curso: str) -> None:
        if sincronizar:
            cola_servicio.acquire()
            acceso_padron.acquire()
            cola_servicio.release()
        entrar(op)
        padron.matricular(curso, op.duracion_ms / 1000)
        with vigilancia:
            medidas["escrituras"] += 1
        salir(op, curso=curso, cupos=padron.cupos[curso])
        if sincronizar:
            acceso_padron.release()

    def arrancar(op: Operacion, indice: int) -> None:
        time.sleep(op.llegada_ms / 1000)
        traza.anotar(op.id, "llegada", tipo=op.tipo, llegada_ms=op.llegada_ms)
        if op.tipo == LECTOR:
            lector(op)
        else:
            # Sin sincronizar, todos los escritores tocan el mismo curso para
            # que la pérdida de actualizaciones sea visible.
            escritor(op, CURSOS[0] if not sincronizar else CURSOS[indice % len(CURSOS)])

    hilos = [
        threading.Thread(target=arrancar, args=(op, i), name=op.id, daemon=True)
        for i, op in enumerate(sorted(operaciones, key=lambda o: o.llegada_ms))
    ]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=30)

    integro = padron.integro() and padron.version == medidas["escrituras"]
    traza.anotar(
        "sistema",
        "resumen",
        lecturas=medidas["lecturas"],
        escrituras=medidas["escrituras"],
        violaciones=medidas["violaciones"],
        integridad="ok" if integro else "dañada",
    )
    return ResultadoLectoresEscritores(
        sincronizado=sincronizar,
        registros=traza.registros,
        lecturas=medidas["lecturas"],
        escrituras=medidas["escrituras"],
        max_lectores_simultaneos=medidas["max_lectores"],
        violaciones=medidas["violaciones"],
        padron=dict(padron.matriculados),
        integridad=integro,
    )
