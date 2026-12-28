// Jeu : boucle, caméras, qualité, affichage. Le rendu du monde est dans world/shade/windows/plants.
import * as THREE from 'three';
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, SMAAEffect, VignetteEffect, Effect } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';
import type { CSM } from 'three/examples/jsm/csm/CSM.js';
import { G, kitMaterial, makeCSM, patchChunks } from './shade.ts';
import { Props, Trees, loadKits } from './plants.ts';
import { BASE, World, loadArray, loadTex, makeFar, makeSky } from './world.ts';
import { Phys } from './phys.ts';
import { Net, Traffic, Tram } from './traffic.ts';
import { People } from './people.ts';
import { CAR, DT, SAG, Vehicle } from './vehicle.ts';
import { Grass } from './grass.ts';
import { Controls } from './input.ts';
import { Sound } from './audio.ts';
import { Night, WetPass } from './night.ts';
patchChunks();
const Q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(i: string) => document.getElementById(i) as T, touch = matchMedia('(pointer: coarse)').matches || Q.has('touch'); if (touch) document.body.classList.add('t');
interface Lv { n: string; tex: number; pr: number; cas: number; sm: number; far: number; ao: '' | 'Performance' | 'Low' | 'Medium'; half: boolean; refl: boolean; msaa: number; win: number; near: number; mid: number; cars: number; men: number; /** Pas du calcul des reflets au sol, 0 : aucun. */ wet: number }
const LV: Record<string, Lv> = {
  low: { n: 'Légère', tex: 512, pr: 1, cas: 1, sm: 1024, far: 55, ao: '', half: true, refl: false, msaa: 0, win: 60, near: 0, mid: 26, cars: 14, men: 36, wet: 0 },
  medium: { n: 'Moyenne', tex: 1024, pr: 1.25, cas: 2, sm: 1536, far: 85, ao: 'Performance', half: true, refl: false, msaa: 0, win: 95, near: 12, mid: 42, cars: 40, men: 120, wet: 22 },
  high: { n: 'Haute', tex: 1024, pr: 1.5, cas: 3, sm: 2048, far: 130, ao: 'Low', half: true, refl: true, msaa: 0, win: 130, near: 24, mid: 60, cars: 26, men: 70, wet: 32 },
  ultra: { n: 'Ultra', tex: 1024, pr: 2, cas: 3, sm: 3072, far: 170, ao: 'Medium', half: false, refl: true, msaa: 4, win: 170, near: 34, mid: 90, cars: 52, men: 170, wet: 44 },
};
let saved: string | null = null; try { saved = localStorage.getItem('lux.q'); } catch { /* stockage indisponible */ }
let qn = Q.get('q') ?? saved ?? (touch ? 'low' : 'high'); if (!LV[qn]) qn = 'high'; let q = LV[qn]; const auto = Q.get('auto') !== '0';
const r = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false }); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; r.info.autoReset = false; $('view').append(r.domElement);
const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x9fb4d0, 0.0005); const cam = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.12, 7000), W = new World();
/** Écarte les pixels invalides avant le halo, qui les étalerait à tout l'écran. */
class Safe extends Effect { constructor() { super('Safe', 'void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec3 c = i.rgb; bool ok = c.r >= 0.0 && c.r < 6e4 && c.g >= 0.0 && c.g < 6e4 && c.b >= 0.0 && c.b < 6e4; o = vec4(ok ? min(c, vec3(60.0)) : vec3(0.02), 1.0); }'); } }
class Grade extends Effect { constructor() { super('Grade', 'uniform float ex; void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec3 c = i.rgb; if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0); o = vec4(max(c, 0.0) * ex, i.a); }', { uniforms: new Map([['ex', new THREE.Uniform(+(Q.get('ex') ?? md.ex))]]) }); } }
class Look extends Effect { constructor() { super('Look', 'void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec3 c = i.rgb; float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(vec3(l), c, mix(1.02, 1.27, smoothstep(0.04, 0.4, l))); c = mix(c, c * c * (3.0 - 2.0 * c), 0.55); c = c * 1.02 - 0.006; c += (1.0 - l) * (1.0 - l) * vec3(0.0, 0.001, 0.003); c *= mix(vec3(1.0), vec3(1.035, 1.0, 0.94), l); float g = fract(sin(dot(uv * resolution, vec2(12.9898, 78.233)) + time * 7.0) * 43758.5453) - 0.5; c += g * 0.012 * smoothstep(0.0, 0.35, l); o = vec4(clamp(c, 0.0, 1.0), i.a); }'); } }
/** Ambiances : lumière, eau au sol, pluie, exposition. */
interface Mood { n: string; night: boolean; wet: number; rain: boolean; ex: number; bloom: number; th: number }
const MOODS: Record<string, Mood> = {
  nuit: { n: 'Nuit sous la pluie', night: true, wet: 1, rain: true, ex: 1.45, bloom: 0.85, th: 0.75 }, bleue: { n: 'Nuit, après la pluie', night: true, wet: 1, rain: false, ex: 1.45, bloom: 0.8, th: 0.75 },
  averse: { n: 'Soir, après l’averse', night: false, wet: 1, rain: false, ex: 0.66, bloom: 0.5, th: 0.95 }, soir: { n: 'Soir d’été', night: false, wet: 0, rain: false, ex: 0.66, bloom: 0.5, th: 0.95 },
};
let mk = 'nuit'; try { mk = localStorage.getItem('lux.m') ?? mk; } catch { /* stockage indisponible */ } mk = Q.get('m') ?? mk; if (!MOODS[mk]) mk = 'nuit'; let md = MOODS[mk], NI: Night;
let csmK = '', csm: CSM, comp: EffectComposer, ratio = 1;
const sunC = new THREE.Color(13.5, 10.2, 6.4);
function pipeline(): void {
  const ck = `${q.cas},${q.sm},${q.far}`; if (ck !== csmK) { csmK = ck; csm = makeCSM(scene, cam, q.cas, q.sm, q.far, G.uSun.value); } for (const l of csm.lights) { l.color.setRGB(1, sunC.g / sunC.r, sunC.b / sunC.r); l.intensity = md.night ? 0 : sunC.r; l.shadow.autoUpdate = false; l.shadow.needsUpdate = !md.night; }
  comp?.dispose(); comp = new EffectComposer(r, { frameBufferType: THREE.HalfFloatType, multisampling: q.msaa }); comp.addPass(new RenderPass(scene, cam)); if (md.wet && q.wet) comp.addPass(new WetPass(cam, q.wet));
  if (q.ao) { const ao = new N8AOPostPass(scene, cam, innerWidth, innerHeight); Object.assign(ao.configuration, { aoRadius: 1.6, distanceFalloff: 0.6, intensity: 2.6, gammaCorrection: false, halfRes: q.half, depthAwareUpsampling: true }); ao.setQualityMode(q.ao); comp.addPass(ao); }
  comp.addPass(new EffectPass(cam, new Safe())); comp.addPass(new EffectPass(cam, new Grade(), new BloomEffect({ intensity: md.bloom, luminanceThreshold: md.th, luminanceSmoothing: 0.4, mipmapBlur: true, radius: 0.72 }), new ToneMappingEffect({ mode: ToneMappingMode.AGX }), new Look(), new VignetteEffect({ darkness: 0.4, offset: 0.28 }))); if (!q.msaa) comp.addPass(new EffectPass(cam, new SMAAEffect())); size(); W.winDist = q.win;
}
function size(): void { r.setPixelRatio(Math.min(devicePixelRatio || 1, q.pr) * ratio); r.setSize(innerWidth, innerHeight); comp?.setSize(innerWidth, innerHeight); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); csm?.updateFrustums(); }
addEventListener('resize', size);

