"""
db.py — Capa de acceso a datos de La Cueva de Petra (Flask + PostgreSQL).

Responsabilidades (y SOLO estas):
  1. Administrar las conexiones (pool) y las transacciones.
  2. Ofrecer helpers de consulta 100 % parametrizados (anti inyección SQL).
  3. Crear el esquema (schema.sql) y datos semilla.
  4. Exponer comandos CLI: `flask init-db`, `flask crear-admin`, `flask expirar-folios`.

Las reglas de negocio críticas (stock, precio congelado, estados del folio,
vencimiento) viven en schema.sql como restricciones y triggers.

Configuración: archivo .env (NO se sube a GitHub), ver .env.example
Capa: MODELO (infraestructura). Ninguna otra parte del código abre conexiones.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

import click
import psycopg2
from dotenv import load_dotenv
from psycopg2 import errors, pool
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash

load_dotenv()

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

_pool: Optional[pool.ThreadedConnectionPool] = None


def _parametros_conexion() -> dict:
    """Lee las credenciales del .env. Nunca se escriben en el código."""
    faltan = [v for v in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD") if not os.getenv(v)]
    if faltan:
        raise RuntimeError(f"Faltan variables en .env: {', '.join(faltan)}")
    return {
        "host": os.getenv("DB_HOST"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "port": os.getenv("DB_PORT", "5432"),
    }


# ---------------------------------------------------------------------------
# Conexiones y transacciones
# ---------------------------------------------------------------------------
def _get_pool() -> pool.ThreadedConnectionPool:
    """Pool perezoso: reutiliza conexiones en vez de abrir una por petición."""
    global _pool
    if _pool is None:
        _pool = pool.ThreadedConnectionPool(minconn=1, maxconn=10, **_parametros_conexion())
    return _pool


@contextmanager
def transaccion() -> Iterator[RealDictCursor]:
    """
    Unidad de trabajo atómica (ACID): todo lo ejecutado dentro del `with`
    se confirma junto (COMMIT) o se revierte junto (ROLLBACK) ante cualquier error.

        with transaccion() as cur:
            cur.execute("INSERT ...", (a, b))
            cur.execute("UPDATE ...", (c,))
    """
    p = _get_pool()
    conn = p.getconn()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        p.putconn(conn)


def consultar(sql: str, params: Sequence[Any] | dict | None = None) -> list[dict]:
    """SELECT de varias filas. `params` SIEMPRE por separado, nunca con f-strings."""
    with transaccion() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def consultar_uno(sql: str, params: Sequence[Any] | dict | None = None) -> Optional[dict]:
    """SELECT de una fila (o None)."""
    with transaccion() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def ejecutar(sql: str, params: Sequence[Any] | dict | None = None) -> Optional[dict]:
    """INSERT/UPDATE/DELETE. Si el SQL trae RETURNING, devuelve esa fila."""
    with transaccion() as cur:
        cur.execute(sql, params)
        return cur.fetchone() if cur.description else None


# Errores lanzados por los triggers (SQLSTATE P000x) -> mensajes para el usuario.
ERRORES_NEGOCIO = {
    "P0001": "El producto no está disponible.",
    "P0002": "No hay stock suficiente para apartar este producto.",
    "P0003": "Ese folio ya está cerrado.",
    "P0004": "Ese folio ya está cerrado (entregado, cancelado o expirado) y no puede modificarse.",
}


def mensaje_error(exc: psycopg2.Error) -> str:
    """Traduce una excepción de PostgreSQL a un mensaje seguro (sin detalles internos)."""
    if exc.pgcode in ERRORES_NEGOCIO:
        return ERRORES_NEGOCIO[exc.pgcode]
    if isinstance(exc, errors.UniqueViolation):
        return "Ya existe un registro con esos datos."
    if isinstance(exc, (errors.CheckViolation, errors.NotNullViolation)):
        return "Hay datos inválidos o campos obligatorios vacíos."
    if isinstance(exc, errors.ForeignKeyViolation):
        return "El registro está relacionado con otros datos y no puede modificarse así."
    return "Error interno de base de datos."


# ---------------------------------------------------------------------------
# Esquema y semillas
# ---------------------------------------------------------------------------
CATEGORIAS_INICIALES = ("Figuras", "Tarjetas", "Preventas", "Accesorios")
FRANQUICIAS_INICIALES = ("Dragon Ball", "One Piece", "Pokémon", "Naruto", "Marvel")


def init_db() -> None:
    """Crea/actualiza el esquema (idempotente) y carga catálogos base."""
    with transaccion() as cur:
        cur.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
        cur.executemany(
            "INSERT INTO categorias (nombre) VALUES (%s) ON CONFLICT (nombre) DO NOTHING",
            [(c,) for c in CATEGORIAS_INICIALES],
        )
        cur.executemany(
            "INSERT INTO franquicias (nombre) VALUES (%s) ON CONFLICT (nombre) DO NOTHING",
            [(f,) for f in FRANQUICIAS_INICIALES],
        )


def crear_admin(email: str, nombre: str, password: str) -> dict:
    """Los ADMIN no se registran desde la web: se crean por CLI (mínimo privilegio)."""
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")
    return ejecutar(
        """
        INSERT INTO usuarios (email, password_hash, nombre, rol, email_verificado)
        VALUES (%s, %s, %s, 'ADMIN', TRUE)
        RETURNING id, email, rol
        """,
        (email.strip().lower(), generate_password_hash(password), nombre.strip()),
    )


def salud() -> bool:
    """Comprueba que la base responde (usado por /salud)."""
    try:
        return consultar_uno("SELECT 1 AS ok")["ok"] == 1
    except (psycopg2.Error, RuntimeError):
        return False


def expirar_folios() -> int:
    """Expira los folios no recogidos a tiempo y devuelve cuántos se cerraron."""
    return ejecutar("SELECT expirar_folios_vencidos() AS n")["n"]


# ---------------------------------------------------------------------------
# Integración con Flask
# ---------------------------------------------------------------------------
@click.command("init-db")
def init_db_command() -> None:
    init_db()
    click.echo("Esquema de La Cueva de Petra listo.")


@click.command("crear-admin")
@click.option("--email", prompt=True)
@click.option("--nombre", prompt=True)
@click.password_option()
def crear_admin_command(email: str, nombre: str, password: str) -> None:
    try:
        u = crear_admin(email, nombre, password)
        click.echo(f"Administrador creado: {u['email']} (id {u['id']})")
    except ValueError as exc:
        click.echo(f"No se pudo crear: {exc}", err=True)
    except psycopg2.Error as exc:
        click.echo(f"No se pudo crear: {mensaje_error(exc)}", err=True)


@click.command("expirar-folios")
def expirar_folios_command() -> None:
    """Programar 1 vez al día (cron):  0 3 * * *  cd /ruta/proyecto && .venv/bin/flask expirar-folios"""
    click.echo(f"Folios expirados: {expirar_folios()}")


def init_app(app) -> None:
    """Registra los comandos CLI (lo llama create_app)."""
    app.cli.add_command(init_db_command)
    app.cli.add_command(crear_admin_command)
    app.cli.add_command(expirar_folios_command)
