// Nuit et pluie : lampadaires réels, phares, halos, gouttes, et reflets d'écran sur le sol mouillé.
import * as THREE from 'three';
import { Pass } from 'postprocessing';
import { G, PAGES } from './shade.ts';
import type { Pages } from './world.ts';

const TINT = [new THREE.Color(1, 0.80, 0.56), new THREE.Color(1, 0.62, 0.30)];
/** Source de chaque lampadaire : [est, nord, haut, type]. Mêmes formules que `lamps()` dans pipeline/common.py. */
export function lampList(P: Float32Array): number[][] {
  const o: number[][] = []; for (let i = 0; i < P.length; i += 7) { const t = P[i], a = P[i + 4], s = P[i + 5]; if (t === 0) o.push([P[i + 1] + 2.2 * Math.cos(a) * s, P[i + 2] + 2.2 * Math.sin(a) * s, P[i + 3] + 7.88 * s, 0]); else if (t === 1) o.push([P[i + 1], P[i + 2], P[i + 3] + 3.27 * s, 1]); } return o;
}
const CELL = 4, NB = 4;
/** Grille de 4 m : pour chaque case, les quatre lampadaires les plus proches (0 = aucun). */
export function lampGrid(L: number[][], pg: Pages): { w: number; h: number; id: Float32Array; pos: Float32Array; n: number; at: (x: number, y: number) => number } {
  const w = pg.n * 25, h = w, at = (x: number, y: number) => { const a = (x - pg.x0) / 100, b = (y - pg.y0) / 100, k = pg.at(x, y); return k < 0 ? -1 : (Math.floor(k / pg.n) * 25 + Math.floor((b - Math.floor(b)) * 25)) * w + (k % pg.n) * 25 + Math.floor((a - Math.floor(a)) * 25); }, id = new Float32Array(w * h * 4), ds = new Float32Array(w * h * 4).fill(1e9), pos = new Float32Array((L.length + 1) * 4);
  L.forEach((l, k) => { pos.set([l[0], l[2], -l[1], l[3]], (k + 1) * 4); const R = l[3] ? 22 : 32, i0 = Math.floor((l[0] - R - pg.x0) / CELL), i1 = Math.floor((l[0] + R - pg.x0) / CELL), j0 = Math.floor((l[1] - R - pg.y0) / CELL), j1 = Math.floor((l[1] + R - pg.y0) / CELL);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const X = pg.x0 + (i + 0.5) * CELL, Y = pg.y0 + (j + 0.5) * CELL; let d = Math.hypot(X - l[0], Y - l[1]) * (l[3] ? 1.5 : 1), n = k + 1; if (d > 34) continue; const o = at(X, Y) * 4; if (o < 0) continue; for (let q = 0; q < NB; q++) if (d < ds[o + q]) { const a = ds[o + q], b = id[o + q]; ds[o + q] = d; id[o + q] = n; d = a; n = b; } } });
  return { w, h, id, pos, n: L.length + 1, at };
}
const tex = (d: Float32Array, w: number, h: number) => { const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };

