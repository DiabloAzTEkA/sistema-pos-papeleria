"""Operaciones CRUD y autenticación endurecida con PBKDF2 y control anti-fuerza bruta."""
from collections import namedtuple
import hashlib
import hmac
import logging
import os
import sqlite3

from database.conexion import obtener_conexion
from database.seguridad import (
    control_login,
    limpiar_texto,
    sesion,
    validar_password_nueva,
    validar_rol,
    validar_username,
)

log = logging.getLogger(__name__)

Usuario = namedtuple(
    "Usuario", ["id_usuario", "nombre_completo", "username", "password", "rol", "estado"]
)

_CAMPOS = "id_usuario, nombre_completo, username, password, rol, estado"
_PREFIJO_HASH = "pbkdf2$"
_ITERACIONES = 200_000
_SAL_DUMMY = b"\x00" * 16


def generar_hash(password: str) -> str:
    """Devuelve 'pbkdf2$<sal_hex>$<hash_hex>' usando PBKDF2-HMAC-SHA256."""
    sal = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, _ITERACIONES)
    return f"{_PREFIJO_HASH}{sal.hex()}${digest.hex()}"


def verificar_password(password: str, guardado: str) -> bool:
    """Compara contra un hash PBKDF2 en tiempo constante."""
    if not guardado or password is None:
        return False
    if guardado.startswith(_PREFIJO_HASH):
        try:
            _, sal_hex, hash_hex = guardado.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), bytes.fromhex(sal_hex), _ITERACIONES
            )
            return hmac.compare_digest(digest.hex(), hash_hex)
        except ValueError:
            return False
    return hmac.compare_digest(password, guardado)


