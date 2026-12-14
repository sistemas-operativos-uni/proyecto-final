"""Módulo 5 en C: operaciones POSIX de E/S."""

import shutil
import subprocess
from pathlib import Path

import pytest

FUENTE = Path(__file__).resolve().parent.parent / "modulo5_es_archivos" / "c" / "operaciones_io.c"
pytestmark = pytest.mark.skipif(shutil.which("gcc") is None, reason="falta gcc")


@pytest.fixture(scope="module")
def programa(tmp_path_factory):
    salida = tmp_path_factory.mktemp("oio") / "operaciones_io"
    r = subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-O2", "-o", str(salida),
                        str(FUENTE)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return salida


def test_compila_sin_advertencias(programa):
    assert programa.exists()


def test_escribe_lee_y_compara_buffers(programa, tmp_path):
    r = subprocess.run([str(programa), "--registros", "100", "--dir", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lineas = r.stdout.splitlines()
    assert lineas[0] == "instante,modulo,entidad,accion,datos"
    assert "permisos=640" in r.stdout
    assert "registro=51;offset=1600;id=P000051" in r.stdout
    assert "buffer_1,copia,llamadas_read=3201;llamadas_write=3200" in r.stdout
    assert list(tmp_path.iterdir()) == []  # limpia sus temporales


@pytest.mark.parametrize("argumentos", [["--registros", "0"], ["--registros", "x"], ["--otra"]])
def test_uso_invalido_devuelve_2(programa, argumentos):
    assert subprocess.run([str(programa), *argumentos], capture_output=True).returncode == 2
