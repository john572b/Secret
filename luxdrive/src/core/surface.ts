// Surface de roulement : chaussées analytiques + terrain terrassé. Même fonction pour le rendu
// (dans le worker), la physique (fil principal) et les tests nationaux (Node).
import { CELL, F, GN, INFL, REGION, type Region } from './format.ts';

export const NODE = 4;                        // pas du terrain fin (m)
export const NN = REGION / NODE + 1;
const SINK = 0.12;                            // le terrain passe sous la chaussée
export const STEP = 0.75;                     // marche maximale franchissable vers le haut

export interface RoadHit { z: number; e: number; d: number; lat: number; dx: number; dy: number; n: number; free: boolean }
export const newHit = (): RoadHit => ({ z: 0, e: -1, d: 0, lat: 0, dx: 1, dy: 0, n: 0, free: false });

const cz = new Float64Array(64), cw = new Float64Array(64), cs = new Int32Array(64), ct = new Float64Array(64), cd = new Float64Array(64);

/**
 * Chaussée portant le point local (x, y), la plus haute sous `zmax`.
 * Dans un carrefour les chaussées superposées sont mélangées : la surface est continue.
 */
export function roadAt(R: Region, x: number, y: number, zmax: number, o: RoadHit, grow = 0): boolean {
  if (x < 0 || y < 0 || x > REGION || y > REGION) { if (x < -20 || y < -20 || x > REGION + 20 || y > REGION + 20) return false; }
  const cx = Math.max(0, Math.min(GN - 1, Math.floor(x / CELL))), cy = Math.max(0, Math.min(GN - 1, Math.floor(y / CELL)));
  const c = cy * GN + cx, P = R.ePts;
  let n = 0, top = -1e9;
  for (let q = R.gridO[c], q1 = R.gridO[c + 1]; q < q1 && n < 64; q++) {
    const s = R.gridS[q], e = R.segE[s], a = R.segS[s] * 3;
    const ax = P[a], ay = P[a + 1], dx = P[a + 3] - ax, dy = P[a + 4] - ay;
    let t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    const ex = x - ax - t * dx, ey = y - ay - t * dy, d2 = ex * ex + ey * ey, hw = R.eWid[e] / 2 + grow;
    if (d2 >= hw * hw) continue;
    const z = P[a + 2] + t * (P[a + 5] - P[a + 2]);
    if (z > zmax) continue;
    const d = Math.sqrt(d2), w = 1 - d / hw;
    cz[n] = z; cw[n] = w * w + 1e-4; cs[n] = s; ct[n] = t; cd[n] = d; n++;
    if (z > top) top = z;
  }
  if (!n) return false;
  let sw = 0, sz = 0, bw = -1, b = 0;
  for (let i = 0; i < n; i++) {
    if (cz[i] < top - 1.4) continue;
    sw += cw[i]; sz += cw[i] * cz[i];
    if (cw[i] > bw) { bw = cw[i]; b = i; }
  }
  const s = cs[b], a = R.segS[s] * 3, dx = P[a + 3] - P[a], dy = P[a + 4] - P[a + 1], L = Math.hypot(dx, dy) || 1;
  o.z = sz / sw; o.e = R.segE[s]; o.d = cd[b]; o.dx = dx / L; o.dy = dy / L; o.n = n;
  o.lat = ((x - P[a]) * -dy + (y - P[a + 1]) * dx) / L;
  o.free = (R.eFlg[o.e] & (F.BRIDGE | F.TUNNEL)) !== 0;
  return true;
}

function dtmNode(R: Region, i: number, j: number): number {
  // i, j en pas de 4 m ; nœuds impairs interpolés en Catmull-Rom (1D sur les bords partagés)
  const D = R.dtm, W = 513;
  const cl = (v: number) => (v < 0 ? 0 : v > 512 ? 512 : v);
  const row = (k: number, jj: number) => {
    const b = cl(jj) * W;
    if (!(k & 1)) return D[b + (k >> 1)];
    const a = k >> 1;
    return (-D[b + cl(a - 1)] + 9 * D[b + a] + 9 * D[b + a + 1] - D[b + cl(a + 2)]) / 16;
  };
  if (!(j & 1)) return row(i, j >> 1);
  const a = j >> 1;
  return (-row(i, a - 1) + 9 * row(i, a) + 9 * row(i, a + 1) - row(i, a + 2)) / 16;
}

const ss = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));

