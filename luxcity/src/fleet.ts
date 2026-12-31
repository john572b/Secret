// Voitures de prestige en nombre : une seule réserve d'instances par modèle, partagée par la circulation, les files garées et le parking du stade.
import * as THREE from 'three';
import { AUTOS, type Auto } from './autos.ts';
import { getBin, BASE } from './world.ts';
import { coarse, decodeKit, type KitIndex } from './plants.ts';

type Geo = THREE.BufferGeometry;
export interface Kit { body: Geo; glass: Geo; wheel: Geo; cab: Geo }
const _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _m = new THREE.Matrix4(), _w = new THREE.Matrix4(), _l = new THREE.Matrix4(), _v = new THREE.Vector3(), _1 = new THREE.Vector3(1, 1, 1);
/** Même géométrie, tampons partagés, avec une teinte par exemplaire. */
function tinted(g: Geo, n: number): Geo { const h = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) h.setAttribute(k, a); h.setIndex(g.index); h.boundingSphere = g.boundingSphere; h.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); return h; }
interface Lot { n: number; m: THREE.InstancedMesh | null }

export class Fleet {
  group = new THREE.Group(); /** Distance du modèle détaillé, selon la qualité. */ near = 30; kits = new Map<string, Kit>(); colors = AUTOS.map((a) => a.paints.map((c) => new THREE.Color(c)));
  private far: Geo[]; private low: Geo[]; private lots: Lot[][]; private mat: THREE.Material; private shade = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }); private ex = 0; private ey = 0; private fx = 0; private fy = 0; private wait = new Map<string, Promise<Kit>>();
  /** `k` : modèles lointains, déjà chargés avec le reste du mobilier. */
  constructor(k: Record<string, Geo>, mat: THREE.Material) { this.mat = mat; this.far = AUTOS.map((a) => k[`${a.id}_far`]); this.low = this.far.map((g) => coarse(g, 0.22)); this.lots = AUTOS.map(() => Array.from({ length: 6 }, () => ({ n: 0, m: null }))); }
  /** Modèle détaillé, chargé à la demande puis gardé. */
  load(id: string): Promise<Kit> { let p = this.wait.get(id); if (!p) { p = Promise.all([getBin(`${BASE}auto_${id}.bin`), fetch(`${BASE}autos.json`).then((r) => r.json())]).then(([b, j]) => { const k = decodeKit(new Uint8Array(b), (j as Record<string, KitIndex>)[id]) as unknown as Kit; this.kits.set(id, k); return k; }); p.catch(() => this.wait.delete(id)); this.wait.set(id, p); } return p; }
  /** Charge tous les modèles l'un après l'autre, les plus courants d'abord. */
  async loadAll(): Promise<void> { for (const a of [...AUTOS].sort((x, y) => y.w - x.w)) await this.load(a.id).catch(() => null); }
  private put(i: number, k: number, g: Geo, M: THREE.Matrix4, c: THREE.Color): void {
    const L = this.lots[i][k]; if (!L.m || L.n >= L.m.instanceMatrix.count) { const n = L.m ? L.m.instanceMatrix.count * 2 : k === 2 ? 16 : 4, o = L.m, m = new THREE.InstancedMesh(tinted(g, n), k === 5 ? this.shade : this.mat, n); m.castShadow = k > 2; m.receiveShadow = k < 5; m.frustumCulled = false; if (o) { (m.instanceMatrix.array as Float32Array).set(o.instanceMatrix.array); (m.geometry.attributes.iCol.array as Float32Array).set(o.geometry.attributes.iCol.array); this.group.remove(o); o.dispose(); } L.m = m; this.group.add(m); }
    L.m.setMatrixAt(L.n, M); (L.m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(L.n++, c.r, c.g, c.b, 1);
  }
  /** Début d'image. Les voitures loin derrière la caméra sont ignorées. */
  begin(cam?: THREE.Camera): void { if (cam) { const e = cam.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1; this.ex = e[12]; this.ey = e[14]; this.fx = -e[8] / l; this.fy = -e[10] / l; } for (const l of this.lots) for (const L of l) L.n = 0; }
  /** Ajoute une voiture : modèle, teinte, est, altitude du sol, −nord, cap, assiette, distance à la caméra, angle des roues et braquage. */
  add(i: number, col: THREE.Color, x: number, y: number, z: number, hd: number, pitch: number, d: number, spin = 0, steer = 0): void {
    if ((x - this.ex) * this.fx + (z - this.ey) * this.fy < -25) return;
    _e.set(pitch, -hd, 0); _q.setFromEuler(_e); _m.compose(_v.set(x, y, z), _q, _1); const a: Auto = AUTOS[i], K = d < this.near ? this.kits.get(a.id) : undefined;
    if (!K) { const lo = d > 75; this.put(i, lo ? 4 : 3, lo ? this.low[i] : this.far[i], _m, col); return; }
    this.put(i, 0, K.body, _m, col); this.put(i, 1, K.glass, _m, col); this.put(i, 5, this.far[i], _m, col);
    for (let k = 0; k < 4; k++) { const f = k < 2, s = k & 1 ? 1 : -1, R = f ? a.rf : a.rr; this.wheel(_l, a, f, s, spin, f ? steer : 0); _l.setPosition(s * (f ? a.tf : a.tr) / 2, R, (f ? -1 : 1) * a.spec.wheelbase / 2); this.put(i, 2, K.wheel, _w.multiplyMatrices(_m, _l), col); }
  }
  /** Orientation et taille d'une roue : le modèle est celui de l'arrière droit. */
  wheel(o: THREE.Matrix4, a: Auto, front: boolean, side: number, spin: number, steer: number): THREE.Matrix4 { const s = front ? a.rf / a.rr : 1; _e.set(-spin, -steer, 0); _q.setFromEuler(_e); return o.compose(_v.set(0, 0, 0), _q, _1).multiply(_w.makeRotationY(side < 0 ? Math.PI : 0)).scale(_v.set(1, s, s)); }
  end(): void { for (const l of this.lots) for (const L of l) if (L.m) { L.m.count = L.n; L.m.visible = L.n > 0; if (L.n) { L.m.instanceMatrix.needsUpdate = true; (L.m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; } } }
}
