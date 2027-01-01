// Dynamique du véhicule : corps rigide à 6 degrés de liberté, quatre roues suspendues par rayon,
// pneus à courbe de glissement et ellipse d'adhérence, moteur électrique à rapport unique et récupération.
// Repère : X = est, Y = altitude, Z = -nord. Positions en double précision (LUREF absolu).
import { newContact, type Contact, type Phys } from './phys.ts';

export type V3 = [number, number, number];
export interface Input { throttle: number; brake: number; steer: number; handbrake: boolean; reverse: boolean }
export interface Spec {
  name: string; mass: number; wheelbase: number; track: number; cgH: number; len: number; width: number; height: number; radius: number;
  torque: [number, number][]; gears: number[]; final: number; redline: number; cd: number; brake: number; driveFront: number; mu: number; steerMax: number;
  /** Freinage par récupération au lever de pied (N). */
  regen: number; /** Puissance maximale (kW). */ kw: number;
  /** Voitures thermiques : régime tenu au décollage, durée d'un passage de rapport (s), vitesse maximale (m/s), appui (m², coefficient × surface), part de l'adhérence utilisable en long, surcroît d'adhérence arrière (moteur en position centrale ou arrière, pneus plus larges). */
  launch?: number; shift?: number; vmax?: number; lift?: number; trac?: number; rear?: number;
}
/** MINI John Cooper Works Aceman, préparée pour le jeu : 285 kW et 470 N·m sur les quatre roues (de série : 190 kW, 350 N·m, traction avant). Rapport de réduction, masse en charge et Cx estimés. */
export const CAR: Spec = { name: 'MINI John Cooper Works Aceman', mass: 1820, wheelbase: 2.606, track: 1.54, cgH: 0.5, len: 4.079, width: 1.754, height: 1.514, radius: 0.331, torque: [[0, 470], [5800, 470], [6500, 419], [7500, 363], [8500, 320], [10000, 272], [12000, 227], [14000, 194], [15600, 174], [16000, 0]], gears: [8.9], final: 1, redline: 15600, kw: 285, cd: 0.31, brake: 23500, driveFront: 0.5, mu: 1.18, steerMax: 0.62, regen: 2900 };

export interface Wheel { sx: number; sz: number; comp: number; vcomp: number; load: number; spin: number; angle: number; steer: number; ground: boolean; slip: number; surf: number; c: Contact; lat: number }
export const DT = 1 / 120;
export const REST = 0.32, SAG = 0.105;                    // débattement au repos, écrasement statique (m)

/** Adhérence relative selon la surface : 1 bitume, 2 pavé, 3 trottoir, 4 herbe, 5 sous-bois, 6 eau. */
const GRIP = [0.95, 1, 0.9, 0.95, 0.6, 0.55, 0.35];
function grip(c: Contact, wet: number): number { return (GRIP[c.s] ?? 0.9) * (1 - 0.3 * wet); }

export interface Impact { x: number; y: number; z: number; nx: number; nz: number; v: number; r: number }
export interface Degats { av: number; ar: number; g: number; d: number; moteur: number; tire: number }

export class Vehicle {
  readonly spec: Spec;
  readonly world: Phys;
  p: V3 = [0, 0, 0]; v: V3 = [0, 0, 0];
  q: [number, number, number, number] = [0, 0, 0, 1];     // x, y, z, w
  w: V3 = [0, 0, 0];                                      // vitesse angulaire, repère monde
  wheels: Wheel[];
  gear = 1; rpm = 900; steer = 0; shift = 0; wet = 0; throttle = 0; braking = false;
  power = 0;                                              // −1..1 : récupération ou puissance délivrée
  onRoad = false;
  crash = 0;                                              // impulsion du dernier choc, pour le son
  /** Chocs de la dernière image, dans le repère du véhicule : point (m, sol = 0), normale vers l'intérieur, vitesse (m/s), rayon de l'obstacle (0 : mur plat). Vidé par le rendu. */
  impacts: Impact[] = [];
  /** Dégâts de 0 (neuf) à 1 : avant, arrière, gauche, droite, moteur, et direction faussée (rad). */
  degats: Degats = { av: 0, ar: 0, g: 0, d: 0, moteur: 0, tire: 0 };
  lost = false;                                           // aucune donnée sous le véhicule
  readonly I: V3; private k: number; private rest = REST; private travel = 0.24;

