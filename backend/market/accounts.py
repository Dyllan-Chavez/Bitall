import re

from flask import Blueprint, g, jsonify
from google.cloud import firestore

from config import database
from .security import require_access, seller_allowed
from .store import read, ref, select, serial
from .validation import ApiError, check_fields, email, name, number, payload, string, url

accounts = Blueprint("accounts", __name__)
STORE_FIELDS = ("nombre", "categoria", "descripcion", "telefono", "ciudad", "direccion", "ubicacion")
PROFILE_FIELDS = "id nombre correo fotoUrl activo rol fechaRegistro"


def store_fields(data, partial=False):
    check_fields(data, STORE_FIELDS)
    values = {}
    for field in STORE_FIELDS[:-1]:
        if partial and field not in data:
            continue
        label = "categoría comercial" if field == "categoria" else field
        maximum = 600 if field == "descripcion" else 160
        values[field] = string(data.get(field), label, 2, maximum)
    if "telefono" in values:
        digits = re.sub(r"\D", "", values["telefono"])
        if not re.fullmatch(r"\+?[0-9 ()-]+", values["telefono"]) or not 7 <= len(digits) <= 15:
            raise ApiError("Introduce un número de contacto válido.")
    if "ubicacion" in data:
        location = data["ubicacion"]
        if location is None:
            values["ubicacion"] = None
        else:
            if not isinstance(location, dict):
                raise ApiError("Introduce coordenadas válidas.")
            check_fields(location, ("lat", "lng"))
            lat = number(location.get("lat"), "latitud", -90, 90)
            lng = number(location.get("lng"), "longitud", -180, 180)
            if lat == 0 and lng == 0:
                raise ApiError("Introduce las coordenadas reales del comercio.")
            values["ubicacion"] = firestore.GeoPoint(lat, lng)
    return values


def seller_application(data):
    if not isinstance(data, dict):
        raise ApiError("Completa la información del comercio.")
    check_fields(data, ("nombre", "comercio"))
    if not isinstance(data.get("comercio"), dict):
        raise ApiError("Completa la información del comercio.")
    return {"nombre": name(data.get("nombre"), "nombre del emprendimiento"),
            "comercio": store_fields(data["comercio"]),
            "estado": "pendiente", "activo": False, "motivoRechazo": "",
            "fechaSolicitud": firestore.SERVER_TIMESTAMP}


def session_data():
    seller = read(ref("vendedores", g.uid))
    user = read(ref("usuarios", g.uid))
    return serial({"usuario": select(user, PROFILE_FIELDS) if user else None,
                   "vendedor": seller,
                   "permisos": {"admin": g.admin, "vendedor": seller_allowed(seller)}})


@accounts.get("/sesion")
@require_access("identity")
def session():
    return jsonify(session_data())


@accounts.post("/usuarios")
@require_access("identity")
def register():
    data = payload(("nombre", "solicitudVendedor"))
    profile = {"nombre": name(data.get("nombre")),
               "correo": email(g.identity.get("email")),
               "fotoUrl": "", "rol": "comprador", "activo": True,
               "fechaRegistro": firestore.SERVER_TIMESTAMP}
    application = seller_application(data["solicitudVendedor"]) if "solicitudVendedor" in data else None
    user_ref = ref("usuarios", g.uid)
    seller_ref = ref("vendedores", g.uid)

    @firestore.transactional
    def save(transaction):
        if read(user_ref, transaction):
            return False
        if application and not read(seller_ref, transaction):
            transaction.create(seller_ref, application)
        transaction.create(user_ref, profile)
        return True

    created = save(database().transaction())
    return jsonify(session_data()), 201 if created else 200


@accounts.get("/usuarios/me")
@require_access()
def profile():
    return jsonify(serial(select(g.profile, PROFILE_FIELDS)))


@accounts.patch("/usuarios/me")
@require_access()
def update_profile():
    data = payload(("nombre", "fotoUrl"))
    update = {}
    if "nombre" in data:
        update["nombre"] = name(data["nombre"])
    if "fotoUrl" in data:
        update["fotoUrl"] = url(data["fotoUrl"], "foto")
    if not update:
        raise ApiError("Introduce algún cambio.")
    ref("usuarios", g.uid).update(update, timeout=12)
    return jsonify(serial(select({**g.profile, **update}, PROFILE_FIELDS)))


@accounts.get("/vendedores/me")
@require_access()
def seller_status():
    return jsonify(serial(read(ref("vendedores", g.uid))))


@accounts.post("/vendedores/solicitudes")
@require_access()
def apply_seller():
    application = seller_application(payload(("nombre", "comercio")))
    seller_ref = ref("vendedores", g.uid)

    @firestore.transactional
    def save(transaction):
        seller = read(seller_ref, transaction)
        if seller and seller.get("estado") != "rechazada":
            raise ApiError("Ya tienes una solicitud pendiente o aprobada.", 409, "solicitud_existente")
        transaction.set(seller_ref, application)

    save(database().transaction())
    return jsonify(serial(read(seller_ref))), 201
