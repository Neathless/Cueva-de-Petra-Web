"""
Subida segura de imágenes de producto.

Un archivo subido es entrada NO confiable. Por eso:
  1. Se limita el tamaño (MAX_CONTENT_LENGTH en config.py, 5 MB).
  2. No se confía en la extensión ni en el tipo que manda el navegador:
     Pillow abre el archivo y verifica que realmente sea JPEG, PNG o WebP.
  3. Se vuelve a codificar la imagen (re-encode) a WebP: así se descarta
     cualquier contenido extra escondido en el archivo original y se reduce
     su peso.
  4. El nombre lo genera el servidor (uuid4): el usuario no controla la ruta,
     lo que evita sobrescribir archivos o "path traversal" (../../).
"""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError

FORMATOS_PERMITIDOS = {"JPEG", "PNG", "WEBP"}
LADO_MAXIMO = 1200
CARPETA_URL = "/static/uploads/productos/"
PATRON_LOCAL = re.compile(r"^/static/uploads/productos/[0-9a-f]{32}\.webp$")

# Protección contra "bombas de descompresión" (imágenes diminutas en bytes
# que al abrirse ocupan gigas de memoria).
Image.MAX_IMAGE_PIXELS = 40_000_000


class ImagenInvalida(ValueError):
    pass


def _carpeta() -> Path:
    carpeta = Path(current_app.static_folder) / "uploads" / "productos"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def guardar(archivo) -> str:
    """Valida, re-codifica y guarda. Devuelve la URL pública (/static/...)."""
    try:
        with Image.open(archivo.stream) as img:
            if img.format not in FORMATOS_PERMITIDOS:
                raise ImagenInvalida("Solo se aceptan imágenes JPG, PNG o WebP.")
            img.verify()  # detecta archivos corruptos o manipulados
        archivo.stream.seek(0)
        with Image.open(archivo.stream) as img:
            img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
            img.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
            nombre = f"{uuid.uuid4().hex}.webp"
            img.save(_carpeta() / nombre, "WEBP", quality=85, method=4)
    except ImagenInvalida:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError):
        raise ImagenInvalida("El archivo no es una imagen válida.")
    return CARPETA_URL + nombre


def es_local(url: str | None) -> bool:
    return bool(url) and bool(PATRON_LOCAL.match(url))


def borrar(url: str | None) -> None:
    """Borra una imagen subida que ya no se usa (nunca toca rutas arbitrarias)."""
    if not es_local(url):
        return
    ruta = _carpeta() / os.path.basename(url)
    try:
        ruta.unlink()
    except FileNotFoundError:
        pass
