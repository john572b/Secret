// Voitures garées : celles des rues, et la rangée du parking du Stade de Luxembourg où chaque modèle attend d'être pris.
import * as THREE from 'three';
import { AUTOS, MINI, tirer, type Auto } from './autos.ts';
import type { Fleet } from './fleet.ts';

/** Deux rangées face à face du parking de surface, à l'est du stade (emprise OpenStreetMap) : première place (est, nord), pas, cap. */
const HD = 0.131, PAS: [number, number] = [2.487, -0.326], RANGS: [number, number, number, string[]][] = [
  [-1029.4, -3677.85, HD, ['turbo', 'gt3rs', 'amggt', 's63', 'rs6', 'rsq8', 'm5', 'm4']], [-1027.8, -3666.5, HD + Math.PI, ['revuelto', 'f296', 'urus', 'g63', 'p1', 'valk', 'chiron', 'jesko']]];
/** Entrée de l'allée, voiture tournée vers les rangées. */
export const ALLEE: [number, number, number] = [-1035.5, -3671, 97.5];
export interface Place { a: Auto; k: number; col: THREE.Color; E: number; N: number; z: number; hd: number; /** Déplacée ou abîmée, suivie par carambole.ts. */ hors?: boolean }
/** `o` : rang dans le tableau du mobilier. */
export interface Rue { o: number; hors?: boolean; k: number; col: number; E: number; N: number; z: number; hd: number }

export class Garage {
  places: Place[] = []; rue: Rue[] = []; private vues: Rue[] = []; private last = new THREE.Vector3(1e9, 0, 0); private mini: THREE.Group | null = null;
  /** Retire du mobilier les voitures ordinaires de ces rangées ; à appeler avant de créer collisions et mobilier. */
  static libere(P: Float32Array): void { for (const [E, N, h] of RANGS) for (let i = 0; i < P.length; i += 7) if (P[i] === 8) { const dx = P[i + 1] - E, dy = P[i + 2] - N, s = dx * Math.cos(HD) - dy * Math.sin(HD), t = dx * Math.sin(HD) + dy * Math.cos(HD), back = h === HD ? -t : t; if (s > -9 && s < 24 && back > -3.4 && back < 3.4) P[i] = -8; } }
  constructor(P: Float32Array, ground: (E: number, N: number) => number, F: Fleet) {
    for (const [E, N, hd, L] of RANGS) L.forEach((id, i) => { const k = AUTOS.findIndex((a) => a.id === id), e = E + PAS[0] * i, n = N + PAS[1] * i; this.places.push({ a: AUTOS[k], k, col: F.colors[k][0], E: e, N: n, z: ground(e, n), hd }); });
    for (let i = 0; i < P.length; i += 7) if (P[i] === 8) { const r = P[i + 6], a = tirer(r * 71.3 % 1, false), k = AUTOS.indexOf(a); this.rue.push({ o: i, k, col: (r * 977.7 % 1 * a.paints.length) | 0, E: P[i + 1], N: P[i + 2], z: P[i + 3], hd: -Math.PI / 2 - P[i + 4] }); }
  }
  /** Modèle de la MINI, montré quand elle occupe une place. */
  setMini(g: THREE.Group): void { this.mini = g; g.visible = false; }
  draw(F: Fleet, cam: THREE.Vector3): void {
    if (this.last.distanceToSquared(cam) > 16) { this.last.copy(cam); this.vues = this.rue.filter((c) => Math.abs(c.E - cam.x) < 330 && Math.abs(-c.N - cam.z) < 330); }
    for (const c of this.vues) { if (c.hors) continue; const d = Math.hypot(c.E - cam.x, -c.N - cam.z); if (d < 320) F.add(c.k, F.colors[c.k][c.col], c.E, c.z, -c.N, c.hd, 0, d); }
    let m: Place | null = null; for (const c of this.places) { if (c.hors) continue; const d = Math.hypot(c.E - cam.x, -c.N - cam.z); if (c.k < 0) m = c; else if (d < 400) F.add(c.k, c.col, c.E, c.z, -c.N, c.hd, 0, d); }
    if (this.mini) { this.mini.visible = !!m; if (m) { this.mini.position.set(m.E, m.z, -m.N); this.mini.rotation.y = -m.hd; } }
  }
  /** Place la plus proche d'un point, à moins de 5,5 m. */
  pres(E: number, N: number): Place | null { let b: Place | null = null, D = 5.5; for (const c of this.places) { const d = Math.hypot(c.E - E, c.N - N); if (d < D && !c.hors) { D = d; b = c; } } return b; }
  /** Échange : la place garde l'ancienne voiture du joueur. */
  prend(p: Place, a: Auto, col: THREE.Color): void { p.a = a; p.k = a === MINI ? -1 : AUTOS.indexOf(a); p.col = col; }
}
