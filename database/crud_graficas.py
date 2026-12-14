"""Consultas analíticas optimizadas para Dashboard y Pantalla de Inicio."""
from datetime import datetime, timedelta
import logging

from database.conexion import obtener_conexion

log = logging.getLogger(__name__)


def obtener_kpis() -> tuple[float, float]:
    """Obtiene los ingresos y gastos totales del mes actual usando rangos indexables."""
    ahora = datetime.now()
    inicio_mes = ahora.strftime("%Y-%m-01 00:00:00")
    ventas_mes = 0.0
    gastos_mes = 0.0
    try:
        with obtener_conexion() as conexion:
            res = conexion.execute(
                "SELECT IFNULL(SUM(total), 0.0) FROM ventas WHERE fecha_hora >= ? AND estado = 'Completada'",
                (inicio_mes,),
            ).fetchone()
            ventas_mes = float(res[0]) if res else 0.0

            res2 = conexion.execute(
                "SELECT IFNULL(SUM(monto), 0.0) FROM gastos WHERE estado = 'Activo' AND fecha_gasto >= ?",
                (inicio_mes,),
            ).fetchone()
            gastos_mes = float(res2[0]) if res2 else 0.0
    except Exception:
        log.exception("Error al calcular KPIs mensuales")
    return ventas_mes, gastos_mes


def obtener_resumen_completo() -> dict:
    """Resumen financiero y operativo para el Dashboard y Home Hub."""
    ahora = datetime.now()
    inicio_mes = ahora.strftime("%Y-%m-01 00:00:00")
    inicio_hoy = ahora.strftime("%Y-%m-%d 00:00:00")
    datos = {
        "ventas_mes": 0.0,
        "gastos_mes": 0.0,
        "ganancia_neta": 0.0,
        "tickets_mes": 0,
        "ticket_promedio": 0.0,
        "ventas_hoy": 0.0,
        "tickets_hoy": 0,
        "stock_bajo": 0,
        "promos_activas": 0,
    }
    try:
        with obtener_conexion() as conexion:
            v_mes = conexion.execute(
                """
                SELECT IFNULL(SUM(total), 0.0), COUNT(*)
                FROM ventas
                WHERE fecha_hora >= ? AND estado = 'Completada'
                """,
                (inicio_mes,),
            ).fetchone()
            datos["ventas_mes"] = float(v_mes[0])
            datos["tickets_mes"] = int(v_mes[1])
            if datos["tickets_mes"] > 0:
                datos["ticket_promedio"] = datos["ventas_mes"] / datos["tickets_mes"]

            g_mes = conexion.execute(
                "SELECT IFNULL(SUM(monto), 0.0) FROM gastos WHERE estado = 'Activo' AND fecha_gasto >= ?",
                (inicio_mes,),
            ).fetchone()
            datos["gastos_mes"] = float(g_mes[0])
            datos["ganancia_neta"] = datos["ventas_mes"] - datos["gastos_mes"]

            v_hoy = conexion.execute(
                """
                SELECT IFNULL(SUM(total), 0.0), COUNT(*)
                FROM ventas
                WHERE fecha_hora >= ? AND estado = 'Completada'
                """,
                (inicio_hoy,),
            ).fetchone()
            datos["ventas_hoy"] = float(v_hoy[0])
            datos["tickets_hoy"] = int(v_hoy[1])

            bajo = conexion.execute(
                "SELECT COUNT(*) FROM productos_y_servicios WHERE es_servicio = 0 AND stock_actual <= stock_minimo"
            ).fetchone()
            datos["stock_bajo"] = int(bajo[0])

            promos = conexion.execute(
                """
                SELECT COUNT(*) FROM promociones
                WHERE estado = 'Activo'
                  AND date('now', 'localtime') BETWEEN date(fecha_inicio) AND date(fecha_fin)
                """
            ).fetchone()
            datos["promos_activas"] = int(promos[0])
    except Exception:
        log.exception("Error al calcular resumen completo")
    return datos


def obtener_ventas_semana_actual() -> tuple[list[str], list[float]]:
    """Obtiene el total de ventas de la semana en curso (Lunes a Domingo)."""
    ventas_semana = {i: 0.0 for i in range(7)}
    hoy = datetime.now()
    lunes = (hoy - timedelta(days=hoy.weekday())).strftime("%Y-%m-%d 00:00:00")
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT fecha_hora, total
                FROM ventas
                WHERE fecha_hora >= ? AND estado = 'Completada'
                """,
                (lunes,),
            ).fetchall()
            for fecha_str, total in filas:
                try:
                    fecha_venta = datetime.strptime(fecha_str[:19], "%Y-%m-%d %H:%M:%S")
                    ventas_semana[fecha_venta.weekday()] += float(total)
                except ValueError:
                    pass
    except Exception:
        log.exception("Error al calcular ventas de la semana")

    dias_nombres = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    totales = [ventas_semana[i] for i in range(7)]
    return dias_nombres, totales


def obtener_top_productos(limite: int = 5) -> tuple[list[str], list[float]]:
    """Obtiene los productos con mayor volumen de venta histórico."""
    productos: list[str] = []
    cantidades: list[float] = []
    try:
        with obtener_conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT p.descripcion, SUM(d.cantidad) AS total_vendido
                FROM detalle_de_ventas d
                JOIN productos_y_servicios p ON d.id_producto = p.id_producto
                GROUP BY d.id_producto, p.descripcion
                ORDER BY total_vendido DESC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()
            for desc, cant in filas:
                if len(desc) > 26:
                    nombre = f"{desc[:14].rstrip()}…{desc[-10:].lstrip()}"
                else:
                    nombre = desc
                productos.append(nombre)
                cantidades.append(float(cant))
    except Exception:
        log.exception("Error al obtener top de productos")
    return productos, cantidades
