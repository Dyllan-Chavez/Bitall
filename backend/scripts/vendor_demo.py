"""Simula, crea, verifica o elimina el lote de vendedores de demostración."""

import argparse
import hashlib
import json
import os
import re
import secrets
import sys
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests
from firebase_admin import auth, exceptions as firebase_errors
from google.api_core.exceptions import GoogleAPIError
from google.auth.exceptions import GoogleAuthError
from google.cloud import firestore
from google.cloud.firestore import GeoPoint
from google.cloud.firestore_v1.base_query import FieldFilter

from vendor_demo_data import APPROVED, CATEGORIES, INVENTORY, MUNICIPALITIES, PENDING, SPECIALTY

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import BACKEND, ROOT, database, firebase_app
from market.catalog import normalized


MANIFEST = BACKEND / "credentials" / "vendor-demo-manifest.json"
PREFIX = "demo_bitall_vendedores_v1_"
MARK = "lotePruebaBitall"
DEMO = " (prueba BITALL)"
TIMEOUT = 25
DANE = ("https://geoportal.dane.gov.co/mparcgis/rest/services/Divipola/"
        "Serv_DIVIPOLA_MGN_2025/FeatureServer/317/query")


class DemoError(Exception):
    pass


def category_key(value):
    key = re.sub(r"[^a-z0-9]+", "-", normalized(value)).strip("-")
    return {"comida": "alimentos", "postres": "dulces-y-postres"}.get(key, key)


def categories(db, lot=None):
    matching = {}
    all_categories = list(db.collection("categorias").stream(timeout=TIMEOUT))
    existing = [
        row for row in all_categories if not lot or row.to_dict().get(MARK) != lot
    ]
    for row in existing:
        data = row.to_dict()
        keys = {category_key(row.id), category_key(data.get("nombre", ""))} & CATEGORIES.keys()
        for key in keys:
            if key in matching and matching[key].id != row.id:
                raise DemoError(f"Hay categorías existentes ambiguas para {key}.")
            matching[key] = row
    highest = max((row.to_dict().get("orden", 0) or 0 for row in existing), default=0)
    ids, additions = {}, {}
    for key, (label, group) in CATEGORIES.items():
        if key in matching:
            row = matching[key]
            if row.to_dict().get("activa") is not True and any(
                spec[5] == key for spec in APPROVED + PENDING
            ):
                raise DemoError(f"La categoría existente {label} está inactiva. Se requiere una decisión.")
            ids[key] = row.id
            continue
        if key != "granos" and not (ROOT / "assets" / "images" / "categorias" / f"{key}.jpg").is_file():
            raise DemoError(f"Falta el recurso local de la categoría {label}.")
        ids[key] = key
        additions[key] = {
            "nombre": label, "grupo": group, "descripcion": "", "icono": key,
            "orden": highest + len(additions) + 1, "activa": True,
        }
    return ids, additions, existing


def store_id(slot):
    return f"{PREFIX}comercio_{slot:02d}"


def product_id(slot, index):
    return f"{PREFIX}producto_{slot:02d}_{index:02d}"


def catalog_for(slot, spec):
    items = INVENTORY[SPECIALTY.get(spec[3], spec[5])]
    return [items[(slot + index) % len(items)] for index in range(9)]


def product_stock(slot, index):
    return 0 if slot % 5 == 0 and index == 9 else 4 + (slot * 7 + index * 3) % 33


