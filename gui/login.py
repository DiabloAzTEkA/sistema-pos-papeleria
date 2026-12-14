"""Pantalla de inicio de sesión minimalista en Tkinter nativo."""
import tkinter as tk

from PIL import Image, ImageTk

import database.crud_usuarios as usuarios
from database.seguridad import sesion
from gui import tema
from gui.componentes import BotonPlano, EntradaModerna, centrar_ventana
from rutas import ruta_recurso


class VentanaLogin:
    def __init__(self):
        self.ventana = tk.Tk()
        self.ventana.title("Pape POS — Inicio de Sesión")
        self.ventana.resizable(False, False)
        self.ventana.configure(bg=tema.FONDO)
        self._establecer_icono()
        centrar_ventana(self.ventana, 410, 500)

        tarjeta = tk.Frame(
            self.ventana,
            bg=tema.PANEL,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        tarjeta.pack(fill="both", expand=True, padx=22, pady=22)

        # Franja superior sutil (3px)
        tk.Frame(tarjeta, bg=tema.PRIMARIO, height=3).pack(fill="x")

        # Logotipo o título
        self._logo = None
        try:
            img = Image.open(ruta_recurso("assets/logopape.png"))
            ancho = 150
            alto = max(1, int(img.height * ancho / img.width))
            img = img.resize((ancho, min(alto, 82)), Image.Resampling.LANCZOS)
            self._logo = ImageTk.PhotoImage(img)
            marco_logo = tk.Frame(tarjeta, bg="#ffffff", padx=12, pady=7)
            marco_logo.pack(pady=(24, 10))
            tk.Label(marco_logo, image=self._logo, bg="#ffffff").pack()
        except Exception:
            tk.Label(
                tarjeta, text="PAPE POS", font=tema.fuente(20, True), fg=tema.TEXTO, bg=tema.PANEL
            ).pack(pady=(28, 6))

        tk.Label(
            tarjeta,
            text="Iniciar Sesión",
            font=tema.fuente(15, True),
            fg=tema.TEXTO,
            bg=tema.PANEL,
        ).pack()
        tk.Label(
            tarjeta,
            text="Sistema de Punto de Venta e Inventario",
            font=tema.fuente(9),
            fg=tema.TEXTO_SUAVE,
            bg=tema.PANEL,
        ).pack(pady=(2, 18))

        form = tk.Frame(tarjeta, bg=tema.PANEL)
        form.pack(fill="x", padx=32)

        tk.Label(
            form,
            text="Usuario",
            font=tema.fuente(9, True),
            fg=tema.TEXTO_SECUNDARIO,
            bg=tema.PANEL,
            anchor="w",
        ).pack(fill="x", pady=(0, 3))
        self.entrada_usuario = EntradaModerna(form, placeholder="Ingresa tu usuario", pady=7)
        self.entrada_usuario.pack(fill="x", pady=(0, 12))

        tk.Label(
            form,
            text="Contraseña",
            font=tema.fuente(9, True),
            fg=tema.TEXTO_SECUNDARIO,
            bg=tema.PANEL,
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

        fila_pass = tk.Frame(form, bg=tema.PANEL)
        fila_pass.pack(fill="x")
        self.entrada_password = EntradaModerna(
            fila_pass, placeholder="Ingresa tu contraseña", show="•", pady=7
        )
        self.entrada_password.pack(side="left", fill="x", expand=True)

        self.pass_visible = False
        self.boton_ver_pass = BotonPlano(
            fila_pass,
            text="Ver",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            fg=tema.TEXTO_SECUNDARIO,
            font=tema.fuente(9, True),
            padx=10,
            pady=7,
            command=self.alternar_password,
        )
        self.boton_ver_pass.pack(side="left", padx=(6, 0))

        self.etiqueta_mensaje = tk.Label(
            form,
            text="",
            font=tema.fuente(9, True),
            fg=tema.PELIGRO,
            bg=tema.PANEL,
            wraplength=290,
            height=2,
        )
        self.etiqueta_mensaje.pack(fill="x", pady=(8, 4))

        self.boton_login = BotonPlano(
            form,
            text="Entrar al sistema",
            bg=tema.PRIMARIO,
            hover=tema.PRIMARIO_HOVER,
            fg="#ffffff",
            font=tema.fuente(11, True),
            pady=9,
            command=self.verificar_credenciales,
        )
        self.boton_login.pack(fill="x", pady=(2, 16))

        tk.Frame(tarjeta, bg=tema.BORDE, height=1).pack(fill="x", padx=32, pady=(4, 10))
        tk.Label(
            tarjeta,
            text="Pape POS v3.0  ·  Edición Ligera Portable",
            font=tema.fuente(8),
            fg=tema.TEXTO_SUAVE,
            bg=tema.PANEL,
        ).pack(pady=(0, 12))

        self.entrada_usuario.bind_input("<Return>", lambda _e: self.entrada_password.focus_input())
        self.entrada_password.bind_input("<Return>", lambda _e: self.verificar_credenciales())
        self.ventana.after(60, self.entrada_usuario.focus_input)

    def _establecer_icono(self):
        try:
            self.ventana.iconbitmap(ruta_recurso("assets/logopape.ico"))
        except Exception:
            pass

    def verificar_credenciales(self, _event=None):
        user = self.entrada_usuario.get().strip()
        password = self.entrada_password.get()

        if not user or not password:
            self.etiqueta_mensaje.configure(text="Ingresa usuario y contraseña.")
            return

        self.boton_login.set_estado("disabled")
        self.boton_login.configure(text="Verificando...")
        self.etiqueta_mensaje.configure(text="")
        self.ventana.update_idletasks()
        try:
            usuario_valido, mensaje_err = usuarios.verificar_login_detallado(user, password)
        except Exception:
            self.etiqueta_mensaje.configure(text="Error al consultar la base de datos.")
            self.boton_login.configure(text="Entrar al sistema")
            self.boton_login.set_estado("normal")
            raise

        if usuario_valido:
            sesion.iniciar(usuario_valido)
            self.ventana.destroy()
            from gui.menu_principal import MenuPrincipal

            MenuPrincipal(usuario_valido).ejecutar()
        else:
            self.etiqueta_mensaje.configure(text=mensaje_err)
            self.entrada_password.clear()
            self.entrada_password.focus_input()
            self.boton_login.configure(text="Entrar al sistema")
            self.boton_login.set_estado("normal")

    def alternar_password(self):
        self.pass_visible = not self.pass_visible
        self.entrada_password.set_show("" if self.pass_visible else "•")
        self.boton_ver_pass.configure(text="Ocultar" if self.pass_visible else "Ver")

    def ejecutar(self):
        self.ventana.mainloop()
