from database.conexion import conectar
from collections import namedtuple

# 1. Definimos la estructura del Usuario aquí arriba para que sea a prueba de fallos
Usuario = namedtuple('Usuario', ['id_usuario', 'nombre_completo', 'username', 'rol'])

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
    lista_usuarios = [] # 2. Cambiamos el nombre de la lista para no confundir a Python
    if conexion:
        try:
            cursor = conexion.cursor()
            sql = "SELECT id_usuario, nombre_completo, username, rol FROM usuarios WHERE estado = 'Activo'"
            cursor.execute(sql)
            filas = cursor.fetchall()
            
            for fila in filas:
                # 3. Usamos Usuario (con U mayúscula) que es la estructura que creamos arriba
                lista_usuarios.append(Usuario(fila[0], fila[1], fila[2], fila[3]))
                
        except Exception as e:
            print(f"Error crítico al obtener usuarios: {e}")
        finally:
            conexion.close()
    return lista_usuarios # Devolvemos la lista correcta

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
            # EN LUGAR DE DELETE, HACEMOS UN UPDATE
            sql = "UPDATE usuarios SET estado = 'Inactivo' WHERE id_usuario = ?"
            cursor.execute(sql, (id_usuario,))
            conexion.commit()
            return True, "El usuario ha sido dado de baja exitosamente (Inactivo)."
        except Exception as e:
            conexion.rollback()
            return False, f"Error en BD al intentar dar de baja: {e}"
        finally:
            conexion.close()
    return False, "No hay conexión a la base de datos."

def verificar_login(username, password):
    conexion = conectar()
    usuario = None
    if conexion:
        try:
            cursor = conexion.cursor()
            # Ejemplo de cómo debe quedar tu consulta de Login
            sql = "SELECT id_usuario, nombre_completo, username, password, rol FROM usuarios WHERE username = ? AND password = ? AND estado = 'Activo'"
            cursor.execute(sql, (username, password))
            usuario = cursor.fetchone()
        except Exception as e:
            print(f"Error al verificar credenciales: {e}")
        finally:
            conexion.close()
    return usuario
