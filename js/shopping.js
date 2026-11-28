import { api, currentUser, idPath, url } from './api.js';
import { reloadSession, session } from './session.js';
import { $, avatar, bindForm, button, date, el, errorText, field, form, icon, link, list, media, money, note, refreshFeedback, storeFields, storeValues, toast } from './ui.js';

export const statuses = {
  pendiente: 'Pendiente', confirmado: 'Confirmado', en_preparacion: 'En preparación',
  listo: 'Listo', entregado: 'Entregado', cancelado: 'Cancelado',
};
export const transitions = {
  pendiente: ['confirmado', 'cancelado'], confirmado: ['en_preparacion', 'cancelado'],
  en_preparacion: ['listo', 'cancelado'], listo: ['entregado', 'cancelado'],
};
let chat;
let chatTimer;
let chatController;

async function load(context, host, path, text, options = {}) {
  host.replaceChildren(note(text));
  return api(path, { signal: context.signal, ...options });
}

export async function favorites(context) {
  const host = $('favorites-content');
  const { items } = await load(context, host, '/favoritos', 'Cargando favoritos…');
  if (!context.current()) return;
  host.replaceChildren(list(items, favorite => {
    const entry = favorite.referencia;
    const target = favorite.tipo === 'producto' ? 'producto' : 'comercio';
    const href = url('#' + target, { id: favorite.referenciaId, volver: '#favoritos' });
    return el('article', { class: 'row-card' },
      entry && target === 'producto' ? media('thumb', entry.imagenUrl) : null,
      el('div', { class: 'meta' }, el('h3', {}, entry ? link(entry.nombre, href, '') : 'Elemento no disponible'),
        el('small', {}, favorite.tipo === 'producto' ? 'Producto' : 'Comercio')),
      button([icon('heart'), 'Quitar'], refreshFeedback(async () => {
        await api('/favoritos/' + idPath(favorite.id), { method: 'DELETE' });
        if (context.current()) await favorites(context);
      }, 'Quitado de favoritos.'), 'btn btn-white icon-action'));
  }, 'Todavía no tienes favoritos.'));
}

function cartEntry(item, context) {
  const product = item.producto;
  const path = '/carrito/items/' + idPath(item.productoId);
  const title = product ? link(product.nombre, url('#producto', { id: product.id, volver: '#carrito' }), '') : 'Producto no disponible';
  return el('article', { class: 'view-box view-stack' },
    el('div', { class: 'view-actions' }, product && media('thumb', product.imagenUrl), el('div', {},
      el('h3', {}, title),
      el('p', {}, product ? `${money(product.precio)} por unidad` : 'Retira este producto para continuar.'))),
    product && product.stock > 0
      ? form([field('cantidad', 'Cantidad', { type: 'number', value: item.cantidad, min: 1, max: Math.min(product.stock, 99), required: true })],
        'Actualizar cantidad', async data => {
          await api(path, { method: 'PUT', body: { cantidad: Number(data.get('cantidad')) } });
          if (context.current()) await cart(context);
          toast('Cantidad actualizada.');
        })
      : product && note('Inventario agotado.'),
    el('div', { class: 'view-actions' }, button('Quitar del carrito', refreshFeedback(async () => {
      await api(path, { method: 'DELETE' });
      if (context.current()) await cart(context);
    }, 'Producto quitado.'), 'btn btn-white')));
}

