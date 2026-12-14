"""Componentes nativos Tkinter/ttk ultra-rápidos y minimalistas para Pape POS."""
import csv
import re
import tkinter as tk
from tkinter import filedialog, ttk
from typing import Callable

from database.seguridad import sanitizar_celda_csv
from gui import tema

_RE_NUMERO = re.compile(r"^-?\$?\s*[\d,]+(\.\d+)?\s*%?$")


def _clave_orden(valor):
    texto = str(valor or "").strip()
    if not texto:
        return (1, "")
    if _RE_NUMERO.match(texto):
        limpio = texto.replace("$", "").replace(",", "").replace("%", "").strip()
        try:
            return (0, float(limpio))
        except ValueError:
            pass
    return (1, texto.lower())


def centrar_ventana(win: tk.Misc, ancho: int, alto: int) -> None:
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = max(0, (sw - ancho) // 2)
    y = max(0, (sh - alto) // 2)
    win.geometry(f"{ancho}x{alto}+{x}+{y}")
    tema.aplicar_barra_titulo_oscura(win)
    win.after(10, lambda: tema.aplicar_barra_titulo_oscura(win))


class BotonPlano(tk.Button):
    """Botón nativo ligero con hover determinista y texto que jamás se vuelve negro."""

    def __init__(
        self,
        master,
        text: str = "",
        *,
        bg: str = tema.PRIMARIO,
        hover: str = tema.PRIMARIO_HOVER,
        fg: str = "#ffffff",
        font: tuple | None = None,
        padx: int = 12,
        pady: int = 6,
        anchor: str = "center",
        border_color: str | None = None,
        command=None,
        state: str = "normal",
        **kwargs,
    ):
        self._bg_normal = bg
        self._bg_hover = hover
        self._fg_normal = fg
        self._hover_activo = False

        kw_borde = {}
        if border_color:
            kw_borde = {
                "highlightthickness": 1,
                "highlightbackground": border_color,
                "highlightcolor": border_color,
            }
        else:
            kw_borde = {"highlightthickness": 0}

        super().__init__(
            master,
            text=text,
            bg=bg if state == "normal" else tema.DESHABILITADO_BG,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            disabledforeground=tema.DESHABILITADO_FG,
            font=font or tema.fuente(10, True),
            relief="flat",
            bd=0,
            padx=padx,
            pady=pady,
            anchor=anchor,
            cursor="hand2" if state == "normal" else "arrow",
            command=command,
            state=state,
            **kw_borde,
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")

    def _on_enter(self, _e=None):
        if str(self.cget("state")) == "normal":
            self._hover_activo = True
            super().configure(bg=self._bg_hover, fg=self._fg_normal)

    def _on_leave(self, _e=None):
        self._hover_activo = False
        if str(self.cget("state")) == "normal":
            super().configure(bg=self._bg_normal, fg=self._fg_normal)

    def set_colores(self, bg: str, hover: str, fg: str = "#ffffff", font: tuple | None = None):
        self._bg_normal = bg
        self._bg_hover = hover
        self._fg_normal = fg
        est = str(self.cget("state"))
        fondo = (
            tema.DESHABILITADO_BG
            if est == "disabled"
            else (hover if self._hover_activo else bg)
        )
        kw = {
            "bg": fondo,
            "fg": fg,
            "activebackground": hover,
            "activeforeground": fg,
        }
        if font is not None:
            kw["font"] = font
        super().configure(**kw)

    def set_estado(self, estado: str):
        if estado == "disabled":
            self._hover_activo = False
            super().configure(state="disabled", bg=tema.DESHABILITADO_BG, cursor="arrow")
        else:
            super().configure(
                state="normal",
                bg=self._bg_normal,
                fg=self._fg_normal,
                cursor="hand2",
            )


class EntradaModerna(tk.Frame):
    """Campo de entrada nativo con borde 1px, foco índigo y placeholder limpio."""

    def __init__(
        self,
        master,
        *,
        placeholder: str = "",
        show: str = "",
        font: tuple | None = None,
        justify: str = "left",
        state: str = "normal",
        validate: str | None = None,
        validatecommand=None,
        width: int | None = None,
        pady: int = 6,
    ):
        super().__init__(
            master,
            bg=tema.INPUT_BG,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
            highlightcolor=tema.BORDE_ACTIVO,
        )
        self._placeholder = placeholder
        self._show_real = show
        self._es_placeholder = False
        self._validate = validate
        self._validatecommand = validatecommand

        kw = {}
        if width is not None:
            kw["width"] = width
        if validate and validatecommand:
            kw["validate"] = validate
            kw["validatecommand"] = validatecommand

        self.entry = tk.Entry(
            self,
            bg=tema.INPUT_BG,
            fg=tema.TEXTO,
            insertbackground=tema.TEXTO,
            readonlybackground=tema.INPUT_BG,
            disabledbackground=tema.DESHABILITADO_BG,
            disabledforeground=tema.DESHABILITADO_FG,
            selectbackground=tema.PRIMARIO,
            selectforeground="#ffffff",
            relief="flat",
            bd=0,
            font=font or tema.fuente(10),
            justify=justify,
            show=show,
            **kw,
        )
        self.entry.pack(fill="both", expand=True, padx=8, pady=pady)

        self.entry.bind("<FocusIn>", self._al_enfocar, add="+")
        self.entry.bind("<FocusOut>", self._al_desenfocar, add="+")

        if placeholder and state == "normal":
            self._mostrar_placeholder()
        if state != "normal":
            self.set_state(state)

    def _pausar_validacion(self, activa: bool):
        if self._validate and self._validatecommand:
            self.entry.configure(validate=self._validate if activa else "none")

    def _mostrar_placeholder(self):
        if not self._placeholder:
            return
        est_prev = str(self.entry.cget("state"))
        if est_prev == "readonly":
            self.entry.configure(state="normal")
        self._pausar_validacion(False)
        self.entry.delete(0, "end")
        self.entry.configure(show="", fg=tema.TEXTO_SUAVE)
        self.entry.insert(0, self._placeholder)
        self._pausar_validacion(True)
        self._es_placeholder = True
        if est_prev == "readonly":
            self.entry.configure(state="readonly")

    def _ocultar_placeholder(self):
        if not self._es_placeholder:
            return
        self._pausar_validacion(False)
        self.entry.delete(0, "end")
        self.entry.configure(show=self._show_real, fg=tema.TEXTO)
        self._pausar_validacion(True)
        self._es_placeholder = False

    def _al_enfocar(self, _e=None):
        self.configure(highlightbackground=tema.BORDE_ACTIVO)
        if str(self.entry.cget("state")) == "normal":
            self._ocultar_placeholder()

    def _al_desenfocar(self, _e=None):
        self.configure(highlightbackground=tema.BORDE)
        if str(self.entry.cget("state")) == "normal" and not self.entry.get():
            self._mostrar_placeholder()

    def get(self) -> str:
        return "" if self._es_placeholder else self.entry.get()

    def set(self, texto: str) -> None:
        est_prev = str(self.entry.cget("state"))
        if est_prev != "normal":
            self.entry.configure(state="normal")
        self._pausar_validacion(False)
        self.entry.delete(0, "end")
        self._es_placeholder = False
        if texto:
            self.entry.configure(show=self._show_real, fg=tema.TEXTO)
            self.entry.insert(0, texto)
        elif self._placeholder and self.focus_get() is not self.entry:
            self._mostrar_placeholder()
        else:
            self.entry.configure(show=self._show_real, fg=tema.TEXTO)
        self._pausar_validacion(True)
        if est_prev != "normal":
            self.entry.configure(state=est_prev)

    def clear(self) -> None:
        self.set("")

    def delete(self, first, last=None):
        self.clear()

    def insert(self, index, texto):
        self.set(str(texto))

    def set_show(self, show: str) -> None:
        self._show_real = show
        if not self._es_placeholder:
            self.entry.configure(show=show)

    def set_placeholder(self, texto: str) -> None:
        self._placeholder = texto
        if self._es_placeholder or not self.get():
            self._mostrar_placeholder()

    def set_state(self, estado: str) -> None:
        self.entry.configure(state=estado)

    def focus_input(self) -> None:
        self.entry.focus_set()

    def bind_input(self, secuencia: str, func):
        self.entry.bind(secuencia, func, add="+")


class EncabezadoModulo(tk.Frame):
    """Encabezado limpio y minimalista sin bloques recargados."""

    def __init__(
        self,
        master,
        titulo: str,
        subtitulo: str = "",
        color_acento: str = tema.PRIMARIO,
    ):
        super().__init__(master, bg=tema.PANEL)
        fila = tk.Frame(self, bg=tema.PANEL)
        fila.pack(fill="x")

        # Barra vertical minimalista de acento (3px)
        tk.Frame(fila, bg=color_acento, width=4).pack(side="left", fill="y", padx=(0, 12), pady=2)

        izq = tk.Frame(fila, bg=tema.PANEL)
        izq.pack(side="left", fill="x", expand=True)
        tk.Label(
            izq, text=titulo, font=tema.fuente(16, True), fg=tema.TEXTO, bg=tema.PANEL, anchor="w"
        ).pack(fill="x")
        if subtitulo:
            tk.Label(
                izq,
                text=subtitulo,
                font=tema.fuente(9),
                fg=tema.TEXTO_SUAVE,
                bg=tema.PANEL,
                anchor="w",
            ).pack(fill="x", pady=(1, 0))

        self.zona_acciones = tk.Frame(fila, bg=tema.PANEL)
        self.zona_acciones.pack(side="right")

        tk.Frame(self, bg=tema.BORDE, height=1).pack(fill="x", pady=(10, 0))


class TarjetaKPI(tk.Frame):
    """Tarjeta KPI ligera con borde 1px y acento lateral."""

    def __init__(
        self,
        master,
        titulo: str,
        valor: str,
        color_acento: str = tema.PRIMARIO,
        subtitulo: str = "",
        compacta: bool = False,
    ):
        super().__init__(
            master,
            bg=tema.TARJETA,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        self._barra = tk.Frame(self, bg=color_acento, width=3)
        self._barra.pack(side="left", fill="y")

        cuerpo = tk.Frame(self, bg=tema.TARJETA)
        cuerpo.pack(side="left", fill="both", expand=True, padx=12, pady=8 if compacta else 10)

        tk.Label(
            cuerpo,
            text=titulo,
            font=tema.fuente(9),
            fg=tema.TEXTO_SUAVE,
            bg=tema.TARJETA,
            anchor="w",
        ).pack(fill="x")

        self.lbl_valor = tk.Label(
            cuerpo,
            text=valor,
            font=tema.fuente(16 if compacta else 20, True),
            fg=tema.TEXTO,
            bg=tema.TARJETA,
            anchor="w",
        )
        self.lbl_valor.pack(fill="x", pady=(1, 0))

        self.lbl_sub = tk.Label(
            cuerpo,
            text=subtitulo,
            font=tema.fuente(8),
            fg=color_acento if subtitulo else tema.TEXTO_SUAVE,
            bg=tema.TARJETA,
            anchor="w",
        )
        if subtitulo:
            self.lbl_sub.pack(fill="x", pady=(1, 0))

    def actualizar(self, valor: str, subtitulo: str | None = None, color: str | None = None):
        self.lbl_valor.configure(text=valor)
        if color:
            self._barra.configure(bg=color)
            self.lbl_sub.configure(fg=color)
        if subtitulo is not None:
            self.lbl_sub.configure(text=subtitulo)
            if subtitulo and not self.lbl_sub.winfo_ismapped():
                self.lbl_sub.pack(fill="x", pady=(1, 0))


class TarjetaFormulario(tk.Frame):
    """Panel lateral minimalista para formularios CRUD."""

    def __init__(self, master, titulo: str, subtitulo: str = "", ancho: int = 310):
        super().__init__(
            master,
            bg=tema.TARJETA,
            width=ancho,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        self.pack_propagate(False)

        cab = tk.Frame(self, bg=tema.TARJETA)
        cab.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(
            cab, text=titulo, font=tema.fuente(12, True), fg=tema.TEXTO, bg=tema.TARJETA, anchor="w"
        ).pack(fill="x")
        if subtitulo:
            tk.Label(
                cab,
                text=subtitulo,
                font=tema.fuente(8),
                fg=tema.TEXTO_SUAVE,
                bg=tema.TARJETA,
                anchor="w",
            ).pack(fill="x", pady=(1, 0))

        tk.Frame(self, bg=tema.BORDE, height=1).pack(fill="x", padx=14, pady=(0, 6))

        self.cuerpo = tk.Frame(self, bg=tema.TARJETA)
        self.cuerpo.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    def etiqueta(self, texto: str, parent=None) -> tk.Label:
        destino = parent or self.cuerpo
        lbl = tk.Label(
            destino,
            text=texto,
            font=tema.fuente(9, True),
            fg=tema.TEXTO_SECUNDARIO,
            bg=destino.cget("bg"),
            anchor="w",
        )
        lbl.pack(fill="x", pady=(7, 2))
        return lbl

    def entrada(self, placeholder: str = "", parent=None, **kwargs) -> EntradaModerna:
        destino = parent or self.cuerpo
        e = EntradaModerna(destino, placeholder=placeholder, **kwargs)
        e.pack(fill="x", pady=(0, 2))
        return e


class TablaModerna(tk.Frame):
    """Tabla nativa ttk.Treeview con búsqueda debounced, filtros, ordenamiento, paginación y CSV seguro."""

    def __init__(
        self,
        master,
        columnas: list[tuple[str, str, int, str]],
        *,
        mostrar_busqueda: bool = True,
        placeholder_busqueda: str = "Buscar...",
        filtros: list[tuple[str, Callable | None]] | None = None,
        paginada: bool = True,
        tam_pagina: int = 50,
        permitir_exportar: bool = True,
        nombre_export: str = "reporte",
        altura: int = 12,
        on_seleccion: Callable | None = None,
        on_doble_clic: Callable | None = None,
        on_suprimir: Callable | None = None,
    ):
        super().__init__(
            master,
            bg=tema.TARJETA,
            highlightthickness=1,
            highlightbackground=tema.BORDE,
        )
        tema.aplicar_estilos_globales(self.winfo_toplevel())

        self.columnas_cfg = columnas
        self.paginada = paginada
        self.tam_pagina = tam_pagina
        self.nombre_export = nombre_export
        self.on_seleccion = on_seleccion
        self.on_doble_clic = on_doble_clic
        self.on_suprimir = on_suprimir

        self._registros_todos: list[dict] = []
        self._registros_filtrados: list[dict] = []
        self._pagina_actual = 0
        self._col_orden: int | None = None
        self._orden_desc = False
        self._filtro_predicado: Callable | None = None
        self._after_busqueda = None
        self._silenciar_seleccion = False
        self._botones_filtro: list[tuple[BotonPlano, Callable | None]] = []
        self.entrada_busqueda: EntradaModerna | None = None
        self.lbl_contador: tk.Label | None = None

        if mostrar_busqueda or filtros or permitir_exportar:
            self._construir_toolbar(mostrar_busqueda, placeholder_busqueda, filtros, permitir_exportar)

        # Contenedor del Treeview
        cont_tv = tk.Frame(
            self, bg=tema.TABLA_BG, highlightthickness=1, highlightbackground=tema.BORDE_SUAVE
        )
        cont_tv.pack(fill="both", expand=True, padx=10, pady=(8 if not (mostrar_busqueda or filtros or permitir_exportar) else 4, 8))
        cont_tv.grid_rowconfigure(0, weight=1)
        cont_tv.grid_columnconfigure(0, weight=1)

        claves = [c[0] for c in columnas]
        self.tree = ttk.Treeview(
            cont_tv,
            columns=claves,
            show="headings",
            height=altura,
            style="Pape.Treeview",
            selectmode="browse",
        )
        for idx, (clave, titulo, ancho, ancla) in enumerate(columnas):
            self.tree.heading(
                clave, text=titulo, anchor=ancla, command=lambda i=idx: self._ordenar_por(i)
            )
            self.tree.column(
                clave, width=ancho, minwidth=min(ancho, 48), anchor=ancla, stretch=(ancla == "w")
            )

        scroll_y = ttk.Scrollbar(
            cont_tv, orient="vertical", command=self.tree.yview, style="Pape.Vertical.TScrollbar"
        )
        scroll_x = ttk.Scrollbar(
            cont_tv, orient="horizontal", command=self.tree.xview, style="Pape.Horizontal.TScrollbar"
        )
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        self.tree.tag_configure("par", background=tema.TABLA_FILA_PAR, foreground=tema.TEXTO)
        self.tree.tag_configure("impar", background=tema.TABLA_FILA_IMPAR, foreground=tema.TEXTO)
        self.tree.tag_configure("critico", background=tema.PELIGRO_FONDO, foreground="#fca5a5")
        self.tree.tag_configure("aviso", background=tema.AVISO_FONDO, foreground="#fcd34d")
        self.tree.tag_configure("exito", background=tema.EXITO_FONDO, foreground="#6ee7b7")
        self.tree.tag_configure("info", background="#15253e", foreground="#7dd3fc")

        self._lbl_vacio = tk.Label(
            cont_tv,
            text="Sin registros para mostrar",
            font=tema.fuente(10),
            fg=tema.TEXTO_SUAVE,
            bg=tema.TABLA_BG,
        )

        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.tree.bind("<Double-1>", self._al_doble_clic)
        self.tree.bind("<Return>", self._al_doble_clic)
        self.tree.bind("<Delete>", self._al_suprimir)

        if paginada:
            self._construir_paginacion()

    def _construir_toolbar(self, mostrar_busqueda, placeholder, filtros, permitir_exportar):
        barra = tk.Frame(self, bg=tema.TARJETA)
        barra.pack(fill="x", padx=10, pady=(10, 4))

        if mostrar_busqueda:
            caja = tk.Frame(barra, bg=tema.TARJETA)
            caja.pack(side="left", fill="x", expand=True, padx=(0, 8))

            self.entrada_busqueda = EntradaModerna(caja, placeholder=placeholder, pady=5)
            self.entrada_busqueda.pack(side="left", fill="x", expand=True)
            self.entrada_busqueda.bind_input("<KeyRelease>", self._programar_filtro)

            BotonPlano(
                caja,
                text="✕",
                bg=tema.SECUNDARIO,
                hover=tema.SECUNDARIO_HOVER,
                fg=tema.TEXTO_SECUNDARIO,
                font=tema.fuente(9, True),
                padx=8,
                pady=5,
                command=self.limpiar_busqueda,
            ).pack(side="left", padx=(4, 0))

        if filtros:
            marco_f = tk.Frame(
                barra, bg=tema.INPUT_BG, highlightthickness=1, highlightbackground=tema.BORDE
            )
            marco_f.pack(side="left", padx=(0, 8))
            for idx, (texto, pred) in enumerate(filtros):
                activo = idx == 0
                btn = BotonPlano(
                    marco_f,
                    text=texto,
                    bg=tema.PRIMARIO if activo else tema.INPUT_BG,
                    hover=tema.PRIMARIO_HOVER if activo else tema.TARJETA_HOVER,
                    fg="#ffffff" if activo else tema.TEXTO_SUAVE,
                    font=tema.fuente(9, True),
                    padx=9,
                    pady=4,
                    command=lambda p=pred, i=idx: self._aplicar_filtro_rapido(i, p),
                )
                btn.pack(side="left", padx=2, pady=2)
                self._botones_filtro.append((btn, pred))

        self.lbl_contador = tk.Label(
            barra,
            text="0 registros",
            font=tema.fuente(9, True),
            fg=tema.TEXTO_SECUNDARIO,
            bg=tema.INPUT_BG,
            padx=9,
            pady=5,
        )
        self.lbl_contador.pack(side="right", padx=(6, 0))

        if permitir_exportar:
            BotonPlano(
                barra,
                text="Exportar CSV",
                bg=tema.SECUNDARIO,
                hover=tema.SECUNDARIO_HOVER,
                fg=tema.TEXTO,
                font=tema.fuente(9, True),
                padx=10,
                pady=5,
                command=self.exportar_csv,
            ).pack(side="right")

    def _construir_paginacion(self):
        pie = tk.Frame(self, bg=tema.TARJETA)
        pie.pack(fill="x", padx=10, pady=(0, 8))

        self.lbl_rango = tk.Label(
            pie, text="Mostrando 0 de 0", font=tema.fuente(9), fg=tema.TEXTO_SUAVE, bg=tema.TARJETA
        )
        self.lbl_rango.pack(side="left")

        cont = tk.Frame(pie, bg=tema.TARJETA)
        cont.pack(side="right")

        tk.Label(
            cont, text="Filas:", font=tema.fuente(9), fg=tema.TEXTO_SUAVE, bg=tema.TARJETA
        ).pack(side="left", padx=(0, 4))

        self._var_tam = tk.StringVar(value=str(self.tam_pagina))
        combo = ttk.Combobox(
            cont,
            textvariable=self._var_tam,
            values=("25", "50", "100"),
            state="readonly",
            width=4,
            style="Pape.TCombobox",
        )
        combo.pack(side="left", padx=(0, 10))
        combo.bind("<<ComboboxSelected>>", lambda _e: self._cambiar_tam_pagina(self._var_tam.get()))

        self.btn_primera = BotonPlano(
            cont, text="⏮", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, padx=7, pady=3,
            command=lambda: self._ir_pagina(0),
        )
        self.btn_primera.pack(side="left", padx=2)

        self.btn_ant = BotonPlano(
            cont, text="‹ Anterior", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, font=tema.fuente(9, True),
            padx=9, pady=3, command=lambda: self._ir_pagina(self._pagina_actual - 1),
        )
        self.btn_ant.pack(side="left", padx=2)

        self.lbl_pagina = tk.Label(
            cont, text="1 / 1", font=tema.fuente(9, True), fg=tema.TEXTO, bg=tema.TARJETA, width=8
        )
        self.lbl_pagina.pack(side="left", padx=4)

        self.btn_sig = BotonPlano(
            cont, text="Siguiente ›", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, font=tema.fuente(9, True),
            padx=9, pady=3, command=lambda: self._ir_pagina(self._pagina_actual + 1),
        )
        self.btn_sig.pack(side="left", padx=2)

        self.btn_ultima = BotonPlano(
            cont, text="⏭", bg=tema.SECUNDARIO, hover=tema.SECUNDARIO_HOVER, padx=7, pady=3,
            command=lambda: self._ir_pagina(self._total_paginas() - 1),
        )
        self.btn_ultima.pack(side="left", padx=2)

    # --- API PÚBLICA ---
    def cargar_datos(
        self,
        filas: list[tuple],
        *,
        metas: list | None = None,
        tags_fn: Callable[[tuple, object], str | None] | None = None,
        mantener_pagina: bool = False,
    ) -> None:
        registros = []
        for idx, valores in enumerate(filas):
            meta = metas[idx] if metas is not None else None
            tag = tags_fn(valores, meta) if tags_fn else None
            registros.append(
                {
                    "valores": tuple(valores),
                    "meta": meta,
                    "tag": tag,
                    "texto": " ".join(str(v).lower() for v in valores),
                }
            )
        self._registros_todos = registros
        if not mantener_pagina:
            self._pagina_actual = 0
        self._recalcular_y_renderizar()

    def limpiar_seleccion(self) -> None:
        self._silenciar_seleccion = True
        try:
            sel = self.tree.selection()
            if sel:
                self.tree.selection_remove(sel)
            self.tree.focus("")
        finally:
            self._silenciar_seleccion = False

    def limpiar_busqueda(self) -> None:
        if self.entrada_busqueda is not None:
            self.entrada_busqueda.clear()
        self._pagina_actual = 0
        self._recalcular_y_renderizar()

    def enfocar_busqueda(self) -> None:
        if self.entrada_busqueda is not None:
            self.entrada_busqueda.focus_input()

    def enfocar_primera_fila(self) -> None:
        hijos = self.tree.get_children()
        if not hijos:
            return
        self.tree.focus_set()
        self.tree.focus(hijos[0])
        self.tree.selection_set(hijos[0])

    def obtener_seleccion(self) -> tuple[tuple, object] | None:
        sel = self.tree.selection()
        if not sel:
            return None
        try:
            idx = int(sel[0])
            reg = self._registros_filtrados[idx]
            return reg["valores"], reg["meta"]
        except (ValueError, IndexError):
            return None

    def exportar_csv(self) -> None:
        if not self._registros_filtrados:
            return
        ruta = filedialog.asksaveasfilename(
            title="Exportar tabla a CSV",
            defaultextension=".csv",
            initialfile=f"{self.nombre_export}.csv",
            filetypes=[("Archivo CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return
        encabezados = [sanitizar_celda_csv(c[1]) for c in self.columnas_cfg]
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(encabezados)
            for reg in self._registros_filtrados:
                writer.writerow([sanitizar_celda_csv(c) for c in reg["valores"]])
        mostrar_toast(
            self.winfo_toplevel(),
            f"Exportado: {len(self._registros_filtrados):,} filas a CSV",
            "exito",
        )

    # --- FILTRADO, ORDENAMIENTO Y RENDER ---
    def _programar_filtro(self, _event=None):
        if self._after_busqueda:
            try:
                self.after_cancel(self._after_busqueda)
            except Exception:
                pass
        self._after_busqueda = self.after(100, self._ejecutar_filtro_busqueda)

    def _ejecutar_filtro_busqueda(self):
        self._after_busqueda = None
        self._pagina_actual = 0
        self._recalcular_y_renderizar()

    def _aplicar_filtro_rapido(self, indice: int, predicado: Callable | None):
        self._filtro_predicado = predicado
        for idx, (btn, _) in enumerate(self._botones_filtro):
            activo = idx == indice
            btn.set_colores(
                bg=tema.PRIMARIO if activo else tema.INPUT_BG,
                hover=tema.PRIMARIO_HOVER if activo else tema.TARJETA_HOVER,
                fg="#ffffff" if activo else tema.TEXTO_SUAVE,
            )
        self._pagina_actual = 0
        self._recalcular_y_renderizar()

    def _ordenar_por(self, col_idx: int):
        if self._col_orden == col_idx:
            self._orden_desc = not self._orden_desc
        else:
            self._col_orden = col_idx
            self._orden_desc = False

        for idx, (clave, titulo, _, ancla) in enumerate(self.columnas_cfg):
            flecha = ("  ▼" if self._orden_desc else "  ▲") if idx == self._col_orden else ""
            self.tree.heading(clave, text=f"{titulo}{flecha}", anchor=ancla)

        self._pagina_actual = 0
        self._recalcular_y_renderizar()

    def _recalcular_y_renderizar(self):
        termino = (
            self.entrada_busqueda.get().strip().lower()
            if self.entrada_busqueda is not None
            else ""
        )
        palabras = termino.split() if termino else []

        filtrados = self._registros_todos
        if self._filtro_predicado is not None:
            filtrados = [r for r in filtrados if self._filtro_predicado(r["valores"], r["meta"])]
        if palabras:
            filtrados = [r for r in filtrados if all(p in r["texto"] for p in palabras)]

        if self._col_orden is not None:
            idx = self._col_orden
            filtrados = sorted(
                filtrados,
                key=lambda r: _clave_orden(r["valores"][idx]),
                reverse=self._orden_desc,
            )

        self._registros_filtrados = filtrados
        total_pag = self._total_paginas()
        if self._pagina_actual >= total_pag:
            self._pagina_actual = max(0, total_pag - 1)
        self._renderizar_pagina()

    def _total_paginas(self) -> int:
        if not self.paginada:
            return 1
        return max(1, (len(self._registros_filtrados) + self.tam_pagina - 1) // self.tam_pagina)

    def _cambiar_tam_pagina(self, valor: str):
        self.tam_pagina = int(valor)
        self._pagina_actual = 0
        self._renderizar_pagina()

    def _ir_pagina(self, pagina: int):
        total_pag = self._total_paginas()
        nueva = max(0, min(pagina, total_pag - 1))
        if nueva != self._pagina_actual:
            self._pagina_actual = nueva
            self._renderizar_pagina()

    def _renderizar_pagina(self):
        self._silenciar_seleccion = True
        try:
            hijos = self.tree.get_children()
            if hijos:
                self.tree.delete(*hijos)

            total = len(self._registros_filtrados)
            if self.lbl_contador is not None:
                sufijo = "registro" if total == 1 else "registros"
                self.lbl_contador.configure(text=f"{total:,} {sufijo}")

            if total == 0:
                self._lbl_vacio.place(relx=0.5, rely=0.52, anchor="center")
            else:
                self._lbl_vacio.place_forget()

            if self.paginada:
                inicio = self._pagina_actual * self.tam_pagina
                fin = min(inicio + self.tam_pagina, total)
            else:
                inicio, fin = 0, total

            insert = self.tree.insert
            for i in range(inicio, fin):
                reg = self._registros_filtrados[i]
                base_tag = reg["tag"] if reg["tag"] else ("par" if i % 2 == 0 else "impar")
                insert("", "end", iid=str(i), values=reg["valores"], tags=(base_tag,))

            if self.paginada:
                total_pag = self._total_paginas()
                if total == 0:
                    self.lbl_rango.configure(text="Mostrando 0 de 0")
                else:
                    self.lbl_rango.configure(text=f"Mostrando {inicio + 1:,}–{fin:,} de {total:,}")
                self.lbl_pagina.configure(text=f"{self._pagina_actual + 1} / {total_pag}")
                en_inicio = self._pagina_actual <= 0
                en_fin = self._pagina_actual >= total_pag - 1
                self.btn_primera.set_estado("disabled" if en_inicio else "normal")
                self.btn_ant.set_estado("disabled" if en_inicio else "normal")
                self.btn_sig.set_estado("disabled" if en_fin else "normal")
                self.btn_ultima.set_estado("disabled" if en_fin else "normal")
        finally:
            self._silenciar_seleccion = False

    def _al_seleccionar(self, _event=None):
        if self._silenciar_seleccion or not self.on_seleccion:
            return
        sel = self.obtener_seleccion()
        if sel:
            self.on_seleccion(sel[0], sel[1])

    def _al_doble_clic(self, _event=None):
        if self.on_doble_clic:
            sel = self.obtener_seleccion()
            if sel:
                self.on_doble_clic(sel[0], sel[1])

    def _al_suprimir(self, _event=None):
        if self.on_suprimir:
            self.on_suprimir()


def mostrar_toast(ventana, mensaje: str, tipo: str = "exito", duracion_ms: int = 2400) -> None:
    """Notificación flotante ligera en la esquina inferior derecha."""
    paleta = {
        "exito": (tema.EXITO_FONDO, tema.EXITO, "✓"),
        "error": (tema.PELIGRO_FONDO, tema.PELIGRO, "✕"),
        "aviso": (tema.AVISO_FONDO, tema.AVISO, "!"),
        "info": (tema.PRIMARIO_SUAVE, tema.ACENTO, "i"),
    }
    fondo, acento, icono = paleta.get(tipo, paleta["info"])

    try:
        anterior = getattr(ventana, "_toast_activo", None)
        if anterior is not None and anterior.winfo_exists():
            anterior.destroy()
    except Exception:
        pass

    toast = tk.Frame(
        ventana, bg=fondo, highlightthickness=1, highlightbackground=acento
    )
    tk.Label(toast, text=icono, font=tema.fuente(11, True), fg=acento, bg=fondo).pack(
        side="left", padx=(12, 6), pady=8
    )
    tk.Label(
        toast,
        text=mensaje,
        font=tema.fuente(9, True),
        fg=tema.TEXTO,
        bg=fondo,
        wraplength=340,
        justify="left",
    ).pack(side="left", padx=(0, 14), pady=8)

    toast.place(relx=0.985, rely=0.965, anchor="se")
    toast.lift()
    ventana._toast_activo = toast

    def _cerrar():
        try:
            if toast.winfo_exists():
                toast.destroy()
        except Exception:
            pass

    ventana.after(duracion_ms, _cerrar)