// ---------------------------------------------------------------- lieux de départ : est, nord, cap (degrés)
const PLACES: [string, number, number, number][] = [['Pont Adolphe', -266, -66, 152], ['Place de la Constitution', -100, -5.7, 91], ['Place Guillaume II', 8, 96, 68], ['Palais grand-ducal', 188, 124, -20], ['Corniche', 352, 134, -76], ['Grund', 417.6, -39.8, -41], ['Boulevard Royal', -303, 340, 185], ['Avenue de la Liberté', -150, -279, 151]];
let place = 0, car: Vehicle, ph: Phys, net: Net, trafic: Traffic, men: People, wheel: THREE.Object3D, trams: Tram[] = [], T: Trees, PR: Props, GR: Grass; const ctl = new Controls(), snd = new Sound(); let mode: 'load' | 'menu' | 'drive' | 'pause' = 'load', camMode = 0, muted = false, photo = false;
const body = new THREE.Group(), wheels: THREE.Group[] = []; let paint: THREE.MeshPhysicalMaterial, glassM: THREE.MeshPhysicalMaterial;
function spawn(i: number): void { const [, E, N, h] = PLACES[place = i]; put(E, N, h * Math.PI / 180); }
/** Pose la voiture sur l'emplacement libre le plus proche. */
function put(E: number, N: number, h: number): void {
  const free = (x: number, n: number) => { let ok = ph.surf(x, n) < 5 && ph.surf(x, n) > 0 || !!ph.deck(x, n); const d = ph.deck(x, n), y = d ? d.z : W.ground(x, -n); for (const k of [-1.6, 0, 1.6]) ph.walls(x + Math.sin(h) * k, n + Math.cos(h) * k, 1.25, y, () => (ok = false)); if (trafic) for (const c of trafic.cars) if (Math.hypot(c.x - x, c.y - n) < 7) ok = false; return ok; };
  for (let k = 0; k < 260; k++) { const a = k * 2.4, R = 0.7 * Math.sqrt(k), x = E + Math.cos(a) * R, n = N + Math.sin(a) * R; if (free(x, n)) { E = x; N = n; break; } } const d = ph.deck(E, N); car.place(E, N, (d ? d.z : W.ground(E, -N)) + 1, h); cv.set(0, 0, 0); hdg = car.heading; acc = 0;
}
function reset(): void { const n = net.near(car.p[0], -car.p[2], 80); if (n) { const f = Math.cos(n.hd - car.heading) >= 0 || n.e.one; const o = n.e.one ? 0 : Math.min(n.e.w * 0.25, 2.6), h = f ? n.hd : n.hd + Math.PI; put(n.x + Math.cos(h) * o, n.y - Math.sin(h) * o, h); } else spawn(place); }

