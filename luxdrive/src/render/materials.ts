// Matériaux : tous partagent la même grille de bruit et les mêmes uniformes d'ambiance.
import * as T from 'three';

export const U = {
  uNoise: { value: null as T.Texture | null }, uTime: { value: 0 }, uNight: { value: 0 }, uWet: { value: 0 },
  uSky: { value: new T.Color(0.6, 0.75, 0.95) }, uSunDir: { value: new T.Vector3(0.4, 0.8, 0.3) }, 
  uCam: { value: new T.Vector3() },
};

export function noiseTexture(): T.Texture {
  // bruit répétable à quatre canaux : grain fin, mottes, taches larges, brins
  const n = 256, d = new Uint8Array(n * n * 4), r = mulberry(7);
  const lat = (k: number) => { const a = new Float32Array(k * k); for (let i = 0; i < k * k; i++) a[i] = r(); return a; };
  const smp = (a: Float32Array, k: number, x: number, y: number) => {
    const u = x / n * k, v = y / n * k, i = Math.floor(u), j = Math.floor(v), fx = u - i, fy = v - j, s = (t: number) => t * t * (3 - 2 * t);
    const g = (p: number, q: number) => a[((q % k + k) % k) * k + ((p % k + k) % k)], X = s(fx), Y = s(fy);
    return (g(i, j) * (1 - X) + g(i + 1, j) * X) * (1 - Y) + (g(i, j + 1) * (1 - X) + g(i + 1, j + 1) * X) * Y;
  };
  const a8 = lat(8), a16 = lat(16), a32 = lat(32), a64 = lat(64), a128 = lat(128);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const k = (y * n + x) * 4;
    d[k] = 255 * (0.65 * r() + 0.35 * smp(a128, 128, x, y));
    d[k + 1] = 255 * (0.5 * smp(a32, 32, x, y) + 0.3 * smp(a64, 64, x, y) + 0.2 * smp(a128, 128, x, y));
    d[k + 2] = 255 * (0.55 * smp(a8, 8, x, y) + 0.3 * smp(a16, 16, x, y) + 0.15 * smp(a32, 32, x, y));
    d[k + 3] = 255 * Math.pow(smp(a128, 128, x * 3, y), 1.5);
  }
  const t = new T.DataTexture(d, n, n, T.RGBAFormat);
  t.wrapS = t.wrapT = T.RepeatWrapping; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}
export function mulberry(a: number): () => number {
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}

const VHEAD = `varying vec3 vW;`;
const FHEAD = `varying vec3 vW; uniform sampler2D uNoise; uniform float uTime, uNight, uWet; uniform vec3 uSky, uSunDir, uCam;`;
type Hook = { vhead?: string; vmain?: string; fhead?: string; color: string; rough?: string; normal?: string; emissive?: string };

/** L'origine flottante saute par multiples de 1024 m : les fréquences sont calées pour que rien ne bouge. */
const snap = (s: string) => s.replace(/(vW\.(?:xz|zx)) \* ([\d.]+)/g, (_, a, f) => `${a} * ${(Math.max(1, Math.round(+f * 1024)) / 1024).toFixed(8)}`);

