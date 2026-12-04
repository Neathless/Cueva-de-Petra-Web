"""Modelo del catálogo: productos, franquicias, categorías y stock."""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from ..db import consultar, consultar_uno, ejecutar

_SELECT_PRODUCTO = """
    SELECT p.id, p.nombre, p.descripcion, p.precio, p.precio_oferta,
           COALESCE(p.precio_oferta, p.precio) AS precio_final,
           p.stock, p.imagen_url, p.es_preventa, p.activo,
           p.franquicia_id, f.nombre AS franquicia,
           p.categoria_id,  c.nombre AS categoria
      FROM productos p
      JOIN categorias  c ON c.id = p.categoria_id
      LEFT JOIN franquicias f ON f.id = p.franquicia_id
"""


def _escapar_like(texto: str) -> str:
    """Los comodines % y _ que escriba el usuario se buscan literalmente."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def listar_productos(
    texto: Optional[str] = None,
    franquicia_id: Optional[int] = None,
    categoria_id: Optional[int] = None,
    precio_min: Optional[Decimal] = None,
    precio_max: Optional[Decimal] = None,
    incluir_inactivos: bool = False,
) -> list[dict]:
    """
    Filtros dinámicos SEGUROS: el SQL se arma solo con fragmentos fijos escritos
    aquí; los valores del usuario van siempre en la lista de parámetros.
    """
    condiciones: list[str] = []
    params: list = []

    if not incluir_inactivos:
        condiciones.append("p.activo")
    if texto:
        condiciones.append("p.nombre ILIKE %s")
        params.append(f"%{_escapar_like(texto)}%")
    if franquicia_id:
        condiciones.append("p.franquicia_id = %s")
        params.append(franquicia_id)
    if categoria_id:
        condiciones.append("p.categoria_id = %s")
        params.append(categoria_id)
    if precio_min is not None:
        condiciones.append("COALESCE(p.precio_oferta, p.precio) >= %s")
        params.append(precio_min)
    if precio_max is not None:
        condiciones.append("COALESCE(p.precio_oferta, p.precio) <= %s")
        params.append(precio_max)

    where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    orden = "ORDER BY p.activo DESC, p.nombre" if incluir_inactivos else "ORDER BY p.nombre"
    return consultar(f"{_SELECT_PRODUCTO} {where} {orden}", params)


def obtener_producto(producto_id: int, incluir_inactivos: bool = False) -> Optional[dict]:
    sql = f"{_SELECT_PRODUCTO} WHERE p.id = %s"
    if not incluir_inactivos:
        sql += " AND p.activo"
    return consultar_uno(sql, (producto_id,))


def listar_franquicias() -> list[dict]:
    return consultar("SELECT id, nombre FROM franquicias ORDER BY nombre")


def listar_categorias() -> list[dict]:
    return consultar("SELECT id, nombre FROM categorias ORDER BY nombre")


def crear_producto(d: dict) -> dict:
    return ejecutar(
        """
        INSERT INTO productos (nombre, descripcion, franquicia_id, categoria_id,
                               precio, precio_oferta, stock, imagen_url, es_preventa)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (d["nombre"], d["descripcion"], d["franquicia_id"], d["categoria_id"],
         d["precio"], d["precio_oferta"], d["stock"], d["imagen_url"], d["es_preventa"]),
    )


def actualizar_producto(producto_id: int, d: dict) -> Optional[dict]:
    return ejecutar(
        """
        UPDATE productos
           SET nombre = %s, descripcion = %s, franquicia_id = %s, categoria_id = %s,
               precio = %s, precio_oferta = %s, stock = %s, imagen_url = %s, es_preventa = %s
         WHERE id = %s
        RETURNING id
        """,
        (d["nombre"], d["descripcion"], d["franquicia_id"], d["categoria_id"],
         d["precio"], d["precio_oferta"], d["stock"], d["imagen_url"], d["es_preventa"],
         producto_id),
    )


def cambiar_activo(producto_id: int, activo: bool) -> Optional[dict]:
    """Baja/alta LÓGICA: el producto nunca se borra porque tiene folios asociados."""
    return ejecutar(
        "UPDATE productos SET activo = %s WHERE id = %s RETURNING id, nombre, activo",
        (activo, producto_id),
    )


def stock_bajo() -> list[dict]:
    return consultar("SELECT id, nombre, stock FROM v_stock_bajo")


def dias_apartado() -> int:
    """Plazo vigente del apartado (tabla parametros), para mostrarlo al cliente."""
    return consultar_uno("SELECT dias_apartado FROM parametros")["dias_apartado"]