// ---------------------------------------------------------------- caméras
const cv = new THREE.Vector3(), tmp = new THREE.Vector3(), tgt = new THREE.Vector3(); let hdg = 0, ox = 0, oy = 0, oT = 0, acc = 0, shake = 0, fovS = 55; const lookAt = new THREE.Vector3();
$('view').addEventListener('pointermove', (e) => { if (mode === 'drive' && (e.buttons & 1 || document.pointerLockElement)) { ox -= e.movementX * 0.005; oy = Math.max(-0.35, Math.min(1.1, oy + e.movementY * 0.004)); oT = 2.2; } });
function carCam(dt: number): void {
  const p = car.p, sp = Math.hypot(...car.v); if (ctl.look.x || ctl.look.y) { ox = -ctl.look.x * 2.6; oy = ctl.look.y * 0.7; oT = 0.3; } if ((oT -= dt) < 0) { ox *= Math.exp(-dt * 4); oy *= Math.exp(-dt * 4); }
  if (camMode === 2 || camMode === 3) { glassM.opacity = camMode === 3 ? 0.06 : 0.42; paint.userData.u.uCab.value = camMode === 3 ? (md.night ? 0.05 : 1.1) : 0; const o = camMode === 2 ? car.rot(0, 0.72, -0.95) : car.rot(-0.365, 1.215 - CAR.cgH, 0.40), f = car.rot(Math.sin(-ox) * 10, -0.35 - oy * 5, -Math.cos(ox) * 10); cam.position.set(p[0] + o[0], p[1] + o[1], p[2] + o[2]); const u = car.rot(0, 1, 0); cam.up.set(u[0] * 0.6, 1, u[2] * 0.6).normalize(); cam.lookAt(cam.position.x + f[0], cam.position.y + f[1], cam.position.z + f[2]); cam.up.set(0, 1, 0); fovS = camMode === 2 ? 68 : 72; }
  else {
    const vh = sp > 2.5 && car.speed > 0 ? Math.atan2(car.v[0], -car.v[2]) : car.heading; glassM.opacity = 0.42; paint.userData.u.uCab.value = 0; let d = car.heading + wrap(vh - car.heading) * 0.45 - hdg; hdg += wrap(d) * Math.min(1, dt * 5.2); const D = (camMode ? 8.6 : 6.0) * (cam.aspect < 0.8 ? 1.45 : 1) + Math.min(1.1, sp * 0.02), h = hdg + Math.PI - ox, el = 0.2 + (camMode ? 0.05 : 0) + oy * 0.8, dx = Math.sin(h) * Math.cos(el), dN = Math.cos(h) * Math.cos(el);
    let L = D; const f = ph.clear(p[0], -p[2], dx, dN, D + 0.5, p[1] + 0.6); L = Math.min(L, Math.max(0.6, f - 0.45)); camL += (L - camL) * (L < camL ? 1 : Math.min(1, dt * 3)); tmp.set(p[0] + dx * camL, p[1] + 0.62 + Math.sin(el) * camL, p[2] - dN * camL); const dk = ph.deck(tmp.x, -tmp.z), g = dk && p[1] > dk.z - 1 ? dk.z : W.ground(tmp.x, tmp.z); tmp.y = Math.max(tmp.y, g + 0.45);
    cam.position.set(tmp.x, dt > 0.5 ? tmp.y : cam.position.y + (tmp.y - cam.position.y) * Math.min(1, dt * 14), tmp.z); const F = car.rot(0, 0, -1); tgt.set(p[0] + F[0] * 1.2, p[1] + 0.66, p[2] + F[2] * 1.2); shake = Math.max(shake * Math.exp(-dt * 6), Math.min(0.09, car.crash * 0.012)); cam.lookAt(lookAt.copy(tgt)); cam.position.y += (Math.random() - 0.5) * shake; fovS = 52 + Math.min(15, sp * 0.36);
  }
  const w = innerWidth < innerHeight ? 14 : 0; cam.fov += (fovS + w - cam.fov) * Math.min(1, dt * 4); cam.updateProjectionMatrix();
}
let camL = 5.7; const wrap = (a: number) => a - Math.round(a / (2 * Math.PI)) * 2 * Math.PI;
/** Plans d'ouverture : lents travellings sur les lieux. */
const FLY: number[][] = [[-330, 9, 300, -300, 15, 236, -262, 6, 130, 48], [40, 1006, -80, 62, 1009, -118, 130, 1012, -40, 55], [380, 1020, 60, 330, 1026, 40, 240, 1010, -70, 58], [-90, 1002.2, -273, -30, 1002.2, -264, 80, 1005, -254, 52]]; let ft = 0;
function flyCam(dt: number): void { ft += dt; const n = 15, i = Math.floor(ft / n) % FLY.length, s = FLY[i], t = (ft % n) / n, g = (x: number, y: number, z: number) => (y >= 1000 ? y - 1000 + W.ground(x, z) : y); const x = s[0] + (s[3] - s[0]) * t, z = s[2] + (s[5] - s[2]) * t, y = g(s[0], s[1], s[2]) * (1 - t) + g(s[3], s[4], s[5]) * t; cam.position.set(x, y, z); cam.lookAt(s[6], g(s[6], s[7], s[8]), s[8]); if (cam.fov !== s[9]) { cam.fov = s[9]; cam.updateProjectionMatrix(); } }

