"""
test_app.py — Pruebas de integración de La Cueva de Petra.

Usan el cliente de pruebas de Flask contra un PostgreSQL REAL (con sus triggers),
porque las reglas críticas (stock, precio congelado, estados del folio) viven en la
base de datos. Las pruebas comparten estado y se ejecutan en el orden del archivo.
"""
import io
import os
import re

import pytest

from app import create_app, db


def sql(consulta):
    """Ejecuta SQL de apoyo para preparar o verificar datos; devuelve la 1.ª columna de la 1.ª fila como texto."""
    with db.transaccion() as cur:
        cur.execute(consulta)
        if cur.description:
            fila = cur.fetchone()
            if fila:
                valor = next(iter(fila.values()))
                return "" if valor is None else str(valor)
    return ""


@pytest.fixture(scope="session")
def app():
    sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    a = create_app()
    a.config["TESTING"] = True
    r = a.test_cli_runner().invoke(args=["init-db"])
    assert "listo" in r.output, r.output
    r = a.test_cli_runner().invoke(args=["crear-admin", "--email", "Admin@Petra.mx", "--nombre", "Mario", "--password", "123"])
    assert "al menos 8" in r.output, r.output
    r = a.test_cli_runner().invoke(args=["crear-admin", "--email", "Admin@Petra.mx", "--nombre", "Mario", "--password", "admin1234"])
    assert "Administrador creado" in r.output, r.output
    return a


def nuevo(app):
    c = app.test_client()
    with c.session_transaction() as s: s["_csrf"] = "tok"
    return c

def post(c, url, **data):
    data.setdefault("csrf_token", "tok"); return c.post(url, data=data)

def login(app, email, pw):
    c = nuevo(app); r = post(c, "/cuenta/login", email=email, password=pw)
    with c.session_transaction() as s: s["_csrf"] = "tok"
    return c, r

def test_publico(app):
    c = nuevo(app)
    assert c.get("/").status_code == 200
    assert c.get("/cafeteria/").status_code == 200
    assert c.get("/salud").json["base_de_datos"] == "ok"
    r = c.get("/mis-apartados"); assert r.status_code == 302 and "/cuenta/login" in r.location
    r = c.get("/admin/"); assert r.status_code == 302 and "/cuenta/login" in r.location
    assert c.get("/no-existe").status_code == 404
    assert c.post("/cuenta/login", data={"email": "a", "password": "b"}).status_code == 400  # sin CSRF
    assert c.get("/cuenta/logout").status_code == 405

def test_registro(app):
    c = nuevo(app)
    r = post(c, "/cuenta/registro", nombre="", email="malo", password="corta", confirmar="corta")
    assert r.status_code == 400 and "El nombre es obligatorio" in r.text and "al menos 8" in r.text
    r = post(c, "/cuenta/registro", nombre="Ana", email="ana@x.com", password="ana12345", confirmar="otra1234")
    assert "no coinciden" in r.text
    r = post(c, "/cuenta/registro", nombre="Ana", email="ana@x.com", password="ana12345", confirmar="ana12345")
    assert r.status_code == 302
    assert "Mis apartados" in c.get("/").text
    c2 = nuevo(app)
    r = post(c2, "/cuenta/registro", nombre="Ana2", email="ANA@x.com", password="ana12345", confirmar="ana12345")
    assert r.status_code == 400 and "Ya existe una cuenta" in r.text
    assert sql("select rol from usuarios where email='ana@x.com'") == "CLIENTE"
    # el formulario no puede auto-asignarse ADMIN
    r = post(nuevo(app), "/cuenta/registro", nombre="H", email="h@x.com", password="h1234567", confirmar="h1234567", rol="ADMIN")
    assert sql("select rol from usuarios where email='h@x.com'") == "CLIENTE"

def test_login(app):
    c, r = login(app, "nadie@x.com", "loquesea1"); assert r.status_code == 401 and "incorrectos" in r.text
    c, r = login(app, "ana@x.com", "mala12345"); assert r.status_code == 401 and "incorrectos" in r.text
    c = nuevo(app); r = c.post("/cuenta/login?next=https://evil.com", data={"email": "ana@x.com", "password": "ana12345", "csrf_token": "tok"})
    assert r.status_code == 302 and r.location == "/"
    c = nuevo(app); r = c.post("/cuenta/login?next=/mis-apartados", data={"email": "ana@x.com", "password": "ana12345", "csrf_token": "tok"})
    assert r.location == "/mis-apartados"
    c, r = login(app, "admin@petra.mx", "admin1234"); assert r.location == "/admin/"

