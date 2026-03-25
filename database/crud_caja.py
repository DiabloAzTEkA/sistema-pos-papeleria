from database.conexion import conectar

def abrir_turno(id_usuario, efectivo_inicial):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "INSERT INTO turnos_caja (id_usuario, fecha_apertura, efectivo_inicial, estado) VALUES (?, GETDATE(), ?, 'Abierto')"
            cursor.execute(sql, (id_usuario, efectivo_inicial))
            conexion.commit()
            print("Turno abierto exitosamente.")
        except Exception as e:
            print(f"Error al abrir turno: {e}")
        finally:
            conexion.close()

def cerrar_turno(id_turno, efectivo_final):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "UPDATE turnos_caja SET fecha_cierre = GETDATE(), efectivo_final = ?, estado = 'Cerrado' WHERE id_turno = ? AND estado = 'Abierto'"
            cursor.execute(sql, (efectivo_final, id_turno))
            
            if cursor.rowcount > 0:
                conexion.commit()
                print(f"Turno ID {id_turno} cerrado exitosamente.")
            else:
                print("No se encontro un turno abierto con ese ID.")
        except Exception as e:
            print(f"Error al cerrar turno: {e}")
        finally:
            conexion.close()
            