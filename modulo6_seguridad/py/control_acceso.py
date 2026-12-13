"""Control de acceso basado en roles (RBAC) para los recursos del escenario de matrícula.

La matriz `PERMISOS` dice qué puede hacer cada rol sobre cada recurso. Un
alumno solo puede leer su propia boleta: esa regla depende del dueño del
recurso y se comprueba aparte. Cada decisión queda en una bitácora de auditoría.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ROLES = ("alumno", "docente", "secretaria", "administrador")
RECURSOS = ("boleta", "padron", "notas", "configuracion")
ACCIONES = ("leer", "escribir", "eliminar")

PERMISOS: dict[str, dict[str, set[str]]] = {
    "alumno": {"boleta": {"leer"}, "padron": {"leer"}},
    "docente": {"padron": {"leer"}, "notas": {"leer", "escribir"}},
    "secretaria": {"boleta": {"leer", "escribir", "eliminar"}, "padron": {"leer", "escribir"}, "notas": {"leer"}},
    "administrador": {r: set(ACCIONES) for r in RECURSOS},
}


@dataclass(frozen=True, slots=True)
class Decision:
    usuario: str
    rol: str
    accion: str
    recurso: str
    permitido: bool
    motivo: str


@dataclass(slots=True)
class ControlAcceso:
    auditoria: list[Decision] = field(default_factory=list)

    def autorizar(self, usuario: str, rol: str, accion: str, recurso: str, dueno: str | None = None) -> Decision:
        if rol not in ROLES:
            raise ValueError(f"rol desconocido {rol!r}")
        if accion not in ACCIONES or recurso not in RECURSOS:
            raise ValueError(f"acción o recurso desconocido: {accion} {recurso}")
        acciones = PERMISOS.get(rol, {}).get(recurso, set())
        if accion not in acciones:
            decision = Decision(usuario, rol, accion, recurso, False, f"el rol {rol} no puede {accion} {recurso}")
        elif rol == "alumno" and recurso == "boleta" and dueno not in (None, usuario):
            decision = Decision(usuario, rol, accion, recurso, False, "un alumno solo puede ver su propia boleta")
        else:
            decision = Decision(usuario, rol, accion, recurso, True, "permitido por la matriz de roles")
        self.auditoria.append(decision)
        return decision


def matriz() -> list[dict[str, str]]:
    """Filas rol x recurso con las acciones permitidas (r, w, d), para mostrar en tablas."""
    letra = {"leer": "r", "escribir": "w", "eliminar": "d"}
    filas = []
    for rol in ROLES:
        fila = {"rol": rol}
        for recurso in RECURSOS:
            acciones = PERMISOS.get(rol, {}).get(recurso, set())
            fila[recurso] = "".join(letra[a] if a in acciones else "-" for a in ACCIONES)
        filas.append(fila)
    return filas
