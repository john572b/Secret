// Génération des maillages d'une tuile de 512 m (exécutée dans le worker).
// Repère de sortie : local à la tuile, X = est, Y = altitude, Z = -nord.
import { CLS, F, facadeEdges, GN, passage, TILE, TPR, type Region } from './format.ts';
import { Ground, newHit, NN, NODE, roadAt } from './surface.ts';
import { ShapeUtils, Vector2 } from 'three';

export interface Geo { pos: Float32Array; idx: Uint32Array; nor?: Int8Array; uv?: Float32Array; aux?: Float32Array }
export interface TileMesh {
  terrain: Geo; roads?: Geo; marks?: Geo; walls?: Geo; roofs?: Geo; struct?: Geo; rail?: Geo;
  trees?: Float32Array;                       // x, y, z, hauteur, type
  lamps?: Float32Array;                       // x, y, z, cap
  signs?: Float32Array;                       // x, y, z, cap, code (vitesse ou -1 stop, -2 cédez, -3 feu)
  lc?: Uint8Array;                            // 128 x 128 classes d'occupation du sol
}

class B {
  p: number[] = []; i: number[] = []; n: number[] = []; u: number[] = []; a: number[] = [];
  v(x: number, y: number, z: number, nx = 0, ny = 1, nz = 0, u = 0, v = 0): number {
    this.p.push(x, y, z); this.n.push(nx * 127, ny * 127, nz * 127, 0); this.u.push(u, v); return this.p.length / 3 - 1;
  }
  t(a: number, b: number, c: number) { this.i.push(a, b, c); }
  q(a: number, b: number, c: number, d: number) { this.i.push(a, b, c, a, c, d); }
  geo(aux = false): Geo | undefined {
    if (!this.i.length) return undefined;
    return { pos: new Float32Array(this.p), idx: new Uint32Array(this.i), nor: new Int8Array(this.n), uv: new Float32Array(this.u), ...(aux ? { aux: new Float32Array(this.a) } : {}) };
  }
}

// ---------------------------------------------------------------------------------- terrain
const gridIdx = new Map<number, Uint32Array>();
function terrain(G: Ground, i0: number, j0: number, st: number, canopy: boolean): Geo {
  const R = G.R, n = TILE / NODE / st, w = n + 3;             // une couronne de jupe
  const pos = new Float32Array(w * w * 3), nor = new Int8Array(w * w * 4);
  const H = (i: number, j: number) => {
    let h = G.node(i, j);
    if (canopy) { const a = Math.min(511, i >> 1), b = Math.min(511, j >> 1), v = R.veg[b * 512 + a]; if (v) h += v * 0.7; }
    return h;
  };
  const cl = (v: number) => (v < 0 ? 0 : v > NN - 1 ? NN - 1 : v);
  for (let b = -1; b <= n + 1; b++) for (let a = -1; a <= n + 1; a++) {
    const ca = Math.max(0, Math.min(n, a)), cb = Math.max(0, Math.min(n, b)), i = i0 + ca * st, j = j0 + cb * st, k = (b + 1) * w + a + 1;
    const skirt = a !== ca || b !== cb, h = H(i, j);
    pos[k * 3] = ca * st * NODE; pos[k * 3 + 1] = skirt ? h - 3 - st * 2 : h; pos[k * 3 + 2] = -cb * st * NODE;
    const l = cl(i - st), r = cl(i + st), d = cl(j - st), u = cl(j + st);
    const nx = -(H(r, j) - H(l, j)) / ((r - l) * NODE), nz = (H(i, u) - H(i, d)) / ((u - d) * NODE), m = 127 / Math.hypot(nx, 1, nz);
    nor[k * 4] = nx * m; nor[k * 4 + 1] = m; nor[k * 4 + 2] = nz * m;
  }
  let hasHole = false;
  if (st === 1) for (let b = 0; b < n && !hasHole; b++) for (let a = 0; a < n; a++) if (G.hole(i0 + a, j0 + b)) { hasHole = true; break; }
  let idx = hasHole ? undefined : gridIdx.get(n);
  if (!idx) {
    const out: number[] = [];
    for (let b = 0; b < w - 1; b++) for (let a = 0; a < w - 1; a++) {
      if (hasHole && a > 0 && b > 0 && a <= n && b <= n && G.hole(i0 + a - 1, j0 + b - 1)) continue;
      const k = b * w + a;
      out.push(k, k + 1, k + w + 1, k, k + w + 1, k + w);
    }
    idx = new Uint32Array(out);
    if (!hasHole) gridIdx.set(n, idx);
  }
  return { pos, nor, idx: idx.slice() };
}

