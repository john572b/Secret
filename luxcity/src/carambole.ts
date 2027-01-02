// Carambolages : une voiture du trafic ou garée qui est touchée devient un vrai véhicule physique, avec les mêmes règles que celle du joueur.
// Aucun rendu ici, pour rester testable seul.
import type * as THREE from 'three';
import type { Auto } from './autos.ts';
import type { Chocs } from './chocs.ts';
import type { Place, Rue } from './garage.ts';
import type { Phys } from './phys.ts';
import type { Car, P3, Traffic } from './traffic.ts';
import { DT, Vehicle } from './vehicle.ts';

/** Une voiture sortie de sa routine. `roule` : peu abîmée, elle a repris sa route et suit de nouveau le trafic. */
export interface Bloc { v: Vehicle; a: Auto; col: THREE.Color; car: Car | null; rue: Rue | null; place: Place | null; roule: boolean; dort: boolean; calme: number; age: number; fum: number }
type Cible = { x: number; z: number; y: number; hd: number; a: Auto; v: number; car?: Car; rue?: Rue; place?: Place };
interface Boite { x: number; z: number; rx: number; rz: number; bx: number; bz: number; w: number; l: number }
const MAX = 14, LOIN = 230, FREIN = { throttle: 0, brake: 0.7, steer: 0, handbrake: false, reverse: false }, GARE = { ...FREIN, brake: 0.8, handbrake: true }, LIBRE = { ...FREIN, brake: 0 };
const boite = (x: number, z: number, hd: number, a: { len: number; width: number }): Boite => { const s = Math.sin(hd), c = Math.cos(hd); return { x, z, rx: c, rz: s, bx: -s, bz: c, w: a.width / 2 - 0.04, l: a.len / 2 - 0.06 }; };
const caisse = (v: Vehicle): Boite => boite(v.p[0], v.p[2], v.heading, v.spec);
export interface Croise { nx: number; nz: number; pen: number; x: number; z: number }
/** Deux rectangles orientés : axe de moindre recouvrement (normale de B vers A) et point de contact moyen, ou null. */
export function croise(A: Boite, B: Boite): Croise | null {
  const dx = A.x - B.x, dz = A.z - B.z; if (dx * dx + dz * dz > (A.l + B.l + 1.9) ** 2) return null; let pen = 1e9, nx = 0, nz = 0;
  for (const [x, z] of [[A.rx, A.rz], [A.bx, A.bz], [B.rx, B.rz], [B.bx, B.bz]]) { const e = (q: Boite) => q.w * Math.abs(q.rx * x + q.rz * z) + q.l * Math.abs(q.bx * x + q.bz * z), d = dx * x + dz * z, o = e(A) + e(B) - Math.abs(d); if (o <= 0) return null; if (o < pen - 1e-4) { pen = o; const s = d < 0 ? -1 : 1; nx = x * s; nz = z * s; } }
  let X = 0, Z = 0, n = 0; for (const [P, Q] of [[A, B], [B, A]]) for (let i = 0; i < 4; i++) { const u = i & 1 ? P.w : -P.w, t = i & 2 ? P.l : -P.l, x = P.x + P.rx * u + P.bx * t, z = P.z + P.rz * u + P.bz * t, a = x - Q.x, b = z - Q.z; if (Math.abs(a * Q.rx + b * Q.rz) <= Q.w + 0.01 && Math.abs(a * Q.bx + b * Q.bz) <= Q.l + 0.01) { X += x; Z += z; n++; } }
  return n ? { nx, nz, pen, x: X / n, z: Z / n } : { nx, nz, pen, x: (A.x + B.x) / 2, z: (A.z + B.z) / 2 };
}
/** Choc entre deux véhicules libres : quantité de mouvement conservée, gravité partagée selon les masses. Rend la vitesse de rapprochement. */
export function heurte(A: Vehicle, B: Vehicle): number {
  if (Math.abs(A.p[1] - A.spec.cgH - B.p[1] + B.spec.cgH) > 1.5) return 0; const c = croise(caisse(A), caisse(B)); if (!c) return 0;
  const { nx, nz } = c, ma = A.spec.mass, mb = B.spec.mass, M = ma + mb, k = Math.min(0.2, c.pen * 0.5); A.p[0] += nx * k * mb / M; A.p[2] += nz * k * mb / M; B.p[0] -= nx * k * ma / M; B.p[2] -= nz * k * ma / M;
  const ax = c.x - A.p[0], az = c.z - A.p[2], bx = c.x - B.p[0], bz = c.z - B.p[2], ux = A.v[0] + A.w[1] * az - B.v[0] - B.w[1] * bz, uz = A.v[2] - A.w[1] * ax - B.v[2] + B.w[1] * bx, vn = ux * nx + uz * nz; if (vn >= 0) return 0;
  const ca = az * nx - ax * nz, cb = bz * nx - bx * nz, im = 1 / ma + 1 / mb, J = -(1 + (vn < -1 ? 0.14 : 0)) * vn / (im + ca * ca / A.I[1] + cb * cb / B.I[1]);
  const tx = -nz, tz = nx, vt = ux * tx + uz * tz, ta = az * tx - ax * tz, tb = bz * tx - bx * tz, Jt = -Math.sign(vt) * Math.min(0.35 * J, Math.abs(vt) / (im + ta * ta / A.I[1] + tb * tb / B.I[1])), jx = nx * J + tx * Jt, jz = nz * J + tz * Jt;
  A.v[0] += jx / ma; A.v[2] += jz / ma; A.w[1] += (az * jx - ax * jz) / A.I[1]; B.v[0] -= jx / mb; B.v[2] -= jz / mb; B.w[1] -= (bz * jx - bx * jz) / B.I[1];
  const ga = -vn * 1.5 * mb / M, gb = -vn * 1.5 * ma / M; A.impact(c.x, 0.55, c.z, nx, nz, ga, 0.85); B.impact(c.x, 0.55, c.z, -nx, -nz, gb, 0.85); A.crash = Math.max(A.crash, ga); B.crash = Math.max(B.crash, gb); return -vn;
}
export const pire = (v: Vehicle): number => Math.max(v.degats.av, v.degats.ar, v.degats.g, v.degats.d);

