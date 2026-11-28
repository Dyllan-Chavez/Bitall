import os
import unittest
from uuid import uuid4

import requests


class BitallApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all(os.getenv(key) for key in ("FIRESTORE_EMULATOR_HOST", "FIREBASE_AUTH_EMULATOR_HOST")):
            raise unittest.SkipTest("Los flujos de escritura se ejecutan únicamente en los emuladores.")
        if not os.getenv("FIREBASE_PROJECT_ID", "").startswith("demo-"):
            raise unittest.SkipTest("Configura un proyecto demo- para la suite.")
        from app import create_app
        from config import firebase_app
        cls.client = create_app().test_client()
        cls.firebase = firebase_app()
        cls.auth_url = f"http://{os.environ['FIREBASE_AUTH_EMULATOR_HOST']}/identitytoolkit.googleapis.com/v1"

    def call(self, method, path, status, token=None, body=None, **kwargs):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = self.client.open("/api" + path, method=method, json=body, headers=headers, **kwargs)
        self.assertEqual(response.status_code, status, (path, response.get_data(as_text=True)))
        return response.get_json(silent=True)

    def identity(self, label):
        email = f"bitall-prueba-{label}-{uuid4().hex[:10]}@example.test"
        password = uuid4().hex
        response = self.identity_request("signUp", email, password)
        response.raise_for_status()
        user = response.json()
        return email, password, user["localId"], user["idToken"]

    def identity_request(self, action, email, password):
        return requests.post(f"{self.auth_url}/accounts:{action}", params={"key": "demo-key"}, timeout=10,
                             json={"email": email, "password": password, "returnSecureToken": True})

    def test_permissions_lifecycle_and_data(self):
        from firebase_admin import auth
        from config import database

        email, password, admin_id, _ = self.identity("admin")
        auth.set_custom_user_claims(admin_id, {"admin": True}, app=self.firebase)
        login = self.identity_request("signInWithPassword", email, password)
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.identity_request("signInWithPassword", email, "clave-incorrecta").status_code, 400)
        admin = login.json()["idToken"]
        self.assertTrue(self.call("GET", "/sesion", 200, admin)["permisos"]["admin"])
        self.call("GET", "/admin/dashboard", 401)
        self.call("GET", "/sesion", 401, "token-invalido")
        self.call("GET", "/admin/dashboard", 200, admin)

        buyer_email, buyer_password, buyer_id, buyer = self.identity("comprador")
        self.call("GET", "/pedidos", 403, buyer)
        self.call("POST", "/usuarios", 400, buyer, {"nombre": "   "})
        self.call("POST", "/usuarios", 400, buyer, {"nombre": "Persona de prueba", "rol": "admin"})
        data = self.call("POST", "/usuarios", 201, buyer, {"nombre": "Cliente de prueba BITALL"})
        self.assertEqual(data["usuario"]["id"], buyer_id)
        self.assertEqual(data["usuario"]["correo"], buyer_email)
        self.call("POST", "/usuarios", 200, buyer, {"nombre": "Cliente de prueba BITALL"})
        self.call("PATCH", "/usuarios/me", 200, buyer, {"nombre": "Cliente de prueba actualizado"})
        self.call("GET", "/admin/dashboard", 403, buyer)
        self.call("GET", "/vendedor/productos", 403, buyer)

        _, _, seller_id, seller = self.identity("vendedor")
        _, _, other_id, other = self.identity("otro-vendedor")
        merchant = {"nombre": "Comercio de prueba BITALL", "categoria": "Comida", "descripcion": "Prueba aislada",
                    "telefono": "3001234567", "ciudad": "Ciudad de prueba", "direccion": "Calle de prueba 1",
                    "ubicacion": {"lat": 4.7, "lng": -74.1}}
        application = {"nombre": "Emprendimiento de prueba BITALL", "comercio": merchant}
        for token in (seller, other):
            data = self.call("POST", "/usuarios", 201, token, {"nombre": "Persona de prueba BITALL",
                                                              "solicitudVendedor": application})
            self.assertEqual(data["vendedor"]["estado"], "pendiente")
            self.assertFalse(data["permisos"]["vendedor"])
            self.call("GET", "/pedidos", 200, token)
            self.call("GET", "/vendedor/comercios", 403, token)
        self.call("PATCH", f"/admin/vendedores/{other_id}/decision", 400, admin, {"estado": "rechazada"})
        self.call("PATCH", f"/admin/vendedores/{other_id}/decision", 200, admin,
                  {"estado": "rechazada", "motivoRechazo": "Ajusta la descripción comercial."})
        self.assertEqual(self.call("GET", "/vendedores/me", 200, other)["estado"], "rechazada")
        self.call("POST", "/vendedores/solicitudes", 201, other, application)
        for uid in (seller_id, other_id):
            self.call("PATCH", f"/admin/vendedores/{uid}/decision", 200, admin, {"estado": "aprobada"})
            self.call("PATCH", f"/admin/vendedores/{uid}/decision", 409, admin, {"estado": "aprobada"})
        store = self.call("GET", "/vendedor/comercios", 200, seller)["items"][0]["id"]
        other_store = self.call("GET", "/vendedor/comercios", 200, other)["items"][0]["id"]
        self.call("PATCH", f"/vendedor/comercios/{store}", 403, other, {"nombre": "Ajeno"})
        self.call("PATCH", f"/vendedor/comercios/{store}", 200, seller, {"nombre": "Comercio actualizado"})
        self.assertEqual(self.call("GET", f"/comercios/{store}", 200)["ubicacion"], merchant["ubicacion"])
        self.call("PATCH", f"/admin/comercios/{other_store}", 200, admin, {"activo": False})
        self.call("GET", f"/comercios/{other_store}", 404)
        self.call("PATCH", f"/admin/comercios/{other_store}", 200, admin, {"activo": True})
        self.call("PATCH", f"/admin/vendedores/{seller_id}", 200, admin, {"activo": False})
        self.call("GET", f"/comercios/{store}", 404)
        self.call("GET", "/vendedor/comercios", 403, seller)
        self.call("GET", "/pedidos", 200, seller)
        self.call("PATCH", f"/admin/vendedores/{seller_id}", 200, admin, {"activo": True})

        category = self.call("POST", "/admin/categorias", 201, admin, {"nombre": "Comida de prueba BITALL"})["id"]
        self.call("PATCH", f"/admin/categorias/{category}", 200, admin, {"orden": 5})
        product_data = {"nombre": "Producto de prueba BITALL", "precio": 2500.5, "stock": 10,
                        "categoriaId": category, "comercioId": store}
        self.call("POST", "/vendedor/productos", 403, other, product_data)
        product = self.call("POST", "/vendedor/productos", 201, seller, product_data)["id"]
        self.call("PATCH", f"/vendedor/productos/{product}", 403, other, {"precio": 1500})
        self.call("DELETE", f"/vendedor/productos/{product}", 403, other)
        self.call("PATCH", f"/vendedor/productos/{product}", 200, seller, {"precio": 2500, "stock": 12})
        self.call("DELETE", f"/admin/categorias/{category}", 409, admin)
        empty_category = self.call("POST", "/admin/categorias", 201, admin, {"nombre": "Categoría para retirar"})["id"]
        self.call("DELETE", f"/admin/categorias/{empty_category}", 204, admin)
        self.call("PATCH", f"/admin/categorias/{category}", 200, admin, {"activa": False})
        self.call("GET", f"/productos/{product}", 404)
        self.call("PATCH", f"/admin/categorias/{category}", 200, admin, {"activa": True})
        self.assertIn(product, {item["id"] for item in self.call("GET", f"/productos?categoriaId={category}", 200)["items"]})

        favorite = {"tipo": "producto", "referenciaId": product}
        favorite_id = self.call("POST", "/favoritos", 201, buyer, favorite)["id"]
        self.call("POST", "/favoritos", 200, buyer, favorite)
        self.call("DELETE", f"/favoritos/{favorite_id}", 403, other)
        self.call("DELETE", f"/favoritos/{favorite_id}", 204, buyer)
        self.call("POST", "/mensajes", 201, buyer, {"comercioId": store, "texto": "Prueba de conversación"})
        self.call("GET", f"/mensajes?comercioId={store}&compradorId={buyer_id}", 403, other)
        self.call("POST", "/mensajes", 201, seller, {"comercioId": store, "compradorId": buyer_id, "texto": "Respuesta"})
        self.assertEqual(len(self.call("GET", f"/mensajes?comercioId={store}", 200, buyer)["items"]), 2)

        self.call("PUT", f"/carrito/items/{product}", 400, buyer, {"cantidad": 0})
        self.call("PUT", f"/carrito/items/{product}", 204, buyer, {"cantidad": 2})
        args = {"comercioId": store, "metodoEntrega": "recogida", "claveSolicitud": uuid4().hex}
        order = self.call("POST", "/pedidos", 201, buyer, args)
        self.assertEqual(order["total"], 5000)
        self.assertEqual(self.call("POST", "/pedidos", 200, buyer, args)["id"], order["id"])
        self.assertEqual(self.call("GET", f"/productos/{product}", 200)["stock"], 10)
        self.assertFalse(self.call("GET", "/carrito", 200, buyer)["items"])
        self.call("PATCH", f"/vendedor/pedidos/{order['id']}", 403, other, {"estado": "confirmado"})
        self.call("PATCH", f"/pedidos/{order['id']}", 200, buyer, {"estado": "cancelado"})
        self.call("PATCH", f"/pedidos/{order['id']}", 200, buyer, {"estado": "cancelado"})
        self.assertEqual(self.call("GET", f"/productos/{product}", 200)["stock"], 12)

        self.call("PUT", f"/carrito/items/{product}", 204, buyer, {"cantidad": 1})
        order_id = self.call("POST", "/pedidos", 201, buyer, {**args, "claveSolicitud": uuid4().hex})["id"]
        for state in ("confirmado", "en_preparacion", "listo", "entregado"):
            self.call("PATCH", f"/admin/pedidos/{order_id}", 200, admin, {"estado": state})
        review = {"pedidoId": order_id, "calificacion": 5, "comentario": "Reseña de prueba"}
        self.call("POST", "/resenas", 403, other, review)
        review_id = self.call("POST", "/resenas", 201, buyer, review)["id"]
        self.call("PATCH", f"/admin/resenas/{review_id}", 200, admin, {"visible": False})
        self.assertFalse(self.call("GET", f"/comercios/{store}/resenas", 200)["items"])

        # Un pedido anterior al backend no demuestra que se haya descontado inventario.
        legacy = database().collection("pedidos").document()
        legacy.create({"compradorId": buyer_id, "comercioId": store, "estado": "pendiente",
                       "items": [{"productoId": product, "cantidad": 2}]})
        self.call("PATCH", f"/admin/pedidos/{legacy.id}", 200, admin, {"estado": "cancelado"})
        self.assertEqual(self.call("GET", f"/productos/{product}", 200)["stock"], 11)
        self.call("DELETE", f"/vendedor/productos/{product}", 200, seller)
        self.call("GET", f"/productos/{product}", 404)
        self.assertEqual(self.call("GET", f"/admin/productos/{product}", 200, admin)["stock"], 11)

        self.call("PATCH", f"/admin/usuarios/{buyer_id}", 200, admin, {"activo": False})
        self.assertTrue(auth.get_user(buyer_id, app=self.firebase).disabled)
        blocked_session = self.client.get("/api/pedidos", headers={"Authorization": f"Bearer {buyer}"})
        self.assertIn(blocked_session.status_code, (401, 403))
        self.call("PATCH", f"/admin/usuarios/{buyer_id}", 200, admin, {"activo": True})
        self.assertFalse(auth.get_user(buyer_id, app=self.firebase).disabled)
        new_login = self.identity_request("signInWithPassword", buyer_email, buyer_password).json()["idToken"]
        self.call("GET", "/pedidos", 200, new_login)

    def test_private_files_are_not_served(self):
        for path in ("/.env", "/backend/.env", "/backend/credentials/firebase-service-account.json",
                     "/assets/%2e%2e/backend/.env", "/js/%2e%2e/backend/config.py", "/docs/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        config = self.call("GET", "/config", 200)
        self.assertEqual(set(config["firebase"]), {"apiKey", "authDomain", "projectId", "appId"})
