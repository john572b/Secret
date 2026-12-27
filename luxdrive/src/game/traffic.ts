// Trafic autonome : véhicules sur le graphe réel, conduite à droite, distances de sécurité (IDM),
// feux et priorités simplifiés, prise en compte du joueur.
import * as T from 'three';
import { CLS, F, type Region } from '../core/format.ts';
import type { Vehicle } from '../core/vehicle.ts';
import { CARS } from '../core/vehicle.ts';
import { carModel, type CarModel } from '../render/car.ts';
import type { Stream } from '../render/stream.ts';

interface Net { R: Region; adj: Map<number, number[]>; len: Float32Array; sig: Set<number>; list: Uint32Array }
interface Car { m: CarModel; kind: number; net: Net; e: number; f: boolean; s: number; v: number; off: number; next: number; wait: number; x: number; y: number; z: number; hd: number; pitch: number; vE: number; vN: number; hit: number; brk: boolean }
const COL = [0x9aa0a6, 0x1b1d21, 0xe6e7e8, 0x24406e, 0x7a1418, 0x4a4f55, 0x2f4a3a, 0xb8b2a4];

export class Traffic {
  readonly root = new T.Group(); cars: Car[] = []; target = 26; private nets = new Map<string, Net>(); private s: Stream; private acc = 0;
  constructor(s: Stream) { this.s = s; }
  add(R: Region): void {
    const n = R.eCls.length, adj = new Map<number, number[]>(), len = new Float32Array(n), ok: number[] = [];
    for (let e = 0; e < n; e++) {
      for (let i = R.eOff[e] * 3; i < (R.eOff[e + 1] - 1) * 3; i += 3) len[e] += Math.hypot(R.ePts[i + 3] - R.ePts[i], R.ePts[i + 4] - R.ePts[i + 1]);
      if (R.eCls[e] > CLS.living_street || (R.eFlg[e] & (F.RESTRICTED | F.UNPAVED))) continue;
      ok.push(e); for (const v of [R.eA[e], R.eB[e]]) { const a = adj.get(v); if (a) a.push(e); else adj.set(v, [e]); }
    }
    // carrefours à feux : nœuds à moins de 25 m d'un feu recensé
    const sig = new Set<number>(), L = R.pts.filter((p) => p[0] === 'traffic_signals');
    if (L.length) for (const e of ok) for (const [v, i] of [[R.eA[e], R.eOff[e]], [R.eB[e], R.eOff[e + 1] - 1]]) if ((adj.get(v)?.length ?? 0) > 2 && L.some((p) => Math.abs(p[1] - R.ePts[i * 3]) < 25 && Math.abs(p[2] - R.ePts[i * 3 + 1]) < 25)) sig.add(v);
    this.nets.set(R.rx + '_' + R.ry, { R, adj, len, sig, list: new Uint32Array(ok) });
  }
  drop(key: string): void { const n = this.nets.get(key); this.nets.delete(key); this.cars = this.cars.filter((c) => { if (c.net !== n) return true; this.root.remove(c.m.root); return false; }); }
  clear(): void { for (const c of this.cars) this.root.remove(c.m.root); this.cars = []; }

