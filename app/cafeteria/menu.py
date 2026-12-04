"""
Contenido del menú de la cafetería (datos ESTÁTICOS, sin base de datos).

Fotos: cada platillo busca su imagen en app/static/img/cafeteria/<foto>.webp
(también .jpg, .jpeg o .png). Si no existe, la vista muestra un ícono.

Separar el contenido de la plantilla permite actualizar platillos o precios
sin tocar el HTML (la vista solo los dibuja). Contenido tomado del menú que
diseñó el equipo; confirmar precios con la tienda antes de publicar.
"""

SECCIONES = [
    {
        "id": "bebidas",
        "titulo": "Bebidas de importación",
        "platillos": [
            {"nombre": "Ramune original japonés", "precio": 65, "foto": "ramune-original-japones",
             "descripcion": "Refresco con canica tradicional, 200 ml. Limón-lima, fresa o melón."},
            {"nombre": "Té verde matcha latte frío", "precio": 70, "foto": "te-verde-matcha-latte-frio",
             "descripcion": "Batido artesanal de té con leche vegetal, 350 ml."},
            {"nombre": "Calpis soda de uva", "precio": 75, "foto": "calpis-soda-de-uva",
             "descripcion": "Bebida láctea fermentada y refrescante, 350 ml."},
            {"nombre": "Milkis coreano clásico", "precio": 55, "foto": "milkis-coreano-clasico",
             "descripcion": "Refresco con yogur, 250 ml."},
            {"nombre": "Cerveza Asahi Super Dry", "precio": 85, "foto": "cerveza-asahi-super-dry",
             "descripcion": "Lager japonesa, 330 ml. Solo mayores de 18 años."},
        ],
    },
    {
        "id": "snacks",
        "titulo": "Snacks y botanas",
        "platillos": [
            {"nombre": "Pocky chocolate y almendra", "precio": 45, "foto": "pocky-chocolate-y-almendra",
             "descripcion": "Varitas de galleta con chocolate y almendra, 45 g."},
            {"nombre": "Mochi tradicional surtido (3 piezas)", "precio": 90,
             "foto": "mochi-tradicional-surtido-3-piezas",
             "descripcion": "Frijol rojo (azuki), taro y té verde."},
            {"nombre": "Onigiri de salmón y furikake", "precio": 60, "foto": "onigiri-de-salmon-y-furikake",
             "descripcion": "Triángulo de arroz envuelto en alga nori tostada."},
            {"nombre": "Dorayaki de Nutella y fresa", "precio": 70, "foto": "dorayaki-de-nutella-y-fresa",
             "descripcion": "Panqueques esponjosos estilo Tokio, 2 piezas."},
        ],
    },
    {
        "id": "ramen",
        "titulo": "Ramen",
        "platillos": [
            {"nombre": "Tonkotsu ramen especial", "precio": 165, "foto": "tonkotsu-ramen-especial",
             "descripcion": "Caldo de cerdo de 12 horas, chashu, huevo ajitsuke, cebollín y nori."},
            {"nombre": "Miso ramen picante", "precio": 155, "foto": "miso-ramen-picante",
             "descripcion": "Miso rojo, carne molida especiada, germen de soya y aceite rayu."},
            {"nombre": "Shoyu ramen veggie", "precio": 140, "foto": "shoyu-ramen-veggie",
             "descripcion": "Fondo vegetal, hongos shiitake, tofu marinado y bambú."},
        ],
    },
    {
        "id": "izakaya",
        "titulo": "Entradas izakaya",
        "platillos": [
            {"nombre": "Gyozas japonesas doradas", "precio": 95, "foto": "gyozas-japonesas-doradas",
             "descripcion": "6 piezas de cerdo y cebollín con dip ponzu."},
            {"nombre": "Takoyaki tradicional de Osaka", "precio": 105, "foto": "takoyaki-tradicional-de-osaka",
             "descripcion": "6 esferas de pulpo con salsa takoyaki, mayonesa japonesa y katsuobushi."},
            {"nombre": "Edamames con sal de mar", "precio": 65, "foto": "edamames-con-sal-de-mar",
             "descripcion": "Vainas de soya al vapor o salteadas con shichimi togarashi."},
        ],
    },
]

COMBOS = [
    {
        "nombre": "Combo ramen maestro",
        "precio": 235,
        "ahorro": 45,
        "incluye": ["1 tazón de ramen (tonkotsu o miso)", "1 orden de gyozas (4 piezas)", "1 Ramune a elegir"],
    },
    {
        "nombre": "Dúo izakaya snack",
        "precio": 240,
        "ahorro": 40,
        "incluye": ["1 takoyaki Osaka (6 piezas)", "1 orden de edamames", "2 Calpis o matcha latte"],
    },
]
