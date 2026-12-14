"""Módulo 5: sondeo, interrupciones, DMA y buffering."""

import pytest

from modulo5_es_archivos.py.entrada_salida import ParametrosES, comparar, comparar_buffering, simular


def test_sondeo_ocupa_la_cpu_todo_el_tiempo():
    r = simular("sondeo")
    assert r.cpu_en_es == r.tiempo_total
    assert r.cpu_libre_pct == 0.0
    assert r.interrupciones == 0 and r.consultas > 0


def test_interrupciones_generan_una_por_palabra():
    p = ParametrosES(palabras=5)
    r = simular("interrupciones", p)
    assert r.interrupciones == 5
    assert r.cpu_en_es == 5 * p.t_isr


def test_dma_genera_una_sola_interrupcion_y_libera_mas_cpu():
    r = comparar()
    assert r["dma"].interrupciones == 1
    assert r["dma"].cpu_libre_pct > r["interrupciones"].cpu_libre_pct > r["sondeo"].cpu_libre_pct


def test_tramos_no_se_salen_del_tiempo_total():
    for r in comparar().values():
        assert all(0 <= t.inicio <= t.fin <= r.tiempo_total for t in r.tramos)


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        ParametrosES(palabras=0)
    with pytest.raises(ValueError):
        simular("teletransporte")


def test_doble_buffer_es_el_mas_rapido():
    t = comparar_buffering(bloques=6, t_lectura=4, t_proceso=3)
    assert t["doble_buffer"] <= t["buffer_simple"] < t["sin_buffer"]
    assert t["sin_buffer"] == 42
