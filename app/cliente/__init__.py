"""Blueprint del cliente: catálogo, apartado y "Mis apartados"."""
from flask import Blueprint

bp = Blueprint("cliente", __name__)

from . import routes  # noqa: E402,F401