// ---------------------------------------------------------------- reflets vivants sur la carrosserie
let cc: THREE.CubeCamera | null = null, crt: THREE.WebGLCubeRenderTarget | null = null, pm: THREE.PMREMGenerator, pmT: THREE.WebGLRenderTarget | null = null, face = 0;
function reflect(): void {
  if (!q.refl) { if (paint.envMap) { paint.envMap = glassM.envMap = null; paint.needsUpdate = glassM.needsUpdate = true; } return; }
  if (!cc) { crt = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType }); cc = new THREE.CubeCamera(0.4, 2500, crt); scene.add(cc); }
  if (face === 0) { cc.position.set(car.p[0], car.p[1] + 0.35, car.p[2]); cc.updateMatrixWorld(true); if ((cc as unknown as { coordinateSystem: unknown }).coordinateSystem !== r.coordinateSystem) { (cc as unknown as { coordinateSystem: unknown }).coordinateSystem = r.coordinateSystem; cc.updateCoordinateSystem(); } }
  const v = body.visible, au = r.shadowMap.autoUpdate; body.visible = false; r.shadowMap.autoUpdate = false; r.setRenderTarget(crt, face); r.clear(); r.render(scene, cc.children[face] as THREE.Camera); r.setRenderTarget(null); body.visible = v; r.shadowMap.autoUpdate = au;
  if (++face === 6) { face = 0; pmT = pm.fromCubemap(crt!.texture, pmT as never); if (paint.envMap !== pmT.texture) { paint.envMap = glassM.envMap = pmT.texture; paint.needsUpdate = glassM.needsUpdate = true; } }
}

