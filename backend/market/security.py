from functools import wraps

from firebase_admin import auth
from flask import g, request

from config import firebase_app
from .store import read, ref
from .validation import ApiError


def seller_allowed(seller):
    return bool(seller and seller.get("estado") == "aprobada" and seller.get("activo") is True)


def require_access(scope="buyer"):
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            parts = request.headers.get("Authorization", "").split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                raise ApiError("Inicia sesión para continuar.", 401, "sesion_requerida")
            try:
                token = auth.verify_id_token(parts[1], app=firebase_app(), check_revoked=True)
            except auth.UserDisabledError as error:
                raise ApiError("Esta cuenta está desactivada.", 403, "cuenta_desactivada") from error
            except auth.CertificateFetchError:
                raise
            except (auth.InvalidIdTokenError, auth.ExpiredIdTokenError, auth.RevokedIdTokenError,
                    auth.UserNotFoundError, ValueError) as error:
                raise ApiError("Tu sesión venció. Inicia sesión nuevamente.", 401, "sesion_invalida") from error

            g.identity = token
            g.uid = token["uid"]
            g.admin = token.get("admin") is True
            if scope == "admin" and not g.admin:
                raise ApiError("No tienes permiso para acceder al panel administrativo.", 403, "sin_permiso")
            g.profile = read(ref("usuarios", g.uid))
            if g.profile and g.profile.get("activo") is False:
                raise ApiError("Esta cuenta está desactivada.", 403, "cuenta_desactivada")
            if scope in ("buyer", "seller") and not g.profile:
                raise ApiError("Completa tu registro para continuar.", 403, "perfil_requerido")
            if scope == "seller" and not seller_allowed(read(ref("vendedores", g.uid))):
                raise ApiError("Tu cuenta no tiene autorización para vender.", 403, "sin_permiso")
            return handler(*args, **kwargs)
        return wrapped
    return decorate


def own_store(store, active=False):
    if store.get("propietarioId") != g.uid or (active and store.get("activo") is not True):
        raise ApiError("No tienes permiso para operar este comercio.", 403, "sin_permiso")
