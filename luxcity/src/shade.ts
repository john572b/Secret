// Matières et lumière : texture en tableau, éclairage indirect précalculé, brume atmosphérique, cascades d'ombres.
import * as THREE from 'three';
import { CSM } from 'three/examples/jsm/csm/CSM.js';

export const G = {
  tA: { value: null as THREE.Texture | null }, tN: { value: null as THREE.Texture | null }, tBake: { value: null as THREE.Texture | null }, uZone: { value: new THREE.Vector4() }, /** Page de chaque carré de 100 m : colonne, ligne, présence, tuile chargée. */ tPG: { value: null as THREE.Texture | null }, uAtl: { value: 1 },
  uSun: { value: new THREE.Vector3() }, uSunCol: { value: new THREE.Color() }, uTime: { value: 0 }, uFar: { value: 220 }, uFogA: { value: new THREE.Color(0.62, 0.72, 0.86) }, uFogB: { value: new THREE.Color(1.5, 1.05, 0.68) }, uFogD: { value: 0.00034 }, uWet: { value: 0 }, uRain: { value: 0 },
  /** 0 jour, 1 nuit. L'alpha des cartes de lumière vaut alors la part visible des lampadaires, non du soleil. */
  uNight: { value: 0 }, uAmb: { value: 0.62 }, uFl: { value: 0.026 }, tLI: { value: null as THREE.Texture | null }, tLP: { value: null as THREE.Texture | null },
  /** Voitures proches : phares (est, haut, sud, allumage) et cap (x, z, feux arrière). La première est celle du joueur. */
  uHL: { value: Array.from({ length: 6 }, () => new THREE.Vector4()) }, uHD: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 0, 0)) },
};
//               asph sett sett² trot gran ashl rust ramp old  plas slate gras for  cliff smal conc tile lawn rubl metal cop paint wat asph2
export const SCALE = [4, 2, 1.6, 2, 2, 3.2, 3.2, 4, 4, 4, 2, 2, 2, 8, 2, 4, 3.2, 2, 3.2, 4, 3.2, 2, 8, 4];

/** Remplace la brume linéaire par une perspective aérienne teintée par le soleil. */
export function patchChunks(): void {
  const C = THREE.ShaderChunk as Record<string, string>;
  C.fog_pars_vertex = '#ifdef USE_FOG\n varying vec3 vFogW;\n#endif';
  C.fog_vertex = `#ifdef USE_FOG
    vFogW = (inverse(viewMatrix) * vec4(mvPosition.xyz, 1.0)).xyz;
  #endif`;
  C.fog_pars_fragment = '#ifdef USE_FOG\n varying vec3 vFogW; uniform vec3 fogColor; uniform float fogDensity; uniform vec3 uSun, uFogA, uFogB; uniform float uFogD;\n#endif';
  C.fog_fragment = `#ifdef USE_FOG
    { vec3 fv = vFogW - cameraPosition; float fd = length(fv); vec3 fr = fv / max(fd, 1e-3);
      float h0 = cameraPosition.y + 42.0, k = 0.011, fy = fr.y; float dens = exp(-max(h0, 0.0) * k) * (abs(fy) < 1e-3 ? fd : (1.0 - exp(-fd * fy * k)) / (fy * k));
      float f = 1.0 - exp(-uFogD * (dens * 1.9 + fd * 0.25)); float g = max(dot(fr, uSun), 0.0);
      vec3 fc = mix(uFogA, uFogB, pow(g, 5.0) * 0.75) + uFogB * pow(g, 40.0) * 0.5; gl_FragColor.rgb = mix(gl_FragColor.rgb, fc, clamp(f, 0.0, 1.0)); }
  #endif`;
}