function checkoutForm(id) {
  let retryKey;
  let retryBody;
  const node = form([
    field('metodoEntrega', 'Entrega', { value: 'recogida', options: [
      { value: 'recogida', label: 'Recoger en el comercio' }, { value: 'domicilio', label: 'A domicilio' },
    ] }),
    field('direccionEntrega', 'Dirección de entrega', { minlength: 5, maxlength: 220, autocomplete: 'street-address' }),
    field('observaciones', 'Observaciones (opcional)', { type: 'textarea', maxlength: 400 }),
  ], 'Confirmar pedido', async data => {
    const order = { comercioId: id, metodoEntrega: data.get('metodoEntrega'),
      direccionEntrega: data.get('direccionEntrega')?.trim() ?? '', observaciones: data.get('observaciones').trim() };
    if (!retryKey || JSON.stringify(order) !== retryBody) {
      retryKey = crypto.randomUUID();
      retryBody = JSON.stringify(order);
    }
    await api('/pedidos', { method: 'POST', body: { ...order, claveSolicitud: retryKey } });
    toast('Pedido registrado.');
    location.hash = 'pedidos';
  });
  const delivery = node.elements.metodoEntrega;
  const address = node.elements.direccionEntrega;
  function toggleAddress() {
    address.disabled = delivery.value !== 'domicilio';
    address.required = !address.disabled;
    address.closest('label').hidden = address.disabled;
  }
  delivery.addEventListener('change', toggleAddress);
  toggleAddress();
  return node;
}

export async function cart(context) {
  const host = $('cart-content');
  const { items } = await load(context, host, '/carrito', 'Cargando carrito…');
  if (!context.current()) return;
  if (!items.length) {
    host.replaceChildren(note('Tu carrito está vacío.'), el('div', { class: 'view-actions' }, link('Explorar productos', '#categorias')));
    return;
  }
  const groups = new Map();
  for (const item of items) {
    if (!groups.has(item.comercioId)) groups.set(item.comercioId, []);
    groups.get(item.comercioId).push(item);
  }
  host.replaceChildren(...[...groups].map(([id, entries]) => {
    const store = entries.find(item => item.comercio)?.comercio;
    const available = entries.every(item => item.producto && item.producto.stock >= item.cantidad);
    const estimated = entries.reduce((sum, item) => sum + (item.producto?.precio ?? 0) * item.cantidad, 0);
    return el('section', { class: 'view-box view-stack' }, el('h2', {}, store?.nombre || 'Comercio no disponible'),
      list(entries, item => cartEntry(item, context), ''),
      available ? el('strong', {}, `Total estimado ${money(estimated)}`) : note('Ajusta o retira los productos que ya no estén disponibles.'),
      available && checkoutForm(id));
  }));
}

export function orderInfo(order) {
  return el('div', { class: 'view-stack' },
    el('div', { class: 'view-actions' },
      el('strong', {}, money(order.total)), el('span', { class: `status${order.estado === 'entregado' ? ' done' : ''}` }, statuses[order.estado] || order.estado)),
    el('p', {}, [date(order.fechaCreacion), order.metodoEntrega === 'domicilio' ? 'Domicilio' : 'Recogida'].filter(Boolean).join(' · ')),
    order.direccionEntrega && el('p', {}, order.direccionEntrega),
    order.observaciones && el('p', {}, order.observaciones),
    list(order.items ?? [], item => el('span', {}, `${item.cantidad} × ${item.nombre} · ${money(item.subtotal)}`), 'Sin productos registrados.'));
}

export async function orders(context) {
  const host = $('orders-content');
  host.replaceChildren(note('Cargando pedidos…'));
  const [orderResult, reviews] = await Promise.all([
    api('/pedidos', { signal: context.signal }), api('/resenas/me', { signal: context.signal }),
  ]);
  if (!context.current()) return;
  const reviewed = new Set(reviews.items.map(review => review.pedidoId));
  host.replaceChildren(list(orderResult.items, order => el('article', { class: 'view-box view-stack' },
    orderInfo(order),
    order.estado === 'pendiente' ? el('div', { class: 'view-actions' }, button('Cancelar pedido', async event => {
      if (!window.confirm('¿Cancelar este pedido?')) return;
      await refreshFeedback(async () => {
        await api('/pedidos/' + idPath(order.id), { method: 'PATCH', body: { estado: 'cancelado' } });
        if (context.current()) await orders(context);
      }, 'Pedido cancelado.')(event);
    }, 'btn btn-white')) : null,
    order.estado === 'entregado' && !reviewed.has(order.id) ? form([
      field('calificacion', 'Calificación', { type: 'number', step: 1, min: 1, max: 5, value: 5, required: true }),
      field('comentario', 'Reseña', { type: 'textarea', minlength: 2, maxlength: 1000, required: true }),
    ], 'Publicar reseña', async data => {
      await api('/resenas', { method: 'POST', body: {
        pedidoId: order.id, calificacion: Number(data.get('calificacion')), comentario: data.get('comentario'),
      } });
      if (context.current()) await orders(context);
      toast('Reseña publicada.');
    }) : null,
    reviewed.has(order.id) && el('p', {}, 'Reseña enviada.')), 'Todavía no tienes pedidos.'));
}

