import { readFileSync, readdirSync } from 'node:fs';
import { parseRegion, type Region } from '../src/core/format.ts';

export const WORLD = process.env.LUX_OUT ?? '/data/world';
export const manifest = () => JSON.parse(readFileSync(WORLD + '/manifest.json', 'utf8'));
let files: string[] | null = null;
export async function loadRegion(rx: number, ry: number): Promise<Region> {
  files ??= readdirSync(WORLD + '/r');
  const f = files.find((n) => n.startsWith(`${rx}_${ry}.`) && n.endsWith('.bin'));
  if (!f) throw new Error(`région ${rx}_${ry} absente`);
  return parseRegion(new Uint8Array(readFileSync(`${WORLD}/r/${f}`)));
}
