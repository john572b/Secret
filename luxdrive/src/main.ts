import '@fontsource/barlow-semi-condensed/500.css';
import '@fontsource/barlow-semi-condensed/600.css';
import '@fontsource/barlow-condensed/700.css';
import './style.css';
import * as T from 'three';
import { CELL, CLS, F, GN, REGION } from './core/format.ts';
import { CARS, DT, Vehicle, type V3 } from './core/vehicle.ts';
import { roadAt, newHit } from './core/surface.ts';
import { treeAt } from './core/mesh.ts';
import { noiseTexture, U } from './render/materials.ts';
import { Far } from './render/far.ts';
import { Sky, type Weather } from './render/sky.ts';
import { Stream, type Manifest } from './render/stream.ts';
import { Props } from './render/props.ts';
import { carModel, syncCar, type CarModel } from './render/car.ts';
import { guess, lang, setLang, t, type Key, type Lang } from './game/i18n.ts';
import { Nav, type Place, type Route } from './game/nav.ts';
import { Controls, DEFAULTS, type Action } from './game/input.ts';
import { Sound } from './game/audio.ts';
import { Traffic } from './game/traffic.ts';
import { BigMap, MapView } from './game/map.ts';
import { Bot, makePath } from './core/bot.ts';

const $ = <E extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as E;
const qs = new URLSearchParams(location.search);
// Adresse des ressources : variable de build, paramètre d'URL, ou dossier voisin
const BASE = (qs.get('assets') ?? import.meta.env.VITE_ASSETS_URL ?? './world/').replace(/\/?$/, '/');
interface Opt { q: 'auto' | 'low' | 'medium' | 'high'; weather: Weather; flow: number; traffic: number; vol: number; sens: number; free: boolean; car: number; lang: Lang; keys?: Record<Action, string[]>; at?: [number, number] }
const opt: Opt = { q: 'auto', weather: 'clear', flow: 30, traffic: 26, vol: 0.7, sens: 1, free: true, car: 0, lang: guess() };
try { Object.assign(opt, JSON.parse(localStorage.getItem('luxdrive') ?? '{}')); } catch { /* stockage indisponible */ }
const save = () => { try { localStorage.setItem('luxdrive', JSON.stringify(opt)); } catch { /* idem */ } };
const QUICK: [string, number, number][] = [['Esch-sur-Alzette', 65680, 62480], ['Luxembourg, Pont Adolphe', 76820, 75080], ['Kirchberg', 79100, 77350], ['Vianden', 80850, 111250], ['Echternach', 98900, 97750], ['Clervaux', 71150, 124950]];
const fail = (m: string) => { $('err').textContent = m; $('err').hidden = false; $('load').hidden = true; };

let renderer!: T.WebGLRenderer;
try { renderer = new T.WebGLRenderer({ canvas: $<HTMLCanvasElement>('gl'), antialias: true, powerPreference: 'high-performance', reversedDepthBuffer: true }); } catch { setLang(opt.lang); fail(t('webgl')); throw new Error('webgl'); }
renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFShadowMap; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.02; renderer.info.autoReset = false;
const scene = new T.Scene(), cam = new T.PerspectiveCamera(62, 1, 0.3, 60000);
U.uNoise.value = noiseTexture();
const sky = new Sky(scene); sky.weather = opt.weather; sky.speed = opt.flow; if (qs.has('hour')) sky.hour = +qs.get('hour')!; if (qs.has('weather')) sky.weather = qs.get('weather') as Weather;

let man: Manifest, stream: Stream, props: Props, traffic: Traffic, far: Far | null = null; const nav = new Nav(), snd = new Sound(), ctl = new Controls(opt.keys); ctl.sens = opt.sens; snd.volume = opt.vol;
let car!: Vehicle, model!: CarModel, mode: 'menu' | 'load' | 'drive' | 'pause' = 'menu', view = 0, lights = 0, blink = 0, route: Route | null = null, rseg = 0, start: [number, number] = opt.at ?? [QUICK[0][1], QUICK[0][2]], startName = '';
let autopilot: Bot | null = null; const prevP: V3 = [0, 0, 0], prevQ: [number, number, number, number] = [0, 0, 0, 1]; let acc = 0, last = performance.now(), T0 = 0, hudT = 0, mapView: MapView, big: BigMap, fps = 60, pr = 1, tune = 0, ft = 1 / 60, simScale = 1, lowT = 0;
const hl = [0, 1].map(() => { const l = new T.SpotLight(0xfff0d6, 0, 130, 0.52, 0.55, 1.1); scene.add(l, l.target); return l; });

// ------------------------------------------------------------------ qualité
const LEVEL = { low: { pr: 0.8, r: [320, 800, 2000], sh: 1024, d: 0.34, tr: 0.5 }, medium: { pr: 1, r: [480, 1100, 2800], sh: 2048, d: 0.67, tr: 0.8 }, high: { pr: 1.5, r: [620, 1450, 3900], sh: 2048, d: 1, tr: 1 } } as const;
let lvl: keyof typeof LEVEL = 'medium';
function quality(): void {
  const mob = matchMedia('(pointer: coarse)').matches; lvl = opt.q === 'auto' ? (mob ? 'low' : 'medium') : opt.q;
  const L = LEVEL[lvl]; pr = Math.min(devicePixelRatio || 1, L.pr); stream.radius = [...L.r]; props.density = L.d; traffic.target = Math.round(opt.traffic * L.tr);
  if (sky.sun.shadow.mapSize.x !== L.sh) { sky.sun.shadow.mapSize.set(L.sh, L.sh); sky.sun.shadow.map?.dispose(); sky.sun.shadow.map = null; } resize();
}
function resize(): void { renderer.setPixelRatio(pr); renderer.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); if (big) big.dirty = true; }
addEventListener('resize', resize);
function adapt(dt: number): void {
  ft += (Math.min(dt, 2) - ft) * Math.min(1, 0.05 + dt); fps = 1 / Math.max(ft, 1e-3); if (opt.q !== 'auto' || mode !== 'drive' || (tune += dt) < 2.5) return; tune = 0;
  if (fps < 45) { if (pr > 0.62) { pr = Math.max(0.6, pr - 0.12); resize(); } else if (lvl !== 'low' && (lowT += 1) > 1) { lowT = 0; lvl = lvl === 'high' ? 'medium' : 'low'; const L = LEVEL[lvl]; stream.radius = [...L.r]; props.density = L.d; traffic.target = Math.round(opt.traffic * L.tr); } }
  else if (fps > 57 && pr < Math.min(devicePixelRatio || 1, 1.5)) { pr = Math.min(pr + 0.06, 1.5, devicePixelRatio || 1); resize(); }
}

