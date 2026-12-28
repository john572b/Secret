// Circulation : voitures sur le réseau réel (conduite à droite, distances de sécurité) et tram articulé sur ses voies.
import * as THREE from 'three';
import { PAINTS, SHAPES } from './plants.ts';
import { kitMaterial } from './shade.ts';
import type { Phys } from './phys.ts';
import { newContact } from './phys.ts';
type P2 = [number, number];
interface Edge { p: P2[]; s: number[]; L: number; a: string; b: string; one: boolean; w: number; n: number; v: number; name: string }
interface Car { e: Edge; f: boolean; s: number; v: number; x: number; y: number; z: number; hd: number; pitch: number; paint: number; shape: number; off: number; stop: number }
const SPD: Record<string, number> = { primary: 13, secondary: 12, tertiary: 11, residential: 8, unclassified: 9, living_street: 5, service: 5 };
const id = (p: P2) => `${Math.round(p[0] * 2)},${Math.round(p[1] * 2)}`;
export class Net {
  edges: Edge[] = []; adj = new Map<string, Edge[]>(); private g = new Map<number, Edge[]>();
  constructor(ph: Phys) {
    const N = ph.idx.net, use = new Map<string, number>(); for (const r of N) for (const k of new Set(r.p.map(id))) use.set(k, (use.get(k) ?? 0) + 1);
    for (const r of N) { let st = 0; for (let i = 1; i < r.p.length; i++) if (i === r.p.length - 1 || use.get(id(r.p[i]))! > 1) { const p = r.p.slice(st, i + 1); st = i; const s = [0]; for (let k = 1; k < p.length; k++) s.push(s[k - 1] + Math.hypot(p[k][0] - p[k - 1][0], p[k][1] - p[k - 1][1])); const e: Edge = { p, s, L: s[s.length - 1], a: id(p[0]), b: id(p[p.length - 1]), one: r.o, w: r.w, n: r.n, v: SPD[r.h] ?? 6, name: r.s }; if (e.L < 0.2) continue; this.edges.push(e); for (const k of [e.a, e.b]) { const l = this.adj.get(k); if (l) l.push(e); else this.adj.set(k, [e]); } } }
    for (const e of this.edges) { const S = new Set<number>(); for (let s = 0; s <= e.L + 24; s += 25) { const q = this.at(e, Math.min(s, e.L)); S.add(this.key(q[0], q[1])); } for (const k of S) { const l = this.g.get(k); if (l) l.push(e); else this.g.set(k, [e]); } }
  }
  private key(x: number, y: number): number { return Math.floor((x + 4000) / 100) * 4096 + Math.floor((y + 6000) / 100); }
  /** Rues passant à moins de `R` mètres environ. */
  around(x: number, y: number, R: number): Edge[] { const S = new Set<Edge>(), n = Math.ceil(R / 100); for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) for (const e of this.g.get(this.key(x + i * 100, y + j * 100)) ?? []) S.add(e); return [...S]; }
  at(e: Edge, s: number): [number, number, number, number] { let i = 1; while (i < e.s.length - 1 && e.s[i] < s) i++; const l = e.s[i] - e.s[i - 1] || 1, t = Math.max(0, Math.min(1, (s - e.s[i - 1]) / l)), a = e.p[i - 1], b = e.p[i]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / l, (b[1] - a[1]) / l]; }
  /** Rue la plus proche d'un point. */
  near(E: number, N: number, max = 25): { e: Edge; d: number; x: number; y: number; hd: number } | null { let B: ReturnType<Net['near']> = null; for (const e of this.around(E, N, Math.max(max, 1))) for (let i = 1; i < e.p.length; i++) { const a = e.p[i - 1], b = e.p[i], dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy, t = Math.max(0, Math.min(1, ((E - a[0]) * dx + (N - a[1]) * dy) / (L || 1))), x = a[0] + dx * t, y = a[1] + dy * t, d = Math.hypot(E - x, N - y); if (d < (B ? B.d : max)) B = { e, d, x, y, hd: Math.atan2(dx, dy) }; } return B; }
}
export class Traffic {
  group = new THREE.Group(); cars: Car[] = []; private near: THREE.InstancedMesh[]; private far: THREE.InstancedMesh[]; private net: Net; private ph: Phys; private pool: Edge[]; private px = 1e9; private py = 0; private c = newContact();
  constructor(net: Net, ph: Phys, k: Record<string, THREE.BufferGeometry>, mat: THREE.Material, n: number) {
    this.net = net; this.ph = ph; this.pool = net.edges.filter((e) => e.v >= 8 && e.L > 12); const mk = (g: THREE.BufferGeometry, m: number) => { const h = g.clone(); h.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); const q = new THREE.InstancedMesh(h, mat, m); q.castShadow = q.receiveShadow = true; q.frustumCulled = false; q.count = 0; this.group.add(q); return q; }; this.near = [...'abcd'].map((c) => mk(k[`car${c}0`], n)); this.far = [...'abcd'].map((c) => mk(k[`car${c}1`], n));
    this.n = n;
  }
  private n: number;
  /** Rues où faire naître des voitures : seulement autour du joueur. */
  private focus(x: number, y: number): void { if (Math.hypot(x - this.px, y - this.py) < 60) return; this.px = x; this.py = y; const l = this.net.around(x, y, 330).filter((e) => e.v >= 8 && e.L > 12); if (l.length) this.pool = l; while (this.cars.length < this.n) { const k = this.cars.length; this.spawn(); if (this.cars.length === k) break; } }
  private lane(e: Edge): number { return e.one ? (e.n > 1 ? e.w * 0.25 : 0) : Math.max(1.4, Math.min(e.w * 0.25, 2.9)); }
  private spawn(): void { for (let t = 0; t < 30; t++) { const e = this.pool[(Math.random() * this.pool.length) | 0], f = e.one || Math.random() < 0.5, s = 3 + Math.random() * (e.L - 6), c: Car = { e, f, s, v: e.v * 0.6, x: 1e9, y: 0, z: 0, hd: 0, pitch: 0, paint: (Math.random() * PAINTS.length) | 0, shape: 'abcd'.indexOf(SHAPES[(Math.random() * SHAPES.length) | 0]), off: this.lane(e), stop: 0 }; this.pose(c, 1); if (this.cars.some((o) => Math.hypot(o.x - c.x, o.y - c.y) < 9)) continue; this.cars.push(c); return; } }
  private pose(c: Car, dt: number): void {
    const sg = c.f ? 1 : -1, s = c.f ? c.s : c.e.L - c.s, q = this.net.at(c.e, s), ux = q[2] * sg, uy = q[3] * sg; const o = this.lane(c.e); c.off += (o - c.off) * Math.min(1, dt * 1.5); const x = q[0] + uy * c.off, y = q[1] - ux * c.off, h = Math.atan2(ux, uy), first = Math.hypot(x - c.x, y - c.y) > 12, k = first ? 1 : Math.min(1, dt * 7); c.x += (x - c.x) * k; c.y += (y - c.y) * k; let d = h - c.hd; d -= Math.round(d / 6.28318) * 6.28318; c.hd += d * (first ? 1 : Math.min(1, dt * (1 + c.v * 0.35)));
    const fx = Math.sin(c.hd), fy = Math.cos(c.hd), g = (a: number) => { this.ph.contact(c.x + fx * a, c.y + fy * a, first ? 200 : c.z + 1.5, this.c); return this.c.z; }, za = g(1.35), zb = g(-1.35), z = (za + zb) / 2; c.z += (z - c.z) * (first ? 1 : Math.min(1, dt * 12)); c.pitch += (Math.atan2(za - zb, 2.7) - c.pitch) * (first ? 1 : Math.min(1, dt * 9));
  }
  update(dt: number, me: { x: number; y: number; v: number }, tram: P3[], at: P2 = [me.x, me.y]): void {
    this.focus(at[0], at[1]); dt = Math.min(dt, 0.1); const a = [0, 0, 0, 0], b = [0, 0, 0, 0], M = new THREE.Matrix4(), q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), v = new THREE.Vector3(), o1 = new THREE.Vector3(1, 1, 1);
    for (const c of this.cars) {
      const fx = Math.sin(c.hd), fy = Math.cos(c.hd); let gap = 1e9; const see = (x: number, y: number, r: number) => { const dx = x - c.x, dy = y - c.y, l = dx * fx + dy * fy, w = Math.abs(dx * fy - dy * fx); if (l > 0 && l < 45 && w < 1.5 + l * 0.03) gap = Math.min(gap, l - r); };
      for (const o of this.cars) if (o !== c && Math.abs(o.x - c.x) + Math.abs(o.y - c.y) < 60) { const dh = Math.cos(o.hd - c.hd); if (dh > -0.6) see(o.x, o.y, 4.8); } see(me.x, me.y, 5.2); for (const t of tram) if (Math.abs(t[2] - c.z) < 4) see(t[0], t[1], 5);
      const want = c.e.v * (c.e.L - c.s < 14 && (this.net.adj.get(c.f ? c.e.b : c.e.a)?.length ?? 0) > 2 ? 0.55 : 1), sG = 2 + c.v * 1.2; let acc = 1.8 * (1 - (c.v / Math.max(1, want)) ** 4); if (gap < 80) acc -= 1.8 * (sG / Math.max(0.4, gap)) ** 2; c.v = Math.max(0, c.v + Math.max(-7, Math.min(2, acc)) * dt); c.stop = c.v < 0.3 ? c.stop + dt : 0; c.s += c.v * dt;
      for (let g = 0; c.s >= c.e.L && g < 4; g++) { const n = c.f ? c.e.b : c.e.a, L = (this.net.adj.get(n) ?? []).filter((e) => e !== c.e && e.v >= 8 && !(e.one && e.a !== n)); if (!L.length) { c.s = 0; if (!c.e.one) c.f = !c.f; else c.stop = 99; break; } c.s -= c.e.L; const e = L[(Math.random() * L.length) | 0]; c.f = e.a === n; c.e = e; }
      const d = Math.hypot(c.x - at[0], c.y - at[1]); if (d > 330) { for (let t = 0; t < 12; t++) { const e = this.pool[(Math.random() * this.pool.length) | 0], s = Math.random() * e.L, p = this.net.at(e, s), D = Math.hypot(p[0] - at[0], p[1] - at[1]); if (D < 110 || D > 290 || this.cars.some((o) => o !== c && Math.hypot(o.x - p[0], o.y - p[1]) < 11)) continue; c.e = e; c.f = e.one || Math.random() < 0.5; c.s = c.f ? s : e.L - s; c.x = 1e9; c.stop = 0; c.v = e.v * 0.6; break; } } else if (c.stop > 14 && d > 60) { const e = this.pool[(Math.random() * this.pool.length) | 0]; const s = Math.random() * e.L, p = this.net.at(e, s); if (Math.hypot(p[0] - at[0], p[1] - at[1]) > 90) { c.e = e; c.f = true; c.s = s; c.x = 1e9; c.stop = 0; c.v = 5; } }
      this.pose(c, dt); if (d > 500) continue; const h = c.shape, m = (d < 45 ? this.near : this.far)[h], i = d < 45 ? a[h]++ : b[h]++; E.set(c.pitch * -1, Math.PI - c.hd, 0); q.setFromEuler(E); M.compose(v.set(c.x, c.z, -c.y), q, o1); m.setMatrixAt(i, M); const k = PAINTS[c.paint]; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(i, k.r, k.g, k.b, 1);
    }
    for (const [L, N] of [[this.near, a], [this.far, b]] as const) for (let h = 0; h < 4; h++) { const m = L[h], n = N[h]; m.count = n; m.visible = n > 0; m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; }
  }
}
/** Un point de la rame ou de la voie : est, nord, altitude. */
export type P3 = [number, number, number];
interface Way { p: Float64Array; S: Float64Array; V: Float32Array; L: number; stops: [number, string][] }
export interface Rame { /** Sens : 0 aéroport → stade, 1 retour. */ k: number; s: number; v: number; wait: number; next: number; pts: P3[]; mesh: number; served: number }
/** Joints entre les sept caisses, en mètres depuis le milieu. */
const SEC = [-22.9, -16.1, -9.35, -2.6, 3.15, 9.85, 16.2, 22.9], VMAX = 13.9, BRAKE = 0.95, POOL = 7;
/** Ligne de tram : toutes les rames circulent en boucle, aéroport → stade → aéroport, et desservent chaque arrêt. */
export class Trams {
  group = new THREE.Group(); ways: Way[]; cars: Rame[] = []; pts: P3[] = []; private meshes: { m: THREE.Mesh; t: Rame | null }[] = []; private P0: Float32Array; private N0: Int8Array; private sec: Uint8Array;
  constructor(line: { p: number[]; stops: [number, string][] }[], g0: THREE.BufferGeometry, mat: THREE.Material, n = 22) {
    this.ways = line.map((l) => {
      const p = Float64Array.from(l.p), m = p.length / 3, S = new Float64Array(m), V = new Float32Array(m).fill(VMAX); for (let i = 1; i < m; i++) S[i] = S[i - 1] + Math.hypot(p[i * 3] - p[i * 3 - 3], p[i * 3 + 1] - p[i * 3 - 2]);
      for (let i = 0; i < m; i++) { let a = i, b = i; while (a > 0 && S[i] - S[a] < 9) a--; while (b < m - 1 && S[b] - S[i] < 9) b++; if (a === i || b === i) continue; let h = Math.atan2(p[b * 3] - p[i * 3], p[b * 3 + 1] - p[i * 3 + 1]) - Math.atan2(p[i * 3] - p[a * 3], p[i * 3 + 1] - p[a * 3 + 1]); h -= Math.round(h / 6.283185) * 6.283185; V[i] = Math.max(4, Math.min(VMAX, Math.sqrt(0.9 / Math.max(1e-4, Math.abs(h) / ((S[b] - S[a]) / 2))))); }
      const W = V.slice(); for (let i = 0; i < m; i++) for (let j = i; j >= 0 && S[i] - S[j] < 24; j--) W[i] = Math.min(W[i], V[j]); for (let i = m - 2; i >= 0; i--) W[i] = Math.min(W[i], Math.sqrt(W[i + 1] ** 2 + 2 * BRAKE * 0.8 * (S[i + 1] - S[i])));
      return { p, S, V: W, L: S[m - 1], stops: l.stops };
    });
    const T = this.ways[0].L + this.ways[1].L - 100; for (let i = 0; i < n; i++) { let g = 25 + (i + 0.35) * T / n, k = 0; if (g > this.ways[0].L - 25) { g -= this.ways[0].L - 50; k = 1; } const w = this.ways[k]; this.cars.push({ k, s: g, v: 8, wait: 0, next: w.stops.findIndex((q) => q[0] > g + 1), pts: [], mesh: -1, served: 0 }); }
    this.P0 = new Float32Array(g0.attributes.position.array); this.N0 = new Int8Array(g0.attributes.normal.array); this.sec = new Uint8Array(this.P0.length / 3); for (let i = 0; i < this.sec.length; i++) { const x = this.P0[i * 3]; let k = 0; while (k < 6 && x > SEC[k + 1]) k++; this.sec[i] = k; } const tl = new Float32Array(this.P0.length); for (let i = 0; i < tl.length; i += 3) { tl[i] = this.P0[i]; tl[i + 1] = this.P0[i + 1]; tl[i + 2] = this.P0[i + 2]; } g0 = g0.clone(); g0.setAttribute('tl', new THREE.BufferAttribute(tl, 3));
    for (let i = 0; i < POOL; i++) { const m = new THREE.Mesh(g0.clone(), mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.visible = false; this.group.add(m); this.meshes.push({ m, t: null }); }
  }
  private idx(w: Way, s: number): number { let a = 0, b = w.S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (w.S[m] <= s) a = m; else b = m; } return a; }
  at(k: number, s: number): P3 { const w = this.ways[k]; s = Math.max(0, Math.min(w.L, s)); const a = this.idx(w, s), t = (s - w.S[a]) / (w.S[a + 1] - w.S[a] || 1), p = w.p, i = a * 3; return [p[i] + (p[i + 3] - p[i]) * t, p[i + 1] + (p[i + 4] - p[i + 1]) * t, p[i + 2] + (p[i + 5] - p[i + 2]) * t]; }
  /** Position sur la boucle entière. */
  loop(t: Rame): number { return (t.k ? this.ways[0].L - 50 : 0) + t.s; }
  /** `me` : la voiture du joueur (est, nord, altitude), devant laquelle la rame s'arrête ; `eye` : le point de vue. */
  update(dt: number, me: P3 | null, eye: P2): void {
    const T = this.ways[0].L + this.ways[1].L - 100, order = this.cars.map((t) => ({ t, g: this.loop(t) })).sort((a, b) => a.g - b.g); this.pts = [];
    order.forEach(({ t, g }, i) => {
      const w = this.ways[t.k], front = order[(i + 1) % order.length]; let gap = front.g - g; if (order.length < 2) gap = T; else if (gap <= 0) gap += T; let want = w.V[this.idx(w, t.s)]; const slow = (d: number) => { want = Math.min(want, d <= 0 ? 0 : Math.sqrt(1.5 * d)); };
      if (t.wait > 0) { t.wait -= dt; want = 0; } else { const q = w.stops[t.next]; if (q) { const d = q[0] - t.s; if (d < 0.6 && t.v < 1.2) { t.wait = t.next === w.stops.length - 1 ? 24 : 14; t.next++; t.served++; want = 0; } else want = Math.min(want, Math.sqrt(1.5 * Math.max(0, d)) + 0.25); } }
      slow(gap - 60); const last = w.L - 25 - t.s; if (last > 200 && last < 420 && gap < last + 190) slow(last - 215);              // signal : la rame suivante attend que le terminus soit libre
      if (me && Math.hypot(me[0] - eye[0], me[1] - eye[1]) < 1e5) { const p = this.at(t.k, t.s); if (Math.hypot(p[0] - me[0], p[1] - me[1]) < 140) for (let d = 23; d < 28 + t.v * t.v * 0.55; d += 2) { const n = this.at(t.k, t.s + d); if (Math.hypot(n[0] - me[0], n[1] - me[1]) < 2.9 && Math.abs(n[2] - me[2]) < 3.5) { slow(d - 27); if (d < 30) want = 0; break; } } }
      t.v = Math.max(0, t.v + Math.max(-(want === 0 ? 2.4 : 1.6) * dt, Math.min(0.85 * dt, want - t.v))); t.s += t.v * dt;
      if (t.next >= w.stops.length && t.wait <= 0) { t.k ^= 1; t.s = this.ways[t.k].stops[0][0]; t.next = 1; t.v = 0; }                                  // demi-tour : le poste de conduite change de bout
      const m = this.at(t.k, t.s); if (Math.hypot(m[0] - eye[0], m[1] - eye[1]) < 720) { t.pts = this.joints(t); this.pts.push(...t.pts); if (t.mesh < 0) { const f = this.meshes.findIndex((x) => !x.t); if (f >= 0) { t.mesh = f; this.meshes[f].t = t; } } if (t.mesh >= 0) this.pose(t); } else { t.pts = []; if (t.mesh >= 0) { const q = this.meshes[t.mesh]; q.t = null; q.m.visible = false; t.mesh = -1; } }
    });
  }
  private joints(t: Rame): P3[] { const f = t.k ? -1 : 1; return SEC.map((x) => this.at(t.k, t.s + f * x)); }
  /** Chaque caisse est posée entre deux points de la voie. */
  private pose(t: Rame): void {
    const g = this.meshes[t.mesh].m; g.visible = true; const J = t.pts.map((p) => [p[0], -p[1], p[2]]), P = g.geometry.attributes.position.array as Float32Array, N = g.geometry.attributes.normal.array as Int8Array;
    const F = J.slice(0, 7).map((a, k) => { const b = J[k + 1], dx = b[0] - a[0], dz = b[1] - a[1], dy = b[2] - a[2], l = Math.hypot(dx, dz, dy) || 1; return [a[0], a[2], a[1], dx / l, dy / l, dz / l, SEC[k]]; });
    for (let i = 0; i < this.sec.length; i++) { const f = F[this.sec[i]], x = this.P0[i * 3] - f[6], y = this.P0[i * 3 + 1], z = this.P0[i * 3 + 2], h = Math.hypot(f[3], f[5]), rx = -f[5] / h, rz = f[3] / h; P[i * 3] = f[0] + f[3] * x + rx * z; P[i * 3 + 1] = f[1] + f[4] * x + y; P[i * 3 + 2] = f[2] + f[5] * x + rz * z; const a = this.N0[i * 4], b = this.N0[i * 4 + 1], c = this.N0[i * 4 + 2]; N[i * 4] = f[3] / h * a + rx * c; N[i * 4 + 1] = b; N[i * 4 + 2] = f[5] / h * a + rz * c; }
    g.geometry.attributes.position.needsUpdate = true; g.geometry.attributes.normal.needsUpdate = true;
  }
}
/** Panneaux au nom des arrêts, lisibles des deux côtés. */
export function stopSigns(S: [number, number, number, number, string][]): THREE.Mesh {
  const N = [...new Set(S.map((s) => s[4]))], W = 512, H = 104, C = 2, R = Math.max(1, Math.ceil(N.length / C)), c = document.createElement('canvas'); c.width = W * C; c.height = H * R; const x = c.getContext('2d')!;
  N.forEach((n, i) => { const a = (i % C) * W, b = Math.floor(i / C) * H; x.fillStyle = '#15181c'; x.fillRect(a, b, W, H); x.fillStyle = '#d8342b'; x.fillRect(a, b, 78, H); x.fillStyle = '#fff'; x.textBaseline = 'middle'; x.textAlign = 'center'; x.font = '700 54px Inter,system-ui,sans-serif'; x.fillText('T', a + 39, b + H / 2 + 3); x.textAlign = 'left'; let f = 46; do x.font = `600 ${f}px Inter,system-ui,sans-serif`; while (x.measureText(n).width > W - 108 && --f > 18); x.fillText(n, a + 94, b + H / 2 + 3); });
  const P: number[] = [], U: number[] = [], I: number[] = []; for (const [e, n, z, ang, name] of S) { const i = N.indexOf(name), u0 = (i % C) / C, v1 = 1 - Math.floor(i / C) / R; for (const f of [1, -1]) { const dx = Math.cos(ang) * f, dy = Math.sin(ang) * f, ox = dy * 0.078, oy = -dx * 0.078, k = P.length / 3; for (const [q, r] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(e + dx * 1.1 * q + ox, z + 0.23 * r, -(n + dy * 1.1 * q + oy)); U.push(u0 + (q + 1) / 2 / C, v1 - (1 - r) / 2 / R); } I.push(k, k + 1, k + 2, k, k + 2, k + 3); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t }));
}
void kitMaterial;
