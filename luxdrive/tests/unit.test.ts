// Tests unitaires du cœur (sans données) : surface, carrefours, ponts, tunnels, dynamique, pilote.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { buildSegGrid, F, REGION, type Region } from '../src/core/format.ts';
import { Ground, newContact, newHit, roadAt, World } from '../src/core/surface.ts';
import { CARS, DT, Vehicle, type Input } from '../src/core/vehicle.ts';
import { Bot, makePath } from '../src/core/bot.ts';

interface Road { p: number[][]; w?: number; f?: number; c?: number }
/** Région synthétique : terrain donné par une fonction, routes par polylignes. */
export function fake(h: (x: number, y: number) => number, roads: Road[], walls: number[][] = [], rx = 20, ry = 20): Region {
  const dtm = new Float32Array(513 * 513); for (let j = 0; j < 513; j++) for (let i = 0; i < 513; i++) dtm[j * 513 + i] = h(i * 8, j * 8);
  const eOff = new Uint32Array(roads.length + 1), pts: number[] = [], S: number[] = [], E: number[] = [];
  roads.forEach((r, e) => { r.p.forEach((q, i) => { if (i < r.p.length - 1) { S.push(pts.length / 3); E.push(e); } pts.push(...q); }); eOff[e + 1] = pts.length / 3; });
  const P = new Float32Array(pts), W = Float32Array.from(roads, (r) => r.w ?? 6), segS = new Uint32Array(S), segE = new Uint32Array(E), g = buildSegGrid(P, segS, segE, W), n = roads.length, wo = new Uint32Array(256 * 256 + 1), wi: number[] = [];
  for (let c = 0; c < 256 * 256; c++) { wo[c] = wi.length; const x = (c % 256) * 16, y = Math.floor(c / 256) * 16; walls.forEach((q, k) => { if (Math.min(q[0], q[2]) - 1 <= x + 16 && Math.max(q[0], q[2]) + 1 >= x && Math.min(q[1], q[3]) - 1 <= y + 16 && Math.max(q[1], q[3]) + 1 >= y) wi.push(k); }); } wo[65536] = wi.length;
  return { rx, ry, ox: rx * REGION, oy: ry * REGION, dtm, veg: new Uint8Array(512 * 512), lc: new Uint8Array(1024 * 512), eOff, ePts: P, eCls: Uint8Array.from(roads, (r) => r.c ?? 6), eFlg: Uint16Array.from(roads, (r) => r.f ?? 0), eWid: W, eLan: new Uint8Array(n).fill(2), eSpd: new Uint8Array(n).fill(90), eLay: new Int8Array(n), eNam: new Uint16Array(n), eRef: new Uint16Array(n), eGid: new Uint32Array(n), eA: new Uint32Array(n), eB: new Uint32Array(n), names: [''], refs: [''], segS, segE, gridO: g.off, gridS: g.idx, tOff: new Uint32Array(1), tPts: new Float32Array(0), tFlg: new Uint8Array(0), bTile: new Uint32Array(65), bO: new Float32Array(0), bVo: new Uint32Array(1), bV: new Float32Array(0), bRo: new Uint32Array(1), bRl: new Int32Array(0), bIo: new Uint32Array(1), bRi: new Uint32Array(0), walls: new Float32Array(walls.flat()), wOff: wo, wIdx: new Uint32Array(wi), pts: [], tex: [], texBase: 0 };
}
const world = (R: Region) => { const w = new World(); w.add(R); return w; };
const IDLE: Input = { throttle: 0, brake: 0, steer: 0, handbrake: false, reverse: false };
const run = (c: Vehicle, s: number, i: Partial<Input> = {}) => { for (let k = 0; k < s / DT; k++) c.step({ ...IDLE, ...i }); };
const O = 20 * REGION;

