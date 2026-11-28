import re
from threading import Lock

from firebase_admin import auth
from flask import Blueprint, g, jsonify
from google.cloud import firestore

from config import ROOT, database, firebase_app
from .accounts import PROFILE_FIELDS, STORE_FIELDS, store_fields
from .catalog import category_id, product_category, store_view
from .security import own_store, require_access, seller_allowed
from .store import collection, query, read, ref, rows, select, serial
from .validation import ApiError, boolean, choice, doc_id, name, number, payload, string, url

management = Blueprint("management", __name__)
ADMIN_RESOURCES = ("usuarios", "vendedores", "comercios", "productos", "categorias", "pedidos", "resenas")
PRODUCT_FIELDS = ("nombre", "descripcion", "precio", "stock", "categoriaId", "comercioId", "imagenUrl", "disponible")
CATEGORY_FIELDS = ("nombre", "descripcion", "icono", "orden", "activa", "grupo")
CATEGORY_GROUPS = ("", "comida", "bebidas", "postres", "artesanias", "otros")
account_state_lock = Lock()


def safe_row(resource, row):
    if resource == "usuarios":
        return select(row, PROFILE_FIELDS)
    if resource == "productos":
        return {**row, **product_category(row)}
    if resource == "comercios":
        return {**row, "ubicacion": store_view(row).get("ubicacion")}
    return row


def resource_ref(resource, id):
    if resource not in ADMIN_RESOURCES:
        raise ApiError("Recurso no encontrado.", 404, "no_encontrado")
    return ref(resource, id)


def seller_write(transaction):
    user = read(ref("usuarios", g.uid), transaction)
    seller = read(ref("vendedores", g.uid), transaction)
    if not user or user.get("activo") is not True or not seller_allowed(seller):
        raise ApiError("Tu cuenta no tiene autorización para vender.", 403, "sin_permiso")


def product_image_url(value):
    value = string(value, "imagen", 0, 1500)
    if re.fullmatch(r"/assets/images/categorias/[a-z0-9-]+\.jpg", value):
        if (ROOT / value.lstrip("/")).is_file():
            return value
        raise ApiError("La imagen del catálogo no existe.")
    return url(value, "imagen")


def product_fields(data, existing=None):
    validators = {
        "nombre": lambda value: name(value, "nombre del producto"),
        "descripcion": lambda value: string(value, "descripción", 0, 1000),
        "precio": lambda value: float(number(value, "precio", 0, 1_000_000_000)),
        "stock": lambda value: number(value, "stock", 0, 1_000_000, integer=True),
        "categoriaId": doc_id,
        "comercioId": doc_id,
        "imagenUrl": product_image_url,
        "disponible": lambda value: boolean(value, "disponibilidad"),
    }
    if existing is None:
        data = {"descripcion": "", "imagenUrl": "", "disponible": True, **data}
        if any(field not in data for field in PRODUCT_FIELDS):
            raise ApiError("Completa todos los campos obligatorios del producto.")
    return {field: validators[field](value) for field, value in data.items()}


def mutate_product(reference, data, create=False, seller=False):
    @firestore.transactional
    def save(transaction):
        if seller:
            seller_write(transaction)
        previous = {} if create else read(reference, transaction, required=True)
        update = product_fields(data, None if create else previous)
        if "imagenUrl" in update and update["imagenUrl"] != previous.get("imagenUrl") and previous.get("imagenFuente"):
            update["imagenFuente"] = firestore.DELETE_FIELD
        store_id = update.get("comercioId", previous.get("comercioId"))
        if not store_id:
            raise ApiError("El producto requiere un comercio válido.", 409)
        store = read(ref("comercios", store_id), transaction, required=True)
        if seller:
            own_store(store)
        if not create and "comercioId" in update and store_id != previous.get("comercioId"):
            raise ApiError("El comercio de un producto existente se conserva para mantener sus pedidos.", 409)
        if create or "categoriaId" in update or update.get("disponible") is True:
            category = update.get("categoriaId", category_id(previous))
            if not category or not read(ref("categorias", category), transaction):
                raise ApiError("Selecciona una categoría existente.", 400)
        if seller and (create or update.get("disponible") is True):
            own_store(store, active=True)
        if create:
            transaction.create(reference, {**update, "fechaCreacion": firestore.SERVER_TIMESTAMP})
        else:
            transaction.update(reference, update)

    save(database().transaction())
    return jsonify(serial(safe_row("productos", read(reference)))), 201 if create else 200


