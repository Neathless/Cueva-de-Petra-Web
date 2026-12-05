"""
conftest.py — Preparación común de las pruebas.

Las pruebas usan una base de datos APARTE (por defecto `cueva_petra_test`) porque
al iniciar borran y recrean todo el esquema. Así nunca tocan tus datos reales.

Variables opcionales (si no existen se usan las de tu .env):
    TEST_DB_NAME      (por defecto: cueva_petra_test; debe terminar en _test)
    TEST_DB_HOST, TEST_DB_PORT, TEST_DB_USER, TEST_DB_PASSWORD
"""
import os

import pytest
from dotenv import load_dotenv

load_dotenv()

# Estas variables deben fijarse ANTES de importar la aplicación.
os.environ["DB_NAME"] = os.getenv("TEST_DB_NAME", "cueva_petra_test")
for _sufijo in ("HOST", "PORT", "USER", "PASSWORD"):
    _valor = os.getenv(f"TEST_DB_{_sufijo}")
    if _valor:
        os.environ[f"DB_{_sufijo}"] = _valor
os.environ.setdefault("DB_HOST", "localhost")
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas"

if not os.environ["DB_NAME"].endswith("_test"):
    pytest.exit(
        "Por seguridad, la base de datos de pruebas debe terminar en '_test' "
        f"(recibí '{os.environ['DB_NAME']}'). Las pruebas borran todo su contenido.",
        returncode=2,
    )