// ------------------------------------------------------------------ position de départ, remise en route
/** Voie praticable la plus proche dans les régions chargées. */
function snap(E: number, N: number, z: number | null, tracks: boolean): { E: number; N: number; z: number; h: number } | null {
  let bd = 1e18, r: ReturnType<typeof snap> = null;
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
    const g = stream.world.at(E + i * 200, N + j * 200); if (!g) continue; const R = g.R, P = R.ePts, seen = new Set<number>();
    const cx = Math.floor((E - R.ox) / CELL), cy = Math.floor((N - R.oy) / CELL);
    for (let y = cy - 14; y <= cy + 14; y++) for (let x = cx - 14; x <= cx + 14; x++) { if (x < 0 || y < 0 || x >= GN || y >= GN) continue; for (let q = R.gridO[y * GN + x]; q < R.gridO[y * GN + x + 1]; q++) seen.add(R.gridS[q]); }
    for (const s of seen) {
      const e = R.segE[s], c = R.eCls[e], f = R.eFlg[e]; if ((!tracks && c === CLS.track) || (f & F.TUNNEL && z === null)) continue;
      const a = R.segS[s] * 3, dx = P[a + 3] - P[a], dy = P[a + 4] - P[a + 1], u = Math.max(0.02, Math.min(0.98, ((E - R.ox - P[a]) * dx + (N - R.oy - P[a + 1]) * dy) / (dx * dx + dy * dy || 1))), X = R.ox + P[a] + u * dx, Y = R.oy + P[a + 1] + u * dy, Z = P[a + 2] + u * (P[a + 5] - P[a + 2]);
      const d = (X - E) ** 2 + (Y - N) ** 2 + (z === null ? 0 : ((Z - z) * 4) ** 2) + (c >= CLS.service ? (z === null ? 8000 : 60) : 0); if (d >= bd) continue; bd = d;
      let h = Math.atan2(dx, dy); if (!(f & F.ONEWAY) && car && Math.cos(h - car.heading) < 0) h += Math.PI; const off = f & F.ONEWAY ? 0 : Math.min(R.eWid[e] / 4, 1.6);
      r = { E: X + Math.cos(h) * off, N: Y - Math.sin(h) * off, z: Z, h };
    }
  }
  return r;
}
function setCar(k: number): void { const o = car, m = carModel(k, CARS[k], [0xb01220, 0x1f4d3a, 0xe8b820][k] ?? 0xb01220, true); if (model) scene.remove(model.root); model = m; scene.add(m.root); car = new Vehicle(stream.world, CARS[k]); if (o) { car.p = [...o.p]; car.q = [...o.q]; } opt.car = k; for (const [i, b] of [...$('cars').children].entries()) b.classList.toggle('on', i === k); }
function put(p: { E: number; N: number; z: number; h: number }): void { car.place(p.E, p.N, p.z, p.h); Object.assign(prevP, car.p); Object.assign(prevQ, car.q); acc = 0; camInit = true; }
async function travel(E: number, N: number, then: 'menu' | 'drive'): Promise<void> {
  // la carte nationale donne une voie valide même si la région n'est pas encore chargée
  const near = nav.m ? nav.nearest(E, N, true, 6000) : null; if (near) { E = near.E; N = near.N; }
  comT = 0; mode = 'load'; if (then === 'drive') { $('load').hidden = false; $('menu').hidden = true; } traffic.clear(); car.p = [E, (far?.heightAt(E, N) ?? 300) + 30, -N]; car.v = [0, 0, 0]; stream.recenter(E, N); props.positions(); camInit = true; const t0 = performance.now();
  let placed = false;
  await new Promise<void>((ok) => { const tick = () => { if (!placed && stream.world.at(E, N)) { const s = snap(E, N, null, false) ?? snap(E, N, null, true); if (s) { put(s); placed = true; } } const r = placed ? stream.ready(E, N) : 0; $('pct').textContent = Math.round(r * 100) + ' %'; if ((placed && r >= (then === 'menu' ? 0.5 : 1)) || performance.now() - t0 > 45000) ok(); else setTimeout(tick, 60); }; tick(); });
  $('load').hidden = true; mode = then; if (then === 'drive') drive();
}
function drive(): void { mode = 'drive'; $('menu').hidden = true; $('mapui').hidden = true; $('sheet').hidden = true; $('hud').hidden = false; ctl.enabled = true; snd.start(); snd.pause(false); $('touch').hidden = !document.body.classList.contains('touch'); (document.activeElement as HTMLElement)?.blur?.(); last = performance.now(); }
function pause(): void { if (mode !== 'drive') return; mode = 'pause'; ctl.enabled = false; snd.pause(true); $('menu').hidden = false; $('hud').hidden = true; $('touch').hidden = true; ($('play').firstElementChild as HTMLElement).dataset.t = 'resume'; setLang(lang()); opt.at = [car.p[0], -car.p[2]]; save(); }

