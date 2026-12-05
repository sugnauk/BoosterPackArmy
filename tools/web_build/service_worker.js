// Booster Pack Army service worker (replaces the stock Godot one; written by tools/web_build/finish_web.py).
//
// The stock worker names its cache after the export's timestamp, so every update threw away the whole cache and the
// player downloaded the engine (index.wasm) and the game data (index.pck) again even when only one of them changed.
// This one stores every file under its content hash ("index.wasm?h=1a2b3c4d5e6f"), so an update only re-downloads
// the files whose bytes changed: a game update keeps the cached engine, an engine update keeps the cached game data.
// A downloaded file is cached only once its hash checks out (a CDN still serving the previous build mid-deploy never
// poisons the cache), and the download still streams to the page so the loader's progress bar keeps moving.
// Unlike the stock worker it takes over as soon as it is installed (skipWaiting + clients.claim): a cache-first worker
// that waits for every tab to close kept phones (a home-screen app is rarely closed) on an old build for days. A page
// already running keeps the build it loaded; the next load is the new one (the loader reloads once if the new worker
// arrives while it is still loading: web/shell.template.html). Falls back to the offline page.

/** @type {string} */
const VERSION = '%%VERSION%%';
/** @type {string} */
const CACHE_NAME = '%%CACHE_NAME%%';
/** Cache names of earlier workers (stock: "<name>-sw-cache-<timestamp>") that this one replaces. */
const OLD_PREFIX = '%%OLD_PREFIX%%';
/** @type {string} */
const OFFLINE_URL = '%%OFFLINE_PAGE%%';
/** @type {boolean} */
const ENSURE_CROSSORIGIN_ISOLATION_HEADERS = %%COI%%;
/** Small files fetched when the worker installs. @type {string[]} */
const PRECACHE = %%PRECACHE%%;
/** Every file this worker caches, with the first 16 hex digits of its SHA-256. @type {Object<string, string>} */
const HASHES = %%HASHES%%;
const PAGE = PRECACHE[0];

const keyOf = (file) => file + '?h=' + HASHES[file];
const MIME = { wasm: 'application/wasm', js: 'text/javascript', html: 'text/html', png: 'image/png', json: 'application/json' };

function scopeFile(url) {
	const scope = self.registration.scope;
	if (!url.startsWith(scope)) {
		return null;
	}
	const rest = url.slice(scope.length).split('#')[0].split('?')[0];
	return rest === '' ? PAGE : rest;
}

async function sha16(buffer) {
	const d = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
	return Array.from(d.slice(0, 8), (b) => b.toString(16).padStart(2, '0')).join('');
}

function withHeaders(body, file, src) {
	const h = new Headers();
	const type = (src && src.headers.get('Content-Type')) || MIME[file.split('.').pop()] || 'application/octet-stream';
	h.set('Content-Type', type);
	if (ENSURE_CROSSORIGIN_ISOLATION_HEADERS) {
		h.set('Cross-Origin-Embedder-Policy', 'require-corp');
		h.set('Cross-Origin-Opener-Policy', 'same-origin');
	}
	return new Response(body, { status: 200, statusText: 'OK', headers: h });
}

/** Reads a whole stream into one buffer. */
async function readAll(stream) {
	const reader = stream.getReader();
	const parts = [];
	let n = 0;
	for (;;) {
		const { done, value } = await reader.read();
		if (done) {
			break;
		}
		parts.push(value);
		n += value.length;
	}
	const out = new Uint8Array(n);
	let o = 0;
	for (const p of parts) {
		out.set(p, o);
		o += p.length;
	}
	return out.buffer;
}

/** Stores the bytes under the file's hashed key if they are the bytes this version expects. */
async function store(file, buffer) {
	if (await sha16(buffer) !== HASHES[file]) {
		return false;
	}
	const cache = await caches.open(CACHE_NAME);
	await cache.put(keyOf(file), withHeaders(buffer, file, null));
	return true;
}

