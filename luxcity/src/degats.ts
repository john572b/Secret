// Rendu des chocs : tôle froissée de la voiture conduite, mobilier projeté, éclats, étincelles et fumée.
import * as THREE from 'three';
import { tourne, type Chocs, type Eclat } from './chocs.ts';
import type { Impact } from './vehicle.ts';
import { teinte } from './plants.ts';
type Geo = THREE.BufferGeometry;
const fr = (x: number) => x - Math.floor(x), h3 = (x: number, y: number, z: number) => fr(Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453);
/** Bruit lissé, pour que la tôle plisse sans se déchirer. */
function bruit(x: number, y: number, z: number): number { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), a = x - i, b = y - j, c = z - k, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b), w = c * c * (3 - 2 * c), L = (p: number, q: number, t: number) => p + (q - p) * t; return L(L(L(h3(i, j, k), h3(i + 1, j, k), u), L(h3(i, j + 1, k), h3(i + 1, j + 1, k), u), v), L(L(h3(i, j, k + 1), h3(i + 1, j, k + 1), u), L(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), u), v), w); }
/** Enfoncement maximal (m) d'un choc à v m/s. */
export const creux = (v: number): number => Math.min(0.52, Math.max(0, v - 2.5) * 0.036);
/** Déplace un point de la caisse sous un choc ; rend faux si le point n'est pas touché. `p` et `p0` : position actuelle et d'origine. */
export function froisse(i: Impact, D: number, p: number[], p0: number[]): boolean {
  const dx = p[0] - i.x, dz = p[2] - i.z, s = dx * i.nx + dz * i.nz, t = -dx * i.nz + dz * i.nx, Z = D * 2.6 + 0.12; if (s > Z || s < -0.5) return false;
  const a = Math.abs(t), L = i.r ? 0 : 0.7 + 0.03 * i.v, f = i.r ? Math.exp(-((t / (i.r + 0.24)) ** 2)) * 1.3 : a < L * 0.6 ? 1 : a > L * 1.3 ? 0 : (1 + Math.cos(Math.PI * (a - L * 0.6) / (L * 0.7))) / 2, haut = i.r && i.r < 0.5 ? 1 : p[1] > 1.1 ? Math.max(0, 1 - (p[1] - 1.1) * 1.6) : 1; if (f * haut < 0.02) return false;
  const n = bruit(p0[0] * 5, p0[1] * 6, p0[2] * 5), m = bruit(p0[0] * 13 + 5, p0[1] * 13, p0[2] * 13), pli = 1 - Math.abs(2 * bruit(p0[0] * 4 + 9, p0[1] * 8, p0[2] * 9) - 1), Df = D * f * haut * (0.62 + 0.36 * n + 0.34 * pli * pli + 0.14 * m), s1 = s < 0 ? Df + s * 0.35 : Df + s * (Z - Df) / Z, k = Math.max(0, 1 - Math.max(0, s) / Z), d = s1 - s;
  let x = p[0] + i.nx * d - i.nz * (m - 0.5) * D * 0.35 * k * f, y = p[1] + ((n - 0.5) * 0.6 + (p0[1] > 0.55 && p0[1] < 1.05 && Math.abs(i.nz) > 0.7 && s > 0 ? 0.55 * Math.sin(Math.PI * Math.min(1, s / (Z * 0.9))) * (0.5 + pli) : 0)) * D * k * f, z = p[2] + i.nz * d + i.nx * (m - 0.5) * D * 0.35 * k * f; const ex = x - p0[0], ey = y - p0[1], ez = z - p0[2], e = Math.hypot(ex, ey, ez); if (e > 0.6) { const q = 0.6 / e; x = p0[0] + ex * q; y = p0[1] + ey * q; z = p0[2] + ez * q; }
  p[0] = x; p[1] = Math.max(0.09, y); p[2] = z; return true;
}
/** Carrosserie du joueur : chaque pièce garde une copie déformable. */
export class Tole {
  private L: { g: Geo; P0: Float32Array; N0: THREE.TypedArray; s: number }[] = []; /** Point du choc dans la pièce et gravité, pour les éraflures et les vitres fêlées. */ hits = Array.from({ length: 6 }, () => new THREE.Vector4());
  /** Centres des roues (gauche et droite avant, puis arrière) : d'origine, et recul sous les chocs. */
  private R0: number[][] = []; recul: number[][] = [0, 1, 2, 3].map(() => [0, 0, 0]);
  roues(wb: number, tf: number, tr: number): void { this.R0 = [[-tf / 2, 0.36, -wb / 2], [tf / 2, 0.36, -wb / 2], [-tr / 2, 0.36, wb / 2], [tr / 2, 0.36, wb / 2]]; this.recul.forEach((r) => r.fill(0)); }
  vide(): void { this.recul.forEach((r) => r.fill(0)); for (const l of this.L) l.g.dispose(); this.L = []; this.hits.forEach((h) => h.set(0, 0, 0, 0)); }
  /** `s` = −1 si la pièce est tournée d'un demi-tour. */
  attach(m: THREE.Mesh, s: number): void { const o = m.geometry as Geo, g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(o.attributes)) g.setAttribute(k, k === 'position' || k === 'normal' ? (a as THREE.BufferAttribute).clone() : a); g.setIndex(o.index); g.boundingSphere = o.boundingSphere; m.geometry = g; this.L.push({ g, P0: o.attributes.position.array as Float32Array, N0: o.attributes.normal.array as THREE.TypedArray, s }); }
  repare(): void { this.recul.forEach((r) => r.fill(0)); for (const l of this.L) { const a = l.g.attributes; (a.position.array as Float32Array).set(l.P0); (a.normal.array as Int8Array).set(l.N0 as Int8Array); a.position.needsUpdate = a.normal.needsUpdate = true; } this.hits.forEach((h) => h.set(0, 0, 0, 0)); }
  frappe(i: Impact): void {
    const D = creux(i.v), g = Math.min(1, 0.25 + D * 2), s0 = this.L[0]?.s ?? 1; let w = this.hits[0]; for (const h of this.hits) { if (h.w > 0 && Math.hypot(h.x - i.x * s0, h.z - i.z * s0) < 0.35) { w = h; break; } if (h.w < w.w) w = h; } if (g >= w.w || Math.hypot(w.x - i.x * s0, w.z - i.z * s0) < 0.35) w.set(i.x * s0, i.y, i.z * s0, Math.max(g, w.w > 0 && Math.hypot(w.x - i.x * s0, w.z - i.z * s0) < 0.35 ? Math.min(1, w.w + g * 0.3) : g)); if (D < 0.012) return;
    this.R0.forEach((o, k) => { const r = this.recul[k], p = [o[0] + r[0], o[1], o[2] + r[2]]; if (froisse(i, D * 0.75, p, o)) { const m = (x: number, l: number) => Math.max(-l, Math.min(l, x)); r[0] = m(p[0] - o[0], 0.12); r[2] = m(p[2] - o[2], 0.26); } });
    for (const l of this.L) {
      const A = l.g.attributes.position as THREE.BufferAttribute, P = A.array as Float32Array, n = A.count, T = new Uint8Array(n), p = [0, 0, 0], q = [0, 0, 0]; let any = false; for (let k = 0; k < n; k++) { const o = k * 3; p[0] = P[o] * l.s; p[1] = P[o + 1]; p[2] = P[o + 2] * l.s; q[0] = l.P0[o] * l.s; q[1] = l.P0[o + 1]; q[2] = l.P0[o + 2] * l.s; if (!froisse(i, D, p, q)) continue; any = true; T[k] = 1; P[o] = p[0] * l.s; P[o + 1] = p[1]; P[o + 2] = p[2] * l.s; } if (!any) continue; A.needsUpdate = true;
      const I = l.g.index!.array, S = new Float32Array(n * 3); for (let t = 0; t < I.length; t += 3) { const a = I[t], b = I[t + 1], c = I[t + 2]; if (!(T[a] | T[b] | T[c])) continue; const ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2], ux = P[b * 3] - ax, uy = P[b * 3 + 1] - ay, uz = P[b * 3 + 2] - az, vx = P[c * 3] - ax, vy = P[c * 3 + 1] - ay, vz = P[c * 3 + 2] - az, x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const e of [a, b, c]) { S[e * 3] += x; S[e * 3 + 1] += y; S[e * 3 + 2] += z; } }
      const N = l.g.attributes.normal as THREE.BufferAttribute; for (let k = 0; k < n; k++) if (T[k]) { const x = S[k * 3], y = S[k * 3 + 1], z = S[k * 3 + 2], e = Math.hypot(x, y, z); if (e > 1e-12) N.setXYZ(k, x / e, y / e, z / e); } N.needsUpdate = true;
    }
  }
}
/** Mobilier arraché, dessiné hors des lots immobiles. */
export class Projetes {
  group = new THREE.Group(); private M = new Map<number, THREE.InstancedMesh>(); private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private v = new THREE.Vector3(); private s = new THREE.Vector3(); private nom: Record<number, string>; private k: Record<string, Geo>; private mat: THREE.Material;
  constructor(k: Record<string, Geo>, nom: Record<number, string>, mat: THREE.Material) { this.k = k; this.nom = nom; this.mat = mat; }
  draw(C: Chocs, P: Float32Array): void {
    for (const m of this.M.values()) m.count = 0;
    for (const b of C.corps) { let m = this.M.get(b.t); if (!m) { const g = this.k[this.nom[b.t]]; if (!g) continue; const h = new THREE.BufferGeometry(); for (const [n, a] of Object.entries(g.attributes)) h.setAttribute(n, a); h.setIndex(g.index); h.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(80 * 4), 4)); m = new THREE.InstancedMesh(h, this.mat, 80); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.count = 0; this.M.set(b.t, m); this.group.add(m); }
      if (m.count >= 80) continue; const o = tourne(b.q, 0, -b.g.cg * b.s, 0), e = b.id * 7, c = teinte(P[e + 1], -P[e + 2]); this.m.compose(this.v.set(b.p[0] + o[0], b.p[1] + o[1], b.p[2] + o[2]), this.q.set(b.q[0], b.q[1], b.q[2], b.q[3]), this.s.setScalar(b.s)); m.setMatrixAt(m.count, this.m); (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(m.count++, c.r, c.g, c.b, 1); }
    for (const m of this.M.values()) { m.visible = m.count > 0; if (m.visible) { m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; } }
  }
}
const NE = 340, NS = 120, NF = 90, TEINTES: Record<Eclat['kind'], string[]> = { verre: ['#a9c4c6', '#c9dadb', '#8fb0b4'], tole: ['#3a3d40', '#6d7175', '#1d1f21'], plastique: ['#1c1d1f', '#2a2c2e', '#111213'], papier: ['#e6e2d6', '#d9d9d9', '#c9b58a', '#b33a2c', '#3c6aa8', '#8a8f93'], etincelle: ['#fff'], terre: ['#3b2a1c', '#2c1f14', '#4a3624'], fleur: ['#c9304a', '#e06a8a', '#f0c030', '#3f6b2a', '#4f8a35'] };
const TAILLE: Record<Eclat['kind'], [number, number, number]> = { verre: [0.028, 0.006, 0.024], tole: [0.10, 0.010, 0.07], plastique: [0.13, 0.012, 0.09], papier: [0.15, 0.004, 0.11], etincelle: [1, 1, 1], terre: [0.05, 0.035, 0.05], fleur: [0.05, 0.03, 0.05] };
/** Petits éclats : trajectoires simples, rebond, puis repos au sol avant disparition. */
export class Debris {
  group = new THREE.Group(); private E: THREE.InstancedMesh; private S: THREE.InstancedMesh; private F: THREE.Points; private e: { p: number[]; v: number[]; r: number[]; w: number[]; s: number[]; t: number; z: number; leger: number; c: THREE.Color }[] = []; private s: { p: number[]; v: number[]; t: number }[] = []; private f: { p: number[]; v: number[]; t: number; T: number; g: number }[] = []; private sol: (x: number, z: number, y: number) => number; lum = 0.5;
  private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private eu = new THREE.Euler(); private a = new THREE.Vector3(); private b = new THREE.Vector3(); private Z = new THREE.Vector3(0, 0, 1); private sale = false;
  constructor(mat: THREE.Material, sol: (x: number, z: number, y: number) => number) {
    this.sol = sol; const B = new THREE.BoxGeometry(1, 1, 1), n = B.attributes.position.count, g = new THREE.BufferGeometry(), C = new Uint8Array(n * 4).fill(255), K = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { C[i * 4 + 3] = 110; K[i * 4 + 2] = 255; } g.setAttribute('position', B.attributes.position); g.setAttribute('normal', B.attributes.normal); g.setIndex(B.index); g.setAttribute('kc', new THREE.BufferAttribute(C, 4, true)); g.setAttribute('km', new THREE.BufferAttribute(K, 4, true)); g.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(NE * 4), 4));
    this.E = new THREE.InstancedMesh(g, mat, NE); this.E.receiveShadow = true; this.S = new THREE.InstancedMesh(new THREE.BoxGeometry(0.012, 0.012, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 4.2, 1.1), fog: false }), NS);
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(NF * 3), 3)); pg.setAttribute('k', new THREE.BufferAttribute(new Float32Array(NF * 3), 3)); this.F = new THREE.Points(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uL: { value: 0.5 }, uH: { value: 800 } }, vertexShader: 'attribute vec3 k; varying vec2 vK; uniform float uH; void main() { vK = k.yz; vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = min(700.0, k.x * uH * projectionMatrix[1][1] / max(0.3, -p.z)); }', fragmentShader: 'varying vec2 vK; uniform float uL; void main() { vec2 u = gl_PointCoord * 2.0 - 1.0; float d = dot(u, u); if (d > 1.0) discard; float a = (1.0 - d); a *= a * a * (0.75 + 0.25 * sin(u.x * 5.0 + vK.y * 40.0) * cos(u.y * 4.0 + vK.y * 17.0)); gl_FragColor = vec4(vec3(vK.y * uL), a * vK.x); }' }));
    for (const m of [this.E, this.S, this.F]) { m.frustumCulled = false; m.visible = false; this.group.add(m); } this.E.count = this.S.count = 0;
  }
  vide(): void { this.e = []; this.s = []; this.f = []; this.sale = true; }
  jette(k: Eclat, teintes?: THREE.Color[], taille = 1): void {
    for (let i = 0; i < k.n; i++) { const r = Math.random, v = [k.v[0] * (0.4 + 0.8 * r()) + (r() - 0.5) * 3.2, k.v[1] * (0.4 + 0.9 * r()), k.v[2] * (0.4 + 0.8 * r()) + (r() - 0.5) * 3.2], p = [k.p[0] + (r() - 0.5) * 0.4, k.p[1] + (r() - 0.5) * 0.25, k.p[2] + (r() - 0.5) * 0.4]; if (k.kind === 'etincelle') { if (this.s.length < NS) this.s.push({ p, v: v.map((u) => u * 1.3), t: 0.25 + r() * 0.5 }); continue; } if (this.e.length >= NE) this.e.shift();
      const T = TAILLE[k.kind], c = teintes ? teintes[(r() * teintes.length) | 0] : new THREE.Color(TEINTES[k.kind][(r() * TEINTES[k.kind].length) | 0]), q = (0.5 + r()) * taille; this.e.push({ p, v, r: [r() * 6, r() * 6, r() * 6], w: [(r() - 0.5) * 22, (r() - 0.5) * 22, (r() - 0.5) * 22], s: [T[0] * q * (0.7 + 0.6 * r()), T[1], T[2] * q * (0.7 + 0.6 * r())], t: 26 + r() * 12, z: this.sol(p[0], p[2], p[1]), leger: k.kind === 'papier' ? 2.2 : k.kind === 'fleur' ? 0.8 : 0.1, c }); }
  }
  /** Bouffée de fumée : gris de 0 (noir) à 1 (vapeur). */
  fume(p: number[], v: number[], gris: number): void { if (this.f.length < NF) this.f.push({ p: [...p], v: [v[0] + (Math.random() - 0.5) * 0.4, 0.7 + Math.random() * 0.6, v[2] + (Math.random() - 0.5) * 0.4], t: 0, T: 1.6 + Math.random() * 1.2, g: gris }); }
  update(dt: number, hpx: number): void {
    if (!this.e.length && !this.s.length && !this.f.length && !this.sale) return; this.sale = false; const C = this.E.geometry.attributes.iCol as THREE.InstancedBufferAttribute; let n = 0;
    for (let i = this.e.length - 1; i >= 0; i--) { const o = this.e[i]; if ((o.t -= dt) < 0) { this.e.splice(i, 1); this.sale = true; } }
    for (const o of this.e) { const bouge = o.p[1] > o.z + 0.012 || Math.abs(o.v[1]) > 0.2 || Math.hypot(o.v[0], o.v[2]) > 0.05; if (bouge) { o.v[1] -= 9.81 * dt; const a = Math.exp(-o.leger * dt); for (let k = 0; k < 3; k++) { o.v[k] *= a; o.p[k] += o.v[k] * dt; o.r[k] += o.w[k] * dt; } if (o.v[1] < 0 && o.p[1] < o.z + 0.4) o.z = this.sol(o.p[0], o.p[2], o.p[1] + 0.3); if (o.p[1] < o.z + 0.01) { o.p[1] = o.z + 0.01; o.v[1] = o.v[1] < -1 ? -o.v[1] * 0.28 : 0; o.v[0] *= 0.55; o.v[2] *= 0.55; for (let k = 0; k < 3; k++) o.w[k] *= 0.4; if (!o.v[1]) { o.r[0] = o.r[2] = 0; } } } const q = Math.min(1, o.t); this.m.compose(this.a.set(o.p[0], o.p[1], o.p[2]), this.q.setFromEuler(this.eu.set(o.r[0], o.r[1], o.r[2])), this.b.set(o.s[0] * q, o.s[1], o.s[2] * q)); this.E.setMatrixAt(n, this.m); C.setXYZW(n++, o.c.r, o.c.g, o.c.b, 1); }
    this.E.count = n; this.E.visible = n > 0; this.E.instanceMatrix.needsUpdate = C.needsUpdate = true; n = 0;
    this.s = this.s.filter((o) => (o.t -= dt) > 0); for (const o of this.s) { o.v[1] -= 9.81 * dt; for (let k = 0; k < 3; k++) o.p[k] += o.v[k] * dt; const l = Math.hypot(...o.v); this.m.compose(this.a.set(o.p[0], o.p[1], o.p[2]), this.q.setFromUnitVectors(this.Z, this.b.set(o.v[0] / l, o.v[1] / l, o.v[2] / l)), this.b.set(1, 1, Math.min(0.35, l * 0.03))); this.S.setMatrixAt(n++, this.m); } this.S.count = n; this.S.visible = n > 0; this.S.instanceMatrix.needsUpdate = true;
    const P = this.F.geometry.attributes.position as THREE.BufferAttribute, K = this.F.geometry.attributes.k as THREE.BufferAttribute; n = 0; this.f = this.f.filter((o) => (o.t += dt) < o.T); for (const o of this.f) { for (let k = 0; k < 3; k++) { o.p[k] += o.v[k] * dt; if (k !== 1) o.v[k] *= Math.exp(-1.2 * dt); } const u = o.t / o.T; P.setXYZ(n, o.p[0], o.p[1], o.p[2]); K.setXYZ(n++, 0.35 + 1.9 * u, 0.34 * Math.min(1, u * 5) * (1 - u), o.g); } this.F.geometry.setDrawRange(0, n); this.F.visible = n > 0; P.needsUpdate = K.needsUpdate = true; const U = (this.F.material as THREE.ShaderMaterial).uniforms; U.uL.value = this.lum; U.uH.value = hpx / 2;
  }
  get compte(): number[] { return [this.e.length, this.s.length, this.f.length]; }
}
