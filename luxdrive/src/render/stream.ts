// Streaming géographique : régions (4 km) téléchargées puis tuiles (512 m) maillées à trois niveaux
// de détail, préchargées dans la direction du véhicule et libérées au-delà d'une hystérésis.
import * as T from 'three';
import { REGION, TILE, type Region } from '../core/format.ts';
import { World } from '../core/surface.ts';
import type { Geo, TileMesh } from '../core/mesh.ts';
import { groundMaterial, markMaterial, railMaterial, roadMaterial, roofMaterial, structMaterial, wallMaterial } from './materials.ts';

export interface Manifest {
  version: string; bounds: [number, number, number, number]; regions: Record<string, [string, number]>; attribution: string; built: string;
  far: [string, number]; farTex: [string, number]; farGrid: { x0: number; y0: number; step: number; w: number; h: number };
  graph: [string, number]; graphIdx: Record<string, [number, number]>; graphN: [number, number]; search: [string, number]; addr: [string, number]; wgs: [number[], number[]];
}
export interface TileObj { key: string; X: number; Y: number; lod: number; want: number; group: T.Group | null; tex: T.Texture | null; lcTex: T.Texture | null; mesh: TileMesh | null; busy: number; born: number }
interface Reg { key: string; state: 0 | 1 | 2 | 3; seen: number; tries: number }

export const ORIGIN = 1024;

export class Stream {
  readonly world = new World();
  readonly root = new T.Group();
  readonly tiles = new Map<string, TileObj>();
  readonly regs = new Map<string, Reg>();
  OE = 0; ON = 0;                                     // origine flottante (multiples de 1024 m)
  radius = [560, 1250, 3300]; far = 3000;
  stats = { bytes: 0, tiles: 0, regions: 0, queue: 0, ms: 0 };
  onRegion: ((R: Region) => void) | null = null; onDrop: ((key: string) => void) | null = null; onTile: ((t: TileObj, on: boolean) => void) | null = null;
  private man: Manifest; private base: string; private workers: Worker[] = []; private load: number[] = [];
  private jobs = new Map<number, { t: TileObj; lod: number; w: number }>(); private id = 0; private now = 0;
  private mat = { road: roadMaterial(), mark: markMaterial(), wall: wallMaterial(), struct: structMaterial(), rail: railMaterial() };
  private blankLc: T.Texture;

  constructor(base: string, man: Manifest) {
    this.base = base; this.man = man;
    const n = Math.max(2, Math.min(3, (navigator.hardwareConcurrency || 4) - 1));
    for (let i = 0; i < n; i++) {
      const w = new Worker(new URL('../worker.ts', import.meta.url), { type: 'module' });
      w.onmessage = (e) => this.message(e.data, i); w.onerror = (e) => console.error('worker', e.message);
      this.workers.push(w); this.load.push(0);
    }
    this.blankLc = new T.DataTexture(new Uint8Array([0]), 1, 1, T.RedFormat); this.blankLc.needsUpdate = true;
  }
  private who(key: string): number { const [a, b] = key.split('_').map(Number); return (a + b * 2) % this.workers.length; }

  /** Recentre la scène près du joueur : les coordonnées de rendu restent petites et précises. */
  recenter(E: number, N: number): boolean {
    if (Math.abs(E - this.OE) < 1100 && Math.abs(N - this.ON) < 1100) return false;
    this.OE = Math.round(E / ORIGIN) * ORIGIN; this.ON = Math.round(N / ORIGIN) * ORIGIN;
    for (const t of this.tiles.values()) if (t.group) this.place(t);
    return true;
  }
  private place(t: TileObj): void { t.group!.position.set(t.X * TILE - this.OE, 0, -(t.Y * TILE - this.ON)); t.group!.updateMatrix(); t.group!.updateMatrixWorld(true); }

