"""Nodos como procesos reales del sistema operativo, comunicados por colas.

Cada nodo corre en su propio proceso (`multiprocessing.Process`), con su
propio PID y su propio espacio de memoria. Se comunican solo por mensajes:
el servidor recibe solicitudes RPC por una cola, las atiende y responde por
otra. Funciona en Linux, macOS y Windows (las funciones están en el nivel
superior del módulo para que el arranque `spawn` las pueda importar).
"""

from __future__ import annotations

import multiprocessing as mp
import os
import queue
from dataclasses import dataclass

from .mensajes import RESPUESTA, SOLICITUD, Mensaje

FIN = "__fin__"


def servidor(nombre: str, cupos: dict[str, int], entrada: "mp.Queue[str]", salida: "mp.Queue[str]") -> None:
    reloj = 0
    while True:
        texto = entrada.get()
        if texto == FIN:
            return
        pedido = Mensaje.desde_json(texto)
        reloj = max(reloj, pedido.lamport) + 1
        curso = str(pedido.contenido.get("curso", ""))
        if pedido.operacion == "reservar_cupo" and cupos.get(curso, 0) > 0:
            cupos[curso] -= 1
            resultado = {"ok": True, "curso": curso, "cupos": cupos[curso]}
        elif pedido.operacion == "consultar_cupos" and curso in cupos:
            resultado = {"ok": True, "curso": curso, "cupos": cupos[curso]}
        else:
            resultado = {"ok": False, "error": f"no se pudo {pedido.operacion} {curso}"}
        reloj += 1
        resultado["pid_servidor"] = os.getpid()
        respuesta = Mensaje(pedido.id + 1000, nombre, pedido.origen, RESPUESTA, pedido.operacion, resultado, reloj,
                            responde_a=pedido.id)
        salida.put(respuesta.a_json())


def cliente(nombre: str, destino: str, pedidos: list[tuple[str, str]], entrada: "mp.Queue[str]",
            salida: "mp.Queue[str]", resultados: "mp.Queue[str]") -> None:
    reloj = 0
    for numero, (operacion, curso) in enumerate(pedidos, start=1):
        reloj += 1
        pedido = Mensaje(numero, nombre, destino, SOLICITUD, operacion, {"curso": curso}, reloj)
        salida.put(pedido.a_json())
        respuesta = Mensaje.desde_json(entrada.get(timeout=10))
        reloj = max(reloj, respuesta.lamport) + 1
        resultados.put(Mensaje(numero, nombre, destino, RESPUESTA, operacion,
                               {**respuesta.contenido, "pid_cliente": os.getpid(), "lamport_cliente": reloj},
                               respuesta.lamport).a_json())


@dataclass(frozen=True, slots=True)
class ResultadoProcesos:
    pid_principal: int
    pid_servidor: int
    pid_cliente: int
    respuestas: tuple[Mensaje, ...]


def ejecutar(pedidos: list[tuple[str, str]] | None = None, timeout: float = 20.0) -> ResultadoProcesos:
    pedidos = pedidos or [("consultar_cupos", "SO101"), ("reservar_cupo", "SO101"), ("reservar_cupo", "SO101"),
                          ("reservar_cupo", "SO101")]
    contexto = mp.get_context("spawn")
    a_servidor: mp.Queue = contexto.Queue()
    a_cliente: mp.Queue = contexto.Queue()
    resultados: mp.Queue = contexto.Queue()
    p_servidor = contexto.Process(target=servidor, args=("FIIS", {"SO101": 2}, a_servidor, a_cliente), daemon=True)
    p_cliente = contexto.Process(target=cliente, args=("FC", "FIIS", pedidos, a_cliente, a_servidor, resultados),
                                 daemon=True)
    p_servidor.start()
    p_cliente.start()
    respuestas = []
    try:
        for _ in pedidos:
            respuestas.append(Mensaje.desde_json(resultados.get(timeout=timeout)))
    except queue.Empty as error:
        raise TimeoutError("los procesos nodo no respondieron a tiempo") from error
    finally:
        p_cliente.join(timeout=5)
        a_servidor.put(FIN)
        p_servidor.join(timeout=5)
        for p in (p_cliente, p_servidor):
            if p.is_alive():
                p.terminate()
    return ResultadoProcesos(os.getpid(), p_servidor.pid or 0, p_cliente.pid or 0, tuple(respuestas))
