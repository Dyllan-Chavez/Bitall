"""Catálogo y puntos ficticios para las demostraciones de vendedores de BITALL."""

CATEGORIES = {
    "alimentos": ("Alimentos", "comida"),
    "artesanias": ("Artesanías", "artesanias"),
    "bebidas": ("Bebidas", "bebidas"),
    "belleza-y-cuidado-personal": ("Belleza y cuidado personal", "otros"),
    "carniceria": ("Carnicería", "comida"),
    "comidas-rapidas": ("Comidas rápidas", "comida"),
    "deportes": ("Deportes", "otros"),
    "dulces-y-postres": ("Dulces y postres", "postres"),
    "ferreteria": ("Ferretería", "otros"),
    "frutas-y-verduras": ("Frutas y verduras", "comida"),
    "granos": ("Granos", "comida"),
    "hogar": ("Hogar", "otros"),
    "juguetes": ("Juguetes", "otros"),
    "lacteos": ("Lácteos", "comida"),
    "limpieza": ("Limpieza", "otros"),
    "mascotas": ("Mascotas", "otros"),
    "moda-y-accesorios": ("Moda y accesorios", "otros"),
    "otros": ("Otros", "otros"),
    "panaderia": ("Panadería", "comida"),
    "papeleria": ("Papelería", "otros"),
    "salud-y-bienestar": ("Salud y bienestar", "otros"),
    "servicios": ("Servicios", "otros"),
    "tecnologia": ("Tecnología", "otros"),
}

MUNICIPALITIES = {
    "Chía": "25175", "Cajicá": "25126", "Zipaquirá": "25899", "Cota": "25214",
    "Tabio": "25785", "Tenjo": "25799", "Sopó": "25758", "Tocancipá": "25817",
    "Gachancipá": "25295", "Nemocón": "25486", "Facatativá": "25269",
    "Madrid": "25430", "Mosquera": "25473", "Funza": "25286", "La Calera": "25377",
}

# Municipio, coordenadas, nombre, actividad, categoría, nombre ficticio del vendedor.
APPROVED = (
    ("Chía", 4.8614, -74.0587, "Canasto de la Luciérnaga", "Puesto de frutas y verduras", "frutas-y-verduras", "Lina Barragán"),
    ("Chía", 4.8659, -74.0538, "Horno del Yarumo", "Panadería", "panaderia", "Iván Cárdenas"),
    ("Chía", 4.8567, -74.0494, "Tinto de la Vuelta", "Cafetería", "bebidas", "Mariela Pardo"),
    ("Chía", 4.8518, -74.0610, "Costal de Guayacán", "Tienda de granos", "granos", "Elkin Amaya"),
    ("Chía", 4.8592, -74.0680, "Arepas del Remanso", "Puesto de comida ambulante", "comidas-rapidas", "Rocío Forero"),
    ("Chía", 4.8768, -74.0442, "Migas de Nube", "Emprendimiento de postres", "dulces-y-postres", "Sara Cifuentes"),
    ("Cajicá", 4.9181, -74.0266, "La Vaca de Sombrero", "Lácteos campesinos", "lacteos", "Nidia Salcedo"),
    ("Cajicá", 4.9232, -74.0295, "Despensa del Arrayán", "Tienda de barrio", "alimentos", "Julián Bernal"),
    ("Zipaquirá", 5.0233, -74.0027, "Hebra de la Montaña", "Taller de artesanías", "artesanias", "Olga Suárez"),
    ("Zipaquirá", 5.0271, -73.9985, "Pétalos del Altillo", "Floristería", "hogar", "Milena Ospina"),
    ("Cota", 4.8118, -74.1019, "Colitas del Camino", "Tienda de mascotas", "mascotas", "Andrés Robayo"),
    ("Tabio", 4.9174, -74.0964, "Huerta del Copetón", "Productor campesino", "frutas-y-verduras", "Nicolás Pinilla"),
    ("Tenjo", 4.8728, -74.1424, "Tornillo y Guadua", "Ferretería", "ferreteria", "Edgar Quintero"),
    ("Sopó", 4.9072, -73.9402, "Cucharón del Sauce", "Restaurante pequeño", "alimentos", "Carmen Gil"),
    ("Tocancipá", 4.9655, -73.9141, "Espuma de la Sabana", "Tienda de aseo", "limpieza", "Paola Niño"),
    ("Gachancipá", 4.9891, -73.8718, "Semillero Colibrí", "Vivero", "hogar", "Diana Téllez"),
    ("Nemocón", 5.0668, -73.8785, "La Alforja del Trigo", "Tienda de granos", "granos", "Héctor Díaz"),
    ("Facatativá", 4.8134, -74.3532, "Retazos del Viento", "Tienda de ropa y accesorios", "moda-y-accesorios", "Camila Sierra"),
    ("Madrid", 4.7319, -74.2658, "Parrilla del Nogal", "Carnicería", "carniceria", "Marco Villamil"),
    ("Mosquera", 4.7058, -74.2316, "Ronda de Pan", "Panadería de barrio", "panaderia", "Luisa Bonilla"),
    ("Funza", 4.7170, -74.2111, "Rama de Cedrón", "Tienda de productos naturales", "salud-y-bienestar", "David Pedraza"),
    ("La Calera", 4.7196, -73.9683, "Bizcochos del Mirador", "Repostería familiar", "dulces-y-postres", "Nancy Prieto"),
)

