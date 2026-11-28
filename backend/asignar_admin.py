import argparse
import sys

from firebase_admin import auth

from config import firebase_app

ADMIN_UID = "RknWHfjruMUAFloGtR3qz1rMAN53"
ADMIN_EMAIL = "dichavez31185@gmail.com"


def main():
    parser = argparse.ArgumentParser(description="Asigna el Custom Claim admin a la cuenta de BITALL.")
    parser.add_argument("--confirmar", action="store_true", help="Aplica el cambio en Firebase Authentication.")
    parser.add_argument("--correo", action="append", help="Correo exacto de una cuenta existente y verificada.")
    parser.add_argument("--proyecto", help="Proyecto esperado de Firebase.")
    args = parser.parse_args()

    app = firebase_app()
    if args.proyecto and args.proyecto != app.project_id:
        sys.exit("El proyecto de Firebase no coincide con el solicitado.")
    pending = False
    for email in dict.fromkeys(args.correo or [ADMIN_EMAIL]):
        try:
            user = auth.get_user_by_email(email, app=app) if args.correo else auth.get_user(ADMIN_UID, app=app)
        except auth.UserNotFoundError:
            print(f"{email}: la persona aún debe iniciar sesión con su correo institucional.")
            pending = True
            continue
        if user.email != email or user.disabled or not user.email_verified:
            print(f"{email}: se requiere una cuenta activa con ese correo verificado.")
            pending = True
            continue
        if not args.confirmar:
            print(f"{email}: cuenta verificada en {app.project_id}.")
            continue
        claims = dict(user.custom_claims or {})
        if claims.get("admin") is not True:
            auth.set_custom_user_claims(user.uid, {**claims, "admin": True}, app=app)
        verified = auth.get_user(user.uid, app=app)
        if (verified.custom_claims or {}).get("admin") is not True:
            sys.exit(f"{email}: no se pudo verificar el permiso administrativo.")
        print(f"{email}: permiso administrativo activo. Debe volver a iniciar sesión.")
    if pending:
        sys.exit(2)


if __name__ == "__main__":
    main()
