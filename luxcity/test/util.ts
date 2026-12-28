// Monde sans rendu : mêmes fichiers que le jeu, lus depuis le disque.
import { readFileSync } from 'node:fs'; import { gunzipSync, inflateSync } from 'node:zlib';
import { Phys } from '../src/phys.ts'; import { unplane, type Index, type World } from '../src/world.ts';
const D = new URL('../public/w/', import.meta.url);
export const raw = (f: string) => readFileSync(new URL(f, D));
const f32 = (f: string) => { const b = raw(f); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
/** PNG 8 bits, un canal. */
export function gray(f: string): { w: number; h: number; d: Uint8Array } {
  const b = raw(f); let p = 8, w = 0, h = 0, ch = 1; const Z: Buffer[] = []; while (p < b.length) { const n = b.readUInt32BE(p), t = b.toString('latin1', p + 4, p + 8), q = b.subarray(p + 8, p + 8 + n); if (t === 'IHDR') { w = q.readUInt32BE(0); h = q.readUInt32BE(4); ch = ({ 0: 1, 2: 3, 6: 4 } as Record<number, number>)[q[9]]; } if (t === 'IDAT') Z.push(q); p += n + 12; }
  const r = inflateSync(Buffer.concat(Z)), s = w * ch, o = new Uint8Array(s * h); for (let y = 0; y < h; y++) { const f0 = r[y * (s + 1)]; for (let x = 0; x < s; x++) { const a = x >= ch ? o[y * s + x - ch] : 0, u = y ? o[(y - 1) * s + x] : 0, c = x >= ch && y ? o[(y - 1) * s + x - ch] : 0; let v = 0; if (f0 === 1) v = a; else if (f0 === 2) v = u; else if (f0 === 3) v = (a + u) >> 1; else if (f0 === 4) { const e = a + u - c, pa = Math.abs(e - a), pb = Math.abs(e - u), pc = Math.abs(e - c); v = pa <= pb && pa <= pc ? a : pb <= pc ? u : c; } o[y * s + x] = r[y * (s + 1) + 1 + x] + v; } }
  const d = new Uint8Array(w * h); for (let i = 0; i < d.length; i++) d[i] = o[i * ch]; return { w, h, d };
}
export function world(): { ph: Phys; idx: Index; W: World } {
  const idx = JSON.parse(raw('index.json').toString()) as Index, [w, h] = idx.h, q = new Int16Array(unplane(new Uint8Array(gunzipSync(raw('height.bin'))), 0, w * h, 2).buffer), H = new Float32Array(w * h); for (let j = 0, k = 0; j < h; j++) { let a = 0; for (let i = 0; i < w; i++, k++) { a = (a + q[k]) << 16 >> 16; H[k] = a / 200; } }
  const W = { idx, height: H, surf: gray('surf.png').d, walls: f32('walls.bin'), props: f32('props.bin'), trees: f32('trees.bin'), ground(x: number, z: number) { const Z = idx.zone, s = idx.step, a = Math.max(0, Math.min(w - 1.001, (x - Z[0]) / s)), b = Math.max(0, Math.min(h - 1.001, (-z - Z[1]) / s)), i = a | 0, j = b | 0, u = a - i, v = b - j, k = j * w + i; return (H[k] * (1 - u) + H[k + 1] * u) * (1 - v) + (H[k + w] * (1 - u) + H[k + w + 1] * u) * v; } } as unknown as World;
  return { ph: new Phys(W), idx, W };
}
