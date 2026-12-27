// Worker de streaming : téléchargement, décodage et maillage des tuiles, hors du fil principal.
import { parseRegion, TPR, type Region } from './core/format.ts';
import { Ground } from './core/surface.ts';
import { buildTile, type Geo, type TileMesh } from './core/mesh.ts';

interface Loaded { G: Ground; raw: Uint8Array }
const regions = new Map<string, Loaded>();

const buffers = (o: object): ArrayBuffer[] => {
  const s = new Set<ArrayBuffer>();
  for (const v of Object.values(o)) if (ArrayBuffer.isView(v)) s.add(v.buffer as ArrayBuffer);
  return [...s];
};

onmessage = async (ev: MessageEvent) => {
  const m = ev.data;
  if (m.t === 'load') {
    try {
      const r = await fetch(m.url);
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const raw = new Uint8Array(await r.arrayBuffer());
      const R = await parseRegion(raw);
      regions.set(m.key, { G: new Ground(R), raw });
      const copy = {} as Record<string, unknown>;
      for (const [k, v] of Object.entries(R)) copy[k] = ArrayBuffer.isView(v) ? (v as Uint8Array).slice() : v;
      postMessage({ t: 'region', key: m.key, R: copy as unknown as Region }, { transfer: buffers(copy) });
    } catch (e) { postMessage({ t: 'fail', key: m.key, err: String(e) }); }
  } else if (m.t === 'drop') regions.delete(m.key);
  else if (m.t === 'tile') {
    const L = regions.get(m.key);
    if (!L) { postMessage({ t: 'tile', id: m.id, mesh: null }); return; }
    const t0 = performance.now();
    const mesh: TileMesh = buildTile(L.G, m.tx, m.ty, m.lod);
    const tr: Transferable[] = [];
    for (const g of [mesh.terrain, mesh.roads, mesh.marks, mesh.walls, mesh.roofs, mesh.struct, mesh.rail] as (Geo | undefined)[]) if (g) tr.push(...buffers(g));
    tr.push(...buffers(mesh));
    let img: ImageBitmap | null = null;
    const [o, n] = L.G.R.tex[m.ty * TPR + m.tx];
    if (n && m.tex) img = await createImageBitmap(new Blob([L.raw.subarray(L.G.R.texBase + o, L.G.R.texBase + o + n) as unknown as ArrayBuffer], { type: 'image/webp' }), { imageOrientation: 'flipY' });
    if (img) tr.push(img);
    postMessage({ t: 'tile', id: m.id, mesh, img, ms: performance.now() - t0 }, { transfer: tr });
  }
};
