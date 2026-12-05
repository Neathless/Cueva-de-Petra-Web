![CI](https://github.com/Neathless/Cueva-de-Petra-Web/actions/workflows/ci.yml/badge.svg)

# La Cueva de Petra — Click & Collect

Sistema web para **apartar figuras coleccionables en línea y pagarlas y recogerlas en sucursal**, con un menú
estático de la cafetería. Proyecto integrador de **Desarrollo de Sistemas Web** (Universidad Veracruzana,
Coatzacoalcos, LIS-701). Equipo **Petra's Cave**.

**Tecnologías:** Python 3.12 · Flask 3 · PostgreSQL ≥ 13 (triggers PL/pgSQL) · Jinja2 · HTML, CSS y JavaScript propios (sin frameworks) · Pillow.

## Cómo funciona

1. El cliente se registra, explora el catálogo y **aparta** una figura: el sistema genera un folio `CP-XXXXXXXX`.
2. Va a la sucursal, **paga el total en caja** (fuera del sistema) y recoge el producto en la misma visita.
3. El administrador busca el folio en el mostrador y lo marca como **entregado**.
4. Si el cliente no recoge a tiempo (3 días por defecto), el folio **expira** y la pieza regresa al inventario.

El menú de la cafetería es una página informativa y estática; no se ordena en línea.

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
├── templates/         VISTA: plantillas Jinja2
└── static/            CSS, JavaScript e imágenes
tests/                 Pruebas de integración (pytest)
```

## Instalación

Necesitas Python 3.12 y PostgreSQL 13 o superior.

**1. Crea la base de datos** (en `psql` o SQL Shell, como superusuario):

```sql
CREATE USER petra WITH PASSWORD 'elige-una-contraseña';
CREATE DATABASE cueva_petra OWNER petra;
```

**2. Prepara el proyecto.**

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**3. Edita `.env`** con tus datos de PostgreSQL y una `SECRET_KEY` propia:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

**4. Inicia la aplicación.**

```
flask init-db        # crea las tablas y los catálogos base
flask crear-admin    # crea la cuenta de administrador (contraseña de 8 caracteres o más)
flask run            # http://127.0.0.1:5000
```

## Pruebas

Son 12 pruebas de integración que ejercitan la aplicación contra un PostgreSQL real, porque las reglas
críticas (stock, precio congelado, estados del folio) viven en triggers de la base de datos.

Usan una base **aparte**, porque al iniciar borran y recrean todo el esquema. Créala una vez:

```sql
CREATE DATABASE cueva_petra_test OWNER petra;
```

Después, con el entorno virtual activo:

```
pip install -r requirements-dev.txt
pytest
```

Las pruebas toman el servidor y las credenciales de tu `.env` y cambian solo el nombre de la base. Por
seguridad se niegan a correr si el nombre no termina en `_test`. En GitHub se ejecutan automáticamente en cada
`push` y `pull request` hacia `main` y `develop` (ver `.github/workflows/ci.yml`).

## Comandos

| Comando | Descripción |
|---|---|
| `flask init-db` | Crea o actualiza el esquema (se puede ejecutar varias veces) |
| `flask crear-admin` | Crea un administrador (no existe registro público de administradores) |
| `flask expirar-folios` | Expira los apartados no recogidos a tiempo; pensado para programarse una vez al día |

## Reglas del negocio

- Un apartado reserva **una pieza** y dura **3 días** (valor configurable en la tabla `parametros`).
- El precio queda **congelado** en el folio al momento de apartar, incluida la oferta vigente.
- Estados del folio: `APARTADO` → `ENTREGADO`, `CANCELADO` o `EXPIRADO`. Los estados finales son inmutables y los folios nunca se eliminan.
- Roles: `CLIENTE` (registro público) y `ADMIN` (solo se crea por línea de comandos).

## Seguridad

Consultas parametrizadas, contraseñas con hash scrypt, protección CSRF propia, control de acceso por rol,
prevención de IDOR y de redirección abierta, validación y re-codificación de imágenes subidas, y secretos
fuera del repositorio. El detalle está en el documento de requisitos.

## Alcance y pendientes

- **Implementado (R1 y R2):** registro e inicio de sesión, catálogo con filtros, apartado con folio, mis apartados, menú de cafetería, gestión de inventario, mostrador, entrega, cancelación y expiración de folios.
- **Planeado (R3), no implementado:** confirmación de correo y recuperación de contraseña por correo electrónico.
- **Pendientes técnicos:** autoalojar las fuentes tipográficas, limitar intentos de inicio de sesión, agregar cabeceras de seguridad HTTP y programar `flask expirar-folios` con una tarea diaria al desplegar.

## Documentación

- `PRODUCT.md` — usuarios, propósito y principios del producto.
- `DESIGN.md` — sistema de diseño (identidad visual "Sticker bomb").
- `AUDITORIA_UI.md` — auditoría de accesibilidad e interfaz (14/20 → 18/20, WCAG 2.2 AA).

## Herramientas utilizadas

- **Asistente de IA (Claude, de Anthropic):** apoyo en la revisión y refactorización del código, el diseño de la interfaz, las pruebas y la redacción de la documentación. Las decisiones de alcance, reglas del negocio y diseño las tomó el equipo, que revisó y adaptó el resultado.
- **Vercel web-design-guidelines e impeccable:** guías usadas en la auditoría de interfaz y accesibilidad.
- **Playwright y Chrome:** mediciones automáticas de contraste, tamaños táctiles y desborde.
- **GitHub y GitHub Actions:** control de versiones e integración continua.

## Equipo — Petra's Cave

Ricardo López Pinedo · Maximiliano Pérez Villalobos · Héctor Favio Jiménez Ramos · Roberto Carlos Beltrán Guevara

Docente: Dr. José Antonio Vergara Camacho.
