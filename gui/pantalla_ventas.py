"""Pantalla de Punto de Venta (POS) nativa, rápida y completa."""
from datetime import datetime
import logging
import os
import tkinter as tk
from tkinter import messagebox

from fpdf import FPDF

import database.crud_inventario as inventario
import database.crud_operaciones as operaciones
import database.crud_promociones as crud_promociones
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    EntradaModerna,
    TablaModerna,
    centrar_ventana,
    mostrar_toast,
)
from rutas import carpeta_datos, ruta_recurso

log = logging.getLogger(__name__)

ID_PUBLICO_GENERAL = 1
NOMBRE_PUBLICO_GENERAL = "Público General"


def _texto_pdf(texto: str) -> str:
    return str(texto or "").encode("latin-1", "replace").decode("latin-1")


class PantallaVentas:
    def __init__(self, frame_padre, usuario_actual):
        self.usuario_actual = usuario_actual
        self.carrito: list[dict] = []
        self.total_venta = 0.0
        self.id_cliente = ID_PUBLICO_GENERAL
        self.modal: tk.Toplevel | None = None
        self.procesando = False

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        # --- ENCABEZADO ---
        enc = EncabezadoModulo(
            self.frame,
            titulo="Punto de Venta",
            subtitulo=f"Cajero: {usuario_actual.nombre_completo}  ·  F2: Catálogo  ·  F12: Cobrar",
            color_acento=tema.EXITO,
        )
        enc.pack(fill="x", pady=(0, 12))

        BotonPlano(
            enc.zona_acciones,
            text="Historial de Ventas",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=6,
            command=self.abrir_historial_ventas,
        ).pack(side="right")

        # --- PANEL DE CAPTURA ---
        captura = tk.Frame(
            self.frame, bg=tema.TARJETA, highlightthickness=1, highlightbackground=tema.BORDE
        )
        captura.pack(fill="x", pady=(0, 10))
        captura.grid_columnconfigure(1, weight=1)

        # Fila 0: Cliente
        tk.Label(
            captura, text="Cliente", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA
        ).grid(row=0, column=0, padx=(14, 10), pady=(12, 6), sticky="w")

        fila_cli = tk.Frame(captura, bg=tema.TARJETA)
        fila_cli.grid(row=0, column=1, columnspan=4, padx=(0, 14), pady=(12, 6), sticky="ew")

        self.entrada_cliente = EntradaModerna(fila_cli, state="readonly", width=34, pady=5)
        self.entrada_cliente.pack(side="left", padx=(0, 8))
        self.entrada_cliente.set(NOMBRE_PUBLICO_GENERAL)

        BotonPlano(
            fila_cli,
            text="Buscar Cliente",
            bg=tema.PRIMARIO,
            hover=tema.PRIMARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=5,
            command=self.abrir_modal_clientes,
        ).pack(side="left", padx=(0, 6))

        BotonPlano(
            fila_cli,
            text="Público General",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            font=tema.fuente(9),
            padx=10,
            pady=5,
            command=lambda: self.cliente_seleccionado((ID_PUBLICO_GENERAL, NOMBRE_PUBLICO_GENERAL)),
        ).pack(side="left")

        # Fila 1: Código + Catálogo + Cantidad + Agregar
        tk.Label(
            captura, text="Artículo", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA
        ).grid(row=1, column=0, padx=(14, 10), pady=(4, 12), sticky="w")

        self.entrada_codigo = EntradaModerna(
            captura,
            placeholder="Escanea código de barras o presiona F2 para catálogo...",
            font=tema.fuente(11),
            pady=6,
        )
        self.entrada_codigo.grid(row=1, column=1, padx=(0, 8), pady=(4, 12), sticky="ew")
        self.entrada_codigo.bind_input("<Return>", self.agregar_al_carrito)

        BotonPlano(
            captura,
            text="Catálogo (F2)",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=7,
            command=self.abrir_modal_productos,
        ).grid(row=1, column=2, padx=(0, 8), pady=(4, 12))

        caja_cant = tk.Frame(captura, bg=tema.TARJETA)
        caja_cant.grid(row=1, column=3, padx=(0, 8), pady=(4, 12))
        tk.Label(
            caja_cant, text="Cant.", font=tema.fuente(9, True), fg=tema.TEXTO_SUAVE, bg=tema.TARJETA
        ).pack(side="left", padx=(0, 6))
        self.entrada_cantidad = EntradaModerna(
            caja_cant, font=tema.fuente(11, True), justify="center", width=6, pady=6
        )
        self.entrada_cantidad.pack(side="left")
        self.entrada_cantidad.set("1")
        self.entrada_cantidad.bind_input("<Return>", self.agregar_al_carrito)

        BotonPlano(
            captura,
            text="+ Agregar",
            bg=tema.PRIMARIO,
            hover=tema.PRIMARIO_HOVER,
            font=tema.fuente(10, True),
            padx=16,
            pady=7,
            command=self.agregar_al_carrito,
        ).grid(row=1, column=4, padx=(0, 14), pady=(4, 12))

        # --- TABLA DE CARRITO ---
        self.tabla = TablaModerna(
            self.frame,
            columnas=[
                ("codigo", "Código", 130, "center"),
                ("desc", "Descripción del Artículo", 360, "w"),
                ("cant", "Cant.", 75, "center"),
                ("precio", "Precio U.", 110, "e"),
                ("subtotal", "Subtotal", 120, "e"),
            ],
            mostrar_busqueda=False,
            paginada=False,
            permitir_exportar=False,
            altura=10,
            on_suprimir=self.quitar_seleccionado,
        )
        self.tabla.pack(fill="both", expand=True, pady=(0, 10))

        # --- BARRA DE COBRO ---
        cobro = tk.Frame(
            self.frame, bg=tema.TARJETA, highlightthickness=1, highlightbackground=tema.BORDE
        )
        cobro.pack(fill="x")

        izq = tk.Frame(cobro, bg=tema.TARJETA)
        izq.pack(side="left", padx=14, pady=12)

        BotonPlano(
            izq, text="− 1", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, padx=12, pady=7,
            command=lambda: self.ajustar_cantidad(-1),
        ).pack(side="left", padx=(0, 4))
        BotonPlano(
            izq, text="+ 1", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, padx=12, pady=7,
            command=lambda: self.ajustar_cantidad(1),
        ).pack(side="left", padx=(0, 10))
        BotonPlano(
            izq, text="Quitar (Supr)", bg=tema.SECUNDARIO, hover=tema.PELIGRO_HOVER, font=tema.fuente(9, True),
            padx=12, pady=7, command=self.quitar_seleccionado,
        ).pack(side="left", padx=(0, 6))
        BotonPlano(
            izq, text="Cancelar venta", bg=tema.PELIGRO_FONDO, hover=tema.PELIGRO_HOVER, fg="#fca5a5",
            border_color=tema.PELIGRO, font=tema.fuente(9, True), padx=12, pady=7, command=self.cancelar_venta,
        ).pack(side="left")

        BotonPlano(
            cobro,
            text="Cobrar (F12)",
            bg=tema.EXITO,
            hover=tema.EXITO_HOVER,
            font=tema.fuente(13, True),
            padx=26,
            pady=12,
            command=self.abrir_ventana_cobro,
        ).pack(side="right", padx=14, pady=10)

        caja_tot = tk.Frame(cobro, bg=tema.TARJETA)
        caja_tot.pack(side="right", padx=(10, 16), pady=6)

        self.etiqueta_articulos = tk.Label(
            caja_tot, text="TOTAL · 0 artículos", font=tema.fuente(8, True), fg=tema.TEXTO_SUAVE, bg=tema.TARJETA, anchor="e"
        )
        self.etiqueta_articulos.pack(fill="x")
        self.etiqueta_total = tk.Label(
            caja_tot, text="$0.00", font=tema.fuente(24, True), fg=tema.EXITO, bg=tema.TARJETA, anchor="e"
        )
        self.etiqueta_total.pack(fill="x")

        self.activar_atajos()
        self.frame.after(50, self.entrada_codigo.focus_input)

    def activar_atajos(self):
        raiz = self.frame.winfo_toplevel()
        raiz.bind("<F12>", lambda _e: self.abrir_ventana_cobro())
        raiz.bind("<F2>", lambda _e: self.abrir_modal_productos())

    def refrescar(self):
        self.entrada_codigo.focus_input()

    def _actualizar_total(self):
        self.total_venta = round(sum(item["subtotal"] for item in self.carrito), 2)
        piezas = sum(item["cantidad"] for item in self.carrito)
        self.etiqueta_total.configure(text=f"${self.total_venta:,.2f}")
        sufijo = "artículo" if piezas == 1 else "artículos"
        self.etiqueta_articulos.configure(text=f"TOTAL · {piezas:g} {sufijo}")

    def _redibujar_tabla(self):
        filas = []
        metas = []
        for idx, item in enumerate(self.carrito):
            filas.append(
                (
                    item["codigo"],
                    item["descripcion"],
                    f"{item['cantidad']:g}",
                    f"${item['precio_unitario']:,.2f}",
                    f"${item['subtotal']:,.2f}",
                )
            )
            metas.append(idx)

        self.tabla.cargar_datos(
            filas,
            metas=metas,
            tags_fn=lambda v, _m: "exito" if "[OFERTA" in v[1] else None,
        )
        self._actualizar_total()

    def _limpiar_captura(self):
        self.entrada_codigo.clear()
        self.entrada_cantidad.set("1")
        self.entrada_codigo.focus_input()

    # --- CLIENTES Y CATÁLOGO ---
    def abrir_modal_clientes(self):
        clientes_db = operaciones.obtener_clientes()
        if not clientes_db:
            mostrar_toast(self.frame.winfo_toplevel(), "No hay clientes registrados.", "aviso")
            return
        datos = [(c.id_cliente, c.razon_social, c.rfc or "—") for c in clientes_db]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            parent=self.frame.winfo_toplevel(),
            titulo="Buscador de Clientes",
            columnas=("ID", "Razón Social", "RFC"),
            anchos=[60, 340, 160],
            datos=datos,
            callback=self.cliente_seleccionado,
        )

    def cliente_seleccionado(self, valores):
        try:
            self.id_cliente = int(valores[0])
        except (TypeError, ValueError):
            self.id_cliente = ID_PUBLICO_GENERAL
        self.entrada_cliente.set(valores[1])

    def abrir_modal_productos(self):
        if not self.frame.winfo_exists():
            return
        prods = inventario.obtener_productos()
        if not prods:
            mostrar_toast(self.frame.winfo_toplevel(), "No hay artículos en inventario.", "aviso")
            return
        datos = [
            (
                p.codigo_barras,
                p.descripcion,
                p.categoria,
                f"${float(p.precio_venta):,.2f}",
                "Servicio" if p.es_servicio else f"{float(p.stock_actual):g}",
            )
            for p in prods
        ]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            parent=self.frame.winfo_toplevel(),
            titulo="Catálogo de Productos y Servicios",
            columnas=("Código", "Descripción", "Categoría", "Precio", "Stock"),
            anchos=[120, 260, 120, 90, 80],
            datos=datos,
            callback=self._producto_desde_catalogo,
        )

    def _producto_desde_catalogo(self, valores):
        self.entrada_codigo.set(valores[0])
        self.agregar_al_carrito()

    # --- CARRITO ---
    def agregar_al_carrito(self, _event=None):
        codigo = self.entrada_codigo.get().strip()
        if not codigo:
            self.entrada_codigo.focus_input()
            return

        try:
            cantidad = float(self.entrada_cantidad.get().replace(",", "."))
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "La cantidad debe ser un número válido.", "error")
            self.entrada_cantidad.focus_input()
            return
        if cantidad <= 0:
            mostrar_toast(self.frame.winfo_toplevel(), "La cantidad debe ser mayor a cero.", "error")
            self.entrada_cantidad.focus_input()
            return

        producto = inventario.obtener_producto_por_codigo(codigo)
        if not producto:
            mostrar_toast(self.frame.winfo_toplevel(), f"El código '{codigo}' no existe.", "error")
            self._limpiar_captura()
            return

        id_prod = producto.id_producto
        es_servicio = bool(producto.es_servicio)
        stock_disponible = float(producto.stock_actual or 0)
        en_carrito = sum(i["cantidad"] for i in self.carrito if i["id_producto"] == id_prod)

        if not es_servicio and (cantidad + en_carrito > stock_disponible):
            messagebox.showwarning(
                "Stock insuficiente",
                f"Disponibles: {stock_disponible:g}\nYa en el ticket: {en_carrito:g}",
            )
            self._limpiar_captura()
            return

        precio_base = float(producto.precio_venta)
        descripcion_prod = producto.descripcion
        oferta = crud_promociones.verificar_oferta_activa(id_prod)
        if oferta:
            porcentaje = float(oferta["porcentaje"])
            precio_final = round(precio_base * (1 - porcentaje / 100), 2)
            descripcion_prod = f"{descripcion_prod}  [OFERTA -{porcentaje:g}%]"
        else:
            precio_final = precio_base

        for item in self.carrito:
            if item["id_producto"] == id_prod and item["precio_unitario"] == precio_final:
                item["cantidad"] += cantidad
                item["subtotal"] = round(item["cantidad"] * precio_final, 2)
                break
        else:
            self.carrito.append(
                {
                    "id_producto": id_prod,
                    "codigo": producto.codigo_barras,
                    "descripcion": descripcion_prod,
                    "cantidad": cantidad,
                    "precio_unitario": precio_final,
                    "subtotal": round(cantidad * precio_final, 2),
                    "es_servicio": es_servicio,
                    "stock_disponible": stock_disponible,
                }
            )

        self._redibujar_tabla()
        self._limpiar_captura()

    def ajustar_cantidad(self, delta: int):
        sel = self.tabla.obtener_seleccion()
        if not sel:
            return
        idx = sel[1]
        item = self.carrito[idx]
        nueva_cant = item["cantidad"] + delta
        if nueva_cant <= 0:
            del self.carrito[idx]
        else:
            if not item["es_servicio"] and nueva_cant > item["stock_disponible"]:
                mostrar_toast(
                    self.frame.winfo_toplevel(),
                    f"Stock máximo alcanzado ({item['stock_disponible']:g}).",
                    "aviso",
                )
                return
            item["cantidad"] = nueva_cant
            item["subtotal"] = round(nueva_cant * item["precio_unitario"], 2)
        self._redibujar_tabla()
        if idx < len(self.carrito):
            iid = str(idx)
            if self.tabla.tree.exists(iid):
                self.tabla.tree.selection_set(iid)
                self.tabla.tree.focus(iid)

    def quitar_seleccionado(self):
        sel = self.tabla.obtener_seleccion()
        if not sel:
            return
        del self.carrito[sel[1]]
        self._redibujar_tabla()
        self.entrada_codigo.focus_input()

    def cancelar_venta(self):
        if not self.carrito:
            return
        if messagebox.askyesno("Cancelar venta", "¿Deseas vaciar el ticket actual?"):
            self._reiniciar_venta()
            mostrar_toast(self.frame.winfo_toplevel(), "Ticket cancelado.", "info")

    def _reiniciar_venta(self):
        self.carrito.clear()
        self._redibujar_tabla()
        self.cliente_seleccionado((ID_PUBLICO_GENERAL, NOMBRE_PUBLICO_GENERAL))
        self._limpiar_captura()

    # --- COBRO ---
    def abrir_ventana_cobro(self):
        if not self.frame.winfo_exists():
            return
        if not self.carrito:
            mostrar_toast(self.frame.winfo_toplevel(), "El ticket está vacío.", "aviso")
            return
        if self.modal is not None and self.modal.winfo_exists():
            self.modal.focus()
            return

        self.modal = tk.Toplevel(self.frame)
        self.modal.title("Confirmar Pago")
        self.modal.configure(bg=tema.FONDO)
        self.modal.resizable(False, False)
        self.modal.transient(self.frame.winfo_toplevel())
        centrar_ventana(self.modal, 430, 440)

        card = tk.Frame(
            self.modal, bg=tema.PANEL, highlightthickness=1, highlightbackground=tema.BORDE
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        tk.Label(
            card, text="Confirmar Cobro", font=tema.fuente(15, True), fg=tema.TEXTO, bg=tema.PANEL
        ).pack(pady=(16, 8))

        caja_tot = tk.Frame(
            card, bg=tema.TARJETA, highlightthickness=1, highlightbackground=tema.BORDE
        )
        caja_tot.pack(fill="x", padx=22, pady=(4, 12))
        tk.Label(
            caja_tot, text="TOTAL A PAGAR", font=tema.fuente(8, True), fg=tema.TEXTO_SUAVE, bg=tema.TARJETA
        ).pack(pady=(8, 0))
        tk.Label(
            caja_tot, text=f"${self.total_venta:,.2f}", font=tema.fuente(26, True), fg=tema.EXITO, bg=tema.TARJETA
        ).pack(pady=(0, 8))

        tk.Label(
            card, text="Efectivo recibido", font=tema.fuente(10, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.PANEL
        ).pack(pady=(2, 4))

        self.entrada_pago_modal = EntradaModerna(
            card, font=tema.fuente(17, True), justify="center", width=16, pady=7
        )
        self.entrada_pago_modal.pack(padx=60)

        rapidos = tk.Frame(card, bg=tema.PANEL)
        rapidos.pack(pady=(10, 4))
        for etiqueta, valor in [
            ("Exacto", self.total_venta),
            ("$50", 50),
            ("$100", 100),
            ("$200", 200),
            ("$500", 500),
        ]:
            BotonPlano(
                rapidos,
                text=etiqueta,
                bg=tema.SECUNDARIO,
                hover=tema.PRIMARIO,
                font=tema.fuente(9, True),
                padx=10,
                pady=4,
                command=lambda v=valor: self._establecer_pago(v),
            ).pack(side="left", padx=3)

        self.etiqueta_cambio = tk.Label(
            card, text="Cambio: $0.00", font=tema.fuente(15, True), fg=tema.ACENTO, bg=tema.PANEL
        )
        self.etiqueta_cambio.pack(pady=(12, 14))

        self.boton_confirmar = BotonPlano(
            card,
            text="Confirmar Venta e Imprimir",
            bg=tema.EXITO,
            hover=tema.EXITO_HOVER,
            font=tema.fuente(11, True),
            pady=10,
            command=self.procesar_venta_final,
        )
        self.boton_confirmar.pack(fill="x", padx=28, pady=(0, 14))

        self.entrada_pago_modal.bind_input("<KeyRelease>", self.calcular_cambio_real)
        self.entrada_pago_modal.bind_input("<Return>", lambda _e: self.procesar_venta_final())
        self.modal.bind("<Escape>", lambda _e: self.modal.destroy())
        self.modal.after(40, self.entrada_pago_modal.focus_input)
        self.modal.after(40, self.modal.grab_set)

    def _establecer_pago(self, monto: float):
        self.entrada_pago_modal.set(f"{monto:.2f}")
        self.calcular_cambio_real()

    def _leer_monto(self):
        texto = self.entrada_pago_modal.get().strip().replace("$", "").replace(",", "")
        return float(texto) if texto else None

    def calcular_cambio_real(self, _event=None):
        try:
            monto = self._leer_monto()
        except ValueError:
            self.etiqueta_cambio.configure(text="Monto inválido", fg=tema.PELIGRO)
            return
        if monto is None:
            self.etiqueta_cambio.configure(text="Cambio: $0.00", fg=tema.ACENTO)
            return
        cambio = round(monto - self.total_venta, 2)
        if cambio >= 0:
            self.etiqueta_cambio.configure(text=f"Cambio: ${cambio:,.2f}", fg=tema.EXITO)
        else:
            self.etiqueta_cambio.configure(text=f"Faltan ${-cambio:,.2f}", fg=tema.PELIGRO)

    def procesar_venta_final(self):
        if self.procesando:
            return
        try:
            monto_recibido = self._leer_monto()
        except ValueError:
            monto_recibido = None
        if monto_recibido is None:
            messagebox.showerror("Error", "Ingresa un monto válido.", parent=self.modal)
            return
        cambio = round(monto_recibido - self.total_venta, 2)
        if cambio < 0:
            messagebox.showerror("Error", "El efectivo no cubre el total.", parent=self.modal)
            return

        self.procesando = True
        self.boton_confirmar.set_estado("disabled")
        self.boton_confirmar.configure(text="Procesando...")
        try:
            nombre_cliente = self.entrada_cliente.get()
            id_venta, err_venta = operaciones.registrar_venta_detallado(
                id_usuario=self.usuario_actual.id_usuario,
                id_cliente=self.id_cliente,
                total=self.total_venta,
                monto_recibido=monto_recibido,
                cambio_devuelto=cambio,
                lista_productos=self.carrito,
            )
            if not id_venta:
                messagebox.showerror("No se pudo registrar la venta", err_venta, parent=self.modal)
                return

            aviso_ticket = ""
            try:
                ruta_pdf = self.generar_ticket_termico(
                    id_venta,
                    self.carrito,
                    self.total_venta,
                    monto_recibido,
                    cambio,
                    nombre_cliente,
                    self.usuario_actual.nombre_completo,
                )
                aviso_ticket = f" · Ticket: {os.path.basename(ruta_pdf)}"
            except Exception:
                log.exception("Error generando ticket de la venta %s", id_venta)
                aviso_ticket = " (Ticket PDF no generado)"

            self.modal.destroy()
            self._reiniciar_venta()
            mostrar_toast(
                self.frame.winfo_toplevel(),
                f"Venta #{id_venta} registrada · Cambio: ${cambio:,.2f}{aviso_ticket}",
                "exito",
                duracion_ms=3600,
            )
        finally:
            self.procesando = False
            if self.modal is not None and self.modal.winfo_exists():
                self.boton_confirmar.configure(text="Confirmar Venta e Imprimir")
                self.boton_confirmar.set_estado("normal")

    # --- HISTORIAL DE VENTAS ---
    def abrir_historial_ventas(self):
        ventana = tk.Toplevel(self.frame)
        ventana.title("Historial de Ventas Recientes")
        ventana.configure(bg=tema.FONDO)
        ventana.minsize(860, 460)
        ventana.transient(self.frame.winfo_toplevel())
        centrar_ventana(ventana, 960, 560)

        cab = tk.Frame(ventana, bg=tema.FONDO)
        cab.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(
            cab, text="Historial de Ventas", font=tema.fuente(14, True), fg=tema.TEXTO, bg=tema.FONDO
        ).pack(side="left")
        tk.Label(
            cab, text="Últimas 200 ventas registradas", font=tema.fuente(9), fg=tema.TEXTO_SUAVE, bg=tema.FONDO
        ).pack(side="right")

        tabla_hist = TablaModerna(
            ventana,
            columnas=[
                ("id", "Ticket #", 76, "center"),
                ("fecha", "Fecha y Hora", 148, "center"),
                ("cliente", "Cliente", 220, "w"),
                ("cajero", "Cajero", 100, "center"),
                ("items", "Arts.", 55, "center"),
                ("total", "Total", 105, "e"),
                ("estado", "Estado", 108, "center"),
            ],
            placeholder_busqueda="Buscar por # ticket, cliente, cajero o fecha...",
            tam_pagina=25,
            nombre_export="historial_ventas",
            altura=13,
        )
        tabla_hist.pack(fill="both", expand=True, padx=16, pady=(4, 10))

        ventas = operaciones.obtener_historial_ventas(200)
        tabla_hist.cargar_datos(
            [(v[0], v[1], v[2], v[3], v[4], f"${float(v[5]):,.2f}", v[6]) for v in ventas]
        )

        def _reimprimir():
            sel = tabla_hist.obtener_seleccion()
            if not sel:
                mostrar_toast(ventana, "Selecciona una venta primero.", "aviso")
                return
            cab_v, items_v = operaciones.obtener_detalle_venta(int(sel[0][0]))
            if not cab_v:
                mostrar_toast(ventana, "No se encontró el detalle de la venta.", "error")
                return
            ruta = self.generar_ticket_termico(
                cab_v["id_venta"],
                items_v,
                cab_v["total"],
                cab_v["monto_recibido"],
                cab_v["cambio_devuelto"],
                cab_v["cliente"],
                cab_v["cajero"],
            )
            mostrar_toast(ventana, f"Ticket reimpreso: {os.path.basename(ruta)}", "exito")

        pie = tk.Frame(ventana, bg=tema.FONDO)
        pie.pack(fill="x", padx=16, pady=(0, 14))
        BotonPlano(
            pie, text="Cerrar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, padx=16, pady=6,
            command=ventana.destroy,
        ).pack(side="right", padx=(8, 0))
        BotonPlano(
            pie, text="Reimprimir Ticket PDF", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, padx=16, pady=6,
            command=_reimprimir,
        ).pack(side="right")

        ventana.bind("<Escape>", lambda _e: ventana.destroy())

    # --- TICKET PDF ---
    @staticmethod
    def generar_ticket_termico(
        id_venta: int,
        items: list[dict],
        total: float,
        monto_recibido: float,
        cambio: float,
        nombre_cliente: str,
        nombre_cajero: str,
    ) -> str:
        carpeta_tickets = carpeta_datos("tickets")

        altura_dinamica = 135 + (len(items) * 6)
        pdf = FPDF(orientation="P", unit="mm", format=(80, altura_dinamica))
        pdf.add_page()
        pdf.set_margins(5, 5, 5)
        pdf.set_auto_page_break(auto=True, margin=5)
        pdf.set_y(5)

        ruta_logo = ruta_recurso("assets/logopape.png")
        if os.path.exists(ruta_logo):
            pdf.image(ruta_logo, x=15, y=5, w=50)
            pdf.ln(24)
        else:
            pdf.set_font("Courier", "B", 13)
            pdf.cell(70, 6, _texto_pdf("PAPELERIA PAPE"), ln=True, align="C")
            pdf.ln(2)

        pdf.set_font("Courier", size=8)
        pdf.cell(70, 4, _texto_pdf("RFC: PAPE123456789"), ln=True, align="C")
        pdf.cell(70, 4, _texto_pdf("Dir: Arandas, Jalisco"), ln=True, align="C")
        pdf.ln(2)
        pdf.cell(70, 4, _texto_pdf(f"Ticket No: #{id_venta}"), ln=True, align="C")
        pdf.cell(70, 4, _texto_pdf(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}"), ln=True, align="C")
        pdf.set_font("Courier", "B", 8)
        pdf.cell(70, 4, _texto_pdf(f"CLIENTE: {nombre_cliente[:28]}"), ln=True, align="C")
        pdf.set_font("Courier", size=8)
        pdf.cell(70, 4, _texto_pdf(f"Atendio: {nombre_cajero[:22]}"), ln=True, align="C")
        pdf.ln(2)
        pdf.cell(70, 3, "-" * 35, ln=True, align="C")

        pdf.set_font("Courier", "B", 8)
        pdf.cell(36, 4, _texto_pdf("Articulo"), border=0)
        pdf.cell(10, 4, _texto_pdf("Cant"), border=0, align="C")
        pdf.cell(24, 4, _texto_pdf("Importe"), border=0, align="R")
        pdf.ln(4)
        pdf.set_font("Courier", size=8)

        for item in items:
            desc = _texto_pdf(item["descripcion"][:18])
            pdf.cell(36, 4, desc, border=0)
            pdf.cell(10, 4, f"{item['cantidad']:g}", border=0, align="C")
            pdf.cell(24, 4, f"${item['subtotal']:,.2f}", border=0, align="R")
            pdf.ln(4)

        pdf.cell(70, 3, "-" * 35, ln=True, align="C")
        pdf.set_font("Courier", "B", 10)
        pdf.cell(40, 5, "TOTAL:", border=0, align="R")
        pdf.cell(30, 5, f"${total:,.2f}", border=0, align="R")
        pdf.ln(6)
        pdf.set_font("Courier", size=8)
        pdf.cell(40, 4, "Efectivo:", border=0, align="R")
        pdf.cell(30, 4, f"${monto_recibido:,.2f}", border=0, align="R")
        pdf.ln(4)
        pdf.cell(40, 4, "Cambio:", border=0, align="R")
        pdf.cell(30, 4, f"${cambio:,.2f}", border=0, align="R")
        pdf.ln(8)
        pdf.set_font("Courier", "I", 8)
        pdf.cell(70, 4, _texto_pdf("Gracias por su compra!"), ln=True, align="C")

        nombre_archivo = os.path.join(
            carpeta_tickets,
            f"Ticket_{id_venta}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
        )
        pdf.output(nombre_archivo)
        return nombre_archivo
