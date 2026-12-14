"""Módulo 6: autenticación, control de acceso, cifrado y virtualización."""

import pytest

from core.modelos import COMPLETADO, SimulationConfig
from modulo6_seguridad.py import cifrado, virtualizacion
from modulo6_seguridad.py.adaptador import ModuloSeguridad
from modulo6_seguridad.py.autenticacion import (
    Autenticador,
    CuentaBloqueada,
    ErrorAutenticacion,
    cuentas_demo,
)
from modulo6_seguridad.py.control_acceso import ControlAcceso, matriz


def test_no_se_guarda_la_contrasena_en_claro():
    auth = Autenticador()
    cuenta = auth.registrar("ana", "Secreta#123", "alumno")
    assert b"Secreta#123" not in cuenta.hash and len(cuenta.sal) == 16


def test_misma_contrasena_produce_hash_distinto_por_la_sal():
    auth = Autenticador()
    a = auth.registrar("a", "Igual#1234", "alumno")
    b = auth.registrar("b", "Igual#1234", "alumno")
    assert a.hash != b.hash


def test_login_correcto_y_bloqueo_tras_tres_fallos():
    auth = cuentas_demo()
    assert auth.iniciar_sesion("alumno01", "Alumno#2026").rol == "alumno"
    for _ in range(2):
        with pytest.raises(ErrorAutenticacion):
            auth.iniciar_sesion("alumno01", "mal")
    with pytest.raises(CuentaBloqueada):
        auth.iniciar_sesion("alumno01", "mal")
    with pytest.raises(CuentaBloqueada):
        auth.iniciar_sesion("alumno01", "Alumno#2026")
    auth.desbloquear("alumno01")
    assert auth.iniciar_sesion("alumno01", "Alumno#2026")


def test_usuario_desconocido_y_contrasena_corta():
    auth = Autenticador()
    with pytest.raises(ErrorAutenticacion):
        auth.iniciar_sesion("nadie", "x")
    with pytest.raises(ErrorAutenticacion):
        auth.registrar("ana", "corta", "alumno")


def test_rbac_y_regla_de_dueno():
    acl = ControlAcceso()
    assert acl.autorizar("a1", "alumno", "leer", "boleta", "a1").permitido
    assert not acl.autorizar("a1", "alumno", "leer", "boleta", "a2").permitido
    assert not acl.autorizar("a1", "alumno", "escribir", "notas").permitido
    assert acl.autorizar("adm", "administrador", "eliminar", "configuracion").permitido
    assert len(acl.auditoria) == 4
    with pytest.raises(ValueError):
        acl.autorizar("x", "hacker", "leer", "boleta")


def test_matriz_tiene_una_fila_por_rol():
    filas = matriz()
    assert [f["rol"] for f in filas] == ["alumno", "docente", "secretaria", "administrador"]
    assert filas[-1]["configuracion"] == "rwd"


def test_cifrado_simetrico_ida_y_vuelta_y_alteracion():
    clave = cifrado.generar_clave_simetrica()
    token = cifrado.cifrar_simetrico(b"boleta", clave)
    assert b"boleta" not in token
    assert cifrado.descifrar_simetrico(token, clave) == b"boleta"
    with pytest.raises(cifrado.ErrorCifrado):
        cifrado.descifrar_simetrico(token, cifrado.generar_clave_simetrica())
    alterado = token[:-5] + (b"A" if token[-5:-4] != b"A" else b"B") + token[-4:]
    with pytest.raises(cifrado.ErrorCifrado):
        cifrado.descifrar_simetrico(alterado, clave)


def test_esquema_hibrido_y_firma():
    alumno, secretaria, intruso = (cifrado.generar_par_rsa() for _ in range(3))
    paquete = cifrado.proteger(b"boleta P001", alumno.public_key(), secretaria)
    boleta, firma_ok = cifrado.abrir(paquete, alumno, secretaria.public_key())
    assert boleta == b"boleta P001" and firma_ok
    with pytest.raises(cifrado.ErrorCifrado):
        cifrado.abrir(paquete, intruso, secretaria.public_key())
    assert not cifrado.verificar(b"boleta P999", paquete.firma, secretaria.public_key())


def test_cifrar_y_descifrar_archivo(tmp_path):
    origen = tmp_path / "boleta.txt"
    origen.write_text("SO101 4 creditos", encoding="utf-8")
    clave = cifrado.generar_clave_simetrica()
    cifrado_ = cifrado.cifrar_archivo(origen, clave)
    assert cifrado_.name == "boleta.txt.cifrado"
    assert b"SO101" not in cifrado_.read_bytes()
    destino = cifrado.descifrar_archivo(cifrado_, clave, tmp_path / "vuelta.txt")
    assert destino.read_text(encoding="utf-8") == "SO101 4 creditos"


def test_virtualizacion_contenedores_caben_mas_y_arrancan_antes():
    r = virtualizacion.comparar(instancias=20)
    vm, ct = r["maquina_virtual"], r["contenedor"]
    assert ct.instancias_que_caben > vm.instancias_que_caben
    assert ct.arranque_total_s < vm.arranque_total_s
    with pytest.raises(ValueError):
        virtualizacion.desplegar("emulador", 1)


def test_adaptador_modulo6():
    r = ModuloSeguridad().ejecutar(SimulationConfig())
    assert r.estado == COMPLETADO, r.errores
    assert r.metricas["autenticacion"]["bloqueo_tras_3"]
    assert r.metricas["cifrado"]["alteracion_detectada"]
