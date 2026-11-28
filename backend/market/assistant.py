import json
import os
import re
from datetime import datetime

import requests
from flask import Blueprint, current_app, g, jsonify

from config import BACKEND
from .catalog import active_categories, category_id, normalized, public_stores, store_view
from .security import require_access, seller_allowed
from .shopping import dated
from .store import query, read, ref, rows
from .validation import ApiError, check_fields, payload, string


assistant = Blueprint("assistant", __name__)
INSTRUCTIONS = (BACKEND / "asistente.md").read_text(encoding="utf-8").partition("\n## Integración\n")[0]
DEFAULT_MODEL = "gemini-flash-latest"
STOP_WORDS = frozenset(
    "busco comprar como con cuesta cuestan donde encuentro hay los las para por que quiero tienen una unos venden favor "
    "muestra mostrar puedo dime cual cuales productos producto vende precio precios mercado"
    .split()
)


def history_turns(history):
    if not isinstance(history, list) or len(history) > 6:
        raise ApiError("El historial admite hasta seis mensajes.")
    turns = []
    for index, turn in enumerate(history):
        if not isinstance(turn, dict):
            raise ApiError("El historial incluye un mensaje inválido.")
        check_fields(turn, ("rol", "texto"))
        expected = "usuario" if index % 2 == 0 else "asistente"
        if turn.get("rol") != expected:
            raise ApiError("El historial debe alternar tus preguntas y las respuestas.")
        text = string(turn.get("texto"), "mensaje anterior", 1, 1200)
        turns.append({"role": "user" if expected == "usuario" else "model", "parts": [{"text": text}]})
    if len(turns) % 2:
        raise ApiError("El historial solo admite turnos completos.")
    return turns


def search_terms(question):
    terms = re.findall(r"[a-z0-9]{3,}", normalized(question))
    return {word.rstrip("s") for word in terms if word not in STOP_WORDS}


def commercial_location(store):
    point = store_view(store).get("ubicacion")
    return {
        "nombre": store.get("nombre", ""), "municipio": store.get("ciudad", ""),
        "direccionComercial": store.get("direccion", ""),
        "ubicacionEnMapa": {"lat": point.latitude, "lng": point.longitude} if point else None,
    }


def order_context(question, own_stores, public_locations):
    if not re.search(r"\b(pedidos?|compras?|ordenes?|ventas?|entregas?|recogida)\b", normalized(question)):
        return {}

    def summary(order, stores):
        date = order.get("fechaCreacion")
        return {
            "referencia": str(order.get("id", ""))[:8], "estado": order.get("estado"),
            "fecha": date.date().isoformat() if isinstance(date, datetime) else None,
            "comercio": stores.get(order.get("comercioId"), {}).get("nombre", ""),
            "totalCOP": order.get("total"), "metodoEntrega": order.get("metodoEntrega"),
            "productos": [
                {"nombre": item.get("nombre"), "cantidad": item.get("cantidad")}
                for item in (order.get("items") or [])[:8] if isinstance(item, dict)
            ],
        }

    purchases = rows(query("pedidos", compradorId=g.uid))
    result = {"misCompras": [summary(order, public_locations) for order in dated(purchases)[:6]]}
    if own_stores:
        sold = [order for store_id in own_stores for order in rows(query("pedidos", comercioId=store_id))]
        result["pedidosDeMisComercios"] = [summary(order, own_stores) for order in dated(sold)[:6]]
    return result


