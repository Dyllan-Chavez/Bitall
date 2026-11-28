const apiBase = (document.querySelector('meta[name="bitall-api"]')?.content || '/api').replace(/\/$/, '');
const sdkVersion = '11.10.0';
let sdkPromise;
let auth;

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function currentUser() {
  return auth?.currentUser;
}

export async function api(path, { method = 'GET', body, privateRoute = true, signal } = {}) {
  const user = privateRoute ? currentUser() : null;
  if (privateRoute && !user) throw new ApiError('Inicia sesión para continuar.', 401, 'sesion_requerida');

  async function send(refresh = false) {
    const headers = { Accept: 'application/json' };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (user) {
      try {
        headers.Authorization = `Bearer ${await user.getIdToken(refresh)}`;
      } catch (error) {
        if (['auth/user-token-expired', 'auth/user-disabled', 'auth/invalid-user-token'].includes(error.code)) {
          window.dispatchEvent(new Event('bitall-session-ended'));
          throw new ApiError('Tu sesión terminó. Inicia sesión nuevamente.', 401, 'sesion_invalida');
        }
        if (error.code === 'auth/network-request-failed') {
          throw new ApiError('No se pudo renovar la sesión. Revisa tu conexión.', 503);
        }
        throw error;
      }
    }
    try {
      return await fetch(apiBase + path, {
        method, headers, signal,
        body: body === undefined ? undefined : JSON.stringify(body),
        credentials: 'omit',
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new ApiError('No se pudo conectar con BITALL. Revisa tu conexión e intenta nuevamente.', 503);
    }
  }

  let response = await send();
  if (user && response.status === 401) response = await send(true);
  if (response.status === 204) return null;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const code = result?.error?.codigo;
    if (user && (response.status === 401 || code === 'cuenta_desactivada')) {
      window.dispatchEvent(new Event('bitall-session-ended'));
    }
    throw new ApiError(result?.error?.mensaje || 'No se pudo completar la solicitud.', response.status, code);
  }
  return result;
}

export function publicApi(path, signal) {
  return api(path, { privateRoute: false, signal });
}

export function loadAuth() {
  if (!sdkPromise) {
    const base = `https://www.gstatic.com/firebasejs/${sdkVersion}`;
    sdkPromise = Promise.all([publicApi('/config'), import(`${base}/firebase-app.js`), import(`${base}/firebase-auth.js`)])
      .then(async ([config, appSdk, authSdk]) => {
        auth = authSdk.getAuth(appSdk.getApps?.().length ? appSdk.getApp() : appSdk.initializeApp(config.firebase));
        if (config.authEmulator) authSdk.connectAuthEmulator(auth, config.authEmulator);
        await authSdk.setPersistence(auth, authSdk.browserLocalPersistence);
        return { auth, sdk: authSdk };
      }).catch(error => {
        sdkPromise = null;
        throw error;
      });
  }
  return sdkPromise;
}

export function url(path, values = {}) {
  const params = new URLSearchParams(Object.entries(values).filter(([, value]) => value !== null && value !== undefined && value !== ''));
  return params.size ? `${path}?${params}` : path;
}

export const idPath = encodeURIComponent;
