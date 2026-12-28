// Passants : ils longent les trottoirs et les rues piétonnes, et s'écartent devant les voitures.
import * as THREE from 'three';
import type { Phys } from './phys.ts';
import { newContact } from './phys.ts';
type P2 = [number, number];
interface Man { p: P2[]; s: number[]; L: number; at: number; dir: number; v: number; off: number; side: number; kind: number; ph: number; pause: number; col: THREE.Color; h: number; hd: number; x: number; y: number; z: number }
const CLOTHES = ['#20242c', '#6b7078', '#8c2f2b', '#27405e', '#c9c3b4', '#3d4a38', '#7a5a3c', '#e3e1da', '#51324f', '#1c3b3a'].map((c) => new THREE.Color(c));
export class People {
  group = new THREE.Group(); men: Man[] = []; private near: THREE.InstancedMesh[]; private far: THREE.InstancedMesh[]; private ph: Phys; private W: { p: P2[]; s: number[]; L: number; c: P2 }[]; private c = newContact(); private n: number; private lx = 0; private ly = 0;
  constructor(ph: Phys, walks: P2[][], k: Record<string, THREE.BufferGeometry>, mat: THREE.Material, n: number) {
    this.ph = ph; this.n = n; this.W = walks.map((p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, s, L: s[s.length - 1], c: p[p.length >> 1] }; }).filter((w) => w.L > 12);
    const mk = (g: THREE.BufferGeometry) => { const h = g.clone(); h.setAttribute('iCol', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); const m = new THREE.InstancedMesh(h, mat, n); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.count = 0; this.group.add(m); return m; };
    this.near = [0, 1, 2].map((i) => mk(k[`ped${i}n`])); this.far = [0, 1, 2].map((i) => mk(k[`ped${i}f`]));
  }
  /** Un passant sur un trottoir situé entre r0 et r1 mètres du joueur. */
  private born(x: number, y: number, r0: number, r1: number): Man | null {
    for (let t = 0; t < 60; t++) { const w = this.W[(Math.random() * this.W.length) | 0]; if (Math.hypot(w.c[0] - x, w.c[1] - y) > r1 + 60) continue; const at = Math.random() * w.L, m: Man = { p: w.p, s: w.s, L: w.L, at, dir: Math.random() < 0.5 ? 1 : -1, v: 1.05 + Math.random() * 0.5, off: (Math.random() - 0.5) * 1.1, side: 0, kind: (Math.random() * 3) | 0, ph: Math.random() * 6, pause: Math.random() < 0.18 ? 1e9 : 0, col: CLOTHES[(Math.random() * CLOTHES.length) | 0], h: 0.93 + Math.random() * 0.13, hd: NaN, x: 0, y: 0, z: NaN }; this.pos(m); const d = Math.hypot(m.x - x, m.y - y); if (d > r0 && d < r1) return m; } return null;
  }
  private pos(m: Man): number { let i = 1; while (i < m.s.length - 1 && m.s[i] < m.at) i++; const a = m.p[i - 1], b = m.p[i], l = m.s[i] - m.s[i - 1] || 1, t = (m.at - m.s[i - 1]) / l, ux = (b[0] - a[0]) / l, uy = (b[1] - a[1]) / l, o = m.off + m.side; m.x = a[0] + (b[0] - a[0]) * t + uy * o; m.y = a[1] + (b[1] - a[1]) * t - ux * o; return Math.atan2(ux * m.dir, uy * m.dir); }
  update(dt: number, x: number, y: number, me: { x: number; y: number; v: number }): void {
    dt = Math.min(dt, 0.1); if (Math.hypot(x - this.lx, y - this.ly) > 60) this.men.length = 0; this.lx = x; this.ly = y; const first = !this.men.length; for (let i = 0; i < 6 && this.men.length < this.n || first && i < this.n; i++) { const m = this.born(x, y, first ? 3 : 60, 130); if (m) this.men.push(m); }
    const a = [0, 0, 0], b = [0, 0, 0], M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), s = new THREE.Vector3();
    for (let i = this.men.length; i--;) {
      const m = this.men[i]; let go = 1; if (m.pause > 0) { m.pause -= dt; go = 0; }
      const dx = m.x - me.x, dy = m.y - me.y, near = Math.hypot(dx, dy); if (near < 7 && me.v > 1) { m.pause = 0; go = 2.2; const h = m.hd, r = dx * Math.cos(h) - dy * Math.sin(h); m.side += (r * m.dir >= 0 ? 1 : -1) * dt * 2.6; m.side = Math.max(-1.8, Math.min(1.8, m.side)); } else m.side *= Math.exp(-dt * 0.5);
      m.at += m.dir * m.v * go * dt; if (m.at < 0 || m.at > m.L) { m.at = Math.max(0, Math.min(m.L, m.at)); m.dir *= -1; }
      const hd = this.pos(m), e = hd - m.hd; m.hd = m.hd === m.hd ? m.hd + (e - Math.round(e / 6.283185) * 6.283185) * Math.min(1, dt * 5) : hd; const d = Math.hypot(m.x - x, m.y - y); if (d > 160) { this.men.splice(i, 1); continue; }
      this.ph.contact(m.x, m.y, m.z === m.z ? m.z + 0.7 : 200, this.c); m.z = m.z === m.z ? m.z + (this.c.z - m.z) * Math.min(1, dt * 10) : this.c.z; m.ph = go ? (m.ph + m.v * go * dt * 4.4) % 6.283185 : 0; const K = d < 20 ? this.near : this.far, n = d < 20 ? a : b, mesh = K[m.kind], j = n[m.kind]++;
      q.setFromAxisAngle(Y, Math.PI - m.hd); M.compose(v.set(m.x, m.z + (go ? Math.abs(Math.cos(m.ph)) * 0.025 - 0.02 : 0), -m.y), q, s.setScalar(m.h)); mesh.setMatrixAt(j, M); (mesh.geometry.attributes.iCol as THREE.InstancedBufferAttribute).setXYZW(j, m.col.r, m.col.g, m.col.b, go ? m.ph + 0.001 : 0);
    }
    for (const [L, N] of [[this.near, a], [this.far, b]] as const) for (let k = 0; k < 3; k++) { const m = L[k]; m.count = N[k]; m.visible = N[k] > 0; m.instanceMatrix.needsUpdate = true; (m.geometry.attributes.iCol as THREE.InstancedBufferAttribute).needsUpdate = true; }
  }
}
