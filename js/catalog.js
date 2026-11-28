import { api, idPath, publicApi, url } from './api.js';
import { $, avatar, button, el, field, form, icon, link, list, media, message, money, normalize, note, refreshFeedback, toast } from './ui.js';
import { openChat } from './shopping.js';
import { session } from './session.js';

const groups = {
  comida: { label: 'Comida', banner: 'alimentos', terms: /\b(?:comidas?|alimentos?|comestibles|granos|frutas?|verduras?|carnes?|vegetales?|lacteos|snacks|panaderia|mercado|minimercado|despensa)\b/ },
  bebidas: { label: 'Bebidas', banner: 'bebidas', terms: /\b(?:bebidas?|jugos|cafe|licores|refrescos)\b/ },
  postres: { label: 'Postres', banner: 'postres', terms: /\b(?:postres?|dulces|reposteria|pasteleria|helados)\b/ },
  artesanias: { label: 'Artesanías', banner: 'artesanias', terms: /\b(?:artesani[ae]s?|artesanal|manualidades)\b/ },
  otros: { label: 'Otros', banner: 'otros', terms: /\b(?:otros?|varios|miscelanea|general)\b/ },
};

// Cada nombre canónico corresponde a una foto local. Los IDs de la API se usan para navegar.
const categoryPhotos = new Set([
  'alimentos', 'artesanias', 'bebidas', 'belleza-y-cuidado-personal', 'carniceria',
  'comidas-rapidas', 'deportes', 'dulces-y-postres', 'ferreteria', 'frutas-y-verduras',
  'hogar', 'juguetes', 'lacteos', 'limpieza', 'mascotas', 'moda-y-accesorios',
  'otros', 'panaderia', 'papeleria', 'salud-y-bienestar', 'servicios', 'tecnologia',
]);
const categoryAliases = new Map([['comida', 'alimentos'], ['postres', 'dulces-y-postres']]);
const categoryIcons = new Map([
  ['alimentos', 'comida'], ['bebidas', 'bebidas'], ['dulces-y-postres', 'postres'],
  ['artesanias', 'artesanias'], ['otros', 'otros'],
]);
let position;
let searchTimer;
let homeRequest;
let homeContext;
let photoCredits;

function params(target, data) {
  return url('#' + target, data);
}

function productLink(product, back) {
  return params('producto', { id: product.id, volver: back });
}

async function productPhotoCredit(item) {
  if (item.imagenFuente) return item.imagenFuente;
  if (!/^https:\/\/(?:upload|thumb)\.wikimedia\.org\//.test(item.imagenUrl || '')) return null;
  photoCredits ??= fetch('/assets/images/product_photos.json')
    .then(response => response.ok ? response.json() : {})
    .then(photos => new Map(Object.values(photos).map(photo => [photo.url, photo.fuente])))
    .catch(() => new Map());
  return (await photoCredits).get(item.imagenUrl);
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
    el('span', { class: 'tile-caption' }, el('strong', {}, product.nombre),
      el('span', { class: 'product-price' }, money(product.precio))));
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
    const [shops, products, categoryResult] = await Promise.all([
      publicApi('/comercios', request.signal), publicApi(url('/productos', { q: search }), request.signal),
      search ? publicApi('/categorias', request.signal).catch(() => null) : null,
    ]);
    if (!context.current() || request.signal.aborted) return;
    const stores = new Map(shops.items.map(store => [store.id, store]));
    window.dispatchEvent(new CustomEvent('bitall-map-stores', { detail: shops.items }));
    const matching = search ? shops.items.filter(store =>
      normalize([store.nombre, store.categoria, store.ciudad].join(' ')).includes(normalize(search))) : [];
    const sorted = [...products.items].sort((first, second) =>
      distance(stores.get(first.comercioId)?.ubicacion) - distance(stores.get(second.comercioId)?.ubicacion));
    const matchingCategories = categoryResult?.items.filter(category => normalize(category.nombre).includes(normalize(search)));
    host.replaceChildren(
      list(sorted, product => compactProduct(product, stores, '#inicio'), search
        ? 'No hay productos que coincidan con la búsqueda.' : 'Todavía no hay productos disponibles.', 'near-list'),
      ...(matching.length ? [el('h3', {}, 'Comercios'), list(matching, storeCard, '')] : []),
      ...(matchingCategories?.length ? [el('h3', {}, 'Categorías'),
        list(matchingCategories, category => link(category.nombre, params('categorias', { id: category.id }), 'category-search-link'), '')] : []),
    );
  } catch (error) {
    if (error.name !== 'AbortError' && context.current()) {
      host.replaceChildren(note(error.message, true), button('Reintentar', () => { void homeProducts(context); }));
      window.dispatchEvent(new CustomEvent('bitall-map-stores', { detail: null }));
    }
  }
}

export function bindCatalog() {
  const search = $('home-search-input');
  const clear = $('home-search-clear');
  search.maxLength = 100;
  search.addEventListener('input', () => {
    clear.hidden = !search.value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      if (homeContext?.current()) void homeProducts(homeContext);
    }, 250);
  });
  clear.addEventListener('click', () => {
    search.value = '';
    search.dispatchEvent(new Event('input'));
    search.focus();
  });
  $('home-notifications-button').addEventListener('click', () => { location.hash = 'notificaciones'; });
  $('home-profile-button').addEventListener('click', () => { location.hash = 'config'; });
  const profileMenu = $('home-profile-menu');
  document.addEventListener('click', event => {
    if (profileMenu.open && !profileMenu.contains(event.target)) profileMenu.open = false;
  });
  profileMenu.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !profileMenu.open) return;
    profileMenu.open = false;
    profileMenu.querySelector('summary').focus();
  });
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
  $('home-profile-button').replaceChildren(avatar('home-avatar', session?.usuario?.fotoUrl));
  window.dispatchEvent(new Event('bitall-home-shown'));
  void homeProducts(context);
  try {
    const { items } = await api('/notificaciones', { signal: context.signal });
    if (context.current()) document.querySelector('.home-notification-dot').hidden = !items.some(item => !item.leida);
  } catch {
    if (context.current()) document.querySelector('.home-notification-dot').hidden = true;
  }
}

