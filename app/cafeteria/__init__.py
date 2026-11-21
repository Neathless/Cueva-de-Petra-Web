"""
Blueprint de la cafetería: módulo ESTÁTICO.

No importa ningún modelo ni consulta la base de datos (requisito de la HU
"Visualización de menú de cafetería"). Si PostgreSQL se cae, el menú sigue
funcionando: los módulos están desacoplados.
"""
from flask import Blueprint, render_template

bp = Blueprint("cafeteria", __name__)


@bp.route("/")
def menu():
    return render_template("menu_cafeteria.html")