test('le véhicule repose sur la chaussée sans dériver ni osciller', () => {
  const c = new Vehicle(world(fake(() => 300, [{ p: [[1000, 1000, 300], [1000, 3000, 300]] }])), CARS[0]); c.place(O + 1000, O + 1500, 300, 0); run(c, 3);
  assert.ok(Math.hypot(...c.v) < 0.01, 'immobile'); assert.ok(Math.abs(c.p[1] - 300 - c.spec.cgH) < 0.06); assert.ok(Math.abs(c.p[0] - O - 1000) < 0.02); assert.ok(c.onRoad);
});
test('immobile en côte à 12 %, frein à main serré', () => {
  const c = new Vehicle(world(fake((_, y) => 200 + y * 0.12, [{ p: [[1000, 500, 260], [1000, 3500, 620]] }])), CARS[0]); c.place(O + 1000, O + 1500, 380, 0); run(c, 1, { handbrake: true, brake: 1 }); const y = c.p[2]; run(c, 4, { handbrake: true, brake: 1 }); assert.ok(Math.abs(c.p[2] - y) < 0.35, `glisse de ${Math.abs(c.p[2] - y)}`);
});
for (const s of CARS) test(`accélération, vitesse de pointe et freinage plausibles : ${s.name}`, () => {
  const c = new Vehicle(world(fake(() => 300, [{ p: [[1000, 10, 300], [1000, 4090, 300]], w: 12 }])), s); c.place(O + 1000, O + 40, 300, 0); let t = 0; while (c.speed < 100 / 3.6 && t < 30) { c.step({ ...IDLE, throttle: 1 }); t += DT; }
  assert.ok(t > 3.5 && t < 16, `0-100 en ${t.toFixed(1)} s`); while (c.speed < 100 / 3.6) c.step({ ...IDLE, throttle: 1 }); const z = c.p[2]; let g = 0; while (c.speed > 0.3 && g++ < 2000) c.step({ ...IDLE, brake: 1 }); const d = Math.abs(c.p[2] - z); assert.ok(d > 28 && d < 62, `arrêt depuis 100 km/h en ${d.toFixed(1)} m`);
});
test('la direction est progressive et le véhicule tourne du bon côté', () => {
  const c = new Vehicle(world(fake(() => 300, [])), CARS[0]); c.place(O + 2000, O + 1000, 300, 0); run(c, 3, { throttle: 0.5 }); run(c, 1.2, { throttle: 0.3, steer: 0.5 }); assert.ok(c.heading > 0.1, 'à droite'); assert.ok(c.rot(0, 1, 0)[1] > 0.97, 'reste à plat');
});
test('marche arrière', () => { const c = new Vehicle(world(fake(() => 300, [])), CARS[0]); c.place(O + 2000, O + 1000, 300, 0); run(c, 2, { throttle: 0.6, reverse: true }); assert.ok(c.speed < -1.5); });
test('carrefour en pente : surface continue, sans marche', () => {
  const R = fake((x, y) => 300 + x * 0.05 + y * 0.03, [{ p: [[500, 1000, 355], [1000, 1000, 380], [1500, 1000, 405]] }, { p: [[1000, 500, 365], [1000, 1000, 380], [1000, 1500, 395]] }]), h = newHit(); let prev = NaN, m = 0;
  for (let a = 0; a < 200; a++) { const x = 985 + a * 0.15, y = 998.5 + a * 0.012; if (!roadAt(R, x, y, 1e3, h)) continue; if (!Number.isNaN(prev)) m = Math.max(m, Math.abs(h.z - prev)); prev = h.z; } assert.ok(m < 0.05, `marche de ${m}`);
});
test('le terrain ne perce jamais la chaussée, même à flanc de coteau', () => {
  const R = fake((x, y) => 300 + x * 0.35 + Math.sin(y / 23) * 2, [{ p: Array.from({ length: 60 }, (_, i) => [1000 + Math.sin(i / 5) * 14, 1000 + i * 12, 650 + i * 0.4]) }]), G = new Ground(R), h = newHit(); let worst = -9;
  for (let i = 0; i < 4000; i++) { const x = 975 + (i * 37 % 500) / 10, y = 1020 + (i * 91 % 6600) / 10; if (roadAt(R, x, y, 1e3, h)) worst = Math.max(worst, G.height(x, y) - h.z); } assert.ok(worst < 0, `dépassement ${worst}`);
});
test('pont : on roule dessus et dessous, sans confusion de niveau', () => {
  const R = fake(() => 300, [{ p: [[1000, 900, 300], [1000, 1100, 300]] }, { p: [[900, 1000, 307], [1100, 1000, 307]], f: F.BRIDGE }]), W = world(R), c = newContact(); W.contact(O + 1000, O + 1000, 300, c); assert.equal(Math.round(c.z), 300); W.contact(O + 1000, O + 1000, 307, c); assert.equal(Math.round(c.z), 307);
  const v = new Vehicle(W, CARS[0]); v.place(O + 1000, O + 960, 300, 0); run(v, 8, { throttle: 0.6 }); assert.ok(v.p[1] < 302, 'passe dessous'); assert.ok(-v.p[2] > O + 1010);
});
test('garde-corps : impossible de quitter un viaduc', () => {
  const W = world(fake((x) => (x > 700 && x < 1700 ? 260 : 300), [{ p: [[600, 1000, 300], [1800, 1000, 300]], w: 8, f: F.BRIDGE }])), v = new Vehicle(W, CARS[0]); v.place(O + 900, O + 1000, 300, Math.PI / 2); for (let k = 0; k < 9 / DT; k++) v.step({ ...IDLE, throttle: 0.5, steer: k % 700 < 350 ? 0.35 : -0.5 }); assert.ok(v.p[1] > 299, `altitude ${v.p[1]}`);
});
test('tunnel : le terrain au-dessus ne gêne pas, la tête est percée', () => {
  const R = fake((x) => (x > 1000 && x < 1400 ? 330 : 300), [{ p: [[800, 1000, 300], [992, 1000, 300]], w: 8 }, { p: [[992, 1000, 300], [1408, 1000, 300]], w: 8, f: F.TUNNEL }, { p: [[1408, 1000, 300], [1700, 1000, 300]], w: 8 }]), W = world(R), v = new Vehicle(W, CARS[0]), P = makePath([[O + 850, O + 1000, 300], [O + 1650, O + 1000, 300]], () => 20), b = new Bot(v, P); v.place(O + 850, O + 1000, 300, Math.PI / 2);
  for (let k = 0; k < 90 / DT && !b.done; k++) { v.step(b.update()); assert.ok(v.p[1] < 302); } assert.ok(b.done, 'traverse'); const G = new Ground(R); let holes = 0; for (let i = 240; i < 262; i++) for (let j = 246; j < 254; j++) if (G.hole(i, j)) holes++; assert.ok(holes > 0, 'ouverture présente');
});
test('façade : le véhicule est arrêté, une chaussée reste toujours dégagée', () => {
  const wall = [[900, 1040, 1100, 1040, 299, 310]]; const a = new Vehicle(world(fake(() => 300, [], wall)), CARS[0]); a.place(O + 1000, O + 1000, 300, 0); run(a, 5, { throttle: 0.6 }); assert.ok(-a.p[2] < O + 1040, 'arrêté'); const b = new Vehicle(world(fake(() => 300, [{ p: [[1000, 900, 300], [1000, 1200, 300]] }], wall)), CARS[0]); b.place(O + 1000, O + 1000, 300, 0); run(b, 5, { throttle: 0.6 }); assert.ok(-b.p[2] > O + 1050, 'mur invisible sur la route');
});
test('le pilote suit un virage serré et une épingle', () => {
  const pts = [...Array.from({ length: 20 }, (_, i) => [1000, 1000 + i * 8, 300]), ...Array.from({ length: 10 }, (_, i) => [1005 - Math.cos(i / 9 * Math.PI) * 5, 1152 + Math.sin(i / 9 * Math.PI) * 5, 300]), ...Array.from({ length: 15 }, (_, i) => [1010, 1150 - i * 8, 300])], W = world(fake(() => 300, [{ p: pts, w: 4 }])), v = new Vehicle(W, CARS[1]), b = new Bot(v, makePath(pts.map(([x, y, z]) => [O + x, O + y, z]), () => 12)); v.place(O + 1000, O + 1000, 300, 0); for (let k = 0; k < 120 / DT && !b.done; k++) v.step(b.update()); assert.ok(b.done);
});
