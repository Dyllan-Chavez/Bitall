import json
import os
import threading
import unittest
from urllib.parse import parse_qs, urlsplit

from werkzeug.serving import make_server


AUTH_STUB = """
const auth = { get currentUser() {
  const uid = sessionStorage.getItem('test-user');
  return uid ? { uid, getIdToken: async () => uid } : null;
}};
const observers = [];
const users = new Map([['admin@example.test', 'admin']]);
export const getAuth = () => auth;
export const browserLocalPersistence = {};
export const setPersistence = async () => {};
export const connectAuthEmulator = () => {};
export const onAuthStateChanged = (auth, fn) => {
  observers.push(fn);
  queueMicrotask(() => fn(auth.currentUser));
};
function setUser(uid) {
  if (uid) sessionStorage.setItem('test-user', uid);
  else sessionStorage.removeItem('test-user');
  observers.forEach(fn => fn(auth.currentUser));
  return { user: auth.currentUser };
}
function failure(code) { throw Object.assign(new Error(), { code }); }
export const validatePassword = async (_, value) => ({ isValid: value.length >= 6 });
export const createUserWithEmailAndPassword = async (_, email) => {
  if (users.has(email)) failure('auth/email-already-in-use');
  users.set(email, email);
  return setUser(email);
};
export const signInWithEmailAndPassword = async (_, email, password) => {
  const uid = users.get(email);
  if (!uid || password !== 'clave-segura') failure('auth/invalid-credential');
  return setUser(uid);
};
export class GoogleAuthProvider {}
export const signInWithPopup = async () => setUser('google');
export const signOut = async () => { setUser(null); };
"""

MAP_STUB = """
(() => {
const callback = new URL(document.currentScript.src).searchParams.get('callback');
window.testMarkers = [];
class Marker {
  constructor(options) { this.options = options; window.testMarkers.push(this); }
  setMap(map) { this.options.map = map; }
  addListener(name, handler) { this[name] = handler; }
}
class Map { constructor(container) { this.container = container; } setCenter() {} fitBounds() {} panTo() {} }
class InfoWindow {
  setContent(node) { this.node = node; }
  open({ map }) { map.container.append(this.node); }
  close() { this.node?.remove(); }
}
Object.assign(google.maps, {
  Marker, InfoWindow, Size: class {}, Point: class {}, LatLngBounds: class { extend() {} },
  importLibrary: async () => ({ Map }),
});
if (callback) google.maps[callback.split('.').at(-1)]();
})();
"""


