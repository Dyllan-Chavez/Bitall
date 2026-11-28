# Datos de prueba de BITALL

Ejecuta los comandos desde la raíz del repositorio con el entorno Python existente. Los scripts usan la configuración de `backend/config.py`, `backend/.env` y la credencial ya configurada. Los ejemplos apuntan a `bitall-9bfaa` y a su base Firestore `(default)`.

## Vendedores de demostración en Firebase real

El script `vendor_demo.py` prepara 25 cuentas de vendedor, con 22 aprobaciones y 3 solicitudes pendientes. Cada vendedor tiene su perfil Firestore con el UID asignado por Authentication. Las solicitudes pendientes tienen su comercio propuesto dentro de la solicitud. El panel administrativo crea el comercio público al aprobarlas. El catálogo incluye 198 productos y agrega las categorías que falten según los nombres e imágenes de la interfaz. Se comprueban los puntos contra los límites del [Marco Geoestadístico Nacional 2025 del DANE](https://geoportal.dane.gov.co/mparcgis/rest/services/Divipola/Serv_DIVIPOLA_MGN_2025/FeatureServer/317).

Primero ejecuta la simulación de solo lectura. Revisa el código del plan y autoriza la carga antes de usar `--apply`. Si el plan cambia, vuelve a simularlo.

```powershell
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\vendor_demo.py --dry-run --project bitall-9bfaa
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\vendor_demo.py --apply --project bitall-9bfaa --expect CODIGO_DEL_PLAN
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\vendor_demo.py --verify --project bitall-9bfaa --api http://localhost:5000
```

La carga registra un manifiesto local en `backend/credentials/vendor-demo-manifest.json`. Contiene los correos ficticios, contraseñas y UID del lote. Esa carpeta está ignorada y el script mantiene los valores fuera de la consola. Firebase Admin crea las cuentas sin enviar mensajes. Conserva el manifiesto hasta terminar la limpieza. Si se interrumpe la carga, repite `--apply` con el mismo código para recuperar el lote.

Para retirar el lote, simula primero la eliminación y después ejecuta el borrado autorizado.

```powershell
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\vendor_demo.py --clear --dry-run --project bitall-9bfaa
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\vendor_demo.py --clear --apply --project bitall-9bfaa
```

La limpieza comprueba las identidades y el origen de los documentos. Incluye los comercios que el panel haya creado al aprobar solicitudes del lote. Las categorías con referencias ajenas al lote se conservan. Las demás referencias ajenas al lote detienen la limpieza para que puedan revisarse antes de eliminar datos.

## Lote anterior de Firestore

### Simular y generar

```powershell
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\seed_database.py --dry-run --project bitall-9bfaa
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\seed_database.py --apply --project bitall-9bfaa
```

Usa `--apply` después de revisar y autorizar la carga. Agrega `--paths` a la simulación para ver la ruta de cada documento y su estado. La simulación consulta Firebase y el manifiesto sin escribir. La carga usa IDs estables y un lote atómico de creaciones. Si el lote confirmado ya está presente, repetir el comando crea cero documentos. Si una ruta ya está ocupada y el manifiesto no existe, el script detiene la carga.

| Colección | Documentos |
| --- | ---: |
| `usuarios` | 20 |
| `vendedores` | 10 |
| `comercios` | 15 |
| `productos` | 100 |
| `mensajes` | 150 |
| `pedidos` | 45 |
| `carritos` | 15 |
| `resenas` | 40 |
| `favoritos` | 30 |
| **Total** | **425** |

- `vendedores` y `mensajes` ya están implementadas en Flask. La carga incorporará sus primeros documentos en este proyecto. Los 150 mensajes forman 20 conversaciones por par `compradorId` y `comercioId`.
- Los 15 comercios son puntos ficticios de demostración, 7 en Chía y 8 en Bogotá. Los propietarios son 8 vendedores aprobados. Hay 1 solicitud pendiente y 1 rechazada.
- Los productos usan `Granos`, la única categoría activa encontrada en la revisión de Firestore. El script consulta su ID y usa los campos `productos.categoria` y `comercios.Ubicacion` de los documentos existentes, compatibles con el catálogo de Flask.
- Hay 40 pedidos entregados con una reseña por pedido y 5 pedidos repartidos entre `pendiente`, `confirmado`, `en_preparacion`, `listo` y `cancelado`. Los importes son COP y el lote solo descuenta unidades del inventario ficticio.
- BITALL reutiliza `assets/images/usuario-default.png` para los avatares. Como no hay fotos de estos productos, `imagenUrl` queda vacía y la interfaz usa el marcador verde con `assets/images/sin-imagen.svg`.

### Consultar

```powershell
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\seed_database.py --dry-run --project bitall-9bfaa --paths
& .\backend\.venv\Scripts\python.exe -B .\backend\app.py
Invoke-RestMethod 'http://127.0.0.1:5000/api/comercios?q=prueba%20BITALL'
Invoke-RestMethod 'http://127.0.0.1:5000/api/productos?q=prueba%20BITALL'
Invoke-RestMethod 'http://127.0.0.1:5000/api/comercios/test_bitall_v1_comercio_001/resenas'
```

Ejecuta las consultas HTTP en otra terminal mientras Flask está en marcha. El manifiesto local `backend/scripts/.env.seed-manifest.json` registra el proyecto y cada ruta del lote. Con él también puedes ubicar documentos en Firebase Console. El catálogo, las reseñas públicas y el mapa pueden revisarse sin sesión. Con la cuenta administrativa existente puedes consultar los perfiles, las solicitudes de vendedor, los comercios, el inventario, los pedidos y las reseñas desde el panel.

### Simular y eliminar

```powershell
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\clear_seed_data.py --dry-run --project bitall-9bfaa --paths
& .\backend\.venv\Scripts\python.exe -B .\backend\scripts\clear_seed_data.py --apply --project bitall-9bfaa
```

Conserva el manifiesto hasta terminar la limpieza. El script valida el proyecto, las rutas exactas y la fecha de creación devuelta por Firestore. Si una ruta contiene un documento que sustituyó al original, la operación se detiene. El borrado usa un lote atómico con precondiciones de versión y retira el manifiesto al completarse. Las operaciones sobre datos ajenos al manifiesto quedan fuera de ambos scripts.

Si la carga se interrumpe al confirmar en Firestore, vuelve a ejecutarla con el mismo proyecto. El script verifica el contenido original del lote pendiente antes de confirmarlo. Si hubo una modificación y ya no puede verificar el origen, detiene la operación.

### Límites sin Firebase Authentication

Los perfiles ficticios existen solo en Firestore. Con ellos no se puede iniciar sesión, recuperar contraseñas ni probar el bloqueo o la reactivación de cuentas en Authentication. También quedan fuera de una prueba de extremo a extremo el acceso por identidad, la creación y confirmación de pedidos desde sus carritos, la gestión de sus favoritos, el envío de mensajes y reseñas como participantes y las acciones del panel de vendedor. Los documentos correspondientes se pueden inspeccionar en Firestore y, cuando el recurso tiene una vista administrativa, desde la sesión administrativa real.
