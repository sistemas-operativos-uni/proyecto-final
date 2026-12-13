"""Comparación conceptual de máquinas virtuales y contenedores aplicada a SO-Sim.

Pregunta: si el equipo despliega varias instancias del simulador para los
laboratorios, ¿cuántas caben en un servidor y cuánto tardan en arrancar con
VMs y con contenedores?

Los costes por instancia son valores de referencia ilustrativos, no
mediciones: una VM carga un sistema operativo invitado completo (kernel,
servicios, memoria reservada); un contenedor comparte el kernel del anfitrión
y solo aísla procesos con namespaces y cgroups. El modelo muestra el orden de
magnitud de la diferencia y el precio que se paga en aislamiento.
"""

from __future__ import annotations

from dataclasses import dataclass

VM = "maquina_virtual"
CONTENEDOR = "contenedor"


@dataclass(frozen=True, slots=True)
class Perfil:
    nombre: str
    ram_base_mb: int        # memoria fija por instancia antes de la app
    disco_base_mb: int      # imagen por instancia
    arranque_s: float       # tiempo hasta que la app responde
    sobrecarga_cpu_pct: float
    kernel: str
    aislamiento: str


PERFILES = {
    VM: Perfil("Máquina virtual (hipervisor tipo 2)", 1024, 4096, 40.0, 8.0,
               "propio (SO invitado completo)", "fuerte: un fallo del kernel invitado no afecta al anfitrión"),
    CONTENEDOR: Perfil("Contenedor (Docker / namespaces + cgroups)", 40, 150, 1.0, 1.0,
                       "compartido con el anfitrión", "medio: comparte kernel; una falla del kernel afecta a todos"),
}


@dataclass(frozen=True, slots=True)
class ResultadoDespliegue:
    tecnologia: str
    instancias_pedidas: int
    instancias_que_caben: int
    ram_total_mb: int
    disco_total_mb: int
    arranque_total_s: float
    cpu_util_pct: float


def desplegar(tecnologia: str, instancias: int, ram_app_mb: int = 120, ram_servidor_mb: int = 16384,
              arranque_paralelo: int = 4) -> ResultadoDespliegue:
    if tecnologia not in PERFILES:
        raise ValueError(f"tecnología desconocida {tecnologia!r}")
    if min(instancias, ram_app_mb, ram_servidor_mb, arranque_paralelo) < 1:
        raise ValueError("los parámetros deben ser >= 1")
    p = PERFILES[tecnologia]
    por_instancia = p.ram_base_mb + ram_app_mb
    caben = ram_servidor_mb // por_instancia
    efectivas = min(instancias, caben)
    tandas = -(-efectivas // arranque_paralelo)
    return ResultadoDespliegue(
        tecnologia=tecnologia,
        instancias_pedidas=instancias,
        instancias_que_caben=caben,
        ram_total_mb=efectivas * por_instancia,
        disco_total_mb=efectivas * p.disco_base_mb,
        arranque_total_s=round(tandas * p.arranque_s, 1),
        cpu_util_pct=round(100 - p.sobrecarga_cpu_pct, 1),
    )


def comparar(instancias: int = 20, **kwargs: int) -> dict[str, ResultadoDespliegue]:
    return {t: desplegar(t, instancias, **kwargs) for t in PERFILES}


TABLA_CONCEPTUAL = (
    ("Qué virtualiza", "El hardware completo", "El sistema operativo (espacio de usuario)"),
    ("Kernel", "Uno por VM", "Uno compartido"),
    ("Arranque", "Decenas de segundos", "Alrededor de un segundo"),
    ("Tamaño de imagen", "Gigabytes", "Decenas a cientos de MB"),
    ("Aislamiento", "Fuerte (hipervisor)", "Medio (namespaces y cgroups)"),
    ("SO distinto al anfitrión", "Sí (Windows sobre Linux, etc.)", "No: mismo kernel"),
    ("Uso en SO-Sim", "Laboratorio con Linux completo para fork/exec y semáforos POSIX",
     "Entregar el simulador con sus dependencias listas para correr"),
)
