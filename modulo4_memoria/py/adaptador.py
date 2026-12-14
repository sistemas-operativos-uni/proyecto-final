"""Adaptador del Módulo 4 al contrato común de SO-Sim.

Envuelve `GestorMemoria`: aplica las solicitudes del escenario con la
estrategia elegida (o las tres), convierte sus eventos a `core.modelos.Evento`
y guarda, por paso, la foto de los bloques para que la GUI dibuje el mapa.
"""

from __future__ import annotations

from pathlib import Path

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, FALLIDO, Evento, ModuleResult, SimulationConfig

from .asignacion_contigua import ESTRATEGIAS, Bloque
from .fragmentacion import medir
from .gestor_memoria import (
    MEMORIA_TOTAL_KB,
    MODULO,
    UNIDAD_ASIGNACION_KB,
    GestorMemoria,
    Solicitud,
    cargar_solicitudes,
)

NOMBRE = MODULO
TODAS = "todas"
ESCENARIO_POR_DEFECTO = Path(__file__).resolve().parents[2] / "escenarios" / "solicitudes_memoria.csv"


def recorrer(solicitudes: list[Solicitud], estrategia: str, total_kb: int, unidad_kb: int
             ) -> list[tuple[object, tuple[Bloque, ...]]]:
    """Aplica cada solicitud y devuelve (evento, bloques después del paso)."""
    gestor = GestorMemoria(total_kb, unidad_kb, estrategia)
    pasos = []
    for solicitud in sorted(solicitudes, key=lambda s: s.paso):
        evento = gestor.procesar(solicitud)
        pasos.append((evento, gestor.memoria.bloques))
    return pasos


class ModuloMemoria:
    """Gestión de memoria contigua (Módulo 4) como módulo de SO-Sim."""

    nombre = NOMBRE

    def __init__(self, estrategia: str = TODAS, total_kb: int = MEMORIA_TOTAL_KB,
                 unidad_kb: int = UNIDAD_ASIGNACION_KB, solicitudes: list[Solicitud] | None = None) -> None:
        self.estrategia = estrategia
        self.total_kb = total_kb
        self.unidad_kb = unidad_kb
        self.solicitudes = solicitudes

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        escenario = config.escenario or ESCENARIO_POR_DEFECTO
        if self.estrategia != TODAS and self.estrategia not in ESTRATEGIAS:
            return ModuleResult(NOMBRE, FALLIDO, (), {},
                                (f"estrategia desconocida {self.estrategia!r}; válidas: {', '.join(ESTRATEGIAS)}",))
        try:
            solicitudes = self.solicitudes if self.solicitudes is not None else cargar_solicitudes(escenario)
            estrategias = list(ESTRATEGIAS) if self.estrategia == TODAS else [self.estrategia]
            recorridos = {e: recorrer(solicitudes, e, self.total_kb, self.unidad_kb) for e in estrategias}
        except (ValueError, OSError, KeyError) as error:
            return ModuleResult(NOMBRE, FALLIDO, (), {"escenario": escenario.name}, (str(error),))

        eventos, errores, por_estrategia = [], [], {}
        for estrategia, pasos in recorridos.items():
            for evento, _ in pasos:
                eventos.append(Evento(evento.instante, NOMBRE, evento.entidad, evento.accion,
                                      {**evento.datos, "estrategia": estrategia}))
                if "error" in evento.datos:
                    errores.append(f"[{estrategia}] paso {evento.instante}: {evento.datos['error']}")
            final = medir(pasos[-1][1]).como_diccionario() if pasos else {}
            externas = [e.datos["fragmentacion"]["fragmentacion_externa_pct"] for e, _ in pasos]
            por_estrategia[estrategia] = {
                "asignaciones": sum(e.accion == "asignado" for e, _ in pasos),
                "rechazos": sum(e.accion == "rechazado" for e, _ in pasos),
                "max_fragmentacion_externa_pct": max(externas, default=0.0),
                **{f"final_{k}": v for k, v in final.items()},
            }
        metricas = {
            "escenario": escenario.name if self.solicitudes is None else "manual",
            "memoria_total_kb": self.total_kb,
            "unidad_kb": self.unidad_kb,
            "estrategias": por_estrategia,
        }
        estado = COMPLETADO_CON_ERRORES if errores else COMPLETADO
        return ModuleResult(NOMBRE, estado, tuple(eventos), metricas, tuple(errores))