/** Retrouve la page d'un point (est, nord) ; z vaut 0 hors de la zone. `lampCase` : case de 4 m de la grille des lampadaires. */
export const PAGES = /* glsl */`
  uniform sampler2D tPG; uniform vec4 uZone; uniform float uAtl;
  vec4 pageOf(vec2 en, out vec2 f) { vec2 q = (en - uZone.xy) / 100.0, c = floor(q); f = q - c; if (c.x < 0.0 || c.y < 0.0 || c.x >= uZone.z || c.y >= uZone.w) return vec4(0.0); return floor(texelFetch(tPG, ivec2(c), 0) * 255.0 + 0.5); }
  ivec2 lampCase(vec2 en) { vec2 f; vec4 p = pageOf(en, f); return p.z < 0.5 ? ivec2(-1) : ivec2(p.xy * 25.0 + floor(f * 25.0)); }
`;
const COMMON = /* glsl */`${PAGES}
  uniform sampler2DArray tA, tN; uniform sampler2D tBake; uniform vec3 uSunCol; uniform float uTime, uFar, uWet, uRain, uNight, uAmb, uFl; uniform highp sampler2D tLI, tLP; uniform vec4 uHL[6], uHD[6];
  #define BAKED_SUN bakedSun
  #define AMBK 1.45
  float bakedSun = 1.0; vec3 bakedE = vec3(0.0); float specOcc = 1.0, lampVis = 1.0;
  float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
  float fbm(vec2 p) { return vnoise(p) * 0.5 + vnoise(p * 2.03 + 7.1) * 0.27 + vnoise(p * 4.1 + 3.3) * 0.15; }
  vec4 groundBake(vec3 w) { vec2 f; vec4 pg = pageOf(w.xz * vec2(1.0, -1.0), f); if (pg.z < 0.5) return mix(vec4(0.7, 0.8, 1.0, 1.0), vec4(0.03, 0.055, 0.12, 1.0), uNight); vec4 b = texture2D(tBake, (pg.xy * 102.0 + 1.0 + f * 100.0) / (102.0 * uAtl)); return vec4(b.rgb * b.rgb * 4.0, b.a); }
`;
const NRM = /* glsl */`
  vec3 bump(vec3 N, vec3 P, vec2 uv, vec2 m, float k) { vec3 q0 = dFdx(P), q1 = dFdy(P); vec2 s0 = dFdx(uv), s1 = dFdy(uv); vec3 a = cross(q1, N), b = cross(N, q0); vec3 T = a * s0.x + b * s1.x, B = a * s0.y + b * s1.y; float d = max(dot(T, T), dot(B, B)); float s = d == 0.0 ? 0.0 : inversesqrt(d); return normalize(T * (m.x * s * k) + B * (m.y * s * k) + N); }
`;
const LIGHTMAPS = /* glsl */`
  #if defined( RE_IndirectDiffuse )
    #ifdef BAKED
      irradiance += bakedE * PI;
    #else
      { vec4 gb = groundBake(vWp); float up = clamp((vWp.y - vGy) / 22.0, 0.0, 1.0); float o = mix(clamp(dot(gb.rgb, vec3(0.3, 0.5, 0.2)) / uAmb, 0.05, 1.3), 1.0, up * up); vec3 nw = inverseTransformDirection(geometryNormal, viewMatrix);
        irradiance += getIBLIrradiance(geometryNormal) * o * AMB * 1.35 + gb.rgb * PI * mix(0.35 * (0.5 - 0.5 * nw.y), 0.7 * (1.0 - up), uNight); lampVis = mix(gb.a, 1.0, up); specOcc = clamp(o, 0.0, 1.0); }
    #endif
  #endif
  #if defined( RE_Direct )
    if (uNight > 0.5) {
      IncidentLight ll; ll.visible = true; ivec2 cc = lampCase(vec2(vWp.x, -vWp.z)); vec4 id = cc.x < 0 || cc.y < 0 ? vec4(0.0) : texelFetch(tLI, cc, 0);
      if (lampVis > 0.004) for (int i = 0; i < 4; i++) { if (id[i] < 0.5) break; vec4 lp = texelFetch(tLP, ivec2(int(id[i] + 0.5), 0), 0); vec3 v = lp.xyz - vWp; float r2 = dot(v, v), r = sqrt(r2); if (r > 33.5) continue; float c = v.y / max(r, 1e-3), f = clamp((34.0 - r) / 14.0, 0.0, 1.0);
        float k = lp.w < 0.5 ? 150.0 * clamp(c * 1.15 + 0.1, 0.03, 1.0) : 24.0 * clamp(0.62 + 0.38 * c, 0.2, 1.0); ll.color = (lp.w < 0.5 ? vec3(1.0, 0.80, 0.56) : vec3(1.0, 0.62, 0.30)) * (k * f * f * (3.0 - 2.0 * f) / max(r2, 0.5) * lampVis); ll.direction = normalize((viewMatrix * vec4(v, 0.0)).xyz);
        RE_Direct(ll, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); }
      for (int i = 0; i < 6; i++) { vec4 q = uHL[i], hd = uHD[i]; if (q.w < 0.01) continue; vec3 v = q.xyz - vWp; float r2 = dot(v, v); if (r2 > 3600.0) continue; float r = sqrt(r2), hz = max(length(v.xz), 0.05), az = -dot(v.xz, hd.xy) / hz, el = -v.y / hz, fd = clamp((60.0 - r) / 40.0, 0.0, 1.0);
        float hb = smoothstep(0.42, 0.97, az) * mix(0.03, 1.0, smoothstep(0.035, -0.025, el)) * step(0.0, az); if (hb > 0.001) { ll.color = vec3(1.0, 0.95, 0.88) * (1100.0 * q.w * hb * fd / max(r2, 14.0)); ll.direction = normalize((viewMatrix * vec4(v, 0.0)).xyz); vec3 s0 = reflectedLight.directSpecular; RE_Direct(ll, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); vec3 sd = (reflectedLight.directSpecular - s0) * 0.05; reflectedLight.directSpecular = s0 + sd / (1.0 + sd * 1.6); }
        if (hd.z > 0.0) { vec3 u = v - vec3(hd.x, -0.15, hd.y) * 4.25; float u2 = dot(u, u); if (u2 < 200.0) { float bk = smoothstep(-0.1, 0.6, dot(u.xz, hd.xy) / max(length(u.xz), 0.05)); ll.color = vec3(1.0, 0.045, 0.02) * (2.6 * hd.z * bk / max(u2, 0.4)) * clamp((14.0 - sqrt(u2)) / 8.0, 0.0, 1.0); ll.direction = normalize((viewMatrix * vec4(u, 0.0)).xyz); RE_Direct(ll, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); } } }
    }
  #endif
  #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
    { float so = clamp(specOcc, 0.0, 1.0); radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * mix(so * so, 1.0, 0.06);
    #ifdef USE_CLEARCOAT
      clearcoatRadiance += getIBLRadiance(geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness) * mix(so, 1.0, 0.15);
    #endif
    }
  #endif`;

let csm: CSM | null = null, gen = 0; const mats = new Set<THREE.Material>();
export function makeCSM(scene: THREE.Scene, cam: THREE.PerspectiveCamera, cascades: number, size: number, far: number, sun: THREE.Vector3): CSM {
  if (csm) { csm.remove(); csm.dispose(); }
  gen++; csm = new CSM({ camera: cam, parent: scene, cascades, maxFar: far, mode: 'practical', shadowMapSize: size, lightDirection: sun.clone().negate(), lightIntensity: 1, lightNear: 1, lightFar: 900, lightMargin: 260, shadowBias: -0.00016 } as never); csm.fade = true;
  const L = THREE.ShaderChunk as Record<string, string>; const src = L.lights_fragment_begin;
  if (!src.includes('BAKED_SUN')) L.lights_fragment_begin = '#ifndef BAKED_SUN\n#define BAKED_SUN 1.0\n#endif\n' + src.replace(/getDirectionalLightInfo\( directionalLight, directLight \);/g, 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= BAKED_SUN;');
  for (const l of csm.lights) { l.shadow.normalBias = 0.05; l.shadow.radius = 1.1; }
  G.uFar.value = far; for (const m of mats) { hook(m); m.needsUpdate = true; }
  return csm;
}
type Hook = { vPars?: string; vMain?: string; vEnd?: string; fPars?: string; color?: string; normal?: string; rough?: string; emissive?: string; phys?: string; baked?: boolean; amb?: string; wp?: string; end?: string };
function hook(m: THREE.Material): void {
  const h = m.userData.h as Hook; csm!.setupMaterial(m as THREE.MeshStandardMaterial); const prev = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    prev.call(m, s, r); Object.assign(s.uniforms, G, m.userData.u ?? {});
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp; varying float vGy;\n${h.vPars ?? ''}`).replace('#include <beginnormal_vertex>', h.vMain ? `${h.vMain}` : '#include <beginnormal_vertex>\nvec3 P0 = position; vGy = -1e3;').replace('#include <begin_vertex>', 'vec3 transformed = P0;').replace('#include <project_vertex>', h.wp ?? '#include <project_vertex>\n{ vec4 q = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\n q = instanceMatrix * q; vGy = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).y;\n#else\n vGy = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).y;\n#endif\n vWp = (modelMatrix * q).xyz; }') ;
    if (h.vEnd) s.vertexShader = s.vertexShader.replace(/}\s*$/, h.vEnd + '\n}');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWp; varying float vGy;\n#define AMB ${h.amb ?? '1.0'}\n${COMMON}${NRM}${h.fPars ?? ''}`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n${h.color ?? ''}`).replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${h.rough ?? ''}`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${h.normal ?? ''}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${h.emissive ?? ''}`).replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\n${h.phys ?? ''}`).replace('#include <lights_fragment_maps>', LIGHTMAPS)
      .replace('#include <opaque_fragment>', '#ifdef WETG\n diffuseColor.a = 1.0;\n#endif\n{ vec3 o = outgoingLight; bool ok = o.r >= 0.0 && o.r < 6e4 && o.g >= 0.0 && o.g < 6e4 && o.b >= 0.0 && o.b < 6e4; if (!ok) outgoingLight = diffuseColor.r >= 0.0 && diffuseColor.r < 2.0 ? diffuseColor.rgb * 0.1 : vec3(0.02); }\n#include <opaque_fragment>' + (h.end ?? ''));
  };
  m.customProgramCacheKey = () => `${m.userData.key as string}${csm!.cascades}_${gen}`;
}
export function register<T extends THREE.Material>(m: T, key: string, h: Hook, u: object = {}): T { m.userData.h = h; m.userData.key = key; m.userData.u = u; m.defines = { ...m.defines, ...(h.baked ? { BAKED: 1 } : {}) }; mats.add(m); if (csm) hook(m); return m; }

