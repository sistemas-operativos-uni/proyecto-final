"""Módulo 2 en Python: exclusión mutua real con hilos, semáforos y mutex."""

import pytest

from core.modelos import COMPLETADO, SimulationConfig
from modulo2_sincronizacion.py import carrera, lectores_escritores as le, productor_consumidor as pc
from modulo2_sincronizacion.py.adaptador import ModuloSincronizacion


def test_lectores_escritores_sincronizado_no_tiene_violaciones():
    for _ in range(3):
        r = le.simular(le.operaciones_desde_orden("LLELEEL"), sincronizar=True)
        assert r.violaciones == 0
        assert r.integridad
        assert r.lecturas == 4 and r.escrituras == 3


def test_lectores_consecutivos_comparten_el_padron():
    r = le.simular(le.operaciones_desde_orden("LLL", llegada_cada_ms=1, duracion_ms=40))
    assert r.max_lectores_simultaneos >= 2


def test_sin_sincronizacion_se_detecta_la_violacion():
    r = le.simular(le.operaciones_desde_orden("EEEL", llegada_cada_ms=1, duracion_ms=30), sincronizar=False)
    assert r.violaciones > 0
    assert not r.integridad


def test_traza_tiene_reloj_logico_consecutivo():
    r = le.simular(le.operaciones_desde_orden("LE"))
    assert [x.instante for x in r.registros] == list(range(1, len(r.registros) + 1))
    assert r.registros[-1].accion == "resumen"


def test_operaciones_invalidas_se_rechazan():
    with pytest.raises(ValueError):
        le.operaciones_desde_orden("LXE")
    with pytest.raises(ValueError):
        le.simular([])
    with pytest.raises(ValueError):
        le.simular([le.Operacion("A", "lector", 0, 1), le.Operacion("A", "escritor", 0, 1)])


def test_cargar_operaciones_desde_csv(tmp_path):
    ruta = tmp_path / "ops.csv"
    ruta.write_text("id,tipo,llegada_ms,duracion_ms\nL1,lector,0,5\nE2,escritor,1,5\n", encoding="utf-8")
    ops = le.cargar_operaciones(ruta)
    assert [o.tipo for o in ops] == ["lector", "escritor"]


def test_productor_consumidor_respeta_la_capacidad():
    r = pc.simular(productores=3, consumidores=2, capacidad=2, elementos_por_productor=4)
    assert r.producidos == r.consumidos == 12
    assert r.max_ocupacion <= 2
    assert all(0 <= x <= 2 for x in r.ocupacion)
    assert r.violaciones == 0


@pytest.mark.parametrize("modo", ["mutex", "binario", "contador"])
def test_modos_sincronizados_no_pierden_incrementos(modo):
    r = carrera.simular(modo, hilos=4, iteraciones=150, ventanillas=2)
    assert r.final == r.esperado
    assert r.max_en_zona <= r.limite_zona


def test_sin_sync_pierde_incrementos():
    r = carrera.simular("sin-sync", hilos=4, iteraciones=150)
    assert r.perdidas > 0


def test_modo_desconocido():
    with pytest.raises(ValueError):
        carrera.simular("magia")


def test_adaptador_devuelve_module_result_completo():
    r = ModuloSincronizacion(iteraciones=100).ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO
    assert r.metricas["lectores_escritores"]["violaciones"] == 0
    assert r.metricas["contador"]["sin-sync"]["perdidas"] > 0
