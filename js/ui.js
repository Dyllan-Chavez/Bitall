export const $ = id => document.getElementById(id);

export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === 'class') node.className = value;
    else if (key === 'data') Object.assign(node.dataset, value);
    else if (key.startsWith('on') && typeof value === 'function') node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? '' : value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) node.append(child);
  }
  return node;
}

export const icon = name => el('img', { class: `icon i-${name}`, src: `assets/icons/icon-${name}.svg`, alt: '', 'aria-hidden': 'true' });
export const link = (label, href, className = 'btn') => el('a', { class: className, href }, label);
export const button = (label, onClick, className = 'btn') => el('button', { class: className, type: 'button', onclick: onClick }, label);
export const money = value => new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 2 }).format(value ?? 0);
export function date(value) {
  const timestamp = value ? new Date(value) : null;
  return timestamp && !Number.isNaN(timestamp.getTime())
    ? new Intl.DateTimeFormat('es-CO', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Bogota' }).format(timestamp) : '';
}
export const note = (message, error = false) => el('p', { class: `view-note${error ? ' is-error' : ''}`, role: 'status' }, message);
export const list = (items, render, empty, className = 'rows') => items.length
  ? el('ul', { class: className }, items.map(item => el('li', {}, render(item)))) : note(empty);
export const normalize = value => String(value ?? '').normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();

export function message(element, value, error = false) {
  element.textContent = value;
  element.hidden = !value;
  element.classList.toggle('is-error', error);
}

let toastTimer;
export function toast(value) {
  const box = $('feedback');
  box.firstElementChild.textContent = value;
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, 4500);
}

export function errorText(error) {
  if (error.code?.startsWith('auth/')) return 'Tu sesión necesita una nueva validación. Vuelve a iniciar sesión.';
  return error.message && !(error instanceof TypeError) ? error.message : 'No se pudo completar la operación.';
}

export function bindForm(form, action, feedback = form.querySelector('.form-feedback')) {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (form.dataset.busy) return;
    form.dataset.busy = 'true';
    const controls = [...form.querySelectorAll('button:not(:disabled)')];
    controls.forEach(control => { control.disabled = true; });
    message(feedback, 'Guardando…');
    try {
      await action(new FormData(form), form);
      message(feedback, '');
    } catch (error) {
      message(feedback, errorText(error), true);
    } finally {
      delete form.dataset.busy;
      controls.forEach(control => { control.disabled = false; });
    }
  });
}

export function field(key, label, { value = '', type = 'text', options, wide = false, ...attrs } = {}) {
  const input = options
    ? el('select', { name: key, ...attrs }, options.map(option => el('option', { value: option.value }, option.label)))
    : type === 'textarea'
      ? el('textarea', { name: key, ...attrs })
      : el('input', { name: key, type, ...attrs });
  if (type === 'checkbox') input.checked = Boolean(value);
  else input.value = value ?? '';
  return el('label', { class: `field${wide ? ' field-wide' : ''}${type === 'checkbox' ? ' field-check' : ''}` },
    type === 'checkbox' ? [input, el('span', {}, label)] : [el('span', {}, label), input]);
}

export function form(fields, label, action, className = 'edit-form') {
  const node = el('form', { class: className }, fields,
    el('p', { class: 'form-feedback', role: 'status', hidden: true }),
    el('div', { class: 'view-actions' }, el('button', { type: 'submit', class: 'btn' }, label)));
  bindForm(node, action);
  return node;
}

export function storeFields(store = {}, { auth = false } = {}) {
  const prefix = auth ? 'comercio-' : '';
  const rows = [
    ['nombre', 'Nombre del comercio', { minlength: 2, maxlength: 160, required: true }],
    ['categoria', 'Categoría comercial', { minlength: 2, maxlength: 160, required: true }],
    ['descripcion', 'Descripción de la actividad', { type: 'textarea', minlength: 2, maxlength: 600, required: true, wide: true }],
    ['telefono', 'Número de contacto', { type: 'tel', minlength: 7, maxlength: 30, required: true }],
    ['ciudad', 'Ciudad', { minlength: 2, maxlength: 160, required: true }],
    ['direccion', 'Dirección o referencia', { minlength: 2, maxlength: 160, required: true }],
  ];
  return el('div', { class: 'fields-grid' },
    rows.map(([key, label, attrs]) => field(prefix + key, label, { value: store[key], ...attrs })),
    field(prefix + 'lat', 'Latitud (opcional)', { type: 'number', step: 'any', min: -90, max: 90, value: store.ubicacion?.lat }),
    field(prefix + 'lng', 'Longitud (opcional)', { type: 'number', step: 'any', min: -180, max: 180, value: store.ubicacion?.lng }));
}

export function storeValues(data, prefix = '') {
  const store = {};
  for (const key of ['nombre', 'categoria', 'descripcion', 'telefono', 'ciudad', 'direccion']) {
    store[key] = data.get(prefix + key)?.trim();
  }
  const lat = data.get(prefix + 'lat');
  const lng = data.get(prefix + 'lng');
  if (Boolean(lat) !== Boolean(lng)) throw new Error('Completa la latitud y la longitud del comercio.');
  if (lat && Number(lat) === 0 && Number(lng) === 0) throw new Error('Introduce las coordenadas reales del comercio.');
  store.ubicacion = lat ? { lat: Number(lat), lng: Number(lng) } : null;
  if (!/^\+?[0-9 ()-]+$/.test(store.telefono) || !/^\d{7,15}$/.test(store.telefono.replace(/\D/g, ''))) {
    throw new Error('Introduce un número de contacto válido.');
  }
  return store;
}

function imageUrl(value) {
  if (typeof value !== 'string') return '';
  try {
    const parsed = new URL(value);
    return parsed.protocol === 'https:' && !parsed.username && !parsed.password ? parsed.href : '';
  } catch {
    return '';
  }
}

export function avatar(className, value) {
  const fallback = 'assets/images/usuario-default.png';
  const image = el('img', { class: className, src: imageUrl(value) || fallback, alt: '', referrerpolicy: 'no-referrer' });
  image.addEventListener('error', () => { image.src = fallback; }, { once: true });
  return image;
}

export function media(className, value, title = '') {
  const local = typeof value === 'string' && /^\/assets\/images\/categorias\/[a-z0-9-]+\.jpg$/.test(value);
  const src = local ? value : imageUrl(value);
  const box = el('span', { class: `${className}${src ? '' : ' media-placeholder'}`, 'aria-hidden': !src ? 'true' : null });
  if (src) {
    const image = el('img', { src, alt: title, loading: 'lazy', referrerpolicy: 'no-referrer' });
    image.addEventListener('error', () => { image.remove(); box.classList.add('media-placeholder'); }, { once: true });
    box.append(image);
  }
  return box;
}

export function refreshFeedback(action, text) {
  return async event => {
    const node = event.currentTarget;
    node.disabled = true;
    try {
      await action();
      toast(text);
    } catch (error) {
      toast(errorText(error));
    } finally {
      node.disabled = false;
    }
  };
}
