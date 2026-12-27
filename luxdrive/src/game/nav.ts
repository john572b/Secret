// Navigation : graphe routier national, itinéraires A*, recherche de lieux, rues et adresses.
import { CLS, F, gunzip, readLines } from '../core/format.ts';
import type { Manifest } from '../render/stream.ts';

export interface Place { label: string; sub: string; E: number; N: number; rank: number; kind: string }
export interface Step { s: number; ang: number; name: string; ref: string; round: boolean }
export interface Route { pts: Float64Array; s: Float64Array; steps: Step[]; len: number; time: number }
const SPEED = [112, 65, 85, 55, 66, 40, 58, 40, 52, 38, 45, 32, 16, 14, 10, 30, 30, 1].map((v) => v / 3.6);
export const fold = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

export class Nav {
  n = 0; m = 0; off!: Uint32Array; pts!: Float32Array; A!: Uint32Array; B!: Uint32Array; len!: Uint32Array; cls!: Uint8Array; flg!: Uint16Array; nam!: Uint16Array; ref!: Uint16Array; spd!: Uint8Array;
  names: string[] = []; refs: string[] = []; X0 = 0; Y0 = 0; adjO!: Uint32Array; adjE!: Uint32Array; nx!: Float32Array; ny!: Float32Array;
  outlines: { n: string; p: number[][] }[] = []; communes: [string, number, number][] = []; places: [string, string, number, number, string, string, string][] = []; streets: [string, string, string, number, number][] = [];
  private idx: { k: string; p: Place }[] = []; private addr: { o: number[]; n: string[]; x: number[]; y: number[] } | null = null; private base = ''; private man!: Manifest;
  private grid = new Map<number, number[]>();