export class Carambole {
  blocs: Bloc[] = []; /** Voitures retirées depuis la dernière image, pour que le rendu libère leur modèle. */ partis: Bloc[] = []; private ph: Phys; private T: Traffic; private rues: Rue[]; private places: Place[]; private CH: Chocs | null; private pres: Cible[] = []; private libres = new Set<Rue>(); private g = new Map<number, Rue[]>();
  constructor(ph: Phys, T: Traffic, rues: Rue[], places: Place[], CH: Chocs | null) { this.ph = ph; this.T = T; this.rues = rues; this.places = places; this.CH = CH; for (const r of this.rues) { const k = this.key(r.E, r.N), l = this.g.get(k); if (l) l.push(r); else this.g.set(k, [r]); } }
  private key(x: number, y: number): number { return Math.floor((x + 9000) / 20) * 4096 + Math.floor((y + 9000) / 20); }
  /** Une voiture touchée quitte sa routine, avec la vitesse qu'elle avait. */
  private eveille(c: Cible): Bloc {
    let b = this.blocs.find((q) => q.car !== null && q.car === c.car); if (!b) { if (this.blocs.length >= MAX) this.evince(c.x, c.z); b = { v: new Vehicle(this.ph, c.a.spec), a: c.a, col: c.car ? this.T.teinte(c.car) : c.rue ? this.T.couleurs[c.rue.k][c.rue.col] : c.place!.col, car: c.car ?? null, rue: c.rue ?? null, place: c.place ?? null, roule: false, dort: false, calme: 0, age: 0, fum: 0 }; this.blocs.push(b); }
    const v = b.v; v.place(c.x, -c.z, c.y + 0.5, c.hd); v.v = [Math.sin(c.hd) * c.v, 0, -Math.cos(c.hd) * c.v]; for (const w of v.wheels) w.spin = c.v / v.spec.radius; b.roule = b.dort = false; b.calme = b.age = 0; if (c.car) { c.car.hors = c.car.ep = true; c.car.ecart = null; } if (c.rue) { c.rue.hors = true; this.ph.garee(c.rue.o, false); } if (c.place) c.place.hors = true; return b;
  }
  private evince(x: number, z: number): void { let k = 0, D = -1; this.blocs.forEach((b, i) => { const d = Math.hypot(b.v.p[0] - x, b.v.p[2] - z) + (b.dort ? 500 : 0); if (d > D) { D = d; k = i; } }); this.rend(k); }
  /** Remet une voiture à neuf, à sa place d'origine ou ailleurs dans le trafic. */
  private rend(i: number): void { const b = this.blocs[i]; this.blocs.splice(i, 1); this.partis.push(b); if (b.car) { b.car.hors = b.car.ep = b.car.noir = false; b.car.ecart = null; this.T.relance(b.car); } if (b.rue) { b.rue.hors = false; if (!this.libres.has(b.rue)) this.ph.garee(b.rue.o, true); } if (b.place) b.place.hors = false; }
  range(): void { while (this.blocs.length) this.rend(this.blocs.length - 1); }
  /** Une fois par image, avant les pas de calcul : voisines à surveiller, épaves oubliées, départs. */
  image(dt: number, me: Vehicle): void {
    const M = [me, ...this.blocs.filter((b) => !b.dort && !b.roule).map((b) => b.v)], pr = (x: number, z: number, R: number) => M.some((m) => Math.abs(m.p[0] - x) < R && Math.abs(m.p[2] - z) < R); this.pres = [];
    for (const c of this.T.cars) if (!c.hors && (pr(c.x, -c.y, 16) || this.blocs.some((b) => !b.roule && Math.abs(b.v.p[0] - c.x) < 8 && Math.abs(b.v.p[2] + c.y) < 8))) this.pres.push({ x: c.x, z: -c.y, y: c.z, hd: c.hd, a: c.a, v: c.v, car: c });
    for (const p of this.places) if (!p.hors && pr(p.E, -p.N, 16)) this.pres.push({ x: p.E, z: -p.N, y: p.z, hd: p.hd, a: p.a, v: 0, place: p });
    const S = new Set<Rue>(); for (const m of M) for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const r of this.g.get(this.key(m.p[0] + i * 20, -m.p[2] + j * 20)) ?? []) S.add(r);
    for (const r of this.libres) if (!S.has(r)) { this.libres.delete(r); if (!r.hors) this.ph.garee(r.o, true); } for (const r of S) { if (!this.libres.has(r)) { this.libres.add(r); this.ph.garee(r.o, false); } if (!r.hors) this.pres.push({ x: r.E, z: -r.N, y: r.z, hd: r.hd, a: this.T.modele(r.k), v: 0, rue: r }); }
    for (const c of this.pres) if (c.car && c.v > 0.5) for (const b of this.blocs) if (!b.roule && b.car !== c.car && Math.abs(b.v.p[1] - b.v.spec.cgH - c.y) < 1.5 && croise(caisse(b.v), boite(c.x, c.z, c.hd, c.a.spec))) { this.eveille(c); b.dort = false; b.calme = 0; break; }
    for (let i = this.blocs.length - 1; i >= 0; i--) {
      const b = this.blocs[i], v = b.v, c = b.car; b.age += dt; if (Math.hypot(v.p[0] - me.p[0], v.p[2] - me.p[2]) > LOIN || v.lost) { this.rend(i); continue; }
      if (c && !b.roule) { c.noir = v.degats.av > 0.2; c.x = v.p[0]; c.y = -v.p[2]; c.z = v.p[1] - v.spec.cgH; c.hd = v.heading; c.v = Math.max(0, v.speed); if (b.calme > 2.5 && pire(v) < 0.25 && v.degats.moteur < 0.2 && v.rot(0, 1, 0)[1] > 0.95 && Math.hypot(v.p[0] - me.p[0], v.p[2] - me.p[2]) > 3 && this.T.reprend(c)) { b.roule = true; c.hors = false; if (pire(v) < 0.005 && !b.v.impacts.length && b.age > 0) { c.ep = false; this.blocs.splice(i, 1); this.partis.push(b); } } }
      else if (c) { const h = -c.hd / 2, p = c.pitch / 2, sy = Math.sin(h), cy = Math.cos(h), sp = Math.sin(p), cp = Math.cos(p); v.p = [c.x, c.z + v.spec.cgH, -c.y]; v.q = [cy * sp, sy * cp, -sy * sp, cy * cp]; v.v = [Math.sin(c.hd) * c.v, 0, -Math.cos(c.hd) * c.v]; v.w = [0, 0, 0]; v.braking = false; for (const w of v.wheels) { w.angle = c.roll; w.steer = 0; } }
    }
    this.T.epaves = this.blocs.filter((b) => !b.car).map((b) => [b.v.p[0], -b.v.p[2], b.v.spec.len / 2]);
  }
  /** Points que les trams doivent éviter. */
  get obstacles(): P3[] { return this.blocs.filter((b) => !b.roule).map((b) => [b.v.p[0], -b.v.p[2], b.v.p[1]]); }
  /** Un pas de calcul, juste après celui du joueur. */
  pas(me: Vehicle, rames: P3[][] = []): void {
    const A: Vehicle[] = [me]; for (const b of this.blocs) if (!b.dort && !b.roule) A.push(b.v);
    for (let k = this.pres.length - 1; k >= 0; k--) { const c = this.pres[k], q = boite(c.x, c.z, c.hd, c.a.spec); if (A.some((v) => Math.abs(v.p[1] - v.spec.cgH - c.y) < 1.5 && croise(caisse(v), q))) { A.push(this.eveille(c).v); this.pres.splice(k, 1); } }
    const L = this.blocs.filter((b) => !b.roule); for (let i = 0; i < L.length; i++) { const b = L[i]; if (heurte(me, b.v) > 0.15) { b.dort = false; b.calme = 0; } for (let j = i + 1; j < L.length; j++) { const o = L[j]; if (b.dort && o.dort) continue; if (heurte(b.v, o.v) > 0.15) { b.dort = o.dort = false; b.calme = o.calme = 0; } } }
    for (const b of L) {
      if (b.dort) continue; const v = b.v; v.step(b.car ? b.age < 0.25 ? LIBRE : FREIN : GARE); this.CH?.voiture(v);
      for (const t of rames) for (let i = 0; i + 1 < t.length; i++) if (Math.abs(t[i][2] - v.p[1]) < 4) for (let k = 0; k < 4; k++) { const x = t[i][0] + (t[i + 1][0] - t[i][0]) * k / 4, y = t[i][1] + (t[i + 1][1] - t[i][1]) * k / 4; if (Math.abs(x - v.p[0]) + Math.abs(y + v.p[2]) < 6) v.hitCylinder(x, y, 1.33); }
      if (Math.hypot(...v.v) < 0.22 && Math.hypot(...v.w) < 0.15) { b.calme += DT; if (b.calme > 0.7 && !b.car || b.calme > 4) { b.dort = true; v.v = [0, 0, 0]; v.w = [0, 0, 0]; } } else b.calme = 0;
    }
  }
}
