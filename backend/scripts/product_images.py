"""Busca fotografías de productos y actualiza la imagen de cada ficha en Firestore."""

import argparse
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

import requests
from google.cloud import firestore

from vendor_demo_data import APPROVED, INVENTORY

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import BACKEND, ROOT, database
from market.catalog import normalized


COMMONS = "https://commons.wikimedia.org/w/api.php"
PHOTO_CATALOG = ROOT / "assets" / "images" / "product_photos.json"
USER_AGENT = "BITALL-Catalog/1.0 (licensed product photo verification via Wikimedia Commons)"
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/gif"}
PHOTO_HOSTS = {"thumb.wikimedia.org", "upload.wikimedia.org"}
TERMS = {
    "tomate chonto": ("plum tomato", "roma tomato"),
    "papa pastusa": ("potato tubers",),
    "zanahoria": ("carrots",),
    "cebolla larga": ("spring onion", "scallion"),
    "mora de castilla": ("rubus glaucus",),
    "uchuva": ("cape gooseberry", "physalis peruviana"),
    "habichuela": ("green beans",),
    "curuba": ("banana passionfruit", "passiflora tripartita"),
    "lechuga crespa": ("loose leaf lettuce", "curly lettuce"),
    "aguacate hass": ("hass avocado",),
    "guayaba pera": ("guava fruit", "psidium guajava"),
    "pan integral": ("whole wheat bread",),
    "pan de maiz": ("cornbread",),
    "tinto filtrado": ("black coffee", "filter coffee"),
    "cafe con leche": ("cafe au lait", "coffee with milk"),
    "limonada natural": ("lemonade",),
    "jugo de mora": ("blackberry juice",),
    "infusion de hierbabuena": ("mint tea",),
    "cold brew": ("cold brew coffee",),
    "arroz blanco": ("white rice",),
    "frijol cargamanto": ("cranberry beans",),
    "lenteja": ("lentils",),
    "garbanzo": ("chickpeas",),
    "arveja verde seca": ("green split peas",),
    "maiz pira": ("popcorn kernels",),
    "avena en hojuelas": ("rolled oats",),
    "quinua blanca": ("white quinoa",),
    "cebada perlada": ("pearl barley",),
    "arroz con leche": ("rice pudding",),
    "torta de zanahoria": ("carrot cake",),
    "postre de tres leches": ("tres leches cake",),
    "brownie de chocolate": ("chocolate brownie",),
    "galletas de mantequilla": ("butter cookies",),
    "yogur natural": ("plain yogurt", "plain yoghurt"),
    "leche entera pasteurizada": ("whole milk", "glass of milk"),
    "crema de leche": ("heavy cream", "whipping cream"),
    "mantequilla sin sal": ("unsalted butter",),
    "harina de maiz blanco": ("white corn flour",),
    "aceite de girasol": ("sunflower oil",),
    "huevos aa": ("chicken eggs",),
    "mermelada de mora": ("blackberry jam",),
    "sal marina": ("sea salt",),
    "pollo a la plancha": ("grilled chicken breast",),
    "ensalada de aguacate": ("avocado salad",),
    "arroz con verduras": ("vegetable rice",),
    "canasto en fique": ("fique basket",),
    "cuenco de ceramica": ("ceramic bowl",),
    "llavero de macrame": ("macrame keychain",),
    "ramo de astromelias": ("alstroemeria bouquet",),
    "clavel mixto": ("carnation bouquet",),
    "girasoles": ("sunflower bouquet",),
    "margaritas blancas": ("white daisies",),
    "rosas rosadas": ("pink rose bouquet",),
    "limonium morado": ("limonium sinuatum",),
    "eucalipto fresco": ("eucalyptus foliage",),
    "arreglo de gerberas": ("gerbera bouquet",),
    "concentrado para perro adulto": ("dog food kibble",),
    "concentrado para gato": ("dry cat food",),
    "arena sanitaria": ("cat litter",),
    "correa de nylon": ("nylon dog leash",),
    "pelota de caucho": ("rubber ball",),
    "comedero mediano": ("pet food bowl", "dog bowl"),
    "cinta aislante negra": ("black electrical tape",),
    "tornillo para madera": ("wood screw",),
    "lija para madera grano 120": ("sandpaper sheet",),
    "brocha de dos pulgadas": ("flat paintbrush",),
    "cinta metrica de 3 m": ("measuring tape", "tape measure"),
    "martillo de una": ("claw hammer",),
    "taquete plastico": ("plastic wall plug",),
    "abrazadera metalica": ("hose clamp",),
    "jabon lavaloza": ("dishwashing liquid",),
    "jabon liquido para ropa": ("liquid laundry detergent",),
    "pano de microfibra": ("microfiber cloth",),
    "bicarbonato de limpieza": ("baking soda", "sodium bicarbonate"),
    "bolsas para basura": ("garbage bags",),
    "suculenta echeveria": ("echeveria in pot", "echeveria"),
    "romero en bolsa": ("potted rosemary",),
    "hierbabuena en matera": ("potted mint",),
    "helecho en matera": ("potted fern",),
    "matera de barro": ("terracotta flowerpot",),
    "semillas de cilantro": ("coriander seeds",),
    "lavanda en bolsa": ("potted lavender",),
    "camiseta de algodon": ("cotton t-shirt", "plain t-shirt"),
    "gorra de lona": ("canvas baseball cap",),
    "medias termicas": ("thermal socks", "wool socks"),
    "bolso cruzado de lona": ("canvas shoulder bag",),
    "cinturon tejido": ("woven belt",),
    "diadema de tela": ("fabric headband",),
    "buzo liviano": ("sweatshirt",),
    "carne molida de res": ("ground beef",),
    "punta de anca": ("picanha",),
    "costilla de res": ("beef ribs",),
    "lomo de cerdo": ("pork loin",),
    "chuleta de cerdo": ("pork chop",),
    "pechuga de pollo": ("raw chicken breast", "chicken breast"),
    "muslos de pollo": ("chicken thighs",),
    "infusion de toronjil": ("lemon balm tea",),
    "infusion de cedron": ("lemon verbena tea",),
    "miel multifloral": ("wildflower honey", "jar of honey"),
    "te verde": ("green tea",),
    "mezcla de frutos secos": ("mixed nuts",),
    "granola sin azucar anadida": ("granola",),
    "infusion de manzanilla": ("chamomile tea",),
    "semillas de chia": ("chia seeds",),
}
ARTICLES = {
    "tomate chonto": "Plum tomato", "papa pastusa": "Potato", "zanahoria": "Carrot",
    "cebolla larga": "Scallion", "mora de castilla": "Rubus glaucus", "uchuva": "Physalis peruviana",
    "habichuela": "Green bean", "curuba": "Passiflora tripartita", "lechuga crespa": "Leaf lettuce",
    "aguacate hass": "Hass avocado", "guayaba pera": "Guava", "pan integral": "Whole wheat bread",
    "pan de maiz": "Cornbread", "tinto filtrado": "Black coffee", "cafe con leche": "Café au lait",
    "limonada natural": "Lemonade", "infusion de hierbabuena": "Mint tea", "cold brew": "Cold brew coffee",
    "arroz blanco": "White rice", "frijol cargamanto": "Cranberry bean", "lenteja": "Lentil",
    "garbanzo": "Chickpea", "arveja verde seca": "Split pea", "maiz pira": "Popcorn kernel",
    "avena en hojuelas": "Rolled oats", "quinua blanca": "Quinoa", "cebada perlada": "Pearl barley",
    "arroz con leche": "Rice pudding", "torta de zanahoria": "Carrot cake",
    "postre de tres leches": "Tres leches cake", "brownie de chocolate": "Chocolate brownie",
    "galletas de mantequilla": "Butter cookie", "yogur natural": "Yogurt",
    "leche entera pasteurizada": "Milk", "crema de leche": "Cream", "mantequilla sin sal": "Butter",
    "aceite de girasol": "Sunflower oil", "huevos aa": "Chicken egg", "sal marina": "Sea salt",
    "arroz con verduras": "Vegetable rice", "clavel mixto": "Dianthus caryophyllus",
    "girasoles": "Common sunflower", "margaritas blancas": "Leucanthemum vulgare",
    "limonium morado": "Limonium sinuatum", "arreglo de gerberas": "Gerbera", "arena sanitaria": "Cat litter",
    "cinta aislante negra": "Electrical tape", "tornillo para madera": "Wood screw",
    "lija para madera grano 120": "Sandpaper", "brocha de dos pulgadas": "Paintbrush",
    "cinta metrica de 3 m": "Tape measure", "martillo de una": "Claw hammer",
    "taquete plastico": "Wall plug", "abrazadera metalica": "Hose clamp", "jabon lavaloza": "Dishwashing liquid",
    "pano de microfibra": "Microfiber cloth", "bicarbonato de limpieza": "Sodium bicarbonate",
    "suculenta echeveria": "Echeveria", "matera de barro": "Flowerpot", "semillas de cilantro": "Coriander seed",
    "camiseta de algodon": "T-shirt", "gorra de lona": "Baseball cap", "buzo liviano": "Sweatshirt",
    "carne molida de res": "Ground beef", "punta de anca": "Picanha", "costilla de res": "Short ribs",
    "lomo de cerdo": "Pork loin", "chuleta de cerdo": "Pork chop", "pechuga de pollo": "Chicken breast",
    "miel multifloral": "Honey", "te verde": "Green tea", "granola sin azucar anadida": "Granola",
    "infusion de manzanilla": "Chamomile tea", "semillas de chia": "Chia seed",
}
SPANISH_ARTICLES = {
    "almojabana": "Almojábana", "pan de yuca": "Pan de yuca", "pandebono": "Pandebono",
    "mogolla": "Mogolla", "arepa de chocolo con queso": "Arepa de choclo",
    "aguapanela con limon": "Aguapanela", "patacon con guacamole": "Patacón",
    "cuajada fresca": "Cuajada", "kumis": "Kumis", "panela redonda": "Panela",
    "chocolate de mesa": "Chocolate a la taza", "ajiaco con arroz": "Ajiaco santafereño",
    "sancocho campesino": "Sancocho", "sobrebarriga en salsa": "Sobrebarriga",
    "arequipe": "Dulce de leche", "frijol bola roja": "Phaseolus vulgaris",
}
CURATED_FILES = {
    "guayaba pera": "File:Guava fruit.jpg",
    "zanahoria": "File:Carrots.JPG",
    "pan de yuca": "File:Pandeyuca-colombiano.jpg",
    "almojabana": "File:Almojábanas para comerse los dedos en un descuido - panoramio.jpg",
    "torta de zanahoria": "File:Pedaço de Bolo de Cenoura, 08-12-2020.jpg",
    "arroz blanco": "File:A bowl of rice.jpg",
}
REVIEWED_MISMATCHES = {
    "arena sanitaria", "arroz blanco", "bicarbonato de limpieza", "costilla de res",
    "crema de leche", "frijol bola roja", "huevos aa", "infusion de manzanilla",
    "limpiavidrios", "maiz pira", "mantequilla sin sal", "mogolla", "pechuga de pollo",
    "quinua blanca", "sal marina",
}