export async function notifications(context) {
  const host = $('notifications-content');
  const { items } = await load(context, host, '/notificaciones', 'Cargando notificaciones…');
  if (!context.current()) return;
  host.replaceChildren(list(items, item => el('article', { class: `view-box view-stack notice${item.leida ? '' : ' is-unread'}` },
    el('h3', {}, item.titulo), el('p', {}, item.mensaje), el('small', {}, date(item.fechaCreacion)),
    el('div', { class: 'view-actions' }, item.tipo === 'pedido' && link('Ver pedidos', '#pedidos', 'btn btn-white'),
      !item.leida && button('Marcar como leída', refreshFeedback(async () => {
        await api('/notificaciones/' + idPath(item.id), { method: 'PATCH', body: {} });
        if (context.current()) await notifications(context);
      }, 'Marcada como leída.')))), 'Todavía no tienes notificaciones.'));
}

async function pullChat(active, initial = false) {
  if (!active || chat !== active || !$('chat-dialog').open) return;
  chatController?.abort();
  const controller = new AbortController();
  chatController = controller;
  const log = $('chat-messages');
  if (initial) log.replaceChildren(el('p', { class: 'msgs-empty' }, 'Cargando conversación…'));
  try {
    const { items } = await api(url('/mensajes', { comercioId: active.store, compradorId: active.buyer }), { signal: controller.signal });
    if (chat !== active || controller.signal.aborted) return;
    const last = items.at(-1)?.id || '';
    if (!initial && last === active.last) return;
    active.last = last;
    log.replaceChildren(...(items.length ? items.map(item =>
      el('p', { class: `bubble${item.remitenteId === currentUser()?.uid ? ' bubble-own' : ''}` }, item.texto))
      : [el('p', { class: 'msgs-empty' }, 'Aún no hay mensajes. Escribe el primero.')]));
    log.scrollTop = log.scrollHeight;
  } catch (error) {
    if (error.name !== 'AbortError' && chat === active && initial) {
      log.replaceChildren(el('p', { class: 'msgs-empty' }, errorText(error)));
    }
  }
}

export async function openChat(store, buyer, title) {
  closeChat();
  chat = { store, buyer };
  $('chat-title').textContent = title || 'Mensajes';
  $('chat-form').reset();
  $('chat-feedback').hidden = true;
  $('chat-dialog').showModal();
  void pullChat(chat, true);
  chatTimer = setInterval(() => { void pullChat(chat); }, 12000);
}

export function closeChat() {
  if ($('chat-dialog').open) $('chat-dialog').close();
  clearInterval(chatTimer);
  chatController?.abort();
  chat = null;
}

export function bindShopping() {
  $('chat-close').addEventListener('click', closeChat);
  $('chat-dialog').addEventListener('cancel', event => { event.preventDefault(); closeChat(); });
  bindForm($('chat-form'), async (data, form) => {
    const active = chat;
    const text = data.get('texto').trim();
    if (!active || !text) throw new Error('Escribe un mensaje antes de enviarlo.');
    await api('/mensajes', { method: 'POST', body: {
      comercioId: active.store, ...(active.buyer ? { compradorId: active.buyer } : {}), texto: text,
    } });
    if (active === chat) {
      form.reset();
      await pullChat(active);
    }
  }, $('chat-feedback'));
}

