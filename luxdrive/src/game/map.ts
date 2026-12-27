// Carte interactive nationale et minicarte : dessin vectoriel 2D du graphe routier, fond orthophoto.
import { CLS } from '../core/format.ts';
import type { Nav, Route } from './nav.ts';
import type { FarGrid } from '../render/far.ts';

const C = 4096;
const GROUPS: { max: number; w: number; c: string; min: number; case?: string }[] = [
  { max: CLS.service, w: 3.5, c: '#5b6670', min: 0.12 }, { max: CLS.living_street, w: 6, c: '#8d99a3', min: 0.045 }, { max: CLS.tertiary_link, w: 8, c: '#c9d1d6', min: 0.016 },
  { max: CLS.secondary_link, w: 10, c: '#f3d67a', min: 0.0085 }, { max: CLS.primary_link, w: 13, c: '#e8604f', min: 0 }, { max: CLS.trunk_link, w: 18, c: '#4fa6e0', min: 0, case: '#0b2c44' },
];
export class MapView {
  private cells = new Map<number, (Path2D | null)[]>(); private nav: Nav; img: ImageBitmap | null = null; private fg: FarGrid; private out: Path2D | null = null;
  constructor(nav: Nav, fg: FarGrid) { this.nav = nav; this.fg = fg; }
  private build(): void {
    const n = this.nav; if (this.cells.size || !n.m) return;
    for (let e = 0; e < n.m; e++) {
      const g = GROUPS.findIndex((q) => n.cls[e] <= q.max && (GROUPS.indexOf(q) === 0 ? n.cls[e] >= CLS.service : true)), k = n.cls[e] >= CLS.service ? 0 : [5, 5, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 1][n.cls[e]] ?? g;
      const a = n.off[e] * 3, c = Math.floor(n.pts[a + 1] / C) * 64 + Math.floor(n.pts[a] / C); let v = this.cells.get(c); if (!v) this.cells.set(c, v = GROUPS.map(() => null));
      const p = v[k] ??= new Path2D(); p.moveTo(n.pts[a], -n.pts[a + 1]); for (let i = a + 3; i < n.off[e + 1] * 3; i += 3) p.lineTo(n.pts[i], -n.pts[i + 1]);
    }
    this.out = new Path2D(); for (const o of n.outlines) for (const p of o.p) { for (let i = 0; i < p.length; i += 2) this.out[i ? 'lineTo' : 'moveTo'](p[i] - n.X0, -(p[i + 1] - n.Y0)); this.out.closePath(); }
  }
  /** `s` : pixels par mètre ; `rot` : cap placé vers le haut. */
  draw(x: CanvasRenderingContext2D, w: number, h: number, E: number, N: number, s: number, rot: number, o: { route?: Route | null; me?: { E: number; N: number; h: number }; pin?: { E: number; N: number } | null; labels?: boolean; mini?: boolean; dpr: number }): void {
    this.build(); const n = this.nav, d = o.dpr; x.setTransform(d, 0, 0, d, 0, 0); x.fillStyle = '#10181d'; x.fillRect(0, 0, w, h);
    x.translate(w / 2, h * (o.mini ? 0.62 : 0.5)); x.rotate(-rot); x.scale(s, s); x.translate(-(E - n.X0), N - n.Y0);
    const f = this.fg; if (this.img) { x.save(); if (this.out) x.clip(this.out); x.globalAlpha = o.mini ? 0.4 : 0.62; x.imageSmoothingQuality = 'high'; const wm = (f.w - 1) * f.step, hm = (f.h - 1) * f.step; x.drawImage(this.img, f.x0 - n.X0, -(f.y0 - n.Y0) - hm, wm, hm); x.restore(); }
    const r = Math.hypot(w, h) / 2 / s * 1.15 + 600; x.lineJoin = x.lineCap = 'round';
    if (this.out) { x.strokeStyle = 'rgba(255,255,255,.2)'; x.lineWidth = 1 / s; x.stroke(this.out); }
    const x0 = Math.floor((E - n.X0 - r) / C), x1 = Math.floor((E - n.X0 + r) / C), y0 = Math.floor((N - n.Y0 - r) / C), y1 = Math.floor((N - n.Y0 + r) / C);
    GROUPS.forEach((g, k) => {
      if (s < g.min) return; const px = Math.max(k > 3 ? 1.6 : k > 2 ? 1 : 0.7, g.w * s) * (o.mini ? 1.35 : 1);
      for (const pass of g.case && px > 2 ? [1, 0] : [0]) { x.strokeStyle = pass ? g.case! : g.c; x.lineWidth = (px + pass * 2.5) / s; for (let j = y0 - 1; j <= y1; j++) for (let i = x0 - 1; i <= x1; i++) { const p = this.cells.get(j * 64 + i)?.[k]; if (p) x.stroke(p); } }
    });
    if (o.route) { const P = o.route.pts, st = s < 0.02 ? 4 : 1; x.beginPath(); for (let i = 0; i < P.length / 2; i += st) x[i ? 'lineTo' : 'moveTo'](P[i * 2] - n.X0, -(P[i * 2 + 1] - n.Y0)); x.lineTo(P[P.length - 2] - n.X0, -(P[P.length - 1] - n.Y0)); x.strokeStyle = '#06222f'; x.lineWidth = 9 / s; x.stroke(); x.strokeStyle = '#35d0ff'; x.lineWidth = 5 / s; x.stroke(); }
    x.setTransform(d, 0, 0, d, 0, 0);
    const pr = (e: number, m: number): [number, number] => { const a = (e - E) * s, b = -(m - N) * s, c = Math.cos(-rot), q = Math.sin(-rot); return [w / 2 + a * c - b * q, h * (o.mini ? 0.62 : 0.5) + a * q + b * c]; };
    if (o.labels) {
      const used: [number, number, number, number][] = [], lim = s > 0.06 ? 9 : s > 0.028 ? 6 : s > 0.013 ? 3 : s > 0.0065 ? 1.5 : 1; x.textAlign = 'center'; x.textBaseline = 'middle'; const rk: Record<string, number> = { city: 0, town: 1, village: 2, suburb: 3, quarter: 4, hamlet: 5, neighbourhood: 6, poi: 7, locality: 9 };
      for (const p of [...n.places].sort((a, b) => (rk[a[1]] ?? 9) - (rk[b[1]] ?? 9))) {
        const q = rk[p[1]] ?? 9; if (q > lim) break; const [X, Y] = pr(p[2], p[3]); if (X < -40 || Y < -10 || X > w + 40 || Y > h + 10) continue;
        const fs = q === 0 ? 17 : q === 1 ? 14.5 : q < 3 ? 12.5 : 11; x.font = `${q < 2 ? 600 : 500} ${fs}px "Barlow Semi Condensed", sans-serif`; const tw = x.measureText(p[0]).width / 2 + 3, b: [number, number, number, number] = [X - tw, Y - fs * 0.7, X + tw, Y + fs * 0.7]; if (used.some((u) => u[0] < b[2] && u[2] > b[0] && u[1] < b[3] && u[3] > b[1])) continue; used.push(b);
        x.strokeStyle = 'rgba(8,14,18,.85)'; x.lineWidth = 3.5; x.lineJoin = 'round'; x.strokeText(p[0], X, Y); x.fillStyle = q === 7 ? '#a8e0c0' : '#fff'; x.fillText(p[0], X, Y);
      }
    }
    if (o.pin) { const [X, Y] = pr(o.pin.E, o.pin.N); x.fillStyle = '#ef3340'; x.strokeStyle = '#fff'; x.lineWidth = 2; x.beginPath(); x.arc(X, Y - 17, 8, Math.PI * 0.85, Math.PI * 2.15); x.lineTo(X, Y); x.closePath(); x.fill(); x.stroke(); x.fillStyle = '#fff'; x.beginPath(); x.arc(X, Y - 17, 3, 0, 7); x.fill(); }
    if (o.me) { const [X, Y] = pr(o.me.E, o.me.N); x.save(); x.translate(X, Y); x.rotate(o.me.h - rot); x.beginPath(); x.moveTo(0, -11); x.lineTo(7.5, 8.5); x.lineTo(0, 4.5); x.lineTo(-7.5, 8.5); x.closePath(); x.fillStyle = '#fff'; x.strokeStyle = '#0a1a24'; x.lineWidth = 2.5; x.stroke(); x.fill(); x.restore(); }
  }
}

