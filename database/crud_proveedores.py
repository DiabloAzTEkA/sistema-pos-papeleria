"""Operaciones CRUD validadas para el directorio de proveedores."""
from collections import namedtuple
import logging

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, sesion, validar_email

log = logging.getLogger(__name__)

Proveedor = namedtuple(
    "Proveedor", ["id_prov", "nombre_empresa", "contacto_nombre", "telefono", "correo"]
)


def _validar_proveedor(nombre_empresa, contacto_nombre, telefono, correo):
    emp = limpiar_texto(nombre_empresa, 140)
    cont = limpiar_texto(contacto_nombre, 100)
    tel = "".join(ch for ch in str(telefono or "") if ch.isdigit())
    if not emp or not cont:
        return False, "Empresa y contacto son obligatorios.", None
    if len(tel) < 10 or len(tel) > 15:
        return False, "El teléfono debe contener entre 10 y 15 dígitos.", None
    ok_m, mail_o_err = validar_email(correo, obligatorio=True)
    if not ok_m:
        return False, mail_o_err, None
    return True, "", (emp, cont, tel, mail_o_err)


def crear_proveedor(
    nombre_empresa: str, contacto_nombre: str, telefono: str, correo: str
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para gestionar proveedores."
    ok, err, datos = _validar_proveedor(nombre_empresa, contacto_nombre, telefono, correo)
    if not ok:
        return False, err
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO proveedores (nombre_empresa, contacto_nombre, telefono, correo, estado)
                VALUES (?, ?, ?, ?, 'Activo')
                """,
                datos,
            )
        return True, "Proveedor registrado con éxito."
    except Exception:
        log.exception("Error al crear proveedor")
        return False, "No se pudo registrar el proveedor."


def obtener_directorio_proveedores() -> list[Proveedor]:
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT id_proveedor, nombre_empresa, contacto_nombre, telefono, correo
                FROM proveedores
                WHERE estado = 'Activo'
                ORDER BY id_proveedor DESC
                """
            ).fetchall()
            return [Proveedor(*fila) for fila in filas]
    except Exception:
        log.exception("Error al obtener directorio de proveedores")
        return []


def actualizar_proveedor(
    id_prov: int,
    nombre_empresa: str,
    contacto_nombre: str,
    telefono: str,
    correo: str,
) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para gestionar proveedores."
    ok, err, datos = _validar_proveedor(nombre_empresa, contacto_nombre, telefono, correo)
    if not ok:
        return False, err
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                """
                UPDATE proveedores
                SET nombre_empresa = ?, contacto_nombre = ?, telefono = ?, correo = ?
                WHERE id_proveedor = ?
                """,
                (*datos, id_prov),
            )
        return True, "Datos del proveedor actualizados."
    except Exception:
        log.exception("Error al actualizar proveedor %s", id_prov)
        return False, "No se pudo actualizar el proveedor."


def eliminar_proveedor(id_prov: int) -> tuple[bool, str]:
    if not sesion.tiene_rol("Administrador", "Encargado"):
        return False, "Permiso denegado para gestionar proveedores."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE proveedores SET estado = 'Inactivo' WHERE id_proveedor = ?",
                (id_prov,),
            )
        return True, "Proveedor dado de baja correctamente."
    except Exception:
        log.exception("Error al dar de baja proveedor %s", id_prov)
        return False, "No se pudo dar de baja al proveedor."
