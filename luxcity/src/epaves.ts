// Rendu des voitures accidentées : une réserve de caisses déformables, chacune avec ses propres traces de choc.
import * as THREE from 'three';
import { MINI, type Auto } from './autos.ts';
import type { Bloc } from './carambole.ts';
import { Tole } from './degats.ts';
import type { Fleet } from './fleet.ts';
import { kitMaterial } from './shade.ts';
import { SAG } from './vehicle.ts';

type Geo = THREE.BufferGeometry;
interface Loge { b: Bloc | null; g: THREE.Group; T: Tole; paint: THREE.MeshPhysicalMaterial; vitre: THREE.MeshPhysicalMaterial; pres: THREE.Object3D[]; loin: THREE.Mesh | null; roues: THREE.Group[] }
const q1 = new THREE.Vector4();
export class Epaves {
  group = new THREE.Group(); private L: Loge[] = []; private F: Fleet; private k: Record<string, Geo>; private shade = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }); private t = 0;
  constructor(F: Fleet, k: Record<string, Geo>, n = 14) {
    this.F = F; this.k = k; for (let i = 0; i < n; i++) { const g = new THREE.Group(), T = new Tole(), paint = kitMaterial(true), vitre = kitMaterial(true); for (const m of [paint, vitre]) m.userData.u.uHit.value = T.hits; vitre.userData.u.uVit.value = 1; g.visible = false; this.group.add(g); this.L.push({ b: null, g, T, paint, vitre, pres: [], loin: null, roues: [] }); }
  }
  /** Libère les modèles des voitures retirées. */
  libere(P: Bloc[]): void { for (const b of P) { const l = this.L.find((x) => x.b === b); if (l) { l.b = null; l.g.clear(); l.g.visible = false; l.T.vide(); l.pres = []; l.roues = []; l.loin = null; } } P.length = 0; }
  private loge(b: Bloc): Loge | null { let l = this.L.find((x) => x.b === b); if (l) return l; l = this.L.find((x) => !x.b); if (!l) return null; l.b = b; this.habille(l, b.a, b.col); return l; }
  private habille(l: Loge, a: Auto, c: THREE.Color): void {
    const k = this.k, y = -a.spec.cgH, mini = a === MINI, K = mini ? { body: k.car_body, glass: k.car_glass, wheel: k.car_wheel } : this.F.kits.get(a.id), far = mini ? k.car_shade : k[`${a.id}_far`], s = mini ? -1 : 1, rot = new THREE.Matrix4();
    const add = (g: Geo, m: THREE.Material) => { const q = new THREE.Mesh(g, m); q.position.y = y; q.rotation.y = mini ? Math.PI : 0; l.g.add(q); l.T.attach(q, s); return q; }; for (const m of [l.paint, l.vitre]) (m.userData.u.uPaint.value as THREE.Vector4).copy(q1.set(c.r, c.g, c.b, 1));
    l.loin = add(far, this.shade); l.loin.castShadow = true; l.pres = []; l.roues = []; l.T.roues(a.spec.wheelbase, a.tf, a.tr); if (!K) return; const body = add(K.body, l.paint), glass = add(K.glass, l.vitre); body.receiveShadow = true; l.pres.push(body, glass);
    for (let i = 0; i < 4; i++) { const g = new THREE.Group(), side = i & 1 ? 1 : -1, m = new THREE.Mesh(K.wheel, l.paint); if (mini) m.rotation.y = side < 0 ? Math.PI : 0; else { m.matrixAutoUpdate = false; m.matrix.copy(this.F.wheel(rot, a, i < 2, side, 0, 0)); } m.castShadow = m.receiveShadow = true; g.add(m); l.g.add(g); l.roues.push(g); l.pres.push(g); }
  }
  /** Froisse la tôle sous les chocs les plus forts de l'image. */
  frappe(b: Bloc): void { const l = this.loge(b); if (l) for (const i of b.v.impacts.sort((x, y) => y.v - x.v).slice(0, 2)) l.T.frappe(i); }
  draw(B: Bloc[], cam: THREE.Vector3, dt: number): void {
    this.t += dt; for (const b of B) {
      const l = this.loge(b); if (!l) continue; const v = b.v, a = b.a, d = Math.hypot(v.p[0] - cam.x, v.p[2] - cam.z), near = l.pres.length > 0 && (a === MINI || d < this.F.near + 22), loin = l.loin!; l.g.visible = d < 420; if (!l.g.visible) continue; l.g.position.set(v.p[0], v.p[1], v.p[2]); l.g.quaternion.set(v.q[0], v.q[1], v.q[2], v.q[3]);
      for (const o of l.pres) o.visible = near; loin.material = near ? this.shade : l.paint; loin.receiveShadow = !near;
      if (near) v.wheels.forEach((w, i) => { const f = i < 2, r = l.T.recul[i]; l.roues[i].position.set((w.sx < 0 ? -1 : 1) * (f ? a.tf : a.tr) / 2 + r[0], -a.spec.cgH + (f ? a.rf : a.rr) + (b.roule ? 0 : (w.ground ? w.comp : 0.02) - SAG), w.sz + r[2]); l.roues[i].rotation.set(-w.angle, -w.steer, 0, 'YXZ'); });
      const det = !!b.car && !b.roule && b.age > 1.5; l.paint.userData.u.uBrk.value = b.car ? det ? (this.t % 0.8 < 0.4 ? 7 : 0.2) : v.braking ? 7 : 0.7 : 0.2;       // voiture du trafic immobilisée : feux qui clignotent
    }
  }
}