function hook(m: T.Material, h: Hook, own: Record<string, T.IUniform> = {}): void {
  h = { ...h, color: snap(h.color) };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, own);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${VHEAD}\n${h.vhead ?? ''}`)
      // coordonnées monde modulo 1024 m : précision stable quel que soit l'endroit du pays
      .replace('#include <fog_vertex>', `#include <fog_vertex>\n vec4 wp_ = modelMatrix * vec4(transformed, 1.0); vW = wp_.xyz;\n${h.vmain ?? ''}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${FHEAD}\n${h.fhead ?? ''}`)
      .replace('#include <map_fragment>', h.color)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness;\n${h.rough ?? ''}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${h.normal ?? ''}`)
      .replace('#include <emissivemap_fragment>', h.emissive ?? '');
  };
  m.customProgramCacheKey = () => h.color + (h.fhead ?? '') + (h.vmain ?? '') + (h.emissive ?? '') + (h.rough ?? '');
}

/** Sol : orthophoto officielle, enrichie de près par un détail propre à l'occupation du sol. */
export function groundMaterial(map: T.Texture | null, lc: T.Texture | null, detail: boolean): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.95, metalness: 0 });
  hook(m, {
    vhead: 'varying vec2 vT;', vmain: 'vT = vec2(position.x, -position.z) / 512.0;',
    fhead: `varying vec2 vT; uniform sampler2D uMap, uLc; float water = 0.0;`,
    color: `
      vec2 tuv = clamp(vT, 0.002, 0.998);
      vec3 base = ${map ? 'texture2D(uMap, tuv).rgb' : 'vec3(0.12,0.16,0.07)'};
      float dist = length(vW - vec3(uCam));
      ${detail ? `
      vec2 jit = (texture2D(uNoise, vW.xz * 0.043).gb - 0.5) * 0.006;
      float c = floor(texture2D(uLc, clamp(vT + jit, 0.004, 0.996)).r * 255.0 + 0.5);
      float near = 1.0 - smoothstep(60.0, 420.0, dist);
      vec4 n1 = texture2D(uNoise, vW.xz * 0.21), n2 = texture2D(uNoise, vW.xz * 0.031), n3 = texture2D(uNoise, vW.zx * 0.93);
      float lum = dot(base, vec3(0.3, 0.6, 0.1));
      float d = (n1.r - 0.5) * 0.5 + (n1.g - 0.5) * 0.7 + (n3.a - 0.45) * 0.5;
      if (c == 3.0) { water = 1.0; }
      else if (c == 1.0) { float f = sin(vW.x * 2.2028 + n2.b * 9.0) * 0.5 + 0.5; base *= 1.0 + near * (d * 0.8 + (f - 0.5) * 0.18); }
      else if (c == 5.0 || c == 6.0 || c == 7.0 || c == 9.0) { base *= 1.0 + near * (n1.r - 0.5) * 0.5; }
      else if (c == 8.0) { base *= 1.0 + near * (d + (step(0.5, fract(vW.x * 0.5)) - 0.5) * 0.35); }
      else { base = mix(base, base * vec3(0.92, 1.08, 0.8), near * 0.35); base *= 1.0 + near * d * 1.25; }
      if (c > 3.5 && c < 7.5) base = mix(vec3(lum) * vec3(1.03, 1.0, 0.95), base, 0.45);
      base *= 0.86 + 0.28 * n2.b;
      ` : 'float c = 0.0;'}
      if (water > 0.5) {
        vec2 w = texture2D(uNoise, vW.xz * 0.05 + uTime * 0.012).gb + texture2D(uNoise, vW.zx * 0.083 - uTime * 0.017).gb - 1.0;
        vec3 V = normalize(uCam - vW); vec3 N = normalize(vec3(w.x * 0.22, 1.0, w.y * 0.22));
        float fr = 0.04 + 0.96 * pow(1.0 - max(dot(N, V), 0.0), 5.0);
        base = mix(mix(base, vec3(0.02, 0.05, 0.05), 0.6), uSky * 0.75, clamp(fr, 0.0, 0.9));
      }
      // l'orthophoto contient déjà l'éclairage du vol : on revient vers un albédo
      float lu_ = dot(base, vec3(0.3, 0.6, 0.1)); base = mix(vec3(lu_), base, 1.22) * 0.72 * (1.0 - 0.28 * uWet);
      diffuseColor.rgb = max(base, 0.0);`,
    rough: 'roughnessFactor = mix(roughnessFactor, 0.25, water); roughnessFactor -= uWet * 0.25;',
  }, { uMap: { value: map }, uLc: { value: lc } });
  return m;
}

/** Chaussées : enrobé, gravier, chemin de terre, trottoir selon l'attribut de type. */
export function roadMaterial(): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.92, metalness: 0, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  hook(m, {
    vhead: 'varying vec2 vK;', vmain: 'vK = uv;', fhead: 'varying vec2 vK;',
    color: `
      vec4 a = texture2D(uNoise, vW.xz * 0.9), b = texture2D(uNoise, vW.xz * 0.06), e = texture2D(uNoise, vW.zx * 0.23);
      float dd = 1.0 - smoothstep(25.0, 140.0, length(vW - uCam));
      vec3 col;
      if (vK.x < 0.6) { float t = 0.088 - fract(vK.x) * 0.06; col = vec3(t * 1.03, t, t * 0.97) * (1.0 + (b.b - 0.5) * 0.45 + (b.g - 0.5) * 0.2); col *= 1.0 + dd * (a.r - 0.5) * 0.9;
        float crack = smoothstep(0.01, 0.0, abs(e.g - 0.5)) * dd; col *= 1.0 - 0.16 * crack * step(0.6, b.g); }
      else if (vK.x < 1.6) { col = vec3(0.30, 0.27, 0.22) * (0.8 + 0.4 * b.g) * (1.0 + dd * (a.r - 0.5) * 0.9); }
      else if (vK.x < 2.6) { float g = smoothstep(0.42, 0.62, e.g); col = mix(vec3(0.21, 0.165, 0.105), vec3(0.10, 0.13, 0.05), g * 0.75) * (0.8 + 0.4 * b.b) * (1.0 + dd * (a.r - 0.5) * 0.8); }
      else { vec2 p = vW.xz * 2.0; float j = step(0.94, max(fract(p.x), fract(p.y))) * dd; col = vec3(0.26, 0.255, 0.245) * (0.85 + 0.3 * b.g) * (1.0 - 0.3 * j); }
      float pud = vK.x < 0.6 ? smoothstep(0.52, 0.72, b.b + (e.g - 0.5) * 0.25) * uWet : 0.0;
      col *= 1.0 - 0.45 * uWet;
      diffuseColor.rgb = col;`,
    rough: 'roughnessFactor = mix(roughnessFactor, 0.42, uWet * step(vK.x, 0.6)); roughnessFactor = mix(roughnessFactor, 0.06, pud);',
  });
  return m;
}

/** Marquage : ligne continue ou tirets selon l'attribut. */
export function markMaterial(): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.7, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  hook(m, {
    vhead: 'varying vec2 vK;', vmain: 'vK = uv;', fhead: 'varying vec2 vK;',
    color: `
      float dl = length(vW - uCam);
      float per = vK.x < 1.5 ? 0.0 : vK.x < 2.5 ? 9.0 : vK.x < 3.5 ? 6.0 : 18.0, on = vK.x < 2.5 ? 3.0 : vK.x < 3.5 ? 3.0 : 6.0;
      if (per > 0.0 && mod(vK.y, per) > on) discard;
      float wear = texture2D(uNoise, vW.xz * 0.35).g;
      diffuseColor.rgb = vec3(0.62) * (0.75 + 0.35 * wear);
      if (dl > 700.0) discard;`,
    emissive: 'totalEmissiveRadiance += vec3(0.0);',
  });
  return m;
}

/** Façades : baies par étage, portes, bardage industriel ; fenêtres éclairées la nuit. */
export function wallMaterial(): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.88 });
  hook(m, {
    vhead: 'varying vec2 vK; attribute float aux; flat varying float vS;', vmain: 'vK = uv; vS = aux;',
    fhead: `varying vec2 vK; flat varying float vS; float glow = 0.0; float glass = 0.0; vec3 glowC = vec3(1.0, 0.72, 0.4);
      float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }`,
    color: `
      float st = floor(vS), sd = fract(vS);
      float dl = length(vW - uCam);
      vec4 n = texture2D(uNoise, vK * 0.11), g = texture2D(uNoise, vK * 0.9);
      vec3 pal;
      float k = floor(sd * 9.0);
      pal = k < 1.0 ? vec3(0.72, 0.69, 0.62) : k < 2.0 ? vec3(0.76, 0.75, 0.72) : k < 3.0 ? vec3(0.66, 0.56, 0.40) : k < 4.0 ? vec3(0.70, 0.62, 0.50) : k < 5.0 ? vec3(0.55, 0.53, 0.50)
          : k < 6.0 ? vec3(0.68, 0.52, 0.44) : k < 7.0 ? vec3(0.78, 0.74, 0.62) : k < 8.0 ? vec3(0.42, 0.24, 0.17) : vec3(0.62, 0.64, 0.64);
      vec3 col = pal * (0.88 + 0.2 * n.b) * (0.95 + 0.1 * g.r);
      float fl = st == 1.0 ? 3.1 : 2.85, wd = st == 1.0 ? 2.1 + sd : 2.6 + sd * 1.2;
      float x = vK.x / wd + sd * 3.0, y = vK.y / fl;
      vec2 c = vec2(fract(x), fract(y)), id = vec2(floor(x), floor(y));
      float r = h1(id.x * 3.1 + id.y * 17.7 + sd * 91.0);
      float aa = clamp(fwidth(x) * 1.5, 0.01, 0.5), ab = clamp(fwidth(y) * 1.5, 0.01, 0.5);
      if (st == 2.0) {                                   // hangar : bardage nervuré
        pal = sd < 0.4 ? vec3(0.55, 0.57, 0.58) : sd < 0.6 ? vec3(0.32, 0.36, 0.42) : sd < 0.8 ? vec3(0.68, 0.67, 0.64) : vec3(0.40, 0.16, 0.13);
        float rib = 1.0 - smoothstep(20.0, 90.0, dl);
        col = pal * (0.9 + 0.12 * n.b) * (1.0 - 0.12 * rib * step(0.7, fract(vK.x * 3.0)));
        float band = smoothstep(2.9, 3.0, vK.y) * (1.0 - smoothstep(4.0, 4.1, vK.y));
        glass = band * step(0.35, sd) * step(0.12, fract(vK.x * 0.4)); 
      } else if (st < 2.0) {
        float w0 = st == 1.0 ? 0.14 : 0.29, w1 = 1.0 - w0, y0 = st == 1.0 ? 0.26 : 0.32, y1 = st == 1.0 ? 0.86 : 0.80;
        float win = smoothstep(w0 - aa, w0 + aa, c.x) * (1.0 - smoothstep(w1 - aa, w1 + aa, c.x)) * smoothstep(y0 - ab, y0 + ab, c.y) * (1.0 - smoothstep(y1 - ab, y1 + ab, c.y));
        win *= step(0.0, id.y) * step(0.08, r);
        float frame = smoothstep(w0 - 0.05, w0 - 0.03, c.x) * (1.0 - smoothstep(w1 + 0.03, w1 + 0.05, c.x)) * smoothstep(y0 - 0.05, y0 - 0.03, c.y) * (1.0 - smoothstep(y1 + 0.02, y1 + 0.04, c.y)) * step(0.0, id.y) * step(0.08, r);
        col = mix(col, vec3(0.80, 0.79, 0.76), frame * (st == 0.0 ? 0.8 : 0.3) * (1.0 - smoothstep(60.0, 200.0, dl)));
        if (id.y == 0.0 && st == 0.0 && r > 0.72) { float door = step(0.3, c.x) * step(c.x, 0.68) * step(c.y, 0.74); col = mix(col, vec3(0.16, 0.10, 0.07) + sd * 0.12, door); win = 0.0; }
        glass = win;
        float mid = step(abs(c.x - 0.5), 0.018) * (1.0 - smoothstep(30.0, 90.0, dl)); glass *= 1.0 - mid;
        col = mix(col, col * 0.62, (1.0 - smoothstep(0.35, 0.45, vK.y)) * 0.6);
      }
      float lit = step(0.62, h1(r * 7.7 + floor(uTime / 97.0 + r * 5.0)));
      vec3 V = normalize(uCam - vW);
      vec3 gl = mix(vec3(0.045, 0.055, 0.065), uSky * 0.45, 0.25 + 0.4 * pow(1.0 - abs(V.y), 2.0) * n.g);
      col = mix(col, gl, glass);
      glow = glass * lit * uNight; glowC = mix(vec3(1.0, 0.66, 0.34), vec3(0.85, 0.92, 1.0), step(0.8, r) * step(0.5, st));
      col *= 0.72 + 0.28 * smoothstep(-0.5, 2.5, vK.y);
      diffuseColor.rgb = col;`,
    rough: 'roughnessFactor = mix(roughnessFactor, 0.12, glass);',
    emissive: 'totalEmissiveRadiance += glowC * glow * 1.4;',
  });
  return m;
}

/** Toitures : teinte réelle lue sur l'orthophoto de la tuile. */
export function roofMaterial(map: T.Texture | null): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.85, side: T.DoubleSide });
  hook(m, {
    vhead: 'varying vec2 vK; attribute float aux; flat varying float vS;', vmain: 'vK = uv; vS = aux;', fhead: 'varying vec2 vK; flat varying float vS; uniform sampler2D uMap;',
    color: `
      float flat_ = step(1.5, vS), sd = fract(vS);
      vec3 o = ${map ? 'texture2D(uMap, clamp(vK, 0.002, 0.998)).rgb' : 'vec3(0.1)'};
      vec3 ref = sd < 0.6 ? vec3(0.055, 0.058, 0.066) : sd < 0.85 ? vec3(0.085, 0.075, 0.07) : vec3(0.17, 0.065, 0.04);
      vec3 col = mix(mix(ref, o, 0.62), o, flat_);
      float dl = length(vW - uCam), dn = 1.0 - smoothstep(30.0, 130.0, dl);
      vec4 n = texture2D(uNoise, vW.xz * 0.5);
      col *= 1.0 + dn * ((n.r - 0.5) * 0.35 - (1.0 - flat_) * 0.22 * step(0.86, fract(vW.y * 3.4)));
      diffuseColor.rgb = col * mix(0.95, 0.6, flat_) * (1.0 - 0.3 * uWet);`,
    rough: 'roughnessFactor -= uWet * 0.35;',
  }, { uMap: { value: map } });
  return m;
}

/** Ouvrages : béton, garde-corps, glissières, parois et plafonds de tunnels. */
export function structMaterial(): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.85, side: T.DoubleSide });
  hook(m, {
    vhead: 'varying vec2 vK;', vmain: 'vK = uv;', fhead: 'varying vec2 vK; float tl = 0.0;',
    color: `
      vec4 n = texture2D(uNoise, vW.xz * 0.07 + vW.y * 0.05), a = texture2D(uNoise, (vW.xz + vW.y) * 0.6);
      vec3 col = vec3(0.36, 0.355, 0.34) * (0.75 + 0.45 * n.g) * (0.93 + 0.14 * a.r);
      if (vK.x > 0.5 && vK.x < 2.5) { col = vec3(0.42, 0.44, 0.46) * (0.85 + 0.2 * step(0.35, abs(vK.y - 0.5))); }
      else if (vK.x > 2.5 && vK.x < 3.5) { col = mix(vec3(0.55, 0.54, 0.50), vec3(0.62, 0.45, 0.12), step(0.60, vK.y) * step(vK.y, 0.63)); tl = 0.16; }
      else if (vK.x > 3.5 && vK.x < 4.5) { col = vec3(0.16); float s = step(0.6, fract(length(vW.xz) * 0.0)) ; tl = 0.10 + s * 0.0; }
      diffuseColor.rgb = col;`,
    emissive: 'totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.86, 0.62) * tl * 2.6;',
  });
  return m;
}

export function railMaterial(): T.Material {
  const m = new T.MeshStandardMaterial({ roughness: 0.8, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  hook(m, {
    vhead: 'varying vec2 vK;', vmain: 'vK = uv;', fhead: 'varying vec2 vK;',
    color: `
      vec4 n = texture2D(uNoise, vW.xz * 0.8);
      vec3 col = vec3(0.20, 0.17, 0.145) * (0.7 + 0.6 * n.r);
      if (vK.x < 0.5) { if (fract(vK.y / 0.6) < 0.42) col = vec3(0.26, 0.25, 0.235) * (0.85 + 0.3 * n.g); }
      else if (vK.x < 1.5) col = vec3(0.34, 0.33, 0.33); else col = vec3(0.33);
      diffuseColor.rgb = col;`,
  });
  return m;
}