class TestBitallBrowser(unittest.TestCase):
    def test_navigation_forms_map_and_layout(self):
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Instala Playwright para ejecutar la prueba de navegador.")
        from app import create_app

        server = make_server("127.0.0.1", 0, create_app())
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://localhost:{server.server_port}/"
        profiles = {}
        groups = ["Comida", "Bebidas", "Postres", "Artesanías", "Otros"]
        categories = [{"id": str(index), "nombre": name, "activa": True} for index, name in enumerate(groups)]
        store = {"id": "store-test", "nombre": "Comercio de prueba", "categoria": "Comida",
                 "ubicacion": {"lat": 4.7, "lng": -74.1}}
        item = {"id": "product-test", "nombre": "Producto de prueba", "precio": 2500, "stock": 4,
                "categoriaId": "0", "comercioId": store["id"]}

        def api_response(route):
            parsed = urlsplit(route.request.url)
            path = parsed.path.removeprefix("/api")
            uid = route.request.headers.get("authorization", "").removeprefix("Bearer ")
            user = profiles.get(uid)
            if path == "/config":
                data = {"firebase": {}, "authEmulator": None}
            elif path == "/usuarios":
                payload = route.request.post_data_json
                user = {"usuario": {"id": uid, **payload}, "permisos": {"admin": False, "vendedor": False}}
                if "solicitudVendedor" in payload:
                    user["vendedor"] = {"estado": "pendiente"}
                profiles[uid] = user
                data = user
            elif path == "/sesion":
                data = user or {"usuario": None, "permisos": {"admin": uid == "admin", "vendedor": False}}
            elif path == "/categorias":
                data = {"items": categories}
            elif path == "/comercios":
                data = {"items": [store]}
            elif path == "/comercios/store-test":
                data = store
            elif path == "/productos":
                category = parse_qs(parsed.query).get("categoriaId", ["0"])[0]
                data = {"items": [item] if category == "0" else []}
            elif path == "/admin/dashboard" and uid == "admin":
                data = dict.fromkeys(("usuarios", "vendedores", "comercios", "productos",
                                      "solicitudesPendientes", "categorias", "pedidos", "resenas"), 0)
            else:
                data = {"items": []}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(data))

        with sync_playwright() as playwright:
            chrome = os.environ.get("BITALL_BROWSER")
            browser = playwright.chromium.launch(executable_path=chrome)
            page = browser.new_page(viewport={"width": 360, "height": 800})
            page.set_default_timeout(10000)
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.route("**/api/**", api_response)
            def stub_module(route, source):
                route.fulfill(content_type="text/javascript", headers={"Access-Control-Allow-Origin": "*"}, body=source)

            page.route("https://www.gstatic.com/firebasejs/**/firebase-app.js",
                       lambda route: stub_module(route, "export const initializeApp = config => config;"))
            page.route("https://www.gstatic.com/firebasejs/**/firebase-auth.js", lambda route: stub_module(route, AUTH_STUB))
            page.route("https://maps.googleapis.com/maps/api/js?**",
                       lambda route: route.fulfill(content_type="text/javascript", body=MAP_STUB))

            page.goto(base)
            page.locator("#landing a[href='#login']").click()
            expect(page.locator("#login")).to_be_visible()
            expect(page.locator("#roles")).to_be_hidden()
            page.locator("#login-form button[type=submit]").click()
            expect(page.locator("#login-form .form-feedback")).to_contain_text("Completa todos")
            page.locator("#login-correo").fill("sin-cuenta@example.test")
            page.locator("#login-pass").fill("incorrecta")
            page.locator("#login-form button[type=submit]").click()
            expect(page.locator("#login-form .form-feedback")).to_contain_text("son incorrectos")
            page.locator("#login-form [data-google]").click()
            expect(page.locator("#login-form .form-feedback")).to_contain_text("aún no tiene perfil")
            page.locator("#login-form a[href='#roles']").click()
            expect(page.locator("#roles")).to_be_visible()
            page.locator("#roles a[href*='comprador']").click()
            page.locator("#reg-nombre").fill("Cliente de prueba")
            page.locator("#registro-form button[type=submit]").click()
            expect(page.locator("#inicio")).to_be_visible()

            page.wait_for_function("""point => {
              const markers = window.testMarkers?.filter(marker => marker.options.map) || [];
              const marker = markers[0]?.options;
              return markers.length === 1 && marker.position.lat === point.lat && marker.position.lng === point.lng
                && marker.icon.url.endsWith('/assets/icons/icon-ubicacion.svg');
            }""", arg=store["ubicacion"])
            page.evaluate("window.testMarkers.find(marker => marker.options.map).click()")
            expect(page.get_by_text("Ver comercio", exact=True)).to_be_visible()
            page.get_by_text("Ver comercio", exact=True).click()
            expect(page.locator("#comercio-title")).to_have_text(store["nombre"])
            page.locator(".nav a[href='#inicio']").click()

            for group in groups:
                page.locator(".chips a").filter(has_text=group).click()
                expect(page.locator("#categorias")).to_be_visible()
                expect(page.locator("#category-tools h1")).to_have_text(group)
                expect(page.locator(".category-grid .category-card")).to_have_count(1)
                self.assertTrue(page.url.startswith(base + "#categorias?grupo="))
                page.locator(".nav a[href='#inicio']").click()
            self.assertEqual(page.locator("a[href^='#cat-'], section[id^='cat-']").count(), 0)
            page.reload()
            expect(page.locator("#inicio")).to_be_visible()
            page.goto(base + "#admin")
            expect(page.locator("#config")).to_be_visible()
            expect(page.locator("#admin")).to_be_hidden()
            page.locator("[data-logout]").click()
            expect(page.locator("#landing")).to_be_visible()
            page.goto(base + "#pedidos")
            expect(page.locator("#login")).to_be_visible()

            page.goto(base + "#roles")
            page.locator("#roles a[href*='vendedor']").click()
            for key, value in {"nombre": "Vendedor de prueba", "correo": "seller@example.test",
                               "pass": "clave-segura", "confirm": "otra-clave",
                               "emprendimiento": "Negocio de prueba", "comercio-nombre": "Comercio de prueba",
                               "comercio-categoria": "Comida", "comercio-descripcion": "Catálogo del comercio",
                               "comercio-telefono": "3001234567", "comercio-ciudad": "Ciudad de prueba",
                               "comercio-direccion": "Calle de prueba"}.items():
                page.locator(f"#registro-form [name='{key}']").fill(value)
            page.locator("#registro-form button[type=submit]").click()
            expect(page.locator("#registro-form .form-feedback")).to_have_text("Las contraseñas no coinciden.")
            page.locator("#reg-confirm").fill("clave-segura")
            page.locator("#registro-form button[type=submit]").click()
            expect(page.locator("#inicio")).to_be_visible()
            page.locator("#home-profile-button").click()
            expect(page.locator("#profile-content")).to_contain_text("pendiente de revisión")
            page.locator("[data-logout]").click()
            page.goto(base + "#login")
            page.locator("#login-correo").fill("admin@example.test")
            page.locator("#login-pass").fill("clave-segura")
            page.locator("#login-form button[type=submit]").click()
            expect(page.locator("#admin")).to_be_visible()
            expect(page.locator(".metric-grid")).to_be_visible()
            for width in (360, 390, 768, 1024, 1280, 1440):
                page.set_viewport_size({"width": width, "height": 850})
                overflow = page.locator("#admin").evaluate("node => node.scrollWidth > node.clientWidth")
                self.assertFalse(overflow, f"Desbordamiento en {width}px")
            self.assertFalse(page_errors, page_errors)
            browser.close()
