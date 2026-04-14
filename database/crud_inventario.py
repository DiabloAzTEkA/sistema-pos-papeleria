from database.conexion import conectar

def crear_categoria_retornar_id(nombre_categoria):
    conexion = conectar()
    id_cat = None
    if conexion:
        try:
            cursor = conexion.cursor()
            # Usamos OUTPUT INSERTED para obtener el ID al instante
            sql = "INSERT INTO categorias (nombre_categoria) OUTPUT INSERTED.id_categoria VALUES (?)"
            cursor.execute(sql, (nombre_categoria,))
            id_cat = cursor.fetchone()[0]
            conexion.commit()
            print(f"Nueva categoría '{nombre_categoria}' creada con ID: {id_cat}")
        except Exception as e:
            print(f"Error al crear categoría: {e}")
            conexion.rollback()
        finally:
            conexion.close()
    return id_cat

def obtener_categorias():
    conexion = conectar()
    categorias = []
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_categoria, nombre_categoria FROM categorias"
            cursor.execute(sql)
            categorias = cursor.fetchall()
        except Exception as e:
            print(f"Error al obtener categorias: {e}")
        finally:
            conexion.close()
    return categorias

def crear_proveedor(nombre_empresa, contacto_nombre, telefono):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "INSERT INTO proveedores (nombre_empresa, contacto_nombre, telefono) VALUES (?, ?, ?)"
            cursor.execute(sql, (nombre_empresa, contacto_nombre, telefono))
            conexion.commit()
            print(f"Registro exitoso: Proveedor '{nombre_empresa}'.")
        except Exception as e:
            print(f"Error al crear proveedor: {e}")
        finally:
            conexion.close()

def obtener_proveedores():
    conexion = conectar()
    proveedores = []
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_proveedor, nombre_empresa, contacto_nombre, telefono FROM proveedores"
            cursor.execute(sql)
            proveedores = cursor.fetchall()
        except Exception as e:
            print(f"Error al obtener proveedores: {e}")
        finally:
            conexion.close()
    return proveedores

def crear_producto(codigo_barras, descripcion, es_servicio, precio_compra, precio_venta, stock_actual, stock_minimo, id_proveedor, id_categoria):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = """INSERT INTO productos_y_servicios 
                     (codigo_barras, descripcion, es_servicio, precio_compra, precio_venta, stock_actual, stock_minimo, id_proveedor, id_categoria) 
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"""
            cursor.execute(sql, (codigo_barras, descripcion, es_servicio, precio_compra, precio_venta, stock_actual, stock_minimo, id_proveedor, id_categoria))
            conexion.commit()
            print(f"Registro exitoso: Producto/Servicio '{descripcion}'.")
        except Exception as e:
            print(f"Error al crear producto: {e}")
        finally:
            conexion.close()

def obtener_productos():
    conexion = conectar()
    productos = []
    if conexion:
        try:
            cursor = conexion.cursor()
            # Python solo consulta la vista como si fuera una tabla sencilla
            sql = "SELECT * FROM vw_CatalogoProductos"
            cursor.execute(sql)
            productos = cursor.fetchall()
        except Exception as e:
            print(f"Error al obtener productos: {e}")
        finally:
            conexion.close()
    return productos

def obtener_producto_por_id(id_producto):
    conexion = conectar()
    producto = None
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = """SELECT id_producto, descripcion, precio_venta, stock_actual 
                     FROM productos_y_servicios 
                     WHERE id_producto = ?"""
            cursor.execute(sql, (id_producto,))
            producto = cursor.fetchone()
        except Exception as e:
            print(f"Error al buscar producto: {e}")
        finally:
            conexion.close()
    return producto

def obtener_producto_por_codigo(codigo_barras):
    conexion = conectar()
    producto = None
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = """SELECT id_producto, descripcion, precio_venta, stock_actual 
                     FROM productos_y_servicios 
                     WHERE codigo_barras = ?"""
            # Pasamos el codigo estrictamente como texto (string)
            cursor.execute(sql, (str(codigo_barras),))
            producto = cursor.fetchone()
        except Exception as e:
            print(f"Error al buscar producto por codigo: {e}")
        finally:
            conexion.close()
    return producto

def actualizar_producto(id_producto, codigo_barras, descripcion, es_servicio, precio_compra, precio_venta, stock_actual, stock_minimo, id_proveedor, id_categoria):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = """UPDATE productos_y_servicios 
                     SET codigo_barras = ?, descripcion = ?, es_servicio = ?, precio_compra = ?, 
                         precio_venta = ?, stock_actual = ?, stock_minimo = ?, id_proveedor = ?, id_categoria = ? 
                     WHERE id_producto = ?"""
            cursor.execute(sql, (codigo_barras, descripcion, es_servicio, precio_compra, precio_venta, stock_actual, stock_minimo, id_proveedor, id_categoria, id_producto))
            conexion.commit()
            return True, "Producto actualizado correctamente."
        except Exception as e:
            conexion.rollback()
            return False, f"Error al actualizar: {e}"
        finally:
            conexion.close()
    return False, "Sin conexión a la base de datos."

def eliminar_producto(id_producto):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "DELETE FROM productos_y_servicios WHERE id_producto = ?"
            cursor.execute(sql, (id_producto,))
            conexion.commit()
            return True, "Producto eliminado permanentemente."
        except Exception as e:
            conexion.rollback()
            error = str(e)
            if "REFERENCE constraint" in error or "FOREIGN KEY" in error:
                return False, "No se puede eliminar: Este producto ya tiene historial de ventas."
            return False, f"Error en BD: {error}"
        finally:
            conexion.close()
    return False, "Sin conexión a la base de datos."