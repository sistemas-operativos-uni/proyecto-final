"""Recorrido integral: orquestador, subcomandos de main.py y reglas de dependencias."""

import ast
from pathlib import Path

import pytest

import main as punto_de_entrada
from core.modelos import COMPLETADO, FALLIDO, ModuleResult
from orquestador import MODULOS, ejecutar, ejecutar_todos, informe, resumen_integral

RAIZ = Path(__file__).resolve().parent.parent
CARPETAS = sorted(p.name for p in RAIZ.glob("modulo*_*") if p.is_dir())


def test_hay_siete_modulos_registrados():
    assert [r.numero for r in MODULOS.values()] == list(range(1, 8))
    assert len(CARPETAS) == 7


def test_todos_los_modulos_completan_con_el_escenario_por_defecto():
    resultados = ejecutar_todos()
    for clave, resultado in resultados.items():
        assert isinstance(resultado, ModuleResult)
        assert resultado.estado == COMPLETADO, (clave, resultado.errores)
        assert resultado.eventos, clave
    assert "7 de 7 módulos completados" in resumen_integral(resultados)


def test_modulo_desconocido():
    with pytest.raises(KeyError):
        ejecutar("magia")


def test_una_excepcion_del_modulo_no_tumba_al_orquestador():
    resultado = ejecutar("paginacion", marcos="tres")
    assert resultado.estado == FALLIDO and resultado.errores


def test_informe_es_legible():
    texto = informe(ejecutar("memoria", estrategia="mejor"))
    assert texto.startswith("[memoria] estado=completado")


@pytest.mark.parametrize("argumentos", [
    ["sincronizacion", "--orden", "LEL"],
    ["paginacion", "--marcos", "4"],
    ["paginacion", "--referencias", "1 2 3 1 4"],
    ["memoria", "--estrategia", "peor"],
    ["archivos"],
    ["seguridad"],
    ["distribuidos", "--perdida", "0.1"],
    ["integral"],
])
def test_subcomandos_terminan_bien(argumentos, capsys):
    assert punto_de_entrada.main(argumentos) == 0
    assert capsys.readouterr().out


def test_subcomando_con_parametros_invalidos(capsys):
    assert punto_de_entrada.main(["paginacion", "--referencias", "a b"]) == 2
    assert punto_de_entrada.main(["memoria", "--estrategia", "magica"]) == 1


def _importa(archivo: Path) -> set[str]:
    nombres = set()
    for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.Import):
            nombres |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            nombres.add(nodo.module.split(".")[0])
    return nombres


@pytest.mark.parametrize("carpeta", CARPETAS)
def test_ningun_modulo_importa_a_otro(carpeta):
    otros = set(CARPETAS) - {carpeta}
    for archivo in (RAIZ / carpeta).rglob("*.py"):
        assert not (_importa(archivo) & otros), archivo


def test_core_no_importa_la_gui_ni_el_orquestador():
    for archivo in (RAIZ / "core").rglob("*.py"):
        assert not (_importa(archivo) & {"gui", "orquestador", "main", *CARPETAS}), archivo