  async load(base: string, man: Manifest): Promise<void> {
    this.base = base; this.man = man; [this.X0, this.Y0] = man.bounds;
    const get = (f: string) => fetch(base + f).then((r) => r.arrayBuffer()).then((b) => gunzip(new Uint8Array(b)));
    const [g, s] = await Promise.all([get(man.graph[0]), get(man.search[0])]);
    const at = (n: string) => g.subarray(man.graphIdx[n][0], man.graphIdx[n][0] + man.graphIdx[n][1]), u32 = (n: string) => new Uint32Array(at(n).slice().buffer), u16 = (n: string) => new Uint16Array(at(n).slice().buffer);
    const l = readLines(at, 'g', 0.1); this.off = l.off; this.pts = l.pts; [this.n, this.m] = man.graphN;
    this.A = u32('a'); this.B = u32('b'); this.len = u32('len'); this.cls = at('cls').slice(); this.flg = u16('flg'); this.nam = u16('nam'); this.ref = u16('ref'); this.spd = at('spd').slice();
    const st = JSON.parse(new TextDecoder().decode(at('str'))); this.names = st.names; this.refs = st.refs;
    const o = this.adjO = new Uint32Array(this.n + 1); for (let e = 0; e < this.m; e++) { o[this.A[e] + 1]++; o[this.B[e] + 1]++; } for (let i = 0; i < this.n; i++) o[i + 1] += o[i];
    const p = o.slice(); this.adjE = new Uint32Array(this.m * 2); this.nx = new Float32Array(this.n); this.ny = new Float32Array(this.n);
    for (let e = 0; e < this.m; e++) {
      this.adjE[p[this.A[e]]++] = e; this.adjE[p[this.B[e]]++] = e;
      const a = this.off[e] * 3, b = (this.off[e + 1] - 1) * 3; this.nx[this.A[e]] = this.pts[a]; this.ny[this.A[e]] = this.pts[a + 1]; this.nx[this.B[e]] = this.pts[b]; this.ny[this.B[e]] = this.pts[b + 1];
      for (let i = this.off[e]; i < this.off[e + 1] - 1; i++) { const q = i * 3, x0 = Math.min(this.pts[q], this.pts[q + 3]) >> 8, x1 = Math.max(this.pts[q], this.pts[q + 3]) >> 8, y0 = Math.min(this.pts[q + 1], this.pts[q + 4]) >> 8, y1 = Math.max(this.pts[q + 1], this.pts[q + 4]) >> 8; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const c = y * 1024 + x; let v = this.grid.get(c); if (!v) this.grid.set(c, v = []); if (v[v.length - 1] !== e) v.push(e); } }
    }
    const q = JSON.parse(new TextDecoder().decode(s)); this.outlines = q.outlines; this.communes = q.communes; this.places = q.places; this.streets = q.streets;
    const R: Record<string, number> = { city: 0, town: 1, village: 2, suburb: 3, quarter: 4, hamlet: 5, neighbourhood: 6, poi: 6, locality: 8, isolated_dwelling: 9 };
    for (const [n, k, x, y, lb, de, fr] of this.places) { const pl = { label: n, sub: k === 'poi' ? '' : [lb, fr, de].filter((v, i, a) => v && v !== n && a.indexOf(v) === i).join(' · '), E: x, N: y, rank: R[k] ?? 7, kind: k }; for (const v of new Set([n, lb, de, fr])) if (v) this.idx.push({ k: fold(v), p: pl }); }
    for (const [n, x, y] of this.communes) this.idx.push({ k: fold(n), p: { label: n, sub: 'commune', E: x, N: y, rank: 3.5, kind: 'commune' } });
    this.streets.forEach(([r, l2, c, x, y], i) => this.idx.push({ k: fold(r + ' ' + l2), p: { label: r, sub: l2 === c ? l2 : `${l2} · ${c}`, E: x, N: y, rank: 7, kind: 'street:' + i } }));
  }

  /** Arête la plus proche ; `minor` accepte aussi les voies de service. */
  nearest(E: number, N: number, minor = true, maxd = 1500, tunnels = false): { e: number; E: number; N: number; d: number; hd: number; t: number } | null {
    const x = E - this.X0, y = N - this.Y0; let bd = maxd * maxd, r = null as ReturnType<Nav['nearest']>;
    for (let k = 0; k <= Math.ceil(maxd / 256) + 1; k++) {
      if (r && (k - 1) * 256 > Math.sqrt(bd)) break;
      for (let j = -k; j <= k; j++) for (let i = -k; i <= k; i++) {
        if (Math.max(Math.abs(i), Math.abs(j)) !== k) continue;
        for (const e of this.grid.get(((y >> 8) + j) * 1024 + (x >> 8) + i) ?? []) {
          if ((!minor && this.cls[e] >= CLS.service) || (!tunnels && this.flg[e] & F.TUNNEL)) continue;
          for (let q = this.off[e]; q < this.off[e + 1] - 1; q++) {
            const P = this.pts, a = q * 3, dx = P[a + 3] - P[a], dy = P[a + 4] - P[a + 1], t = Math.max(0, Math.min(1, ((x - P[a]) * dx + (y - P[a + 1]) * dy) / (dx * dx + dy * dy || 1))), d = (x - P[a] - t * dx) ** 2 + (y - P[a + 1] - t * dy) ** 2;
            if (d < bd) { bd = d; r = { e, E: this.X0 + P[a] + t * dx, N: this.Y0 + P[a + 1] + t * dy, d: Math.sqrt(d), hd: Math.atan2(dx, dy), t: (q - this.off[e] + t) / (this.off[e + 1] - 1 - this.off[e]) }; }
          }
        }
      }
    }
    return r;
  }

  search(q: string, E: number, N: number): Place[] {
    const f = fold(q); if (f.length < 2) return [];
    const w = f.split(' '), num = w.length > 1 && /\d/.test(w.join('')) ? w.find((v) => /^\d+[a-z]?$/.test(v)) : undefined, words = w.filter((v) => v !== num), out: { p: Place; s: number }[] = [];
    for (const { k, p } of this.idx) {
      if (!words.every((v) => (' ' + k).includes(' ' + v))) continue;
      out.push({ p, s: p.rank + (k === words.join(' ') ? -4 : k.startsWith(words.join(' ')) ? -1.5 : 0) + Math.min(2, Math.hypot(p.E - E, p.N - N) / 40000) });
    }
    out.sort((a, b) => a.s - b.s); const seen = new Set<string>(), res: Place[] = [];
    for (const o of out) { const id = o.p.label + '|' + o.p.sub + (o.p.kind.startsWith('street') ? '' : '|' + Math.round(o.p.E / 1500)); if (seen.has(id)) continue; seen.add(id); res.push(o.p); if (res.length >= 8) break; }
    if (num) return res.sort((a, b) => (this.has(b, num) ? 1 : 0) - (this.has(a, num) ? 1 : 0)).flatMap((p) => { const h = p.kind.startsWith('street:') ? this.house(+p.kind.slice(7), num) : null; return h ? [{ ...p, label: `${num.toUpperCase()}, ${p.label}`, E: h[0], N: h[1] }] : [p]; });
    return res;
  }
  private has(p: Place, n: string): boolean { return p.kind.startsWith('street:') && this.house(+p.kind.slice(7), n) !== null; }
  async ensureAddresses(): Promise<void> {
    if (this.addr) return;
    const b = await fetch(this.base + this.man.addr[0]).then((r) => r.arrayBuffer()), a = JSON.parse(new TextDecoder().decode(await gunzip(new Uint8Array(b))));
    for (const k of ['x', 'y']) { let v = 0; for (let i = 0; i < a[k].length; i++) a[k][i] = v += a[k][i]; } this.addr = a;
  }
  private house(i: number, n: string): [number, number] | null { const a = this.addr; if (!a) return null; for (let k = a.o[i]; k < a.o[i + 1]; k++) if (a.n[k].toLowerCase() === n) return [a.x[k], a.y[k]]; return null; }

  communeAt(E: number, N: number): string {
    for (const c of this.outlines) for (const p of c.p) { let ins = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) if ((p[i + 1] > N) !== (p[j + 1] > N) && E < (p[j] - p[i]) * (N - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) ins = !ins; if (ins) return c.n; }
    return '';
  }

  route(E0: number, N0: number, E1: number, N1: number, free: boolean, hd?: number): Route | null {
    const s = this.nearest(E0, N0, true, 3000), g = this.nearest(E1, N1, true, 3000); if (!s || !g) return null;
    const dist = new Float64Array(this.n).fill(Infinity), prev = new Int32Array(this.n).fill(-1), done = new Uint8Array(this.n), H = new Heap(), gx = g.E - this.X0, gy = g.N - this.Y0, VM = SPEED[0];
    const ok = (e: number, fwd: boolean) => free || fwd || !(this.flg[e] & F.ONEWAY);
    const cost = (e: number) => this.len[e] / 10 / Math.min(SPEED[this.cls[e]], this.spd[e] / 3.6 * 0.95) * (this.flg[e] & F.UNPAVED ? 1.6 : 1) + 1.2 + (!free && this.flg[e] & F.RESTRICTED ? 300 : 0), h = (v: number) => Math.hypot(this.nx[v] - gx, this.ny[v] - gy) / VM;
    const turn = (fwd: boolean) => (hd === undefined ? 0 : Math.cos(hd - s.hd) * (fwd ? 1 : -1) < 0 ? 25 : 0);
    if (ok(s.e, true) || true) { const v = this.B[s.e]; dist[v] = cost(s.e) * (1 - s.t) + turn(true) + (ok(s.e, true) ? 0 : 400); prev[v] = s.e; H.push(dist[v] + h(v), v); }
    if (ok(s.e, false)) { const v = this.A[s.e], c = cost(s.e) * s.t + turn(false); if (c < dist[v]) { dist[v] = c; prev[v] = s.e; H.push(c + h(v), v); } }
    const ga = this.A[g.e], gb = this.B[g.e], ca = ok(g.e, true) ? cost(g.e) * g.t : Infinity, cb = ok(g.e, false) ? cost(g.e) * (1 - g.t) : Infinity; let best = Infinity, end = -1, gf = true;
    while (H.size) {
      const v = H.pop(); if (done[v]) continue; done[v] = 1; if (dist[v] + h(v) > best) break;
      if (v === ga && dist[v] + ca < best) { best = dist[v] + ca; end = v; gf = true; } if (v === gb && dist[v] + cb < best) { best = dist[v] + cb; end = v; gf = false; }
      for (let k = this.adjO[v]; k < this.adjO[v + 1]; k++) { const e = this.adjE[k], fwd = this.A[e] === v; if (!ok(e, fwd)) continue; const u = fwd ? this.B[e] : this.A[e], c = dist[v] + cost(e); if (c < dist[u]) { dist[u] = c; prev[u] = e; H.push(c + h(u), u); } }
    }
    // départ et arrivée sur la même voie : trajet direct si le sens le permet
    const df = g.t >= s.t, dc = s.e === g.e && ok(s.e, df) ? cost(s.e) * Math.abs(g.t - s.t) + turn(df) : Infinity, direct = dc <= best && dc < Infinity; if (direct) best = dc;
    if (end < 0 && !direct) return null;
    const chain: [number, boolean][] = direct ? [[s.e, df]] : []; let v = end;
    while (!direct) { const e = prev[v], fwd = this.B[e] === v, u = fwd ? this.A[e] : this.B[e]; chain.push([e, fwd]); if (e === s.e && (chain.length > 1 || prev[u] < 0 || dist[u] >= dist[v])) break; if (prev[u] < 0 || chain.length > 20000) break; v = u; }
    chain.reverse(); if (!direct) chain.push([g.e, gf]); // dernier tronçon, du carrefour au point visé
    const pts: number[] = [s.E, s.N], steps: Step[] = []; let len = 0;
    const add = (x: number, y: number) => { const n = pts.length, d = Math.hypot(x - pts[n - 2], y - pts[n - 1]); if (d > 0.3) { len += d; pts.push(x, y); } };
    let lastRound = false;
    chain.forEach(([e, fwd], ci) => {
      const n0 = pts.length, a = this.off[e], b = this.off[e + 1], ids = Array.from({ length: b - a }, (_, i) => (fwd ? a + i : b - 1 - i)), skip = ci === 0 ? (fwd ? s.t : 1 - s.t) * (b - a - 1) : -1, stop = ci === chain.length - 1 ? (fwd ? g.t : 1 - g.t) * (b - a - 1) : Infinity, s0 = len;
      ids.forEach((q, i) => { if (i > skip && i < stop) add(this.X0 + this.pts[q * 3], this.Y0 + this.pts[q * 3 + 1]); });
      const round = (this.flg[e] & F.ROUNDABOUT) !== 0;
      if (ci && n0 >= 4 && pts.length > n0) {
        const [pe] = chain[ci - 1], h0 = Math.atan2(pts[n0 - 2] - pts[n0 - 4], pts[n0 - 1] - pts[n0 - 3]), h1 = Math.atan2(pts[n0] - pts[n0 - 2], pts[n0 + 1] - pts[n0 - 1]); let d = h1 - h0; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
        const nd = fwd ? this.A[e] : this.B[e], deg = this.adjO[nd + 1] - this.adjO[nd], same = this.nam[e] === this.nam[pe] && this.ref[e] === this.ref[pe];
        if (round && !lastRound) steps.push({ s: s0, ang: 0, name: '', ref: '', round: true });
        else if (!round && lastRound && steps.length) { const q = steps[steps.length - 1]; q.name = this.names[this.nam[e]]; q.ref = this.refs[this.ref[e]]; }
        else if (!round && deg > 2 && (Math.abs(d) > 0.6 || (!same && Math.abs(d) > 0.32))) steps.push({ s: s0, ang: d, name: this.names[this.nam[e]], ref: this.refs[this.ref[e]], round: false });
      }
      lastRound = round;
    });
    pts.push(g.E, g.N);
    const P = new Float64Array(pts), S = new Float64Array(P.length / 2); for (let i = 1; i < S.length; i++) S[i] = S[i - 1] + Math.hypot(P[i * 2] - P[i * 2 - 2], P[i * 2 + 1] - P[i * 2 - 1]);
    return { pts: P, s: S, steps, len: S[S.length - 1], time: best };
  }
}
class Heap {
  private k: number[] = []; private v: number[] = []; get size() { return this.k.length; }
  push(k: number, v: number) { let i = this.k.length; this.k.push(k); this.v.push(v); while (i) { const p = (i - 1) >> 1; if (this.k[p] <= k) break; this.k[i] = this.k[p]; this.v[i] = this.v[p]; i = p; } this.k[i] = k; this.v[i] = v; }
  pop(): number { const r = this.v[0], k = this.k.pop()!, v = this.v.pop()!, n = this.k.length; if (n) { let i = 0; while (true) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && this.k[c + 1] < this.k[c]) c++; if (this.k[c] >= k) break; this.k[i] = this.k[c]; this.v[i] = this.v[c]; i = c; } this.k[i] = k; this.v[i] = v; } return r; }
}
