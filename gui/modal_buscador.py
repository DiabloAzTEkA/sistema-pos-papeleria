"""Modal reutilizable de búsqueda instantánea en Tkinter nativo."""
import tkinter as tk

from gui import tema
from gui.componentes import BotonPlano, TablaModerna, centrar_ventana


class ModalBuscador(tk.Toplevel):
    def __init__(self, parent, titulo, columnas, anchos, datos, callback):
        super().__init__(parent)
        self.title(titulo)
        self.configure(bg=tema.FONDO)
        self.minsize(620, 420)
        self.transient(parent)
        centrar_ventana(self, 780, 540)

        self.callback = callback

        cab = tk.Frame(self, bg=tema.FONDO)
        cab.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(cab, text=titulo, font=tema.fuente(13, True), fg=tema.TEXTO, bg=tema.FONDO).pack(
            side="left"
        )
        tk.Label(
            cab,
            text="Doble clic o Enter para seleccionar  ·  Esc para cerrar",
            font=tema.fuente(8),
            fg=tema.TEXTO_SUAVE,
            bg=tema.FONDO,
        ).pack(side="right")

        cols_cfg = []
        for idx, (col, ancho) in enumerate(zip(columnas, anchos)):
            ancla = "center" if idx == 0 or ancho <= 110 else "w"
            cols_cfg.append((col, col, ancho, ancla))

        self.tabla = TablaModerna(
            self,
            columnas=cols_cfg,
            mostrar_busqueda=True,
            placeholder_busqueda="Filtrar por cualquier columna...",
            paginada=True,
            tam_pagina=50,
            permitir_exportar=False,
            altura=13,
            on_doble_clic=self._seleccionar_fila,
        )
        self.tabla.pack(fill="both", expand=True, padx=16, pady=(4, 10))
        self.tabla.cargar_datos(datos)

        pie = tk.Frame(self, bg=tema.FONDO)
        pie.pack(fill="x", padx=16, pady=(0, 14))
        BotonPlano(
            pie,
            text="Cancelar",
            bg=tema.SECUNDARIO,
            hover=tema.SECUNDARIO_HOVER,
            padx=16,
            pady=6,
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))
        BotonPlano(
            pie,
            text="Seleccionar",
            bg=tema.PRIMARIO,
            hover=tema.PRIMARIO_HOVER,
            padx=18,
            pady=6,
            command=self._seleccionar_actual,
        ).pack(side="right")

        if self.tabla.entrada_busqueda is not None:
            self.tabla.entrada_busqueda.bind_input("<Down>", lambda _e: self.tabla.enfocar_primera_fila())
            self.tabla.entrada_busqueda.bind_input("<Return>", lambda _e: self.tabla.enfocar_primera_fila())
            self.after(60, self.tabla.enfocar_busqueda)

        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(40, self._bloquear)

    def _seleccionar_fila(self, valores, _meta):
        self.destroy()
        self.callback(valores)

    def _seleccionar_actual(self):
        sel = self.tabla.obtener_seleccion()
        if sel:
            valores = sel[0]
            self.destroy()
            self.callback(valores)

    def _bloquear(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass
