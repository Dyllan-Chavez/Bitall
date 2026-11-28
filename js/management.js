import { api, idPath, publicApi, url } from './api.js';
import { session } from './session.js';
import { orderInfo, statuses, transitions } from './shopping.js';
import { $, button, date, el, field, form, link, list, money, normalize, note, refreshFeedback, storeFields, storeValues, toast } from './ui.js';

const labels = {
  dashboard: 'Resumen', usuarios: 'Usuarios', vendedores: 'Vendedores', comercios: 'Comercios',
  productos: 'Productos', categorias: 'Categorías', pedidos: 'Pedidos', resenas: 'Reseñas',
  solicitudesPendientes: 'Solicitudes pendientes',
};
const adminTabs = ['dashboard', 'usuarios', 'vendedores', 'comercios', 'productos', 'categorias', 'pedidos', 'resenas'];
const sellerTabs = ['comercios', 'productos', 'pedidos'];
const sellerStatuses = { pendiente: 'Pendiente', aprobada: 'Aprobada', rechazada: 'Rechazada' };

function values(entries) {
  return el('dl', { class: 'management-data' }, entries
    .filter(([, value]) => value !== null && value !== undefined && value !== '')
    .map(([label, value]) => el('div', {}, el('dt', {}, label), el('dd', {}, value))));
}

function editor(title, content) {
  return el('details', { class: 'view-stack' }, el('summary', {}, title), content);
}

function choices(items) {
  return items.map(item => ({ value: item.id, label: item.nombre + (item.activa === false || item.activo === false ? ' (inactivo)' : '') }));
}

function boolStatus(record, field) {
  return record[field] === true ? 'si' : 'no';
}

function state(resource, item) {
  if (resource === 'vendedores' || resource === 'pedidos') return item.estado;
  const field = { categorias: 'activa', productos: 'disponible', resenas: 'visible' }[resource] || 'activo';
  return boolStatus(item, field);
}

function filtering(resource, items, render, owner) {
  const filters = resource === 'vendedores' ? sellerStatuses : resource === 'pedidos' ? statuses
    : resource === 'resenas' ? { si: 'Visibles', no: 'Ocultas' }
    : resource === 'productos' ? { si: 'Disponibles', no: 'Retirados' } : { si: 'Activos', no: 'Inactivos' };
  const search = field('buscar', 'Buscar', { type: 'search', maxlength: 120 });
  const filter = field('estado', 'Estado', { options: [
    { value: '', label: 'Todos' },
    ...Object.entries(filters).map(([value, label]) => ({ value, label })),
  ] });
  const results = el('div', { 'aria-live': 'polite' });
  const searchInput = search.querySelector('input');
  const stateInput = filter.querySelector('select');

  function show() {
    const words = normalize(searchInput.value).trim().split(/\s+/);
    const filtered = items.filter(item => (!owner || owner === item.propietarioId)
      && (!stateInput.value || state(resource, item) === stateInput.value)
      && words.every(word => normalize(JSON.stringify(item)).includes(word)));
    results.replaceChildren(list(filtered, render, 'No hay registros que coincidan.'));
  }
  searchInput.addEventListener('input', show);
  stateInput.addEventListener('change', show);
  show();
  return [
    el('div', { class: 'fields-grid' }, search, filter),
    owner && el('div', { class: 'view-actions' }, link('Ver todos los comercios', '#admin?vista=comercios', 'btn btn-white')),
    results,
  ];
}

function confirmAction(label, question, action, success) {
  return button(label, async event => {
    if (window.confirm(question)) await refreshFeedback(action, success)(event);
  }, 'btn btn-white');
}

function patchToggle(setting, item, key, context, labels) {
  const next = item[key] !== true;
  const action = next ? labels[0] : labels[1];
  return confirmAction(action, `¿${action}?`, async () => {
    await api(setting + '/' + idPath(item.id), { method: 'PATCH', body: { [key]: next } });
    await context.refresh();
  }, 'Estado actualizado.');
}

function storeEdit(item, context) {
  return form([storeFields(item)], 'Guardar comercio', async data => {
    await api(context.path + '/' + idPath(item.id), { method: 'PATCH', body: storeValues(data) });
    await context.refresh();
    toast('Comercio actualizado.');
  });
}

function productEdit(item, context) {
  const categories = choices(context.categories);
  if (item?.categoriaId && !categories.some(category => category.value === item.categoriaId)) {
    categories.unshift({ value: item.categoriaId, label: 'Categoría actual (inactiva o sin vínculo)' });
  }
  const inputs = [
    field('nombre', 'Nombre', { minlength: 2, maxlength: 100, required: true, value: item?.nombre }),
    field('precio', 'Precio en COP', { type: 'number', step: 'any', min: 0, max: 1000000000, required: true, value: item?.precio }),
    field('stock', 'Inventario', { type: 'number', min: 0, max: 1000000, required: true, value: item?.stock }),
    field('categoriaId', 'Categoría', { value: item?.categoriaId, options: [{ value: '', label: 'Selecciona una categoría' }, ...categories], required: true }),
    !item && field('comercioId', 'Comercio', { options: [{ value: '', label: 'Selecciona un comercio' }, ...choices(context.stores)], required: true }),
    field('imagenUrl', 'URL HTTPS de imagen (opcional)', { type: 'url', maxlength: 1500, value: item?.imagenUrl?.startsWith('https:') ? item.imagenUrl : '' }),
    field('descripcion', 'Descripción', { type: 'textarea', maxlength: 1000, value: item?.descripcion, wide: true }),
    field('disponible', 'Disponible en el catálogo', { type: 'checkbox', value: item?.disponible ?? true }),
  ].filter(Boolean);
  return form([el('div', { class: 'fields-grid' }, inputs)], item ? 'Guardar producto' : 'Crear producto', async data => {
    const body = Object.fromEntries(data);
    body.precio = Number(body.precio);
    body.stock = Number(body.stock);
    body.disponible = data.has('disponible');
    const path = item ? context.path + '/' + idPath(item.id) : context.path;
    await api(path, { method: item ? 'PATCH' : 'POST', body });
    await context.refresh();
    toast(item ? 'Producto actualizado.' : 'Producto creado.');
  });
}

function categoryEdit(item, context) {
  const groups = [
    { value: '', label: 'Según el nombre' }, { value: 'comida', label: 'Comida' },
    { value: 'bebidas', label: 'Bebidas' }, { value: 'postres', label: 'Postres' },
    { value: 'artesanias', label: 'Artesanías' }, { value: 'otros', label: 'Otros' },
  ];
  return form([el('div', { class: 'fields-grid' },
    field('nombre', 'Nombre', { minlength: 2, maxlength: 100, required: true, value: item?.nombre }),
    field('orden', 'Orden', { type: 'number', min: 0, max: 10000, required: true, value: item?.orden ?? 0 }),
    field('icono', 'Icono del catálogo (opcional)', { maxlength: 80, value: item?.icono }),
    field('grupo', 'Grupo del mapa', { options: groups, value: item?.grupo }),
    field('descripcion', 'Descripción', { type: 'textarea', maxlength: 500, value: item?.descripcion, wide: true }),
    field('activa', 'Mostrar categoría', { type: 'checkbox', value: item?.activa ?? true }),
  )], item ? 'Guardar categoría' : 'Crear categoría', async data => {
    const body = Object.fromEntries(data);
    body.orden = Number(body.orden);
    body.activa = data.has('activa');
    await api(item ? context.path + '/' + idPath(item.id) : context.path, { method: item ? 'PATCH' : 'POST', body });
    await context.refresh();
    toast(item ? 'Categoría actualizada.' : 'Categoría creada.');
  });
}

function userCard(item, context) {
  return [
    values([['Correo', item.correo], ['Perfil', item.rol], ['Estado', item.activo ? 'Activo' : 'Desactivado'],
      ['Fecha de registro', date(item.fechaRegistro)], ['UID', item.id]]),
    editor('Editar nombre', form([
      field('nombre', 'Nombre', { required: true, minlength: 2, maxlength: 100, value: item.nombre }),
    ], 'Guardar', async data => {
      await api(context.path + '/' + idPath(item.id), { method: 'PATCH', body: { nombre: data.get('nombre') } });
      await context.refresh();
      toast('Perfil actualizado.');
    })),
    item.id !== session?.usuario?.id && el('div', { class: 'view-actions' },
      patchToggle(context.path, item, 'activo', context, ['Activar cuenta', 'Desactivar cuenta'])),
  ];
}