// ---------------------------------------------------------------------------------- routes
interface Deg { w: number; n: number; cls: number; maj: number }
const degCache = new WeakMap<Region, Map<number, Deg>>();
export function degrees(R: Region): Map<number, Deg> {
  let m = degCache.get(R);
  if (m) return m;
  m = new Map();
  for (let e = 0; e < R.eCls.length; e++) for (const n of [R.eA[e], R.eB[e]]) {
    const d = m.get(n) ?? { w: 0, n: 0, cls: 99, maj: 0 };
    d.w = Math.max(d.w, R.eWid[e] / 2); d.n++; d.cls = Math.min(d.cls, R.eCls[e]); if (R.eCls[e] <= CLS.living_street) d.maj++;
    m.set(n, d);
  }
  degCache.set(R, m);
  return m;
}

const hit = newHit();
function lift(R: Region, x: number, y: number, z: number): number { return roadAt(R, x, y, z + 1.2, hit) && Math.abs(hit.z - z) < 1.3 ? hit.z : z; }

function roads(G: Ground, tx: number, ty: number, near: boolean) {
  const R = G.R, P = R.ePts, ox = tx * TILE, oy = ty * TILE, D = degrees(R);
  const S = new B(), M = new B(), C = new B();
  const own = (x: number, y: number) => x >= ox && y >= oy && x < ox + TILE && y < oy + TILE;
  const caps = new Set<number>();
  const cand = new Set<number>();
  for (let cy = ty * 32; cy < ty * 32 + 32; cy++) for (let cx = tx * 32; cx < tx * 32 + 32; cx++) {
    const c = cy * GN + cx;
    for (let q = R.gridO[c]; q < R.gridO[c + 1]; q++) cand.add(R.segE[R.gridS[q]]);
  }
  const lamps: number[] = [], signs: number[] = [];
  for (const e of cand) {
    const cls = R.eCls[e], fl = R.eFlg[e];
    if (!near && cls > CLS.living_street) continue;
    const hw = R.eWid[e] / 2, a0 = R.eOff[e], a1 = R.eOff[e + 1];
    // rééchantillonnage : 24 m au plus, resserré près des carrefours
    const X: number[] = [], Y: number[] = [], Z: number[] = [], T: number[] = [];
    let s = 0, len = 0;
    for (let i = a0; i < a1 - 1; i++) len += Math.hypot(P[i * 3 + 3] - P[i * 3], P[i * 3 + 4] - P[i * 3 + 1]);
    const stops = near ? [2.5, 5, 8, 12, len - 12, len - 8, len - 5, len - 2.5].filter((v) => v > 0.5 && v < len - 0.5).sort((p, q) => p - q) : [];
    const push = (x: number, y: number, z: number, t: number) => { X.push(x); Y.push(y); Z.push(z); T.push(t); };
    for (let i = a0; i < a1 - 1; i++) {
      const x0 = P[i * 3], y0 = P[i * 3 + 1], z0 = P[i * 3 + 2], dx = P[i * 3 + 3] - x0, dy = P[i * 3 + 4] - y0, dz = P[i * 3 + 5] - z0, L = Math.hypot(dx, dy);
      push(x0, y0, z0, s);
      const inner = stops.filter((v) => v > s + 0.4 && v < s + L - 0.4), all = [s, ...inner, s + L];
      for (let k = 0; k < all.length - 1; k++) {
        if (k) { const u = (all[k] - s) / L; push(x0 + dx * u, y0 + dy * u, z0 + dz * u, all[k]); }
        const g = all[k + 1] - all[k], m = Math.ceil(g / (near ? 20 : 60));
        for (let h = 1; h < m; h++) { const v = all[k] + g * h / m, u = (v - s) / L; push(x0 + dx * u, y0 + dy * u, z0 + dz * u, v); }
      }
      s += L;
    }
    push(P[a1 * 3 - 3], P[a1 * 3 - 2], P[a1 * 3 - 1], s);
    const n = X.length;
    // normales de raccord (onglet borné)
    const NX = new Float64Array(n), NY = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const p = Math.max(0, i - 1), q = Math.min(n - 1, i + 1);
      let ux = X[i] - X[p], uy = Y[i] - Y[p], vx = X[q] - X[i], vy = Y[q] - Y[i];
      const lu = Math.hypot(ux, uy) || 1, lv = Math.hypot(vx, vy) || 1; ux /= lu; uy /= lu; vx /= lv; vy /= lv;
      if (i === 0) { ux = vx; uy = vy; } if (i === n - 1) { vx = ux; vy = uy; }
      let mx = -(uy + vy), my = ux + vx; const ml = Math.hypot(mx, my) || 1; mx /= ml; my /= ml;
      const c = Math.max(0.5, mx * -uy + my * ux);
      NX[i] = mx / c; NY[i] = my / c;
    }
    const at = (i: number, o: number): [number, number, number] => { const x = X[i] + NX[i] * o, y = Y[i] + NY[i] * o; return [x, y, lift(R, x, y, Z[i])]; };
    const unp = fl & F.UNPAVED ? 1 : 0, bridge = (fl & F.BRIDGE) !== 0, tun = (fl & F.TUNNEL) !== 0;
    const kind = unp ? (cls === CLS.track ? 2 : 1) : cls <= CLS.trunk_link ? 0.25 : 0;
    const strip = (b: B, o0: number, o1: number, i: number, dz: number, u: number, v0: number, v1: number) => {
      const p = at(i, o0), q = at(i, o1), r = at(i + 1, o1), t = at(i + 1, o0);
      const A = b.v(p[0] - ox, p[2] + dz, oy - p[1], 0, 1, 0, u, v0), Bb = b.v(q[0] - ox, q[2] + dz, oy - q[1], 0, 1, 0, u, v0);
      const Cc = b.v(r[0] - ox, r[2] + dz, oy - r[1], 0, 1, 0, u, v1), Dd = b.v(t[0] - ox, t[2] + dz, oy - t[1], 0, 1, 0, u, v1);
      b.q(A, Dd, Cc, Bb);
    };
    const wall = (b: B, o: number, i: number, lo: number, hi: number, side: number, k: number, thick = 0) => {
      const p = at(i, o), q = at(i + 1, o), nx = NX[i] * side, nz = -NY[i] * side;
      const g = (sg: number, off: number) => {
        const ex = NX[i] * side * off, ey = NY[i] * side * off, fx = NX[i + 1] * side * off, fy = NY[i + 1] * side * off;
        const A = b.v(p[0] + ex - ox, p[2] + lo, oy - p[1] - ey, nx * sg, 0, nz * sg, k, 0), Bb = b.v(q[0] + fx - ox, q[2] + lo, oy - q[1] - fy, nx * sg, 0, nz * sg, k, 0);
        const Cc = b.v(q[0] + fx - ox, q[2] + hi, oy - q[1] - fy, nx * sg, 0, nz * sg, k, 1), Dd = b.v(p[0] + ex - ox, p[2] + hi, oy - p[1] - ey, nx * sg, 0, nz * sg, k, 1);
        if (side * sg > 0) b.q(A, Dd, Cc, Bb); else b.q(A, Bb, Cc, Dd);
      };
      g(1, thick); if (thick) { g(-1, 0); }
    };
    const da = D.get(R.eA[e])!, db = D.get(R.eB[e])!;
    const trimA = da.n >= 3 && da.maj > 2 ? da.w + 1.5 : 0, trimB = db.n >= 3 && db.maj > 2 ? db.w + 1.5 : 0;
    const major = cls <= CLS.tertiary_link, line = !unp && near && hw >= 2.4 && cls <= CLS.residential;
    const oneway = (fl & F.ONEWAY) !== 0, lanes = R.eLan[e], hwy = cls <= CLS.trunk_link;
    for (let i = 0; i < n - 1; i++) {
      const mx = (X[i] + X[i + 1]) / 2, my = (Y[i] + Y[i + 1]) / 2;
      if (!own(mx, my)) continue;
      const seg = (b: B, o0: number, o1: number, dz: number, u: number) => strip(b, o0, o1, i, dz, u, T[i], T[i + 1]);
      if (hw > 2.2 && near) { seg(S, -hw, 0, 0, kind); seg(S, 0, hw, 0, kind); } else seg(S, -hw, hw, near ? 0 : 0.2, kind);
      // hauteur libre sous le terrain : une galerie peu profonde ne doit pas affleurer
      const clr = tun && near ? Math.min(4.6, ...[-1, 0, 1].flatMap((k) => [i, i + 1].map((q) => G.height(X[q] + NX[q] * hw * k, Y[q] + NY[q] * hw * k) - Z[q] - 0.35))) : 0;
      const edge = (sd: number, o: number) => { const x = mx + (NX[i] + NX[i + 1]) / 2 * o * sd, y = my + (NY[i] + NY[i + 1]) / 2 * o * sd, z = (Z[i] + Z[i + 1]) / 2; return roadAt(R, x, y, z + 1.2, hit) && hit.z > z - 1.5 && hit.e !== e; };
      for (const sd of [-1, 1]) {
        const dep = bridge ? 1.1 : near ? 0.9 : 1.5;
        wall(bridge ? C : S, sd * hw, i, -dep, near ? 0 : 0.2, sd, bridge ? 0 : kind + 0.1);
        if (!near) continue;
        const busy = edge(sd, hw + 0.5);
        if (bridge && !busy) { wall(C, sd * (hw - 0.02), i, 0, hwy ? 0.95 : 1.0, sd, hwy ? 1 : 0, 0.22); }
        if (tun && clr > 1.8) { wall(C, sd * (hw + 0.25), i, -0.2, clr, -sd, 3); }
        if (hwy && !bridge && !tun && !busy) { wall(C, sd * (hw + 0.45), i, 0.42, 0.74, sd, 2, 0.05); }
      }
      if (bridge && near) {
        const p = at(i, -hw), q = at(i, hw), r = at(i + 1, hw), t = at(i + 1, -hw);
        C.q(C.v(p[0] - ox, p[2] - 1.1, oy - p[1], 0, -1, 0), C.v(q[0] - ox, q[2] - 1.1, oy - q[1], 0, -1, 0), C.v(r[0] - ox, r[2] - 1.1, oy - r[1], 0, -1, 0), C.v(t[0] - ox, t[2] - 1.1, oy - t[1], 0, -1, 0));
        // piles tous les ~28 m lorsque le tablier est haut
        const k0 = Math.floor(T[i] / 28), k1 = Math.floor(T[i + 1] / 28);
        if (k1 > k0 && T[i + 1] > 14 && T[i + 1] < len - 10) {
          const g = G.height(X[i + 1], Y[i + 1]), z = Z[i + 1] - 1.1;
          if (z - g > 3.5 && !(roadAt(R, X[i + 1], Y[i + 1], Z[i + 1] - 2.5, hit, 1.2) && hit.z > g - 2)) box(C, X[i + 1] - ox, oy - Y[i + 1], g - 1, z, Math.min(hw * 0.55, 4), 0.8, Math.atan2(NY[i + 1], NX[i + 1]));
        }
      }
      if (tun && near && clr > 1.8) {
        const p = at(i, -hw - 0.25), q = at(i, hw + 0.25), r = at(i + 1, hw + 0.25), t = at(i + 1, -hw - 0.25);
        C.q(C.v(p[0] - ox, p[2] + clr, oy - p[1], 0, -1, 0, 4), C.v(q[0] - ox, q[2] + clr, oy - q[1], 0, -1, 0, 4), C.v(r[0] - ox, r[2] + clr, oy - r[1], 0, -1, 0, 4), C.v(t[0] - ox, t[2] + clr, oy - t[1], 0, -1, 0, 4));
      }
      // marquage au sol
      if (line && T[i] >= trimA && T[i + 1] <= len - trimB) {
        const w = hwy ? 0.09 : 0.065;
        if (!oneway && hw * 2 >= 5.2 && lanes <= 3) seg(M, -w, w, 0.018, major ? 2 : 3);
        else if (!oneway && lanes >= 4) { seg(M, -0.22, -0.1, 0.018, 1); seg(M, 0.1, 0.22, 0.018, 1); for (const o of [-hw / 2, hw / 2]) seg(M, o - w, o + w, 0.018, 2); }
        else if (oneway && lanes > 1 && !(fl & F.ROUNDABOUT)) {
          const r = cls === CLS.motorway ? 2.6 : hwy ? 1.0 : 0.3, l = cls === CLS.motorway ? 0.8 : 0.3, lw = (hw * 2 - r - l) / lanes;
          for (let k = 1; k < lanes; k++) { const o = -hw + r + lw * k; seg(M, o - w, o + w, 0.018, hwy ? 4 : 2); }
        }
        if (major && !(fl & F.URBAN)) {
          const r = cls === CLS.motorway ? 2.5 : 0.28, l = cls === CLS.motorway ? 0.7 : 0.28, ww = hwy ? 0.1 : 0.06;
          seg(M, -hw + r - ww, -hw + r + ww, 0.018, 1); seg(M, hw - l - ww, hw - l + ww, 0.018, 1);
        }
      }
    }
    if (!near) continue;
    // trottoirs : pas fin, interrompus dès qu'une autre chaussée approche
    if ((fl & F.URBAN) && !bridge && !tun && !unp && cls >= CLS.primary && cls <= CLS.living_street) {
      const pt = (d: number, o: number): [number, number, number] => {
        let k = 0; while (k < n - 2 && T[k + 1] < d) k++;
        const u = Math.min(1, (d - T[k]) / (T[k + 1] - T[k] || 1)), x = X[k] + (X[k + 1] - X[k]) * u + (NX[k] + (NX[k + 1] - NX[k]) * u) * o, y = Y[k] + (Y[k + 1] - Y[k]) * u + (NY[k] + (NY[k + 1] - NY[k]) * u) * o;
        return [x, y, Z[k] + (Z[k + 1] - Z[k]) * u];
      };
      const m = Math.max(1, Math.round(len / 3.2)), other = (p: number[]) => roadAt(R, p[0], p[1], p[2] + 1.2, hit) && hit.z > p[2] - 1.5 && (hit.e !== e || hit.n > 1);
      for (const sd of [-1, 1]) {
        let a: [number, number, number][] | null = null;
        for (let k = 0; k <= m; k++) {
          const d = len * k / m, c0 = pt(d, sd * (hw + 0.04)), c1 = pt(d, sd * (hw + 1.5)), b: [number, number, number][] | null = other(c0) || other(c1) ? null : [c0, c1];
          if (a && b && own((a[0][0] + b[0][0]) / 2, (a[0][1] + b[0][1]) / 2)) {
            const v = (p: number[], h: number, nx = 0, ny = 1, nz = 0) => S.v(p[0] - ox, p[2] + h, oy - p[1], nx, ny, nz, 3, d);
            const A = v(a[0], 0.11), Bb = v(a[1], 0.11), C2 = v(b[1], 0.11), D2 = v(b[0], 0.11); if (sd > 0) S.q(A, D2, C2, Bb); else S.q(A, Bb, C2, D2);
            for (const [q, r0, r1, g] of [[a, -0.02, 0.11, -1]] as [typeof a, number, number, number][]) { const L = Math.hypot(b[0][0] - q[0][0], b[0][1] - q[0][1]) || 1, nx = -(b[0][1] - q[0][1]) / L * sd * g, nz = -(b[0][0] - q[0][0]) / L * sd * g, E1 = v(q[0], r0, nx, 0, nz), E2 = v(b[0], r0, nx, 0, nz), E3 = v(b[0], r1, nx, 0, nz), E4 = v(q[0], r1, nx, 0, nz); if (sd > 0) S.q(E1, E4, E3, E2); else S.q(E1, E2, E3, E4); }
            const F1 = v(a[1], -0.5), F2 = v(b[1], -0.5), F3 = v(b[1], 0.11), F4 = v(a[1], 0.11); if (sd > 0) S.q(F1, F2, F3, F4); else S.q(F1, F4, F3, F2);
          }
          a = b;
        }
      }
    }
    // éclairage public
    if (((fl & F.LIT) || (fl & F.URBAN && cls <= CLS.living_street)) && !tun && cls !== CLS.track && len > 24) {
      const gap = hwy ? 48 : 34;
      let k = 0;
      for (let d = 12; d < len - 8; d += gap) {
        while (k < n - 2 && T[k + 1] < d) k++;
        const u = (d - T[k]) / (T[k + 1] - T[k] || 1), sd = hwy || Math.floor(d / gap) % 2 ? -1 : 1, o = sd * (hw + (hwy ? 1.4 : 0.9));
        const x = X[k] + (X[k + 1] - X[k]) * u + NX[k] * o, y = Y[k] + (Y[k + 1] - Y[k]) * u + NY[k] * o;
        if (!own(x, y) || roadAt(R, x, y, Z[k] + 1.5, hit, 0.4)) continue;
        lamps.push(x - ox, bridge ? Z[k] : G.height(x, y), oy - y, Math.atan2(-NX[k] * sd, -NY[k] * sd));
      }
    }
    // limitation de vitesse en entrée de section
    if (cls <= CLS.residential && cls !== CLS.motorway_link && !(fl & F.ROUNDABOUT) && len > 60) {
      const put = (d: number, dir: number) => {
        let k = 0; while (k < n - 2 && T[k + 1] < d) k++;
        const o = -dir * (hw + 0.8), x = X[k + 1] + NX[k + 1] * o, y = Y[k + 1] + NY[k + 1] * o;
        if (own(x, y) && !roadAt(R, x, y, Z[k + 1] + 1.5, hit, 0.3)) signs.push(x - ox, bridge ? Z[k + 1] : G.height(x, y), oy - y, Math.atan2(-NY[k + 1] * dir, -NX[k + 1] * dir), R.eSpd[e]);
      };
      if (R.eGid[e] % 3 === 0 || hwy) { put(18, 1); if (!oneway) put(len - 18, -1); }
    }
    // disque de raccord aux carrefours et aux extrémités
    for (const [nd, i, d] of [[R.eA[e], 0, da], [R.eB[e], n - 1, db]] as [number, number, Deg][]) {
      if (caps.has(nd) || (d.n === 2 && !tun)) continue;
      caps.add(nd);
      if (!own(X[i], Y[i])) continue;
      const r = d.n === 1 ? hw : Math.min(d.w, hw + 3), z = lift(R, X[i], Y[i], Z[i]), k = d.cls <= CLS.living_street && !unp ? 0 : kind;
      const c = S.v(X[i] - ox, z - 0.004, oy - Y[i], 0, 1, 0, k, 0); let pr = -1, f = -1;
      for (let q = 0; q <= 14; q++) {
        const t = q / 14 * Math.PI * 2, x = X[i] + Math.cos(t) * r, y = Y[i] + Math.sin(t) * r;
        const v = q === 14 ? f : S.v(x - ox, lift(R, x, y, Z[i]) - 0.004, oy - y, 0, 1, 0, k, 0);
        if (q === 0) f = v; else S.t(c, pr, v);
        pr = v;
      }
    }
    // têtes de tunnel
    if (tun) for (const [nd, i, dir] of [[R.eA[e], 0, -1], [R.eB[e], n - 1, 1]] as [number, number, number][]) {
      if (!own(X[i], Y[i])) continue;
      let open = false;
      for (let o = 0; o < R.eCls.length && !open; o++) if (o !== e && !(R.eFlg[o] & F.TUNNEL) && (R.eA[o] === nd || R.eB[o] === nd)) open = true;
      if (!open) continue;
      const fx = NY[i] * dir, fy = -NX[i] * dir, w = hw + 0.25;                 // vers l'extérieur
      const pt = (o: number, h: number) => C.v(X[i] + NX[i] * o - ox, Z[i] + h, oy - Y[i] - NY[i] * o, fx, 0, -fy, 5, h);
      const face = (o0: number, o1: number, h0: number, h1: number) => { const A = pt(o0, h0), Bb = pt(o1, h0), Cc = pt(o1, h1), Dd = pt(o0, h1); C.q(A, Bb, Cc, Dd); C.q(A, Dd, Cc, Bb); };
      const gl = Math.max(4.6, Math.min(9, G.height(X[i] + fx * -7, Y[i] + fy * -7) - Z[i] + 0.8));
      if (gl > 4.7 && cls <= CLS.living_street) { face(-w - 3.5, w + 3.5, 4.6, gl); face(-w - 3.5, -w, -0.5, 4.6); face(w, w + 3.5, -0.5, 4.6); }
    }
  }
  return { S, M, C, lamps, signs };
}

