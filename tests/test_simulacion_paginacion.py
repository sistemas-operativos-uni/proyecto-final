"""Módulo 3: simulación paso a paso, comparación y adaptador."""

import pytest

from core.modelos import COMPLETADO, FALLIDO, SimulationConfig
from modulo3_paginacion.py.adaptador import ModuloPaginacion
from modulo3_paginacion.py.simulacion import (
    cargar_referencias,
    comparar,
    curva_fallos,
    parsear_referencias,
    simular,
)

CLASICA = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def test_cadena_clasica_de_silberschatz_con_tres_marcos():
    r = comparar(CLASICA, 3)
    assert (r["FIFO"].fallos, r["LRU"].fallos, r["OPTIMO"].fallos) == (15, 12, 9)


def test_optimo_nunca_tiene_mas_fallos_que_fifo_o_lru():
    for marcos in range(1, 6):
        r = comparar(CLASICA, marcos)
        assert r["OPTIMO"].fallos <= min(r["FIFO"].fallos, r["LRU"].fallos)


def test_anomalia_de_belady_en_fifo():
    curva = curva_fallos(BELADY, 4)["FIFO"]
    assert curva[2] == 9 and curva[3] == 10  # 3 marcos: 9 fallos; 4 marcos: 10


def test_lru_no_sufre_belady():
    curva = curva_fallos(BELADY, 5)["LRU"]
    assert curva == sorted(curva, reverse=True)


def test_cada_paso_guarda_marcos_y_expulsion():
    r = simular([1, 2, 3, 1], 2, "FIFO")
    assert [p.fallo for p in r.pasos] == [True, True, True, True]
    assert r.pasos[2].expulsada == 1
    assert r.pasos[-1].marcos == (3, 1)
    assert r.tasa_fallos == 100.0


def test_cargar_referencias_del_escenario():
    referencias = cargar_referencias("escenarios/accesos_cupos.csv")
    assert len(referencias) == 10 and referencias[0] == 2


def test_parsear_referencias():
    assert parsear_referencias("7, 0 1") == [7, 0, 1]
    for malo in ("", "a b", "1 -2"):
        with pytest.raises(ValueError):
            parsear_referencias(malo)


def test_adaptador_compara_las_tres_politicas():
    r = ModuloPaginacion(marcos=3).ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO
    assert r.metricas["mejor"] == "OPTIMO"
    assert len(r.eventos) == 3 * r.metricas["referencias"]
    for ejemplo in r.metricas["traduccion"]:
        assert ejemplo["direccion_fisica"] == ejemplo["marco"] * 256 + ejemplo["desplazamiento"]


def test_adaptador_con_escenario_inexistente_falla_con_error(tmp_path):
    r = ModuloPaginacion().ejecutar(SimulationConfig(escenario=tmp_path / "no.csv"))
    assert r.estado == FALLIDO and r.errores