def approval_code(ids, additions):
    stock = [product_stock(slot, index) for slot in range(1, len(APPROVED) + 1) for index in range(1, 10)]
    snapshot = [ids, additions, APPROVED, PENDING, INVENTORY, SPECIALTY, stock]
    return hashlib.sha256(json.dumps(snapshot, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def inside_ring(lng, lat, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > lat) != (y2 > lat) and lng < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def validate_geography():
    codes = ", ".join(f"'{code}'" for code in MUNICIPALITIES.values())
    response = requests.get(DANE, params={
        "where": f"MPIO_CDPMP IN ({codes})", "outFields": "MPIO_CDPMP",
        "returnGeometry": "true", "outSR": 4326, "geometryPrecision": 5, "f": "geojson",
    }, timeout=TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if "features" not in payload:
        raise DemoError("El DANE rechazó la consulta de límites municipales.")
    features = {next(iter(item["properties"].values())): item["geometry"] for item in payload["features"]}
    if features.keys() != set(MUNICIPALITIES.values()):
        raise DemoError("El DANE no devolvió los 15 límites municipales solicitados.")
    for city, lat, lng, store, *_ in APPROVED + PENDING:
        shape = features[MUNICIPALITIES[city]]
        polygons = [shape["coordinates"]] if shape["type"] == "Polygon" else shape["coordinates"]
        if not any(inside_ring(lng, lat, outer) and not any(inside_ring(lng, lat, hole) for hole in holes)
                   for outer, *holes in polygons):
            raise DemoError(f"El punto de {store} queda fuera de {city}.")
    print("DANE: verificados los 25 puntos y los 15 municipios.")


def print_plan(db, firebase, ids, additions, existing):
    print(f"Proyecto: {db.project}, base: (default).")
    for name in ("usuarios", "vendedores", "comercios", "productos"):
        sample = next(db.collection(name).limit(1).stream(timeout=TIMEOUT), None)
        print(f"Campos actuales de {name}: {', '.join(sorted(sample.to_dict())) if sample else 'sin documentos'}.")
    count = sum(1 for _ in auth.list_users(app=firebase).iterate_all())
    print(f"Cuentas actuales en Authentication: {count}.")
    print("Categorías existentes: " + ", ".join(
        f"{row.to_dict().get('nombre')} [{row.id}]" for row in existing))
    print("Categorías a crear: " + ", ".join(item["nombre"] for item in additions.values()))
    print(f"Cuentas nuevas: {len(APPROVED) + len(PENDING)} ({len(APPROVED)} aprobadas, {len(PENDING)} pendientes).")
    print(f"Documentos nuevos: usuarios={len(APPROVED) + len(PENDING)}, vendedores={len(APPROVED) + len(PENDING)}, "
          f"comercios={len(APPROVED)}, productos={len(APPROVED) * 9}, categorias={len(additions)}.")
    print("Comercios aprobados por municipio: " + ", ".join(
        f"{city} ({count})" for city, count in Counter(spec[0] for spec in APPROVED).items()))
    print(f"Código del plan: {approval_code(ids, additions)}")


def read_manifest(db):
    if not MANIFEST.exists():
        return None
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("project") != db.project or not re.fullmatch(r"[0-9a-f]{24}", manifest.get("lot", "")):
        raise DemoError("El manifiesto local no corresponde al proyecto o tiene un lote inválido.")
    return manifest


def save_manifest(manifest):
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=MANIFEST.parent, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temporary.replace(MANIFEST)
    finally:
        temporary.unlink(missing_ok=True)


def new_manifest(db, code):
    lot = secrets.token_hex(12)
    return {"project": db.project, "lot": lot, "code": code, "documents": {}, "accounts": [
        {"email": f"bitall-prueba-vendedor-{slot:02d}-{secrets.token_hex(12)}@yopmail.com",
         "name": f"{spec[-1]}{DEMO} {lot[:8]}", "password": secrets.token_urlsafe(24) + "aA7!",
         "uid": None, "created": None}
        for slot, spec in enumerate(APPROVED + PENDING, start=1)
    ]}


def auth_record(account, firebase):
    try:
        record = auth.get_user(account["uid"], app=firebase) if account["uid"] else auth.get_user_by_email(
            account["email"], app=firebase)
    except auth.UserNotFoundError:
        return None
    timestamp = record.user_metadata.creation_timestamp
    if (record.email != account["email"] or record.display_name != account["name"]
            or record.custom_claims or any(info.provider_id != "password" for info in record.provider_data)
            or (account["created"] is not None and timestamp != account["created"])):
        raise DemoError("Una identidad del manifiesto ya no coincide con la cuenta ficticia original.")
    return record


def create_accounts(manifest, firebase):
    for account in manifest["accounts"]:
        record = auth_record(account, firebase)
        if record is None and account["uid"]:
            raise DemoError("Una cuenta del lote ya registrada en el manifiesto desapareció.")
        if record is None:
            record = auth.create_user(email=account["email"], display_name=account["name"],
                                      password=account["password"], email_verified=False, app=firebase)
        account.update(uid=record.uid, created=record.user_metadata.creation_timestamp)
        save_manifest(manifest)


def documents(manifest, ids, additions):
    mark = {MARK: manifest["lot"]}
    now = firestore.SERVER_TIMESTAMP
    plan = {f"categorias/{key}": {**data, **mark, "fechaCreacion": now} for key, data in additions.items()}
    for slot, (spec, account) in enumerate(zip(APPROVED + PENDING, manifest["accounts"], strict=True), start=1):
        city, lat, lng, store, activity, category, seller = spec
        uid = account["uid"]
        approved = slot <= len(APPROVED)
        commercial = {
            **mark, "nombre": store + DEMO, "categoria": activity, "categoriaId": ids[category],
            "ciudad": city, "ubicacion": GeoPoint(lat, lng), "imagenUrl": "",
            "direccion": f"Punto ficticio de demostración en {city}",
            "descripcion": f"{activity} de demostración en {city}. Establecimiento ficticio de BITALL.",
            "telefono": "000 000 0000",
        }
        plan[f"usuarios/{uid}"] = {
            **mark, "nombre": seller + DEMO, "correo": account["email"], "fotoUrl": "",
            "rol": "vendedor" if approved else "comprador", "activo": True, "fechaRegistro": now,
        }
        plan[f"vendedores/{uid}"] = {
            **mark, "nombre": store + DEMO, "comercio": commercial,
            "estado": "aprobada" if approved else "pendiente", "activo": approved,
            "motivoRechazo": "", "fechaSolicitud": now,
        }
        if not approved:
            continue
        plan[f"vendedores/{uid}"]["fechaRevision"] = now
        shop = store_id(slot)
        plan[f"comercios/{shop}"] = {**commercial, "propietarioId": uid, "activo": True,
                                    "calificacionPromedio": 0, "fechaCreacion": now}
        for index, (name, unit, price) in enumerate(catalog_for(slot, spec), start=1):
            stock = product_stock(slot, index)
            plan[f"productos/{product_id(slot, index)}"] = {
                **mark, "nombre": f"{name} · {unit}", "unidadVenta": unit,
                "descripcion": f"{name} en presentación de {unit}. Oferta ficticia de {store} en {city}.",
                "precio": price, "stock": stock, "disponible": stock > 0, "categoriaId": ids[category],
                "comercioId": shop, "vendedorId": uid, "imagenUrl": "",
                "fechaCreacion": now, "fechaActualizacion": now,
            }
    return plan


def simulate_documents(ids, additions):
    dummy = {"lot": "simulacion", "accounts": [
        {"uid": f"slot-{slot:02d}", "email": "simulacion@example.test"}
        for slot in range(1, len(APPROVED) + len(PENDING) + 1)
    ]}
    plan = documents(dummy, ids, additions)
    counts = Counter(path.split("/")[0] for path in plan)
    if counts != Counter(usuarios=25, vendedores=25, comercios=22, productos=198, categorias=len(additions)):
        raise DemoError("La simulación no coincide con las cantidades previstas.")
    places = {(spec[1], spec[2]) for spec in APPROVED + PENDING}
    if len(places) != 25 or {spec[0] for spec in APPROVED} != MUNICIPALITIES.keys():
        raise DemoError("La distribución geográfica no coincide con el plan.")
    for path, item in plan.items():
        if path.startswith("comercios/"):
            uid = item["propietarioId"]
            if plan[f"vendedores/{uid}"]["estado"] != "aprobada" or not plan[f"usuarios/{uid}"]["activo"]:
                raise DemoError(f"El comercio {path} no está vinculado a un vendedor activo.")
        if path.startswith("productos/"):
            shop = plan[f"comercios/{item['comercioId']}"]
            if (item["categoriaId"] != shop["categoriaId"] or item["vendedorId"] != shop["propietarioId"]
                    or item["disponible"] != (item["stock"] > 0) or item["precio"] <= 0):
                raise DemoError(f"El producto {path} incumple su modelo de inventario o sus relaciones.")
    print(f"Relaciones verificadas. Productos visibles previstos: {sum(
        item['disponible'] for path, item in plan.items() if path.startswith('productos/')
    )}.")


def snapshots(db, paths):
    if not paths:
        return {}
    return {row.reference.path: row for row in db.get_all(
        [db.document(path) for path in paths], timeout=TIMEOUT) if row.exists}


def create_time(row):
    return row.create_time.rfc3339()


def verify_ownership(rows, manifest):
    for path, row in rows.items():
        original = manifest["documents"].get(path)
        if row.to_dict().get(MARK) != manifest["lot"] or (original and original != create_time(row)):
            raise DemoError(f"La ruta {path} pertenece a otro documento.")


def reserved_paths(additions):
    return ([f"categorias/{key}" for key in additions] +
            [f"comercios/{store_id(slot)}" for slot in range(1, len(APPROVED) + 1)] +
            [f"productos/{product_id(slot, index)}" for slot in range(1, len(APPROVED) + 1)
             for index in range(1, 10)])


def apply_demo(db, firebase, manifest, ids, additions, expected):
    code = approval_code(ids, additions)
    if expected != code or (manifest and manifest["code"] != code):
        raise DemoError("El plan cambió. Ejecuta la simulación y verifica su nuevo código.")
    if not manifest:
        occupied = snapshots(db, reserved_paths(additions))
        if occupied:
            raise DemoError(f"Hay rutas ya ocupadas: {', '.join(sorted(occupied))}.")
        manifest = new_manifest(db, code)
        found = auth.get_users([auth.EmailIdentifier(account["email"]) for account in manifest["accounts"]],
                               app=firebase)
        if found.users:
            raise DemoError("Una dirección aleatoria ya existe en Authentication.")
        save_manifest(manifest)
    create_accounts(manifest, firebase)
    latest_ids, latest_categories, _ = categories(db, manifest["lot"])
    if (latest_ids, latest_categories) != (ids, additions):
        raise DemoError("El catálogo cambió antes de escribir. El manifiesto conserva las cuentas para recuperarlas.")
    plan = documents(manifest, ids, additions)
    if manifest["documents"] and set(manifest["documents"]) != set(plan):
        raise DemoError("Las rutas calculadas difieren del manifiesto.")
    existing = snapshots(db, plan)
    verify_ownership(existing, manifest)
    if existing and len(existing) != len(plan):
        raise DemoError("El lote tiene documentos ausentes. No se recrean documentos sobre una carga parcial.")
    if not existing:
        if manifest["documents"] and any(manifest["documents"].values()):
            raise DemoError("El lote confirmado desapareció. No se recrea automáticamente.")
        manifest["documents"] = dict.fromkeys(plan)
        save_manifest(manifest)
        batch = db.batch()
        for path, data in plan.items():
            batch.create(db.document(path), data)
        batch.commit(timeout=TIMEOUT, retry=None)
        existing = snapshots(db, plan)
    verify_ownership(existing, manifest)
    if set(existing) != set(plan):
        raise DemoError("No se pudo confirmar el lote después de escribir.")
    manifest["documents"] = {path: create_time(row) for path, row in existing.items()}
    save_manifest(manifest)
    verify_demo(db, firebase, manifest)


def verify_demo(db, firebase, manifest):
    if not manifest or not manifest["documents"] or not all(manifest["documents"].values()):
        raise DemoError("Falta un manifiesto de carga confirmada.")
    rows = snapshots(db, manifest["documents"])
    verify_ownership(rows, manifest)
    if rows.keys() != manifest["documents"].keys():
        raise DemoError("Faltan documentos del manifiesto en Firestore.")
    accounts = [auth_record(account, firebase) for account in manifest["accounts"]]
    if not all(accounts):
        raise DemoError("Faltan cuentas del manifiesto en Authentication.")
    print(f"Authentication verificado: {len(accounts)} cuentas. Firestore verificado: "
          + ", ".join(f"{name}={count}" for name, count in sorted(
              Counter(path.split("/")[0] for path in rows).items())))
    print(f"Manifiesto local: {MANIFEST}")
    return rows


def verify_public_api(api, project, rows):
    api = api.rstrip("/")
    config = requests.get(api + "/api/config", timeout=TIMEOUT)
    config.raise_for_status()
    if config.json()["firebase"]["projectId"] != project or config.json()["authEmulator"]:
        raise DemoError("La API indicada usa otro proyecto o un emulador.")
    stores = requests.get(api + "/api/comercios", params={"q": "prueba BITALL"}, timeout=TIMEOUT)
    products = requests.get(api + "/api/productos", params={"q": "prueba BITALL"}, timeout=TIMEOUT)
    stores.raise_for_status()
    products.raise_for_status()
    actual_stores = {item["id"]: item for item in stores.json()["items"]}
    actual_products = {item["id"] for item in products.json()["items"]}
    expected_stores = [row for row in rows.values() if row.reference.parent.id == "comercios"]
    expected_products = {row.id for row in rows.values()
                         if row.reference.parent.id == "productos" and row.to_dict()["disponible"]}
    for row in expected_stores:
        point = row.to_dict()["ubicacion"]
        if actual_stores.get(row.id, {}).get("ubicacion") != {"lat": point.latitude, "lng": point.longitude}:
            raise DemoError(f"La API omite el comercio o su punto de mapa: {row.id}.")
    if not expected_products <= actual_products:
        raise DemoError("La API omite productos disponibles del manifiesto.")
    print(f"API REST: {len(expected_stores)} comercios con coordenadas y {len(expected_products)} productos disponibles.")


def related_records(db, owned, accounts):
    ids = {
        "comercio": {row.id for row in owned.values() if row.reference.parent.id == "comercios"},
        "producto": {row.id for row in owned.values() if row.reference.parent.id == "productos"},
        "persona": {row.uid for row in accounts if row},
        "categoria": {row.id for row in owned.values() if row.reference.parent.id == "categorias"},
    }
    protected_categories, references = set(), []
    for collection in ("productos", "comercios", "vendedores", "usuarios", "mensajes", "pedidos",
                       "carritos", "favoritos", "resenas", "notificaciones", "promociones"):
        for row in db.collection(collection).stream(timeout=TIMEOUT):
            if row.reference.path in owned:
                continue
            values = row.to_dict()
            shop = values.get("comercio")
            for category in (values.get("categoriaId"), values.get("categoria"),
                             shop.get("categoriaId") if isinstance(shop, dict) else None):
                if isinstance(category, str) and category in ids["categoria"]:
                    protected_categories.add(f"categorias/{category}")
            details = [values, *(item for item in (values.get("items") or []) if isinstance(item, dict))]
            if (any(values.get(key) in ids["persona"] for key in
                    ("propietarioId", "vendedorId", "usuarioId", "compradorId", "revisadoPor"))
                    or any(item.get("comercioId") in ids["comercio"] or item.get("productoId") in ids["producto"]
                           for item in details)
                    or values.get("referenciaId") in ids["comercio"] | ids["producto"]):
                references.append(row.reference.path)
    return protected_categories, references


def clear_demo(db, firebase, manifest, dry_run):
    if not manifest:
        raise DemoError("No existe el manifiesto del lote de vendedores.")
    accounts = [auth_record(account, firebase) for account in manifest["accounts"]]
    owned = snapshots(db, manifest["documents"])
    verify_ownership(owned, manifest)
    # La aprobación desde el panel crea un comercio nuevo con el marcador de la solicitud.
    uids = {account.uid for account in accounts if account}
    for row in db.collection("comercios").where(filter=FieldFilter(
        MARK, "==", manifest["lot"]
    )).stream(timeout=TIMEOUT):
        if row.to_dict().get("propietarioId") in uids:
            owned[row.reference.path] = row
    retained, references = related_records(db, owned, accounts)
    if references:
        raise DemoError("Existen documentos ajenos al lote que dependen de sus datos: " + ", ".join(references[:8]))
    deletions = {path: row for path, row in owned.items() if path not in retained}
    print(f"Por eliminar: {len(deletions)} documentos y {sum(account is not None for account in accounts)} cuentas.")
    if retained:
        print("Categorías conservadas porque otras fichas las usan: " + ", ".join(sorted(retained)))
    if dry_run:
        return
    batch = db.batch()
    for path, row in deletions.items():
        batch.delete(db.document(path), option=db.write_option(last_update_time=row.update_time))
    if deletions:
        batch.commit(timeout=TIMEOUT, retry=None)
    for record, account in zip(accounts, manifest["accounts"], strict=True):
        if record and auth_record(account, firebase):
            auth.delete_user(record.uid, app=firebase)
    MANIFEST.unlink()
    print("Limpieza completada. Se retiró el manifiesto local.")


def manifest_lock():
    from seed_database import manifest_lock as lock
    return lock(MANIFEST.with_suffix(".lock"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--verify", action="store_true")
    parser.add_argument("--clear", action="store_true")
    parser.add_argument("--project", required=True)
    parser.add_argument("--expect")
    parser.add_argument("--api", help="URL de la API Flask para comprobar el catálogo con --verify.")
    args = parser.parse_args()
    if (args.clear and args.verify) or (args.apply and not args.clear and not args.expect):
        parser.error("La carga necesita el código de --expect. La limpieza admite --dry-run o --apply.")
    try:
        firebase = firebase_app()
        if (os.getenv("FIREBASE_AUTH_EMULATOR_HOST") or os.getenv("FIRESTORE_EMULATOR_HOST")
                or firebase.project_id != args.project):
            raise DemoError("Este script requiere el proyecto real indicado y ambos emuladores desactivados.")
        db = database()
        with manifest_lock() if args.apply else nullcontext():
            manifest = read_manifest(db)
            if args.clear:
                clear_demo(db, firebase, manifest, args.dry_run)
            elif args.verify:
                rows = verify_demo(db, firebase, manifest)
                if args.api:
                    verify_public_api(args.api, db.project, rows)
            else:
                ids, additions, existing = categories(db, manifest and manifest["lot"])
                if args.dry_run:
                    collisions = snapshots(db, reserved_paths(additions)) if not manifest else {}
                    if collisions:
                        raise DemoError("Hay rutas reservadas ocupadas: " + ", ".join(sorted(collisions)))
                    simulate_documents(ids, additions)
                    validate_geography()
                    print_plan(db, firebase, ids, additions, existing)
                    print("Simulación de solo lectura. Escrituras en Firebase: 0.")
                else:
                    apply_demo(db, firebase, manifest, ids, additions, args.expect)
    except (DemoError, firebase_errors.FirebaseError, GoogleAPIError, GoogleAuthError,
            requests.RequestException, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