/** Network fetch that streams to the page and caches a verified copy on the side. */
async function fetchAndCache(event, file) {
	// (a navigation request can't take fetch options; the page is small and checked against its hash anyway)
	const response = await (event.request.mode === 'navigate' ? fetch(event.request) : fetch(event.request, { cache: 'no-cache' }));
	if (!response.ok || response.body == null) {
		return response;
	}
	const [page, side] = response.body.tee();
	event.waitUntil(readAll(side).then((buf) => store(file, buf)).catch(() => false));
	return withHeaders(page, file, response);
}

self.addEventListener('install', (event) => {
	event.waitUntil(caches.open(CACHE_NAME).then(async (cache) => {
		for (const file of PRECACHE) {
			if (await cache.match(keyOf(file))) {
				continue;
			}
			const r = await fetch(file, { cache: 'no-cache' });
			if (!r.ok) {
				throw new Error('precache failed: ' + file);
			}
			if (!await store(file, await r.arrayBuffer())) {
				// the server still has the previous build: try again on the next visit
				throw new Error('precache hash mismatch: ' + file);
			}
		}
		// The engine and the game data: on a first visit the page has just downloaded them before this worker could
		// see the requests, so copy them from the browser's HTTP cache (force-cache) instead of fetching them twice.
		// Best effort: anything missing is cached on its next request.
		for (const file of Object.keys(HASHES)) {
			if (PRECACHE.includes(file) || await cache.match(keyOf(file))) {
				continue;
			}
			try {
				const r = await fetch(file, { cache: 'force-cache' });
				if (r.ok) {
					await store(file, await r.arrayBuffer());
				}
			} catch (e) {
				// offline or interrupted: fine
			}
		}
		await self.skipWaiting();
	}));
});

self.addEventListener('activate', (event) => {
	event.waitUntil((async () => {
		// drop the stock worker's caches and every entry this version no longer lists
		const names = await caches.keys();
		await Promise.all(names.filter((k) => k !== CACHE_NAME && k.startsWith(OLD_PREFIX)).map((k) => caches.delete(k)));
		const cache = await caches.open(CACHE_NAME);
		const want = new Set(Object.keys(HASHES).map((f) => new URL(keyOf(f), self.registration.scope).href));
		const keys = await cache.keys();
		await Promise.all(keys.filter((req) => !want.has(req.url)).map((req) => cache.delete(req)));
		// the stock worker turned navigation preload on; a cache-first page never uses it (and Chrome warns about that)
		if ('navigationPreload' in self.registration) {
			await self.registration.navigationPreload.disable();
		}
		await self.clients.claim();
	})());
});

self.addEventListener('fetch', (event) => {
	if (event.request.method !== 'GET') {
		return;
	}
	const isNavigate = event.request.mode === 'navigate';
	const file = isNavigate ? PAGE : scopeFile(event.request.url || '');
	if (!isNavigate && (file == null || !(file in HASHES))) {
		if (ENSURE_CROSSORIGIN_ISOLATION_HEADERS) {
			event.respondWith(fetch(event.request).then((r) => {
				const h = new Headers(r.headers);
				h.set('Cross-Origin-Embedder-Policy', 'require-corp');
				h.set('Cross-Origin-Opener-Policy', 'same-origin');
				return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
			}));
		}
		return;
	}
	event.respondWith((async () => {
		const cache = await caches.open(CACHE_NAME);
		const cached = await cache.match(keyOf(file));
		if (cached) {
			return cached;
		}
		try {
			return await fetchAndCache(event, file);
		} catch (e) {
			if (isNavigate) {
				const offline = await caches.match(keyOf(OFFLINE_URL));
				if (offline) {
					return offline;
				}
			}
			throw e;
		}
	})());
});

self.addEventListener('message', (event) => {
	if (event.origin !== self.origin) {
		return;
	}
	const id = event.source.id || '';
	const msg = event.data || '';
	self.clients.get(id).then((client) => {
		if (!client) {
			return;
		}
		if (msg === 'claim') {
			self.skipWaiting().then(() => self.clients.claim());
		} else if (msg === 'clear') {
			caches.delete(CACHE_NAME);
		} else if (msg === 'update') {
			self.skipWaiting().then(() => self.clients.claim()).then(() => self.clients.matchAll()).then((all) => all.forEach((c) => c.navigate(c.url)));
		}
	});
});
// version %%VERSION%%
