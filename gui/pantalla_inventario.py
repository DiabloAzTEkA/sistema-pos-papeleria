"""Pantalla de inventario nativa, rápida y con alertas visuales de stock."""
import re
import tkinter as tk
from tkinter import messagebox

import database.crud_inventario as inventario
from gui import tema
from gui.componentes import (
    BotonPlano,
    EncabezadoModulo,
    EntradaModerna,
    TablaModerna,
    TarjetaFormulario,
    TarjetaKPI,
    mostrar_toast,
)


class PantallaInventario:
    def __init__(self, frame_padre):
        self.id_seleccionado: int | None = None
        self.dict_categorias: dict[str, int] = {}
        self.dict_proveedores: dict[str, int] = {}

        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        EncabezadoModulo(
            self.frame,
            titulo="Gestión de Inventario",
            subtitulo="Productos, servicios, precios, existencias y alertas de reposición",
            color_acento=tema.PRIMARIO,
        ).pack(fill="x", pady=(0, 10))

        # KPIs compactos
        barra_kpi = tk.Frame(self.frame, bg=tema.PANEL)
        barra_kpi.pack(fill="x", pady=(0, 10))
        barra_kpi.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_total = TarjetaKPI(barra_kpi, "Artículos Totales", "0", tema.PRIMARIO, compacta=True)
        self.kpi_total.grid(row=0, column=0, padx=(0, 6), sticky="nsew")

        self.kpi_bajo = TarjetaKPI(barra_kpi, "Stock Bajo", "0", tema.AVISO, compacta=True)
        self.kpi_bajo.grid(row=0, column=1, padx=4, sticky="nsew")

        self.kpi_servicios = TarjetaKPI(barra_kpi, "Servicios", "0", tema.ACENTO, compacta=True)
        self.kpi_servicios.grid(row=0, column=2, padx=4, sticky="nsew")

        self.kpi_valor = TarjetaKPI(barra_kpi, "Valor Inventario", "$0.00", tema.EXITO, compacta=True)
        self.kpi_valor.grid(row=0, column=3, padx=(6, 0), sticky="nsew")

        contenedor = tk.Frame(self.frame, bg=tema.PANEL)
        contenedor.pack(fill="both", expand=True)

        # Formulario izquierdo
        form = TarjetaFormulario(
            contenedor,
            titulo="Datos del Artículo",
            subtitulo="Selecciona una fila para editar o registra uno nuevo",
            ancho=320,
        )
        form.pack(side="left", fill="y", padx=(0, 12))

        guardia_dec = (self.frame.register(self.validar_decimales), "%P")

        form.etiqueta("Código de Barras *")
        fila_cod = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        fila_cod.pack(fill="x", pady=(0, 2))
        self.entrada_codigo = EntradaModerna(fila_cod, placeholder="Ej: 7501000001")
        self.entrada_codigo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self._var_servicio = tk.IntVar(value=0)
        tk.Checkbutton(
            fila_cod,
            text="Servicio",
            variable=self._var_servicio,
            bg=tema.TARJETA,
            fg=tema.TEXTO_SECUNDARIO,
            activebackground=tema.TARJETA,
            activeforeground=tema.TEXTO,
            selectcolor=tema.INPUT_BG,
            font=tema.fuente(9),
            bd=0,
            highlightthickness=0,
        ).pack(side="right")

        form.etiqueta("Descripción *")
        self.entrada_desc = form.entrada("Ej: Cuaderno profesional 100 hojas")

        # Precios en 2 columnas
        p_grid = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        p_grid.pack(fill="x", pady=(6, 0))
        p_grid.grid_columnconfigure((0, 1), weight=1)
        tk.Label(p_grid, text="Compra ($)", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA, anchor="w").grid(row=0, column=0, padx=(0, 4), sticky="ew")
        tk.Label(p_grid, text="Venta ($)", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA, anchor="w").grid(row=0, column=1, padx=(4, 0), sticky="ew")

        self.entrada_compra = EntradaModerna(p_grid, placeholder="0.00", validate="key", validatecommand=guardia_dec)
        self.entrada_compra.grid(row=1, column=0, padx=(0, 4), pady=(2, 0), sticky="ew")
        self.entrada_venta = EntradaModerna(p_grid, placeholder="0.00", validate="key", validatecommand=guardia_dec)
        self.entrada_venta.grid(row=1, column=1, padx=(4, 0), pady=(2, 0), sticky="ew")

        # Stock en 2 columnas
        s_grid = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        s_grid.pack(fill="x", pady=(6, 0))
        s_grid.grid_columnconfigure((0, 1), weight=1)
        tk.Label(s_grid, text="Stock Actual", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA, anchor="w").grid(row=0, column=0, padx=(0, 4), sticky="ew")
        tk.Label(s_grid, text="Stock Mínimo", font=tema.fuente(9, True), fg=tema.TEXTO_SECUNDARIO, bg=tema.TARJETA, anchor="w").grid(row=0, column=1, padx=(4, 0), sticky="ew")

        self.entrada_stock = EntradaModerna(s_grid, placeholder="0", validate="key", validatecommand=guardia_dec)
        self.entrada_stock.grid(row=1, column=0, padx=(0, 4), pady=(2, 0), sticky="ew")
        self.entrada_minimo = EntradaModerna(s_grid, placeholder="5", validate="key", validatecommand=guardia_dec)
        self.entrada_minimo.grid(row=1, column=1, padx=(4, 0), pady=(2, 0), sticky="ew")

        # Categoría
        form.etiqueta("Categoría")
        f_cat = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        f_cat.pack(fill="x")
        self.entrada_cat = EntradaModerna(f_cat, placeholder="General")
        self.entrada_cat.pack(side="left", fill="x", expand=True, padx=(0, 5))
        BotonPlano(
            f_cat, text="Buscar", bg=tema.SECUNDARIO, hover=tema.PRIMARIO, font=tema.fuente(8, True),
            padx=8, pady=6, command=self.abrir_modal_categorias,
        ).pack(side="right")

        # Proveedor
        form.etiqueta("Proveedor")
        f_prov = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        f_prov.pack(fill="x", pady=(0, 8))
        self.entrada_prov = EntradaModerna(f_prov, placeholder="Selecciona proveedor...")
        self.entrada_prov.pack(side="left", fill="x", expand=True, padx=(0, 5))
        BotonPlano(
            f_prov, text="Buscar", bg=tema.SECUNDARIO, hover=tema.PRIMARIO, font=tema.fuente(8, True),
            padx=8, pady=6, command=self.abrir_modal_proveedores,
        ).pack(side="right")

        # Botones CRUD
        btns = tk.Frame(form.cuerpo, bg=tema.TARJETA)
        btns.pack(fill="x", pady=(8, 0))
        btns.grid_columnconfigure((0, 1), weight=1)

        self.boton_guardar = BotonPlano(btns, text="Registrar", bg=tema.EXITO, hover=tema.EXITO_HOVER, pady=7, command=self.registrar)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_limpiar = BotonPlano(btns, text="Limpiar", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, pady=7, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=(4, 0), pady=3, sticky="ew")

        self.boton_actualizar = BotonPlano(btns, text="Actualizar", bg=tema.PRIMARIO, hover=tema.PRIMARIO_HOVER, state="disabled", pady=7, command=self.modificar)
        self.boton_actualizar.grid(row=1, column=0, padx=(0, 4), pady=3, sticky="ew")

        self.boton_eliminar = BotonPlano(btns, text="Eliminar", bg=tema.PELIGRO, hover=tema.PELIGRO_HOVER, state="disabled", pady=7, command=self.borrar)
        self.boton_eliminar.grid(row=1, column=1, padx=(4, 0), pady=3, sticky="ew")

        # Tabla derecha
        self.tabla = TablaModerna(
            contenedor,
            columnas=[
                ("id", "ID", 52, "center"),
                ("codigo", "Código", 118, "center"),
                ("desc", "Descripción", 230, "w"),
                ("compra", "Compra", 82, "e"),
                ("venta", "Venta", 82, "e"),
                ("stock", "Stock", 72, "e"),
                ("min", "Mín.", 58, "e"),
                ("cat", "Categoría", 110, "w"),
                ("prov", "Proveedor", 145, "w"),
            ],
            placeholder_busqueda="Buscar por código, descripción, categoría o proveedor...",
            filtros=[
                ("Todos", None),
                ("Stock Bajo", lambda _v, m: not m.es_servicio and float(m.stock_actual) <= float(m.stock_minimo)),
                ("Servicios", lambda _v, m: bool(m.es_servicio)),
            ],
            tam_pagina=50,
            nombre_export="inventario_pape",
            on_seleccion=self.seleccionar_fila,
        )
        self.tabla.pack(side="right", fill="both", expand=True)

        self.cargar_catalogos()
        self.cargar_datos()

    def refrescar(self):
        self.cargar_catalogos()
        self.cargar_datos()

    @staticmethod
    def validar_decimales(nuevo_texto: str) -> bool:
        return bool(re.match(r"^\d*\.?\d*$", nuevo_texto))

    def cargar_catalogos(self):
        cat_db = inventario.obtener_categorias()
        self.dict_categorias = {c[1]: c[0] for c in cat_db} if cat_db else {"General": 1}
        prov_db = inventario.obtener_proveedores()
        self.dict_proveedores = {p[1]: p[0] for p in prov_db} if prov_db else {}

    def abrir_modal_categorias(self):
        datos_modal = [(id_c, nom) for nom, id_c in self.dict_categorias.items()]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            self.frame.winfo_toplevel(), "Buscar Categoría", ("ID", "Categoría"), [60, 320],
            datos_modal, lambda v: self.entrada_cat.set(v[1]),
        )

    def abrir_modal_proveedores(self):
        datos_modal = [(id_p, nom) for nom, id_p in self.dict_proveedores.items()]
        from gui.modal_buscador import ModalBuscador

        ModalBuscador(
            self.frame.winfo_toplevel(), "Buscar Proveedor", ("ID", "Proveedor"), [60, 360],
            datos_modal, lambda v: self.entrada_prov.set(v[1]),
        )

    def obtener_o_crear_categoria(self) -> int:
        nombre = self.entrada_cat.get().strip()
        if not nombre:
            return 1
        if nombre in self.dict_categorias:
            return self.dict_categorias[nombre]
        nuevo_id = inventario.crear_categoria_retornar_id(nombre)
        self.cargar_catalogos()
        return nuevo_id or 1

    def obtener_o_crear_proveedor(self) -> int | None:
        nombre = self.entrada_prov.get().strip()
        if not nombre:
            return 1 if self.dict_proveedores else None
        return self.dict_proveedores.get(nombre, 1)

    def cargar_datos(self):
        productos = inventario.obtener_productos()
        filas = [
            (
                p.id_producto,
                str(p.codigo_barras),
                str(p.descripcion),
                f"${float(p.precio_compra):,.2f}",
                f"${float(p.precio_venta):,.2f}",
                "Servicio" if p.es_servicio else f"{float(p.stock_actual):g}",
                "—" if p.es_servicio else f"{float(p.stock_minimo):g}",
                str(p.categoria),
                str(p.proveedor),
            )
            for p in productos
        ]

        def _tag(_v, prod):
            if prod.es_servicio:
                return "info"
            if float(prod.stock_actual) <= 0:
                return "critico"
            if float(prod.stock_actual) <= float(prod.stock_minimo):
                return "aviso"
            return None

        self.tabla.cargar_datos(filas, metas=productos, tags_fn=_tag)

        res = inventario.obtener_resumen_inventario()
        self.kpi_total.actualizar(f"{res['total_articulos']:,}")
        self.kpi_bajo.actualizar(f"{res['stock_bajo']:,}", color=tema.PELIGRO if res["stock_bajo"] > 0 else tema.EXITO)
        self.kpi_servicios.actualizar(f"{res['total_servicios']:,}")
        self.kpi_valor.actualizar(f"${res['valor_inventario']:,.2f}")

    def limpiar_formulario(self, deseleccionar: bool = True):
        self.id_seleccionado = None
        for e in (
            self.entrada_codigo, self.entrada_desc, self.entrada_compra, self.entrada_venta,
            self.entrada_stock, self.entrada_minimo, self.entrada_cat, self.entrada_prov,
        ):
            e.clear()
        self._var_servicio.set(0)
        if deseleccionar:
            self.tabla.limpiar_seleccion()
        self.boton_guardar.set_estado("normal")
        self.boton_actualizar.set_estado("disabled")
        self.boton_eliminar.set_estado("disabled")

    def seleccionar_fila(self, _valores, prod):
        if prod is None:
            return
        self.limpiar_formulario(deseleccionar=False)
        self.id_seleccionado = int(prod.id_producto)
        self.entrada_codigo.set(str(prod.codigo_barras))
        self.entrada_desc.set(str(prod.descripcion))
        self.entrada_compra.set(f"{float(prod.precio_compra):.2f}")
        self.entrada_venta.set(f"{float(prod.precio_venta):.2f}")
        self.entrada_stock.set(f"{float(prod.stock_actual):g}")
        self.entrada_minimo.set(f"{float(prod.stock_minimo):g}")
        self._var_servicio.set(1 if prod.es_servicio else 0)
        self.entrada_cat.set(str(prod.categoria))
        self.entrada_prov.set(str(prod.proveedor))

        self.boton_guardar.set_estado("disabled")
        self.boton_actualizar.set_estado("normal")
        self.boton_eliminar.set_estado("normal")

    def validar_datos(self):
        codigo = self.entrada_codigo.get().strip()
        desc = self.entrada_desc.get().strip()
        if not codigo or not desc:
            mostrar_toast(self.frame.winfo_toplevel(), "El código y la descripción son obligatorios.", "aviso")
            return None
        try:
            return (
                codigo,
                desc,
                float(self.entrada_compra.get() or 0),
                float(self.entrada_venta.get() or 0),
                float(self.entrada_stock.get() or 0),
                float(self.entrada_minimo.get() or 0),
            )
        except ValueError:
            mostrar_toast(self.frame.winfo_toplevel(), "Verifica los campos numéricos.", "error")
            return None

    def registrar(self):
        datos = self.validar_datos()
        if not datos:
            return
        codigo, desc, compra, venta, stock, minimo = datos
        exito, msj = inventario.crear_producto(
            codigo, desc, self._var_servicio.get(), compra, venta, stock, minimo,
            self.obtener_o_crear_proveedor(), self.obtener_o_crear_categoria(),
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
        datos = self.validar_datos()
        if not datos:
            return
        codigo, desc, compra, venta, stock, minimo = datos
        exito, msj = inventario.actualizar_producto(
            self.id_seleccionado, codigo, desc, self._var_servicio.get(), compra, venta, stock, minimo,
            self.obtener_o_crear_proveedor(), self.obtener_o_crear_categoria(),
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
        if messagebox.askyesno("Confirmar eliminación", "¿Eliminar el artículo seleccionado permanentemente?"):
            exito, msj = inventario.eliminar_producto(self.id_seleccionado)
            if exito:
                mostrar_toast(self.frame.winfo_toplevel(), msj, "exito")
                self.limpiar_formulario()
                self.cargar_datos()
            else:
                messagebox.showerror("Error", msj)
