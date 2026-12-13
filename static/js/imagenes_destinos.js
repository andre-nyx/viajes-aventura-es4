/**
 * imagenes_destinos.js — Viajes Aventura
 * ═══════════════════════════════════════════════════════════════════════════
 * Sistema de fotografías dinámicas 100 % basado en APIs públicas reales.
 * No contiene ninguna URL de imagen hardcodeada.
 *
 * Atributos HTML requeridos en cada <img>:
 *   data-destino-nombre      — nombre del destino  ("Torres del Paine")
 *   data-destino-ubicacion   — ubicación opcional  ("Patagonia, Chile")
 *   data-destino-descripcion — descripción opcional
 *
 * Flujo por imagen:
 *   1. Se muestra el SVG placeholder de inmediato (sin parpadeo).
 *   2. Se construye el término de búsqueda (alias + normalización).
 *   3. Wikipedia REST API en español → thumbnail / originalimage.
 *   4. Wikimedia Commons Search API → primera foto real sin mapas/escudos.
 *   5. Commons con término temático genérico como último recurso.
 *   6. SVG inline si todo falla — nunca ícono de imagen rota.
 *
 * Cache: sessionStorage con prefijo 'va_img_'.
 *   – Al cargar se purga cualquier entrada con prefijo antiguo 'va_wmc_'.
 * ═══════════════════════════════════════════════════════════════════════════
 */

