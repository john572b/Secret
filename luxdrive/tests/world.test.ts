// Tests sur le monde généré : intégrité, raccords entre régions, GPS, traversée du pays.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { test } from 'node:test';
import { F, REGION, type Region } from '../src/core/format.ts';
import { Ground, newHit, roadAt, World } from '../src/core/surface.ts';
import { CARS, DT, Vehicle } from '../src/core/vehicle.ts';
import { Bot, makePath } from '../src/core/bot.ts';
import { Nav } from '../src/game/nav.ts';
import { loadRegion, manifest, WORLD } from './util.ts';

const skip = existsSync(WORLD + '/manifest.json') ? false : 'monde non généré (voir README)';
// le client télécharge par fetch : on lui sert les fichiers locaux
globalThis.fetch = (async (u: string) => new Response(readFileSync(String(u)))) as typeof fetch;
const near = (a: number, b: number, e: number, m: string) => assert.ok(Math.abs(a - b) <= e, `${m} : ${a} contre ${b}`);

test('tous les fichiers du manifeste existent avec la bonne taille et la bonne empreinte', { skip }, () => {
  const m = manifest(); assert.equal(Object.keys(m.regions).length, 198);
  for (const [f, n] of [...Object.values(m.regions as Record<string, [string, number]>), m.far, m.farTex, m.graph, m.search, m.addr] as [string, number][]) { assert.equal(statSync(`${WORLD}/${f}`).size, n, f); assert.equal(createHash('sha256').update(readFileSync(`${WORLD}/${f}`)).digest('hex').slice(0, 10), f.split('.').at(-2)); }
});
test('raccord entre régions voisines : terrain et chaussées identiques sur la frontière', { skip }, async () => {
  for (const [a, b, vert] of [[[16, 15], [17, 15], true], [[18, 18], [19, 18], true], [[18, 18], [18, 19], false], [[17, 27], [17, 28], false]] as [number[], number[], boolean][]) {
    const A = new Ground(await loadRegion(a[0], a[1])), B = new Ground(await loadRegion(b[0], b[1])), h1 = newHit(), h2 = newHit(); let worst = 0, roads = 0;
    for (let i = 0; i <= 1024; i++) { const u = vert ? A.node(1024, i) : A.node(i, 1024), v = vert ? B.node(0, i) : B.node(i, 0); worst = Math.max(worst, Math.abs(u - v)); }
    assert.ok(worst < 0.03, `terrain : écart ${worst}`);
    for (let i = 0; i < REGION; i++) { const p = vert ? [REGION - 0.01, i, 0.0, i] : [i, REGION - 0.01, i, 0.0]; if (roadAt(A.R, p[0], p[1], 1e4, h1)) { assert.ok(roadAt(B.R, p[2], p[3], 1e4, h2, 0.05), 'chaussée absente'); near(h1.z, h2.z, 0.06, 'altitude de chaussée'); roads++; } } assert.ok(roads > 0);
  }
});
test('repères réels : altitudes et ouvrages connus', { skip }, async () => {
  const at = async (E: number, N: number) => { const g = new Ground(await loadRegion(Math.floor(E / REGION), Math.floor(N / REGION))); return [g, E - g.R.ox, N - g.R.oy] as [Ground, number, number]; };
  const h = newHit(); const [g, x, y] = await at(77372, 75907); assert.ok(roadAt(g.R, x, y, 1e4, h)); assert.match(g.R.names[g.R.eNam[h.e]], /Grande-Duchesse Charlotte/); assert.ok(h.z - g.height(x, y) > 45, `le pont Rouge domine l'Alzette de ${(h.z - g.height(x, y)).toFixed(0)} m`);
  const [t, u, v] = await at(79414.8, 85225.9); assert.ok(roadAt(t.R, u, v, 321, h)); assert.ok(t.R.eFlg[h.e] & F.TUNNEL); assert.ok(t.height(u, v) - h.z > 30, 'tunnel du Grouft profondément enterré');
});
test('recherche et itinéraires', { skip }, async () => {
  const nav = new Nav(); await nav.load(WORLD + '/', manifest());
  assert.equal(nav.search('lëtzebuerg', 77000, 75000)[0].label, 'Luxembourg'); assert.equal(nav.search('Esch', 65000, 62000)[0].label, 'Esch-sur-Alzette'); assert.match(nav.search('rue de la gare echt', 98000, 97000)[0].sub, /Echternach/);
  await nav.ensureAddresses(); const h = nav.search('avenue de la liberté 19 luxembourg', 77000, 75000)[0]; assert.ok(h.label.startsWith('19,'), h.label); assert.equal(nav.communeAt(65680, 62480), 'Esch-sur-Alzette');
  const r = nav.route(65680, 62480, 98900, 97750, false)!; assert.ok(r.len > 45e3 && r.len < 75e3, `${r.len}`); // chaque segment suit une voie réelle : son milieu est sur le réseau
  for (let i = 1; i < r.s.length; i++) { const d = nav.nearest((r.pts[i * 2] + r.pts[i * 2 - 2]) / 2, (r.pts[i * 2 + 1] + r.pts[i * 2 - 1]) / 2, true, 60, true)?.d ?? 99; assert.ok(d < 4, `écart de ${d} m au point ${i}`); }
});
test('itinéraires tirés au sort : continus, sur le réseau, dans le bon sens, arrivée exacte', { skip }, async () => {
  const nav = new Nav(); await nav.load(WORLD + '/', manifest()); let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, pick = () => { while (true) { const q = nav.nearest(49000 + rnd() * 57000, 57000 + rnd() * 82000, false, 400); if (q) return q; } };
  // l'arrivée est sur l'autre chaussée de l'A13 : il faut aller faire demi-tour, pas s'arrêter en face
  const far = nav.route(89953, 63071, 91500, 61960, false, 2.72)!; assert.ok(far.len > 5000, `demi-tour oublié : ${far.len.toFixed(0)} m`);
  const same = pick(), short = nav.route(same.E, same.N, same.E + 6, same.N + 6, true)!; assert.ok(short.len < 60, `${short.len}`);
  const all = [far]; let none = 0; for (let k = 0; k < 60; k++) { const a = pick(), near = k % 2, b = near ? nav.nearest(a.E + rnd() * 3000 - 1500, a.N + rnd() * 3000 - 1500, false, 1500) ?? pick() : pick(), r = nav.route(a.E, a.N, b.E, b.N, false); if (!r) { if (nav.route(a.E, a.N, b.E, b.N, true)) none++; continue; } // sans solution même en mode libre : rue étrangère isolée des tuiles frontalières
    const n = r.s.length; assert.ok(Math.hypot(r.pts[n * 2 - 2] - b.E, r.pts[n * 2 - 1] - b.N) < 0.5, 'arrivée exacte'); all.push(r); }
  assert.ok(none <= 1,  `${none} trajets sans solution`); let seg = 0, wrong = 0;
  for (const r of all) { for (const q of r.steps) assert.ok(q.s <= r.len + 1, `manœuvre à ${q.s.toFixed(0)} m sur ${r.len.toFixed(0)} m`);
    for (let i = 1; i < r.s.length; i++) { const dx = r.pts[i * 2] - r.pts[i * 2 - 2], dy = r.pts[i * 2 + 1] - r.pts[i * 2 - 1], L = Math.hypot(dx, dy); if (L < 3) continue; const q = nav.nearest(r.pts[i * 2 - 2] + dx / 2, r.pts[i * 2 - 1] + dy / 2, true, 60, true); assert.ok(q && q.d < 4, `hors réseau de ${q?.d} m`); seg++; if (nav.flg[q.e] & F.ONEWAY && q.d < 0.5 && (Math.sin(q.hd) * dx + Math.cos(q.hd) * dy) / L < -0.9) wrong++; } }
  assert.equal(wrong, 0, `${wrong} segments à contresens sur ${seg}`); console.log(`    ${all.length} trajets, ${seg} segments, ${none} sans solution`);
});
test('traversée du pays : de Troisvierges à Schengen, sans interruption', { skip, timeout: 240000 }, async () => {
  const nav = new Nav(); await nav.load(WORLD + '/', manifest()); const m = manifest(), W = new World(), held = new Map<string, Region>();
  const a = nav.search('Troisvierges', 0, 0)[0], b = nav.search('Schengen', 0, 0)[0], r = nav.route(a.E, a.N, b.E, b.N, false)!; assert.ok(r.len > 90e3, `${r.len}`);
  const pts: number[][] = []; for (let i = 0; i < r.pts.length / 2; i++) pts.push([r.pts[i * 2], r.pts[i * 2 + 1], 0]);
  const ring = async (E: number, N: number) => { const rx = Math.floor(E / REGION), ry = Math.floor(N / REGION); for (const k of held.keys()) { const [x, y] = k.split('_').map(Number); if (Math.abs(x - rx) > 1 || Math.abs(y - ry) > 1) { held.delete(k); W.remove(k); } } for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const k = `${rx + i}_${ry + j}`; if (m.regions[k] && !held.has(k)) { const R = await loadRegion(rx + i, ry + j); held.set(k, R); W.add(R); } } return `${rx}_${ry}`; };
  let key = await ring(pts[0][0], pts[0][1]); const car = new Vehicle(W, CARS[0]), h = newHit(), g = W.at(pts[0][0], pts[0][1])!; roadAt(g.R, pts[0][0] - g.R.ox, pts[0][1] - g.R.oy, 1e4, h, 1); car.place(pts[0][0], pts[0][1], h.z, Math.atan2(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]));
  const lim = pts.map(([x, y]) => { const e = nav.nearest(x, y, true, 40); return e ? Math.min(33, nav.spd[e.e] / 3.6) : 14; }), bot = new Bot(car, makePath(pts, (i) => lim[i])); let t = 0, off = 0, n = 0, regions = 1;
  while (!bot.done && t < 3 * 3600) { for (let k = 0; k < 60; k++) { car.step(bot.update(), DT); t += DT; } n++; if (!car.onRoad) off++; assert.ok(bot.err < 12, `quitte la route à ${(bot.s / 1000).toFixed(1)} km (${car.p[0] | 0}, ${-car.p[2] | 0})`); assert.ok(!car.lost); const k = `${Math.floor(car.p[0] / REGION)}_${Math.floor(-car.p[2] / REGION)}`; if (k !== key) { key = await ring(car.p[0], -car.p[2]); regions++; } }
  assert.ok(bot.done, `arrêté à ${(bot.s / 1000).toFixed(1)} km`); assert.ok(off / n < 0.03, `hors route ${(100 * off / n).toFixed(1)} %`); console.log(`    ${(r.len / 1000).toFixed(1)} km en ${(t / 60).toFixed(0)} min simulées, ${regions} régions traversées, moyenne ${(r.len / t * 3.6).toFixed(0)} km/h`);
});