function categoryKey(value) {
  const key = normalize(value).trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return categoryAliases.get(key) || key;
}

function categoryPhoto(category) {
  const name = [category.nombre, category.id].map(categoryKey).find(key => categoryPhotos.has(key));
  return name ? `assets/images/categorias/${name}.jpg` : '';
}

function categoryVisual(category) {
  const photo = categoryPhoto(category);
  const visual = el('span', { class: 'category-visual', 'aria-hidden': 'true' });
  const fallback = () => {
    visual.classList.add('category-icon');
    const symbol = categoryIcons.get(categoryKey(category.icono)) || categoryIcons.get(categoryKey(category.nombre));
    visual.replaceChildren(icon(symbol || 'grid'));
  };
  if (photo) visual.append(el('img', { src: photo, alt: '', loading: 'lazy', onerror: fallback }));
  else fallback();
  return visual;
}

function categoryHeading(group, category) {
  const photo = category && categoryPhoto(category);
  const images = group ? [1, 2, 3].map(index => `assets/images/banners/${group.banner}-${index}.jpg`)
    : photo ? [photo] : [];
  return el('div', { class: images.length ? 'category-heading has-photo' : 'category-heading' },
    images.length ? el('div', { class: 'category-banner', 'aria-hidden': 'true' },
      images.map(src => el('img', { src, alt: '' }))) : null,
    el('h1', {}, category?.nombre || group?.label || 'Categorías'),
    (group || category) && link('Todas las categorías', '#categorias', 'btn btn-white'));
}

export async function categories(context) {
  const grid = $('category-grid');
  const results = $('category-results');
  const tools = $('category-tools');
  const selected = context.params.get('id');
  $('categorias').scrollTop = 0;
  tools.hidden = true;
  grid.hidden = Boolean(selected);
  grid.replaceChildren();
  results.replaceChildren(note('Cargando categorías…'));
  const { items } = await publicApi('/categorias', context.signal);
  if (!context.current()) return;
  const key = context.params.get('grupo');
  const group = Object.hasOwn(groups, key) ? groups[key] : null;
  const filtered = group ? items.filter(item => item.grupo ? item.grupo === key : group.terms.test(normalize(item.nombre))) : items;
  const category = filtered.find(item => item.id === selected);
  results.replaceChildren();
  grid.hidden = Boolean(category);
  if (!category) {
    grid.replaceChildren(...filtered.map(item => el('li', {},
      el('a', { class: 'category-card', href: params('categorias', { grupo: group ? key : null, id: item.id }) },
        categoryVisual(item), el('span', { class: 'category-name' }, item.nombre)))));
  }
  tools.hidden = false;
  tools.replaceChildren(categoryHeading(group, category));
  if (!filtered.length) {
    results.append(note(group ? `Todavía no hay categorías de ${group.label.toLowerCase()} disponibles.` : 'Todavía no hay categorías disponibles.'));
    return;
  }
  if (!category && selected) {
    results.append(note('La categoría seleccionada ya no está disponible.'));
    return;
  }
  if (!category && !group) return;
  results.replaceChildren(note('Cargando productos…'));
  const { items: products } = await publicApi(url('/productos', { categoriaId: category?.id }), context.signal);
  if (!context.current()) return;
  const ids = new Set(category ? [category.id] : filtered.map(item => item.id));
  const displayed = products.filter(product => ids.has(product.categoriaId));
  results.replaceChildren(list(displayed, product => productTile(product, location.hash),
    'Todavía no hay productos en esta selección.', 'cards'));
}

export async function stores(context) {
  const host = $('stores-content');
  host.replaceChildren(note('Cargando comercios…'));
  const { items } = await publicApi('/comercios', context.signal);
  if (context.current()) host.replaceChildren(list(items, storeCard, 'Todavía no hay comercios disponibles.'));
}

function favoriteButton(kind, id) {
  return button([icon('heart'), 'Guardar en favoritos'], refreshFeedback(async () => {
    await api('/favoritos', { method: 'POST', body: { tipo: kind, referenciaId: id } });
  }, 'Guardado en favoritos.'), 'btn btn-white icon-action');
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
  const credit = await productPhotoCredit(item);
  if (!context.current()) return;
  const source = typeof credit?.pagina === 'string' && credit.pagina.startsWith('https://commons.wikimedia.org/wiki/')
    ? el('small', { class: 'product-photo-credit' }, 'Fotografía: ', el('a', {
      href: credit.pagina, target: '_blank', rel: 'noopener noreferrer',
    }, [credit.autor, credit.licencia].filter(Boolean).join(' · ') || 'Wikimedia Commons')) : null;
  const purchase = item.stock > 0 ? form([
    field('cantidad', 'Cantidad', { type: 'number', required: true, min: 1, max: Math.min(99, item.stock), step: 1, value: 1 }),
  ], 'Agregar al carrito', async data => {
    await api('/carrito/items/' + idPath(item.id), { method: 'PUT', body: { cantidad: Number(data.get('cantidad')) } });
    toast('Producto agregado al carrito.');
  }) : el('p', {}, 'Agotado');
  host.replaceChildren(el('div', { class: 'detail-main' },
    el('div', { class: 'product-photo' }, media('detail-img', item.imagenUrl, item.nombre), source),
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
