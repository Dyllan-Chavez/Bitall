# BITALL — Manual de identidad corporativa y sistema de diseño UI/UX

**Versión:** 1.1 (reconstruida)  
**Fecha:** 20 de noviembre de 2026  
**Proyecto:** BITALL — plataforma de comercio local y descubrimiento de vendedores cercanos.

> **Estado del documento:** guía de diseño propuesta. Los valores visuales (colores HEX, tipografía, dimensiones) son decisiones recomendadas para unificar el producto, no especificaciones históricas verificadas del logotipo original. Antes de publicar, contrastar con los recursos gráficos definitivos de la marca.

## 1. Esencia de marca

**Propósito:** conectar compradores con pequeños comercios, emprendimientos y vendedores ambulantes cercanos, facilitando el descubrimiento de productos y la presencia digital de negocios locales.

**Propuesta de valor:** encontrar lo que necesitas cerca de ti y dar visibilidad a quienes venden en tu comunidad.

**Personalidad:** cercana, amigable, práctica, confiable, dinámica e inclusiva.

**Tono de voz:** español claro y conversacional; instrucciones cortas, botones orientados a acciones y mensajes de error que indiquen cómo continuar. Evitar tecnicismos en las pantallas de compra y venta.

**Mensaje sugerido:** «Descubre lo que tienes cerca».

## 2. Identidad visual

### 2.1 Logotipo y mascota

- Usar **BITALL** como nombre escrito de manera consistente.
- Conservar una versión principal horizontal, una versión compacta y una versión monocromática del logotipo.
- El **hámster**, como personaje de marca mencionado en el desarrollo del proyecto, funciona como acompañante visual para bienvenida, estados vacíos, ayuda y confirmaciones; no debe distraer de la compra.
- Nunca deformar, rotar arbitrariamente, saturar con sombras o ubicar el logotipo sobre fondos que dificulten su lectura.
- Mantener una zona de seguridad alrededor del logotipo equivalente, como mínimo, a la altura de una letra de la marca.
- No utilizar la mascota como único indicador de estado: acompañar siempre con texto.

### 2.2 Paleta de trabajo propuesta

| Token | HEX | Uso recomendado |
|---|---|---|
| `--brand-primary` | `#256D5B` | Botones principales, enlaces destacados y navegación activa |
| `--brand-primary-dark` | `#174B3E` | Hover, encabezados destacados |
| `--brand-accent` | `#F4B942` | Acentos cálidos, promociones y detalles de mascota |
| `--surface` | `#FFFFFF` | Tarjetas y superficies |
| `--background` | `#F6F8F7` | Fondo general |
| `--text-primary` | `#172722` | Títulos y texto |
| `--text-secondary` | `#52635C` | Descripciones y etiquetas secundarias |
| `--border` | `#DDE6E1` | Divisores y bordes |
| `--danger` | `#B42318` | Errores y acciones destructivas |
| `--success` | `#237A4B` | Confirmaciones |

**Nota:** esta paleta es una propuesta editable. Si existen colores oficiales definidos en los archivos del logo, estos prevalecen.

### 2.3 Tipografía

- **Inter** o una sans serif equivalente para interfaz, por su legibilidad en pantallas.
- Títulos: peso 600–700; texto: 400–500; botones: 600.
- Escala sugerida: título principal 32–40 px en escritorio y 26–30 px en móvil; encabezados de sección 22–28 px; cuerpo 16 px; texto auxiliar 14 px.
- Interlineado del cuerpo entre 1.45 y 1.6. Evitar textos importantes por debajo de 14 px.

### 2.4 Espaciado, formas e iconografía

- Sistema de espaciado de 4 px: 4, 8, 12, 16, 24, 32, 48 y 64 px.
- Tarjetas con radio de 12–16 px; campos y botones con 10–12 px; chips completamente redondeados.
- Sombras suaves, sin sustituir el borde o el contraste como señal de separación.
- Iconos de trazo coherente, normalmente de 20–24 px; siempre acompañados de etiqueta cuando la acción no sea universalmente reconocible.
- Objetivos táctiles recomendados de al menos 44 × 44 px.