const SUNFAR = 'float fz = smoothstep(uFar * 0.72, uFar * 0.98, -vViewPosition.z * -1.0);';
/** Matière du monde bâti et du sol. `ground` : projection plane, falaises en triplanaire. */
export function worldMaterial(ground: boolean, decal = false): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0, side: ground || decal ? THREE.FrontSide : THREE.DoubleSide });
  if (decal) { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; m.transparent = false; }
  return register(m, `world${+ground}${+decal}`, {
    baked: true,
    vPars: 'attribute vec4 nl; attribute vec2 tuv; attribute vec4 col; attribute vec4 bk; varying vec2 vT; varying vec4 vC, vB; flat varying int vL; varying vec3 vNw;',
    vMain: 'vec3 objectNormal = nl.xyz; vec3 P0 = position; vGy = 0.0; vT = tuv / 256.0; vC = vec4(pow(col.rgb, vec3(2.2)), col.a * 1.992); vB = vec4(bk.rgb * bk.rgb * 4.0, bk.a); vL = int(floor(nl.w * 127.0 + 0.5)); vNw = nl.xyz;',
    fPars: `varying vec2 vT; varying vec4 vC, vB; flat varying int vL; varying vec3 vNw; const float SC[24] = float[24](${SCALE.map((v) => v.toFixed(2)).join(',')}); vec3 nrT = vec3(0.5, 0.5, 0.8); vec2 uvT; float nK = 1.0; float gCliff = 0.0; bool isW = false; bool isMetal = false; float wetM = 0.0, pud = 0.0;`,
    color: /* glsl */`
      { int l = vL; ${ground || decal ? 'int lx = 0;' : 'int lx = l > 23 ? l : 0; if (l == 24) l = 9; if (l == 25) l = 19; if (l == 26) l = 10; if (l == 27) l = 15;'} ${ground ? `vec2 uv = vWp.xz; vec3 an = abs(vNw); 
          if ((l == 11 || l == 12 || l == 13 || l == 17 || l == 3) && vNw.y < 0.80) { gCliff = smoothstep(0.80, 0.62, vNw.y); }` : 'vec2 uv = vT;'}
        float sc = SC[l]; uvT = uv / sc; vec3 a = texture(tA, vec3(uvT, float(l))).rgb; nrT = texture(tN, vec3(uvT, float(l))).rgb;
        float dist = length(vViewPosition);
        ${ground ? `// deux échelles : casse la répétition
          vec2 u2 = mat2(0.8, 0.6, -0.6, 0.8) * uv / (sc * 5.3); vec3 b = texture(tA, vec3(u2, float(l))).rgb; float mac = fbm(uv * 0.045), mi = fbm(uv * 0.6); a *= mix(vec3(1.0), b / 0.4, l == 11 || l == 12 ? 0.55 : 0.3); a *= 0.78 + 0.5 * mac;
          if (l == 0) { float p = smoothstep(0.52, 0.56, vnoise(floor(uv * 0.16) + 0.5 + 0.02 * mi)); a *= mix(1.0, 0.86, p); float crack = smoothstep(0.006, 0.0, abs(fbm(uv * 0.21 + 0.13 * mi) - 0.47)) * step(0.55, vnoise(uv * 0.07 + 4.0)); a *= 1.0 - 0.3 * crack; a *= 0.9 + 0.2 * mi; }
          if (l == 11) a = mix(a, a * vec3(1.35, 1.12, 0.6), smoothstep(0.42, 0.75, mac));
          if (l == 22) { isW = true; nK = 0.35; vec2 f = uv * 0.12 + vec2(uTime * 0.03, uTime * 0.017); nrT = (texture(tN, vec3(f, 22.0)).rgb + texture(tN, vec3(uv * 0.31 - uTime * 0.04, 22.0)).rgb) * 0.5; }
          if (gCliff > 0.0) { vec2 cu = an.x > an.z ? vec2(vWp.z, vWp.y) : vec2(vWp.x, vWp.y); vec3 c = texture(tA, vec3(cu / 8.0, 13.0)).rgb * (0.6 + 0.8 * fbm(cu * 0.2)) * vec3(0.30, 0.235, 0.155) / vC.rgb; float moss = smoothstep(0.45, 0.7, fbm(cu * 0.13 + 3.0)); c = mix(c, a * vec3(0.7, 0.8, 0.5), moss * 0.7); a = mix(a, c, gCliff); nrT = mix(nrT, texture(tN, vec3(cu / 8.0, 13.0)).rgb, gCliff); }` : `
          if (l == 5 || l == 6 || l == 9 || l == 14 || l == 15 || l == 16 || l == 7 || l == 18) { float st = fbm(vec2(vWp.x + vWp.z, 0.0) * 1.7 + vec2(0.0, vWp.y * 0.10)); float mac = fbm(vec2(vWp.x - vWp.z * 0.7, vWp.y) * 0.21); a *= 0.80 + 0.24 * st + 0.20 * mac; if (l == 9) a *= 0.94 + 0.12 * vnoise(vec2(vWp.x + vWp.z, vWp.y) * 0.9); }
          if (l == 10) { float mac = fbm(uv * 0.35); a *= 0.75 + 0.55 * mac; float mo = smoothstep(0.56, 0.78, fbm(uv * 0.8 + 9.0)); a = mix(a, a * vec3(0.95, 1.1, 0.75), mo * 0.5); }
          isMetal = l == 19;
          if (lx == 24) { vec2 g = uv / vec2(0.25, 0.075), px = max(fwidth(g), vec2(1e-3)); g.x += 0.5 * mod(floor(g.y), 2.0); vec2 id = floor(g), q = abs(fract(g) - 0.5); vec2 m = smoothstep(vec2(0.47, 0.40) - px * 0.5, vec2(0.485, 0.46) + px * 0.5, q); float j = max(m.x, m.y) * smoothstep(1.3, 0.35, px.y), k = h21(id); a = mix(a * (0.80 + 0.4 * mix(0.5, k, smoothstep(1.2, 0.3, px.y))) * mix(vec3(1.0), vec3(1.06, 0.98, 0.94), k), vec3(0.26, 0.245, 0.225) / max(vC.rgb * 2.5, vec3(0.16)), j * 0.6); nrT.xy += (step(0.5, fract(g)) - 0.5) * m * 0.35; }
          if (lx == 27) { vec2 g = uv / vec2(1.38, 0.92), w = max(fwidth(g), vec2(1e-4)); vec2 q = 0.5 - abs(fract(g) - 0.5); float j = max(1.0 - smoothstep(0.004, 0.006 + w.x, q.x), 1.0 - smoothstep(0.006, 0.009 + w.y, q.y)), k = h21(floor(g)); a = vec3(dot(a, vec3(0.33))) * 0.35 + 0.255; a *= (0.93 + 0.14 * k) * (0.92 + 0.16 * fbm(uv * 0.4)) * (1.0 - 0.36 * j * smoothstep(0.35, 0.05, w.y)); nrT = vec3(0.5, 0.5, 0.6); }
          if (lx == 25) { float u = uv.x / 0.25, w = max(fwidth(u), 1e-3), f = smoothstep(0.9, 0.3, w), t = abs(fract(u) - 0.5) * 2.0; a = vec3(0.40) * mix(1.0, 0.80 + 0.28 * smoothstep(0.30, 0.55, t), f) * (0.9 + 0.2 * fbm(uv * vec2(0.4, 0.09))); nrT.x += (smoothstep(0.30, 0.42, t) - smoothstep(0.42, 0.55, t)) * sign(fract(u) - 0.5) * 0.35 * f; float e = abs(fract(uv.x / 6.0) - 0.5); if (e > 0.496) a *= 0.7; }
          if (lx == 26) { vec2 g = uv / vec2(0.30, 0.36), w = max(fwidth(g), vec2(1e-3)); float f = smoothstep(0.9, 0.25, max(w.x, w.y)), k = h21(floor(g)), c = abs(fract(g.x) - 0.5) * 2.0; a = vec3(0.40) * (0.86 + 0.28 * mix(0.5, k, f)) * mix(1.0, (0.72 + 0.40 * (1.0 - c * c)) * (0.70 + 0.42 * smoothstep(0.0, 0.22, fract(g.y))), f) * (0.82 + 0.36 * fbm(uv * 0.35)); nrT = vec3(0.5 + (fract(g.x) - 0.5) * 0.7 * f, 0.5, 0.85); }`}
        if (l == 0 || l == 23) a *= vec3(0.70, 0.70, 0.72); diffuseColor.rgb = a * 2.5 * vC.rgb;
        ${decal ? 'if (vL == 21) { float w = fbm(vWp.xz * 3.1) + 0.35 * vnoise(vWp.xz * 19.0); if (w < 0.30) discard; diffuseColor.rgb *= 0.75 + 0.35 * w; }' : ''}
        ${ground ? 'vec4 gb = groundBake(vWp); bakedE = gb.rgb; float bs = gb.a;' : 'bakedE = vB.rgb; float bs = vB.a;'}
        float cavity = mix(1.0, clamp(dot(a, vec3(0.33)) / 0.4, 0.0, 1.0), 0.35); bakedE = sqrt(bakedE * bakedE + uFl) * cavity * AMBK; bakedE = mix(vec3(dot(bakedE, vec3(0.2126, 0.7152, 0.0722))), bakedE, 0.72);
        lampVis = ${ground ? 'bs' : '(l < 4 || l == 23) && vNw.y > 0.9 ? 1.0 : mix(0.16, 1.0, bs)'}; specOcc = clamp(dot(bakedE, vec3(0.3, 0.5, 0.2)) / uAmb, 0.0, 1.0); bakedSun = mix(1.0, smoothstep(0.15, 0.85, bs), smoothstep(uFar * 0.72, uFar * 0.95, dist));
        ${`// sol mouillé : film d'eau partout, flaques dans les creux
          if (uWet > 0.0 && !isW && vNw.y > 0.6${ground || decal ? '' : ' && (l < 5 || l == 23)'}) { float soft = l == 11 || l == 12 || l == 13 || l == 17 ? 1.0 : 0.0; float fl = smoothstep(0.985, 0.9985, vNw.y); vec2 pw = vWp.xz; float hol = fbm(pw * 0.11) * 0.75 + fbm(pw * 0.55 + 5.0) * 0.32 + (1.0 - dot(a, vec3(0.8))) * 0.10; pud = smoothstep(0.52, 0.60, hol) * fl * (1.0 - soft) * uWet; float film = uWet * (1.0 - soft) * smoothstep(0.80, 0.97, vNw.y);
            diffuseColor.rgb *= mix(1.0, 0.52, max(film, 0.6 * soft * uWet)); diffuseColor.rgb *= mix(1.0, 0.72, pud); nK *= 1.0 - 0.92 * pud; wetM = film * mix(0.42, 1.0, pud); } if (isW) wetM = 0.9;
          if (uNight > 0.5) for (int i = 0; i < 6; i++) { vec4 q = uHL[i]; if (q.w < 0.01 || abs(q.y - vWp.y) > 2.0) continue; vec2 e = vWp.xz - q.xz + uHD[i].xy * uHD[i].w; vec2 lc = abs(vec2(dot(e, uHD[i].xy), dot(e, vec2(-uHD[i].y, uHD[i].x)))); float sh = smoothstep(uHD[i].w + 0.35, uHD[i].w - 0.6, lc.x) * smoothstep(1.35, 0.55, lc.y) * 0.88; bakedE *= 1.0 - sh; lampVis *= 1.0 - sh; }`} }`,
    end: '\n gl_FragColor.a = 1.0 - wetM;',
    rough: `roughnessFactor = clamp(nrT.z * vC.a, 0.05, 1.0); if (vL == 0 || vL == 1 || vL == 2 || vL == 3) roughnessFactor = mix(roughnessFactor, 0.82, 0.35); ${ground ? 'if (vL == 11 || vL == 12) roughnessFactor = 0.95; if (isW) roughnessFactor = 0.07; if (wetM > 0.0 && !isW) roughnessFactor = mix(min(roughnessFactor, 0.36), 0.07, pud);' : 'if (wetM > 0.0) roughnessFactor = mix(0.34, 0.08, pud); if (vL == 10) roughnessFactor = clamp(roughnessFactor * 0.85, 0.35, 1.0);'}`,
    normal: `{ vec2 nm = nrT.xy * 2.0 - 1.0; float fadeN = 1.0 - smoothstep(60.0, 260.0, length(vViewPosition)) * 0.7; ${ground ? 'normal = bump(normal, -vViewPosition, vWp.xz * vec2(1.0, 1.0), nm, nK * fadeN * 1.1);' : 'normal = bump(normal, -vViewPosition, uvT, nm, 1.0 * fadeN);'} }`,
    emissive: 'if (isMetal) { metalnessFactor = 0.75; } if (isW) { diffuseColor.rgb *= 0.6; }',
  });
}
void SUNFAR;
/** Marche des passants : jambes (0,2 et 0,4) et bras (0,6 et 0,8) balancés selon la phase portée par iCol.a. */
export const LIMBS = /* glsl */`
#ifdef USE_INSTANCING
  if (km.w > 0.1) { float leg = step(km.w, 0.5), side = (leg > 0.5 ? step(0.3, km.w) : step(0.7, km.w)) * 2.0 - 1.0, ph = iCol.a, sw = sin(ph) * side * step(0.0001, abs(ph)); float a = leg > 0.5 ? sw * 0.46 : -sw * 0.36, y0 = leg > 0.5 ? 0.93 : 1.395;
    if (leg > 0.5) { float kn = max(0.0, cos(ph) * side) * 0.75 * step(0.0001, abs(ph)) * smoothstep(0.56, 0.44, P0.y); float c = cos(kn), s = sin(kn), y = P0.y - 0.50, z = P0.z; P0.y = 0.50 + y * c + z * s; P0.z = z * c + y * s; }
    float c = cos(a), s = sin(a), y = P0.y - y0, z = P0.z; P0.y = y0 + y * c - z * s; P0.z = z * c + y * s; objectNormal.yz = vec2(objectNormal.y * c - objectNormal.z * s, objectNormal.z * c + objectNormal.y * s); }
#endif
`;
/** Objets instanciés ou mobiles : couleur par sommet, éclairage ambiant lu dans la carte du sol. */
/** Livrée du tram : flancs noirs laqués, carénage argent, nez cerclé, portes à film coloré. Rend couleur, brillance, métal, vitrage et lumière propre. */
const LIVREE = /* glsl */`
  float gR = 0.1, gM = 0.0, gG = 0.0, gF = 0.0; vec3 gE = vec3(0.0), gT = vec3(1.0);
  float ed(float lo, float v) { return clamp((v - lo) / max(fwidth(v), 1e-4) + 0.5, 0.0, 1.0); }
  float ba(float v, float lo, float hi) { return ed(lo, v) * (1.0 - ed(hi, v)); }
  float bx(vec2 p, vec2 c, vec2 h, float r) { vec2 q = abs(p - c) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
  vec3 livree() {
    float x = vTl.x, a = abs(x), h = vTl.y, y = abs(vTl.z), px = max(fwidth(h) + fwidth(a), 1e-4); vec3 S = vec3(0.60, 0.62, 0.635), K = vec3(0.0075, 0.007, 0.0075), c = S; gR = 0.27; gM = 0.55;
    float u = (h - 0.5) / 2.7, pil = 21.30 - 0.95 * u - 0.80 * u * u * u, ar = (a - 18.95) / 2.15, arch = 2.72 + 0.50 * sqrt(max(0.0, 1.0 - ar * ar)), side = 1.0 - ed(pil, a), B = ed(0.52, h) * (1.0 - ed(arch, h)) * side;
    c = mix(c, vec3(0.05), (1.0 - ed(0.36, h)));                                                                       // bas de caisse
    c = mix(c, K, B); float seam = 0.0;
    if (B > 0.0) {
      float d = 1.0, dr = 1.0, L = 0.0; vec3 F = vec3(0.10, 0.80, 0.95); float dc = -99.0, wd = 0.62;
      if (a < 2.9) { d = bx(vec2(a, h), vec2(0.0, 1.66), vec2(0.86, 0.62), 0.06); dc = 1.72; F = vec3(0.10, 0.80, 0.95); d = max(d, 0.02 - a); }
      else if (a < 9.35) { float w = (a - 3.32) / 1.40, i = floor(w); if (i >= 0.0 && i < 4.0) d = bx(vec2((fract(w) - 0.5) * 1.40, h), vec2(0.0, 1.66), vec2(0.665, 0.62), 0.06); }
      else if (a < 16.1) { dc = a < 12.7 ? 10.55 : 14.90; F = vec3(0.30, 0.95, 0.12); float w = (a - 11.36) / 1.363, i = floor(w); if (i >= 0.0 && i < 2.0) d = bx(vec2((fract(w) - 0.5) * 1.363, h), vec2(0.0, 1.66), vec2(0.645, 0.62), 0.06); }
      else { dc = 18.72; wd = 0.66; float w = (a - 16.54) / 0.735, i = floor(w); if (i >= 0.0 && i < 2.0) d = bx(vec2((fract(w) - 0.5) * 0.735, h), vec2(0.0, 1.66), vec2(0.335, 0.62), 0.06); if (a > 19.5) { d = max(bx(vec2(a, h), vec2(20.3, 1.72), vec2(0.68, 0.60), 0.05), a - pil + 0.09); gF = 1.0; } }
      if (dc > 0.0) { float r = a - dc, l = abs(r); dr = max(l - wd, h - 2.52); vec2 q = vec2(l - wd * 0.5 + 0.015, h); float t = min(bx(q, vec2(0.0, 1.69), vec2(wd * 0.5 - 0.10, 0.70), 0.03), bx(q, vec2(0.0, 0.735), vec2(wd * 0.5 - 0.10, 0.165), 0.03));
        seam = max(max(1.0 - smoothstep(0.0, 0.012 + px * 0.5, l), (1.0 - smoothstep(0.0, 0.012 + px * 0.5, abs(l - wd))) * step(h, 2.52)), (1.0 - smoothstep(0.0, 0.012 + px * 0.5, abs(h - 2.52))) * step(l, wd));
        float g = 1.0 - ed(0.0, t); gG = g; gT = mix(vec3(1.0), F, g); c = mix(c, F * 0.10, g);
        float hd = 1.0 - ed(0.042, length(vec2(l - 0.075, h - 1.28))); c = mix(c, r > 0.0 ? vec3(0.75, 0.55, 0.02) : vec3(0.55, 0.02, 0.02), hd); gE += hd * (r > 0.0 ? vec3(0.9, 0.6, 0.02) : vec3(0.5, 0.0, 0.0)) * 0.5; }
      float g = 1.0 - ed(0.0, d); gG = max(gG, g); float rim = (1.0 - g) * (1.0 - ed(0.028, d)); c = mix(c, vec3(0.05), rim); c = mix(c, vec3(0.004), g); c = mix(c, vec3(0.0), seam);
      float pan = min(abs(h - 0.99), min(abs(a - 19.46), abs(h - 2.60))); c = mix(c, vec3(0.0), (1.0 - smoothstep(0.0, 0.006 + px * 0.4, pan)) * (1.0 - gG) * 0.9); gR = mix(gR, 0.07, B); gM = mix(gM, 0.0, B);
    }
    float sw = 0.0; if (a > 9.35 && a < 16.1) sw = max(ba(a, 9.93, 11.17), ba(a, 14.28, 15.52)); else if (a < 2.9) sw = ba(a, 1.10, 2.34); else if (a > 16.1) sw = ba(a, 18.06, 19.38);
    float jaune = sw * ba(h, 0.425, 0.475); c = mix(c, vec3(0.80, 0.55, 0.015), jaune); gM *= 1.0 - jaune;                     // seuil des portes
    if (a > 19.0) {
      float ws = h > 2.62 ? 0.94 * sqrt(max(0.0, 1.0 - pow((h - 2.62) / 0.90, 2.0))) : 0.94 - 0.06 * (2.62 - h) / 1.5, f = (1.0 - ed(ws, y)) * ed(1.10, h) * ed(20.15, a);      // pare-brise, sous un capot noir
      float cab = (1.0 - ed(0.0, max(max(ws + 0.10 - y, pil + 0.17 - a), max(1.14 - h, h - 2.86)))) * step(19.8, a);
      c = mix(c, vec3(0.004), max(f, cab)); gR = mix(gR, 0.05, max(f, cab)); gM = mix(gM, 0.0, max(f, cab)); gG = max(gG, max(cab, f * (1.0 - ed(2.80, h)))); if (max(f, cab) > 0.5) gF = 2.0;
      float low = (1.0 - ed(0.66 + 0.05 * (h - 0.4), y)) * ba(h, 0.56, 1.085) * ed(21.6, a); c = mix(c, K, low); gR = mix(gR, 0.06, low); gM = mix(gM, 0.0, low);
      float li = y - 0.50 - 0.05 * smoothstep(0.78, 0.86, h), tr = max(1.0 - smoothstep(0.011, 0.013 + px, abs(li)), (1.0 - smoothstep(0.011, 0.013 + px, abs(li + 0.07))) * step(h, 0.92)) * ba(h, 0.64, 1.03) * low; vec3 lc = x > 0.0 ? vec3(1.0, 0.96, 0.88) : vec3(1.0, 0.03, 0.02); c = mix(c, lc, tr); gE += tr * lc * (x > 0.0 ? 9.0 : 3.5);   // feux en traits de lumière
      float jt = (1.0 - smoothstep(0.0, 0.006 + px * 0.4, abs(h - 0.58))) * step(y, 1.0) * step(21.9, a); c *= 1.0 - 0.7 * jt;
    }
    return c;
  }`;
