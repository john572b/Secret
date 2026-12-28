// Fenêtres, portes, vitrines, lucarnes : vraie menuiserie en relief, instanciée ; vitres avec pièce simulée derrière.
import * as THREE from 'three';
import { register } from './shade.ts';

// parties : 0 encadrement pierre, 1 menuiserie, 2 vitre, 3 volet, 4 ferronnerie, 5 store, 6 enseigne, 7 porte pleine
class B {
  p: number[] = []; n: number[] = []; a: number[] = []; k: number[] = []; i: number[] = [];
  quad(v: number[][], an: number[][], n: number[], part: number): void { const o = this.p.length / 3; for (let q = 0; q < 4; q++) { this.p.push(...v[q]); this.a.push(...an[q]); this.n.push(...n); this.k.push(part); }
    // la normale voulue fixe le sens des triangles : une face à l'envers serait invisible et ouvrirait un jour dans le mur
    const c = v.map((q, i) => [an[i][0] * 1.6 + q[0], an[i][1] * 2.2 + q[1], q[2]]); let s = 0; for (const [i, j, k] of [[0, 1, 2], [0, 2, 3]]) { const e = [0, 1, 2].map((t) => c[j][t] - c[i][t]), f = [0, 1, 2].map((t) => c[k][t] - c[i][t]); s += (e[1] * f[2] - e[2] * f[1]) * n[0] + (e[2] * f[0] - e[0] * f[2]) * n[1] + (e[0] * f[1] - e[1] * f[0]) * n[2]; }
    if (s >= 0) this.i.push(o, o + 1, o + 2, o, o + 2, o + 3); else this.i.push(o, o + 2, o + 1, o, o + 3, o + 2); }
  /** Boîte entre deux coins ; chaque coin est ancré (ax, ay) en fraction de l'ouverture + décalage métrique. */
  box(ax0: number, x0: number, ay0: number, y0: number, z0: number, ax1: number, x1: number, ay1: number, y1: number, z1: number, part: number, faces = 'flrtb'): void {
    const X = [[ax0, x0], [ax1, x1]], Y = [[ay0, y0], [ay1, y1]], Z = [z0, z1], V = (i: number, j: number, k: number) => [X[i][1], Y[j][1], Z[k]], A = (i: number, j: number) => [X[i][0], Y[j][0]];
    const Q = (c: number[][], n: number[]) => this.quad(c.map(([i, j, k]) => V(i, j, k)), c.map(([i, j]) => A(i, j)), n, part);
    if (faces.includes('f')) Q([[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], [0, 0, 1]);
    if (faces.includes('l')) Q([[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], [-1, 0, 0]);
    if (faces.includes('r')) Q([[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]], [1, 0, 0]);
    if (faces.includes('t')) Q([[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0]], [0, 1, 0]);
    if (faces.includes('b')) Q([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], [0, -1, 0]);
  }
  geo(): THREE.InstancedBufferGeometry {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('anc', new THREE.Float32BufferAttribute(this.a, 2)); g.setAttribute('part', new THREE.Float32BufferAttribute(this.k, 1)); g.setIndex(this.i); return g;
  }
}
const L = -0.5, R = 0.5;
/** Embrasure, encadrement et appui communs. */
function surround(b: B, d: number, t: number, out: number, sill = true, mat = 0): void {
  b.quad([[0, 0, -d], [0, 0, 0], [0, 0, 0], [0, 0, -d]], [[L, 0], [L, 0], [L, 1], [L, 1]].map((q) => q), [1, 0, 0], mat); b.quad([[0, 0, 0], [0, 0, -d], [0, 0, -d], [0, 0, 0]], [[R, 0], [R, 0], [R, 1], [R, 1]], [-1, 0, 0], mat);
  b.quad([[0, 0, -d], [0, 0, -d], [0, 0, 0], [0, 0, 0]], [[L, 1], [R, 1], [R, 1], [L, 1]].map((q) => q), [0, -1, 0], mat); b.quad([[0, 0, 0], [0, 0, 0], [0, 0, -d], [0, 0, -d]], [[L, 0], [R, 0], [R, 0], [L, 0]], [0, 1, 0], mat);
  if (t) { b.box(L, -t, 0, -0.02, 0, L, 0, 1, 0, out, mat, 'fl'); b.box(R, 0, 0, -0.02, 0, R, t, 1, 0, out, mat, 'fr'); b.box(L, -t, 1, 0, 0, R, t, 1, t * 1.15, out, mat, 'flrtb'); }
  if (sill) b.box(L, -t - 0.05, 0, -0.13, 0, R, t + 0.05, 0, 0.0, 0.11, mat, 'flrtb');
}
/** Dormant, meneau, traverses et petits bois. */
function sash(b: B, d: number, f: number, cols: number, trans: number[], muntin = 0): void {
  const z = -d + 0.055; b.box(L, 0, 0, 0, -d, L, f, 1, 0, z, 1, 'fr'); b.box(R, -f, 0, 0, -d, R, 0, 1, 0, z, 1, 'fl'); b.box(L, f, 1, -f, -d, R, -f, 1, 0, z, 1, 'fb'); b.box(L, f, 0, 0, -d, R, -f, 0, f * 1.4, z, 1, 'ft');
  for (let i = 1; i < cols; i++) { const x = i / cols - 0.5; b.box(x, -f * 0.62, 0, f, -d, x, f * 0.62, 1, -f, z + 0.012, 1, 'flr'); }
  for (const t of trans) b.box(L, f, t, -f * 0.5, -d, R, -f, t, f * 0.5, z + 0.006, 1, 'ftb');
  if (muntin) for (let j = 1; j <= muntin; j++) { const y = (j / (muntin + 1)) * (trans[0] ?? 1); b.box(L, f, y, -0.012, -d, R, -f, y, 0.012, z - 0.025, 1, 'ftb'); }
}
const pane = (b: B, d: number) => b.quad([[0, 0, -d], [0, 0, -d], [0, 0, -d], [0, 0, -d]], [[L, 0], [R, 0], [R, 1], [L, 1]], [0, 0, 1], 2);
function extras(b: B): void {
  for (const s of [-1, 1]) { const a = s < 0 ? L : R, x0 = s < 0 ? -0.17 - 0.52 : 0.17, x1 = s < 0 ? -0.17 : 0.17 + 0.52; b.box(a, x0, 0, 0, 0.012, a, x1, 1, 0, 0.055, 3); }
  // garde-corps : main courante, lisse, platelage ; barreaudage dessiné dans la matière
  b.box(L, -0.2, 0, -0.14, 0, R, 0.2, 0, -0.03, 0.42, 8, 'flrtb'); b.box(L, -0.18, 0, 0.88, 0.36, R, 0.18, 0, 0.92, 0.4, 4); b.box(L, -0.18, 0, -0.03, 0.375, R, 0.18, 0, 0.88, 0.385, 4, 'f');
  b.quad([[-0.18, -0.03, 0], [-0.18, -0.03, 0.38], [-0.18, 0.9, 0.38], [-0.18, 0.9, 0]], [[L, 0], [L, 0], [L, 0], [L, 0]], [-1, 0, 0], 4); b.quad([[0.18, -0.03, 0.38], [0.18, -0.03, 0], [0.18, 0.9, 0], [0.18, 0.9, 0.38]], [[R, 0], [R, 0], [R, 0], [R, 0]], [1, 0, 0], 4);
}
/** Écoinçons d'un arc : remplit l'angle entre le cintre et l'ouverture rectangulaire. */
function arch(b: B, d: number, t: number, pointed: boolean): void {
  const n = 10, pt = (k: number) => { const u = k / n; if (pointed) { const a = u < 0.5 ? u * 2 : (1 - u) * 2, q = Math.sin(Math.acos(1 - a * 0.999) ) ; return [u - 0.5, 1 - 0.32 + 0.32 * q]; } const a = Math.PI * (1 - u); return [Math.cos(a) * 0.5, 1 - 0.2 + 0.2 * Math.sin(a)]; };
  for (let k = 0; k < n; k++) { const [x0, y0] = pt(k), [x1, y1] = pt(k + 1); b.quad([[0, 0, 0.002], [0, 0, 0.002], [0, 0, 0.002], [0, 0, 0.002]], [[x0, y0], [x1, y1], [x1, 1], [x0, 1]], [0, 0, 1], 0); b.quad([[0, 0, -d], [0, 0, -d], [0, 0, 0], [0, 0, 0]], [[x0, y0], [x1, y1], [x1, y1], [x0, y0]], [-(y0 - y1) * 3, -1, 0], 0); }
  void t;
}
export function windowGeometries(far: boolean): THREE.InstancedBufferGeometry[] {
  const out: THREE.InstancedBufferGeometry[] = [];
  for (let t = 0; t < 8; t++) {
    const b = new B();
    if (t === 0 || t === 1) { surround(b, 0.2, 0.15, 0.045); pane(b, 0.17); if (t === 1) arch(b, 0.2, 0.15, false); if (!far) { sash(b, 0.18, 0.065, 2, [0.72], 1); extras(b); b.box(L, -0.2, 1, 0.17, 0, R, 0.2, 1, 0.24, 0.12, 0, 'flrtb'); } else { b.box(0, -0.05, 0, 0, -0.18, 0, 0.05, 1, 0, -0.12, 1, 'f'); b.box(L, 0, 0.72, -0.035, -0.18, R, 0, 0.72, 0.035, -0.12, 1, 'f'); } }
    if (t === 2) { surround(b, 0.3, 0.2, 0.06); pane(b, 0.27); b.box(0, -0.09, 0, 0, -0.28, 0, 0.09, 1, 0, -0.06, 0, 'flr'); b.box(L, 0, 0.62, -0.09, -0.28, R, 0, 0.62, 0.09, -0.06, 0, 'ftb'); if (!far) { sash(b, 0.28, 0.05, 4, [0.3], 0); b.box(L, -0.26, 1, 0.23, 0, R, 0.26, 1, 0.34, 0.16, 0, 'flrtb'); extras(b); } }
    if (t === 3) { surround(b, 0.14, 0, 0, false, 1); pane(b, 0.11); if (!far) { sash(b, 0.12, 0.05, 1, [0.26], 0); } }
    if (t === 4) {
      surround(b, 0.32, 0.22, 0.07, false); pane(b, 0.29); b.box(L, 0, 0, 0, -0.3, R, 0, 0, 0.32, -0.2, 1, 'ft'); b.box(L, -0.22, 1, 0.02, 0.05, R, 0.22, 1, 0.5, 0.14, 6, 'flrtb');
      if (!far) sash(b, 0.3, 0.07, 3, [0.82], 0);
      const y0 = 0.02, z1 = 1.25; b.quad([[-0.1, y0, 0.12], [0.1, y0, 0.12], [0.1, y0 - 0.62, z1], [-0.1, y0 - 0.62, z1]].slice().reverse(), [[L, 1], [R, 1], [R, 1], [L, 1]].slice().reverse(), [0, 0.88, 0.47], 5); b.quad([[-0.1, y0, 0.12], [0.1, y0, 0.12], [0.1, y0 - 0.62, z1], [-0.1, y0 - 0.62, z1]], [[L, 1], [R, 1], [R, 1], [L, 1]], [0, -0.88, -0.47], 5); b.quad([[-0.1, y0 - 0.84, z1], [0.1, y0 - 0.84, z1], [0.1, y0 - 0.62, z1], [-0.1, y0 - 0.62, z1]], [[L, 1], [R, 1], [R, 1], [L, 1]], [0, 0, 1], 5);
    }
    if (t === 5) { surround(b, 0.28, 0.18, 0.06, false); b.quad([[0, 0, -0.24], [0, 0, -0.24], [0, 0, -0.24], [0, 0, -0.24]], [[L, 0.8], [R, 0.8], [R, 1], [L, 1]], [0, 0, 1], 2); b.quad([[0, 0, -0.22], [0, 0, -0.22], [0, 0, -0.22], [0, 0, -0.22]], [[L, 0], [R, 0], [R, 0.8], [L, 0.8]], [0, 0, 1], 7); b.box(L, 0, 0.8, -0.04, -0.24, R, 0, 0.8, 0.04, -0.16, 7, 'ftb'); b.box(L, -0.25, 0, -0.32, 0, R, 0.25, 0, -0.02, 0.38, 0, 'flrt'); if (!far) { b.box(L, -0.28, 1, 0.2, 0, R, 0.28, 1, 0.3, 0.24, 0, 'flrtb'); b.box(0, 0.06, 0, 1.0, -0.22, 0, 0.09, 0, 1.25, -0.16, 4); } }
    if (t === 6) { surround(b, 0.08, 0.09, 0.05, true, 0); pane(b, 0.06); if (!far) sash(b, 0.07, 0.05, 2, [0.7], 0); else b.box(0, -0.035, 0, 0, -0.07, 0, 0.035, 1, 0, -0.03, 1, 'f'); }
    if (t === 7) { surround(b, 0.45, 0.22, 0.08); pane(b, 0.4); arch(b, 0.45, 0.2, true); b.box(0, -0.06, 0, 0, -0.41, 0, 0.06, 1, 0, -0.26, 0, 'flr'); if (!far) for (const y of [0.25, 0.5, 0.7]) b.box(L, 0, y, -0.03, -0.41, R, 0, y, 0.03, -0.36, 4, 'ftb'); }
    out.push(b.geo());
  }
  return out;
}
/** Enseignes génériques, sans marque réelle. */
function signs(): THREE.CanvasTexture {
  const N = ['BOULANGERIE', 'CAFÉ', 'LIBRAIRIE', 'OPTIQUE', 'FLEURS', 'PHARMACIE', 'BIJOUTERIE', 'TRAITEUR', 'BRASSERIE', 'MODE', 'CHOCOLATERIE', 'COIFFEUR', 'ANTIQUITÉS', 'VINS & CRÉMANT', 'GALERIE', 'CHAUSSURES', 'MAROQUINERIE', 'SALON DE THÉ', 'BISTROT', 'PARFUMERIE', 'TAILLEUR', 'FROMAGERIE', 'BÄCKEREI', 'BUTTEK'], c = document.createElement('canvas'); c.width = 1024; c.height = 24 * 96; const x = c.getContext('2d')!; x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle';
  N.forEach((n, i) => { x.font = `${i % 3 ? 600 : 400} 58px ${i % 2 ? 'Georgia, "Times New Roman", serif' : '"Helvetica Neue", Arial, sans-serif'}`; (x as unknown as { letterSpacing: string }).letterSpacing = i % 3 ? '10px' : '4px'; x.fillText(n, 512, c.height - (i + 0.5) * 96, 980); }); const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}
export function windowMaterial(): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 });
  return register(m, 'win', {
    baked: true,
    vPars: 'attribute vec2 anc; attribute float part; attribute vec4 iP, iS, iA, iF, iB; varying vec3 vW; varying vec2 vSz; varying vec4 vA, vF, vB; flat varying int vK; flat varying vec2 vSd; varying vec3 vV; varying vec3 vNw;',
    vMain: /* glsl */`float ca = cos(iP.w), sa = sin(iP.w); vec3 nw = vec3(ca, 0.0, -sa), uw = vec3(-sa, 0.0, -ca);
      vec3 pl = vec3(anc.x * iS.x + position.x, anc.y * iS.y + position.y, position.z); int fl = int(iS.w + 0.5); vK = int(part + 0.5); bool hide = (vK == 3 && fl != 1) || (vK == 4 && fl != 2 && iA.a * 255.0 < 4.5) || (vK == 8 && fl != 2) || (vK == 5 && fract(iS.z * 37.7) > 0.45);
      vec3 objectNormal = uw * normal.x + vec3(0.0, normal.y, 0.0) + nw * normal.z; vec3 P0 = vec3(iP.x, iP.z, -iP.y) + uw * pl.x + vec3(0.0, pl.y, 0.0) + nw * pl.z; if (hide) P0 = vec3(0.0, -500.0, 0.0); if (vK == 8) vK = 0;
      vGy = 0.0; vW = pl; vSz = iS.xy; vA = vec4(pow(iA.rgb, vec3(2.2)), iA.a * 255.0); vF = vec4(pow(iF.rgb, vec3(2.2)), iF.a); vB = vec4(iB.rgb * iB.rgb * 4.0, iB.a); vSd = vec2(iS.z, iS.w); vec3 vd = P0 - cameraPosition; vV = vec3(dot(vd, uw), vd.y, dot(vd, nw)); vNw = objectNormal;`,
    wp: '#include <project_vertex>\nvWp = transformed;',
    fPars: /* glsl */`uniform sampler2D tSign; varying vec3 vW; varying vec2 vSz; varying vec4 vA, vF, vB; flat varying int vK; flat varying vec2 vSd; varying vec3 vV; varying vec3 vNw; vec3 inner = vec3(0.0); float rgh = 0.7; float mtl = 0.0; vec2 bm = vec2(0.0);
      vec3 room(vec2 p, vec2 sz, vec3 d, float sd, int ty) {
        vec2 lo = vec2(-sz.x * 0.5 - 0.7, -0.75), hi = vec2(sz.x * 0.5 + 0.7, sz.y + 0.45); float dep = ty == 4 ? 5.5 : 4.2; if (ty == 3) { lo.x -= 1.5; hi.x += 1.5; dep = 6.5; } vec3 o = vec3(p, 0.0); vec3 i = 1.0 / (abs(d) + 1e-4); vec3 t; t.x = (d.x > 0.0 ? hi.x - o.x : o.x - lo.x) * i.x; t.y = (d.y > 0.0 ? hi.y - o.y : o.y - lo.y) * i.y; t.z = dep * i.z; float tm = min(t.x, min(t.y, t.z)); vec3 q = o + d * tm; float r1 = h21(vec2(sd, 1.7)), r2 = h21(vec2(sd, 5.1)), r3 = h21(vec2(sd, 9.4));
        vec3 wall = mix(vec3(0.55, 0.48, 0.40), vec3(0.62, 0.62, 0.58), r2) * (0.65 + 0.35 * r3); vec3 c; if (tm == t.y) c = d.y > 0.0 ? vec3(0.72) : mix(vec3(0.30, 0.19, 0.11), vec3(0.34, 0.33, 0.32), r3); else c = wall; float z = -q.z / dep;
        if (ty == 4 && tm != t.y) { vec2 g = tm == t.z ? q.xy : vec2(q.z, q.y); c = mix(vec3(0.34, 0.27, 0.20), vec3(0.52, 0.50, 0.46), step(0.5, r2)); 
          if (r3 < 0.6) { float n = 6.5, row = floor(g.y * 2.6), x = g.x * n + row * 2.7; vec2 cell = vec2(floor(x), row), grp = vec2(floor(x / 5.0), row); float k = h21(grp + sd * 31.0), k2 = h21(grp + 9.1), k3 = h21(cell + 5.5); vec3 goods = k < 0.3 ? vec3(0.40, 0.31, 0.22) : k < 0.55 ? vec3(0.50, 0.46, 0.39) : k < 0.75 ? vec3(0.17, 0.13, 0.10) : k < 0.88 ? vec3(0.13, 0.19, 0.17) : vec3(0.30, 0.11, 0.08); goods *= 0.75 + 0.4 * k3; vec2 f = vec2(fract(x), fract(g.y * 2.6)); float hh = 0.42 + 0.34 * k2 + 0.06 * k3, sw = 0.33 + 0.13 * k, up = abs(fract(g.x / 1.15) - 0.5); vec3 back = vec3(0.20, 0.145, 0.10) * (0.55 + 0.5 * f.y); vec3 wood = vec3(0.26, 0.17, 0.10); float px = max(fwidth(x), 0.02), it = smoothstep(sw + px, sw - px, abs(f.x - 0.5)) * step(f.y, hh) * step(0.08, k3) * (0.72 + 0.28 * smoothstep(0.5, 0.0, abs(f.x - 0.5))); c = q.y > sz.y * 0.8 ? c : up > 0.475 || f.y < 0.07 ? wood : mix(back, goods, it); }
          else { c *= g.y < 1.1 ? vec3(0.45, 0.33, 0.24) : vec3(1.0); vec2 p2 = vec2(mod(g.x, 2.2) - 1.1, g.y - 1.75); float bx = max(abs(p2.x) - 0.38, abs(p2.y) - 0.48); if (bx < 0.0) c = bx > -0.04 ? vec3(0.05) : mix(vec3(0.5, 0.42, 0.30), vec3(0.12, 0.18, 0.22), vnoise(p2 * 4.0 + sd * 40.0)); } }
        else if (tm == t.z && r1 > 0.45) { vec2 a = abs(q.xy - vec2(sz.x * (r2 - 0.5), 1.05)) - vec2(0.42, 0.3); if (max(a.x, a.y) < 0.0) c = max(a.x, a.y) > -0.04 ? vec3(0.12, 0.08, 0.05) : 0.2 + 0.4 * vec3(h21(vec2(sd, 3.0)), h21(vec2(sd, 4.0)), h21(vec2(sd, 6.0))); }
        bool lit = uNight > 0.5 ? vF.a > 0.1 : ty == 4 ? r1 > 0.08 : ty == 3 ? r1 > 0.62 : r1 > 0.80; float day = 0.42 * exp(-z * 2.6) * mix(1.0, 0.05, uNight), pw = mix(1.0, vF.a * 0.9, uNight);
        vec3 e = vec3(0.60, 0.68, 0.8) * day; if (lit) { vec3 lp = vec3(0.0, hi.y - 0.25, -dep * 0.5); float dl = length(q - lp); vec3 lc = ty == 3 || r2 > 0.8 ? vec3(1.0, 0.93, 0.82) : vec3(1.0, 0.70, 0.38); e += lc * pw * (ty == 4 ? 3.4 : 1.9) / (0.6 + dl * dl * 0.35); if (tm == t.y && d.y > 0.0) { vec2 g = ty == 0 ? q.xz - lp.xz : fract(vec2(q.x, q.z) / 1.4) - 0.5; e += lc * pw * 7.0 * smoothstep(0.24, 0.16, length(g)); } }
        c *= e;
        if (ty == 4) { // présentation en vitrine : bustes et estrade, à 80 cm derrière la glace
          float tk = 0.8 * i.z; vec2 v = p + d.xy * tk; float n = max(1.0, floor(sz.x / 1.15)), w = sz.x / n, id = floor((v.x + sz.x * 0.5) / w), kk = h21(vec2(id, sd * 17.0)); vec2 m = vec2((v.x + sz.x * 0.5) - (id + 0.5) * w - 0.25 * (kk - 0.5), v.y - 0.35);
          if (abs(v.x) < sz.x * 0.5 && kk > 0.35 && r1 < 0.62) { float tz = clamp(m.y / 1.55, 0.0, 1.0), wd = 0.13 + 0.09 * smoothstep(0.35, 0.95, tz) - 0.05 * smoothstep(0.55, 0.66, tz) * (1.0 - smoothstep(0.7, 0.85, tz)); float body = m.y > 0.0 && m.y < 1.42 ? abs(m.x) - wd * (1.0 - smoothstep(1.3, 1.44, m.y) * 0.75) : 1.0; float head = length((m - vec2(0.0, 1.58)) * vec2(1.25, 1.0)) - 0.12; vec3 cl = kk < 0.5 ? vec3(0.10, 0.11, 0.14) : kk < 0.65 ? vec3(0.42, 0.34, 0.25) : kk < 0.8 ? vec3(0.30, 0.05, 0.05) : vec3(0.55, 0.53, 0.49); float sh = 0.55 + 0.45 * smoothstep(1.0, 0.0, abs(m.x) / max(wd, 0.01)); if (head < 0.0) c = vec3(0.62, 0.57, 0.50) * sh; else if (body < 0.0) c = (m.y > 0.72 ? cl : cl.zyx * 0.5) * sh * (0.85 + 0.15 * vnoise(m * 26.0)); }
          if (v.y < 0.35 && abs(v.x) < sz.x * 0.5) c = vec3(0.30, 0.24, 0.18) * (0.6 + 0.4 * r2); }
        if (ty != 4 && ty != 7 && r3 > 0.22) { float x = p.x / sz.x; float open = mix(0.12, 0.46, r1); float fold = 0.72 + 0.28 * sin(p.x * 48.0 + sin(p.y * 2.0) * 1.2); vec3 cc = mix(vec3(0.72, 0.68, 0.60), vec3(0.55, 0.40, 0.30), step(0.82, r2)) * fold * (vec3(0.30, 0.32, 0.36) * mix(1.0, 0.05, uNight) + (lit ? vec3(0.42, 0.27, 0.13) * mix(1.0, 1.5 * vF.a, uNight) : vec3(0.0))); if (ty == 3) { float bl = step(1.0 - r2 * 0.75, p.y / sz.y); c = mix(c, vec3(0.42, 0.42, 0.40) * (0.7 + 0.3 * sin(p.y * 180.0)) * 0.55, bl * step(0.5, r3)); } else { if (abs(x) > open) c = cc; else if (r2 > 0.55) c = mix(c, cc * 0.9 + 0.06, 0.55); } }
        return c; }`,
    color: /* glsl */`
      { vec3 c = vA.rgb; int ty = int(vA.a + 0.5); vec3 ab = abs(vNw); float dist = length(vViewPosition); bakedE = vB.rgb;
        if (vK == 0) { vec2 uv = ab.y > 0.7 ? vWp.xz : vec2(vWp.x + vWp.z, vWp.y); vec3 a = texture(tA, vec3(uv / 3.2 + vSd.x, 9.0)).rgb; c *= a * 2.5 * (0.82 + 0.3 * fbm(uv * 1.3)); rgh = 0.8; }
        else if (vK == 1) { c = vF.rgb; rgh = 0.38; }
        else if (vK == 2) { vec3 d = normalize(vV); d.z = min(d.z, -0.02); inner = room(vW.xy, vSz, d, vSd.x * 91.0 + 3.0, ty); if (ty == 7) { vec2 g = vW.xy * vec2(5.0, 4.0); vec2 id = floor(g); inner = mix(vec3(0.05), 0.12 * vec3(h21(id + vSd.x), h21(id + 3.0), h21(id + 7.0)), step(0.09, min(fract(g.x), fract(g.y)))); } c = vec3(0.012); rgh = 0.035 + 0.04 * fbm(vW.xy * 1.2 + vSd.x * 50.0); bm = (vec2(vnoise(vW.xy * 1.1 + vSd.x * 77.0), vnoise(vW.xy * 1.1 + 31.0 + vSd.x * 77.0)) - 0.5) * 0.02; }
        else if (vK == 3) { float s = fract(vW.y * 14.0); vec3 k = vSd.x < 0.33 ? vec3(0.055, 0.12, 0.085) : vSd.x < 0.66 ? vec3(0.09, 0.13, 0.19) : vec3(0.25, 0.23, 0.2); float e = min(fract(vW.y / vSz.y * 2.0), 1.0 - fract(vW.y / vSz.y * 2.0)); c = k * (e < 0.06 ? 1.0 : 0.45 + 0.75 * s); rgh = 0.55; }
        else if (vK == 4) { c = vec3(0.018, 0.018, 0.02); rgh = 0.42; mtl = 0.5; if (vW.z > 0.366 && vW.z < 0.387 && vW.y < 0.879 || abs(vNw.y) < 0.1 && abs(vW.x) > vSz.x * 0.5 + 0.17 && vW.z < 0.375 && vW.y < 0.88 && dist > 0.0) { float x = abs(vW.x) > vSz.x * 0.5 + 0.175 ? vW.z : vW.x; float px = 0.115; vec2 q = vec2(fract(x / px) - 0.5, vW.y); float w = max(fwidth(x / px) * 0.7, 0.0); float bar = smoothstep(0.10 + w, 0.10 - w * 0.2, abs(q.x)); vec2 s = vec2(fract(x / (px * 2.0)) - 0.5, (q.y - 0.44) / (px * 2.0)); float ring = smoothstep(0.10 + w, 0.06, abs(length(s) - 0.40)); vec2 s2 = vec2(s.x, (q.y - 0.1) / (px * 2.0)); ring = max(ring, smoothstep(0.10 + w, 0.06, abs(length(s2) - 0.36))); float a = max(max(bar, ring), step(0.83, vW.y)); if (a < 0.45) discard; } }
        else if (vK == 5) { float h = fract(vSd.x * 91.0); vec3 k = h < 0.3 ? vec3(0.02, 0.27, 0.22) : h < 0.5 ? vec3(0.42, 0.03, 0.035) : h < 0.7 ? vec3(0.70, 0.62, 0.48) : h < 0.85 ? vec3(0.045, 0.06, 0.10) : vec3(0.62, 0.30, 0.05); float st = step(0.5, fract(vW.x * 2.2)); c = mix(k, h > 0.4 ? vec3(0.72, 0.68, 0.6) : k * 0.8, st * step(0.35, fract(vSd.x * 17.0))); if (vW.z > 1.24) { float v = abs(fract(vW.x * 4.4) - 0.5); if (vW.y < vSz.y - 0.82 + 0.16 * v) discard; } rgh = 0.9; bakedE += vec3(0.05, 0.04, 0.03) * mix(1.0, 1.6, uNight); }
        else if (vK == 6) { float h = fract(vSd.x * 57.0); c = h < 0.25 ? vec3(0.02, 0.022, 0.026) : h < 0.45 ? vec3(0.13, 0.015, 0.02) : h < 0.65 ? vec3(0.02, 0.06, 0.05) : h < 0.8 ? vec3(0.03, 0.04, 0.09) : vec3(0.5, 0.44, 0.33); rgh = 0.35; if (vW.z > 0.13) { float s = h21(vec2(vSd.x * 311.0, 2.0)); vec2 q = vec2(vW.x / 4.6 + 0.5, (vW.y - vSz.y - 0.05) / 0.42); if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0 && s > 0.12) { float t = texture2D(tSign, vec2(q.x, (floor(s * 24.0) + q.y) / 24.0)).r; c = mix(c, h > 0.8 ? vec3(0.03) : vec3(0.78, 0.66, 0.42), t); inner = vec3(1.0, 0.74, 0.42) * t * uNight * 1.1 * step(h, 0.8); } } }
        else if (vK == 7) { vec2 q = vec2(vW.x / vSz.x + 0.5, vW.y / vSz.y / 0.8); vec2 g = vec2(fract(q.x * 2.0), fract(q.y * 2.0 + 0.0)); vec2 e = min(g, 1.0 - g); float pn = min(e.x * 0.6, e.y); c = vF.rgb * (0.85 + 0.25 * fbm(vec2(vW.x * 30.0, vW.y * 2.0))) * (pn < 0.1 ? 1.0 : pn < 0.13 ? 0.45 : 0.88); if (abs(q.x - 0.5) < 0.006) c *= 0.2; rgh = 0.42; }
        float ao = vK == 1 || vK == 7 ? 0.7 : (vK == 0 && vW.z < -0.005 ? 0.6 : 1.0); bakedE = sqrt(bakedE * bakedE + uFl) * ao; lampVis = vB.a * (vW.z < -0.01 ? 0.75 : 1.0); diffuseColor.rgb = c; specOcc = clamp(dot(vB.rgb, vec3(0.3, 0.5, 0.2)) / (uAmb * 0.89), 0.05, 1.0); if (vK == 2) specOcc = sqrt(specOcc); bakedSun = mix(1.0, smoothstep(0.15, 0.85, vB.a) * (vW.z < -0.01 ? 0.8 : 1.0), smoothstep(uFar * 0.72, uFar * 0.95, dist)); }`,
    rough: 'roughnessFactor = rgh;', normal: 'if (vK == 2) normal = normalize(normal + vec3(bm, 0.0));',
    emissive: 'metalnessFactor = mtl; if (vK == 2) { float fr = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 4.0); totalEmissiveRadiance += inner * (1.0 - fr) * mix(0.8, int(vA.a + 0.5) == 4 ? 1.7 : 2.1, uNight); } if (vK == 6) totalEmissiveRadiance += inner;',
  }, { tSign: { value: signs() } });
}