// ------------------------------------------------------------------ caméra
let camInit = true, yaw = 0, pit = 0, dragX = 0, dragY = 0, dragging = false; const cp = new T.Vector3(), ct = new T.Vector3(), fc = { p: new T.Vector3(), y: 0, x: 0 };
const gl = $('gl'); gl.addEventListener('pointerdown', () => { dragging = true; }); addEventListener('pointerup', () => { dragging = false; });
addEventListener('pointermove', (e) => { if (!dragging || mode !== 'drive') return; dragX += e.movementX; dragY += e.movementY; });
function camera(dt: number, p: T.Vector3, q: T.Quaternion): void {
  const S = car.spec, h = car.heading, sp = Math.abs(car.speed); yaw += dragX * -0.005 - ctl.look.x * dt * 2.6; pit += dragY * 0.004 + ctl.look.y * dt * 1.4; dragX = dragY = 0; if (!dragging && !ctl.look.x && sp > 2 && view !== 3) { yaw *= Math.exp(-dt * 1.6); pit *= Math.exp(-dt * 1.6); } pit = Math.max(-0.35, Math.min(1.2, pit)); if (yaw > Math.PI) yaw -= 2 * Math.PI; if (yaw < -Math.PI) yaw += 2 * Math.PI;
  const inside: boolean = view === 1 && mode === 'drive'; model.cockpit.visible = inside; for (const o of model.shell) o.visible = !inside;
  if (mode === 'menu' || mode === 'pause' || (mode === 'load' && !$('menu').hidden)) { const a = Math.PI - h + 0.3 + Math.sin(T0 * 0.13) * 0.16; cam.position.set(p.x + Math.sin(a) * 7.6, p.y + 1.15 + Math.sin(T0 * 0.09) * 0.35, p.z + Math.cos(a) * 7.6); const m = Math.min(1, innerWidth / 1300); ct.set(-Math.cos(a), 0, Math.sin(a)).multiplyScalar(2.7 * m); cam.lookAt(p.x + ct.x, p.y + 0.5, p.z + ct.z); cam.fov = 48; floor(1.1); return; }
  if (view === 3) { // caméra libre
    const v = (ctl.down.has('ShiftLeft') ? 160 : 34) * dt, k = (a: string) => (ctl.down.has(a) ? 1 : 0); fc.y = yaw; fc.x = -pit; const f = new T.Vector3(-Math.sin(fc.y) * Math.cos(fc.x), Math.sin(fc.x), -Math.cos(fc.y) * Math.cos(fc.x)), r = new T.Vector3(Math.cos(fc.y), 0, -Math.sin(fc.y));
    fc.p.addScaledVector(f, (k('KeyW') - k('KeyS')) * v).addScaledVector(r, (k('KeyD') - k('KeyA')) * v); fc.p.y += (k('PageUp') - k('PageDown')) * v; cam.position.copy(fc.p); cam.rotation.set(fc.x, fc.y, 0, 'YXZ'); cam.fov = 60; floor(1.2); return;
  }
  if (view === 1 || view === 2) {
    const o = (view === 1 ? new T.Vector3(-S.width * 0.21, S.height * 0.805 - S.cgH, S.len * 0.035) : new T.Vector3(0, S.height * 0.73 - S.cgH, -S.len * 0.2)).applyQuaternion(q); cam.position.copy(p).add(o); cam.quaternion.copy(q).multiply(new T.Quaternion().setFromEuler(new T.Euler(-pit - (view === 1 ? 0.03 : 0.02), yaw, 0, 'YXZ'))); cam.fov = 66 + Math.min(10, sp * 0.16); camInit = true; return;
  }
  const back = car.speed < -2 ? Math.PI : 0, a = h - yaw + back, D = 5.7 + S.len * 0.18 + Math.min(1.7, sp * 0.035), H = 1.72 + S.height * 0.25 + pit * 4.4; ct.set(p.x - Math.sin(a) * D * Math.cos(pit * 0.7), p.y + H, p.z + Math.cos(a) * D * Math.cos(pit * 0.7));
  // bras de caméra raccourci si une façade s'interpose
  const free = clear(p.x, p.z, ct.x, ct.z, p.y + 0.9); if (free < 1) { ct.x = p.x + (ct.x - p.x) * free; ct.z = p.z + (ct.z - p.z) * free; ct.y += (1 - free) * 0.7; arm = Math.min(arm, free); } else arm += (1 - arm) * Math.min(1, dt * 2);
  if (camInit) { cp.copy(ct); camInit = false; } const k = 1 - Math.exp(-dt * 7.5), ky = 1 - Math.exp(-dt * 5); cp.x += (ct.x - cp.x) * k + car.v[0] * dt * (1 - k) * 0.93; cp.z += (ct.z - cp.z) * k + car.v[2] * dt * (1 - k) * 0.93; cp.y += (ct.y - cp.y) * ky;
  if (free < 1) { const g = clear(p.x, p.z, cp.x, cp.z, p.y + 0.9); if (g < 1) { cp.x = p.x + (cp.x - p.x) * g; cp.z = p.z + (cp.z - p.z) * g; } }
  if (inTunnel()) { // la caméra reste dans le tube
    for (const k of [1, 0.75, 0.5, 0.3, 0.18]) { const X = p.x + (cp.x - p.x) * k, Z = p.z + (cp.z - p.z) * k, g = stream.world.at(X + stream.OE, stream.ON - Z); if (k < 0.2 || (g && roadAt(g.R, X + stream.OE - g.R.ox, stream.ON - Z - g.R.oy, p.y + 2, hitC, -0.45) && hitC.free)) { cp.x = X; cp.z = Z; break; } } cp.y = Math.min(cp.y, p.y + 2.4);
  }
  cam.position.copy(cp); cam.up.set(0, 1, 0); cam.lookAt(p.x + Math.sin(a) * 2.4, p.y + 0.72, p.z - Math.cos(a) * 2.4); cam.fov = 58 + Math.min(14, sp * 0.22); floor(0.6); cp.y = Math.max(cp.y, cam.position.y - 0.02);
}
let arm = 1;
/** Fraction libre du segment (x0,z0)->(x1,z1) avant une façade montant au-dessus de `y`. */
function clear(x0: number, z0: number, x1: number, z1: number, y: number): number {
  const E0 = x0 + stream.OE, N0 = stream.ON - z0, E1 = x1 + stream.OE, N1 = stream.ON - z1, g = stream.world.at(E0, N0); if (!g) return 1; const R = g.R, ax = E0 - R.ox, ay = N0 - R.oy, dx = E1 - E0, dy = N1 - N0, M = R.walls; let best = 1;
  for (let j = Math.floor(Math.min(ay, ay + dy) / CELL); j <= Math.floor(Math.max(ay, ay + dy) / CELL); j++) for (let i = Math.floor(Math.min(ax, ax + dx) / CELL); i <= Math.floor(Math.max(ax, ax + dx) / CELL); i++) {
    if (i < 0 || j < 0 || i >= GN || j >= GN) continue; const c = j * GN + i;
    for (let q = R.wOff[c]; q < R.wOff[c + 1]; q++) { const k = R.wIdx[q] * 6; if (M[k + 5] < y || M[k + 4] > y + 1) continue; const ex = M[k + 2] - M[k], ey = M[k + 3] - M[k + 1], den = dx * ey - dy * ex; if (Math.abs(den) < 1e-6) continue; const t = ((M[k] - ax) * ey - (M[k + 1] - ay) * ex) / den, u = ((M[k] - ax) * dy - (M[k + 1] - ay) * dx) / den; if (t > 0.05 && t < best && u >= 0 && u <= 1) best = t; }
  }
  return best < 1 ? Math.max(0.22, best - 0.4 / Math.max(1, Math.hypot(dx, dy))) : 1;
}
function floor(m: number): void { const E = cam.position.x + stream.OE, N = stream.ON - cam.position.z, g = stream.world.at(E, N); if (!g) return; if (car.onRoad && car.roadRegion && (car.roadRegion.R.eFlg[car.road] & (F.TUNNEL | F.BRIDGE)) && view !== 3) return; const z = g.height(E - g.R.ox, N - g.R.oy) + m; if (cam.position.y < z && z - cam.position.y < 30) cam.position.y = z; }
const hit0 = newHit(), hitC = newHit();
function inTunnel(): boolean { const g = car.roadRegion; return g !== null && car.onRoad && (g.R.eFlg[car.road] & F.TUNNEL) !== 0; }

