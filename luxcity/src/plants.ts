// Arbres : modèles 3D près du joueur, vignettes orientées au loin ; objets instanciés du mobilier.
import * as THREE from 'three';
import { G, kitMaterial, register } from './shade.ts';
import { BASE, getBin, loadTex, unplane } from './world.ts';

const TINT = [[0.86, 1.02, 0.58], [0.98, 1.08, 0.56], [1.04, 0.98, 0.50], [0.82, 1.02, 0.62], [0.72, 0.92, 0.76]];
const LEAF = `{ float bark = step(vBk, 0.5); if (bark > 0.5) { diffuseColor = vec4(vec3(0.105, 0.085, 0.066) * (0.6 + 0.8 * fbm(vec2(vWp.x + vWp.z, vWp.y * 0.35) * 9.0)), 1.0); } else { diffuseColor.rgb *= vTn; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))) * vec3(1.05, 1.0, 0.75), 0.38 * uNight); } vec4 gb = groundBake(vWp); bakedSun = mix(1.0, max(smoothstep(0.15, 0.85, gb.a), smoothstep(5.0, 14.0, vWp.y - vGy)), smoothstep(uFar * 0.72, uFar * 0.95, length(vViewPosition))); vLeaf = 1.0 - bark; }`;
const SSS = '{ vec3 sv = normalize((viewMatrix * vec4(uSunV, 0.0)).xyz), vv = normalize(vViewPosition); float tr = pow(clamp(dot(-vv, sv) * 0.5 + 0.5, 0.0, 1.0), 3.0) * 0.55 + 0.10; totalEmissiveRadiance += vLeaf * diffuseColor.rgb * vec3(1.0, 1.25, 0.35) * uSunCol * tr * 0.10 * bakedSun * smoothstep(0.0, 9.0, vWp.y - vGy); }';
interface Rec { ratio: number; cy: number; lod: { n: number; i: number; nb: number; p: number; nr: number; u: number; x: number }[] }
const _f = new THREE.Vector3(), _seen = new WeakMap<object, number>();
/** Cône horizontal de la caméra, élargi ; renvoie [dx, dz, cosinus limite]. */
function cone(cam: THREE.PerspectiveCamera): [number, number, number] { cam.getWorldDirection(_f); const l = Math.hypot(_f.x, _f.z); if (l < 0.35) return [0, 0, -2]; const h = Math.atan(Math.tan(cam.fov * Math.PI / 360) * cam.aspect) + 0.42; return [_f.x / l, _f.z / l, h > 3 ? -2 : Math.cos(h)]; }
function turned(o: object, c: [number, number, number]): boolean { const a = Math.atan2(c[0], c[1]), b = _seen.get(o); if (b !== undefined && Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))) < 0.16) return false; _seen.set(o, a); return true; }
export class Trees {
  group = new THREE.Group(); lod: THREE.InstancedMesh[][] = []; shad: THREE.InstancedMesh[] = []; bill!: THREE.InstancedBufferGeometry; last = new THREE.Vector3(1e9, 0, 0); recs!: Rec[]; near = 30; mid = 85; private T!: Float32Array; private bI!: THREE.InstancedBufferAttribute; private bJ!: THREE.InstancedBufferAttribute;
  async init(near: Float32Array, woods: Float32Array): Promise<void> {
    const T = new Float32Array(near.length + woods.length); T.set(near); T.set(woods, near.length); this.T = T; const [b, j, leaf, tc, tn] = await Promise.all([getBin(BASE + 'tree.bin'), fetch(BASE + 'tree.json').then((r) => r.json()), loadTex(BASE + 'leaf.webp', true), loadTex(BASE + 'treec.webp', true), loadTex(BASE + 'treen.webp')]); this.recs = j; leaf.anisotropy = 4;
    const mat = register(new THREE.MeshStandardMaterial({ map: leaf, alphaTest: 0.42, side: THREE.DoubleSide, roughness: 0.72 }), 'leaf', {
      vPars: 'attribute vec4 nl; attribute vec3 iT; varying float vBk; varying vec3 vTn; uniform float uTime;', vMain: 'vec3 objectNormal = nl.xyz; vec3 P0 = position; vBk = nl.w; vTn = iT; { vec3 o = instanceMatrix[3].xyz; float a = length(position.xz) * nl.w; P0.x += sin(uTime * 1.3 + o.x + position.y * 5.0) * 0.012 * a; P0.z += cos(uTime * 1.1 + o.z + position.x * 6.0) * 0.012 * a; }',
      fPars: 'varying float vBk; varying vec3 vTn; float vLeaf = 0.0; uniform vec3 uSunV;', color: LEAF, normal: 'normal = normalize(vNormal);', emissive: SSS, rough: 'if (vLeaf < 0.5) roughnessFactor = 0.95;',
    }, { uSunV: G.uSun });
    const ghost = new THREE.MeshBasicMaterial({ map: leaf, alphaTest: 0.42, colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
    this.recs.forEach((r, s) => { this.lod.push(r.lod.map((l, k) => {
      const g = new THREE.BufferGeometry(), u = new Float32Array(b, l.u, l.n * 2).slice(), n = new Int8Array(b, l.nr, l.n * 4); for (let i = 0; i < l.n; i++) { if (n[i * 4 + 3] > 60) { u[i * 2] = (s + 0.01 + 0.98 * Math.min(1, Math.max(0, u[i * 2]))) / 6; } else { u[i * 2] = 5.5 / 6; u[i * 2 + 1] = 0.5; } }
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b, l.p, l.n * 3), 3)); const na = new THREE.BufferAttribute(n, 4, true); g.setAttribute('nl', na); g.setAttribute('normal', na); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(b, l.x, l.i), 1));
      const cap = k ? 110 : 26, m = new THREE.InstancedMesh(g, mat, cap); g.setAttribute('iT', new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3)); m.count = 0; m.castShadow = k === 1; m.receiveShadow = true; m.frustumCulled = false; this.group.add(m); return m; })); const sh = new THREE.InstancedMesh(this.lod[s][1].geometry, ghost, 26); sh.count = 0; sh.castShadow = true; sh.frustumCulled = false; this.group.add(sh); this.shad.push(sh); });
    // vignettes
    const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); q.setAttribute('normal', q.attributes.position); q.setIndex([0, 1, 2, 0, 2, 3]); const N = T.length / 7; this.bI = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); this.bJ = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); q.setAttribute('iA', this.bI); q.setAttribute('iB', this.bJ); this.bill = q; tc.anisotropy = 2;
    const bm = register(new THREE.MeshStandardMaterial({ roughness: 0.85, alphaTest: 0 }), 'bill', {
      vPars: 'attribute vec4 iA, iB; varying vec2 vU; varying vec3 vTn, vX, vY, vZ; varying float vRot; uniform vec3 uT[5];',
      vMain: /* glsl */`vec3 c = iA.xyz; float h = iA.w, rd = iB.x, sp = iB.y, rot = iB.z; vec3 mid = c + vec3(0.0, h * 0.5, 0.0), V = cameraPosition - mid; float dl = length(V); vec3 f = V / dl; float up = step(0.42, f.y); vec3 fh = normalize(vec3(f.x, 0.0, f.z)); vec3 X = vec3(fh.z, 0.0, -fh.x), Y; float az = atan(fh.x, fh.z) - rot; float k = floor(az / 0.7853981634 + 0.5); k = mod(k, 8.0); vec3 P0;
        vec2 uv = vec2(position.x * 0.5 + 0.5, position.y); if (up < 0.5) { Y = vec3(0.0, 1.0, 0.0); P0 = c + X * position.x * 1.15 * rd + Y * (position.y * 1.12 - 0.06) * h; } else { Y = normalize(cross(f, X)); float sv = (0.5 * h * 0.669 + rd * 0.743) / (0.3346 + 0.743); P0 = mid + X * position.x * 1.15 * rd + Y * (position.y * 2.0 - 1.0) * 1.15 * sv; P0 += f * rd * 0.3; }
        vU = vec2((k + 0.004 + uv.x * 0.992) / 8.0, 1.0 - (sp * 2.0 + up + 1.0 - (0.004 + uv.y * 0.992)) / 10.0); vTn = uT[int(sp + 0.5)] * (0.72 + 0.56 * fract(iB.w * 7.3)); vTn *= mix(vec3(1.0), vec3(1.12, 1.0, 0.75), fract(iB.w * 31.1)); float cs = cos(rot), sn = sin(rot); vX = vec3(cs, 0.0, -sn); vY = vec3(0.0, 1.0, 0.0); vZ = vec3(sn, 0.0, cs); vec3 objectNormal = vec3(0.0, 1.0, 0.0); vRot = rot; vGy = c.y;`,
      wp: '#include <project_vertex>\nvWp = transformed;',
      fPars: 'varying vec2 vU; varying vec3 vTn, vX, vY, vZ; varying float vRot; uniform sampler2D tC, tNr; uniform vec3 uSunV; float vLeaf = 1.0; vec3 bn;',
      color: `{ vec4 t = texture2D(tC, vU); float a = t.a; float w = fwidth(a); if (a < 0.40) discard; bn = texture2D(tNr, vU).xyz * 2.0 - 1.0; bn = normalize(vX * bn.x + vY * bn.y + vZ * bn.z); diffuseColor = vec4(min(t.rgb, vec3(0.34, 0.40, 0.26)) * vTn * 0.62, 1.0); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))) * vec3(1.05, 1.0, 0.75), 0.38 * uNight); vec4 gb = groundBake(vWp); bakedSun = max(smoothstep(0.15, 0.85, gb.a), smoothstep(4.0, 12.0, vWp.y - vGy)) * (0.55 + 0.45 * smoothstep(-0.1, 0.7, bn.y)); bakedSun = mix(bakedSun, 1.0, 0.0); }`,
      normal: 'normal = normalize((viewMatrix * vec4(bn, 0.0)).xyz);', emissive: SSS,
    }, { tC: { value: tc }, tNr: { value: tn }, uT: { value: TINT.map((t) => new THREE.Vector3(...t)) }, uSunV: G.uSun });
    const B = new THREE.Mesh(q, bm); B.frustumCulled = false; B.receiveShadow = false; this.group.add(B);
  }
  update(cam: THREE.PerspectiveCamera, force = false): void {
    const p = cam.position, V = cone(cam); if (!turned(this, V) && !force && this.last.distanceToSquared(p) < 9) return; this.last.copy(p); const T = this.T, N = T.length / 7, cnt = this.recs.map(() => [0, 0]); let o = 0; const M = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
    for (let i = 0; i < N; i++) {
      const k = i * 7, x = T[k], z = -T[k + 1], y = T[k + 2], h = T[k + 3], r = T[k + 4], sp = T[k + 5], sd = T[k + 6], d = Math.hypot(x - p.x, z - p.z); if (d > 1300 || d > 32 && ((x - p.x) * V[0] + (z - p.z) * V[1]) / d < V[2]) continue; let l = d < this.near ? 0 : d < this.mid ? 1 : 2; if (l < 2) { const m = this.lod[sp][l]; if (cnt[sp][l] >= m.instanceMatrix.count) l = l === 0 && cnt[sp][1] < this.lod[sp][1].instanceMatrix.count ? 1 : 2; }
      if (l < 2) { const m = this.lod[sp][l], c = cnt[sp][l]++; q.setFromAxisAngle(Y, sd * 6.2831); M.compose(v.set(x, y - 0.15, z), q, s.set(r, h, r)); m.setMatrixAt(c, M); if (!l) this.shad[sp].setMatrixAt(c, M); const t = TINT[sp], g = 0.72 + 0.56 * ((sd * 7.3) % 1), w = (sd * 31.1) % 1, a = m.geometry.attributes.iT as THREE.InstancedBufferAttribute; a.setXYZ(c, t[0] * g * (1 + 0.12 * w), t[1] * g, t[2] * g * (1 - 0.25 * w)); }
      else { this.bI.setXYZW(o, x, y - 0.1, z, h); this.bJ.setXYZW(o, r, sp, sd * 6.2831, sd); o++; }
    }
    this.bill.instanceCount = o; this.bI.needsUpdate = this.bJ.needsUpdate = true; this.shad.forEach((m, s) => { m.count = cnt[s][0]; m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; }); this.lod.forEach((L, s) => L.forEach((m, l) => { m.count = cnt[s][l]; m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iT as THREE.InstancedBufferAttribute).needsUpdate = true; }));
  }
}

