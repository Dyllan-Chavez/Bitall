import os

from firebase_admin import exceptions as firebase_errors
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from google.api_core import exceptions as google_errors
from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException

from config import BACKEND, ROOT, browser_config
from market.accounts import accounts
from market.assistant import assistant
from market.catalog import catalog
from market.management import management
from market.shopping import shopping
from market.validation import ApiError


def create_app():
    load_dotenv(BACKEND / ".env.local")
    load_dotenv(BACKEND / ".env")
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()]
    if origins:
        if any(not origin.startswith(("http://", "https://")) or "*" in origin for origin in origins):
            raise RuntimeError("CORS_ORIGINS debe contener orígenes HTTP explícitos.")
        CORS(app, resources={r"/api/.*": {"origins": origins}},
             allow_headers=["Authorization", "Content-Type"], supports_credentials=False)

    for blueprint in (accounts, assistant, catalog, management, shopping):
        app.register_blueprint(blueprint, url_prefix="/api")

    @app.get("/api/config")
    def config():
        result = browser_config()
        if not result:
            raise ApiError("Falta configurar Firebase Authentication para la aplicación web.", 503)
        return jsonify(result)

    @app.get("/")
    @app.get("/Bitall.html")
    def frontend():
        return send_from_directory(ROOT, "Bitall.html")

    @app.get("/estilos.css")
    def styles():
        return send_from_directory(ROOT, "estilos.css")

    @app.get("/mapa.js")
    def map_script():
        return send_from_directory(ROOT, "mapa.js")

    @app.get("/assets/<path:path>")
    def assets(path):
        return send_from_directory(ROOT / "assets", path)

    @app.get("/js/<path:path>")
    def scripts(path):
        if not path.endswith(".js"):
            raise ApiError("Archivo no encontrado.", 404)
        return send_from_directory(ROOT / "js", path)

    @app.errorhandler(ApiError)
    def api_error(error):
        return jsonify(error={"mensaje": error.message, "codigo": error.code}), error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {404: "Recurso no encontrado.", 405: "Método no permitido.",
                    413: "La solicitud supera el tamaño permitido.",
                    500: "No se pudo completar la operación. Intenta nuevamente."}
        return jsonify(error={"mensaje": messages.get(error.code, "Solicitud inválida."),
                              "codigo": "http_error"}), error.code

    def service_error(error):
        app.logger.warning("Error de Firebase en BITALL (%s)", type(error).__name__)
        return api_error(ApiError("No se pudo conectar con Firebase. Intenta nuevamente.", 503))

    app.register_error_handler(google_errors.GoogleAPIError, service_error)
    app.register_error_handler(firebase_errors.FirebaseError, service_error)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.getenv("BITALL_HOST", "127.0.0.1"), port=int(os.getenv("BITALL_PORT", "5000")))
