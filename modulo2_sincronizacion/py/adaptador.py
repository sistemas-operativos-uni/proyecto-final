"""Adaptador del Módulo 2 al contrato común de SO-Sim.

Corre las tres demostraciones con hilos reales de Python y las reúne en un
`ModuleResult`:

* lectores-escritores con el protocolo de semáforos y, como contraste, sin él;
* productor-consumidor con buffer acotado;
* el contador compartido en los cuatro modos de `carrera.py`.

Las corridas sin sincronización son demostraciones: que pierdan datos es lo
esperado y no cuenta como error. Sí es error que una corrida sincronizada
tenga violaciones o pierda incrementos.
"""

from __future__ import annotations

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, FALLIDO, Evento, ModuleResult, SimulationConfig

from . import carrera, lectores_escritores, productor_consumidor
from .traza import MODULO

NOMBRE = MODULO
ORDEN_POR_DEFECTO = "LLELEEL"


class ModuloSincronizacion:
    """Sincronización de procesos (Módulo 2) como módulo de SO-Sim."""

    nombre = NOMBRE

    def __init__(self, orden: str = ORDEN_POR_DEFECTO, hilos: int = 4, iteraciones: int = 200,
                 ventanillas: int = 2, capacidad_buffer: int = 3) -> None:
        self.orden = orden
        self.hilos = hilos
        self.iteraciones = iteraciones
        self.ventanillas = ventanillas
        self.capacidad_buffer = capacidad_buffer

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        try:
            if config.escenario is not None and config.escenario.suffix == ".csv":
                operaciones = lectores_escritores.cargar_operaciones(config.escenario)
            else:
                operaciones = lectores_escritores.operaciones_desde_orden(self.orden)
            sincronizado = lectores_escritores.simular(operaciones, sincronizar=True)
            sin_sync = lectores_escritores.simular(operaciones, sincronizar=False)
            buffer = productor_consumidor.simular(capacidad=self.capacidad_buffer)
            contadores = {
                modo: carrera.simular(modo, self.hilos, self.iteraciones, self.ventanillas) for modo in carrera.MODOS
            }
        except (ValueError, OSError, KeyError) as error:
            return ModuleResult(NOMBRE, FALLIDO, (), {}, (str(error),))

        errores = []
        if sincronizado.violaciones or not sincronizado.integridad:
            errores.append(f"lectores-escritores sincronizado con {sincronizado.violaciones} violaciones")
        if buffer.violaciones or buffer.producidos != buffer.consumidos:
            errores.append("productor-consumidor desbordó el buffer o perdió elementos")
        for modo, r in contadores.items():
            if modo != "sin-sync" and (r.perdidas or r.max_en_zona > r.limite_zona):
                errores.append(f"modo {modo}: perdió {r.perdidas} incrementos")

        eventos = [
            Evento(r.instante, NOMBRE, r.entidad, r.accion, {**r.datos, "ms": r.ms})
            for r in sincronizado.registros
        ]
        metricas = {
            "lectores_escritores": {
                "operaciones": len(operaciones),
                "lecturas": sincronizado.lecturas,
                "escrituras": sincronizado.escrituras,
                "max_lectores_simultaneos": sincronizado.max_lectores_simultaneos,
                "violaciones": sincronizado.violaciones,
                "integridad": sincronizado.integridad,
            },
            "lectores_escritores_sin_sync": {
                "violaciones": sin_sync.violaciones,
                "integridad": sin_sync.integridad,
            },
            "productor_consumidor": {
                "capacidad": buffer.capacidad,
                "producidos": buffer.producidos,
                "consumidos": buffer.consumidos,
                "max_ocupacion": buffer.max_ocupacion,
            },
            "contador": {
                modo: {"esperado": r.esperado, "final": r.final, "perdidas": r.perdidas, "max_en_zona": r.max_en_zona}
                for modo, r in contadores.items()
            },
        }
        estado = COMPLETADO_CON_ERRORES if errores else COMPLETADO
        return ModuleResult(NOMBRE, estado, tuple(eventos), metricas, tuple(errores))
