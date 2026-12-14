"""Gestión centralizada y optimizada de conexiones SQLite para Pape POS."""
from contextlib import contextmanager
import logging
import sqlite3

from rutas import ruta_datos

log = logging.getLogger(__name__)

_VERSION_BD = 1


def version_bd() -> int:
    """Devuelve la versión actual de escritura en BD para invalidación automática de caché UI."""
    return _VERSION_BD


def conectar() -> sqlite3.Connection | None:
    """Establece una conexión ligera con la base de datos local SQLite (pape.db)."""
    try:
        conexion = sqlite3.connect(ruta_datos("pape.db"), timeout=10)
        conexion.execute("PRAGMA foreign_keys = ON;")
        conexion.execute("PRAGMA busy_timeout = 10000;")
        conexion.execute("PRAGMA synchronous = NORMAL;")
        conexion.execute("PRAGMA temp_store = MEMORY;")
        return conexion
    except Exception:
        log.exception("Error crítico de conexión a SQLite")
        return None


@contextmanager
def obtener_conexion(*, inmediata: bool = False):
    """Context manager con commit/rollback automático y rastreo de cambios para caché UI."""
    global _VERSION_BD
    conexion = conectar()
    if conexion is None:
        raise sqlite3.OperationalError("No se pudo conectar con la base de datos SQLite.")
    cambios_antes = conexion.total_changes
    try:
        if inmediata:
            conexion.isolation_level = None
            conexion.execute("BEGIN IMMEDIATE;")
        yield conexion
        if inmediata:
            conexion.execute("COMMIT;")
        else:
            conexion.commit()
        if conexion.total_changes > cambios_antes:
            _VERSION_BD += 1
    except Exception:
        try:
            if inmediata:
                conexion.execute("ROLLBACK;")
            else:
                conexion.rollback()
        except Exception:
            pass
        raise
    finally:
        conexion.close()
