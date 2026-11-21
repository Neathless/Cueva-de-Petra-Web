"""Blueprint del administrador: panel, inventario y folios."""
from flask import Blueprint, abort, flash, g, redirect, request, url_for

bp = Blueprint("admin", __name__)


@bp.before_request
def proteger_todo_el_modulo():
    """
    Se ejecuta antes de CUALQUIER ruta de /admin. Proteger el blueprint
    completo en un solo lugar evita olvidar el decorador en una ruta nueva.
    """
    if g.usuario is None:
        flash("Inicia sesión como administrador.", "warning")
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
    if g.usuario["rol"] != "ADMIN":
        abort(403)


from . import routes  # noqa: E402,F401
