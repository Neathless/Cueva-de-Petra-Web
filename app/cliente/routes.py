"""Controlador del cliente."""
from decimal import Decimal, InvalidOperation

import psycopg2
from flask import abort, flash, g, redirect, render_template, request, url_for

from ..db import mensaje_error, salud
from ..models import catalogo, folios
from ..seguridad import requiere_rol
from . import bp


def _entero(valor):
    try:
        n = int(valor)
        return n if n > 0 else None
    except (TypeError, ValueError):
        return None


def _decimal(valor):
    try:
        d = Decimal(valor)
        return d if d >= 0 else None
    except (TypeError, ValueError, InvalidOperation):
        return None


# endpoint "cliente.catalogo"; la función se llama distinto para no chocar
# con el módulo models.catalogo importado arriba.
@bp.route("/", endpoint="catalogo")
def catalogo_view():
    filtros = {
        "q": request.args.get("q", "").strip()[:100],
        "franquicia": _entero(request.args.get("franquicia")),
        "categoria": _entero(request.args.get("categoria")),
        "min": _decimal(request.args.get("min")),
        "max": _decimal(request.args.get("max")),
    }
    productos = catalogo.listar_productos(
        texto=filtros["q"] or None,
        franquicia_id=filtros["franquicia"],
        categoria_id=filtros["categoria"],
        precio_min=filtros["min"],
        precio_max=filtros["max"],
    )
    return render_template(
        "cliente/catalogo.html",
        productos=productos,
        filtros=filtros,
        franquicias=catalogo.listar_franquicias(),
        categorias=catalogo.listar_categorias(),
    )


@bp.route("/producto/<int:producto_id>")
def producto(producto_id: int):
    p = catalogo.obtener_producto(producto_id)
    if p is None:
        abort(404)
    return render_template("cliente/producto.html", p=p, dias_apartado=catalogo.dias_apartado())


@bp.route("/apartar/<int:producto_id>", methods=["POST"])
@requiere_rol("CLIENTE")
def apartar(producto_id: int):
    try:
        folio = folios.crear(g.usuario["id"], producto_id)
    except psycopg2.Error as exc:
        flash(mensaje_error(exc), "danger")
        return redirect(url_for("cliente.producto", producto_id=producto_id))

    flash(
        f"¡Listo! Tu folio es {folio['codigo']}. Preséntalo en sucursal, paga y recoge "
        f"antes del {folio['vence_en']:%d/%m/%Y %H:%M}.",
        "success",
    )
    # ?nuevo= solo marca qué folio se anima al llegar; no da acceso a nada.
    return redirect(url_for("cliente.mis_apartados", nuevo=folio["codigo"]))


@bp.route("/mis-apartados")
@requiere_rol("CLIENTE")
def mis_apartados():
    return render_template(
        "cliente/mis_apartados.html",
        folios=folios.de_usuario(g.usuario["id"]),
        nuevo=request.args.get("nuevo", ""),
    )


@bp.route("/salud")
def salud_view():
    """Diagnóstico rápido: ¿responde la base de datos? (reemplaza al viejo /test-db)"""
    ok = salud()
    return {"app": "ok", "base_de_datos": "ok" if ok else "error"}, (200 if ok else 503)
