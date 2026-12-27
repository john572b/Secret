// Praticabilité du réseau national : chaque arête carrossable est parcourue par le véhicule réel,
// carrefours compris. Usage : node tests/roads-national.ts [--regions=16_15,19_18] [--workers=4] [--part=0/1]
import { fork } from 'node:child_process';
import { availableParallelism } from 'node:os';
import { writeFileSync } from 'node:fs';
import { F, REGION, type Region } from '../src/core/format.ts';
import { World } from '../src/core/surface.ts';
import { CARS, DT, Vehicle } from '../src/core/vehicle.ts';
import { Bot, makePath } from '../src/core/bot.ts';
import { loadRegion, manifest } from './util.ts';

export interface Fail { gid: number; reg: string; cls: number; flg: number; why: string; E: number; N: number; s: number; len: number }
export interface Res { reg: string; edges: number; km: number; ok: number; okKm: number; skipped: number; cls: Record<number, [number, number, number, number]>; fails: Fail[]; junctions: number; manoeuvres: number; maxErr: number; sim: number }

/** Une région est testée avec ses voisines chargées : le passage d'une région à l'autre est exercé. */
export async function testRegion(rx: number, ry: number, cache: Map<string, Region>): Promise<Res> {
  const have = manifest().regions as Record<string, unknown>, W = new World();
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const k = `${rx + i}_${ry + j}`; if (!have[k]) continue; let R = cache.get(k); if (!R) { R = await loadRegion(rx + i, ry + j); cache.set(k, R); } W.add(R); }
  const R = cache.get(`${rx}_${ry}`)!, n = R.eCls.length, P = R.ePts, adj = new Map<number, number[]>(), len = new Float64Array(n), mine: boolean[] = [];
  for (let e = 0; e < n; e++) {
    for (let i = R.eOff[e]; i < R.eOff[e + 1] - 1; i++) len[e] += Math.hypot(P[i * 3 + 3] - P[i * 3], P[i * 3 + 4] - P[i * 3 + 1]);
    for (const v of [R.eA[e], R.eB[e]]) { const a = adj.get(v); if (a) a.push(e); else adj.set(v, [e]); }
    // chaque arête appartient à la région de son sommet médian : aucun double compte
    const m = ((R.eOff[e] + R.eOff[e + 1]) >> 1) * 3; mine.push(P[m] >= 0 && P[m + 1] >= 0 && P[m] < REGION && P[m + 1] < REGION);
  }
  const res: Res = { reg: `${rx}_${ry}`, edges: 0, km: 0, ok: 0, okKm: 0, skipped: 0, cls: {}, fails: [], junctions: 0, manoeuvres: 0, maxErr: 0, sim: 0 };
  const done = new Uint8Array(n), pts = (e: number, f: boolean) => { const o: number[][] = []; for (let i = R.eOff[e]; i < R.eOff[e + 1]; i++) o.push([P[i * 3] + R.ox, P[i * 3 + 1] + R.oy, P[i * 3 + 2]]); return f ? o : o.reverse(); };
  const car = new Vehicle(W, CARS[1]);
  const dirAt = (e: number, f: boolean, end: boolean) => { const p = pts(e, f), a = end ? p[p.length - 2] : p[0], b = end ? p[p.length - 1] : p[1]; return Math.atan2(b[0] - a[0], b[1] - a[1]); };
  /** Enchaîne des arêtes non testées dans le prolongement : les carrefours sont franchis en roulant. */
  const chain = (e0: number, f0: boolean): [number, boolean][] => {
    const c: [number, boolean][] = [[e0, f0]]; done[e0] = 1; let L = len[e0];
    while (L < 2500) { const [e, f] = c[c.length - 1], v = f ? R.eB[e] : R.eA[e], h = dirAt(e, f, true); let b = -1, bf = true, bd = 1.35; for (const q of adj.get(v)!) { if (done[q] || !mine[q] || len[q] < 0.5) continue; for (const g of [true, false]) { if ((g ? R.eA[q] : R.eB[q]) !== v) continue; let d = Math.abs(dirAt(q, g, false) - h); if (d > Math.PI) d = 2 * Math.PI - d; if (d < bd) { bd = d; b = q; bf = g; } } } if (b < 0) break; done[b] = 1; c.push([b, bf]); L += len[b]; } return c;
  };
  const drive = (c: [number, boolean][], slow: number, from: number): { upto: number; why: string; E: number; N: number; s: number } => {
    const p: number[][] = [], own: number[] = [], endS: number[] = []; let L = 0;
    c.forEach(([e, f], i) => { if (i < from) return; const q = pts(e, f); q.forEach((x, k) => { if (p.length && k === 0) return; p.push(x); own.push(i); }); L += len[e]; endS[i] = L; });
    const path = makePath(p, (k) => Math.min(R.eSpd[c[own[k]][0]] / 3.6, 25) * slow), b = new Bot(car, path);
    car.place(p[0][0], p[0][1], p[0][2], Math.atan2(p[1][0] - p[0][0], p[1][1] - p[0][1]));
    let last = 0, stuck = 0, why = 'temps', seg = from; const lim = 120 * (60 + L / 1.2);
    for (let i = 0; i < lim; i++) {
      car.step(b.update(), DT); res.sim += DT; while (seg < c.length - 1 && b.s > endS[seg]) seg++;
      if (b.done) { if (b.turns) res.manoeuvres++; return { upto: c.length, why: '', E: 0, N: 0, s: 0 }; }
      const hw = R.eWid[c[seg][0]] / 2; if (i % 12 === 0) {
        if (b.err > hw + (b.turns ? 5.5 : 2.2)) { why = 'sortie de route'; break; } const dz = car.p[1] - car.spec.cgH - b.zr; if (dz < -1.2) { why = 'chute sous la chaussée'; break; } if (dz > 2.4) { why = 'au-dessus de la chaussée'; break; } if (car.lost) { why = 'données absentes'; break; } if (car.rot(0, 1, 0)[1] < 0.5) { why = 'retournement'; break; }
        res.maxErr = Math.max(res.maxErr, b.err);
      }
      if (i % 120 === 119) { if (b.s - last < 0.35) stuck++; else stuck = 0; last = b.s; if (stuck > 14) { why = 'bloqué'; break; } }
    }
    return { upto: seg, why, E: car.p[0], N: -car.p[2], s: b.s };
  };
  const tally = (e: number, good: boolean) => { const k = R.eCls[e], t = res.cls[k] ??= [0, 0, 0, 0]; res.edges++; res.km += len[e] / 1000; t[0]++; t[1] += len[e] / 1000; if (good) { res.ok++; res.okKm += len[e] / 1000; t[2]++; t[3] += len[e] / 1000; } };
  for (let e = 0; e < n; e++) {
    if (done[e] || !mine[e]) continue; if (len[e] < 0.5) { done[e] = 1; res.skipped++; continue; }
    // priorité aux débuts de chaîne : on part d'une extrémité libre quand il y en a une
    const c = chain(e, (R.eFlg[e] & F.ONEWAY) !== 0 || Math.abs(dirAt(e, true, false)) < 2); let i = 0;
    while (i < c.length) {
      let r = drive(c, 1, i); for (let q = i; q < r.upto; q++) tally(c[q][0], true); if (r.upto > i + 1) res.junctions += r.upto - i - 1; if (r.upto >= c.length) break; i = r.upto;
      // second essai prudent, arête isolée et depuis son début, comme le ferait un conducteur
      const solo = [c[i]] as [number, boolean][]; const s1 = drive(solo, 0.5, 0); let good = s1.upto >= 1; if (!good) { const s2 = drive([[c[i][0], !c[i][1]]], 0.4, 0); good = s2.upto >= 1; if (!good) r = s1; }
      tally(c[i][0], good); if (!good) res.fails.push({ gid: R.eGid[c[i][0]], reg: res.reg, cls: R.eCls[c[i][0]], flg: R.eFlg[c[i][0]], why: r.why, E: Math.round(r.E), N: Math.round(r.N), s: Math.round(r.s), len: Math.round(len[c[i][0]]) }); i++;
    }
  }
  return res;
}

