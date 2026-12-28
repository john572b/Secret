// Chargement du monde : tuiles compressées, textures en tableau, ciel, lointain.
import * as THREE from 'three';
import { G, worldMaterial } from './shade.ts';
import { windowGeometries, windowMaterial } from './windows.ts';

export interface Deck { a: [number, number]; u: [number, number]; L: number; z0: number; z1: number; crown: number; half: number; kerb: number }
export interface Net { p: [number, number][]; w: number; n: number; o: boolean; h: string; s: string }
interface MeshRec { g: string; n: number; i: number; /** Fin des grands triangles ; la suite n'est que menu détail. */ q: number; v: number; x: number; /** Début de la lumière de nuit, -1 si aucune. */ k: number; z: [number, number] }
interface Chunk { o: [number, number, number]; c: [number, number]; m: MeshRec[]; w?: { n: number; t: number[]; f: number; c: number; k: number }; k: [number, number] }
export interface Index { chunks: Record<string, Chunk>; sun: number[]; yaw: number; zone: [number, number, number, number]; step: number; h: [number, number]; decks: Deck[]; net: Net[]; tram: [number, number][][]; walk: [number, number][][]; tramdeck: number[][] }
export let BASE = 'w/'; export let TEX = 'tex/';
const gunzip = async (r: Response): Promise<ArrayBuffer> => { if (!r.ok) throw new Error(`${r.status} ${r.url}`); return new Response(r.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
export const getBin = (u: string): Promise<ArrayBuffer> => fetch(u).then(gunzip);
/** Plans d'octets différenciés → enregistrements entrelacés. */
export function unplane(b: Uint8Array, o: number, n: number, stride: number): Uint8Array<ArrayBuffer> { const r = new Uint8Array(n * stride); for (let k = 0; k < stride; k++) { let a = 0, p = o + k * n; for (let i = k; i < r.length; i += stride) { a = (a + b[p++]) & 255; r[i] = a; } } return r; }

export async function loadArray(size: number, n: number, kind: 'a' | 'n', aniso: number, tick: () => void): Promise<THREE.DataArrayTexture> {
  const d = new Uint8Array(size * size * 4 * n); const cv = document.createElement('canvas'); cv.width = cv.height = size; const c = cv.getContext('2d', { willReadFrequently: true })!; let next = 0;
  const work = async () => { for (;;) { const i = next++; if (i >= n) return; const bm = await createImageBitmap(await (await fetch(`${TEX}${String(i).padStart(2, '0')}_${kind}.jpg`)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); c.drawImage(bm, 0, 0, size, size); d.set(c.getImageData(0, 0, size, size).data, i * size * size * 4); bm.close(); tick(); } };
  await Promise.all([work(), work(), work(), work()]);
  const t = new THREE.DataArrayTexture(d, size, size, n); t.format = THREE.RGBAFormat; t.colorSpace = kind === 'a' ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { (t.image as { data: unknown }).data = null; t.onUpdate = null as never; }; return t;
}
export const loadTex = (u: string, srgb = false): Promise<THREE.Texture> => new Promise((ok, no) => new THREE.TextureLoader().load(u, (t) => { t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; ok(t); }, undefined, () => no(new Error('image ' + u))));

export class World {
  idx!: Index; group = new THREE.Group(); near = windowGeometries(false); farG = windowGeometries(true); mats: Record<string, THREE.Material> = {}; wm = windowMaterial(); height!: Float32Array; surf!: Uint8Array; walls!: Float32Array; props!: Float32Array; trees!: Float32Array;
  private swap: { c: Chunk; g: THREE.BufferGeometry[]; at: number; n: number; stride: number; k: number; name: string; day?: THREE.BufferAttribute | THREE.InterleavedBufferAttribute; night?: THREE.BufferAttribute }[] = []; private nu?: Promise<Uint8Array>; private bakes: Record<string, THREE.Texture> = {};
  tiles: { c: THREE.Vector3; near: THREE.Mesh[]; far: THREE.Mesh[]; dec: THREE.Mesh[]; all: THREE.Object3D[] }[] = []; winDist = 130;
  async init(tick: () => void): Promise<void> {
    this.idx = await (await fetch(BASE + 'index.json')).json(); const Z = this.idx.zone; G.uZone.value.set(...Z); const [w, h] = this.idx.h;
    const [hb, bk, bs, sf, wl, pr, tr] = await Promise.all([getBin(BASE + 'height.bin'), this.pixels('bake.png'), this.pixels('bakesun.png'), this.pixels('surf.png'), ...['walls', 'props', 'trees'].map((n) => fetch(BASE + n + '.bin').then((r) => r.arrayBuffer()))]) as [ArrayBuffer, ImageData, ImageData, ImageData, ArrayBuffer, ArrayBuffer, ArrayBuffer];
    const q = new Int16Array(unplane(new Uint8Array(hb), 0, w * h, 2).buffer); this.height = new Float32Array(w * h); for (let j = 0, k = 0; j < h; j++) { let a = 0; for (let i = 0; i < w; i++, k++) { a = (a + q[k]) << 16 >> 16; this.height[k] = a / 200; } }
    this.bakes.day = this.bakeTex(bk, bs); G.tBake.value = this.bakes.day;
    this.surf = new Uint8Array(sf.width * sf.height); for (let i = 0; i < this.surf.length; i++) this.surf[i] = sf.data[i * 4]; this.walls = new Float32Array(wl); this.props = new Float32Array(pr); this.trees = new Float32Array(tr);
    this.mats = { g: worldMaterial(true), b: worldMaterial(false), d: worldMaterial(false, true) }; tick();
  }
  private bakeTex(bk: ImageData, bs: ImageData): THREE.Texture { for (let i = 0; i < bk.data.length; i += 4) bk.data[i + 3] = bs.data[i]; const t = new THREE.DataTexture(new Uint8Array(bk.data.buffer), bk.width, bk.height, THREE.RGBAFormat); t.flipY = false; const fl = new Uint8Array(bk.data.length), rw = bk.width * 4; for (let y = 0; y < bk.height; y++) fl.set(bk.data.subarray(y * rw, y * rw + rw), (bk.height - 1 - y) * rw); t.image.data = fl; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
  /** Passe la ville du jour à la nuit : autre lumière précalculée, chargée à la demande. */
  async setNight(on: boolean): Promise<void> {
    if (on && !this.bakes.night) { const [a, b, u] = await Promise.all([this.pixels('nuit.png'), this.pixels('nuitlamp.png'), this.nu ??= fetch(BASE + 'nuit.bin').then(async (r) => { if (!r.ok) throw new Error(`${r.status} ${r.url}`); return new Uint8Array(await r.arrayBuffer()); })]); this.bakes.night = this.bakeTex(a, b); const C = new Map<Chunk, Uint8Array>();
      await Promise.all([...new Set(this.swap.map((s) => s.c))].map(async (c) => { C.set(c, new Uint8Array(await new Response(new Blob([u.subarray(c.k[0], c.k[0] + c.k[1]) as BlobPart]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())); }));
      const W = new Map<Chunk, Uint8Array>(); for (const s of this.swap) { let d: Uint8Array; if (s.name === 'iB') { d = W.get(s.c) ?? unplane(C.get(s.c)!, s.k, s.stride, 4); W.set(s.c, d); s.night = new THREE.InstancedBufferAttribute(d.slice(s.at * 4, (s.at + s.n) * 4), 4, true); } else s.night = new THREE.BufferAttribute(unplane(C.get(s.c)!, s.k, s.n, 4), 4, true); } this.nu = undefined; }
    for (const s of this.swap) for (const g of s.g) g.setAttribute(s.name, (on ? s.night : s.day) as THREE.BufferAttribute); G.tBake.value = on ? this.bakes.night : this.bakes.day;
  }
  private async pixels(f: string): Promise<ImageData> { const bm = await createImageBitmap(await (await fetch(BASE + f)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height; const x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(bm, 0, 0); return x.getImageData(0, 0, bm.width, bm.height); }
  async load(at: THREE.Vector3, tick: () => void): Promise<void> {
    const L = Object.entries(this.idx.chunks).sort((a, b) => Math.hypot(a[1].c[0] - at.x, -a[1].c[1] - at.z) - Math.hypot(b[1].c[0] - at.x, -b[1].c[1] - at.z)); let k = 0;
    const F = new Map<number, Promise<Uint8Array>>(), file = (i: number) => { let f = F.get(i); if (!f) F.set(i, f = fetch(`${BASE}tuiles${i}.bin`).then(async (r) => { if (!r.ok) throw new Error(`${r.status} ${r.url}`); return new Uint8Array(await r.arrayBuffer()); })); return f; };
    const work = async () => { while (k < L.length) { const c = L[k++][1], [i, o, n] = c.o, u = await file(i); this.build(c, new Uint8Array(await new Response(new Blob([u.subarray(o, o + n) as BlobPart]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())); tick(); } }; for (const i of new Set(L.map((l) => l[1].o[0]))) void file(i); await Promise.all(Array.from({ length: 6 }, work));
  }
  private build(c: Chunk, b: Uint8Array): void {
    const T = { c: new THREE.Vector3(c.c[0], 10, -c.c[1]), near: [] as THREE.Mesh[], far: [] as THREE.Mesh[], dec: [] as THREE.Mesh[], all: [] as THREE.Object3D[] };
    for (const m of c.m) {
      const v = unplane(b, m.v, m.n, 24), s = new Int16Array(v.buffer); const dx = new Uint32Array(unplane(b, m.x, m.i, 4).buffer); let a = 0; const ix = m.n > 65535 ? new Uint32Array(m.i) : new Uint16Array(m.i); for (let i = 0; i < m.i; i++) { const z = dx[i]; a += (z >>> 1) ^ -(z & 1); ix[i] = a; }
      const g = new THREE.BufferGeometry(); // passe en Y vertical
      for (let i = 0; i < s.length; i += 12) { const y = s[i + 1]; s[i + 1] = s[i + 2]; s[i + 2] = -y; } const n8 = new Int8Array(v.buffer); for (let i = 6; i < n8.length; i += 24) { const y = n8[i + 1]; n8[i + 1] = n8[i + 2]; n8[i + 2] = -y; }
      const i16 = new THREE.InterleavedBuffer(s, 12), i8 = new THREE.InterleavedBuffer(n8, 24), u8 = new THREE.InterleavedBuffer(v, 24);
      // un seul tampon GPU par type de vue serait idéal ; three envoie une copie par vue, on sépare donc les attributs
      const P = new Int16Array(m.n * 4), U = new Int16Array(m.n * 2), N = new Int8Array(m.n * 4), C = new Uint8Array(m.n * 4), K = new Uint8Array(m.n * 4); for (let i = 0; i < m.n; i++) { P[i * 4] = s[i * 12]; P[i * 4 + 1] = s[i * 12 + 1]; P[i * 4 + 2] = s[i * 12 + 2]; U[i * 2] = s[i * 12 + 5]; U[i * 2 + 1] = s[i * 12 + 6]; for (let q = 0; q < 4; q++) { N[i * 4 + q] = n8[i * 24 + 6 + q]; C[i * 4 + q] = v[i * 24 + 14 + q]; K[i * 4 + q] = v[i * 24 + 18 + q]; } } void i16; void i8; void u8;
      g.setAttribute('position', new THREE.BufferAttribute(P, 4)); const na = new THREE.BufferAttribute(N, 4, true); g.setAttribute('nl', na); g.setAttribute('normal', na); g.setAttribute('col', new THREE.BufferAttribute(C, 4, true)); if (m.g !== 'g') { g.setAttribute('tuv', new THREE.BufferAttribute(U, 2)); g.setAttribute('bk', new THREE.BufferAttribute(K, 4, true)); } g.setIndex(new THREE.BufferAttribute(ix, 1)); if (m.k >= 0) this.swap.push({ c, g: [g], at: 0, n: m.n, stride: m.n, k: m.k, name: 'bk', day: g.attributes.bk as THREE.BufferAttribute });
      g.boundingBox = new THREE.Box3(new THREE.Vector3(-13200, m.z[0] * 256, -13200), new THREE.Vector3(13200, m.z[1] * 256, 13200)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      const o = new THREE.Mesh(g, this.mats[m.g]); o.position.set(c.c[0], 0, -c.c[1]); o.scale.setScalar(1 / 256); o.castShadow = m.g !== 'd'; o.receiveShadow = true; if (m.g === 'd') { o.renderOrder = 1; T.dec.push(o); } o.matrixAutoUpdate = false; o.updateMatrix(); this.group.add(o); T.all.push(o); if (m.q < m.i) { o.onBeforeShadow = () => g.setDrawRange(0, m.q); o.onBeforeRender = (_r, _s, cam) => g.setDrawRange(0, Math.hypot(cam.matrixWorld.elements[12] - c.c[0], cam.matrixWorld.elements[14] + c.c[1]) < 190 ? m.i : m.q); } for (const a of Object.values(g.attributes)) (a as THREE.BufferAttribute).onUpload(function (this: { array: unknown }) { this.array = null; } as never);
    }
    if (c.w) {
      const n = c.w.n, f = new Float32Array(unplane(b, c.w.f, n, 32).buffer), q = unplane(b, c.w.c, n, 12); let o = 0;
      const A = new THREE.InstancedInterleavedBuffer(f, 8), Q = new THREE.InstancedInterleavedBuffer(q, 12); const iP = new THREE.InterleavedBufferAttribute(A, 4, 0), iS = new THREE.InterleavedBufferAttribute(A, 4, 4), iA = new THREE.InterleavedBufferAttribute(Q, 4, 0, true), iF = new THREE.InterleavedBufferAttribute(Q, 4, 4, true), iB = new THREE.InterleavedBufferAttribute(Q, 4, 8, true); void iP; void iS; void iA; void iF; void iB;
      c.w.t.forEach((cnt, t) => {
        if (!cnt) return; const F = f.slice(o * 8, (o + cnt) * 8), C = q.slice(o * 12, (o + cnt) * 12), sw: World['swap'][number] = { c, g: [], at: o, n: cnt, stride: n, k: c.w!.k, name: 'iB' }; this.swap.push(sw); o += cnt; const a = new THREE.InstancedInterleavedBuffer(F, 8), e = new THREE.InstancedInterleavedBuffer(C, 12); let z0 = 1e9, z1 = -1e9; for (let i = 0; i < cnt; i++) { z0 = Math.min(z0, F[i * 8 + 2]); z1 = Math.max(z1, F[i * 8 + 2] + F[i * 8 + 5]); }
        for (const [src, list] of [[this.near, T.near], [this.farG, T.far]] as const) {
          const g = new THREE.InstancedBufferGeometry(), s = src[t]; g.index = s.index; for (const k of Object.keys(s.attributes)) g.setAttribute(k, s.attributes[k]); g.setAttribute('iP', new THREE.InterleavedBufferAttribute(a, 4, 0)); g.setAttribute('iS', new THREE.InterleavedBufferAttribute(a, 4, 4)); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(e, 4, 0, true)); g.setAttribute('iF', new THREE.InterleavedBufferAttribute(e, 4, 4, true)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(e, 4, 8, true)); if (!g.attributes.normal) g.setAttribute('normal', g.attributes.position); g.instanceCount = cnt; sw.g.push(g); sw.day ??= g.attributes.iB as THREE.InterleavedBufferAttribute;
          g.boundingSphere = new THREE.Sphere(new THREE.Vector3(c.c[0], (z0 + z1) / 2, -c.c[1]), 76 + (z1 - z0) / 2); const m = new THREE.Mesh(g, this.wm); m.receiveShadow = true; m.castShadow = false; m.matrixAutoUpdate = false; m.visible = false; this.group.add(m); list.push(m);
        }
      });
    }
    this.tiles.push(T);
  }
  /** Altitude du sol naturel ou de la chaussée (x est, z sud), hors ponts. */
  ground(x: number, z: number): number { const Z = this.idx.zone, s = this.idx.step, [w, h] = this.idx.h; const a = Math.max(0, Math.min(w - 1.001, (x - Z[0]) / s)), b = Math.max(0, Math.min(h - 1.001, (-z - Z[1]) / s)), i = a | 0, j = b | 0, u = a - i, v = b - j, H = this.height, k = j * w + i; return (H[k] * (1 - u) + H[k + 1] * u) * (1 - v) + (H[k + w] * (1 - u) + H[k + w + 1] * u) * v; }
  update(p: THREE.Vector3): void { for (const t of this.tiles) { const d = Math.max(0, Math.hypot(t.c.x - p.x, t.c.z - p.z) - 60), n = d < this.winDist, f = !n && d < 2500; for (const m of t.near) m.visible = n; for (const m of t.far) m.visible = f; for (const m of t.dec) m.visible = d < 420; } }
}

/** Voûte céleste photographique, orientée sur le soleil de la scène. */
export async function makeSky(yaw: number, night = false): Promise<THREE.Mesh> {
  const t = await loadTex(BASE + (night ? 'skyn.jpg' : 'sky.jpg')); t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false;
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, uniforms: { t: { value: t }, yaw: { value: yaw }, uSun: G.uSun, uFogA: G.uFogA, uFogB: G.uFogB, uEnv: { value: 0 }, uTint: { value: night ? new THREE.Vector3(0.10, 0.17, 0.33) : new THREE.Vector3(1, 1, 1) }, uNight: { value: +night } },
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform sampler2D t; uniform float yaw, uEnv, uNight; uniform vec3 uTint, uSun, uFogA, uFogB; void main() { vec3 r = normalize(d); float u = (atan(r.z, r.x) - yaw) / 6.2831853 + 0.5; float v = 0.5 - asin(clamp(r.y, -0.06, 1.0)) / 3.14159265; vec3 c = textureGrad(t, vec2(u, 1.0 - v / 0.515625), vec2(0.0), vec2(0.0)).rgb; c = c * c * 9.0 * uTint; if (uNight > 0.5) c = min(c, vec3(0.11, 0.13, 0.19)) * (0.55 + 1.3 * dot(min(c, vec3(0.16)), vec3(4.0))) + vec3(0.10, 0.055, 0.022) * exp(-max(r.y, 0.0) * 5.0); float g = max(dot(r, uSun), 0.0);
      vec3 hz = mix(uFogA, uFogB, pow(g, 5.0) * 0.75); c = mix(c, hz, exp(-max(r.y, 0.0) * 16.0) * 0.55); c += uFogB * (pow(g, 900.0) * 9.0 + pow(g, 60.0) * 0.35) * (1.0 - uEnv) * (1.0 - uNight); if (uEnv > 0.5 && r.y < 0.0) c = mix(c, mix(vec3(0.16, 0.15, 0.12), vec3(0.03, 0.026, 0.022), uNight), smoothstep(0.0, -0.08, r.y)); c = min(c, vec3(60.0)); gl_FragColor = vec4(c, 1.0); }` });
  const s = new THREE.Mesh(new THREE.SphereGeometry(1000, 48, 24), m); s.frustumCulled = false; s.renderOrder = -10; return s;
}
/** Lointain : relief et canopée drapés de la photo aérienne, trou à l'emplacement de la zone. */
export async function makeFar(zone: number[]): Promise<THREE.Mesh> {
  const n = 750, b = new Int16Array(unplane(new Uint8Array(await getBin(BASE + 'far.bin')), 0, n * n, 2).buffer), P = new Float32Array(n * n * 3), U = new Float32Array(n * n * 2), I: number[] = [];
  for (let j = 0, k = 0; j < n; j++) { let a = 0; for (let i = 0; i < n; i++, k++) { a = (a + b[k]) << 16 >> 16; const e = 74254 + i * 8 - 77250, q = 77996 - j * 8 - 75000; const inn = e > zone[0] - 4 && e < zone[2] + 4 && q > zone[1] - 4 && q < zone[3] + 4; P.set([e, a / 50 - (inn ? 6 : 0.4), -q], k * 3); U.set([(i + 0.5) / n, 1 - (j + 0.5) / n], k * 2); } }
  const inside = (i: number, j: number) => { const e = 74254 + i * 8 - 77250, q = 77996 - j * 8 - 75000; return e > zone[0] + 6 && e < zone[2] - 14 && q > zone[1] + 14 && q < zone[3] - 6; };
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) if (!inside(i, j)) { const a = j * n + i; I.push(a, a + n, a + n + 1, a, a + n + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); const t = await loadTex(BASE + 'far.jpg', true); t.anisotropy = 8;
  const m = new THREE.MeshLambertMaterial({ map: t, color: 0xb8b4a4 }); m.onBeforeCompile = (s) => { Object.assign(s.uniforms, G); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n { float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, 1.25) * vec3(1.05, 1.0, 0.82) * 0.8; }').replace('#include <common>', '#include <common>\nuniform float uNight; varying vec2 vMapUv2;').replace('#include <opaque_fragment>', `if (uNight > 0.5) { vec3 a = diffuseColor.rgb; float urb = smoothstep(0.02, -0.03, a.g - max(a.r, a.b) * 1.02) * smoothstep(0.10, 0.22, a.r); vec2 q = vMapUv * 430.0, id = floor(q), f = fract(q) - 0.5; float h = fract(sin(dot(id, vec2(12.9898, 78.233))) * 43758.5453), h2 = fract(h * 57.31); f -= (vec2(h, h2) - 0.5) * 0.6; float px = max(length(fwidth(q)), 0.001), s = smoothstep(0.10 + px, 0.0, length(f)) / (1.0 + px * 2.5); outgoingLight = a * vec3(0.10, 0.17, 0.30) * 0.32 + (h2 > 0.35 ? vec3(1.0, 0.66, 0.34) : vec3(1.0, 0.86, 0.68)) * s * step(0.45, h) * urb * 5.0; }\n#include <opaque_fragment>`).replace(' varying vec2 vMapUv2;', ''); }; const o = new THREE.Mesh(g, m); o.receiveShadow = false; o.castShadow = false; return o;
}
