"""
Blueprint de la cafetería: módulo ESTÁTICO.

No importa ningún modelo ni consulta la base de datos (requisito de la HU
"Visualización de menú de cafetería"). Si PostgreSQL se cae, el menú sigue
funcionando: los módulos están desacoplados.
"""
from pathlib import Path

from flask import Blueprint, current_app, render_template, url_for

from .menu import COMBOS, SECCIONES

bp = Blueprint("cafeteria", __name__)

EXTENSIONES = (".webp", ".jpg", ".jpeg", ".png")


def _url_foto(nombre: str):
    """Devuelve la URL de la foto del platillo si el archivo existe; si no, None."""
    carpeta = Path(current_app.static_folder) / "img" / "cafeteria"
    for ext in EXTENSIONES:
        if (carpeta / f"{nombre}{ext}").is_file():
            return url_for("static", filename=f"img/cafeteria/{nombre}{ext}")
    return None


@bp.route("/")
def menu():
    secciones = [
        {**s, "platillos": [{**p, "foto_url": _url_foto(p["foto"])} for p in s["platillos"]]}
        for s in SECCIONES
    ]
    return render_template("menu_cafeteria.html", secciones=secciones, combos=COMBOS)
