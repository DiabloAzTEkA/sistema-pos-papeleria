from database.conexion import conectar

def crear_usuario(nombre_completo, username, password, rol):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "INSERT INTO usuarios (nombre_completo, username, password, rol) VALUES (?, ?, ?, ?)"
            cursor.execute(sql, (nombre_completo, username, password, rol))
            conexion.commit()
            print(f"Registro exitoso: Usuario '{username}' creado.")
        except Exception as e:
            print(f"Error al crear usuario: {e}")
        finally:
            conexion.close()

def obtener_usuarios():
    conexion = conectar()
    usuarios = []
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_usuario, nombre_completo, username, rol FROM usuarios"
            cursor.execute(sql)
            usuarios = cursor.fetchall()
        except Exception as e:
            print(f"Error al obtener usuarios: {e}")
        finally:
            conexion.close()
    return usuarios

def actualizar_usuario(id_usuario, nombre_completo, username, rol):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "UPDATE usuarios SET nombre_completo = ?, username = ?, rol = ? WHERE id_usuario = ?"
            cursor.execute(sql, (nombre_completo, username, rol, id_usuario))
            conexion.commit()
            print(f"Actualizacion exitosa: Usuario ID {id_usuario}.")
        except Exception as e:
            print(f"Error al actualizar usuario: {e}")
        finally:
            conexion.close()

def eliminar_usuario(id_usuario):
    conexion = conectar()
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "DELETE FROM usuarios WHERE id_usuario = ?"
            cursor.execute(sql, (id_usuario,))
            conexion.commit()
            print(f"Eliminacion exitosa: Usuario ID {id_usuario}.")
        except Exception as e:
            print(f"Error al eliminar usuario: {e}")
        finally:
            conexion.close()

def verificar_login(username, password):
    conexion = conectar()
    usuario = None
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_usuario, nombre_completo, rol FROM usuarios WHERE username = ? AND password = ?"
            cursor.execute(sql, (username, password))
            usuario = cursor.fetchone()
        except Exception as e:
            print(f"Error al verificar credenciales: {e}")
        finally:
            conexion.close()
    return usuario
