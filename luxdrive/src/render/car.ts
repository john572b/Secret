// Carrosseries procédurales : profil latéral extrudé, vitrage, jantes, feux et poste de conduite.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { REST, SAG, type Spec, type Vehicle } from '../core/vehicle.ts';

type P2 = [number, number];
const BODY: Record<number, { low: P2[]; cab: P2[] }> = {
  // coordonnées normalisées : x avant->arrière [-0.5, 0.5], y hauteur [0, 1]
  0: { low: [[-0.5, 0.2], [-0.5, 0.36], [-0.47, 0.47], [-0.36, 0.55], [-0.2, 0.62], [0.36, 0.67], [0.47, 0.66], [0.5, 0.55], [0.5, 0.22], [0.42, 0.14], [-0.42, 0.13]], cab: [[-0.2, 0.6], [-0.06, 0.92], [0.04, 1], [0.18, 0.97], [0.4, 0.66]] },
  1: { low: [[-0.5, 0.24], [-0.5, 0.48], [-0.47, 0.55], [-0.27, 0.6], [0.46, 0.64], [0.5, 0.58], [0.5, 0.26], [0.42, 0.18], [-0.42, 0.18]], cab: [[-0.28, 0.58], [-0.16, 0.93], [-0.1, 0.99], [0.36, 1], [0.45, 0.94], [0.48, 0.62]] },
  2: { low: [[-0.5, 0.2], [-0.5, 0.4], [-0.46, 0.5], [-0.3, 0.58], [0.46, 0.64], [0.5, 0.56], [0.5, 0.22], [0.42, 0.14], [-0.42, 0.14]], cab: [[-0.31, 0.56], [-0.13, 0.94], [-0.05, 1], [0.32, 0.98], [0.42, 0.9], [0.47, 0.62]] },
};

function extrude(pts: P2[], len: number, h: number, w: number, taper: number, wheel?: { z: number; r: number; y: number }): T.BufferGeometry {
  const s = new T.Shape(pts.map(([x, y]) => new T.Vector2(x * len, y * h)));
  if (wheel) for (const z of [-wheel.z, wheel.z]) { const c = new T.Path(); c.absarc(z, wheel.y, wheel.r, 0, Math.PI * 2, false); s.holes.push(c); }
  const b = 0.07, g = new T.ExtrudeGeometry(s, { depth: w - 2 * b, bevelEnabled: true, bevelSize: 0.045, bevelThickness: b, bevelSegments: 3, curveSegments: 14 });
  g.translate(0, 0, -(w - 2 * b) / 2);
  const p = g.getAttribute('position'), y0 = pts[0][1] * h, y1 = h;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), f = 1 - taper * Math.max(0, (y - y0) / (y1 - y0)) - 0.09 * Math.pow(Math.abs(x) / (len / 2), 4);
    p.setXYZ(i, -z * f, y, x);              // longueur sur Z (avant = -Z), largeur sur X
  }
  g.computeVertexNormals(); return g;
}

export interface CarModel { root: T.Group; body: T.Group; wheels: T.Object3D[]; brakes: T.MeshStandardMaterial; head: T.MeshStandardMaterial; blinkL: T.MeshStandardMaterial; blinkR: T.MeshStandardMaterial; cockpit: T.Group; steering: T.Object3D; shell: T.Object3D[]; needle: T.Object3D }

const glassMat = new T.MeshPhysicalMaterial({ color: 0x0a1014, roughness: 0.05, metalness: 0, clearcoat: 1, envMapIntensity: 2.2 });
const dark = new T.MeshStandardMaterial({ color: 0x0c0d0f, roughness: 0.75 });
const rubber = new T.MeshStandardMaterial({ color: 0x0b0b0c, roughness: 0.92 });
const alloy = new T.MeshStandardMaterial({ color: 0xa9adb2, roughness: 0.28, metalness: 0.95 });

function wheelGeo(r: number): { tyre: T.BufferGeometry; rim: T.BufferGeometry } {
  const w = 0.215, tyre = new T.LatheGeometry([[r * 0.66, -w / 2], [r * 0.95, -w / 2], [r, -w * 0.36], [r, w * 0.36], [r * 0.95, w / 2], [r * 0.66, w / 2]].map(([a, b]) => new T.Vector2(a, b)), 28).rotateZ(Math.PI / 2);
  const parts: T.BufferGeometry[] = [new T.CylinderGeometry(r * 0.67, r * 0.67, w * 0.9, 24, 1, true).rotateZ(Math.PI / 2), new T.CylinderGeometry(r * 0.17, r * 0.17, w * 0.8, 12).rotateZ(Math.PI / 2)];
  for (let i = 0; i < 10; i++) parts.push(new T.BoxGeometry(0.025, r * 0.56, 0.035).translate(0, r * 0.38, 0).rotateX(i * Math.PI / 5).translate(w * 0.36 * 1, 0, 0), new T.BoxGeometry(0.025, r * 0.56, 0.035).translate(0, r * 0.38, 0).rotateX(i * Math.PI / 5).translate(-w * 0.36, 0, 0));
  return { tyre, rim: mergeGeometries(parts.map((g) => (g.index ? g.toNonIndexed() : g)))! };
}

