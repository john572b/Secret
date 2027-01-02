// Circulation : voitures sur le réseau réel (conduite à droite, distances de sécurité) et tram articulé sur ses voies.
import * as THREE from 'three';
import { AUTOS, tirer, type Auto } from './autos.ts';
import type { Fleet } from './fleet.ts';
import type { Phys } from './phys.ts';
import { newContact } from './phys.ts';
type P2 = [number, number];
interface Edge { p: P2[]; s: number[]; L: number; a: string; b: string; one: boolean; w: number; n: number; v: number; name: string }
/** `hors` : sortie de sa voie par un choc ; `ep` : dessinée avec ses dégâts ; `noir` : phares cassés ; `ecart` : décalage à résorber en reprenant la route. */
export interface Car { hors?: boolean; ep?: boolean; noir?: boolean; ecart?: [number, number, number] | null; e: Edge; f: boolean; s: number; v: number; x: number; y: number; z: number; hd: number; pitch: number; a: Auto; k: number; col: number; roll: number; off: number; stop: number }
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
  cars: Car[] = []; /** Voitures garées poussées sur la chaussée : est, nord, demi-longueur. */ epaves: P3[] = []; couleurs: THREE.Color[][] = AUTOS.map((a) => a.paints.map((c) => new THREE.Color(c))); private net: Net; private ph: Phys; private pool: Edge[]; private px = 1e9; private py = 0; private c = newContact();
  constructor(net: Net, ph: Phys, n: number) { this.net = net; this.ph = ph; this.pool = net.edges.filter((e) => e.v >= 8 && e.L > 12); this.n = n; }
  private n: number;
  /** Rues où faire naître des voitures : seulement autour du joueur. */
  private focus(x: number, y: number): void { if (Math.hypot(x - this.px, y - this.py) < 60) return; this.px = x; this.py = y; const l = this.net.around(x, y, 330).filter((e) => e.v >= 8 && e.L > 12); if (l.length) this.pool = l; while (this.cars.length < this.n) { const k = this.cars.length; this.spawn(); if (this.cars.length === k) break; } }
  private lane(e: Edge): number { return e.one ? (e.n > 1 ? e.w * 0.25 : 0) : Math.max(1.4, Math.min(e.w * 0.25, 2.9)); }
  private spawn(): void { for (let t = 0; t < 30; t++) { const e = this.pool[(Math.random() * this.pool.length) | 0], f = e.one || Math.random() < 0.5, s = 3 + Math.random() * (e.L - 6), c: Car = { e, f, s, v: e.v * 0.6, x: 1e9, y: 0, z: 0, hd: 0, pitch: 0, ...modele(), roll: 0, off: this.lane(e), stop: 0 }; this.pose(c, 1); if (this.cars.some((o) => Math.hypot(o.x - c.x, o.y - c.y) < 9)) continue; this.cars.push(c); return; } }
  private pose(c: Car, dt: number): void {
    const sg = c.f ? 1 : -1, s = c.f ? c.s : c.e.L - c.s, q = this.net.at(c.e, s), ux = q[2] * sg, uy = q[3] * sg; const o = this.lane(c.e); c.off += (o - c.off) * Math.min(1, dt * 1.5); let x = q[0] + uy * c.off, y = q[1] - ux * c.off, h = Math.atan2(ux, uy); if (c.ecart) { const E = c.ecart, k = Math.exp(-c.v * dt / 6); for (let i = 0; i < 3; i++) E[i] *= k; x += E[0]; y += E[1]; h += E[2]; if (Math.hypot(...E) < 0.02) c.ecart = null; } const first = Math.hypot(x - c.x, y - c.y) > 12, k = first ? 1 : Math.min(1, dt * 7); c.x += (x - c.x) * k; c.y += (y - c.y) * k; let d = h - c.hd; d -= Math.round(d / 6.28318) * 6.28318; c.hd += d * (first ? 1 : Math.min(1, dt * (1 + c.v * 0.35)));
    const fx = Math.sin(c.hd), fy = Math.cos(c.hd), g = (a: number) => { this.ph.contact(c.x + fx * a, c.y + fy * a, first ? 200 : c.z + 1.5, this.c); return this.c.z; }, za = g(1.35), zb = g(-1.35), z = (za + zb) / 2; c.z += (z - c.z) * (first ? 1 : Math.min(1, dt * 12)); c.pitch += (Math.atan2(za - zb, 2.7) - c.pitch) * (first ? 1 : Math.min(1, dt * 9));
  }
  update(dt: number, me: { x: number; y: number; v: number }, tram: P3[], at: P2 = [me.x, me.y]): void {
    this.focus(at[0], at[1]); dt = Math.min(dt, 0.1); 
    for (const c of this.cars) {
      if (c.hors) continue; const fx = Math.sin(c.hd), fy = Math.cos(c.hd); let gap = 1e9; const see = (x: number, y: number, r: number) => { const dx = x - c.x, dy = y - c.y, l = dx * fx + dy * fy, w = Math.abs(dx * fy - dy * fx); if (l > 0 && l < 45 && w < 1.5 + l * 0.03) gap = Math.min(gap, l - r); };
      for (const o of this.cars) if (o !== c && Math.abs(o.x - c.x) + Math.abs(o.y - c.y) < 60) { const dh = Math.cos(o.hd - c.hd); if (dh > -0.6 || o.hors) see(o.x, o.y, (o.a.spec.len + c.a.spec.len) / 2 + 0.2); } see(me.x, me.y, 5.2); for (const o of this.epaves) see(o[0], o[1], o[2] + c.a.spec.len / 2 + 0.4); for (const t of tram) if (Math.abs(t[2] - c.z) < 4) see(t[0], t[1], 5);
      const want = c.e.v * (c.e.L - c.s < 14 && (this.net.adj.get(c.f ? c.e.b : c.e.a)?.length ?? 0) > 2 ? 0.55 : 1), sG = 2 + c.v * 1.2; const go = Math.min(4.2, 11 / c.a.t100); let acc = go * (1 - (c.v / Math.max(1, want)) ** 4); if (gap < 80) acc -= 1.8 * (sG / Math.max(0.4, gap)) ** 2; c.v = Math.max(0, c.v + Math.max(-7, Math.min(go, acc)) * dt); c.stop = c.v < 0.3 ? c.stop + dt : 0; c.s += c.v * dt; c.roll = (c.roll + c.v * dt / c.a.rr) % 6.283185;
      for (let g = 0; c.s >= c.e.L && g < 4; g++) { const n = c.f ? c.e.b : c.e.a, L = (this.net.adj.get(n) ?? []).filter((e) => e !== c.e && e.v >= 8 && !(e.one && e.a !== n)); if (!L.length) { c.s = 0; if (!c.e.one) c.f = !c.f; else c.stop = 99; break; } c.s -= c.e.L; const e = L[(Math.random() * L.length) | 0]; c.f = e.a === n; c.e = e; }
      const d = Math.hypot(c.x - at[0], c.y - at[1]); if (d > 330) { for (let t = 0; t < 12; t++) { const e = this.pool[(Math.random() * this.pool.length) | 0], s = Math.random() * e.L, p = this.net.at(e, s), D = Math.hypot(p[0] - at[0], p[1] - at[1]); if (D < 110 || D > 290 || this.cars.some((o) => o !== c && Math.hypot(o.x - p[0], o.y - p[1]) < 11)) continue; c.e = e; c.f = e.one || Math.random() < 0.5; c.s = c.f ? s : e.L - s; c.x = 1e9; c.stop = 0; c.v = e.v * 0.6; break; } } else if (c.stop > 14 && d > 60) { const e = this.pool[(Math.random() * this.pool.length) | 0]; const s = Math.random() * e.L, p = this.net.at(e, s); if (Math.hypot(p[0] - at[0], p[1] - at[1]) > 90) { c.e = e; c.f = true; c.s = s; c.x = 1e9; c.stop = 0; c.v = 5; } }
      this.pose(c, dt);
    }
  }
  teinte(c: Car): THREE.Color { return this.couleurs[c.k][c.col]; }
  modele(k: number): Auto { return AUTOS[k]; }
  /** Remplace une voiture par une neuve, loin du joueur. */
  relance(c: Car): void { c.x = 1e9; c.stop = 0; c.v = 0; c.off = this.lane(c.e); Object.assign(c, modele()); }
  /** Après un léger choc, la voiture rejoint sa voie en douceur. Faux si elle en est trop loin ou de travers. */
  reprend(c: Car): boolean {
    const n = this.net.near(c.x, c.y, 7); if (!n || n.e.v < 8) return false; const a = Math.cos(n.hd - c.hd); if (Math.abs(a) < 0.55 || n.e.one && a < 0) return false; const e = n.e; let S = 0, D = 1e9; for (let i = 1; i < e.p.length; i++) { const p = e.p[i - 1], q = e.p[i], dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy, t = Math.max(0, Math.min(1, ((c.x - p[0]) * dx + (c.y - p[1]) * dy) / (L || 1))), d = Math.hypot(p[0] + dx * t - c.x, p[1] + dy * t - c.y); if (d < D) { D = d; S = e.s[i - 1] + t * Math.sqrt(L); } }
    c.e = e; c.f = a > 0; c.s = c.f ? S : e.L - S; c.v = 0; c.stop = 0; c.off = this.lane(e); const q = this.net.at(e, S), g = c.f ? 1 : -1, ux = q[2] * g, uy = q[3] * g; let h = c.hd - Math.atan2(ux, uy); h -= Math.round(h / 6.283185) * 6.283185; c.ecart = [c.x - q[0] - uy * c.off, c.y - q[1] + ux * c.off, h]; return true;
  }
  /** Confie les voitures visibles à la réserve commune. */
  draw(F: Fleet, cam: THREE.Vector3): void { for (const c of this.cars) { if (c.ep) continue; const d = Math.hypot(c.x - cam.x, -c.y - cam.z); if (d < 500) F.add(c.k, F.colors[c.k][c.col], c.x, c.z, -c.y, c.hd, c.pitch, d, c.roll); } }
}
/** Modèle et teinte au hasard, dans les proportions de la rue. */
function modele(): { a: Auto; k: number; col: number } { const a = tirer(Math.random()); return { a, k: AUTOS.indexOf(a), col: (Math.random() * a.paints.length) | 0 }; }
/** Un point de la rame ou de la voie : est, nord, altitude. */
export type P3 = [number, number, number];
/** Panneaux au nom des arrêts, lisibles des deux côtés. */
export function stopSigns(S: [number, number, number, number, string][]): THREE.Mesh {
  const N = [...new Set(S.map((s) => s[4]))], W = 512, H = 104, C = 2, R = Math.max(1, Math.ceil(N.length / C)), c = document.createElement('canvas'); c.width = W * C; c.height = H * R; const x = c.getContext('2d')!;
  N.forEach((n, i) => { const a = (i % C) * W, b = Math.floor(i / C) * H; x.fillStyle = '#15181c'; x.fillRect(a, b, W, H); x.fillStyle = '#d8342b'; x.fillRect(a, b, 78, H); x.fillStyle = '#fff'; x.textBaseline = 'middle'; x.textAlign = 'center'; x.font = '700 54px Inter,system-ui,sans-serif'; x.fillText('T', a + 39, b + H / 2 + 3); x.textAlign = 'left'; let f = 46; do x.font = `600 ${f}px Inter,system-ui,sans-serif`; while (x.measureText(n).width > W - 108 && --f > 18); x.fillText(n, a + 94, b + H / 2 + 3); });
  const P: number[] = [], U: number[] = [], I: number[] = []; for (const [e, n, z, ang, name] of S) { const i = N.indexOf(name), u0 = (i % C) / C, v1 = 1 - Math.floor(i / C) / R; for (const f of [1, -1]) { const dx = Math.cos(ang) * f, dy = Math.sin(ang) * f, ox = dy * 0.078, oy = -dx * 0.078, k = P.length / 3; for (const [q, r] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(e + dx * 1.1 * q + ox, z + 0.23 * r, -(n + dy * 1.1 * q + oy)); U.push(u0 + (q + 1) / 2 / C, v1 - (1 - r) / 2 / R); } I.push(k, k + 1, k + 2, k, k + 2, k + 3); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t }));
}
