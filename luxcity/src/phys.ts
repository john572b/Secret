// Surface praticable et obstacles : même hauteur que le rendu, tabliers des ponts, segments de murs en grille.
import type { Deck, Index, World } from './world.ts';
export interface Contact { z: number; road: boolean; s: number }
export const newContact = (): Contact => ({ z: 0, road: false, s: 0 });
const C = 8, W = 1200, OX = 2040, OY = 4200;
export class Phys {
  readonly idx: Index; private H: World; private grid = new Map<number, number[]>(); private S: Float32Array; private zb: Float32Array; private poles = new Map<number, number[]>(); private PO: number[] = [];
  constructor(w: World) {
    this.H = w; this.idx = w.idx; const S = this.S = w.walls, n = S.length / 5; this.zb = new Float32Array(n);
    for (let i = 0; i < n; i++) { const a = S[i * 5], b = S[i * 5 + 1], c = S[i * 5 + 2], d = S[i * 5 + 3]; this.zb[i] = Math.max(w.ground(a, -b), w.ground(c, -d)); const L = Math.hypot(c - a, d - b), m = Math.max(1, Math.ceil(L / 3)); const seen = new Set<number>(); for (let k = 0; k <= m; k++) { const x = a + (c - a) * k / m, y = b + (d - b) * k / m; for (const [p, q] of [[-1.5, -1.5], [1.5, -1.5], [-1.5, 1.5], [1.5, 1.5]]) seen.add(this.key(x + p, y + q)); } for (const k of seen) { const g = this.grid.get(k); if (g) g.push(i); else this.grid.set(k, [i]); } }
    const P = w.props, R: Record<number, number> = { 0: 0.14, 1: 0.2, 3: 0.11, 6: 0.1, 7: 0.27, 2: 0.4, 4: 0.6 };
    for (let i = 0; i < P.length; i += 7) if (P[i] === 8) { const a = P[i + 4]; for (const k of [-1.25, 0, 1.25]) this.pole(P[i + 1] + Math.cos(a) * k, P[i + 2] + Math.sin(a) * k, P[i + 3], 0.92); } else if (R[P[i]]) this.pole(P[i + 1], P[i + 2], P[i + 3], R[P[i]]);
    const T = w.trees; for (let i = 0; i < T.length; i += 7) if (T[i + 5] !== 3) this.pole(T[i], T[i + 1], T[i + 2], Math.min(0.5, 0.1 + T[i + 3] * 0.014));
  }
  private key(x: number, y: number): number { return Math.floor((y + OY) / C) * W + Math.floor((x + OX) / C); }
  private pole(x: number, y: number, z: number, r: number): void { const i = this.PO.length; this.PO.push(x, y, z, r); const k = this.key(x, y), g = this.poles.get(k); if (g) g.push(i); else this.poles.set(k, [i]); }
  /** Tablier de pont sous le point, ou null. */
  deck(E: number, N: number): { z: number; y: number; half: number; road: boolean; d: Deck } | null {
    for (const d of this.idx.decks) { const x = E - d.a[0], q = N - d.a[1], s = x * d.u[0] + q * d.u[1], y = -x * d.u[1] + q * d.u[0]; if (s < 0 || s > d.L || Math.abs(y) > d.half) continue; const t = s / d.L, on = y <= (d.kl ?? d.kerb) && -y <= (d.kr ?? d.kerb); return { z: d.z0 + (d.z1 - d.z0) * t + d.crown * Math.sin(Math.PI * t) + (on ? 0 : 0.13), y, half: d.half, road: on, d }; }
    return null;
  }
  surf(E: number, N: number): number { return this.H.kind(E, N); }
  contact(E: number, N: number, zmax: number, c: Contact): boolean {
    if (this.H.pages.at(E, N) < 0) return false;
    const d = this.deck(E, N); if (d && zmax > d.z - 1.2) { c.z = d.z; c.road = d.road; c.s = d.road ? 1 : 3; return true; }
    const s = this.surf(E, N); c.s = s; c.road = s === 1 || s === 2; c.z = this.H.ground(E, -N) + (s === 3 || s === 4 ? 0.12 : s === 6 ? -0.25 : 0); return true;
  }
  /** Bord de la zone : distance au carré absent le plus proche, coins compris. */
  private edge(x: number, N: number, r: number, f: (nx: number, nz: number, pen: number, cx: number, cz: number) => void): void {
    const P = this.H.pages, i = Math.floor((x - P.x0) / 100), j = Math.floor((N - P.y0) / 100), m = 2, gone = (a: number, b: number) => P.cell(i + a, j + b) < 0; if (gone(0, 0)) return; const u = x - P.x0 - i * 100, v = N - P.y0 - j * 100; if (u > m + r && u < 100 - m - r && v > m + r && v < 100 - m - r) return;
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { if (!a && !b || !gone(a, b) || a && b && (gone(a, 0) || gone(0, b))) continue; const dx = a < 0 ? u : a > 0 ? u - 100 : 0, dy = b < 0 ? v : b > 0 ? v - 100 : 0, d = Math.hypot(dx, dy), pen = m + r - d; if (pen > 0 && d > 1e-5) f(dx / d, -dy / d, pen, x - dx / d * r, -(N - dy / d * r)); }
  }
  /** Pousse un disque hors des murs, poteaux et parapets ; `f` reçoit la normale (x est, z sud), la pénétration et le point. */
  walls(x: number, N: number, r: number, y: number, f: (nx: number, nz: number, pen: number, cx: number, cz: number) => void): void {
    const d = this.deck(x, N), S = this.S;
    if (d && y > d.z - 1.5) { const pen = Math.abs(d.y) + r - (d.half - 0.3); const D = d.d; if (pen > 0) { const s = -Math.sign(d.y), nx = -D.u[1] * s, nN = D.u[0] * s; f(nx, -nN, pen, x - nx * r, -(N - nN * r)); } return; }
    this.edge(x, N, r, f);
    const g = this.grid.get(this.key(x, N));
    if (g) for (const i of g) {
      const k = i * 5, w = S[k + 4], zb = this.zb[i]; if (w === 2) continue; if (w ? y > zb + 1.1 || y < zb - 4 : y > zb + 30 || y < zb - 6) continue;
      const a = S[k], b = S[k + 1], ex = S[k + 2] - a, ey = S[k + 3] - b, L2 = ex * ex + ey * ey; if (L2 < 1e-6) continue; const t = Math.max(0, Math.min(1, ((x - a) * ex + (N - b) * ey) / L2)), px = a + ex * t, py = b + ey * t, dx = x - px, dy = N - py, q = Math.hypot(dx, dy), R = r + (w ? 0.3 : 0.05); if (q < R && q > 1e-5) f(dx / q, -dy / q, R - q, px, -py);
    }
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const h = this.poles.get(this.key(x + i * 2.2, N + j * 2.2)); if (!h || (i && this.key(x + i * 2.2, N) === this.key(x, N)) || (j && this.key(x, N + j * 2.2) === this.key(x, N))) continue; for (const o of h) { const P = this.PO, dx = x - P[o], dy = N - P[o + 1], R = r + P[o + 3], q = Math.hypot(dx, dy); if (q < R && q > 1e-5 && Math.abs(P[o + 2] - y) < 3) f(dx / q, -dy / q, R - q, P[o] + dx / q * P[o + 3], -(P[o + 1] + dy / q * P[o + 3])); } }
  }
  /** Distance libre pour la caméra : trois rayons parallèles, pour ne pas raser un mur. */
  clear(x: number, N: number, dx: number, dN: number, L: number, y: number): number { let b = L; for (const o of [-0.35, 0, 0.35]) b = Math.min(b, this.free(x + dN * o, N - dx * o, dx, dN, L, y)); return b; }
  /** Distance libre d'un rayon horizontal avant une façade ; les passages couverts (type 2) comptent aussi. */
  free(x: number, N: number, dx: number, dN: number, L: number, y: number): number {
    let best = L; const seen = new Set<number>(); for (let s = 0; s <= L; s += 2) for (const i of this.grid.get(this.key(x + dx * s, N + dN * s)) ?? []) { if (seen.has(i)) continue; seen.add(i); const k = i * 5, S = this.S, zb = this.zb[i]; if (S[k + 4] === 1 ? y > zb + 1 : y > zb + 25) continue; const ax = S[k] - x, ay = S[k + 1] - N, ex = S[k + 2] - S[k], ey = S[k + 3] - S[k + 1], D = dx * ey - dN * ex; if (Math.abs(D) < 1e-9) continue; const t = (ax * ey - ay * ex) / D, u = (ax * dN - ay * dx) / D; if (t > 0 && t < best && u >= 0 && u <= 1) best = t; } return best;
  }
}
