"""Operaciones CRUD validadas para inventario, categorías y catálogo de productos."""
from collections import namedtuple
import logging
import sqlite3

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, sesion, validar_numero

log = logging.getLogger(__name__)

Producto = namedtuple(
    "Producto",
    [
        "id_producto",
        "codigo_barras",
        "descripcion",
        "es_servicio",
        "precio_compra",
        "precio_venta",
        "stock_actual",
        "stock_minimo",
        "id_proveedor",
        "id_categoria",
    ],
)

ProductoVista = namedtuple(
    "ProductoVista",
    [
        "id_producto",
        "codigo_barras",
        "descripcion",
        "es_servicio",
        "precio_compra",
        "precio_venta",
        "stock_actual",
        "stock_minimo",
        "categoria",
        "proveedor",
    ],
)


def _validar_campos_producto(
    codigo_barras, descripcion, precio_compra, precio_venta, stock_actual, stock_minimo
):
    cod = limpiar_texto(codigo_barras, 64)
    desc = limpiar_texto(descripcion, 160)
    if not cod or not desc:
        return False, "El código de barras y la descripción son obligatorios.", None

    for val, nombre in (
        (precio_compra, "precio de compra"),
        (precio_venta, "precio de venta"),
        (stock_actual, "stock actual"),
        (stock_minimo, "stock mínimo"),
    ):
        ok, _, err = validar_numero(val, minimo=0.0, maximo=10_000_000, nombre=nombre)
        if not ok:
            return False, err, None

    return (
        True,
        "",
        (cod, desc, float(precio_compra), float(precio_venta), float(stock_actual), float(stock_minimo)),
    )


def crear_categoria_retornar_id(nombre_categoria: str) -> int | None:
    nombre = limpiar_texto(nombre_categoria, 80)
    if not nombre:
        return 1
    try:
        with obtener_conexion() as conexion:
            cursor = conexion.execute(
                "INSERT OR IGNORE INTO categorias (nombre_categoria) VALUES (?)",
                (nombre,),
            )
            if cursor.lastrowid:
                return cursor.lastrowid
            fila = conexion.execute(
                "SELECT id_categoria FROM categorias WHERE nombre_categoria = ?",
                (nombre,),
            ).fetchone()
            return fila[0] if fila else 1
    except Exception:
        log.exception("Error al crear categoría '%s'", nombre)
        return None


def obtener_categorias() -> list[tuple[int, str]]:
    try:
        with obtener_conexion() as conexion:
            return conexion.execute(
                "SELECT id_categoria, nombre_categoria FROM categorias ORDER BY nombre_categoria ASC"
            ).fetchall()
    except Exception:
        log.exception("Error al obtener categorías")
        return []


def obtener_proveedores() -> list[tuple[int, str, str, str]]:
    try:
        with obtener_conexion() as conexion:
            return conexion.execute(
                """
                SELECT id_proveedor, nombre_empresa, contacto_nombre, telefono
                FROM proveedores
                WHERE estado = 'Activo'
                ORDER BY nombre_empresa ASC
                """
            ).fetchall()
    except Exception:
        log.exception("Error al obtener proveedores activos")
        return []


def crear_producto(
    codigo_barras: str,
    descripcion: str,
    es_servicio: int,
    precio_compra: float,
    precio_venta: float,
    stock_actual: float,
    stock_minimo: float,
    id_proveedor: int | None,
    id_categoria: int | None,
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para modificar el inventario."

    ok, err, limpios = _validar_campos_producto(
        codigo_barras, descripcion, precio_compra, precio_venta, stock_actual, stock_minimo
    )
    if not ok:
        return False, err
    cod, desc, p_comp, p_vent, st_act, st_min = limpios

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO productos_y_servicios
                    (codigo_barras, descripcion, es_servicio, precio_compra, precio_venta,
                     stock_actual, stock_minimo, id_proveedor, id_categoria)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cod,
                    desc,
                    int(bool(es_servicio)),
                    p_comp,
                    p_vent,
                    st_act,
                    st_min,
                    id_proveedor,
                    id_categoria,
                ),
            )
        return True, f"Artículo '{desc}' registrado correctamente."
    except sqlite3.IntegrityError:
        return False, f"Ya existe un artículo con el código de barras '{cod}'."
    except Exception:
        log.exception("Error al crear producto")
        return False, "No se pudo registrar el artículo. Revisa logs/pape.log."