const arg = (k: string) => process.argv.find((a) => a.startsWith(`--${k}=`))?.split('=')[1];
if (process.send) {
  const cache = new Map<string, Region>();
  process.on('message', async (m: string) => { const [rx, ry] = m.split('_').map(Number); for (const k of cache.keys()) { const [a, b] = k.split('_').map(Number); if (Math.abs(a - rx) > 1 || Math.abs(b - ry) > 1) cache.delete(k); } process.send!(await testRegion(rx, ry, cache)); });
} else if (process.argv[1]?.endsWith('roads-national.ts')) {
  const all = arg('regions')?.split(',') ?? Object.keys(manifest().regions), nw = Math.min(+(arg('workers') ?? availableParallelism()), all.length), out: Res[] = [], t0 = Date.now(), q = [...all];
  const save = () => writeFileSync(arg('out') ?? 'docs/road-test.json', JSON.stringify({ date: new Date().toISOString().slice(0, 10), regions: out.length, total: all.length, seconds: Math.round((Date.now() - t0) / 1000), results: out }));
  await Promise.all(Array.from({ length: nw }, () => new Promise<void>((ok) => { const w = fork(process.argv[1], [], { execArgv: process.execArgv }), next = () => { const r = q.shift(); if (!r) { w.kill(); ok(); } else w.send(r); }; w.on('message', (r: Res) => { out.push(r); if (out.length % 5 === 0 || out.length === all.length) { const k = out.reduce((a, b) => a + b.km, 0), g = out.reduce((a, b) => a + b.okKm, 0); console.log(`${out.length}/${all.length} régions, ${k.toFixed(0)} km, praticable ${(g / k * 100).toFixed(3)} %, ${Math.round((Date.now() - t0) / 1000)} s`); save(); } next(); }); next(); })));
  save(); const f = out.flatMap((r) => r.fails), k = out.reduce((a, b) => a + b.km, 0), g = out.reduce((a, b) => a + b.okKm, 0);
  console.log(JSON.stringify({ aretes: out.reduce((a, b) => a + b.edges, 0), km: +k.toFixed(1), praticable: +(g / k * 100).toFixed(3), echecs: f.length, manoeuvres: out.reduce((a, b) => a + b.manoeuvres, 0), carrefours: out.reduce((a, b) => a + b.junctions, 0) }));
  const by: Record<string, number> = {}; for (const x of f) by[x.why] = (by[x.why] ?? 0) + 1; console.log(by);
}
