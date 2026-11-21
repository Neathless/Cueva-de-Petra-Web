"""Blueprint de autenticación: registro, inicio y cierre de sesión."""
from flask import Blueprint

bp = Blueprint("auth", __name__)

from . import routes  # noqa: E402,F401  (registra las rutas en el blueprint)
