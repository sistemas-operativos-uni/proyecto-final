"""Adaptador del Módulo 5 al contrato común de SO-Sim.

Corre dos cosas sobre el escenario de matrícula:

1. La comparación de sondeo, interrupciones y DMA (y del buffering).
2. Un recorrido del sistema de archivos: se crean tres boletas, una por
   método de asignación; se leen; un alumno intenta leer una boleta ajena y
   el permiso se lo niega; se elimina una y se intenta crear un archivo
   contiguo grande para mostrar la fragmentación externa.

Las negaciones de permiso y el rechazo por fragmentación son lo que la
demostración quiere mostrar, así que no cuentan como error del módulo.
"""

from __future__ import annotations

from core.modelos import COMPLETADO, COMPLETADO_CON_ERRORES, Evento, ModuleResult, SimulationConfig

from .entrada_salida import ParametrosES, comparar, comparar_buffering
from .permisos import PermisoDenegado, Usuario
from .sistema_archivos import CONTIGUA, ENLAZADA, INDEXADA, ErrorArchivo, SistemaArchivos

NOMBRE = "entrada_salida"

REGISTRADOR = Usuario("registro", "secretaria")
ALUMNO = Usuario("alumno01", "alumnos")


def recorrido_demo(fs: SistemaArchivos) -> list[str]:
    """Aplica la secuencia de la demostración y devuelve los errores inesperados."""
    inesperados = []
    pasos = [
        lambda: fs.crear(REGISTRADOR, "boleta_P001.txt", "P001: SO101, BD202. Total 8 creditos." * 2, CONTIGUA, "640"),
        lambda: fs.crear(REGISTRADOR, "boleta_P002.txt", "P002: SO101. Total 4 creditos." * 2, ENLAZADA, "640"),
        lambda: fs.crear(REGISTRADOR, "padron.csv", "curso,cupos\nSO101,28\nBD202,29\nARQ110,30\n", INDEXADA, "644"),
        lambda: fs.leer(REGISTRADOR, "boleta_P001.txt"),
        lambda: fs.leer(REGISTRADOR, "boleta_P002.txt"),
        lambda: fs.leer(ALUMNO, "padron.csv"),
    ]
    for paso in pasos:
        try:
            paso()
        except (ErrorArchivo, PermisoDenegado) as error:
            inesperados.append(str(error))
    # Lo que sigue debe fallar: es parte de la demostración.
    for esperado in (
        lambda: fs.leer(ALUMNO, "boleta_P001.txt"),
        lambda: fs.eliminar(ALUMNO, "padron.csv"),
    ):
        try:
            esperado()
            inesperados.append("un alumno pudo acceder a un archivo protegido")
        except PermisoDenegado:
            pass
    fs.eliminar(REGISTRADOR, "boleta_P001.txt")
    try:
        fs.crear(REGISTRADOR, "reporte_grande.txt", "x" * fs.tamano_bloque * (len(fs.libres) - 2), CONTIGUA)
    except ErrorArchivo:
        pass  # rechazo esperado si la memoria libre quedó partida
    return inesperados


class ModuloEntradaSalida:
    """Entrada/salida y sistema de archivos (Módulo 5) como módulo de SO-Sim."""

    nombre = NOMBRE

    def __init__(self, parametros: ParametrosES | None = None, total_bloques: int = 32, tamano_bloque: int = 16) -> None:
        self.parametros = parametros or ParametrosES()
        self.total_bloques = total_bloques
        self.tamano_bloque = tamano_bloque

    def ejecutar(self, config: SimulationConfig) -> ModuleResult:
        tecnicas = comparar(self.parametros)
        fs = SistemaArchivos(self.total_bloques, self.tamano_bloque)
        errores = recorrido_demo(fs)

        eventos = [
            Evento(op.numero, NOMBRE, op.archivo, f"{op.accion}:{op.resultado}", {"usuario": op.usuario, **op.datos})
            for op in fs.bitacora
        ]
        metricas = {
            "tecnicas_es": {
                nombre: {
                    "tiempo_total": r.tiempo_total,
                    "cpu_en_es": r.cpu_en_es,
                    "cpu_libre_pct": r.cpu_libre_pct,
                    "interrupciones": r.interrupciones,
                    "consultas": r.consultas,
                }
                for nombre, r in tecnicas.items()
            },
            "buffering": comparar_buffering(),
            "sistema_archivos": {
                "total_bloques": fs.total_bloques,
                "libres": len(fs.libres),
                "archivos": {
                    a.nombre: {"metodo": a.metodo, "bloques": a.bloques_ocupados, "permisos": a.permisos.simbolico}
                    for a in fs.directorio.values()
                },
                "fragmentacion_externa_pct": fs.fragmentacion_externa_pct(),
                "denegados": sum(op.resultado == "denegado" for op in fs.bitacora),
            },
        }
        estado = COMPLETADO_CON_ERRORES if errores else COMPLETADO
        return ModuleResult(NOMBRE, estado, tuple(eventos), metricas, tuple(errores))