export async function messages(context) {
  const host = $('messages-content');
  const { items } = await load(context, host, '/mensajes', 'Cargando conversaciones…');
  if (!context.current()) return;
  host.replaceChildren(list(items, item => el('article', { class: 'row-card' },
    el('div', { class: 'meta' }, el('h3', {}, item.nombre), el('small', {}, item.ultimo)),
    button('Abrir chat', () => { void openChat(item.comercioId, item.compradorId, item.nombre); }, 'btn btn-white')),
  'Todavía no tienes conversaciones. Abre un comercio para enviarle un mensaje.'));
}

function sellerSection(context) {
  const seller = session?.vendedor;
  if (seller?.estado === 'pendiente') return note('Tu solicitud de vendedor está pendiente de revisión. Puedes comprar mientras esperas.');
  if (seller?.estado === 'aprobada') {
    return session.permisos.vendedor ? link('Panel del vendedor', '#vendedor', 'cfg-row')
      : note('Tu permiso de vendedor está desactivado. Puedes seguir comprando.');
  }
  return el('section', { class: 'view-box view-stack' },
    el('h2', {}, 'Solicitar permiso de vendedor'),
    seller?.estado === 'rechazada' ? note('Solicitud rechazada. ' + (seller.motivoRechazo || ''), true) : null,
    form([
      field('nombre', 'Nombre del emprendimiento', { minlength: 2, maxlength: 100, required: true, value: seller?.nombre }),
      storeFields(seller?.comercio),
    ], seller ? 'Enviar nueva solicitud' : 'Enviar solicitud', async data => {
      await api('/vendedores/solicitudes', { method: 'POST', body: { nombre: data.get('nombre'), comercio: storeValues(data) } });
      await reloadSession();
      if (context.current()) profile(context);
      toast('Enviamos tu solicitud para revisión.');
    }));
}

export function profile(context) {
  const user = session?.usuario;
  const host = $('profile-content');
  const permissions = session?.permisos;
  host.replaceChildren(
    user && el('section', { class: 'account-hero' },
      avatar('account-photo', user.fotoUrl),
      el('div', { class: 'account-identity' },
        el('h2', {}, user.nombre), el('p', {}, user.correo),
        el('div', { class: 'account-actions' },
          el('span', { class: 'account-badge' }, 'Comprador'),
          permissions.vendedor && el('span', { class: 'account-badge' }, 'Vendedor'),
          permissions.admin && el('span', { class: 'account-badge' }, 'Administrador')))),
    permissions?.admin && accountLink('Panel de administración', '#admin', 'gear'),
    user ? el('div', { class: 'account-grid' },
      el('section', { class: 'view-box view-stack' },
        el('h2', { class: 'account-heading' }, icon('user'), 'Datos personales'),
        form([
          field('nombre', 'Nombre completo', { required: true, minlength: 2, maxlength: 100, value: user.nombre }),
          field('fotoUrl', 'URL de foto (opcional)', { type: 'url', maxlength: 1500, value: user.fotoUrl?.startsWith('https:') ? user.fotoUrl : '' }),
        ], 'Guardar perfil', async data => {
          await api('/usuarios/me', { method: 'PATCH', body: { nombre: data.get('nombre'), fotoUrl: data.get('fotoUrl') } });
          await reloadSession();
          if (context.current()) profile(context);
          toast('Perfil actualizado.');
        })),
      el('section', { class: 'view-box view-stack' },
        el('h2', { class: 'account-heading' }, icon('bag'), 'Mi actividad'),
        el('div', { class: 'account-links' },
          accountLink('Mis pedidos', '#pedidos', 'bag'), accountLink('Mis favoritos', '#favoritos', 'heart'),
          accountLink('Carrito', '#carrito', 'bag'), accountLink('Mensajes', '#mensajes', 'chat'),
          accountLink('Vendedores del barrio', '#usuarios', 'user'),
          accountLink('Notificaciones', '#notificaciones', 'gear'))),
      el('div', { class: 'account-wide' }, sellerSection(context)))
      : accountLink('Completar perfil de compra', '#registro?tipo=comprador', 'user'));
}

function accountLink(label, href, symbol) {
  return link([icon(symbol), el('span', {}, label), el('span', { class: 'account-arrow', 'aria-hidden': 'true' }, '→')],
    href, 'account-link');
}
