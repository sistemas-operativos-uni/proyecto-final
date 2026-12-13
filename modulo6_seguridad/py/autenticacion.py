"""Autenticación de prueba con contraseñas derivadas por PBKDF2 y bloqueo por intentos.

Nunca se guarda la contraseña: se guarda una sal aleatoria y el resultado de
PBKDF2-HMAC-SHA256 con muchas iteraciones. La comparación usa
`hmac.compare_digest` para no filtrar información por el tiempo de respuesta.
Tras `MAX_INTENTOS` fallos seguidos la cuenta queda bloqueada.

Las cuentas de `cuentas_demo()` son ficticias y existen solo para la demostración.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass, field

ITERACIONES = 120_000
MAX_INTENTOS = 3


class ErrorAutenticacion(Exception):
    pass


class CuentaBloqueada(ErrorAutenticacion):
    pass


@dataclass(slots=True)
class Cuenta:
    usuario: str
    rol: str
    sal: bytes
    hash: bytes
    fallos: int = 0
    bloqueada: bool = False


@dataclass(frozen=True, slots=True)
class Sesion:
    usuario: str
    rol: str
    token: str


def derivar(contrasena: str, sal: bytes, iteraciones: int = ITERACIONES) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, iteraciones)


@dataclass(slots=True)
class Autenticador:
    cuentas: dict[str, Cuenta] = field(default_factory=dict)
    bitacora: list[tuple[str, str]] = field(default_factory=list)

    def registrar(self, usuario: str, contrasena: str, rol: str) -> Cuenta:
        if not usuario.strip():
            raise ErrorAutenticacion("el usuario no puede estar vacío")
        if usuario in self.cuentas:
            raise ErrorAutenticacion(f"el usuario {usuario} ya existe")
        if len(contrasena) < 8:
            raise ErrorAutenticacion("la contraseña debe tener al menos 8 caracteres")
        sal = secrets.token_bytes(16)
        cuenta = Cuenta(usuario, rol, sal, derivar(contrasena, sal))
        self.cuentas[usuario] = cuenta
        self.bitacora.append((usuario, "registrado"))
        return cuenta

    def iniciar_sesion(self, usuario: str, contrasena: str) -> Sesion:
        cuenta = self.cuentas.get(usuario)
        if cuenta is None:
            # Se deriva igual para que un usuario inexistente tarde lo mismo.
            derivar(contrasena, b"\x00" * 16)
            self.bitacora.append((usuario, "fallo:usuario_desconocido"))
            raise ErrorAutenticacion("usuario o contraseña incorrectos")
        if cuenta.bloqueada:
            self.bitacora.append((usuario, "rechazo:cuenta_bloqueada"))
            raise CuentaBloqueada(f"la cuenta {usuario} está bloqueada por {MAX_INTENTOS} intentos fallidos")
        if not hmac.compare_digest(derivar(contrasena, cuenta.sal), cuenta.hash):
            cuenta.fallos += 1
            if cuenta.fallos >= MAX_INTENTOS:
                cuenta.bloqueada = True
                self.bitacora.append((usuario, "bloqueo"))
                raise CuentaBloqueada(f"la cuenta {usuario} quedó bloqueada tras {MAX_INTENTOS} intentos fallidos")
            self.bitacora.append((usuario, f"fallo:{cuenta.fallos}"))
            raise ErrorAutenticacion(
                f"usuario o contraseña incorrectos (intentos restantes: {MAX_INTENTOS - cuenta.fallos})"
            )
        cuenta.fallos = 0
        self.bitacora.append((usuario, "acceso"))
        return Sesion(usuario, cuenta.rol, secrets.token_hex(16))

    def desbloquear(self, usuario: str) -> None:
        cuenta = self.cuentas[usuario]
        cuenta.bloqueada, cuenta.fallos = False, 0
        self.bitacora.append((usuario, "desbloqueo"))


CUENTAS_DEMO = (
    ("alumno01", "Alumno#2026", "alumno"),
    ("docente01", "Docente#2026", "docente"),
    ("registro", "Registro#2026", "secretaria"),
    ("admin", "Admin#2026!", "administrador"),
)


def cuentas_demo() -> Autenticador:
    """Autenticador con las cuentas ficticias de la demostración."""
    auth = Autenticador()
    for usuario, contrasena, rol in CUENTAS_DEMO:
        auth.registrar(usuario, contrasena, rol)
    return auth