def test_admin_productos(app):
    a, _ = login(app, "admin@petra.mx", "admin1234")
    for url in ("/admin/", "/admin/inventario", "/admin/inventario/nuevo", "/admin/folios", "/admin/folios?estado=TODOS"):
        assert a.get(url).status_code == 200, url
    cat = sql("select id from categorias where nombre='Figuras'"); fr = sql("select id from franquicias where nombre='One Piece'")
    r = post(a, "/admin/inventario/nuevo", nombre="", categoria_id=cat, precio="100", precio_oferta="150", stock="-1", imagen_url="ftp://x")
    assert r.status_code == 400
    for m in ("nombre es obligatorio", "menor al precio normal", "mayor o igual a 0", "http://"): assert m in r.text, m
    r = post(a, "/admin/inventario/nuevo", nombre="Luffy Gear 5", categoria_id=cat, franquicia_id=fr, precio="1200", precio_oferta="999.50", stock="1", es_preventa="on")
    assert r.status_code == 302
    r = post(a, "/admin/inventario/nuevo", nombre="Zoro 100%_raro", categoria_id=cat, precio="800", stock="5")
    assert r.status_code == 302
    pid = sql("select id from productos where nombre='Luffy Gear 5'")
    assert a.get(f"/admin/inventario/{pid}/editar").status_code == 200
    assert "Luffy Gear 5" in a.get("/admin/inventario").text
    assert "Luffy Gear 5" in a.get("/admin/").text  # stock bajo
    assert a.get("/admin/inventario/99999/editar").status_code == 404

def test_catalogo_filtros(app):
    c = nuevo(app)
    t = c.get("/").text; assert "Luffy Gear 5" in t and "$999.50" in t and "Preventa" in t
    assert "Luffy Gear 5" not in c.get("/?q=zoro").text
    assert "Zoro" in c.get("/?q=100%25_").text
    assert "Luffy Gear 5" not in c.get("/?q=%25").text  # % literal, no comodín
    t = c.get("/?min=900&max=1000").text; assert "Luffy Gear 5" in t and "Zoro 100" not in t
    assert c.get("/?min=abc&franquicia=xyz").status_code == 200
    fr = sql("select id from franquicias where nombre='One Piece'")
    t = c.get(f"/?franquicia={fr}").text; assert "Luffy Gear 5" in t and "Zoro 100" not in t

def test_apartar_y_roles(app):
    pid = sql("select id from productos where nombre='Luffy Gear 5'")
    c, _ = login(app, "ana@x.com", "ana12345")
    assert "Apartar" in c.get(f"/producto/{pid}").text
    assert c.get("/admin/").status_code == 403
    r = post(c, f"/apartar/{pid}"); assert r.status_code == 302 and r.location.startswith("/mis-apartados?nuevo=CP-")
    t = c.get(r.location).text; assert "folio--nuevo" in t
    codigo = re.search(r"CP-[0-9A-F]{8}", t).group(0); assert "Tu folio es" in t and "$999.50" in t
    assert sql(f"select stock from productos where id={pid}") == "0"
    r = post(c, f"/apartar/{pid}"); assert r.location == f"/producto/{pid}"
    assert "No hay stock suficiente" in c.get(r.location).text
    assert sql("select count(*) from folios") == "1"
    # admin no puede apartar; anónimo es enviado a login
    a, _ = login(app, "admin@petra.mx", "admin1234")
    assert post(a, f"/apartar/{pid}").status_code == 403
    assert "/cuenta/login" in post(nuevo(app), f"/apartar/{pid}").location
    # IDOR: otro cliente no ve folios ajenos
    o = nuevo(app); post(o, "/cuenta/registro", nombre="Beto", email="beto@x.com", password="beto1234", confirmar="beto1234")
    assert codigo not in o.get("/mis-apartados").text
    app.config["CODIGO"] = codigo

