"""Operaciones CRUD validadas para el control de gastos operativos."""
from collections import namedtuple
import logging

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, sesion, validar_numero

log = logging.getLogger(__name__)

Gasto = namedtuple("Gasto", ["id_gasto", "descripcion", "monto", "fecha", "usuario"])


def registrar_gasto(descripcion: str, monto: float, id_usuario: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para registrar gastos."
    desc = limpiar_texto(descripcion, 180)
    if not desc:
        return False, "El concepto del gasto es obligatorio."
    ok, val, err = validar_numero(monto, minimo=0.01, maximo=10_000_000, nombre="monto")
    if not ok:
        return False, err

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO gastos (descripcion, monto, fecha_gasto, id_usuario, estado)
                VALUES (?, ?, datetime('now', 'localtime'), ?, 'Activo')
                """,
                (desc, round(val, 2), id_usuario),
            )
        return True, "Gasto registrado en la caja."
    except Exception:
        log.exception("Error al registrar gasto")
        return False, "No se pudo registrar el gasto."


def obtener_gastos() -> list[Gasto]:
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT g.id_gasto, g.descripcion, g.monto, g.fecha_gasto, u.username
                FROM gastos g
                JOIN usuarios u ON g.id_usuario = u.id_usuario
                WHERE g.estado = 'Activo'
                ORDER BY g.fecha_gasto DESC, g.id_gasto DESC
                """
            ).fetchall()
            return [Gasto(*fila) for fila in filas]
    except Exception:
        log.exception("Error al obtener gastos")
        return []


def actualizar_gasto(id_gasto: int, descripcion: str, monto: float) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para actualizar gastos."
    desc = limpiar_texto(descripcion, 180)
    if not desc:
        return False, "El concepto del gasto es obligatorio."
    ok, val, err = validar_numero(monto, minimo=0.01, maximo=10_000_000, nombre="monto")
    if not ok:
        return False, err

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE gastos SET descripcion = ?, monto = ? WHERE id_gasto = ?",
                (desc, round(val, 2), id_gasto),
            )
        return True, "Gasto actualizado correctamente."
    except Exception:
        log.exception("Error al actualizar gasto %s", id_gasto)
        return False, "No se pudo actualizar el gasto."


def eliminar_gasto(id_gasto: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para cancelar gastos."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE gastos SET estado = 'Inactivo' WHERE id_gasto = ?",
                (id_gasto,),
            )
        return True, "Gasto cancelado y dado de baja."
    except Exception:
        log.exception("Error al eliminar gasto %s", id_gasto)
        return False, "No se pudo cancelar el gasto."
