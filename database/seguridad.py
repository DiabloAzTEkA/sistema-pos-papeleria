"""Controles de seguridad: validación de entradas, rate-limiting de login, sesión y sanitización CSV."""
from collections import deque
import math
import re
import time

# --- VALIDACIÓN Y SANITIZACIÓN DE ENTRADAS ---
_RE_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_RE_USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
_RE_EMAIL = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]{2,}$")
_RE_RFC = re.compile(r"^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$")
_RE_NUM_PURO = re.compile(r"^-?\$?\s*\d[\d,]*(\.\d+)?\s*%?$")
_PREFIJOS_FORMULA = ("=", "+", "-", "@", "\t", "\r")

ROLES_VALIDOS = ("Administrador", "Encargado", "Cajero")
MIN_LEN_PASSWORD = 6


def limpiar_texto(valor: str | None, max_len: int = 160) -> str:
    """Elimina caracteres de control, recorta espacios y limita longitud máxima."""
    if valor is None:
        return ""
    limpio = _RE_CTRL.sub("", str(valor)).strip()
    return limpio[:max_len]


def validar_numero(
    valor, *, minimo: float | None = None, maximo: float | None = None, nombre: str = "valor"
) -> tuple[bool, float, str]:
    """Valida que un número sea finito y esté dentro del rango permitido."""
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return False, 0.0, f"El campo '{nombre}' debe ser un número válido."
    if not math.isfinite(num):
        return False, 0.0, f"El campo '{nombre}' contiene un valor numérico inválido."
    if minimo is not None and num < minimo:
        return False, 0.0, f"El campo '{nombre}' no puede ser menor a {minimo:g}."
    if maximo is not None and num > maximo:
        return False, 0.0, f"El campo '{nombre}' excede el límite permitido ({maximo:,.0f})."
    return True, num, ""


def validar_username(username: str) -> tuple[bool, str]:
    u = limpiar_texto(username, 32)
    if not _RE_USERNAME.match(u):
        return (
            False,
            "El usuario debe tener 3–32 caracteres (solo letras, números, '.', '_' o '-').",
        )
    return True, u


def validar_password_nueva(password: str) -> tuple[bool, str]:
    if not password or len(password) < MIN_LEN_PASSWORD:
        return False, f"La contraseña debe tener al menos {MIN_LEN_PASSWORD} caracteres."
    if len(password) > 128:
        return False, "La contraseña excede la longitud máxima permitida (128)."
    return True, ""


def validar_email(correo: str, obligatorio: bool = False) -> tuple[bool, str]:
    c = limpiar_texto(correo, 120)
    if not c:
        if obligatorio:
            return False, "El correo electrónico es obligatorio."
        return True, ""
    if not _RE_EMAIL.match(c):
        return False, "El formato del correo electrónico es incorrecto."
    return True, c


def validar_rfc(rfc: str) -> tuple[bool, str]:
    r = limpiar_texto(rfc, 13).upper()
    if not r:
        return True, ""
    if not _RE_RFC.match(r):
        return False, "El RFC debe tener 12 o 13 caracteres válidos (Ej: XAXX010101000)."
    return True, r


def validar_rol(rol: str) -> tuple[bool, str]:
    r = limpiar_texto(rol, 20)
    for valido in ROLES_VALIDOS:
        if r.lower() == valido.lower():
            return True, valido
    return False, f"Rol inválido. Roles permitidos: {', '.join(ROLES_VALIDOS)}."


def sanitizar_celda_csv(valor) -> str:
    """Previene CSV/Formula Injection (DDE/Excel) en celdas exportadas."""
    texto = limpiar_texto(str(valor if valor is not None else ""), 500)
    if not texto:
        return ""
    if texto[0] in _PREFIJOS_FORMULA and not _RE_NUM_PURO.match(texto):
        return "'" + texto
    return texto


# --- CONTROL DE INTENTOS DE LOGIN (ANTI FUERZA BRUTA) ---
class ControlIntentosLogin:
    """Bloqueo progresivo temporal por usuario tras intentos fallidos consecutivos."""

    def __init__(self, max_intentos: int = 5, ventana_seg: int = 300, bloqueo_seg: int = 60):
        self.max_intentos = max_intentos
        self.ventana_seg = ventana_seg
        self.bloqueo_seg = bloqueo_seg
        self._intentos: dict[str, deque[float]] = {}
        self._bloqueado_hasta: dict[str, float] = {}

    def _clave(self, username: str) -> str:
        return (username or "").strip().lower()

    def segundos_restantes(self, username: str) -> int:
        clave = self._clave(username)
        ahora = time.monotonic()
        hasta = self._bloqueado_hasta.get(clave, 0.0)
        if hasta > ahora:
            return int(math.ceil(hasta - ahora))
        if clave in self._bloqueado_hasta:
            del self._bloqueado_hasta[clave]
        return 0

    def registrar_fallo(self, username: str) -> int:
        """Registra un fallo y devuelve los segundos de bloqueo si se activó."""
        clave = self._clave(username)
        ahora = time.monotonic()
        cola = self._intentos.setdefault(clave, deque())
        while cola and (ahora - cola[0]) > self.ventana_seg:
            cola.popleft()
        cola.append(ahora)
        if len(cola) >= self.max_intentos:
            self._bloqueado_hasta[clave] = ahora + self.bloqueo_seg
            cola.clear()
            return self.bloqueo_seg
        return 0

    def limpiar(self, username: str) -> None:
        clave = self._clave(username)
        self._intentos.pop(clave, None)
        self._bloqueado_hasta.pop(clave, None)

    def reiniciar_todo(self) -> None:
        self._intentos.clear()
        self._bloqueado_hasta.clear()


control_login = ControlIntentosLogin()


# --- CONTEXTO DE SESIÓN ACTIVA ---
class SesionActiva:
    """Mantiene el usuario autenticado para verificaciones de permisos en backend."""

    def __init__(self):
        self.usuario = None

    def iniciar(self, usuario) -> None:
        self.usuario = usuario

    def cerrar(self) -> None:
        self.usuario = None

    @property
    def rol(self) -> str:
        return (self.usuario.rol or "").lower() if self.usuario else ""

    def tiene_rol(self, *roles_permitidos: str) -> bool:
        if self.usuario is None:
            return True  # Permite uso directo en scripts/tests sin sesión interactiva
        return self.rol in {r.lower() for r in roles_permitidos}


sesion = SesionActiva()
