"""Módulo 7: red simulada, RPC, Lamport, exclusión mutua y procesos reales."""

import pytest

from core.modelos import COMPLETADO, SimulationConfig
from modulo7_distribuidos.py.adaptador import ModuloDistribuidos
from modulo7_distribuidos.py.mensajes import Mensaje
from modulo7_distribuidos.py.nodo import Coordinador, Nodo, Red, escenario_facultades
from modulo7_distribuidos.py.procesos_reales import ejecutar as ejecutar_procesos


def red_basica(**kw):
    return Red([Nodo("A", {"SO101": 1}), Nodo("B", {})], **kw)


def test_rpc_consulta_y_reserva():
    red = red_basica()
    assert red.llamar("B", "A", "consultar_cupos", curso="SO101") == {"ok": True, "curso": "SO101", "cupos": 1}
    assert red.llamar("B", "A", "reservar_cupo", curso="SO101", alumno="x")["ok"]
    assert red.llamar("B", "A", "reservar_cupo", curso="SO101", alumno="y") == {"ok": False, "error": "SO101 sin cupos"}


def test_relojes_de_lamport_respetan_la_causalidad():
    red = red_basica()
    red.llamar("B", "A", "ping")
    enviados = [e.mensaje for e in red.linea if e.accion == "recibido"]
    solicitud, respuesta = enviados
    assert respuesta.responde_a == solicitud.id
    assert respuesta.lamport > solicitud.lamport
    assert red.nodos["B"].reloj > respuesta.lamport


def test_perdidas_se_reintentan_y_la_corrida_es_reproducible():
    a = escenario_facultades(perdida=0.3, semilla=3)[0]
    b = escenario_facultades(perdida=0.3, semilla=3)[0]
    assert [(e.tiempo, e.accion) for e in a.linea] == [(e.tiempo, e.accion) for e in b.linea]
    assert sum(e.accion == "perdido" for e in a.linea) == sum(e.accion == "reintento" for e in a.linea)


def test_sin_perdidas_no_hay_reintentos():
    red, _ = escenario_facultades(perdida=0.0)
    assert not any(e.accion in ("perdido", "reintento") for e in red.linea)


def test_nodo_caido_agota_reintentos():
    red = red_basica(perdida=0.999, max_reintentos=2)
    assert "no respondió" in red.llamar("B", "A", "ping")["error"]


def test_exclusion_mutua_centralizada_concede_en_orden():
    red = Red([Nodo("C"), Nodo("X"), Nodo("Y")])
    coord = Coordinador(red, "C")
    assert coord.pedir("X") and not coord.pedir("Y")
    assert coord.liberar("X") == "Y"
    assert coord.orden_concesiones == ["X", "Y"]
    with pytest.raises(RuntimeError):
        coord.liberar("X")


def test_ultimo_cupo_lo_obtiene_un_solo_nodo():
    _, operaciones = escenario_facultades(perdida=0.0)
    reservas = [o["resultado"]["ok"] for o in operaciones if "MAT201 para" in o["operacion"]]
    assert reservas == [True, False]


def test_mensaje_json_ida_y_vuelta():
    m = Mensaje(1, "A", "B", "solicitud", "ping", {"x": 1}, 3)
    assert Mensaje.desde_json(m.a_json()) == m
    with pytest.raises(ValueError):
        Mensaje(1, "A", "B", "chisme", "ping")


def test_parametros_de_red_invalidos():
    with pytest.raises(ValueError):
        red_basica(perdida=1.0)


def test_procesos_reales_tienen_pid_distintos():
    r = ejecutar_procesos()
    assert len({r.pid_principal, r.pid_servidor, r.pid_cliente}) == 3
    assert [x.contenido["ok"] for x in r.respuestas] == [True, True, True, False]
    assert all(x.contenido["pid_servidor"] == r.pid_servidor for x in r.respuestas)


def test_adaptador_modulo7():
    r = ModuloDistribuidos().ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO
    assert r.metricas["mensajes_perdidos"] == r.metricas["reintentos"]
