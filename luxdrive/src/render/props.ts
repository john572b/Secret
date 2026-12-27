// Objets répétitifs instanciés : arbres (modèles proches, panneaux lointains), lampadaires, signalisation.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TILE } from '../core/format.ts';
import { mulberry, U } from './materials.ts';
import type { Stream, TileObj } from './stream.ts';

/** Arbre proche : tronc et bouquets de feuillage texturés (cartes croisées à normales sphériques). */
function treeGeo(kind: number): T.BufferGeometry {
  const r = mulberry(11 + kind), P: number[] = [], N: number[] = [], V: number[] = [], C: number[] = [];
  const quad = (c: T.Vector3, ax: T.Vector3, ay: T.Vector3, u0: number, l: number) => {
    const p = [c.clone().sub(ax).sub(ay), c.clone().add(ax).sub(ay), c.clone().add(ax).add(ay), c.clone().sub(ax).add(ay)], uv = [[0, 0], [1, 0], [1, 1], [0, 1]];
    for (const i of [0, 1, 2, 0, 2, 3]) { P.push(p[i].x, p[i].y, p[i].z); const n = p[i].clone().sub(new T.Vector3(0, kind ? p[i].y - 0.1 : 0.55, 0)).normalize(); N.push(n.x * 0.8, n.y * 0.7 + 0.35, n.z * 0.8); V.push((u0 + 0.01 + uv[i][0] * 0.48), uv[i][1]); C.push(l, l, l); }
  };
  const h = kind ? 0.98 : 0.55, seg = 6;
  for (let i = 0; i < seg; i++) { const a = i / seg * 6.283, b = (i + 1) / seg * 6.283, r0 = 0.015, r1 = kind ? 0.003 : 0.008; for (const [t, q] of [[a, 0], [b, 0], [b, 1], [a, 0], [b, 1], [a, 1]]) { const R = q ? r1 : r0; P.push(Math.sin(t) * R, q * h, Math.cos(t) * R); N.push(Math.sin(t), 0, Math.cos(t)); V.push(0.995, 0.995); C.push(0.15, 0.115, 0.085); } }
  if (kind) for (let k = 0; k < 11; k++) { const y = 0.12 + k * 0.077, R = 0.2 * (1 - k / 11.6); for (let j = 0; j < 5; j++) { const a = k * 0.9 + j * 1.2566, d = new T.Vector3(Math.sin(a), 0, Math.cos(a)), t = new T.Vector3(d.z, 0, -d.x); quad(d.clone().multiplyScalar(R * 0.52).add(new T.Vector3(0, y, 0)), t.multiplyScalar(R * 0.62), d.clone().multiplyScalar(R * 0.62).add(new T.Vector3(0, -R * 0.42, 0)).multiplyScalar(-1), 0.5, 0.62 + 0.4 * k / 11 + r() * 0.1); } }
  else for (let k = 0; k < 46; k++) { const y = r(), a = k * 2.4, rad = Math.sqrt(Math.max(0, 1 - (2 * y - 1) ** 2)) * (0.5 + 0.5 * r()) * 0.26, c = new T.Vector3(Math.sin(a) * rad, 0.36 + y * 0.56, Math.cos(a) * rad), e = new T.Euler(r() * 1.6 - 0.8, r() * 6.3, r() * 6.3), s = 0.085 + r() * 0.05; quad(c, new T.Vector3(s, 0, 0).applyEuler(e), new T.Vector3(0, s, 0).applyEuler(e), 0, 0.55 + 0.45 * y + r() * 0.14); }
  const g = new T.BufferGeometry(); for (const [n, v, k] of [['position', P, 3], ['normal', N, 3], ['uv', V, 2], ['color', C, 3]] as [string, number[], number][]) g.setAttribute(n, new T.Float32BufferAttribute(v, k)); return g;
}
function leaves(): T.Texture {
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const x = c.getContext('2d')!, r = mulberry(3);
  for (let i = 0; i < 300; i++) { const a = r() * 6.283, q = Math.sqrt(r()) * 104, l = 0.6 + r() * 0.6; x.fillStyle = `rgb(${74 * l | 0},${104 * l | 0},${42 * l | 0})`; x.beginPath(); x.ellipse(128 + Math.cos(a) * q, 128 + Math.sin(a) * q, 9 + r() * 6, 5 + r() * 3, r() * 6.3, 0, 6.3); x.fill(); }
  x.lineCap = 'round'; for (let i = 0; i < 330; i++) { const v = r(), sd = r() < 0.5 ? -1 : 1, L = (0.25 + 0.75 * v) * 96, y = 12 + v * 226, l = 0.55 + r() * 0.55, k = r(); x.strokeStyle = `rgb(${38 * l | 0},${66 * l | 0},${40 * l | 0})`; x.lineWidth = 3.4; x.beginPath(); x.moveTo(384 + sd * L * k * 0.8, y); x.lineTo(384 + sd * (L * k * 0.8 + 13), y + 15); x.stroke(); }
  x.fillStyle = '#fff'; x.fillRect(500, 0, 12, 12);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
}

