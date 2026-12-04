"""
seguridad.py — Autenticación, autorización por rol y protección CSRF.

Concentra TODA la lógica de seguridad en un solo módulo (principio de
responsabilidad única): los controladores solo declaran qué protegen.
"""
from __future__ import annotations

import hmac
import secrets
from functools import wraps
from urllib.parse import urlsplit

from flask import abort, flash, g, redirect, request, session, url_for

from .models import usuarios

METODOS_QUE_MODIFICAN = {"POST", "PUT", "PATCH", "DELETE"}

# La cafetería es estática: no debe tocar la base de datos ni para cargar al usuario.
BLUEPRINTS_SIN_BD = {"cafeteria"}


def init_app(app) -> None:
    app.before_request(_validar_csrf)
    app.before_request(_cargar_usuario)
    app.jinja_env.globals["csrf_token"] = csrf_token


# ---------------------------------------------------------------------------
# Sesión
# ---------------------------------------------------------------------------
def _cargar_usuario() -> None:
    """
    Antes de cada petición, carga al usuario desde la BD con el id guardado en
    la sesión. Los permisos usan el rol leído de la BD (no la copia que se guarda
    en la sesión para mostrar): si un admin desactiva una cuenta o cambia un
    rol, el cambio aplica en la siguiente petición.
    """
    g.usuario = None
    if request.endpoint == "static":
        return
    if request.blueprint in BLUEPRINTS_SIN_BD:
        # Solo para mostrar el nombre en la barra: datos de la sesión firmada,
        # sin consultar la BD. Estas páginas no tienen acciones protegidas.
        if session.get("usuario_id") is not None:
            g.usuario = {"id": session["usuario_id"], "nombre": session.get("nombre", ""),
                         "rol": session.get("rol", "CLIENTE"), "activo": True}
        return
    usuario_id = session.get("usuario_id")
    if usuario_id is None:
        return
    usuario = usuarios.buscar_por_id(usuario_id)
    if usuario and usuario["activo"]:
        g.usuario = usuario
    else:
        session.clear()


def iniciar_sesion(usuario: dict) -> None:
    # Se limpia la sesión anterior para evitar fijación de sesión (session fixation).
    session.clear()
    session.permanent = True
    session["usuario_id"] = usuario["id"]
    # Copia solo para mostrar (barra de la cafetería); los permisos siempre se leen de la BD.
    session["nombre"] = usuario["nombre"]
    session["rol"] = usuario["rol"]


def cerrar_sesion() -> None:
    session.clear()


# ---------------------------------------------------------------------------
# Autorización (decoradores para los controladores)
# ---------------------------------------------------------------------------
def login_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if g.usuario is None:
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("auth.login", next=_ruta_actual()))
        return vista(*args, **kwargs)
    return envoltura


def requiere_rol(*roles: str):
    """
    Uso:  @requiere_rol("ADMIN")
    La verificación ocurre en el SERVIDOR: ocultar un botón en el HTML no es
    seguridad, porque cualquiera puede escribir la URL a mano.
    """
    def decorador(vista):
        @wraps(vista)
        @login_requerido
        def envoltura(*args, **kwargs):
            if g.usuario["rol"] not in roles:
                abort(403)
            return vista(*args, **kwargs)
        return envoltura
    return decorador


def destino_seguro(url: str | None) -> str | None:
    """
    Evita redirecciones abiertas (open redirect): solo se acepta ?next= si es
    una ruta interna, p. ej. "/mis-apartados", nunca "https://sitio-falso.com".
    """
    if not url:
        return None
    partes = urlsplit(url)
    if partes.scheme or partes.netloc or not url.startswith("/") or url.startswith("//"):
        return None
    return url


def _ruta_actual() -> str:
    return request.full_path.rstrip("?")


# ---------------------------------------------------------------------------
# CSRF (Cross-Site Request Forgery)
# ---------------------------------------------------------------------------
def csrf_token() -> str:
    """Token aleatorio por sesión; cada formulario lo envía en un campo oculto."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def _validar_csrf() -> None:
    """
    Toda petición que modifica datos debe traer el token de la sesión. Un sitio
    malicioso puede hacer que tu navegador envíe un formulario a esta app, pero
    no puede leer tu token, así que la petición se rechaza.
    """
    if request.method not in METODOS_QUE_MODIFICAN:
        return
    esperado = session.get("_csrf")
    recibido = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    # compare_digest compara en tiempo constante (evita ataques de temporización)
    if not esperado or not recibido or not hmac.compare_digest(esperado, recibido):
        abort(400)