def catalog_context(question, seller, previous_question=""):
    categories = {row["id"]: row["nombre"] for row in active_categories()}
    own_stores = {}
    if seller:
        own_stores = {row["id"]: row for row in rows(query("comercios", propietarioId=g.uid))}
        stores = own_stores
        products = (item for store_id in own_stores for item in rows(query("productos", comercioId=store_id)))
    else:
        stores = {row["id"]: row for row in public_stores()}
        products = iter(rows(query("productos", disponible=True)))
    terms = search_terms(question)
    previous_terms = search_terms(previous_question) if len(terms) < 3 else set()
    ranked = []
    for product in products:
        store = stores.get(product.get("comercioId"))
        category = categories.get(category_id(product))
        stock = product.get("stock", 0)
        stock = stock if type(stock) is int else 0
        if not store or (not seller and (not category or stock <= 0 or product.get("disponible") is not True)):
            continue
        item = {
            "producto": product.get("nombre", ""), "comercio": store.get("nombre", ""),
            "municipio": store.get("ciudad", ""), "categoria": category or "",
            "precioCOP": product.get("precio"), "inventario": stock,
        }
        if seller:
            item["publicado"] = product.get("disponible") is True and store.get("activo") is True and bool(category)
        searchable = search_terms(" ".join(str(item[key]) for key in ("producto", "comercio", "municipio", "categoria")))
        score = 2 * len(searchable & terms) + len(searchable & previous_terms)
        if score or seller:
            ranked.append((score, item))
    ranked.sort(key=lambda candidate: (-candidate[0], candidate[1]["inventario"] if seller else
                                        (candidate[1]["precioCOP"] or 0)))
    matching_stores = [
        store for store in stores.values()
        if terms & search_terms(" ".join(str(store.get(key, "")) for key in ("nombre", "ciudad", "categoria")))
    ]
    return {
        "rol": "vendedor" if seller else "consumidor",
        "categoriasActivas": list(categories.values())[:35],
        "comerciosPropios": [{**commercial_location(row), "activo": row.get("activo") is True}
                             for row in list(own_stores.values())[:15]],
        "comerciosCoincidentes": [] if seller else [commercial_location(row) for row in matching_stores[:8]],
        "productos": [item for _, item in ranked[:12]],
        **order_context(question, own_stores, stores),
    }


def generate_response(api_key, model, turns, question, context):
    content = {"role": "user", "parts": [
        {"text": "Contexto comercial de solo lectura: " + json.dumps(context, ensure_ascii=False)},
        {"text": question},
    ]}
    generation = {"maxOutputTokens": 750}
    if model == DEFAULT_MODEL:
        generation["thinkingConfig"] = {"thinkingLevel": "LOW"}
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"X-goog-api-key": api_key, "Content-Type": "application/json"},
            json={"systemInstruction": {"parts": [{"text": INSTRUCTIONS}]},
                  "contents": [*turns, content], "generationConfig": generation},
            timeout=(5, 45), allow_redirects=False,
        )
        if response.status_code == 429:
            raise ApiError("El asistente alcanzó su límite de consultas. Intenta en unos minutos.", 429, "asistente_limite")
        if not response.ok:
            current_app.logger.warning("Gemini devolvió HTTP %s.", response.status_code)
            raise ApiError("El asistente no está disponible por el momento.", 503, "asistente_no_disponible")
        candidates = response.json().get("candidates") or []
    except (requests.RequestException, ValueError) as error:
        raise ApiError("El asistente no respondió. Intenta nuevamente.", 503, "asistente_no_disponible") from error
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    answer = "\n".join(part["text"] for part in parts if part.get("text") and not part.get("thought")).strip()
    if not answer:
        raise ApiError("No se generó una respuesta. Intenta reformular tu pregunta.", 502, "asistente_sin_respuesta")
    return answer


@assistant.post("/asistente")
@require_access()
def answer_question():
    data = payload(("pregunta", "historial"))
    question = string(data.get("pregunta"), "pregunta", 1, 600)
    turns = history_turns(data.get("historial", []))
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL") or DEFAULT_MODEL
    if not api_key or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", model):
        raise ApiError("El asistente todavía no está configurado.", 503, "asistente_no_configurado")
    approved = seller_allowed(read(ref("vendedores", g.uid)))
    previous_question = turns[-2]["parts"][0]["text"] if turns else ""
    context = catalog_context(question, approved, previous_question)
    return jsonify(respuesta=generate_response(api_key, model, turns, question, context))
