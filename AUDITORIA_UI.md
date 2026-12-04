# Auditoría de interfaz — La Cueva de Petra

**Fecha:** 20/11/2026 · **Alcance:** las 13 pantallas (público, cliente y administrador) en escritorio (1366 px), celular (390 px) y celular chico (320 px): 42 combinaciones medidas.

**Estándares aplicados**
1. **WCAG 2.2 nivel AA** (accesibilidad): contraste, objetivos táctiles (SC 2.5.8), foco visible, etiquetas, estructura de títulos.
2. **Vercel Web Interface Guidelines** (~100 reglas en 8 categorías: interacción, animación, layout, contenido, formularios, rendimiento, diseño y redacción).
3. **Impeccable `audit`**: 5 dimensiones con puntuación 0–4 y detector automático de antipatrones sobre la página en ejecución.

**Método**
- Detector de impeccable sobre la app corriendo (escritorio y celular).
- Script propio con Playwright + Chrome que mide en cada página: contraste real de cada texto contra su fondo efectivo, tamaño de cada objetivo interactivo, desborde horizontal, campos sin etiqueta, campos con letra < 16 px (evita zoom en iPhone), imágenes sin `alt`, orden de títulos y recorrido con Tab verificando el anillo de foco.
- Revisión de código contra las reglas de Vercel que no se pueden medir automáticamente.
- 12 pruebas de integración contra PostgreSQL real.

## Puntuación

| # | Dimensión | Antes | Después | Hallazgo clave |
|---|---|---|---|---|
| 1 | Accesibilidad | 3 | **4** | 2 textos bajo 4.5:1; enlace "saltar al contenido" invisible al enfocarlo; página de error sin `<h1>` |
| 2 | Rendimiento | 3 | **3** | Fuentes servidas desde Google Fonts (no autoalojadas) |
| 3 | Sistema de color (tokens) | 2 | **3** | ~20 colores escritos a mano fuera de las variables |
| 4 | Responsivo | 3 | **4** | 28 objetivos táctiles menores a 44 px en celular |
| 5 | Integridad de implementación | 3 | **4** | Doble clic podía crear dos folios; entrega irreversible sin confirmación |
| | **Total** | **14/20 (Bueno)** | **18/20 (Excelente)** | |

## Hallazgos y correcciones

### P1 — Graves (corregidos)
| Hallazgo | Dónde | Impacto | Norma | Corrección |
|---|---|---|---|---|
| Contraste 2.0:1 en "Franquicia · Categoría" | Detalle de producto | Ilegible para baja visión | WCAG 1.4.3 | Texto gris claro sobre negro (≥ 7:1) |
| Contraste 2.3:1 en botón "Cancelar folio" | Panel de cancelación (admin) | Botón destructivo poco legible | WCAG 1.4.3 | Rojo oscuro con texto claro (≥ 7:1) |
| Doble clic en "Apartar" generaba dos folios | Todos los formularios POST | Descuenta dos piezas del stock | Vercel: *Submission* | Cada formulario se envía una sola vez; el botón queda "ocupado" (`aria-busy`) |
| "Cobrado y entregado" sin confirmación | Mostrador y Folios | Un clic accidental cierra el folio para siempre (es inmutable en la BD) | Vercel: *Destructive actions* | Confirmación con código y total antes de enviar; también al retirar una figura |

### P2 — Menores (corregidos)
| Hallazgo | Corrección |
|---|---|
| 28 objetivos táctiles < 44 px en celular (chips, botones chicos, "Volver") | En pantallas táctiles todo objetivo mide ≥ 44 px (`@media (pointer: coarse)`) |
| Enlace "Saltar al contenido" no aparecía al enfocarlo con Tab | Aparece como botón verde al recibir foco |
| Página de error sin `<h1>` | Título por código: "Página no encontrada", "Acceso restringido"… |
| Al fallar un formulario, el foco no iba al error | El foco se coloca en el primer campo inválido |
| Etiquetas "Oferta/Preventa" a 10.4 px en celular | Subidas a 11.5 px |
| Animaciones se apagaban por completo con "reducir movimiento" | Se conserva un desvanecido suave para el folio nuevo |
| Correo y código de folio con corrector ortográfico activo | `spellcheck="false"`, `autocapitalize`, `inputmode` en precios y piezas |

### P3 — Pulido (corregidos)
- Colores sueltos convertidos a variables (`--vinil-borde`, `--rojo-tinta`, `--texto-suave`…). Quedan 9 valores ligados a un estado (hover, folio cerrado), documentados.
- `touch-action: manipulation` y color de resaltado táctil propio; `overscroll-behavior` en escritorio.
- `text-wrap: pretty` para evitar palabras sueltas al final de párrafo.
- `translate="no"` en el nombre de la marca y los códigos de folio.
- Aviso al salir del formulario de producto con cambios sin guardar.

### Pendiente
- **Autoalojar las fuentes** (Anton y Archivo) en `app/static/fonts/` con `@font-face` y `preload`: quita la dependencia de Google y acelera la primera carga. Requiere descargar los archivos .woff2 (no hubo red en el entorno de auditoría).
- **Recomendación de negocio:** limitar a un folio activo por cliente y producto (índice único parcial en PostgreSQL). Evitaría que alguien acapare piezas. Requiere aprobación porque cambia una regla del negocio.
- **No aplica:** reglas de Vercel específicas de React/Next.js (hidratación, re-renders), y "Title Case" (en español se usa mayúscula solo al inicio).

## Resultado final de las mediciones
- Detector de impeccable: **0 hallazgos** en escritorio y celular.
- Contraste: **0 textos** bajo el mínimo en 42 combinaciones página × pantalla.
- Desborde horizontal: **0** incluso a 320 px.
- Campos sin etiqueta: **0** · Imágenes sin `alt`: **0** · Foco invisible: **0** · Páginas sin un único `<h1>`: **0**.
- Objetivos táctiles < 44 px: solo las casillas de 22 px, que están dentro de una etiqueta de 44 px que actúa como objetivo (excepción permitida por WCAG 2.5.8).
- Pruebas de integración: **12/12**.

## Lo que ya estaba bien
Navegación con enlaces reales; filtros en la URL (se pueden compartir y funcionan con Atrás); estados vacíos con siguiente paso; avisos con `role="status"`; sombras de dos capas; `theme-color` y `color-scheme: dark`; números tabulares en tablas; formato de moneda y fecha de México; ninguna animación sobre propiedades de layout; imágenes subidas re-codificadas a WebP; una sola hoja de estilos y un JavaScript de 3 KB sin dependencias.
