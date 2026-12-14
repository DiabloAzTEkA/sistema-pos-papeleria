"""Operaciones validadas de registro de compras a proveedores."""
import logging

from database.conexion import obtener_conexion
from database.seguridad import sesion, validar_numero

log = logging.getLogger(__name__)


def registrar_compra(
    id_proveedor: int,
    id_usuario: int,
    total: float,
    lista_productos: list[dict],
) -> tuple[bool, str, int | None]:
    """Registra una compra atómicamente; `tg_aumentar_stock_compra` actualiza el stock."""
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para registrar compras.", None
    if not lista_productos:
        return False, "La lista de productos está vacía.", None

    detalles_limpios = []
    total_calculado = 0.0
    for item in lista_productos:
        ok_c, cant, err_c = validar_numero(item.get("cantidad"), minimo=0.0001, maximo=100_000, nombre="cantidad")
        if not ok_c:
            return False, err_c, None
        ok_p, precio, err_p = validar_numero(item.get("precio_unitario"), minimo=0.0, maximo=10_000_000, nombre="precio")
        if not ok_p:
            return False, err_p, None
        sub = round(cant * precio, 2)
        total_calculado = round(total_calculado + sub, 2)
        detalles_limpios.append((int(item["id_producto"]), cant, round(precio, 2), sub))

    try:
        with obtener_conexion(inmediata=True) as conexion:
            cursor = conexion.execute(
                """
                INSERT INTO compras (id_proveedor, id_usuario, fecha_hora, total, estado)
                VALUES (?, ?, datetime('now', 'localtime'), ?, 'Completada')
                """,
                (id_proveedor, id_usuario, total_calculado),
            )
            id_compra = cursor.lastrowid

            conexion.executemany(
                """
                INSERT INTO detalle_compras
                    (id_compra, id_producto, cantidad, precio_unitario, subtotal)
                VALUES (?, ?, ?, ?, ?)
                """,
                [(id_compra, d[0], d[1], d[2], d[3]) for d in detalles_limpios],
            )
        return True, f"Compra #{id_compra} registrada e inventario actualizado.", id_compra
    except Exception:
        log.exception("Error al registrar la compra")
        return False, "No se pudo registrar la compra.", None
