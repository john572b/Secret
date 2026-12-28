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
  update(dt: number, me: { x: number; y: number; v: number }, tram: P2[], at: P2 = [me.x, me.y]): void {
    this.focus(at[0], at[1]); dt = Math.min(dt, 0.1); const a = [0, 0, 0, 0], b = [0, 0, 0, 0], M = new THREE.Matrix4(), q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), v = new THREE.Vector3(), o1 = new THREE.Vector3(1, 1, 1);
    for (const c of this.cars) {
      const fx = Math.sin(c.hd), fy = Math.cos(c.hd); let gap = 1e9; const see = (x: number, y: number, r: number) => { const dx = x - c.x, dy = y - c.y, l = dx * fx + dy * fy, w = Math.abs(dx * fy - dy * fx); if (l > 0 && l < 45 && w < 1.5 + l * 0.03) gap = Math.min(gap, l - r); };
      for (const o of this.cars) if (o !== c && Math.abs(o.x - c.x) + Math.abs(o.y - c.y) < 60) { const dh = Math.cos(o.hd - c.hd); if (dh > -0.6) see(o.x, o.y, 4.8); } see(me.x, me.y, 5.2); for (const t of tram) see(t[0], t[1], 5);
      const want = c.e.v * (c.e.L - c.s < 14 && (this.net.adj.get(c.f ? c.e.b : c.e.a)?.length ?? 0) > 2 ? 0.55 : 1), sG = 2 + c.v * 1.2; let acc = 1.8 * (1 - (c.v / Math.max(1, want)) ** 4); if (gap < 80) acc -= 1.8 * (sG / Math.max(0.4, gap)) ** 2; c.v = Math.max(0, c.v + Math.max(-7, Math.min(2, acc)) * dt); c.stop = c.v < 0.3 ? c.stop + dt : 0; c.s += c.v * dt;
      for (let g = 0; c.s >= c.e.L && g < 4; g++) { const n = c.f ? c.e.b : c.e.a, L = (this.net.adj.get(n) ?? []).filter((e) => e !== c.e && e.v >= 8 && !(e.one && e.a !== n)); if (!L.length) { c.s = 0; if (!c.e.one) c.f = !c.f; else c.stop = 99; break; } c.s -= c.e.L; const e = L[(Math.random() * L.length) | 0]; c.f = e.a === n; c.e = e; }
      const d = Math.hypot(c.x - at[0], c.y - at[1]); if (d > 330) { for (let t = 0; t < 12; t++) { const e = this.pool[(Math.random() * this.pool.length) | 0], s = Math.random() * e.L, p = this.net.at(e, s), D = Math.hypot(p[0] - at[0], p[1] - at[1]); if (D < 110 || D > 290 || this.cars.some((o) => o !== c && Math.hypot(o.x - p[0], o.y - p[1]) < 11)) continue; c.e = e; c.f = e.one || Math.random() < 0.5; c.s = c.f ? s : e.L - s; c.x = 1e9; c.stop = 0; c.v = e.v * 0.6; break; } } else if (c.stop > 14 && d > 60) { const e = this.pool[(Math.random() * this.pool.length) | 0]; const s = Math.random() * e.L, p = this.net.at(e, s); if (Math.hypot(p[0] - at[0], p[1] - at[1]) > 90) { c.e = e; c.f = true; c.s = s; c.x = 1e9; c.stop = 0; c.v = 5; } }
      this.pose(c, dt); if (d > 500) continue; const h = c.shape, m = (d < 45 ? this.near : this.far)[h], i = d < 45 ? a[h]++ : b[h]++; E.set(c.pitch * -1, Math.PI - c.hd, 0); q.setFromEuler(E); M.compose(v.set(c.x, c.z, -c.y), q, o1); m.setMatrixAt(i, M); const k = PAINTS[c.paint]; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(i, k.r, k.g, k.b, 1);
    }
    for (const [L, N] of [[this.near, a], [this.far, b]] as const) for (let h = 0; h < 4; h++) { const m = L[h], n = N[h]; m.count = n; m.visible = n > 0; m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; }
  }
}
/** Rame articulée : chaque caisse est posée entre deux points de la voie. */
const SEC = [-22.9, -16.1, -9.35, -2.6, 3.15, 9.85, 16.2, 22.9];
export class Tram {
  mesh: THREE.Mesh; path: P2[] = []; private S: number[] = [0]; s = 30; v = 0; dir = 1; private wait = 0; stops: number[] = []; private P0: Float32Array; private N0: Int8Array; private sec: Uint8Array; private ph: Phys; pts: P2[] = []; private c = newContact(); private cut: number;
  constructor(ph: Phys, lines: P2[][], g0: THREE.BufferGeometry, mat: THREE.Material, start = 0.5) {
    this.ph = ph; const L = lines; let cur = L.reduce((a, b) => (len(b) > len(a) ? b : a)); L.splice(L.indexOf(cur), 1);
    for (;;) { let best = -1, bd = 7, rev = false, front = false; for (let i = 0; i < L.length; i++) for (const r of [false, true]) for (const fr of [false, true]) { const l = r ? L[i].slice().reverse() : L[i], A = fr ? cur.slice(0, 2).reverse() : cur.slice(-2), B = fr ? l.slice(-2).reverse() : l.slice(0, 2), dx = B[0][0] - A[1][0], dy = B[0][1] - A[1][1], u = unit(A[0], A[1]), w = unit(B[0], B[1]), al = u[0] * w[0] + u[1] * w[1], side = Math.abs(dx * u[1] - dy * u[0]), d = Math.hypot(dx, dy) + side * 2.5; if (al > 0.8 && d < bd) { bd = d; best = i; rev = r; front = fr; } } if (best < 0) break; let l = L.splice(best, 1)[0]; if (rev) l = l.slice().reverse(); cur = front ? [...l, ...cur] : [...cur, ...l]; }
    this.path = []; for (const p of cur) { const n = this.path.length, a = this.path[n - 1], z = this.path[n - 2]; if (n && Math.hypot(p[0] - a[0], p[1] - a[1]) < 0.6) continue; if (n > 1) { const u = unit(z, a), w = unit(a, p); if (u[0] * w[0] + u[1] * w[1] < 0.72) continue; } this.path.push(p); } for (let k = 0; k < 2; k++) { const q: P2[] = [this.path[0]]; for (let i = 0; i < this.path.length - 1; i++) { const a = this.path[i], b = this.path[i + 1]; q.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]); } q.push(this.path[this.path.length - 1]); this.path = q; }
    for (let i = 1; i < this.path.length; i++) this.S.push(this.S[i - 1] + Math.hypot(this.path[i][0] - this.path[i - 1][0], this.path[i][1] - this.path[i - 1][1])); this.cut = this.len - 26; this.s = 26 + (this.len - 52) * start;
    const g = g0.clone(); this.P0 = new Float32Array(g.attributes.position.array); this.N0 = new Int8Array(g.attributes.normal.array); this.sec = new Uint8Array(this.P0.length / 3); for (let i = 0; i < this.sec.length; i++) { const x = this.P0[i * 3]; let k = 0; while (k < 6 && x > SEC[k + 1]) k++; this.sec[i] = k; } this.mesh = new THREE.Mesh(g, mat); this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; for (let k = 1; k * 620 < this.len - 80; k++) this.stops.push(k * 620);
  }
  get len(): number { return this.S[this.S.length - 1]; }
  private at(s: number): P2 { s = Math.max(0, Math.min(this.len, s)); let a = 0, b = this.S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (this.S[m] <= s) a = m; else b = m; } const t = (s - this.S[a]) / (this.S[b] - this.S[a] || 1), p = this.path[a], q = this.path[b]; return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; }
  update(dt: number, me: P2, eye: P2 = me): void {
    if (this.wait > 0) this.wait -= dt; let want = this.wait > 0 ? 0 : 10; const ahead = (this.dir > 0 ? this.cut - this.s : this.s - 26); if (ahead < 1) { this.dir *= -1; this.wait = 9; } for (const q of this.stops) { const d = (q - this.s) * this.dir; if (d > 0 && d < 0.5 + this.v * 0.05) this.wait = Math.max(this.wait, 8); if (d > 0) want = Math.min(want, Math.sqrt(1.6 * d) + 0.4); } want = Math.min(want, Math.sqrt(1.6 * Math.max(0, ahead)) + 0.3); const nose = this.at(this.s + this.dir * 30); if (Math.hypot(nose[0] - me[0], nose[1] - me[1]) < 9) want = 0; this.v += Math.max(-2.2 * dt, Math.min(0.9 * dt, want - this.v)); this.v = Math.max(0, this.v); this.s += this.v * dt * this.dir; const m = this.at(this.s), far = Math.hypot(m[0] - eye[0], m[1] - eye[1]) > 700; this.mesh.visible = !far; if (far) this.pts = []; else this.pose();
  }
  pose(): void {
    const J: [number, number, number][] = SEC.map((x) => { const p = this.at(this.s + x); this.ph.contact(p[0], p[1], 200, this.c); return [p[0], -p[1], this.c.z - (this.c.road || this.c.s === 1 ? 0 : 0.12)]; }); this.pts = J.map((j) => [j[0], -j[1]]); const P = this.mesh.geometry.attributes.position.array as Float32Array, N = this.mesh.geometry.attributes.normal.array as Int8Array;
    const F = J.slice(0, 7).map((a, k) => { const b = J[k + 1], dx = b[0] - a[0], dz = b[1] - a[1], dy = b[2] - a[2], l = Math.hypot(dx, dz, dy) || 1; return [a[0], a[2], a[1], dx / l, dy / l, dz / l, SEC[k]]; });
    for (let i = 0; i < this.sec.length; i++) { const f = F[this.sec[i]], x = this.P0[i * 3] - f[6], y = this.P0[i * 3 + 1], z = this.P0[i * 3 + 2], h = Math.hypot(f[3], f[5]), rx = -f[5] / h, rz = f[3] / h; P[i * 3] = f[0] + f[3] * x + rx * z; P[i * 3 + 1] = f[1] + f[4] * x + y; P[i * 3 + 2] = f[2] + f[5] * x + rz * z; const a = this.N0[i * 4], b = this.N0[i * 4 + 1], c = this.N0[i * 4 + 2]; N[i * 4] = f[3] / h * a + rx * c; N[i * 4 + 1] = b; N[i * 4 + 2] = f[5] / h * a + rz * c; }
    this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.attributes.normal.needsUpdate = true;
  }
}
const len = (l: P2[]) => { let s = 0; for (let i = 1; i < l.length; i++) s += Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]); return s; };
const unit = (a: P2, b: P2): P2 => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
void kitMaterial;