function sellerCard(item, context) {
  const store = item.comercio || {};
  const path = context.path + '/' + idPath(item.id) + '/decision';
  const decision = item.estado === 'pendiente' ? [
    confirmAction('Aprobar solicitud', '¿Aprobar la solicitud y habilitar el comercio?', async () => {
      await api(path, { method: 'PATCH', body: { estado: 'aprobada' } });
      await context.refresh();
    }, 'Solicitud aprobada.'),
    editor('Rechazar solicitud', form([
      field('motivoRechazo', 'Motivo del rechazo', { type: 'textarea', minlength: 3, maxlength: 400, required: true }),
    ], 'Confirmar rechazo', async data => {
      await api(path, { method: 'PATCH', body: { estado: 'rechazada', motivoRechazo: data.get('motivoRechazo') } });
      await context.refresh();
      toast('Solicitud rechazada.');
    })),
  ] : item.estado === 'aprobada' ? [patchToggle(context.path, item, 'activo', context, ['Activar vendedor', 'Desactivar vendedor'])] : [];
  return [
    values([['Solicitud', sellerStatuses[item.estado]], ['Vendedor habilitado', item.activo ? 'Sí' : 'No'],
      ['Solicitada', date(item.fechaSolicitud)], ['Cuenta responsable', item.id],
      ['Comercio solicitado', store.nombre], ['Categoría comercial', store.categoria], ['Contacto', store.telefono],
      ['Ciudad', store.ciudad], ['Dirección', store.direccion],
      ['Ubicación', store.ubicacion && `${store.ubicacion.lat}, ${store.ubicacion.lng}`],
      ['Motivo de rechazo', item.motivoRechazo]]),
    store.descripcion && el('p', {}, store.descripcion),
    el('div', { class: 'view-actions' },
      link('Ver comercios asociados', url('#admin', { vista: 'comercios', propietario: item.id }), 'btn btn-white'),
      decision),
  ];
}

function storeCard(item, context) {
  return [
    values([['Categoría', item.categoria], ['Ciudad', item.ciudad], ['Dirección', item.direccion],
      ['Teléfono', item.telefono], ['Estado', item.activo ? 'Activo' : 'Desactivado'],
      ['Propietario', context.admin ? item.propietarioId : null],
      ['Ubicación', item.ubicacion && `${item.ubicacion.lat}, ${item.ubicacion.lng}`]]),
    editor('Editar comercio', storeEdit(item, context)),
    context.admin && el('div', { class: 'view-actions' },
      patchToggle(context.path, item, 'activo', context, ['Activar comercio', 'Desactivar comercio'])),
  ];
}

function productCard(item, context) {
  return [
    values([['Precio', money(item.precio)], ['Inventario', String(item.stock ?? 0)],
      ['Comercio', context.stores.find(store => store.id === item.comercioId)?.nombre || item.comercioId],
      ['Disponibilidad', item.disponible ? 'Disponible' : 'Retirado']]),
    editor('Editar producto', productEdit(item, context)),
    item.disponible && el('div', { class: 'view-actions' }, confirmAction('Retirar producto', '¿Retirar este producto del catálogo?', async () => {
      await api(context.path + '/' + idPath(item.id), { method: 'DELETE' });
      await context.refresh();
    }, 'Producto retirado.')),
  ];
}

function categoryCard(item, context) {
  return [
    values([['Orden', String(item.orden ?? 0)], ['Estado', item.activa ? 'Activa' : 'Desactivada'], ['Descripción', item.descripcion]]),
    editor('Editar categoría', categoryEdit(item, context)),
    el('div', { class: 'view-actions' },
      patchToggle(context.path, item, 'activa', context, ['Activar categoría', 'Desactivar categoría']),
      confirmAction('Eliminar categoría', '¿Eliminar esta categoría si no tiene productos relacionados?', async () => {
        await api(context.path + '/' + idPath(item.id), { method: 'DELETE' });
        await context.refresh();
      }, 'Categoría eliminada.')),
  ];
}

