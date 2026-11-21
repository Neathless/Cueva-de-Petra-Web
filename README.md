![Tubería de CI de Flask](https://github.com/Neathless/Cueva-de-Petra-Web/actions/workflows/ci.yml/badge.svg)

# La Cueva de Petra — Click & Collect

Sistema web para apartar figuras coleccionables en línea y pagarlas/recogerlas en sucursal,
con un menú estático de la cafetería. Proyecto integrador de **Desarrollo de Sistemas Web**
(Universidad Veracruzana, LIS-701).

**Tecnologías:** Python 3 · Flask 3 · PostgreSQL ≥ 13 · Jinja2 · Bootstrap 5

## Estructura (patrón MVC)

```
config.py              Configuración (lee secretos de .env)
wsgi.py                Punto de entrada
app/
├── __init__.py        Fábrica de la aplicación (create_app)
├── db.py              Conexiones, transacciones y comandos CLI
├── schema.sql         Tablas, restricciones, triggers y vistas
├── seguridad.py       Sesión, roles y protección CSRF
├── models/            MODELO: usuarios, catalogo, folios (único lugar con SQL)
├── auth/              CONTROLADOR: registro, login, logout
├── cliente/           CONTROLADOR: catálogo, apartar, mis apartados
├── admin/             CONTROLADOR: panel, inventario, folios
├── cafeteria/         CONTROLADOR: menú estático (sin base de datos)
└── templates/         VISTA: plantillas Jinja2
```

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate          # en fish: source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env               # y llena tus datos de PostgreSQL y SECRET_KEY
flask init-db                      # crea tablas y catálogos base
flask crear-admin                  # crea la cuenta de administrador
flask run                          # http://127.0.0.1:5000
```

## Comandos

| Comando | Descripción |
|---|---|
| `flask init-db` | Crea o actualiza el esquema (se puede ejecutar varias veces) |
| `flask crear-admin` | Crea un administrador (no existe registro público de admins) |
| `flask expirar-folios` | Expira apartados no recogidos a tiempo; programar 1 vez al día con cron |

## Reglas del negocio

- El cliente aparta una figura y recibe un folio (`CP-XXXXXXXX`) válido por **3 días** (configurable en la tabla `parametros`).
- Paga y recoge en sucursal en una sola visita. El cobro se hace en caja, **fuera del sistema**.
- Si no recoge a tiempo, el folio expira y la pieza regresa al inventario.
