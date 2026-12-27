// Pilote automatique : suit une polyligne avec la vraie physique. Sert aux tests nationaux et à la démo.
import type { Input, Vehicle } from './vehicle.ts';

export interface Path { x: Float64Array; y: Float64Array; z: Float64Array; s: Float64Array; vmax: Float64Array; n: number }

export function makePath(pts: number[][], limit: (k: number) => number): Path {
  const n = pts.length, P: Path = { x: new Float64Array(n), y: new Float64Array(n), z: new Float64Array(n), s: new Float64Array(n), vmax: new Float64Array(n), n };
  for (let i = 0; i < n; i++) {
    P.x[i] = pts[i][0]; P.y[i] = pts[i][1]; P.z[i] = pts[i][2];
    if (i) P.s[i] = P.s[i - 1] + Math.hypot(P.x[i] - P.x[i - 1], P.y[i] - P.y[i - 1]);
  }
  for (let i = 0; i < n; i++) {
    // rayon local estimé sur ~14 m
    let a = i, b = i;
    while (a > 0 && P.s[i] - P.s[a] < 7) a--;
    while (b < n - 1 && P.s[b] - P.s[i] < 7) b++;
    let v = limit(i);
    if (a < i && b > i) {
      const h1 = Math.atan2(P.y[i] - P.y[a], P.x[i] - P.x[a]), h2 = Math.atan2(P.y[b] - P.y[i], P.x[b] - P.x[i]);
      let d = Math.abs(h2 - h1); if (d > Math.PI) d = 2 * Math.PI - d;
      // angle franc entre deux longs segments : le virage tient en 14 m, pas sur toute leur longueur
      const R = Math.max(3, Math.min(P.s[b] - P.s[a], d > 0.6 ? 14 : 60) / 2 / Math.max(d, 1e-3));
      v = Math.min(v, Math.max(2.6, Math.sqrt(2.6 * R)));
      // cassure de pente : limite l'envol
      const g1 = (P.z[i] - P.z[a]) / Math.max(1, P.s[i] - P.s[a]), g2 = (P.z[b] - P.z[i]) / Math.max(1, P.s[b] - P.s[i]);
      const dg = Math.abs(g2 - g1); if (dg > 0.03) v = Math.min(v, Math.max(3.5, Math.sqrt(5 * 7 / dg)));
    }
    P.vmax[i] = v;
  }
  for (let i = n - 2; i >= 0; i--) P.vmax[i] = Math.min(P.vmax[i], Math.sqrt(P.vmax[i + 1] ** 2 + 2 * 3 * (P.s[i + 1] - P.s[i])));
  return P;
}

export class Bot {
  readonly P: Path; readonly car: Vehicle;
  seg = 0; s = 0; err = 0; zr = 0; done = false; turns = 0; private rev = 0; private rs = 0; private cool = 0;
  readonly inp: Input = { throttle: 0, brake: 0, steer: 0, handbrake: false, reverse: false };
  constructor(car: Vehicle, P: Path) { this.car = car; this.P = P; }

  update(): Input {
    const P = this.P, E = this.car.p[0], N = -this.car.p[2], I = this.inp;
    let best = 1e18, bs = this.seg, bt = 0;
    for (let i = this.seg; i < Math.min(P.n - 1, this.seg + 12); i++) {
      if (P.s[i] - this.s > 25) break;
      const dx = P.x[i + 1] - P.x[i], dy = P.y[i + 1] - P.y[i], t = Math.max(0, Math.min(1, ((E - P.x[i]) * dx + (N - P.y[i]) * dy) / (dx * dx + dy * dy || 1)));
      const d = (E - P.x[i] - t * dx) ** 2 + (N - P.y[i] - t * dy) ** 2;
      if (d < best) { best = d; bs = i; bt = t; }
    }
    this.seg = bs; this.s = P.s[bs] + bt * (P.s[bs + 1] - P.s[bs]); this.err = Math.sqrt(best);
    this.zr = P.z[bs] + bt * (P.z[bs + 1] - P.z[bs]);
    const sp = this.car.speed, look = this.s + 2.2 + Math.abs(sp) * 0.36;
    let k = bs; while (k < P.n - 2 && P.s[k + 1] < look) k++;
    const u = Math.min(1.5, (look - P.s[k]) / (P.s[k + 1] - P.s[k] || 1));
    const tx = P.x[k] + u * (P.x[k + 1] - P.x[k]), ty = P.y[k] + u * (P.y[k + 1] - P.y[k]);
    let a = Math.atan2(tx - E, ty - N) - this.car.heading; while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI;
    const D = Math.max(2, Math.hypot(tx - E, ty - N)), L = this.car.spec.wheelbase;
    const lim = this.car.spec.steerMax / (1 + (Math.abs(sp) / 17) ** 1.7);
    I.steer = Math.max(-1, Math.min(1, Math.atan(2 * L * Math.sin(a) / D) * 1.15 / lim));
    const nx = Math.min(P.n - 1, bs + 1), v = Math.min(P.vmax[bs], Math.sqrt(P.vmax[nx] ** 2 + 5 * Math.max(0, P.s[nx] - this.s - 1.5))), e = v - sp;
    I.reverse = false;
    // épingle plus serrée que le rayon de braquage : manœuvre en marche arrière, comme un conducteur
    if (this.cool > 0) this.cool--;
    if (!this.rev && !this.cool && Math.abs(a) > 0.85 && Math.abs(sp) < 4.2 && this.turns < 60) { this.rev = 1; this.rs = 0; this.turns++; }
    if (this.rev) {
      this.rs++; I.steer = a > 0 ? -1 : 1;
      if (sp > 0.25) { I.throttle = 0; I.brake = 1; return I; }
      I.brake = 0; I.reverse = true; I.throttle = sp < -2.2 ? 0 : 0.5;
      if (Math.abs(a) < 0.3 || this.rs > 330) { this.rev = 0; this.cool = 150; I.throttle = 0; }
      return I;
    }
    if (sp < -0.2) { I.throttle = 0; I.brake = 1; return I; }
    I.throttle = Math.max(0, Math.min(1, e * 0.5 + 0.12)); I.brake = e < -0.6 ? Math.min(1, -e * 0.22) : 0;
    if (I.brake) I.throttle = 0;
    this.done = this.s > P.s[P.n - 1] - 2.5;
    return I;
  }
}
