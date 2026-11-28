# BITALL --- Referencia técnica de Cloud Firestore

**Proyecto:** BITALL\
**Fecha de revisión:** 20 de noviembre de 2026\
**Estado:** estructura inicial de pruebas, sin conexión con la
aplicación web\
**Servicio:** Firebase Cloud Firestore (NoSQL)

> Este documento registra los datos reportados desde Firebase Console.
> Los IDs son reales dentro del proyecto del usuario, pero los
> contenidos son datos ficticios de prueba. Las correcciones sugeridas
> no se consideran aplicadas hasta que se realicen en Firebase.

## 1. Resumen

La base tiene **10 colecciones principales**: `usuarios`, `comercios`,
`productos`, `categorias`, `pedidos`, `resenas`, `favoritos`,
`promociones`, `notificaciones` y `carritos`.

La estructura es suficiente como **modelo inicial de prototipo**. No se
requieren más colecciones obligatorias antes de comenzar la integración.
Sin embargo, es necesario corregir datos de ejemplo, definir reglas de
seguridad y preparar Authentication antes de usar información real.

**Modelo Firestore:** colección → documento (ID) → campos. Los elementos
de `items` son mapas dentro de un arreglo, **no documentos separados ni
subcolecciones**.

## 2. Inventario de colecciones y documentos

  Colección          ID del documento de prueba   Propósito
  ------------------ ---------------------------- ------------------------------
  `usuarios`         `PXMQ5prQPKoK01pLsnsH`       Perfiles de usuarios
  `comercios`        `rTVAYKS6NMKnzf0573xX`       Negocios vendedores
  `productos`        `jK0IdrioGy1hrXWpYtXS`       Catálogo
  `categorias`       `Q9yENy9yJd4eMaWBG1De`       Clasificación
  `pedidos`          `NmnYJZKwMZsH2PCjSJsZ`       Compras
  `resenas`          `a0G1ibHCER8RQevrnnet`       Opiniones
  `favoritos`        `oamPSxKiYzKx5rBPCoQD`       Elementos guardados
  `promociones`      `TPRu2VUq7JQFgtomwYdt`       Descuentos
  `notificaciones`   `KAiegYtdycQRxjFw9boW`       Avisos
  `carritos`         `gAxzYyStV1W6NXLOV76K`       Selecciones previas a compra

**Tipos:** `string` = texto; `boolean` = verdadero/falso; `int64` =
entero; `double` = decimal; `timestamp` = fecha/hora; `geopoint` =
coordenadas; `array` = arreglo; `map` = objeto anidado.

## 3. Estructura actual reportada

### 3.1 `usuarios`

**Documento:** `PXMQ5prQPKoK01pLsnsH`

  Campo             Tipo        Valor actual
  ----------------- ----------- ---------------------------
  `activo`          boolean     `true`
  `correo`          string      `prueba@ejemplo.com`
  `fechaRegistro`   timestamp   2026-11-20 11:12:24 UTC-5
  `fotoUrl`         string      `"Vacío por ahora"`
  `nombre`          string      `"Usuario Prueba"`
  `rol`             string      `"comprador"`

**Nota:** el documento de prueba no equivale a una cuenta registrada en
Firebase Authentication. En producción se recomienda que el ID del
documento de perfil sea el UID de Authentication. `fotoUrl` debe
contener una URL válida o una cadena vacía.

### 3.2 `comercios`

**Documento:** `rTVAYKS6NMKnzf0573xX`

  Campo                    Tipo        Valor actual
  ------------------------ ----------- ----------------------------------
  `Ubicacion`              geopoint    `[0° N, 0° E]`
  `activo`                 boolean     `true`
  `calificacionPromedio`   double      `0`
  `categoria`              string      `"Minimercado"`
  `ciudad`                 string      `"Chía"`
  `descripcion`            string      `"Tienda de productos variados"`
  `direccion`              string      `"Calle 10 # 5-20"`
  `fechaCreacion`          timestamp   2026-11-20 10:22:20 UTC-5
  `nombre`                 string      `"Tienda La Esquina"`
  `propietarioId`          string      `"ID del vendedor"`
  `telefono`               string      `"3001234567"`

**Notas:** `propietarioId` es un marcador de texto y todavía no
corresponde a un vendedor real. La coordenada `[0,0]` es incorrecta para
el comercio ficticio; reemplazarla con una ubicación verificada o
retirar el campo. Conviene estandarizar el nombre a `ubicacion`
(minúscula inicial) al adaptar la aplicación.