## 3. Principios de experiencia

1. **Proximidad primero:** la ubicación y los negocios cercanos deben ser fáciles de consultar, sin exigir permiso de ubicación para explorar.
2. **Claridad de información:** cada producto muestra precio, disponibilidad, vendedor y modalidad de entrega cuando corresponda.
3. **Control del usuario:** filtros reversibles, estados de carga visibles y confirmación antes de acciones irreversibles.
4. **Consistencia:** mismos patrones de tarjetas, botones, formularios y navegación en toda la plataforma.
5. **Accesibilidad:** navegación por teclado, foco visible, etiquetas de campos, textos alternativos y contraste suficiente.
6. **Inclusión de roles:** un vendedor sigue siendo comprador; las herramientas de venta se agregan a su cuenta, no reemplazan su experiencia de compra.

## 4. Arquitectura de información sugerida

### Comprador

- Inicio / descubrir negocios
- Explorar productos y categorías
- Mapa de comercios cercanos
- Resultados y filtros
- Detalle de producto
- Perfil de comercio / vendedor
- Favoritos
- Carrito y confirmación de pedido
- Pedidos e historial
- Mensajes y reseñas
- Cuenta y preferencias

### Vendedor (opciones adicionales dentro de la misma cuenta)

- Panel de vendedor
- Mi comercio / información pública
- Productos e inventario
- Pedidos recibidos
- Ubicación y horarios
- Promociones
- Mensajes y reseñas

**Regla de navegación:** no crear dos cuentas visuales independientes para comprador y vendedor. La cuenta conserva las funciones de compra y habilita un área adicional de gestión comercial.

## 5. Diseño responsive: criterios generales

Adoptar **mobile-first** en CSS, pero diseñar cada tamaño según su contexto y no limitarse a reducir la versión de escritorio. Los siguientes puntos de corte son guías ajustables por contenido:

| Rango | Ancho de viewport | Comportamiento |
|---|---:|---|
| Móvil | hasta 767 px | Navegación inferior, encabezado compacto y contenido prioritario |
| Tablet | 768–1199 px | Riel lateral o navegación adaptada, 2–3 columnas |
| Escritorio | 1200 px o más | Sidebar completa, paneles simultáneos y 3–4 columnas |

Usar contenedores fluidos y `minmax()` para evitar saltos innecesarios. En todos los tamaños, los componentes deben responder al espacio disponible, no solo al tipo de dispositivo.

### 5.1 Móvil

**Estructura recomendada:** encabezado compacto con marca, búsqueda y acceso a notificaciones; barra inferior persistente con cuatro o cinco destinos principales: Inicio, Explorar, Mapa, Pedidos y Cuenta. Carrito accesible desde el encabezado y las pantallas de producto.

- Área de contenido con márgenes laterales de 16 px.
- Búsqueda visible o expandible con un toque; filtros en panel inferior (`bottom sheet`).
- Catálogo de una columna para tarjetas con mucha información, o dos columnas para tarjetas compactas con fotografías legibles.
- Mapa como vista completa con botón para alternar a lista; tarjetas de resultados en panel inferior desplazable.
- Detalle de producto: galería arriba, nombre/precio/disponibilidad después, y acción de compra fija abajo cuando sea útil.
- Chat en pantalla completa; formularios de una columna; panel de vendedor con métricas apiladas y acciones prioritarias.
- Evitar que la navegación inferior o los botones fijos oculten contenido: respetar `safe-area-inset-bottom`.

### 5.2 Tablet

**Estructura recomendada:** riel lateral compacto con iconos y etiquetas emergentes o menú expandible; encabezado con búsqueda amplia y perfil.

- Márgenes de 24 px; catálogo de 2–3 columnas según ancho real.
- Mapa y lista en vista dividida cuando haya espacio suficiente; si no, alternancia por pestañas.
- Detalle de producto en dos columnas solo cuando el contenido conserve legibilidad; en orientación vertical, disposición apilada.
- Carrito con lista y resumen lateral si cabe; formularios en una columna principal con ancho máximo controlado.
- Panel del vendedor con métricas en dos columnas, inventario como tarjetas o tabla simplificada.
- No tratar la tablet como un escritorio pequeño: priorizar zonas táctiles y evitar menús densos.

