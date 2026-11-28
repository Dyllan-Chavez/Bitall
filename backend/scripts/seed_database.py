"""Crea un lote ficticio de BITALL con la configuración Firebase del backend."""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager, nullcontext
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from google.api_core.exceptions import GoogleAPIError
from google.auth.exceptions import GoogleAuthError
from google.cloud.firestore import GeoPoint
from google.cloud.firestore_v1.base_query import FieldFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import database
from market.catalog import normalized
from market.shopping import ORDER_STATES, stable_id


MANIFEST = Path(__file__).with_name(".env.seed-manifest.json")
PREFIX = "test_bitall_v1_"
TIMEOUT = 30
APPROVED_SELLERS = 8
NAMES = (
    "Marta Rincón", "Julián Bohórquez", "Nidia Buitrago", "Elkin Pardo", "Rosa Chacón",
    "Milena Castañeda", "Héctor Rojas", "Carmen Beltrán", "Edgar Quintero", "Lina Forero",
    "Valentina Cárdenas", "Santiago Pulido", "Luisa Moreno", "Felipe Rodríguez", "Camila Bernal",
    "Andrés Prieto", "Paola Muñoz", "David Cifuentes", "Sandra Torres", "Nicolás Gaitán",
)
STORES = (
    ("Canasto de Fagua", "Puesto campesino", "Chía", "Fagua", 4.8990, -74.0740),
    ("Granel del Río Frío", "Tienda a granel", "Chía", "Bojacá", 4.8840, -74.0510),
    ("Semillas de Yerbabuena", "Emprendimiento familiar", "Chía", "Yerbabuena", 4.8740, -74.0230),
    ("Costal de Fonquetá", "Puesto campesino", "Chía", "Fonquetá", 4.8650, -74.0840),
    ("Canasta de La Balsa", "Venta ambulante", "Chía", "La Balsa", 4.8350, -74.0610),
    ("Despensa de Samaria", "Minimercado", "Chía", "Samaria", 4.8600, -74.0510),
    ("Granos de Cerca de Piedra", "Puesto campesino", "Chía", "Cerca de Piedra", 4.8400, -74.0930),
    ("El Costal de Usaquén", "Venta ambulante", "Bogotá", "Usaquén", 4.6960, -74.0320),
    ("Cucharón de Suba", "Tienda a granel", "Bogotá", "Suba", 4.7350, -74.0860),
    ("Canasto de San Cristóbal", "Puesto campesino", "Bogotá", "San Cristóbal", 4.5730, -74.0860),
    ("La Medida de Engativá", "Emprendimiento familiar", "Bogotá", "Engativá", 4.7080, -74.1150),
    ("Mercadito de Teusaquillo", "Minimercado", "Bogotá", "Teusaquillo", 4.6310, -74.0780),
    ("Granel de Puente Aranda", "Tienda a granel", "Bogotá", "Puente Aranda", 4.6190, -74.1210),
    ("Canasta de Kennedy", "Venta ambulante", "Bogotá", "Kennedy", 4.6290, -74.1500),
    ("Despensa del Tunjuelito", "Minimercado", "Bogotá", "Tunjuelito", 4.5670, -74.1210),
)
GRAINS = (
    ("Arroz blanco", 5400), ("Arroz integral", 7900), ("Arroz parbolizado", 6800),
    ("Fríjol bola roja", 14900), ("Fríjol cargamanto", 16800), ("Fríjol radical", 12100),
    ("Fríjol negro", 9800), ("Fríjol cabecita negra", 12300), ("Arveja verde seca", 7600),
    ("Lenteja común", 8100), ("Lenteja roja", 11800), ("Garbanzo seco", 11000),
    ("Maíz peto blanco", 6800), ("Maíz amarillo trillado", 5900), ("Maíz pira", 8300),
    ("Cebada perlada", 8800), ("Avena en hojuelas", 9200), ("Quinua blanca", 19900),
    ("Quinua roja", 24500), ("Trigo en grano", 8300), ("Haba seca", 13400),
    ("Amaranto en grano", 21300), ("Fríjol blanco", 11600), ("Fríjol rosado", 12500),
)
REVIEW_TEXT = (
    (5.0, "Los granos llegaron limpios y bien empacados. Volvería a pedir."),
    (4.0, "El peso coincidió con lo anunciado. La entrega se demoró un poco."),
    (5.0, "Recibí el pedido sin problema. Muy buena atención."),
    (4.0, "Buena relación entre precio y cantidad para la despensa."),
    (3.0, "Recibí todo completo. La coordinación del horario podría mejorar."),
    (5.0, "El pedido estaba listo a la hora acordada. Los granos se veían frescos."),
    (4.0, "Bolsas bien cerradas y buenas porciones para cocinar en casa."),
    (5.0, "Me explicaron cómo conservar los granos. El pedido llegó completo."),
)