export type Kits = Record<string, THREE.BufferGeometry> & { steer?: never };
export type KitIndex = Record<string, { n: number; i: number; v: number; x: number }>;
/** Modèles compactés (24 octets par sommet, indices différenciés) → géométries. */
export function decodeKit(u8: Uint8Array, j: KitIndex): Record<string, THREE.BufferGeometry> {
  const k: Record<string, THREE.BufferGeometry> = {};
  for (const [n, r] of Object.entries(j)) {
    if (n === 'steer' || n === 'steerAt') continue; const v = unplane(u8, r.v, r.n, 24), d = new Uint32Array(unplane(u8, r.x, r.i, 4).buffer), I = new Uint32Array(r.i); let a = 0; for (let i = 0; i < r.i; i++) { a += (d[i] >>> 1) ^ -(d[i] & 1); I[i] = a; } const f = new Float32Array(v.buffer), P = new Float32Array(r.n * 3), N = new Int8Array(r.n * 4), C = new Uint8Array(r.n * 4), M = new Uint8Array(r.n * 4); for (let i = 0; i < r.n; i++) { P.set(f.subarray(i * 6, i * 6 + 3), i * 3); N.set(new Int8Array(v.buffer, i * 24 + 12, 4), i * 4); C.set(v.subarray(i * 24 + 16, i * 24 + 20), i * 4); M.set(v.subarray(i * 24 + 20, i * 24 + 24), i * 4); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('kc', new THREE.BufferAttribute(C, 4, true)); g.setAttribute('km', new THREE.BufferAttribute(M, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.computeBoundingSphere(); k[n] = g;
  }
  return k;
}
export async function loadKits(): Promise<{ k: Record<string, THREE.BufferGeometry>; sw: { steer: number[][]; at: [number, number, number] } }> {
  const [b, j] = await Promise.all([getBin(BASE + 'kit.bin'), fetch(BASE + 'kit.json').then((r) => r.json())]); return { k: decodeKit(new Uint8Array(b), j), sw: { steer: j.steer, at: j.steerAt } };
}
const CLOTH = ['#d9d2c0', '#1f5a4c', '#7d1f24', '#d9d2c0', '#2a3547'].map((c) => new THREE.Color(c));
/** Mobilier : deux niveaux de détail par type, triés par distance. */
/** Version allégée d'un modèle pour le lointain : sommets regroupés par petites cases, triangles écrasés retirés. */
export function coarse(g: THREE.BufferGeometry, h: number): THREE.BufferGeometry {
  const P = g.attributes.position as THREE.BufferAttribute, I = g.index!, M = new Map<string, number>(), of = new Uint32Array(P.count), src: number[] = [], sum: number[][] = [], N = g.attributes.normal; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), n = [N.getX(i), N.getY(i), N.getZ(i)], a = n.map(Math.abs), ax = a[0] > a[1] && a[0] > a[2] ? 0 : a[1] > a[2] ? 1 : 2, k = `${Math.round(x / h)},${Math.round(y / h)},${Math.round(z / h)},${ax}${n[ax] > 0}`; let j = M.get(k); if (j === undefined) { M.set(k, (j = src.length)); src.push(i); sum.push([0, 0, 0, 0]); } of[i] = j; const q = sum[j]; q[0] += x; q[1] += y; q[2] += z; q[3]++; }
  const J: number[] = [], seen = new Set<string>(); const cell = (j: number) => { const q = sum[j]; return `${Math.round(q[0] / q[3] / h)},${Math.round(q[1] / q[3] / h)},${Math.round(q[2] / q[3] / h)}`; }; for (let t = 0; t < I.count; t += 3) { const a = of[I.getX(t)], b = of[I.getX(t + 1)], c = of[I.getX(t + 2)]; if (a === b || b === c || a === c) continue; const u = cell(a), v = cell(b), w = cell(c); if (u === v || v === w || u === w) continue; const k = [a, b, c].sort((x, y) => x - y).join(); if (seen.has(k)) continue; seen.add(k); J.push(a, b, c); }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.BufferAttribute(new Float32Array(sum.flatMap((q) => [q[0] / q[3], q[1] / q[3], q[2] / q[3]])), 3)); for (const [n, at] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) { if (n === 'position') continue; const w = at.itemSize, A = new (at.array.constructor as new (n: number) => Float32Array)(src.length * w); src.forEach((i, j) => { for (let e = 0; e < w; e++) A[j * w + e] = at.array[i * w + e]; }); o.setAttribute(n, new THREE.BufferAttribute(A, w, at.normalized)); } o.setIndex(J); o.computeBoundingSphere(); return o;
}
export class Props {
  group = new THREE.Group(); private last = new THREE.Vector3(1e9, 0, 0); private sets: { near?: THREE.InstancedMesh; far: THREE.InstancedMesh; ids: number[]; d: number; max: number; off: number }[] = []; mat = kitMaterial(true); matDull = kitMaterial(false); private P: Float32Array;
  constructor(P: Float32Array, k: Record<string, THREE.BufferGeometry>) {
    this.P = P; type R = [number, string | null, string, number, number];
    const D: R[] = [[0, null, 'mast', 0, 520], [1, 'lantern0', 'lantern1', 22, 260], [2, null, 'bench', 0, 120], [3, null, 'bollard', 0, 110], [4, 'table0', 'table1', 14, 90], [5, null, 'parasol', 0, 260], [6, null, 'signal_r', 0, 420], [7, null, 'bin', 0, 100], [9, null, 'flowers', 0, 150], [10, null, 'flag', 0, 500], [11, null, 'basket', 0, 130], [12, null, 'sg_noentry', 0, 220], [13, null, 'sg_30', 0, 220], [14, null, 'sg_park', 0, 220], [15, null, 'sg_cross', 0, 220], [16, null, 'sg_yield', 0, 220], [17, null, 'sg_guide', 0, 160], [18, null, 'shelter', 0, 320], [19, null, 'bikes', 0, 110], [20, null, 'post', 0, 120], [21, null, 'meter', 0, 110], [22, null, 'cabinet', 0, 140], [23, null, 'board', 0, 140], [24, null, 'charge', 0, 120], [25, null, 'statue', 0, 240], [26, null, 'manhole', 0, 70]];
    for (const [t, n, f, d, mx] of D) { const ids: number[] = []; for (let i = 0; i < P.length; i += 7) if (P[i] === t) ids.push(i); if (!ids.length || !k[f]) continue; const mk = (g: THREE.BufferGeometry, c: number) => { const h = g.clone(); h.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(c * 4), 4)); const m = new THREE.InstancedMesh(h, t === 18 ? this.mat : this.matDull, c); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.count = 0; this.group.add(m); return m; }; this.sets.push({ near: n ? mk(k[n], Math.min(80, ids.length)) : undefined, far: mk(k[f], ids.length), ids, d, max: mx, off: 0 }); }
  }
  update(cam: THREE.PerspectiveCamera, force = false): void {
    const p = cam.position, V = cone(cam); if (!turned(this, V) && !force && this.last.distanceToSquared(p) < 16) return; this.last.copy(p); const P = this.P, M = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
    for (const S of this.sets) { let a = 0, b = 0; for (const i of S.ids) { const x = P[i + 1], z = -P[i + 2], d = Math.hypot(x - p.x, z - p.z); if (d > S.max || (d > 32 && ((x - p.x) * V[0] + (z - p.z) * V[1]) / d < V[2])) continue; const near = S.near && d < S.d && a < S.near.instanceMatrix.count, m = near ? S.near! : S.far, c = near ? a++ : b++; q.setFromAxisAngle(Y, P[i + 4]); M.compose(v.set(x, P[i + 3], z), q, s.setScalar(P[i + 5])); m.setMatrixAt(c, M); const col = CLOTH[(((Math.sin(Math.round(x / 40) * 12.9 + Math.round(z / 40) * 78.2) * 43758.5) % 1 + 1) % 1 * CLOTH.length) | 0]; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(c, col.r, col.g, col.b, 1); }
      for (const [m, c] of [[S.near, a], [S.far, b]] as const) if (m) { m.count = c; m.visible = c > 0; m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; } }
  }
}
