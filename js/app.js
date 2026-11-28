import { home, bindCatalog, categories, product, store, stores } from './catalog.js';
import { admin, seller } from './management.js';
import { bindSession, configureRegistration, loginNotice, ready, session } from './session.js';
import { bindShopping, cart, closeChat, favorites, messages, notifications, orders, profile } from './shopping.js';
import { $, button, errorText, note, toast } from './ui.js';

const publicPages = ['landing', 'login', 'roles', 'registro'];
const views = {
  inicio: [home, 'home-results'], categorias: [categories, 'category-results'],
  favoritos: [favorites, 'favorites-content'], pedidos: [orders, 'orders-content'],
  carrito: [cart, 'cart-content'], usuarios: [stores, 'stores-content'],
  mensajes: [messages, 'messages-content'], notificaciones: [notifications, 'notifications-content'],
  config: [profile, 'profile-content'], producto: [product, 'product-content'],
  comercio: [store, 'store-content'], admin: [admin, 'admin-content'], vendedor: [seller, 'seller-content'],
};
let active;
let nextPage;
let routeRequest;

function navigate(hash, replace = false) {
  if (hash === location.hash) {
    render();
    return;
  }
  if (replace) {
    history.replaceState(null, '', hash);
    render();
  } else {
    location.hash = hash;
  }
}

function show(page) {
  if (active?.id !== page) {
    active?.classList.remove('is-current');
    active = $(page);
    active.classList.add('is-current');
    active.scrollTop = 0;
    active.tabIndex = -1;
    active.focus({ preventScroll: true });
  }
}

function render() {
  const [requested, query] = (location.hash.slice(1) || 'landing').split(/\?(.*)/s);
  const params = new URLSearchParams(query);
  const isPublic = publicPages.includes(requested);
  const validView = Object.hasOwn(views, requested);
  const page = isPublic || validView ? requested : 'landing';
  routeRequest?.abort();
  closeChat();
  const controller = new AbortController();
  routeRequest = controller;
  const context = { params, signal: controller.signal, current: () => routeRequest === controller && !controller.signal.aborted };

  if (!isPublic && validView) {
    if (!ready) {
      show('landing');
      return;
    }
    if (!session) {
      nextPage = location.hash;
      navigate('#login', true);
      loginNotice('Inicia sesión para acceder a BITALL.');
      return;
    }
    if (page === 'admin' && !session.permisos.admin) {
      navigate('#config', true);
      toast('Tu cuenta no tiene acceso a administración.');
      return;
    }
    if (page === 'vendedor' && !session.permisos.vendedor) {
      navigate('#config', true);
      toast('Tu cuenta no tiene permiso de vendedor activo.');
      return;
    }
    if (!session.usuario && page !== 'config' && !(page === 'admin' && session.permisos.admin)) {
      navigate(session.permisos.admin ? '#admin' : '#login', true);
      if (!session.permisos.admin) loginNotice('Selecciona Crear cuenta para completar tu perfil en BITALL.');
      return;
    }
  } else if (ready && (session?.usuario || session?.permisos.admin) && (page !== 'registro' || session.usuario)) {
    navigate(session.permisos.admin ? '#admin' : '#inicio', true);
    return;
  }

  if (page === 'registro') {
    const kind = params.get('tipo');
    if (kind !== 'comprador' && kind !== 'vendedor') {
      navigate('#roles', true);
      return;
    }
    configureRegistration(kind);
  }
  show(page);
  if (!validView) return;
  const [handler, host] = views[page];
  void Promise.resolve().then(() => {
    if (context.current()) return handler(context);
  }).catch(error => {
    if (!context.current() || error.name === 'AbortError') return;
    $(host).replaceChildren(note(errorText(error), true), button('Reintentar', render));
  });
}

active = document.querySelector('.panel.is-current');
bindCatalog();
bindShopping();
bindSession({
  render,
  navigate,
  clearRedirect() {
    nextPage = null;
    for (const [, host] of Object.values(views)) $(host).replaceChildren();
    $('chat-messages').replaceChildren();
    $('home-search-input').value = '';
  },
  finishPath() {
    const target = nextPage;
    nextPage = null;
    return target;
  },
});
window.addEventListener('hashchange', render);
render();
