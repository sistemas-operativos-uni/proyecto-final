"""Cifrado simétrico, asimétrico y firma digital de una boleta simulada.

* Simétrico: Fernet (AES-128 en modo CBC con HMAC-SHA256) de la librería
  `cryptography`. La misma clave cifra y descifra; si alguien altera un byte
  del texto cifrado, el descifrado falla.
* Asimétrico: RSA-2048 con relleno OAEP. Se usa para cifrar la clave Fernet
  (esquema híbrido): solo quien tiene la clave privada puede recuperarla.
* Firma: RSA-PSS con SHA-256. La secretaría firma la boleta y cualquiera con
  la clave pública verifica que no cambió.

Las claves se generan en memoria para la demostración y no se guardan.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)


class ErrorCifrado(Exception):
    pass


def generar_clave_simetrica() -> bytes:
    return Fernet.generate_key()


def cifrar_simetrico(datos: bytes, clave: bytes) -> bytes:
    return Fernet(clave).encrypt(datos)


def descifrar_simetrico(token: bytes, clave: bytes) -> bytes:
    try:
        return Fernet(clave).decrypt(token)
    except (InvalidToken, ValueError) as error:
        raise ErrorCifrado("clave incorrecta o datos alterados: no se puede descifrar") from error


def generar_par_rsa(bits: int = 2048) -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=bits)


def cifrar_asimetrico(datos: bytes, publica: rsa.RSAPublicKey) -> bytes:
    return publica.encrypt(datos, OAEP)


def descifrar_asimetrico(datos: bytes, privada: rsa.RSAPrivateKey) -> bytes:
    try:
        return privada.decrypt(datos, OAEP)
    except ValueError as error:
        raise ErrorCifrado("la clave privada no corresponde: no se puede descifrar") from error


def firmar(datos: bytes, privada: rsa.RSAPrivateKey) -> bytes:
    return privada.sign(datos, PSS, hashes.SHA256())


def verificar(datos: bytes, firma: bytes, publica: rsa.RSAPublicKey) -> bool:
    try:
        publica.verify(firma, datos, PSS, hashes.SHA256())
        return True
    except InvalidSignature:
        return False


@dataclass(frozen=True, slots=True)
class PaqueteCifrado:
    """Lo que viaja: boleta cifrada, clave Fernet cifrada con RSA y firma."""

    boleta_cifrada: bytes
    clave_cifrada: bytes
    firma: bytes


def proteger(boleta: bytes, destinatario: rsa.RSAPublicKey, firmante: rsa.RSAPrivateKey) -> PaqueteCifrado:
    clave = generar_clave_simetrica()
    return PaqueteCifrado(cifrar_simetrico(boleta, clave), cifrar_asimetrico(clave, destinatario), firmar(boleta, firmante))


def abrir(paquete: PaqueteCifrado, privada: rsa.RSAPrivateKey, firmante: rsa.RSAPublicKey) -> tuple[bytes, bool]:
    clave = descifrar_asimetrico(paquete.clave_cifrada, privada)
    boleta = descifrar_simetrico(paquete.boleta_cifrada, clave)
    return boleta, verificar(boleta, paquete.firma, firmante)


def cifrar_archivo(origen: str | Path, clave: bytes, destino: str | Path | None = None) -> Path:
    origen = Path(origen)
    destino = Path(destino) if destino else origen.with_name(origen.name + ".cifrado")
    destino.write_bytes(cifrar_simetrico(origen.read_bytes(), clave))
    return destino


def descifrar_archivo(origen: str | Path, clave: bytes, destino: str | Path | None = None) -> Path:
    origen = Path(origen)
    if destino is None:
        nombre = origen.name.removesuffix(".cifrado")
        destino = origen.with_name(("descifrado_" + nombre) if nombre == origen.name else nombre)
    destino = Path(destino)
    destino.write_bytes(descifrar_simetrico(origen.read_bytes(), clave))
    return destino
