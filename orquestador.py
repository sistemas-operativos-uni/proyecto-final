"""Orquestador de SO-Sim: conoce los siete módulos y los ejecuta.

Es la única pieza, junto con `main.py` y `gui.py`, que importa módulos
concretos. `core/` sigue sin conocerlos y los módulos no se importan entre sí.
Cada módulo se trata por su forma (`ModuloSimulacion`): recibe un
`SimulationConfig` y devuelve un `ModuleResult`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from core.modelos import COMPLETADO, FALLIDO, ModuleResult, SimulationConfig


@dataclass(frozen=True, slots=True)
class Registro:
    clave: str
    numero: int
    titulo: str
    crear: Callable[..., object]


def _procesos(**kw: object) -> object:
    from modulo1_procesos.py.adaptador import ModuloProcesos
    return ModuloProcesos()


def _sincronizacion(**kw: object) -> object:
    from modulo2_sincronizacion.py.adaptador import ModuloSincronizacion
    return ModuloSincronizacion(**kw)


def _paginacion(**kw: object) -> object:
    from modulo3_paginacion.py.adaptador import ModuloPaginacion
    return ModuloPaginacion(**kw)


def _memoria(**kw: object) -> object:
    from modulo4_memoria.py.adaptador import ModuloMemoria
    return ModuloMemoria(**kw)


def _entrada_salida(**kw: object) -> object:
    from modulo5_es_archivos.py.adaptador import ModuloEntradaSalida
    return ModuloEntradaSalida(**kw)


def _seguridad(**kw: object) -> object:
    from modulo6_seguridad.py.adaptador import ModuloSeguridad
    return ModuloSeguridad()


def _distribuidos(**kw: object) -> object:
    from modulo7_distribuidos.py.adaptador import ModuloDistribuidos
    return ModuloDistribuidos(**kw)


MODULOS: dict[str, Registro] = {
    r.clave: r
    for r in (
        Registro("procesos", 1, "Procesos, hilos y planificación", _procesos),
        Registro("sincronizacion", 2, "Sincronización de procesos", _sincronizacion),
        Registro("paginacion", 3, "Paginación y reemplazo de páginas", _paginacion),
        Registro("memoria", 4, "Gestión de memoria contigua", _memoria),
        Registro("archivos", 5, "Entrada/salida y sistema de archivos", _entrada_salida),
        Registro("seguridad", 6, "Seguridad, protección y virtualización", _seguridad),
        Registro("distribuidos", 7, "Sistemas distribuidos", _distribuidos),
    )
}


def ejecutar(clave: str, config: SimulationConfig | None = None, **parametros: object) -> ModuleResult:
    """Ejecuta un módulo. Una excepción inesperada queda como resultado fallido, nunca se pierde."""
    if clave not in MODULOS:
        raise KeyError(f"módulo desconocido {clave!r}; válidos: {', '.join(MODULOS)}")
    try:
        modulo = MODULOS[clave].crear(**parametros)
        return modulo.ejecutar(config or SimulationConfig())
    except Exception as error:  # noqa: BLE001 - el orquestador no debe caerse por un módulo
        return ModuleResult(clave, FALLIDO, (), {}, (f"{type(error).__name__}: {error}",))


def ejecutar_todos(config: SimulationConfig | None = None) -> dict[str, ModuleResult]:
    """Recorrido integral: los siete módulos con su escenario por defecto."""
    return {clave: ejecutar(clave, config) for clave in MODULOS}


def resumen_integral(resultados: Mapping[str, ModuleResult]) -> str:
    lineas = ["Módulo  Nombre                                    Estado                  Eventos  Errores"]
    for clave, resultado in resultados.items():
        r = MODULOS[clave]
        lineas.append(f"{r.numero:>6}  {r.titulo:<40}  {resultado.estado:<22}  {len(resultado.eventos):>7}  "
                      f"{len(resultado.errores):>7}")
    ok = sum(r.estado == COMPLETADO for r in resultados.values())
    lineas.append(f"\n{ok} de {len(resultados)} módulos completados sin errores.")
    return "\n".join(lineas)


def _serializable(valor: object) -> object:
    if isinstance(valor, Mapping):
        return {str(k): _serializable(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializable(v) for v in valor]
    if isinstance(valor, (str, int, float, bool)) or valor is None:
        return valor
    return str(valor)


def informe(resultado: ModuleResult, eventos: int = 15) -> str:
    """Texto legible de un `ModuleResult`: estado, métricas y los primeros eventos."""
    partes = [f"[{resultado.modulo}] estado={resultado.estado} eventos={len(resultado.eventos)}"]
    partes.append(json.dumps(_serializable(resultado.metricas), ensure_ascii=False, indent=2))
    if resultado.eventos:
        partes.append(f"Primeros {min(eventos, len(resultado.eventos))} eventos:")
        for e in resultado.eventos[:eventos]:
            datos = ", ".join(f"{k}={v}" for k, v in e.datos.items() if k not in ("mapa", "fragmentacion", "marcos"))
            partes.append(f"  {e.instante:>3}  {e.entidad:<18} {e.accion:<22} {datos}")
    for error in resultado.errores:
        partes.append(f"error: {error}")
    return "\n".join(partes)