/** Intérieur de la rame vu par les vitres : plafonniers, sièges, voyageurs, et le poste de conduite. */
const TRAMLIT = /* glsl */`
  if (vKm.w > 0.75) { metalnessFactor = gM; totalEmissiveRadiance += gE;
   if (gG > 0.01) {
    float h = vTl.y, sd = vTl.z > 0.0 ? 0.0 : 61.0, x = vTl.x + sd; vec3 n = normalize(vec3(vTn.x, 0.0, vTn.z)), ax = normalize(cross(vec3(0.0, 1.0, 0.0), n)), V = normalize(vWp - cameraPosition); float dn = max(0.16, abs(dot(V, n))); vec3 T = vec3(1.0, 0.90, 0.76); float L = 0.30 - 0.05 * h;
    if (gF > 1.5) {                                                                                                   // poste de conduite
      vec2 k = clamp(vec2(dot(V, ax), V.y) / dn, -3.0, 3.0), p = vec2(-vTl.z * sign(vTl.x), h), q = p + k * 2.2; L = 0.035 + 0.16 * step(abs(q.x), 0.40) * step(q.y, 2.30) * step(1.15, q.y) * (0.6 + 0.4 * step(0.05, abs(q.x))); if (q.y > 2.6) L = 0.05; if (abs(q.x) > 0.95) L = 0.02;
      vec2 e = p + k * 1.1; float hd = length(vec2(e.x, (e.y - 1.86) * 0.82)), bd = abs(e.x) - 0.22 + 0.13 * smoothstep(1.62, 1.76, e.y); if (abs(e.x) < 0.24 && e.y < 1.74) { L = 0.05; T = vec3(0.5, 0.55, 0.65); } if (vTl.x > 0.0) { if (hd < 0.10) { L = 0.12; T = vec3(0.80, 0.52, 0.38); if (e.y > 1.90) L = 0.04; } else if (bd < 0.0 && e.y < 1.75) { L = 0.06; T = vec3(0.35, 0.45, 0.8); } }
      vec2 d = p + k * 0.35; if (d.y < 1.24 + 0.05 * cos(d.x * 3.0)) { L = 0.025; T = vec3(1.0); } else if (d.y < 1.34 && abs(d.x - 0.2) < 0.13) { L = 0.5; T = vec3(0.35, 0.6, 1.0); }
      totalEmissiveRadiance += T * L * gG * mix(0.4, 0.8, uNight);
    } else {
    vec2 k = clamp(vec2(dot(V, ax) * sign(vTl.z), V.y) / dn, -3.0, 3.0);
    vec2 q = vec2(x, h) + k * 2.4;                                                                                    // paroi d'en face, plafond, plancher
    if (q.y > 2.62) { vec2 c = vec2(x, h) + k * (2.62 - h) / max(0.02, k.y); float d = (2.62 - h) / max(0.02, k.y); L = 0.55 + 1.1 * smoothstep(0.16, 0.10, abs(d - 1.2)); } else if (q.y < 0.42) { L = 0.16; T = vec3(0.7, 0.72, 0.8); }
    else if (q.y > 1.05 && q.y < 2.28 && abs(fract(q.x / 1.40) - 0.5) < 0.47) { L = 0.10 + 0.05 * smoothstep(1.0, 2.6, q.y); T = vec3(0.62, 0.74, 1.0); }
    vec2 m = vec2(x, h) + k * 1.2; if (abs(fract(m.x / 1.7) - 0.5) < 0.0105 || abs(m.y - 2.12) < 0.018) { L = 0.75; T = vec3(0.95, 0.95, 0.9); }                  // barres d'appui
    for (int j = 1; j >= 0; j--) { float dp = j == 1 ? 1.75 : 0.55; vec2 u = vec2(x, h) + k * dp; float w = 0.86, i = floor(u.x / w) + float(j) * 37.0 + sd, r = fract(sin(i * 91.7) * 4375.5), r2 = fract(sin(i * 47.3) * 2741.3), c = (fract(u.x / w) - 0.5) * w;
      if (abs(c) < 0.23 && u.y < 1.36 - 0.6 * smoothstep(0.19, 0.24, abs(c))) { L = 0.17 + 0.12 * u.y; T = vec3(0.16, 0.50, 0.85); if (u.y > 1.27) T = vec3(0.7, 0.8, 0.9); }
      if (r > 0.50) { float up = r > 0.80 ? 0.42 : 0.0, cx = c - 0.09 * (r2 - 0.5), y = u.y - up; float hd = length(vec2(cx, (y - 1.50) * 0.82)), sh = 0.20 - 0.13 * smoothstep(1.16, 1.36, y); if (hd < 0.098) { L = 0.36; T = mix(vec3(0.85, 0.58, 0.42), vec3(0.42, 0.27, 0.19), step(0.6, r2)); if (y > 1.53 || r2 < 0.3 && abs(cx) > 0.06) { L = 0.10; T = vec3(0.9, 0.7, 0.5); } } else if (abs(cx) < sh && y < 1.38 && y > 0.3) { L = 0.05 + 0.16 * fract(r2 * 5.0); T = mix(vec3(0.75, 0.78, 0.9), vec3(r2, fract(r2 * 7.0), fract(r2 * 13.0)), 0.45); } } }
    if (gF > 0.5) L *= 0.25; totalEmissiveRadiance += (T * gT * gT * L * (gT.g < 0.99 ? 1.25 : 1.0) + 0.035 * (vec3(1.0) - step(vec3(0.99), gT)) * gT) * gG * mix(0.26, 1.0, uNight); }
   } }`;
