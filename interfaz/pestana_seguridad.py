"""Pestaña del Módulo 6: autenticación, control de acceso, cifrado y virtualización."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from modulo6_seguridad.py import virtualizacion
from modulo6_seguridad.py.autenticacion import CUENTAS_DEMO, CuentaBloqueada, ErrorAutenticacion, cuentas_demo
from modulo6_seguridad.py.control_acceso import ACCIONES, RECURSOS, ROLES, ControlAcceso, matriz

from .comun import (
    ROJO,
    VERDE,
    Formulario,
    crear_tabla,
    escribir,
    grafico_barras,
    llenar_tabla,
    texto_desplazable,
)
from .comun import Pestana as _Base

BOLETA = "Boleta P001 | SO101 (4 cr) | BD202 (4 cr) | Total 8 creditos"


class PestanaSeguridad(_Base):
    titulo_pestana = "6. Seguridad y virtualización"

    def __init__(self, padre: tk.Misc, app: object) -> None:
        super().__init__(padre, app)
        self.panel.grid_remove()  # esta pestaña usa sub-pestañas con sus propios controles
        self.libro = ttk.Notebook(self.area)
        self.libro.grid(row=0, column=0, sticky="nsew")
        self.area.rowconfigure(0, weight=1)
        self._autenticacion()
        self._control_acceso()
        self._cifrado()
        self._virtualizacion()

    # ------------------------------------------------------------ autenticación
    def _autenticacion(self) -> None:
        hoja = ttk.Frame(self.libro, padding=10)
        self.libro.add(hoja, text="Autenticación")
        self.auth = cuentas_demo()
        self.form_login = Formulario(hoja)
        self.form_login.grid(row=0, column=0, sticky="nw")
        self.form_login.entrada("usuario", "Usuario", "alumno01")
        self.form_login.entrada("clave", "Contraseña", "Alumno#2026").configure(show="•")
        self.form_login.boton("Iniciar sesión", self.proteger(self.iniciar_sesion))
        self.form_login.boton("Desbloquear cuenta (admin)", self.proteger(self.desbloquear))
        self.form_login.entrada("nuevo", "Registrar usuario", "alumno02")
        self.form_login.entrada("nueva_clave", "Contraseña nueva", "Nueva#2026")
        self.form_login.opciones("rol", "Rol", list(ROLES))
        self.form_login.boton("Registrar", self.proteger(self.registrar))
        self.salida_login = ttk.Label(hoja, text="", font=("Segoe UI", 11))
        self.salida_login.grid(row=1, column=0, sticky="w", pady=8)
        ayuda = ttk.LabelFrame(hoja, text="Cuentas ficticias de la demostración", padding=8)
        ayuda.grid(row=0, column=1, sticky="nw", padx=20)
        for usuario, clave, rol in CUENTAS_DEMO:
            ttk.Label(ayuda, text=f"{usuario:<10}  {clave:<14}  {rol}", font=("Consolas", 10)).pack(anchor="w")
        ttk.Label(ayuda, text="Tres intentos fallidos bloquean la cuenta.\nLas contraseñas se guardan como\n"
                              "PBKDF2-HMAC-SHA256 con sal aleatoria.", justify="left").pack(anchor="w", pady=6)
        self.tabla_cuentas = crear_tabla(hoja, ("usuario", "rol", "sal (hex)", "hash PBKDF2 (hex)", "fallos",
                                                "bloqueada"), alto=6,
                                         anchos={"sal (hex)": 140, "hash PBKDF2 (hex)": 240})
        self.tabla_cuentas.marco.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.bitacora_auth = texto_desplazable(hoja, alto=8)
        self.bitacora_auth.marco.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=6)
        hoja.columnconfigure(1, weight=1)
        self._refrescar_cuentas()

    def _refrescar_cuentas(self) -> None:
        llenar_tabla(self.tabla_cuentas, [(c.usuario, c.rol, c.sal.hex()[:16] + "…", c.hash.hex()[:32] + "…",
                                           c.fallos, c.bloqueada) for c in self.auth.cuentas.values()],
                     ["malo" if c.bloqueada else "" for c in self.auth.cuentas.values()])
        escribir(self.bitacora_auth, "\n".join(f"{u}: {a}" for u, a in self.auth.bitacora))

    def iniciar_sesion(self) -> None:
        usuario = str(self.form_login.valor("usuario")).strip()
        try:
            sesion = self.auth.iniciar_sesion(usuario, str(self.form_login.valor("clave")))
            self.salida_login.configure(text=f"✔ Bienvenido {sesion.usuario} (rol {sesion.rol}). "
                                             f"Token de sesión {sesion.token[:12]}…", foreground=VERDE)
            self.avisar(f"Sesión iniciada: {usuario}")
        except CuentaBloqueada as error:
            self.salida_login.configure(text=f"⛔ {error}", foreground=ROJO)
            self.avisar(str(error), error=True)
        except ErrorAutenticacion as error:
            self.salida_login.configure(text=f"✖ {error}", foreground=ROJO)
            self.avisar(str(error), error=True)
        self._refrescar_cuentas()

    def desbloquear(self) -> None:
        usuario = str(self.form_login.valor("usuario")).strip()
        if usuario not in self.auth.cuentas:
            raise ValueError(f"no existe la cuenta {usuario}")
        self.auth.desbloquear(usuario)
        self.salida_login.configure(text=f"Cuenta {usuario} desbloqueada", foreground=VERDE)
        self._refrescar_cuentas()

    def registrar(self) -> None:
        try:
            cuenta = self.auth.registrar(str(self.form_login.valor("nuevo")).strip(),
                                         str(self.form_login.valor("nueva_clave")), str(self.form_login.valor("rol")))
            self.salida_login.configure(text=f"Usuario {cuenta.usuario} registrado con rol {cuenta.rol}",
                                        foreground=VERDE)
        except ErrorAutenticacion as error:
            self.salida_login.configure(text=f"✖ {error}", foreground=ROJO)
            self.avisar(str(error), error=True)
        self._refrescar_cuentas()

    # ------------------------------------------------------------ control de acceso
    def _control_acceso(self) -> None:
        hoja = ttk.Frame(self.libro, padding=10)
        self.libro.add(hoja, text="Control de acceso")
        self.acl = ControlAcceso()
        ttk.Label(hoja, text="Matriz de acceso por rol (r = leer, w = escribir, d = eliminar)",
                  font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        self.tabla_matriz = crear_tabla(hoja, ("rol", *RECURSOS), alto=4)
        self.tabla_matriz.marco.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        llenar_tabla(self.tabla_matriz, [tuple(f.values()) for f in matriz()])
        self.form_acl = Formulario(hoja)
        self.form_acl.grid(row=2, column=0, sticky="nw", pady=8)
        self.form_acl.entrada("usuario", "Usuario", "alumno01")
        self.form_acl.opciones("rol", "Rol", list(ROLES))
        self.form_acl.opciones("accion", "Acción", list(ACCIONES))
        self.form_acl.opciones("recurso", "Recurso", list(RECURSOS))
        self.form_acl.entrada("dueno", "Dueño del recurso", "alumno02")
        self.form_acl.boton("Solicitar acceso", self.proteger(self.autorizar))
        self.salida_acl = ttk.Label(hoja, text="", font=("Segoe UI", 11), wraplength=420)
        self.salida_acl.grid(row=2, column=1, sticky="nw", padx=20, pady=8)
        self.tabla_auditoria = crear_tabla(hoja, ("usuario", "rol", "acción", "recurso", "resultado", "motivo"), alto=8,
                                           anchos={"motivo": 280})
        self.tabla_auditoria.marco.grid(row=3, column=0, columnspan=2, sticky="nsew")
        hoja.columnconfigure(1, weight=1)

    def autorizar(self) -> None:
        d = self.acl.autorizar(str(self.form_acl.valor("usuario")).strip(), str(self.form_acl.valor("rol")),
                               str(self.form_acl.valor("accion")), str(self.form_acl.valor("recurso")),
                               str(self.form_acl.valor("dueno")).strip() or None)
        self.salida_acl.configure(text=("✔ PERMITIDO: " if d.permitido else "✖ DENEGADO: ") + d.motivo,
                                  foreground=VERDE if d.permitido else ROJO)
        llenar_tabla(self.tabla_auditoria, [(x.usuario, x.rol, x.accion, x.recurso,
                                             "permitido" if x.permitido else "denegado", x.motivo)
                                            for x in self.acl.auditoria],
                     ["bueno" if x.permitido else "malo" for x in self.acl.auditoria])
        self.avisar(f"Control de acceso: {'permitido' if d.permitido else 'denegado'}")

    # ------------------------------------------------------------ cifrado
    def _cifrado(self) -> None:
        hoja = ttk.Frame(self.libro, padding=10)
        self.libro.add(hoja, text="Cifrado")
        hoja.columnconfigure(0, weight=1)
        hoja.columnconfigure(1, weight=1)
        ttk.Label(hoja, text="Boleta en claro").grid(row=0, column=0, sticky="w")
        self.claro = tk.Text(hoja, height=4, wrap="word", font=("Consolas", 10))
        self.claro.insert("1.0", BOLETA)
        self.claro.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(hoja, text="Texto cifrado (Fernet, base64)").grid(row=0, column=1, sticky="w")
        self.cifrado_txt = tk.Text(hoja, height=4, wrap="char", font=("Consolas", 9))
        self.cifrado_txt.grid(row=1, column=1, sticky="nsew")
        botones = ttk.Frame(hoja)
        botones.grid(row=2, column=0, columnspan=2, sticky="ew", pady=6)
        for texto, accion in (("1. Generar clave", self.generar_clave), ("2. Cifrar", self.cifrar),
                              ("3. Descifrar", self.descifrar), ("Alterar 1 byte y descifrar", self.alterar),
                              ("Esquema híbrido RSA + firma", self.hibrido),
                              ("Cifrar un archivo…", self.cifrar_archivo)):
            ttk.Button(botones, text=texto, command=self.proteger(accion)).pack(side="left", padx=2)
        self.salida_cifrado = texto_desplazable(hoja, alto=14)
        self.salida_cifrado.marco.grid(row=3, column=0, columnspan=2, sticky="nsew")
        hoja.rowconfigure(3, weight=1)
        self.clave: bytes | None = None

    def _cripto(self):  # type: ignore[no-untyped-def]
        from modulo6_seguridad.py import cifrado
        return cifrado

    def _log(self, texto: str) -> None:
        self.salida_cifrado.configure(state="normal")
        self.salida_cifrado.insert("end", texto + "\n")
        self.salida_cifrado.see("end")
        self.salida_cifrado.configure(state="disabled")

    def generar_clave(self) -> None:
        self.clave = self._cripto().generar_clave_simetrica()
        self._log(f"Clave simétrica nueva (Fernet, 256 bits: 128 AES + 128 HMAC): {self.clave.decode()}")

    def cifrar(self) -> None:
        if self.clave is None:
            self.generar_clave()
        token = self._cripto().cifrar_simetrico(self.claro.get("1.0", "end").strip().encode(), self.clave)
        self.cifrado_txt.delete("1.0", "end")
        self.cifrado_txt.insert("1.0", token.decode())
        self._log(f"Cifrado: {len(token)} bytes. Sin la clave el texto es ilegible.")
        self.avisar("Boleta cifrada")

    def descifrar(self) -> None:
        if self.clave is None:
            raise ValueError("primero genere una clave y cifre la boleta")
        cripto = self._cripto()
        try:
            claro = cripto.descifrar_simetrico(self.cifrado_txt.get("1.0", "end").strip().encode(), self.clave)
            self._log(f"✔ Descifrado correcto: {claro.decode()}")
            self.avisar("Boleta descifrada correctamente")
        except cripto.ErrorCifrado as error:
            self._log(f"✖ {error}")
            self.avisar(str(error), error=True)

    def alterar(self) -> None:
        texto = self.cifrado_txt.get("1.0", "end").strip()
        if not texto:
            self.cifrar()
            texto = self.cifrado_txt.get("1.0", "end").strip()
        medio = len(texto) // 2
        alterado = texto[:medio] + ("A" if texto[medio] != "A" else "B") + texto[medio + 1:]
        self.cifrado_txt.delete("1.0", "end")
        self.cifrado_txt.insert("1.0", alterado)
        self._log(f"Se cambió el carácter {medio} del texto cifrado. Intentando descifrar…")
        cripto = self._cripto()
        try:
            cripto.descifrar_simetrico(alterado.encode(), self.clave)
            self._log("✖ La alteración NO se detectó")
            self.avisar("La alteración no se detectó", error=True)
        except cripto.ErrorCifrado:
            self._log("✔ Alteración detectada: el HMAC no coincide y Fernet rechaza el texto. "
                      "Nadie puede cambiar una boleta cifrada sin que se note.")
            self.avisar("Alteración detectada: el texto cifrado modificado fue rechazado")

    def hibrido(self) -> None:
        cripto = self._cripto()
        boleta = self.claro.get("1.0", "end").strip().encode()
        alumno, secretaria = cripto.generar_par_rsa(), cripto.generar_par_rsa()
        paquete = cripto.proteger(boleta, alumno.public_key(), secretaria)
        self._log("— Esquema híbrido —")
        self._log(f"1) Clave Fernet aleatoria cifrada con la clave pública RSA-2048 del alumno: "
                  f"{len(paquete.clave_cifrada)} bytes")
        self._log(f"2) Boleta cifrada con esa clave: {len(paquete.boleta_cifrada)} bytes")
        self._log(f"3) Firma RSA-PSS de la secretaría: {paquete.firma.hex()[:48]}…")
        claro, valida = cripto.abrir(paquete, alumno, secretaria.public_key())
        self._log(f"4) El alumno abre el paquete con su clave privada: «{claro.decode()}» · firma válida: {valida}")
        falsa = cripto.verificar(boleta.replace(b"8", b"9"), paquete.firma, secretaria.public_key())
        self._log(f"5) Si alguien cambia los créditos, la firma {'sigue válida (ERROR)' if falsa else 'ya no es válida'}")
        self.avisar("Esquema híbrido: confidencialidad con RSA + Fernet, integridad con firma digital")

    def cifrar_archivo(self) -> None:
        ruta = filedialog.askopenfilename(title="Archivo a cifrar")
        if not ruta:
            return
        if self.clave is None:
            self.generar_clave()
        cripto = self._cripto()
        destino = cripto.cifrar_archivo(ruta, self.clave)
        vuelta = cripto.descifrar_archivo(destino, self.clave, Path(ruta).with_name("descifrado_" + Path(ruta).name))
        self._log(f"Archivo cifrado en {destino} y descifrado en {vuelta}")

    # ------------------------------------------------------------ virtualización
    def _virtualizacion(self) -> None:
        hoja = ttk.Frame(self.libro, padding=10)
        self.libro.add(hoja, text="Virtualización")
        hoja.columnconfigure(1, weight=1)
        self.form_v = Formulario(hoja)
        self.form_v.grid(row=0, column=0, sticky="nw")
        self.form_v.numero("instancias", "Instancias del simulador", 20, 1, 500)
        self.form_v.numero("ram", "RAM del servidor (MB)", 16384, 1024, 262144)
        self.form_v.numero("app", "RAM de la app (MB)", 120, 10, 4096)
        self.form_v.boton("Comparar VM y contenedores", self.proteger(self.comparar_virtualizacion))
        ttk.Label(hoja, text="Los costes por instancia son valores de referencia\nilustrativos, no mediciones.",
                  justify="left", foreground="#666").grid(row=1, column=0, sticky="nw")
        self.tabla_v = crear_tabla(hoja, ("tecnología", "caben", "RAM usada MB", "disco MB", "arranque s",
                                          "CPU útil %"), alto=2)
        self.tabla_v.marco.grid(row=0, column=1, sticky="new", padx=10)
        self.canvas_v = tk.Canvas(hoja, height=220, background="white", highlightthickness=0)
        self.canvas_v.grid(row=1, column=1, sticky="nsew", padx=10, pady=6)
        self.tabla_conceptual = crear_tabla(hoja, ("aspecto", "máquina virtual", "contenedor"), alto=7,
                                            anchos={"aspecto": 150, "máquina virtual": 330, "contenedor": 330})
        self.tabla_conceptual.marco.grid(row=2, column=0, columnspan=2, sticky="ew", pady=6)
        llenar_tabla(self.tabla_conceptual, virtualizacion.TABLA_CONCEPTUAL)

    def comparar_virtualizacion(self) -> None:
        r = virtualizacion.comparar(self.form_v.entero("instancias", "instancias", 1),
                                    ram_app_mb=self.form_v.entero("app", "RAM de la app", 1),
                                    ram_servidor_mb=self.form_v.entero("ram", "RAM del servidor", 1))
        self.resultados_v = r
        llenar_tabla(self.tabla_v, [(virtualizacion.PERFILES[t].nombre, x.instancias_que_caben, x.ram_total_mb,
                                     x.disco_total_mb, x.arranque_total_s, x.cpu_util_pct) for t, x in r.items()])
        grafico_barras(self.canvas_v, ["instancias que caben", "arranque total (s)"],
                       {"VM": [r["maquina_virtual"].instancias_que_caben, r["maquina_virtual"].arranque_total_s],
                        "contenedor": [r["contenedor"].instancias_que_caben, r["contenedor"].arranque_total_s]},
                       "Despliegue del simulador en un servidor", formato="{:.0f}")
        self.avisar(f"Caben {r['contenedor'].instancias_que_caben} contenedores frente a "
                    f"{r['maquina_virtual'].instancias_que_caben} VMs")