def category_fields(data, create=False):
    validators = {
        "nombre": lambda value: name(value, "nombre de la categoría"),
        "descripcion": lambda value: string(value, "descripción", 0, 500),
        "icono": lambda value: string(value, "icono", 0, 80),
        "orden": lambda value: number(value, "orden", 0, 10000, integer=True),
        "activa": lambda value: boolean(value, "estado de la categoría"),
        "grupo": lambda value: choice(value, "grupo del mapa", CATEGORY_GROUPS),
    }
    if create:
        data = {"descripcion": "", "icono": "", "orden": 0, "activa": True, **data}
        if "nombre" not in data:
            raise ApiError("Introduce el nombre de la categoría.")
    return {key: validators[key](value) for key, value in data.items()}


def update_account(reference, id, active):
    if id == g.uid:
        raise ApiError("Tu propia cuenta no se puede activar ni desactivar desde este panel.", 409)
    with account_state_lock:
        app = firebase_app()
        try:
            auth.get_user(id, app=app)
        except auth.UserNotFoundError as error:
            raise ApiError("Este perfil de Firestore no está vinculado a Firebase Authentication.", 409,
                           "usuario_sin_auth") from error
        if not active:
            reference.update({"activo": False}, timeout=12)
        auth.update_user(id, disabled=not active, app=app)
        if active:
            reference.update({"activo": True}, timeout=12)
        else:
            auth.revoke_refresh_tokens(id, app=app)


@management.get("/admin/dashboard")
@require_access("admin")
def dashboard():
    sources = {resource: collection(resource) for resource in ADMIN_RESOURCES}
    sources["vendedores"] = query("vendedores", estado="aprobada")
    sources["solicitudesPendientes"] = query("vendedores", estado="pendiente")
    return jsonify({label: source.count().get(timeout=12)[0][0].value for label, source in sources.items()})


@management.get("/admin/<resource>")
@require_access("admin")
def admin_list(resource):
    if resource not in ADMIN_RESOURCES:
        raise ApiError("Recurso no encontrado.", 404, "no_encontrado")
    return jsonify(items=serial([safe_row(resource, item) for item in rows(collection(resource))]))


@management.get("/admin/<resource>/<id>")
@require_access("admin")
def admin_detail(resource, id):
    return jsonify(serial(safe_row(resource, read(resource_ref(resource, id), required=True))))


@management.post("/admin/<resource>")
@require_access("admin")
def admin_create(resource):
    if resource == "productos":
        return mutate_product(collection(resource).document(), payload(PRODUCT_FIELDS), create=True)
    if resource == "categorias":
        reference = collection(resource).document()
        data = category_fields(payload(CATEGORY_FIELDS), create=True)
        reference.create({**data, "fechaCreacion": firestore.SERVER_TIMESTAMP}, timeout=12)
        return jsonify(serial(read(reference))), 201
    raise ApiError("Este recurso no permite creación desde el panel.", 405)


@management.patch("/admin/<resource>/<id>")
@require_access("admin")
def admin_update(resource, id):
    reference = resource_ref(resource, id)
    if resource == "productos":
        data = payload(PRODUCT_FIELDS)
        if not data:
            raise ApiError("Introduce algún cambio.")
        return mutate_product(reference, data)
    read(reference, required=True)
    if resource == "usuarios":
        data = payload(("nombre", "activo"))
        if not data:
            raise ApiError("Introduce algún cambio.")
        if "nombre" in data:
            data["nombre"] = name(data["nombre"])
        if "activo" in data:
            update_account(reference, id, boolean(data.pop("activo"), "estado de la cuenta"))
    elif resource == "vendedores":
        data = payload(("activo",))
        active = boolean(data.get("activo"), "estado del vendedor")

        @firestore.transactional
        def change_seller(transaction):
            seller = read(reference, transaction, required=True)
            if seller.get("estado") != "aprobada":
                raise ApiError("La solicitud necesita aprobación antes de habilitar la venta.", 409)
            transaction.update(reference, {"activo": active})

        change_seller(database().transaction())
        data = {}
    elif resource == "comercios":
        fields = payload((*STORE_FIELDS, "activo"))
        data = store_fields({key: value for key, value in fields.items() if key != "activo"}, partial=True)
        if "activo" in fields:
            data["activo"] = boolean(fields["activo"], "estado del comercio")
    elif resource == "categorias":
        data = category_fields(payload(CATEGORY_FIELDS))
    elif resource == "resenas":
        data = {"visible": boolean(payload(("visible",)).get("visible"), "visibilidad")}
    else:
        raise ApiError("Este recurso se consulta desde el panel.", 405)
    if data:
        reference.update(data, timeout=12)
    return jsonify(serial(safe_row(resource, read(reference))))


