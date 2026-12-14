"""Ventana principal ultra-ligera en Tkinter nativo: cambio instantáneo, cero lag, cero texto negro."""
from datetime import datetime
import logging
import tkinter as tk
from tkinter import messagebox

from database.conexion import version_bd
import database.crud_graficas as crud_graficas
import database.crud_usuarios as crud_usuarios
from database.seguridad import sesion
from gui import tema
from gui.componentes import BotonPlano, EntradaModerna, TarjetaKPI, centrar_ventana, mostrar_toast
from rutas import ruta_recurso

log = logging.getLogger(__name__)

TODOS = ("administrador", "encargado", "cajero")
GESTION = ("administrador", "encargado")
SOLO_ADMIN = ("administrador",)

_DIAS_ES = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
_MESES_ES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def _saludo_actual() -> str:
    hora = datetime.now().hour
    if hora < 12:
        return "Buenos días"
    if hora < 19:
        return "Buenas tardes"
    return "Buenas noches"


class MenuPrincipal:
    def __init__(self, datos_usuario):
        self.usuario_actual = datos_usuario
        sesion.iniciar(datos_usuario)
        self.rol = (self.usuario_actual.rol or "").lower()

        self.botones_nav: dict[str, BotonPlano] = {}
        self._vistas_cache: dict[str, tuple[tk.Frame, object]] = {}
        self._vistas_version: dict[str, int] = {}
        self._vista_actual: str | None = None
        self._navegando = False
        self._after_reloj = None
        self._home_kpis: dict[str, TarjetaKPI] = {}
        self._usa_clave_default: bool = crud_usuarios.usa_password_por_defecto(
            self.usuario_actual.id_usuario
        )

        self.ventana = tk.Tk()
        self.ventana.title("Pape POS — Gestión y Punto de Venta")
        self.ventana.configure(bg=tema.FONDO)
        self.ventana.minsize(1040, 640)
        try:
            self.ventana.iconbitmap(ruta_recurso("assets/logopape.ico"))
        except Exception:
            pass
        centrar_ventana(self.ventana, 1280, 740)
        try:
            self.ventana.state("zoomed")
        except Exception:
            pass
        tema.aplicar_barra_titulo_oscura(self.ventana)
        self.ventana.after(40, lambda: tema.aplicar_barra_titulo_oscura(self.ventana))
        self.ventana.protocol("WM_DELETE_WINDOW", self.salir_programa)

        tema.aplicar_estilos_globales(self.ventana, forzar=True)

        self.ventana.grid_rowconfigure(0, weight=1)
        self.ventana.grid_columnconfigure(1, weight=1)

        self._construir_sidebar()

        # Área principal con borde 1px minimalista
        self.frame_contenido = tk.Frame(
            self.ventana,
            bg=tema.PANEL,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        self.frame_contenido.grid(row=0, column=1, padx=12, pady=12, sticky="nsew")
        self.frame_contenido.grid_rowconfigure(0, weight=1)
        self.frame_contenido.grid_columnconfigure(0, weight=1)

        self.ir_a("home")
        self._actualizar_reloj()

    # --- SIDEBAR MINIMALISTA ---
    def _construir_sidebar(self):
        sidebar = tk.Frame(self.ventana, bg=tema.SIDEBAR, width=236)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)

        # Borde derecho 1px
        tk.Frame(self.ventana, bg=tema.BORDE, width=1).place(x=236, y=0, relheight=1)

        # Marca
        marca = tk.Frame(sidebar, bg=tema.SIDEBAR)
        marca.grid(row=0, column=0, padx=16, pady=(16, 10), sticky="ew")
        tk.Label(
            marca, text="PAPE POS", font=tema.fuente(15, True), fg=tema.TEXTO, bg=tema.SIDEBAR, anchor="w"
        ).pack(fill="x")
        tk.Label(
            marca, text="Punto de Venta · SQLite", font=tema.fuente(8), fg=tema.TEXTO_SUAVE, bg=tema.SIDEBAR, anchor="w"
        ).pack(fill="x")

        # Tarjeta compacta de usuario
        tarjeta = tk.Frame(
            sidebar,
            bg=tema.TARJETA,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        tarjeta.grid(row=1, column=0, padx=14, pady=(0, 10), sticky="ew")
        tk.Label(
            tarjeta,
            text=self.usuario_actual.nombre_completo,
            font=tema.fuente(9, True),
            fg=tema.TEXTO,
            bg=tema.TARJETA,
            anchor="w",
            wraplength=190,
            justify="left",
        ).pack(fill="x", padx=10, pady=(8, 1))
        tk.Label(
            tarjeta,
            text=f"● {self.usuario_actual.rol.capitalize()}",
            font=tema.fuente(8),
            fg=tema.EXITO,
            bg=tema.TARJETA,
            anchor="w",
        ).pack(fill="x", padx=10, pady=(0, 6))

        BotonPlano(
            tarjeta,
            text="Cambiar contraseña",
            bg=tema.INPUT_BG,
            hover=tema.SECUNDARIO,
            fg=tema.TEXTO_SECUNDARIO,
            font=tema.fuente(8, True),
            pady=4,
            command=self.abrir_modal_cambiar_password,
        ).pack(fill="x", padx=8, pady=(0, 8))

        # Navegación por secciones
        nav = tk.Frame(sidebar, bg=tema.SIDEBAR)
        nav.grid(row=2, column=0, padx=10, sticky="nsew")
        sidebar.grid_rowconfigure(2, weight=1)

        secciones = [
            (
                "GENERAL",
                [
                    ("home", "Inicio", TODOS),
                    ("ventas", "Punto de Venta", TODOS),
                    ("clientes", "Clientes", TODOS),
                ],
            ),
            (
                "GESTIÓN",
                [
                    ("inventario", "Inventario", GESTION),
                    ("promos", "Ofertas y Descuentos", GESTION),
                    ("gastos", "Gastos Operativos", GESTION),
                    ("mermas", "Mermas y Ajustes", GESTION),
                    ("proveedores", "Proveedores", GESTION),
                ],
            ),
            (
                "ADMINISTRACIÓN",
                [
                    ("dashboard", "Dashboard Analítico", SOLO_ADMIN),
                    ("usuarios", "Gestión de Personal", SOLO_ADMIN),
                ],
            ),
        ]

        for titulo_sec, items in secciones:
            visibles = [item for item in items if self.rol in item[2]]
            if not visibles:
                continue
            tk.Label(
                nav,
                text=titulo_sec,
                font=tema.fuente(8, True),
                fg=tema.TEXTO_SUAVE,
                bg=tema.SIDEBAR,
                anchor="w",
            ).pack(fill="x", padx=8, pady=(10, 3))

            for clave, texto, _ in visibles:
                btn = BotonPlano(
                    nav,
                    text=f"  {texto}",
                    bg=tema.SIDEBAR,
                    hover=tema.TARJETA,
                    fg=tema.TEXTO_SECUNDARIO,
                    font=tema.fuente(10, False),
                    anchor="w",
                    padx=8,
                    pady=6,
                    command=lambda k=clave: self.ir_a(k),
                )
                btn.pack(fill="x", padx=2, pady=1)
                self.botones_nav[clave] = btn

        # Pie del sidebar
        tk.Frame(sidebar, bg=tema.BORDE, height=1).grid(row=3, column=0, padx=14, pady=(6, 6), sticky="ew")

        self.lbl_reloj = tk.Label(
            sidebar, text="", font=tema.fuente(8), fg=tema.TEXTO_SUAVE, bg=tema.SIDEBAR
        )
        self.lbl_reloj.grid(row=4, column=0, padx=14, pady=(0, 6))

        pie = tk.Frame(sidebar, bg=tema.SIDEBAR)
        pie.grid(row=5, column=0, padx=14, pady=(0, 14), sticky="ew")
        pie.grid_columnconfigure((0, 1), weight=1)

        BotonPlano(
            pie,
            text="Cerrar sesión",
            bg=tema.SECUNDARIO,
            hover=tema.AVISO_HOVER,
            fg=tema.TEXTO,
            font=tema.fuente(9, True),
            pady=6,
            command=self.cerrar_sesion,
        ).grid(row=0, column=0, padx=(0, 4), sticky="ew")

        BotonPlano(
            pie,
            text="Salir",
            bg=tema.PELIGRO_FONDO,
            hover=tema.PELIGRO_HOVER,
            fg="#fca5a5",
            font=tema.fuente(9, True),
            border_color=tema.PELIGRO,
            pady=6,
            command=self.salir_programa,
        ).grid(row=0, column=1, padx=(4, 0), sticky="ew")

    def _actualizar_reloj(self):
        if not self.ventana.winfo_exists():
            return
        self.lbl_reloj.configure(text=datetime.now().strftime("%d/%m/%Y  ·  %H:%M:%S"))
        self._after_reloj = self.ventana.after(1000, self._actualizar_reloj)

    def _detener_reloj(self):
        if self._after_reloj is not None:
            try:
                self.ventana.after_cancel(self._after_reloj)
            except Exception:
                pass
            self._after_reloj = None

    # --- NAVEGACIÓN INSTANTÁNEA (CERO GHOSTING, CERO TEXTO NEGRO) ---
    def _marcar_activo(self, clave_activa: str):
        for clave, btn in self.botones_nav.items():
            if clave == clave_activa:
                btn.set_colores(
                    bg=tema.PRIMARIO,
                    hover=tema.PRIMARIO_HOVER,
                    fg="#ffffff",
                    font=tema.fuente(10, True),
                )
            else:
                btn.set_colores(
                    bg=tema.SIDEBAR,
                    hover=tema.TARJETA,
                    fg=tema.TEXTO_SECUNDARIO,
                    font=tema.fuente(10, False),
                )

    def _desactivar_atajos_pos(self):
        for atajo in ("<F12>", "<F2>"):
            try:
                self.ventana.unbind(atajo)
            except Exception:
                pass

    def ir_a(self, clave: str):
        if self._navegando or clave == self._vista_actual or clave not in self.botones_nav:
            return
        self._navegando = True
        try:
            self._marcar_activo(clave)
            self._desactivar_atajos_pos()

            if self._vista_actual and self._vista_actual in self._vistas_cache:
                self._vistas_cache[self._vista_actual][0].grid_remove()

            ver_actual = version_bd()
            if clave not in self._vistas_cache:
                contenedor = tk.Frame(self.frame_contenido, bg=tema.PANEL)
                instancia = self._construir_modulo(clave, contenedor)
                self._vistas_cache[clave] = (contenedor, instancia)
                self._vistas_version[clave] = version_bd()
                contenedor.grid(row=0, column=0, sticky="nsew")
            else:
                contenedor, instancia = self._vistas_cache[clave]
                if self._vistas_version.get(clave) != ver_actual:
                    if instancia is not None and hasattr(instancia, "refrescar"):
                        instancia.refrescar()
                    elif clave == "home":
                        self._refrescar_home()
                    self._vistas_version[clave] = version_bd()
                elif clave == "ventas" and instancia is not None:
                    instancia.refrescar()
                contenedor.grid(row=0, column=0, sticky="nsew")

            if clave == "ventas":
                inst_pos = self._vistas_cache["ventas"][1]
                if hasattr(inst_pos, "activar_atajos"):
                    inst_pos.activar_atajos()

            self._vista_actual = clave
        except Exception:
            log.exception("Error al abrir el módulo '%s'", clave)
            mostrar_toast(self.ventana, "No se pudo cargar este módulo. Revisa logs/pape.log.", "error")
        finally:
            self._navegando = False

    def _construir_modulo(self, clave: str, padre: tk.Frame):
        if clave == "home":
            self._construir_home(padre)
            return None
        if clave == "ventas":
            from gui.pantalla_ventas import PantallaVentas

            return PantallaVentas(padre, self.usuario_actual)
        if clave == "clientes":
            from gui.pantalla_clientes import PantallaClientes

            return PantallaClientes(padre)
        if clave == "inventario":
            from gui.pantalla_inventario import PantallaInventario

            return PantallaInventario(padre)
        if clave == "gastos":
            from gui.pantalla_gastos import PantallaGastos

            return PantallaGastos(padre, self.usuario_actual)
        if clave == "mermas":
            from gui.pantalla_mermas import PantallaMermas

            return PantallaMermas(padre, self.usuario_actual)
        if clave == "promos":
            from gui.pantalla_promociones import PantallaPromociones

            return PantallaPromociones(padre)
        if clave == "proveedores":
            from gui.pantalla_proveedores import PantallaProveedores

            return PantallaProveedores(padre)
        if clave == "usuarios":
            from gui.pantalla_usuarios import PantallaUsuarios

            return PantallaUsuarios(padre)
        if clave == "dashboard":
            from gui.pantalla_dashboard import PantallaDashboard

            return PantallaDashboard(padre)
        raise ValueError(f"Módulo desconocido: {clave}")

    # --- INICIO LIGERO ---
    def _construir_home(self, padre: tk.Frame):
        cuerpo = tk.Frame(padre, bg=tema.PANEL)
        cuerpo.pack(fill="both", expand=True, padx=22, pady=18)

        self._zona_alerta_sec = tk.Frame(cuerpo, bg=tema.PANEL)
        self._zona_alerta_sec.pack(fill="x")

        ahora = datetime.now()
        fecha_larga = (
            f"{_DIAS_ES[ahora.weekday()]}, {ahora.day} de {_MESES_ES[ahora.month - 1]} de {ahora.year}"
        )

        # Cabecera limpia
        banner = tk.Frame(
            cuerpo, bg=tema.TARJETA, highlightthickness=1, highlightbackground=tema.BORDE
        )
        banner.pack(fill="x", pady=(0, 14))

        izq = tk.Frame(banner, bg=tema.TARJETA)
        izq.pack(side="left", padx=18, pady=16)
        tk.Label(
            izq,
            text=f"{_saludo_actual()}, {self.usuario_actual.nombre_completo}",
            font=tema.fuente(17, True),
            fg=tema.TEXTO,
            bg=tema.TARJETA,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            izq,
            text=f"{fecha_larga}  ·  Rol: {self.usuario_actual.rol.capitalize()}",
            font=tema.fuente(9),
            fg=tema.TEXTO_SUAVE,
            bg=tema.TARJETA,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        BotonPlano(
            banner,
            text="Abrir Punto de Venta →",
            bg=tema.EXITO,
            hover=tema.EXITO_HOVER,
            fg="#ffffff",
            font=tema.fuente(10, True),
            padx=18,
            pady=10,
            command=lambda: self.ir_a("ventas"),
        ).pack(side="right", padx=18, pady=16)

        # KPIs
        grid_kpis = tk.Frame(cuerpo, bg=tema.PANEL)
        grid_kpis.pack(fill="x", pady=(0, 16))
        grid_kpis.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._home_kpis["hoy"] = TarjetaKPI(grid_kpis, "Ventas de Hoy", "$0.00", tema.EXITO)
        self._home_kpis["hoy"].grid(row=0, column=0, padx=(0, 8), sticky="nsew")

        self._home_kpis["mes"] = TarjetaKPI(grid_kpis, "Ingresos del Mes", "$0.00", tema.PRIMARIO)
        self._home_kpis["mes"].grid(row=0, column=1, padx=4, sticky="nsew")

        self._home_kpis["stock"] = TarjetaKPI(grid_kpis, "Alertas de Stock", "0", tema.EXITO)
        self._home_kpis["stock"].grid(row=0, column=2, padx=4, sticky="nsew")

        self._home_kpis["promos"] = TarjetaKPI(grid_kpis, "Ofertas Vigentes", "0", tema.ACENTO)
        self._home_kpis["promos"].grid(row=0, column=3, padx=(8, 0), sticky="nsew")

        tk.Label(
            cuerpo,
            text="Accesos Rápidos",
            font=tema.fuente(11, True),
            fg=tema.TEXTO,
            bg=tema.PANEL,
            anchor="w",
        ).pack(fill="x", pady=(2, 8))

        accesos = [
            ("ventas", "Punto de Venta", "Cobro rápido, promociones y tickets PDF", tema.EXITO, TODOS),
            ("inventario", "Inventario", "Productos, servicios, precios y stock", tema.PRIMARIO, GESTION),
            ("clientes", "Clientes", "Directorio y datos fiscales (RFC)", tema.ACENTO, TODOS),
            ("dashboard", "Dashboard Analítico", "Ingresos, gastos, margen neto y top 5", "#8b5cf6", SOLO_ADMIN),
            ("promos", "Ofertas y Descuentos", "Descuentos automáticos por vigencia", tema.AVISO, GESTION),
            ("gastos", "Gastos Operativos", "Registro de egresos y pagos de caja", tema.PELIGRO, GESTION),
            ("proveedores", "Proveedores", "Directorio de distribuidores", "#14b8a6", GESTION),
            ("mermas", "Mermas y Ajustes", "Ajustes de stock con trazabilidad", "#f97316", GESTION),
        ]
        visibles = [a for a in accesos if self.rol in a[4]]

        rejilla = tk.Frame(cuerpo, bg=tema.PANEL)
        rejilla.pack(fill="x")
        rejilla.grid_columnconfigure((0, 1, 2, 3), weight=1)

        for idx, (clave, titulo, desc, color, _) in enumerate(visibles):
            card = tk.Frame(
                rejilla,
                bg=tema.TARJETA,
                highlightthickness=1,
                highlightbackground=tema.BORDE,
            )
            card.grid(row=idx // 4, column=idx % 4, padx=5, pady=5, sticky="nsew")
            tk.Frame(card, bg=color, height=3).pack(fill="x")
            tk.Label(
                card, text=titulo, font=tema.fuente(11, True), fg=tema.TEXTO, bg=tema.TARJETA, anchor="w"
            ).pack(fill="x", padx=12, pady=(10, 2))
            tk.Label(
                card,
                text=desc,
                font=tema.fuente(8),
                fg=tema.TEXTO_SUAVE,
                bg=tema.TARJETA,
                anchor="w",
                justify="left",
                wraplength=220,
            ).pack(fill="x", padx=12, pady=(0, 10))
            BotonPlano(
                card,
                text="Abrir →",
                bg=tema.SECUNDARIO,
                hover=color,
                fg=tema.TEXTO,
                font=tema.fuente(9, True),
                pady=5,
                command=lambda k=clave: self.ir_a(k),
            ).pack(fill="x", padx=12, pady=(0, 12))

        self._refrescar_home()

    def _refrescar_home(self):
        resumen = crud_graficas.obtener_resumen_completo()
        self._home_kpis["hoy"].actualizar(
            f"${resumen['ventas_hoy']:,.2f}",
            f"{resumen['tickets_hoy']} ticket(s) hoy",
            tema.EXITO,
        )
        self._home_kpis["mes"].actualizar(
            f"${resumen['ventas_mes']:,.2f}",
            f"Ticket prom: ${resumen['ticket_promedio']:,.2f}",
            tema.PRIMARIO,
        )
        color_stock = tema.PELIGRO if resumen["stock_bajo"] > 0 else tema.EXITO
        sub_stock = "Requieren reposición" if resumen["stock_bajo"] > 0 else "Inventario saludable"
        self._home_kpis["stock"].actualizar(f"{resumen['stock_bajo']:,}", sub_stock, color_stock)
        self._home_kpis["promos"].actualizar(
            f"{resumen['promos_activas']:,}", "Descuentos activos hoy", tema.ACENTO
        )

        for w in self._zona_alerta_sec.winfo_children():
            w.destroy()
        if self._usa_clave_default:
            alerta = tk.Frame(
                self._zona_alerta_sec,
                bg=tema.AVISO_FONDO,
                highlightthickness=1,
                highlightbackground=tema.AVISO,
            )
            alerta.pack(fill="x", pady=(0, 12))
            tk.Label(
                alerta,
                text="Seguridad: Estás usando la contraseña inicial ('admin'). Cámbiala para proteger el sistema.",
                font=tema.fuente(9, True),
                fg="#fcd34d",
                bg=tema.AVISO_FONDO,
            ).pack(side="left", padx=14, pady=9)
            BotonPlano(
                alerta,
                text="Cambiar ahora",
                bg=tema.AVISO,
                hover=tema.AVISO_HOVER,
                fg="#0f172a",
                font=tema.fuente(9, True),
                padx=12,
                pady=4,
                command=self.abrir_modal_cambiar_password,
            ).pack(side="right", padx=12, pady=6)

    # --- CAMBIO DE CONTRASEÑA ---
    def abrir_modal_cambiar_password(self):
        modal = tk.Toplevel(self.ventana)
        modal.title("Cambiar Contraseña")
        modal.configure(bg=tema.FONDO)
        modal.resizable(False, False)
        modal.transient(self.ventana)
        centrar_ventana(modal, 390, 330)

        card = tk.Frame(
            modal, bg=tema.PANEL, highlightthickness=1, highlightbackground=tema.BORDE
        )
        card.pack(fill="both", expand=True, padx=14, pady=14)

        tk.Label(
            card, text="Actualizar Contraseña", font=tema.fuente(13, True), fg=tema.TEXTO, bg=tema.PANEL
        ).pack(pady=(14, 10))

        def _campo(etiqueta):
            tk.Label(
                card, text=etiqueta, font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.PANEL, anchor="w"
            ).pack(fill="x", padx=20, pady=(4, 2))
            e = EntradaModerna(card, show="•", pady=5)
            e.pack(fill="x", padx=20, pady=(0, 4))
            return e

        e_actual = _campo("Contraseña actual")
        e_nueva = _campo("Nueva contraseña (mín. 6 caracteres)")
        e_conf = _campo("Confirmar nueva contraseña")

        def _guardar():
            actual = e_actual.get()
            nueva = e_nueva.get()
            if nueva != e_conf.get():
                messagebox.showwarning("Aviso", "Las contraseñas nuevas no coinciden.", parent=modal)
                return
            ok, msj = crud_usuarios.cambiar_password_propia(
                self.usuario_actual.id_usuario, actual, nueva
            )
            if ok:
                self._usa_clave_default = False
                modal.destroy()
                mostrar_toast(self.ventana, msj, "exito")
                if self._vista_actual == "home":
                    self._refrescar_home()
            else:
                messagebox.showerror("Error", msj, parent=modal)

        BotonPlano(
            card,
            text="Guardar contraseña",
            bg=tema.EXITO,
            hover=tema.EXITO_HOVER,
            pady=8,
            command=_guardar,
        ).pack(fill="x", padx=20, pady=(12, 8))

        modal.bind("<Escape>", lambda _e: modal.destroy())
        modal.after(40, e_actual.focus_input)
        modal.after(40, modal.grab_set)

    # --- SALIDA ---
    def cerrar_sesion(self):
        if not messagebox.askyesno("Cerrar sesión", "¿Deseas cerrar tu sesión actual?"):
            return
        self._detener_reloj()
        sesion.cerrar()
        self.ventana.destroy()
        from gui.login import VentanaLogin

        VentanaLogin().ejecutar()

    def salir_programa(self):
        if not messagebox.askyesno("Salir", "¿Seguro que deseas salir del programa?"):
            return
        self._detener_reloj()
        sesion.cerrar()
        log.info("Sistema cerrado correctamente.")
        self.ventana.destroy()

    def ejecutar(self):
        self.ventana.mainloop()
