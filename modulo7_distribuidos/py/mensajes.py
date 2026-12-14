"""Formato de los mensajes que intercambian los nodos.

Cada mensaje lleva la marca del reloj lógico de Lamport de quien lo envía. Se
serializa a JSON para que también pueda viajar entre procesos reales.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

SOLICITUD = "solicitud"      # llamada RPC
RESPUESTA = "respuesta"      # resultado de la llamada
AVISO = "aviso"              # mensaje sin respuesta (difusión)
TIPOS = (SOLICITUD, RESPUESTA, AVISO)


@dataclass(frozen=True, slots=True)
class Mensaje:
    id: int
    origen: str
    destino: str
    tipo: str
    operacion: str
    contenido: dict[str, object] = field(default_factory=dict)
    lamport: int = 0
    responde_a: int | None = None

    def __post_init__(self) -> None:
        if self.tipo not in TIPOS:
            raise ValueError(f"tipo de mensaje desconocido {self.tipo!r}")
        if not self.origen or not self.destino:
            raise ValueError("origen y destino son obligatorios")

    def a_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def desde_json(cls, texto: str) -> "Mensaje":
        return cls(**json.loads(texto))