  private pose(c: Car): boolean {
    const R = c.net.R, a = R.eOff[c.e], b = R.eOff[c.e + 1] - 1, P = R.ePts; let s = c.f ? c.s : c.net.len[c.e] - c.s;
    for (let i = a; i < b; i++) {
      const k = i * 3, dx = P[k + 3] - P[k], dy = P[k + 4] - P[k + 1], L = Math.hypot(dx, dy);
      if (s > L && i < b - 1) { s -= L; continue; }
      const t = Math.min(1, Math.max(0, s / (L || 1))), sg = c.f ? 1 : -1, ux = dx / L * sg, uy = dy / L * sg;
      const w = R.eWid[c.e] / 2, one = (R.eFlg[c.e] & F.ONEWAY) !== 0, lanes = R.eLan[c.e], off = one ? (lanes > 1 ? w * (R.eCls[c.e] === CLS.motorway ? 0.12 : 0.45) : 0) : Math.min(w * 0.5, w - 1);
      const o = Math.max(0, off); c.off += (o - c.off) * 0.08;
      const x = R.ox + P[k] + dx * t + uy * c.off, y = R.oy + P[k + 1] + dy * t - ux * c.off, z = P[k + 2] + (P[k + 5] - P[k + 2]) * t;
      const h = Math.atan2(ux, uy); let d = h - c.hd; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      c.hd += Math.abs(d) > 2.4 ? d : d * Math.min(1, 0.04 + c.v * 0.016); c.pitch += (Math.atan2((P[k + 5] - P[k + 2]) * sg, L) - c.pitch) * 0.15;
      c.vE = ux * c.v; c.vN = uy * c.v; const q = 0.35; c.x += (x - c.x) * (Math.abs(x - c.x) + Math.abs(y - c.y) > 9 ? 1 : q); c.y += (y - c.y) * (Math.abs(x - c.x) + Math.abs(y - c.y) > 9 ? 1 : q); c.z += (z - c.z) * (Math.abs(z - c.z) > 2 ? 1 : 0.4); return true;
    }
    return false;
  }
  private choose(c: Car): number {
    const R = c.net.R, v = c.f ? R.eB[c.e] : R.eA[c.e], L = (c.net.adj.get(v) ?? []).filter((e) => e !== c.e && !((R.eFlg[e] & F.ONEWAY) && R.eA[e] !== v)); if (!L.length) return -1;
    const w = L.map((e) => (R.eCls[e] <= R.eCls[c.e] ? 3 : 1) * (R.eCls[e] >= CLS.residential ? 0.5 : 1)); let r = Math.random() * w.reduce((a, b) => a + b, 0); for (let i = 0; i < L.length; i++) { r -= w[i]; if (r <= 0) return L[i]; } return L[0];
  }
  private spawn(E: number, N: number, h: number, first: boolean): void {
    const g = this.s.world.at(E, N); if (!g) return; const net = this.nets.get(g.R.rx + '_' + g.R.ry); if (!net?.list.length) return;
    for (let t = 0; t < 40; t++) {
      const e = net.list[Math.floor(Math.random() * net.list.length)], R = net.R, i = Math.floor((R.eOff[e] + R.eOff[e + 1]) / 2) * 3, dE = R.ox + R.ePts[i] - E, dN = R.oy + R.ePts[i + 1] - N, d = Math.hypot(dE, dN);
      if (d > 520 || d < (first ? 60 : 190) || net.len[e] < 12 || (!first && Math.sin(h) * dE + Math.cos(h) * dN < 0 && d < 260) || (R.eCls[e] >= CLS.residential && Math.random() < 0.6)) continue;
      const kind = Math.floor(Math.random() * 3), m = carModel(kind, CARS[kind], COL[Math.floor(Math.random() * COL.length)], false), f = (R.eFlg[e] & F.ONEWAY) !== 0 || Math.random() < 0.5;
      const c: Car = { m, kind, net, e, f, s: Math.random() * net.len[e], v: R.eSpd[e] / 3.6 * 0.7, off: 0, next: -2, wait: 0, x: 1e9, y: 1e9, z: -99, hd: 0, pitch: 0, vE: 0, vN: 0, hit: 0, brk: false }; c.off = R.eWid[e] / 4; this.pose(c); this.root.add(m.root); this.cars.push(c); return;
    }
  }
  update(dt: number, me: Vehicle, phase: number, night: number, OE: number, ON: number): void {
    const E = me.p[0], N = -me.p[2]; this.acc += dt;
    if (this.acc > 0.15) { this.acc = 0; for (const c of [...this.cars]) if (Math.hypot(c.x - E, c.y - N) > 640 || c.wait > 25) { this.root.remove(c.m.root); this.cars.splice(this.cars.indexOf(c), 1); } if (this.cars.length < this.target) this.spawn(E, N, me.heading, this.cars.length < this.target * 0.4); }
    const mh = me.heading, mv = me.speed;
    for (const c of this.cars) {
      const R = c.net.R, L = c.net.len[c.e]; if (c.next === -2) c.next = this.choose(c);
      let v0 = Math.min(R.eSpd[c.e] / 3.6 * (0.88 + 0.14 * ((c.kind * 7 + c.e) % 5) / 5), 36); if (R.eFlg[c.e] & F.ROUNDABOUT) v0 = Math.min(v0, 8);
      const rem = L - c.s, node = c.f ? R.eB[c.e] : R.eA[c.e];
      if (c.next >= 0) { // ralentit pour l'angle du prochain tronçon
        const P = R.ePts, a = (c.f ? R.eOff[c.e + 1] - 1 : R.eOff[c.e]) * 3, a0 = c.f ? a - 3 : a + 3, nf = R.eA[c.next] === node, b = (nf ? R.eOff[c.next] : R.eOff[c.next + 1] - 1) * 3, b1 = nf ? b + 3 : b - 3;
        const h0 = Math.atan2(P[a] - P[a0], P[a + 1] - P[a0 + 1]), h1 = Math.atan2(P[b1] - P[b], P[b1 + 1] - P[b + 1]), d = Math.abs(Math.atan2(Math.sin(h1 - h0), Math.cos(h1 - h0))), vt = d > 0.25 ? Math.max(3.5, 9 / d) : 40; v0 = Math.min(v0, Math.sqrt(vt * vt + 2 * 2.2 * Math.max(0, rem - 3)));
      } else v0 = Math.min(v0, Math.sqrt(2 * 2.2 * Math.max(0, rem - 4)));
      let gap = 1e9, lv = 0; const fx = Math.sin(c.hd), fy = Math.cos(c.hd);
      const see = (x: number, y: number, vx: number, vy: number, half: number) => { const dx = x - c.x, dy = y - c.y, lo = dx * fx + dy * fy, la = Math.abs(dx * fy - dy * fx); if (lo > 0 && lo < 70 && la < 1.7 + lo * 0.02) { const g = lo - half - CARS[c.kind].len / 2; if (g < gap) { gap = g; lv = Math.max(0, vx * fx + vy * fy); } } };
      see(E, N, Math.sin(mh) * mv, Math.cos(mh) * mv, 2.2); for (const o of this.cars) if (o !== c && Math.abs(o.x - c.x) + Math.abs(o.y - c.y) < 90) see(o.x, o.y, o.vE, o.vN, 2.2);
      if (c.net.sig.has(node) && rem < 60 && rem > 2) { const ax = Math.abs(fx) > 0.7 ? 1 : 0, p = (phase + (ax ? 20 : 0)) % 40; if (p >= 16 && rem - 9 < gap) { gap = Math.max(0.1, rem - 9); lv = 0; } }
      else if (R.eCls[c.e] > CLS.tertiary && rem < 26 && rem > 5 && c.next >= 0 && R.eCls[c.next] < R.eCls[c.e]) v0 = Math.min(v0, 3.5);
      const st = 2.2 + c.v * 1.25 + c.v * (c.v - lv) / 5.2, a = 2.1 * (1 - (c.v / Math.max(0.5, v0)) ** 4 - (gap < 1e8 ? (Math.max(0, st) / Math.max(0.4, gap)) ** 2 : 0));
      c.brk = a < -0.7; c.v = Math.max(0, c.v + Math.max(-8, a) * dt); if (c.hit > 0) { c.hit -= dt; c.v *= 0.9; } c.wait = c.v < 0.2 ? c.wait + dt : 0; c.s += c.v * dt;
      if (c.s >= L) { if (c.next < 0) { c.f = !c.f; c.s = 0; if (R.eFlg[c.e] & F.ONEWAY) c.wait = 99; } else { c.f = R.eA[c.next] === node; c.e = c.next; c.s = Math.min(c.s - L, c.net.len[c.e] * 0.9); } c.next = -2; }
      this.pose(c);
      const S = CARS[c.kind], r = c.m.root; r.position.set(c.x - OE, c.z + S.cgH, -(c.y - ON)); r.rotation.set(c.pitch, -c.hd, 0, 'YXZ');
      for (const w of c.m.wheels) (w.userData.spin as T.Object3D).rotation.x -= c.v / S.radius * dt; c.m.brakes.emissiveIntensity = c.brk || c.v < 0.3 ? 2.2 : night * 0.6; c.m.head.emissiveIntensity = night > 0.3 ? 3 : 0.3;
      if (Math.abs(c.x - E) + Math.abs(c.y - N) < 9 && Math.abs(c.z + S.cgH - me.p[1]) < 2) for (const o of [-1.25, 0, 1.25]) if (me.hitCylinder(c.x + fx * o, c.y + fy * o, 0.9, c.vE, c.vN)) c.hit = 1.5;
    }
  }
}
