// Chocs : mobilier léger arraché et projeté, éclats, et gravité d'un impact. Aucun rendu ici, pour rester testable seul.
import { newContact, type Phys } from './phys.ts';
import type { Vehicle } from './vehicle.ts';
/** Gabarit d'un objet qui peut être arraché : masse (kg), tenue au sol (N·s à fournir avant rupture), rayon, hauteur, hauteur du centre de gravité, demi-boîte. */
export interface Gabarit { m: number; tenue: number; r: number; h: number; cg: number; box: [number, number, number]; son: 'tole' | 'plastique' | 'beton'; eclats: number }
const G = (m: number, tenue: number, r: number, h: number, cg: number, box: [number, number, number], son: Gabarit['son'], eclats: number): Gabarit => ({ m, tenue, r, h, cg, box, son, eclats });
/** Types de mobilier (voir Props) qui cèdent. Les mâts, lampadaires, abribus et statues restent plantés : ils abîment la voiture. */
export const MOBILES: Record<number, Gabarit> = {
  2: G(58, 260, 0.42, 0.85, 0.42, [0.28, 0.42, 0.90], 'beton', 6), 3: G(16, 420, 0.11, 0.95, 0.45, [0.07, 0.48, 0.07], 'tole', 2), 4: G(24, 0, 0.60, 0.95, 0.50, [0.55, 0.45, 0.55], 'tole', 4), 5: G(20, 60, 0.12, 2.6, 1.6, [0.9, 1.3, 0.9], 'tole', 3),
  6: G(62, 2300, 0.11, 3.4, 1.9, [0.15, 1.72, 0.18], 'tole', 10), 7: G(21, 70, 0.27, 1.05, 0.52, [0.25, 0.52, 0.25], 'plastique', 12), 9: G(85, 0, 0.45, 0.8, 0.34, [0.33, 0.42, 0.78], 'beton', 14), 19: G(70, 300, 0.8, 1.05, 0.5, [0.85, 0.52, 1.0], 'tole', 8),
  12: G(17, 380, 0.06, 2.6, 1.7, [0.05, 1.25, 0.29], 'tole', 2), 13: G(17, 380, 0.06, 2.6, 1.7, [0.05, 1.25, 0.29], 'tole', 2), 14: G(17, 380, 0.06, 2.6, 1.7, [0.05, 1.25, 0.29], 'tole', 2), 15: G(17, 380, 0.06, 2.6, 1.7, [0.05, 1.25, 0.29], 'tole', 2), 16: G(17, 380, 0.06, 2.6, 1.7, [0.05, 1.25, 0.29], 'tole', 2), 17: G(30, 620, 0.08, 2.8, 1.8, [0.06, 1.35, 0.70], 'tole', 2),
  20: G(44, 420, 0.30, 1.4, 0.8, [0.21, 0.73, 0.26], 'tole', 9), 21: G(46, 560, 0.16, 1.7, 0.9, [0.13, 1.0, 0.16], 'tole', 5), 22: G(80, 900, 0.40, 1.3, 0.62, [0.20, 0.60, 0.48], 'plastique', 12), 23: G(38, 520, 0.14, 2.0, 1.2, [0.06, 1.05, 0.66], 'tole', 7), 24: G(75, 950, 0.22, 1.6, 0.8, [0.15, 0.80, 0.20], 'plastique', 10),
};
/** Objet arraché : corps rigide, axes du rendu (x est, y haut, z sud). `id` : rang dans le tableau du mobilier. */
export interface Corps { id: number; t: number; g: Gabarit; s: number; p: number[]; v: number[]; q: number[]; w: number[]; calme: number; dort: boolean; z: number; zt: number }
export interface Eclat { kind: 'verre' | 'tole' | 'plastique' | 'papier' | 'etincelle' | 'terre' | 'fleur'; p: number[]; v: number[]; n: number }
export interface Bruit { son: Gabarit['son'] | 'verre' | 'mur'; f: number }
const CELL = 8, DT = 1 / 60;
const cross = (a: number[], b: number[]): [number, number, number] => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const tourne = (q: number[], x: number, y: number, z: number): [number, number, number] => { const [a, b, c, d] = q, u = 2 * (b * z - c * y), v = 2 * (c * x - a * z), w = 2 * (a * y - b * x); return [x + d * u + b * w - c * v, y + d * v + c * u - a * w, z + d * w + a * v - b * u]; };
export class Chocs {
  /** 1 : objet en place ; 0 : arraché, dessiné à part. */
  readonly debout: Uint8Array; readonly corps: Corps[] = []; /** Événements de l'image en cours, vidés par le rendu. */ eclats: Eclat[] = []; bruits: Bruit[] = []; change = false; private P: Float32Array; private ph: Phys; private grid = new Map<number, number[]>(); private acc = 0; private c = newContact(); private rnd: () => number;
  constructor(P: Float32Array, ph: Phys, rnd: () => number = Math.random) { this.P = P; this.ph = ph; this.rnd = rnd; this.debout = new Uint8Array(P.length / 7).fill(1); for (let i = 0; i < P.length; i += 7) if (MOBILES[P[i]]) { const k = this.key(P[i + 1], P[i + 2]), g = this.grid.get(k); if (g) g.push(i); else this.grid.set(k, [i]); } }
  private key(x: number, y: number): number { return Math.floor((y + 9000) / CELL) * 4096 + Math.floor((x + 9000) / CELL); }
  /** À appeler après chaque pas de la voiture. */
  voiture(car: Vehicle): void {
    const S = car.spec, E = car.p[0], N = -car.p[2], y0 = car.p[1] - S.cgH, R = car.rot(1, 0, 0), B = car.rot(0, 0, 1), P = this.P, far = S.len / 2 + 1.2;
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const o of this.grid.get(this.key(E + i * CELL, N + j * CELL)) ?? []) {
      const n = o / 7; if (!this.debout[n]) continue; const dx = P[o + 1] - E, dz = -P[o + 2] - car.p[2]; if (Math.abs(dx) > far || Math.abs(dz) > far || Math.abs(P[o + 3] - y0) > 1.6) continue;
      const g = MOBILES[P[o]], h = touche(car, R, B, dx, dz, g.r * P[o + 5]); if (!h) continue; const vn = -(h.vx * h.nx + h.vz * h.nz);
      if (vn <= 0.05) continue; const M = S.mass, mu = M * g.m / (M + g.m);
      if (mu * vn * 1.3 + M * vn * 0.12 < g.tenue) { car.hitCylinder(P[o + 1], P[o + 2], g.r * P[o + 5]); continue; }       // trop lent : l'objet tient bon
      this.arrache(o, g, car, h, vn);
    }
    for (const b of this.corps) {                                // objets déjà au sol ou en l'air, repoussés par la caisse
      const dx = b.p[0] - E, dz = b.p[2] - car.p[2]; if (Math.abs(dx) > far || Math.abs(dz) > far || b.p[1] - y0 > S.height + 0.25 || b.p[1] < y0 - 0.5) continue;
      const ext = Math.min(0.5, b.g.r + 0.06), h = touche(car, R, B, dx, dz, ext); if (!h) continue; const rel = [h.vx - b.v[0], 0, h.vz - b.v[2]], vn = -(rel[0] * h.nx + rel[2] * h.nz); b.p[0] -= h.nx * h.pen; b.p[2] -= h.nz * h.pen; if (vn <= 0) continue;
      const M = S.mass, J = 1.25 * vn * M * b.g.m / (M + b.g.m), bas = b.p[1] - y0 < 0.75; b.dort = false; b.calme = 0; b.v[0] -= h.nx * J / b.g.m; b.v[2] -= h.nz * J / b.g.m; if (vn > 2) { b.v[1] += vn * (bas ? 0.16 : 0.3) * (0.6 + 0.8 * this.rnd()); for (let k = 0; k < 3; k++) b.w[k] += (this.rnd() - 0.5) * vn * 0.7; } car.v[0] += h.nx * J / M; car.v[2] += h.nz * J / M; if (vn > 2.5) { this.bruits.push({ son: b.g.son, f: vn * 0.5 }); car.impact(h.cx, 0.45, h.cz, h.nx, h.nz, vn * Math.min(0.35, b.g.m / 260)); }
    }
  }
  private arrache(o: number, g: Gabarit, car: Vehicle, h: Touche, vn: number): void {
    const P = this.P, s = P[o + 5], M = car.spec.mass, J = 1.35 * vn * M * g.m / (M + g.m), a = P[o + 4], tx = h.vx + vn * h.nx, tz = h.vz + vn * h.nz, dv = J / g.m, r = this.rnd;
    const lift = vn * (g.cg < 0.7 ? 0.27 + 0.18 * r() : 0.13 + 0.09 * r()), bras = 0.48 - g.cg * s, I = g.m * ((g.box[1] * s) ** 2 * 4 + g.box[0] ** 2 * 4) / 12;
    const w = cross([0, bras, 0], [-h.nx * J, 0, -h.nz * J]), lim = 13; const b: Corps = { id: o / 7, t: P[o], g, s, p: [P[o + 1], P[o + 3] + g.cg * s, -P[o + 2]], v: [-h.nx * dv + tx * 0.25, lift, -h.nz * dv + tz * 0.25], q: [0, Math.sin(a / 2), 0, Math.cos(a / 2)], w: w.map((u) => Math.max(-lim, Math.min(lim, u / I)) + (r() - 0.5) * Math.min(6, vn * 0.35)), calme: 0, dort: false, z: P[o + 3], zt: 0 };
    this.debout[o / 7] = 0; this.change = true; this.corps.push(b); if (this.corps.length > 70) this.remet(0);
    const jc = J + g.tenue * 0.55; car.v[0] += h.nx * jc / M; car.v[2] += h.nz * jc / M; car.w[1] += ((h.cz - car.p[2]) * h.nx - (h.cx - car.p[0]) * h.nz) * jc / car.I[1] * 0.6;
    const force = Math.min(vn * 0.9, vn * (g.m + g.tenue / 14) / 170); car.impact(h.cx, 0.45, h.cz, h.nx, h.nz, force); car.crash = Math.max(car.crash, force);
    this.bruits.push({ son: g.son, f: vn }); const at = [P[o + 1], P[o + 3] + Math.min(0.9, g.h * 0.6), -P[o + 2]], vv = [-h.nx * vn * 0.9, 2.2 + vn * 0.12, -h.nz * vn * 0.9], nb = (k: number) => Math.round(k * Math.min(1.5, vn / 9) + 1);
    if (g.eclats) this.eclats.push(P[o] === 7 ? { kind: 'papier', p: at, v: vv, n: nb(g.eclats) } : P[o] === 9 ? { kind: 'terre', p: at, v: vv, n: nb(g.eclats) } : { kind: g.son === 'plastique' ? 'plastique' : 'tole', p: at, v: vv, n: nb(g.eclats * 0.6) });
    if (P[o] === 9) this.eclats.push({ kind: 'fleur', p: at, v: vv, n: nb(10) }); if (P[o] === 6 || P[o] === 23 || P[o] === 24) this.eclats.push({ kind: 'verre', p: at, v: vv, n: nb(10) }); if (g.son === 'tole' && vn > 7) this.eclats.push({ kind: 'etincelle', p: [at[0], P[o + 3] + 0.15, at[2]], v: vv, n: nb(8) });
  }
  /** Remet un objet à sa place d'origine. */
  private remet(i: number): void { const b = this.corps[i]; this.debout[b.id] = 1; this.corps.splice(i, 1); this.change = true; }
  /** Remet tout le mobilier en place. */
  range(): void { while (this.corps.length) this.remet(this.corps.length - 1); }
  /** Avance les objets arrachés ; ceux qui sont loin de (E, N) retournent à leur place. */
  pas(dt: number, E: number, N: number): void {
    this.acc = Math.min(this.acc + dt, 0.1); while (this.acc >= DT) { this.acc -= DT; for (const b of this.corps) if (!b.dort) this.corpsPas(b); }
    for (let i = this.corps.length - 1; i >= 0; i--) { const b = this.corps[i], o = b.id * 7; if (Math.hypot(b.p[0] - E, b.p[2] + N) > 260 && Math.hypot(this.P[o + 1] - E, this.P[o + 2] - N) > 260 || b.p[1] < b.z - 60) this.remet(i); }
  }
  private corpsPas(b: Corps): void {
    const { p, v, w, g, s } = b; v[1] -= 9.81 * DT; const air = 1 - 0.05 * DT * Math.hypot(v[0], v[1], v[2]) * 20 / g.m; for (let k = 0; k < 3; k++) { v[k] *= air; p[k] += v[k] * DT; w[k] *= 1 - 0.25 * DT; }
    const o = Math.hypot(w[0], w[1], w[2]); if (o > 1e-6) { const k = Math.sin(o * DT / 2) / o, [x, y, z] = [w[0] * k, w[1] * k, w[2] * k], c = Math.cos(o * DT / 2), q = b.q, n = [c * q[0] + x * q[3] + y * q[2] - z * q[1], c * q[1] - x * q[2] + y * q[3] + z * q[0], c * q[2] + x * q[1] - y * q[0] + z * q[3], c * q[3] - x * q[0] - y * q[1] - z * q[2]], l = Math.hypot(...n); b.q = n.map((u) => u / l); }
    if (!this.ph.contact(p[0], -p[2], p[1] + 0.4, this.c)) { v[0] *= -0.4; v[2] *= -0.4; p[0] += v[0] * DT * 2; p[2] += v[2] * DT * 2; return; } b.z = this.c.z;
    // huit coins de la boîte contre le sol
    const H = g.box, im = 1 / g.m, I = g.m * (H[0] ** 2 + H[1] ** 2 + H[2] ** 2) * s * s * 0.27, pts: [number, number, number][] = []; let low = 0;
    for (let i = 0; i < 8; i++) { const r = tourne(b.q, (i & 1 ? 1 : -1) * H[0] * s, (i & 2 ? 1 : -1) * H[1] * s, (i & 4 ? 1 : -1) * H[2] * s), d = b.z - (p[1] + r[1]); if (d > 0) { pts.push(r); low = Math.max(low, d); } }
    for (let it = 0; it < 2; it++) for (const r of pts) {
      const u = [v[0] + w[1] * r[2] - w[2] * r[1], v[1] + w[2] * r[0] - w[0] * r[2], v[2] + w[0] * r[1] - w[1] * r[0]]; if (u[1] >= 0) continue; const a = r[2] * r[2] + r[0] * r[0], e = u[1] < -1.2 ? 0.32 : 0, jn = -(1 + e) * u[1] / (im + a / I) / (it ? 1 : Math.max(1, pts.length * 0.6)), t = Math.hypot(u[0], u[2]), jt = t > 1e-4 ? Math.min(0.5 * jn, t / (im + (r[1] * r[1] + a * 0.5) / I)) / t : 0, J = [-u[0] * jt, jn, -u[2] * jt], k = cross(r, J);
      for (let i = 0; i < 3; i++) { v[i] += J[i] * im; w[i] += k[i] / I; } if (!it && u[1] < -2.5 && r === pts[0]) { this.bruits.push({ son: g.son, f: -u[1] * 0.35 }); if (g.son === 'tole' && t > 5) this.eclats.push({ kind: 'etincelle', p: [p[0] + r[0], b.z + 0.03, p[2] + r[2]], v: [v[0] * 0.5, 1.5, v[2] * 0.5], n: 3 }); }
    }
    if (low > 0) p[1] += Math.min(low, 0.12 + low * 0.3);
    if (Math.hypot(v[0], v[2]) > 0.2) { const R = Math.min(0.45, Math.max(H[0], H[2]) * s); this.ph.walls(p[0], -p[2], R, p[1] - 0.3, (nx, nz, pen) => { const m = Math.min(0.3, pen), vn = v[0] * nx + v[2] * nz; p[0] += nx * m; p[2] += nz * m; if (vn < 0) { v[0] -= 1.4 * vn * nx; v[2] -= 1.4 * vn * nz; if (vn < -2) { w[1] += (this.rnd() - 0.5) * 4; this.bruits.push({ son: g.son, f: -vn * 0.4 }); } } }); }
    if (pts.length && Math.hypot(...v) < 0.28 && Math.hypot(...w) < 0.5) { if ((b.calme += DT) > 0.5) { b.dort = true; v.fill(0); w.fill(0); } } else b.calme = 0; if (pts.length) for (let k = 0; k < 3; k++) w[k] *= 1 - 1.6 * DT;
  }
}
interface Touche { nx: number; nz: number; pen: number; cx: number; cz: number; vx: number; vz: number }
/** Rectangle de la caisse contre un disque placé en (dx, dz) du centre : normale vers la voiture, point de contact et vitesse de la tôle à cet endroit. */
function touche(car: Vehicle, R: number[], B: number[], dx: number, dz: number, rad: number): Touche | null {
  const S = car.spec, a = dx * R[0] + dz * R[2], b = dx * B[0] + dz * B[2], ca = Math.max(-S.width / 2, Math.min(S.width / 2, a)), cb = Math.max(-S.len / 2, Math.min(S.len / 2, b)); let nx = ca - a, nz = cb - b, d = Math.hypot(nx, nz); if (d >= rad) return null; let pen = rad - d;
  if (d < 1e-6) { const ex = S.width / 2 - Math.abs(a), ez = S.len / 2 - Math.abs(b); if (ez < ex || Math.abs(b) > S.len / 2 - 0.9) { nx = 0; nz = b > 0 ? -1 : 1; pen = rad + ez; } else { nx = a > 0 ? -1 : 1; nz = 0; pen = rad + ex; } d = 1; }
  nx /= d; nz /= d; const wx = R[0] * nx + B[0] * nz, wz = R[2] * nx + B[2] * nz, l = Math.hypot(wx, wz) || 1, rx = R[0] * ca + B[0] * cb, rz = R[2] * ca + B[2] * cb; return { nx: wx / l, nz: wz / l, pen, cx: car.p[0] + rx, cz: car.p[2] + rz, vx: car.v[0] + car.w[1] * rz, vz: car.v[2] - car.w[1] * rx };
}
