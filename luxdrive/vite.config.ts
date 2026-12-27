import { createReadStream, existsSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { defineConfig, type Connect, type Plugin } from 'vite';

/** Sert le monde généré (hors du bundle) sous /world/, avec les mêmes en-têtes de cache que R2. */
function world(): Plugin {
  const dir = resolve(process.env.LUX_OUT ?? (existsSync('/data/world') ? '/data/world' : 'world'));
  const mw: Connect.NextHandleFunction = (q, r, next) => {
    const p = decodeURIComponent((q.url ?? '').split('?')[0]); if (!p.startsWith('/world/')) return next();
    const f = resolve(dir, '.' + p.slice(6)); if (!f.startsWith(dir) || !existsSync(f) || !statSync(f).isFile()) { r.statusCode = 404; return r.end(); }
    r.setHeader('Content-Type', f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : 'application/octet-stream');
    r.setHeader('Content-Length', statSync(f).size); r.setHeader('Cache-Control', f.endsWith('manifest.json') ? 'no-cache' : 'public, max-age=31536000, immutable'); createReadStream(f).pipe(r);
  };
  return { name: 'world', configureServer: (s) => { s.middlewares.use(mw); }, configurePreviewServer: (s) => { s.middlewares.use(mw); } };
}
export default defineConfig({ base: './', plugins: [world()], worker: { format: 'es' }, build: { target: 'es2022', chunkSizeWarningLimit: 1200 } });
