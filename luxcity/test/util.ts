// Monde sans rendu : mêmes fichiers que le jeu, lus depuis le disque.
import { readFileSync } from 'node:fs'; import { gunzipSync, inflateSync } from 'node:zlib';
import { Phys } from '../src/phys.ts'; import { Pages, World, unplane, type Index } from '../src/world.ts';
const D = new URL('../public/w/', import.meta.url);
export const raw = (f: string) => readFileSync(new URL(f, D));
const f32 = (f: string) => { const b = raw(f); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
/** PNG 8 bits, un canal. */
export function gray(f: string): { w: number; h: number; d: Uint8Array } {
  const b = raw(f); let p = 8, w = 0, h = 0, ch = 1; const Z: Buffer[] = []; while (p < b.length) { const n = b.readUInt32BE(p), t = b.toString('latin1', p + 4, p + 8), q = b.subarray(p + 8, p + 8 + n); if (t === 'IHDR') { w = q.readUInt32BE(0); h = q.readUInt32BE(4); ch = ({ 0: 1, 2: 3, 6: 4 } as Record<number, number>)[q[9]]; } if (t === 'IDAT') Z.push(q); p += n + 12; }
  const r = inflateSync(Buffer.concat(Z)), s = w * ch, o = new Uint8Array(s * h); for (let y = 0; y < h; y++) { const f0 = r[y * (s + 1)]; for (let x = 0; x < s; x++) { const a = x >= ch ? o[y * s + x - ch] : 0, u = y ? o[(y - 1) * s + x] : 0, c = x >= ch && y ? o[(y - 1) * s + x - ch] : 0; let v = 0; if (f0 === 1) v = a; else if (f0 === 2) v = u; else if (f0 === 3) v = (a + u) >> 1; else if (f0 === 4) { const e = a + u - c, pa = Math.abs(e - a), pb = Math.abs(e - u), pc = Math.abs(e - c); v = pa <= pb && pa <= pc ? a : pb <= pc ? u : c; } o[y * s + x] = r[y * (s + 1) + 1 + x] + v; } }
  const d = new Uint8Array(w * h); for (let i = 0; i < d.length; i++) d[i] = o[i * ch]; return { w, h, d };
}
export const gun = (f: string) => new Uint8Array(gunzipSync(raw(f)));
/** La classe du jeu, remplie sans navigateur : mêmes méthodes `ground`, `kind`, `pages`. */
export function world(): { ph: Phys; idx: Index; W: World } {
  const idx = JSON.parse(Buffer.from(gun('monde.bin')).toString()) as Index, [x0, y0, w, h] = idx.grid, id = new Int16Array(w * h).fill(-1); idx.cells.forEach(([i, j], n) => { id[j * w + i] = n; });
  const m = idx.cells.length, q = new Int16Array(unplane(gun('relief.bin'), 0, m * 2601, 2).buffer), H = new Float32Array(m * 2601); for (let c = 0, k = 0; c < m; c++) { let a = 0; for (let i = 0; i < 2601; i++, k++) { a = (a + q[k]) << 16 >> 16; H[k] = a / 200; } }
  const g = gray('surf.png'), S = new Uint8Array(m * 10000); for (let n = 0; n < m; n++) { const u = (n % idx.atlas) * 100, v = Math.floor(n / idx.atlas) * 100; for (let y = 0; y < 100; y++) for (let x = 0; x < 100; x++) S[n * 10000 + y * 100 + x] = g.d[(v + y) * g.w + u + x]; }
  const W = Object.assign(Object.create(World.prototype), { idx, pages: new Pages(x0, y0, w, h, idx.atlas, id), H, S, walls: f32('walls.bin'), props: f32('props.bin'), trees: f32('trees.bin'), far: { ground: () => 0 } }) as World; return { ph: new Phys(W), idx, W };
}
/** Contenu brut d'une tuile. */
export const chunk = (c: Index['chunks'][number], night = false): Uint8Array => { const o = night ? [c.o[0], ...c.k] : c.o, f = `${night ? 'nuit' : 'jour'}_${tag}_${o[0]}.bin`; let b = lots.get(f); if (!b) lots.set(f, b = raw(f)); return new Uint8Array(gunzipSync(b.subarray(o[1], o[1] + o[2]))); };
const lots = new Map<string, Buffer>(), tag = (JSON.parse(Buffer.from(gun('monde.bin')).toString()) as Index).tag;