### 3.3 `productos`

**Documento:** `jK0IdrioGy1hrXWpYtXS`

  Campo             Tipo                  Valor actual
  ----------------- --------------------- --------------------------------
  `categoria`       string                `"Q9yENy9yJd4eMaWBG1De"`
  `comercioId`      string                `"rTVAYKS6NMKnzf0573xX"`
  `descripcion`     string                `"Arroz blanco de 500 gramos"`
  `disponible`      boolean               `true`
  `fechaCreacion`   timestamp             2026-11-12 10:25:43 UTC-5
  `imagenUrl`       string                `"(cadena vacía)"`
  `nombre`          string                `"Arroz Diana 500g"`
  `precio`          double                `2500`
  `stock`           int64 (según valor)   `30`

**Nota:** `categoria` contiene un **ID de documento**, no un nombre de
categoría. Se recomienda renombrar lógicamente el campo a `categoriaId`,
copiar allí el valor actual y retirar `categoria` después de verificar
las referencias. `imagenUrl` debe ser `""` si no hay imagen.

### 3.4 `categorias`

**Documento:** `Q9yENy9yJd4eMaWBG1De`

  ----------------------------------------------------------------------------------------------
  Campo                   Tipo                    Valor actual
  ----------------------- ----------------------- ----------------------------------------------
  `activa`                boolean                 `true`

  `descripcion`           string                  `"Arroz, lentejas, fríjoles y otros granos"`

  `fechaCreacion`         timestamp               2026-11-18 10:29:47 UTC-5

  `icono`                 string                  `"wheat"`

  `nombre`                string                  `"Granos"`

  `orden`                 int64 (según valor)     `1`
  ----------------------------------------------------------------------------------------------

**Nota:** `Granos` es el valor de `nombre`, **no** el ID del documento.
El ID aleatorio actual es correcto.

### 3.5 `pedidos`

**Documento:** `NmnYJZKwMZsH2PCjSJsZ`

  Campo                Tipo           Valor actual
  -------------------- -------------- -----------------------------
  `comercioId`         string         `"rTVAYKS6NMKnzf0573xX"`
  `compradorId`        string         `"PXMQ5prQPKoK01pLsnsH"`
  `direccionEntrega`   string         `"Calle 10 # 5-20"`
  `estado`             string         `"pendiente"`
  `fechaCreacion`      timestamp      2026-11-19 10:37:24 UTC-5
  `metodoEntrega`      string         `"domicilio"`
  `observaciones`      string         `"Entregar en portería"`
  `total`              double         `5000`
  `items`              array de map   1 elemento, detallado abajo

**`items[0]`:**

  Campo              Tipo     Valor actual
  ------------------ -------- --------------------------
  `cantidad`         int64    `2`
  `nombre`           string   `"Arroz Diana 500g"`
  `precioUnitario`   double   `5000`
  `productoId`       string   `"jK0IdrioGy1hrXWpYtXS"`
  `subtotal`         double   `10000`

**Error a corregir:** `2 × 5000 = 10000`, pero `total = 5000`; además,
el precio actual del producto es `2500`. Si se simula una compra de dos
arroces al precio actual, establecer `precioUnitario = 2500`,
`subtotal = 5000` y `total = 5000`. En pedidos reales, conservar el
precio histórico efectivamente acordado.

### 3.6 `resenas`

**Documento:** `a0G1ibHCER8RQevrnnet`

  Campo             Tipo        Valor actual
  ----------------- ----------- ------------------------------------
  `calificacion`    double      `5`
  `comentario`      string      `"Excelente atención y productos"`
  `comercioId`      string      `"rTVAYKS6NMKnzf0573xX"`
  `fechaCreacion`   timestamp   2026-11-19 10:43:00 UTC-5
  `pedidoId`        string      `"NmnYJZKwMZsH2PCjSJsZ"`
  `usuarioId`       string      `"PXMQ5prQPKoK01pLsnsH"`
  `visible`         boolean     `true`

**Nota:** las referencias del ejemplo coinciden con los documentos de
prueba reportados. En producción, comprobar que el usuario realmente
realizó el pedido antes de aceptar una reseña.

### 3.7 `favoritos`

**Documento:** `oamPSxKiYzKx5rBPCoQD`

  Campo             Tipo        Valor actual
  ----------------- ----------- ---------------------------
  `fechaCreacion`   timestamp   2026-11-20 11:04:32 UTC-5
  `referenciaId`    string      `"jK0IdrioGy1hrXWpYtXS"`
  `tipo`            string      `"producto"`
  `usuarioId`       string      `"PXMQ5prQPKoK01pLsnsH"`