/* ─── SVG placeholder/offline (data URI, sin red) ─────────────────────── */
const VA_SVG = (function () {
  const s =
    "<svg xmlns='http://www.w3.org/2000/svg' width='900' height='500'>" +
    "<rect fill='%230b132b' width='900' height='500'/>" +
    "<circle cx='450' cy='120' r='55' fill='%23f59e0b' opacity='.85'/>" +
    "<g stroke='%23f59e0b' stroke-width='2' stroke-linecap='round'>" +
    "<line x1='450' y1='46' x2='450' y2='34'/><line x1='450' y1='206' x2='450' y2='218'/>" +
    "<line x1='376' y1='120' x2='364' y2='120'/><line x1='524' y1='120' x2='536' y2='120'/>" +
    "<line x1='398' y1='68' x2='390' y2='60'/><line x1='502' y1='172' x2='510' y2='180'/>" +
    "<line x1='502' y1='68' x2='510' y2='60'/><line x1='398' y1='172' x2='390' y2='180'/>" +
    "</g>" +
    "<polygon points='80,420 240,240 340,310 450,220 570,340 680,250 820,420' fill='%230d9488' opacity='.88'/>" +
    "<polygon points='240,240 266,274 214,274' fill='%23fff' opacity='.72'/>" +
    "<polygon points='450,220 472,254 428,254' fill='%23fff' opacity='.72'/>" +
    "<polygon points='680,250 700,280 660,280' fill='%23fff' opacity='.72'/>" +
    "<rect x='0' y='400' width='900' height='100' fill='%23132238'/>" +
    "<text x='450' y='468' text-anchor='middle' fill='rgba(255,255,255,0.25)' font-size='14' font-family='Georgia,serif'>Viajes Aventura</text>" +
    "</svg>";
  return 'data:image/svg+xml,' + s.replace(/#/g, '%23').replace(/'/g, '%27');
}());

/* ─── Palabras a descartar (mapas, escudos, íconos, PDF) ──────────────── */
const VA_EXCLUIR = [
  'map','mapa','escudo','flag','bandera','locator','coat','plan',
  'logo','chart','icon','seal','emblem','location','schema','.svg','.pdf','.tif','.tiff'
];

/* ─── Alias de nombres para mejorar precisión de búsqueda ─────────────── *
 * Clave: fragmento normalizado (sin tildes, minúsculas).                  *
 * Valor: término exacto para usar en la API de Wikipedia.                 *
 * ────────────────────────────────────────────────────────────────────── */
const VA_ALIAS = {
  'patagonia':              'Parque nacional Torres del Paine',
  'patagonia chilena':      'Parque nacional Torres del Paine',
  'patagonia argentina':    'Parque nacional Nahuel Huapi',
  'atacama':                'San Pedro de Atacama',
  'desierto de atacama':    'Desierto de Atacama',
  'lagos del sur':          'Lago Llanquihue',
  'sur de chile':           'Puerto Varas',
  'caribe':                 'Cancún',
  'riviera maya':           'Riviera Maya',
  'cancun y riviera maya':  'Cancún',
  'rapa nui':               'Isla de Pascua',
  'rapanui':                'Isla de Pascua',
  'moai':                   'Isla de Pascua',
  'amazon':                 'Amazonas',
  'amazonas':               'Selva amazónica',
  'machu picchu':           'Machu Picchu',
  'galapagos':              'Islas Galápagos',
  'nahuel huapi':           'Parque nacional Nahuel Huapi',
  'aconcagua':              'Cerro Aconcagua',
  'iguazu':                 'Cataratas del Iguazú',
  'cataratas':              'Cataratas del Iguazú',
  'torres del paine':       'Parque nacional Torres del Paine',
  'torre del paine':        'Parque nacional Torres del Paine',
  'carretera austral':      'Carretera Austral',
  'cajon del maipo':        'Cajón del Maipo',
  'valparaiso':             'Valparaíso',
  'punta arenas':           'Punta Arenas',
  'viña del mar':           'Viña del Mar',
  'vina del mar':           'Viña del Mar',
  'buenos aires':           'Buenos Aires',
  'rio de janeiro':         'Río de Janeiro',
  'bariloche':              'Bariloche',
  'mendoza':                'Mendoza (Argentina)',
  'cartagena de indias':    'Cartagena de Indias',
  'barcelona':              'Barcelona',
  'santorini':              'Santorini',
  'venecia':                'Venecia',
  'paris':                  'París',
  'maipo':                  'Valle del Maipo',
};

/* ─── Términos temáticos de respaldo para Wikimedia Commons ───────────── *
 * Si Wikipedia y Commons no dan resultado con el nombre exacto, se        *
 * intenta con uno de estos términos genéricos según palabras clave.       *
 * ────────────────────────────────────────────────────────────────────── */
const VA_TEMAS_COMMONS = [
  { kw: ['playa','costa','mar','isla','caribe','bahia','bahía','tropical','litoral'],
    termino: 'Playa tropical mar Caribe' },
  { kw: ['desierto','salar','altiplano','arido','árido','geiser','sal','luna'],
    termino: 'Desierto de Atacama paisaje' },
  { kw: ['patagonia','glaciar','hielo','fiordos','pinguino','pingüino','austral','ventisquero'],
    termino: 'Glaciar Patagonia Chile' },
  { kw: ['volcan','volcán','montaña','montana','cordillera','nieve','andes','nevado'],
    termino: 'Volcán Villarrica cordillera' },
  { kw: ['lago','rio','río','cascada','termas','laguna','humedal'],
    termino: 'Lago sur Chile paisaje' },
  { kw: ['bosque','selva','parque','trekking','araucaria','alerce','sendero'],
    termino: 'Bosque Araucaria parque Chile' },
  { kw: ['viñedo','vino','bodega','hacienda','viñas','viña'],
    termino: 'Viñedo valle Chile vino' },
  { kw: ['ciudad','cultural','historico','histórico','museo','patrimonio','colonial'],
    termino: 'Santiago Chile panorámica ciudad' },
];

/* ═══════════════════════════════════════════════════════════════════════════
   UTILIDADES
   ═══════════════════════════════════════════════════════════════════════════ */

/** Normaliza a minúsculas sin tildes ni caracteres especiales */
function vaNorm(s) {
  return (s || '')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^\w\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

/** Elimina palabras de relleno de viaje */
const VA_RELLENO = /\b(tour|paquete|escapada|viaje|viajes|expedicion|expedición|aventura|ruta|circuito|programa)\b/gi;

function vaLimpiarNombre(nombre) {
  return (nombre || '').replace(VA_RELLENO, '').replace(/\s+/g, ' ').trim();
}

/** Extrae la primera parte de nombres compuestos ("X y Y" → "X") */
function vaPrimerSegmento(nombre) {
  return (nombre || '')
    .split(/\s+y\s+|\s*,\s*|\s+-\s+/i)[0]
    .trim();
}

/**
 * Construye la lista ordenada de términos de búsqueda a probar.
 * Nunca devuelve vacíos.
 */
function vaTerminos(nombre, ubicacion) {
  const limpio   = vaLimpiarNombre(nombre);
  const primero  = vaPrimerSegmento(limpio);
  const normL    = vaNorm(limpio);
  const normP    = vaNorm(primero);

  const candidatos = [normL, normP];

  // Alias exacto
  for (const [clave, alias] of Object.entries(VA_ALIAS)) {
    if (normL.includes(clave) || normP.includes(clave)) {
      candidatos.unshift(vaNorm(alias));
      break;
    }
  }

  // Agregar ubicación como refinador adicional
  const normU = vaNorm(ubicacion);
  if (normU && !candidatos.some(c => c.includes(normU))) {
    candidatos.push(normL + ' ' + normU);
  }

  // Deduplicar y quitar vacíos, conservando orden
  const vistos = new Set();
  return candidatos.filter(t => {
    if (!t || vistos.has(t)) return false;
    vistos.add(t); return true;
  });
}

/** Clasifica el texto en un tema y devuelve el término de respaldo */
function vaTemaCommons(nombre, ubicacion, descripcion) {
  const texto = vaNorm(nombre + ' ' + ubicacion + ' ' + descripcion);
  for (const tema of VA_TEMAS_COMMONS) {
    if (tema.kw.some(k => texto.includes(k))) return tema.termino;
  }
  return 'Chile paisaje naturaleza';
}

/** Verifica si una URL/título de archivo parece un mapa, escudo o ícono */
function vaEsMapaOEscudo(titulo, url) {
  const t = (titulo + ' ' + url).toLowerCase();
  return VA_EXCLUIR.some(e => t.includes(e));
}

/** Redimensiona la URL de thumbnail de Wikimedia a 900 px si es posible */
function vaThumbW900(url) {
  if (!url) return url;
  // Patrón: .../thumb/.../Nombre.jpg/NNNpx-Nombre.jpg → cambia NNN a 900
  return url.replace(/\/(\d+)px-([^/]+)$/, '/900px-$2');
}

/* ═══════════════════════════════════════════════════════════════════════════
   CACHÉ
   ═══════════════════════════════════════════════════════════════════════════ */

/** Lee valor de sessionStorage con seguridad */
function vaCache(key) {
  try { return sessionStorage.getItem(key); } catch (_) { return null; }
}

/** Escribe valor de sessionStorage con seguridad */
function vaCacheSet(key, value) {
  try { sessionStorage.setItem(key, value); } catch (_) {}
}

/** Purga claves antiguas (prefijos previos) al iniciar */
function vaPurgarCache() {
  try {
    const aBorrar = [];
    for (let i = 0; i < sessionStorage.length; i++) {
      const k = sessionStorage.key(i);
      if (k && (k.startsWith('va_wmc_') || k.startsWith('va_wiki_'))) aBorrar.push(k);
    }
    aBorrar.forEach(k => sessionStorage.removeItem(k));
  } catch (_) {}
}

/* ═══════════════════════════════════════════════════════════════════════════
   PASO 2 — WIKIPEDIA REST API
   ═══════════════════════════════════════════════════════════════════════════ */
async function vaWikipedia(termino) {
  const clave = 'va_img_wiki_' + vaNorm(termino);
  const cached = vaCache(clave);
  if (cached === 'null') return null;
  if (cached)            return cached;

  const url = 'https://es.wikipedia.org/api/rest_v1/page/summary/' +
              encodeURIComponent(termino);
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) { vaCacheSet(clave, 'null'); return null; }
    const data = await res.json();

    // Preferir originalimage; si no, thumbnail redimensionado a 900px
    let src = data?.originalimage?.source
           || vaThumbW900(data?.thumbnail?.source)
           || null;

    if (src && vaEsMapaOEscudo(data?.title || '', src)) src = null;
    if (src && !/\.(jpe?g|png|webp)(\?.*)?$/i.test(src.split('?')[0])) src = null;

    vaCacheSet(clave, src || 'null');
    return src || null;
  } catch (_) {
    vaCacheSet(clave, 'null');
    return null;
  }
}

