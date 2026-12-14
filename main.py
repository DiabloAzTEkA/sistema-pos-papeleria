"""Punto de entrada principal de Pape POS (motor nativo ligero Tkinter/ttk)."""
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import tkinter as tk
from tkinter import messagebox
import traceback

from database.inicializador import inicializar_base_de_datos
from gui import tema
from gui.login import VentanaLogin
from rutas import carpeta_datos


def configurar_logging() -> None:
    """Registra eventos y errores en logs/pape.log con rotación automática (máx 2 MB)."""
    ruta_log = os.path.join(carpeta_datos("logs"), "pape.log")
    handler = RotatingFileHandler(
        ruta_log, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    logging.basicConfig(
        handlers=[handler],
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    def excepcion_global(tipo, valor, tb):
        logging.critical("Excepción no controlada", exc_info=(tipo, valor, tb))

    sys.excepthook = excepcion_global


def manejar_error_tk(self, tipo, valor, tb) -> None:
    """Captura errores en callbacks de Tkinter sin cerrar la aplicación."""
    logging.error(
        "Error en interfaz:\n%s", "".join(traceback.format_exception(tipo, valor, tb))
    )
    try:
        messagebox.showerror(
            "Error inesperado",
            "Ocurrió un error inesperado, pero el sistema sigue funcionando.\n\n"
            "Los detalles técnicos fueron guardados en logs/pape.log.",
        )
    except Exception:
        pass


def main() -> None:
    configurar_logging()
    tema.habilitar_dpi_windows()
    tk.Tk.report_callback_exception = manejar_error_tk

    if not inicializar_base_de_datos():
        messagebox.showerror(
            "Error de base de datos",
            "No se pudo inicializar la base de datos. Revisa logs/pape.log.",
        )
        sys.exit(1)

    app = VentanaLogin()
    app.ejecutar()


if __name__ == "__main__":
    main()
