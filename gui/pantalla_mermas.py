"""Pantalla de mermas y ajustes de inventario nativa y ligera."""
import re
import tkinter as tk
from tkinter import messagebox

import database.crud_inventario as inventario
import database.crud_mermas as crud_mermas
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    EntradaModerna,
    TablaModerna,
    TarjetaFormulario,
    mostrar_toast,
)


class PantallaMermas:
    def __init__(self, frame_padre, usuario_actual):
        self.usuario_actual = usuario_actual
        self.id_producto_sel: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Mermas y Ajustes de Inventario",
            subtitulo="Descuenta artículos dañados, caducados o extravíos con trazabilidad",
            color_acento="#f97316",
        ).pack(fill="x", pady=(0, 12))

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Registrar Ajuste",
            subtitulo=f"Auditor: {usuario_actual.nombre_completo}",
            ancho=315,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Producto afectado *")
        f_prod = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        f_prod.pack(fill="x")
        self.entrada_prod = EntradaModerna(
            f_prod, placeholder="Selecciona un producto...", state="readonly"
        )
        self.entrada_prod.pack(side="left", fill="x", expand=True, padx=(0, 6))
        BotonPlano(
            f_prod, text="Buscar", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, font=tema.fuente(8, True),
            padx=8, pady=6, command=self.abrir_modal_productos,
        ).pack(side="right")

        self.lbl_stock_info = tk.Label(
            form.cuerpo,
            text="Sin producto seleccionado",
            font=tema.fuente(8),
            fg=tema.TEXTO_SUAVE,
            bg=tema.TARJETA,
            anchor="w",
        )
        self.lbl_stock_info.pack(fill="x", pady=(3, 4))

        guardia_dec = (self.frame.register(self.validar_decimales), "%P")
        form.etiqueta("Cantidad a Retirar *")
        self.entrada_cant = form.entrada("Ej: 2", validate="key", validatecommand=guardia_dec)

        form.etiqueta("Motivo del Ajuste *")
        self.entrada_motivo = form.entrada("Ej: Empaque dañado, defecto de fábrica")

        chips = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        chips.pack(fill="x", pady=(6, 10))
        for motivo in ("Dañado", "Caducado", "Defecto", "Extravío"):
            BotonPlano(
                chips,
                text=motivo,
                bg=tema.SECUNDARIO,
                hover=tema.SECUNDARIO_HOVER,
                fg=tema.TEXTO_SECUNDARIO,
                font=tema.fuente(8),
                padx=7,
                pady=3,
                command=lambda m=motivo: self.entrada_motivo.set(m),
            ).pack(side="left", padx=(0, 4))

        BotonPlano(
            form.cuerpo,
            text="Registrar Merma",
            bg=tema.PELIGRO,
            hover=tema.PELIGRO_HOVER,
            pady=8,
            command=self.registrar,
        ).pack(fill="x", pady=(8, 4))

        BotonPlano(
            form.cuerpo,
            text="Limpiar",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            pady=6,
            command=self.limpiar_formulario,
        ).pack(fill="x")

        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 58, "center"),
                ("fecha", "Fecha y Hora", 148, "center"),
                ("prod", "Producto", 240, "w"),
                ("cant", "Cant.", 68, "e"),
                ("motivo", "Motivo", 180, "w"),
                ("usuario", "Usuario", 105, "center"),
            ],
            placeholder_busqueda="Buscar por producto, motivo, usuario o fecha...",
            tam_pagina=50,
            nombre_export="historial_mermas",
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_historial()

    def refrescar(self):
        self.cargar_historial()

    @staticmethod
    def validar_decimales(nuevo_texto: str) -> bool:
        return bool(re.match(r"^\d*\.?\d*$", nuevo_texto))

    def abrir_modal_productos(self):
        prods = [p for p in inventario.obtener_productos() if not p.es_servicio]
        if not prods:
            mostrar_toast(self.frame.winfo_toplevel(), "No hay productos físicos registrados.", "aviso")
            return
        datos_modal = [
            (p.id_producto, p.codigo_barras, p.descripcion, f"{float(p.stock_actual):g}")
            for p in prods
        ]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            self.frame.winfo_toplevel(),
            "Seleccionar Producto",
            ("ID", "Código", "Descripción", "Stock Actual"),
            [55, 115, 290, 95],
            datos_modal,
            self.producto_seleccionado,
        )

    def producto_seleccionado(self, valores):
        self.id_producto_sel = int(valores[0])
        self.entrada_prod.set(valores[2])
        self.lbl_stock_info.configure(
            text=f"Existencia disponible: {valores[3]} unidades", fg=tema.ACENTO
        )

    def limpiar_formulario(self):
        self.id_producto_sel = None
        self.entrada_prod.clear()
        self.entrada_cant.clear()
        self.entrada_motivo.clear()
        self.lbl_stock_info.configure(text="Sin producto seleccionado", fg=tema.TEXTO_SUAVE)

    def registrar(self):
        if not self.id_producto_sel:
            mostrar_toast(self.frame.winfo_toplevel(), "Selecciona un producto primero.", "aviso")
            return
        motivo = self.entrada_motivo.get().strip()
        if not motivo:
            mostrar_toast(self.frame.winfo_toplevel(), "Especifica el motivo del ajuste.", "aviso")
            return
        try:
            cant = float(self.entrada_cant.get())
            if cant <= 0:
                mostrar_toast(self.frame.winfo_toplevel(), "La cantidad debe ser mayor a 0.", "aviso")
                return
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "Ingresa una cantidad numérica válida.", "error")
            return

        exito, msj = crud_mermas.registrar_merma(
            self.id_producto_sel, cant, motivo, self.usuario_actual.id_usuario
        )
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_historial()
        else:
            messagebox.showerror("Error", msj)

    def cargar_historial(self):
        mermas = crud_mermas.obtener_historial_mermas()
        filas = [
            (m[0], m[1] or "N/A", m[2], f"-{float(m[3]):g}", m[4], m[5])
            for m in mermas
        ]
        self.tabla.cargar_datos(filas)
