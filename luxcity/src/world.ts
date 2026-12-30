/// <reference types="vite/client" />
import type { Nav } from './tram.ts';
// Chargement du monde : tuiles compressées, textures en tableau, ciel, lointain.
import * as THREE from 'three';
import { G, PAGES, worldMaterial } from './shade.ts';
import { windowGeometries, windowMaterial } from './windows.ts';

export interface Deck { a: [number, number]; u: [number, number]; L: number; z0: number; z1: number; crown: number; half: number; kerb: number; kl?: number; kr?: number; n: string }
/** Tablier relevé au laser : contour (x, nord, 1 si le côté est ouvert), chaussée, altitudes en centimètres sur une grille. */
export interface PDeck { n: string; id: number; out: [number, number, number][][]; road: [number, number][][][]; x0: number; y0: number; nx: number; g: number; z: (number | null)[]; ped: number }
export interface Net { p: [number, number][]; w: number; n: number; o: boolean; h: string; s: string }
interface MeshRec { g: string; n: number; i: number; /** Fin des grands triangles ; la suite n'est que menu détail. */ q: number; v: number; x: number; /** Début de la lumière de nuit, -1 si aucune. */ k: number; z: [number, number] }
interface Chunk { o: [number, number, number]; c: [number, number, number]; m: MeshRec[]; w?: { n: number; t: number[]; f: number; c: number; k: number }; k: [number, number] }
export interface Index { /** Empreinte des lots, reprise dans leur nom. */ tag: string; chunks: Chunk[]; sun: number[]; yaw: number; grid: [number, number, number, number]; cells: [number, number][]; atlas: number; lots: number; step: number; decks: Deck[]; net: Net[]; line: { p: number[]; stops: [number, string][] }[]; nav: Nav; quais?: [number, number, number, number, number][]; signs: [number, number, number, number, string][]; pdecks: PDeck[]; walk: [number, number][][]; route: [number, number][][] }
/** Carrés de 100 m du trajet : numéro de page, ou -1 hors de la zone. */
export class Pages { readonly x0: number; readonly y0: number; readonly w: number; readonly h: number; readonly n: number; readonly id: Int16Array; constructor(x0: number, y0: number, w: number, h: number, n: number, id: Int16Array) { this.x0 = x0; this.y0 = y0; this.w = w; this.h = h; this.n = n; this.id = id; }
  cell(i: number, j: number): number { return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : this.id[j * this.w + i]; }
  at(x: number, y: number): number { return this.cell(Math.floor((x - this.x0) / 100), Math.floor((y - this.y0) / 100)); } }