function box(b: B, x: number, z: number, y0: number, y1: number, hx: number, hz: number, rot: number) {
  const c = Math.cos(rot), s = Math.sin(rot);
  const f: [number, number][] = [[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]];
  for (let k = 0; k < 4; k++) {
    const [a0, b0] = f[k], [a1, b1] = f[(k + 1) % 4], nx = (b1 - b0), nz = -(a1 - a0), l = Math.hypot(nx, nz);
    const wx = (p: number, q: number) => x + p * c + q * s, wz = (p: number, q: number) => z - p * s + q * c;
    const N: [number, number, number] = [(nx * c + nz * s) / l, 0, (-nx * s + nz * c) / l];
    const A = b.v(wx(a0, b0), y0, wz(a0, b0), ...N), Bb = b.v(wx(a1, b1), y0, wz(a1, b1), ...N), C = b.v(wx(a1, b1), y1, wz(a1, b1), ...N), D = b.v(wx(a0, b0), y1, wz(a0, b0), ...N);
    b.q(A, D, C, Bb); b.q(A, Bb, C, D);
  }
}

// ---------------------------------------------------------------------------------- bâtiments
function buildings(R: Region, tx: number, ty: number, minH: number) {
  const W = new B(), Rf = new B(), ox = tx * TILE, oy = ty * TILE, t = ty * TPR + tx, o = { z: 0, e: -1, d: 0 };
  for (let b = R.bTile[t]; b < R.bTile[t + 1]; b++) {
    const X = R.bO[b * 3] - ox, Y = R.bO[b * 3 + 1] - oy, Z = R.bO[b * 3 + 2], v0 = R.bVo[b] * 3, V = R.bV;
    let hmax = 0, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let k = R.bVo[b]; k < R.bVo[b + 1]; k++) { hmax = Math.max(hmax, V[k * 3 + 2]); x0 = Math.min(x0, V[k * 3]); x1 = Math.max(x1, V[k * 3]); y0 = Math.min(y0, V[k * 3 + 1]); y1 = Math.max(y1, V[k * 3 + 1]); }
    const area = (x1 - x0) * (y1 - y0);
    if (hmax < minH && area < minH * 120) continue;
    const seed = ((b * 7919 + R.rx * 31 + R.ry * 17) % 997) / 997;
    // style : 0 habitation, 1 collectif/bureaux, 2 hangar, 3 annexe
    const style = hmax < 3.4 || area < 45 ? 3 : area > 900 && hmax < 14 ? 2 : hmax > 13 || area > 500 ? 1 : 0;
    // toitures
    for (let r = R.bRo[b]; r < R.bRo[b + 1];) {
      let e = r + 1; while (e < R.bRo[b + 1] && R.bRl[e] < 0) e++;
      const rings: Vector2[][] = [], ids: number[] = [];
      let nx = 0, ny = 0, nz = 0;
      for (let q = r; q < e; q++) {
        const a = R.bIo[q], n = Math.abs(R.bRl[q]), ring: Vector2[] = [];
        for (let k = 0; k < n; k++) {
          const i = R.bRi[a + k], j = R.bRi[a + (k + 1) % n]; ids.push(i);
          if (q === r) { const p = v0 + i * 3, s = v0 + j * 3; nx += (V[p + 1] - V[s + 1]) * (V[p + 2] + V[s + 2]); ny += (V[p + 2] - V[s + 2]) * (V[p] + V[s]); nz += (V[p] - V[s]) * (V[p + 1] + V[s + 1]); }
          ring.push(new Vector2(V[v0 + i * 3], V[v0 + i * 3 + 1]));
        }
        rings.push(ring);
      }
      const l = Math.hypot(nx, ny, nz) || 1, base = Rf.p.length / 3;
      for (const i of ids) { const p = v0 + i * 3; Rf.v(X + V[p], Z + V[p + 2], -Y - V[p + 1], nx / l, nz / l, -ny / l, (X + V[p]) / TILE, (Y + V[p + 1]) / TILE); Rf.a.push(seed + (nz / l > 0.985 ? 2 : 0)); }
      for (const f of ShapeUtils.triangulateShape(rings[0], rings.slice(1))) Rf.t(base + f[0], base + f[1], base + f[2]);
      r = e;
    }
    // façades : arêtes de toiture non partagées
    let run = 0;
    facadeEdges(R, b, (i, j) => {
      const p = v0 + i * 3, q = v0 + j * 3, ax = X + V[p], ay = Y + V[p + 1], bx = X + V[q], by = Y + V[q + 1], L = Math.hypot(bx - ax, by - ay);
      if (L < 0.05) return;
      const za = Z + V[p + 2], zb = Z + V[q + 2];
      const lo = minH > 0 ? Z - 1 : passage(R, ax + ox, ay + oy, bx + ox, by + oy, Z, Math.max(za, zb), o), y = Math.min(lo, za, zb);
      const nX = (by - ay) / L, nZ = (bx - ax) / L;
      const A = W.v(ax, y, -ay, nX, 0, nZ, run, y - Z), Bb = W.v(bx, y, -by, nX, 0, nZ, run + L, y - Z), C = W.v(bx, zb, -by, nX, 0, nZ, run + L, zb - Z), D = W.v(ax, za, -ay, nX, 0, nZ, run, za - Z);
      for (let k = 0; k < 4; k++) W.a.push(style + seed * 0.999);
      W.q(A, Bb, C, D); run += L;
    });
  }
  return { W, Rf };
}

