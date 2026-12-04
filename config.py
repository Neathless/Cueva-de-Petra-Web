"""
config.py — Configuración de la aplicación.

Los secretos (SECRET_KEY, credenciales de BD) se leen del archivo .env,
que NO se sube a GitHub. El código nunca contiene contraseñas.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class Config:
    # Firma las cookies de sesión: sin ella, cualquiera podría falsificar una sesión.
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Cookies de sesión endurecidas
    SESSION_COOKIE_HTTPONLY = True        # JavaScript no puede leer la cookie (mitiga XSS)
    SESSION_COOKIE_SAMESITE = "Lax"       # el navegador no la envía en peticiones de otros sitios (mitiga CSRF)
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"  # 1 en producción con HTTPS
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # Tamaño máximo de una petición (protege la subida de imágenes)
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

    # Reglas del negocio configurables
    PASSWORD_MIN_LENGTH = 8
