"""Sistema de diseño minimalista y ultra-ligero en Tkinter/ttk nativo."""
import ctypes
import sys
import tkinter as tk
from tkinter import ttk

# --- SUPERFICIES (Paleta oscura minimalista estilo Linear) ---
FONDO = "#0d1117"
SIDEBAR = "#111621"
PANEL = "#141b27"
TARJETA = "#1a2232"
TARJETA_HOVER = "#232e42"
INPUT_BG = "#0e141f"
BORDE = "#273247"
BORDE_SUAVE = "#1e293b"
BORDE_ACTIVO = "#4f46e5"

# Alias de compatibilidad
PANEL_CLARO = TARJETA
PANEL_HOVER = TARJETA_HOVER

# --- ACENTOS ---
PRIMARIO = "#4f46e5"
PRIMARIO_HOVER = "#4338ca"
PRIMARIO_SUAVE = "#1f254f"
ACENTO = "#38bdf8"

EXITO = "#10b981"
EXITO_HOVER = "#059669"
EXITO_FONDO = "#102822"

PELIGRO = "#ef4444"
PELIGRO_HOVER = "#dc2626"
PELIGRO_FONDO = "#2e161d"

AVISO = "#f59e0b"
AVISO_HOVER = "#d97706"
AVISO_FONDO = "#2e2210"

SECUNDARIO = "#253045"
SECUNDARIO_HOVER = "#33415c"
DESHABILITADO_BG = "#1b2333"
DESHABILITADO_FG = "#5a677d"

# --- TIPOGRAFÍA ---
TEXTO = "#f1f5f9"
TEXTO_SECUNDARIO = "#cbd5e1"
TEXTO_SUAVE = "#8b9ab0"
FUENTE = "Segoe UI"

# --- TABLAS ---
TABLA_BG = "#111826"
TABLA_FILA_PAR = "#131b2b"
TABLA_FILA_IMPAR = "#182235"
TABLA_HEADER = "#0e1420"
TABLA_HEADER_HOVER = "#1c263b"
TABLA_SELECCION = "#3730a3"

_ESTILO_ROOT_ID: int | None = None


def habilitar_dpi_windows() -> None:
    """Activa renderizado nítido HiDPI en Windows para fuentes nativas sin borrosidad."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _hex_a_colorref(hex_color: str) -> int:
    """Convierte '#RRGGBB' al formato Win32 COLORREF (0x00BBGGRR)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def aplicar_barra_titulo_oscura(ventana: tk.Misc, color_fondo: str = SIDEBAR) -> None:
    """Colorea la barra de título nativa de Windows 10/11 para integrarla al tema oscuro."""
    if sys.platform != "win32":
        return
    try:
        ventana.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(ventana.winfo_id()) or ventana.winfo_id()
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute

        # Activar modo oscuro nativo (Win11 / Win10 2004+ = 20, Win10 anterior = 19)
        valor_oscuro = ctypes.c_int(1)
        for attr in (20, 19):
            dwm(hwnd, attr, ctypes.byref(valor_oscuro), ctypes.sizeof(valor_oscuro))

        # Color exacto de la barra de título, texto y borde en Windows 11
        caption = ctypes.c_int(_hex_a_colorref(color_fondo))
        texto = ctypes.c_int(_hex_a_colorref(TEXTO))
        borde = ctypes.c_int(_hex_a_colorref(BORDE))
        dwm(hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption))  # DWMWA_CAPTION_COLOR
        dwm(hwnd, 36, ctypes.byref(texto), ctypes.sizeof(texto))      # DWMWA_TEXT_COLOR
        dwm(hwnd, 34, ctypes.byref(borde), ctypes.sizeof(borde))      # DWMWA_BORDER_COLOR
    except Exception:
        pass


def fuente(tam: int = 10, negrita: bool = False) -> tuple:
    """Devuelve tupla de fuente nativa ligera (cero creación de objetos Tk Font)."""
    return (FUENTE, tam, "bold") if negrita else (FUENTE, tam)


def aplicar_estilos_globales(root: tk.Misc | None = None, forzar: bool = False) -> None:
    """Configura estilos ttk nativos (Treeview, Scrollbars, Combobox) una sola vez."""
    global _ESTILO_ROOT_ID
    rid = id(root or tk._default_root)
    if not forzar and _ESTILO_ROOT_ID == rid and rid != 0:
        return
    _ESTILO_ROOT_ID = rid

    estilo = ttk.Style(root)
    try:
        estilo.theme_use("clam")
    except Exception:
        pass

    for nombre in ("Treeview", "Pape.Treeview"):
        estilo.configure(
            nombre,
            background=TABLA_BG,
            foreground=TEXTO,
            fieldbackground=TABLA_BG,
            rowheight=30,
            borderwidth=0,
            relief="flat",
            font=(FUENTE, 10),
        )
        estilo.map(
            nombre,
            background=[("selected", TABLA_SELECCION)],
            foreground=[("selected", "#ffffff")],
        )
        estilo.layout(nombre, [(f"{nombre}.treearea", {"sticky": "nswe"})])

        estilo.configure(
            f"{nombre}.Heading",
            background=TABLA_HEADER,
            foreground=TEXTO_SECUNDARIO,
            relief="flat",
            borderwidth=0,
            font=(FUENTE, 9, "bold"),
            padding=(8, 7),
        )
        estilo.map(
            f"{nombre}.Heading",
            background=[("active", TABLA_HEADER_HOVER), ("pressed", PRIMARIO_SUAVE)],
            foreground=[("active", "#ffffff")],
        )

    for nombre in ("Pape.Vertical.TScrollbar", "Pape.Horizontal.TScrollbar"):
        estilo.configure(
            nombre,
            gripcount=0,
            background=SECUNDARIO,
            darkcolor=SECUNDARIO,
            lightcolor=SECUNDARIO,
            troughcolor=TABLA_BG,
            bordercolor=TABLA_BG,
            arrowcolor=TEXTO_SUAVE,
            relief="flat",
            borderwidth=0,
            width=11,
        )
        estilo.map(
            nombre,
            background=[("active", SECUNDARIO_HOVER), ("pressed", PRIMARIO)],
            arrowcolor=[("active", "#ffffff")],
        )

    estilo.configure(
        "Pape.TCombobox",
        fieldbackground=INPUT_BG,
        background=SECUNDARIO,
        foreground=TEXTO,
        arrowcolor=TEXTO,
        bordercolor=BORDE,
        lightcolor=BORDE,
        darkcolor=BORDE,
        selectbackground=PRIMARIO,
        selectforeground="#ffffff",
        padding=5,
    )
    estilo.map(
        "Pape.TCombobox",
        fieldbackground=[("readonly", INPUT_BG), ("disabled", DESHABILITADO_BG)],
        foreground=[("readonly", TEXTO), ("disabled", DESHABILITADO_FG)],
        background=[("active", SECUNDARIO_HOVER)],
    )


def aplicar_estilo_tablas(forzar: bool = False) -> None:
    """Alias de compatibilidad."""
    aplicar_estilos_globales(forzar=forzar)
