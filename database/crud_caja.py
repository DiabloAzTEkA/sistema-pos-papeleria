"""Operaciones validadas de apertura y cierre de turnos de caja."""
import logging

from database.conexion import obtener_conexion
from database.seguridad import validar_numero

log = logging.getLogger(__name__)


def abrir_turno(id_usuario: int, efectivo_inicial: float) -> tuple[bool, str, int | None]:
    ok, ef, err = validar_numero(efectivo_inicial, minimo=0.0, maximo=10_000_000, nombre="efectivo inicial")
    if not ok:
        return False, err, None

    try:
        with obtener_conexion(inmediata=True) as conexion:
            abierto = conexion.execute(
                "SELECT id_turno FROM turnos_caja WHERE id_usuario = ? AND estado = 'Abierto' LIMIT 1",
                (id_usuario,),
            ).fetchone()
            if abierto:
                return False, f"El usuario ya tiene un turno abierto (#{abierto[0]}).", None

            cursor = conexion.execute(
                """
                INSERT INTO turnos_caja (id_usuario, fecha_apertura, efectivo_inicial, estado)
                VALUES (?, datetime('now', 'localtime'), ?, 'Abierto')
                """,
                (id_usuario, round(ef, 2)),
            )
            return True, "Turno abierto exitosamente.", cursor.lastrowid
    except Exception:
        log.exception("Error al abrir turno de caja")
        return False, "No se pudo abrir el turno de caja.", None


def cerrar_turno(id_turno: int, efectivo_final: float) -> tuple[bool, str]:
    ok, ef, err = validar_numero(efectivo_final, minimo=0.0, maximo=10_000_000, nombre="efectivo final")
    if not ok:
        return False, err

    try:
        with obtener_conexion(inmediata=True) as conexion:
            cursor = conexion.execute(
                """
                UPDATE turnos_caja
                SET fecha_cierre = datetime('now', 'localtime'),
                    efectivo_final = ?,
                    estado = 'Cerrado'
                WHERE id_turno = ? AND estado = 'Abierto'
                """,
                (round(ef, 2), id_turno),
            )
            if cursor.rowcount > 0:
                return True, f"Turno #{id_turno} cerrado exitosamente."
            return False, "No se encontró un turno abierto con ese ID."
    except Exception:
        log.exception("Error al cerrar turno %s", id_turno)
        return False, "No se pudo cerrar el turno."
