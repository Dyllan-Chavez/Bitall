import math
import re
from urllib.parse import urlsplit

from flask import request


class ApiError(Exception):
    def __init__(self, message, status=400, code="solicitud_invalida"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


def payload(allowed):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Envía un objeto JSON.")
    check_fields(data, allowed)
    return data


def check_fields(data, allowed):
    if data.keys() - set(allowed):
        raise ApiError("La solicitud incluye campos que esta operación no permite.")


def string(value, label, minimum=1, maximum=200):
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
        raise ApiError(f"Revisa el campo «{label}». Debe tener entre {minimum} y {maximum} caracteres.")
    return value.strip()


def name(value, label="nombre"):
    value = string(value, label, 2, 100)
    if not any(char.isalpha() for char in value) or any(ord(char) < 32 for char in value):
        raise ApiError(f"Introduce un {label} válido.")
    return value


def email(value):
    if not isinstance(value, str) or len(value) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ApiError("Introduce un correo electrónico válido.")
    return value


def doc_id(value):
    value = string(value, "identificador", 1, 128)
    if "/" in value or value in {".", ".."} or re.fullmatch(r"__.*__", value):
        raise ApiError("Identificador inválido.")
    return value


def boolean(value, label):
    if type(value) is not bool:
        raise ApiError(f"Revisa el valor de «{label}».")
    return value


def number(value, label, minimum, maximum, integer=False):
    if type(value) not in (int, float) or (integer and type(value) is not int):
        raise ApiError(f"Introduce un valor numérico válido para «{label}».")
    if not minimum <= value <= maximum or not math.isfinite(value):
        raise ApiError(f"El valor de «{label}» debe estar entre {minimum} y {maximum}.")
    return value


def choice(value, label, options):
    if value not in options:
        raise ApiError(f"Selecciona un valor válido para «{label}».")
    return value


def url(value, label):
    value = string(value, label, 0, 1500)
    if value:
        try:
            parsed = urlsplit(value)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError
        except ValueError as error:
            raise ApiError(f"Usa una URL HTTPS válida para «{label}».") from error
    return value
