"""Módulo 5: sistema de archivos con asignación contigua, enlazada e indexada."""

import pytest

from core.modelos import COMPLETADO, SimulationConfig
from modulo5_es_archivos.py.adaptador import ModuloEntradaSalida
from modulo5_es_archivos.py.permisos import PermisoDenegado, Usuario
from modulo5_es_archivos.py.sistema_archivos import ErrorArchivo, SinEspacio, SistemaArchivos

ROOT = Usuario("root", "root")
ANA = Usuario("ana", "secretaria")
LUIS = Usuario("luis", "alumnos")
TEXTO = "0123456789abcdefghijklmnopqrstuvwxyz"  # 36 bytes = 3 bloques de 16


@pytest.mark.parametrize("metodo", ["contigua", "enlazada", "indexada"])
def test_crear_y_leer_recupera_el_contenido(metodo):
    fs = SistemaArchivos(16, 16)
    archivo = fs.crear(ANA, "a.txt", TEXTO, metodo)
    contenido, recorrido = fs.leer(ANA, "a.txt")
    assert contenido == TEXTO
    assert len(archivo.bloques) == 3
    assert len(recorrido) == (4 if metodo == "indexada" else 3)


def test_contigua_usa_bloques_consecutivos_y_enlazada_no_necesita():
    fs = SistemaArchivos(16, 16)
    contigua = fs.crear(ANA, "c", TEXTO, "contigua")
    enlazada = fs.crear(ANA, "e", TEXTO, "enlazada")
    assert contigua.bloques == [0, 1, 2]
    assert any(b - a != 1 for a, b in zip(enlazada.bloques, enlazada.bloques[1:]))


def test_enlazada_sigue_los_punteros():
    fs = SistemaArchivos(16, 16)
    archivo = fs.crear(ANA, "e", TEXTO, "enlazada")
    _, recorrido = fs.leer(ANA, "e")
    assert recorrido == archivo.bloques
    assert fs.accesos_para_bloque("e", 2) == 3


def test_costo_de_acceso_directo_por_metodo():
    fs = SistemaArchivos(32, 16)
    for metodo in ("contigua", "enlazada", "indexada"):
        fs.crear(ANA, metodo, TEXTO * 2, metodo)
    assert fs.accesos_para_bloque("contigua", 4) == 1
    assert fs.accesos_para_bloque("enlazada", 4) == 5
    assert fs.accesos_para_bloque("indexada", 4) == 2


def test_fragmentacion_externa_rechaza_contigua_pero_no_enlazada():
    fs = SistemaArchivos(8, 1)
    for i in range(4):
        fs.crear(ANA, f"f{i}", "xx", "contigua")
    fs.eliminar(ANA, "f0")
    fs.eliminar(ANA, "f2")  # quedan dos huecos de 2 bloques
    with pytest.raises(SinEspacio, match="fragmentación externa"):
        fs.crear(ANA, "grande", "xxxx", "contigua")
    assert fs.fragmentacion_externa_pct() == 50.0
    fs.crear(ANA, "grande", "xxxx", "enlazada")
    assert fs.libres == []


def test_eliminar_libera_los_bloques():
    fs = SistemaArchivos(16, 16)
    fs.crear(ANA, "i", TEXTO, "indexada")
    fs.eliminar(ANA, "i")
    assert len(fs.libres) == 16 and "i" not in fs.directorio


def test_permisos_niegan_leer_y_eliminar_a_otros():
    fs = SistemaArchivos(16, 16)
    fs.crear(ANA, "boleta", TEXTO, "contigua", "640")
    with pytest.raises(PermisoDenegado):
        fs.leer(LUIS, "boleta")
    with pytest.raises(PermisoDenegado):
        fs.eliminar(LUIS, "boleta")
    fs.chmod(ANA, "boleta", "644")
    assert fs.leer(LUIS, "boleta")[0] == TEXTO
    assert fs.leer(ROOT, "boleta")[0] == TEXTO
    with pytest.raises(PermisoDenegado):
        fs.chmod(LUIS, "boleta", "777")


def test_errores_de_uso():
    fs = SistemaArchivos(4, 4)
    fs.crear(ANA, "a", "x", "contigua")
    with pytest.raises(ErrorArchivo):
        fs.crear(ANA, "a", "x", "contigua")
    with pytest.raises(ErrorArchivo):
        fs.crear(ANA, "b", "x", "magia")
    with pytest.raises(ErrorArchivo):
        fs.leer(ANA, "no_existe")
    with pytest.raises(ErrorArchivo):
        fs.crear(ANA, "c", "x" * 100, "enlazada")


def test_bitacora_registra_resultados():
    fs = SistemaArchivos(16, 16)
    fs.crear(ANA, "a", "x", "contigua", "600")
    with pytest.raises(PermisoDenegado):
        fs.leer(LUIS, "a")
    assert [(o.accion, o.resultado) for o in fs.bitacora] == [("crear", "ok"), ("leer", "denegado")]


def test_adaptador_modulo5():
    r = ModuloEntradaSalida().ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO, r.errores
    assert r.metricas["sistema_archivos"]["denegados"] == 2
    assert r.metricas["tecnicas_es"]["dma"]["interrupciones"] == 1
