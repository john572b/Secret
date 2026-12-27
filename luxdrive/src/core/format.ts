// Décodage du format de région « LXR1 » produit par pipeline/s07_pack.py.
// Aucune dépendance au DOM : utilisé par le worker, le fil principal et les tests Node.

export const REGION = 4096;
export const TILE = 512;
export const TPR = REGION / TILE;
export const CELL = 16;                       // maille des index spatiaux (m)
export const GN = REGION / CELL;

export const CLS = {
  motorway: 0, motorway_link: 1, trunk: 2, trunk_link: 3, primary: 4, primary_link: 5, secondary: 6, secondary_link: 7,
  tertiary: 8, tertiary_link: 9, unclassified: 10, residential: 11, living_street: 12, service: 13, track: 14, road: 15, busway: 16, raceway: 17,
} as const;
export const F = { BRIDGE: 1, TUNNEL: 2, ONEWAY: 4, ROUNDABOUT: 8, LIT: 16, UNPAVED: 32, RESTRICTED: 64, URBAN: 128 } as const;
export const LC = { grass: 0, farm: 1, forest: 2, water: 3, urban: 4, industrial: 5, paved: 6, bare: 7, vineyard: 8, rail: 9, pitch: 10 } as const;

export interface Region {
  rx: number; ry: number; ox: number; oy: number;
  dtm: Float32Array;                          // 513 x 513, pas de 8 m, ligne 0 au sud
  veg: Uint8Array;                            // 512 x 512, hauteur des arbres (m)
  lc: Uint8Array;                             // 1024 x 512, deux classes de 4 bits par octet
  // arêtes routières
  eOff: Uint32Array; ePts: Float32Array;      // sommets x,y,z locaux à la région
  eCls: Uint8Array; eFlg: Uint16Array; eWid: Float32Array; eLan: Uint8Array; eSpd: Uint8Array; eLay: Int8Array;
  eNam: Uint16Array; eRef: Uint16Array; eGid: Uint32Array; eA: Uint32Array; eB: Uint32Array;
  names: string[]; refs: string[];
  // index des segments : segS[k] = indice du premier sommet, segE[k] = arête
  segS: Uint32Array; segE: Uint32Array; gridO: Uint32Array; gridS: Uint32Array;
  // rail
  tOff: Uint32Array; tPts: Float32Array; tFlg: Uint8Array;
  // bâtiments
  bTile: Uint32Array; bO: Float32Array; bVo: Uint32Array; bV: Float32Array; bRo: Uint32Array; bRl: Int32Array; bIo: Uint32Array; bRi: Uint32Array;
  // murs collisionnables x0,y0,x1,y1,zBas,zHaut
  walls: Float32Array; wOff: Uint32Array; wIdx: Uint32Array;
  pts: [string, number, number, string, string][];
  tex: [number, number][]; texBase: number;
}

const unzz = (v: number) => (v >>> 1) ^ -(v & 1);

function planes16(b: Uint8Array): Int32Array {
  const n = b.length >> 1, o = new Int32Array(n);
  for (let i = 0; i < n; i++) o[i] = unzz(b[i] | (b[n + i] << 8));
  return o;
}

