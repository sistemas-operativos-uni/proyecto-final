"""Módulo 5: permisos rwx de propietario, grupo y otros."""

import pytest

from modulo5_es_archivos.py.permisos import Permisos, Usuario, permitido


def test_octal_y_simbolico():
    p = Permisos.desde_octal("640")
    assert p.simbolico == "rw-r-----" and p.octal == "640"
    assert Permisos.desde_octal(755).simbolico == "rwxr-xr-x"


@pytest.mark.parametrize("malo", ["64", "648", "abc", "7777"])
def test_octal_invalido(malo):
    with pytest.raises(ValueError):
        Permisos.desde_octal(malo)


def test_clases_de_usuario():
    p = Permisos.desde_octal("640")
    assert permitido(Usuario("ana", "sec"), "ana", "sec", p, "w")
    assert permitido(Usuario("beto", "sec"), "ana", "sec", p, "r")
    assert not permitido(Usuario("beto", "sec"), "ana", "sec", p, "w")
    assert not permitido(Usuario("luis", "alu"), "ana", "sec", p, "r")
    assert permitido(Usuario("root", "root"), "ana", "sec", Permisos.desde_octal("000"), "w")


def test_accion_desconocida():
    with pytest.raises(ValueError):
        permitido(Usuario("a", "b"), "a", "b", Permisos.desde_octal("777"), "z")
