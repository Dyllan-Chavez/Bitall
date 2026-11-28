from decimal import Decimal
from hashlib import sha256

from flask import Blueprint, g, jsonify, request
from google.cloud import firestore

from config import database
from .catalog import category_id, operating_store, product_category, store_view, visible_product
from .security import own_store, require_access, seller_allowed
from .store import collection, query, read, ref, rows, select, serial
from .validation import ApiError, choice, doc_id, number, payload, string

shopping = Blueprint("shopping", __name__)
MAX_CART_ITEMS = 30
MAX_QUANTITY = 99
ORDER_STATES = {
    "pendiente": ("confirmado", "cancelado"),
    "confirmado": ("en_preparacion", "cancelado"),
    "en_preparacion": ("listo", "cancelado"),
    "listo": ("entregado", "cancelado"),
}


def dated(items):
    return sorted(items, key=lambda item: str(item.get("fechaCreacion") or ""), reverse=True)


def stable_id(*parts):
    return sha256("\0".join(parts).encode()).hexdigest()


def cart_record(transaction=None):
    reference = ref("carritos", g.uid)
    cart = read(reference, transaction)
    if cart:
        if cart.get("usuarioId") != g.uid:
            raise ApiError("El carrito requiere revisión.", 409)
        return reference, cart
    legacy = rows(query("carritos", usuarioId=g.uid).limit(2), transaction)
    if len(legacy) > 1:
        raise ApiError("Hay varios carritos en tu cuenta. Contacta a soporte.", 409)
    if legacy:
        return ref("carritos", legacy[0]["id"]), legacy[0]
    return reference, {"id": g.uid, "usuarioId": g.uid, "items": []}


def cart_response(cart):
    items = []
    for item in cart.get("items", []):
        product = read(ref("productos", item["productoId"]))
        live = visible_product(product)
        store = read(ref("comercios", item["comercioId"])) if live else None
        items.append({**item, "producto": product_category(product) if live else None,
                      "comercio": store_view(store) if store else None})
    return {**cart, "items": items}


@shopping.get("/carrito")
@require_access()
def get_cart():
    _, cart = cart_record()
    return jsonify(serial(cart_response(cart)))


@shopping.put("/carrito/items/<id>")
@shopping.delete("/carrito/items/<id>")
@require_access()
def cart_item(id):
    product_ref = ref("productos", id)
    quantity = None
    if request.method == "PUT":
        quantity = number(payload(("cantidad",)).get("cantidad"), "cantidad", 1, MAX_QUANTITY, integer=True)

    @firestore.transactional
    def save(transaction):
        cart_ref, cart = cart_record(transaction)
        items = [item for item in cart.get("items", []) if item["productoId"] != id]
        if quantity is not None:
            product = read(product_ref, transaction)
            if not visible_product(product, transaction) or quantity > product.get("stock", 0):
                raise ApiError("El producto no tiene inventario suficiente o ya no está disponible.", 409)
            if len(items) >= MAX_CART_ITEMS:
                raise ApiError("El carrito admite hasta 30 productos diferentes.", 409)
            items.append({"productoId": id, "comercioId": product["comercioId"], "cantidad": quantity})
        transaction.set(cart_ref, {"usuarioId": g.uid, "items": items,
                                   "fechaActualizacion": firestore.SERVER_TIMESTAMP}, merge=True)

    save(database().transaction())
    return "", 204


@shopping.get("/pedidos")
@require_access()
def orders():
    return jsonify(items=serial(dated(rows(query("pedidos", compradorId=g.uid)))))


@shopping.get("/vendedor/pedidos")
@require_access("seller")
def seller_orders():
    stores = rows(query("comercios", propietarioId=g.uid))
    orders = [order for store in stores for order in rows(query("pedidos", comercioId=store["id"]))]
    return jsonify(items=serial(dated(orders)))


