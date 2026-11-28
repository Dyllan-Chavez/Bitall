import { api, idPath, publicApi, url } from './api.js';
import { $, button, el, field, form, icon, link, list, media, message, money, normalize, note, refreshFeedback, toast } from './ui.js';
import { openChat } from './shopping.js';

const groups = {
  comida: { label: 'Comida', terms: /\b(?:comidas?|alimentos?|comestibles|granos|frutas?|verduras?|carnes?|vegetales?|lacteos|snacks|panaderia|mercado|minimercado|despensa)\b/ },
  bebidas: { label: 'Bebidas', terms: /\b(?:bebidas?|jugos|cafe|licores|refrescos)\b/ },
  postres: { label: 'Postres', terms: /\b(?:postres?|dulces|reposteria|pasteleria|helados)\b/ },
  artesanias: { label: 'Artesanías', terms: /\b(?:artesani[ae]s?|artesanal|manualidades)\b/ },
  otros: { label: 'Otros', terms: /\b(?:otros?|varios|miscelanea|general)\b/ },
};
let position;
let searchTimer;
let homeRequest;
let homeContext;

function params(target, data) {
  return url('#' + target, data);
}

function productLink(product, back) {
  return params('producto', { id: product.id, volver: back });
}

function storeLink(store) {
  return params('comercio', { id: store.id });
}

function chatButton(store) {
  return el('button', {
    class: 'chat-btn', type: 'button', 'aria-label': `Mensaje a ${store.nombre}`,
    onclick: () => { void openChat(store.id, null, store.nombre); },
  }, icon('chat'));
}

function compactProduct(product, stores, back) {
  const href = productLink(product, back);
  const store = stores.get(product.comercioId);
  return el('article', { class: 'item-card' },
    el('a', { href, 'aria-label': `Ver ${product.nombre}` }, media('thumb', product.imagenUrl)),
    el('div', {}, el('h3', {}, link(product.nombre, href, '')),
      el('span', { class: 'product-tag' }, store?.nombre),
      store?.calificacionPromedio > 0 && el('span', { class: 'rate', 'aria-label': 'Calificación del comercio' },
        icon('star'), store.calificacionPromedio.toLocaleString('es-CO')),
      link(money(product.precio), href, 'price-tag')),
    store ? chatButton(store) : null);
}

function productTile(product, back) {
  return el('a', { class: 'tile', href: productLink(product, back) },
    media('tile-media', product.imagenUrl),
    el('span', { class: 'tile-caption' }, product.nombre, el('small', { class: 'product-tag' }, money(product.precio))));
}

function storeCard(store) {
  const href = storeLink(store);
  return el('article', { class: 'row-card' },
    el('a', { class: 'pic', href, 'aria-label': `Ver ${store.nombre}` }, icon('user')),
    el('div', { class: 'meta' }, el('h3', {}, link(store.nombre, href, '')),
      el('small', {}, [store.categoria, store.ciudad].filter(Boolean).join(' · '))),
    chatButton(store));
}

function distance(point) {
  if (!position || !point) return Infinity;
  const rad = Math.PI / 180;
  const lat = (point.lat - position.lat) * rad;
  const lng = (point.lng - position.lng) * rad;
  return Math.sin(lat / 2) ** 2 + Math.cos(point.lat * rad) * Math.cos(position.lat * rad) * Math.sin(lng / 2) ** 2;
}

async function homeProducts(context) {
  const host = $('home-results');
  const search = $('home-search-input').value.trim();
  homeRequest?.abort();
  const request = new AbortController();
  homeRequest = request;
  context.signal.addEventListener('abort', () => request.abort(), { once: true });
  host.replaceChildren(note('Cargando comercios y productos…'));
  try {
    const [shops, products] = await Promise.all([
      publicApi('/comercios', request.signal), publicApi(url('/productos', { q: search }), request.signal),
    ]);
    if (!context.current() || request.signal.aborted) return;
    const stores = new Map(shops.items.map(store => [store.id, store]));
    window.dispatchEvent(new CustomEvent('bitall-map-stores', { detail: shops.items }));
    const matching = search ? shops.items.filter(store =>
      normalize([store.nombre, store.categoria, store.ciudad].join(' ')).includes(normalize(search))) : [];
    const sorted = [...products.items].sort((first, second) =>
      distance(stores.get(first.comercioId)?.ubicacion) - distance(stores.get(second.comercioId)?.ubicacion));
    host.replaceChildren(
      list(sorted, product => compactProduct(product, stores, '#inicio'), search
        ? 'No hay productos que coincidan con la búsqueda.' : 'Todavía no hay productos disponibles.', 'near-list'),
      ...(matching.length ? [el('h3', {}, 'Comercios'), list(matching, storeCard, '')] : []),
    );
  } catch (error) {
    if (error.name !== 'AbortError' && context.current()) {
      host.replaceChildren(note(error.message, true), button('Reintentar', () => { void homeProducts(context); }));
      window.dispatchEvent(new CustomEvent('bitall-map-stores', { detail: null }));
    }
  }
}

