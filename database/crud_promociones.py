"""Operaciones CRUD validadas para promociones y descuentos por vigencia."""
from collections import namedtuple
from datetime import datetime
import logging

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, sesion, validar_numero

log = logging.getLogger(__name__)

Promocion = namedtuple(
    "Promocion", ["id_promo", "producto", "desc_oferta", "descuento", "inicio", "fin"]
)


def crear_promocion(
    id_producto: int, desc_oferta: str, descuento: float, inicio, fin
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para gestionar promociones."

    desc = limpiar_texto(desc_oferta, 140)
    if not desc:
        return False, "La descripción de la oferta es obligatoria."

    ok, porc, err = validar_numero(descuento, minimo=0.1, maximo=100.0, nombre="descuento")
    if not ok:
        return False, err

    inicio_str = inicio.strftime("%Y-%m-%d") if hasattr(inicio, "strftime") else limpiar_texto(str(inicio), 10)
    fin_str = fin.strftime("%Y-%m-%d") if hasattr(fin, "strftime") else limpiar_texto(str(fin), 10)
    try:
        datetime.strptime(inicio_str, "%Y-%m-%d")
        datetime.strptime(fin_str, "%Y-%m-%d")
    except ValueError:
        return False, "Las fechas deben tener el formato AAAA-MM-DD."

    if fin_str < inicio_str:
        return False, "La fecha de fin no puede ser anterior a la fecha de inicio."

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO promociones
                    (id_producto, descripcion_oferta, descuento_porcentaje, fecha_inicio, fecha_fin, estado)
                VALUES (?, ?, ?, ?, ?, 'Activo')
                """,
                (id_producto, desc, round(porc, 2), inicio_str, fin_str),
            )
        return True, "Promoción activada correctamente."
    except Exception:
        log.exception("Error al crear promoción")
        return False, "No se pudo registrar la promoción."


def obtener_promociones() -> list[Promocion]:
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT p.id_promocion, prod.descripcion, p.descripcion_oferta,
                       p.descuento_porcentaje, p.fecha_inicio, p.fecha_fin
                FROM promociones p
                JOIN productos_y_servicios prod ON p.id_producto = prod.id_producto
                WHERE p.estado = 'Activo'
                ORDER BY p.fecha_fin DESC, p.id_promocion DESC
                """
            ).fetchall()
            return [Promocion(*fila) for fila in filas]
    except Exception:
        log.exception("Error al obtener promociones")
        return []


def eliminar_promocion(id_promo: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para terminar promociones."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE promociones SET estado = 'Inactivo' WHERE id_promocion = ?",
                (id_promo,),
            )
        return True, "Promoción terminada correctamente."
    except Exception:
        log.exception("Error al terminar promoción %s", id_promo)
        return False, "No se pudo terminar la promoción."


def verificar_oferta_activa(id_producto: int) -> dict | None:
    """Devuelve la oferta vigente de mayor descuento para el producto indicado."""
    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT descripcion_oferta, descuento_porcentaje
                FROM promociones
                WHERE id_producto = ?
                  AND estado = 'Activo'
                  AND date('now', 'localtime') BETWEEN date(fecha_inicio) AND date(fecha_fin)
                ORDER BY descuento_porcentaje DESC
                LIMIT 1
                """,
                (id_producto,),
            ).fetchone()
            if fila:
                return {"descripcion": fila[0], "porcentaje": float(fila[1])}
    except Exception:
        log.exception("Error al verificar oferta para producto %s", id_producto)
    return None
