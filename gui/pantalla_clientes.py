"""Pantalla de directorio de clientes nativa y ligera."""
import tkinter as tk
from tkinter import messagebox

import database.crud_clientes as crud_clientes
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    TablaModerna,
    TarjetaFormulario,
    mostrar_toast,
)


class PantallaClientes:
    def __init__(self, frame_padre):
        self.id_seleccionado: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Directorio de Clientes",
            subtitulo="Gestiona razones sociales, RFC y correos de facturación",
            color_acento=tema.ACENTO,
        ).pack(fill="x", pady=(0, 12))

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Datos del Cliente",
            subtitulo="Registra o edita clientes activos",
            ancho=310,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Razón Social / Nombre *")
        self.entrada_razon = form.entrada("Ej: Papelería y Servicios SA")

        form.etiqueta("RFC")
        self.entrada_rfc = form.entrada("Ej: XAXX010101000")

        form.etiqueta("Correo Electrónico")
        self.entrada_correo = form.entrada("Ej: facturacion@empresa.com")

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
                ("razon", "Razón Social", 280, "w"),
                ("rfc", "RFC", 155, "center"),
                ("correo", "Correo Electrónico", 230, "w"),
            ],
            placeholder_busqueda="Buscar por nombre, RFC o correo...",
            tam_pagina=50,
            nombre_export="clientes_pape",
            on_seleccion=self.seleccionar_fila,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_datos()

    def refrescar(self):
        self.cargar_datos()

    def cargar_datos(self):
        clientes = crud_clientes.obtener_clientes()
        filas = [(c.id_cliente, c.razon_social, c.rfc, c.correo) for c in clientes]
        self.tabla.cargar_datos(
            filas, metas=clientes, tags_fn=lambda _v, c: "info" if c.id_cliente == 1 else None
        )

    def seleccionar_fila(self, _valores, cliente):
        if cliente is None:
            return
        self.limpiar_formulario(deseleccionar=False)
        self.id_seleccionado = int(cliente.id_cliente)
        self.entrada_razon.set(cliente.razon_social)
        self.entrada_rfc.set(cliente.rfc)
        self.entrada_correo.set(cliente.correo)

        self.boton_guardar.set_estado("disabled")
        protegido = self.id_seleccionado == 1
        self.boton_actualizar.set_estado("disabled" if protegido else "normal")
        self.boton_eliminar.set_estado("disabled" if protegido else "normal")

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        self.entrada_razon.clear()
        self.entrada_rfc.clear()
        self.entrada_correo.clear()
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_actualizar.set_estado("disabled")
        self.boton_eliminar.set_estado("disabled")

    def registrar(self):
        razon = self.entrada_razon.get().strip()
        if not razon:
            mostrar_toast(self.frame.winfo_toplevel(), "La Razón Social es obligatoria.", "aviso")
            return
        exito, msj = crud_clientes.crear_cliente(
            razon, self.entrada_rfc.get().strip().upper(), self.entrada_correo.get().strip()
        )
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def modificar(self):
        if not self.id_seleccionado:
            return
        exito, msj = crud_clientes.actualizar_cliente(
            self.id_seleccionado,
            self.entrada_razon.get().strip(),
            self.entrada_rfc.get().strip().upper(),
            self.entrada_correo.get().strip(),
        )
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def borrar(self):
        if not self.id_seleccionado or self.id_seleccionado == 1:
            messagebox.showerror("Bloqueo", "'Público General' es vital para el sistema y no puede eliminarse.")
            return
        if messagebox.askyesno("Confirmar baja", "¿Dar de baja a este cliente?"):
            exito, msj = crud_clientes.eliminar_cliente(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Error", msj)
