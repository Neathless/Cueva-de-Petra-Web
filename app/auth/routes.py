"""Controlador de autenticación."""
import re

import psycopg2
from flask import current_app, flash, g, redirect, render_template, request, url_for

from ..db import mensaje_error
from ..models import usuarios
from ..seguridad import cerrar_sesion, destino_seguro, iniciar_sesion
from . import bp

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _destino_por_rol(usuario: dict) -> str:
    return url_for("admin.dashboard") if usuario["rol"] == "ADMIN" else url_for("cliente.catalogo")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if g.usuario:
        return redirect(_destino_por_rol(g.usuario))

    datos = {"nombre": "", "email": "", "telefono": ""}
    errores: dict[str, str] = {}

    if request.method == "POST":
        datos = {k: request.form.get(k, "").strip() for k in datos}
        password = request.form.get("password", "")
        confirmar = request.form.get("confirmar", "")
        minimo = current_app.config["PASSWORD_MIN_LENGTH"]

        # Validación en el servidor (la del navegador se puede saltar)
        if not datos["nombre"]:
            errores["nombre"] = "El nombre es obligatorio."
        if not EMAIL_RE.match(datos["email"]):
            errores["email"] = "Escribe un correo válido."
        if len(password) < minimo:
            errores["password"] = f"La contraseña debe tener al menos {minimo} caracteres."
        elif password != confirmar:
            errores["confirmar"] = "Las contraseñas no coinciden."

        if not errores:
            try:
                usuario = usuarios.crear_cliente(datos["email"], datos["nombre"], password, datos["telefono"])
            except psycopg2.errors.UniqueViolation:
                errores["email"] = "Ya existe una cuenta con ese correo."
            except psycopg2.Error as exc:
                flash(mensaje_error(exc), "danger")
            else:
                iniciar_sesion(usuario)
                flash(f"¡Bienvenido, {usuario['nombre']}! Ya puedes apartar figuras.", "success")
                return redirect(url_for("cliente.catalogo"))

    return render_template("auth/registro.html", datos=datos, errores=errores), (400 if errores else 200)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario:
        return redirect(_destino_por_rol(g.usuario))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        usuario = usuarios.autenticar(email, request.form.get("password", ""))
        if usuario is None:
            # Mensaje genérico: no revela si el correo existe o no.
            flash("Correo o contraseña incorrectos.", "danger")
            return render_template("auth/login.html", email=email), 401

        iniciar_sesion(usuario)
        siguiente = destino_seguro(request.args.get("next"))
        if usuario["rol"] == "ADMIN" or not siguiente:
            siguiente = _destino_por_rol(usuario)
        return redirect(siguiente)

    return render_template("auth/login.html", email=email)


@bp.route("/logout", methods=["POST"])
def logout():
    # POST (con token CSRF) y no GET: un enlace o imagen en otro sitio no puede cerrarte la sesión.
    cerrar_sesion()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("cliente.catalogo"))
