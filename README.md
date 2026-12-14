# 📦 Pape POS — Sistema Integral de Punto de Venta e Inventario

Sistema de escritorio profesional y **ultra-ligero** para la administración de papelerías y comercios minoristas, desarrollado en **Python**, **Tkinter/ttk nativo** (cero librerías gráficas pesadas), **SQLite (WAL + Triggers + Índices)** y **FPDF2**.

Optimizado específicamente para ejecutarse con fluidez instantánea incluso en **equipos sencillos o de bajos recursos**, con cambio entre módulos en **< 1 ms**, diseño oscuro minimalista, tablas virtualizadas, endurecimiento de seguridad integral y compilación **portable de un solo archivo (`Pape_POS.exe`)** que auto-inicializa su base de datos SQLite al ejecutarse.

---

## ✨ Características Principales

### ⚡ Ultra-Ligero y Optimizado para Equipos Sencillos
- **Motor nativo Tkinter/ttk + gráficas vectoriales en `tk.Canvas`**: sin CustomTkinter ni Matplotlib — reduce el consumo de RAM, abre el Dashboard en **~19 ms**, cualquier módulo CRUD en **~30 ms** y cambia entre pantallas cacheadas en **< 1 ms**.
- **Caché de vistas con `grid()`/`grid_remove()` e invalidación automática (`version_bd`)**: cero solapamientos visuales (*ghosting*) y cero consultas redundantes si no hubo escrituras en SQLite.
- **Diseño minimalista y limpio**: paleta oscura sobria con bordes de 1px, botones planos deterministas y cero saturación visual.
- **Tablas optimizadas (`TablaModerna`)**:
  - **Paginación virtualizada** (25 / 50 / 100 filas por página) para manejar miles de registros sin lag.
  - **Búsqueda en vivo con *debouncing*** y **ordenamiento inteligente** (`▲` / `▼` para moneda, números, porcentajes y texto).
  - **Filtros rápidos**, filas alternas (*zebra*), resaltado semántico (agotado, stock bajo, servicio, oferta), limpieza sincronizada de selección y **exportación segura a CSV**.

### 🛡️ Seguridad y Control de Integridad
- **Autenticación endurecida**: contraseñas cifradas con **PBKDF2-HMAC-SHA256** (200,000 iteraciones + sal aleatoria), verificación en tiempo constante y **bloqueo temporal anti-fuerza bruta** (5 intentos fallidos).
- **Cambio de contraseña y alerta inicial**: opción para actualizar contraseña propia desde la barra lateral y aviso automático si el administrador mantiene la clave inicial `admin`.
- **RBAC en interfaz y backend (`database/seguridad.py`)**: permisos verificados por rol (`Administrador`, `Encargado`, `Cajero`), protegiendo al administrador principal contra degradación o baja y evitando auto-eliminación.
- **Transacciones atómicas (`BEGIN IMMEDIATE`)**: `registrar_venta_detallado` valida cantidades finitas, verifica existencias reales en BD y recalcula precios/totales del lado del servidor para evitar sobreventa o manipulación de precios.
- **Protección contra CSV/Formula Injection**: sanitiza celdas exportadas a CSV que comiencen con `=`, `+`, `-`, `@`.
- **Rutas seguras y logs rotativos**: protección contra *path traversal* en `rutas.py` y `RotatingFileHandler` (máx. 2 MB × 3 respaldos) sin exponer errores internos de SQLite al usuario.

### 🛒 Punto de Venta y Gestión Completa
- **POS**: lector de código de barras, buscador de catálogo (**`F2`**), soporte para productos físicos y servicios, ofertas automáticas, modal de cobro (**`F12`**) con montos rápidos, **tickets térmicos PDF (80 mm)** e **Historial de Ventas** con reimpresión.
- **Módulos**: Dashboard Analítico (4 KPIs, gráficas y vista de Alertas de Stock Bajo), Inventario, Clientes, Proveedores, Gastos Operativos, Mermas/Ajustes, Ofertas con vigencia automática y Personal.

---

## 📁 Estructura del Proyecto