@shopping.post("/pedidos")
@require_access()
def checkout():
    data = payload(("comercioId", "metodoEntrega", "direccionEntrega", "observaciones", "claveSolicitud"))
    store_id = doc_id(data.get("comercioId"))
    method = choice(data.get("metodoEntrega"), "entrega", ("domicilio", "recogida"))
    address = string(data.get("direccionEntrega"), "dirección de entrega", 5, 220) if method == "domicilio" else ""
    notes = string(data.get("observaciones", ""), "observaciones", 0, 400)
    key = string(data.get("claveSolicitud"), "identificador de solicitud", 16, 80)
    order_ref = ref("pedidos", stable_id(g.uid, key))
    notification_ref = collection("notificaciones").document()

    @firestore.transactional
    def place(transaction):
        previous = read(order_ref, transaction)
        if previous:
            if (previous["comercioId"], previous["metodoEntrega"], previous["direccionEntrega"],
                    previous["observaciones"]) != (store_id, method, address, notes):
                raise ApiError("Este identificador ya se usó para otro pedido.", 409)
            return False
        cart_ref, cart = cart_record(transaction)
        items = [item for item in cart["items"] if item["comercioId"] == store_id]
        if not 0 < len(items) <= MAX_CART_ITEMS:
            raise ApiError("Tu carrito no contiene productos de este comercio.", 409)
        store = read(ref("comercios", store_id), transaction)
        if not operating_store(store, transaction):
            raise ApiError("Este comercio ya no está disponible.", 409)
        product_ids = [item["productoId"] for item in items]
        if len(set(product_ids)) != len(product_ids):
            raise ApiError("Hay productos duplicados en este carrito. Ajusta las cantidades.", 409)
        products = []
        details = []
        categories = {}
        total = Decimal(0)
        for item in items:
            product_ref = ref("productos", item["productoId"])
            product = read(product_ref, transaction)
            quantity = number(item["cantidad"], "cantidad", 1, MAX_QUANTITY, integer=True)
            if (not product or product.get("disponible") is not True or product["comercioId"] != store_id
                    or product.get("stock", 0) < quantity):
                raise ApiError("Algunos productos ya no están disponibles en la cantidad solicitada.", 409)
            category = category_id(product)
            if category and category not in categories:
                categories[category] = read(ref("categorias", category), transaction)
            if (categories.get(category) or {}).get("activa") is not True:
                raise ApiError("Algunos productos ya no están disponibles en el catálogo.", 409)
            price = Decimal(str(number(product.get("precio"), "precio", 0, 1_000_000_000)))
            subtotal = price * quantity
            total += subtotal
            details.append({"productoId": product["id"], "cantidad": quantity, "nombre": product["nombre"],
                            "precioUnitario": float(price), "subtotal": float(subtotal)})
            products.append((product_ref, product["stock"] - quantity))
        for product_ref, stock in products:
            transaction.update(product_ref, {"stock": stock})
        transaction.create(order_ref, {"compradorId": g.uid, "comercioId": store_id, "estado": "pendiente",
                                       "fechaCreacion": firestore.SERVER_TIMESTAMP, "items": details,
                                       "total": float(total), "metodoEntrega": method, "direccionEntrega": address,
                                       "observaciones": notes, "stockDescontado": True})
        transaction.update(cart_ref, {"items": [item for item in cart["items"] if item["comercioId"] != store_id],
                                      "fechaActualizacion": firestore.SERVER_TIMESTAMP})
        transaction.create(notification_ref, {"usuarioId": g.uid, "referenciaId": order_ref.id, "tipo": "pedido",
                                              "titulo": "Pedido recibido", "mensaje": "Tu pedido fue registrado.",
                                              "leida": False, "fechaCreacion": firestore.SERVER_TIMESTAMP})
        return True

    created = place(database().transaction())
    return jsonify(serial(read(order_ref))), 201 if created else 200


