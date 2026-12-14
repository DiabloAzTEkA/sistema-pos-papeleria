"""Pantalla de directorio de proveedores nativa y ligera."""
import re
import tkinter as tk
from tkinter import messagebox

import database.crud_proveedores as crud_proveedores
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    TablaModerna,
    TarjetaFormulario,
    mostrar_toast,
)


class PantallaProveedores:
    def __init__(self, frame_padre):
        self.id_seleccionado: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Directorio de Proveedores",
            subtitulo="Empresas distribuidoras, vendedores de contacto y datos comerciales",
            color_acento="#14b8a6",
        ).pack(fill="x", pady=(0, 12))

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Datos del Proveedor",
            subtitulo="Registra o edita contactos comerciales",
            ancho=310,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Empresa *")
        self.entrada_empresa = form.entrada("Ej: Papelera del Norte SA")

        form.etiqueta("Nombre del Contacto *")
        self.entrada_contacto = form.entrada("Ej: Juan Pérez")

        guardia_num = (self.frame.register(self.validar_solo_numeros), "%P")
        form.etiqueta("Teléfono (10+ dígitos) *")
        self.entrada_telefono = form.entrada(
            "Ej: 3481234567", validate="key", validatecommand=guardia_num
        )

        form.etiqueta("Correo Electrónico *")
        self.entrada_correo = form.entrada("Ej: ventas@proveedor.com")

        btns = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        btns.pack(fill="x", pady=(14, 0))
        btns.grid_columnconfigure((0, 1), weight=1)

        self.boton_guardar = BotonPlano(btns, text="Registrar", bg=tema.EXITO, hover=tema.EXITO_HOVER, pady=7, command=self.registrar)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_limpiar = BotonPlano(btns, text="Limpiar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, pady=7, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.boton_actualizar = BotonPlano(btns, text="Actualizar", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, state="disabled", pady=7, command=self.modificar)
        self.boton_actualizar.grid(row=1, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_eliminar = BotonPlano(btns, text="Dar de Baja", bg=tema.PELIGRO, hover=tema.PELIGRO_HOVER, state="disabled", pady=7, command=self.borrar)
        self.boton_eliminar.grid(row=1, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 60, "center"),
                ("empresa", "Empresa", 230, "w"),
                ("contacto", "Contacto", 175, "w"),
                ("tel", "Teléfono", 118, "center"),
                ("correo", "Correo Electrónico", 210, "w"),
            ],
            placeholder_busqueda="Buscar por empresa, contacto, teléfono o correo...",
            tam_pagina=50,
            nombre_export="proveedores_pape",
            on_seleccion=self.seleccionar_fila,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_datos()

    def refrescar(self):
        self.cargar_datos()

    @staticmethod
    def validar_solo_numeros(nuevo_texto: str) -> bool:
        return nuevo_texto == "" or nuevo_texto.isdigit()

    def cargar_datos(self):
        proveedores = crud_proveedores.obtener_directorio_proveedores()
        filas = [
            (p.id_prov, p.nombre_empresa, p.contacto_nombre, p.telefono, p.correo)
            for p in proveedores
        ]
        self.tabla.cargar_datos(filas, metas=proveedores)

    def seleccionar_fila(self, _valores, prov):
        if prov is None:
            return
        self.limpiar_formulario(deseleccionar=False)
        self.id_seleccionado = int(prov.id_prov)
        self.entrada_empresa.set(prov.nombre_empresa)
        self.entrada_contacto.set(prov.contacto_nombre)
        self.entrada_telefono.set(prov.telefono)
        self.entrada_correo.set(prov.correo)

        self.boton_guardar.set_estado("disabled")
        self.boton_actualizar.set_estado("normal")
        self.boton_eliminar.set_estado("normal")

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        for e in (self.entrada_empresa, self.entrada_contacto, self.entrada_telefono, self.entrada_correo):
            e.clear()
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_actualizar.set_estado("disabled")
        self.boton_eliminar.set_estado("disabled")

    def validar_datos(self):
        empresa = self.entrada_empresa.get().strip()
        contacto = self.entrada_contacto.get().strip()
        telefono = self.entrada_telefono.get().strip()
        correo = self.entrada_correo.get().strip()

        if not empresa or not contacto or not telefono or not correo:
            mostrar_toast(self.frame.winfo_toplevel(), "Por favor llena todos los campos.", "aviso")
            return None
        if len(telefono) < 10:
            mostrar_toast(self.frame.winfo_toplevel(), "El teléfono debe tener al menos 10 dígitos.", "error")
            return None
        if not re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", correo):
            mostrar_toast(self.frame.winfo_toplevel(), "El formato del correo electrónico es incorrecto.", "error")
            return None
        return empresa, contacto, telefono, correo

    def registrar(self):
        datos = self.validar_datos()
        if not datos:
            return
        exito, msj = crud_proveedores.crear_proveedor(*datos)
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def modificar(self):
        if not self.id_seleccionado:
            return
        datos = self.validar_datos()
        if not datos:
            return
        exito, msj = crud_proveedores.actualizar_proveedor(self.id_seleccionado, *datos)
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def borrar(self):
        if not self.id_seleccionado:
            return
        if messagebox.askyesno("Confirmar baja", "¿Deseas dar de baja a este proveedor?"):
            exito, msj = crud_proveedores.eliminar_proveedor(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Error", msj)
