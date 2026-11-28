# BITALL

BITALL conecta compradores con comercios locales y vendedores ambulantes. El frontend conserva las vistas y recursos de la plataforma y obtiene los datos mediante una API REST de Flask. Firebase Authentication gestiona las cuentas y Firestore almacena los perfiles, el catálogo y las operaciones.

## Ejecutar en Windows

Ejecuta Flask desde la raíz del repositorio con el entorno existente.

```powershell
.\backend\.venv\Scripts\python.exe .\backend\app.py
```

Abre [BITALL en localhost](http://localhost:5000/). Flask sirve el frontend y la API desde el mismo origen. Para el acceso con Google usa el dominio autorizado `localhost`. En el proyecto de BITALL, Firebase Authentication ya tiene habilitados Google y correo/contraseña.

Si reconstruyes el entorno, instala las dependencias y copia la plantilla de configuración.

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Configura `backend/.env` a partir de la aplicación web que aparece en **Firebase Console → Configuración del proyecto → Tus apps**. En este entorno ya se registró `BITALL Web` y se guardó su configuración pública.

| Variable | Uso |
| --- | --- |
| `GOOGLE_APPLICATION_CREDENTIALS` | Ruta del certificado de cuenta de servicio. Puede ser absoluta o relativa a `backend/`. |
| `FIREBASE_PROJECT_ID`, `FIREBASE_WEB_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_WEB_APP_ID` | Datos de configuración pública de Firebase para el navegador. El ID de proyecto debe coincidir con el certificado del servidor. |
| `BITALL_HOST`, `BITALL_PORT` | Dirección y puerto de Flask. Predeterminados a `127.0.0.1` y `5000`. |
| `CORS_ORIGINS` | Déjala vacía cuando Flask sirve ambas partes. Para frontend separado, usa orígenes explícitos separados por coma, por ejemplo `http://localhost:5500`. |

Para servir el frontend por separado, publica `Bitall.html`, `estilos.css`, `mapa.js`, `js/` y `assets/`. Agrega en el encabezado HTML `<meta name="bitall-api" content="http://localhost:5000/api">` o la URL HTTPS correspondiente. Registra el dominio del frontend como autorizado en Firebase Authentication y en los referentes HTTP de la clave de Google Maps. La clave pública de Maps ya está configurada en `mapa.js`; sus restricciones y facturación se gestionan en Google Cloud.

## Asignar administración

Desde un entorno autorizado, verifica la cuenta y después aplica el cambio.

```powershell
.\backend\.venv\Scripts\python.exe .\backend\asignar_admin.py
.\backend\.venv\Scripts\python.exe .\backend\asignar_admin.py --confirmar
```

El script busca el UID `RknWHfjruMUAFloGtR3qz1rMAN53`, confirma el correo esperado, conserva otros claims y asigna `admin: true`. Cierra sesión y vuelve a entrar para recibir el claim en el token. La API decide el acceso administrativo con el token verificado. La cuenta existente fue verificada en modo de lectura y la asignación se dejó para ejecución manual. [Documentación de Firebase sobre Custom Claims](https://firebase.google.com/docs/auth/admin/custom-claims)

## Archivos

| Archivo | Responsabilidad |
| --- | --- |
| `backend/app.py` | Crea Flask, registra los blueprints, aplica CORS y sirve archivos públicos mediante rutas explícitas. |
| `backend/config.py`, `backend/.env.example` | Resuelven el certificado, la configuración web y la conexión de producción o local. |
| `backend/market/accounts.py`, `security.py` | Registro de perfiles, solicitudes de vendedor, verificación de ID tokens y permisos. |
| `backend/market/catalog.py`, `shopping.py`, `management.py` | Catálogo, carrito, pedidos, mensajes, favoritos, reseñas y gestión administrativa y comercial. |
| `backend/market/store.py`, `validation.py` | Acceso a Firestore, serialización y validación uniforme de entradas. |
| `backend/asignar_admin.py`, `backend/tests/` | Asignación manual del claim y pruebas automatizadas de API y navegador. |
| `js/api.js`, `js/session.js`, `js/app.js` | Cliente REST con ID token, autenticación y navegación por hash con guardas de sesión. |
| `js/ui.js`, `js/catalog.js`, `js/shopping.js`, `js/management.js` | Componentes y formularios, datos de compra y paneles. |
| `Bitall.html`, `estilos.css`, `mapa.js` | Vistas existentes conectadas, paneles nuevos y mapa con marcadores de comercios reales. |
| `assets/icons/icon-ubicacion.svg` | Arte existente recoloreado en naranja oscuro. Conserva su geometría y proporción. |
| `firebase.json`, `firestore.rules` | Configuración local de emuladores y reglas propuestas para una base accesible exclusivamente por el servidor. |

Dentro de `Bitall.html` y `estilos.css` se retiraron los cinco paneles de categorías antiguos, los detalles de productos ficticios y los overlays estáticos de chat y pedidos. La cuadrícula vigente usa `#categorias` con `grupo` para los botones del mapa o `id` para una categoría real. Se conservaron la cuadrícula, el selector de usuarios, la ilustración de portada, las animaciones y los recursos compartidos. Las secciones obsoletas estaban integradas en los archivos principales y el cambio se realizó dentro de esos archivos. `.gitignore` conserva las exclusiones de credenciales, `.env`, `.venv` y documentos de referencia. Las dependencias de ejecución existentes en `requirements.txt` son suficientes.

## API REST

Todas las rutas tienen el prefijo `/api`. Las listas devuelven `{"items":[...]}`. Una consulta individual devuelve un objeto JSON. La creación responde `201`, las operaciones idempotentes ya aplicadas pueden devolver `200` y una operación sin contenido devuelve `204`. Los timestamps salen como ISO 8601 y los GeoPoint como `{"lat":n,"lng":n}`.

Los errores devuelven `{"error":{"mensaje":"…","codigo":"…"}}`. Se usa `400` para datos inválidos, `401` para sesión ausente o inválida, `403` para permisos insuficientes o cuenta desactivada, `404` para recursos ausentes o fuera del catálogo, `405` para métodos no permitidos, `409` para conflictos y `503` cuando Firebase no está disponible.

| Permiso | Requisito |
| --- | --- |
| Público | Consulta sin token. |
| Identidad | ID token de Firebase válido, con verificación de cuenta desactivada y revocación. Admite cuentas que aún no tienen perfil. |
| Comprador | Identidad y perfil activo en `usuarios/{uid}`. La propiedad se valida con el UID autenticado. |
| Vendedor | Comprador con solicitud aprobada y vendedor activo. Sus operaciones se limitan a comercios propios y a sus recursos. |
| Admin | Identidad con claim `admin: true` en el ID token. El panel puede abrirse con una cuenta administrativa sin perfil de compra. |

| Método y ruta | Permiso | Parámetros o resultado |
| --- | --- | --- |
| `GET /config` | Público | Configuración pública de Firebase Authentication. |
| `GET /sesion` | Identidad | `usuario`, `vendedor` y `permisos`. |
| `POST /usuarios` | Identidad | `nombre` y `solicitudVendedor` opcional. El UID y correo se obtienen del token. Devuelve la sesión. |
| `GET/PATCH /usuarios/me` | Comprador | Consulta o guarda `nombre` y `fotoUrl`. |
| `GET /vendedores/me` | Comprador | Solicitud propia o `null`. |
| `POST /vendedores/solicitudes` | Comprador | `nombre` del emprendimiento y objeto `comercio`. Admite reenvío tras rechazo. |
| `GET /categorias` | Público | Categorías activas, ordenadas por `orden`. |
| `GET /comercios`, `GET /comercios/<id>` | Público | Comercios que pueden operar. La lista acepta `q`. Las coordenadas válidas se incluyen en `ubicacion`. |
| `GET /productos`, `GET /productos/<id>` | Público | Productos disponibles. La lista acepta `q`, `categoriaId` y `comercioId`. |
| `GET /comercios/<id>/resenas`, `GET /promociones` | Público | Reseñas visibles y promociones vigentes de comercios que pueden operar. |
| `GET /carrito` | Comprador | Carrito propio, con producto y comercio cuando siguen disponibles. |
| `PUT/DELETE /carrito/items/<productoId>` | Comprador | Establece `cantidad` entera entre 1 y 99 o retira el producto. |
| `GET/POST /pedidos` | Comprador | Lista propia o confirma un pedido con `comercioId`, `metodoEntrega`, `direccionEntrega` para domicilio, `observaciones` opcionales y `claveSolicitud` para reintentos. |
| `PATCH /pedidos/<id>` | Comprador | `{"estado":"cancelado"}` en un pedido propio pendiente. |
| `GET/POST /favoritos`, `DELETE /favoritos/<id>` | Comprador | Lista, guarda `tipo` (`producto` o `comercio`) con `referenciaId`, o quita un favorito propio. |
| `GET/POST /mensajes` | Comprador o vendedor del comercio | GET sin parámetros lista conversaciones. Con `comercioId` y `compradorId` opcional lista el hilo. POST usa esos campos y `texto`. Para responder como vendedor, identifica al comprador del hilo existente. |
| `GET /resenas/me`, `POST /resenas` | Comprador | Lista propia o crea una reseña por pedido entregado con `pedidoId`, `calificacion` de 1 a 5 y `comentario`. |
| `GET /notificaciones`, `PATCH /notificaciones/<id>` | Comprador | Lista propia o marca como leída enviando `{}`. |
| `GET /vendedor/comercios`, `PATCH /vendedor/comercios/<id>` | Vendedor | Lista y edita datos comerciales de sus comercios. |
| `GET/POST /vendedor/productos`, `PATCH/DELETE /vendedor/productos/<id>` | Vendedor | Consulta, crea, edita o retira de catálogo productos propios. |
| `GET /vendedor/pedidos`, `PATCH /vendedor/pedidos/<id>` | Vendedor | Lista pedidos de sus comercios y cambia su `estado`. |
| `GET /admin/dashboard` | Admin | Conteos de Firestore, vendedores aprobados y solicitudes pendientes. |
| `GET /admin/<recurso>`, `GET /admin/<recurso>/<id>` | Admin | Lista y detalle de `usuarios`, `vendedores`, `comercios`, `productos`, `categorias`, `pedidos` y `resenas`. El panel busca y filtra los resultados. |
| `POST /admin/productos`, `POST /admin/categorias` | Admin | Crea productos y categorías. |
| `PATCH /admin/usuarios/<id>` | Admin | Edita `nombre` o cambia `activo` en Firestore y Authentication. |
| `PATCH /admin/vendedores/<id>/decision` | Admin | Decide `estado` (`aprobada` o `rechazada`). El rechazo requiere `motivoRechazo`. |
| `PATCH /admin/vendedores/<id>`, `PATCH /admin/comercios/<id>` | Admin | Cambia `activo` para vendedor aprobado. Edita datos o cambia `activo` del comercio. |
| `PATCH/DELETE /admin/productos/<id>`, `PATCH/DELETE /admin/categorias/<id>` | Admin | Actualiza productos o categorías. DELETE retira el producto. Solo elimina una categoría sin productos relacionados. |
| `PATCH /admin/pedidos/<id>`, `PATCH /admin/resenas/<id>` | Admin | Cambia el `estado` de un pedido o la visibilidad `visible` de una reseña. |

Un comercio admite `nombre`, `categoria` comercial (texto), `descripcion`, `telefono`, `ciudad`, `direccion` y `ubicacion` opcional. Un producto usa `nombre`, `descripcion`, `precio`, `stock`, `categoriaId`, `comercioId` al crearlo, `imagenUrl` y `disponible`. Una categoría admite `nombre`, `descripcion`, `icono`, `orden`, `activa` y `grupo` opcional. Un pedido se confecciona y valida en servidor a partir del carrito de un comercio.

## Modelo Firestore y compatibilidad

Se contrastaron `docs/BITALL_Referencia_Firebase_Firestore.md`, `docs/Manual_Identidad_Corporativa_BITALL.md` y los campos obtenidos en una consulta de lectura al proyecto real.

- Los perfiles nuevos usan `usuarios/{uid}`, con los campos documentados. Las cuentas pendientes de vendedor conservan el acceso de comprador. Un perfil de muestra cuyo ID no sea de Authentication aparece en el listado de administración, pero requiere vinculación para activar o desactivar la cuenta.
- `vendedores/{uid}` guarda `nombre`, `comercio` (datos de la solicitud), `estado`, `activo`, `motivoRechazo`, `fechaSolicitud` y, tras la decisión, `fechaRevision` y `revisadoPor`. Aprobar crea el comercio con `propietarioId` igual al UID y cambia el registro de vendedor en una transacción.
- `mensajes/{id}` guarda `comercioId`, `compradorId`, `remitenteId`, `texto` y `fechaCreacion`. El comprador inicia el hilo y el vendedor propietario puede responder.
- Los comercios existentes pueden conservar `Ubicacion` y los productos `categoria` con el ID de categoría. Las escrituras nuevas usan `ubicacion` y `categoriaId`. El sitio omite coordenadas `[0,0]` y propietarios provisionales en el catálogo y el mapa.
- Las categorías pueden declarar `grupo` como `comida`, `bebidas`, `postres`, `artesanias` u `otros` para aparecer en el botón correspondiente del mapa. Sin ese campo se identifican por nombre cuando hay una coincidencia. `Granos` coincide con Comida.
- Se conserva `carritos.items` como arreglo de mapas. Se usa el carrito existente del UID cuando está vinculado y los nuevos se crean con ID igual al UID.
- El pedido nuevo descuenta inventario y crea su notificación en una transacción. `stockDescontado` permite reintegrarlo una sola vez si se cancela. Los pedidos heredados conservan sus importes y el inventario asociado. [Transacciones de Firestore](https://firebase.google.com/docs/firestore/manage-data/transactions)
- Se conservan estados existentes como `activo`, `activa`, `disponible` y `visible`. Desactivar una cuenta bloquea el perfil y deshabilita Authentication, además de revocar los tokens de actualización. La reactivación conserva los registros. Los cambios de cuenta de Authentication y Firestore son llamadas separadas. Si hay un fallo de red entre ellas, el administrador puede repetir el cambio solicitado. [Sesiones de Firebase](https://firebase.google.com/docs/auth/admin/manage-sessions)

El catálogo público aplica las comprobaciones de vendedor, perfil, comercio y categoría activos. Las lecturas privadas nacen del UID autenticado. `firestore.rules` es la configuración propuesta para impedir acceso directo de SDK clientes. Revisa esa regla en Firebase Console antes de publicar el frontend fuera de un entorno de desarrollo, especialmente si hay otros consumidores de la misma base. Tras verificarlo, aplica el archivo con `firebase deploy --only firestore:rules --project ID_DEL_PROYECTO`. El archivo de reglas se usó en el emulador y su despliegue al proyecto real queda pendiente.

El registro de `BITALL Web` fue la única configuración aplicada en el proyecto real. La prueba de lectura encontró una categoría activa y ningún comercio ni producto publicable. Los datos de muestra existentes siguen en la base, incluidos el pedido con importes discordantes y el comercio de propietario provisional.

## Recursos gráficos

Se usa `.media-placeholder` en `estilos.css`. Los recuadros verdes aparecen para imágenes de producto faltantes en Inicio, favoritos, carrito y detalle, y para categorías sin icono disponible. El DOM se crea en `js/catalog.js`, `js/shopping.js` y `js/ui.js`. Los datos reales pueden aportar las imágenes con `imagenUrl`. Los paneles y las confirmaciones usan formularios, tarjetas y texto. Las ilustraciones existentes permanecen en el selector y la portada.

## Pruebas

La suite de escritura está preparada para **ambos** emuladores y un ID de proyecto con prefijo `demo-`. Abre los emuladores en una terminal con Firebase CLI y Java.

```powershell
firebase emulators:start --only auth,firestore --project demo-bitall
```

Configura el backend para las pruebas y ejecuta la suite en otra terminal.

```powershell
$env:FIREBASE_PROJECT_ID = 'demo-bitall'
$env:FIRESTORE_EMULATOR_HOST = '127.0.0.1:8080'
$env:FIREBASE_AUTH_EMULATOR_HOST = '127.0.0.1:9099'
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend/tests -p test_api.py -v
```

Para la prueba de navegador instala Playwright en el entorno de pruebas, configura `BITALL_BROWSER` con la ruta a Chrome o instala Chromium con Playwright y ejecuta `python -m unittest discover -s backend/tests -p test_browser.py -v`. La prueba intercepta Firebase Auth, Maps y respuestas de API, y navega las vistas reales servidas por Flask.

### Resultados del 26 de noviembre de 2026

| Entorno | Resultado |
| --- | --- |
| Firestore real, solo lectura | `GET /api/config`, `/api/categorias`, `/api/comercios`, `/api/productos` y `/api/promociones` respondieron `200`. El panel sin token respondió `401`. Las rutas de credenciales y `.env` respondieron `404`. |
| API de Flask y emulador oficial de Firestore | Dos pruebas aprobadas con Authentication simulado. Se verificaron propiedad de recursos, acceso administrativo, perfiles, solicitudes, catálogos, favoritos, chat, carrito, pedidos, cancelación con devolución de inventario, reseñas, desactivación, reactivación y protección de archivos. |
| Chrome con servicios externos simulados | Prueba aprobada. Incluyó inicio de sesión directo, formularios vacíos, credenciales incorrectas, registro comprador y vendedor, solicitud pendiente, recarga, cierre de sesión, permisos de admin, marcador personalizado, navegación de los cinco botones y anchuras de 360 a 1440 px. |
| Comprobaciones locales | Pasaron la compilación de Python, los referentes de archivos estáticos, la unicidad de los IDs HTML y el preflight CORS para un origen permitido y otro excluido. |
| Verificación de Firebase Authentication real | Se confirmó que correo/contraseña y Google están habilitados y que `localhost` está autorizado. El proveedor Google con una cuenta real y el emulador oficial de Authentication completo quedan por probar. La CLI independiente de Windows falló al arrancar, por lo que la prueba de API se ejecutó con Firestore Emulator y un doble de Authentication. |

Quedan para verificación con datos del proyecto el marcador de un comercio aprobado con coordenadas válidas y el acceso administrativo con el claim aplicado. El despliegue de reglas Firestore se realiza después de revisar los consumidores existentes.

La implementación está orientada al alcance académico. Las listas de admin se filtran en el navegador y su volumen debe revisarse antes de usar un catálogo grande. Los pedidos registran recogida o domicilio y sus estados comerciales.