/** Motifs fins des voitures, dessinés d'après la position dans la pièce : le code est dans kitMaterial.km.z, sous 0,5 (voir MOT dans pipeline/bolides_base.py). */
const MOTIFS = /* glsl */`
float pxM(vec2 u) { vec2 w = fwidth(u); return max(w.x, w.y); }
void motif(float k, vec3 p, vec3 n, inout vec3 c, inout float r, inout float mt) { vec3 a = abs(n);
  if (k < 0.10) { vec2 u = vec2(a.x > max(a.y, a.z) ? p.z : p.x, p.y) / 0.021, s = vec2(1.0, 1.732), q = mod(u, s) - s * 0.5, b = mod(u - s * 0.5, s) - s * 0.5, g = dot(q, q) < dot(b, b) ? q : b; g = abs(g);                                    // nid d'abeilles
    float h = max(g.x, dot(g, vec2(0.5, 0.866))), w = pxM(u), e = smoothstep(0.37 - w, 0.37 + w, h), f = smoothstep(1.1, 0.45, w); c *= mix(0.45, mix(0.06, 1.5, e), f); r = mix(r, mix(0.95, 0.20, e), f); mt *= mix(0.4, e, f); }
  else if (k < 0.16) { vec2 u = (a.y > max(a.x, a.z) ? p.xz : a.x > a.z ? p.zy : p.xy) / 0.009; float w = pxM(u), f = smoothstep(0.9, 0.3, w), t = mod(floor(u.x) + floor(u.y), 4.0) < 2.0 ? 1.0 : 0.0, l = abs(fract(t > 0.5 ? u.x : u.y) - 0.5) * 2.0; c *= mix(1.0, mix(0.55, 1.9, t) * (1.15 - 0.5 * l * l), f); }   // sergé de carbone
  else if (k < 0.22) { vec2 u = vec2(a.x > a.z ? p.z : p.x, p.y); float w = pxM(u / 0.012), f = smoothstep(1.0, 0.4, w), l = abs(fract(u.x / 0.012) - 0.5) * 2.0, m = abs(fract(u.y / 0.024) - 0.5) * 2.0; c *= mix(1.0, 0.55 + 0.75 * l + 0.5 * smoothstep(0.80, 0.95, m), f); }                // feu arrière strié
  else if (k < 0.28) { float q = length(p.yz - dC), th = atan(p.y - dC.x, p.z - dC.y), w = fwidth(q) / 0.02, f = smoothstep(0.9, 0.3, w); if (q > 0.10) { float n0 = 30.0, i = floor(q / 0.022), x = fract(th / 6.2832 * n0 + 0.33 * i) - 0.5, y = fract(q / 0.022) - 0.5; float d = length(vec2(x * q * 6.2832 / n0 / 0.022, y)); c *= mix(1.0, mix(0.10, 1.0, smoothstep(0.17, 0.26, d)) * (0.85 + 0.15 * sin(q * 1400.0) * f), f); } else { c *= 0.45; } }   // disque percé
  else if (k < 0.34) { float q = length(p.yz - dC), th = atan(p.y - dC.x, p.z - dC.y); if (a.x > 0.55) { float w = fwidth(q) / 0.006, f = smoothstep(1.0, 0.35, w); c *= 1.0 + f * (0.9 * smoothstep(0.35, 0.5, abs(fract(q / 0.011) - 0.5)) + 0.5 * step(0.5, fract(th * 26.0)) * smoothstep(0.012, 0.006, abs(q - dR - 0.030))); } else { float x = abs(p.x), g = smoothstep(0.004, 0.006, abs(x - 0.030)) * smoothstep(0.004, 0.006, abs(x - 0.085)), t = smoothstep(0.06, 0.10, abs(fract(th * 11.5 + x * 2.4) - 0.5)); c *= mix(0.8, mix(0.25, 1.15, g * mix(1.0, t, step(0.03, x))), smoothstep(0.02, 0.006, fwidth(x))); } }   // pneu : flanc et sculptures
  else if (k < 0.40) { float u = p.y / 0.030, w = fwidth(u), f = smoothstep(1.0, 0.4, w), l = smoothstep(0.30, 0.42, abs(fract(u) - 0.5)); c *= mix(0.55, mix(0.08, 1.6, l), f); r = mix(r, mix(0.95, 0.25, l), f); }                                                // lames horizontales
  else { vec2 u = vec2(a.x > a.z ? p.z : p.x, p.y) / 0.016; float w = pxM(u), f = smoothstep(1.0, 0.35, w), h = fract(sin(dot(floor(u), vec2(12.99, 78.23))) * 43758.5), e = smoothstep(0.42, 0.5, max(abs(fract(u.x) - 0.5), abs(fract(u.y) - 0.5))); c = mix(c, c * (0.5 + 5.0 * h * h * h) * (1.0 - 0.8 * e), f); mt = mix(mt, 0.75 * h, f); } }   // optique à facettes
`;
/** Traces de choc : éraflures au métal et vitres étoilées autour des points d'impact. */
const CASSE = /* glsl */`for (int i = 0; i < 6; i++) { vec4 H = uHit[i]; if (H.w > 0.0) { float d = length((vPo - H.xyz) * vec3(1.0, 0.75, 1.0)); gDg = max(gDg, H.w * smoothstep(0.55 + 0.5 * H.w, 0.08, d)); gFe = max(gFe, smoothstep(0.35, 0.9, H.w) * smoothstep(2.1, 0.9, d)); } }
 if (vKm.y > 0.02 && max(gDg, gFe * 0.6) > 0.3) diffuseColor.rgb *= 0.18;
 if (uVit > 0.5 && gFe > 0.02) { vec3 q3 = vPo - uHit[0].xyz; for (int i = 1; i < 6; i++) if (uHit[i].w > 0.0) { vec3 o3 = vPo - uHit[i].xyz; if (dot(o3, o3) < dot(q3, q3)) q3 = o3; } float R = length(q3), h = q3.x + q3.z * 0.8, t = atan(h, q3.y + 0.2); vec2 u = vec2(t * 9.0, R * 9.0 + 0.8 * vnoise(vec2(t * 5.0, 2.0))), g = floor(u), f = fract(u); float a = 9.0, b = 9.0; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = vec2(float(x), float(y)), c = g + o, q = o + vec2(fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5), fract(sin(dot(c, vec2(269.5, 183.3))) * 43758.5)) - f; float d = dot(q, q); if (d < a) { b = a; a = d; } else if (d < b) b = d; }
  float e = sqrt(b) - sqrt(a), w = fwidth(e), l = (1.0 - smoothstep(0.004, 0.012 + 1.3 * w, e)) * min(1.0, 0.03 / (w + 0.004)) * smoothstep(1.0 - gFe, 1.25 - gFe, 0.25 + vnoise(vec2(h, vPo.y) * 3.5) + 0.3 * gDg), m = gDg * smoothstep(0.45, 0.7, vnoise(vec2(h, vPo.y) * 60.0)) * 0.5; l = max(l * 0.8, m); diffuseColor = mix(diffuseColor, vec4(0.50, 0.56, 0.58, 0.9), l); gRo = mix(gRo, 0.6, l); }
 else if (gDg > 0.03) { float a = vPo.x + vPo.z * 0.8, s = max(vnoise(vec2(a * 4.0, vPo.y * 190.0 + a * 9.0)), vnoise(vec2(a * 5.0 + 7.0, vPo.y * 230.0 - a * 14.0))), q = vnoise(vec2(a * 6.0, vPo.y * 9.0)) * 0.65 + 0.35 * vnoise(vec2(a * 23.0, vPo.y * 31.0)), m = max(smoothstep(0.70, 0.82, s) * smoothstep(0.75 - 0.55 * gDg, 0.95 - 0.45 * gDg, q), 0.7 * smoothstep(1.02 - 0.22 * gDg, 1.06 - 0.22 * gDg, q)); diffuseColor.rgb = mix(diffuseColor.rgb * (1.0 - 0.45 * gDg * (0.4 + q)), vec3(0.20, 0.205, 0.21), m * step(0.5, vKm.z)); gRo = mix(gRo, 0.55, max(m, 0.6 * gDg)); gMe = mix(gMe, 0.75, m * step(0.5, vKm.z)); }`;
