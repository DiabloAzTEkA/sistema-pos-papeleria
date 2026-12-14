"""Dashboard analítico ultra-ligero con gráficas vectoriales nativas en tk.Canvas (cero Matplotlib)."""
import tkinter as tk

import database.crud_graficas as crud_graficas
import database.crud_inventario as crud_inventario
from gui import tema
from gui.componentes import BotonPlano, EncabezadoModulo, TablaModerna, TarjetaKPI


class PantallaDashboard:
    def __init__(self, frame_padre):
        self.frame = tk.Frame(frame_padre, bg=tema.PANEL)
        self.frame.pack(fill="both", expand=True, padx=18, pady=14)

        self.vista_actual = "graficas"
        self.resumen: dict = {}
        self._datos_semana: tuple[list[str], list[float]] = ([], [])
        self._datos_top: tuple[list[str], list[float]] = ([], [])

        # --- ENCABEZADO ---
        enc = EncabezadoModulo(
            self.frame,
            titulo="Dashboard Analítico",
            subtitulo="Resumen financiero mensual, ventas semanales y alertas operativas",
            color_acento="#7c3aed",
        )
        enc.pack(fill="x", pady=(0, 12))

        self.btn_vista_graf = BotonPlano(
            enc.zona_acciones,
            text="Gráficas",
            bg=tema.PRIMARIO,
            hover=tema.PRIMARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=5,
            command=lambda: self._cambiar_vista("graficas"),
        )
        self.btn_vista_graf.pack(side="left", padx=(0, 6))

        self.btn_vista_stock = BotonPlano(
            enc.zona_acciones,
            text="Stock Bajo",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=5,
            command=lambda: self._cambiar_vista("stock"),
        )
        self.btn_vista_stock.pack(side="left", padx=(0, 6))

        BotonPlano(
            enc.zona_acciones,
            text="Actualizar",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            font=tema.fuente(9, True),
            padx=12,
            pady=5,
            command=self.recargar,
        ).pack(side="left")

        # --- KPIs ---
        kpis = tk.Frame(self.frame, bg=tema.PANEL)
        kpis.pack(fill="x", pady=(0, 12))
        kpis.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_ingresos = TarjetaKPI(kpis, "Ingresos del Mes", "$0.00", tema.EXITO)
        self.kpi_ingresos.grid(row=0, column=0, padx=(0, 8), sticky="nsew")

        self.kpi_gastos = TarjetaKPI(kpis, "Gastos Operativos", "$0.00", tema.PELIGRO)
        self.kpi_gastos.grid(row=0, column=1, padx=4, sticky="nsew")

        self.kpi_ganancia = TarjetaKPI(kpis, "Ganancia Neta", "$0.00", tema.PRIMARIO)
        self.kpi_ganancia.grid(row=0, column=2, padx=4, sticky="nsew")

        self.kpi_ticket = TarjetaKPI(kpis, "Ticket Promedio", "$0.00", tema.ACENTO)
        self.kpi_ticket.grid(row=0, column=3, padx=(8, 0), sticky="nsew")

        # --- CONTENEDOR ---
        self.cuerpo = tk.Frame(self.frame, bg=tema.PANEL)
        self.cuerpo.pack(fill="both", expand=True)

        self.recargar()

    def refrescar(self):
        self.recargar()

    def _cambiar_vista(self, vista: str):
        if vista == self.vista_actual:
            return
        self.vista_actual = vista
        es_graf = vista == "graficas"
        self.btn_vista_graf.set_colores(
            tema.PRIMARIO if es_graf else tema.SECUNDARIO,
            tema.PRIMARIO_HOVER if es_graf else tema.SECUNDARIO_HOVER,
        )
        self.btn_vista_stock.set_colores(
            tema.PRIMARIO if not es_graf else tema.SECUNDARIO,
            tema.PRIMARIO_HOVER if not es_graf else tema.SECUNDARIO_HOVER,
        )
        self._renderizar_cuerpo()

    def recargar(self):
        self.resumen = crud_graficas.obtener_resumen_completo()
        self._datos_semana = crud_graficas.obtener_ventas_semana_actual()
        self._datos_top = crud_graficas.obtener_top_productos(5)

        ventas = self.resumen["ventas_mes"]
        gastos = self.resumen["gastos_mes"]
        ganancia = self.resumen["ganancia_neta"]
        margen = (ganancia / ventas * 100) if ventas > 0 else 0.0
        porc_gasto = (gastos / ventas * 100) if ventas > 0 else 0.0

        self.kpi_ingresos.actualizar(
            f"${ventas:,.2f}", f"{self.resumen['tickets_mes']:,} ventas este mes", tema.EXITO
        )
        self.kpi_gastos.actualizar(
            f"${gastos:,.2f}", f"{porc_gasto:.1f}% sobre ingresos", tema.PELIGRO
        )
        self.kpi_ganancia.actualizar(
            f"${ganancia:,.2f}",
            f"Margen neto: {margen:.1f}%",
            tema.EXITO if ganancia >= 0 else tema.PELIGRO,
        )
        self.kpi_ticket.actualizar(
            f"${self.resumen['ticket_promedio']:,.2f}",
            f"Hoy: ${self.resumen['ventas_hoy']:,.2f} ({self.resumen['tickets_hoy']} tks)",
            tema.ACENTO,
        )
        self.btn_vista_stock.configure(text=f"Stock Bajo ({self.resumen['stock_bajo']})")
        self._renderizar_cuerpo()

    def _renderizar_cuerpo(self):
        for w in self.cuerpo.winfo_children():
            w.destroy()
        if self.vista_actual == "graficas":
            self._construir_graficas()
        else:
            self._construir_tabla_stock()

    # --- GRÁFICAS VECTORIALES NATIVAS (INSTANTÁNEAS < 5 ms) ---
    def _tarjeta_grafica(self, padre, titulo: str, row: int, col: int, colspan: int = 1) -> tk.Canvas:
        card = tk.Frame(
            padre, bg=tema.TARJETA, highlightthickness=1, highlightbackground=tema.BORDE
        )
        card.grid(row=row, column=col, columnspan=colspan, padx=5, pady=5, sticky="nsew")
        tk.Label(
            card, text=titulo, font=tema.fuente(10, True), fg=tema.TEXTO, bg=tema.TARJETA, anchor="w"
        ).pack(fill="x", padx=14, pady=(10, 4))
        canvas = tk.Canvas(card, bg=tema.TARJETA, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        return canvas

    def _construir_graficas(self):
        grid = tk.Frame(self.cuerpo, bg=tema.PANEL)
        grid.pack(fill="both", expand=True)
        grid.grid_columnconfigure((0, 1), weight=1)
        grid.grid_rowconfigure((0, 1), weight=1)

        c_sem = self._tarjeta_grafica(grid, "Ventas de la Semana Actual (Lun – Dom)", 0, 0, colspan=2)
        c_top = self._tarjeta_grafica(grid, "Top 5 Productos Más Vendidos", 1, 0)
        c_don = self._tarjeta_grafica(grid, "Proporción Financiera del Mes", 1, 1)

        c_sem.bind("<Configure>", lambda _e: self._dibujar_barras_semana(c_sem))
        c_top.bind("<Configure>", lambda _e: self._dibujar_top_productos(c_top))
        c_don.bind("<Configure>", lambda _e: self._dibujar_dona(c_don))

    def _dibujar_barras_semana(self, c: tk.Canvas):
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120 or h < 80:
            return

        dias, totales = self._datos_semana
        pad_l, pad_r, pad_t, pad_b = 64, 24, 24, 30
        plot_w = max(10, w - pad_l - pad_r)
        plot_h = max(10, h - pad_t - pad_b)
        max_val = max(totales) if totales and max(totales) > 0 else 100.0

        # Líneas guía horizontales
        for i in range(5):
            frac = i / 4
            y = pad_t + plot_h * (1 - frac)
            c.create_line(pad_l, y, w - pad_r, y, fill=tema.BORDE, dash=(3, 3))
            c.create_text(
                pad_l - 8, y, text=f"${max_val * frac:,.0f}", anchor="e",
                fill=tema.TEXTO_SUAVE, font=tema.fuente(8),
            )

        if not dias:
            return
        paso = plot_w / len(dias)
        bar_w = min(56, paso * 0.52)
        pico = max(totales)

        for idx, (dia, val) in enumerate(zip(dias, totales)):
            cx = pad_l + paso * (idx + 0.5)
            bar_h = (val / max_val) * plot_h if max_val > 0 else 0
            y1 = pad_t + plot_h
            y0 = y1 - bar_h
            color = tema.EXITO if (val == pico and val > 0) else tema.PRIMARIO
            if bar_h > 0:
                c.create_rectangle(cx - bar_w / 2, y0, cx + bar_w / 2, y1, fill=color, outline="")
                c.create_text(
                    cx, y0 - 10, text=f"${val:,.0f}", fill=tema.TEXTO, font=tema.fuente(8, True)
                )
            c.create_text(cx, y1 + 14, text=dia, fill=tema.TEXTO_SECUNDARIO, font=tema.fuente(9))

    def _dibujar_top_productos(self, c: tk.Canvas):
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120 or h < 80:
            return

        productos, cantidades = self._datos_top
        if not productos:
            c.create_text(w / 2, h / 2, text="Sin ventas registradas aún", fill=tema.TEXTO_SUAVE, font=tema.fuente(10))
            return

        pad_l = min(195, int(w * 0.44))
        pad_r, pad_t, pad_b = 46, 12, 12
        plot_w = max(20, w - pad_l - pad_r)
        plot_h = max(20, h - pad_t - pad_b)
        max_c = max(cantidades) or 1.0
        paleta = ("#4f46e5", "#6366f1", "#38bdf8", "#0ea5e9", "#10b981")

        paso = plot_h / len(productos)
        bar_h = min(22, paso * 0.58)

        for idx, (nombre, cant) in enumerate(zip(productos, cantidades)):
            cy = pad_t + paso * (idx + 0.5)
            bw = (cant / max_c) * plot_w
            c.create_text(
                pad_l - 10, cy, text=nombre, anchor="e", fill=tema.TEXTO_SECUNDARIO, font=tema.fuente(8)
            )
            c.create_rectangle(pad_l, cy - bar_h / 2, pad_l + plot_w, cy + bar_h / 2, fill=tema.INPUT_BG, outline="")
            c.create_rectangle(
                pad_l, cy - bar_h / 2, pad_l + max(3, bw), cy + bar_h / 2,
                fill=paleta[idx % len(paleta)], outline="",
            )
            c.create_text(
                pad_l + bw + 8, cy, text=f"{cant:g}", anchor="w", fill=tema.TEXTO, font=tema.fuente(8, True)
            )

    def _dibujar_dona(self, c: tk.Canvas):
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120 or h < 80:
            return

        ventas = max(0.0, float(self.resumen.get("ventas_mes", 0.0)))
        gastos = max(0.0, float(self.resumen.get("gastos_mes", 0.0)))
        total = ventas + gastos
        if total <= 0:
            c.create_text(w / 2, h / 2, text="Esperando transacciones del mes...", fill=tema.TEXTO_SUAVE, font=tema.fuente(10))
            return

        radio = min(w * 0.28, h * 0.40)
        cx = w * 0.36
        cy = h * 0.50
        x0, y0, x1, y1 = cx - radio, cy - radio, cx + radio, cy + radio

        ang_v = (ventas / total) * 359.9
        ang_g = 359.9 - ang_v
        if ventas > 0:
            c.create_arc(x0, y0, x1, y1, start=90, extent=-ang_v, fill=tema.EXITO, outline=tema.TARJETA, width=2)
        if gastos > 0:
            c.create_arc(x0, y0, x1, y1, start=90 - ang_v, extent=-ang_g, fill=tema.PELIGRO, outline=tema.TARJETA, width=2)

        r_in = radio * 0.58
        c.create_oval(cx - r_in, cy - r_in, cx + r_in, cy + r_in, fill=tema.TARJETA, outline="")

        neto = ventas - gastos
        c.create_text(cx, cy - 8, text="Neto", fill=tema.TEXTO_SUAVE, font=tema.fuente(8))
        c.create_text(
            cx, cy + 9, text=f"${neto:,.0f}",
            fill=tema.EXITO if neto >= 0 else tema.PELIGRO,
            font=tema.fuente(10, True),
        )

        # Leyenda limpia a la derecha
        lx = cx + radio + 28
        porc_v = ventas / total * 100
        porc_g = gastos / total * 100
        for i, (color, lbl, val, pct) in enumerate(
            [
                (tema.EXITO, "Ingresos", ventas, porc_v),
                (tema.PELIGRO, "Gastos", gastos, porc_g),
            ]
        ):
            ly = cy - 24 + i * 44
            c.create_rectangle(lx, ly - 5, lx + 10, ly + 5, fill=color, outline="")
            c.create_text(lx + 18, ly - 4, text=f"{lbl} ({pct:.1f}%)", anchor="w", fill=tema.TEXTO_SECUNDARIO, font=tema.fuente(9, True))
            c.create_text(lx + 18, ly + 12, text=f"${val:,.2f}", anchor="w", fill=tema.TEXTO_SUAVE, font=tema.fuente(8))

    def _construir_tabla_stock(self):
        tabla = TablaModerna(
            self.cuerpo,
            columnas=[
                ("id", "ID", 60, "center"),
                ("codigo", "Código", 130, "center"),
                ("desc", "Artículo", 320, "w"),
                ("cat", "Categoría", 140, "w"),
                ("actual", "Stock Actual", 100, "e"),
                ("min", "Stock Mínimo", 100, "e"),
                ("estado", "Nivel", 110, "center"),
            ],
            placeholder_busqueda="Filtrar alertas por código, nombre o categoría...",
            tam_pagina=25,
            nombre_export="alertas_stock_bajo",
            altura=14,
        )
        tabla.pack(fill="both", expand=True)

        bajos = crud_inventario.obtener_productos_stock_bajo(200)
        filas = []
        tags = []
        for p in bajos:
            stock, minimo = float(p[3]), float(p[4])
            filas.append((p[0], p[1], p[2], p[5], f"{stock:g}", f"{minimo:g}", "AGOTADO" if stock <= 0 else "STOCK BAJO"))
            tags.append("critico" if stock <= 0 else "aviso")
        tabla.cargar_datos(filas, metas=tags, tags_fn=lambda _v, m: m)
