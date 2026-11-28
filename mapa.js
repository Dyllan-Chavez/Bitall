/* BITALL — Mapa de Inicio (Google Maps JavaScript API)
 * La clave de navegador se restringe por referentes HTTP y Maps JavaScript API.
 */
(() => {
  'use strict';

  const CONFIG = {
    apiKey: 'AIzaSyB7gfMzNQ-mZyyrI8jW8HUSJ9ehyuLOX8w', // <-- CONFIGURAR
    mapId: '',                       // Opcional: ID de mapa de Google Cloud
    centro: { lat: 4.6830671, lng: -74.0419653 },
    zoom: 14,
  };

  // Paleta retro de BITALL en azules, verdes y grises fríos.
  const ESTILO_RETRO = [
    { elementType: 'geometry', stylers: [{ color: '#F2F6F7' }] },
    { elementType: 'labels.text.fill', stylers: [{ color: '#405665' }] },
    { elementType: 'labels.text.stroke', stylers: [{ color: '#F2F6F7' }] },
    { featureType: 'administrative', elementType: 'geometry.stroke', stylers: [{ color: '#B5C5CF' }] },
    { featureType: 'landscape.man_made', elementType: 'geometry.fill', stylers: [{ color: '#E1E8ED' }] },
    { featureType: 'landscape.man_made', elementType: 'geometry.stroke', stylers: [{ color: '#CAD6DE' }] },
    { featureType: 'landscape.natural.landcover', elementType: 'geometry.fill', stylers: [{ color: '#C5DFC0' }] },
    { featureType: 'poi', elementType: 'geometry.fill', stylers: [{ color: '#E1E8ED' }] },
    { featureType: 'poi.park', elementType: 'geometry.fill', stylers: [{ color: '#A8C9A0' }] },
    { featureType: 'road', elementType: 'geometry.fill', stylers: [{ color: '#D4DFE6' }] },
    { featureType: 'road', elementType: 'geometry.stroke', stylers: [{ color: '#BBCBD5' }] },
    { featureType: 'road.arterial', elementType: 'geometry.fill', stylers: [{ color: '#FFFFFF' }] },
    { featureType: 'road.highway', elementType: 'geometry.fill', stylers: [{ color: '#8BB8D0' }] },
    { featureType: 'road.highway', elementType: 'geometry.stroke', stylers: [{ color: '#719CB4' }] },
    { featureType: 'transit.line', elementType: 'geometry', stylers: [{ color: '#B5C5CF' }] },
    { featureType: 'transit.station', elementType: 'geometry.fill', stylers: [{ color: '#E1E8ED' }] },
    { featureType: 'water', elementType: 'geometry.fill', stylers: [{ color: '#A9D6E5' }] },
  ];

  const panel = document.getElementById('inicio');
  const contenedor = document.getElementById('google-map');
  const estado = document.getElementById('map-status');
  if (!panel || !contenedor) return;

  let mapa = null;
  let inicializacion = null;
  let comercios;
  let marcadores = [];
  let centroUsuario;
  let vistaAjustada = false;
  let ventana;

  const ESTILO_CACAO = [
    { elementType: 'geometry', stylers: [{ color: '#2c2722' }] },
    { elementType: 'labels.text.fill', stylers: [{ color: '#ddc9b6' }] },
    { elementType: 'labels.text.stroke', stylers: [{ color: '#2c2722' }] },
    { featureType: 'landscape.man_made', elementType: 'geometry.fill', stylers: [{ color: '#332b25' }] },
    { featureType: 'administrative', elementType: 'geometry.stroke', stylers: [{ color: '#6f5a4b' }] },
    { featureType: 'poi', elementType: 'geometry.fill', stylers: [{ color: '#373028' }] },
    { featureType: 'poi.park', elementType: 'geometry.fill', stylers: [{ color: '#303c2c' }] },
    { featureType: 'road', elementType: 'geometry.fill', stylers: [{ color: '#514236' }] },
    { featureType: 'road', elementType: 'geometry.stroke', stylers: [{ color: '#2b221d' }] },
    { featureType: 'road.arterial', elementType: 'geometry.fill', stylers: [{ color: '#73523e' }] },
    { featureType: 'road.highway', elementType: 'geometry.fill', stylers: [{ color: '#a36d48' }] },
    { featureType: 'road.highway', elementType: 'labels.text.fill', stylers: [{ color: '#ffdfbc' }] },
    { featureType: 'water', elementType: 'geometry.fill', stylers: [{ color: '#273d40' }] },
  ];
  const estiloActual = () => document.documentElement.dataset.theme === 'dark' ? ESTILO_CACAO : ESTILO_RETRO;

  function informar(mensaje, aviso = false) {
    if (!estado) return;
    estado.hidden = !mensaje;
    estado.textContent = mensaje;
    estado.classList.toggle('map-note', aviso);
  }

  function trazarComercios() {
    if (!mapa || comercios === undefined) return;
    ventana?.close();
    marcadores.forEach(marcador => marcador.setMap(null));
    marcadores = [];

    if (comercios === null) {
      informar('No pudimos actualizar los comercios del mapa.', true);
      return;
    }

    const puntos = comercios.filter(({ ubicacion }) => ubicacion
      && Number.isFinite(ubicacion.lat) && Number.isFinite(ubicacion.lng)
      && !(ubicacion.lat === 0 && ubicacion.lng === 0));
    const bounds = new google.maps.LatLngBounds();
    for (const comercio of puntos) {
      const marker = new google.maps.Marker({
        map: mapa,
        position: comercio.ubicacion,
        title: comercio.nombre,
        icon: {
          url: new URL('assets/icons/icon-ubicacion.svg', document.baseURI).href,
          scaledSize: new google.maps.Size(26, 36),
          anchor: new google.maps.Point(13, 18),
        },
      });
      marker.addListener('click', () => {
        const info = document.createElement('div');
        info.className = 'map-info';
        const title = document.createElement('strong');
        title.textContent = comercio.nombre;
        const address = document.createElement('span');
        address.textContent = [comercio.categoria, comercio.direccion, comercio.ciudad].filter(Boolean).join(' · ');
        const details = document.createElement('a');
        details.href = '#comercio?id=' + encodeURIComponent(comercio.id);
        details.textContent = 'Ver comercio';
        info.append(title, address, details);
        ventana.setContent(info);
        ventana.open({ map: mapa, anchor: marker });
      });
      marcadores.push(marker);
      bounds.extend(comercio.ubicacion);
    }
    if (puntos.length && !vistaAjustada && !centroUsuario) {
      if (puntos.length === 1) mapa.setCenter(puntos[0].ubicacion);
      else mapa.fitBounds(bounds, 40);
      vistaAjustada = true;
    }
    informar(puntos.length ? '' : 'Aún no hay comercios disponibles con ubicación.', true);
  }

  /* Bootstrap de carga dinámica recomendado por Google. Se ejecuta UNA sola vez,
   * y descarga la biblioteca 'maps' únicamente cuando se solicita importLibrary. */
  function prepararGoogleMaps() {
    ((g) => {
      let h, a, k;
      const p = 'The Google Maps JavaScript API';
      const c = 'google';
      const l = 'importLibrary';
      const q = '__ib__';
      const m = document;
      const b = window;
      const d = (b[c] = b[c] || {}).maps || ((b[c].maps = {}));
      const r = new Set();
      const e = new URLSearchParams();
      const u = () => h || (h = new Promise(async (f, n) => {
        await (a = m.createElement('script'));
        e.set('libraries', [...r] + '');
        for (k in g) e.set(k.replace(/[A-Z]/g, t => '_' + t[0].toLowerCase()), g[k]);
        e.set('callback', c + '.maps.' + q);
        a.src = `https://maps.${c}apis.com/maps/api/js?` + e;
        d[q] = f;
        a.onerror = () => { h = null; n(new Error(p + ' no pudo cargarse.')); };
        a.nonce = m.querySelector('script[nonce]')?.nonce || '';
        m.head.append(a);
      }));
      if (d[l]) {
        console.warn(p + ' ya está cargada; no se volverá a cargar.');
      } else {
        d[l] = (f, ...n) => r.add(f) && u().then(() => d[l](f, ...n));
      }
    })({ key: CONFIG.apiKey, v: 'weekly', language: 'es', region: 'CO' });
  }

  async function iniciarMapa() {
    if (mapa || inicializacion || getComputedStyle(panel).display === 'none') return;
    if (!CONFIG.apiKey || CONFIG.apiKey.startsWith('COLOCA_AQUI')) {
      informar('Configura tu API Key de Google Maps en mapa.js para mostrar el mapa.');
      return;
    }
    informar('Cargando mapa');
    inicializacion = (async () => {
      prepararGoogleMaps();
      const [{ Map }] = await Promise.all([
        google.maps.importLibrary('maps'),
        google.maps.importLibrary('marker'),
      ]);
      mapa = new Map(contenedor, {
        center: centroUsuario || CONFIG.centro,
        zoom: CONFIG.zoom,
        ...(CONFIG.mapId ? { mapId: CONFIG.mapId } : { styles: estiloActual() }),
        zoomControl: true,
        streetViewControl: true,
        fullscreenControl: true,
        mapTypeControl: false,
        gestureHandling: 'auto',
      });
      ventana = new google.maps.InfoWindow();
      informar('');
      trazarComercios();
    })();
    try {
      await inicializacion;
    } catch (error) {
      console.error('BITALL: no fue posible iniciar Google Maps:', error);
      informar('No se pudo cargar Google Maps. Revisa la clave, sus restricciones, la facturación y tu conexión.');
    } finally {
      inicializacion = null;
    }
  }

  window.addEventListener('bitall-home-shown', () => {
    requestAnimationFrame(() => requestAnimationFrame(() => { void iniciarMapa(); }));
  });
  window.addEventListener('bitall-map-stores', event => {
    comercios = event.detail;
    trazarComercios();
  });
  window.addEventListener('bitall-map-center', event => {
    centroUsuario = event.detail;
    mapa?.panTo(centroUsuario);
  });
  window.addEventListener('bitall-theme', () => {
    if (!CONFIG.mapId) mapa?.setOptions({ styles: estiloActual() });
  });
})();
