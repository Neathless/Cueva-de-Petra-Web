"""Modelo de usuarios: registro y autenticación."""
from __future__ import annotations

from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from ..db import consultar_uno, ejecutar

# Hash de relleno: si el correo no existe, igual se verifica una contraseña para
# que la respuesta tarde lo mismo y no se pueda deducir qué correos están registrados.
_HASH_DE_RELLENO = generate_password_hash("contraseña-de-relleno")


def buscar_por_id(usuario_id: int) -> Optional[dict]:
    return consultar_uno(
        "SELECT id, email, nombre, telefono, rol, activo FROM usuarios WHERE id = %s",
        (usuario_id,),
    )


def crear_cliente(email: str, nombre: str, password: str, telefono: Optional[str] = None) -> dict:
    """El registro público SOLO crea clientes; el rol no lo elige el formulario."""
    return ejecutar(
        """
        INSERT INTO usuarios (email, password_hash, nombre, telefono, rol)
        VALUES (%s, %s, %s, %s, 'CLIENTE')
        RETURNING id, email, nombre, rol, activo
        """,
        (email.strip().lower(), generate_password_hash(password), nombre.strip(), telefono or None),
    )


def autenticar(email: str, password: str) -> Optional[dict]:
    """Devuelve el usuario si las credenciales son correctas; si no, None."""
    fila = consultar_uno(
        """
        SELECT id, email, nombre, rol, activo, password_hash
          FROM usuarios
         WHERE lower(email) = lower(%s)
        """,
        (email.strip(),),
    )
    if fila is None:
        check_password_hash(_HASH_DE_RELLENO, password)
        return None
    if not check_password_hash(fila.pop("password_hash"), password) or not fila["activo"]:
        return None
    return fila