def test_entregar_cancelar_expirar(app):
    a, _ = login(app, "admin@petra.mx", "admin1234")
    codigo = app.config["CODIGO"]
    assert codigo in a.get(f"/admin/folios?codigo={codigo[3:6]}").text
    r = post(a, f"/admin/folios/{codigo}/entregar", volver="https://evil.com"); assert r.location == "/admin/folios"
    assert sql(f"select estado||'/'||(entregado_por is not null) from folios where codigo='{codigo}'") == "ENTREGADO/true"
    r = post(a, f"/admin/folios/{codigo}/entregar", volver="/admin/folios?estado=TODOS"); assert r.location == "/admin/folios?estado=TODOS"
    assert "ya está cerrado" in a.get(r.location).text
    assert post(a, "/admin/folios/CP-NOEXISTE/entregar").status_code == 404
    # cancelar
    zid = sql("select id from productos where nombre like 'Zoro%'")
    c, _ = login(app, "ana@x.com", "ana12345"); post(c, f"/apartar/{zid}"); post(c, f"/apartar/{zid}")
    cods = sql("select string_agg(codigo, ',' order by id) from folios where estado='APARTADO'").split(",")
    assert sql(f"select stock from productos where id={zid}") == "3"
    r = post(a, f"/admin/folios/{cods[0]}/cancelar", motivo="  "); assert "motivo" in a.get(r.location).text
    post(a, f"/admin/folios/{cods[0]}/cancelar", motivo="Cliente desiste")
    assert sql(f"select stock from productos where id={zid}") == "4"
    # expirar
    sql("alter table folios disable trigger trg_folio_inmutable; update folios set creado_en=now()-interval '5 days', vence_en=now()-interval '1 day' where codigo='%s'; alter table folios enable trigger trg_folio_inmutable;" % cods[1])
    assert "Procesar vencidos (1)" in a.get("/admin/").text
    r = post(a, "/admin/folios/expirar"); assert "Se expiraron 1" in a.get(r.location).text
    assert sql(f"select stock from productos where id={zid}") == "5"
    t = a.get("/admin/").text; assert "$999.50" in t  # total vendido
    t = c.get("/mis-apartados").text; assert "Entregado" in t and "Cliente desiste" in t and "no se recogió" in t

def test_baja_logica(app):
    a, _ = login(app, "admin@petra.mx", "admin1234")
    zid = sql("select id from productos where nombre like 'Zoro%'")
    post(a, f"/admin/inventario/{zid}/estado", accion="retirar")
    assert "Zoro" not in nuevo(app).get("/").text
    assert nuevo(app).get(f"/producto/{zid}").status_code == 404
    c, _ = login(app, "ana@x.com", "ana12345"); post(c, f"/apartar/{zid}")
    assert sql("select count(*) from folios where estado='APARTADO'") == "0"
    post(a, f"/admin/inventario/{zid}/estado", accion="activar")
    assert "Zoro" in nuevo(app).get("/").text
    r = post(a, f"/admin/inventario/{zid}/editar", nombre="Zoro Wano", categoria_id=sql("select id from categorias limit 1"), precio="850", precio_oferta="", stock="7")
    assert r.status_code == 302 and sql(f"select nombre||'/'||stock from productos where id={zid}") == "Zoro Wano/7"

def test_desactivar_cuenta_y_cafeteria_sin_bd(app, monkeypatch):
    c, _ = login(app, "beto@x.com", "beto1234")
    sql("update usuarios set activo=false where email='beto@x.com'")
    assert c.get("/mis-apartados").status_code == 302  # sesión invalidada en la siguiente petición
    # la cafetería no toca la BD aunque haya sesión
    c, _ = login(app, "ana@x.com", "ana12345")
    from app.models import usuarios
    def explota(*a, **k): raise RuntimeError("BD caída")
    monkeypatch.setattr(usuarios, "buscar_por_id", explota)
    assert c.get("/cafeteria/").status_code == 200


def _png(color=(60, 169, 52), size=(40, 40), fmt="PNG"):
    import io
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", size, color).save(b, fmt); b.seek(0); return b

