"""
Modelo de folios de apartado (Click & Collect).

Las reglas duras (stock, precio congelado, vencimiento, transiciones de
estado) las garantiza la BD con triggers; aquí solo se invocan.
"""
from __future__ import annotations

from typing import Optional

from ..db import consultar, consultar_uno, ejecutar
from .catalogo import _escapar_like

ESTADOS = ("APARTADO", "ENTREGADO", "CANCELADO", "EXPIRADO")


def crear(usuario_id: int, producto_id: int) -> dict:
    """
    No se envía el precio ni el estado: el trigger los fija desde la BD, así
    que el cliente no puede manipularlos aunque altere el formulario.
    """
    return ejecutar(
        """
        INSERT INTO folios (usuario_id, producto_id)
        VALUES (%s, %s)
        RETURNING codigo, total, vence_en
        """,
        (usuario_id, producto_id),
    )


def de_usuario(usuario_id: int) -> list[dict]:
    """Solo los folios del usuario en sesión (evita ver folios ajenos: IDOR)."""
    return consultar(
        "SELECT * FROM v_folios WHERE usuario_id = %s ORDER BY creado_en DESC",
        (usuario_id,),
    )


def buscar(codigo: str) -> Optional[dict]:
    return consultar_uno("SELECT * FROM v_folios WHERE codigo = %s", (codigo.strip().upper(),))


def listar(estado: Optional[str] = None, codigo: Optional[str] = None, limite: int = 200) -> list[dict]:
    condiciones, params = [], []
    if estado in ESTADOS:
        condiciones.append("estado = %s")
        params.append(estado)
    if codigo:
        condiciones.append("codigo ILIKE %s")
        params.append(f"%{_escapar_like(codigo.strip())}%")
    where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    params.append(limite)
    return consultar(f"SELECT * FROM v_folios {where} ORDER BY creado_en DESC LIMIT %s", params)


def entregar(codigo: str, admin_id: int) -> Optional[dict]:
    """El cliente pagó en caja y recogió su producto."""
    return ejecutar(
        """
        UPDATE folios SET estado = 'ENTREGADO', entregado_por = %s
         WHERE codigo = %s
        RETURNING codigo
        """,
        (admin_id, codigo.strip().upper()),
    )


def cancelar(codigo: str, motivo: str) -> Optional[dict]:
    """La pieza regresa al stock (lo hace el trigger)."""
    return ejecutar(
        """
        UPDATE folios SET estado = 'CANCELADO', motivo_cierre = %s
         WHERE codigo = %s
        RETURNING codigo
        """,
        (motivo.strip(), codigo.strip().upper()),
    )


def resumen() -> dict:
    """Datos para el panel del administrador."""
    return consultar_uno(
        """
        SELECT COUNT(*) FILTER (WHERE estado = 'APARTADO')  AS apartados,
               COUNT(*) FILTER (WHERE estado = 'ENTREGADO') AS entregados,
               COUNT(*) FILTER (WHERE estado = 'CANCELADO') AS cancelados,
               COUNT(*) FILTER (WHERE estado = 'EXPIRADO')  AS expirados,
               COUNT(*) FILTER (WHERE estado = 'APARTADO' AND vence_en < now()) AS vencidos_sin_procesar,
               COALESCE(SUM(total) FILTER (WHERE estado = 'ENTREGADO'), 0) AS total_vendido
          FROM folios
        """
    )