export class Night {
  group = new THREE.Group(); rain: THREE.LineSegments; private rm: THREE.ShaderMaterial; private gm: THREE.ShaderMaterial;
  constructor(P: Float32Array, pg: Pages) {
    const L = lampList(P), g = lampGrid(L, pg); G.tLI.value = tex(g.id, g.w, g.h); G.tLP.value = tex(g.pos, g.n, 1);
    // halo de chaque lampe dans l'air humide
    const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); q.setAttribute('iL', new THREE.InstancedBufferAttribute(g.pos.slice(4), 4)); q.instanceCount = L.length;
    const add = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
    this.gm = new THREE.ShaderMaterial({ ...add, uniforms: { cA: { value: TINT[0] }, cB: { value: TINT[1] }, uWet: G.uWet },
      vertexShader: 'attribute vec4 iL; varying vec2 p; varying float k, d; void main() { p = position.xy; k = iL.w; vec4 v = viewMatrix * vec4(iL.xyz, 1.0); d = -v.z; float s = mix(2.6, 1.5, k); v.xyz += normalize(-v.xyz) * 0.3; v.xy += position.xy * s; gl_Position = projectionMatrix * v; if (d < 1.0 || d > 700.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }',
      fragmentShader: 'varying vec2 p; varying float k, d; uniform vec3 cA, cB; uniform float uWet; void main() { float r = length(p); if (r > 1.0) discard; float w = max(0.055, d * 0.0011); float core = smoothstep(w, w * 0.35, r) * 14.0; float halo = pow(1.0 - r, 3.2) * (0.10 + 0.16 * uWet) * exp(-d * 0.004); gl_FragColor = vec4(mix(cA, cB, k) * (core + halo), 0.0); }' });
    const m = new THREE.Mesh(q, this.gm); m.frustumCulled = false; m.renderOrder = 6; this.group.add(m);
    // pluie : traits fixes dans un cube qui suit la caméra
    const n = 5200, A = new Float32Array(n * 6), B = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const x = Math.random(), y = Math.random(), z = Math.random(); A.set([x, y, z, x, y, z], i * 6); B[i * 2 + 1] = 1; }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(A, 3)); rg.setAttribute('e', new THREE.BufferAttribute(B, 1));
    this.rm = new THREE.ShaderMaterial({ ...add, uniforms: { uTime: G.uTime, uV: { value: new THREE.Vector3() }, uNight: G.uNight, uK: { value: 1 }, tLI: G.tLI, tLP: G.tLP, uZone: G.uZone, tPG: G.tPG, uAtl: G.uAtl },
      vertexShader: `${PAGES}attribute float e; uniform float uTime, uNight; uniform vec3 uV; uniform highp sampler2D tLI, tLP; varying vec3 c; const vec3 S = vec3(26.0, 15.0, 26.0);
        void main() { float sp = 8.5 + 2.5 * fract(position.x * 91.7); vec3 dir = vec3(0.9, -sp, 0.4); vec3 p = position * S + dir * uTime; p = mod(p - cameraPosition, S) - S * 0.5 + cameraPosition; vec3 st = (dir - uV * 0.7) * 0.022; p += st * e;
          float d = distance(p, cameraPosition); vec3 l = mix(vec3(0.30, 0.32, 0.36), vec3(0.020, 0.026, 0.040), uNight);
          ivec2 cc = lampCase(vec2(p.x, -p.z)); if (uNight > 0.5 && cc.x >= 0) { vec4 id = texelFetch(tLI, cc, 0); for (int i = 0; i < 2; i++) if (id[i] > 0.5) { vec4 q = texelFetch(tLP, ivec2(int(id[i] + 0.5), 0), 0); float r = distance(q.xyz, p); l += (q.w > 0.5 ? vec3(1.0, 0.62, 0.3) * 1.1 : vec3(1.0, 0.8, 0.56) * 2.4) / (1.5 + r * r); } }
          c = l * smoothstep(0.6, 2.0, d) * smoothstep(13.0, 7.0, d); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
      fragmentShader: 'varying vec3 c; uniform float uK; void main() { gl_FragColor = vec4(c * uK, 0.0); }' });
    this.rain = new THREE.LineSegments(rg, this.rm); this.rain.frustumCulled = false; this.rain.renderOrder = 7; this.group.add(this.rain);
  }
  /** Gouttes : la vitesse de la voiture couche les traits. */
  update(v: number[], rain: boolean, inside: boolean): void { this.rain.visible = rain; (this.rm.uniforms.uV.value as THREE.Vector3).set(v[0], v[1], v[2]); this.rm.uniforms.uK.value = inside ? 0.55 : 1; this.group.children[0].visible = G.uNight.value > 0.5; }
}

const VS = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 1.0, 1.0); }';
/** Reflets sur le sol mouillé, par lancer de rayons dans la profondeur de l'image. L'alpha du rendu porte 1 − part de miroir. */
export class WetPass extends Pass {
  private half = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false }); private copy: THREE.ShaderMaterial; private ssr: THREE.ShaderMaterial; private c3: THREE.PerspectiveCamera;
  constructor(cam: THREE.PerspectiveCamera, steps: number) {
    super('WetPass'); this.c3 = cam; this.needsDepthTexture = true;
    this.copy = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 vUv; uniform sampler2D t; void main() { vec3 c = texture2D(t, vUv).rgb; bool ok = c.r >= 0.0 && c.r < 6e4 && c.g >= 0.0 && c.g < 6e4 && c.b >= 0.0 && c.b < 6e4; gl_FragColor = vec4(ok ? min(c, vec3(24.0)) : vec3(0.0), 1.0); }', uniforms: { t: { value: null } }, depthTest: false, depthWrite: false });
    this.ssr = new THREE.ShaderMaterial({ vertexShader: VS, depthTest: false, depthWrite: false, defines: { STEPS: steps }, uniforms: { t: { value: null }, h: { value: this.half.texture }, d: { value: null }, P: { value: new THREE.Matrix4() }, iP: { value: new THREE.Matrix4() }, iV: { value: new THREE.Matrix4() }, V: { value: new THREE.Matrix4() }, uTime: G.uTime, uRain: G.uRain, px: { value: new THREE.Vector2() } },
      fragmentShader: /* glsl */`varying vec2 vUv; uniform sampler2D t, h; uniform highp sampler2D d; uniform mat4 P, iP, V, iV; uniform float uTime, uRain; uniform vec2 px;
      float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
      float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
      vec3 vp(vec2 u) { vec4 q = iP * vec4(vec3(u, texture2D(d, u).r) * 2.0 - 1.0, 1.0); return q.xyz / q.w; }
      vec2 drops(vec2 w) { vec2 s = vec2(0.0); for (int k = 0; k < 2; k++) { vec2 q = w * (k == 0 ? 2.6 : 4.1) + float(k) * 7.3, id = floor(q), f = fract(q) - 0.5; float r0 = h21(id + 3.1), tt = fract(uTime * 1.5 + r0 * 7.0); vec2 c = f - (vec2(h21(id + floor(uTime * 1.5 + r0 * 7.0)), h21(id + 9.0)) - 0.5) * 0.5; float r = length(c), w2 = sin((r - tt * 0.42) * 55.0) * smoothstep(0.09, 0.0, abs(r - tt * 0.42)) * (1.0 - tt); s += c / max(r, 1e-3) * w2; } return s; }
      void main() { vec4 c = texture2D(t, vUv); float m = clamp(1.0 - c.a, 0.0, 1.0); gl_FragColor = vec4(c.rgb, 1.0); if (m < 0.02 || c.a > 0.99) return;
        vec3 p = vp(vUv); vec3 a = vp(vUv + vec2(px.x, 0.0)) - p, b = p - vp(vUv - vec2(px.x, 0.0)), e = vp(vUv + vec2(0.0, px.y)) - p, f = p - vp(vUv - vec2(0.0, px.y)); vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(e.z) < abs(f.z) ? e : f));
        vec3 w = (iV * vec4(p, 1.0)).xyz, up = (iV * vec4(n, 0.0)).xyz; up = normalize(mix(up, vec3(0.0, 1.0, 0.0), smoothstep(0.90, 0.985, up.y))); float dist = length(p), rough = mix(0.34, 0.035, smoothstep(0.35, 0.9, m));
        float fd = smoothstep(60.0, 8.0, dist); vec2 mi = (vec2(vn(w.xz * 21.0), vn(w.xz * 21.0 + 40.0)) - 0.5) * rough * 0.20 + (vec2(vn(w.xz * 1.7), vn(w.xz * 1.7 + 11.0)) - 0.5) * 0.012; mi += drops(w.xz) * 0.05 * uRain * fd * smoothstep(0.3, 0.8, m); n = normalize((V * vec4(normalize(up + vec3(mi.x, 0.0, mi.y)), 0.0)).xyz);
        vec3 v = normalize(p), r = reflect(v, n); float nv = clamp(dot(-v, n), 0.0, 1.0); if (dot(r, n) < 0.02) r = normalize(r + n * 0.05); float F = 0.025 + 0.975 * pow(1.0 - nv, 5.0);
        float j = h21(gl_FragCoord.xy * 0.37), s = 0.12 + 0.12 * j, q0 = 0.0; vec2 hu = vec2(-1.0); float hs = 0.0; vec3 o = p + n * 0.03 * (1.0 + dist * 0.02);
        for (int i = 0; i < STEPS; i++) { vec3 k = o + r * s; if (k.z > -0.1) break; vec4 c4 = P * vec4(k, 1.0); vec2 u = c4.xy / c4.w * 0.5 + 0.5; if (u.x < 0.0 || u.x > 1.0 || u.y < 0.0 || u.y > 1.0) break; float z = vp(u).z, dz = z - k.z;
          if (dz > 0.0 && z > -6000.0) { if (dz < 0.6 + (s - q0) * 1.6) { float lo = q0, hi = s; for (int y = 0; y < 5; y++) { float md = 0.5 * (lo + hi); vec3 g = o + r * md; vec4 g4 = P * vec4(g, 1.0); vec2 gu = g4.xy / g4.w * 0.5 + 0.5; if (vp(gu).z > g.z) { hi = md; hu = gu; } else lo = md; } if (hu.x < 0.0) hu = u; hs = hi; break; } }
          q0 = s; s = s * 1.17 + 0.05; }
        if (hu.x < 0.0) return; float lod = clamp(log2(1.0 + rough * hs / (dist + hs) * 110.0), 0.0, 5.0); vec3 l = vec3(0.0); float W = 0.0; for (int i = -2; i <= 2; i++) { float g = exp(-float(i * i) * 0.35); l += textureLod(h, hu + vec2(0.0, float(i) * rough * 0.05), lod).rgb * g; W += g; } l /= W;
        float ed = smoothstep(0.0, 0.10, hu.x) * smoothstep(1.0, 0.90, hu.x) * smoothstep(1.0, 0.86, hu.y); float K = clamp(F * 1.35, 0.0, 0.92) * ed * mix(0.55, 1.0, m); gl_FragColor.rgb = mix(c.rgb, l, K); }` });
  }
  override setDepthTexture(t: THREE.Texture): void { this.ssr.uniforms.d.value = t; }
  override setSize(w: number, h: number): void { this.half.setSize(Math.max(1, w >> 1), Math.max(1, h >> 1)); this.ssr.uniforms.px.value.set(1 / w, 1 / h); }
  override render(r: THREE.WebGLRenderer, i: THREE.WebGLRenderTarget | null, o: THREE.WebGLRenderTarget | null): void {
    const u = this.ssr.uniforms, c = this.c3; this.copy.uniforms.t.value = u.t.value = i!.texture; u.P.value.copy(c.projectionMatrix); u.iP.value.copy(c.projectionMatrixInverse); u.V.value.copy(c.matrixWorldInverse); u.iV.value.copy(c.matrixWorld);
    this.fullscreenMaterial = this.copy; r.setRenderTarget(this.half); r.render(this.scene, this.camera); this.fullscreenMaterial = this.ssr; r.setRenderTarget(this.renderToScreen ? null : o); r.render(this.scene, this.camera);
  }
  override dispose(): void { this.half.dispose(); this.copy.dispose(); this.ssr.dispose(); super.dispose(); }
}
