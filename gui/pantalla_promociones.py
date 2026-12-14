"""Pantalla de gestión de ofertas y descuentos nativa y ligera."""
from datetime import datetime, timedelta
import re
import tkinter as tk
from tkinter import messagebox

import database.crud_inventario as inventario
import database.crud_promociones as crud_promociones
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    EntradaModerna,
    TablaModerna,
    TarjetaFormulario,
    mostrar_toast,
)


def _estado_vigencia(inicio: str, fin: str) -> tuple[str, str]:
    hoy = datetime.now().strftime("%Y-%m-%d")
    ini = (inicio or "")[:10]
    fn = (fin or "")[:10]
    if ini <= hoy <= fn:
        return "Vigente", "exito"
    if hoy < ini:
        return "Programada", "info"
    return "Expirada", "aviso"


class PantallaPromociones:
    def __init__(self, frame_padre):
        self.id_seleccionado: int | None = None
        self.id_producto_sel: int | None = None

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Ofertas y Descuentos",
            subtitulo="Configura promociones automáticas por producto y rango de fechas",
            color_acento=tema.AVISO,
        ).pack(fill="x", pady=(0, 12))

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        form = TarjetaFormulario(
            contenedor,
            titulo="Configurar Oferta",
            subtitulo="Se aplican automáticamente en Punto de Venta",
            ancho=315,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        form.etiqueta("Producto en Promoción *")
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

        form.etiqueta("Descripción de la Oferta *")
        self.entrada_desc = form.entrada("Ej: Regreso a Clases, Buen Fin")

        guardia_dec = (self.frame.register(self.validar_decimales), "%P")
        form.etiqueta("Descuento (%) *")
        self.entrada_desc_porc = form.entrada("Ej: 15", validate="key", validatecommand=guardia_dec)

        form.etiqueta("Fecha Inicio (AAAA-MM-DD) *")
        self.entrada_inicio = form.entrada("AAAA-MM-DD")
        self.entrada_inicio.set(datetime.now().strftime("%Y-%m-%d"))

        form.etiqueta("Fecha Fin (AAAA-MM-DD) *")
        self.entrada_fin = form.entrada("AAAA-MM-DD")
        self.entrada_fin.set((datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"))

        btns = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        btns.pack(fill="x", pady=(14, 0))
        btns.grid_columnconfigure((0, 1), weight=1)

        self.boton_guardar = BotonPlano(btns, text="Activar Oferta", bg=tema.EXITO, hover=tema.EXITO_HOVER, pady=7, command=self.registrar)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_limpiar = BotonPlano(btns, text="Limpiar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, pady=7, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.boton_eliminar = BotonPlano(btns, text="Terminar Oferta", bg=tema.PELIGRO, hover=tema.PELIGRO_HOVER, state="disabled", pady=7, command=self.borrar)
        self.boton_eliminar.grid(row=1, column=0, columnspan=2, pady=3, sticky="ew")

        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 52, "center"),
                ("producto", "Producto", 240, "w"),
                ("motivo", "Campaña / Motivo", 165, "w"),
                ("desc", "Desc.", 70, "e"),
                ("inicio", "Inicio", 96, "center"),
                ("fin", "Válido Hasta", 96, "center"),
                ("estado", "Vigencia", 92, "center"),
            ],
            placeholder_busqueda="Buscar por producto, campaña o fecha...",
            filtros=[
                ("Todas", None),
                ("Vigentes", lambda v, _m: v[6] == "Vigente"),
                ("Expiradas", lambda v, _m: v[6] == "Expirada"),
            ],
            tam_pagina=50,
            nombre_export="promociones_pape",
            on_seleccion=self.seleccionar_fila,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_datos()

    def refrescar(self):
        self.cargar_datos()

    @staticmethod
    def validar_decimales(nuevo_texto: str) -> bool:
        return bool(re.match(r"^\d*\.?\d*$", nuevo_texto))

    def abrir_modal_productos(self):
        prods = inventario.obtener_productos()
        if not prods:
            mostrar_toast(self.frame.winfo_toplevel(), "No hay productos en inventario.", "aviso")
            return
        datos_modal = [
            (p.id_producto, p.codigo_barras, p.descripcion, f"${float(p.precio_venta):,.2f}")
            for p in prods
        ]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            self.frame.winfo_toplevel(),
            "Seleccionar Producto",
            ("ID", "Código", "Descripción", "Precio"),
            [55, 115, 290, 95],
            datos_modal,
            self.producto_seleccionado,
        )

    def producto_seleccionado(self, valores):
        self.id_producto_sel = int(valores[0])
        self.entrada_prod.set(valores[2])

    def cargar_datos(self):
        promos = crud_promociones.obtener_promociones()
        filas = []
        metas = []
        for p in promos:
            estado, tag = _estado_vigencia(p.inicio, p.fin)
            filas.append(
                (
                    p.id_promo,
                    p.producto,
                    p.desc_oferta,
                    f"{float(p.descuento):g}%",
                    (p.inicio or "")[:10],
                    (p.fin or "")[:10],
                    estado,
                )
            )
            metas.append((p, tag))

        self.tabla.cargar_datos(filas, metas=metas, tags_fn=lambda _v, m: m[1])

    def seleccionar_fila(self, _valores, meta):
        if meta is None:
            return
        promo = meta[0]
        self.limpiar_formulario(deseleccionar=False)
        self.id_seleccionado = int(promo.id_promo)
        self.entrada_prod.set(promo.producto)
        self.entrada_desc.set(promo.desc_oferta)
        self.entrada_desc_porc.set(f"{float(promo.descuento):g}")
        self.entrada_inicio.set((promo.inicio or "")[:10])
        self.entrada_fin.set((promo.fin or "")[:10])

        self.boton_guardar.set_estado("disabled")
        self.boton_eliminar.set_estado("normal")

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        self.id_producto_sel = None
        self.entrada_prod.clear()
        self.entrada_desc.clear()
        self.entrada_desc_porc.clear()
        self.entrada_inicio.set(datetime.now().strftime("%Y-%m-%d"))
        self.entrada_fin.set((datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"))
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_eliminar.set_estado("disabled")

    def registrar(self):
        desc = self.entrada_desc.get().strip()
        inicio_texto = self.entrada_inicio.get().strip()
        fin_texto = self.entrada_fin.get().strip()

        if not self.id_producto_sel or not desc or not inicio_texto or not fin_texto:
            mostrar_toast(self.frame.winfo_toplevel(), "Por favor completa todos los campos.", "aviso")
            return

        try:
            porcentaje = float(self.entrada_desc_porc.get() or 0)
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "El porcentaje debe ser numérico.", "error")
            return

        try:
            f_inicio = datetime.strptime(inicio_texto, "%Y-%m-%d")
            f_fin = datetime.strptime(fin_texto, "%Y-%m-%d")
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "Usa el formato de fecha AAAA-MM-DD.", "error")
            return

        exito, msj = crud_promociones.crear_promocion(
            self.id_producto_sel, desc, porcentaje, f_inicio, f_fin
        )
        if exito:
            mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
            self.limpiar_formulario()
            self.cargar_datos()
        else:
            messagebox.showerror("Error", msj)

    def borrar(self):
        if not self.id_seleccionado:
            return
        if messagebox.askyesno("Confirmar", "¿Deseas terminar esta oferta?"):
            exito, msj = crud_promociones.eliminar_promocion(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Error", msj)
