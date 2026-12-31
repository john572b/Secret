// Voitures de prestige : cotes et performances annoncées par les constructeurs ou la presse, traduites en fiches de conduite.
// Le nom sert à reconnaître le modèle ; le jeu n'est lié à aucune marque et ne reproduit aucun logo.
import { CAR, type Spec } from './vehicle.ts';

export interface Auto {
  id: string; /** Marque et modèle. */ brand: string; model: string; spec: Spec;
  /** Annoncés : puissance (ch), 0 à 100 km/h (s), vitesse maximale (km/h). */ ch: number; t100: number; top: number;
  /** Cylindres, 0 pour l'électrique. */ cyl: number; /** Rayons des roues avant et arrière (m). */ rf: number; rr: number; /** Voies avant et arrière (m). */ tf: number; tr: number;
  /** Œil du conducteur : à gauche du centre, devant le milieu de l'empattement, au-dessus du sol. */ eye: [number, number, number]; /** Capot : devant le milieu, hauteur. */ hood: [number, number];
  /** Fréquence dans la rue ; 0,1 à 0,3 : rare. */ w: number; /** Teintes de série plausibles. */ paints: string[]; /** Phares : distance au centre, hauteur. */ lamp: [number, number];
}
type R = [string, string, string, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number, [number, number, number], number, string];
// id, marque, modèle, ch, N·m, 0–100, max, masse à vide, rapports, régime maxi, régime de puissance, cylindres, part avant, empattement, longueur, largeur, hauteur, rayon av, ar, voie av, ar, CxA, appui, adhérence, œil, fréquence, teintes
const T: R[] = [
  ['turbo', 'Porsche', '911 Turbo S', 650, 800, 2.7, 330, 1640, 8, 7200, 6500, 6, .38, 2.45, 4.535, 1.90, 1.303, .35, .37, 1.58, 1.60, .69, .35, 1.32, [0.36, -0.195, 1.1], 1, '#cdced0 #1b1d20 #7d8388 #0f2a52 #c9ccce'],
  ['gt3rs', 'Porsche', '911 GT3 RS', 525, 465, 3.2, 296, 1450, 7, 9000, 8500, 6, 0, 2.457, 4.572, 1.90, 1.322, .35, .367, 1.63, 1.58, .86, 2.4, 1.42, [0.36, -0.195, 1.1], .6, '#cdced0 #9fc21c #e2531a #2f7fc4 #17191c'],
  ['revuelto', 'Lamborghini', 'Revuelto', 1015, 1062, 2.5, 350, 1772, 8, 9500, 9250, 12, .36, 2.779, 4.947, 2.033, 1.16, .35, .365, 1.72, 1.70, .75, .7, 1.38, [0.38, 0.21, 0.955], .35, '#e0640c #d6b90c #1a1c1f #3c7d2c #cdced0'],
  ['f296', 'Ferrari', '296 GTB', 830, 740, 2.9, 330, 1540, 8, 8500, 8000, 6, 0, 2.60, 4.565, 1.958, 1.187, .345, .357, 1.665, 1.632, .68, .7, 1.40, [0.37, 0.16, 0.985], .7, '#b3060c #b3060c #d9b40a #cdced0 #14161a'],
  ['urus', 'Lamborghini', 'Urus Performante', 666, 850, 3.3, 306, 2150, 8, 6800, 6000, 8, .42, 3.006, 5.137, 2.026, 1.618, .39, .39, 1.70, 1.69, .87, .2, 1.18, [0.4, -0.117, 1.33], 1, '#cfb00c #17191c #7a7f84 #cdced0 #d85f0f'],
  ['g63', 'Mercedes-AMG', 'G 63', 585, 850, 4.4, 220, 2565, 9, 6800, 6000, 8, .42, 2.89, 4.873, 1.984, 1.966, .405, .405, 1.64, 1.64, 1.55, 0, 1.0, [0.4, 0.085, 1.62], 1.1, '#141518 #141518 #cdced0 #4c5257 #3a4433'],
  ['amggt', 'Mercedes-AMG', 'GT 63', 585, 800, 3.2, 315, 1895, 9, 7000, 6000, 8, .36, 2.70, 4.728, 1.984, 1.354, .352, .359, 1.68, 1.67, .72, .25, 1.24, [0.38, -0.37, 1.09], .8, '#2a2d31 #1a3f8a #c6c9cc #d0b515 #9d1015'],
  ['s63', 'Mercedes-AMG', 'S 63 E Performance', 802, 1430, 3.3, 290, 2595, 9, 6700, 5800, 8, .42, 3.216, 5.336, 1.921, 1.515, .37, .37, 1.65, 1.64, .62, .1, 1.18, [0.38, -0.012, 1.25], .8, '#0f1012 #0f1012 #2c3036 #c9cccf #cdced0'],
  ['rs6', 'Audi', 'RS 6 Avant performance', 630, 850, 3.4, 305, 2090, 8, 6800, 6200, 8, .42, 2.929, 4.995, 1.951, 1.46, .365, .365, 1.67, 1.67, .82, .1, 1.20, [0.37, -0.056, 1.19], 1.2, '#74797d #15171a #1d4f9b #cdced0 #3f4a3a'],
  ['rsq8', 'Audi', 'RS Q8 performance', 640, 850, 3.6, 305, 2275, 8, 6800, 6000, 8, .42, 2.998, 5.022, 2.007, 1.694, .398, .398, 1.70, 1.70, .93, .1, 1.14, [0.39, -0.101, 1.38], 1, '#1a3a78 #17191c #8a8f94 #cdced0 #5b1116'],
  ['m5', 'BMW', 'M5', 727, 1000, 3.5, 305, 2435, 8, 7200, 5600, 8, .38, 3.006, 5.096, 1.97, 1.51, .368, .37, 1.67, 1.68, .72, .15, 1.20, [0.38, -0.077, 1.24], 1.1, '#5a1013 #16181b #1c3e7e #cdced0 #6f757a'],
  ['m4', 'BMW', 'M4 Competition xDrive', 530, 650, 3.5, 290, 1775, 8, 7200, 6250, 6, .32, 2.857, 4.801, 1.887, 1.394, .342, .351, 1.61, 1.60, .74, .2, 1.24, [0.37, -0.151, 1.14], 1.1, '#1b55b0 #cfb511 #26292d #cdced0 #2f6b41'],
  ['p1', 'McLaren', 'P1', 916, 900, 2.8, 350, 1470, 7, 8250, 7500, 8, 0, 2.67, 4.588, 1.946, 1.188, .345, .365, 1.66, 1.60, .70, 1.8, 1.50, [0.33, 0.235, 0.985], .12, '#d9a406 #dd5a0b #1b1d20 #b9bcc0'],
  ['valk', 'Aston Martin', 'Valkyrie', 1155, 900, 2.5, 355, 1270, 7, 11000, 10500, 12, 0, 2.77, 4.50, 1.95, 1.06, .34, .36, 1.63, 1.60, .85, 3.6, 1.62, [0.27, 0.265, 0.885], .08, '#0d4a42 #14463f #c8cbce #8f1015'],
  ['chiron', 'Bugatti', 'Chiron Super Sport', 1600, 1600, 2.4, 440, 1995, 7, 7100, 7050, 16, .42, 2.711, 4.73, 2.038, 1.212, .349, .369, 1.73, 1.66, .74, .5, 1.42, [0.36, 0.095, 0.985], .12, '#1f5fa8 #0e1a30 #17191c #d2d4d6'],
  ['jesko', 'Koenigsegg', 'Jesko', 1600, 1500, 2.5, 350, 1420, 9, 8500, 7800, 8, 0, 2.70, 4.61, 2.03, 1.21, .345, .365, 1.72, 1.68, .82, 3.0, 1.62, [0.33, 0.25, 0.985], .08, '#d9660b #cdced0 #1a1c1f #6fa01f'],
];
/** Part d'adhérence au démarrage, réglée pour retrouver le 0 à 100 km/h annoncé (outil : test/autos.test.ts). */
const TRAC: Record<string, number> = { turbo: .866, gt3rs: .805, revuelto: .858, f296: .876, urus: .863, g63: .721, amggt: .778, s63: .768, rs6: .745, rsq8: .755, m5: .709, m4: .747, p1: .840, valk: .849, chiron: .874, jesko: .853 };
function fiche(r: R): Auto {
  const [id, brand, model, ch, nm, t100, top, m0, ng, red, rp, cyl, df, wb, len, width, height, rf, rr, tf, tr, cxa, lift, mu, eye, w, tint] = r, kw = ch * .7355, vmax = top / 3.6, R0 = (rf + rr) / 2;
  // rapports : vitesse maximale à 94 % du régime maxi sur le dernier, première courte, raison décroissante
  const w1 = .94 * red / 9.549, last = w1 * R0 / vmax, v1 = Math.max(15, Math.min(27, 9 + vmax * .17)), first = w1 * R0 / v1, gears = Array.from({ length: ng }, (_, i) => { const u = i / (ng - 1); return first * (last / first) ** (u ** .86); });
  // couple : plateau jusqu'au régime où il rejoint la puissance maximale, puis puissance tenue
  const rk = Math.min(rp * .985, kw * 9549 / nm), torque: [number, number][] = [[0, nm * .8], [rk * .45, nm], [rk, nm]]; for (const x of [.4, .75, 1]) torque.push([rk + (red - rk) * x, kw * 9549 / (rk + (red - rk) * x) * (x === 1 ? .95 : 1)]); torque.push([red * 1.02, 0]);
  const mass = m0 + 75, low = height < 1.4 ? .43 : height < 1.6 ? .5 : height < 1.8 ? .6 : .72;
  return { id, brand, model, ch, t100, top, cyl, rf, rr, tf, tr, eye, hood: [wb / 2 - .35, height < 1.25 ? .92 : height * .74], w, paints: tint.split(' '), lamp: [len / 2 - .25, height * .46],
    spec: { name: `${brand} ${model}`, mass, wheelbase: wb, track: (tf + tr) / 2, cgH: low, len, width: Math.min(width, 1.99), height, radius: R0, torque, gears, final: 1, redline: red, kw, cd: cxa / 2.2, brake: mass * 15.5, driveFront: df, mu, steerMax: .6, regen: mass * .55, launch: Math.min(rk * .8, 4200), shift: .07, vmax, lift, trac: TRAC[id] ?? .9, rear: df ? 1.04 : 1.4 } };
}
export const MINI: Auto = { id: 'mini', brand: 'MINI', model: 'John Cooper Works Aceman', spec: CAR, ch: 388, t100: 4.8, top: 219, cyl: 0, rf: CAR.radius, rr: CAR.radius, tf: CAR.track, tr: CAR.track, eye: [.365, -.40, 1.215], hood: [.95, 1.22], w: 0, paints: [], lamp: [2.02, .72] };
export const AUTOS: Auto[] = T.map(fiche);
export const auto = (id: string): Auto => AUTOS.find((a) => a.id === id) ?? MINI;
/** Tire un modèle : les hypercars restent rares, et absentes si `rare` est faux. */
export function tirer(u: number, rare = true): Auto { const L = rare ? AUTOS : AUTOS.filter((a) => a.w >= .3); let s = u * L.reduce((a, b) => a + b.w, 0); for (const a of L) if ((s -= a.w) < 0) return a; return L[0]; }