// ---------------------------------------------------------------- affichage
const mapC = $<HTMLCanvasElement>('map'), mx = mapC.getContext('2d')!; let mapI: HTMLImageElement; let stT = 0, stN = ''; const spB = document.querySelector('#spd b')!, spI = document.querySelector<HTMLElement>('#spd i')!;
let dash: CanvasRenderingContext2D, dashT: THREE.CanvasTexture, dashV = '';
/** Écran rond du tableau de bord : vitesse, sens de marche et part de puissance. */
function screen(): void { const v = String(Math.round(Math.abs(car.speed) * 3.6)), g = car.speed < -0.3 ? 'R' : 'D', p = Math.round(car.power * 12), id = v + g + p; if (id === dashV) return; dashV = id; const c = dash; c.clearRect(0, 0, 256, 256); c.textAlign = 'center'; c.fillStyle = '#fff'; c.font = '600 112px Inter,system-ui,sans-serif'; c.fillText(v, 128, 158); c.font = '500 26px Inter,system-ui,sans-serif'; c.fillStyle = '#b9bdc2'; c.fillText('km/h', 128, 192); c.fillStyle = '#e4574c'; c.fillText(g, 128, 58); c.fillStyle = p < 0 ? '#4fc38a' : '#e4574c'; c.fillRect(128, 214, p * 6, 8); dashT.needsUpdate = true; }
function hud(dt: number): void {
  screen();
  const w = mapC.clientWidth, h = mapC.clientHeight, d = Math.min(2, devicePixelRatio || 1); if (mapC.width !== Math.round(w * d)) { mapC.width = Math.round(w * d); mapC.height = Math.round(h * d); }
  const Z = W.idx.zone, s = mapI.width / (Z[2] - Z[0]), k = w * d / 230; mx.setTransform(1, 0, 0, 1, 0, 0); mx.fillStyle = '#23262c'; mx.fillRect(0, 0, mapC.width, mapC.height); mx.translate(mapC.width / 2, mapC.height * 0.64); mx.rotate(-hdg); mx.scale(k / s, k / s); mx.filter = 'none'; mx.drawImage(mapI, -(car.p[0] - Z[0]) * s, -(car.p[2] + Z[3]) * s);
  mx.fillStyle = '#f0b35c'; for (const c of trafic.cars) { mx.beginPath(); mx.arc((c.x - car.p[0]) * s, (-c.y - car.p[2]) * s, 1.7 * s, 0, 7); mx.fillStyle = 'rgba(246,239,226,.55)'; mx.fill(); } mx.strokeStyle = '#e4574c'; mx.lineWidth = 3 * s; for (const t of trams) { mx.beginPath(); t.pts.forEach((p, i) => mx[i ? 'lineTo' : 'moveTo']((p[0] - car.p[0]) * s, (-p[1] - car.p[2]) * s)); mx.stroke(); }
  mx.setTransform(d, 0, 0, d, mapC.width / 2, mapC.height * 0.64); mx.rotate(car.heading - hdg); mx.fillStyle = '#f0b35c'; mx.strokeStyle = '#1b1408'; mx.lineWidth = 1.5; mx.beginPath(); mx.moveTo(0, -9); mx.lineTo(6.5, 7); mx.lineTo(0, 3.5); mx.lineTo(-6.5, 7); mx.closePath(); mx.fill(); mx.stroke();
  spB.textContent = String(Math.round(Math.abs(car.speed) * 3.6)); spI.style.width = `${Math.min(100, Math.abs(car.power) * 100)}%`; spI.classList.toggle('regen', car.power < 0); if ((stT -= dt) < 0) { stT = 0.4; const dk = ph.deck(car.p[0], -car.p[2]); const n = dk && car.p[1] > dk.z - 1 ? (dk.half > 9 ? 'Pont Adolphe' : 'Viaduc') : net.near(car.p[0], -car.p[2], 14)?.e.name ?? ''; if (n !== stN) { stN = n; $('st').textContent = n; } $('st').style.opacity = n ? '1' : '.0'; }
}
function tip(s: string, t = 5): void { const e = $('tip'); e.textContent = s; e.style.opacity = '1'; clearTimeout(tipT); tipT = setTimeout(() => (e.style.opacity = '0'), t * 1000) as unknown as number; } let tipT = 0;
function setMode(m: typeof mode): void { mode = m; $('menu').classList.toggle('off', m !== 'menu' && m !== 'load'); $('pause').classList.toggle('off', m !== 'pause'); $('hud').classList.toggle('off', m !== 'drive' || photo); ctl.enabled = m === 'drive'; snd.pause(m !== 'drive' || muted); if (m === 'pause') $('res').focus(); }
function drive(i: number): void { spawn(i); snd.start(); setMode('drive'); cam.position.y = car.p[1] + 1.5; carCam(1); if (!drive.t) { drive.t = true; tip(touch ? 'Flèches à gauche, pédales à droite' : 'Flèches ou ZQSD pour conduire, C pour la caméra, Échap pour la pause', 7); } } drive.t = false;
ctl.onAction = (a) => { if (a === 'kPause') { if (mode === 'drive') setMode('pause'); else if (mode === 'pause') setMode('drive'); } if (mode !== 'drive') return; if (a === 'kCam') { camMode = (camMode + 1) % 4; cam.position.y = car.p[1] + 1.5; carCam(1); } if (a === 'kReset') reset(); };
addEventListener('keydown', (e) => { if (e.code === 'KeyP' && mode === 'drive') { photo = !photo; setMode('drive'); } });
function ui(): void {
  for (const id of ['places', 'places2']) PLACES.forEach(([n], i) => { const b = document.createElement('button'); b.className = 'pl'; b.textContent = n; b.onclick = () => { if (id === 'places') { place = i; ft = 0; for (const x of $('places').children) x.setAttribute('aria-pressed', String(x === b)); } else drive(i); }; if (id === 'places') b.setAttribute('aria-pressed', String(i === 0)); $(id).append(b); });
  const ql = () => { $('ql').replaceChildren(...Object.entries(LV).map(([k, l]) => { const b = document.createElement('button'); b.className = 'pl'; b.textContent = l.n; b.setAttribute('aria-pressed', String(k === qn)); b.onclick = () => { level(k); try { localStorage.setItem('lux.q', k); } catch { /* rien */ } ql(); }; return b; })); }; ql(); qlR = ql;
  const ml = () => { for (const id of ['moods', 'moods2']) $(id).replaceChildren(...Object.entries(MOODS).map(([k, m]) => { const b = document.createElement('button'); b.className = 'pl'; b.textContent = m.n; b.setAttribute('aria-pressed', String(k === mk)); b.onclick = () => { b.textContent = 'Un instant…'; mood(k).then(() => { try { localStorage.setItem('lux.m', k); } catch { /* rien */ } }).catch(() => tip('Cette ambiance n’a pas pu être chargée')).finally(ml); }; return b; })); }; ml();
  $('go').onclick = () => drive(place); $('res').onclick = () => setMode('drive'); $('bp').onclick = () => setMode('pause'); $('bc').onclick = () => ctl.onAction!('kCam'); $('bs').onclick = () => { muted = !muted; snd.setVolume(muted ? 0 : 0.7); $('bs').textContent = `Son : ${muted ? 'non' : 'oui'}`; }; $('fs').onclick = () => void (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.())?.catch(() => tip('Plein écran indisponible ici')); if (!document.fullscreenEnabled) $('fs').hidden = true;
  const hold = (i: string, f: (v: number) => void) => { const e = $(i), s = (v: number) => (ev: Event) => { ev.preventDefault(); e.classList.toggle('on', v > 0); f(v); }; e.addEventListener('pointerdown', s(1)); for (const k of ['pointerup', 'pointercancel', 'pointerleave']) e.addEventListener(k, s(0)); }; let l = 0, R = 0; const st = () => (tS = R - l); hold('tl', (v) => { l = v; st(); }); hold('tr', (v) => { R = v; st(); }); hold('tg', (v) => (ctl.touch.throttle = v)); hold('tb', (v) => (ctl.touch.brake = v)); hold('th', (v) => (ctl.touch.hand = !!v));
  document.addEventListener('visibilitychange', () => { if (document.hidden && mode === 'drive') setMode('pause'); });
} let qlR: () => void = () => 0, tS = 0;
const skies: Partial<Record<'d' | 'n', { m: THREE.Mesh; env: THREE.Texture }>> = {};
/** Applique une ambiance : ciel, lumière précalculée, brume, eau, puis chaîne d'image. */
async function mood(k: string): Promise<void> {
  const v = MOODS[k], s = v.night ? 'n' : 'd'; if (!skies[s]) { const m = await makeSky(W.idx.yaw, v.night), u = (m.material as THREE.ShaderMaterial).uniforms, es = new THREE.Scene(); u.uEnv.value = 1; es.add(m); const env = pm.fromScene(es, 0, 1, 3000).texture; u.uEnv.value = 0; skies[s] = { m, env }; }
  await W.setNight(v.night); mk = k; md = v; for (const [n, o] of Object.entries(skies)) { scene.remove(o!.m); if (n === s) { scene.add(o!.m); scene.environment = o!.env; } }
  G.uNight.value = +v.night; G.uWet.value = v.wet; G.uRain.value = +v.rain; men.rain = v.rain; G.uAmb.value = v.night ? 0.075 : 0.62; G.uFl.value = v.night ? 0.0003 : 0.026; G.uFogD.value = v.night ? (v.rain ? 0.0011 : 0.0006) : 0.00034; G.uFogA.value.setRGB(...(v.night ? [0.036, 0.044, 0.070] : [0.62, 0.72, 0.86]) as [number, number, number]); G.uFogB.value.setRGB(...(v.night ? [0.05, 0.05, 0.07] : [1.5, 1.05, 0.68]) as [number, number, number]); G.uSunCol.value.copy(sunC).multiplyScalar(v.night ? 0 : 1); paint.envMap = glassM.envMap = null; paint.needsUpdate = glassM.needsUpdate = true; pipeline();
}
/** Phares et feux des six voitures les plus proches, celle du joueur en premier. */
function beams(): void {
  if (!md.night) return; const H = G.uHL.value, D = G.uHD.value, f = car.rot(0, 0, -1), l = Math.hypot(f[0], f[2]) || 1, x = f[0] / l, z = f[2] / l; H[0].set(car.p[0] + x * 2.02, car.p[1] - CAR.cgH + 0.72, car.p[2] + z * 2.02, 1); D[0].set(x, z, car.braking ? 7 : 1.1, 0);
  const p = cam.position, L = trafic.cars.map((c) => ({ c, d: Math.hypot(c.x - p.x, -c.y - p.z) })).sort((a, b) => a.d - b.d); for (let i = 1; i < 6; i++) { const e = L[i - 1]; if (!e || e.d > 90) { H[i].w = 0; continue; } const c = e.c, dx = Math.sin(c.hd), dz = -Math.cos(c.hd); H[i].set(c.x + dx * 2.02, c.z + 0.68, -c.y + dz * 2.02, 0.75 * Math.min(1, (90 - e.d) / 25)); D[i].set(dx, dz, 1.1, 0); }
}
function level(k: string): void { qn = k; q = LV[k]; ratio = 1; pipeline(); T.near = q.near; T.mid = q.mid; T.update(cam, true); slow = 0; }

