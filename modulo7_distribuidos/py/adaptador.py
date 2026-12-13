"""Adaptador del Módulo 7 al contrato común de SO-Sim.

Corre el escenario de facultades sobre la red simulada (con pérdidas y
reintentos) y, si se pide, el intercambio entre dos procesos reales del SO.
"""

from __future__ import annotations

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, Evento, ModuleResult, SimulationConfig

from .nodo import escenario_facultades

NOMBRE = "distribuidos"


class ModuloDistribuidos:
    """Sistemas distribuidos (Módulo 7) como módulo de SO-Sim."""

    nombre = NOMBRE

    def __init__(self, perdida: float = 0.2, semilla: int = 7, latencia: int = 2, procesos_reales: bool = False) -> None:
        self.perdida = perdida
        self.semilla = semilla
        self.latencia = latencia
        self.procesos_reales = procesos_reales

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        errores: list[str] = []
        try:
            red, operaciones = escenario_facultades(self.perdida, self.semilla, self.latencia)
        except ValueError as error:
            return ModuleResult(NOMBRE, "fallido", (), {}, (str(error),))

        eventos = [
            Evento(i, NOMBRE, f"{e.mensaje.origen}->{e.mensaje.destino}", e.accion,
                   {"t": e.tiempo, "msg": e.mensaje.id, "tipo": e.mensaje.tipo, "op": e.mensaje.operacion,
                    "lamport": e.mensaje.lamport})
            for i, e in enumerate(red.linea, start=1)
        ]
        for op in operaciones:
            resultado = op["resultado"]
            if isinstance(resultado, dict) and "no respondió" in str(resultado.get("error", "")):
                errores.append(f"{op['operacion']}: {resultado['error']}")

        metricas: dict[str, object] = {
            "nodos": {n.nombre: {"reloj_lamport": n.reloj, "cursos": dict(n.cursos)} for n in red.nodos.values()},
            "mensajes_enviados": sum(e.accion == "enviado" for e in red.linea),
            "mensajes_perdidos": sum(e.accion == "perdido" for e in red.linea),
            "reintentos": sum(e.accion == "reintento" for e in red.linea),
            "tiempo_total": red.tiempo,
            "operaciones": operaciones,
        }
        if self.procesos_reales:
            from .procesos_reales import ejecutar as ejecutar_procesos
            try:
                reales = ejecutar_procesos()
                metricas["procesos_reales"] = {
                    "pid_principal": reales.pid_principal,
                    "pid_servidor": reales.pid_servidor,
                    "pid_cliente": reales.pid_cliente,
                    "respuestas": [r.contenido for r in reales.respuestas],
                }
            except (TimeoutError, OSError) as error:
                errores.append(f"procesos reales: {error}")
        estado = COMPLETADO_CON_ERRORES if errores else COMPLETADO
        return ModuleResult(NOMBRE, estado, tuple(eventos), metricas, tuple(errores))
