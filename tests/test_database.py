"""Pruebas automatizadas de base de datos, seguridad, validaciones y rendimiento."""
from datetime import datetime, timedelta
import os
import tempfile
import unittest
from unittest.mock import patch

import database.conexion as db_conexion
import database.crud_caja as crud_caja
import database.crud_clientes as crud_clientes
import database.crud_compras as crud_compras
import database.crud_gastos as crud_gastos
import database.crud_graficas as crud_graficas
import database.crud_inventario as crud_inventario
import database.crud_mermas as crud_mermas
import database.crud_operaciones as crud_operaciones
import database.crud_promociones as crud_promociones
import database.crud_proveedores as crud_proveedores
import database.crud_usuarios as crud_usuarios
import database.inicializador as inicializador
from database.seguridad import control_login, sanitizar_celda_csv, sesion
import rutas


class BaseTestDB(unittest.TestCase):
    """Crea una base de datos SQLite temporal aislada por prueba."""

    def setUp(self):
        control_login.reiniciar_todo()
        sesion.cerrar()
        self.tmp_dir = tempfile.TemporaryDirectory()

        def _ruta_datos_temp(relativa=""):
            return os.path.join(self.tmp_dir.name, relativa)

        self.patchers = [
            patch.object(inicializador, "ruta_datos", side_effect=_ruta_datos_temp),
            patch.object(db_conexion, "ruta_datos", side_effect=_ruta_datos_temp),
        ]
        for p in self.patchers:
            p.start()

        self.assertTrue(inicializador.inicializar_base_de_datos())

    def tearDown(self):
        sesion.cerrar()
        control_login.reiniciar_todo()
        for p in self.patchers:
            p.stop()
        self.tmp_dir.cleanup()


class TestEsquemaEIndices(BaseTestDB):
    def test_indices_y_version_bd_automatica(self):
        self.assertTrue(inicializador.inicializar_base_de_datos())
        with db_conexion.obtener_conexion() as con:
            indices = {
                r[0]
                for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            }
        self.assertIn("idx_prod_codigo", indices)
        self.assertIn("idx_ventas_fecha", indices)
        self.assertIn("idx_gastos_estado_fecha", indices)
        self.assertIn("idx_promos_prod_estado", indices)

        v0 = db_conexion.version_bd()
        crud_clientes.obtener_clientes()
        self.assertEqual(db_conexion.version_bd(), v0)  # Lectura no incrementa versión
        crud_clientes.crear_cliente("Cliente Test", "XAXX010101000", "test@correo.com")
        self.assertGreater(db_conexion.version_bd(), v0)  # Escritura sí incrementa versión