function impostor(): T.Texture {
  const c = document.createElement('canvas'); c.width = 256; c.height = 256; const x = c.getContext('2d')!, r = mulberry(5);
  for (let k = 0; k < 2; k++) {
    x.save(); x.translate(k * 128, 0); x.beginPath(); x.rect(1, 0, 126, 256); x.clip();
    x.fillStyle = '#4a3a29'; x.fillRect(60, 170, 8, 86);
    for (let i = 0; i < (k ? 900 : 1100); i++) {
      let px, py, s; const u = r();
      if (k) { py = 8 + u * 226; px = 64 + (r() - 0.5) * 2 * (4 + (py / 234) * 46); s = 5 + r() * 5; } else { const a = r() * 6.283, q = Math.sqrt(r()); px = 64 + Math.cos(a) * q * 52; py = 98 + Math.sin(a) * q * 90; s = 6 + r() * 8; }
      const l = (k ? 0.5 : 0.62) + 0.55 * (1 - py / 220) + (px - 64) / 260 + (r() - 0.5) * 0.35;
      x.fillStyle = k ? `rgb(${38 * l | 0},${62 * l | 0},${40 * l | 0})` : `rgb(${70 * l | 0},${98 * l | 0},${42 * l | 0})`;
      x.beginPath(); x.ellipse(px, py, s, s * 0.7, r() * 3, 0, 6.3); x.fill();
    }
    x.restore();
  }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; return t;
}

const NEAR = 105;
export class Props {
  readonly root = new T.Group();
  private s: Stream; private near: T.InstancedMesh[]; private last = new T.Vector3(1e9, 0, 0); private dirty = true;
  private bbMat: T.Material; private bb = new Map<string, T.Mesh>(); private quad: T.BufferGeometry;
  private lamp: T.InstancedMesh; private glow: T.Points; private signs = new Map<string, T.Group>(); private signGeo: Record<string, T.BufferGeometry>; private signMat = new Map<number, T.Material>(); private pole = new T.MeshStandardMaterial({ color: 0x8b9094, roughness: 0.5, metalness: 0.6 });
  readonly spots: T.SpotLight[] = []; signals = { phase: 0 }; private sigMat: T.MeshBasicMaterial[] = []; density = 1;
  private MAXT = 2600;