/* ═══════════════════════════════════════════════════════════════════════════
   PASO 3 / 4 — WIKIMEDIA COMMONS SEARCH API
   ═══════════════════════════════════════════════════════════════════════════ */
async function vaCommons(termino) {
  const clave = 'va_img_cmns_' + vaNorm(termino);
  const cached = vaCache(clave);
  if (cached === 'null') return null;
  if (cached)            return cached;

  const apiUrl =
    'https://commons.wikimedia.org/w/api.php?action=query' +
    '&generator=search' +
    '&gsrsearch=' + encodeURIComponent('filetype:bitmap ' + termino) +
    '&gsrnamespace=6' +
    '&gsrlimit=12' +
    '&prop=imageinfo' +
    '&iiprop=url|mime' +
    '&iiurlwidth=900' +
    '&format=json' +
    '&origin=*';

  try {
    const res = await fetch(apiUrl, { signal: AbortSignal.timeout(6000) });
    if (!res.ok) { vaCacheSet(clave, 'null'); return null; }
    const data = await res.json();
    const pages = Object.values(data?.query?.pages || {});

    // Ordenar por pageid ascendente para resultados más estables
    pages.sort((a, b) => (a.pageid || 0) - (b.pageid || 0));

    for (const page of pages) {
      const ii = page?.imageinfo?.[0];
      if (!ii) continue;

      const mime = (ii.mime || '').toLowerCase();
      if (!mime.startsWith('image/') || mime.includes('svg') || mime.includes('pdf')) continue;

      const src   = ii.thumburl || ii.url || '';
      const titulo = page.title || '';

      if (!src) continue;
      if (vaEsMapaOEscudo(titulo, src)) continue;
      if (!/\.(jpe?g|png|webp)(\?.*)?$/i.test(src.split('?')[0])) continue;

      vaCacheSet(clave, src);
      return src;
    }
  } catch (_) {}

  vaCacheSet(clave, 'null');
  return null;
}

