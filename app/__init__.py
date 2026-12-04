"""
app/__init__.py — Fábrica de la aplicación (Application Factory).

create_app() arma la aplicación pieza por pieza: configuración, base de datos,
seguridad y los cuatro módulos (Blueprints). Así la app no se crea al importar
el archivo, y se pueden crear instancias distintas (p. ej. una para pruebas).
"""
from decimal import Decimal

from flask import Flask, render_template

from config import Config


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Falta SECRET_KEY en el archivo .env")

    # --- Capa de datos y seguridad -----------------------------------------
    from . import db, seguridad
    db.init_app(app)
    seguridad.init_app(app)

    # --- Controladores (Blueprints) -----------------------------------------
    from .admin import bp as admin_bp
    from .auth import bp as auth_bp
    from .cafeteria import bp as cafeteria_bp
    from .cliente import bp as cliente_bp

    app.register_blueprint(cliente_bp)                       # /, /producto, /mis-apartados
    app.register_blueprint(auth_bp, url_prefix="/cuenta")    # /cuenta/login, /cuenta/registro
    app.register_blueprint(admin_bp, url_prefix="/admin")    # /admin/...
    app.register_blueprint(cafeteria_bp, url_prefix="/cafeteria")

    _registrar_filtros(app)
    _registrar_errores(app)
    return app


def _registrar_filtros(app: Flask) -> None:
    """Filtros de presentación para las plantillas (capa Vista)."""

    @app.template_filter("moneda")
    def moneda(valor) -> str:
        if valor is None:
            return ""
        return f"${Decimal(valor):,.2f}"

    @app.template_filter("fecha")
    def fecha(valor, formato: str = "%d/%m/%Y %H:%M") -> str:
        return valor.strftime(formato) if valor else ""


def _registrar_errores(app: Flask) -> None:
    """Páginas de error propias: no se muestran trazas internas al usuario."""
    mensajes = {
        400: "La solicitud no es válida. Si enviaste un formulario, recarga la página e inténtalo de nuevo.",
        403: "No tienes permiso para ver esta página.",
        404: "La página que buscas no existe.",
        413: "El archivo es demasiado grande. El máximo es 5 MB.",
        500: "Ocurrió un error interno. Inténtalo más tarde.",
    }
    titulos = {400: "Solicitud no válida", 403: "Acceso restringido", 404: "Página no encontrada",
               413: "Archivo demasiado grande", 500: "Error del servidor"}
    for codigo, mensaje in mensajes.items():
        def manejador(error, codigo=codigo, mensaje=mensaje):
            return render_template("errores.html", codigo=codigo, mensaje=mensaje,
                                   titulo_error=titulos.get(codigo)), codigo
        app.register_error_handler(codigo, manejador)
