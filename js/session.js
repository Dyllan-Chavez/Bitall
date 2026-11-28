import { api, currentUser, loadAuth } from './api.js';
import { $, errorText, message, storeFields, storeValues, toast } from './ui.js';

export let session;
export let ready = false;
let working = false;
let observed = false;
let render;
let navigate;
let finishPath;
let clearRedirect;
let loadError = '';

const errors = {
  'auth/invalid-email': 'Introduce un correo electrónico válido.',
  'auth/invalid-credential': 'El correo o la contraseña son incorrectos.',
  'auth/user-not-found': 'El correo o la contraseña son incorrectos.',
  'auth/wrong-password': 'El correo o la contraseña son incorrectos.',
  'auth/weak-password': 'La contraseña no cumple los requisitos de seguridad.',
  'auth/password-does-not-meet-requirements': 'La contraseña no cumple los requisitos de seguridad.',
  'auth/email-already-in-use': 'Ya existe una cuenta asociada a este correo.',
  'auth/account-exists-with-different-credential': 'Este correo ya tiene una cuenta con otro método de acceso.',
  'auth/network-request-failed': 'No se pudo conectar. Revisa tu conexión e intenta nuevamente.',
  'auth/user-disabled': 'Esta cuenta está desactivada.',
  'auth/too-many-requests': 'Hay demasiados intentos. Intenta nuevamente más tarde.',
  'auth/popup-closed-by-user': 'Cerraste la ventana de Google. Puedes volver a intentarlo.',
  'auth/popup-blocked': 'Permite las ventanas emergentes para continuar con Google.',
  'auth/unauthorized-domain': 'El dominio de BITALL todavía no está autorizado para iniciar sesión con Google.',
  'auth/operation-not-allowed': 'Este método de acceso todavía no está disponible.',
};

function authMessage(error) {
  return errors[error.code] || (error.code?.startsWith('auth/')
    ? 'No pudimos validar tu cuenta. Vuelve a intentarlo.' : errorText(error));
}

export function loginNotice(text) {
  message($('login-form').querySelector('.form-feedback'), text, true);
}

function defaultPage() {
  return session?.permisos.admin ? '#admin' : '#inicio';
}

async function connect() {
  const result = await loadAuth();
  if (!observed) {
    observed = true;
    result.sdk.onAuthStateChanged(result.auth, async user => {
      if (working) return;
      session = null;
      try {
        if (user) {
          const result = await api('/sesion');
          if (currentUser()?.uid === user.uid) session = result;
        }
        loadError = '';
      } catch (error) {
        loadError = authMessage(error);
      } finally {
        ready = true;
        render();
        if (loadError) loginNotice(loadError);
      }
    });
  }
  return result;
}

function validateFields(form, google) {
  for (const input of form.elements) {
    if (!input.willValidate || (google && $('register-credentials').contains(input))) continue;
    if (input.validity.valueMissing || (input.required && !input.value.trim())) {
      input.focus();
      throw new Error('Completa todos los campos obligatorios.');
    }
    if (input.type === 'email' && (input.validity.typeMismatch || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(input.value.trim()))) {
      input.focus();
      throw new Error('Introduce un correo electrónico válido.');
    }
    if (!input.validity.valid) {
      input.focus();
      throw new Error(input.type === 'password' ? 'La contraseña debe tener al menos 6 caracteres.' : 'Revisa los datos del formulario.');
    }
  }
}

function enrollment(form) {
  const data = new FormData(form);
  const name = data.get('nombre').trim();
  if (name.length < 2 || !/\p{L}/u.test(name)) throw new Error('Introduce un nombre válido.');
  const result = { nombre: name };
  if (!$('seller-fields').disabled) {
    const business = data.get('emprendimiento').trim();
    if (business.length < 2 || !/\p{L}/u.test(business)) throw new Error('Introduce un nombre de emprendimiento válido.');
    result.solicitudVendedor = { nombre: business, comercio: storeValues(data, 'comercio-') };
  }
  return result;
}

function signedIn(restore = true) {
  const next = finishPath();
  navigate((restore && next) || defaultPage());
}

async function onLogin(result) {
  session = await api('/sesion');
  if (!session.usuario && !session.permisos.admin) {
    const form = $('login-form');
    form.elements.pass.value = '';
    if (result.user.displayName) $('reg-nombre').value = result.user.displayName;
    loginNotice('Tu cuenta aún no tiene perfil en BITALL. Selecciona Crear cuenta para completar el registro.');
    return false;
  }
  $('login-form').reset();
  signedIn();
  return true;
}

