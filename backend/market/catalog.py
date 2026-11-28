from datetime import datetime, timezone
from functools import lru_cache
from unicodedata import normalize

from flask import Blueprint, jsonify, request
from google.cloud.firestore import GeoPoint

from .security import seller_allowed
from .store import collection, query, read, ref, rows, select, serial
from .validation import ApiError, doc_id, string

catalog = Blueprint("catalog", __name__)
PUBLIC_STORE = "id nombre categoria descripcion ciudad direccion telefono calificacionPromedio"
PUBLIC_PRODUCT = "id nombre comercioId categoriaId descripcion imagenUrl imagenFuente precio stock disponible"
PUBLIC_CATEGORY = "id nombre descripcion icono orden activa grupo"


def normalized(text):
    return "".join(char for char in normalize("NFKD", str(text).casefold()) if not 0x300 <= ord(char) <= 0x36f)


def category_id(product):
    return product.get("categoriaId") or product.get("categoria")


def product_category(product):
    return select({**product, "categoriaId": category_id(product)}, PUBLIC_PRODUCT)


def store_view(store):
    point = store.get("ubicacion", store.get("Ubicacion"))
    result = select(store, PUBLIC_STORE)
    if isinstance(point, GeoPoint) and (point.latitude != 0 or point.longitude != 0):
        result["ubicacion"] = point
    return result


def operating_store(store, transaction=None):
    if not store or store.get("activo") is not True or not store.get("propietarioId"):
        return False
    uid = store["propietarioId"]
    return seller_allowed(read(ref("vendedores", uid), transaction)) and (
        read(ref("usuarios", uid), transaction) or {}).get("activo") is True


def visible_product(product, transaction=None):
    if not product or product.get("disponible") is not True:
        return False
    category = read(ref("categorias", category_id(product)), transaction) if category_id(product) else None
    if not category or category.get("activa") is not True or not product.get("comercioId"):
        return False
    return operating_store(read(ref("comercios", product["comercioId"]), transaction), transaction)


def public_stores():
    @lru_cache
    def authorized(uid):
        return seller_allowed(read(ref("vendedores", uid))) and (read(ref("usuarios", uid)) or {}).get("activo") is True

    return [
        store for store in rows(query("comercios", activo=True))
        if store.get("propietarioId") and authorized(store["propietarioId"])
    ]


def active_categories():
    return sorted(rows(query("categorias", activa=True)), key=lambda row: (row.get("orden", 0), row.get("nombre", "")))


def visible_products(stores, categories, source):
    return [product for product in rows(source)
            if product.get("disponible") is True and product.get("comercioId") in stores
            and category_id(product) in categories]


def public_store(id):
    store = read(ref("comercios", id))
    if not operating_store(store):
        raise ApiError("Este comercio no está disponible.", 404, "no_encontrado")
    return store


@catalog.get("/categorias")
def categories():
    return jsonify(items=[select(category, PUBLIC_CATEGORY) for category in active_categories()])


@catalog.get("/comercios")
def stores():
    search = normalized(string(request.args.get("q", ""), "búsqueda", 0, 100))
    return jsonify(items=serial([
        store_view(store) for store in public_stores()
        if search in normalized(" ".join(store.get(key, "") for key in ("nombre", "ciudad", "categoria")))
    ]))


@catalog.get("/comercios/<id>")
def store(id):
    return jsonify(serial(store_view(public_store(id))))


@catalog.get("/productos")
def products():
    search = normalized(string(request.args.get("q", ""), "búsqueda", 0, 100))
    category_filter = request.args.get("categoriaId")
    store_filter = request.args.get("comercioId")
    stores = {store["id"]: store for store in public_stores()}
    categories = {item["id"]: item for item in active_categories()}
    source = query("productos", comercioId=doc_id(store_filter)) if store_filter else query("productos", disponible=True)
    if category_filter:
        doc_id(category_filter)
    result = []
    for product in visible_products(stores, categories, source):
        category = category_id(product)
        if category_filter and category != category_filter:
            continue
        store = stores[product["comercioId"]]
        searchable = " ".join((product.get("nombre", ""), store.get("nombre", ""), categories[category].get("nombre", "")))
        if search in normalized(searchable):
            result.append(product_category(product))
    return jsonify(items=result)


@catalog.get("/productos/<id>")
def product(id):
    data = read(ref("productos", id))
    if not visible_product(data):
        raise ApiError("Este producto no está disponible.", 404, "no_encontrado")
    return jsonify(product_category(data))


@catalog.get("/comercios/<id>/resenas")
def reviews(id):
    public_store(id)
    reviews = rows(query("resenas", comercioId=id))
    return jsonify(items=serial([
        select(review, "id calificacion comentario fechaCreacion") for review in reviews if review.get("visible") is True
    ]))


@catalog.get("/promociones")
def promotions():
    now = datetime.now(timezone.utc)
    stores = {item["id"] for item in public_stores()}
    categories = {item["id"] for item in active_categories()}
    products = {item["id"]: item for item in visible_products(stores, categories, collection("productos"))}
    active = []
    for item in rows(query("promociones", activa=True)):
        product = products.get(item.get("productoId"))
        start, end = item.get("fechaInicio"), item.get("fechaFin")
        if product and product["comercioId"] == item.get("comercioId") and start and end and start <= now <= end:
            active.append(item)
    return jsonify(items=serial(active))
