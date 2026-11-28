from datetime import datetime

from google.cloud.firestore import GeoPoint
from google.cloud.firestore_v1.base_query import FieldFilter

from config import database
from .validation import ApiError, doc_id


def collection(name):
    return database().collection(name)


def ref(name, id):
    return collection(name).document(doc_id(id))


def record(snapshot):
    return {**snapshot.to_dict(), "id": snapshot.id} if snapshot.exists else None


def read(reference, transaction=None, required=False):
    data = record(reference.get(transaction=transaction, timeout=12, retry=None))
    if required and data is None:
        raise ApiError("El registro no existe.", 404, "no_encontrado")
    return data


def query(name, **filters):
    result = collection(name)
    for field, value in filters.items():
        result = result.where(filter=FieldFilter(field, "==", value))
    return result


def rows(source, transaction=None):
    return [record(snapshot) for snapshot in source.stream(transaction=transaction, timeout=15, retry=None)]


def serial(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, GeoPoint):
        return {"lat": value.latitude, "lng": value.longitude}
    if isinstance(value, dict):
        return {key: serial(item) for key, item in value.items()}
    if isinstance(value, list):
        return [serial(item) for item in value]
    return value


def select(data, fields):
    return {key: data[key] for key in fields.split() if key in data}