def update_order(id, scope):
    reference = ref("pedidos", id)
    target = choice(payload(("estado",)).get("estado"), "estado", (
        "confirmado", "en_preparacion", "listo", "entregado", "cancelado"))
    notice = collection("notificaciones").document()

    @firestore.transactional
    def move(transaction):
        order = read(reference, transaction, required=True)
        current = order.get("estado")
        if scope == "buyer" and order["compradorId"] != g.uid:
            raise ApiError("Este pedido no pertenece a tu cuenta.", 403, "sin_permiso")
        if scope == "seller":
            store = read(ref("comercios", order["comercioId"]), transaction, required=True)
            own_store(store)
            if not seller_allowed(read(ref("vendedores", g.uid), transaction)):
                raise ApiError("Tu cuenta no tiene autorización para vender.", 403, "sin_permiso")
        if scope == "buyer" and target != "cancelado":
            raise ApiError("El comprador puede solicitar la cancelación del pedido.", 403, "sin_permiso")
        if target == current:
            return
        if target not in ORDER_STATES.get(current, ()) or (scope == "buyer" and current != "pendiente"):
            raise ApiError("No se puede aplicar ese cambio al estado actual del pedido.", 409)
        update = {"estado": target}
        if target == "cancelado" and order.get("stockDescontado") is True:
            updates = []
            for item in order.get("items", []):
                product_ref = ref("productos", item["productoId"])
                product = read(product_ref, transaction)
                if product and product.get("comercioId") == order["comercioId"]:
                    updates.append((product_ref, item["cantidad"]))
            for product_ref, quantity in updates:
                transaction.update(product_ref, {"stock": firestore.Increment(quantity)})
            update["stockDescontado"] = False
        transaction.update(reference, update)
        transaction.create(notice, {"usuarioId": order["compradorId"], "referenciaId": id, "tipo": "pedido",
                                    "titulo": "Pedido actualizado", "mensaje": f"Estado: {target.replace('_', ' ')}.",
                                    "leida": False, "fechaCreacion": firestore.SERVER_TIMESTAMP})

    move(database().transaction())
    return jsonify(serial(read(reference)))


@shopping.patch("/pedidos/<id>")
@require_access()
def buyer_update_order(id):
    return update_order(id, "buyer")


@shopping.patch("/vendedor/pedidos/<id>")
@require_access("seller")
def seller_update_order(id):
    return update_order(id, "seller")


@shopping.patch("/admin/pedidos/<id>")
@require_access("admin")
def admin_update_order(id):
    return update_order(id, "admin")


@shopping.get("/favoritos")
@require_access()
def favorites():
    results = []
    for item in dated(rows(query("favoritos", usuarioId=g.uid))):
        target = favorite_target(item.get("tipo"), item.get("referenciaId"))
        results.append({**item, "referencia": target})
    return jsonify(items=serial(results))


def favorite_target(kind, id, transaction=None):
    if kind == "producto":
        product = read(ref("productos", id), transaction)
        return product_category(product) if visible_product(product, transaction) else None
    if kind == "comercio":
        store = read(ref("comercios", id), transaction)
        return store_view(store) if operating_store(store, transaction) else None
    return None


@shopping.post("/favoritos")
@require_access()
def add_favorite():
    data = payload(("tipo", "referenciaId"))
    kind = choice(data.get("tipo"), "tipo", ("producto", "comercio"))
    id = doc_id(data.get("referenciaId"))
    reference = ref("favoritos", stable_id(g.uid, kind, id))

    @firestore.transactional
    def save(transaction):
        existing = rows(query("favoritos", usuarioId=g.uid), transaction)
        for favorite in existing:
            if favorite.get("tipo") == kind and favorite.get("referenciaId") == id:
                return favorite, False
        if not favorite_target(kind, id, transaction):
            raise ApiError("El elemento ya no está disponible.", 404)
        transaction.create(reference, {"usuarioId": g.uid, "tipo": kind, "referenciaId": id,
                                       "fechaCreacion": firestore.SERVER_TIMESTAMP})
        return None, True

    item, created = save(database().transaction())
    return jsonify(serial(item or read(reference))), 201 if created else 200


@shopping.delete("/favoritos/<id>")
@require_access()
def remove_favorite(id):
    reference = ref("favoritos", id)
    item = read(reference, required=True)
    if item.get("usuarioId") != g.uid:
        raise ApiError("Este favorito no pertenece a tu cuenta.", 403, "sin_permiso")
    reference.delete(timeout=12)
    return "", 204


@shopping.get("/resenas/me")
@require_access()
def own_reviews():
    return jsonify(items=serial(dated(rows(query("resenas", usuarioId=g.uid)))))


