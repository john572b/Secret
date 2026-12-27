// Prépare ou exécute le transfert du monde vers R2. Sans --go, n'envoie rien : affiche le plan.
//   node cloudflare/upload.mjs            plan et contrôle d'intégrité
//   node cloudflare/upload.mjs --go       envoi (compte Cloudflare et accord du propriétaire requis)
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { spawnSync } from 'node:child_process';
const dir = process.env.LUX_OUT ?? (existsSync('/data/world') ? '/data/world' : 'world'), bucket = process.env.R2_BUCKET ?? 'luxdrive-world', prefix = process.env.WORLD_PREFIX ?? 'v1/', go = process.argv.includes('--go');
const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
const files = walk(dir).filter((f) => !f.endsWith('.part')), man = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
const want = new Set([...Object.values(man.regions).map((r) => r[0]), ...['far', 'farTex', 'graph', 'search', 'addr'].map((k) => man[k][0])]);
let bad = 0, size = 0;
for (const f of files) { const n = relative(dir, f), h = /\.([0-9a-f]{10})\./.exec(n); size += statSync(f).size; if (h && createHash('sha256').update(readFileSync(f)).digest('hex').slice(0, 10) !== h[1]) { console.error('empreinte incorrecte', n); bad++; } want.delete(n); }
if (want.size) { console.error('fichiers manquants', [...want].slice(0, 5)); bad++; }
console.log(`${files.length} fichiers, ${(size / 1e6).toFixed(1)} Mo, intégrité ${bad ? 'EN ÉCHEC' : 'vérifiée'} -> r2://${bucket}/${prefix}`);
console.log(`Offre gratuite R2 au moment de la rédaction : 10 Go stockés, 1 M d'écritures et 10 M de lectures par mois. À vérifier avant tout envoi.`);
if (bad) process.exit(1);
if (!go) { console.log('Simulation : rien n\'a été envoyé. Ajouter --go après accord.'); process.exit(0); }
const state = '.r2-sent.json'; // reprise : les fichiers à empreinte déjà envoyés sont sautés
const { writeFileSync } = await import('node:fs'); const sent = new Set(existsSync(state) ? JSON.parse(readFileSync(state, 'utf8')) : []);
// le manifeste part en dernier : jamais de référence vers un fichier absent
for (const f of files.sort((a, b) => Number(a.endsWith('manifest.json')) - Number(b.endsWith('manifest.json')))) { const n = relative(dir, f); if (sent.has(n)) continue; const r = spawnSync('npx', ['wrangler', 'r2', 'object', 'put', `${bucket}/${prefix}${n}`, '--file', f, '--remote'], { stdio: ['ignore', 'ignore', 'inherit'] }); if (r.status) process.exit(r.status); if (!n.endsWith('manifest.json')) { sent.add(n); writeFileSync(state, JSON.stringify([...sent])); } }
