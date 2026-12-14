"""Rutas centralizadas y seguras del proyecto (desarrollo y ejecutable portable).

- `ruta_recurso`: archivos de solo lectura empaquetados (assets).
- `ruta_datos`: archivos persistentes (pape.db, tickets, logs) junto al .exe
  (modo portable). Si la carpeta del .exe es de solo lectura, respalda en
  %LOCALAPPDATA%\\Pape_POS para que el programa nunca falle al iniciar.
"""
import os
import sys

_ES_EXE = getattr(sys, "frozen", False)
_BASE_DESARROLLO = os.path.dirname(os.path.abspath(__file__))
_BASE_DATOS_CACHE: str | None = None


def _es_escribible(carpeta: str) -> bool:
    try:
        os.makedirs(carpeta, exist_ok=True)
        prueba = os.path.join(carpeta, ".pape_write_test")
        with open(prueba, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(prueba)
        return True
    except OSError:
        return False


def _obtener_base_datos() -> str:
    global _BASE_DATOS_CACHE
    if _BASE_DATOS_CACHE is not None:
        return _BASE_DATOS_CACHE

    candidata = os.path.dirname(os.path.abspath(sys.executable)) if _ES_EXE else _BASE_DESARROLLO
    if _es_escribible(candidata):
        _BASE_DATOS_CACHE = candidata
    else:
        local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        respaldo = os.path.join(local_app, "Pape_POS")
        os.makedirs(respaldo, exist_ok=True)
        _BASE_DATOS_CACHE = respaldo
    return _BASE_DATOS_CACHE


def _resolver_seguro(base: str, relativa: str) -> str:
    """Resuelve una ruta relativa impidiendo path traversal fuera del directorio base."""
    base_abs = os.path.abspath(base)
    if not relativa:
        return base_abs
    destino = os.path.abspath(os.path.join(base_abs, relativa))
    if os.path.commonpath([base_abs, destino]) != base_abs:
        raise ValueError(f"Ruta inválida fuera del directorio permitido: {relativa!r}")
    return destino


def ruta_recurso(relativa: str) -> str:
    base = getattr(sys, "_MEIPASS", _BASE_DESARROLLO)
    return _resolver_seguro(base, relativa)


def ruta_datos(relativa: str = "") -> str:
    return _resolver_seguro(_obtener_base_datos(), relativa)


def carpeta_datos(relativa: str) -> str:
    """Devuelve la ruta segura de una subcarpeta de datos y garantiza que exista."""
    ruta = ruta_datos(relativa)
    os.makedirs(ruta, exist_ok=True)
    return ruta