def seed_id(kind, number):
    return f"{PREFIX}{kind}_{number:03d}"


def build_plan(category, now):
    plan = {}

    def add(collection, id, values):
        plan[f"{collection}/{id}"] = values
        return values

    for index, name in enumerate(NAMES):
        add("usuarios", seed_id("usuario", index + 1), {
            "nombre": name, "correo": f"bitall.prueba.{index + 1:02d}@example.test", "fotoUrl": "",
            "rol": "vendedor" if index < APPROVED_SELLERS else "comprador", "activo": True,
            "fechaRegistro": now - timedelta(days=145 - index),
        })

    def store_fields(spec):
        name, kind, city, area, lat, lng = spec
        return {
            "nombre": f"{name} (prueba BITALL)", "categoria": kind, "ciudad": city,
            "descripcion": f"Comercio ficticio para pruebas. {kind} de granos y legumbres en {area}.",
            "direccion": f"Punto ficticio de demostración en {area}", "telefono": "000 000 0000",
            "ubicacion": GeoPoint(lat, lng),
        }

    for index, spec in enumerate(STORES[:10]):
        status = "aprobada" if index < APPROVED_SELLERS else ("pendiente", "rechazada")[index - APPROVED_SELLERS]
        store = store_fields(spec)
        if status != "aprobada":
            store["nombre"] = f"Mercado de {spec[3]} (solicitud de prueba)"
        seller = add("vendedores", seed_id("usuario", index + 1), {
            "nombre": store["nombre"], "comercio": store, "estado": status,
            "activo": status == "aprobada", "fechaSolicitud": now - timedelta(days=115 - index),
            "motivoRechazo": "Falta precisar el punto de venta de la solicitud ficticia."
                              if status == "rechazada" else "",
        })
        if status != "pendiente":
            seller["fechaRevision"] = seller["fechaSolicitud"] + timedelta(days=3)

    stock_by_store = defaultdict(list)
    stores = {}
    for index, spec in enumerate(STORES):
        owner_id = seed_id("usuario", index % APPROVED_SELLERS + 1)
        store_id = seed_id("comercio", index + 1)
        fields = store_fields(spec)
        fields["Ubicacion"] = fields.pop("ubicacion")
        stores[store_id] = add("comercios", store_id, {
            **fields, "propietarioId": owner_id, "activo": True, "calificacionPromedio": 0.0,
            "fechaCreacion": now - timedelta(days=95 - index),
        })
    store_ids = list(stores)

    products = {}
    for index in range(100):
        store_index = index % len(store_ids)
        slot = index // len(store_ids)
        store_id = store_ids[store_index]
        name, kilo_price = GRAINS[(store_index * 5 + slot) % len(GRAINS)]
        grams = (500, 1000, 2000)[(slot + store_index) % 3]
        weight = "500 g" if grams == 500 else f"{grams // 1000} kg"
        id = seed_id("producto", index + 1)
        products[id] = add("productos", id, {
            "comercioId": store_id, "categoria": category, "nombre": f"{name} · {weight}",
            "descripcion": f"Bolsa de {weight} de {name.lower()} para la despensa. Producto ficticio de BITALL.",
            "precio": float(kilo_price * grams // 1000), "stock": 30 + (index * 7) % 49,
            "disponible": True, "imagenUrl": "", "fechaCreacion": now - timedelta(days=75 - slot),
        })
        stock_by_store[store_id].append(id)

    terminal_states = sorted({state for targets in ORDER_STATES.values() for state in targets} - ORDER_STATES.keys())
    other_states = [state for state in (*ORDER_STATES, *terminal_states) if state != "entregado"]
    states = ["entregado"] * 40 + other_states
    ratings = defaultdict(list)
    for index, state in enumerate(states):
        store_id = store_ids[index % len(store_ids)]
        store = stores[store_id]
        buyer = seed_id("usuario", 11 + (index * 7 + index // len(store_ids)) % 10)
        order_id = seed_id("pedido", index + 1)
        created = now - timedelta(days=len(states) + 2 - index, hours=index % 5)
        stock_debited = state != "cancelado"
        items = []
        options = stock_by_store[store_id]
        for offset in range(1 + index % 3):
            product_id = options[(index // len(store_ids) + offset) % len(options)]
            product = products[product_id]
            quantity = 1 + (index + offset) % 3
            price = product["precio"]
            items.append({"productoId": product_id, "nombre": product["nombre"], "cantidad": quantity,
                          "precioUnitario": price, "subtotal": price * quantity})
            if stock_debited:
                product["stock"] -= quantity
        pickup = index % 3 != 1
        add("pedidos", order_id, {
            "comercioId": store_id, "compradorId": buyer, "estado": state, "fechaCreacion": created,
            "metodoEntrega": "recogida" if pickup else "domicilio",
            "direccionEntrega": "" if pickup else f"Portería ficticia de demostración, {store['ciudad']}",
            "observaciones": "Recoger en la tarde." if pickup else "Avisar al llegar a portería.",
            "items": items, "total": sum(item["subtotal"] for item in items), "stockDescontado": stock_debited,
        })
        if state == "entregado":
            rating, comment = REVIEW_TEXT[index % len(REVIEW_TEXT)]
            ratings[store_id].append(rating)
            add("resenas", PREFIX + stable_id(buyer, order_id), {
                "pedidoId": order_id, "usuarioId": buyer, "comercioId": store_id, "calificacion": rating,
                "comentario": f"{comment} (Prueba BITALL)", "fechaCreacion": created + timedelta(days=2),
                "visible": True,
            })
    for store_id, scores in ratings.items():
        stores[store_id]["calificacionPromedio"] = round(sum(scores) / len(scores), 2)

    for index in range(15):
        # Los vendedores aprobados también pueden comprar en comercios de otros propietarios.
        buyer = seed_id("usuario", 11 + index if index < 10 else index - 9)
        store_id = store_ids[(index + 3) % len(store_ids)]
        items = [{"productoId": product, "comercioId": store_id, "cantidad": 1 + (index + offset) % 3}
                 for offset, product in enumerate(stock_by_store[store_id][:1 + index % 3])]
        add("carritos", buyer, {"usuarioId": buyer, "items": items,
                                "fechaActualizacion": now - timedelta(hours=20 - index)})
        for offset, (kind, target) in enumerate((("producto", items[0]["productoId"]), ("comercio", store_id))):
            add("favoritos", PREFIX + stable_id(buyer, kind, target), {
                "usuarioId": buyer, "tipo": kind, "referenciaId": target,
                "fechaCreacion": now - timedelta(days=10 - index % 7, hours=offset),
            })

    for index in range(20):
        store_id = store_ids[index % len(store_ids)]
        store = stores[store_id]
        buyer = seed_id("usuario", 11 + index % 10)
        product = products[stock_by_store[store_id][index // len(store_ids)]]
        messages = (
            f"Hola, ¿tienen {product['nombre']} para recoger mañana?",
            "¡Buen día! Sí, podemos separar una bolsa para mañana.",
            f"Perfecto. ¿El precio es ${int(product['precio']):,} pesos?".replace(",", "."),
            "Sí, ese es el precio por bolsa. La dejamos lista para la tarde.",
            f"Gracias. Paso por el punto de {STORES[index % len(STORES)][3]} hacia las cuatro.",
            "De acuerdo. Avísame por este chat si cambia la hora.",
            "Listo, te aviso. ¡Muchas gracias!",
            "Con gusto, que estés bien.",
        )
        started = now - timedelta(days=22 - index, hours=3)
        for offset, message in enumerate(messages[:8 if index < 10 else 7]):
            add("mensajes", seed_id("mensaje", index * 8 + offset + 1), {
                "comercioId": store_id, "compradorId": buyer, "texto": message,
                "remitenteId": buyer if offset % 2 == 0 else store["propietarioId"],
                "fechaCreacion": started + timedelta(minutes=4 * offset),
            })
    return plan


def make_parser(description):
    parser = argparse.ArgumentParser(description=description)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Solo consulta Firestore y muestra el resultado.")
    mode.add_argument("--apply", action="store_true", help="Ejecuta la operación en el proyecto indicado.")
    parser.add_argument("--project", help="ID esperado del proyecto Firebase. Obligatorio con --apply.")
    parser.add_argument("--paths", action="store_true", help="Muestra cada ruta y su estado.")
    return parser


def cli(operation, description):
    parser = make_parser(description)
    args = parser.parse_args()
    if args.apply and not args.project:
        parser.error("--apply requiere --project con el ID del proyecto de destino.")
    try:
        db = database()
        if args.project and db.project != args.project:
            raise SeedError(f"El proyecto configurado es {db.project} y no coincide con {args.project}.")
        print(f"Proyecto: {db.project} · Base: (default) · {'simulación' if args.dry_run else 'aplicación'}")
        with (nullcontext() if args.dry_run else manifest_lock()):
            operation(db, args)
    except (SeedError, GoogleAPIError, GoogleAuthError, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


class SeedError(Exception):
    pass


@contextmanager
def manifest_lock(path=None):
    with (path or MANIFEST.with_suffix(".lock")).open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise SeedError("Hay otra operación de datos de prueba en curso.") from error
        yield


def save_manifest(manifest):
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=MANIFEST.parent, delete=False,
                                prefix=".env.seed-manifest.", suffix=".tmp") as stream:
            temporary = Path(stream.name)
            json.dump(manifest, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(MANIFEST)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_manifest(db):
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, None
    if not isinstance(manifest, dict) or manifest.get("format") != 1:
        raise SeedError("El formato del manifiesto de prueba es inválido.")
    if manifest.get("project") != db.project or manifest.get("database") != "(default)":
        raise SeedError("El manifiesto pertenece a otro proyecto o base de datos.")
    category = manifest.get("category")
    planned_at = manifest.get("planned_at")
    if not isinstance(category, str) or not category or not isinstance(planned_at, str):
        raise SeedError("El manifiesto no contiene la categoría o la fecha del lote.")
    planned_at = datetime.fromisoformat(planned_at)
    if planned_at.utcoffset() != timedelta(0):
        raise SeedError("La fecha del lote del manifiesto debe estar en UTC.")
    plan = build_plan(category, planned_at)
    if manifest.get("documents") != sorted(plan):
        raise SeedError("Las rutas del manifiesto no coinciden con las rutas del lote de prueba.")
    created_at = manifest.get("created_at")
    if "created_at" not in manifest or (created_at is not None and (
        not isinstance(created_at, dict) or created_at.keys() != plan.keys()
        or any(not isinstance(value, str) for value in created_at.values())
    )):
        raise SeedError("El manifiesto no contiene un estado de creación válido.")
    return manifest, plan


def read_documents(db, paths):
    snapshots = {snapshot.reference.path: snapshot for snapshot in db.get_all(
        [db.document(path) for path in paths], timeout=TIMEOUT, retry=None)}
    if snapshots.keys() != set(paths):
        raise SeedError("Firestore no devolvió un resultado para todas las rutas del lote.")
    return {path: snapshot for path, snapshot in snapshots.items() if snapshot.exists}


def timestamp_key(value):
    return value.timestamp_pb().ToJsonString()


def owned_documents(manifest, plan, present):
    created_at = manifest["created_at"]
    if created_at is None and present:
        # Si se interrumpió la escritura, solo recupera un lote íntegro con el contenido original.
        if present.keys() != plan.keys() or any(
            snapshot.to_dict() != plan[path] or timestamp_key(snapshot.create_time) != timestamp_key(snapshot.update_time)
            for path, snapshot in present.items()
        ):
            raise SeedError("El manifiesto pendiente no coincide con un lote completo. No se puede confirmar su origen.")
        return {path: timestamp_key(snapshot.create_time) for path, snapshot in present.items()}
    for path, snapshot in present.items():
        if timestamp_key(snapshot.create_time) != created_at[path]:
            raise SeedError(f"El documento {path} no coincide con la creación registrada en el manifiesto.")
    return created_at


def show_counts(paths, caption):
    counts = Counter(path.split("/", 1)[0] for path in paths)
    print(f"{caption}: {sum(counts.values())}")
    for collection, count in sorted(counts.items()):
        print(f"  {collection}: {count}")


def find_category(db):
    categories = db.collection("categorias").where(filter=FieldFilter("activa", "==", True)).select(["nombre"])
    grains = [snapshot.id for snapshot in categories.stream(timeout=TIMEOUT, retry=None)
              if normalized(snapshot.to_dict().get("nombre", "")) == "granos"]
    if len(grains) != 1:
        raise SeedError("Se necesita exactamente una categoría activa llamada Granos.")
    return grains[0]


def seed(db, args):
    manifest, plan = load_manifest(db)
    new_manifest = manifest is None
    if new_manifest:
        category = find_category(db)
        now = datetime.now(timezone.utc)
        plan = build_plan(category, now)
        manifest = {"format": 1, "project": db.project, "database": "(default)", "category": category,
                    "planned_at": now.isoformat(), "documents": sorted(plan), "created_at": None}
    paths = manifest["documents"]
    present = read_documents(db, paths)
    if new_manifest and present:
        raise SeedError(f"Hay una ruta ocupada y sin manifiesto: {min(present)}. El lote no se puede crear.")
    created_at = owned_documents(manifest, plan, present)
    if created_at and present.keys() != plan.keys():
        raise SeedError("Faltan documentos del lote confirmado. Ejecuta primero la limpieza del manifiesto.")
    if not created_at and not new_manifest and find_category(db) != manifest["category"]:
        raise SeedError("La categoría Granos cambió desde que se preparó el manifiesto pendiente.")

    print(f"Categoría referenciada: Granos ({manifest['category']})")
    show_counts(paths if not present else (), "Documentos por crear")
    if present:
        show_counts(present, "Documentos del lote ya presentes")
    print("El lote comprende 20 conversaciones agrupadas en los documentos de mensajes.")
    if args.paths:
        for path in paths:
            print(f"  {'presente' if path in present else 'crear'}  {path}")
    if args.dry_run:
        return

    if created_at:
        if manifest["created_at"] is None:
            save_manifest({**manifest, "created_at": created_at})
        print("El lote ya está en Firestore.")
        return

    # Registra la intención antes de escribir. El lote solo admite creaciones y es atómico.
    if new_manifest:
        save_manifest(manifest)
    batch = db.batch()
    for path, values in plan.items():
        batch.create(db.document(path), values)
    results = batch.commit(timeout=TIMEOUT, retry=None)
    creation_times = {path: timestamp_key(result.update_time) for path, result in zip(plan, results, strict=True)}
    save_manifest({**manifest, "created_at": creation_times})
    print(f"Creados {len(plan)} documentos. Manifiesto: {MANIFEST}")


if __name__ == "__main__":
    cli(seed, __doc__)
