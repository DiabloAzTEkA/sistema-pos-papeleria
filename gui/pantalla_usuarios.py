"""Pantalla de administración de personal y roles nativa y ligera."""
import tkinter as tk
from tkinter import messagebox, ttk

import database.crud_usuarios as crud_usuarios
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    TablaModerna,
    TarjetaFormulario,
    mostrar_toast,
)


class PantallaUsuarios:
    def __init__(self, frame_padre):
        self.id_seleccionado: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Gestión de Personal",
            subtitulo="Cuentas de usuario, contraseñas cifradas (PBKDF2) y permisos por rol",
            color_acento="#6366f1",
        ).pack(fill="x", pady=(0, 12))

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Datos del Usuario",
            subtitulo="El rol define los módulos accesibles",
            ancho=310,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Nombre Completo *")
        self.entrada_nombre = form.entrada("Ej: Ana López García")

        form.etiqueta("Nombre de Usuario (Login) *")
        self.entrada_username = form.entrada("Ej: alopez")

        form.etiqueta("Contraseña *")
        self.entrada_pass = form.entrada("Mínimo 6 caracteres", show="•")

        form.etiqueta("Rol de Acceso")
        self._var_rol = tk.StringVar(value="Cajero")
        self.combo_rol = ttk.Combobox(
            form.cuerpo,
            textvariable=self._var_rol,
            values=("Administrador", "Encargado", "Cajero"),
            state="readonly",
            style="Pape.TCombobox",
            font=tema.fuente(10),
        )
        self.combo_rol.pack(fill="x", pady=(0, 8))

        btns = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        btns.pack(fill="x", pady=(10, 0))
        btns.grid_columnconfigure((0, 1), weight=1)

        self.boton_guardar = BotonPlano(btns, text="Registrar", bg=tema.EXITO, hover=tema.EXITO_HOVER, pady=7, command=self.registrar_usuario)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_limpiar = BotonPlano(btns, text="Limpiar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, pady=7, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.boton_actualizar = BotonPlano(btns, text="Actualizar", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, state="disabled", pady=7, command=self.modificar_usuario)
        self.boton_actualizar.grid(row=1, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_eliminar = BotonPlano(btns, text="Dar de Baja", bg=tema.PELIGRO, hover=tema.PELIGRO_HOVER, state="disabled", pady=7, command=self.borrar_usuario)
        self.boton_eliminar.grid(row=1, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 60, "center"),
                ("nombre", "Nombre Completo", 280, "w"),
                ("usuario", "Usuario (Login)", 170, "center"),
                ("rol", "Rol", 140, "center"),
            ],
            placeholder_busqueda="Buscar por nombre, usuario o rol...",
            tam_pagina=25,
            nombre_export="personal_pape",
            on_seleccion=self.seleccionar_usuario,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_datos()

    def refrescar(self):
        self.cargar_datos()

    def cargar_datos(self):
        usuarios = crud_usuarios.obtener_usuarios()
        filas = [(u.id_usuario, u.nombre_completo, u.username, u.rol) for u in usuarios]
        self.tabla.cargar_datos(
            filas,
            metas=usuarios,
            tags_fn=lambda _v, u: "info" if (u.rol or "").lower() == "administrador" else None,
        )

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        self.entrada_nombre.clear()
        self.entrada_username.clear()
        self.entrada_pass.clear()
        self.entrada_pass.set_placeholder("Mínimo 6 caracteres")
        self.combo_rol.configure(state="readonly")
        self._var_rol.set("Cajero")
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_actualizar.set_estado("disabled")
        self.boton_eliminar.set_estado("disabled")

    def seleccionar_usuario(self, _valores, usuario):
        if usuario is None:
            return
        self.id_seleccionado = int(usuario.id_usuario)
        self.entrada_nombre.set(usuario.nombre_completo)
        self.entrada_username.set(usuario.username)
        self._var_rol.set(usuario.rol)
        self.combo_rol.configure(state="disabled" if self.id_seleccionado == 1 else "readonly")

        self.entrada_pass.clear()
        self.entrada_pass.set_placeholder("Nueva contraseña (opcional)")

        self.boton_guardar.set_estado("disabled")
        self.boton_actualizar.set_estado("normal")
        self.boton_eliminar.set_estado("disabled" if self.id_seleccionado == 1 else "normal")

    def registrar_usuario(self):
        nombre = self.entrada_nombre.get().strip()
        user = self.entrada_username.get().strip()
        pw, rol = self.entrada_pass.get(), self._var_rol.get()
        if not nombre or not user or not pw:
            mostrar_toast(self.frame.winfo_toplevel(), "Completa nombre, usuario y contraseña.", "aviso")
            return
        if len(pw) < 6:
            mostrar_toast(self.frame.winfo_toplevel(), "La contraseña debe tener al menos 6 caracteres.", "aviso")
            return

        exito, mensaje = crud_usuarios.crear_usuario(nombre, user, pw, rol)
        if not exito:
            messagebox.showerror("Error", mensaje)
            return
        mostrar_toast(self.frame.winfo_toplevel(), mensaje, "exito")
        self.limpiar_formulario()
        self.cargar_datos()

    def modificar_usuario(self):
        if not self.id_seleccionado:
            return
        nombre = self.entrada_nombre.get().strip()
        user = self.entrada_username.get().strip()
        rol, nueva_pw = self._var_rol.get(), self.entrada_pass.get()
        if not nombre or not user:
            mostrar_toast(self.frame.winfo_toplevel(), "Nombre y usuario son obligatorios.", "aviso")
            return
        if nueva_pw and len(nueva_pw) < 6:
            mostrar_toast(self.frame.winfo_toplevel(), "La contraseña debe tener al menos 6 caracteres.", "aviso")
            return

        exito, mensaje = crud_usuarios.actualizar_usuario(
            self.id_seleccionado, nombre, user, rol, nueva_pw or None
        )
        if not exito:
            messagebox.showerror("Error", mensaje)
            return
        mostrar_toast(
            self.frame.winfo_toplevel(),
            mensaje + (" Contraseña actualizada." if nueva_pw else ""),
            "exito",
        )
        self.limpiar_formulario()
        self.cargar_datos()

    def borrar_usuario(self):
        if not self.id_seleccionado or self.id_seleccionado == 1:
            mostrar_toast(self.frame.winfo_toplevel(), "El administrador principal está protegido.", "aviso")
            return
        if messagebox.askyesno("Confirmar baja", "¿Dar de baja a este usuario?"):
            exito, mensaje = crud_usuarios.eliminar_usuario(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), mensaje, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Bloqueo de Seguridad", mensaje)