/** Plan plein écran : glisser, molette, pincement, clic. */
export class BigMap {
  readonly cv: HTMLCanvasElement; view: MapView; E = 77000; N = 97000; s = 0.007; pin: { E: number; N: number } | null = null; onPick: ((E: number, N: number) => void) | null = null; private ptr = new Map<number, [number, number]>(); private moved = 0; private pd = 0; dirty = true;
  constructor(cv: HTMLCanvasElement, view: MapView) {
    this.cv = cv; this.view = view;
    cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); this.ptr.set(e.pointerId, [e.clientX, e.clientY]); this.moved = 0; this.pd = 0; });
    cv.addEventListener('pointermove', (e) => { const p = this.ptr.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; this.moved += Math.abs(dx) + Math.abs(dy); this.ptr.set(e.pointerId, [e.clientX, e.clientY]); if (this.ptr.size === 1) { this.E -= dx / this.s; this.N += dy / this.s; } else { const [a, b] = [...this.ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (this.pd) this.zoom(d / this.pd, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); this.pd = d; } this.dirty = true; });
    const up = (e: PointerEvent) => { if (this.ptr.size === 1 && this.moved < 7 && e.type === 'pointerup') { const [E, N] = this.at(e.clientX, e.clientY); this.onPick?.(E, N); } this.ptr.delete(e.pointerId); this.pd = 0; }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('wheel', (e) => { e.preventDefault(); this.zoom(Math.exp(-e.deltaY * 0.0014), e.clientX, e.clientY); }, { passive: false });
  }
  private at(x: number, y: number): [number, number] { const r = this.cv.getBoundingClientRect(); return [this.E + (x - r.left - r.width / 2) / this.s, this.N - (y - r.top - r.height / 2) / this.s]; }
  zoom(k: number, x?: number, y?: number): void { const r = this.cv.getBoundingClientRect(), X = x ?? r.left + r.width / 2, Y = y ?? r.top + r.height / 2, a = this.at(X, Y); this.s = Math.max(0.004, Math.min(2.5, this.s * k)); const b = this.at(X, Y); this.E += a[0] - b[0]; this.N += a[1] - b[1]; this.dirty = true; }
  fit(): void { const r = this.cv.getBoundingClientRect(); this.s = Math.max(0.004, Math.min(r.width / 62000, r.height / 86000)); this.E = 77500; this.N = 98000; this.dirty = true; }
  draw(route: Route | null, me?: { E: number; N: number; h: number }): void { if (!this.dirty) return; this.dirty = false; const d = Math.min(2, devicePixelRatio || 1), r = this.cv.getBoundingClientRect(), w = Math.round(r.width * d), h = Math.round(r.height * d); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; } this.view.draw(this.cv.getContext('2d')!, r.width, r.height, this.E, this.N, this.s, 0, { route, me, pin: this.pin, labels: true, dpr: d }); }
}
