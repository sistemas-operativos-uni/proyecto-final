"""Tres formas de mover datos de un dispositivo a memoria: sondeo, interrupciones y DMA.

El escenario es la lectura de un lote de boletas desde un dispositivo lento.
Cada técnica produce una línea de tiempo con tramos por actor (CPU,
dispositivo, DMA) y métricas que se pueden comparar:

* sondeo (polling): la CPU pregunta al controlador en un bucle hasta que el
  dato está listo; queda ocupada todo el tiempo de la transferencia.
* interrupciones: la CPU programa la lectura y sigue con otro trabajo; el
  dispositivo interrumpe por cada palabra y la rutina de servicio (ISR) la copia.
* DMA: la CPU programa el controlador DMA una vez; el DMA copia todo el bloque
  y genera una sola interrupción al final.

Los costes son unidades de tiempo simuladas, no medidas de un equipo real.
También se compara la lectura sin buffer y con doble buffer.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SONDEO = "sondeo"
INTERRUPCIONES = "interrupciones"
DMA = "dma"
TECNICAS = (SONDEO, INTERRUPCIONES, DMA)


@dataclass(frozen=True, slots=True)
class ParametrosES:
    palabras: int = 8               # palabras a transferir
    t_dispositivo: int = 4          # tiempo que tarda el dispositivo en tener lista una palabra
    t_sondeo: int = 1               # coste de una consulta al registro de estado
    t_isr: int = 2                  # coste de atender una interrupción (guardar contexto, copiar, volver)
    t_programar_dma: int = 3        # coste de programar el controlador DMA
    t_copia_dma: int = 1            # coste del DMA por palabra (robo de ciclo del bus)

    def __post_init__(self) -> None:
        for nombre in ("palabras", "t_dispositivo", "t_sondeo", "t_isr", "t_programar_dma", "t_copia_dma"):
            valor = getattr(self, nombre)
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise ValueError(f"{nombre} debe ser un entero >= 1, recibió {valor!r}")


@dataclass(frozen=True, slots=True)
class Tramo:
    actor: str       # "CPU", "Dispositivo" o "DMA"
    inicio: int
    fin: int
    tipo: str        # sondeo, isr, programar, transferencia, util, copia

    @property
    def duracion(self) -> int:
        return self.fin - self.inicio


@dataclass(frozen=True, slots=True)
class ResultadoES:
    tecnica: str
    tramos: tuple[Tramo, ...]
    tiempo_total: int
    cpu_en_es: int
    interrupciones: int
    consultas: int = 0
    notas: dict[str, object] = field(default_factory=dict)

    @property
    def cpu_libre(self) -> int:
        return self.tiempo_total - self.cpu_en_es

    @property
    def cpu_libre_pct(self) -> float:
        return round(100 * self.cpu_libre / self.tiempo_total, 2) if self.tiempo_total else 0.0


def _sondeo(p: ParametrosES) -> ResultadoES:
    tramos, t, consultas = [], 0, 0
    for _ in range(p.palabras):
        listo = t + p.t_dispositivo
        tramos.append(Tramo("Dispositivo", t, listo, "transferencia"))
        # La CPU consulta una y otra vez hasta que el dato está listo.
        while t < listo:
            tramos.append(Tramo("CPU", t, t + p.t_sondeo, "sondeo"))
            t += p.t_sondeo
            consultas += 1
        tramos.append(Tramo("CPU", t, t + 1, "copia"))
        t += 1
    cpu = sum(tr.duracion for tr in tramos if tr.actor == "CPU")
    return ResultadoES(SONDEO, tuple(tramos), t, cpu, 0, consultas)


def _interrupciones(p: ParametrosES) -> ResultadoES:
    tramos, t = [], 0
    for _ in range(p.palabras):
        listo = t + p.t_dispositivo
        tramos.append(Tramo("Dispositivo", t, listo, "transferencia"))
        tramos.append(Tramo("CPU", t, listo, "util"))           # la CPU hace otro trabajo
        tramos.append(Tramo("CPU", listo, listo + p.t_isr, "isr"))
        t = listo + p.t_isr
    cpu = p.palabras * p.t_isr
    return ResultadoES(INTERRUPCIONES, tuple(tramos), t, cpu, p.palabras)


def _dma(p: ParametrosES) -> ResultadoES:
    tramos = [Tramo("CPU", 0, p.t_programar_dma, "programar")]
    t = p.t_programar_dma
    for _ in range(p.palabras):
        listo = t + p.t_dispositivo
        tramos.append(Tramo("Dispositivo", t, listo, "transferencia"))
        tramos.append(Tramo("DMA", listo, listo + p.t_copia_dma, "copia"))
        t = listo + p.t_copia_dma
    tramos.append(Tramo("CPU", p.t_programar_dma, t, "util"))
    tramos.append(Tramo("CPU", t, t + p.t_isr, "isr"))
    t += p.t_isr
    cpu = p.t_programar_dma + p.t_isr
    return ResultadoES(DMA, tuple(tramos), t, cpu, 1)


def simular(tecnica: str, parametros: ParametrosES | None = None) -> ResultadoES:
    p = parametros or ParametrosES()
    if tecnica == SONDEO:
        return _sondeo(p)
    if tecnica == INTERRUPCIONES:
        return _interrupciones(p)
    if tecnica == DMA:
        return _dma(p)
    raise ValueError(f"técnica desconocida {tecnica!r}; válidas: {', '.join(TECNICAS)}")


def comparar(parametros: ParametrosES | None = None) -> dict[str, ResultadoES]:
    return {tecnica: simular(tecnica, parametros) for tecnica in TECNICAS}


def comparar_buffering(bloques: int = 6, t_lectura: int = 4, t_proceso: int = 3) -> dict[str, int]:
    """Tiempo para leer y procesar `bloques` sin buffer, con buffer simple y con doble buffer.

    Sin buffer, leer y procesar se alternan. Con buffer simple, el SO lee el
    bloque siguiente mientras el proceso trabaja, pero copiar del buffer al
    proceso agrega una unidad por bloque. Con doble buffer, lectura y proceso
    se solapan por completo y manda la etapa más lenta.
    """
    if min(bloques, t_lectura, t_proceso) < 1:
        raise ValueError("bloques y tiempos deben ser >= 1")
    copia = 1
    return {
        "sin_buffer": bloques * (t_lectura + t_proceso),
        "buffer_simple": t_lectura + (bloques - 1) * max(t_lectura, t_proceso + copia) + t_proceso + copia,
        "doble_buffer": t_lectura + (bloques - 1) * max(t_lectura, t_proceso) + t_proceso,
    }
