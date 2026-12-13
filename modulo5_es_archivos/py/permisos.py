"""Permisos básicos al estilo UNIX: propietario, grupo y otros con bits rwx.

`Permisos.desde_octal("640")` equivale a `rw-r-----`. El usuario `root` pasa
todas las comprobaciones, como en un sistema real.
"""

from __future__ import annotations

from dataclasses import dataclass

LEER, ESCRIBIR, EJECUTAR = "r", "w", "x"
ACCIONES = (LEER, ESCRIBIR, EJECUTAR)
_BIT = {LEER: 4, ESCRIBIR: 2, EJECUTAR: 1}
SUPERUSUARIO = "root"


class PermisoDenegado(PermissionError):
    pass


@dataclass(frozen=True, slots=True)
class Usuario:
    nombre: str
    grupo: str


@dataclass(frozen=True, slots=True)
class Permisos:
    propietario: int
    grupo: int
    otros: int

    def __post_init__(self) -> None:
        for valor in (self.propietario, self.grupo, self.otros):
            if not 0 <= valor <= 7:
                raise ValueError("cada dígito de permisos va de 0 a 7")

    @classmethod
    def desde_octal(cls, texto: str | int) -> "Permisos":
        texto = str(texto).strip()
        if len(texto) != 3 or any(c not in "01234567" for c in texto):
            raise ValueError(f"permisos octales inválidos: {texto!r} (ejemplo: 640)")
        return cls(int(texto[0]), int(texto[1]), int(texto[2]))

    @property
    def octal(self) -> str:
        return f"{self.propietario}{self.grupo}{self.otros}"

    @property
    def simbolico(self) -> str:
        def trio(valor: int) -> str:
            return "".join(letra if valor & _BIT[letra] else "-" for letra in ACCIONES)
        return trio(self.propietario) + trio(self.grupo) + trio(self.otros)


def permitido(usuario: Usuario, propietario: str, grupo: str, permisos: Permisos, accion: str) -> bool:
    if accion not in ACCIONES:
        raise ValueError(f"acción desconocida {accion!r}")
    if usuario.nombre == SUPERUSUARIO:
        return True
    if usuario.nombre == propietario:
        clase = permisos.propietario
    elif usuario.grupo == grupo:
        clase = permisos.grupo
    else:
        clase = permisos.otros
    return bool(clase & _BIT[accion])