/* ═══════════════════════════════════════════════════════════════════════════
   FUNCIÓN PRINCIPAL
   ═══════════════════════════════════════════════════════════════════════════ */

/**
 * Resuelve y asigna la fotografía correcta a un elemento <img>.
 * @param {HTMLImageElement} img   — elemento destino
 * @param {string} nombre          — data-destino-nombre
 * @param {string} ubicacion       — data-destino-ubicacion
 * @param {string} descripcion     — data-destino-descripcion
 */
async function vaAsignarImagen(img, nombre, ubicacion, descripcion) {
  // Mostrar placeholder de inmediato para evitar imagen rota
  if (!img.src || img.src === window.location.href || img.src === '') {
    img.src = VA_SVG;
  }
  img.onerror = function () { this.onerror = null; this.src = VA_SVG; };

  const terminos = vaTerminos(nombre, ubicacion);

  // ── Paso 2: Wikipedia con cada término candidato ────────────────────────
  for (const t of terminos) {
    if (!t) continue;
    const wiki = await vaWikipedia(t);
    if (wiki) { _aplicar(img, wiki); return; }
  }

  // ── Paso 3: Wikimedia Commons con cada término candidato ────────────────
  for (const t of terminos) {
    if (!t) continue;
    const cmns = await vaCommons(t);
    if (cmns) { _aplicar(img, cmns); return; }
  }

  // ── Paso 4: Commons con término temático genérico ───────────────────────
  const tema = vaTemaCommons(nombre, ubicacion, descripcion);
  const cmns4 = await vaCommons(tema);
  if (cmns4) { _aplicar(img, cmns4); return; }

  // Sin resultado → mantener el SVG que ya se mostró
}

