# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Clientes (mezcla):** fans casuales de anime y cultura asiática, y coleccionistas que buscan piezas específicas y preventas. Locales de Coatzacoalcos, Veracruz. Entran sobre todo desde el celular para ver qué hay, apartar una pieza y revisar su folio antes de ir a la tienda.
- **Administrador:** personal de la tienda. Opera desde la computadora de sucursal: da de alta figuras, ve qué apartados hay que preparar, confirma cobro y entrega en caja, cancela folios.

## Product Purpose

Que la tienda deje de controlar apartados e inventario por mensajería. El cliente ve el stock real, aparta en línea con un folio y paga y recoge en sucursal. El éxito: cero piezas prometidas que ya no existen y cero apartados olvidados ocupando inventario.

## Positioning

La Cueva de Petra no es solo una tienda de figuras: es un lugar de reunión de la comunidad geek de Coatzacoalcos ("tienda + zona de alimentos única"). Combina coleccionables (figuras Funko, juguetes exclusivos, cosplays, preventas), productos coreanos y asiáticos importados (bebidas, ramen), comida (ramen auténtico, takoyaki) en ambiente de K-pop y anime, y torneos de Warhammer. Se aparta en línea pero la experiencia ocurre en el local.

## Operating Context

- Click & Collect: el cliente aparta en línea y recibe un folio `CP-XXXXXXXX` válido 3 días (configurable). Paga el total en caja y recoge en la misma visita. No hay pagos en línea; el cobro (efectivo, tarjeta o transferencia) ocurre fuera del sistema.
- Folios no recogidos a tiempo expiran solos y la pieza regresa al inventario.
- El menú de cafetería es informativo y estático; no se ordena comida en línea.
- Proyecto académico (Universidad Veracruzana, Desarrollo de Sistemas Web) que se defiende ante un profesor; la claridad de la arquitectura importa tanto como el resultado.

## Capabilities and Constraints

- Stack existente: Flask 3 + Jinja2 + PostgreSQL. Las vistas son plantillas Jinja servidas por el servidor; Bootstrap 5 se carga por CDN en el incumbente.
- Roles: CLIENTE (registro público) y ADMIN (creado por línea de comandos).
- Catálogo con filtros por franquicia, categoría y rango de precio; ofertas (precio tachado); preventas; stock visible; baja lógica.
- Pendiente de implementar: subida de imagen de producto desde archivo, conservando la opción de pegar un enlace.
- Fuera de alcance: pagos en línea, envíos a domicilio, pedidos de comida, gestión de eventos.
- Idioma: español (México); moneda MXN.

## Brand Commitments

- Nombre: **La Cueva de Petra**.
- **Logo (vinculante):** `app/static/img/logo-original.jpg`. Tipografía negra muy pesada y condensada; la "A" de "LA" es una forma verde tipo baba/garra; la "T" de "PETRA" es una espada. Círculo blanco sobre fondo negro. Colores de marca: negro, blanco y verde slime.
- Redes: Facebook https://www.facebook.com/LaCuevaDePetra · Instagram https://www.instagram.com/la_cueva_de_petra/
- Voz pública (de su difusión): cercana, entusiasta, con emojis en redes; habla de "vivir la experiencia". Ambiente: K-pop, anime y cultura geek.

## Evidence on Hand

- **Datos reales de la tienda (verificados en su difusión):** Corregidora 404, Altos, entre Zaragoza y Llave, arriba de Plaza Dádiva, Coatzacoalcos. Horario: lunes a sábado, 2 PM a 8 PM. Ofrece ramen auténtico y takoyaki; figuras Funko, juguetes exclusivos, cosplays; torneos de Warhammer. Dirección y horario son información operativa del Click & Collect (dónde y cuándo recoger).
- Datos reales de catálogo: los que el administrador capture. No inventar reseñas, testimonios, cifras de clientes ni fechas de eventos.
- Maqueta previa de inventario (Figma) en `app/templates/_diseno/` — referencia del equipo, no autoridad visual.
- Menú de cafetería existente en `app/templates/menu_cafeteria.html` (contenido a conservar).

## Product Principles

1. El stock que ve el cliente es la verdad: disponibilidad, precio y vencimiento siempre visibles y nunca ambiguos.
2. El folio es el centro de la experiencia del cliente: código, total y fecha límite deben poder leerse de un vistazo en el mostrador.
3. Para el admin, rapidez en caja: encontrar un folio y marcarlo entregado en el menor número de pasos.
4. La tienda es un lugar, no solo un catálogo: la cafetería y la comunidad forman parte de la identidad.
5. Nada de inventar: si un dato no existe, se muestra un estado vacío honesto.