PENDING = (
    ("Chía", 4.8676, -74.0621, "Pocillo de Páramo", "Cafetería", "bebidas", "Felipe Calderón"),
    ("Sopó", 4.9090, -73.9375, "Fogón de Penca", "Puesto de comida ambulante", "comidas-rapidas", "Dora Rincón"),
    ("Tocancipá", 4.9677, -73.9117, "Tiza y Papel de Maíz", "Papelería", "papeleria", "Santiago Cuéllar"),
)

# Cada artículo tiene nombre, presentación comercial y precio por presentación en COP.
INVENTORY = {
    "frutas-y-verduras": (
        ("Tomate chonto", "1 kg", 4200), ("Papa pastusa", "1 kg", 3500), ("Zanahoria", "1 kg", 3200),
        ("Cebolla larga", "manojo", 2300), ("Mora de Castilla", "500 g", 5600), ("Uchuva", "500 g", 6200),
        ("Habichuela", "500 g", 3800), ("Curuba", "1 kg", 5200), ("Lechuga crespa", "unidad", 3100),
        ("Aguacate Hass", "1 kg", 11800), ("Guayaba pera", "1 kg", 4300),
    ),
    "panaderia": (
        ("Almojábana", "unidad", 3000), ("Pan de yuca", "unidad", 2600), ("Pan aliñado", "unidad", 4500),
        ("Pan integral", "500 g", 9700), ("Pandebono", "unidad", 2800), ("Roscón de arequipe", "unidad", 3400),
        ("Bollo de queso", "unidad", 3200), ("Pan de maíz", "unidad", 2700), ("Mogolla", "unidad", 2200),
        ("Trenza de guayaba", "unidad", 6900), ("Pan blandito", "unidad", 2400),
    ),
    "bebidas": (
        ("Tinto filtrado", "250 ml", 3300), ("Café con leche", "250 ml", 5200), ("Chocolate santafereño", "300 ml", 6200),
        ("Café campesino con panela", "250 ml", 4100), ("Limonada natural", "400 ml", 6500),
        ("Aguapanela con limón", "350 ml", 4200), ("Jugo de mora", "400 ml", 7800),
        ("Infusión de hierbabuena", "250 ml", 4000), ("Cold brew", "250 ml", 9500),
    ),
    "granos": (
        ("Arroz blanco", "1 kg", 5200), ("Fríjol cargamanto", "500 g", 7800), ("Lenteja", "500 g", 4300),
        ("Garbanzo", "500 g", 5400), ("Arveja verde seca", "500 g", 3950), ("Maíz pira", "500 g", 4700),
        ("Avena en hojuelas", "500 g", 5200), ("Maíz peto", "500 g", 3600), ("Quinua blanca", "500 g", 12400),
        ("Cebada perlada", "500 g", 4500), ("Fríjol bola roja", "500 g", 6900),
    ),
    "comidas-rapidas": (
        ("Arepa de chócolo con queso", "unidad", 6900), ("Arepa rellena de pollo", "unidad", 9800),
        ("Arepa de maíz con cuajada", "unidad", 5700), ("Empanada de carne", "unidad", 3400),
        ("Empanada de pollo", "unidad", 3400), ("Arepa con hogao", "unidad", 5200),
        ("Arepa con chorizo", "unidad", 10600), ("Patacón con guacamole", "porción", 7500),
        ("Mazorca asada", "unidad", 6000),
    ),
    "dulces-y-postres": (
        ("Cuajada con melao", "porción", 7300), ("Arroz con leche", "200 g", 5800),
        ("Torta de zanahoria", "porción", 8500), ("Merengón de guanábana", "porción", 9300),
        ("Alfajor de arequipe", "unidad", 3800), ("Postre de tres leches", "porción", 8200),
        ("Brevas con arequipe", "250 g", 13800), ("Torta de amapola", "porción", 8300),
        ("Brownie de chocolate", "unidad", 6200), ("Flan de coco", "porción", 7000),
        ("Galletas de mantequilla", "paquete de 6", 10500),
    ),
    "lacteos": (
        ("Queso campesino", "500 g", 13900), ("Cuajada fresca", "500 g", 11900), ("Yogur de mora", "500 ml", 8400),
        ("Yogur natural", "500 ml", 7300), ("Kumis", "500 ml", 6800), ("Queso doble crema", "500 g", 16800),
        ("Leche entera pasteurizada", "1 L", 5400), ("Crema de leche", "250 ml", 6400),
        ("Mantequilla sin sal", "250 g", 12200),
    ),
    "despensa": (
        ("Panela redonda", "500 g", 4700), ("Harina de maíz blanco", "1 kg", 5300), ("Pasta corta", "500 g", 6500),
        ("Aceite de girasol", "900 ml", 13200), ("Huevos AA", "media docena", 7400),
        ("Mermelada de mora", "250 g", 9800), ("Chocolate de mesa", "250 g", 8900),
        ("Atún en agua", "160 g", 8500), ("Sal marina", "500 g", 2800),
    ),
    "restaurante": (
        ("Ajiaco con arroz", "porción", 23500), ("Sancocho campesino", "porción", 21000),
        ("Sudado de pollo", "porción", 19500), ("Sobrebarriga en salsa", "porción", 25000),
        ("Bandeja de lentejas", "porción", 17800), ("Pollo a la plancha", "porción", 20500),
        ("Ensalada de aguacate", "porción", 10800), ("Papas criollas al horno", "porción", 6800),
        ("Arroz con verduras", "porción", 6200),
    ),
    "artesanias": (
        ("Canasto en fique", "unidad", 36000), ("Portavasos tejidos", "juego de 4", 26000),
        ("Cuenco de cerámica", "unidad", 42000), ("Individual en palma", "unidad", 13000),
        ("Llavero de macramé", "unidad", 9500), ("Bolsa tejida en algodón", "unidad", 48000),
        ("Campana de barro", "unidad", 21500), ("Posaollas de fique", "unidad", 16900),
        ("Adorno tejido de colibrí", "unidad", 24500),
    ),
    "flores": (
        ("Ramo de astromelias", "ramo", 24000), ("Clavel mixto", "ramo de 6", 19000),
        ("Girasoles", "ramo de 3", 25500), ("Margaritas blancas", "ramo", 19500),
        ("Rosas rosadas", "ramo de 6", 32000), ("Limonium morado", "ramo", 15500),
        ("Eucalipto fresco", "manojo", 9000), ("Ramo de flores de temporada", "ramo", 38000),
        ("Arreglo de gerberas", "unidad", 45000),
    ),
    "mascotas": (
        ("Concentrado para perro adulto", "1 kg", 15900), ("Concentrado para gato", "1 kg", 17900),
        ("Arena sanitaria", "4 kg", 21500), ("Correa de nylon", "unidad", 21000),
        ("Pelota de caucho", "unidad", 9500), ("Cepillo de cerdas suaves", "unidad", 17000),
        ("Bolsas para paseo", "rollo de 15", 4900), ("Comedero mediano", "unidad", 13800),
        ("Premios para perro de pollo", "100 g", 8900),
    ),
    "ferreteria": (
        ("Cinta aislante negra", "rollo", 3900), ("Tornillo para madera", "paquete de 20", 4600),
        ("Lija para madera grano 120", "unidad", 2900), ("Brocha de dos pulgadas", "unidad", 8900),
        ("Cinta métrica de 3 m", "unidad", 14900), ("Martillo de uña", "unidad", 27000),
        ("Taquete plástico", "paquete de 20", 4200), ("Silicona transparente", "280 ml", 15900),
        ("Abrazadera metálica", "paquete de 5", 6300),
    ),
    "limpieza": (
        ("Jabón lavaloza", "500 ml", 6500), ("Limpiador de pisos", "1 L", 8300),
        ("Jabón líquido para ropa", "1 L", 11900), ("Paño de microfibra", "unidad", 5200),
        ("Cepillo para juntas", "unidad", 5600), ("Esponja doble cara", "paquete de 3", 4800),
        ("Bicarbonato de limpieza", "500 g", 7600), ("Limpiavidrios", "500 ml", 7200),
        ("Bolsas para basura", "paquete de 10", 5600),
    ),
    "vivero": (
        ("Suculenta echeveria", "unidad", 9800), ("Romero en bolsa", "unidad", 7400),
        ("Hierbabuena en matera", "unidad", 9200), ("Helecho en matera", "unidad", 19200),
        ("Sustrato para huerta", "2 kg", 8300), ("Matera de barro", "unidad", 13200),
        ("Semillas de cilantro", "sobre", 3900), ("Lavanda en bolsa", "unidad", 11900),
        ("Kit de siembra de albahaca", "unidad", 16800),
    ),
    "moda-y-accesorios": (
        ("Camiseta de algodón", "unidad", 34000), ("Pañuelo estampado", "unidad", 16500),
        ("Gorra de lona", "unidad", 28000), ("Medias térmicas", "par", 14500),
        ("Bolso cruzado de lona", "unidad", 49000), ("Cinturón tejido", "unidad", 26000),
        ("Diadema de tela", "unidad", 9600), ("Buzo liviano", "unidad", 65000),
        ("Canguro de gabardina", "unidad", 38500),
    ),
    "carniceria": (
        ("Carne molida de res", "500 g", 14200), ("Punta de anca", "500 g", 21900),
        ("Costilla de res", "500 g", 15500), ("Lomo de cerdo", "500 g", 14900),
        ("Chuleta de cerdo", "500 g", 13600), ("Pechuga de pollo", "500 g", 11700),
        ("Muslos de pollo", "500 g", 9300), ("Chorizo campesino", "paquete de 4", 15100),
        ("Carne de res para guisar", "500 g", 14300),
    ),
    "salud-y-bienestar": (
        ("Infusión de toronjil", "20 sobres", 11500), ("Infusión de cedrón", "20 sobres", 11200),
        ("Miel multifloral", "300 g", 18900), ("Té verde", "20 sobres", 15400),
        ("Mezcla de frutos secos", "200 g", 15800), ("Granola sin azúcar añadida", "350 g", 17700),
        ("Infusión de manzanilla", "20 sobres", 10900), ("Semillas de chía", "200 g", 10500),
        ("Avena tostada", "300 g", 8900),
    ),
}

SPECIALTY = {
    "Despensa del Arrayán": "despensa",
    "Cucharón del Sauce": "restaurante",
    "Pétalos del Altillo": "flores",
    "Semillero Colibrí": "vivero",
}
