from database.conexion import conectar

def crear_cliente(razon_social, rfc, correo):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "INSERT INTO clientes (razon_social, rfc, correo) VALUES (?, ?, ?)"
            cursor.execute(sql, (razon_social, rfc, correo))
            conexion.commit()
            print(f"Registro exitoso: Cliente '{razon_social}'.")
        except Exception as e:
            print(f"Error al crear cliente: {e}")
        finally:
            conexion.close()

def obtener_clientes():
    conexion = conectar()
    clientes = []
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_cliente, razon_social, rfc, correo FROM clientes"
            cursor.execute(sql)
            clientes = cursor.fetchall()
        except Exception as e:
            print(f"Error al obtener clientes: {e}")
        finally:
            conexion.close()
    return clientes

def registrar_venta(id_usuario, id_cliente, total, monto_recibido, cambio_devuelto, lista_productos):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            conexion.autocommit = False 
            
            # Registrar la venta principal
            sql_venta = """INSERT INTO ventas (id_usuario, id_cliente, fecha_hora, total, estado, monto_recibido, cambio_devuelto) 
                           OUTPUT INSERTED.id_venta VALUES (?, ?, GETDATE(), ?, 'Completada', ?, ?)"""
            cursor.execute(sql_venta, (id_usuario, id_cliente, total, monto_recibido, cambio_devuelto))
            id_venta = cursor.fetchone()[0]
            
            # Insertar solo los detalles de la venta (sin tocar el stock, ya que el trigger se encargara de eso)
            sql_detalle = """INSERT INTO detalle_de_ventas (id_venta, id_producto, cantidad, precio_unitario, subtotal, cantidad_devuelta) 
                             VALUES (?, ?, ?, ?, ?, 0)"""
            
            for item in lista_productos:
                cursor.execute(sql_detalle, (id_venta, item['id_producto'], item['cantidad'], item['precio_unitario'], item['subtotal']))
            
            #Confirmar la transaccion
            conexion.commit()
            print(f"\nVenta #{id_venta} registrada con éxito. Inventario actualizado por Trigger.")
            return id_venta
            
        except Exception as e:
            conexion.rollback()
            print(f"\nError al registrar la venta. Transacción cancelada: {e}")
            return None
        finally:
            conexion.autocommit = True 
            conexion.close()

       