class TestSeguridadYAuth(BaseTestDB):
    def test_login_bloqueo_fuerza_bruta_y_cambio_password(self):
        admin = crud_usuarios.verificar_login("admin", "admin")
        self.assertIsNotNone(admin)
        self.assertTrue(crud_usuarios.usa_password_por_defecto(1))

        # 5 intentos fallidos activan el bloqueo temporal
        for _ in range(5):
            u, _ = crud_usuarios.verificar_login_detallado("admin", "mal_pass")
            self.assertIsNone(u)

        # Incluso con la contraseña correcta debe permanecer bloqueado
        u_bloq, msj_bloq = crud_usuarios.verificar_login_detallado("admin", "admin")
        self.assertIsNone(u_bloq)
        self.assertIn("bloqueada", msj_bloq.lower())

        control_login.limpiar("admin")
        ok_chg, _ = crud_usuarios.cambiar_password_propia(1, "admin", "Segura2026!")
        self.assertTrue(ok_chg)
        self.assertFalse(crud_usuarios.usa_password_por_defecto(1))
        self.assertIsNotNone(crud_usuarios.verificar_login("admin", "Segura2026!"))

    def test_rbac_y_proteccion_admin_principal(self):
        ok, _ = crud_usuarios.crear_usuario("Ana Cajera", "ana_caja", "ClaveSegura1", "Cajero")
        self.assertTrue(ok)
        ana = crud_usuarios.verificar_login("ana_caja", "ClaveSegura1")
        self.assertIsNotNone(ana)

        # Un Cajero autenticado NO puede crear usuarios ni modificar inventario
        sesion.iniciar(ana)
        self.assertFalse(crud_usuarios.crear_usuario("Otro", "otro1", "Clave123", "Administrador")[0])
        self.assertFalse(
            crud_inventario.crear_producto("9999", "Hack", 0, 1, 2, 10, 1, 1, 1)[0]
        )
        self.assertFalse(crud_gastos.registrar_gasto("Hack", 100.0, ana.id_usuario)[0])

        # Como Admin: no se puede degradar ni borrar al Admin ID 1
        admin = crud_usuarios.verificar_login("admin", "admin")
        sesion.iniciar(admin)
        self.assertFalse(crud_usuarios.actualizar_usuario(1, "Admin", "admin", "Cajero")[0])
        self.assertFalse(crud_usuarios.eliminar_usuario(1)[0])

        # Contraseña demasiado corta rechazada
        self.assertFalse(crud_usuarios.crear_usuario("Corto", "corto", "123", "Cajero")[0])
        # Usuario con caracteres inválidos rechazado
        self.assertFalse(crud_usuarios.crear_usuario("Mal", "bad user!", "Clave123", "Cajero")[0])

    def test_csv_injection_y_path_traversal(self):
        self.assertEqual(sanitizar_celda_csv("=CMD|' /C calc'!A0"), "'=CMD|' /C calc'!A0")
        self.assertEqual(sanitizar_celda_csv("+2+2"), "'+2+2")
        self.assertEqual(sanitizar_celda_csv("@SUM(A1:A2)"), "'@SUM(A1:A2)")
        # Números negativos o moneda legítimos no se corrompen
        self.assertEqual(sanitizar_celda_csv("-5"), "-5")
        self.assertEqual(sanitizar_celda_csv("-$120.50"), "-$120.50")

        with self.assertRaises(ValueError):
            rutas.ruta_datos("../../etc/passwd")
        with self.assertRaises(ValueError):
            rutas.ruta_recurso("..\\..\\Windows\\win.ini")


class TestIntegridadVentasInventarioYValidaciones(BaseTestDB):
    def test_antimanipulacion_precios_y_stock_atomico(self):
        ok, _ = crud_inventario.crear_producto(
            "7500001", "Cuaderno Profesional", 0, 18.0, 35.0, 5.0, 2.0, 1, 1
        )
        self.assertTrue(ok)
        ok_s, _ = crud_inventario.crear_producto(
            "SERV01", "Impresión B/N", 1, 0.0, 2.0, 0.0, 0.0, 1, 1
        )
        self.assertTrue(ok_s)

        # Precios o stock negativos rechazados
        self.assertFalse(
            crud_inventario.crear_producto("NEG1", "Malo", 0, -5.0, 10.0, 10.0, 1.0, 1, 1)[0]
        )

        prod = crud_inventario.obtener_producto_por_codigo("7500001")
        serv = crud_inventario.obtener_producto_por_codigo("SERV01")

        # Intento de manipular precio a $0.01 en venta de 2 cuadernos ($70 reales) pagando solo $1 -> bloqueado
        id_fail, err = crud_operaciones.registrar_venta_detallado(
            1,
            1,
            total=0.02,
            monto_recibido=1.0,
            cambio_devuelto=0.98,
            lista_productos=[
                {"id_producto": prod.id_producto, "cantidad": 2, "precio_unitario": 0.01, "subtotal": 0.02}
            ],
        )
        self.assertIsNone(id_fail)
        self.assertIn("no cubre", err.lower())
        # Stock intacto tras rollback
        self.assertEqual(crud_inventario.obtener_producto_por_id(prod.id_producto).stock_actual, 5.0)

        # Intento de sobreventa (> stock disponible) -> bloqueado
        id_over, err_over = crud_operaciones.registrar_venta_detallado(
            1,
            1,
            total=350.0,
            monto_recibido=400.0,
            cambio_devuelto=50.0,
            lista_productos=[
                {"id_producto": prod.id_producto, "cantidad": 10, "precio_unitario": 35.0, "subtotal": 350.0}
            ],
        )
        self.assertIsNone(id_over)
        self.assertIn("stock insuficiente", err_over.lower())

        # Venta legítima de 3 cuadernos + 10 impresiones
        id_ok, _ = crud_operaciones.registrar_venta_detallado(
            1,
            1,
            total=125.0,
            monto_recibido=150.0,
            cambio_devuelto=25.0,
            lista_productos=[
                {"id_producto": prod.id_producto, "cantidad": 3, "precio_unitario": 35.0, "subtotal": 105.0},
                {"id_producto": serv.id_producto, "cantidad": 10, "precio_unitario": 2.0, "subtotal": 20.0},
            ],
        )
        self.assertIsNotNone(id_ok)
        self.assertEqual(crud_inventario.obtener_producto_por_id(prod.id_producto).stock_actual, 2.0)
        self.assertEqual(crud_inventario.obtener_producto_por_id(serv.id_producto).stock_actual, 0.0)

        # Compra suma exactamente una vez vía trigger (2 + 10 = 12)
        ok_c, _, _ = crud_compras.registrar_compra(
            1, 1, 180.0, [{"id_producto": prod.id_producto, "cantidad": 10, "precio_unitario": 18.0, "subtotal": 180.0}]
        )
        self.assertTrue(ok_c)
        self.assertEqual(crud_inventario.obtener_producto_por_id(prod.id_producto).stock_actual, 12.0)

        # Merma válida descuenta stock; merma excesiva o sobre servicio se rechaza
        self.assertTrue(crud_mermas.registrar_merma(prod.id_producto, 2, "Dañado", 1)[0])
        self.assertEqual(crud_inventario.obtener_producto_por_id(prod.id_producto).stock_actual, 10.0)
        self.assertFalse(crud_mermas.registrar_merma(prod.id_producto, 999, "Exceso", 1)[0])
        self.assertFalse(crud_mermas.registrar_merma(serv.id_producto, 1, "Servicio", 1)[0])