export let BASE = 'w/'; export let TEX = 'tex/';
/** Mise au point : ?w=apercu charge un monde partiel (APERCU="stade t00" python s8_pack.py réunion ../public/apercu). */
if (import.meta.env?.DEV) { const q = new URLSearchParams(location.search).get('w'); if (q) BASE = `${q}/`; }
const gunzip = async (r: Response): Promise<ArrayBuffer> => { if (!r.ok) throw new Error(`${r.status} ${r.url}`); return new Response(r.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
/** Fichiers à nom fixe : revalidés à chaque visite, pour ne jamais mélanger deux versions du monde. */
export const fresh = (u: string): Promise<Response> => fetch(u, { cache: 'no-cache' });
export const getBin = (u: string): Promise<ArrayBuffer> => fresh(u).then(gunzip);
/** Plans d'octets différenciés → enregistrements entrelacés. */
export function unplane(b: Uint8Array, o: number, n: number, stride: number): Uint8Array<ArrayBuffer> { const r = new Uint8Array(n * stride); for (let k = 0; k < stride; k++) { let a = 0, p = o + k * n; for (let i = k; i < r.length; i += stride) { a = (a + b[p++]) & 255; r[i] = a; } } return r; }

/** Tableau de nombres à virgule, en plans d'octets compressés. */
export const floats = (b: Uint8Array, k: number): Float32Array => new Float32Array(unplane(b, 0, b.length / k / 4, k * 4).buffer);
/** Relief : écarts dans les deux sens par page de 51 × 51, en 1/200 m. */
export function relief(b: Uint8Array): Float32Array { const n = b.length / 2, u = new Uint16Array(unplane(b, 0, n, 2).buffer), H = new Float32Array(n), q = new Int16Array(2601); for (let c = 0, k = 0; k < n; c++) { for (let j = 0, i = 0; j < 51; j++) { let a = 0; for (let x = 0; x < 51; x++, i++, k++) { const z = u[k]; a += (z >>> 1) ^ -(z & 1); q[i] = a + (j ? q[i - 51] : 0); H[k] = q[i] / 200; } } } return H; }
/** Sommets et index d'une tuile : défait les prédictions de pipeline/leger.py. `h` : début de la page de relief, ou -1. */
export function mesh(b: Uint8Array, m: MeshRec, c: number[], H: Float32Array, h: number): { v: Uint8Array<ArrayBuffer>; ix: Uint16Array<ArrayBuffer> | Uint32Array<ArrayBuffer> } {
  const v = unplane(b, m.v, m.n, 24), s = new Int16Array(v.buffer), ix = m.n > 65535 ? new Uint32Array(m.i) : new Uint16Array(m.i);
  if (m.g === 'g') {
    for (let i = 0; i < s.length; i += 12) { const z = s[i + 2] & 65535; let p = 0; if (h >= 0) { const x = Math.max(0, Math.min(49.9999, (s[i] / 256 + 50) / 2)), y = Math.max(0, Math.min(49.9999, (s[i + 1] / 256 + 50) / 2)), a = x | 0, j = y | 0, u = x - a, w = y - j, k = h + j * 51 + a; p = Math.floor(((H[k] * (1 - u) + H[k + 1] * u) * (1 - w) + (H[k + 51] * (1 - u) + H[k + 52] * u) * w - c[2]) * 256 + 0.5); } s[i + 2] = p + ((z >>> 1) ^ -(z & 1)); }
    const n = m.i, o = m.x; let t = 0; for (let i = 0; i < n; i++) { const a = t - (b[o + i] | b[o + n + i] << 8 | b[o + 2 * n + i] << 16); ix[i] = a; if (a >= t) t = a + 1; }
  } else {
    for (let i = 0; i < s.length; i += 12) s[i + 6] += s[i + 2]; for (let i = 18; i < v.length; i += 24) light4(v, i);
    const d = new Uint32Array(unplane(b, m.x, m.i, 4).buffer); let a = 0; for (let i = 0; i < m.i; i++) { const z = d[i]; a += (z >>> 1) ^ -(z & 1); ix[i] = a; }
  }
  return { v, ix };
}
const light4 = (v: Uint8Array, i: number): void => { v[i] += v[i + 1]; v[i + 2] += v[i + 1]; };
/** Lumière de nuit d'une tuile : rouge et bleu rangés relativement au vert. */
const nightBytes = (b: Uint8Array, o: number, n: number): Uint8Array<ArrayBuffer> => { const v = unplane(b, o, n, 4); for (let i = 0; i < v.length; i += 4) light4(v, i); return v; };

export async function loadArray(size: number, n: number, kind: 'a' | 'n', aniso: number, tick: () => void): Promise<THREE.DataArrayTexture> {
  const d = new Uint8Array(size * size * 4 * n); const cv = document.createElement('canvas'); cv.width = cv.height = size; const c = cv.getContext('2d', { willReadFrequently: true })!; let next = 0;
  const work = async () => { for (;;) { const i = next++; if (i >= n) return; const bm = await createImageBitmap(await (await fetch(`${TEX}${String(i).padStart(2, '0')}_${kind}.${kind === 'a' ? 'webp' : 'jpg'}`)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); c.drawImage(bm, 0, 0, size, size); d.set(c.getImageData(0, 0, size, size).data, i * size * size * 4); bm.close(); tick(); } };
  await Promise.all([work(), work(), work(), work()]);
  const t = new THREE.DataArrayTexture(d, size, size, n); t.format = THREE.RGBAFormat; t.colorSpace = kind === 'a' ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { (t.image as { data: unknown }).data = null; t.onUpdate = null as never; }; return t;
}
export const loadTex = (u: string, srgb = false): Promise<THREE.Texture> => new Promise((ok, no) => new THREE.TextureLoader().load(u, (t) => { t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; ok(t); }, undefined, () => no(new Error('image ' + u))));

type Swap = { c: Chunk; g: THREE.BufferGeometry[]; at: number; n: number; stride: number; k: number; name: string; day?: THREE.BufferAttribute | THREE.InterleavedBufferAttribute; night?: THREE.BufferAttribute };
interface Tile { c: THREE.Vector3; near: THREE.Mesh[]; far: THREE.Mesh[]; dec: THREE.Mesh[]; all: THREE.Object3D[] }
/** Lot de tuiles voisines : l'unité de chargement. */
interface Lot { i: number; ch: Chunk[]; x: number; y: number; tiles: Tile[]; swap: Swap[]; state: 'non' | 'charge' | 'oui'; dead: boolean; night: boolean; tries: number }
/** Rend la main à l'image suivante dès que la construction a pris plus de `budget` ms sur celle-ci. */
let slice = 0; export const pace = { budget: 4 };
const tour = async (): Promise<void> => { if (performance.now() - slice < pace.budget) return; await new Promise<void>((ok) => (document.hidden ? setTimeout(ok, 0) : requestAnimationFrame(() => ok()))); if (performance.now() - slice >= pace.budget) slice = performance.now(); };
const unzip = async (u: Uint8Array): Promise<Uint8Array> => new Uint8Array(await new Response(new Blob([u as BlobPart]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const bytes = async (u: string): Promise<Uint8Array> => { const r = await fetch(u); if (!r.ok) throw new Error(`${r.status} ${r.url}`); return new Uint8Array(await r.arrayBuffer()); };
export class World {
  idx!: Index; pages!: Pages; group = new THREE.Group(); near = windowGeometries(false); farG = windowGeometries(true); mats: Record<string, THREE.Material> = {}; wm = windowMaterial(); walls!: Float32Array; props!: Float32Array; trees!: Float32Array; /** Arbres du second plan, hors de la zone. */ woods!: Float32Array; far!: Far;
  private H!: Float32Array; private S!: Uint8Array; private pg!: THREE.DataTexture; private bakes: Record<string, THREE.Texture> = {}; private lots: Lot[] = []; private busy = 0; private isNight = false; private lent = false; private at = new THREE.Vector3(1e9, 0, 0); winDist = 130; /** Rayon de chargement, en mètres. */ reach = 900;
  async init(tick: () => void): Promise<void> {
    const [ix, hb, sf, wl, pr, tr, wo, far] = await Promise.all([getBin(BASE + 'monde.bin'), getBin(BASE + 'relief.bin'), this.pixels('surf.png'), ...['walls', 'props', 'trees', 'arbres_loin'].map((n) => getBin(BASE + n + '.bin')), Far.load()]) as [ArrayBuffer, ArrayBuffer, ImageData, ArrayBuffer, ArrayBuffer, ArrayBuffer, ArrayBuffer, Far];
    const I = this.idx = JSON.parse(new TextDecoder().decode(ix)) as Index, [x0, y0, w, h] = I.grid, id = new Int16Array(w * h).fill(-1), pt = new Uint8Array(w * h * 4); I.cells.forEach(([i, j], n) => { id[j * w + i] = n; pt.set([n % I.atlas, Math.floor(n / I.atlas), 255, 0], (j * w + i) * 4); }); this.pages = new Pages(x0, y0, w, h, I.atlas, id); this.far = far;
    this.pg = new THREE.DataTexture(pt, w, h, THREE.RGBAFormat); this.pg.minFilter = this.pg.magFilter = THREE.NearestFilter; this.pg.needsUpdate = true; G.tPG.value = this.pg; G.uAtl.value = I.atlas; G.uZone.value.set(x0, y0, w, h);
    const m = I.cells.length; this.H = relief(new Uint8Array(hb));
    this.S = new Uint8Array(m * 10000); for (let n = 0; n < m; n++) { const u = (n % I.atlas) * 100, v = Math.floor(n / I.atlas) * 100; for (let y = 0; y < 100; y++) for (let x = 0; x < 100; x++) this.S[n * 10000 + y * 100 + x] = sf.data[((v + y) * sf.width + u + x) * 4]; }
    [this.walls, this.props, this.trees, this.woods] = ([[wl, 5], [pr, 7], [tr, 7], [wo, 7]] as [ArrayBuffer, number][]).map(([a, k]) => floats(new Uint8Array(a), k)); for (let i = 0; i < I.lots; i++) this.lots.push({ i, ch: [], x: 0, y: 0, tiles: [], swap: [], state: 'non', dead: false, night: false, tries: 0 }); for (const c of I.chunks) this.lots[c.o[0]].ch.push(c);
    this.mats = { g: worldMaterial(true), b: worldMaterial(false), d: worldMaterial(false, true) }; tick();
  }
  private async bake(k: 'jour' | 'nuit'): Promise<THREE.Texture> { const [a, b] = await Promise.all([this.pixels(`sol_${k}.webp`), this.pixels(`sol_${k}_a.webp`)]); for (let i = 0; i < a.data.length; i += 4) a.data[i + 3] = b.data[i]; const t = new THREE.DataTexture(new Uint8Array(a.data.buffer), a.width, a.height, THREE.RGBAFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
  /** Passe la ville du jour à la nuit : autre lumière précalculée, chargée à la demande. */
  async setNight(on: boolean): Promise<void> {
    const k = on ? 'nuit' : 'jour'; this.bakes[k] ??= await this.bake(k); this.isNight = on;
    if (on) await Promise.all(this.lots.filter((l) => l.state === 'oui' && !l.night).map(async (l) => { const u = await bytes(`${BASE}nuit_${this.idx.tag}_${l.i}.bin`); for (const c of l.ch) { const d = await unzip(u.subarray(c.k[0], c.k[0] + c.k[1])); if (l.dead) return; this.nightOf(l, c, d); } l.night = true; }));
    for (const l of this.lots) if (l.state === 'oui') this.light(l); G.tBake.value = this.bakes[k];
  }
  private light(l: Lot): void { for (const s of l.swap) for (const g of s.g) g.setAttribute(s.name, (this.isNight && s.night ? s.night : s.day) as THREE.BufferAttribute); }
  private nightOf(l: Lot, c: Chunk, b: Uint8Array): void { let W: Uint8Array | undefined; for (const s of l.swap) if (s.c === c) { if (s.name === 'iB') { W ??= unplane(b, s.k, s.stride, 4); s.night = new THREE.InstancedBufferAttribute(W.slice(s.at * 4, (s.at + s.n) * 4), 4, true); } else s.night = new THREE.BufferAttribute(nightBytes(b, s.k, s.n), 4, true); } }
  async pixels(f: string): Promise<ImageData> { const bm = await createImageBitmap(await (await fresh(BASE + f)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height; const x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(bm, 0, 0); return x.getImageData(0, 0, bm.width, bm.height); }
  private dist(l: Lot, x: number, z: number): number { let d = 1e9; for (const c of l.ch) d = Math.min(d, Math.hypot(c.c[0] - x, c.c[1] + z)); return Math.max(0, d - 70); }
  /** Lots encore absents à moins de `R` mètres. */
  missing(x: number, z: number, R: number): number { return this.lots.filter((l) => l.state !== 'oui' && this.dist(l, x, z) < R).length; }
  /** Premier chargement : tout ce qui entoure le point de départ. */
  async load(at: THREE.Vector3, night: boolean, tick: () => void): Promise<void> { this.isNight = night; const L = this.lots.filter((l) => this.dist(l, at.x, at.z) < this.reach).sort((a, b) => this.dist(a, at.x, at.z) - this.dist(b, at.x, at.z)); this.first = L.length; let k = 0; const work = async () => { while (k < L.length) { await this.fetch(L[k++]); tick(); } }; await Promise.all([work(), work(), work(), work()]); const bad = L.filter((l) => l.state !== 'oui'); if (bad.length > L.length / 4) throw new Error('des morceaux de la ville sont introuvables'); this.lent = true; }
  first = 0;
  private async fetch(l: Lot): Promise<void> {
    l.state = 'charge'; l.dead = false; this.busy++;
    try { const N = this.isNight, [u, v] = await Promise.all([bytes(`${BASE}jour_${this.idx.tag}_${l.i}.bin`), N ? bytes(`${BASE}nuit_${this.idx.tag}_${l.i}.bin`) : null]); const Z = l.dead ? [] : await Promise.all(l.ch.map((c) => Promise.all([unzip(u.subarray(c.o[1], c.o[1] + c.o[2])), v ? unzip(v.subarray(c.k[0], c.k[0] + c.k[1])) : null]))); for (let i = 0; i < Z.length && !l.dead; i++) { await this.build(l, l.ch[i], ...Z[i]); Z[i] = null as never; }
      if (l.dead) { this.drop(l); return; } l.night = N; if (this.isNight && !N) { const w = await bytes(`${BASE}nuit_${this.idx.tag}_${l.i}.bin`); for (const c of l.ch) this.nightOf(l, c, await unzip(w.subarray(c.k[0], c.k[0] + c.k[1]))); l.night = true; } this.light(l); for (const t of l.tiles) { if (this.lent) await tour(); if (l.dead) { this.drop(l); return; } for (const o of t.all) this.group.add(o); } l.state = 'oui'; l.tries = 0; this.mark(l, 255);
    } catch (e) { this.drop(l); l.tries++; console.warn('lot', l.i, e); } finally { this.busy--; }
  }
  private mark(l: Lot, v: number): void { const d = this.pg.image.data as Uint8Array; for (const c of l.ch) { const i = Math.floor((c.c[0] - this.pages.x0) / 100), j = Math.floor((c.c[1] - this.pages.y0) / 100); if (this.pages.cell(i, j) >= 0 && c.m.some((m) => m.g === 'g')) d[(j * this.pages.w + i) * 4 + 3] = v; } this.pg.needsUpdate = true; }
  private drop(l: Lot): void { this.mark(l, 0); for (const t of l.tiles) for (const o of t.all) { this.group.remove(o); const g = (o as THREE.Mesh).geometry; for (const S of [...this.near, ...this.farG]) if (g.index === S.index) { g.index = null; for (const [k, a] of Object.entries(S.attributes)) if (g.attributes[k] === a) g.deleteAttribute(k); break; } g.dispose(); } l.tiles = []; l.swap = []; l.state = 'non'; l.night = false; }
  private async build(l: Lot, c: Chunk, b: Uint8Array, nb: Uint8Array | null): Promise<void> {
    const old = this.lent;
    const T = { c: new THREE.Vector3(c.c[0], 10, -c.c[1]), near: [] as THREE.Mesh[], far: [] as THREE.Mesh[], dec: [] as THREE.Mesh[], all: [] as THREE.Object3D[] };
    for (const m of c.m) {
      if (old) await tour(); if (l.dead) break;
      const { v, ix } = mesh(b, m, c.c, this.H, this.pages.at(c.c[0], c.c[1]) * 2601), s = new Int16Array(v.buffer);
      const g = new THREE.BufferGeometry(); // passe en Y vertical
      for (let i = 0; i < s.length; i += 12) { const y = s[i + 1]; s[i + 1] = s[i + 2]; s[i + 2] = -y; } const n8 = new Int8Array(v.buffer); for (let i = 6; i < n8.length; i += 24) { const y = n8[i + 1]; n8[i + 1] = n8[i + 2]; n8[i + 2] = -y; }
      const i16 = new THREE.InterleavedBuffer(s, 12), i8 = new THREE.InterleavedBuffer(n8, 24), u8 = new THREE.InterleavedBuffer(v, 24);
      // un seul tampon GPU par type de vue serait idéal ; three envoie une copie par vue, on sépare donc les attributs
      const P = new Int16Array(m.n * 4), U = new Int16Array(m.n * 2), N = new Int8Array(m.n * 4), C = new Uint8Array(m.n * 4), K = new Uint8Array(m.n * 4); for (let i = 0; i < m.n; i++) { P[i * 4] = s[i * 12]; P[i * 4 + 1] = s[i * 12 + 1]; P[i * 4 + 2] = s[i * 12 + 2]; U[i * 2] = s[i * 12 + 5]; U[i * 2 + 1] = s[i * 12 + 6]; for (let q = 0; q < 4; q++) { N[i * 4 + q] = n8[i * 24 + 6 + q]; C[i * 4 + q] = v[i * 24 + 14 + q]; K[i * 4 + q] = v[i * 24 + 18 + q]; } } void i16; void i8; void u8;
      g.setAttribute('position', new THREE.BufferAttribute(P, 4)); const na = new THREE.BufferAttribute(N, 4, true); g.setAttribute('nl', na); g.setAttribute('normal', na); g.setAttribute('col', new THREE.BufferAttribute(C, 4, true)); if (m.g !== 'g') { g.setAttribute('tuv', new THREE.BufferAttribute(U, 2)); g.setAttribute('bk', new THREE.BufferAttribute(K, 4, true)); } g.setIndex(new THREE.BufferAttribute(ix, 1)); if (m.k >= 0) l.swap.push({ c, g: [g], at: 0, n: m.n, stride: m.n, k: m.k, name: 'bk', day: g.attributes.bk as THREE.BufferAttribute });
      g.boundingBox = new THREE.Box3(new THREE.Vector3(-13200, m.z[0] * 256, -13200), new THREE.Vector3(13200, m.z[1] * 256, 13200)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      const o = new THREE.Mesh(g, this.mats[m.g]); o.position.set(c.c[0], c.c[2], -c.c[1]); o.scale.setScalar(1 / 256); o.castShadow = m.g !== 'd'; o.receiveShadow = true; if (m.g === 'd') { o.renderOrder = 1; T.dec.push(o); } o.matrixAutoUpdate = false; o.updateMatrix(); T.all.push(o); if (m.q < m.i) { o.onBeforeShadow = () => g.setDrawRange(0, m.q); o.onBeforeRender = (_r, _s, cam) => g.setDrawRange(0, Math.hypot(cam.matrixWorld.elements[12] - c.c[0], cam.matrixWorld.elements[14] + c.c[1]) < 190 ? m.i : m.q); } for (const a of Object.values(g.attributes)) (a as THREE.BufferAttribute).onUpload(function (this: { array: unknown }) { this.array = null; } as never);
    }
    if (old) await tour(); if (c.w && !l.dead) {
      const n = c.w.n, f = new Float32Array(unplane(b, c.w.f, n, 32).buffer), q = unplane(b, c.w.c, n, 12); let o = 0;
      const A = new THREE.InstancedInterleavedBuffer(f, 8), Q = new THREE.InstancedInterleavedBuffer(q, 12); const iP = new THREE.InterleavedBufferAttribute(A, 4, 0), iS = new THREE.InterleavedBufferAttribute(A, 4, 4), iA = new THREE.InterleavedBufferAttribute(Q, 4, 0, true), iF = new THREE.InterleavedBufferAttribute(Q, 4, 4, true), iB = new THREE.InterleavedBufferAttribute(Q, 4, 8, true); void iP; void iS; void iA; void iF; void iB;
      c.w.t.forEach((cnt, t) => {
        if (!cnt) return; const F = f.slice(o * 8, (o + cnt) * 8), C = q.slice(o * 12, (o + cnt) * 12), sw: Swap = { c, g: [], at: o, n: cnt, stride: n, k: c.w!.k, name: 'iB' }; l.swap.push(sw); o += cnt; const a = new THREE.InstancedInterleavedBuffer(F, 8), e = new THREE.InstancedInterleavedBuffer(C, 12); let z0 = 1e9, z1 = -1e9; for (let i = 0; i < cnt; i++) { z0 = Math.min(z0, F[i * 8 + 2]); z1 = Math.max(z1, F[i * 8 + 2] + F[i * 8 + 5]); }
        for (const [src, list] of [[this.near, T.near], [this.farG, T.far]] as const) {
          const g = new THREE.InstancedBufferGeometry(), s = src[t]; g.index = s.index; for (const k of Object.keys(s.attributes)) g.setAttribute(k, s.attributes[k]); g.setAttribute('iP', new THREE.InterleavedBufferAttribute(a, 4, 0)); g.setAttribute('iS', new THREE.InterleavedBufferAttribute(a, 4, 4)); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(e, 4, 0, true)); g.setAttribute('iF', new THREE.InterleavedBufferAttribute(e, 4, 4, true)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(e, 4, 8, true)); if (!g.attributes.normal) g.setAttribute('normal', g.attributes.position); g.instanceCount = cnt; sw.g.push(g); sw.day ??= g.attributes.iB as THREE.InterleavedBufferAttribute;
          g.boundingSphere = new THREE.Sphere(new THREE.Vector3(c.c[0], (z0 + z1) / 2, -c.c[1]), 76 + (z1 - z0) / 2); const m = new THREE.Mesh(g, this.wm); m.receiveShadow = true; m.castShadow = false; m.matrixAutoUpdate = false; m.visible = false; T.all.push(m); list.push(m);
        }
      });
    }
    if (nb) this.nightOf(l, c, nb); l.tiles.push(T); this.see(T);
  }
  /** Altitude du sol naturel ou de la chaussée (x est, z sud), hors ponts. Hors de la zone : relief lointain. */
  ground(x: number, z: number): number { const P = this.pages, a = (x - P.x0) / 100, b = (-z - P.y0) / 100, i0 = Math.floor(a), j0 = Math.floor(b), n = P.cell(i0, j0); if (n < 0) return this.far.ground(x, z); const p = Math.min(49.9999, (a - i0) * 50), q = Math.min(49.9999, (b - j0) * 50), i = p | 0, j = q | 0, u = p - i, v = q - j, H = this.H, k = n * 2601 + j * 51 + i; return (H[k] * (1 - u) + H[k + 1] * u) * (1 - v) + (H[k + 51] * (1 - u) + H[k + 52] * u) * v; }
  /** Nature du sol : 1 chaussée, 2 pavé, 3 trottoir, 4 herbe, 5 bois, 6 eau, 0 rien. */
  kind(x: number, y: number): number { const P = this.pages, a = x - P.x0, b = y - P.y0, i = Math.floor(a / 100), j = Math.floor(b / 100), n = P.cell(i, j); return n < 0 ? 0 : this.S[n * 10000 + Math.min(99, Math.floor(b - j * 100)) * 100 + Math.min(99, Math.floor(a - i * 100))]; }
  private see(t: Tile): void { const p = this.at, d = Math.max(0, Math.hypot(t.c.x - p.x, t.c.z - p.z) - 60), n = d < this.winDist, f = !n && d < 1500; for (const m of t.near) m.visible = n; for (const m of t.far) m.visible = f; for (const m of t.dec) m.visible = d < 420; }
  /** Fenêtres visibles, puis chargement devant soi et oubli derrière. `vx, vz` : vitesse. */
  update(p: THREE.Vector3, vx = 0, vz = 0): void {
    this.at.copy(p); for (const l of this.lots) if (l.state === 'oui') for (const t of l.tiles) this.see(t); this.far.update(p); if (!this.lent) return;
    let best: Lot | null = null, bd = 1e9; const ax = p.x + vx * 12, az = p.z + vz * 12; for (const l of this.lots) { const d = Math.min(this.dist(l, p.x, p.z), this.dist(l, ax, az) + 60); if (l.state === 'non' && l.tries < 4 && d < this.reach && d < bd) { bd = d; best = l; } else if (d > this.reach + 350) { if (l.state === 'oui') this.drop(l); else if (l.state === 'charge') l.dead = true; } else if (l.state === 'charge') l.dead = false; }
    if (best && this.busy < (bd < 250 ? 3 : 2)) void this.fetch(best);
  }
  get stats(): string { return `${this.lots.filter((l) => l.state === 'oui').length}/${this.lots.length} lots, ${this.busy} en cours`; }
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
/** Lointain : relief drapé de la photo aérienne, en dalles de 1 km à trois finesses ; s'efface sous les tuiles chargées. */
const FX = 73250 - 77250, FY = 80264 - 75000, FW = 1536, FH = 1408, FT = 128;
export class Far {
  group = new THREE.Group(); private T!: Int16Array; private D!: Uint8Array; private lod: THREE.BufferAttribute[] = []; private cx: { m: THREE.Mesh; x: number; z: number; l: number }[] = [];
  static async load(): Promise<Far> { const f = new Far(), [a, b] = await Promise.all([getBin(BASE + 'loin.bin'), getBin(BASE + 'loin_d.bin')]); const q = new Int16Array(unplane(new Uint8Array(a), 0, FW * FH, 2).buffer); for (let j = 0, k = 0; j < FH; j++) { let s = 0; for (let i = 0; i < FW; i++, k++) { s = (s + q[k]) << 16 >> 16; q[k] = s; } } f.T = q; f.D = new Uint8Array(b); return f; }
  ground(x: number, z: number): number { const a = Math.max(0, Math.min(FW - 1.001, (x - FX) / 8 - 0.5)), b = Math.max(0, Math.min(FH - 1.001, (FY + z) / 8 - 0.5)), i = a | 0, j = b | 0, u = a - i, v = b - j, T = this.T, k = j * FW + i; return ((T[k] * (1 - u) + T[k + 1] * u) * (1 - v) + (T[k + FW] * (1 - u) + T[k + FW + 1] * u) * v) / 50; }
  async init(): Promise<this> {
    const N = FT + 1, V = N * N; for (const s of [1, 2, 4]) { const I: number[] = []; for (let j = 0; j < FT; j += s) for (let i = 0; i < FT; i += s) { const a = j * N + i; I.push(a, a + N * s, a + N * s + s, a, a + N * s + s, a + s); } const e = (k: number) => [k, FT * N + k, k * N, k * N + FT]; for (let k = 0; k < FT; k += s) for (let w = 0; w < 4; w++) { const a = e(k)[w], b = e(k + s)[w], c = V + w * N + k, d = c + s; I.push(a, c, d, a, d, b); } this.lod.push(new THREE.BufferAttribute(new Uint16Array(I), 1)); }
    const t = await loadTex(BASE + 'loin.webp', true); t.anisotropy = 8; const m = new THREE.MeshLambertMaterial({ map: t, color: 0xb8b4a4, side: THREE.DoubleSide });
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, G);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PAGES}attribute float dz; varying vec2 vEN; varying vec3 vPw;`).replace('#include <begin_vertex>', 'vec3 transformed = position; { vec2 en = vec2(position.x, -position.z), f; float l = 0.0; for (int k = 0; k < 9; k++) l = max(l, pageOf(en + vec2(k % 3 - 1, k / 3 - 1) * 45.0, f).w); vEN = en; transformed.y += l > 0.5 ? -0.4 : dz; vPw = transformed; }');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${PAGES}uniform float uNight; varying vec2 vEN; varying vec3 vPw;`).replace('#include <map_fragment>', '{ vec2 f; if (pageOf(vEN, f).w > 0.5) discard; }\n#include <map_fragment>\n { float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, 1.25) * vec3(1.05, 1.0, 0.82) * 0.8; }').replace('#include <opaque_fragment>', `if (uNight > 0.5) { vec3 a = diffuseColor.rgb; float urb = smoothstep(0.02, -0.03, a.g - max(a.r, a.b) * 1.02) * smoothstep(0.10, 0.22, a.r); vec2 q = vEN * 0.0717, id = floor(q), f = fract(q) - 0.5; float h = fract(sin(dot(id, vec2(12.9898, 78.233))) * 43758.5453), h2 = fract(h * 57.31); f -= (vec2(h, h2) - 0.5) * 0.6; float px = max(length(fwidth(q)), 0.001), s = smoothstep(0.10 + px, 0.0, length(f)) / (1.0 + px * 2.5); vec3 nf = normalize(cross(dFdx(vPw), dFdy(vPw))); s *= smoothstep(0.90, 0.98, abs(nf.y)); outgoingLight = a * vec3(0.10, 0.17, 0.30) * 0.32 + (h2 > 0.35 ? vec3(1.0, 0.66, 0.34) : vec3(1.0, 0.86, 0.68)) * s * step(0.45, h) * urb * 5.0; }\n#include <opaque_fragment>`); };
    const T = this.T, D = this.D, at = (i: number, j: number) => T[Math.min(FH - 1, j) * FW + Math.min(FW - 1, i)] / 50;
    for (let tj = 0; tj < FH / FT; tj++) for (let ti = 0; ti < FW / FT; ti++) {
      const P = new Float32Array((V + 4 * N) * 3), U = new Float32Array((V + 4 * N) * 2), R = new Int8Array((V + 4 * N) * 4), Z = new Float32Array(V + 4 * N); let lo = 1e9, hi = -1e9; const put = (o: number, i: number, j: number, sk: number) => { const a = ti * FT + i, b = tj * FT + j, y = at(a, b), k = Math.min(FH - 1, b) * FW + Math.min(FW - 1, a), gx = (at(a + 1, b) - at(Math.max(0, a - 1), b)) / 16, gz = (at(a, b + 1) - at(a, Math.max(0, b - 1))) / 16, l = Math.hypot(gx, 1, gz); P.set([FX + (a + 0.5) * 8, y - sk, -(FY - (b + 0.5) * 8)], o * 3); U.set([(a + 0.5) / FW, 1 - (b + 0.5) / FH], o * 2); R.set([-gx / l * 127, 127 / l, -gz / l * 127, 0], o * 4); Z[o] = D[k] / 5; lo = Math.min(lo, y); hi = Math.max(hi, y + D[k] / 5); };
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) put(j * N + i, i, j, 0); for (let k = 0; k < N; k++) { put(V + k, k, 0, 14); put(V + N + k, k, FT, 14); put(V + 2 * N + k, 0, k, 14); put(V + 3 * N + k, FT, k, 14); }
      const g = new THREE.BufferGeometry(), x = FX + (ti + 0.5) * 1024, z = -FY + (tj + 0.5) * 1024; g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setAttribute('normal', new THREE.BufferAttribute(R, 4, true)); g.setAttribute('dz', new THREE.BufferAttribute(Z, 1)); g.setIndex(this.lod[2]); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, (lo + hi) / 2, z), Math.hypot(730, (hi - lo) / 2 + 20)); const o = new THREE.Mesh(g, m); o.matrixAutoUpdate = false; this.group.add(o); this.cx.push({ m: o, x, z, l: 2 });
    } return this;
  }
  update(p: THREE.Vector3): void { for (const c of this.cx) { const d = Math.max(Math.abs(c.x - p.x), Math.abs(c.z - p.z)) - 512, l = d < 700 ? 0 : d < 2300 ? 1 : 2; if (l !== c.l) { c.l = l; c.m.geometry.setIndex(this.lod[l]); } } }
}