async function authenticate(form, google) {
  if (working) return;
  const register = form.id === 'registro-form';
  const status = form.querySelector('.form-feedback');
  const buttons = [...form.querySelectorAll('button:not(:disabled)')];
  working = true;
  buttons.forEach(node => { node.disabled = true; });
  try {
    if (!google || register) validateFields(form, google);
    const details = register ? enrollment(form) : null;
    const data = new FormData(form);
    const continuing = register && $('register-credentials').disabled;
    const password = data.get('pass');
    if (register && !google && !continuing && password !== data.get('confirm')) {
      form.elements.confirm.focus();
      throw new Error('Las contraseñas no coinciden.');
    }
    message(status, register ? 'Creando tu cuenta…' : 'Validando tu cuenta…');
    const { auth, sdk } = await connect();
    let result;
    if (google) {
      result = await sdk.signInWithPopup(auth, new sdk.GoogleAuthProvider());
    } else if (continuing && auth.currentUser) {
      result = { user: auth.currentUser };
    } else if (register) {
      const policy = await sdk.validatePassword(auth, password);
      if (!policy.isValid) throw new Error('La contraseña no cumple los requisitos de seguridad de BITALL.');
      result = await sdk.createUserWithEmailAndPassword(auth, data.get('correo').trim(), password);
    } else {
      result = await sdk.signInWithEmailAndPassword(auth, data.get('correo').trim(), password);
    }
    if (!register) {
      if (await onLogin(result)) message(status, '');
      return;
    }

    if (google) {
      const existing = await api('/sesion');
      if (existing.usuario || existing.permisos.admin) {
        session = existing;
        form.reset();
        message(status, '');
        signedIn();
        toast('La cuenta ya estaba registrada. Iniciaste sesión con Google.');
        return;
      }
    }
    setSignedUpForm(result.user);
    session = await api('/usuarios', { method: 'POST', body: details });
    form.reset();
    message(status, '');
    signedIn(false);
    if (session.vendedor?.estado === 'pendiente') toast('Tu solicitud está pendiente de revisión. Ya puedes comprar en BITALL.');
  } catch (error) {
    message(status, authMessage(error), true);
  } finally {
    working = false;
    ready = true;
    buttons.forEach(node => { node.disabled = false; });
  }
}

function setSignedUpForm(user) {
  const credentials = $('register-credentials');
  credentials.disabled = Boolean(user);
  credentials.hidden = Boolean(user);
  $('registro-form').querySelector('[data-google]').hidden = Boolean(user);
  if (user) {
    $('reg-pass').value = '';
    $('reg-confirm').value = '';
  }
}

export function configureRegistration(kind) {
  const seller = kind === 'vendedor';
  const fields = $('seller-fields');
  fields.disabled = !seller;
  fields.hidden = !seller;
  $('registro-title').textContent = seller ? 'Crear cuenta y solicitar venta' : 'Crear cuenta';
  setSignedUpForm(currentUser() && !session?.usuario ? currentUser() : null);
}

export async function reloadSession() {
  session = await api('/sesion');
  return session;
}

export async function logout(expired = false) {
  if (working) return;
  working = true;
  try {
    const { auth, sdk } = await connect();
    await sdk.signOut(auth);
  } catch (error) {
    if (!expired) {
      toast(authMessage(error));
      return;
    }
  } finally {
    working = false;
  }
  session = null;
  clearRedirect();
  $('login-form').reset();
  $('registro-form').reset();
  navigate(expired ? '#login' : '#landing', true);
  if (expired) loginNotice('Tu sesión terminó o la cuenta está desactivada. Inicia sesión nuevamente.');
}

export function bindSession(options) {
  ({ render, navigate, finishPath, clearRedirect } = options);
  $('registration-store-fields').append(
    storeFields({}, { auth: true }),
  );
  const name = document.createElement('label');
  name.className = 'field';
  name.textContent = 'Nombre del emprendimiento';
  const input = document.createElement('input');
  Object.assign(input, { name: 'emprendimiento', required: true, minLength: 2, maxLength: 100 });
  name.append(input);
  $('registration-store-fields').prepend(name);
  for (const id of ['login-form', 'registro-form']) {
    const form = $(id);
    form.addEventListener('submit', event => {
      event.preventDefault();
      void authenticate(form, false);
    });
    form.querySelector('[data-google]').addEventListener('click', () => { void authenticate(form, true); });
  }
  document.querySelector('[data-logout]').addEventListener('click', () => { void logout(); });
  window.addEventListener('bitall-session-ended', () => { void logout(true); });
  connect().catch(error => {
    ready = true;
    render();
    loginNotice(authMessage(error));
  });
}