function orderCard(item, context) {
  const next = transitions[item.estado] ?? [];
  return [
    values([['Comercio', item.comercioId], ['Comprador', item.compradorId]]), orderInfo(item),
    next.length ? form([
      field('estado', 'Nuevo estado', { required: true, options: [
        { value: '', label: 'Selecciona un estado' },
        ...next.map(value => ({ value, label: statuses[value] })),
      ] }),
    ], 'Actualizar pedido', async data => {
      const estado = data.get('estado');
      if (estado === 'cancelado' && !window.confirm('¿Cancelar este pedido?')) return;
      await api(context.path + '/' + idPath(item.id), { method: 'PATCH', body: { estado } });
      await context.refresh();
      toast('Pedido actualizado.');
    }) : null,
  ];
}

function reviewCard(item, context) {
  return [
    values([['Calificación', `${item.calificacion} de 5`], ['Fecha', date(item.fechaCreacion)],
      ['Comercio', item.comercioId], ['Pedido', item.pedidoId], ['Estado', item.visible ? 'Visible' : 'Oculta']]),
    el('p', {}, item.comentario),
    el('div', { class: 'view-actions' }, patchToggle(context.path, item, 'visible', context, ['Mostrar reseña', 'Ocultar reseña'])),
  ];
}

const renderers = { usuarios: userCard, vendedores: sellerCard, comercios: storeCard, productos: productCard,
  categorias: categoryCard, pedidos: orderCard, resenas: reviewCard };

async function management(context, admin) {
  const route = admin ? 'admin' : 'vendedor';
  const tabs = admin ? adminTabs : sellerTabs;
  const tab = context.params.get('vista');
  const resource = tabs.includes(tab) ? tab : tabs[0];
  const host = $(admin ? 'admin-content' : 'seller-content');
  const tools = $(admin ? 'admin-tools' : 'seller-tools');
  const toBuyer = session?.usuario ? link('Volver a comprar', '#inicio', 'btn btn-white') : link('Completar perfil', '#registro?tipo=comprador', 'btn btn-white');
  tools.replaceChildren(toBuyer, link('Mi cuenta', '#config', 'btn btn-white'),
    ...tabs.map(view => el('a', { class: 'btn management-link', href: url('#' + route, { vista: view }),
      'aria-current': view === resource ? 'page' : null }, labels[view])));
  const options = { signal: context.signal };
  const path = `/${route}/${resource}`;
  host.replaceChildren(note('Cargando información…'));
  if (resource === 'dashboard') {
    const result = await api(path, options);
    if (context.current()) host.replaceChildren(el('div', { class: 'metric-grid' },
      ['usuarios', 'vendedores', 'comercios', 'productos', 'solicitudesPendientes', 'categorias', 'pedidos', 'resenas']
        .map(key => el('article', { class: 'view-box' }, el('strong', {}, String(result[key])), el('p', {}, labels[key])))));
    return;
  }
  const [data, stores, categories] = await Promise.all([
    api(path, options),
    resource === 'productos' ? api(`/${route}/comercios`, options) : { items: [] },
    resource === 'productos' ? (admin ? api('/admin/categorias', options) : publicApi('/categorias', context.signal)) : { items: [] },
  ]);
  if (!context.current()) return;
  const local = { admin, path, stores: stores.items, categories: categories.items,
    refresh: () => context.current() ? management(context, admin) : undefined };
  const create = resource === 'productos'
    ? (stores.items.length && categories.items.length ? editor('Nuevo producto', productEdit(null, local))
      : note('Necesitas al menos un comercio y una categoría para crear productos.'))
    : resource === 'categorias' && editor('Nueva categoría', categoryEdit(null, local));
  const heading = item => item.nombre || (resource === 'pedidos' ? `Pedido ${item.id.slice(0, 10)}`
    : resource === 'resenas' ? 'Reseña del comercio' : item.id);
  const owner = admin && resource === 'comercios' ? context.params.get('propietario') : null;
  host.replaceChildren(
    ...(create ? [el('section', { class: 'view-box' }, create)] : []),
    ...filtering(resource, data.items, item => el('article', { class: 'view-box view-stack' },
      el('h2', {}, heading(item)), renderers[resource](item, local)), owner).filter(Boolean));
}

export const admin = context => management(context, true);
export const seller = context => management(context, false);