def test_subida_imagenes(app):
    import io, os
    a, _ = login(app, "admin@petra.mx", "admin1234")
    pid = sql("select id from productos where nombre='Luffy Gear 5'")
    cat = sql("select id from categorias where nombre='Figuras'")
    base = dict(nombre="Luffy Gear 5", categoria_id=cat, precio="1200", precio_oferta="999.50", stock="0", csrf_token="tok")
    # archivo que no es imagen
    r = a.post(f"/admin/inventario/{pid}/editar", data={**base, "imagen_archivo": (io.BytesIO(b"no soy png"), "x.png")}, content_type="multipart/form-data")
    assert r.status_code == 400 and "no es una imagen" in r.text
    # imagen válida
    r = a.post(f"/admin/inventario/{pid}/editar", data={**base, "imagen_archivo": (_png(), "miku.png")}, content_type="multipart/form-data")
    assert r.status_code == 302, r.text
    url1 = sql(f"select imagen_url from productos where id={pid}")
    assert url1.startswith("/static/uploads/productos/") and url1.endswith(".webp")
    ruta1 = os.path.join(app.static_folder, "uploads/productos", os.path.basename(url1)); assert os.path.exists(ruta1)
    assert a.get(url1).status_code == 200
    # GIF no permitido
    r = a.post(f"/admin/inventario/{pid}/editar", data={**base, "imagen_archivo": (_png(fmt="GIF"), "a.gif")}, content_type="multipart/form-data")
    assert r.status_code == 400 and "JPG, PNG o WebP" in r.text
    # error en otro campo: no guarda archivo
    antes = len(os.listdir(os.path.dirname(ruta1)))
    r = a.post(f"/admin/inventario/{pid}/editar", data={**base, "nombre": "", "imagen_archivo": (_png(), "b.png")}, content_type="multipart/form-data")
    assert r.status_code == 400 and len(os.listdir(os.path.dirname(ruta1))) == antes
    # editar sin tocar imagen la conserva
    r = post(a, f"/admin/inventario/{pid}/editar", **{k: v for k, v in base.items() if k != "csrf_token"})
    assert sql(f"select imagen_url from productos where id={pid}") == url1
    # reemplazar con enlace externo borra el archivo anterior
    r = post(a, f"/admin/inventario/{pid}/editar", **{k: v for k, v in base.items() if k != "csrf_token"}, imagen_url="https://ejemplo.com/miku.png")
    assert sql(f"select imagen_url from productos where id={pid}") == "https://ejemplo.com/miku.png" and not os.path.exists(ruta1)
    # quitar imagen
    r = post(a, f"/admin/inventario/{pid}/editar", **{k: v for k, v in base.items() if k != "csrf_token"}, imagen_url="https://ejemplo.com/miku.png", quitar_imagen="on")
    assert sql(f"select coalesce(imagen_url,'NULL') from productos where id={pid}") == "NULL"
    # imagen enorme en bytes -> 413
    r = a.post(f"/admin/inventario/{pid}/editar", data={**base, "imagen_archivo": (io.BytesIO(b"0" * (6 * 1024 * 1024)), "g.png")}, content_type="multipart/form-data")
    assert r.status_code == 413 and "5 MB" in r.text

def test_paginas_y_recursos(app):
    c, _ = login(app, "ana@x.com", "ana12345")
    t = c.get("/cafeteria/").text
    assert "Ana" in t and "Tonkotsu" in t and "Combos" in t and "Carrito" not in t
    for f in ("css/cueva.css", "js/cueva.js", "img/logo.png", "img/favicon.ico"):
        assert c.get("/static/" + f).status_code == 200, f
    a, _ = login(app, "admin@petra.mx", "admin1234")
    assert "No existe ningún folio" in a.get("/admin/folios?codigo=ZZZ").text
    for url in ("/admin/folios?estado=ENTREGADO", "/admin/folios?estado=EXPIRADO", "/admin/inventario?q=zzz", "/admin/inventario/nuevo"):
        assert a.get(url).status_code == 200, url

def test_fotos_menu_cafeteria(app):
    import os
    from PIL import Image
    ruta = os.path.join(app.static_folder, "img/cafeteria/ramune-original-japones.webp")
    c = nuevo(app)
    assert "img/cafeteria/ramune" not in c.get("/cafeteria/").text
    Image.new("RGB", (60, 60), (200, 50, 50)).save(ruta, "WEBP")
    try:
        t = c.get("/cafeteria/").text
        assert "/static/img/cafeteria/ramune-original-japones.webp" in t
        assert c.get("/static/img/cafeteria/ramune-original-japones.webp").status_code == 200
    finally:
        os.remove(ruta)
