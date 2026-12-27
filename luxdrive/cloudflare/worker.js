// Relais R2 : cache immuable pour les fichiers à empreinte, revalidation du manifeste, CORS, Range.
const TYPES = { bin: 'application/octet-stream', webp: 'image/webp', json: 'application/json; charset=utf-8' };
const NAME = /^(manifest\.json|(?:r\/)?[a-z0-9_]+\.[0-9a-f]{10}\.(?:bin|webp))$/;

function cors(req, env) {
  const o = req.headers.get('origin'), ok = (env.CORS_ORIGINS ?? '').split(',').map((s) => s.trim()).filter(Boolean);
  return o && ok.includes(o) ? { 'access-control-allow-origin': o, vary: 'Origin', 'access-control-expose-headers': 'Content-Length, ETag' } : {};
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (!url.pathname.startsWith('/world/')) return env.ASSETS.fetch(req);
    const c = cors(req, env);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...c, 'access-control-allow-methods': 'GET, HEAD', 'access-control-max-age': '86400' } });
    if (req.method !== 'GET' && req.method !== 'HEAD') return new Response('Method not allowed', { status: 405, headers: { allow: 'GET, HEAD' } });
    const key = url.pathname.slice(7);
    if (!NAME.test(key)) return new Response('Not found', { status: 404, headers: c });
    const man = key === 'manifest.json', cache = caches.default, ck = new Request(url.origin + url.pathname);
    if (req.method === 'GET' && !man && !req.headers.has('range')) { const hit = await cache.match(ck); if (hit) { const r = new Response(hit.body, hit); for (const [k, v] of Object.entries(c)) r.headers.set(k, v); return r; } }
    const o = req.method === 'HEAD' ? await env.WORLD.head(env.WORLD_PREFIX + key) : await env.WORLD.get(env.WORLD_PREFIX + key, { range: req.headers, onlyIf: req.headers });
    if (!o) return new Response('Not found', { status: 404, headers: c });
    const h = new Headers(c);
    h.set('content-type', TYPES[key.split('.').pop()]); h.set('etag', o.httpEtag); h.set('accept-ranges', 'bytes'); h.set('x-content-type-options', 'nosniff');
    h.set('cache-control', man ? 'public, max-age=60, must-revalidate' : 'public, max-age=31536000, immutable');
    if (req.method === 'HEAD') { h.set('content-length', String(o.size)); return new Response(null, { headers: h }); }
    if (!('body' in o) || !o.body) return new Response(null, { status: 304, headers: h });
    if (req.headers.has('range') && o.range) { const s = o.range.offset ?? 0, n = o.range.length ?? o.size - s; h.set('content-range', `bytes ${s}-${s + n - 1}/${o.size}`); return new Response(o.body, { status: 206, headers: h }); }
    h.set('content-length', String(o.size));
    const r = new Response(o.body, { headers: h });
    if (!man) { const k = r.clone(); for (const n of Object.keys(c)) k.headers.delete(n); ctx.waitUntil(cache.put(ck, k)); }
    return r;
  },
};
