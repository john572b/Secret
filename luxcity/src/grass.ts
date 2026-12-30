// Herbe proche : touffes instanciées sur une grille mondiale, régénérées quand la caméra avance.
import * as THREE from 'three';
import { register } from './shade.ts';
import type { Phys } from './phys.ts';
export class Grass {
  mesh: THREE.Mesh; private g = new THREE.InstancedBufferGeometry(); private A: THREE.InstancedBufferAttribute; private B: THREE.InstancedBufferAttribute; private last = new THREE.Vector3(1e9, 0, 0); private ph: Phys; R: number; private uR = { value: 30 }; private max: number;
  constructor(ph: Phys, R: number, max = 16000) {
    this.ph = ph; this.R = R; this.max = max; const P: number[] = [], N: number[] = [], I: number[] = []; let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let b = 0; b < 11; b++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * 0.24, x = Math.cos(a) * r, z = Math.sin(a) * r, h = 0.55 + rnd() * 0.6, w = 0.007 + rnd() * 0.006, t = rnd() * 6.283, lx = Math.cos(t), lz = Math.sin(t), bend = 0.1 + rnd() * 0.35, n = P.length / 3; for (const [f, q] of [[0, 1], [0.55, 0.75], [1, 0]]) for (const e of q ? [-1, 1] : [0]) { P.push(x - lz * w * e * q + lx * bend * f * f * 0.3, h * f, z + lx * w * e * q + lz * bend * f * f * 0.3); N.push(lx * 0.35, 1, lz * 0.35); } I.push(n, n + 1, n + 3, n, n + 3, n + 2, n + 2, n + 3, n + 4); }
    this.g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); this.g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); this.g.setIndex(I); this.A = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.B = new THREE.InstancedBufferAttribute(new Float32Array(max * 2), 2); this.g.setAttribute('iA', this.A); this.g.setAttribute('iB', this.B); this.g.instanceCount = 0; this.uR.value = R;
    const m = register(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.8 }), 'grass', {
      vPars: 'attribute vec4 iA; attribute vec2 iB; uniform float uTime, uR; varying float vH; varying vec3 vC3;', wp: '#include <project_vertex>\nvWp = transformed; vGy = iA.y;',
      vMain: 'vec3 objectNormal = normalize(normal); float d = distance(iA.xz, cameraPosition.xz), k = iA.w * smoothstep(uR, uR * 0.6, d); float c = cos(iB.x), s = sin(iB.x); vec3 q = vec3(position.x * c - position.z * s, position.y * k, position.x * s + position.z * c); float wv = sin(uTime * 1.7 + iA.x * 0.7 + iA.z * 0.5) + 0.5 * sin(uTime * 3.1 + iA.x * 2.0); q.x += wv * 0.05 * q.y; vec3 P0 = iA.xyz + q; vH = position.y; vC3 = mix(vec3(0.038, 0.082, 0.016), vec3(0.088, 0.122, 0.032), iB.y * iB.y);',
      fPars: 'varying float vH; varying vec3 vC3;', color: 'diffuseColor.rgb = vC3 * (0.45 + 0.95 * vH); { vec4 gb = groundBake(vWp); bakedSun = mix(1.0, smoothstep(0.15, 0.85, gb.a), smoothstep(uFar * 0.72, uFar * 0.95, length(vViewPosition))); }', normal: 'normal = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz + normal * 0.25);', emissive: 'totalEmissiveRadiance += diffuseColor.rgb * uSunCol * vH * 0.05 * bakedSun * groundBake(vWp).a;',
    }, { uR: this.uR });
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true;
  }
  update(p: THREE.Vector3, ground: (x: number, z: number) => number): void {
    if (this.last.distanceToSquared(p) < 6) return; this.last.copy(p); const C = 0.42, R = this.R, i0 = Math.floor((p.x - R) / C), i1 = Math.ceil((p.x + R) / C), j0 = Math.floor((p.z - R) / C), j1 = Math.ceil((p.z + R) / C); let n = 0;
    if (Math.abs(p.y - ground(p.x, p.z)) < 45) for (let j = j0; j <= j1 && n < this.max; j++) for (let i = i0; i <= i1 && n < this.max; i++) { const h = Math.sin(i * 127.1 + j * 311.7) * 43758.5453, a = h - Math.floor(h), h2 = Math.sin(i * 269.5 + j * 183.3) * 24634.6345, b = h2 - Math.floor(h2), x = (i + a) * C, z = (j + b) * C, d2 = (x - p.x) ** 2 + (z - p.z) ** 2; if (d2 > R * R || (d2 > 200 && (i + j) & 1)) continue; const s = this.ph.surf(x, -z); if (s !== 4 && !(s === 5 && a < 0.3)) continue; this.A.setXYZW(n, x, ground(x, z) + (s === 4 ? 0.09 : 0), z, s === 4 ? 0.13 + 0.12 * b : 0.28 + 0.3 * b); this.B.setXY(n, a * 40, (a * 7) % 1); n++; }
    this.g.instanceCount = n; this.mesh.visible = n > 0; this.A.needsUpdate = this.B.needsUpdate = true;
  }
}
