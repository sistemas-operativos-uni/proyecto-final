"""Adaptador del Módulo 6 al contrato común de SO-Sim.

Recorre el flujo de seguridad del escenario de matrícula:

1. Autenticación: inicio correcto, contraseña errónea y bloqueo tras tres fallos.
2. Control de acceso por roles: decisiones permitidas y negadas.
3. Cifrado: una boleta se protege (Fernet + RSA + firma), se abre y se
   comprueba que una alteración se detecta.
4. Virtualización: comparación de VM y contenedores para desplegar el simulador.

Los accesos negados y el bloqueo son lo que la demostración quiere mostrar.
Es error del módulo que alguno de esos controles no funcione.
"""

from __future__ import annotations

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, FALLIDO, Evento, ModuleResult, SimulationConfig

from . import virtualizacion
from .autenticacion import CUENTAS_DEMO, CuentaBloqueada, ErrorAutenticacion, cuentas_demo
from .control_acceso import ControlAcceso

NOMBRE = "seguridad"
BOLETA = "Boleta P001 | SO101 (4 cr) | BD202 (4 cr) | Total 8 creditos".encode()


class ModuloSeguridad:
    """Seguridad, protección y virtualización (Módulo 6) como módulo de SO-Sim."""

    nombre = NOMBRE

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        try:
            from . import cifrado
        except ImportError as error:
            return ModuleResult(NOMBRE, FALLIDO, (), {}, (f"falta la librería cryptography: {error}",))

        errores: list[str] = []
        eventos: list[Evento] = []

        def anotar(entidad: str, accion: str, /, **datos: object) -> None:
            eventos.append(Evento(len(eventos) + 1, NOMBRE, entidad, accion, dict(datos)))

        # 1. Autenticación
        auth = cuentas_demo()
        usuario, contrasena, _ = CUENTAS_DEMO[0]
        sesion = auth.iniciar_sesion(usuario, contrasena)
        anotar(usuario, "login_ok", rol=sesion.rol)
        bloqueada = False
        for intento in range(1, 4):
            try:
                auth.iniciar_sesion("docente01", "incorrecta")
                errores.append("una contraseña incorrecta fue aceptada")
            except CuentaBloqueada:
                bloqueada = True
                anotar("docente01", "bloqueo", intento=intento)
            except ErrorAutenticacion:
                anotar("docente01", "login_fallido", intento=intento)
        if not bloqueada:
            errores.append("la cuenta no se bloqueó tras tres intentos")

        # 2. Control de acceso
        acl = ControlAcceso()
        casos = [
            ("alumno01", "alumno", "leer", "boleta", "alumno01", True),
            ("alumno01", "alumno", "leer", "boleta", "alumno02", False),
            ("alumno01", "alumno", "escribir", "padron", None, False),
            ("docente01", "docente", "escribir", "notas", None, True),
            ("registro", "secretaria", "eliminar", "boleta", None, True),
            ("docente01", "docente", "leer", "configuracion", None, False),
        ]
        for usuario_, rol, accion, recurso, dueno, esperado in casos:
            d = acl.autorizar(usuario_, rol, accion, recurso, dueno)
            anotar(usuario_, "permitido" if d.permitido else "denegado", accion=accion, recurso=recurso, motivo=d.motivo)
            if d.permitido != esperado:
                errores.append(f"control de acceso incorrecto: {usuario_} {accion} {recurso}")

        # 3. Cifrado
        alumno = cifrado.generar_par_rsa()
        secretaria = cifrado.generar_par_rsa()
        paquete = cifrado.proteger(BOLETA, alumno.public_key(), secretaria)
        boleta, firma_ok = cifrado.abrir(paquete, alumno, secretaria.public_key())
        anotar("boleta", "cifrado", bytes_claro=len(BOLETA), bytes_cifrado=len(paquete.boleta_cifrada))
        anotar("boleta", "descifrado", igual=boleta == BOLETA, firma_valida=firma_ok)
        if boleta != BOLETA or not firma_ok:
            errores.append("el descifrado o la firma de la boleta falló")
        alterada = BOLETA.replace(b"8 creditos", b"9 creditos")
        firma_alterada = cifrado.verificar(alterada, paquete.firma, secretaria.public_key())
        anotar("boleta", "verificacion_alterada", firma_valida=firma_alterada)
        if firma_alterada:
            errores.append("una boleta alterada pasó la verificación de firma")

        # 4. Virtualización
        despliegue = virtualizacion.comparar()

        metricas = {
            "autenticacion": {"bitacora": [f"{u}: {a}" for u, a in auth.bitacora], "bloqueo_tras_3": bloqueada},
            "control_acceso": {
                "decisiones": len(acl.auditoria),
                "denegadas": sum(not d.permitido for d in acl.auditoria),
            },
            "cifrado": {
                "algoritmo_simetrico": "Fernet (AES-128-CBC + HMAC-SHA256)",
                "algoritmo_asimetrico": "RSA-2048 OAEP",
                "firma": "RSA-PSS SHA-256",
                "texto_cifrado_inicio": paquete.boleta_cifrada[:32].decode(),
                "alteracion_detectada": not firma_alterada,
            },
            "virtualizacion": {
                t: {"caben": r.instancias_que_caben, "ram_mb": r.ram_total_mb, "arranque_s": r.arranque_total_s}
                for t, r in despliegue.items()
            },
        }
        estado = COMPLETADO_CON_ERRORES if errores else COMPLETADO
        return ModuleResult(NOMBRE, estado, tuple(eventos), metricas, tuple(errores))