export function bindCatalog() {
  $('home-search-input').maxLength = 100;
  $('home-search-input').addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      if (homeContext?.current()) void homeProducts(homeContext);
    }, 250);
  });
  $('home-notifications-button').addEventListener('click', () => { location.hash = 'notificaciones'; });
  $('home-profile-button').addEventListener('click', () => { location.hash = 'config'; });
  $('home-location-button').addEventListener('click', () => {
    const status = $('home-location-status');
    if (!navigator.geolocation) {
      message(status, 'Tu navegador no puede compartir la ubicación.');
      toast(status.textContent);
      return;
    }
    message(status, 'Buscando tu ubicación…');
    navigator.geolocation.getCurrentPosition(({ coords }) => {
      position = { lat: coords.latitude, lng: coords.longitude };
      $('home-current-location').textContent = 'Ubicación actual';
      message(status, 'Ubicación actualizada.');
      window.dispatchEvent(new CustomEvent('bitall-map-center', { detail: position }));
      if (homeContext?.current()) void homeProducts(homeContext);
    }, () => {
      message(status, 'No pudimos obtener tu ubicación. Puedes buscar comercios por ciudad.');
      toast(status.textContent);
    }, { timeout: 10000, maximumAge: 300000 });
  });
}

export async function home(context) {
  homeContext = context;
  window.dispatchEvent(new Event('bitall-home-shown'));
  void homeProducts(context);
  try {
    const { items } = await api('/notificaciones', { signal: context.signal });
    if (context.current()) document.querySelector('.home-notification-dot').hidden = !items.some(item => !item.leida);
  } catch {
    if (context.current()) document.querySelector('.home-notification-dot').hidden = true;
  }
}

function categoryVisual(category) {
  const aliases = { alimentos: 'comida', comida: 'comida', bebidas: 'bebidas', postres: 'postres', artesanias: 'artesanias', otros: 'otros' };
  const asset = [category.icono, category.nombre].map(value => normalize(value).trim()).find(key => Object.hasOwn(aliases, key));
  return asset
    ? el('span', { class: 'category-visual category-icon', 'aria-hidden': 'true' },
      el('img', { src: `assets/icons/icon-${aliases[asset]}.svg`, alt: '' }))
    : el('span', { class: 'category-visual media-placeholder', 'aria-hidden': 'true' });
}

export async function categories(context) {
  const grid = $('category-grid');
  const results = $('category-results');
  const tools = $('category-tools');
  tools.hidden = true;
  grid.replaceChildren();
  results.replaceChildren(note('Cargando categorías…'));
  const { items } = await publicApi('/categorias', context.signal);
  if (!context.current()) return;
  const selected = context.params.get('id');
  const key = context.params.get('grupo');
  const group = Object.hasOwn(groups, key) ? groups[key] : null;
  const filtered = group ? items.filter(item => item.grupo ? item.grupo === key : group.terms.test(normalize(item.nombre))) : items;
  const category = filtered.find(item => item.id === selected);
  results.replaceChildren();
  grid.replaceChildren(...filtered.map(item => el('li', {},
    el('a', { class: 'category-card', href: params('categorias', { grupo: group ? key : null, id: item.id }),
      'aria-current': category?.id === item.id ? 'true' : null },
    categoryVisual(item), el('span', { class: 'category-name' }, item.nombre)))));
  if (group || category) {
    tools.hidden = false;
    tools.replaceChildren(el('h1', {}, group?.label || category.nombre),
      link('Todas las categorías', '#categorias', 'btn btn-white'));
  }
  if (!filtered.length) {
    results.append(note(group ? `Todavía no hay categorías de ${group.label.toLowerCase()} disponibles.` : 'Todavía no hay categorías disponibles.'));
    return;
  }
  if (!category && !group) {
    if (selected) results.append(note('La categoría seleccionada ya no está disponible.'));
    return;
  }
  results.replaceChildren(note('Cargando productos…'));
  const { items: products } = await publicApi(url('/productos', { categoriaId: category?.id }), context.signal);
  if (!context.current()) return;
  const ids = new Set(filtered.map(item => item.id));
  const displayed = products.filter(product => ids.has(product.categoriaId));
  results.replaceChildren(
    ...(group && category ? [el('h2', {}, category.nombre)] : []),
    list(displayed, product => productTile(product, location.hash), 'Todavía no hay productos en esta selección.', 'cards'));
}