/** `tram` : vitres éclairées de l'intérieur, dessinées d'après la position dans la rame (attribut `tl` : long, hauteur, côté). */
export function kitMaterial(paint = true, tram = false): THREE.MeshPhysicalMaterial {
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 1, metalness: 1, clearcoat: paint ? 1 : 0, clearcoatRoughness: 0.04 });
  return register(m, `kit${+paint}${+tram}`, {
    vPars: (tram ? 'attribute vec3 tl; varying vec3 vTl, vTn;\n' : '') + 'attribute vec4 kc; attribute vec4 km; varying vec4 vKc, vKm; varying vec3 vIc, vPo, vNo;\n#ifdef USE_INSTANCING\n attribute vec4 iCol;\n#endif\nuniform vec4 uPaint;',
    vMain: '#include <beginnormal_vertex>\nvec3 P0 = position; ' + (tram ? 'vTl = tl; vTn = normal; ' : '') + 'vPo = position; vNo = normal; vKc = vec4(pow(kc.rgb, vec3(2.2)), kc.a); vKm = km;\n#ifdef USE_INSTANCING\n vIc = iCol.rgb;\n#else\n vIc = uPaint.rgb;\n#endif\n' + LIMBS,
    fPars: (tram ? 'varying vec3 vTl, vTn;\n' + LIVREE : '') + 'varying vec4 vKc, vKm; varying vec3 vIc, vPo, vNo; uniform float uBrk, uCab; float gRo, gMe, gDg = 0.0, gFe = 0.0;\n#ifndef USE_INSTANCING\nuniform vec4 uHit[6]; uniform float uVit;\n#endif\n const vec2 dC = vec2(0.0); const float dR = 0.29;\n' + MOTIFS, color: `gRo = clamp(vKc.a, 0.04, 1.0); gMe = vKm.x; { vec3 kC = vKc.rgb; if (vKm.z > 0.03 && vKm.z < 0.5) motif(vKm.z, vPo, vNo, kC, gRo, gMe); diffuseColor.rgb = mix(kC, vIc, step(0.5, vKm.z)); }\n#ifndef USE_INSTANCING\n ${CASSE}\n#endif\n ${tram ? 'if (vKm.w > 0.75) diffuseColor.rgb = livree();' : ''} { vec4 gb = groundBake(vWp); bakedSun = mix(1.0, smoothstep(0.15, 0.85, gb.a), smoothstep(uFar * 0.72, uFar * 0.95, length(vViewPosition))); }`,
    rough: tram ? 'roughnessFactor = vKm.w > 0.75 ? gR : gRo;' : 'roughnessFactor = gRo;', emissive: `metalnessFactor = gMe; totalEmissiveRadiance += diffuseColor.rgb * uCab * step(vKm.z, 0.5) * step(vKm.x, 0.5) * step(vKc.a, 0.95) * step(0.12, vKc.a); totalEmissiveRadiance += diffuseColor.rgb * vKm.y * (1.0 - step(0.3, max(gDg, gFe * 0.6))) * 14.0 * (vKm.y > 0.04 && vKm.y < 0.1 ? uBrk * mix(1.0, 2.2, uNight) : mix(1.0, 1.6, uNight)); ${tram ? TRAMLIT : ''}`,
    phys: paint ? '#ifdef USE_CLEARCOAT\n material.clearcoat *= max(step(0.5, vKm.z), 0.6 * smoothstep(0.42, 0.25, vKc.a)) * (1.0 - 0.8 * gDg);\n#endif' : '',
  }, { uPaint: { value: new THREE.Vector4(0.052, 0.056, 0.063, 1) }, uBrk: { value: 1 }, uCab: { value: 0 }, uHit: { value: Array.from({ length: 6 }, () => new THREE.Vector4()) }, uVit: { value: 0 } });
}