@management.delete("/admin/<resource>/<id>")
@require_access("admin")
def admin_delete(resource, id):
    reference = resource_ref(resource, id)
    if resource == "productos":
        return mutate_product(reference, {"disponible": False})
    if resource != "categorias":
        raise ApiError("Este recurso conserva sus registros históricos.", 405)

    @firestore.transactional
    def remove(transaction):
        read(reference, transaction, required=True)
        for field in ("categoriaId", "categoria"):
            if rows(query("productos", **{field: id}).limit(1), transaction):
                raise ApiError("Hay productos relacionados. Puedes desactivar la categoría.", 409,
                               "categoria_en_uso")
        transaction.delete(reference)

    remove(database().transaction())
    return "", 204


@management.patch("/admin/vendedores/<id>/decision")
@require_access("admin")
def decide_seller(id):
    data = payload(("estado", "motivoRechazo"))
    status = choice(data.get("estado"), "decisión", ("aprobada", "rechazada"))
    reason = string(data.get("motivoRechazo"), "motivo del rechazo", 3, 400) if status == "rechazada" else ""
    seller_ref = ref("vendedores", id)
    user_ref = ref("usuarios", id)
    store_ref = collection("comercios").document()

    @firestore.transactional
    def decide(transaction):
        seller = read(seller_ref, transaction, required=True)
        user = read(user_ref, transaction, required=True)
        if seller.get("estado") != "pendiente":
            raise ApiError("Esta solicitud ya fue revisada.", 409, "solicitud_revisada")
        if status == "aprobada" and user.get("activo") is not True:
            raise ApiError("Reactiva la cuenta del usuario antes de aprobar su solicitud.", 409)
        update = {"estado": status, "activo": status == "aprobada", "motivoRechazo": reason,
                  "fechaRevision": firestore.SERVER_TIMESTAMP, "revisadoPor": g.uid}
        if status == "aprobada":
            transaction.create(store_ref, {**seller["comercio"], "propietarioId": id, "activo": True,
                                           "calificacionPromedio": 0, "fechaCreacion": firestore.SERVER_TIMESTAMP})
            transaction.update(user_ref, {"rol": "vendedor"})
        transaction.update(seller_ref, update)

    decide(database().transaction())
    return jsonify(serial(read(seller_ref)))


@management.get("/vendedor/comercios")
@require_access("seller")
def seller_stores():
    return jsonify(items=serial([safe_row("comercios", row) for row in rows(query("comercios", propietarioId=g.uid))]))


@management.patch("/vendedor/comercios/<id>")
@require_access("seller")
def seller_update_store(id):
    reference = ref("comercios", id)
    data = store_fields(payload(STORE_FIELDS), partial=True)
    if not data:
        raise ApiError("Introduce algún cambio.")

    @firestore.transactional
    def save(transaction):
        seller_write(transaction)
        own_store(read(reference, transaction, required=True))
        transaction.update(reference, data)

    save(database().transaction())
    return jsonify(serial(safe_row("comercios", read(reference))))


@management.get("/vendedor/productos")
@require_access("seller")
def seller_products():
    stores = rows(query("comercios", propietarioId=g.uid))
    return jsonify(items=serial([safe_row("productos", product) for store in stores
                                 for product in rows(query("productos", comercioId=store["id"]))]))


@management.post("/vendedor/productos")
@require_access("seller")
def seller_create_product():
    return mutate_product(collection("productos").document(), payload(PRODUCT_FIELDS), create=True, seller=True)


@management.patch("/vendedor/productos/<id>")
@require_access("seller")
def seller_update_product(id):
    data = payload(tuple(field for field in PRODUCT_FIELDS if field != "comercioId"))
    if not data:
        raise ApiError("Introduce algún cambio.")
    return mutate_product(ref("productos", id), data, seller=True)


@management.delete("/vendedor/productos/<id>")
@require_access("seller")
def seller_unpublish_product(id):
    return mutate_product(ref("productos", id), {"disponible": False}, seller=True)