  update(E: number, N: number, vE: number, vN: number, dt: number): void {
    this.now += dt;
    // centre d'intérêt avancé dans la direction du mouvement (jusqu'à 14 s de trajet)
    const sp = Math.hypot(vE, vN), la = Math.min(sp * 14, 700), aE = E + (sp > 2 ? vE / sp * la : 0), aN = N + (sp > 2 ? vN / sp * la : 0);
    const R2 = this.radius[2];
    for (const [cx, cy, r] of [[E, N, R2], [E + vE * 45, N + vN * 45, 700]] as [number, number, number][])
      for (let ry = Math.floor((cy - r) / REGION); ry <= Math.floor((cy + r) / REGION); ry++) for (let rx = Math.floor((cx - r) / REGION); rx <= Math.floor((cx + r) / REGION); rx++) this.need(`${rx}_${ry}`);
    for (const g of [...this.regs.values()]) if (this.now - g.seen > 20 && g.state >= 2) {
      const [rx, ry] = g.key.split('_').map(Number);
      this.regs.delete(g.key); this.world.remove(g.key); this.workers[this.who(g.key)].postMessage({ t: 'drop', key: g.key }); this.onDrop?.(g.key);
      for (const t of [...this.tiles.values()]) if (Math.floor(t.X / 8) === rx && Math.floor(t.Y / 8) === ry) this.free(t);
    }
    const lodAt = (X: number, Y: number, slack: number) => {
      const d = (px: number, py: number) => Math.hypot(Math.max(X * TILE - px, 0, px - X * TILE - TILE), Math.max(Y * TILE - py, 0, py - Y * TILE - TILE));
      const a = Math.min(d(E, N), d(aE, aN) + 60), b = d(E, N);
      return a < this.radius[0] - TILE * 0.55 + slack ? 0 : a < this.radius[1] - TILE * 0.4 + slack ? 1 : b < R2 + slack ? 2 : 3;
    };
    const wantList: { t: TileObj; p: number }[] = [];
    const x0 = Math.floor((E - R2) / TILE), x1 = Math.floor((E + R2) / TILE), y0 = Math.floor((N - R2) / TILE), y1 = Math.floor((N + R2) / TILE);
    for (let Y = y0; Y <= y1; Y++) for (let X = x0; X <= x1; X++) {
      const g = this.regs.get(`${Math.floor(X / 8)}_${Math.floor(Y / 8)}`);
      if (!g || g.state !== 2) continue;
      const l = lodAt(X, Y, 0); if (l > 2) continue;
      const key = X + '_' + Y; let t = this.tiles.get(key);
      if (!t) { t = { key, X, Y, lod: 9, want: l, group: null, tex: null, lcTex: null, mesh: null, busy: 0, born: 0 }; this.tiles.set(key, t); }
      // hystérésis : une tuile ne redescend en détail que nettement au-delà du seuil
      t.want = l <= t.lod ? l : Math.max(t.lod, lodAt(X, Y, -120)) === t.lod ? t.lod : l;
      if (t.want !== t.lod && !t.busy) { const dx = (X + 0.5) * TILE - aE, dy = (Y + 0.5) * TILE - aN; wantList.push({ t, p: Math.hypot(dx, dy) + (t.lod === 9 ? -900 : t.want > t.lod ? 2500 : 0) }); }
    }
    for (const t of [...this.tiles.values()]) if (lodAt(t.X, t.Y, 260) > 2) this.free(t);
    wantList.sort((a, b) => a.p - b.p);
    for (const { t } of wantList) {
      const w = this.who(`${Math.floor(t.X / 8)}_${Math.floor(t.Y / 8)}`);
      if (this.load[w] >= 3) continue;
      const id = ++this.id; t.busy = id; this.jobs.set(id, { t, lod: t.want, w }); this.load[w]++;
      this.workers[w].postMessage({ t: 'tile', id, key: `${Math.floor(t.X / 8)}_${Math.floor(t.Y / 8)}`, tx: ((t.X % 8) + 8) % 8, ty: ((t.Y % 8) + 8) % 8, lod: t.want, tex: !t.tex });
    }
    // rayon réellement couvert : le terrain lointain se tient dessous
    let cov = R2; if (wantList.length > 40) cov = Math.max(900, this.stats.queue > 80 ? 900 : 1800);
    this.far += (cov - this.far) * Math.min(1, dt * 1.5);
    this.stats.queue = wantList.length + this.jobs.size; this.stats.tiles = this.tiles.size; this.stats.regions = this.world.regions.size;
  }

  private need(key: string): void {
    const f = this.man.regions[key]; if (!f) return;
    let g = this.regs.get(key);
    if (!g) { g = { key, state: 0, seen: 0, tries: 0 }; this.regs.set(key, g); }
    g.seen = this.now;
    if (g.state === 0) { g.state = 1; this.workers[this.who(key)].postMessage({ t: 'load', key, url: new URL(this.base + f[0], location.href).href }); }
  }