export async function gunzip(b: Uint8Array): Promise<Uint8Array> {
  const s = new Blob([b as unknown as ArrayBuffer]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

export function unGrid(b: Uint8Array, w: number, h: number, scale = 0.1): Float32Array {
  const r = planes16(b), q = new Int32Array(w * h), o = new Float32Array(w * h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const k = j * w + i;
    const p = j && i ? q[k - 1] + q[k - w] - q[k - w - 1] : i ? q[k - 1] : j ? q[k - w] : 0;
    q[k] = r[k] + p; o[k] = q[k] * scale;
  }
  return o;
}

type Get = (n: string) => Uint8Array;
const as = <T>(b: Uint8Array, C: { new(b: ArrayBuffer): T }): T => new C(b.slice().buffer as ArrayBuffer);

export function readLines(get: Get, p: string, scale = 0.01): { off: Uint32Array; pts: Float32Array } {
  const n = as(get(p + 'n'), Uint16Array), f = as(get(p + 'f'), Int32Array);
  const dx = planes16(get(p + 'dx')), dy = planes16(get(p + 'dy')), dz = planes16(get(p + 'dz'));
  const off = new Uint32Array(n.length + 1);
  for (let i = 0; i < n.length; i++) off[i + 1] = off[i] + n[i];
  const pts = new Float32Array(off[n.length] * 3);
  for (let i = 0, k = 0; i < n.length; i++) {
    let x = f[i * 3], y = f[i * 3 + 1], z = f[i * 3 + 2], o = off[i] * 3;
    pts[o++] = x * scale; pts[o++] = y * scale; pts[o++] = z * scale;
    for (let j = 1; j < n[i]; j++, k++) {
      x += dx[k]; y += dy[k]; z += dz[k];
      pts[o++] = x * scale; pts[o++] = y * scale; pts[o++] = z * scale;
    }
  }
  return { off, pts };
}

/** Index en grille compressée (CSR) : pour chaque maille de 16 m, les éléments dont la boîte la touche. */
function buildGrid(n: number, box: (i: number, o: Float64Array) => void): { off: Uint32Array; idx: Uint32Array } {
  const b = new Float64Array(4), off = new Uint32Array(GN * GN + 1);
  const cl = (v: number) => Math.max(0, Math.min(GN - 1, Math.floor(v / CELL)));
  const run = (f: (c: number, i: number) => void) => {
    for (let i = 0; i < n; i++) {
      box(i, b);
      if (b[2] < 0 || b[3] < 0 || b[0] >= REGION || b[1] >= REGION) continue;
      const x0 = cl(b[0]), y0 = cl(b[1]), x1 = cl(b[2]), y1 = cl(b[3]);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) f(y * GN + x, i);
    }
  };
  run((c) => { off[c + 1]++; });
  for (let i = 0; i < GN * GN; i++) off[i + 1] += off[i];
  const pos = off.slice(), idx = new Uint32Array(off[GN * GN]);
  run((c, i) => { idx[pos[c]++] = i; });
  return { off, idx };
}

export const INFL = 10;                       // rayon d'influence d'une chaussée sur le terrain (m)

export async function parseRegion(buf: Uint8Array): Promise<Region> {
  if (buf[0] !== 76 || buf[1] !== 88 || buf[2] !== 82 || buf[3] !== 49) throw new Error('format de région inconnu');
  const hl = new DataView(buf.buffer, buf.byteOffset).getUint32(4, true);
  const hd = JSON.parse(new TextDecoder().decode(buf.subarray(8, 8 + hl)));
  const raw = await gunzip(buf.subarray(8 + hl, 8 + hl + hd.gz));
  const get: Get = (n) => raw.subarray(hd.arrays[n][0], hd.arrays[n][0] + hd.arrays[n][1]);
  const r = readLines(get, 'r'), t = readLines(get, 't');
  const eWid = Float32Array.from(get('rwid'), (v) => v / 5);
  const ne = hd.nr as number;
  // segments
  const ns = r.off[ne] - ne;
  const segS = new Uint32Array(ns), segE = new Uint32Array(ns);
  for (let e = 0, k = 0; e < ne; e++) for (let i = r.off[e]; i < r.off[e + 1] - 1; i++, k++) { segS[k] = i; segE[k] = e; }
  const P = r.pts;
  const g = buildSegGrid(P, segS, segE, eWid);
  // bâtiments
  const nb = hd.nb as number;
  const bo = as(get('bo'), Uint16Array), bz = as(get('bz'), Uint16Array), bn = as(get('bn'), Uint16Array), br = as(get('br'), Uint16Array);
  const bO = new Float32Array(nb * 3), bVo = new Uint32Array(nb + 1), bRo = new Uint32Array(nb + 1);
  for (let i = 0; i < nb; i++) {
    bO[i * 3] = bo[i] - 256; bO[i * 3 + 1] = bo[nb + i] - 256; bO[i * 3 + 2] = bz[i] / 20;
    bVo[i + 1] = bVo[i] + bn[i]; bRo[i + 1] = bRo[i] + br[i];
  }
  const vx = planes16(get('bvx')), vy = planes16(get('bvy')), vz = planes16(get('bvz'));
  const bV = new Float32Array(vx.length * 3);
  for (let i = 0; i < nb; i++) {
    let x = 0, y = 0, z = 0;
    for (let k = bVo[i]; k < bVo[i + 1]; k++) {
      x += vx[k]; y += vy[k]; z += vz[k];
      bV[k * 3] = x / 20; bV[k * 3 + 1] = y / 20; bV[k * 3 + 2] = z / 20;
    }
  }
  const bRl = planes16(get('brl')), hw = planes16(get('bri'));
  const bRi = new Uint32Array(hw.length), bIo = new Uint32Array(bRl.length + 1);
  for (let i = 0; i < bRl.length; i++) bIo[i + 1] = bIo[i] + Math.abs(bRl[i]);
  for (let i = 0; i < nb; i++) {
    let m = -1;
    for (let k = bIo[bRo[i]]; k < bIo[bRo[i + 1]]; k++) { bRi[k] = m + 1 - hw[k]; if (bRi[k] > m) m = bRi[k]; }
  }
  const R: Region = {
    rx: hd.rx, ry: hd.ry, ox: hd.rx * REGION, oy: hd.ry * REGION,
    dtm: unGrid(get('dtm'), 513, 513), veg: get('veg').slice(), lc: get('lc').slice(),
    eOff: r.off, ePts: P, eCls: get('rcls').slice(), eFlg: as(get('rflg'), Uint16Array), eWid, eLan: get('rlan').slice(), eSpd: get('rspd').slice(),
    eLay: as(get('rlay'), Int8Array), eNam: as(get('rnam'), Uint16Array), eRef: as(get('rref'), Uint16Array), eGid: as(get('rgid'), Uint32Array),
    eA: as(get('rna'), Uint32Array), eB: as(get('rnb'), Uint32Array), names: hd.names, refs: hd.refs,
    segS, segE, gridO: g.off, gridS: g.idx,
    tOff: t.off, tPts: t.pts, tFlg: get('tflg').slice(),
    bTile: as(get('btile'), Uint32Array), bO, bVo, bV, bRo, bRl, bIo, bRi,
    walls: new Float32Array(0), wOff: new Uint32Array(0), wIdx: new Uint32Array(0),
    pts: hd.pts, tex: hd.tex, texBase: 8 + hl + hd.gz,
  };
  buildWalls(R);
  return R;
}

export function buildSegGrid(P: Float32Array, segS: Uint32Array, segE: Uint32Array, eWid: Float32Array) {
  return buildGrid(segS.length, (k, b) => {
    const a = segS[k] * 3, m = eWid[segE[k]] / 2 + INFL;
    b[0] = Math.min(P[a], P[a + 3]) - m; b[1] = Math.min(P[a + 1], P[a + 4]) - m;
    b[2] = Math.max(P[a], P[a + 3]) + m; b[3] = Math.max(P[a + 1], P[a + 4]) + m;
  });
}

/** Arêtes de toiture non partagées d'un bâtiment : ce sont ses façades. */
export function facadeEdges(R: Region, b: number, cb: (i: number, j: number) => void): void {
  const S = 1 << 16, seen = new Set<number>();
  const each = (f: (i: number, j: number) => void) => {
    for (let r = R.bRo[b]; r < R.bRo[b + 1]; r++) {
      const a = R.bIo[r], n = Math.abs(R.bRl[r]);
      for (let k = 0; k < n; k++) f(R.bRi[a + k], R.bRi[a + (k + 1) % n]);
    }
  };
  each((i, j) => seen.add(i * S + j));
  each((i, j) => { if (!seen.has(j * S + i)) cb(i, j); });
}

function buildWalls(R: Region): void {
  const w: number[] = [], nb = R.bVo.length - 1;
  const mid: { z: number; e: number; d: number } = { z: 0, e: -1, d: 0 };
  for (let b = 0; b < nb; b++) {
    const v = R.bVo[b] * 3, ox = R.bO[b * 3], oy = R.bO[b * 3 + 1], oz = R.bO[b * 3 + 2];
    facadeEdges(R, b, (i, j) => {
      const x0 = ox + R.bV[v + i * 3], y0 = oy + R.bV[v + i * 3 + 1], x1 = ox + R.bV[v + j * 3], y1 = oy + R.bV[v + j * 3 + 1];
      const top = oz + Math.max(R.bV[v + i * 3 + 2], R.bV[v + j * 3 + 2]);
      if (Math.abs(x0 - x1) + Math.abs(y0 - y1) < 0.05) return;
      // une chaussée qui traverse la façade signale un passage couvert : on dégage le gabarit
      const lift = passage(R, x0, y0, x1, y1, oz, top, mid);
      w.push(x0, y0, x1, y1, lift, top);
    });
  }
  R.walls = new Float32Array(w);
  const g = buildGrid(w.length / 6, (k, b) => {
    const a = k * 6;
    b[0] = Math.min(w[a], w[a + 2]) - 1; b[1] = Math.min(w[a + 1], w[a + 3]) - 1; b[2] = Math.max(w[a], w[a + 2]) + 1; b[3] = Math.max(w[a + 1], w[a + 3]) + 1;
  });
  R.wOff = g.off; R.wIdx = g.idx;
}

/** Altitude du bas d'une façade : relevée à 4,4 m au-dessus de la chaussée qui passe dessous. */
export function passage(R: Region, x0: number, y0: number, x1: number, y1: number, base: number, top: number, o: { z: number; e: number; d: number }): number {
  let lift = base - 1;
  const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 1.5));
  for (let k = 0; k <= n; k++) {
    const x = x0 + (x1 - x0) * k / n, y = y0 + (y1 - y0) * k / n;
    if (coreRoad(R, x, y, base - 6, top, 0.35, o)) lift = Math.max(lift, o.z + 4.4);
  }
  return lift;
}

