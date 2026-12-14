"""Pantalla de control de gastos operativos nativa y ligera."""
from datetime import datetime
import re
import tkinter as tk
from tkinter import messagebox

import database.crud_gastos as crud_gastos
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    TablaModerna,
    TarjetaFormulario,
    TarjetaKPI,
    mostrar_toast,
)


class PantallaGastos:
    def __init__(self, frame_padre, usuario_actual):
        self.usuario_actual = usuario_actual
        self.id_seleccionado: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Control de Gastos Operativos",
            subtitulo="Registra salidas de caja, pagos de servicios y egresos diarios",
            color_acento=tema.PELIGRO,
        ).pack(fill="x", pady=(0, 10))

        kpis = tk.Frame(self.frame, bg=tema.PANEL)
        kpis.pack(fill="x", pady=(0, 10))
        kpis.grid_columnconfigure((0, 1, 2), weight=1)

        self.kpi_mes = TarjetaKPI(kpis, "Gastos del Mes", "$0.00", tema.PELIGRO, compacta=True)
        self.kpi_mes.grid(row=0, column=0, padx=(0, 6), sticky="nsew")

        self.kpi_total = TarjetaKPI(kpis, "Acumulado Histórico", "$0.00", tema.AVISO, compacta=True)
        self.kpi_total.grid(row=0, column=1, padx=4, sticky="nsew")

        self.kpi_count = TarjetaKPI(kpis, "Movimientos Activos", "0", tema.PRIMARIO, compacta=True)
        self.kpi_count.grid(row=0, column=2, padx=(6, 0), sticky="nsew")

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Registrar Salida",
            subtitulo=f"Responsable: {usuario_actual.nombre_completo}",
            ancho=310,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Concepto del Gasto *")
        self.entrada_desc = form.entrada("Ej: Pago de luz, Compra de bolsas")

        guardia_dec = (self.frame.register(self.validar_decimales), "%P")
        form.etiqueta("Monto Retirado ($) *")
        self.entrada_monto = form.entrada(
            "Ej: 150.50", validate="key", validatecommand=guardia_dec
        )

        btns = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        btns.pack(fill="x", pady=(14, 0))
        btns.grid_columnconfigure((0, 1), weight=1)

        self.boton_guardar = BotonPlano(btns, text="Registrar", bg=tema.EXITO, hover=tema.EXITO_HOVER, pady=7, command=self.registrar)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_limpiar = BotonPlano(btns, text="Limpiar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, pady=7, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.boton_actualizar = BotonPlano(btns, text="Actualizar", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, state="disabled", pady=7, command=self.modificar)
        self.boton_actualizar.grid(row=1, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_eliminar = BotonPlano(btns, text="Cancelar", bg=tema.PELIGRO, hover=tema.PELIGRO_HOVER, state="disabled", pady=7, command=self.borrar)
        self.boton_eliminar.grid(row=1, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 58, "center"),
                ("fecha", "Fecha y Hora", 150, "center"),
                ("concepto", "Concepto", 270, "w"),
                ("monto", "Monto", 110, "e"),
                ("usuario", "Registrado Por", 118, "center"),
            ],
            placeholder_busqueda="Buscar por concepto, fecha o usuario...",
            tam_pagina=50,
            nombre_export="gastos_operativos",
            on_seleccion=self.seleccionar_fila,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_datos()

    def refrescar(self):
        self.cargar_datos()

    @staticmethod
    def validar_decimales(nuevo_texto: str) -> bool:
        return bool(re.match(r"^\d*\.?\d*$", nuevo_texto))

    def cargar_datos(self):
        gastos = crud_gastos.obtener_gastos()
        prefijo_mes = datetime.now().strftime("%Y-%m")
        total_mes = 0.0
        total_hist = 0.0
        filas = []
        for g in gastos:
            monto = float(g.monto)
            total_hist += monto
            fecha_str = str(g.fecha or "N/A")
            if fecha_str.startswith(prefijo_mes):
                total_mes += monto
            filas.append((g.id_gasto, fecha_str, g.descripcion, f"${monto:,.2f}", g.usuario))

        self.tabla.cargar_datos(filas, metas=gastos)
        self.kpi_mes.actualizar(f"${total_mes:,.2f}")
        self.kpi_total.actualizar(f"${total_hist:,.2f}")
        self.kpi_count.actualizar(f"{len(gastos):,}")

    def seleccionar_fila(self, _valores, gasto):
        if gasto is None:
            return
        self.limpiar_formulario(deseleccionar=False)
        self.id_seleccionado = int(gasto.id_gasto)
        self.entrada_desc.set(gasto.descripcion)
        self.entrada_monto.set(f"{float(gasto.monto):.2f}")

        self.boton_guardar.set_estado("disabled")
        self.boton_actualizar.set_estado("normal")
        self.boton_eliminar.set_estado("normal")

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        self.entrada_desc.clear()
        self.entrada_monto.clear()
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_actualizar.set_estado("disabled")
        self.boton_eliminar.set_estado("disabled")

    def validar_datos(self):
        desc = self.entrada_desc.get().strip()
        if not desc:
            mostrar_toast(self.frame.winfo_toplevel(), "Debes ingresar el concepto del gasto.", "aviso")
            return None
        try:
            monto = float(self.entrada_monto.get())
            if monto <= 0:
                mostrar_toast(self.frame.winfo_toplevel(), "El monto debe ser mayor a 0.", "aviso")
                return None
            return desc, monto
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "Ingresa un monto numérico válido.", "error")
            return None

    def registrar(self):
        datos = self.validar_datos()
        if not datos:
            return
        exito, msj = crud_gastos.registrar_gasto(datos[0], datos[1], self.usuario_actual.id_usuario)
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
        exito, msj = crud_gastos.actualizar_gasto(self.id_seleccionado, datos[0], datos[1])
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def borrar(self):
        if not self.id_seleccionado:
            return
        if messagebox.askyesno("Confirmar", "¿Deseas cancelar este gasto operativo?"):
            exito, msj = crud_gastos.eliminar_gasto(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Error", msj)