```text
Proyecto Pape/
├── main.py                     # Punto de entrada, logging rotativo y manejo seguro de excepciones
├── rutas.py                    # Resolución segura de recursos y datos (dev / portable .exe)
├── build_portable.ps1          # Script de compilación en un paso para dist/Pape_POS.exe
├── Pape_POS.spec               # Configuración PyInstaller (ejecutable portable único)
├── generador_stress.py         # Poblador opcional de datos de demostración/estrés
├── requirements.txt            # Dependencias mínimas del proyecto
├── assets/
│   ├── logopape.png            # Logotipo del sistema y tickets PDF
│   └── logopape.ico            # Ícono de Windows para Pape_POS.exe
├── database/
│   ├── conexion.py             # Context manager SQLite + bloqueo IMMEDIATE + versión de cambios
│   ├── inicializador.py        # Esquema con restricciones CHECK, 17 índices, triggers y semillas
│   ├── seguridad.py            # Rate-limiter de login, sesión RBAC, validadores y sanitización CSV
│   ├── crud_usuarios.py        # Autenticación PBKDF2 y gestión de personal
│   ├── crud_inventario.py      # Productos, servicios, categorías y métricas de stock
│   ├── crud_operaciones.py     # Ventas atómicas anti-manipulación e historial
│   ├── crud_graficas.py        # Consultas analíticas para Dashboard y Home Hub
│   ├── crud_clientes.py        # Directorio de clientes con validación RFC/correo
│   ├── crud_proveedores.py     # Directorio de proveedores
│   ├── crud_promociones.py     # Ofertas y descuentos por rango de fechas
│   ├── crud_gastos.py          # Control de gastos operativos
│   ├── crud_mermas.py          # Mermas atómicas con validación de existencias
│   ├── crud_caja.py            # Apertura y cierre de turnos de caja
│   └── crud_compras.py         # Registro de compras a proveedores
├── gui/
│   ├── tema.py                 # Diseño Slate/Obsidian con caché de fuentes y estilos
│   ├── componentes.py          # TablaModerna, EncabezadoModulo, TarjetaKPI, TarjetaFormulario, Toast
│   ├── modal_buscador.py       # Buscador modal paginado reutilizable
│   ├── login.py                # Inicio de sesión con bloqueo anti-fuerza bruta
│   ├── menu_principal.py       # Sidebar, caché de vistas, reloj, Home Hub y cambio de clave
│   └── pantalla_*.py           # Pantallas de Ventas, Dashboard, Inventario, Clientes, etc.
└── tests/
    └── test_database.py        # Suite de pruebas (seguridad, RBAC, triggers, CRUD, CSV/rutas)
```

---

## 🚀 Instalación y Ejecución (Modo Desarrollo)

### Requisitos previos
- **Python 3.11+** (recomendado 3.12 o superior)

```bash
# 1. Clonar el repositorio
git clone https://github.com/DiabloAzTEkA/sistema-pos-papeleria.git
cd sistema-pos-papeleria

# 2. Crear y activar entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # En Windows PowerShell

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python main.py
```

### Credenciales iniciales
| Usuario | Contraseña | Rol |
| :--- | :--- | :--- |
| `admin` | `admin` | Administrador *(el sistema recomendará cambiarla al iniciar)* |

---

## 📦 Versión Portable (`Pape_POS.exe`)

Para generar el ejecutable portable de un solo archivo:

```powershell
pip install pyinstaller
.\build_portable.ps1
```

Esto genera **`dist\Pape_POS.exe`** (versión portable ligera). El usuario solo tiene que copiar y ejecutar **`Pape_POS.exe`** en cualquier carpeta o memoria USB (sin instalar Python): al abrirse por primera vez creará automáticamente junto al ejecutable:
- `pape.db` — Base de datos SQLite completa (tablas, 17 índices, triggers y usuario administrador).
- `tickets/` — Carpeta donde se guardan los comprobantes PDF.
- `logs/` — Registros rotativos del sistema.

*(Si el ejecutable se coloca en una carpeta de solo lectura como `Program Files`, guarda sus datos automáticamente en `%LOCALAPPDATA%\Pape_POS`.)*

> 💡 Para compartir el ejecutable en GitHub, súbelo en la sección **Releases** del repositorio (la carpeta `dist/` se mantiene ignorada en `.gitignore` para no inflar el historial de Git).

---

## 🧪 Pruebas Automatizadas

```bash
python -m unittest discover -s tests -v
```

---

## 📄 Licencia

Distribuido bajo la licencia **MIT**. Consulta [LICENSE](LICENSE).
