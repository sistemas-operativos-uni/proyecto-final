"""Módulo 4 a través del contrato común."""

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, FALLIDO, SimulationConfig
from modulo4_memoria.py.adaptador import ModuloMemoria, recorrer
from modulo4_memoria.py.gestor_memoria import Solicitud


def test_tres_estrategias_sobre_el_mismo_escenario():
    r = ModuloMemoria().ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO
    assert set(r.metricas["estrategias"]) == {"primer", "mejor", "peor"}
    assert len(r.eventos) == 3 * 8


def test_recorrer_devuelve_la_foto_de_bloques_por_paso():
    pasos = recorrer([Solicitud(1, "A", "asignar", 100)], "primer", 512, 64)
    evento, bloques = pasos[0]
    assert evento.accion == "asignado"
    assert bloques[0].proceso_id == "A" and bloques[0].tamano_kb == 128
    assert sum(b.tamano_kb for b in bloques) == 512


def test_rechazo_por_falta_de_espacio_queda_como_error_recuperable():
    solicitudes = [Solicitud(1, "A", "asignar", 400), Solicitud(2, "B", "asignar", 400)]
    r = ModuloMemoria(estrategia="primer", solicitudes=solicitudes).ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO_CON_ERRORES
    assert "B" in r.errores[0]


def test_estrategia_desconocida():
    r = ModuloMemoria(estrategia="magica").ejecutar(SimulationConfig())
    assert r.estado == FALLIDO