  constructor(s: Stream) {
    this.s = s;
    const lt = leaves(), tm = new T.MeshLambertMaterial({ vertexColors: true, map: lt, alphaTest: 0.4, side: T.DoubleSide });
    this.near = [0, 1].map((k) => { const m = new T.InstancedMesh(treeGeo(k), tm, this.MAXT); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; m.count = 0; this.root.add(m); return m; });
    // panneaux orientés vers la caméra, effacés là où le modèle complet prend le relais
    const mat = new T.MeshLambertMaterial({ map: impostor(), alphaTest: 0.42, side: T.DoubleSide });
    mat.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 inst; attribute float kind; varying float vSh;')
        .replace('#include <uv_vertex>', '#include <uv_vertex>\n vMapUv = vec2((uv.x + kind) * 0.5, uv.y);')
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(vec3(uv.x - 0.5, 0.9, 0.4));')
        .replace('#include <begin_vertex>', `vec3 wp = (modelMatrix * vec4(inst.xyz, 1.0)).xyz; vec2 dv = cameraPosition.xz - wp.xz; float dd = length(dv); vec2 rt = vec2(dv.y, -dv.x) / max(dd, 0.001);
          float on = step(${NEAR.toFixed(1)}, dd) * step(dd, 1500.0); vec3 transformed = inst.xyz + (vec3(rt.x, 0.0, rt.y) * position.x * 0.62 + vec3(0.0, position.y, 0.0)) * inst.w * on; vSh = 0.75 + 0.5 * fract(inst.x * 0.37 + inst.z * 0.21);`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vSh;').replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb *= vSh;');
    };
    this.bbMat = mat; this.quad = new T.PlaneGeometry(1, 1).translate(0, 0.5, 0);
    // lampadaires
    const lg = mergeGeometries([new T.CylinderGeometry(0.05, 0.085, 7.2, 6).translate(0, 3.6, 0), new T.BoxGeometry(0.06, 0.06, 1.3).translate(0, 7.2, -0.6), new T.BoxGeometry(0.2, 0.09, 0.55).translate(0, 7.18, -1.3)])!;
    this.lamp = new T.InstancedMesh(lg, this.pole, 900); this.lamp.frustumCulled = false; this.lamp.castShadow = true; this.lamp.count = 0; this.root.add(this.lamp);
    const gg = new T.BufferGeometry(); gg.setAttribute('position', new T.BufferAttribute(new Float32Array(900 * 3), 3));
    this.glow = new T.Points(gg, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { uN: U.uNight },
      vertexShader: 'uniform float uN; varying float vF; void main() { vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = clamp(900.0 / -p.z, 3.0, 130.0); vF = exp(p.z * 0.0012); }',
      fragmentShader: 'uniform float uN; varying float vF; void main() { float d = length(gl_PointCoord - 0.5) * 2.0; float a = pow(max(0.0, 1.0 - d), 3.0) * 0.9 + smoothstep(0.18, 0.05, d); gl_FragColor = vec4(vec3(1.0, 0.78, 0.5) * a, a * uN * vF); }' }));
    this.glow.frustumCulled = false; this.root.add(this.glow);
    for (let i = 0; i < 5; i++) { const l = new T.SpotLight(0xffc98a, 0, 34, 1.15, 0.8, 1.2); this.spots.push(l); this.root.add(l, l.target); }
    const disc = new T.CircleGeometry(0.33, 20), post = new T.CylinderGeometry(0.03, 0.03, 2.5, 5).translate(0, 1.25, -0.04);
    this.signGeo = { disc: disc.clone().translate(0, 2.35, 0), post, oct: new T.CircleGeometry(0.38, 8).rotateZ(Math.PI / 8).translate(0, 2.35, 0), tri: new T.CircleGeometry(0.46, 3).rotateZ(-Math.PI / 2).translate(0, 2.4, 0), sig: new T.BoxGeometry(0.3, 0.92, 0.22).translate(0, 2.75, -0.12), bulb: new T.CircleGeometry(0.105, 12) };
    for (const c of [0xff2a16, 0xffa200, 0x18e060]) this.sigMat.push(new T.MeshBasicMaterial({ color: c }));
    for (const c of [0x3a0c08, 0x3a2806, 0x06351a]) this.sigMat.push(new T.MeshBasicMaterial({ color: c }));
  }

  private sign(code: number): T.Material {
    let m = this.signMat.get(code); if (m) return m;
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d')!;
    if (code > 0) { x.fillStyle = '#c8102e'; x.fillRect(0, 0, 128, 128); x.fillStyle = '#fff'; x.beginPath(); x.arc(64, 64, 47, 0, 7); x.fill(); x.fillStyle = '#111'; x.font = `bold ${code > 99 ? 46 : 58}px Arial, sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(String(code), 64, 68); }
    else if (code === -1) { x.fillStyle = '#c8102e'; x.fillRect(0, 0, 128, 128); x.strokeStyle = '#fff'; x.lineWidth = 4; x.fillStyle = '#fff'; x.font = 'bold 40px Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('STOP', 64, 66); }
    else { x.fillStyle = '#c8102e'; x.fillRect(0, 0, 128, 128); x.fillStyle = '#fff'; x.beginPath(); x.moveTo(30, 44); x.lineTo(98, 44); x.lineTo(64, 104); x.fill(); }
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
    m = new T.MeshStandardMaterial({ map: t, roughness: 0.4, side: T.DoubleSide, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.06 }); this.signMat.set(code, m); return m;
  }

  tile(t: TileObj, on: boolean): void {
    this.dirty = true;
    const b = this.bb.get(t.key); if (b) { this.root.remove(b); b.geometry.dispose(); this.bb.delete(t.key); }
    const g = this.signs.get(t.key); if (g) { this.root.remove(g); this.signs.delete(t.key); }
    if (!on || !t.mesh) return;
    const a = t.mesh.trees;
    if (a?.length) {
      const st = this.density < 1 ? Math.round(1 / this.density) : 1, n = Math.floor(a.length / 5 / st), q = new T.InstancedBufferGeometry(), I = new Float32Array(n * 4), K = new Float32Array(n); let my = 0;
      for (let i = 0; i < n; i++) { const o = i * 5 * st; I.set([a[o], a[o + 1] - 0.3, a[o + 2], a[o + 3]], i * 4); K[i] = a[o + 4]; my += a[o + 1] / n; }
      q.index = this.quad.index; q.setAttribute('position', this.quad.getAttribute('position')); q.setAttribute('uv', this.quad.getAttribute('uv')); q.setAttribute('normal', this.quad.getAttribute('normal'));
      q.setAttribute('inst', new T.InstancedBufferAttribute(I, 4)); q.setAttribute('kind', new T.InstancedBufferAttribute(K, 1)); q.instanceCount = n;
      q.boundingSphere = new T.Sphere(new T.Vector3(TILE / 2, my, -TILE / 2), 420);
      const m = new T.Mesh(q, this.bbMat); this.bb.set(t.key, m); this.root.add(m);
    }
    const s = t.mesh.signs;
    if (s?.length) {
      const G = new T.Group();
      for (let i = 0; i < s.length; i += 5) {
        const o = new T.Group(), c = s[i + 4]; o.position.set(s[i], s[i + 1], s[i + 2]); o.rotation.y = s[i + 3];
        o.add(new T.Mesh(this.signGeo.post, this.pole));
        if (c === -3) { o.add(new T.Mesh(this.signGeo.sig, this.dark)); for (let k = 0; k < 3; k++) { const q = new T.Mesh(this.signGeo.bulb, this.sigMat[3 + k]); q.position.set(0, 3.03 - k * 0.28, 0.0); q.userData.k = k; q.userData.ax = Math.abs(Math.sin(s[i + 3])) > 0.7 ? 1 : 0; o.add(q); } o.userData.sig = true; } else o.add(new T.Mesh(c > 0 ? this.signGeo.disc : c === -1 ? this.signGeo.oct : this.signGeo.tri, this.sign(c)));
        G.add(o);
      }
      this.signs.set(t.key, G); this.root.add(G);
    }
    this.positions();
  }
  private dark = new T.MeshStandardMaterial({ color: 0x15171a, roughness: 0.6 });

  positions(): void {
    this.dirty = true;
    for (const m of [this.bb, this.signs] as Map<string, T.Object3D>[]) for (const [k, o] of m) { const [X, Y] = k.split('_').map(Number); o.position.set(X * TILE - this.s.OE, 0, -(Y * TILE - this.s.ON)); }
  }

  update(cam: T.Vector3, focus: T.Vector3, dt: number): void {
    // cycle commun des feux : 0 vert axe NS, 1 orange, 2 vert axe EO, 3 orange
    this.signals.phase = (this.signals.phase + dt) % 40;
    const ph = this.signals.phase;
    for (const G of this.signs.values()) for (const o of G.children) if (o.userData.sig) for (const c of o.children) if (c.userData.k !== undefined) { const p = (ph + (c.userData.ax ? 20 : 0)) % 40, on = p < 16 ? 2 : p < 19 ? 1 : 0; (c as T.Mesh).material = this.sigMat[c.userData.k === on ? on : 3 + c.userData.k]; }
    const U2 = this.spots; if (U.uNight.value < 0.02) for (const l of U2) l.intensity = 0;
    if (!this.dirty && this.last.distanceToSquared(cam) < 64) return;
    this.dirty = false; this.last.copy(cam);
    const M = new T.Matrix4(), q = new T.Quaternion(), up = new T.Vector3(0, 1, 0), p = new T.Vector3(), sc = new T.Vector3(), n = [0, 0]; let nl = 0; const best: [number, number, number, number, number][] = [];
    const gp = this.glow.geometry.getAttribute('position') as T.BufferAttribute;
    for (const t of this.s.tiles.values()) {
      if (!t.mesh || !t.group) continue;
      const ox = t.group.position.x, oz = t.group.position.z, dx = Math.max(ox - cam.x, 0, cam.x - ox - TILE), dz = Math.max(oz - TILE - cam.z, 0, cam.z - oz);
      const a = t.mesh.trees, d0 = dx * dx + dz * dz;
      if (a && d0 < (NEAR + 9) ** 2) for (let i = 0; i < a.length; i += 5) {
        const x = a[i] + ox, z = a[i + 2] + oz, d = (x - cam.x) ** 2 + (z - cam.z) ** 2, k = a[i + 4];
        if (d > (NEAR + 9) ** 2 || n[k] >= this.MAXT) continue;
        const h = a[i + 3], r = (a[i] * 13.7 + a[i + 2] * 7.3) % 6.28;
        M.compose(p.set(x, a[i + 1] - 0.15, z), q.setFromAxisAngle(up, r), sc.set(h * 1.25, h, h * 1.25)); this.near[k].setMatrixAt(n[k]++, M);
      }
      const l = t.mesh.lamps;
      if (l) for (let i = 0; i < l.length && nl < 900; i += 4) {
        const x = l[i] + ox, y = l[i + 1], z = l[i + 2] + oz, d = (x - cam.x) ** 2 + (z - cam.z) ** 2; if (d > 700 * 700) continue;
        // la potence pointe vers la chaussée : (sin, cos) = direction (E, N)
        const s = Math.sin(l[i + 3]), c = Math.cos(l[i + 3]);
        M.compose(p.set(x, y, z), q.setFromAxisAngle(up, -l[i + 3]), sc.set(1, 1, 1)); this.lamp.setMatrixAt(nl, M);
        gp.setXYZ(nl, x + s * 1.3, y + 7.05, z - c * 1.3); nl++;
        const f = (x - focus.x) ** 2 + (z - focus.z) ** 2; if (f < 6400) best.push([f, x + s * 1.3, y + 7.05, z - c * 1.3, y]);
      }
    }
    for (const k of [0, 1]) { this.near[k].count = n[k]; this.near[k].instanceMatrix.needsUpdate = true; }
    this.lamp.count = nl; this.lamp.instanceMatrix.needsUpdate = true; gp.needsUpdate = true; this.glow.geometry.setDrawRange(0, nl);
    best.sort((a, b) => a[0] - b[0]);
    for (let i = 0; i < U2.length; i++) { const b = best[i]; if (!b) { U2[i].intensity = 0; continue; } U2[i].position.set(b[1], b[2], b[3]); U2[i].target.position.set(b[1], b[4], b[3]); U2[i].target.updateMatrixWorld(); U2[i].intensity = 48 * U.uNight.value; }
  }
}
