# Design — La Cueva de Petra

Dirección elegida: **Sticker bomb**. La tienda se lee como la tapa negra mate de una
laptop o libreta de fan, tapizada de calcomanías de vinil con borde blanco recortado.
El logo ya es una de esas calcomanías (círculo blanco, letras negras condensadas,
mano verde). Un solo mundo para todas las secciones: catálogo, cafetería, cuenta y
panel de administración. El panel usa el mismo material con menos inclinación y más
densidad, porque ahí manda la rapidez en caja.

## Escena de uso
Clientes revisando el catálogo desde el celular por la tarde o noche (la tienda abre
de 2 a 8 PM) y el personal en la computadora del mostrador de un local cerrado,
arriba de una plaza. Fondo oscuro elegido por la escena y por la marca (cueva, negro
del logo), no por categoría.

## Color — estrategia "Committed"
El negro mate es el suelo de toda la página; el blanco papel es el material de los
stickers; el verde del logo es el único color de acción.

| Token | Valor | Uso |
|---|---|---|
| `--negro` | `#121212` | Suelo de página (tapa de laptop) |
| `--carbon` | `#1c1c1c` | Paneles, filas de tabla, campos |
| `--linea` | `#323232` | Bordes y divisores sobre negro |
| `--papel` | `#f2efe7` | Texto principal sobre negro |
| `--vinil` | `#e2ddcf` | Material de los stickers: hueso mate, no blanco puro (un blanco puro sobre negro deslumbra) |
| `--vinil-2` | `#d2ccbb` | Huecos de foto, marcos y folios cerrados |
| `--foto` | `#efece4` | Fondo de fotos de producto e inputs sobre sticker |
| `--tinta` | `#121212` | Texto sobre papel |
| `--slime` | `#3CA934` | Verde del logo: acciones primarias, precio, foco |
| `--slime-hover` | `#4cc043` | Hover de acciones primarias |
| `--rosa` / `--amarillo` / `--celeste` | `#ff8fc7` / `#ffd23f` / `#7cc6ff` | Solo como relleno de stickers de etiqueta (categoría, estado) |
| `--rojo` | `#ff5a4f` | Errores, agotado, expirado |

Texto sobre verde siempre en `--tinta` (contraste ≈ 6:1). Nunca texto blanco sobre verde.

## Tipografía
- **Display:** Anton (Google Fonts) — condensada y gruesa como el lettering del logo. Siempre en mayúsculas, tracking +0.01em.
- **Texto e interfaz:** Archivo 400/500/700 (Google Fonts).
- **Datos:** códigos de folio en la monoespaciada del sistema (es un identificador, no un disfraz). Números de tablas con `font-variant-numeric: tabular-nums`.

## Componentes
- **Sticker:** fondo vinil (hueso mate), radio 14px, sombra con desplazamiento y desenfoque (`0 10px 24px rgb(0 0 0 / .45)`). Al pasar el cursor, se levanta y su esquina inferior derecha "se despega".
- **Inclinación:** solo en elementos decorativos o de una palabra (logo, chips de categoría, etiqueta OFERTA). El texto que se lee (nombres, precios, formularios, tablas) nunca se inclina.
- **Folio:** sticker tipo boleto con muescas laterales; el código es el elemento más grande.
- **Botón primario:** verde slime con texto tinta, mayúsculas, 700. Uno por vista.
- **Etiquetas de estado:** mini stickers — APARTADO amarillo, ENTREGADO verde, CANCELADO gris, EXPIRADO rojo.

## Movimiento
Un solo momento firmado: al apartar, el folio nuevo "se pega" en *Mis apartados*
(entra grande e inclinado y se asienta). Todo lo demás es hover sutil. Se respeta
`prefers-reduced-motion`.

## Superficies del navegador
Selección de texto en verde con tinta, `caret-color` verde, anillo de foco verde con
separación, barra de desplazamiento oscura, `accent-color` verde en checkboxes.

## Menú de cafetería
Cada platillo tiene un hueco de foto cuadrado (80 px). La foto se toma de
`app/static/img/cafeteria/<nombre>.webp` (ver `LEEME.txt` en esa carpeta); si no
existe, se muestra un ícono de vaso (bebidas) o tazón (comida). Nunca se usan
fotos de stock que no sean de la tienda.
