// Fabrique les arbres : modèle proche, modèle moyen et vignettes lointaines (couleur + normales, 8 azimuts × 2 élévations).
import * as THREE from 'three';
import { Tree } from '@dgreenheck/ez-tree';
type O = any;
const SP: { p: string; f: (o: O) => void; m: (o: O) => void }[] = [
  { p: 'Oak Medium', f: (o) => { o.seed = 31; o.leaves.count = 26; o.leaves.size = 3.4; o.branch.sections = { 0: 8, 1: 5, 2: 4, 3: 3 }; o.branch.segments = { 0: 8, 1: 5, 2: 4, 3: 3 }; }, m: (o) => { o.leaves.count = 9; o.leaves.size = 6.2; o.branch.sections = { 0: 4, 1: 3, 2: 2, 3: 1 }; o.branch.segments = { 0: 5, 1: 3, 2: 3, 3: 3 }; } },
  { p: 'Ash Medium', f: (o) => { o.seed = 7; o.leaves.count = 22; o.leaves.size = 3.6; o.branch.sections = { 0: 8, 1: 5, 2: 4, 3: 3 }; o.branch.segments = { 0: 8, 1: 5, 2: 4, 3: 3 }; }, m: (o) => { o.leaves.count = 8; o.leaves.size = 6.4; o.branch.sections = { 0: 4, 1: 3, 2: 2, 3: 1 }; o.branch.segments = { 0: 5, 1: 3, 2: 3, 3: 3 }; } },
  { p: 'Ash Medium', f: (o) => { o.seed = 58; o.leaves.count = 24; o.leaves.size = 3.5; o.branch.children[0] = 10; o.branch.angle[1] = 58; o.branch.start[1] = 0.28; o.branch.sections = { 0: 8, 1: 5, 2: 4, 3: 3 }; o.branch.segments = { 0: 8, 1: 5, 2: 4, 3: 3 }; }, m: (o) => { o.leaves.count = 8; o.leaves.size = 6.3; o.branch.sections = { 0: 4, 1: 3, 2: 2, 3: 1 }; o.branch.segments = { 0: 5, 1: 3, 2: 3, 3: 3 }; } },
  { p: 'Bush 1', f: () => 0, m: (o) => { o.leaves.count = Math.ceil(o.leaves.count / 2.5); o.leaves.size *= 1.6; } },
  { p: 'Pine Medium', f: (o) => { o.seed = 3; }, m: (o) => { o.leaves.count = Math.ceil(o.leaves.count / 2.5); o.leaves.size *= 1.6; o.branch.children[0] = Math.ceil(o.branch.children[0] * 0.7); } },
];
const r = new THREE.WebGLRenderer({ alpha: true, antialias: false, preserveDrawingBuffer: true }); document.body.append(r.domElement); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace;
const wait = () => new Promise((ok) => { THREE.DefaultLoadingManager.onLoad = () => ok(0); setTimeout(ok, 4000); });
function part(g: THREE.BufferGeometry, leaf: boolean, box: { s: number; w: number; cy: number }): { P: number[]; N: number[]; U: number[]; K: number[]; I: number[] } {
  const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv, R = { P: [] as number[], N: [] as number[], U: [] as number[], K: [] as number[], I: Array.from(g.index!.array) }; const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) / box.w, y = p.getY(i) / box.s, z = p.getZ(i) / box.w; R.P.push(x, y, z); if (leaf) { v.set(x, (y - box.cy) * 1.5, z).normalize().multiplyScalar(0.85); v.x += n.getX(i) * 0.35; v.y += n.getY(i) * 0.35 + 0.15; v.z += n.getZ(i) * 0.35; v.normalize(); } else v.set(n.getX(i), n.getY(i), n.getZ(i)).normalize(); R.N.push(v.x, v.y, v.z); R.U.push(u.getX(i), u.getY(i)); R.K.push(leaf ? 1 : 0); }
  return R;
}
async function main(): Promise<void> {
  const out: O[] = [], CELL = 256, A: { c: Uint8Array; n: Uint8Array }[] = []; const texs: O[] = [];
  for (const s of SP) {
    const rec: O = { p: s.p, lod: [] }; let box: O = null;
    for (const lod of [0, 1]) {
      const t: O = new Tree(); t.loadPreset(s.p); s.f(t.options); if (lod) s.m(t.options); t.generate(); if (!lod) await wait();
      const b = new THREE.Box3().setFromBufferAttribute(t.leavesMesh.geometry.attributes.position); const bb = new THREE.Box3().setFromBufferAttribute(t.branchesMesh.geometry.attributes.position); if (!box) { const h = Math.max(b.max.y, bb.max.y); const p = t.leavesMesh.geometry.attributes.position; const rr: number[] = []; for (let i = 0; i < p.count; i += 4) rr.push(Math.hypot(p.getX(i), p.getZ(i))); rr.sort((a, c) => a - c); box = { s: h, w: rr[(rr.length * 0.94) | 0], cy: ((b.min.y + b.max.y) / 2) / h }; }
      const B = part(t.branchesMesh.geometry, false, box), L = part(t.leavesMesh.geometry, true, box); rec.lod.push({ B, L });
      if (!lod) {
        const lm = t.leavesMesh.material as THREE.MeshPhongMaterial, bm = t.branchesMesh.material as THREE.MeshPhongMaterial; texs.push({ leaf: lm.map!.image, bark: bm.map!.image, tint: lm.color.getHex(), btint: bm.color.getHex() }); rec.ratio = box.w / box.s; rec.cy = box.cy; rec.at = lm.alphaTest;
        const sc = new THREE.Scene(); const mk = (q: O, map: THREE.Texture, leaf: boolean, nrm: boolean) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(q.P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(q.N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(q.U, 2)); g.setIndex(q.I); return new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { m: { value: map }, cy: { value: box.cy } }, vertexShader: 'varying vec3 N, P; varying vec2 U; void main() { N = normal; P = position; U = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: `varying vec3 N, P; varying vec2 U; uniform sampler2D m; uniform float cy; void main() { vec4 t = texture2D(m, U); ${leaf ? 'if (t.a < 0.45) discard;' : ''} float depth = clamp(length(vec3(P.x, (P.y - cy) * 2.2, P.z)), 0.0, 1.0); gl_FragColor = ${nrm ? 'vec4(normalize(N) * 0.5 + 0.5, 1.0)' : `vec4(t.rgb * ${leaf ? 'mix(0.45, 1.0, depth)' : '0.6'}, 1.0)`}; }` })); };
        r.setSize(CELL * 2, CELL * 2); const cam = new THREE.OrthographicCamera(-1.15, 1.15, 1.06, -0.06, -10, 10);
        for (const [e, el] of [8, 48].entries()) for (let a = 0; a < 8; a++) {
          const cell: O = {}; for (const nrm of [false, true]) {
            sc.clear(); sc.add(mk(B, bm.map!, false, nrm), mk(L, lm.map!, true, nrm)); const ya = a * Math.PI / 4, E = el * Math.PI / 180; const d = new THREE.Vector3(Math.sin(ya) * Math.cos(E), Math.sin(E), Math.cos(ya) * Math.cos(E)); const asp = rec.ratio; void asp;
            // l'arbre normalisé (rayon 1, hauteur 1) est vu dans son repère, l'étirement réel est appliqué au rendu
            cam.position.copy(d).add(new THREE.Vector3(0, e ? 0.5 : 0, 0)); cam.lookAt(0, e ? 0.5 : 0, 0); if (e) { cam.top = 1.15; cam.bottom = -1.15; } else { cam.top = 1.06; cam.bottom = -0.06; } if (!e) { cam.position.set(Math.sin(ya), 0.0, Math.cos(ya)); cam.lookAt(0, 0, 0); } cam.updateProjectionMatrix(); r.setClearColor(0x000000, 0); r.render(sc, cam); const g = r.getContext(), px = new Uint8Array(CELL * CELL * 16); g.readPixels(0, 0, CELL * 2, CELL * 2, g.RGBA, g.UNSIGNED_BYTE, px); const q = new Uint8Array(CELL * CELL * 4);
            for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { let R_ = 0, G_ = 0, B_ = 0, A_ = 0; for (const [dx, dy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const k = ((y * 2 + dy) * CELL * 2 + x * 2 + dx) * 4; if (px[k + 3]) { R_ += px[k]; G_ += px[k + 1]; B_ += px[k + 2]; A_++; } } const o = (y * CELL + x) * 4; if (A_) { q[o] = R_ / A_; q[o + 1] = G_ / A_; q[o + 2] = B_ / A_; q[o + 3] = A_ * 63.75; } }
            for (let it = 0; it < 6; it++) { const c = q.slice(); for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const o = (y * CELL + x) * 4; if (c[o] | c[o + 1] | c[o + 2]) continue; let s0 = 0, s1 = 0, s2 = 0, k = 0; for (const [dx, dy] of [[-1, 0], [1, 0], [0, 1], [0, -1]]) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= CELL || Y >= CELL) continue; const z = (Y * CELL + X) * 4; if (c[z] | c[z + 1] | c[z + 2]) { s0 += c[z]; s1 += c[z + 1]; s2 += c[z + 2]; k++; } } if (k) { q[o] = s0 / k; q[o + 1] = s1 / k; q[o + 2] = s2 / k; } } }
            cell[nrm ? 'n' : 'c'] = q;
          } A.push(cell);
        }
      }
    }
    out.push(rec);
  }
  const b64 = (u: Uint8Array) => { let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
  const canv = (i: CanvasImageSource & { width: number; height: number }) => { const c = document.createElement('canvas'); c.width = c.height = 512; c.getContext('2d')!.drawImage(i, 0, 0, 512, 512); return c.toDataURL('image/png').split(',')[1]; };
  (globalThis as O).result = { out, atlas: A.map((a) => ({ c: b64(a.c), n: b64(a.n) })), texs: texs.map((t) => ({ leaf: canv(t.leaf), bark: canv(t.bark), tint: t.tint, btint: t.btint })) }; (globalThis as O).ready = true;
}
main().catch((e) => { console.error('ECHEC', e.stack); (globalThis as O).ready = true; });
