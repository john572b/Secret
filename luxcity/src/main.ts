import * as THREE from 'three';
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, SMAAEffect, VignetteEffect, Effect } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';
import { G, makeCSM, patchChunks } from './shade.ts';
import { Props, Trees, loadKits } from './plants.ts';
import { World, loadArray, makeFar, makeSky } from './world.ts';
patchChunks(); const Q = new URLSearchParams(location.search);
const r = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false }); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; document.body.append(r.domElement);
const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x9fb4d0, 0.0005); const cam = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.15, 7000); const W = new World();
class Grade extends Effect { constructor() { super('Grade', `uniform float ex; void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { o = vec4(max(i.rgb, 0.0) * ex, i.a); }`, { uniforms: new Map([['ex', new THREE.Uniform(+(Q.get('ex') ?? 0.62))]]) }); } }
class Look extends Effect { constructor() { super('Look', `void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec3 c = i.rgb; float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(vec3(l), c, 1.22); c = mix(c, c * c * (3.0 - 2.0 * c), 0.42); c += (1.0 - l) * (1.0 - l) * vec3(-0.004, 0.002, 0.012); c *= mix(vec3(1.0), vec3(1.03, 1.0, 0.95), l); o = vec4(clamp(c, 0.0, 1.0), i.a); }`); } }
async function start(): Promise<void> {
  const t0 = performance.now(); const log = (s: string) => console.log(((performance.now() - t0) / 1000).toFixed(1), s);
  await W.init(() => 0); G.uSun.value.set(W.idx.sun[0], W.idx.sun[2], -W.idx.sun[1]); const c = (Q.get('cam') ?? '-140,14,60,-250,12,120').split(',').map(Number); cam.position.set(c[0], c[1], c[2]); cam.lookAt(c[3], c[4], c[5]); cam.fov = +(Q.get('fov') ?? 55); cam.updateProjectionMatrix();
  [G.tA.value, G.tN.value] = await Promise.all([loadArray(1024, 24, 'a', 8, () => 0), loadArray(1024, 24, 'n', 4, () => 0)]); log('textures');
  const sky = await makeSky(W.idx.yaw); const pm = new THREE.PMREMGenerator(r); const es = new THREE.Scene(); (sky.material as THREE.ShaderMaterial).uniforms.uEnv.value = 1; es.add(sky); scene.environment = pm.fromScene(es, 0, 1, 3000, { size: 256 } as never).texture; (sky.material as THREE.ShaderMaterial).uniforms.uEnv.value = 0; scene.add(sky);
  scene.add(await makeFar(W.idx.zone)); await W.load(cam.position, () => 0); scene.add(W.group); log('monde'); const T = new Trees(); await T.init(W.trees); scene.add(T.group); const kits = await loadKits(); const PR = new Props(W.props, kits.k); scene.add(PR.group); G.uSunCol.value.setRGB(13.5, 10.2, 6.4); log('objets');
  const csm = makeCSM(scene, cam, 3, 2048, 140, G.uSun.value); for (const l of csm.lights) { l.color.setRGB(13.5 / 13.5, 10.2 / 13.5, 6.4 / 13.5); l.intensity = 13.5; } 
  r.setSize(innerWidth, innerHeight); const comp = new EffectComposer(r, { frameBufferType: THREE.HalfFloatType, multisampling: 0 }); comp.addPass(new RenderPass(scene, cam)); const ao = new N8AOPostPass(scene, cam, innerWidth, innerHeight); ao.configuration.aoRadius = 1.6; ao.configuration.distanceFalloff = 0.6; ao.configuration.intensity = 2.6; ao.configuration.gammaCorrection = false; ao.setQualityMode('Medium'); comp.addPass(ao); comp.setSize(innerWidth, innerHeight);
  comp.addPass(new EffectPass(cam, new Grade(), new BloomEffect({ intensity: 0.55, luminanceThreshold: 0.9, luminanceSmoothing: 0.4, mipmapBlur: true, radius: 0.72 }), new ToneMappingEffect({ mode: ToneMappingMode.AGX }), new Look(), new VignetteEffect({ darkness: 0.42, offset: 0.28 }))); comp.addPass(new EffectPass(cam, new SMAAEffect()));
  (globalThis as never as { shot: unknown }).shot = (a: number[], fov = 55) => { a = a.slice(); if (a[1] >= 1000) a[1] += W.ground(a[0], a[2]) - 1000; if (a[4] >= 1000) a[4] += W.ground(a[3], a[5]) - 1000; cam.position.set(a[0], a[1], a[2]); cam.lookAt(a[3], a[4], a[5]); cam.fov = fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); W.update(cam.position); T.update(cam.position, true); PR.update(cam.position, true); csm.updateFrustums(); csm.update(); r.info.autoReset = false; r.info.reset(); comp.render(0.016); return `${r.info.render.triangles} tri ${r.info.render.calls} appels`; };
  (globalThis as never as { ready: boolean }).ready = true; log('prêt');
}
start().catch((e) => { console.error('ECHEC', e?.stack ?? e); });
