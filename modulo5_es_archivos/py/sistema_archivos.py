"""Sistema de archivos simplificado sobre un disco de bloques.

El disco tiene `total_bloques` bloques de `tamano_bloque` bytes. Cada archivo
se guarda con uno de tres métodos de asignación:

* contigua: bloques consecutivos (primer hueco suficiente). Acceso directo
  rápido, pero sufre fragmentación externa.
* enlazada: cualquier bloque libre; cada bloque apunta al siguiente. Sin
  fragmentación externa, pero leer el bloque k obliga a recorrer k bloques.
* indexada: un bloque índice guarda la lista de bloques de datos. Acceso
  directo con una lectura extra (el índice).

El directorio guarda, por archivo, su método, bloques, tamaño, propietario,
grupo y permisos. Leer, escribir y eliminar comprueban los permisos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .permisos import ESCRIBIR, LEER, PermisoDenegado, Permisos, Usuario, permitido

CONTIGUA = "contigua"
ENLAZADA = "enlazada"
INDEXADA = "indexada"
METODOS = (CONTIGUA, ENLAZADA, INDEXADA)
FIN = -1


class ErrorArchivo(Exception):
    pass


class SinEspacio(ErrorArchivo):
    pass


@dataclass(slots=True)
class Archivo:
    nombre: str
    metodo: str
    tamano: int
    propietario: str
    grupo: str
    permisos: Permisos
    bloques: list[int]                  # bloques de datos, en orden
    bloque_indice: int | None = None    # solo indexada

    @property
    def bloques_ocupados(self) -> list[int]:
        return self.bloques + ([self.bloque_indice] if self.bloque_indice is not None else [])


@dataclass(frozen=True, slots=True)
class Operacion:
    numero: int
    usuario: str
    accion: str
    archivo: str
    resultado: str
    datos: dict[str, object] = field(default_factory=dict)


class SistemaArchivos:
    def __init__(self, total_bloques: int = 32, tamano_bloque: int = 16) -> None:
        if total_bloques < 2 or tamano_bloque < 1:
            raise ValueError("el disco necesita al menos 2 bloques de 1 byte")
        self.total_bloques = total_bloques
        self.tamano_bloque = tamano_bloque
        self.datos: list[bytes | None] = [None] * total_bloques
        self.siguiente: list[int | None] = [None] * total_bloques   # punteros de la asignación enlazada
        self.dueno: list[str | None] = [None] * total_bloques       # qué archivo ocupa cada bloque
        self.directorio: dict[str, Archivo] = {}
        self.bitacora: list[Operacion] = []

    # ---------------------------------------------------------------- consultas
    @property
    def libres(self) -> list[int]:
        return [i for i, d in enumerate(self.dueno) if d is None]

    def mapa(self) -> list[str | None]:
        """Archivo dueño de cada bloque (None si está libre)."""
        return list(self.dueno)

    def huecos(self) -> list[tuple[int, int]]:
        """Tramos libres consecutivos como (inicio, longitud)."""
        tramos, inicio = [], None
        for i, d in enumerate(self.dueno + ["#"]):
            if d is None and inicio is None:
                inicio = i
            elif d is not None and inicio is not None:
                tramos.append((inicio, i - inicio))
                inicio = None
        return tramos

    def fragmentacion_externa_pct(self) -> float:
        libres = len(self.libres)
        if libres == 0:
            return 0.0
        mayor = max((largo for _, largo in self.huecos()), default=0)
        return round(100 * (1 - mayor / libres), 2)

    def accesos_para_bloque(self, nombre: str, k: int) -> int:
        """Lecturas de disco necesarias para llegar al bloque lógico k (desde 0)."""
        archivo = self._buscar(nombre)
        if not 0 <= k < len(archivo.bloques):
            raise ErrorArchivo(f"{nombre} no tiene bloque lógico {k}")
        if archivo.metodo == CONTIGUA:
            return 1
        if archivo.metodo == ENLAZADA:
            return k + 1
        return 2

    # ---------------------------------------------------------------- operaciones
    def crear(self, usuario: Usuario, nombre: str, contenido: str | bytes, metodo: str,
              permisos: str = "644") -> Archivo:
        try:
            if metodo not in METODOS:
                raise ErrorArchivo(f"método desconocido {metodo!r}; válidos: {', '.join(METODOS)}")
            if not nombre.strip():
                raise ErrorArchivo("el nombre no puede estar vacío")
            if nombre in self.directorio:
                raise ErrorArchivo(f"ya existe un archivo llamado {nombre}")
            bytes_ = contenido.encode("utf-8") if isinstance(contenido, str) else bytes(contenido)
            trozos = [bytes_[i:i + self.tamano_bloque] for i in range(0, len(bytes_), self.tamano_bloque)] or [b""]
            perm = Permisos.desde_octal(permisos)
            bloques, indice = self._reservar(len(trozos), metodo, nombre)
        except (ErrorArchivo, ValueError) as error:
            self._anotar(usuario, "crear", nombre, "error", error=str(error))
            if isinstance(error, ErrorArchivo):
                raise
            raise ErrorArchivo(str(error)) from error

        for bloque, trozo in zip(bloques, trozos):
            self.datos[bloque] = trozo
        if metodo == ENLAZADA:
            for actual, siguiente in zip(bloques, bloques[1:] + [FIN]):
                self.siguiente[actual] = siguiente
        if indice is not None:
            self.datos[indice] = ",".join(map(str, bloques)).encode()
        archivo = Archivo(nombre, metodo, len(bytes_), usuario.nombre, usuario.grupo, perm, bloques, indice)
        self.directorio[nombre] = archivo
        self._anotar(usuario, "crear", nombre, "ok", metodo=metodo, bloques=archivo.bloques_ocupados,
                     permisos=perm.simbolico)
        return archivo

    def leer(self, usuario: Usuario, nombre: str) -> tuple[str, list[int]]:
        """Devuelve el contenido y el recorrido de bloques que hizo la lectura."""
        archivo = self._comprobar(usuario, nombre, LEER, "leer")
        if archivo.metodo == ENLAZADA:
            recorrido, actual = [], archivo.bloques[0]
            while actual != FIN and actual is not None:
                recorrido.append(actual)
                actual = self.siguiente[actual]
        elif archivo.metodo == INDEXADA:
            indice = self.datos[archivo.bloque_indice] or b""
            datos = [int(b) for b in indice.decode().split(",") if b]
            recorrido = [archivo.bloque_indice, *datos]
        else:
            recorrido = list(archivo.bloques)
        datos_bloques = [b for b in recorrido if b != archivo.bloque_indice]
        contenido = b"".join(self.datos[b] or b"" for b in datos_bloques)[: archivo.tamano].decode("utf-8", "replace")
        self._anotar(usuario, "leer", nombre, "ok", recorrido=recorrido, accesos=len(recorrido))
        return contenido, recorrido

    def eliminar(self, usuario: Usuario, nombre: str) -> None:
        archivo = self._comprobar(usuario, nombre, ESCRIBIR, "eliminar")
        for bloque in archivo.bloques_ocupados:
            self.datos[bloque] = None
            self.siguiente[bloque] = None
            self.dueno[bloque] = None
        del self.directorio[nombre]
        self._anotar(usuario, "eliminar", nombre, "ok", liberados=archivo.bloques_ocupados)

    def chmod(self, usuario: Usuario, nombre: str, permisos: str) -> None:
        archivo = self._buscar(nombre)
        if usuario.nombre not in (archivo.propietario, "root"):
            self._anotar(usuario, "chmod", nombre, "denegado")
            raise PermisoDenegado(f"solo el propietario puede cambiar los permisos de {nombre}")
        archivo.permisos = Permisos.desde_octal(permisos)
        self._anotar(usuario, "chmod", nombre, "ok", permisos=archivo.permisos.simbolico)

    # ---------------------------------------------------------------- internos
    def _buscar(self, nombre: str) -> Archivo:
        if nombre not in self.directorio:
            raise ErrorArchivo(f"no existe el archivo {nombre}")
        return self.directorio[nombre]

    def _comprobar(self, usuario: Usuario, nombre: str, accion: str, verbo: str) -> Archivo:
        try:
            archivo = self._buscar(nombre)
        except ErrorArchivo as error:
            self._anotar(usuario, verbo, nombre, "error", error=str(error))
            raise
        if not permitido(usuario, archivo.propietario, archivo.grupo, archivo.permisos, accion):
            self._anotar(usuario, verbo, nombre, "denegado", permisos=archivo.permisos.simbolico)
            raise PermisoDenegado(
                f"{usuario.nombre} no puede {verbo} {nombre} ({archivo.permisos.simbolico}, "
                f"dueño {archivo.propietario}:{archivo.grupo})"
            )
        return archivo

    def _reservar(self, n: int, metodo: str, nombre: str) -> tuple[list[int], int | None]:
        libres = self.libres
        necesarios = n + (1 if metodo == INDEXADA else 0)
        if len(libres) < necesarios:
            raise SinEspacio(f"{nombre} necesita {necesarios} bloques y quedan {len(libres)} libres")
        indice = None
        if metodo == CONTIGUA:
            hueco = next((inicio for inicio, largo in self.huecos() if largo >= n), None)
            if hueco is None:
                raise SinEspacio(
                    f"{nombre} necesita {n} bloques contiguos; hay {len(libres)} libres pero el hueco mayor "
                    f"es de {max(largo for _, largo in self.huecos())} (fragmentación externa)"
                )
            bloques = list(range(hueco, hueco + n))
        elif metodo == ENLAZADA:
            # Se toman los libres salteados a propósito para que se vea que no
            # necesitan ser consecutivos: primero los de posición par.
            bloques = sorted(libres, key=lambda b: (b % 2, b))[:n]
        else:
            indice, *bloques = sorted(libres, key=lambda b: (b % 2, b))[: n + 1]
        for b in bloques + ([indice] if indice is not None else []):
            self.dueno[b] = nombre
        return bloques, indice

    def _anotar(self, usuario: Usuario, accion: str, archivo: str, resultado: str, **datos: object) -> None:
        self.bitacora.append(Operacion(len(self.bitacora) + 1, usuario.nombre, accion, archivo, resultado, datos))
