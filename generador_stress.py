"""Generador de datos de demostración y pruebas de estrés para Pape POS."""
from datetime import datetime, timedelta
import random
import sqlite3

from database.crud_usuarios import generar_hash
from database.inicializador import inicializar_base_de_datos
from rutas import ruta_datos


def inyectar_datos_masivos() -> None:
    if not inicializar_base_de_datos():
        print("Error: no se pudo inicializar pape.db.")
        return

    ruta_db = ruta_datos("pape.db")
    conexion = sqlite3.connect(ruta_db)
    cursor = conexion.cursor()

    try:
        print("Iniciando inyección masiva de datos de prueba...")
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("BEGIN TRANSACTION;")

        # 1. Usuarios adicionales con contraseñas cifradas (PBKDF2)
        pw_demo = generar_hash("1234")
        usuarios = [
            ("Cajero Matutino", "caja1", pw_demo, "Cajero", "Activo"),
            ("Cajero Vespertino", "caja2", pw_demo, "Cajero", "Activo"),
            ("Encargado de Almacén", "encargado", pw_demo, "Encargado", "Activo"),
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO usuarios (nombre_completo, username, password, rol, estado) VALUES (?, ?, ?, ?, ?)",
            usuarios,
        )

        # 2. Categorías reales de papelería
        categorias_nombres = [
            "Cuadernos y Libretas", "Escritura y Plumas", "Papel y Cartulinas",
            "Adhesivos y Cintas", "Arte y Dibujo", "Oficina y Archivo",
            "Mochilas y Estuches", "Cómputo y Consumibles", "Impresión y Copiado",
            "Geometría y Medición", "Regalos y Envolturas", "Manualidades",
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO categorias (nombre_categoria) VALUES (?)",
            [(n,) for n in categorias_nombres],
        )
        ids_cat = [r[0] for r in cursor.execute("SELECT id_categoria FROM categorias").fetchall()]

        # 3. Proveedores (500 registros)
        proveedores = [
            (
                f"Distribuidora Papelera {i} SA de CV",
                f"Contacto Comercial {i}",
                f"331{random.randint(1000000, 9999999)}",
                f"ventas{i}@proveedor.com",
                "Activo",
            )
            for i in range(2, 502)
        ]
        cursor.executemany(
            "INSERT INTO proveedores (nombre_empresa, contacto_nombre, telefono, correo, estado) VALUES (?, ?, ?, ?, ?)",
            proveedores,
        )
        ids_prov = [r[0] for r in cursor.execute("SELECT id_proveedor FROM proveedores").fetchall()]

        # 4. Clientes (500 registros)
        clientes = [
            (
                f"Cliente Facturación {i}",
                f"XAXX010101{str(i).zfill(3)[:3]}",
                f"cliente{i}@correo.com",
                "Activo",
            )
            for i in range(2, 502)
        ]
        cursor.executemany(
            "INSERT INTO clientes (razon_social, rfc, correo, estado) VALUES (?, ?, ?, ?)",
            clientes,
        )
        ids_cli = [r[0] for r in cursor.execute("SELECT id_cliente FROM clientes").fetchall()]

        # 5. Inventario (1,000 artículos, incluyendo servicios y algunos con stock bajo)
        productos = []
        base_nombres = [
            "Cuaderno Profesional", "Bolígrafo Tinta Gel", "Lápiz Grafito #2",
            "Resaltador Fluorescente", "Paquete 500 Hojas Carta", "Tijeras Escolares",
            "Pegamento en Barra", "Carpeta Registradora", "Juego de Geometría",
            "Plumones Permanentes", "Cinta Adhesiva", "Corrector Líquido",
        ]
        for i in range(1, 1001):
            codigo = f"750{str(i).zfill(10)}"
            es_serv = 1 if i % 40 == 0 else 0
            nombre = f"Servicio Impresión/Engargolado #{i}" if es_serv else f"{random.choice(base_nombres)} Mod. {i}"
            p_compra = 0.0 if es_serv else round(random.uniform(5.0, 140.0), 2)
            p_venta = round(random.uniform(2.0, 50.0), 2) if es_serv else round(p_compra * random.uniform(1.35, 2.3), 2)
            if es_serv:
                stock, minimo = 0.0, 0.0
            elif i % 35 == 0:
                stock, minimo = float(random.randint(0, 8)), 10.0  # Genera alertas realistas de stock bajo
            else:
                stock, minimo = float(random.randint(80, 400)), 10.0
            productos.append((
                codigo, nombre, es_serv, p_compra, p_venta, stock, minimo,
                random.choice(ids_prov), random.choice(ids_cat),
            ))

        cursor.executemany(
            """
            INSERT OR IGNORE INTO productos_y_servicios
                (codigo_barras, descripcion, es_servicio, precio_compra, precio_venta,
                 stock_actual, stock_minimo, id_proveedor, id_categoria)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            productos,
        )
        prods_db = cursor.execute(
            "SELECT id_producto, precio_venta, es_servicio FROM productos_y_servicios"
        ).fetchall()
        ids_usr = [r[0] for r in cursor.execute("SELECT id_usuario FROM usuarios").fetchall()]

        # 6. Promociones activas de ejemplo
        hoy = datetime.now()
        for prod in random.sample(prods_db, min(12, len(prods_db))):
            cursor.execute(
                """
                INSERT INTO promociones
                    (id_producto, descripcion_oferta, descuento_porcentaje, fecha_inicio, fecha_fin, estado)
                VALUES (?, ?, ?, ?, ?, 'Activo')
                """,
                (
                    prod[0],
                    random.choice(["Regreso a Clases", "Promo Semanal", "Liquidación Temporada"]),
                    float(random.choice([10, 15, 20, 25])),
                    (hoy - timedelta(days=2)).strftime("%Y-%m-%d"),
                    (hoy + timedelta(days=15)).strftime("%Y-%m-%d"),
                ),
            )

        # 7. Gastos operativos (300 registros)
        conceptos = [
            "Pago de CFE", "Factura de Internet", "Compra de bolsas",
            "Mantenimiento impresora", "Artículos de limpieza", "Papelería interna",
        ]
        gastos = [
            (
                random.choice(conceptos),
                round(random.uniform(60.0, 650.0), 2),
                (hoy - timedelta(days=random.randint(0, 90))).strftime("%Y-%m-%d %H:%M:%S"),
                random.choice(ids_usr),
                "Activo",
            )
            for _ in range(300)
        ]
        cursor.executemany(
            "INSERT INTO gastos (descripcion, monto, fecha_gasto, id_usuario, estado) VALUES (?, ?, ?, ?, ?)",
            gastos,
        )

        # 8. Mermas (250 registros sobre productos físicos)
        fisicos = [p for p in prods_db if p[2] == 0]
        motivos = ["Empaque dañado", "Caducado", "Defecto de fábrica", "Líquido derramado"]
        for _ in range(250):
            prod = random.choice(fisicos)
            cant = float(random.randint(1, 2))
            fecha = (hoy - timedelta(days=random.randint(0, 90))).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT INTO mermas (id_producto, cantidad, motivo, fecha_registro, id_usuario) VALUES (?, ?, ?, ?, ?)",
                (prod[0], cant, random.choice(motivos), fecha, random.choice(ids_usr)),
            )
            cursor.execute(
                "UPDATE productos_y_servicios SET stock_actual = MAX(0, stock_actual - ?) WHERE id_producto = ?",
                (cant, prod[0]),
            )

        # 9. Ventas (800 transacciones distribuidas en los últimos 60 días)
        for _ in range(800):
            fecha = (
                hoy - timedelta(days=random.randint(0, 60), minutes=random.randint(0, 600))
            ).strftime("%Y-%m-%d %H:%M:%S")
            seleccion = random.sample(prods_db, random.randint(1, 4))
            detalles = []
            total = 0.0
            for prod in seleccion:
                cant = float(random.randint(1, 3))
                precio = float(prod[1])
                subt = round(cant * precio, 2)
                total = round(total + subt, 2)
                detalles.append((prod[0], cant, precio, subt))

            recibido = total + random.choice([0.0, 20.0, 50.0, 100.0])
            cambio = round(recibido - total, 2)
            cursor.execute(
                """
                INSERT INTO ventas
                    (id_usuario, id_cliente, fecha_hora, total, estado, monto_recibido, cambio_devuelto)
                VALUES (?, ?, ?, ?, 'Completada', ?, ?)
                """,
                (random.choice(ids_usr), random.choice(ids_cli), fecha, total, recibido, cambio),
            )
            id_venta = cursor.lastrowid
            cursor.executemany(
                """
                INSERT INTO detalle_de_ventas
                    (id_venta, id_producto, cantidad, precio_unitario, subtotal, cantidad_devuelta)
                VALUES (?, ?, ?, ?, ?, 0.0)
                """,
                [(id_venta, d[0], d[1], d[2], d[3]) for d in detalles],
            )

        conexion.commit()
        print("Datos de demostración inyectados correctamente en pape.db.")
    except Exception as e:
        conexion.rollback()
        print(f"Error durante la inyección de datos: {e}")
    finally:
        conexion.close()


if __name__ == "__main__":
    inyectar_datos_masivos()
