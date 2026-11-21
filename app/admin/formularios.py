"""
Validación del formulario de productos (lado servidor).

Devuelve los datos ya convertidos a tipos de Python y un diccionario de
errores por campo. La BD vuelve a validar con CHECK (defensa en profundidad).
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation


def _a_decimal(texto: str):
    try:
        return Decimal(texto.replace(",", ""))
    except (InvalidOperation, AttributeError):
        return None


def _a_entero(texto: str):
    try:
        return int(texto)
    except (TypeError, ValueError):
        return None


def validar_producto(form, categorias_validas: set[int], franquicias_validas: set[int]):
    errores: dict[str, str] = {}
    crudo = {k: (form.get(k) or "").strip() for k in
             ("nombre", "descripcion", "franquicia_id", "categoria_id",
              "precio", "precio_oferta", "stock", "imagen_url")}

    datos = {
        "nombre": crudo["nombre"],
        "descripcion": crudo["descripcion"] or None,
        "imagen_url": crudo["imagen_url"] or None,
        "es_preventa": form.get("es_preventa") == "on",
    }

    if not datos["nombre"]:
        errores["nombre"] = "El nombre es obligatorio."
    elif len(datos["nombre"]) > 150:
        errores["nombre"] = "Máximo 150 caracteres."

    datos["categoria_id"] = _a_entero(crudo["categoria_id"])
    if datos["categoria_id"] not in categorias_validas:
        errores["categoria_id"] = "Selecciona una categoría."

    datos["franquicia_id"] = _a_entero(crudo["franquicia_id"]) if crudo["franquicia_id"] else None
    if datos["franquicia_id"] is not None and datos["franquicia_id"] not in franquicias_validas:
        errores["franquicia_id"] = "Franquicia no válida."

    datos["precio"] = _a_decimal(crudo["precio"])
    if datos["precio"] is None or datos["precio"] <= 0:
        errores["precio"] = "El precio es obligatorio y debe ser mayor a 0."

    datos["precio_oferta"] = _a_decimal(crudo["precio_oferta"]) if crudo["precio_oferta"] else None
    if datos["precio_oferta"] is not None:
        if datos["precio_oferta"] <= 0:
            errores["precio_oferta"] = "El precio de oferta debe ser mayor a 0."
        elif datos["precio"] and datos["precio_oferta"] >= datos["precio"]:
            errores["precio_oferta"] = "La oferta debe ser menor al precio normal."

    datos["stock"] = _a_entero(crudo["stock"])
    if datos["stock"] is None or datos["stock"] < 0:
        errores["stock"] = "Las piezas deben ser un número entero mayor o igual a 0."

    if datos["imagen_url"] and not datos["imagen_url"].startswith(("http://", "https://")):
        errores["imagen_url"] = "La imagen debe ser una URL que empiece con http:// o https://"

    return datos, errores, crudo
