"""La GUI completa: cada pestaña ejecuta sus acciones sin errores.

Se omite si Tkinter no está instalado o si no hay pantalla (por ejemplo, en
un servidor sin X). En Linux sin pantalla se puede correr con
`xvfb-run python -m pytest tests/test_gui.py`.
"""

import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter")


def _hay_pantalla() -> bool:
    if sys.platform.startswith("win") or sys.platform == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


pytestmark = pytest.mark.skipif(not _hay_pantalla(), reason="no hay pantalla para abrir la GUI")


@pytest.fixture(scope="module")
def app():
    from interfaz.app import Aplicacion
    try:
        ventana = Aplicacion()
    except tk.TclError as error:
        pytest.skip(f"Tk no pudo abrir una ventana: {error}")
    ventana.update()
    yield ventana
    ventana.destroy()
    # Los objetos de Tk deben liberarse en el hilo principal. Si el recolector
    # los encontrara después dentro de un hilo de otra prueba, Tcl abortaría.
    del ventana
    gc.collect()


def sin_errores(app, desde):
    return [m for m, error in app.mensajes[desde:] if error]


def test_abre_las_ocho_pestanas(app):
    assert len(app.libro.tabs()) == 8


def test_recorrido_integral_desde_inicio(app):
    inicio = app.pestanas["PestanaInicio"]
    antes = len(app.mensajes)
    inicio.ejecutar()
    filas = [inicio.tabla.item(i, "values") for i in inicio.tabla.get_children()]
    assert [f[2] for f in filas] == ["completado"] * 7
    assert not sin_errores(app, antes)


def test_planificacion(app):
    p = app.pestanas["PestanaPlanificacion"]
    antes = len(app.mensajes)
    p.ejecutar()
    assert len(p.resultados) == 4
    assert len(p.tabla_metricas.get_children()) == 4
    assert p.canvas_gantt.find_all()
    p.form.poner("algoritmo", "RR")
    p.form.poner("quantum", "3")
    p.ejecutar()
    assert list(p.resultados) == ["RR"]
    assert not sin_errores(app, antes)


def test_planificacion_con_proceso_nuevo_y_dato_invalido(app):
    p = app.pestanas["PestanaPlanificacion"]
    p.form.poner("algoritmo", "TODOS")
    n = len(p.tabla_procesos.get_children())
    p.nuevo.poner("fila", "P099,2,3,1")
    p.proteger(p.agregar_proceso)()
    assert len(p.tabla_procesos.get_children()) == n + 1
    p.form.poner("quantum", "cero")
    antes = len(app.mensajes)
    p.proteger(p.ejecutar)()
    assert sin_errores(app, antes)  # el error se muestra en la barra, la GUI sigue viva
    p.form.poner("quantum", "2")
    p.cargar_escenario()


def test_sincronizacion(app):
    s = app.pestanas["PestanaSincronizacion"]
    antes = len(app.mensajes)
    s.form_le.poner("sync", True)
    s.ejecutar_lectores_escritores()
    assert s.resultado_le.violaciones == 0
    s.form_le.poner("sync", False)
    s.form_le.poner("orden", "EEL")
    s.ejecutar_lectores_escritores()
    assert s.resultado_le.violaciones > 0
    s.ejecutar_carrera()
    assert [r.perdidas == 0 for r in s.resultados_carrera] == [False, True, True, True]
    s.ejecutar_productor_consumidor()
    assert s.resultado_pc.producidos == s.resultado_pc.consumidos
    assert not sin_errores(app, antes)


def test_paginacion(app):
    g = app.pestanas["PestanaPaginacion"]
    antes = len(app.mensajes)
    g.form.poner("referencias", "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1")
    g.ejecutar()
    assert [g.resultados[p].fallos for p in ("FIFO", "LRU", "OPTIMO")] == [15, 12, 9]
    g.form_t.poner("direccion", "260")
    g.traducir()
    assert "Dirección" in g.salida_t.cget("text")
    assert not sin_errores(app, antes)


def test_memoria(app):
    m = app.pestanas["PestanaMemoria"]
    antes = len(app.mensajes)
    m.restaurar()
    m.nuevo.poner("proceso", "P009")
    m.nuevo.poner("kb", "600")
    m.agregar()
    m.ejecutar()
    assert set(m.recorridos) == {"primer", "mejor", "peor"}
    m._mover(2)
    assert m.canvas_mapa.find_all()
    assert not sin_errores(app, antes)
    m.restaurar()


def test_entrada_salida_y_archivos(app):
    a = app.pestanas["PestanaArchivos"]
    antes = len(app.mensajes)
    a.ejecutar_es()
    assert a.resultados_es["dma"].interrupciones == 1
    a.demo()
    a.form_fs.poner("usuario", "registro (secretaria)")
    a.form_fs.poner("nombre", "nuevo.txt")
    a.form_fs.poner("metodo", "indexada")
    a.crear()
    assert "nuevo.txt" in a.fs.directorio
    a.leer()
    assert not sin_errores(app, antes)
    a.form_fs.poner("usuario", "alumno01 (alumnos)")
    a.form_fs.poner("nombre", "boleta_P002.txt")
    a.leer()  # 640: el alumno no puede leer
    assert sin_errores(app, antes)
    a.form_fs.poner("usuario", "root")
    a.eliminar()
    assert "boleta_P002.txt" not in a.fs.directorio


def test_seguridad(app):
    s = app.pestanas["PestanaSeguridad"]
    antes = len(app.mensajes)
    s.form_login.poner("usuario", "alumno01")
    s.form_login.poner("clave", "Alumno#2026")
    s.iniciar_sesion()
    assert "Bienvenido" in s.salida_login.cget("text")
    s.form_acl.poner("rol", "administrador")
    s.form_acl.poner("recurso", "configuracion")
    s.form_acl.poner("accion", "eliminar")
    s.autorizar()
    assert s.acl.auditoria[-1].permitido
    s.generar_clave()
    s.cifrar()
    s.descifrar()
    s.alterar()
    s.hibrido()
    s.comparar_virtualizacion()
    assert s.resultados_v["contenedor"].instancias_que_caben > s.resultados_v["maquina_virtual"].instancias_que_caben
    assert not sin_errores(app, antes)
    for _ in range(3):
        s.form_login.poner("clave", "mala")
        s.iniciar_sesion()
    assert s.auth.cuentas["alumno01"].bloqueada
    s.desbloquear()
    assert not s.auth.cuentas["alumno01"].bloqueada


def test_distribuidos(app):
    import time
    d = app.pestanas["PestanaDistribuidos"]
    antes = len(app.mensajes)
    d.ejecutar()
    assert d.canvas.find_all() and len(d.tabla_ops.get_children()) == 8
    d.ejecutar_reales()
    limite = time.time() + 30
    while d.hilo.is_alive() and time.time() < limite:
        app.update()
        time.sleep(0.05)
    for _ in range(10):
        app.update()
        time.sleep(0.05)
    assert "PID servidor" in d.salida_reales.get("1.0", "end")
    d.form.poner("perdida", "2")
    d.proteger(d.ejecutar)()
    assert sin_errores(app, antes)