// ------------------------------------------------------------------ boucle
const tr = { x: 0, y: 0, h: 0, k: 0 }, pv = new T.Vector3(), qv = new T.Quaternion(), qa = new T.Quaternion(), qb = new T.Quaternion(); let blinkOn = 0, crashS = 0, stuckT = 0;
function trees(): void { const g = stream.world.at(car.p[0], -car.p[2]); if (!g || car.onRoad) return; const x = car.p[0] - g.R.ox, y = -car.p[2] - g.R.oy, i0 = Math.floor(x / 8), j0 = Math.floor(y / 8); for (let j = j0 - 1; j <= j0 + 1; j++) for (let i = i0 - 1; i <= i0 + 1; i++) if (i >= 0 && j >= 0 && i < 512 && j < 512 && treeAt(g, i, j, tr) && Math.hypot(tr.x - x, tr.y - y) < 3.5) car.hitCylinder(g.R.ox + tr.x, g.R.oy + tr.y, 0.25 + tr.h * 0.008); }
function frame(now: number): void {
  requestAnimationFrame(frame); const raw = (now - last) / 1000, dt = Math.min(0.1, raw); last = now; T0 += dt; adapt(raw);
  if (!stream || !car) return;
  if (mode === 'drive') {
    acc += dt * simScale; const inp = ctl.read(car.speed, dt); car.wet = U.uWet.value; let n = 0;
    while (acc >= DT && n < 60 * simScale) { prevP[0] = car.p[0]; prevP[1] = car.p[1]; prevP[2] = car.p[2]; prevQ[0] = car.q[0]; prevQ[1] = car.q[1]; prevQ[2] = car.q[2]; prevQ[3] = car.q[3]; car.step(autopilot && !autopilot.done ? autopilot.update() : inp); if (!(n & 1)) trees(); crashS = Math.max(crashS, car.crash); acc -= DT; n++; } if (n >= 60 * simScale) acc = 0;
    if (car.lost) { stuckT += dt; if (stuckT > 1.2) { stuckT = 0; toast('border'); const s = snap(car.p[0] - car.v[0], -car.p[2], null, false); if (s) { s.h += Math.PI; put(s); } } } else stuckT = 0;
    const slip = Math.max(...car.wheels.map((w) => (w.ground ? w.slip : 0))), loose = !car.onRoad || (car.roadRegion ? (car.roadRegion.R.eFlg[car.road] & F.UNPAVED) !== 0 : false);
    blinkOn = blink && Math.floor(now / 380) % 2 ? 1 : 0; snd.update(car.rpm, car.throttle, car.speed, slip, loose, sky.rain, view === 1, ctl.held('kHorn'), crashS, blink !== 0 && !!blinkOn, sky.night); crashS = 0;
    if (blink && Math.abs(car.steer) < 0.02 && armed) { blink = 0; armed = false; } else if (blink && Math.abs(car.steer) > 0.12) armed = true;
  }
  const u = mode === 'drive' ? acc / DT : 1, P: V3 = [prevP[0] + (car.p[0] - prevP[0]) * u, prevP[1] + (car.p[1] - prevP[1]) * u, prevP[2] + (car.p[2] - prevP[2]) * u];
  qa.set(...prevQ); qb.set(...car.q); qv.slerpQuaternions(qa, qb, u); const E = P[0], N = -P[2];
  const oE = stream.OE, oN = stream.ON; if (stream.recenter(E, N)) { props.positions(); const dx = oE - stream.OE, dz = -(oN - stream.ON); cp.x += dx; cp.z += dz; fc.p.x += dx; fc.p.z += dz; }
  stream.update(E, N, car.v[0], -car.v[2], dt); pv.set(E - stream.OE, P[1], stream.ON - N);
  syncCar(model, car, stream.OE, stream.ON, P, [qv.x, qv.y, qv.z, qv.w]); camera(dt, pv, qv); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  if (mode === 'drive' || mode === 'pause') traffic.update(mode === 'drive' ? dt : 0, car, props.signals.phase, sky.night, stream.OE, stream.ON);
  sky.update(mode === 'pause' ? 0.0001 : dt, cam.position, pv, stream.OE, stream.ON, renderer); U.uCam.value.copy(cam.position); props.update(cam.position, pv, dt); far?.update(cam.position.x + stream.OE, stream.ON - cam.position.z, stream.OE, stream.ON, stream.far);
  const on = lights === 1 || (lights === 0 && (sky.night > 0.25 || sky.rain > 0.5 || sky.mist > 0.4 || inTunnel())); model.head.emissiveIntensity = on ? 4 : 0; model.brakes.emissiveIntensity = car.braking && mode === 'drive' ? 3.4 : on ? 0.7 : 0; model.blinkL.emissiveIntensity = blink < 0 ? blinkOn * 3 : 0; model.blinkR.emissiveIntensity = blink > 0 ? blinkOn * 3 : 0;
  hl.forEach((l, i) => { l.intensity = on ? 150 * (0.2 + 0.8 * sky.night) : 0; l.position.set((i ? 0.6 : -0.6), 0.15, -car.spec.len / 2 - 0.05).applyQuaternion(qv).add(pv); l.target.position.set((i ? 1.2 : -0.9), -1.1, -26).applyQuaternion(qv).add(pv); l.target.updateMatrixWorld(); });
  renderer.info.reset(); renderer.render(scene, cam); if ((hudT += dt) > 0.07) { hudT = 0; hud(E, N); } if (!$('mapui').hidden) big.draw(route, { E, N, h: car.heading });
}
let armed = false, comT = 0, com = '', tt = 0;
function toast(k: Key | string): void { const e = $('toast'); e.textContent = k in DICT ? t(k as Key) : k; e.classList.add('show'); clearTimeout(tt); tt = window.setTimeout(() => e.classList.remove('show'), 2600); }
const DICT = Object.fromEntries((['reset', 'border', 'arrived', 'noRoute', 'gamepad', 'clear', 'cloudy', 'rain', 'fog'] as Key[]).map((k) => [k, 1]));
const txt = (id: string, s: string) => { const e = $(id); if (e.textContent !== s) e.textContent = s; };
function hud(E: number, N: number): void {
  if (mode !== 'drive') return; const v = Math.abs(car.speed) * 3.6; txt('kmh', String(Math.round(v))); const r = Math.min(1, car.rpm / car.spec.redline); $('rpm').style.width = r * 100 + '%'; $('rpm').classList.toggle('red', r > 0.9); txt('gear', car.speed < -0.5 ? 'R' : v < 1 && car.throttle < 0.05 ? 'N' : 'D' + car.gear); $('bl').classList.toggle('act', blink < 0 && !!blinkOn); $('br').classList.toggle('act', blink > 0 && !!blinkOn); $('li').classList.toggle('act', model.head.emissiveIntensity > 0);
  const g = stream.world.at(E, N); let rd = false; if (g) { rd = roadAt(g.R, E - g.R.ox, N - g.R.oy, car.p[1] + 0.5, hit0, 0.5) && hit0.z > car.p[1] - 3; const e = hit0.e, R = g.R; if (!rd) hit0.free = false; const ref = rd ? R.refs[R.eRef[e]].split(';')[0].trim() : '', nm = rd ? R.names[R.eNam[e]] : ''; txt('road', rd ? nm || (ref ? '' : t('unnamed')) : t('offroad')); const s = $('shield'); s.hidden = !ref; if (ref) { txt('shield', ref); s.className = ref[0].toLowerCase(); } $('limit').hidden = !rd; if (rd) { txt('limit', String(R.eSpd[e])); $('limit').classList.toggle('over', v > R.eSpd[e] + 4); } }
  if ((comT -= 1) < 0) { comT = 14; com = nav.communeAt(E, N); txt('com', com); } const [la, lo] = wgs(E, N); txt('gps', `${la.toFixed(5)}° N  ${lo.toFixed(5)}° E  ${Math.round(car.p[1])} m`);
  const c = $<HTMLCanvasElement>('minic'), d = Math.min(2, devicePixelRatio || 1), w = c.clientWidth; if (c.width !== Math.round(w * d)) c.width = c.height = Math.round(w * d); mapView.draw(c.getContext('2d')!, w, w, E, N, w / (300 + Math.min(700, v * 5.5)), car.heading, { route, me: { E, N, h: car.heading }, mini: true, dpr: d });
  guide(E, N); if ($('fps').hidden === false) { const i = renderer.info.render, s = stream.stats; txt('fps', `${fps.toFixed(0)} i/s  ${(i.triangles / 1e6).toFixed(2)} M tri  ${i.calls} appels  ×${pr.toFixed(2)}\ntuiles ${s.tiles}  régions ${s.regions}  file ${s.queue}  ${(s.bytes / 1e6).toFixed(1)} Mo  ${s.ms.toFixed(0)} ms/tuile`); }
  if (ctl.pad && !padSaid) { padSaid = true; toast('gamepad'); }
}
let padSaid = false, lastRe = 0;
const ICO = { st: 'M24 42V8M12 20 24 8l12 12', l: 'M38 42V26H12M22 14 10 26l12 12', r: 'M10 42V26h26M26 14l12 12-12 12', o: 'M24 44V34M24 34a11 11 0 1 1 11-11M35 23l-7-3M35 23l3-8', f: 'M14 44V8h22l-6 8 6 8H14' };
const km = (m: number) => (m < 950 ? Math.max(10, Math.round(m / 10) * 10) + ' m' : (m / 1000).toFixed(m < 9500 ? 1 : 0).replace('.', lang() === 'en' ? '.' : ',') + ' km');
function guide(E: number, N: number): void {
  $('nav').hidden = !route; if (!route) return; const P = route.pts, S = route.s, n = S.length; let bd = 1e18, bs = rseg, s = 0;
  for (let i = Math.max(0, rseg - 5); i < Math.min(n - 1, rseg + 120); i++) { const dx = P[i * 2 + 2] - P[i * 2], dy = P[i * 2 + 3] - P[i * 2 + 1], u = Math.max(0, Math.min(1, ((E - P[i * 2]) * dx + (N - P[i * 2 + 1]) * dy) / (dx * dx + dy * dy || 1))), d = (E - P[i * 2] - u * dx) ** 2 + (N - P[i * 2 + 1] - u * dy) ** 2; if (d < bd) { bd = d; bs = i; s = S[i] + u * (S[i + 1] - S[i]); } }
  rseg = bs; const left = route.len - s; if (left < 28) { route = null; toast('arrived'); $('nav').hidden = true; return; }
  if (bd > 55 * 55 && performance.now() - lastRe > 4000) { lastRe = performance.now(); route = nav.route(E, N, P[P.length - 2], P[P.length - 1], opt.free, car.heading); rseg = 0; return; }
  const st = route.steps.find((q) => q.s > s + 6), d = (st ? st.s : route.len) - s; const ico = !st ? ICO.f : st.round ? ICO.o : d > 1800 ? ICO.st : st.ang > 0.32 ? ICO.r : st.ang < -0.32 ? ICO.l : ICO.st; $('nav-ico').querySelector('path')!.setAttribute('d', ico); txt('nav-d', km(d)); const to = st ? [st.ref, st.name].filter(Boolean).join(' ') : ''; txt('nav-t', !st ? '' : (st.round ? t('roundabout') : st.ang > 0.32 ? t('right') : st.ang < -0.32 ? t('left') : t('straight')) + (to ? ' · ' + to : '')); txt('nav-eta', `${km(left)}\u2002${Math.max(1, Math.round(route.time * left / route.len / 60))} min`);
}
/** LUREF vers WGS 84 : ajustement polynomial, erreur inférieure à 1 m sur le pays (voir pipeline/s07_pack.py). */
function wgs(E: number, N: number): [number, number] { const x = (E - 77000) / 3e4, y = (N - 98000) / 4e4, W = man.wgs, m = [1, x, y, x * x, x * y, y * y, x * x * x, x * x * y, x * y * y, y * y * y]; let a = 0, b = 0; for (let i = 0; i < 10; i++) { a += W[0][i] * m[i]; b += W[1][i] * m[i]; } return [a, b]; }