export function carModel(kind: number, S: Spec, color: number, cockpit: boolean): CarModel {
  const root = new T.Group(), body = new T.Group(), B = BODY[kind] ?? BODY[2];
  const paint = new T.MeshPhysicalMaterial({ color, roughness: 0.42, metalness: 0.15, clearcoat: 0.7, clearcoatRoughness: 0.12, envMapIntensity: 1.1 });
  const y0 = -S.cgH, mk = (g: T.BufferGeometry, m: T.Material, cast = true) => { const o = new T.Mesh(g, m); o.castShadow = cast; o.position.y = y0; body.add(o); return o; };
  const low = mk(extrude(B.low, S.len, S.height, S.width, 0.05, { z: S.wheelbase / 2, r: S.radius * 1.14, y: S.radius }), paint);
  const cab = mk(extrude(B.cab, S.len, S.height, S.width * 0.93, 0.26), glassMat);
  // pavillon peint et montants
  const top = B.cab.filter((p) => p[1] > 0.9), roof = mk(extrude([...top.map(([x, y]) => [x, y + 0.012] as P2), ...top.slice().reverse().map(([x, y]) => [x, y - 0.03] as P2)], S.len, S.height, S.width * 0.92, 0.27), paint);
  mk(new T.BoxGeometry(S.width * 0.8, 0.12, S.len * 0.9).translate(0, S.height * 0.17, 0), dark, false);
  const lamp = (c: number, e: number) => new T.MeshStandardMaterial({ color: c, emissive: e, emissiveIntensity: 0, roughness: 0.25 });
  const head = lamp(0xe8eef2, 0xfff1d8), brakes = lamp(0x5a0808, 0xff1a10), blinkL = lamp(0x6a3a08, 0xff8a10), blinkR = lamp(0x6a3a08, 0xff8a10);
  const hy = S.height * (kind === 0 ? 0.42 : 0.46), hx = S.width * 0.355, hz = S.len / 2;
  for (const s of [-1, 1]) {
    mk(new T.BoxGeometry(S.width * 0.2, 0.1, 0.12).translate(s * hx, hy, -hz + 0.01), head, false);
    mk(new T.BoxGeometry(S.width * 0.23, 0.11, 0.1).translate(s * hx, hy + S.height * 0.1, hz + 0.02), brakes, false);
    mk(new T.BoxGeometry(0.09, 0.09, 0.08).translate(s * S.width * 0.485 * 0.97, hy - 0.02, -hz + 0.13), s < 0 ? blinkL : blinkR, false);
    mk(new T.BoxGeometry(0.09, 0.08, 0.06).translate(s * S.width * 0.21, hy + S.height * 0.1, hz + 0.02), s < 0 ? blinkL : blinkR, false);
    mk(new T.BoxGeometry(0.17, 0.11, 0.09).translate(s * (S.width / 2 + 0.05), S.height * 0.69, -S.len * 0.17), paint);
  }
  mk(new T.BoxGeometry(S.width * 0.6, 0.13, 0.06).translate(0, S.height * 0.3, -hz - 0.03), dark, false); mk(new T.BoxGeometry(S.width * 0.74, 0.16, 0.07).translate(0, S.height * 0.19, hz + 0.02), dark, false); mk(new T.BoxGeometry(S.width * 0.7, 0.07, 0.07).translate(0, S.height * 0.17, -hz - 0.02), dark, false);
  for (const s of [-1, 1]) mk(new T.CylinderGeometry(0.035, 0.035, 0.1, 10).rotateX(Math.PI / 2).translate(s * S.width * 0.27, S.height * 0.165, hz + 0.05), alloy, false);
  const plate = new T.MeshStandardMaterial({ color: 0xf2c418, roughness: 0.5 });      // plaques jaunes luxembourgeoises
  mk(new T.BoxGeometry(0.52, 0.11, 0.02).translate(0, S.height * 0.24, -hz - 0.07), plate, false); mk(new T.BoxGeometry(0.52, 0.11, 0.02).translate(0, S.height * 0.32, hz + 0.06), plate, false);
  // poste de conduite
  const C = new T.Group(); C.position.y = y0; const steering = new T.Group(), needle = new T.Group();
  if (cockpit) {
    const add = (g: T.BufferGeometry, m: T.Material) => C.add(new T.Mesh(g, m));
    const trim = new T.MeshStandardMaterial({ color: 0x17181b, roughness: 0.85 }), W = S.width, H = S.height, zF = -S.len * 0.18;
    add(new T.BoxGeometry(W * 0.9, 0.22, 0.42).translate(0, H * 0.6, zF - 0.06), trim); add(new T.BoxGeometry(W * 0.88, 0.05, 0.5).translate(0, H * 0.645, zF - 0.25), dark);
    add(new T.BoxGeometry(0.3, 0.17, 0.02).rotateX(-0.25).translate(0.02, H * 0.655, zF + 0.17), new T.MeshStandardMaterial({ color: 0x05080a, emissive: 0x0b3550, emissiveIntensity: 0.6, roughness: 0.2 }));
    for (const s of [-1, 1]) { add(new T.BoxGeometry(0.06, 0.5, 1.7).translate(s * W * 0.44, H * 0.43, 0.25), trim); add(new T.BoxGeometry(0.05, 0.62, 0.07).rotateX(0.62).translate(s * W * 0.405, H * 0.83, zF + 0.02), trim); }
    add(new T.BoxGeometry(W * 0.74, 0.05, 0.12).translate(0, H * 0.965, zF + 0.36), trim); add(new T.BoxGeometry(0.26, 0.075, 0.03).translate(0.02, H * 0.9, zF + 0.34), new T.MeshStandardMaterial({ color: 0x33404a, roughness: 0.05, metalness: 1 }));
    add(new T.BoxGeometry(W * 0.92, H * 0.42, 0.06).translate(0, H * 0.38, zF + 0.02), trim); add(new T.BoxGeometry(W * 0.94, 0.05, 2.1).translate(0, H * 0.16, 0.4), dark); add(new T.BoxGeometry(0.24, 0.26, 1.1).translate(0, H * 0.33, zF + 0.75), trim);
    steering.position.set(-W * 0.21, H * 0.6, zF + 0.36); steering.rotation.order = 'XYZ'; steering.rotation.x = -0.42;
    const wheel = new T.Group(); wheel.add(new T.Mesh(new T.TorusGeometry(0.175, 0.016, 10, 30), dark), new T.Mesh(new T.BoxGeometry(0.32, 0.035, 0.02), trim), new T.Mesh(new T.BoxGeometry(0.035, 0.17, 0.02).translate(0, -0.085, 0), trim), new T.Mesh(new T.CylinderGeometry(0.05, 0.05, 0.03, 16).rotateX(Math.PI / 2), trim));
    steering.add(wheel); C.add(steering); steering.userData.w = wheel;
    const dial = new T.Mesh(new T.CircleGeometry(0.075, 24), new T.MeshStandardMaterial({ color: 0x050608, emissive: 0x20262c, roughness: 0.4 })); dial.position.set(-W * 0.21, H * 0.665, zF + 0.17); dial.rotation.x = -0.25; needle.add(new T.Mesh(new T.BoxGeometry(0.005, 0.06, 0.002).translate(0, 0.03, 0.004), new T.MeshBasicMaterial({ color: 0xff5522 }))); dial.add(needle); C.add(dial);
    C.visible = false; body.add(C);
  }
  root.add(body);
  const wg = wheelGeo(S.radius), wheels: T.Object3D[] = [];
  for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const o = new T.Group(), spin = new T.Group(); const t = new T.Mesh(wg.tyre, rubber); t.castShadow = true; spin.add(t, new T.Mesh(wg.rim, alloy)); o.add(spin); o.userData.spin = spin;
    o.position.set(x * S.track / 2, S.radius - S.cgH, z * S.wheelbase / 2); root.add(o); wheels.push(o);
  }
  return { root, body, wheels, brakes, head, blinkL, blinkR, cockpit: C, steering, shell: [low, cab, roof], needle };
}

export function syncCar(m: CarModel, v: Vehicle, OE: number, ON: number, p: [number, number, number], q: [number, number, number, number]): void {
  m.root.position.set(p[0] - OE, p[1], p[2] + ON); m.root.quaternion.set(q[0], q[1], q[2], q[3]);
  const S = v.spec;
  v.wheels.forEach((w, i) => {
    const o = m.wheels[i], top = REST + S.radius - S.cgH - SAG;
    o.position.set(w.sx, top - (REST + S.radius - Math.min(0.24, w.comp)) + S.radius, w.sz); o.rotation.y = -w.steer; (o.userData.spin as T.Object3D).rotation.x = -w.angle;
  });
  const st = m.steering.userData.w as T.Object3D | undefined; if (st) st.rotation.z = -v.steer * 9;
  m.needle.rotation.z = 2.2 - Math.min(1, Math.abs(v.speed) * 3.6 / 240) * 4.4;
}
