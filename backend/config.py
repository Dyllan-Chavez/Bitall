import os
from pathlib import Path
from threading import Lock

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore
from google.auth.credentials import AnonymousCredentials

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
_firebase_lock = Lock()


def firebase_app():
    with _firebase_lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            return _initialize_firebase()


def _initialize_firebase():
    load_dotenv(BACKEND / ".env")
    project = os.getenv("FIREBASE_PROJECT_ID")
    if os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("FIREBASE_AUTH_EMULATOR_HOST"):
        if not (os.getenv("FIRESTORE_EMULATOR_HOST") and os.getenv("FIREBASE_AUTH_EMULATOR_HOST")):
            raise RuntimeError("Configura ambos emuladores para ejecutar BITALL en modo de pruebas.")
        if not project or not project.startswith("demo-"):
            raise RuntimeError("Los emuladores requieren un proyecto local demo-.")
        return firebase_admin.initialize_app(AnonymousCredentials(), {"projectId": project})

    configured_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    certificate = credentials.Certificate(str(BACKEND / configured_path)) if configured_path else None
    if certificate and project and certificate.project_id != project:
        raise RuntimeError("La configuración web y la cuenta de servicio corresponden a proyectos distintos.")
    return firebase_admin.initialize_app(certificate, {"projectId": project} if project else None)


def database():
    return firestore.client(firebase_app())


def browser_config():
    app = firebase_app()
    config = {
        "apiKey": os.getenv("FIREBASE_WEB_API_KEY"),
        "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN"),
        "projectId": app.project_id,
        "appId": os.getenv("FIREBASE_WEB_APP_ID"),
    }
    emulator = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    if emulator:
        config.update(apiKey="demo-key", authDomain="localhost", appId="demo-app")
    if not all(config.values()):
        return None
    return {"firebase": config, "authEmulator": f"http://{emulator}" if emulator else None}