// ------------------------------------------------------------------ interface
function openMap(): void { const w = mode; if (mode === 'drive') { mode = 'pause'; snd.pause(true); } ctl.enabled = false; $('hud').hidden = true; $('mapui').hidden = false; $('touch').hidden = true; mapBack = w === 'drive' || (w === 'pause' && !!$('menu').hidden); if (big.cv.width < 10 || !mapSeen) { mapSeen = true; big.fit(); } if (mapBack) { big.E = car.p[0]; big.N = -car.p[2]; big.s = 0.05; } big.dirty = true; $('p-cl').hidden = !route; }
let mapBack = false, mapSeen = false;
function closeMap(): void { $('mapui').hidden = true; if (mapBack) drive(); }
function pick(E: number, N: number, label?: string): void { const r = nav.nearest(E, N, true, 4000); if (!r) return; big.pin = { E: label ? E : r.E, N: label ? N : r.N }; big.dirty = true; $('pick').querySelector('p')!.hidden = true; $('pick-b').hidden = false; const nm = nav.names[nav.nam[r.e]] || nav.refs[nav.ref[r.e]]; $('pick-n').textContent = label ?? [nm, nav.communeAt(r.E, r.N)].filter(Boolean).join(', '); $('p-cl').hidden = !route; }
function searchBox(inp: HTMLInputElement, ul: HTMLElement, go: (p: Place) => void): void {
  let L: Place[] = [], sel = -1; const show = () => { L = nav.search(inp.value, big.E, big.N); sel = -1; ul.replaceChildren(...L.map((p, i) => { const li = document.createElement('li'); li.textContent = p.label; if (p.sub) { const s = document.createElement('small'); s.textContent = p.sub; li.append(s); } li.addEventListener('pointerdown', (e) => { e.preventDefault(); take(i); }); return li; })); };
  const take = (i: number) => { const p = L[i]; if (!p) return; inp.value = p.label; ul.replaceChildren(); inp.blur(); go(p); };
  inp.addEventListener('input', () => { if (/\d/.test(inp.value)) void nav.ensureAddresses().then(() => { if (document.activeElement === inp) show(); }); show(); }); inp.addEventListener('blur', () => setTimeout(() => ul.replaceChildren(), 120));
  inp.addEventListener('keydown', (e) => { e.stopPropagation(); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : L.length - 1) + L.length) % (L.length || 1); [...ul.children].forEach((c, i) => c.classList.toggle('on', i === sel)); } else if (e.key === 'Enter') take(Math.max(0, sel)); else if (e.key === 'Escape') inp.blur(); });
}
function sheet(kind: 'set' | 'ctl'): void {
  const box = $('sheet-in'); box.replaceChildren(); const h = document.createElement('h2'); h.textContent = t(kind === 'set' ? 'settings' : 'controls'); box.append(h);
  const row = (k: Key, el: HTMLElement, hint?: Key) => { const r = document.createElement('div'); r.className = 'row'; const l = document.createElement('label'); l.textContent = t(k); if (hint) { const s = document.createElement('small'); s.textContent = t(hint); l.append(s); } if (el.tagName !== 'DIV') { el.id = 'o-' + k; (l as HTMLLabelElement).htmlFor = el.id; } r.append(l, el); box.append(r); };
  const select = (v: string, o: [string, string][], f: (v: string) => void) => { const s = document.createElement('select'); for (const [a, b] of o) { const q = document.createElement('option'); q.value = a; q.textContent = b; q.selected = a === v; s.append(q); } s.onchange = () => { f(s.value); save(); }; return s; };
  const range = (v: number, a: number, b: number, st: number, f: (v: number) => void) => { const s = document.createElement('input'); s.type = 'range'; s.min = String(a); s.max = String(b); s.step = String(st); s.value = String(v); s.oninput = () => { f(+s.value); save(); }; return s; };
  if (kind === 'set') {
    row('quality', select(opt.q, [['auto', t('auto')], ['low', t('low')], ['medium', t('medium')], ['high', t('high')]], (v) => { opt.q = v as Opt['q']; quality(); })); row('weather', select(opt.weather, (['clear', 'cloudy', 'rain', 'fog'] as Key[]).map((k) => [k, t(k)]), (v) => { opt.weather = sky.weather = v as Weather; })); row('time', range(sky.hour, 0, 24, 0.25, (v) => { sky.hour = v; })); row('flow', select(String(opt.flow), [['0', '×0'], ['1', '×1'], ['30', '×30'], ['120', '×120']], (v) => { opt.flow = sky.speed = +v; })); row('traffic', range(opt.traffic, 0, 60, 2, (v) => { opt.traffic = v; quality(); if (!v) traffic.clear(); })); row('volume', range(opt.vol, 0, 1, 0.05, (v) => { opt.vol = v; snd.setVolume(v); }));
    const c = document.createElement('input'); c.type = 'checkbox'; c.checked = opt.free; c.onchange = () => { opt.free = c.checked; save(); }; row('free', c, 'freeHint');
  } else {
    row('sensitivity', range(opt.sens, 0.4, 1.5, 0.05, (v) => { opt.sens = ctl.sens = v; }));
    const nice = (c: string) => c.replace(/^Key|^Digit/, '').replace('Arrow', '').replace('Up', '↑').replace('Down', '↓').replace('Left', '←').replace('Right', '→').replace('Space', '␣').replace('Escape', 'Esc');
    for (const a of Object.keys(DEFAULTS) as Action[]) { const d = document.createElement('div'); d.className = 'keys'; const draw = () => { d.replaceChildren(...ctl.keys[a].map((c, i) => { const b = document.createElement('button'); b.textContent = nice(c); b.title = t('rebind'); b.onclick = () => { b.textContent = '…'; b.classList.add('on'); ctl.capture = (code) => { ctl.keys[a] = ctl.keys[a].map((q, j) => (j === i ? code : q)); opt.keys = ctl.keys; save(); draw(); }; }; return b; })); }; draw(); row(a, d); }
  }
  const e = document.createElement('div'); e.className = 'end'; const b = document.createElement('button'); b.className = 'pri'; b.textContent = t('close'); b.onclick = () => { $('sheet').hidden = true; }; e.append(b); box.append(e); $('sheet').hidden = false; b.focus();
}
function fullscreen(): void { if (document.fullscreenElement) void document.exitFullscreen(); else void document.documentElement.requestFullscreen?.().catch(() => { /* refusé */ }); }
ctl.onAction = (a) => {
  if (a === 'kPause') { if (!$('sheet').hidden) $('sheet').hidden = true; else if (!$('mapui').hidden) closeMap(); else if (mode === 'drive') pause(); else if (mode === 'pause') drive(); return; }
  if (a === 'kMap' && $('sheet').hidden) { if (!$('mapui').hidden) closeMap(); else if (mode === 'drive') openMap(); return; } if (mode !== 'drive') return;
  if (a === 'kCam') { view = (view + 1) % 4; camInit = true; if (view === 3) { fc.p.copy(cam.position); yaw = -car.heading; pit = 0.2; } else { yaw = pit = 0; } } if (a === 'kLights') lights = (lights + 1) % 3; if (a === 'kBL') { blink = blink < 0 ? 0 : -1; armed = false; } if (a === 'kBR') { blink = blink > 0 ? 0 : 1; armed = false; }
  if (a === 'kReset') { const s = snap(car.p[0], -car.p[2], car.p[1], true) ?? snap(car.p[0], -car.p[2], null, true); if (s) { put(s); toast('reset'); } }
};
function touchUi(): void {
  addEventListener('touchstart', () => { if (!document.body.classList.contains('touch')) { document.body.classList.add('touch'); if (mode === 'drive') $('touch').hidden = false; } }, { passive: true });
  const hold = (id: string, f: (d: boolean) => void) => { const e = $(id); e.addEventListener('pointerdown', (p) => { e.setPointerCapture(p.pointerId); f(true); }); for (const k of ['pointerup', 'pointercancel']) e.addEventListener(k, () => f(false)); }; hold('t-gas', (d) => { ctl.touch.throttle = d ? 1 : 0; }); hold('t-brake', (d) => { ctl.touch.brake = d ? 1 : 0; }); hold('t-hand', (d) => { ctl.touch.hand = d; });
  const s = $('t-steer'), k = s.firstElementChild as HTMLElement; const mv = (e: PointerEvent) => { const r = s.getBoundingClientRect(), v = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / (r.width * 0.36))); ctl.touch.steer = Math.sign(v) * Math.abs(v) ** 1.4 || 0.0001; k.style.transform = `translateX(${v * r.width * 0.33}px)`; }; let on = false; s.addEventListener('pointerdown', (e) => { on = true; s.setPointerCapture(e.pointerId); mv(e); }); s.addEventListener('pointermove', (e) => { if (on) mv(e); }); for (const q of ['pointerup', 'pointercancel']) s.addEventListener(q, () => { on = false; ctl.touch.steer = 0; k.style.transform = ''; });
  for (const b of document.querySelectorAll<HTMLElement>('#t-side button')) b.addEventListener('click', () => ctl.onAction?.(b.dataset.a as Action));
}