// ---------------------------------------------------------------- boucle
let last = 0, slow = 0, frame = 0, ema = 16, tAdj = 0; const euler = new THREE.Quaternion(); void euler;
function poseCar(): void { const p = car.p, k = acc / DT; body.position.set(p[0] + car.v[0] * DT * k, p[1] + car.v[1] * DT * k, p[2] + car.v[2] * DT * k); body.quaternion.set(...car.q); car.wheels.forEach((w, i) => { const g = wheels[i]; g.position.set(w.sx, -CAR.cgH + CAR.radius + (w.ground ? w.comp : 0.02) - SAG, w.sz); g.rotation.set(-w.angle, -w.steer, 0, 'YXZ'); }); paint.userData.u.uBrk.value = car.braking ? 7 : 0.7; wheel.rotation.y = -car.steer * 5.5; }
function sim(dt: number): void {
  if (tS) ctl.touch.steer += (tS * 0.9 - ctl.touch.steer) * Math.min(1, dt * 5); else { ctl.touch.steer *= Math.exp(-dt * 9); if (Math.abs(ctl.touch.steer) < 0.02) ctl.touch.steer = 0; }
  const inp = bot ? bot(dt) : ctl.read(car.speed, dt); acc += dt; let n = 0, cr = 0; while (acc >= DT && n++ < 14) { acc -= DT; car.step(inp); cr = Math.max(cr, car.crash); for (const c of trafic.cars) { const d = Math.hypot(c.x - car.p[0], c.y + car.p[2]); if (d < 6 && Math.abs(c.z - car.p[1]) < 3) for (const k of [-1.25, 0, 1.25]) if (car.hitCylinder(c.x + Math.sin(c.hd) * k, c.y + Math.cos(c.hd) * k, 0.92, Math.sin(c.hd) * c.v, Math.cos(c.hd) * c.v)) c.v *= 0.9; } for (const t of trams) for (let i = 0; i + 1 < t.pts.length; i++) for (let k = 0; k < 4; k++) { const a = t.pts[i], b = t.pts[i + 1], x = a[0] + (b[0] - a[0]) * k / 4, y = a[1] + (b[1] - a[1]) * k / 4; if (Math.abs(x - car.p[0]) + Math.abs(y + car.p[2]) < 6) car.hitCylinder(x, y, 1.33); } } if (n >= 14) acc = 0; car.crash = cr;
  if (car.lost || car.p[1] < -80 || car.rot(0, 1, 0)[1] < 0.1 && Math.hypot(...car.v) < 0.6) reset(); let sl = 0; for (const w of car.wheels) sl = Math.max(sl, w.slip); snd.update(car.rpm, car.throttle, car.speed, sl, !car.onRoad && (car.wheels[2].c.s === 4 || car.wheels[2].c.s === 5), +md.rain, camMode === 3, ctl.held('kHorn'), cr, false, +md.night);
}
let bot: ((dt: number) => ReturnType<Controls['read']>) | null = null;
function draw(dt: number): void {
  G.uTime.value += dt; W.update(cam.position); T.update(cam); PR.update(cam); GR.update(cam.position, (x, z) => W.ground(x, z)); cam.updateMatrixWorld(); csm.update(); beams(); NI.update(mode === 'menu' ? [0, 0, 0] : car.v, md.rain, camMode === 3 && mode !== 'menu'); if (!md.night) csm.lights.forEach((l, i) => { if (i === 0 || frame % (i + 1) === 0 || dt > 0.2) l.shadow.needsUpdate = true; }); r.info.reset(); if (mode === 'drive' && camMode < 3 && (frame & 1 || frame < 14)) reflect(); comp.render(dt); frame++;
}
function loop(t: number): void {
  requestAnimationFrame(loop); const raw = Math.min(500, t - last); last = t; const dt = Math.min(0.1, raw / 1000); if (document.hidden || mode === 'load') return; if (mode === 'pause') { if (frame % 8) { frame++; return; } }
  if (mode === 'drive') { sim(dt); trafic.update(dt, { x: car.p[0], y: -car.p[2], v: car.speed }, trams.flatMap((x) => x.pts)); for (const x of trams) x.update(dt, [car.p[0], -car.p[2]]); men.update(dt, car.p[0], -car.p[2], { x: car.p[0], y: -car.p[2], v: Math.abs(car.speed) }); poseCar(); carCam(dt); hud(dt); } else if (mode === 'menu') { trafic.update(dt, { x: 1e6, y: 0, v: 0 }, trams.flatMap((x) => x.pts)); for (const x of trams) x.update(dt, [1e6, 0]); flyCam(dt); men.update(dt, cam.position.x, -cam.position.z, { x: 1e6, y: 0, v: 0 }); } draw(dt);
  // résolution adaptative, puis cran de qualité inférieur si cela ne suffit pas
  ema += (raw - ema) * 0.06; if (auto && frame > 90 && t - tAdj > 900) { if (ema > 21 && ratio > 0.62) { ratio = Math.max(0.6, ratio * 0.88); size(); tAdj = t; } else if (ema < 14.5 && ratio < 1) { ratio = Math.min(1, ratio * 1.08); size(); tAdj = t; } else if (ema > 30 && ++slow > 3 && qn !== 'low') { const o = Object.keys(LV); level(o[o.indexOf(qn) - 1]); qlR(); tAdj = t + 2500; } else tAdj = t; }
}
async function start(): Promise<void> {
  if (!r.capabilities.isWebGL2) throw new Error('WebGL 2 est nécessaire'); let done = 0; const total = 48 + 163 + 6, tick = () => { done++; document.querySelector<HTMLElement>('#bar i')!.style.width = `${Math.min(100, done / total * 100)}%`; }; const t0 = performance.now(), log = (s: string) => Q.has('dev') && console.log(((performance.now() - t0) / 1000).toFixed(1), s);
  await W.init(tick); G.uSun.value.set(W.idx.sun[0], W.idx.sun[2], -W.idx.sun[1]); G.uSunCol.value.copy(sunC); cam.position.set(-330, 9, 300); mapI = new Image(); mapI.src = BASE + 'map.jpg'; const kitsP = loadKits(), farP = makeFar(W.idx.zone); T = new Trees(); T.near = q.near; T.mid = q.mid; const tp = T.init(W.trees);
  const an = Math.min(q.tex > 600 ? 8 : 4, r.capabilities.getMaxAnisotropy()); [G.tA.value, G.tN.value] = await Promise.all([loadArray(q.tex, 24, 'a', an, tick), loadArray(q.tex, 24, 'n', 4, tick)]); log('textures');
  pm = new THREE.PMREMGenerator(r); scene.add(await farP); NI = new Night(W.props, W.idx.zone); scene.add(NI.group); tick(); await W.load(cam.position, tick); scene.add(W.group); await tp; tick(); scene.add(T.group); const { k, sw } = await kitsP; tick(); log('monde');
  PR = new Props(W.props, k); scene.add(PR.group); ph = new Phys(W); men = new People(ph, W.idx.walk, k, PR.matDull, q.men); scene.add(men.group); GR = new Grass(ph, touch ? 12 : 30); scene.add(GR.mesh); net = new Net(ph); trafic = new Traffic(net, ph, k, PR.mat, q.cars); scene.add(trafic.group); const tm = kitMaterial(false); const TL = W.idx.tram.concat(W.idx.tramdeck.map((d) => [[d[0], d[1]], [d[2], d[3]]] as [number, number][])); for (const s of [0.42, 0.85]) { const t = new Tram(ph, TL, k.tram, tm, s); if (t.len < 300) break; trams.push(t); scene.add(t.mesh); if (Q.has('one')) break; }
  paint = kitMaterial(true); glassM = kitMaterial(true); glassM.transparent = true; glassM.opacity = 0.42; glassM.depthWrite = false; glassM.userData.key = 'kitglass'; const kit = new THREE.Group(); const b = new THREE.Mesh(k.car_body, paint), g = new THREE.Mesh(k.car_glass, glassM); b.receiveShadow = true; { const s = new THREE.Mesh(k.car_shade, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); s.castShadow = true; kit.add(s); } g.renderOrder = 3; kit.add(b, g); kit.rotation.y = Math.PI; kit.position.set(0, -CAR.cgH, 0); { const w = new THREE.Mesh(k.car_steer, paint), h = new THREE.Group(), m = sw.steer; h.setRotationFromMatrix(new THREE.Matrix4().set(m[0][0], m[0][1], m[0][2], 0, m[1][0], m[1][1], m[1][2], 0, m[2][0], m[2][1], m[2][2], 0, 0, 0, 0, 1)); h.position.set(...sw.at); h.add(w); kit.add(h); wheel = w; w.receiveShadow = true; const c = document.createElement('canvas'); c.width = c.height = 256; dash = c.getContext('2d')!; dashT = new THREE.CanvasTexture(c); dashT.colorSpace = THREE.SRGBColorSpace; const d = new THREE.Mesh(new THREE.PlaneGeometry(0.1, 0.1), new THREE.MeshBasicMaterial({ map: dashT, transparent: true, depthWrite: false, fog: false })), Z = new THREE.Vector3(0, 0.22, -0.97).normalize(), X = new THREE.Vector3(-1, 0, 0); d.setRotationFromMatrix(new THREE.Matrix4().makeBasis(X, Z.clone().cross(X), Z)); d.position.set(0, 0.985, 0.248).addScaledVector(Z, 0.012); d.renderOrder = 2; kit.add(d); } body.add(kit); car = new Vehicle(ph, CAR); for (const w of car.wheels) { const gr = new THREE.Group(), m = new THREE.Mesh(k.car_wheel, paint); m.rotation.y = w.sx < 0 ? Math.PI : 0; m.castShadow = m.receiveShadow = true; gr.add(m); body.add(gr); wheels.push(gr); } scene.add(body);
  await mapI.decode(); await mood(mk); spawn(0); for (const x of trams) x.pose(); poseCar(); ui(); trafic.update(0.01, { x: 1e6, y: 0, v: 0 }, []); T.update(cam, true); PR.update(cam, true); flyCam(0.01); draw(0.01); $('load').hidden = true; $('start').hidden = false; setMode('menu'); log('prêt'); requestAnimationFrame((t) => { last = t; loop(t); });
  Object.assign(globalThis, { ready: true, dev: { scene, G, mood, draw: () => draw(0.3), shadowOff: (b: boolean) => { csm.lights.forEach((l) => (l.castShadow = !b)); }, car: () => car, ph, net, trafic, trams, W, drive, setMode, place: (i: number) => spawn(i), put, bot: (f: typeof bot) => (bot = f), cam: (i: number) => (camMode = i), info: () => ({ ...r.info.render, tex: r.info.memory.textures, geo: r.info.memory.geometries, qn, ratio, ema }),
    step: (s: number, warm = 7) => { setModeQuiet(); for (let t = 0; t < s; t += 1 / 60) { sim(1 / 60); trafic.update(1 / 60, { x: car.p[0], y: -car.p[2], v: car.speed }, trams.flatMap((x) => x.pts)); for (const x of trams) x.update(1 / 60, [car.p[0], -car.p[2]]); men.update(1 / 60, car.p[0], -car.p[2], { x: car.p[0], y: -car.p[2], v: Math.abs(car.speed) }); carCam(1 / 60); } poseCar(); hud(1); for (let i = 0; i < warm; i++) { frame++; if (camMode < 3) reflect(); } draw(0.3); } },
    shot: (a: number[], fov = 55) => { mode = 'load'; a = a.slice(); for (const i of [1, 4]) if (a[i] >= 1000) a[i] += W.ground(a[i - 1], a[i + 1]) - 1000; cam.position.set(a[0], a[1], a[2]); cam.lookAt(a[3], a[4], a[5]); cam.fov = fov; cam.updateProjectionMatrix(); csm.updateFrustums(); T.update(cam, true); PR.update(cam, true); for (let i = 0; i < 30; i++) men.update(0.03, a[0], -a[2], { x: 1e6, y: 0, v: 0 }); draw(0.3); return `${r.info.render.triangles} tri ${r.info.render.calls} appels`; } });
  function setModeQuiet(): void { mode = 'load'; $('menu').classList.add('off'); $('hud').classList.remove('off'); }
}
start().catch((e) => { console.error('ECHEC', e?.stack ?? e); $('lt').textContent = `Le chargement a échoué : ${e?.message ?? e}. Rechargez la page.`; });
void loadTex;