/** Terrassement : flags bit 0 = abaissé par une tranchée de tunnel, bit 1 = couverture de tunnel. */
export function carve(R: Region, x: number, y: number, base: number, fl: { v: number }): number {
  const cx = Math.max(0, Math.min(GN - 1, Math.floor(x / CELL))), cy = Math.max(0, Math.min(GN - 1, Math.floor(y / CELL)));
  const c = cy * GN + cx, P = R.ePts;
  let sw = 0, sz = 0, emin = 1e9, cap = 1e9, guard = -1e9, ntun = 0;
  fl.v = 0;
  for (let q = R.gridO[c], q1 = R.gridO[c + 1]; q < q1; q++) {
    const s = R.gridS[q], e = R.segE[s], a = R.segS[s] * 3, f = R.eFlg[e];
    const ax = P[a], ay = P[a + 1], dx = P[a + 3] - ax, dy = P[a + 4] - ay;
    let t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    const d = Math.hypot(x - ax - t * dx, y - ay - t * dy), ed = Math.max(0, d - R.eWid[e] / 2);
    if (ed >= INFL) continue;
    const z = P[a + 2] + t * (P[a + 5] - P[a + 2]);
    if (f & F.TUNNEL) { if (ed < 3 && ntun < 64) { cz[ntun] = z; cd[ntun] = ed; ntun++; } continue; }
    if (f & F.BRIDGE) { if (ed < 5.7) cap = Math.min(cap, z - 0.7); continue; }
    const w = (1 - ed / INFL) ** 2;
    sw += w; sz += w * (z - SINK);
    if (ed < emin) emin = ed;
    if (ed < 5.7) cap = Math.min(cap, z - SINK);
    if (ed < 3) guard = Math.max(guard, z);
  }
  let h = base;
  if (sw > 0) h = base + (sz / sw - base) * ss((INFL - 0.5 - emin) / (INFL - 3));
  if (h > cap) h = cap;
  for (let i = 0; i < ntun; i++) {
    const z = cz[i];
    if (guard > z + 3.5) { fl.v |= 2; continue; }
    if (h > z - SINK && h < z + 2.5) { h = z - SINK; fl.v |= 1; } else if (h >= z + 2.5) fl.v |= 2; else fl.v |= 1;
  }
  return h;
}

/** Hauteurs du terrain fin d'une région, calculées à la demande et mises en cache. */
export class Ground {
  readonly R: Region;
  readonly h = new Float32Array(NN * NN).fill(NaN);
  readonly f = new Uint8Array(NN * NN);
  private fl = { v: 0 };
  constructor(R: Region) { this.R = R; }

  node(i: number, j: number): number {
    const k = j * NN + i;
    let v = this.h[k];
    if (v !== v) {
      v = carve(this.R, i * NODE, j * NODE, dtmNode(this.R, i, j), this.fl);
      this.h[k] = v; this.f[k] = this.fl.v;
    }
    return v;
  }

  /** Vrai si la maille est percée par une tête de tunnel. */
  hole(i: number, j: number): boolean {
    const a = this.node(i, j), b = this.node(i + 1, j), c = this.node(i, j + 1), d = this.node(i + 1, j + 1), k = j * NN + i;
    const f = this.f, u = f[k] | f[k + 1] | f[k + NN] | f[k + NN + 1];
    return (u & 2) !== 0 && (u & 1) !== 0 && Math.max(a, b, c, d) - Math.min(a, b, c, d) > 1.8;
  }

  height(x: number, y: number): number {
    x = Math.max(0, Math.min(REGION - 1e-3, x)); y = Math.max(0, Math.min(REGION - 1e-3, y));
    const i = Math.floor(x / NODE), j = Math.floor(y / NODE), u = x / NODE - i, v = y / NODE - j;
    const a = this.node(i, j), b = this.node(i + 1, j), c = this.node(i, j + 1), d = this.node(i + 1, j + 1);
    // même diagonale que le maillage affiché : (i,j) -> (i+1,j+1)
    return u > v ? a + (b - a) * u + (d - b) * v : a + (d - c) * u + (c - a) * v;
  }
}

export interface Contact { z: number; road: boolean; e: number; R: Region | null; nx: number; ny: number; nz: number; hit: RoadHit; lc: number }
export const newContact = (): Contact => ({ z: 0, road: false, e: -1, R: null, nx: 0, ny: 0, nz: 1, hit: newHit(), lc: 0 });

/** Ensemble des régions chargées, adressé en LUREF absolu (mètres). */
export class World {
  readonly regions = new Map<string, Ground>();
  private last: Ground | null = null;
  add(R: Region): void { this.regions.set(R.rx + '_' + R.ry, new Ground(R)); }
  remove(key: string): void { if (this.last === this.regions.get(key)) this.last = null; this.regions.delete(key); }

  at(E: number, N: number): Ground | null {
    const l = this.last;
    if (l && E >= l.R.ox && N >= l.R.oy && E < l.R.ox + REGION && N < l.R.oy + REGION) return l;
    const g = this.regions.get(Math.floor(E / REGION) + '_' + Math.floor(N / REGION)) ?? null;
    if (g) this.last = g;
    return g;
  }

  /** Surface portante sous (E, N) pour un objet situé à l'altitude `z`. */
  contact(E: number, N: number, z: number, o: Contact): boolean {
    const g = this.at(E, N);
    if (!g) return false;
    const R = g.R, x = E - R.ox, y = N - R.oy, lim = z + STEP;
    o.R = R; o.road = false; o.e = -1; o.nx = 0; o.ny = 0; o.nz = 1;
    const has = roadAt(R, x, y, lim, o.hit);
    const t = g.height(x, y);
    // la chaussée prime, sauf si le véhicule est nettement au-dessus et que le terrain est plus haut
    if (has && (o.hit.free || t > lim || o.hit.z >= t - 0.6)) {
      o.z = o.hit.z; o.road = true; o.e = o.hit.e;
    } else if (t <= lim + 0.8) {
      o.z = t;
    } else if (has) {
      o.z = o.hit.z; o.road = true; o.e = o.hit.e;
    } else {
      o.z = t;
    }
    const cx = Math.max(0, Math.min(1023, Math.floor(x / 4))), cy = Math.max(0, Math.min(1023, Math.floor(y / 4)));
    const b = R.lc[cy * 512 + (cx >> 1)];
    o.lc = cx & 1 ? b >> 4 : b & 15;
    return true;
  }
}