**Nota:** `tipo` determina si `referenciaId` apunta a `productos` o
`comercios`. Al implementar la aplicación, evitar favoritos duplicados
por usuario y elemento.

### 3.8 `promociones`

**Documento:** `TPRu2VUq7JQFgtomwYdt`

  Campo              Tipo        Valor actual
  ------------------ ----------- ---------------------------
  `activa`           boolean     `true`
  `comercioId`       string      `"rTVAYKS6NMKnzf0573xX"`
  `descripcion`      string      `"Promoción especial"`
  `fechaFin`         timestamp   2026-11-27 10:50:22 UTC-5
  `fechaInicio`      timestamp   2026-11-12 10:50:09 UTC-5
  `productoId`       string      `"jK0IdrioGy1hrXWpYtXS"`
  `tipoDescuento`    string      `"porcentaje"`
  `titulo`           string      `"Descuento en arroz"`
  `valorDescuento`   double      `10`

**Nota:** validar `fechaInicio <= fechaFin`, que el descuento porcentual
esté entre 0 y 100 y que el producto pertenezca al comercio.
`activa = true` por sí solo no significa que la promoción esté vigente.

### 3.9 `notificaciones`

**Documento:** `KAiegYtdycQRxjFw9boW`

  Campo             Tipo        Valor actual
  ----------------- ----------- ------------------------------
  `fechaCreacion`   timestamp   2026-11-19 11:07:36 UTC-5
  `leida`           boolean     `false`
  `mensaje`         string      `"Tu pedido fue registrado"`
  `referenciaId`    string      `"ID del pedido"`
  `tipo`            string      `"pedido"`
  `titulo`          string      `"Pedido recibido"`
  `usuarioId`       string      `"PXMQ5prQPKoK01pLsnsH"`

**Corrección:** para este ejemplo, cambiar `referenciaId` por
`"NmnYJZKwMZsH2PCjSJsZ"`.

### 3.10 `carritos`

**Documento:** `gAxzYyStV1W6NXLOV76K`

  Campo                  Tipo           Valor actual
  ---------------------- -------------- -----------------------------
  `fechaActualizacion`   timestamp      2026-11-20 11:09:18 UTC-5
  `usuarioId`            string         `"PXMQ5prQPKoK01pLsnsH"`
  `items`                array de map   1 elemento, detallado abajo

**`items[0]`:**

  Campo          Tipo     Valor actual
  -------------- -------- --------------------------
  `cantidad`     int64    `2`
  `comercioId`   string   `"rTVAYKS6NMKnzf0573xX"`
  `productoId`   string   `"jK0IdrioGy1hrXWpYtXS"`

**Nota:** el carrito es un estado temporal; el precio y el stock deben
validarse nuevamente al confirmar el pedido. En producción puede usarse
el UID de Authentication como ID del documento `carritos/{uid}` para
mantener un carrito por usuario.

## 4. Relaciones entre colecciones

  -------------------------------------------------------------------------------
  Origen.campo                    Destino                 Situación
  ------------------------------- ----------------------- -----------------------
  `productos.comercioId`          `comercios/{id}`        Coincide

  `productos.categoria`           `categorias/{id}`       Coincide; renombrar
                                                          campo a `categoriaId`

  `pedidos.compradorId`           `usuarios/{id}`         Coincide en datos de
                                                          prueba

  `pedidos.comercioId`            `comercios/{id}`        Coincide

  `pedidos.items[].productoId`    `productos/{id}`        Coincide

  `resenas.usuarioId`             `usuarios/{id}`         Coincide

  `resenas.comercioId`            `comercios/{id}`        Coincide

  `resenas.pedidoId`              `pedidos/{id}`          Coincide

  `favoritos.usuarioId`           `usuarios/{id}`         Coincide

  `favoritos.referenciaId`        `productos/{id}` si     Coincide
                                  `tipo = producto`       

  `promociones.comercioId`        `comercios/{id}`        Coincide

  `promociones.productoId`        `productos/{id}`        Coincide

  `notificaciones.usuarioId`      `usuarios/{id}`         Coincide

  `notificaciones.referenciaId`   `pedidos/{id}` si       Marcador sin reemplazar
                                  `tipo = pedido`         

  `carritos.usuarioId`            `usuarios/{id}`         Coincide

  `carritos.items[].comercioId`   `comercios/{id}`        Coincide

  `carritos.items[].productoId`   `productos/{id}`        Coincide

  `comercios.propietarioId`       UID de vendedor en      Pendiente
                                  Authentication          
  -------------------------------------------------------------------------------

