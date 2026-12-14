"""Operaciones de ventas con validación transaccional estricta e historial."""
import logging

from database.conexion import obtener_conexion
from database.seguridad import validar_numero

log = logging.getLogger(__name__)


def crear_cliente(razon_social: str, rfc: str, correo: str) -> tuple[bool, str]:
    from database.crud_clientes import crear_cliente as _crear

    return _crear(razon_social, rfc, correo)


def obtener_clientes():
    """Clientes activos como objetos Cliente (id_cliente, razon_social, rfc, correo)."""
    from database.crud_clientes import obtener_clientes as _obtener

    return _obtener()


def registrar_venta_detallado(
    id_usuario: int,
    id_cliente: int,
    total: float,
    monto_recibido: float,
    cambio_devuelto: float,
    lista_productos: list[dict],
) -> tuple[int | None, str]:
    """Registra una venta de forma atómica (BEGIN IMMEDIATE) verificando precios y stock en BD."""
    if not lista_productos:
        return None, "El ticket no contiene artículos."

    ok_m, recibido, err_m = validar_numero(monto_recibido, minimo=0.0, maximo=10_000_000, nombre="monto recibido")
    if not ok_m:
        return None, err_m

    try:
        with obtener_conexion(inmediata=True) as conexion:
            # Acumula cantidades por producto para validar stock real incluso si un artículo se repite
            requerido_por_prod: dict[int, float] = {}
            detalles_validados: list[tuple[int, float, float, float]] = []
            total_calculado = 0.0

            for item in lista_productos:
                try:
                    id_prod = int(item["id_producto"])
                except (KeyError, TypeError, ValueError):
                    return None, "Artículo inválido en el carrito."

                ok_c, cant, err_c = validar_numero(
                    item.get("cantidad"), minimo=0.0001, maximo=100_000, nombre="cantidad"
                )
                if not ok_c:
                    return None, err_c

                fila_prod = conexion.execute(
                    """
                    SELECT descripcion, es_servicio, precio_venta, stock_actual
                    FROM productos_y_servicios
                    WHERE id_producto = ?
                    """,
                    (id_prod,),
                ).fetchone()
                if not fila_prod:
                    return None, f"El artículo ID {id_prod} ya no existe en el inventario."

                desc, es_servicio, precio_bd, stock_bd = fila_prod
                precio_bd = float(precio_bd)
                stock_bd = float(stock_bd or 0.0)

                # Verifica si el producto tiene oferta vigente en BD para calcular el precio legítimo
                oferta = conexion.execute(
                    """
                    SELECT descuento_porcentaje
                    FROM promociones
                    WHERE id_producto = ?
                      AND estado = 'Activo'
                      AND date('now', 'localtime') BETWEEN date(fecha_inicio) AND date(fecha_fin)
                    ORDER BY descuento_porcentaje DESC
                    LIMIT 1
                    """,
                    (id_prod,),
                ).fetchone()
                if oferta:
                    precio_autorizado = round(precio_bd * (1.0 - float(oferta[0]) / 100.0), 2)
                else:
                    precio_autorizado = round(precio_bd, 2)

                # Impide manipulación de precio por debajo del precio autorizado en BD
                ok_p, precio_env, _ = validar_numero(
                    item.get("precio_unitario", precio_autorizado), minimo=0.0, maximo=10_000_000, nombre="precio"
                )
                if not ok_p or precio_env < precio_autorizado:
                    precio_final = precio_autorizado
                else:
                    precio_final = round(precio_env, 2)

                if not es_servicio:
                    acumulado = requerido_por_prod.get(id_prod, 0.0) + cant
                    if acumulado > stock_bd + 1e-9:
                        return (
                            None,
                            f"Stock insuficiente para '{desc}'. Disponible: {stock_bd:g}, solicitado: {acumulado:g}.",
                        )
                    requerido_por_prod[id_prod] = acumulado

                subtotal = round(cant * precio_final, 2)
                total_calculado = round(total_calculado + subtotal, 2)
                detalles_validados.append((id_prod, cant, precio_final, subtotal))

            if recibido + 1e-6 < total_calculado:
                return None, f"El efectivo recibido (${recibido:,.2f}) no cubre el total (${total_calculado:,.2f})."

            cambio_real = round(max(0.0, recibido - total_calculado), 2)

            cursor = conexion.execute(
                """
                INSERT INTO ventas
                    (id_usuario, id_cliente, fecha_hora, total, estado, monto_recibido, cambio_devuelto)
                VALUES (?, ?, datetime('now', 'localtime'), ?, 'Completada', ?, ?)
                """,
                (id_usuario, id_cliente, total_calculado, recibido, cambio_real),
            )
            id_venta = cursor.lastrowid

            conexion.executemany(
                """
                INSERT INTO detalle_de_ventas
                    (id_venta, id_producto, cantidad, precio_unitario, subtotal, cantidad_devuelta)
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                [(id_venta, d[0], d[1], d[2], d[3]) for d in detalles_validados],
            )

        log.info("Venta #%s registrada con éxito (%d renglones, $%.2f).", id_venta, len(detalles_validados), total_calculado)
        return id_venta, "Venta registrada correctamente."
    except Exception:
        log.exception("Error al registrar la venta; transacción revertida")
        return None, "No se pudo completar la venta. Revisa logs/pape.log."


def registrar_venta(
    id_usuario: int,
    id_cliente: int,
    total: float,
    monto_recibido: float,
    cambio_devuelto: float,
    lista_productos: list[dict],
) -> int | None:
    """Wrapper compatible que devuelve id_venta o None si falla la validación/transacción."""
    id_venta, _ = registrar_venta_detallado(
        id_usuario, id_cliente, total, monto_recibido, cambio_devuelto, lista_productos
    )
    return id_venta


def obtener_historial_ventas(limite: int = 200) -> list[tuple]:
    """Devuelve las ventas más recientes con nombre de cliente, cajero y artículos."""
    try:
        with obtener_conexion() as conexion:
            return conexion.execute(
                """
                SELECT v.id_venta, v.fecha_hora,
                       IFNULL(c.razon_social, 'Público General'),
                       IFNULL(u.username, 'N/A'),
                       COUNT(d.id_detalle),
                       v.total, v.estado
                FROM ventas v
                LEFT JOIN clientes c ON v.id_cliente = c.id_cliente
                LEFT JOIN usuarios u ON v.id_usuario = u.id_usuario
                LEFT JOIN detalle_de_ventas d ON v.id_venta = d.id_venta
                GROUP BY v.id_venta
                ORDER BY v.fecha_hora DESC, v.id_venta DESC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()
    except Exception:
        log.exception("Error al obtener historial de ventas")
        return []


def obtener_detalle_venta(id_venta: int) -> tuple[dict | None, list[dict]]:
    """Devuelve cabecera y renglones de una venta para consulta o reimpresión."""
    try:
        with obtener_conexion() as conexion:
            cab = conexion.execute(
                """
                SELECT v.id_venta, v.fecha_hora, v.total, v.monto_recibido, v.cambio_devuelto,
                       IFNULL(c.razon_social, 'Público General'),
                       IFNULL(u.nombre_completo, 'Cajero')
                FROM ventas v
                LEFT JOIN clientes c ON v.id_cliente = c.id_cliente
                LEFT JOIN usuarios u ON v.id_usuario = u.id_usuario
                WHERE v.id_venta = ?
                """,
                (id_venta,),
            ).fetchone()
            if not cab:
                return None, []
            filas = conexion.execute(
                """
                SELECT d.id_producto, p.descripcion, d.cantidad, d.precio_unitario, d.subtotal
                FROM detalle_de_ventas d
                JOIN productos_y_servicios p ON d.id_producto = p.id_producto
                WHERE d.id_venta = ?
                """,
                (id_venta,),
            ).fetchall()
            cabecera = {
                "id_venta": cab[0],
                "fecha_hora": cab[1],
                "total": float(cab[2]),
                "monto_recibido": float(cab[3]),
                "cambio_devuelto": float(cab[4]),
                "cliente": cab[5],
                "cajero": cab[6],
            }
            items = [
                {
                    "id_producto": f[0],
                    "descripcion": f[1],
                    "cantidad": float(f[2]),
                    "precio_unitario": float(f[3]),
                    "subtotal": float(f[4]),
                }
                for f in filas
            ]
            return cabecera, items
    except Exception:
        log.exception("Error al consultar detalle de venta #%s", id_venta)
        return None, []