### 5.3 Escritorio

**Estructura recomendada:** sidebar completa a la izquierda, encabezado con búsqueda, y área principal flexible.

- Sidebar sugerida de 232–264 px; contenido con separación de 24–32 px.
- Catálogo de 3–4 columnas, según el espacio disponible y el tamaño mínimo de las tarjetas.
- Mapa y resultados simultáneos; filtros persistentes si no saturan la pantalla.
- Detalle de producto en dos columnas (galería e información), con acciones de compra visibles.
- Chat como panel lateral o ventana flotante sin tapar la compra.
- Panel de vendedor con indicadores, tabla de inventario y acciones de gestión; evitar tablas anchas sin alternativas para pantallas pequeñas.

## 6. Reglas por pantalla

| Pantalla | Móvil | Tablet | Escritorio |
|---|---|---|---|
| Inicio | Búsqueda, categorías horizontales y recomendaciones apiladas | Bloques de 2 columnas | Secciones amplias y sidebar |
| Explorar | Tarjetas 1–2 columnas y filtros en panel | 2–3 columnas y filtros plegables | 3–4 columnas y filtros laterales |
| Mapa | Mapa completo + panel de resultados | Mapa y lista divididos o pestañas | Mapa dominante + listado lateral |
| Producto | Imagen arriba y compra fija | Dos columnas si cabe | Galería + información + compra |
| Comercio | Portada compacta y catálogo debajo | Perfil + catálogo en dos zonas | Perfil lateral + catálogo amplio |
| Carrito | Lista vertical y resumen fijo/expandible | Lista + resumen | Lista + resumen lateral |
| Pedidos | Tarjetas cronológicas | Tarjetas amplias | Tabla o tarjetas con filtros |
| Chat | Pantalla completa | Lista de chats + conversación | Panel integrado o flotante |
| Cuenta | Opciones agrupadas en lista | Panel de opciones | Menú lateral + formulario |
| Vendedor | Métricas apiladas y acciones rápidas | Métricas 2 columnas | Dashboard con tablas y métricas |

## 7. Componentes reutilizables

### Tarjeta de producto

Fotografía consistente (relación 1:1 o 4:3), nombre de máximo dos líneas, precio destacado, comercio, disponibilidad y botón de acción. No depender únicamente del color para indicar agotado. Evitar mostrar calificaciones si no existen reseñas reales.

### Tarjeta de comercio

Nombre, categoría, referencia de ubicación, horario/estado si está confirmado, valoración si hay datos y acción para ver el perfil o el mapa. No inventar distancias o tiempos.

### Búsqueda y filtros

Autocompletado si existe, botón claro para limpiar búsqueda, chips de filtros activos y acción «Restablecer». Mostrar un estado vacío útil cuando no haya coincidencias.

### Formularios

Etiqueta visible, ejemplo cuando ayude, validación cercana al campo, error en lenguaje natural y confirmación de guardado. No usar el placeholder como única etiqueta.

### Estados de interfaz

- **Cargando:** skeletons o indicador con texto.
- **Vacío:** explicación, ilustración opcional del hámster y acción para continuar.
- **Error:** qué pasó y cómo reintentar.
- **Éxito:** confirmación específica, por ejemplo «Producto agregado al carrito».
- **Sin conexión:** conservar información útil cuando sea posible y explicar qué requiere internet.

## 8. Accesibilidad y usabilidad

- Objetivo de contraste de al menos 4.5:1 para texto normal y 3:1 para texto grande y componentes relevantes.
- Foco visible y orden lógico de tabulación; soporte para teclado en modales, filtros y menús.
- Etiquetas accesibles en iconos, mapas y controles de ubicación.
- Alternativa en lista para información representada en mapa; nunca depender exclusivamente de marcadores visuales.
- Mensajes de estado anunciables a tecnologías de asistencia cuando sea necesario.
- Respeto por `prefers-reduced-motion`; animaciones breves y funcionales.
- Texto ampliable sin pérdida de contenido; sin desplazamiento horizontal en pantallas comunes.
- No solicitar geolocalización de forma obligatoria: ofrecer búsqueda por ciudad, barrio o zona.
- Usar confirmaciones para eliminar productos o cancelar pedidos y permitir corregir errores.