def obtener_productos() -> list[ProductoVista]:
    """Devuelve todos los productos y servicios con categoría y proveedor resueltos."""
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT p.id_producto, p.codigo_barras, p.descripcion, p.es_servicio,
                       p.precio_compra, p.precio_venta, p.stock_actual, p.stock_minimo,
                       IFNULL(c.nombre_categoria, 'Sin Categoría'),
                       IFNULL(prov.nombre_empresa, 'Sin Proveedor')
                FROM productos_y_servicios p
                LEFT JOIN categorias c ON p.id_categoria = c.id_categoria
                LEFT JOIN proveedores prov ON p.id_proveedor = prov.id_proveedor
                ORDER BY p.id_producto DESC
                """
            ).fetchall()
            return [ProductoVista(*fila) for fila in filas]
    except Exception:
        log.exception("Error al obtener productos")
        return []


def obtener_productos_stock_bajo(limite: int = 100) -> list[tuple]:
    try:
        with obtener_conexion() as conexion:
            return conexion.execute(
                """
                SELECT p.id_producto, p.codigo_barras, p.descripcion,
                       p.stock_actual, p.stock_minimo,
                       IFNULL(c.nombre_categoria, 'General')
                FROM productos_y_servicios p
                LEFT JOIN categorias c ON p.id_categoria = c.id_categoria
                WHERE p.es_servicio = 0 AND p.stock_actual <= p.stock_minimo
                ORDER BY (p.stock_actual - p.stock_minimo) ASC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()
    except Exception:
        log.exception("Error al consultar productos con stock bajo")
        return []


def obtener_resumen_inventario() -> dict:
    resumen = {
        "total_articulos": 0,
        "total_servicios": 0,
        "stock_bajo": 0,
        "valor_inventario": 0.0,
    }
    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT
                    COUNT(*),
                    SUM(CASE WHEN es_servicio = 1 THEN 1 ELSE 0 END),
                    SUM(CASE WHEN es_servicio = 0 AND stock_actual <= stock_minimo THEN 1 ELSE 0 END),
                    IFNULL(SUM(CASE WHEN es_servicio = 0 THEN stock_actual * precio_compra ELSE 0 END), 0.0)
                FROM productos_y_servicios
                """
            ).fetchone()
            if fila:
                resumen["total_articulos"] = int(fila[0] or 0)
                resumen["total_servicios"] = int(fila[1] or 0)
                resumen["stock_bajo"] = int(fila[2] or 0)
                resumen["valor_inventario"] = float(fila[3] or 0.0)
    except Exception:
        log.exception("Error al obtener resumen de inventario")
    return resumen


def obtener_producto_por_id(id_producto: int) -> Producto | None:
    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT id_producto, codigo_barras, descripcion, es_servicio,
                       precio_compra, precio_venta, stock_actual, stock_minimo,
                       id_proveedor, id_categoria
                FROM productos_y_servicios
                WHERE id_producto = ?
                """,
                (id_producto,),
            ).fetchone()
            return Producto(*fila) if fila else None
    except Exception:
        log.exception("Error al buscar producto por ID %s", id_producto)
        return None


def obtener_producto_por_codigo(codigo: str) -> Producto | None:
    cod = limpiar_texto(codigo, 64)
    if not cod:
        return None
    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT id_producto, codigo_barras, descripcion, es_servicio,
                       precio_compra, precio_venta, stock_actual, stock_minimo,
                       id_proveedor, id_categoria
                FROM productos_y_servicios
                WHERE codigo_barras = ?
                """,
                (cod,),
            ).fetchone()
            return Producto(*fila) if fila else None
    except Exception:
        log.exception("Error al obtener producto por código '%s'", cod)
        return None


def actualizar_producto(
    id_producto: int,
    codigo_barras: str,
    descripcion: str,
    es_servicio: int,
    precio_compra: float,
    precio_venta: float,
    stock_actual: float,
    stock_minimo: float,
    id_proveedor: int | None,
    id_categoria: int | None,
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para modificar el inventario."

    ok, err, limpios = _validar_campos_producto(
        codigo_barras, descripcion, precio_compra, precio_venta, stock_actual, stock_minimo
    )
    if not ok:
        return False, err
    cod, desc, p_comp, p_vent, st_act, st_min = limpios

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                UPDATE productos_y_servicios
                SET codigo_barras = ?, descripcion = ?, es_servicio = ?,
                    precio_compra = ?, precio_venta = ?, stock_actual = ?,
                    stock_minimo = ?, id_proveedor = ?, id_categoria = ?
                WHERE id_producto = ?
                """,
                (
                    cod,
                    desc,
                    int(bool(es_servicio)),
                    p_comp,
                    p_vent,
                    st_act,
                    st_min,
                    id_proveedor,
                    id_categoria,
                    id_producto,
                ),
            )
        return True, "Artículo actualizado correctamente."
    except sqlite3.IntegrityError:
        return False, f"El código de barras '{cod}' ya pertenece a otro artículo."
    except Exception:
        log.exception("Error al actualizar producto %s", id_producto)
        return False, "No se pudo actualizar el artículo."


def eliminar_producto(id_producto: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para eliminar artículos."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "DELETE FROM productos_y_servicios WHERE id_producto = ?",
                (id_producto,),
            )
        return True, "Artículo eliminado permanentemente."
    except sqlite3.IntegrityError:
        return False, "No se puede eliminar: este artículo ya tiene historial en ventas o mermas."
    except Exception:
        log.exception("Error al eliminar producto %s", id_producto)
        return False, "No se pudo eliminar el artículo."