/** Chaussée (hors tunnel) dont le cœur, réduit de `inset`, contient le point. */
export function coreRoad(R: Region, x: number, y: number, z0: number, z1: number, inset: number, o: { z: number; e: number; d: number }): boolean {
  if (x < 0 || y < 0 || x >= REGION || y >= REGION) return false;
  const c = Math.floor(y / CELL) * GN + Math.floor(x / CELL), P = R.ePts;
  let best = 1e9;
  for (let q = R.gridO[c]; q < R.gridO[c + 1]; q++) {
    const s = R.gridS[q], e = R.segE[s];
    if (R.eFlg[e] & F.TUNNEL) continue;
    const a = R.segS[s] * 3, dx = P[a + 3] - P[a], dy = P[a + 4] - P[a + 1];
    const t = Math.max(0, Math.min(1, ((x - P[a]) * dx + (y - P[a + 1]) * dy) / (dx * dx + dy * dy || 1)));
    const d = Math.hypot(x - P[a] - t * dx, y - P[a + 1] - t * dy), hw = R.eWid[e] / 2 - inset;
    const z = P[a + 2] + t * (P[a + 5] - P[a + 2]);
    if (d < hw && z > z0 && z < z1 && d < best) { best = d; o.z = z; o.e = e; o.d = d; }
  }
  return best < 1e9;
}
