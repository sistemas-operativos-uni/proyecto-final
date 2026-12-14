"""Nodos de facultades que coordinan la matrícula por paso de mensajes.

La red es simulada y determinista: cada envío tarda una latencia, puede
perderse con una probabilidad dada (con semilla fija) y, si se pierde, el
emisor lo reintenta cuando vence su tiempo de espera. Así cada corrida se
puede repetir y explicar.

Mecanismos que se muestran:

* RPC: un nodo llama a `consultar_cupos` o `reservar_cupo` en el nodo dueño del
  curso y espera la respuesta.
* Relojes de Lamport: al enviar, el reloj avanza; al recibir, toma
  max(local, recibido) + 1. El orden de las marcas respeta la causalidad.
* Exclusión mutua centralizada: un nodo coordinador concede el permiso para
  reservar el último cupo de un curso compartido, uno a la vez.
* Reintentos ante pérdida de mensajes.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field

from .mensajes import AVISO, RESPUESTA, SOLICITUD, Mensaje


@dataclass(frozen=True, slots=True)
class Entrega:
    """Un hecho en la línea de tiempo de la red."""

    tiempo: int
    accion: str                 # enviado, perdido, recibido, reintento
    mensaje: Mensaje


@dataclass(slots=True)
class Nodo:
    nombre: str
    cursos: dict[str, int] = field(default_factory=dict)  # curso -> cupos (cursos de los que es dueño)
    reloj: int = 0
    recibidos: list[Mensaje] = field(default_factory=list)

    def tic(self) -> int:
        self.reloj += 1
        return self.reloj

    def recibir_reloj(self, marca: int) -> int:
        self.reloj = max(self.reloj, marca) + 1
        return self.reloj

    # Procedimientos remotos que este nodo ofrece.
    def atender(self, operacion: str, contenido: dict[str, object]) -> dict[str, object]:
        curso = str(contenido.get("curso", ""))
        if operacion == "consultar_cupos":
            if curso not in self.cursos:
                return {"ok": False, "error": f"{self.nombre} no administra {curso}"}
            return {"ok": True, "curso": curso, "cupos": self.cursos[curso]}
        if operacion == "reservar_cupo":
            if curso not in self.cursos:
                return {"ok": False, "error": f"{self.nombre} no administra {curso}"}
            if self.cursos[curso] <= 0:
                return {"ok": False, "error": f"{curso} sin cupos"}
            self.cursos[curso] -= 1
            return {"ok": True, "curso": curso, "cupos": self.cursos[curso], "alumno": contenido.get("alumno")}
        if operacion == "ping":
            return {"ok": True}
        return {"ok": False, "error": f"operación desconocida {operacion}"}


class Red:
    """Red simulada con latencia, pérdida y reintentos."""

    def __init__(self, nodos: list[Nodo], latencia: int = 2, perdida: float = 0.0, semilla: int = 7,
                 espera_reintento: int = 6, max_reintentos: int = 5) -> None:
        if not 0 <= perdida < 1:
            raise ValueError("la probabilidad de pérdida debe estar en [0, 1)")
        if latencia < 1:
            raise ValueError("la latencia debe ser >= 1")
        self.nodos = {n.nombre: n for n in nodos}
        self.latencia = latencia
        self.perdida = perdida
        self.azar = random.Random(semilla)
        self.espera_reintento = espera_reintento
        self.max_reintentos = max_reintentos
        self.tiempo = 0
        self.linea: list[Entrega] = []
        self._siguiente_id = 1

    def _nuevo_id(self) -> int:
        self._siguiente_id += 1
        return self._siguiente_id - 1

    def _transmitir(self, mensaje: Mensaje) -> bool:
        """Intenta enviar con reintentos. Devuelve False si se agotaron."""
        for intento in range(self.max_reintentos + 1):
            if intento:
                self.tiempo += self.espera_reintento
                self.linea.append(Entrega(self.tiempo, "reintento", mensaje))
            self.linea.append(Entrega(self.tiempo, "enviado", mensaje))
            if self.azar.random() < self.perdida:
                self.linea.append(Entrega(self.tiempo + self.latencia, "perdido", mensaje))
                continue
            self.tiempo += self.latencia
            destino = self.nodos[mensaje.destino]
            destino.recibir_reloj(mensaje.lamport)
            destino.recibidos.append(mensaje)
            self.linea.append(Entrega(self.tiempo, "recibido", mensaje))
            return True
        return False

    def llamar(self, origen: str, destino: str, operacion: str, **contenido: object) -> dict[str, object]:
        """RPC síncrona: envía la solicitud y espera la respuesta."""
        if origen not in self.nodos or destino not in self.nodos:
            raise ValueError(f"nodo desconocido: {origen} o {destino}")
        emisor, receptor = self.nodos[origen], self.nodos[destino]
        solicitud = Mensaje(self._nuevo_id(), origen, destino, SOLICITUD, operacion, dict(contenido), emisor.tic())
        if not self._transmitir(solicitud):
            return {"ok": False, "error": f"{destino} no respondió tras {self.max_reintentos} reintentos"}
        resultado = receptor.atender(operacion, dict(contenido))
        respuesta = Mensaje(self._nuevo_id(), destino, origen, RESPUESTA, operacion, resultado, receptor.tic(),
                            responde_a=solicitud.id)
        if not self._transmitir(respuesta):
            return {"ok": False, "error": f"la respuesta de {destino} se perdió"}
        return resultado

    def difundir(self, origen: str, operacion: str, **contenido: object) -> int:
        """Envía un aviso a todos los demás nodos. Devuelve cuántos lo recibieron."""
        emisor = self.nodos[origen]
        entregados = 0
        for destino in self.nodos:
            if destino == origen:
                continue
            aviso = Mensaje(self._nuevo_id(), origen, destino, AVISO, operacion, dict(contenido), emisor.tic())
            entregados += self._transmitir(aviso)
        return entregados


class Coordinador:
    """Exclusión mutua centralizada: un permiso a la vez para la sección crítica."""

    def __init__(self, red: Red, nombre: str) -> None:
        self.red = red
        self.nombre = nombre
        self.ocupado_por: str | None = None
        self.cola: list[str] = []
        self.orden_concesiones: list[str] = []

    def pedir(self, nodo: str) -> bool:
        self.red.llamar(nodo, self.nombre, "ping", pedido="permiso")
        if self.ocupado_por is None:
            self.ocupado_por = nodo
            self.orden_concesiones.append(nodo)
            return True
        self.cola.append(nodo)
        return False

    def liberar(self, nodo: str) -> str | None:
        if self.ocupado_por != nodo:
            raise RuntimeError(f"{nodo} libera un permiso que no tiene")
        self.red.llamar(nodo, self.nombre, "ping", pedido="liberar")
        self.ocupado_por = self.cola.pop(0) if self.cola else None
        if self.ocupado_por:
            self.orden_concesiones.append(self.ocupado_por)
        return self.ocupado_por


def escenario_facultades(perdida: float = 0.2, semilla: int = 7, latencia: int = 2) -> tuple[Red, list[dict]]:
    """Tres facultades se coordinan para matricular alumnos en cursos de otras.

    Devuelve la red (con su línea de tiempo) y la lista de operaciones con su resultado.
    """
    fiis = Nodo("FIIS", {"SO101": 2, "BD202": 3})
    fc = Nodo("FC", {"MAT201": 1})
    fiee = Nodo("FIEE", {"RED301": 2})
    red = Red([fiis, fc, fiee], latencia=latencia, perdida=perdida, semilla=semilla)
    operaciones: list[dict] = []

    def registrar(descripcion: str, accion: Callable[[], object]) -> None:
        operaciones.append({"operacion": descripcion, "resultado": accion()})

    registrar("FC consulta cupos de SO101 en FIIS", lambda: red.llamar("FC", "FIIS", "consultar_cupos", curso="SO101"))
    registrar("FIEE reserva SO101 para A101", lambda: red.llamar("FIEE", "FIIS", "reservar_cupo", curso="SO101", alumno="A101"))
    registrar("FIIS reserva RED301 para A202", lambda: red.llamar("FIIS", "FIEE", "reservar_cupo", curso="RED301", alumno="A202"))

    # Dos facultades quieren el único cupo de MAT201: el coordinador (FC) los ordena.
    coordinador = Coordinador(red, "FC")
    for nodo, alumno in (("FIIS", "A303"), ("FIEE", "A404")):
        concedido = coordinador.pedir(nodo)
        operaciones.append({"operacion": f"{nodo} pide permiso para MAT201",
                            "resultado": {"concedido": concedido,
                                          "estado": "entra a la sección crítica" if concedido else "espera en cola"}})
    for nodo, alumno in (("FIIS", "A303"), ("FIEE", "A404")):
        registrar(f"{nodo} reserva MAT201 para {alumno}",
                  lambda n=nodo, a=alumno: red.llamar(n, "FC", "reservar_cupo", curso="MAT201", alumno=a))
        coordinador.liberar(nodo)

    registrar("FIIS avisa a todos el cierre de matrícula", lambda: {"entregados": red.difundir("FIIS", "cierre")})
    return red, operaciones