def name_key(name):
    return normalized(name.split(" · ", 1)[0]).strip()


def photo_available(url, timeout=12):
    """True for a verified image, False for an invalid image, None on a temporary failure."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    try:
        with requests.get(url, stream=True, headers={"User-Agent": USER_AGENT}, timeout=timeout,
                          allow_redirects=False) as reply:
            if reply.status_code in (404, 410):
                return False
            if not reply.ok:
                return None
            content_type = reply.headers.get("Content-Type", "").split(";")[0]
            data = reply.raw.read(16, decode_content=True)
            raster = (data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF8"))
                      or (data.startswith(b"RIFF") and data[8:12] == b"WEBP"))
            return content_type in ALLOWED_MIME and raster
    except (requests.RequestException, OSError):
        return None


def text(value):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", value)).split())


def wiki_query(endpoint, **params):
    response = requests.get(endpoint, params={"action": "query", "format": "json", "formatversion": 2, **params},
                            headers={"User-Agent": USER_AGENT}, timeout=20)
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise ValueError(data["error"].get("code", "commons_error"))
    return data.get("query", {})


def article_files(endpoint, titles):
    files = {}
    for start in range(0, len(titles), 40):
        group = titles[start:start + 40]
        result = wiki_query(endpoint, titles="|".join(group), redirects=1,
                            prop="pageimages", piprop="name", pilicense="free")
        renamed = {item["from"]: item["to"] for key in ("normalized", "redirects") for item in result.get(key, [])}
        pages = {page["title"]: page.get("pageimage") for page in result.get("pages", [])}
        for title in group:
            canonical = title
            for _ in range(4):
                if canonical not in renamed:
                    break
                canonical = renamed[canonical]
            if pages.get(canonical):
                files[title] = "File:" + pages[canonical].replace("_", " ")
    return files


def verified_article_image(record):
    metadata = record.get("extmetadata", {})
    license_name = metadata.get("LicenseShortName", {}).get("value", "")
    author = text(metadata.get("Artist", {}).get("value", ""))[:160]
    source = record.get("descriptionurl", "").split("?", 1)[0]
    if (record.get("mime") not in ALLOWED_MIME
            or not re.fullmatch(r"(?:CC BY(?:-SA)? [234]\.\d(?: [A-Z]{2})?|CC0|Public domain)", license_name, re.I)
            or ("by" in license_name.lower() and not author)
            or not source.startswith("https://commons.wikimedia.org/wiki/")):
        return None
    address = record.get("thumburl", "")
    if any(word in source.lower() for word in ("melencolia", "medizinal", "illustration", "drawing", "woodcut")):
        return None
    if urlsplit(address).hostname in PHOTO_HOSTS and photo_available(address):
        return {"url": address, "fuente": {"pagina": source, "autor": author, "licencia": license_name}}
    return None


def collect_article_photos():
    photos = json.loads(PHOTO_CATALOG.read_text(encoding="utf-8")) if PHOTO_CATALOG.exists() else {}
    titles = "|".join(CURATED_FILES.values())
    result = wiki_query(COMMONS, titles=titles, prop="imageinfo", iiprop="url|mime|extmetadata",
                        iiurlwidth=330, iiextmetadatafilter="LicenseShortName|Artist")
    selected = {page["title"]: (page.get("imageinfo") or [{}])[0] for page in result.get("pages", [])}
    for key, title in CURATED_FILES.items():
        if key not in photos and title in selected:
            photo = verified_article_image(selected[title])
            if photo:
                photos[key] = photo
    for language, names in (("en", ARTICLES), ("es", SPANISH_ARTICLES)):
        files = article_files(f"https://{language}.wikipedia.org/w/api.php", list(dict.fromkeys(names.values())))
        if not files:
            continue
        resolved, titles = {}, list(dict.fromkeys(files.values()))
        for start in range(0, len(titles), 40):
            result = wiki_query(COMMONS, titles="|".join(titles[start:start + 40]), prop="imageinfo",
                                iiprop="url|mime|extmetadata", iiurlwidth=330,
                                iiextmetadatafilter="LicenseShortName|Artist")
            resolved.update({page["title"]: (page.get("imageinfo") or [{}])[0] for page in result.get("pages", [])})
        entries = {key: resolved[files[title]] for key, title in names.items()
                   if key not in photos and key not in REVIEWED_MISMATCHES and title in files and files[title] in resolved}
        with ThreadPoolExecutor(max_workers=3) as pool:
            photos.update({key: photo for key, photo in zip(
                entries, pool.map(verified_article_image, entries.values()), strict=True,
            ) if photo})
        save_photos(photos)
    return photos


def find_commons_photo(name):
    key = name_key(name)
    for term in dict.fromkeys((*TERMS.get(key, ()), name.split(" · ", 1)[0])):
        try:
            reply = requests.get(COMMONS, headers={"User-Agent": USER_AGENT}, params={
                "action": "query", "generator": "search", "gsrsearch": f'"{term}" filetype:bitmap',
                "gsrnamespace": 6, "gsrlimit": 3, "prop": "imageinfo", "iiprop": "url|mime|size|extmetadata",
                "iiurlwidth": 330, "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription",
                "format": "json", "formatversion": 2,
            }, timeout=12)
            if reply.status_code == 429:
                return None
            reply.raise_for_status()
            pages = reply.json().get("query", {}).get("pages", [])
        except (requests.RequestException, ValueError):
            continue
        for page in sorted(pages, key=lambda item: item.get("index", 100)):
            photo = (page.get("imageinfo") or [{}])[0]
            metadata = photo.get("extmetadata", {})
            license_name = metadata.get("LicenseShortName", {}).get("value", "")
            author = text(metadata.get("Artist", {}).get("value", ""))[:160]
            description = text(metadata.get("ImageDescription", {}).get("value", ""))
            title = " ".join(re.findall(r"[a-z0-9]+", normalized(page.get("title", ""))))
            target = normalized(term)
            if any(excluded in title for excluded in ("wild guava", "inoculation", "illustration", "diagram", "logo")):
                continue
            if (photo.get("mime") not in ALLOWED_MIME
                    or not re.fullmatch(r"(?:CC BY(?:-SA)? [234]\.\d|CC0|Public domain)", license_name, re.I)
                    or (license_name.startswith("CC BY") and not author)
                    or target not in title and target not in normalized(description)):
                continue
            source = photo.get("descriptionurl", "")
            if not source.startswith("https://commons.wikimedia.org/wiki/"):
                continue
            url = photo.get("thumburl", "")
            if urlsplit(url).hostname in PHOTO_HOSTS and photo_available(url):
                return {"url": url, "fuente": {"pagina": source.split("?", 1)[0], "autor": author, "licencia": license_name}}
    return None


def collect_demo_photos():
    old = json.loads(PHOTO_CATALOG.read_text(encoding="utf-8")) if PHOTO_CATALOG.exists() else {}
    unique = {name_key(name): name for inventory in INVENTORY.values() for name, _, _ in inventory}
    pending = {key: name for key, name in unique.items() if key not in old and key not in REVIEWED_MISMATCHES}
    with ThreadPoolExecutor(max_workers=2) as pool:
        photos = pool.map(find_commons_photo, pending.values())
        for index, (key, photo) in enumerate(zip(pending, photos, strict=True), start=1):
            if photo:
                old[key] = photo
            if index % 25 == 0:
                print(f"Revisados {index}/{len(pending)} nombres. Fotografías verificadas: {len(old)}.", flush=True)
                save_photos(old)
    save_photos(old)
    print(f"{len(old)} fotografías verificadas para {len(unique)} nombres de productos.")


def save_photos(photos):
    temporary = PHOTO_CATALOG.with_suffix(".tmp")
    temporary.write_text(json.dumps(photos, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(PHOTO_CATALOG)


def existing_photo(url, cache):
    if url.startswith("/assets/images/categorias/"):
        return bool(re.fullmatch(r"/assets/images/categorias/[a-z0-9-]+\.jpg", url)
                    and (ROOT / url.lstrip("/")).is_file())
    if url not in cache:
        cache[url] = photo_available(url) if urlsplit(url).hostname in PHOTO_HOSTS else None
    return cache[url]


def update_products(project, apply):
    db = database()
    if db.project != project or os.getenv("FIRESTORE_EMULATOR_HOST"):
        raise ValueError("Indica el proyecto real de Firebase.")
    photos = json.loads(PHOTO_CATALOG.read_text(encoding="utf-8")) if PHOTO_CATALOG.exists() else {}
    updates, counts, checked = [], Counter(), {}
    for row in db.collection("productos").stream(timeout=25):
        data = row.to_dict()
        url = data.get("imagenUrl") or ""
        if url and existing_photo(url, checked) is not False:
            counts["conservadas"] += 1
            continue
        name = data.get("nombre", "")
        key = name_key(name)
        photo = photos.get(key)
        if photo and photo["url"] not in checked:
            checked[photo["url"]] = photo_available(photo["url"])
        if photo and checked[photo["url"]] is True:
            updates.append((row, photo))
        else:
            counts["sin coincidencia verificada"] += 1
    print(f"Imágenes a actualizar: {len(updates)}. {dict(counts)}.", flush=True)
    if not apply:
        return
    for offset in range(0, len(updates), 400):
        batch = db.batch()
        for row, photo in updates[offset:offset + 400]:
            batch.update(row.reference, {
                "imagenUrl": photo["url"], "imagenFuente": photo["fuente"],
                "fechaActualizacion": firestore.SERVER_TIMESTAMP,
            }, option=db.write_option(last_update_time=row.update_time))
        batch.commit(timeout=25, retry=None)
    if updates:
        expected = {row.id: photo["url"] for row, photo in updates}
        actual = {row.id: row.get("imagenUrl")
                  for row in db.get_all([row.reference for row, _ in updates], timeout=25)}
        if actual != expected:
            raise RuntimeError("La lectura de verificación difiere de las imágenes cargadas.")
    print(f"Actualizados y comprobados: {len(updates)} productos.")


def update_demo_products_through_api(project, apply, reviewed=None):
    """Usa exclusivamente cuentas del lote y la ruta de edición que valida al propietario."""
    prefix = "demo_bitall_vendedores_v1_producto_"
    address = "http://127.0.0.1:5000"
    manifest = json.loads((BACKEND / "credentials" / "vendor-demo-manifest.json").read_text(encoding="utf-8"))
    photos = json.loads(PHOTO_CATALOG.read_text(encoding="utf-8"))
    with requests.Session() as session:
        session.trust_env = False
        config = session.get(address + "/api/config", timeout=10, allow_redirects=False)
        config.raise_for_status()
        configuration = config.json()
        if configuration["firebase"]["projectId"] != project or configuration["authEmulator"] or manifest["project"] != project:
            raise ValueError("El proyecto del manifiesto y la API deben coincidir y usar Firebase real.")
        web_key = configuration["firebase"]["apiKey"]
        public = session.get(address + "/api/productos", timeout=25, allow_redirects=False)
        public.raise_for_status()
        owned_photos = {name for name, photo in photos.items() if urlsplit(photo["url"]).hostname in PHOTO_HOSTS}
        candidate_slots = {
            int(item["id"].removeprefix(prefix).partition("_")[0]) for item in public.json()["items"]
            if re.fullmatch(prefix + r"\d{2}_\d{2}", item["id"]) and (
                name_key(item["nombre"]) in owned_photos
                or (reviewed or {}).get(name_key(item["nombre"])) == item.get("imagenUrl")
                and bool(item.get("imagenUrl"))
            )
        }

    def seller_update(slot):
        account = manifest["accounts"][slot - 1]
        with requests.Session() as session:
            session.trust_env = False
            token = session.post("https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
                                 params={"key": web_key}, json={
                                     "email": account["email"], "password": account["password"],
                                     "returnSecureToken": True,
                                 }, timeout=15, allow_redirects=False)
            if not token.ok or token.json().get("localId") != account["uid"]:
                raise RuntimeError(f"Authentication rechazó el vendedor de demostración {slot}.")
            headers = {"Authorization": f"Bearer {token.json()['idToken']}"}
            base = address + "/api/vendedor/productos"
            before = session.get(base, headers=headers, timeout=25, allow_redirects=False)
            before.raise_for_status()
            updates = {}
            for item in before.json()["items"]:
                if not item["id"].startswith(f"{prefix}{slot:02d}_"):
                    continue
                key = name_key(item["nombre"])
                previous = item.get("imagenUrl")
                rejected = previous and (reviewed or {}).get(key) == previous
                if previous and not rejected:
                    continue
                photo = photos.get(key)
                if photo and photo_available(photo["url"]) is True:
                    updates[item["id"]] = (item, photo["url"])
                elif rejected:
                    updates[item["id"]] = (item, "")
            if not apply or not updates:
                return len(updates)
            for product_id, (_, image) in updates.items():
                result = session.patch(f"{base}/{product_id}", headers=headers, json={"imagenUrl": image},
                                       timeout=25, allow_redirects=False)
                result.raise_for_status()
            after = session.get(base, headers=headers, timeout=25, allow_redirects=False)
            after.raise_for_status()
            actual = {item["id"]: item for item in after.json()["items"]}
            for product_id, (original, image) in updates.items():
                item = actual[product_id]
                if item.get("imagenUrl") != image or any(item.get(key) != original.get(key) for key in (
                    "precio", "stock", "categoriaId", "comercioId", "disponible", "nombre",
                )):
                    raise RuntimeError("La lectura posterior al cambio no coincide con lo esperado.")
            return len(updates)

    with ThreadPoolExecutor(max_workers=3) as pool:
        count = sum(pool.map(seller_update, sorted(candidate_slots & set(range(1, len(APPROVED) + 1)))))
    print(f"{'Actualizados y comprobados' if apply else 'Imágenes verificadas para cargar'} mediante Flask: {count} productos.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-demo-photos", action="store_true")
    parser.add_argument("--fetch-article-photos", action="store_true")
    parser.add_argument("--project")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--via-api", action="store_true")
    parser.add_argument("--reviewed", type=Path, help="JSON local con las URL de BITALL descartadas tras revisar las fotos.")
    args = parser.parse_args()
    if args.fetch_article_photos and not args.apply:
        print(f"Fotografías de artículos, verificadas: {len(collect_article_photos())}.")
    elif args.fetch_demo_photos and not args.apply:
        collect_demo_photos()
    elif args.project and not args.fetch_demo_photos:
        if args.via_api:
            reviewed = json.loads(args.reviewed.read_text(encoding="utf-8")) if args.reviewed else None
            update_demo_products_through_api(args.project, args.apply, reviewed)
        else:
            update_products(args.project, args.apply)
    else:
        parser.error("Usa --fetch-demo-photos o indica --project para trabajar en Firestore.")