  private message(m: { t: string; key: string; R: Region; id: number; mesh: TileMesh | null; img: ImageBitmap | null; ms: number; err: string }, _w: number): void {
    if (m.t === 'region') {
      const g = this.regs.get(m.key); if (!g) return;
      g.state = 2; this.world.add(m.R); this.stats.bytes += this.man.regions[m.key][1]; this.onRegion?.(m.R);
    } else if (m.t === 'fail') {
      const g = this.regs.get(m.key); console.warn('région', m.key, m.err);
      if (g) { g.state = 3; if (g.tries++ < 6) setTimeout(() => { if (g.state === 3) { g.state = 0; } }, 800 * 2 ** g.tries); }
    } else if (m.t === 'tile') {
      const j = this.jobs.get(m.id); this.jobs.delete(m.id); if (!j) return;
      this.load[j.w]--; const t = j.t;
      if (this.tiles.get(t.key) !== t || !m.mesh) { m.img?.close(); t.busy = 0; return; }
      t.busy = 0; this.stats.ms = this.stats.ms * 0.9 + (m.ms ?? 0) * 0.1; this.install(t, j.lod, m.mesh, m.img);
    }
  }

  private install(t: TileObj, lod: number, m: TileMesh, img: ImageBitmap | null): void {
    if (img) {
      t.tex = new T.Texture(img); t.tex.flipY = false; t.tex.colorSpace = T.SRGBColorSpace; t.tex.anisotropy = 8;
      t.tex.generateMipmaps = true; t.tex.minFilter = T.LinearMipmapLinearFilter; t.tex.needsUpdate = true;
      t.tex.onUpdate = () => { img.close(); if (t.tex) t.tex.onUpdate = null; };
    }
    if (m.lc && !t.lcTex) { t.lcTex = new T.DataTexture(m.lc as Uint8Array<ArrayBuffer>, 128, 128, T.RedFormat); t.lcTex.minFilter = t.lcTex.magFilter = T.NearestFilter; t.lcTex.needsUpdate = true; }
    const old = t.group, g = new T.Group(); g.matrixAutoUpdate = false;
    const add = (q: Geo | undefined, mat: T.Material, cast: boolean, recv: boolean, order = 0) => {
      if (!q) return;
      const b = new T.BufferGeometry();
      b.setAttribute('position', new T.BufferAttribute(q.pos, 3));
      if (q.nor) b.setAttribute('normal', new T.BufferAttribute(q.nor, q.nor.length / (q.pos.length / 3), true));
      if (q.uv) b.setAttribute('uv', new T.BufferAttribute(q.uv, 2));
      if (q.aux) b.setAttribute('aux', new T.BufferAttribute(q.aux, 1));
      b.setIndex(new T.BufferAttribute(q.pos.length / 3 < 65536 ? new Uint16Array(q.idx) : q.idx, 1));
      const o = new T.Mesh(b, mat); o.castShadow = cast && lod < 2; o.receiveShadow = recv && lod < 2; o.renderOrder = order; o.matrixAutoUpdate = false; g.add(o);
    };
    const gm = groundMaterial(t.tex, t.lcTex ?? this.blankLc, lod < 2), rm = roofMaterial(t.tex); g.userData.own = [gm, rm];
    add(m.terrain, gm, false, true); add(m.roads, this.mat.road, false, true, 1); add(m.marks, this.mat.mark, false, true, 2);
    add(m.walls, this.mat.wall, true, true); add(m.roofs, rm, true, true); add(m.struct, this.mat.struct, true, true); add(m.rail, this.mat.rail, false, true, 1);
    if (old) { this.onTile?.(t, false); this.root.remove(old); this.dispose(old); }
    t.group = g; t.lod = lod; t.mesh = { trees: m.trees, lamps: m.lamps, signs: m.signs, terrain: undefined as never }; t.born = this.now;
    this.place(t); g.updateMatrixWorld(true); this.root.add(g); this.onTile?.(t, true);
  }
  private dispose(g: T.Group): void { for (const o of g.children) (o as T.Mesh).geometry.dispose(); for (const m of g.userData.own as T.Material[]) m.dispose(); }
  private free(t: TileObj): void {
    if (t.group) { this.onTile?.(t, false); this.root.remove(t.group); this.dispose(t.group); }
    t.tex?.dispose(); t.lcTex?.dispose(); this.tiles.delete(t.key);
  }
  /** Prêt à jouer : région décodée et tuiles proches affichées. */
  ready(E: number, N: number): number {
    let n = 0, ok = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const x = E + i * 420, y = N + j * 420, k = `${Math.floor(x / REGION)}_${Math.floor(y / REGION)}`;
      if (!this.man.regions[k]) continue; n++;
      const t = this.tiles.get(Math.floor(x / TILE) + '_' + Math.floor(y / TILE)); if (t?.group && (i || j || t.lod === 0)) ok++;
    }
    return n ? ok / n : 1;
  }
}