Firestore **no impone automáticamente llaves foráneas**. Las referencias
deben validarse mediante la lógica de la aplicación, reglas de seguridad
y, cuando corresponda, operaciones confiables del servidor.

## 5. ¿Cambiar IDs automáticos por nombres?

**Recomendación: NO cambiar los IDs actuales.** Los IDs aleatorios
evitan colisiones, permiten nombres repetidos y permanecen estables
cuando cambian los nombres visibles. Un ID de documento no se renombra
directamente: cambiarlo implica crear otro documento y actualizar
referencias.

**Excepciones de diseño para más adelante:** - `usuarios/{uid}`: usar el
UID real de Firebase Authentication para cada perfil. -
`carritos/{uid}`: opcional y recomendable si existe exactamente un
carrito por usuario. - `categorias`: podrían usarse IDs estables como
`granos`, pero **no es necesario** ni conveniente migrar el ejemplo
existente solo por legibilidad.

Los nombres de productos, comercios y categorías deben permanecer en
campos `nombre`, no sustituir el ID del documento.

## 6. Lista priorizada de ajustes

### Antes de conectar la web

1.  Corregir los importes de `pedidos` y `items`.
2.  Sustituir `productos.categoria` por `productos.categoriaId`,
    conservando el ID existente.
3.  Reemplazar el marcador `notificaciones.referenciaId` por el ID real
    del pedido.
4.  Dejar `imagenUrl` y `fotoUrl` como cadenas vacías o eliminar los
    campos mientras no haya URL.
5.  Retirar o corregir el `geopoint` `[0,0]` y normalizar `Ubicacion` →
    `ubicacion`.
6.  Mantener `propietarioId` pendiente hasta crear una cuenta de
    vendedor real; no usar el texto marcador como vínculo válido.
7.  Revisar las fechas ficticias si se van a utilizar para
    demostraciones de cronología.

### Al implementar la web

1.  Configurar Firebase Authentication y vincular perfiles mediante UID.
2.  Definir reglas de Firestore según rol y propiedad del recurso; no
    confiar solo en `rol` editable por el cliente.
3.  Validar precios, stock y totales de pedidos en un entorno confiable;
    usar transacciones cuando corresponda.
4.  Definir si cada pedido contiene productos de un solo comercio.
5.  Crear índices compuestos según las consultas que realmente necesite
    la interfaz.
6.  Definir cómo se almacenarán imágenes de productos sin superar el
    presupuesto.
7.  Establecer validaciones para descuentos, calificaciones, estados y
    fechas.
8.  No almacenar contraseñas en Firestore.

## 7. Recomendaciones de modelado

-   **Campos monetarios:** para precios en COP sin centavos, se
    recomienda utilizar enteros (`int64`) y mantener el mismo tipo en
    productos, pedidos y promociones cuando represente una cantidad
    monetaria fija.
-   **Consistencia:** elegir una sola convención de nombres
    (`camelCase`, por ejemplo `fechaCreacion`, `comercioId`,
    `ubicacion`).
-   **Colecciones opcionales:** no hacen falta nuevas colecciones
    obligatorias ahora. Más adelante podrían surgir `direcciones`,
    `historialEstados`, `reportes` o `configuracion`, solo si los
    requisitos reales lo justifican.
-   **Subcolecciones:** no son necesarias para el prototipo actual.
    `items` como arreglo de mapas es válido para pedidos pequeños; si un
    pedido puede tener muchísimos ítems o necesita modificaciones
    concurrentes por ítem, habría que revisar ese diseño.
-   **Plan gratuito:** mantener Firebase Spark y vigilar las cuotas de
    Firestore. No activar servicios que requieran facturación sin
    revisar previamente sus condiciones.

## 8. Estado final de la revisión

**Aprobación:** estructura inicial **apta para continuar con el
prototipo, con correcciones pendientes**.

**No significa que la base esté lista para producción:** aún no se han
verificado reglas, permisos, autenticación, validaciones, índices ni
integración web.

**Siguiente fase recomendada:** configurar Firebase Authentication,
establecer reglas de seguridad y luego conectar BITALL de forma
incremental, comenzando por la lectura del catálogo.