class TestCatalogosPromosGastosYCaja(BaseTestDB):
    def test_validaciones_clientes_proveedores_promos_y_turnos(self):
        # RFC o correo inválidos rechazados
        self.assertFalse(crud_clientes.crear_cliente("Cliente Malo", "RFC_INVALIDO", "")[0])
        self.assertFalse(crud_clientes.crear_cliente("Cliente Malo", "", "correo_invalido")[0])
        self.assertTrue(crud_clientes.crear_cliente("Empresa XYZ", "XYZ010101AAA", "a@b.com")[0])
        self.assertFalse(crud_clientes.eliminar_cliente(1)[0])

        self.assertTrue(crud_proveedores.crear_proveedor("Papelera SA", "Luis", "3312345678", "v@p.com")[0])
        self.assertFalse(crud_gastos.registrar_gasto("Negativo", -50.0, 1)[0])
        self.assertTrue(crud_gastos.registrar_gasto("Pago luz", 350.0, 1)[0])

        # Promociones con fechas válidas y prioridad al mayor descuento
        crud_inventario.crear_producto("750999", "Pluma Gel", 0, 5.0, 12.0, 20.0, 5.0, 1, 1)
        prod = crud_inventario.obtener_producto_por_codigo("750999")
        hoy = datetime.now()
        self.assertFalse(
            crud_promociones.crear_promocion(prod.id_producto, "Mala", 10, hoy + timedelta(days=5), hoy)[0]
        )
        self.assertTrue(
            crud_promociones.crear_promocion(prod.id_producto, "Promo 25%", 25, hoy - timedelta(days=1), hoy + timedelta(days=5))[0]
        )
        self.assertEqual(crud_promociones.verificar_oferta_activa(prod.id_producto)["porcentaje"], 25.0)

        # Turnos de caja: no permite doble turno abierto simultáneo
        ok_ab, _, id_turno = crud_caja.abrir_turno(1, 500.0)
        self.assertTrue(ok_ab)
        self.assertFalse(crud_caja.abrir_turno(1, 300.0)[0])
        self.assertTrue(crud_caja.cerrar_turno(id_turno, 1200.0)[0])
        self.assertFalse(crud_caja.cerrar_turno(id_turno, 1200.0)[0])

        resumen = crud_graficas.obtener_resumen_completo()
        self.assertEqual(resumen["gastos_mes"], 350.0)
        self.assertEqual(resumen["promos_activas"], 1)


if __name__ == "__main__":
    unittest.main()
