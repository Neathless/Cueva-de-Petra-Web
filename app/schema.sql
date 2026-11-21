-- =====================================================================
--  La Cueva de Petra — Esquema PostgreSQL (Click & Collect)
--  Modelo: el cliente aparta en línea (folio) y PAGA Y RECOGE en sucursal en una
--  sola visita. Sin abonos ni pagos en línea. El cobro (efectivo, tarjeta en
--  terminal o transferencia) lo hace la caja de la tienda, FUERA del sistema.
--  Requiere PostgreSQL >= 13 (gen_random_uuid nativo, columnas GENERATED).
--  Idempotente: puede ejecutarse varias veces sin romper datos.
-- =====================================================================
--  Módulo de Cafetería (HU "Visualización de menú de cafetería"):
--  deliberadamente SIN tablas; el criterio BDD exige no usar base de datos.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 0. PARÁMETROS DEL NEGOCIO (tabla de una sola fila)
-- ---------------------------------------------------------------------
-- El plazo del apartado se cambia aquí, sin tocar código:
--   UPDATE parametros SET dias_apartado = 5;
CREATE TABLE IF NOT EXISTS parametros (
    id             BOOLEAN   PRIMARY KEY DEFAULT TRUE,
    dias_apartado  SMALLINT  NOT NULL DEFAULT 3,
    umbral_stock   SMALLINT  NOT NULL DEFAULT 3,
    CONSTRAINT ck_parametros_unica CHECK (id),          -- garantiza UNA sola fila
    CONSTRAINT ck_parametros_dias  CHECK (dias_apartado BETWEEN 1 AND 30),
    CONSTRAINT ck_parametros_stock CHECK (umbral_stock >= 0)
);
INSERT INTO parametros (id) VALUES (TRUE) ON CONFLICT (id) DO NOTHING;

-- ---------------------------------------------------------------------
-- 1. USUARIOS Y ROLES  (Registro, Inicio de sesión con roles)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id               BIGSERIAL     PRIMARY KEY,
    email            VARCHAR(254)  NOT NULL,
    password_hash    VARCHAR(255)  NOT NULL,          -- hash (scrypt/pbkdf2), NUNCA texto plano
    nombre           VARCHAR(120)  NOT NULL,
    telefono         VARCHAR(20),
    rol              VARCHAR(10)   NOT NULL DEFAULT 'CLIENTE',
    activo           BOOLEAN       NOT NULL DEFAULT TRUE,
    email_verificado BOOLEAN       NOT NULL DEFAULT FALSE,
    creado_en        TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT ck_usuarios_rol    CHECK (rol IN ('ADMIN', 'CLIENTE')),
    CONSTRAINT ck_usuarios_email  CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    CONSTRAINT ck_usuarios_nombre CHECK (length(trim(nombre)) > 0)
);
-- Unicidad sin distinguir mayúsculas: "Ana@x.com" y "ana@x.com" son la misma cuenta.
CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_email_lower ON usuarios (lower(email));

-- Tokens de un solo uso (recuperar contraseña / verificar correo).
-- Se guarda el HASH SHA-256 del token: si se filtra la BD, los enlaces no sirven.
CREATE TABLE IF NOT EXISTS tokens_usuario (
    id          BIGSERIAL    PRIMARY KEY,
    usuario_id  BIGINT       NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    tipo        VARCHAR(12)  NOT NULL,
    token_hash  CHAR(64)     NOT NULL UNIQUE,
    expira_en   TIMESTAMPTZ  NOT NULL,
    usado_en    TIMESTAMPTZ,
    creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT ck_tokens_tipo   CHECK (tipo IN ('RECUPERACION', 'VERIFICACION')),
    CONSTRAINT ck_tokens_expira CHECK (expira_en > creado_en)
);
CREATE INDEX IF NOT EXISTS ix_tokens_usuario ON tokens_usuario (usuario_id);

