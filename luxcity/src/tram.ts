import * as THREE from 'three';

type P2 = [number, number]; export type P3 = [number, number, number];
export interface Line { p: number[]; stops: [number, string][]; /** Tronçons sous caténaire : début, fin. */ wire?: number[][] }
interface Seg { p: number[]; s: number; stop: number }
/** Voies de garage : débuts et fins de parcours des rames courtes, et gorges d'aiguillage. */
export interface Nav { ways: { start: Seg[]; end: Seg[] }[]; zones: number[][] }
interface Way { dir: number; long: boolean; p: Float64Array; S: Float64Array; V: Float32Array; L: number; stops: [number, string][]; /** Tronçon commun avec la voie principale : de a à b, décalé de off. */ a: number; b: number; off: number; /** Passage de chaque gorge et manœuvre exclusive. */ z: ({ a: number; b: number; x: boolean } | null)[]; /** Parcours sans gêne : départ et arrivée à chaque arrêt, position à chaque seconde. */ dep: number[]; arr: number[]; T: number; prof: Float32Array }
export interface Rame { /** Parcours suivi. */ k: number; s: number; v: number; wait: number; next: number; pts: P3[]; mesh: number; served: number; long: boolean; /** Numéro de la course dans ce sens. */ trip: number; /** Heure de départ de la course. */ t0: number; lock: number }
/** Intervalles relevés sur mobiliteit.lu et luxtram.lu : 8 min sur toute la ligne, une rame courte entre deux, soit 4 min au centre. */
export const H = 480;
const SEC = [-22.9, -16.1, -9.35, -2.9, 2.9, 9.35, 16.1, 22.9], VMAX = 13.9, BRAKE = 0.95, POOL = 8, DWELL = 20, DMIN = 13, HALF = 23;
const near = (P: Float64Array, S: Float64Array, e: number, n: number) => { let b = 1e9, s = 0; for (let i = 3; i < P.length; i += 3) { const x = P[i] - P[i - 3], y = P[i + 1] - P[i - 2], t = Math.max(0, Math.min(1, ((e - P[i - 3]) * x + (n - P[i - 2]) * y) / (x * x + y * y || 1))), d = Math.hypot(e - P[i - 3] - x * t, n - P[i - 2] - y * t); if (d < b) { b = d; s = S[i / 3 - 1] + t * (S[i / 3] - S[i / 3 - 1]); } } return s; };
export class Trams {
  group = new THREE.Group(); ways: Way[]; cars: Rame[] = []; pts: P3[] = []; /** Horloge du service, en secondes. */ clock: number; private t0: number[] = []; private nL = 0; private nS = 0; private cL = 0; private lagS = 0; private lagN = 0;
  private meshes: { m: THREE.Mesh; d: THREE.Mesh[]; t: Rame | null }[] = []; private P0: Float32Array; private N0: Int8Array; private sec: Uint8Array; /** Sommets du pantographe. */ private pan: Uint8Array; private hold: { t: Rame; x: boolean }[][];
  private line: Line[];
  constructor(line: Line[], nav: Nav, g0: THREE.BufferGeometry, mat: THREE.Material, clock = 36000 + Math.random() * 3600) {
    this.line = line; this.clock = clock; const main = line.map((l) => this.way(l.p, l.stops)); this.ways = main.map((m, k) => ({ ...m, dir: k, long: true, a: 0, b: m.L, off: 0 }));
    for (const k of [0, 1]) { const M = main[k], N = nav.ways[k], L = line[k];
      for (const s of N.start) for (const e of N.end) {
        const sa = near(M.p, M.S, s.p[s.p.length - 3], s.p[s.p.length - 2]), sb = near(M.p, M.S, e.p[0], e.p[1]), p = s.p.slice(); let i = 0; while (i < M.S.length && M.S[i] <= sa + 0.2) i++; for (; i < M.S.length && M.S[i] < sb - 0.2; i++) p.push(M.p[i * 3], M.p[i * 3 + 1], M.p[i * 3 + 2]); p.push(...e.p);
        const w = this.way(p, []), a = near(w.p, w.S, s.p[s.p.length - 3], s.p[s.p.length - 2]), end = near(w.p, w.S, e.p[0], e.p[1]); const nm = (q: string) => L.stops.find((x) => x[1].includes(q))![1];
        w.stops = [[s.stop, nm(k ? 'Bouneweg' : 'Luxexpo')], ...L.stops.filter((q) => q[0] > sa + 5 && q[0] < sb - 5).map((q): [number, string] => [q[0] - sa + a, q[1]]), [end + e.stop, nm(k ? 'Luxexpo' : 'Bouneweg')]];
        this.ways.push({ ...w, dir: k, long: false, a, b: end, off: sa - a });
      } }
    for (const [i, w] of this.ways.entries()) w.z = nav.zones.map(([x0, y0, x1, y1]) => { let a = -1, b = -1; for (let q = 0; q < w.S.length; q++) if (w.p[q * 3] > x0 && w.p[q * 3] < x1 && w.p[q * 3 + 1] > y0 && w.p[q * 3 + 1] < y1) { if (a < 0) a = w.S[q]; b = w.S[q]; } return a < 0 ? null : { a, b, x: i > 1 && (a < w.L / 2 || i % 2 === 1) }; });
    this.hold = nav.zones.map(() => []); for (const w of this.ways) this.free(w); this.plan();
    this.P0 = new Float32Array(g0.attributes.position.array); this.N0 = new Int8Array(g0.attributes.normal.array); this.sec = new Uint8Array(this.P0.length / 3); for (let i = 0; i < this.sec.length; i++) { const x = this.P0[i * 3]; let k = 0; while (k < 6 && x > SEC[k + 1]) k++; this.sec[i] = k; } const km = g0.attributes.km?.array; this.pan = new Uint8Array(this.sec.length); if (km) for (let i = 0; i < this.pan.length; i++) this.pan[i] = +(km[i * 4 + 3] > 90 && km[i * 4 + 3] < 160);
    const tl = new Float32Array(this.P0); g0 = g0.clone(); g0.setAttribute('tl', new THREE.BufferAttribute(tl, 3)); const D = plates([...new Set(this.ways.map((w) => w.stops[w.stops.length - 1][1]))]);
    for (let i = 0; i < POOL; i++) { const m = new THREE.Mesh(g0.clone(), mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.visible = false; const d = D ? [0, 1].map(() => { const q = new THREE.Mesh(D.geo[0], D.mat); q.visible = false; this.group.add(q); return q; }) : []; this.group.add(m); this.meshes.push({ m, d, t: null }); }
    this.plates = D;
  }
  private plates: ReturnType<typeof plates>;
  /** Vitesse permise en chaque point, d'après les courbes. */
  private way(q: number[], stops: [number, string][]): Way {
    const p = Float64Array.from(q), m = p.length / 3, S = new Float64Array(m), V = new Float32Array(m).fill(VMAX); for (let i = 1; i < m; i++) S[i] = S[i - 1] + Math.hypot(p[i * 3] - p[i * 3 - 3], p[i * 3 + 1] - p[i * 3 - 2]);
    for (let i = 0; i < m; i++) { let a = i, b = i; while (a > 0 && S[i] - S[a] < 9) a--; while (b < m - 1 && S[b] - S[i] < 9) b++; if (a === i || b === i) continue; let h = Math.atan2(p[b * 3] - p[i * 3], p[b * 3 + 1] - p[i * 3 + 1]) - Math.atan2(p[i * 3] - p[a * 3], p[i * 3 + 1] - p[a * 3 + 1]); h -= Math.round(h / 6.283185) * 6.283185; V[i] = Math.max(4, Math.min(VMAX, Math.sqrt(0.9 / Math.max(1e-4, Math.abs(h) / ((S[b] - S[a]) / 2))))); }
    const W = V.slice(); for (let i = 0; i < m; i++) for (let j = i; j >= 0 && S[i] - S[j] < 24; j--) W[i] = Math.min(W[i], V[j]); for (let i = m - 2; i >= 0; i--) W[i] = Math.min(W[i], Math.sqrt(W[i + 1] ** 2 + 2 * BRAKE * 0.8 * (S[i + 1] - S[i])));
    return { dir: 0, long: true, p, S, V: W, L: S[m - 1], stops, a: 0, b: 0, off: 0, z: [], dep: [], arr: [], T: 0, prof: new Float32Array(0) };
  }
  /** Course à vide : elle donne les temps de parcours, donc l'horaire. */
  private free(w: Way): void {
    let s = w.stops[0][0], v = 0, n = 1, wait = 0, t = 0; const P: number[] = [], D = 0.1; w.dep = [0]; w.arr = [0];
    for (let i = 0; i < 60000; i++) { if (i % 10 === 0) P.push(s); let want = w.V[this.idx(w, s)]; if (wait > 0) { wait -= D; want = 0; if (wait <= 0) w.dep.push(t); } else { const d = w.stops[n][0] - s; if (d < 0.6 && v < 1.2) { w.arr.push(t); n++; if (n === w.stops.length) break; wait = DWELL; want = 0; } else want = Math.min(want, Math.sqrt(1.5 * Math.max(0, d)) + 0.25); } v = Math.max(0, v + Math.max(-(want === 0 ? 2.4 : 1.6) * D, Math.min(0.85 * D, want - v))); s += v * D; t += D; }
    P.push(s); w.T = t; w.prof = Float32Array.from(P);
  }
  /** Horaire : les rames courtes s'intercalent à mi-intervalle, calées sur le premier arrêt commun. */
  private plan(): void {
    const [A, B] = this.ways, at = (w: Way, q: string) => w.stops.findIndex((s) => s[1].includes(q)); let c = A.T + B.T + 300; this.cL = Math.ceil(c / H) * H; this.nL = this.cL / H; this.t0[0] = 0; this.t0[1] = A.T + (this.cL - A.T - B.T) / 2;
    for (let i = 2; i < this.ways.length; i++) { const w = this.ways[i], M = this.ways[w.dir], j = at(M, w.stops[1][1]); this.t0[i] = this.t0[w.dir] + M.dep[j] + H / 2 - w.dep[1]; }
    // correspondance entre une course et la suivante de la même rame, au moins 75 s après l'arrivée
    const S = this.ways.slice(2, 6), N = this.ways.slice(6), max = (q: Way[]) => Math.max(...q.map((w) => w.T)), lo = (a: number) => Math.min(...[0, 1, 2, 3].map((k) => this.t0[a + k])), hi = (a: number) => Math.max(...[0, 1, 2, 3].map((k) => this.t0[a + k])); this.lagS = Math.ceil((hi(2) + max(S) + 75 - lo(6)) / H); this.lagN = Math.ceil((hi(6) + max(N) + 75 - lo(2)) / H); this.nS = this.lagS + this.lagN;
    for (let v = 0; v < this.nL; v++) { const n = Math.floor((this.clock - v * H) / this.cL) * this.nL + v; const p = this.clock - n * H; this.put(true, p < this.t0[1] ? 0 : 1, n); }
    for (let v = 0; v < this.nS; v++) { const c0 = this.nS * H; let n = Math.floor((this.clock - lo(2) - v * H) / c0) * this.nS + v; const k = this.kind(0, n); if (this.clock < this.t0[k] + n * H) n -= this.nS; const m = n + this.lagS, q = this.kind(1, m); this.clock < this.t0[q] + m * H ? this.put(false, 0, n) : this.put(false, 1, m); }
  }
  /** Parcours d'une course courte : les deux voies de garage servent à tour de rôle. */
  private kind(dir: number, n: number): number { const e = (i: number) => ((i % 2) + 2) % 2; return dir ? 6 + e(n - this.lagS) * 2 + e(n) : 2 + e(n - this.lagN) * 2 + e(n); }
  private put(long: boolean, dir: number, trip: number): void {
    const k = long ? dir : this.kind(dir, trip), w = this.ways[k], t0 = this.t0[k] + trip * H, u = Math.max(0, Math.min(w.T, this.clock - t0)), i = Math.min(w.prof.length - 2, Math.floor(u)), s = w.prof[i] + (w.prof[i + 1] - w.prof[i]) * (u - i); let next = w.arr.findIndex((a, j) => j > 0 && a > u); const c: Rame = { k, s, v: Math.max(0, w.prof[i + 1] - w.prof[i]), wait: 0, next: next < 0 ? w.stops.length : next, pts: [], mesh: -1, served: 0, long, trip, t0, lock: -1 };
    const j = c.next - 1; if (u < w.dep[j]) { c.v = 0; c.s = w.stops[j][0]; c.wait = 0.01; } if (c.next === w.stops.length) { c.v = 0; c.wait = 0.01; } this.cars.push(c);
  }
  private idx(w: Way, s: number): number { let a = 0, b = w.S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (w.S[m] <= s) a = m; else b = m; } return a; }
  at(k: number, s: number): P3 { const w = this.ways[k]; s = Math.max(0, Math.min(w.L, s)); const a = this.idx(w, s), t = (s - w.S[a]) / (w.S[a + 1] - w.S[a] || 1), p = w.p, i = a * 3; return [p[i] + (p[i + 3] - p[i]) * t, p[i + 1] + (p[i + 4] - p[i + 1]) * t, p[i + 2] + (p[i + 5] - p[i + 2]) * t]; }
  /** Heure de départ prévue de l'arrêt où se tient la rame. */
  private due(t: Rame): number { const w = this.ways[t.k]; return t.next < w.stops.length ? t.t0 + w.dep[t.next - 1] : this.after(t).t0; }
  private after(t: Rame): { k: number; trip: number; t0: number } { const d = this.ways[t.k].dir; if (t.long) { const trip = d ? t.trip + this.nL : t.trip, k = d ^ 1; return { k, trip, t0: this.t0[k] + trip * H }; } const trip = t.trip + (d ? this.lagN : this.lagS), k = this.kind(d ^ 1, trip); return { k, trip, t0: this.t0[k] + trip * H }; }
  /** `me` : la voiture du joueur (est, nord, altitude), devant laquelle la rame s'arrête ; `eye` : le point de vue. */
  /** Voitures accidentées, devant lesquelles les rames s'arrêtent aussi. */
  obst: P3[] = [];
  update(dt: number, me: P3 | null, eye: P2): void {
    this.clock += dt; this.pts = []; const M = this.cars.map((t) => { const w = this.ways[t.k]; return t.s > w.a - 30 && t.s < w.b + 30 ? t.s + w.off : NaN; });
    for (const [z, q] of this.hold.entries()) this.hold[z] = q.filter(({ t }) => { const g = this.ways[t.k].z[z]; return g && t.s < g.b + HALF + 1 && t.s > g.a - 400; });
    this.cars.forEach((t, i) => {
      const w = this.ways[t.k]; let want = w.V[this.idx(w, t.s)]; const slow = (d: number) => { want = Math.min(want, d <= 0 ? 0 : Math.sqrt(1.5 * d)); };
      if (t.wait > 0) { t.wait -= dt; want = 0; if (t.wait <= 0 && this.clock < this.due(t)) t.wait = 1e-3; }
      else { const q = w.stops[t.next]; if (q) { const d = q[0] - t.s; if (d < 0.6 && t.v < 1.2) { t.wait = t.next === w.stops.length - 1 ? 40 : DMIN; t.next++; t.served++; want = 0; } else want = Math.min(want, Math.sqrt(1.5 * Math.max(0, d)) + 0.25); } }
      this.cars.forEach((o, j) => { if (o === t) return; const u = this.ways[o.k]; if (u.dir === w.dir && M[j] > M[i] && M[j] - M[i] < 500) slow(M[j] - M[i] - 60); else if (o.k === t.k && o.s > t.s) slow(o.s - t.s - 60); if (t.long && o.long) { const last = w.L - 25 - t.s; if (last > 200 && last < 420 && (o.k === t.k ? o.s > w.L - 90 && o.s > t.s : o.s < 200)) slow(last - 215); } });       // signal : le terminus doit être libre
      w.z.forEach((g, z) => { if (!g || t.s > g.b) return; const d = g.a - HALF - 2 - t.s, q = this.hold[z]; if (q.some((h) => h.t === t) || d < -2) return; if (d < 12 + (t.v * t.v) / 1.3) { if (q.some((h) => h.x || g.x)) slow(d); else if (t.wait <= 0) q.push({ t, x: g.x }); } });       // aiguillage : une manœuvre à la fois
      for (const o of me ? [me, ...this.obst] : this.obst) { const p = this.at(t.k, t.s), me = o; if (Math.hypot(p[0] - me[0], p[1] - me[1]) < 140) for (let d = 23; d < 28 + t.v * t.v * 0.55; d += 2) { const n = this.at(t.k, t.s + d); if (Math.hypot(n[0] - me[0], n[1] - me[1]) < 2.9 && Math.abs(n[2] - me[2]) < 3.5) { slow(d - 27); if (d < 30) want = 0; break; } } }
      t.v = Math.max(0, t.v + Math.max(-(want === 0 ? 2.4 : 1.6) * dt, Math.min(0.85 * dt, want - t.v))); t.s += t.v * dt;
      if (t.next >= w.stops.length && t.wait <= 0) { Object.assign(t, this.after(t)); t.s = this.ways[t.k].stops[0][0]; t.next = 1; t.v = 0; }                 // demi-tour : le poste de conduite change de bout
      const m = this.at(t.k, t.s); if (Math.hypot(m[0] - eye[0], m[1] - eye[1]) < 720) { t.pts = this.joints(t); this.pts.push(...t.pts); if (t.mesh < 0) { const f = this.meshes.findIndex((x) => !x.t); if (f >= 0) { t.mesh = f; this.meshes[f].t = t; } } if (t.mesh >= 0) this.pose(t); } else { t.pts = []; if (t.mesh >= 0) { const q = this.meshes[t.mesh]; q.t = null; q.m.visible = false; for (const d of q.d) d.visible = false; t.mesh = -1; } }
    });
  }
  dest(t: Rame): string { const w = this.ways[t.next >= this.ways[t.k].stops.length ? this.after(t).k : t.k]; return w.stops[w.stops.length - 1][1]; }
  /** Prochains passages à un arrêt, par sens : destination et minutes d'attente (0 : à quai). */
  board(name: string): { dir: number; dest: string; min: number }[] {
    const o: { dir: number; dest: string; min: number }[] = [];
    for (const dir of [0, 1]) { const L: { dir: number; dest: string; min: number; t: number }[] = [];
      for (const long of [true, false]) for (let n = Math.floor((this.clock - 6000) / H); n < this.clock / H + 3; n++) { const k = long ? dir : this.kind(dir, n), w = this.ways[k], j = w.stops.map((s) => s[1]).lastIndexOf(name); if (j < 0 || j === w.stops.length - 1) continue; const t = this.t0[k] + n * H + w.dep[j] - this.clock; if (t > 0 && t < 2 * H) L.push({ dir, dest: w.stops[w.stops.length - 1][1], min: t <= DWELL ? 0 : Math.ceil(t / 60), t }); }
      L.sort((a, b) => a.t - b.t); o.push(...L.slice(0, 2).map(({ dir, dest, min }) => ({ dir, dest, min }))); }
    return o;
  }
  /** L'avant du modèle est toujours en tête : feux blancs devant, rouges derrière. */
  private joints(t: Rame): P3[] { return SEC.map((x) => this.at(t.k, t.s + x)); }
  /** Hors caténaire, la rame roule sur ses réserves, pantographe replié. */
  private wired(t: Rame): number { const w = this.ways[t.k], W = this.line[w.dir].wire, s = t.s + w.off; if (!W || t.s < w.a - 5 || t.s > w.b + 5) return 1; let u = 0; for (const [a, b] of W) u = Math.max(u, Math.min(1, (s - a) / 12, (b - s) / 12)); return Math.max(0, u); }
  /** Chaque caisse est posée entre deux points de la voie. */
  private pose(t: Rame): void {
    const Q = this.meshes[t.mesh], g = Q.m; g.visible = true; const J = t.pts.map((p) => [p[0], -p[1], p[2]]), P = g.geometry.attributes.position.array as Float32Array, N = g.geometry.attributes.normal.array as Int8Array;
    const F = J.slice(0, 7).map((a, k) => { const b = J[k + 1], dx = b[0] - a[0], dz = b[1] - a[1], dy = b[2] - a[2], l = Math.hypot(dx, dz, dy) || 1; return [a[0], a[2], a[1], dx / l, dy / l, dz / l, SEC[k]]; });
    const up = 0.13 + 0.87 * this.wired(t);
    for (let i = 0; i < this.sec.length; i++) { const f = F[this.sec[i]], x = this.P0[i * 3] - f[6], y = this.pan[i] ? 3.36 + (this.P0[i * 3 + 1] - 3.36) * up : this.P0[i * 3 + 1], z = this.P0[i * 3 + 2], h = Math.hypot(f[3], f[5]), rx = -f[5] / h, rz = f[3] / h; P[i * 3] = f[0] + f[3] * x + rx * z; P[i * 3 + 1] = f[1] + f[4] * x + y; P[i * 3 + 2] = f[2] + f[5] * x + rz * z; const a = this.N0[i * 4], b = this.N0[i * 4 + 1], c = this.N0[i * 4 + 2]; N[i * 4] = f[3] / h * a + rx * c; N[i * 4 + 1] = b; N[i * 4 + 2] = f[5] / h * a + rz * c; }
    g.geometry.attributes.position.needsUpdate = true; g.geometry.attributes.normal.needsUpdate = true;
    if (this.plates) { const n = this.plates.names.indexOf(this.dest(t)); Q.d.forEach((d, e) => { const a = J[e ? 7 : 0], b = J[e ? 6 : 1], l = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, x = (a[0] - b[0]) / l, z = (a[1] - b[1]) / l; d.visible = true; d.geometry = this.plates!.geo[Math.max(0, n)]; d.position.set(a[0] - x * 1.06, a[2] + 2.56, a[1] - z * 1.06); d.rotation.set(0, Math.atan2(x, z), 0); }); }
  }
}
/** Girouettes : la destination, en lettres ambre, aux deux bouts de la rame. */
function plates(names: string[]): { geo: THREE.BufferGeometry[]; mat: THREE.Material; names: string[] } | null {
  if (typeof document === 'undefined') return null; const c = document.createElement('canvas'), W = 512, Hh = 72; c.width = W; c.height = Hh * names.length; const x = c.getContext('2d')!; x.fillStyle = '#050505'; x.fillRect(0, 0, W, c.height); x.fillStyle = '#ffb23e'; x.textAlign = 'center'; x.textBaseline = 'middle';
  names.forEach((n, i) => { const s = court(n); let f = 50; do x.font = `600 ${f}px Inter,system-ui,sans-serif`; while (x.measureText('T1  ' + s).width > W - 24 && --f > 18); x.fillText('T1  ' + s, W / 2, Hh * i + Hh / 2 + 2); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; const mat = new THREE.MeshBasicMaterial({ map: t }); return { names, mat, geo: names.map((_, i) => { const g = new THREE.PlaneGeometry(1.22, 0.2, 10, 1), u = g.attributes.uv as THREE.BufferAttribute, p = g.attributes.position as THREE.BufferAttribute; for (let q = 0; q < p.count; q++) { u.setY(q, 1 - (i + 1 - u.getY(q)) / names.length); const f = 2.44 - 0.57 * p.getY(q); p.setZ(q, f * (Math.pow(1 - Math.pow(Math.abs(p.getX(q)) / 1.31, 2.4), 1 / 2.4) - 1) - 0.57 * p.getY(q)); } return g; }) };
}
export const court = (n: string) => n.replace(/ - Luxembourg Airport.*| – Luxembourg Airport.*/, ' – Aéroport');
