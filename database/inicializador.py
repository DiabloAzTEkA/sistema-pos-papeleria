"""Inicialización, índices y migraciones seguras del esquema SQLite."""
import hashlib
import logging
import os
import sqlite3

from rutas import ruta_datos

log = logging.getLogger(__name__)

_INDICES = (
    "CREATE INDEX IF NOT EXISTS idx_prod_codigo ON productos_y_servicios(codigo_barras);",
    "CREATE INDEX IF NOT EXISTS idx_prod_desc ON productos_y_servicios(descripcion);",
    "CREATE INDEX IF NOT EXISTS idx_prod_cat ON productos_y_servicios(id_categoria);",
    "CREATE INDEX IF NOT EXISTS idx_prod_prov ON productos_y_servicios(id_proveedor);",
    "CREATE INDEX IF NOT EXISTS idx_prod_stock ON productos_y_servicios(es_servicio, stock_actual, stock_minimo);",
    "CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha_hora);",
    "CREATE INDEX IF NOT EXISTS idx_ventas_cliente ON ventas(id_cliente);",
    "CREATE INDEX IF NOT EXISTS idx_ventas_usuario ON ventas(id_usuario);",
    "CREATE INDEX IF NOT EXISTS idx_det_venta ON detalle_de_ventas(id_venta);",
    "CREATE INDEX IF NOT EXISTS idx_det_prod ON detalle_de_ventas(id_producto);",
    "CREATE INDEX IF NOT EXISTS idx_gastos_estado_fecha ON gastos(estado, fecha_gasto);",
    "CREATE INDEX IF NOT EXISTS idx_mermas_fecha ON mermas(fecha_registro);",
    "CREATE INDEX IF NOT EXISTS idx_mermas_prod ON mermas(id_producto);",
    "CREATE INDEX IF NOT EXISTS idx_clientes_estado ON clientes(estado, razon_social);",
    "CREATE INDEX IF NOT EXISTS idx_proveedores_estado ON proveedores(estado, nombre_empresa);",
    "CREATE INDEX IF NOT EXISTS idx_promos_prod_estado ON promociones(id_producto, estado, fecha_inicio, fecha_fin);",
    "CREATE INDEX IF NOT EXISTS idx_usuarios_estado ON usuarios(estado, username);",
)


def _hash_inicial(password: str) -> str:
    sal = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, 200_000)
    return f"pbkdf2${sal.hex()}${digest.hex()}"


def _aplicar_indices_y_migraciones(cursor: sqlite3.Cursor) -> None:
    """Crea índices faltantes y columnas nuevas en bases de datos existentes."""
    for sql in _INDICES:
        cursor.execute(sql)

    columnas_turno = {
        fila[1] for fila in cursor.execute("PRAGMA table_info(turnos_caja);").fetchall()
    }
    if columnas_turno and "estado" not in columnas_turno:
        cursor.execute(
            "ALTER TABLE turnos_caja ADD COLUMN estado TEXT NOT NULL DEFAULT 'Abierto';"
        )


def inicializar_base_de_datos() -> bool:
    """Crea el esquema si no existe y garantiza WAL, índices y migraciones actualizadas."""
    ruta_db = ruta_datos("pape.db")
    es_nueva = not os.path.exists(ruta_db)

    conexion = sqlite3.connect(ruta_db, timeout=10)
    try:
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA journal_mode = WAL;")

        if es_nueva:
            log.info("Creando esquema inicial de base de datos SQLite en %s", ruta_db)
            _crear_esquema(cursor)
            _sembrar_datos_iniciales(cursor)

        _aplicar_indices_y_migraciones(cursor)
        conexion.commit()
        return True
    except Exception:
        log.exception("Error inicializando la base de datos")
        conexion.rollback()
        conexion.close()
        if es_nueva:
            try:
                os.remove(ruta_db)
            except OSError:
                pass
        return False
    finally:
        try:
            conexion.close()
        except Exception:
            pass


