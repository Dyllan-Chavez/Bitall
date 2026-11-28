import argparse
import sys

from firebase_admin import auth

from config import firebase_app

ADMIN_UID = "RknWHfjruMUAFloGtR3qz1rMAN53"
ADMIN_EMAIL = "dichavez31185@gmail.com"


def main():
    parser = argparse.ArgumentParser(description="Asigna el Custom Claim admin a la cuenta de BITALL.")
    parser.add_argument("--confirmar", action="store_true", help="Aplica el cambio en Firebase Authentication.")
    args = parser.parse_args()

    app = firebase_app()
    user = auth.get_user(ADMIN_UID, app=app)
    if user.email != ADMIN_EMAIL or user.disabled:
        sys.exit("La cuenta no coincide con la identidad esperada o está desactivada.")
    if not args.confirmar:
        print(f"Cuenta verificada en {app.project_id}. Ejecuta el script con --confirmar para asignar el permiso.")
        return
    claims = dict(user.custom_claims or {})
    if claims.get("admin") is not True:
        auth.set_custom_user_claims(user.uid, {**claims, "admin": True}, app=app)
    print("Permiso administrativo activo. Vuelve a iniciar sesión para recuperar el claim.")


if __name__ == "__main__":
    main()