export async function stores(context) {
  const host = $('stores-content');
  host.replaceChildren(note('Cargando comercios…'));
  const { items } = await publicApi('/comercios', context.signal);
  if (context.current()) host.replaceChildren(list(items, storeCard, 'Todavía no hay comercios disponibles.'));
}

function favoriteButton(kind, id) {
  return button('Guardar en favoritos', refreshFeedback(async () => {
    await api('/favoritos', { method: 'POST', body: { tipo: kind, referenciaId: id } });
  }, 'Guardado en favoritos.'), 'btn btn-white');
}

export async function product(context) {
  const id = context.params.get('id');
  const host = $('product-content');
  const back = context.params.get('volver') || '';
  const allowedBack = /^#(?:inicio|categorias|favoritos|comercio|carrito)(?:[?].*)?$/.test(back);
  $('product-back').href = allowedBack ? back : '#categorias';
  host.replaceChildren(note('Cargando producto…'));
  if (!id) throw new Error('Selecciona un producto del catálogo.');
  const item = await publicApi('/productos/' + idPath(id), context.signal);
  const store = await publicApi('/comercios/' + idPath(item.comercioId), context.signal);
  if (!context.current()) return;
  const purchase = item.stock > 0 ? form([
    field('cantidad', 'Cantidad', { type: 'number', required: true, min: 1, max: Math.min(99, item.stock), step: 1, value: 1 }),
  ], 'Agregar al carrito', async data => {
    await api('/carrito/items/' + idPath(item.id), { method: 'PUT', body: { cantidad: Number(data.get('cantidad')) } });
    toast('Producto agregado al carrito.');
  }) : el('p', {}, 'Agotado');
  host.replaceChildren(el('div', { class: 'detail-main' },
    media('detail-img', item.imagenUrl, item.nombre),
    el('div', { class: 'detail-info' },
      el('div', { class: 'detail-card' }, el('h2', {}, item.nombre), el('p', {}, item.descripcion),
        el('strong', { class: 'price' }, money(item.precio)),
        purchase,
        el('div', { class: 'detail-actions' }, favoriteButton('producto', item.id), link('Ver carrito', '#carrito', 'btn btn-white'))),
      el('div', { class: 'seller-bar' },
        el('a', { class: 'pic', href: storeLink(store), 'aria-label': `Ver ${store.nombre}` }, icon('user')),
        el('a', { href: storeLink(store) }, store.nombre, el('small', {}, store.categoria)),
        chatButton(store)))));
}

export async function store(context) {
  const id = context.params.get('id');
  const host = $('store-content');
  $('comercio-title').textContent = 'COMERCIO';
  host.replaceChildren(note('Cargando comercio…'));
  if (!id) throw new Error('Selecciona un comercio del catálogo.');
  const path = '/comercios/' + idPath(id);
  const [info, products, reviews] = await Promise.all([
    publicApi(path, context.signal),
    publicApi(url('/productos', { comercioId: id }), context.signal),
    publicApi(path + '/resenas', context.signal),
  ]);
  if (!context.current()) return;
  $('comercio-title').textContent = info.nombre;
  host.replaceChildren(
    el('article', { class: 'view-box view-stack' }, el('p', {}, info.descripcion),
      el('p', {}, [info.categoria, info.direccion, info.ciudad].filter(Boolean).join(' · ')),
      el('div', { class: 'view-actions' }, chatButton(info), favoriteButton('comercio', id))),
    el('h2', {}, 'Productos'),
    list(products.items, item => productTile(item, location.hash), 'Este comercio aún no tiene productos disponibles.', 'cards'),
    el('h2', {}, 'Reseñas'),
    list(reviews.items, item => el('article', { class: 'view-box' },
      el('strong', {}, `${item.calificacion} de 5`), el('p', {}, item.comentario)), 'Este comercio todavía no tiene reseñas.'));
}