  constructor(world: Phys, spec: Spec) {
    this.world = world; this.spec = spec;
    const m = spec.mass, a = spec.len, b = spec.width, c = spec.height * 0.7;
    this.I = [m * (a * a + c * c) / 12, m * (a * a + b * b) / 12 * 1.05, m * (b * b + c * c) / 12 * 1.5];
    this.k = m * 9.81 / 4 / SAG;
    const x = spec.track / 2, z = spec.wheelbase / 2;
    this.wheels = [[-x, -z], [x, -z], [-x, z], [x, z]].map(([sx, sz]) => ({ sx, sz, comp: 0, vcomp: 0, load: 0, spin: 0, angle: 0, steer: 0, ground: false, slip: 0, surf: 1, c: newContact(), lat: 0 }));
  }

  /** Rotation d'un vecteur du repère véhicule vers le monde. */
  rot(x: number, y: number, z: number): V3 {
    const [a, b, c, w] = this.q;
    const tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x);
    return [x + w * tx + b * tz - c * ty, y + w * ty + c * tx - a * tz, z + w * tz + a * ty - b * tx];
  }
  get speed(): number { const f = this.rot(0, 0, -1); return this.v[0] * f[0] + this.v[1] * f[1] + this.v[2] * f[2]; }
  get heading(): number { const f = this.rot(0, 0, -1); return Math.atan2(f[0], -f[2]); }   // 0 = nord, sens horaire

  repare(): void { this.degats = { av: 0, ar: 0, g: 0, d: 0, moteur: 0, tire: 0 }; this.impacts.length = 0; }
  /** Enregistre un choc au point monde (cx, cz), à la hauteur h ; (nx, nz) pointe vers la voiture. */
  impact(cx: number, h: number, cz: number, nx: number, nz: number, v: number, r = 0): void {
    if (v < 1.5) return; const S = this.spec, R = this.rot(1, 0, 0), B = this.rot(0, 0, 1), dx = cx - this.p[0], dz = cz - this.p[2], x = dx * R[0] + dz * R[2], z = dx * B[0] + dz * B[2], a = nx * R[0] + nz * R[2], b = nx * B[0] + nz * B[2], l = Math.hypot(a, b) || 1;
    if (this.impacts.length < 12) this.impacts.push({ x, y: h, z, nx: a / l, nz: b / l, v, r });
    const g = Math.min(1, (Math.max(0, v - 3) / 20) ** 1.25), D = this.degats, k = b / l, c = a / l; if (!g) return;
    if (k > 0.35) { D.av = Math.min(1, D.av + g * k); D.moteur = Math.min(1, D.moteur + Math.max(0, g - 0.12) * k); } else if (k < -0.35) D.ar = Math.min(1, D.ar - g * k);
    if (c > 0.35) D.g = Math.min(1, D.g + g * c); else if (c < -0.35) D.d = Math.min(1, D.d - g * c);
    if (Math.abs(Math.abs(z) - S.wheelbase / 2) < 0.9 && z < 0 || k > 0.35) D.tire = Math.max(-0.035, Math.min(0.035, D.tire + (x > 0 ? 1 : -1) * g * 0.03 * Math.min(1, Math.abs(x) * 2)));
  }

  place(E: number, N: number, z: number, heading: number): void {
    const c = newContact();
    const ok = this.world.contact(E, N, z - 0.45, c);
    this.p = [E, (ok ? c.z : z) + this.spec.cgH + 0.06, -N];
    this.v = [0, 0, 0]; this.w = [0, 0, 0];
    this.q = [0, Math.sin(-heading / 2), 0, Math.cos(-heading / 2)];
    // assiette alignée sur la pente
    const h = 1.2, f = [Math.sin(heading), Math.cos(heading)], c2 = newContact(), c3 = newContact();
    if (ok && this.world.contact(E + f[0] * h, N + f[1] * h, z, c2) && this.world.contact(E - f[0] * h, N - f[1] * h, z, c3)) {
      const pitch = Math.max(-0.4, Math.min(0.4, Math.atan2(c2.z - c3.z, 2 * h)));
      this.q = qmul(this.q, [Math.sin(pitch / 2), 0, 0, Math.cos(pitch / 2)]);
    }
    for (const w of this.wheels) { w.comp = 0.1; w.vcomp = 0; w.spin = 0; }
    this.gear = 1; this.steer = 0; this.lost = !ok;
  }

  step(inp: Input, dt = DT): void {
    const S = this.spec, m = S.mass, W = this.world;
    const R = this.rot(1, 0, 0), U = this.rot(0, 1, 0), B = this.rot(0, 0, 1);          // droite, haut, arrière
    const fx = -B[0], fy = -B[1], fz = -B[2];
    const v = this.v, w = this.w, p = this.p;
    const vf = v[0] * fx + v[1] * fy + v[2] * fz, sp = Math.hypot(v[0], v[1], v[2]);
    // direction progressive : braquage réduit avec la vitesse
    const lim = S.steerMax / (1 + (sp / 17) ** 1.7), tgt = Math.max(-1, Math.min(1, inp.steer)) * lim + this.degats.tire * Math.min(1, sp / 5);
    const rate = (Math.abs(tgt) < Math.abs(this.steer) ? 3.2 : 1.9) * dt;
    this.steer += Math.max(-rate, Math.min(rate, tgt - this.steer));
    // chaîne cinématique
    const ratio = inp.reverse ? -S.gears[0] * S.final : S.gears[this.gear - 1] * S.final;
    let ws = 0; for (const h of this.wheels) ws += h.spin * (h.sz < 0 ? S.driveFront : 1 - S.driveFront) / 2;
    const rpmR = Math.abs(ws * ratio) * 9.549, rpmW = Math.max(rpmR, S.launch ? 850 + (S.launch - 850) * inp.throttle : 0);
    this.rpm += (rpmW - this.rpm) * Math.min(1, dt * 14);
    if (this.shift > 0) this.shift -= dt;
    else if (!inp.reverse) {
      const up = S.redline * (0.55 + 0.4 * inp.throttle), dn = S.redline * (0.24 + 0.24 * inp.throttle);
      if (rpmW > up && this.gear < S.gears.length) { this.gear++; this.shift = S.shift ?? 0.22; } else if (this.gear > 1 && rpmW < dn && rpmW * S.gears[this.gear - 2] / S.gears[this.gear - 1] < up * 0.92) { this.gear--; this.shift = S.shift ?? 0.15; }
    }
    let tq = 0;
    for (let i = 1; i < S.torque.length; i++) {
      const [r0, t0] = S.torque[i - 1], [r1, t1] = S.torque[i];
      if (this.rpm <= r1 || i === S.torque.length - 1) { tq = t0 + (t1 - t0) * Math.max(0, Math.min(1.2, (this.rpm - r0) / (r1 - r0))); break; }
    }
    if (this.rpm > S.redline || (inp.reverse && (S.launch ? Math.abs(vf) > 9 : this.rpm > 2400))) tq = 0;
    if (S.vmax && vf > S.vmax - 0.3) tq *= Math.max(0, S.vmax + 0.7 - vf);
    const eng = (this.shift > 0 ? 0 : inp.throttle * Math.max(0, tq)) * ratio * 0.88 * (1 - 0.62 * this.degats.moteur);
    const engBrk = inp.throttle > 0.02 ? 0 : S.regen * S.radius * Math.min(1, Math.abs(vf) / 3);          // couple de récupération aux roues motrices
    this.power = inp.throttle > 0.02 ? Math.max(0, tq) * inp.throttle * this.rpm / 9549 / S.kw : S.launch ? 0 : -engBrk / S.radius * Math.abs(vf) / (S.kw * 1e3);
    this.throttle = inp.throttle; this.braking = inp.brake > 0.02 || (!S.launch && engBrk > 0 && Math.abs(vf) > 5);

    let Fx = 0, Fy = -9.81 * m, Fz = 0, Tx = 0, Ty = 0, Tz = 0;
    // résistance de l'air
    const dr = 0.5 * 1.2 * S.cd * 2.2 * sp;
    Fx -= dr * v[0]; Fy -= dr * v[1]; Fz -= dr * v[2];
    const add = (rx: number, ry: number, rz: number, x: number, y: number, z: number) => {
      Fx += x; Fy += y; Fz += z;
      Tx += ry * z - rz * y; Ty += rz * x - rx * z; Tz += rx * y - ry * x;
    };
    this.onRoad = false; this.lost = true;
    let ground = 0;
    const aero = 0.15 * (S.lift ?? 0) * sp * sp, trac = S.trac ?? 0.86;   // appui aérodynamique par roue (N)
    const top = this.rest + S.radius - S.cgH - SAG;            // point d'ancrage au-dessus du centre
    const comp0 = [0, 0, 0, 0];
    for (let i = 0; i < 4; i++) {
      const h = this.wheels[i];
      const rx = R[0] * h.sx + U[0] * top + B[0] * h.sz, ry = R[1] * h.sx + U[1] * top + B[1] * h.sz, rz = R[2] * h.sx + U[2] * top + B[2] * h.sz;
      const ax = p[0] + rx, ay = p[1] + ry, az = p[2] + rz;
      // rayon le long de l'axe de suspension, corrigé une fois pour la pente
      let L = this.rest + S.radius, dist = 1e9;
      const foot = ay - U[1] * L;
      if (W.contact(ax - U[0] * L, -(az - U[2] * L), foot + 0.1, h.c)) {
        this.lost = false;
        dist = (ay - h.c.z) / Math.max(0.3, U[1]);
      }
      const comp = Math.min(this.travel + 0.12, L - dist);
      h.ground = comp > 0; comp0[i] = Math.max(0, comp);
      h.vcomp = (comp0[i] - h.comp) / dt; h.comp = comp0[i];
      if (!h.ground) { h.load = 0; h.slip = 0; }
    }
    for (let i = 0; i < 4; i++) {
      const h = this.wheels[i], front = h.sz < 0;
      h.steer = front ? this.steer * (1 + 0.12 * Math.sign(this.steer) * (h.sx > 0 ? 1 : -1)) : 0;
      if (!h.ground) { h.spin += eng * dt * 0.02 * (front ? S.driveFront : 1 - S.driveFront); h.spin *= 1 - dt; h.angle += h.spin * dt; continue; }
      ground++;
      if (h.c.road) this.onRoad = true;
      const other = comp0[i ^ 1], damp = h.vcomp > 0 ? 3400 : 4600;
      let N = this.k * h.comp + damp * (m / 1400) * Math.max(-3, Math.min(3, h.vcomp)) + 16000 * (h.comp - other);
      if (h.comp > this.travel) N += (h.comp - this.travel) * 240000;       // butée
      N = Math.max(0, Math.min(N, m * 9.81 * 2.6));
      h.load = N;
      const rx = R[0] * h.sx + U[0] * top + B[0] * h.sz, rz = R[2] * h.sx + U[2] * top + B[2] * h.sz;
      const px = rx - U[0] * (this.rest + S.radius - h.comp), pz = rz - U[2] * (this.rest + S.radius - h.comp);
      const py = R[1] * h.sx + U[1] * top + B[1] * h.sz - U[1] * (this.rest + S.radius - h.comp);
      add(px, py, pz, U[0] * N * 0.35, U[1] * N * 0.35 + N * 0.65, U[2] * N * 0.35);
      // vitesse au contact, dans le plan de la roue
      const cx = v[0] + w[1] * pz - w[2] * py, cy = v[1] + w[2] * px - w[0] * pz, cz = v[2] + w[0] * py - w[1] * px;
      const cs = Math.cos(h.steer), sn = Math.sin(h.steer);
      const dx = fx * cs + R[0] * sn, dy = fy * cs + R[1] * sn, dz = fz * cs + R[2] * sn;     // direction de roulement
      const lx = R[0] * cs - fx * sn, ly = R[1] * cs - fy * sn, lz = R[2] * cs - fz * sn;
      const vl = cx * dx + cy * dy + cz * dz, vs = cx * lx + cy * ly + cz * lz;
      const mu = S.mu * grip(h.c, this.wet) * (1.12 - 0.12 * N / (m * 9.81 / 4));
      h.surf = mu;
      const drive = eng * (front ? S.driveFront : 1 - S.driveFront) / 2 / S.radius;
      let brk = inp.brake * S.brake * (front ? 0.31 : 0.19) + engBrk * (front ? S.driveFront : 1 - S.driveFront) / 2 / S.radius;
      if (inp.handbrake && !front) brk += 7000;
      brk += N * (h.c.road ? 0.012 : 0.05);                                 // résistance au roulement
      // freinage borné par la force qui immobilise la roue sur ce pas : arrêt net, sans oscillation
      const stop = Math.abs(vl) * m / 4 / dt * 0.8;
      let fl = drive - Math.sign(vl) * Math.min(brk, stop);
      const cap = mu * (N + aero) * (front ? 1 : S.rear ?? 1);
      if (S.trac && fl > cap * trac) fl = cap * trac;                       // antipatinage
      const sa = Math.atan2(vs, Math.max(1.2, Math.abs(vl)));
      const x = sa * 11;                                                    // courbe de Pacejka simplifiée
      let ft = -Math.sin(1.45 * Math.atan(x)) * cap;
      const hold = Math.abs(vs) * m / 4 / dt * 0.6;
      if (Math.abs(ft) > hold) ft = Math.sign(ft) * hold;
      if (inp.handbrake && !front && Math.abs(vl) > 2) ft *= 0.42;
      const tot = Math.hypot(fl, ft);
      let slip = tot > cap ? tot / cap - 1 : 0;
      if (tot > cap) {
        // l'ellipse d'adhérence privilégie le guidage (antiblocage et antipatinage légers)
        const fl2 = Math.max(-cap * 0.86, Math.min(cap * trac, fl));
        const rest = Math.sqrt(Math.max(0, cap * cap - fl2 * fl2));
        fl = fl2; ft = Math.max(-rest, Math.min(rest, ft));
      }
      h.slip = Math.min(1.5, slip + Math.max(0, Math.abs(sa) - 0.12) * 2 * Math.min(1, sp / 6)); h.lat = vs;
      const spinT = vl / S.radius * (inp.handbrake && !front ? 0.1 : 1) + (drive > cap ? Math.sign(drive) * Math.min(25, (Math.abs(drive) / cap - 1) * 22) : 0);
      h.spin += (spinT - h.spin) * Math.min(1, dt * 30); h.angle += h.spin * dt;
      add(px, py * 0.75, pz, dx * fl + lx * ft, dy * fl + ly * ft, dz * fl + lz * ft);
    }
    // amortissement angulaire, plus fort en l'air pour rester jouable
    const ad = ground ? 0.9 : 0.35;
    // intégration semi-implicite
    v[0] += Fx / m * dt; v[1] += Fy / m * dt; v[2] += Fz / m * dt;
    const lxT = Tx * R[0] + Ty * R[1] + Tz * R[2], lyT = Tx * U[0] + Ty * U[1] + Tz * U[2], lzT = Tx * B[0] + Ty * B[1] + Tz * B[2];
    const wa = lxT / this.I[0] * dt, wb = lyT / this.I[1] * dt, wc = lzT / this.I[2] * dt;
    for (let k = 0; k < 3; k++) w[k] = (w[k] + R[k] * wa + U[k] * wb + B[k] * wc) * (1 - ad * dt);
    // immobilisation à l'arrêt, frein serré ou point mort
    if (ground >= 3 && sp < 0.25 && inp.throttle < 0.02) { const s = 1 - Math.min(1, dt * 12); v[0] *= s; v[2] *= s; w[1] *= s; }
    p[0] += v[0] * dt; p[1] += v[1] * dt; p[2] += v[2] * dt;
    const o = Math.hypot(w[0], w[1], w[2]);
    if (o > 1e-7) {
      const s = Math.sin(o * dt / 2) / o;
      this.q = qmul([w[0] * s, w[1] * s, w[2] * s, Math.cos(o * dt / 2)], this.q);
      const l = Math.hypot(...this.q); for (let k = 0; k < 4; k++) this.q[k] /= l;
    }
    this.crash = 0;
    this.body();
    this.obstacles();
    if (this.lost) { v[0] = v[1] = v[2] = 0; w[0] = w[1] = w[2] = 0; }
  }

  private impulse(rx: number, ry: number, rz: number, nx: number, ny: number, nz: number, pen: number, mu: number, rest: number, r = 0): void {
    const v = this.v, w = this.w, im = 1 / this.spec.mass, ii = 1 / this.I[1];
    const vx = v[0] + w[1] * rz - w[2] * ry, vy = v[1] + w[2] * rx - w[0] * rz, vz = v[2] + w[0] * ry - w[1] * rx;
    const vn = vx * nx + vy * ny + vz * nz;
    if (pen > 0) { const c = Math.min(0.25, pen * 0.6); this.p[0] += nx * c; this.p[1] += ny * c; this.p[2] += nz * c; }
    if (vn >= 0) return;
    const ax = ry * nz - rz * ny, ay = rz * nx - rx * nz, az = rx * ny - ry * nx;
    const j = -(1 + rest) * vn / (im + (ax * ax + ay * ay + az * az) * ii);
    let tx = vx - vn * nx, ty = vy - vn * ny, tz = vz - vn * nz; const tl = Math.hypot(tx, ty, tz) || 1;
    const jt = Math.min(mu * j, tl / (im + ii * 1.5) * 0.5);
    tx /= -tl; ty /= -tl; tz /= -tl;
    const jx = nx * j + tx * jt, jy = ny * j + ty * jt, jz = nz * j + tz * jt;
    v[0] += jx * im; v[1] += jy * im; v[2] += jz * im;
    w[0] += (ry * jz - rz * jy) * ii; w[1] += (rz * jx - rx * jz) * ii; w[2] += (rx * jy - ry * jx) * ii;
    this.crash = Math.max(this.crash, -vn); if (ny === 0 && vn < -1.5) this.impact(this.p[0] + rx, 0.5, this.p[2] + rz, nx, nz, -vn, r);
  }

  /** Caisse contre le sol : huit coins. */
  private body(): void {
    const S = this.spec, c = this.tmp, upright = this.rot(0, 1, 0)[1] > 0.35;
    for (let i = 0; i < 8; i++) {
      const r = this.rot((i & 1 ? 0.5 : -0.5) * S.width * 0.94, (i & 2 ? S.height - S.cgH - 0.05 : 0.17 - S.cgH), (i & 4 ? 0.5 : -0.5) * S.len * 0.94);
      const x = this.p[0] + r[0], y = this.p[1] + r[1], z = this.p[2] + r[2];
      // niveau de référence sous la caisse : un toit ne doit pas s'appuyer sur le pont qu'il croise
      if (!this.world.contact(x, -z, upright ? Math.min(y, this.p[1] - S.cgH + 0.5) : y, c)) continue;
      const pen = c.z - y;
      if (pen > 0) this.impulse(r[0], r[1], r[2], 0, 1, 0, pen, 0.45, 0.05);
    }
  }
  private tmp = newContact();

  /** Façades, murets et parapets : trois disques le long de la caisse contre des segments. */
  private obstacles(): void {
    const S = this.spec, rad = S.width / 2 - 0.02, y = this.p[1] - S.cgH;
    for (const k of [-1, 0, 1]) {
      const o = this.rot(0, 0, k * (S.len / 2 - rad)), x = this.p[0] + o[0], z = this.p[2] + o[2];
      this.world.walls(x, -z, rad, y, (nx, nz, pen, cx, cz, r = 0) => this.impulse(cx - this.p[0], 0, cz - this.p[2], nx, 0, nz, pen, 0.3, 0.15, r));
    }
  }

  /** Choc contre un cylindre vertical (arbre, poteau, autre véhicule). */
  hitCylinder(E: number, N: number, rad: number, vE = 0, vN = 0): boolean {
    const S = this.spec, dx = E - this.p[0], dz = -N - this.p[2], R = this.rot(1, 0, 0), B = this.rot(0, 0, 1);
    const a = dx * R[0] + dz * R[2], b = dx * B[0] + dz * B[2];
    const ca = Math.max(-S.width / 2, Math.min(S.width / 2, a)), cb = Math.max(-S.len / 2, Math.min(S.len / 2, b));
    let nx = ca - a, nz = cb - b; const d = Math.hypot(nx, nz);
    if (d >= rad || (d === 0 && Math.abs(a) > S.width)) return false;
    if (d === 0) { nx = a > 0 ? -1 : 1; nz = 0; } else { nx /= d; nz /= d; }
    const wx = R[0] * nx + B[0] * nz, wz = R[2] * nx + B[2] * nz, l = Math.hypot(wx, wz) || 1;
    this.v[0] -= vE; this.v[2] += vN;
    this.impulse(R[0] * ca + B[0] * cb, 0, R[2] * ca + B[2] * cb, wx / l, 0, wz / l, rad - d, 0.3, 0.1, rad);
    this.v[0] += vE; this.v[2] -= vN;
    return true;
  }
}

function qmul(a: number[], b: number[]): [number, number, number, number] {
  return [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
}