def _crear_esquema(cursor: sqlite3.Cursor) -> None:
    # --- TABLAS MAESTRAS (CATÁLOGOS) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_completo TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('Administrador', 'Encargado', 'Cajero')),
            estado TEXT NOT NULL DEFAULT 'Activo' CHECK(estado IN ('Activo', 'Inactivo'))
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_categoria TEXT NOT NULL UNIQUE
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proveedores (
            id_proveedor INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_empresa TEXT NOT NULL,
            contacto_nombre TEXT NOT NULL,
            telefono TEXT NOT NULL,
            correo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Activo'
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
            razon_social TEXT NOT NULL,
            rfc TEXT,
            correo TEXT,
            estado TEXT NOT NULL DEFAULT 'Activo'
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos_y_servicios (
            id_producto INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_barras TEXT NOT NULL UNIQUE,
            descripcion TEXT NOT NULL,
            es_servicio INTEGER NOT NULL CHECK(es_servicio IN (0, 1)),
            precio_compra REAL NOT NULL DEFAULT 0.0 CHECK(precio_compra >= 0),
            precio_venta REAL NOT NULL DEFAULT 0.0 CHECK(precio_venta >= 0),
            stock_actual REAL NOT NULL DEFAULT 0.0 CHECK(stock_actual >= 0),
            stock_minimo REAL NOT NULL DEFAULT 0.0 CHECK(stock_minimo >= 0),
            id_proveedor INTEGER,
            id_categoria INTEGER,
            FOREIGN KEY (id_proveedor) REFERENCES proveedores(id_proveedor) ON DELETE SET NULL,
            FOREIGN KEY (id_categoria) REFERENCES categorias(id_categoria) ON DELETE SET NULL
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promociones (
            id_promocion INTEGER PRIMARY KEY AUTOINCREMENT,
            id_producto INTEGER NOT NULL,
            descripcion_oferta TEXT NOT NULL,
            descuento_porcentaje REAL NOT NULL CHECK(descuento_porcentaje > 0 AND descuento_porcentaje <= 100),
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Activo',
            FOREIGN KEY (id_producto) REFERENCES productos_y_servicios(id_producto) ON DELETE CASCADE
        );
    """)

    # --- TABLAS OPERATIVAS (TRANSACCIONES) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS turnos_caja (
            id_turno INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER NOT NULL,
            fecha_apertura TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            fecha_cierre TEXT,
            efectivo_inicial REAL NOT NULL CHECK(efectivo_inicial >= 0),
            efectivo_final REAL CHECK(efectivo_final IS NULL OR efectivo_final >= 0),
            estado TEXT NOT NULL DEFAULT 'Abierto',
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ventas (
            id_venta INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER NOT NULL,
            id_cliente INTEGER NOT NULL,
            fecha_hora TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            total REAL NOT NULL CHECK(total >= 0),
            estado TEXT NOT NULL DEFAULT 'Completada',
            monto_recibido REAL NOT NULL CHECK(monto_recibido >= 0),
            cambio_devuelto REAL NOT NULL DEFAULT 0.0 CHECK(cambio_devuelto >= 0),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
            FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_de_ventas (
            id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
            id_venta INTEGER NOT NULL,
            id_producto INTEGER NOT NULL,
            cantidad REAL NOT NULL CHECK(cantidad > 0),
            precio_unitario REAL NOT NULL CHECK(precio_unitario >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            cantidad_devuelta REAL NOT NULL DEFAULT 0.0,
            FOREIGN KEY (id_venta) REFERENCES ventas(id_venta) ON DELETE CASCADE,
            FOREIGN KEY (id_producto) REFERENCES productos_y_servicios(id_producto)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras (
            id_compra INTEGER PRIMARY KEY AUTOINCREMENT,
            id_proveedor INTEGER NOT NULL,
            id_usuario INTEGER NOT NULL,
            fecha_hora TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            total REAL NOT NULL CHECK(total >= 0),
            estado TEXT NOT NULL DEFAULT 'Completada',
            FOREIGN KEY (id_proveedor) REFERENCES proveedores(id_proveedor),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_compras (
            id_detalle_compra INTEGER PRIMARY KEY AUTOINCREMENT,
            id_compra INTEGER NOT NULL,
            id_producto INTEGER NOT NULL,
            cantidad REAL NOT NULL CHECK(cantidad > 0),
            precio_unitario REAL NOT NULL CHECK(precio_unitario >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            FOREIGN KEY (id_compra) REFERENCES compras(id_compra) ON DELETE CASCADE,
            FOREIGN KEY (id_producto) REFERENCES productos_y_servicios(id_producto)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gastos (
            id_gasto INTEGER PRIMARY KEY AUTOINCREMENT,
            descripcion TEXT NOT NULL,
            monto REAL NOT NULL CHECK(monto > 0),
            fecha_gasto TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            id_usuario INTEGER NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Activo',
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mermas (
            id_merma INTEGER PRIMARY KEY AUTOINCREMENT,
            id_producto INTEGER NOT NULL,
            cantidad REAL NOT NULL CHECK(cantidad > 0),
            motivo TEXT NOT NULL,
            fecha_registro TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            id_usuario INTEGER NOT NULL,
            FOREIGN KEY (id_producto) REFERENCES productos_y_servicios(id_producto),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
        );
    """)

    # --- DISPARADORES ---
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS tg_descontar_stock_venta
        AFTER INSERT ON detalle_de_ventas
        FOR EACH ROW
        WHEN (SELECT es_servicio FROM productos_y_servicios WHERE id_producto = NEW.id_producto) = 0
        BEGIN
            UPDATE productos_y_servicios
            SET stock_actual = stock_actual - NEW.cantidad
            WHERE id_producto = NEW.id_producto;
        END;
    """)

    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS tg_aumentar_stock_compra
        AFTER INSERT ON detalle_compras
        FOR EACH ROW
        WHEN (SELECT es_servicio FROM productos_y_servicios WHERE id_producto = NEW.id_producto) = 0
        BEGIN
            UPDATE productos_y_servicios
            SET stock_actual = stock_actual + NEW.cantidad
            WHERE id_producto = NEW.id_producto;
        END;
    """)


def _sembrar_datos_iniciales(cursor: sqlite3.Cursor) -> None:
    cursor.execute(
        "INSERT OR IGNORE INTO categorias (id_categoria, nombre_categoria) VALUES (1, 'General');"
    )
    cursor.execute("""
        INSERT OR IGNORE INTO proveedores (id_proveedor, nombre_empresa, contacto_nombre, telefono, correo, estado)
        VALUES (1, 'Distribuidora Papelera SA de CV', 'Carlos Romero', '3312345678', 'ventas@distribuidora.com', 'Activo');
    """)
    cursor.execute("""
        INSERT OR IGNORE INTO clientes (id_cliente, razon_social, rfc, correo, estado)
        VALUES (1, 'Público General', 'XAXX010101000', 'general@pape.com', 'Activo');
    """)
    cursor.execute("""
        INSERT OR IGNORE INTO usuarios (id_usuario, nombre_completo, username, password, rol, estado)
        VALUES (1, 'Administrador del Sistema', 'admin', ?, 'Administrador', 'Activo');
    """, (_hash_inicial("admin"),))