async function boot(): Promise<void> {
  setLang(opt.lang);
  $('langs').append(...(['fr', 'de', 'en', 'lb'] as Lang[]).map((l) => { const b = document.createElement('button'); b.textContent = l; b.lang = l; b.classList.toggle('on', l === opt.lang); b.onclick = () => { opt.lang = l; setLang(l); save(); for (const c of $('langs').children) c.classList.toggle('on', c === b); }; return b; }));
  try { const r = await fetch(BASE + 'manifest.json', { cache: 'no-cache' }); if (!r.ok) throw new Error(String(r.status)); man = await r.json(); } catch { fail(t('fail')); return; }
  $('attr').textContent = man.attribution; stream = new Stream(BASE, man); props = new Props(stream); traffic = new Traffic(stream); scene.add(stream.root, props.root, traffic.root);
  stream.onRegion = (R) => traffic.add(R); stream.onDrop = (k) => traffic.drop(k); stream.onTile = (q, on) => props.tile(q, on);
  const farP = Far.load(BASE, man).then((f) => { far = f; scene.add(f.mesh); }); const navP = nav.load(BASE, man); mapView = new MapView(nav, man.farGrid); big = new BigMap($<HTMLCanvasElement>('mapc'), mapView); big.onPick = (E, N) => pick(E, N); void fetch(BASE + man.farTex[0]).then((r) => r.blob()).then((b) => createImageBitmap(b)).then((i) => { mapView.img = i; big.dirty = true; });
  $('cars').append(...CARS.map((c, i) => { const b = document.createElement('button'); b.append(c.name); const s = document.createElement('small'); s.textContent = `${Math.round(Math.max(...c.torque.map(([r, q]) => r * q / 9549)) * 1.36)} ch`; b.append(s); b.onclick = () => { setCar(i); save(); }; return b; }));
  quality(); setCar(Math.min(opt.car, CARS.length - 1)); if (qs.has('stats')) $('fps').hidden = false; touchUi();
  $('play').onclick = () => { if (mode === 'pause' && !moved) { drive(); return; } moved = false; if (placedAt && Math.hypot(placedAt[0] - start[0], placedAt[1] - start[1]) < 1 && (mode === 'menu' || mode === 'pause')) { $('menu').hidden = true; if (stream.ready(car.p[0], -car.p[2]) >= 1) { drive(); return; } } placedAt = [...start]; void travel(start[0], start[1], 'drive'); };
  const choose = (E: number, N: number, n: string) => { start = [E, N]; startName = n; moved = true; $<HTMLInputElement>('q0').value = n; big.E = E; big.N = N; if (mode === 'menu') { placedAt = [E, N]; void travel(E, N, 'menu'); } };
  $('quick').append(...QUICK.map(([n, E, N]) => { const b = document.createElement('button'); b.textContent = n.replace('Luxembourg, ', ''); b.onclick = () => choose(E, N, n); return b; }));
  $('m-map').onclick = openMap; $('b-map').onclick = openMap; $('b-menu').onclick = pause; $('map-x').onclick = closeMap; $('m-set').onclick = () => sheet('set'); $('m-ctl').onclick = () => sheet('ctl'); $('m-fs').onclick = fullscreen; $('sheet').addEventListener('pointerdown', (e) => { if (e.target === $('sheet')) $('sheet').hidden = true; }); const [zi, zo] = $('zoom').children; (zi as HTMLElement).onclick = () => big.zoom(1.6); (zo as HTMLElement).onclick = () => big.zoom(1 / 1.6);
  $('p-tp').onclick = () => { if (!big.pin) return; const { E, N } = big.pin; route = null; $('mapui').hidden = true; start = [E, N]; placedAt = [E, N]; void travel(E, N, 'drive'); };
  $('p-rt').onclick = () => { if (!big.pin) return; route = nav.route(car.p[0], -car.p[2], big.pin.E, big.pin.N, opt.free, car.heading); rseg = 0; if (!route) { $('pick-n').textContent = t('noRoute'); return; } big.dirty = true; $('p-cl').hidden = false; mapBack = true; closeMap(); }; $('p-cl').onclick = () => { route = null; big.pin = null; big.dirty = true; $('p-cl').hidden = true; };
  requestAnimationFrame(frame); void Promise.all([500, 600].map((w) => document.fonts.load(`${w} 14px "Barlow Semi Condensed"`))).then(() => { big.dirty = true; }); await farP; await navP; mapView && (big.dirty = true);
  searchBox($<HTMLInputElement>('q0'), $('r0'), (p) => choose(p.E, p.N, p.label)); searchBox($<HTMLInputElement>('q1'), $('r1'), (p) => { big.E = p.E; big.N = p.N; big.s = p.rank < 2 ? 0.045 : p.rank < 6 ? 0.12 : 0.4; pick(p.E, p.N, p.label); });
  if (qs.has('at')) { const [a, b] = qs.get('at')!.split(',').map(Number); start = [a, b]; } placedAt = [...start]; if (mode === 'menu') await travel(start[0], start[1], qs.has('go') ? 'drive' : 'menu'); (window as unknown as { __ready: boolean }).__ready = true;
}
let moved = false, placedAt: [number, number] | null = null; void startName;
void boot();

// Accès de test : utilisé par tests/browser.mjs
Object.assign(window, { __lux: { cam, scene, renderer, get car() { return car; }, get stream() { return stream; }, get sky() { return sky; }, get mode() { return mode; }, get fps() { return fps; }, get route() { return route; }, get traffic() { return traffic; }, nav, ctl, REGION, info: renderer.info, travel: (E: number, N: number) => travel(E, N, 'drive'), view: (v: number) => { view = v; camInit = true; }, quality: (q: Opt['q']) => { opt.q = q; quality(); }, scale: (k: number) => { simScale = k; }, setRoute: (r: Route | null) => { route = r; rseg = 0; }, auto: (pts: number[][] | null, v = 25) => { autopilot = pts ? new Bot(car, makePath(pts, () => v)) : null; } , bot: () => autopilot } });
