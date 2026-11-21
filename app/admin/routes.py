"""Controlador del administrador (todas las rutas ya están protegidas en __init__.py)."""
import psycopg2
from flask import abort, flash, g, redirect, render_template, request, url_for

from ..db import expirar_folios, mensaje_error
from ..models import catalogo, folios
from ..seguridad import destino_seguro
from . import bp
from .formularios import validar_producto


# ---------------------------------------------------------------------------
# Panel
# ---------------------------------------------------------------------------
@bp.route("/")
def dashboard():
    return render_template(
        "admin/dashboard.html",
        resumen=folios.resumen(),
        stock_bajo=catalogo.stock_bajo(),
        pendientes=folios.listar(estado="APARTADO", limite=10),
    )


# ---------------------------------------------------------------------------
# Inventario
# ---------------------------------------------------------------------------
@bp.route("/inventario")
def inventario():
    q = request.args.get("q", "").strip()[:100]
    productos = catalogo.listar_productos(texto=q or None, incluir_inactivos=True)
    return render_template("admin/inventario.html", productos=productos, q=q)


def _formulario_producto(producto_id=None):
    """Alta y edición comparten el mismo formulario y la misma validación."""
    categorias = catalogo.listar_categorias()
    franquicias = catalogo.listar_franquicias()
    actual = None
    if producto_id is not None:
        actual = catalogo.obtener_producto(producto_id, incluir_inactivos=True)
        if actual is None:
            abort(404)

    errores, valores = {}, {}
    if actual:
        valores = {k: ("" if actual[k] is None else str(actual[k])) for k in
                   ("nombre", "descripcion", "franquicia_id", "categoria_id",
                    "precio", "precio_oferta", "stock", "imagen_url")}
        valores["es_preventa"] = actual["es_preventa"]

    if request.method == "POST":
        datos, errores, valores = validar_producto(
            request.form,
            {c["id"] for c in categorias},
            {f["id"] for f in franquicias},
        )
        valores["es_preventa"] = datos["es_preventa"]
        if not errores:
            try:
                if actual:
                    catalogo.actualizar_producto(producto_id, datos)
                    flash(f"Se actualizó «{datos['nombre']}».", "success")
                else:
                    catalogo.crear_producto(datos)
                    flash(f"Se dio de alta «{datos['nombre']}».", "success")
                return redirect(url_for("admin.inventario"))
            except psycopg2.Error as exc:
                flash(mensaje_error(exc), "danger")

    return render_template(
        "admin/producto_form.html",
        actual=actual, valores=valores, errores=errores,
        categorias=categorias, franquicias=franquicias,
    ), (400 if errores else 200)


@bp.route("/inventario/nuevo", methods=["GET", "POST"])
def producto_nuevo():
    return _formulario_producto()


@bp.route("/inventario/<int:producto_id>/editar", methods=["GET", "POST"])
def producto_editar(producto_id: int):
    return _formulario_producto(producto_id)


@bp.route("/inventario/<int:producto_id>/estado", methods=["POST"])
def producto_estado(producto_id: int):
    activar = request.form.get("accion") == "activar"
    fila = catalogo.cambiar_activo(producto_id, activar)
    if fila is None:
        abort(404)
    flash(f"«{fila['nombre']}» {'volvió al' if activar else 'se retiró del'} catálogo.", "info")
    return redirect(url_for("admin.inventario"))


# ---------------------------------------------------------------------------
# Folios
# ---------------------------------------------------------------------------
def _volver():
    """Regresa a la página desde donde se envió el formulario (solo rutas internas)."""
    return destino_seguro(request.form.get("volver")) or url_for("admin.folios_lista")


@bp.route("/folios")
def folios_lista():
    estado = request.args.get("estado", "APARTADO")
    codigo = request.args.get("codigo", "").strip()[:20]
    return render_template(
        "admin/folios.html",
        folios=folios.listar(estado=estado, codigo=codigo or None),
        estado=estado, codigo=codigo, estados=folios.ESTADOS,
    )


@bp.route("/folios/<codigo>/entregar", methods=["POST"])
def folio_entregar(codigo: str):
    try:
        fila = folios.entregar(codigo, g.usuario["id"])
    except psycopg2.Error as exc:
        flash(mensaje_error(exc), "danger")
    else:
        if fila is None:
            abort(404)
        flash(f"Folio {fila['codigo']} pagado y entregado.", "success")
    return redirect(_volver())


@bp.route("/folios/<codigo>/cancelar", methods=["POST"])
def folio_cancelar(codigo: str):
    motivo = request.form.get("motivo", "").strip()
    if not motivo:
        flash("Escribe el motivo de la cancelación.", "warning")
        return redirect(_volver())
    try:
        fila = folios.cancelar(codigo, motivo[:255])
    except psycopg2.Error as exc:
        flash(mensaje_error(exc), "danger")
    else:
        if fila is None:
            abort(404)
        flash(f"Folio {fila['codigo']} cancelado; la pieza regresó al inventario.", "info")
    return redirect(_volver())


@bp.route("/folios/expirar", methods=["POST"])
def folios_expirar():
    """Ejecuta a mano el mismo proceso que corre el cron diario."""
    n = expirar_folios()
    flash(f"Se expiraron {n} folio(s) vencido(s).", "info")
    return redirect(url_for("admin.dashboard"))