def crear_usuario(nombre_completo: str, username: str, password: str, rol: str) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador"):
        return False, "Permiso denegado: solo un Administrador puede crear usuarios."

    nombre = limpiar_texto(nombre_completo, 100)
    if len(nombre) < 2:
        return False, "El nombre completo debe tener al menos 2 caracteres."

    ok_u, user_o_err = validar_username(username)
    if not ok_u:
        return False, user_o_err

    ok_p, err_p = validar_password_nueva(password)
    if not ok_p:
        return False, err_p

    ok_r, rol_o_err = validar_rol(rol)
    if not ok_r:
        return False, rol_o_err

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO usuarios (nombre_completo, username, password, rol, estado)
                VALUES (?, ?, ?, ?, 'Activo')
                """,
                (nombre, user_o_err, generar_hash(password), rol_o_err),
            )
        log.info("Usuario '%s' (%s) creado.", user_o_err, rol_o_err)
        return True, f"Usuario '{user_o_err}' registrado."
    except sqlite3.IntegrityError:
        return False, f"El nombre de usuario '{user_o_err}' ya existe."
    except Exception:
        log.exception("Error al crear usuario")
        return False, "No se pudo registrar el usuario. Revisa logs/pape.log."


def obtener_usuarios() -> list[Usuario]:
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                f"SELECT {_CAMPOS} FROM usuarios WHERE estado = 'Activo' ORDER BY id_usuario ASC"
            ).fetchall()
            return [Usuario(*fila)._replace(password=None) for fila in filas]
    except Exception:
        log.exception("Error crítico al obtener usuarios")
        return []


def actualizar_usuario(
    id_usuario: int,
    nombre_completo: str,
    username: str,
    rol: str,
    nueva_password: str | None = None,
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador"):
        return False, "Permiso denegado: solo un Administrador puede editar usuarios."

    nombre = limpiar_texto(nombre_completo, 100)
    if len(nombre) < 2:
        return False, "El nombre completo debe tener al menos 2 caracteres."

    ok_u, user_o_err = validar_username(username)
    if not ok_u:
        return False, user_o_err

    ok_r, rol_o_err = validar_rol(rol)
    if not ok_r:
        return False, rol_o_err

    if id_usuario == 1 and rol_o_err != "Administrador":
        return False, "El administrador principal no puede degradarse de rol."

    if nueva_password:
        ok_p, err_p = validar_password_nueva(nueva_password)
        if not ok_p:
            return False, err_p

    try:
        with obtener_conexion() as conexion:
            if nueva_password:
                conexion.execute(
                    """
                    UPDATE usuarios
                    SET nombre_completo = ?, username = ?, rol = ?, password = ?
                    WHERE id_usuario = ?
                    """,
                    (nombre, user_o_err, rol_o_err, generar_hash(nueva_password), id_usuario),
                )
            else:
                conexion.execute(
                    """
                    UPDATE usuarios
                    SET nombre_completo = ?, username = ?, rol = ?
                    WHERE id_usuario = ?
                    """,
                    (nombre, user_o_err, rol_o_err, id_usuario),
                )
        return True, "Usuario actualizado correctamente."
    except sqlite3.IntegrityError:
        return False, f"El nombre de usuario '{user_o_err}' ya está en uso."
    except Exception:
        log.exception("Error al actualizar usuario %s", id_usuario)
        return False, "No se pudo actualizar el usuario."


def cambiar_password_propia(
    id_usuario: int, password_actual: str, password_nueva: str
) -> tuple[bool, str]:
    """Permite al usuario autenticado actualizar su propia contraseña verificando la actual."""
    ok_p, err_p = validar_password_nueva(password_nueva)
    if not ok_p:
        return False, err_p
    if password_actual == password_nueva:
        return False, "La nueva contraseña debe ser diferente a la actual."

    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                "SELECT password FROM usuarios WHERE id_usuario = ? AND estado = 'Activo'",
                (id_usuario,),
            ).fetchone()
            if not fila or not verificar_password(password_actual, fila[0]):
                return False, "La contraseña actual es incorrecta."
            conexion.execute(
                "UPDATE usuarios SET password = ? WHERE id_usuario = ?",
                (generar_hash(password_nueva), id_usuario),
            )
        log.info("Contraseña actualizada por el usuario ID %s.", id_usuario)
        return True, "Tu contraseña se actualizó correctamente."
    except Exception:
        log.exception("Error al cambiar contraseña del usuario %s", id_usuario)
        return False, "No se pudo cambiar la contraseña."


def usa_password_por_defecto(id_usuario: int) -> bool:
    """Detecta si el administrador sigue usando la credencial inicial 'admin'."""
    if id_usuario != 1:
        return False
    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                "SELECT password FROM usuarios WHERE id_usuario = 1 AND estado = 'Activo'"
            ).fetchone()
            return bool(fila and verificar_password("admin", fila[0]))
    except Exception:
        return False


def eliminar_usuario(id_usuario: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador"):
        return False, "Permiso denegado: solo un Administrador puede dar de baja usuarios."
    if id_usuario == 1:
        return False, "El administrador principal no puede darse de baja."
    if sesion.usuario is not None and sesion.usuario.id_usuario == id_usuario:
        return False, "No puedes dar de baja tu propia cuenta mientras está activa."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE usuarios SET estado = 'Inactivo' WHERE id_usuario = ?",
                (id_usuario,),
            )
        log.info("Usuario ID %s dado de baja.", id_usuario)
        return True, "El usuario ha sido dado de baja exitosamente."
    except Exception:
        log.exception("Error al dar de baja usuario %s", id_usuario)
        return False, "No se pudo dar de baja al usuario."


def verificar_login_detallado(username: str, password: str) -> tuple[Usuario | None, str]:
    """Autentica con bloqueo temporal anti-fuerza bruta y tiempo constante ante usuario inexistente."""
    user = limpiar_texto(username, 32)
    if not user or not password:
        return None, "Ingresa usuario y contraseña."

    espera = control_login.segundos_restantes(user)
    if espera > 0:
        return None, f"Cuenta bloqueada temporalmente. Intenta de nuevo en {espera}s."

    try:
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                f"SELECT {_CAMPOS} FROM usuarios WHERE username = ? AND estado = 'Activo'",
                (user,),
            ).fetchone()

            if not fila:
                # Trabajo PBKDF2 ficticio para evitar enumeración por tiempo de respuesta
                hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _SAL_DUMMY, _ITERACIONES)
                bloqueo = control_login.registrar_fallo(user)
                if bloqueo:
                    log.warning("Bloqueo temporal activado para intento fallido en '%s'.", user)
                    return None, f"Demasiados intentos fallidos. Espera {bloqueo}s."
                return None, "Usuario o contraseña incorrectos."

            if verificar_password(password, fila[3]):
                control_login.limpiar(user)
                usuario = Usuario(*fila)
                if not str(fila[3]).startswith(_PREFIJO_HASH):
                    conexion.execute(
                        "UPDATE usuarios SET password = ? WHERE id_usuario = ?",
                        (generar_hash(password), fila[0]),
                    )
                return usuario._replace(password=None), ""

            bloqueo = control_login.registrar_fallo(user)
            if bloqueo:
                log.warning("Bloqueo temporal activado para usuario '%s'.", user)
                return None, f"Demasiados intentos fallidos. Espera {bloqueo}s."
            return None, "Usuario o contraseña incorrectos."
    except Exception:
        log.exception("Error al verificar credenciales")
        return None, "Error al consultar la base de datos."


def verificar_login(username: str, password: str) -> Usuario | None:
    """Wrapper compatible que devuelve el Usuario autenticado o None."""
    usuario, _ = verificar_login_detallado(username, password)
    return usuario
