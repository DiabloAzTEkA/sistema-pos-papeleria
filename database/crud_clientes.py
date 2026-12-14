"""Operaciones CRUD validadas para el catálogo de clientes."""
from collections import namedtuple
import logging

from database.conexion import obtener_conexion
from database.seguridad import limpiar_texto, validar_email, validar_rfc

log = logging.getLogger(__name__)

Cliente = namedtuple("Cliente", ["id_cliente", "razon_social", "rfc", "correo"])


def crear_cliente(razon_social: str, rfc: str, correo: str) -> tuple[bool, str]:
    razon = limpiar_texto(razon_social, 140)
    if len(razon) < 2:
        return False, "La Razón Social debe tener al menos 2 caracteres."

    ok_rfc, rfc_o_err = validar_rfc(rfc)
    if not ok_rfc:
        return False, rfc_o_err

    ok_mail, mail_o_err = validar_email(correo, obligatorio=False)
    if not ok_mail:
        return False, mail_o_err

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "INSERT INTO clientes (razon_social, rfc, correo, estado) VALUES (?, ?, ?, 'Activo')",
                (razon, rfc_o_err, mail_o_err),
            )
        return True, f"Cliente '{razon}' registrado correctamente."
    except Exception:
        log.exception("Error al crear cliente")
        return False, "No se pudo registrar el cliente."


def obtener_clientes() -> list[Cliente]:
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT id_cliente, razon_social, IFNULL(rfc, ''), IFNULL(correo, '')
                FROM clientes
                WHERE estado = 'Activo'
                ORDER BY id_cliente ASC
                """
            ).fetchall()
            return [Cliente(*fila) for fila in filas]
    except Exception:
        log.exception("Error crítico al obtener clientes")
        return []


def actualizar_cliente(
    id_cliente: int, razon_social: str, rfc: str, correo: str
) -> tuple[bool, str]:
    if id_cliente == 1:
        return False, "El registro 'Público General' está protegido y no puede modificarse."

    razon = limpiar_texto(razon_social, 140)
    if len(razon) < 2:
        return False, "La Razón Social debe tener al menos 2 caracteres."

    ok_rfc, rfc_o_err = validar_rfc(rfc)
    if not ok_rfc:
        return False, rfc_o_err

    ok_mail, mail_o_err = validar_email(correo, obligatorio=False)
    if not ok_mail:
        return False, mail_o_err

    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE clientes SET razon_social = ?, rfc = ?, correo = ? WHERE id_cliente = ?",
                (razon, rfc_o_err, mail_o_err, id_cliente),
            )
        return True, "Datos del cliente actualizados correctamente."
    except Exception:
        log.exception("Error al actualizar cliente %s", id_cliente)
        return False, "No se pudo actualizar el cliente."


def eliminar_cliente(id_cliente: int) -> tuple[bool, str]:
    if id_cliente == 1:
        return False, "El registro 'Público General' es vital para el sistema y no puede eliminarse."
    try:
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE clientes SET estado = 'Inactivo' WHERE id_cliente = ?",
                (id_cliente,),
            )
        return True, "El cliente ha sido dado de baja exitosamente."
    except Exception:
        log.exception("Error al dar de baja cliente %s", id_cliente)
        return False, "No se pudo dar de baja al cliente."
