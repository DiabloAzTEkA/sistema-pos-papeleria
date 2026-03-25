from database.conexion import conectar

def registrar_compra(id_proveedor, id_usuario, total, lista_productos):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            conexion.autocommit = False 
            
            sql_compra = "INSERT INTO compras (id_proveedor, id_usuario, fecha_hora, total, estado) OUTPUT INSERTED.id_compra VALUES (?, ?, GETDATE(), ?, 'Completada')"
            cursor.execute(sql_compra, (id_proveedor, id_usuario, total))
            id_compra = cursor.fetchone()[0]
            
            sql_detalle = "INSERT INTO detalle_compras (id_compra, id_producto, cantidad, precio_unitario, subtotal) VALUES (?, ?, ?, ?, ?)"
            sql_stock = "UPDATE productos_y_servicios SET stock_actual = stock_actual + ? WHERE id_producto = ?"
            
            for item in lista_productos:
                cursor.execute(sql_detalle, (id_compra, item['id_producto'], item['cantidad'], item['precio_unitario'], item['subtotal']))
                cursor.execute(sql_stock, (item['cantidad'], item['id_producto']))
            
            conexion.commit()
            print(f"Compra #{id_compra} registrada. Inventario actualizado (+).")
        except Exception as e:
            conexion.rollback()
            print(f"Error al registrar la compra. Transaccion cancelada: {e}")
        finally:
            conexion.autocommit = True
            conexion.close()
            