-- ---------------------------------------------------------------------
-- 2. CATÁLOGO  (Exploración, filtros, alta/edición/baja, ofertas, stock)
-- ---------------------------------------------------------------------
-- Catálogos normalizados (3FN): el nombre de la franquicia vive en UN lugar.
CREATE TABLE IF NOT EXISTS franquicias (
    id      SMALLSERIAL  PRIMARY KEY,
    nombre  VARCHAR(80)  NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS categorias (
    id      SMALLSERIAL  PRIMARY KEY,
    nombre  VARCHAR(80)  NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS productos (
    id             BIGSERIAL      PRIMARY KEY,
    nombre         VARCHAR(150)   NOT NULL,
    descripcion    TEXT,
    franquicia_id  SMALLINT       REFERENCES franquicias(id) ON DELETE RESTRICT,
    categoria_id   SMALLINT       NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    precio         NUMERIC(10,2)  NOT NULL,
    precio_oferta  NUMERIC(10,2),                        -- NULL = sin oferta
    stock          INTEGER        NOT NULL DEFAULT 0,
    imagen_url     VARCHAR(500),
    es_preventa    BOOLEAN        NOT NULL DEFAULT FALSE,
    activo         BOOLEAN        NOT NULL DEFAULT TRUE, -- baja LÓGICA
    creado_en      TIMESTAMPTZ    NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ    NOT NULL DEFAULT now(),
    CONSTRAINT ck_productos_nombre CHECK (length(trim(nombre)) > 0),
    CONSTRAINT ck_productos_precio CHECK (precio > 0),
    CONSTRAINT ck_productos_oferta CHECK (precio_oferta IS NULL
                                          OR (precio_oferta > 0 AND precio_oferta < precio)),
    CONSTRAINT ck_productos_stock  CHECK (stock >= 0)    -- imposible sobrevender
);
CREATE INDEX IF NOT EXISTS ix_productos_franquicia ON productos (franquicia_id) WHERE activo;
CREATE INDEX IF NOT EXISTS ix_productos_categoria  ON productos (categoria_id)  WHERE activo;
CREATE INDEX IF NOT EXISTS ix_productos_precio     ON productos (precio)        WHERE activo;

-- ---------------------------------------------------------------------
-- 3. FOLIOS DE APARTADO  (Generar folio, Mis apartados, Entrega,
--                         Cancelación manual, Vencimiento automático)
-- ---------------------------------------------------------------------
-- Máquina de estados:
--   APARTADO ──(paga en caja y recoge; admin)───────────> ENTREGADO
--   APARTADO ──(admin, a petición del cliente)────────────> CANCELADO
--   APARTADO ──(proceso diario, vence_en ya pasó)─────────> EXPIRADO
-- El sistema no procesa ni registra medios de pago: solo que el folio se
-- pagó y entregó, cuándo y qué administrador atendió (datos 1:1 del folio).
CREATE TABLE IF NOT EXISTS folios (
    id              BIGSERIAL      PRIMARY KEY,
    -- Código público no secuencial (evita adivinar folios ajenos: IDOR).
    codigo          VARCHAR(12)    NOT NULL UNIQUE
                    DEFAULT 'CP-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 8)),
    usuario_id      BIGINT         NOT NULL REFERENCES usuarios(id)  ON DELETE RESTRICT,
    producto_id     BIGINT         NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    cantidad        SMALLINT       NOT NULL DEFAULT 1,
    -- Precio CONGELADO al apartar (lo fija un trigger, no el cliente).
    precio_unitario NUMERIC(10,2)  NOT NULL,
    total           NUMERIC(12,2)  GENERATED ALWAYS AS (cantidad * precio_unitario) STORED,
    estado          VARCHAR(10)    NOT NULL DEFAULT 'APARTADO',
    creado_en       TIMESTAMPTZ    NOT NULL DEFAULT now(),
    vence_en        TIMESTAMPTZ    NOT NULL,             -- lo calcula el trigger
    -- Pago (en caja) y entrega, misma visita
    entregado_en    TIMESTAMPTZ,
    entregado_por   BIGINT         REFERENCES usuarios(id) ON DELETE RESTRICT,
    -- Cierre sin venta
    cerrado_en      TIMESTAMPTZ,
    motivo_cierre   VARCHAR(255),
    CONSTRAINT ck_folios_estado   CHECK (estado IN ('APARTADO','ENTREGADO','CANCELADO','EXPIRADO')),
    CONSTRAINT ck_folios_cantidad CHECK (cantidad > 0),
    CONSTRAINT ck_folios_precio   CHECK (precio_unitario > 0),
    CONSTRAINT ck_folios_vence    CHECK (vence_en > creado_en),
    -- Coherencia estado <-> datos: un ENTREGADO sin quién lo cobró es un dato corrupto.
    CONSTRAINT ck_folios_entregado CHECK ((estado = 'ENTREGADO') =
                                          (entregado_en IS NOT NULL AND entregado_por IS NOT NULL)),
    CONSTRAINT ck_folios_cerrado   CHECK ((estado IN ('CANCELADO','EXPIRADO')) = (cerrado_en IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS ix_folios_usuario  ON folios (usuario_id);
CREATE INDEX IF NOT EXISTS ix_folios_producto ON folios (producto_id);
CREATE INDEX IF NOT EXISTS ix_folios_vigentes ON folios (vence_en) WHERE estado = 'APARTADO';

-- =====================================================================
-- 4. REGLAS DE NEGOCIO EN LA CAPA DE DATOS (triggers)
-- =====================================================================

-- 4.1 Al crear un folio: bloquear la fila del producto, validar,
--     congelar el precio vigente (con oferta), fijar vencimiento y descontar stock.
CREATE OR REPLACE FUNCTION fn_folio_antes_insertar() RETURNS trigger AS $$
DECLARE
    p productos%ROWTYPE;
BEGIN
    SELECT * INTO p FROM productos WHERE id = NEW.producto_id FOR UPDATE;
    IF NOT FOUND OR NOT p.activo THEN
        RAISE EXCEPTION 'El producto % no está disponible', NEW.producto_id USING ERRCODE = 'P0001';
    END IF;
    IF p.stock < NEW.cantidad THEN
        RAISE EXCEPTION 'Stock insuficiente para "%"', p.nombre USING ERRCODE = 'P0002';
    END IF;

    NEW.precio_unitario := COALESCE(p.precio_oferta, p.precio);  -- ignora lo que mande el cliente
    NEW.estado          := 'APARTADO';
    NEW.creado_en       := now();
    NEW.vence_en        := now() + make_interval(days => (SELECT dias_apartado FROM parametros));
    NEW.entregado_en := NULL; NEW.entregado_por := NULL;
    NEW.cerrado_en := NULL;  NEW.motivo_cierre := NULL;

    UPDATE productos SET stock = stock - NEW.cantidad WHERE id = NEW.producto_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_folio_antes_insertar ON folios;
CREATE TRIGGER trg_folio_antes_insertar
    BEFORE INSERT ON folios
    FOR EACH ROW EXECUTE FUNCTION fn_folio_antes_insertar();

-- 4.2 Máquina de estados: solo transiciones válidas, sella fechas y
--     devuelve el stock al cancelar o expirar.
CREATE OR REPLACE FUNCTION fn_folio_cambio_estado() RETURNS trigger AS $$
BEGIN
    IF NEW.estado = OLD.estado THEN
        RETURN NEW;
    END IF;
    IF OLD.estado <> 'APARTADO' THEN
        RAISE EXCEPTION 'El folio % ya está cerrado (%)', OLD.codigo, OLD.estado USING ERRCODE = 'P0003';
    END IF;

    CASE NEW.estado
        WHEN 'ENTREGADO' THEN
            NEW.entregado_en := now();
        WHEN 'CANCELADO', 'EXPIRADO' THEN
            NEW.cerrado_en := now();
            UPDATE productos SET stock = stock + OLD.cantidad WHERE id = OLD.producto_id;
    END CASE;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_folio_cambio_estado ON folios;
CREATE TRIGGER trg_folio_cambio_estado
    BEFORE UPDATE OF estado ON folios
    FOR EACH ROW EXECUTE FUNCTION fn_folio_cambio_estado();

-- 4.3 Un folio cerrado es un registro histórico: no se edita ni se borra.
CREATE OR REPLACE FUNCTION fn_folio_inmutable() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Los folios no se eliminan (registro histórico)' USING ERRCODE = 'P0004';
    END IF;
    IF OLD.estado <> 'APARTADO' THEN
        RAISE EXCEPTION 'El folio % ya está cerrado y no puede modificarse', OLD.codigo USING ERRCODE = 'P0004';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_folio_inmutable ON folios;
CREATE TRIGGER trg_folio_inmutable
    BEFORE UPDATE OR DELETE ON folios
    FOR EACH ROW EXECUTE FUNCTION fn_folio_inmutable();

-- 4.4 Mantener actualizado_en en productos.
CREATE OR REPLACE FUNCTION fn_tocar_actualizado() RETURNS trigger AS $$
BEGIN
    NEW.actualizado_en := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_productos_actualizado ON productos;
CREATE TRIGGER trg_productos_actualizado
    BEFORE UPDATE ON productos
    FOR EACH ROW EXECUTE FUNCTION fn_tocar_actualizado();

-- =====================================================================
-- 5. VISTAS
-- =====================================================================

-- Folios con datos de cliente y producto: "Mis apartados", panel admin, dashboard.
CREATE OR REPLACE VIEW v_folios AS
SELECT  f.id AS folio_id, f.codigo, f.estado,
        f.usuario_id, u.nombre AS cliente, u.email AS cliente_email,
        f.producto_id, p.nombre AS producto, p.imagen_url,
        f.cantidad, f.precio_unitario, f.total,
        f.creado_en, f.vence_en,
        (f.estado = 'APARTADO' AND f.vence_en < now()) AS vencido_sin_procesar,
        f.entregado_en,
        a.nombre AS entregado_por,
        f.cerrado_en, f.motivo_cierre
FROM folios f
JOIN usuarios  u ON u.id = f.usuario_id
JOIN productos p ON p.id = f.producto_id
LEFT JOIN usuarios a ON a.id = f.entregado_por;

-- Alerta de stock crítico (umbral configurable en parametros, por defecto 3).
CREATE OR REPLACE VIEW v_stock_bajo AS
SELECT p.id, p.nombre, p.stock
  FROM productos p, parametros prm
 WHERE p.activo AND p.stock <= prm.umbral_stock
 ORDER BY p.stock, p.nombre;

-- =====================================================================
-- 6. VENCIMIENTO AUTOMÁTICO
-- =====================================================================
-- Lo invoca un job diario (cron / `flask expirar-folios`). El trigger 4.2 devuelve el stock.
CREATE OR REPLACE FUNCTION expirar_folios_vencidos() RETURNS INTEGER AS $$
DECLARE
    n INTEGER;
BEGIN
    UPDATE folios
       SET estado = 'EXPIRADO',
           motivo_cierre = 'Vencimiento automático: no se recogió a tiempo'
     WHERE estado = 'APARTADO' AND vence_en < now();
    GET DIAGNOSTICS n = ROW_COUNT;
    RETURN n;
END;
$$ LANGUAGE plpgsql;

COMMIT;