@shopping.post("/resenas")
@require_access()
def add_review():
    data = payload(("pedidoId", "calificacion", "comentario"))
    order_ref = ref("pedidos", data.get("pedidoId"))
    rating = float(number(data.get("calificacion"), "calificación", 1, 5))
    comment = string(data.get("comentario"), "comentario", 2, 1000)
    reference = ref("resenas", stable_id(g.uid, order_ref.id))

    @firestore.transactional
    def save(transaction):
        order = read(order_ref, transaction, required=True)
        if order["compradorId"] != g.uid:
            raise ApiError("Este pedido no pertenece a tu cuenta.", 403, "sin_permiso")
        if order["estado"] != "entregado":
            raise ApiError("Puedes reseñar el comercio después de recibir el pedido.", 409)
        if rows(query("resenas", pedidoId=order_ref.id).limit(1), transaction):
            raise ApiError("Este pedido ya tiene una reseña.", 409)
        transaction.create(reference, {"pedidoId": order_ref.id, "usuarioId": g.uid,
                                       "comercioId": order["comercioId"], "calificacion": rating,
                                       "comentario": comment, "visible": True,
                                       "fechaCreacion": firestore.SERVER_TIMESTAMP})

    save(database().transaction())
    return jsonify(serial(read(reference))), 201


@shopping.get("/notificaciones")
@require_access()
def notifications():
    return jsonify(items=serial(dated(rows(query("notificaciones", usuarioId=g.uid)))))


@shopping.patch("/notificaciones/<id>")
@require_access()
def mark_notification(id):
    payload(())
    reference = ref("notificaciones", id)
    if read(reference, required=True).get("usuarioId") != g.uid:
        raise ApiError("Esta notificación no pertenece a tu cuenta.", 403, "sin_permiso")
    reference.update({"leida": True}, timeout=12)
    return "", 204


def thread(store_id, buyer_id, transaction=None):
    messages = rows(query("mensajes", comercioId=store_id), transaction)
    return [message for message in messages if message.get("compradorId") == buyer_id]


def chat_access(store, buyer):
    if buyer != g.uid:
        own_store(store)
        if not seller_allowed(read(ref("vendedores", g.uid))):
            raise ApiError("Tu cuenta no tiene autorización para operar este chat.", 403, "sin_permiso")


@shopping.get("/mensajes")
@require_access()
def messages():
    store_id = request.args.get("comercioId")
    if store_id is not None:
        store = read(ref("comercios", store_id), required=True)
        buyer = doc_id(request.args.get("compradorId", g.uid))
        chat_access(store, buyer)
        return jsonify(items=serial(list(reversed(dated(thread(store_id, buyer))))))

    data = rows(query("mensajes", compradorId=g.uid))
    if seller_allowed(read(ref("vendedores", g.uid))):
        for store in rows(query("comercios", propietarioId=g.uid)):
            data.extend(rows(query("mensajes", comercioId=store["id"])))
    conversations = {}
    for message in dated(data):
        store_id, buyer = message["comercioId"], message["compradorId"]
        key = (store_id, buyer)
        if key in conversations:
            continue
        store = read(ref("comercios", store_id)) or {}
        peer = store.get("nombre") if buyer == g.uid else (read(ref("usuarios", buyer)) or {}).get("nombre")
        conversations[key] = {"comercioId": store_id, "compradorId": buyer,
                              "nombre": peer or "Conversación", "ultimo": message["texto"]}
    return jsonify(items=list(conversations.values()))


@shopping.post("/mensajes")
@require_access()
def send_message():
    data = payload(("comercioId", "compradorId", "texto"))
    store_id = doc_id(data.get("comercioId"))
    buyer = doc_id(data.get("compradorId", g.uid))
    message = string(data.get("texto"), "mensaje", 1, 1000)
    store = read(ref("comercios", store_id), required=True)
    chat_access(store, buyer)
    if not operating_store(store):
        raise ApiError("Este comercio no está disponible para recibir mensajes.", 409)
    if buyer != g.uid and not thread(store_id, buyer):
        raise ApiError("El comprador debe iniciar la conversación.", 403, "sin_permiso")
    reference = collection("mensajes").document()
    reference.create({"comercioId": store_id, "compradorId": buyer, "remitenteId": g.uid,
                      "texto": message, "fechaCreacion": firestore.SERVER_TIMESTAMP}, timeout=12)
    return jsonify(serial(read(reference))), 201