## 9. Ejemplo de tokens y layout CSS

```css
:root {
  --brand-primary: #256d5b;
  --brand-primary-dark: #174b3e;
  --brand-accent: #f4b942;
  --surface: #fff;
  --background: #f6f8f7;
  --text-primary: #172722;
  --text-secondary: #52635c;
  --border: #dde6e1;
  --radius-card: 16px;
  --space-4: 16px;
}

*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; color: var(--text-primary); background: var(--background); font-family: Inter, system-ui, sans-serif; }

.app-shell { min-height: 100dvh; }
.app-main { padding: 16px 16px calc(88px + env(safe-area-inset-bottom)); }
.product-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.bottom-nav { position: fixed; inset: auto 0 0; padding-bottom: env(safe-area-inset-bottom); background: var(--surface); border-top: 1px solid var(--border); }
.sidebar { display: none; }

@media (min-width: 768px) {
  .app-shell { display: grid; grid-template-columns: 72px minmax(0, 1fr); }
  .sidebar { display: block; }
  .bottom-nav { display: none; }
  .app-main { padding: 24px; }
  .product-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
}

@media (min-width: 1200px) {
  .app-shell { grid-template-columns: 248px minmax(0, 1fr); }
  .app-main { padding: 32px; }
  .product-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 24px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
```

**Importante:** es un ejemplo conceptual; adaptar nombres de clases a los componentes reales. Si las tarjetas quedan demasiado estrechas, usar `repeat(auto-fit, minmax(min(100%, 220px), 1fr))` en el contenedor correspondiente.

## 10. Aplicación de la mascota

- **Bienvenida:** saludo breve, sin ocupar el espacio de la búsqueda.
- **Sin resultados:** hámster explorador y botón «Cambiar filtros».
- **Carrito vacío:** hámster con bolsa y botón «Explorar productos».
- **Pedido confirmado:** expresión positiva junto a número de pedido y próximos pasos.
- **Error:** expresión neutral, sin dramatizar; priorizar el mensaje y la solución.

Preparar ilustraciones para fondo claro y oscuro, con texto alternativo cuando comuniquen información; las ilustraciones puramente decorativas deben ocultarse a lectores de pantalla.

## 11. Validación de calidad

Revisar al menos anchos de 360, 390, 768, 1024, 1280 y 1440 px, además de orientación horizontal en móvil y vertical en tablet. Probar zoom de 200 %, navegación por teclado, lector de pantalla, permisos de ubicación denegados, carga lenta, ausencia de resultados, productos agotados y textos largos.

### Flujos críticos para pruebas de usuario

1. Encontrar un producto cercano sin conceder ubicación.
2. Aplicar filtros y comparar vendedores.
3. Abrir un producto, agregarlo al carrito y confirmar pedido.
4. Crear o editar un producto como vendedor.
5. Cambiar disponibilidad y ubicación de un comercio.
6. Pasar de panel de vendedor a compra sin cambiar de cuenta.

## 12. Gobernanza del diseño

Mantener una biblioteca única de componentes y tokens. Registrar cambios de color, tipografía, navegación y responsive con versión y fecha. Validar las decisiones con usuarios compradores y vendedores antes de considerarlas definitivas.

## 13. Referencias del proyecto

- *Proyecto Tecnologías de Internet: BITALL*, Grupo 05, agosto de 2026.
- *Entrega Proyecto Segundo Corte: BITALL*, Grupo 05, octubre de 2026.
- Material de clase: *Principios de usabilidad* y *Diseño Responsive (Flex, Grid, Media Query)*, 2026.

---

**Alcance:** manual de marca digital y diseño de interfaces; no constituye un archivo maestro del logotipo ni certifica los colores corporativos originales.