/** Aplica la URL con precarga para evitar flash */
function _aplicar(img, url) {
  const t = new Image();
  t.onload  = () => { img.src = url; };
  t.onerror = () => { /* mantenemos SVG */ };
  t.src = url;
}

/* ═══════════════════════════════════════════════════════════════════════════
   INICIALIZACIÓN
   ═══════════════════════════════════════════════════════════════════════════ */

/**
 * Procesa todos los <img data-destino-nombre> que estén VISIBLES
 * (o en un contenedor visible).
 * Pasa el índice como seed para variedad cuando el nombre no resuelve.
 */
function vaInicializarImagenes() {
  document.querySelectorAll('[data-destino-nombre]').forEach((img, idx) => {
    // Saltar las que ya tienen una URL real cargada
    if (img.src && img.src !== '' && img.src !== window.location.href &&
        !img.src.startsWith('data:')) return;

    vaAsignarImagen(
      img,
      img.dataset.destinoNombre      || '',
      img.dataset.destinoUbicacion   || '',
      img.dataset.destinoDescripcion || ''
    );
  });
}

/* ═══════════════════════════════════════════════════════════════════════════
   PREVIEW EN TIEMPO REAL (formulario Nuevo/Editar Destino en admin)
   ═══════════════════════════════════════════════════════════════════════════ */
function vaVincularPreview(idNombre, idUbicacion, idDescripcion, idPreview) {
  const inNombre      = document.getElementById(idNombre);
  const inUbicacion   = document.getElementById(idUbicacion);
  const inDescripcion = document.getElementById(idDescripcion);
  const imgPreview    = document.getElementById(idPreview);
  if (!inNombre || !imgPreview) return;

  imgPreview.src = VA_SVG;
  imgPreview.onerror = function () { this.onerror = null; this.src = VA_SVG; };

  let timer = null;
  function actualizar() {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const n = (inNombre.value     || '').trim();
      const u = (inUbicacion?.value  || '').trim();
      const d = (inDescripcion?.value || '').trim();
      if (!n && !u) { imgPreview.src = VA_SVG; return; }
      // Limpiar caché del preview para forzar nueva consulta
      const terminos = vaTerminos(n, u);
      terminos.forEach(t => { try { sessionStorage.removeItem('va_img_wiki_' + vaNorm(t)); } catch (_) {} });
      vaAsignarImagen(imgPreview, n, u, d);
    }, 450);
  }

  inNombre.addEventListener('input', actualizar);
  if (inUbicacion)   inUbicacion.addEventListener('input', actualizar);
  if (inDescripcion) inDescripcion.addEventListener('input', actualizar);
}

/* ═══════════════════════════════════════════════════════════════════════════
   AUTO-ARRANQUE
   ═══════════════════════════════════════════════════════════════════════════ */

// 1) Purgar caché de versiones anteriores
vaPurgarCache();

// 2) Inicializar al cargar el DOM
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', vaInicializarImagenes);
} else {
  vaInicializarImagenes();
}

// 3) Re-inicializar cuando Bootstrap muestra una pestaña (imágenes lazy)
document.addEventListener('shown.bs.tab', function (e) {
  // Esperar un frame para que el tab-pane ya sea visible
  requestAnimationFrame(vaInicializarImagenes);
});
