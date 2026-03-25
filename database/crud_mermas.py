from database.conexion import conectar

def registrar_merma(id_producto, cantidad, motivo, id_usuario):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            conexion.autocommit = False
            
            sql_merma = "INSERT INTO mermas (id_producto, cantidad, motivo, fecha_registro, id_usuario) VALUES (?, ?, ?, GETDATE(), ?)"
            cursor.execute(sql_merma, (id_producto, cantidad, motivo, id_usuario))
            
            sql_stock = "UPDATE productos_y_servicios SET stock_actual = stock_actual - ? WHERE id_producto = ?"
            cursor.execute(sql_stock, (cantidad, id_producto))
            
            conexion.commit()
            print("Merma registrada correctamente. Inventario descontado (-).")
        except Exception as e:
            conexion.rollback()
            print(f"Error al registrar merma. Transaccion cancelada: {e}")
        finally:
            conexion.autocommit = True
            conexion.close()
            