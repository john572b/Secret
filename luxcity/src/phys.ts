// Surface praticable et obstacles : même hauteur que le rendu, tabliers des ponts, segments de murs en grille.
import type { Index, PDeck, World } from './world.ts';
export interface Contact { z: number; road: boolean; s: number }
export const newContact = (): Contact => ({ z: 0, road: false, s: 0 });
const C = 8, W = 1200, OX = 2040, OY = 4600;
export class Phys {
  private PD: { d: PDeck; b: [number, number, number, number]; rb: [number, number, number, number][] }[]; readonly idx: Index; private H: World; private grid = new Map<number, number[]>(); private S: Float32Array; private zb: Float32Array; private poles = new Map<number, number[]>(); private PO: number[] = []; private gar = new Map<number, number>();
  constructor(w: World) {
    this.H = w; this.idx = w.idx; this.PD = w.idx.pdecks.map((d) => ({ d, b: bounds(d.out[0]), rb: d.road.map((q) => bounds(q[0])) })); const S = this.S = w.walls, n = S.length / 5; this.zb = new Float32Array(n);
    for (let i = 0; i < n; i++) { const a = S[i * 5], b = S[i * 5 + 1], c = S[i * 5 + 2], d = S[i * 5 + 3]; this.zb[i] = Math.max(w.ground(a, -b), w.ground(c, -d)); const L = Math.hypot(c - a, d - b), m = Math.max(1, Math.ceil(L / 3)); const seen = new Set<number>(); for (let k = 0; k <= m; k++) { const x = a + (c - a) * k / m, y = b + (d - b) * k / m; for (const [p, q] of [[-1.5, -1.5], [1.5, -1.5], [-1.5, 1.5], [1.5, 1.5]]) seen.add(this.key(x + p, y + q)); } for (const k of seen) { const g = this.grid.get(k); if (g) g.push(i); else this.grid.set(k, [i]); } }
    const P = w.props, R: Record<number, number> = { 0: 0.14, 1: 0.2, 25: 0.9 };                // le mobilier léger est dans chocs.ts : il s'arrache
    for (let i = 0; i < P.length; i += 7) if (P[i] === 8) { const a = P[i + 4]; this.gar.set(i, this.PO.length); for (const k of [-1.25, 0, 1.25]) this.pole(P[i + 1] + Math.cos(a) * k, P[i + 2] + Math.sin(a) * k, P[i + 3], 0.92); } else if (R[P[i]]) this.pole(P[i + 1], P[i + 2], P[i + 3], R[P[i]]);
    const T = w.trees; for (let i = 0; i < T.length; i += 7) if (T[i + 5] !== 3) this.pole(T[i], T[i + 1], T[i + 2], Math.min(0.5, 0.1 + T[i + 3] * 0.014));
  }
  /** Voiture garée (rang dans le mobilier) : obstacle fixe, ou non quand carambole.ts s'en occupe. */
  garee(i: number, fixe: boolean): void { const o = this.gar.get(i); if (o !== undefined) for (let k = 0; k < 3; k++) this.PO[o + k * 4 + 3] = fixe ? 0.92 : -9; }
  private key(x: number, y: number): number { return Math.floor((y + OY) / C) * W + Math.floor((x + OX) / C); }
  private pole(x: number, y: number, z: number, r: number): void { const i = this.PO.length; this.PO.push(x, y, z, r); const k = this.key(x, y), g = this.poles.get(k); if (g) g.push(i); else this.poles.set(k, [i]); }
  /** Tablier le plus haut sous le point, sans dépasser `y`, ou null. */
  deck(E: number, N: number, top = 1e9): { z: number; y: number; half: number; road: boolean; n: string; u: [number, number] | null; p: PDeck | null } | null {
    let B: ReturnType<Phys['deck']> = null;
    for (const d of this.idx.decks) { const x = E - d.a[0], q = N - d.a[1], s = x * d.u[0] + q * d.u[1], y = -x * d.u[1] + q * d.u[0]; if (s < 0 || s > d.L || Math.abs(y) > d.half) continue; const t = s / d.L, on = y <= (d.kl ?? d.kerb) && -y <= (d.kr ?? d.kerb), z = d.z0 + (d.z1 - d.z0) * t + d.crown * Math.sin(Math.PI * t) + (on ? 0 : 0.13); if (top > z - 1.2 && (!B || z > B.z)) B = { z, y, half: d.half, road: on, n: d.n, u: d.u, p: null }; }
    for (const { d, b, rb } of this.PD) {
      if (E < b[0] || E > b[2] || N < b[1] || N > b[3] || !inside(d.out, E, N)) continue; const u = (E - d.x0) / d.g, v = (N - d.y0) / d.g, i = Math.floor(u), j = Math.floor(v), a = u - i, c = v - j, k = j * d.nx + i, z0 = d.z[k], z1 = d.z[k + 1], z2 = d.z[k + d.nx], z3 = d.z[k + d.nx + 1]; if (z0 == null || z1 == null || z2 == null || z3 == null) continue;
      const on = d.road.some((q, n) => E >= rb[n][0] && E <= rb[n][2] && N >= rb[n][1] && N <= rb[n][3] && inside(q, E, N)), z = ((z0 * (1 - a) + z1 * a) * (1 - c) + (z2 * (1 - a) + z3 * a) * c) / 100 + (on ? 0 : 0.13); if (top > z - 1.2 && (!B || z > B.z)) B = { z, y: 0, half: 0, road: on, n: d.n, u: null, p: d };
    }
    return B;
  }
  surf(E: number, N: number): number { return this.H.kind(E, N); }
  contact(E: number, N: number, zmax: number, c: Contact): boolean {
    if (this.H.pages.at(E, N) < 0) return false;
    const d = this.deck(E, N, zmax); if (d) { c.z = d.z; c.road = d.road; c.s = d.road ? 1 : 3; return true; }
    const s = this.surf(E, N); c.s = s; c.road = s === 1 || s === 2; c.z = this.H.ground(E, -N) + (s === 3 || s === 4 ? 0.12 : s === 6 ? -0.25 : 0); return true;
  }
  /** Bord de la zone : distance au carré absent le plus proche, coins compris. */
  private edge(x: number, N: number, r: number, f: (nx: number, nz: number, pen: number, cx: number, cz: number) => void): void {
    const P = this.H.pages, i = Math.floor((x - P.x0) / 100), j = Math.floor((N - P.y0) / 100), m = 2, gone = (a: number, b: number) => P.cell(i + a, j + b) < 0; if (gone(0, 0)) return; const u = x - P.x0 - i * 100, v = N - P.y0 - j * 100; if (u > m + r && u < 100 - m - r && v > m + r && v < 100 - m - r) return;
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { if (!a && !b || !gone(a, b) || a && b && (gone(a, 0) || gone(0, b))) continue; const dx = a < 0 ? u : a > 0 ? u - 100 : 0, dy = b < 0 ? v : b > 0 ? v - 100 : 0, d = Math.hypot(dx, dy), pen = m + r - d; if (pen > 0 && d > 1e-5) f(dx / d, -dy / d, pen, x - dx / d * r, -(N - dy / d * r)); }
  }
  /** Pousse un disque hors des murs, poteaux et parapets ; `f` reçoit la normale (x est, z sud), la pénétration et le point. */
  walls(x: number, N: number, r: number, y: number, f: (nx: number, nz: number, pen: number, cx: number, cz: number, r?: number) => void): void {
    const d = this.deck(x, N, y + 0.3), S = this.S;
    this.edge(x, N, r, f);                                     // aussi sur les ponts : certains sortent de la zone
    if (d && d.p) { for (const o of d.p.out) for (let i = 0; i + 1 < o.length; i++) { const p = o[i], q = o[i + 1]; if (p[2]) continue; const ex = q[0] - p[0], ey = q[1] - p[1], L = ex * ex + ey * ey; if (L < 1e-6) continue; const t = Math.max(0, Math.min(1, ((x - p[0]) * ex + (N - p[1]) * ey) / L)), dx = x - p[0] - ex * t, dy = N - p[1] - ey * t, e = Math.hypot(dx, dy), pen = r + 0.3 - e; if (pen > 0 && e > 1e-5) f(dx / e, -dy / e, pen, x - dx / e * r, -(N - dy / e * r)); } return; }
    if (d && d.u) { const pen = Math.abs(d.y) + r - (d.half - 0.3); if (pen > 0) { const s = -Math.sign(d.y), nx = -d.u[1] * s, nN = d.u[0] * s; f(nx, -nN, pen, x - nx * r, -(N - nN * r)); } return; }
    const g = this.grid.get(this.key(x, N));
    if (g) for (const i of g) {
      const k = i * 5, w = S[k + 4], zb = this.zb[i]; if (w === 2) continue; if (w ? y > zb + 1.1 || y < zb - 4 : y > zb + 30 || y < zb - 6) continue;
      const a = S[k], b = S[k + 1], ex = S[k + 2] - a, ey = S[k + 3] - b, L2 = ex * ex + ey * ey; if (L2 < 1e-6) continue; const t = Math.max(0, Math.min(1, ((x - a) * ex + (N - b) * ey) / L2)), px = a + ex * t, py = b + ey * t, dx = x - px, dy = N - py, q = Math.hypot(dx, dy), R = r + (w ? 0.3 : 0.05); if (q < R && q > 1e-5) f(dx / q, -dy / q, R - q, px, -py);
    }
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const h = this.poles.get(this.key(x + i * 2.2, N + j * 2.2)); if (!h || (i && this.key(x + i * 2.2, N) === this.key(x, N)) || (j && this.key(x, N + j * 2.2) === this.key(x, N))) continue; for (const o of h) { const P = this.PO, dx = x - P[o], dy = N - P[o + 1], R = r + P[o + 3], q = Math.hypot(dx, dy); if (q < R && q > 1e-5 && Math.abs(P[o + 2] - y) < 3) f(dx / q, -dy / q, R - q, P[o] + dx / q * P[o + 3], -(P[o + 1] + dy / q * P[o + 3]), P[o + 3]); } }
  }
  /** Distance libre pour la caméra : trois rayons parallèles, pour ne pas raser un mur. */
  clear(x: number, N: number, dx: number, dN: number, L: number, y: number): number { let b = L; for (const o of [-0.35, 0, 0.35]) b = Math.min(b, this.free(x + dN * o, N - dx * o, dx, dN, L, y)); return b; }
  /** Distance libre d'un rayon horizontal avant une façade ; les passages couverts (type 2) comptent aussi. */
  free(x: number, N: number, dx: number, dN: number, L: number, y: number): number {
    let best = L; const seen = new Set<number>(); for (let s = 0; s <= L; s += 2) for (const i of this.grid.get(this.key(x + dx * s, N + dN * s)) ?? []) { if (seen.has(i)) continue; seen.add(i); const k = i * 5, S = this.S, zb = this.zb[i]; if (S[k + 4] === 1 ? y > zb + 1 : y > zb + 25) continue; const ax = S[k] - x, ay = S[k + 1] - N, ex = S[k + 2] - S[k], ey = S[k + 3] - S[k + 1], D = dx * ey - dN * ex; if (Math.abs(D) < 1e-9) continue; const t = (ax * ey - ay * ex) / D, u = (ax * dN - ay * dx) / D; if (t > 0 && t < best && u >= 0 && u <= 1) best = t; } return best;
  }
}
const bounds = (o: readonly (readonly number[])[]): [number, number, number, number] => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const p of o) { a = Math.min(a, p[0]); b = Math.min(b, p[1]); c = Math.max(c, p[0]); d = Math.max(d, p[1]); } return [a, b, c, d]; };
/** Point dans un polygone à trous (parité). */
const inside = (R: readonly (readonly (readonly number[])[])[], x: number, y: number): boolean => { let r = false; for (const o of R) for (let i = 0, j = o.length - 1; i < o.length; j = i++) { const a = o[i], b = o[j]; if (a[1] > y !== b[1] > y && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) r = !r; } return r; };
