// Horizon : relief national à 64 m (et débord Copernicus au-delà de la frontière) autour de la caméra.
import * as T from 'three';
import { gunzip, unGrid } from '../core/format.ts';
import { U } from './materials.ts';

export interface FarGrid { x0: number; y0: number; step: number; w: number; h: number }

export class Far {
  readonly mesh = new T.Group();
  private uni = { uH: { value: null as T.Texture | null }, uTex: { value: null as T.Texture | null }, uOff: { value: new T.Vector2() }, uGrid: { value: new T.Vector4() }, uNear: { value: 3000 }, uSnap: { value: new T.Vector2() } };
  private g: FarGrid; private heights: Float32Array;

  constructor(g: FarGrid, h: Float32Array, tex: T.Texture) {
    this.g = g; this.heights = h;
    const ht = new T.DataTexture(h, g.w, g.h, T.RedFormat, T.FloatType);
    ht.minFilter = ht.magFilter = T.NearestFilter; ht.needsUpdate = true;
    this.uni.uH.value = ht; this.uni.uTex.value = tex;
    this.uni.uGrid.value.set(g.x0, g.y0, g.step, 0);
    for (const [st, n, hole] of [[64, 160, 0], [256, 160, 64 * 72]] as [number, number, number][]) {
      const m = new T.Mesh(ring(n, st, hole), this.material(st));
      m.frustumCulled = false; m.receiveShadow = false; this.mesh.add(m);
    }
  }

  static async load(base: string, man: { far: [string, number]; farTex: [string, number]; farGrid: FarGrid }): Promise<Far> {
    const [a, b] = await Promise.all([fetch(base + man.far[0]).then((r) => r.arrayBuffer()), fetch(base + man.farTex[0]).then((r) => r.blob())]);
    const h = unGrid(await gunzip(new Uint8Array(a)), man.farGrid.w, man.farGrid.h);
    const t = new T.Texture(await createImageBitmap(b, { imageOrientation: 'flipY' }));
    t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.anisotropy = 8; t.needsUpdate = true;
    return new Far(man.farGrid, h, t);
  }

  heightAt(E: number, N: number): number {
    const g = this.g, i = Math.max(0, Math.min(g.w - 1, Math.round((E - g.x0) / g.step))), j = Math.max(0, Math.min(g.h - 1, Math.round((N - g.y0) / g.step)));
    return this.heights[j * g.w + i];
  }

  update(E: number, N: number, OE: number, ON: number, near: number): void {
    const s = 256, cx = Math.round(E / s) * s, cy = Math.round(N / s) * s;
    this.mesh.position.set(cx - OE, 0, -(cy - ON));
    this.uni.uOff.value.set(cx, cy); this.uni.uNear.value = near;
    this.uni.uSnap.value.set(E - cx, -(N - cy));
  }

  private material(step: number): T.Material {
    const m = new T.MeshStandardMaterial({ roughness: 1 }), g = this.g;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.uni, { uNight: U.uNight, uWet: U.uWet });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        uniform sampler2D uH; uniform vec2 uOff, uSnap; uniform vec4 uGrid; uniform float uNear; varying vec2 vG;
        float hAt(vec2 w) { ivec2 i = clamp(ivec2(floor((w - uGrid.xy) / uGrid.z + 0.5)), ivec2(0), ivec2(${g.w - 1}, ${g.h - 1})); return texelFetch(uH, i, 0).r; }`)
        .replace('#include <beginnormal_vertex>', `
          vec2 wE = uOff + vec2(position.x, -position.z); float S_ = ${step.toFixed(1)};
          vec3 objectNormal = normalize(vec3(hAt(wE - vec2(S_, 0.0)) - hAt(wE + vec2(S_, 0.0)), 2.0 * S_, hAt(wE + vec2(0.0, S_)) - hAt(wE - vec2(0.0, S_))));`)
        .replace('#include <begin_vertex>', `
          vG = (wE - uGrid.xy) / (uGrid.z * vec2(${(g.w - 1).toFixed(1)}, ${(g.h - 1).toFixed(1)}));
          float d_ = max(abs(position.x - uSnap.x), abs(position.z - uSnap.y));
          // passe sous les tuiles détaillées : aucun trou possible pendant leur chargement
          vec3 transformed = vec3(position.x, hAt(wE) - 34.0 * (1.0 - smoothstep(uNear * 0.86, uNear, d_)) ${step > 64 ? `- 60.0 * (1.0 - smoothstep(4600.0, 5000.0, max(abs(position.x), abs(position.z))))` : ''}, position.z);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uTex; varying vec2 vG; uniform float uWet;')
        .replace('#include <map_fragment>', 'vec3 b_ = texture2D(uTex, vG).rgb; float g_ = dot(b_, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = max(mix(vec3(g_), b_, 1.22), 0.0) * 0.72 * (1.0 - 0.28 * uWet);');
    };
    m.customProgramCacheKey = () => 'far' + step;
    return m;
  }
}

function ring(n: number, step: number, hole: number): T.BufferGeometry {
  const p: number[] = [], x: number[] = [], w = n + 1;
  for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) p.push((i - n / 2) * step, 0, (j - n / 2) * step);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const cx = Math.abs((i - n / 2 + 0.5) * step), cz = Math.abs((j - n / 2 + 0.5) * step);
    if (hole && cx < hole && cz < hole) continue;
    const k = j * w + i; x.push(k, k + w, k + 1, k + 1, k + w, k + w + 1);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(new Float32Array(p.length), 3)); g.setIndex(x);
  return g;
}
