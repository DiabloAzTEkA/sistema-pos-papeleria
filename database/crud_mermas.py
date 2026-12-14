"""Operaciones CRUD atómicas para mermas y ajustes de inventario."""
import logging

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, sesion, validar_numero

log = logging.getLogger(__name__)


def registrar_merma(
    id_producto: int, cantidad: float, motivo: str, id_usuario: int
) -> tuple[bool, str]:
    """Registra una merma y descuenta del inventario dentro de una transacción IMMEDIATE."""
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para registrar mermas."

    mot = limpiar_texto(motivo, 180)
    if not mot:
        return False, "Debes especificar el motivo de la merma."

    ok, cant, err = validar_numero(cantidad, minimo=0.0001, maximo=100_000, nombre="cantidad")
    if not ok:
        return False, err

    try:
        with obtener_conexion(inmediata=True) as conexion:
            fila = conexion.execute(
                "SELECT descripcion, es_servicio, stock_actual FROM productos_y_servicios WHERE id_producto = ?",
                (id_producto,),
            ).fetchone()
            if not fila:
                return False, "El producto seleccionado no existe."
            desc, es_servicio, stock_actual = fila
            if es_servicio:
                return False, f"'{desc}' es un servicio y no admite registro de merma."
            if cant > float(stock_actual or 0) + 1e-9:
                return (
                    False,
                    f"No puedes dar de baja {cant:g} unidades; stock disponible: {float(stock_actual or 0):g}.",
                )

            conexion.execute(
                """
                INSERT INTO mermas (id_producto, cantidad, motivo, fecha_registro, id_usuario)
                VALUES (?, ?, ?, datetime('now', 'localtime'), ?)
                """,
                (id_producto, cant, mot, id_usuario),
            )
            conexion.execute(
                "UPDATE productos_y_servicios SET stock_actual = stock_actual - ? WHERE id_producto = ?",
                (cant, id_producto),
            )
        return True, "Merma registrada y stock descontado correctamente."
    except Exception:
        log.exception("Error al registrar merma para producto %s", id_producto)
        return False, "No se pudo registrar la merma."


def obtener_historial_mermas() -> list[tuple]:
    try:
        with obtener_conexion() as conexion:
            return conexion.execute(
                """
                SELECT m.id_merma, m.fecha_registro, p.descripcion, m.cantidad, m.motivo, u.username
                FROM mermas m
                JOIN productos_y_servicios p ON m.id_producto = p.id_producto
                JOIN usuarios u ON m.id_usuario = u.id_usuario
                ORDER BY m.fecha_registro DESC, m.id_merma DESC
                """
            ).fetchall()
    except Exception:
        log.exception("Error al obtener historial de mermas")
        return []