// ---------------------------------------------------------------------------------- végétation
const h2 = (a: number, b: number) => { let h = Math.imul(a, 374761393) ^ Math.imul(b, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
/** Position déterministe de l'arbre d'une maille de 8 m ; null si une chaussée passe dessous. */
export function treeAt(G: Ground, i: number, j: number, o: { x: number; y: number; h: number; k: number }): boolean {
  const R = G.R, v = R.veg[j * 512 + i];
  if (!v) return false;
  const gi = R.rx * 512 + i, gj = R.ry * 512 + j;
  o.x = i * 8 + 1 + h2(gi, gj) * 6; o.y = j * 8 + 1 + h2(gj, gi + 77) * 6;
  o.h = v * (0.85 + 0.3 * h2(gi + 5, gj)) + 1; o.k = h2(gi >> 3, gj >> 3) < 0.3 ? 1 : 0;       // peuplements résineux par bosquets
  return !roadAt(R, o.x, o.y, 1e4, hit, 0.9);
}

export function buildTile(G: Ground, tx: number, ty: number, lod: number): TileMesh {
  const R = G.R, st = lod === 0 ? 1 : lod === 1 ? 2 : 4;
  const i0 = tx * (TILE / NODE), j0 = ty * (TILE / NODE);
  const out: TileMesh = { terrain: terrain(G, i0, j0, st, lod === 2) };
  if (lod < 2) {
    const r = roads(G, tx, ty, lod === 0);
    out.roads = r.S.geo(); out.marks = r.M.geo(); out.struct = r.C.geo();
    if (lod === 0) {
      out.lamps = new Float32Array(r.lamps);
      for (const p of R.pts) {
        const x = p[1], y = p[2];
        if (x < tx * TILE || y < ty * TILE || x >= tx * TILE + TILE || y >= ty * TILE + TILE) continue;
        const code = p[0] === 'stop' ? -1 : p[0] === 'give_way' ? -2 : p[0] === 'traffic_signals' ? -3 : 0;
        if (!code || !roadAt(R, x, y, 1e4, hit, 0.5)) continue;
        const e = hit.e, hw = R.eWid[e] / 2, back = p[4] === 'backward' ? -1 : 1, dx = hit.dx * back, dy = hit.dy * back;
        const lat = hit.lat * back, sx = x + dy * (hw + 0.8 + lat), sy = y - dx * (hw + 0.8 + lat);
        const z = hit.z;
        r.signs.push(sx - tx * TILE, Math.abs(G.height(sx, sy) - z) < 1.5 ? G.height(sx, sy) : z, ty * TILE - sy, Math.atan2(-dx, dy), code);
      }
      out.signs = new Float32Array(r.signs);
      rails(G, tx, ty, out);
    }
    const t: number[] = [], o = { x: 0, y: 0, h: 0, k: 0 };
    for (let j = ty * 64; j < ty * 64 + 64; j++) for (let i = tx * 64; i < tx * 64 + 64; i++) if (treeAt(G, i, j, o)) t.push(o.x - tx * TILE, G.height(o.x, o.y), ty * TILE - o.y, o.h, o.k);
    out.trees = new Float32Array(t);
  }
  const b = buildings(R, tx, ty, lod === 2 ? 5 : 0);
  out.walls = b.W.geo(true); out.roofs = b.Rf.geo(true);
  const lc = new Uint8Array(128 * 128);
  for (let j = 0; j < 128; j++) for (let i = 0; i < 128; i++) { const x = tx * 128 + i, y = ty * 128 + j, q = R.lc[y * 512 + (x >> 1)]; lc[j * 128 + i] = x & 1 ? q >> 4 : q & 15; }
  out.lc = lc;
  return out;
}

function rails(G: Ground, tx: number, ty: number, out: TileMesh) {
  const R = G.R, P = R.tPts, b = new B(), ox = tx * TILE, oy = ty * TILE;
  for (let t = 0; t < R.tFlg.length; t++) {
    const f = R.tFlg[t]; if (f & 4) continue;
    const tram = f & 1; let s = 0;
    for (let i = R.tOff[t]; i < R.tOff[t + 1] - 1; i++) {
      const L0 = Math.hypot(P[i * 3 + 3] - P[i * 3], P[i * 3 + 4] - P[i * 3 + 1]), m = Math.max(1, Math.ceil(L0 / 12));
      for (let q = 0; q < m; q++) {
        const u0 = q / m, u1 = (q + 1) / m, ip = (k: number, u: number) => P[i * 3 + k] + (P[i * 3 + 3 + k] - P[i * 3 + k]) * u;
        const ax = ip(0, u0), ay = ip(1, u0), bx = ip(0, u1), by = ip(1, u1), mx = (ax + bx) / 2, my = (ay + by) / 2, L = L0 / m; s += L;
        if (mx < ox || my < oy || mx >= ox + TILE || my >= oy + TILE || L < 0.01) continue;
        const nx = -(by - ay) / L, ny = (bx - ax) / L;
        const gz = (x: number, y: number, z: number) => (f & 2 ? z : Math.max(z, G.height(x, y)));
        const za = gz(ax, ay, ip(2, u0)), zb = gz(bx, by, ip(2, u1));
        const strip = (o0: number, o1: number, dz: number, k: number) => {
          const v = (x: number, y: number, z: number, o: number, vv: number) => b.v(x + nx * o - ox, z + dz, oy - y - ny * o, 0, 1, 0, k, vv);
          b.q(v(ax, ay, za, o0, s - L), v(bx, by, zb, o0, s), v(bx, by, zb, o1, s), v(ax, ay, za, o1, s - L));
        };
        if (!tram) strip(-1.7, 1.7, 0.1, 0);
        for (const g of [-0.7175, 0.7175]) strip(g - 0.05, g + 0.05, tram ? 0.03 : 0.27, 1);
        if (f & 2) for (const sd of [-1, 1]) { const v = (x: number, y: number, z: number, d: number) => b.v(x + nx * sd * 2.2 - ox, z + d, oy - y - ny * sd * 2.2, nx * sd, 0, -ny * sd, 2, d); const A = v(ax, ay, za, -1.3), Bb = v(bx, by, zb, -1.3), C = v(bx, by, zb, 0.5), D = v(ax, ay, za, 0.5); b.q(A, Bb, C, D); b.q(A, D, C, Bb); }
      }
    }
  }
  out.rail = b.geo();
}
