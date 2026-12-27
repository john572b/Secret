// Clavier (AZERTY/QWERTZ/QWERTY via codes physiques), manette, volant et tactile.
import type { Input } from '../core/vehicle.ts';
export type Action = 'kThrottle' | 'kBrake' | 'kLeft' | 'kRight' | 'kHand' | 'kCam' | 'kLights' | 'kReset' | 'kMap' | 'kBL' | 'kBR' | 'kHorn' | 'kPause';
export const DEFAULTS: Record<Action, string[]> = { kThrottle: ['ArrowUp', 'KeyW'], kBrake: ['ArrowDown', 'KeyS'], kLeft: ['ArrowLeft', 'KeyA'], kRight: ['ArrowRight', 'KeyD'], kHand: ['Space'], kCam: ['KeyC'], kLights: ['KeyL'], kReset: ['KeyR'], kMap: ['KeyM', 'Semicolon'], kBL: ['KeyQ'], kBR: ['KeyE'], kHorn: ['KeyH'], kPause: ['Escape'] };

export class Controls {
  keys: Record<Action, string[]>; down = new Set<string>(); sens = 1; pad = ''; touch = { steer: 0, throttle: 0, brake: 0, hand: false }; enabled = false; look = { x: 0, y: 0 };
  onAction: ((a: Action) => void) | null = null; capture: ((code: string) => void) | null = null; private prev: boolean[] = []; private st = 0;
  constructor(saved?: Record<Action, string[]>) {
    this.keys = { ...DEFAULTS, ...saved };
    addEventListener('keydown', (e) => {
      if (this.capture) { e.preventDefault(); const c = this.capture; this.capture = null; c(e.code); return; }
      if ((e.target as HTMLElement).tagName === 'INPUT') return;
      if (this.enabled && /^(Arrow|Space)/.test(e.code)) e.preventDefault();
      if (!e.repeat) for (const a of ['kCam', 'kLights', 'kReset', 'kMap', 'kBL', 'kBR', 'kPause'] as Action[]) if (this.keys[a].includes(e.code)) this.onAction?.(a);
      this.down.add(e.code);
    });
    addEventListener('keyup', (e) => this.down.delete(e.code)); addEventListener('blur', () => this.down.clear());
  }
  held(a: Action): boolean { return this.keys[a].some((k) => this.down.has(k)); }
  read(speed: number, dt: number): Input {
    let steer = (this.held('kRight') ? 1 : 0) - (this.held('kLeft') ? 1 : 0), th = this.held('kThrottle') ? 1 : 0, br = this.held('kBrake') ? 1 : 0, hand = this.held('kHand');
    // au clavier, la consigne se construit progressivement
    this.st += Math.max(-dt * 4, Math.min(dt * 4, steer * this.sens - this.st)); steer = Math.max(-1, Math.min(1, this.st));
    if (this.touch.steer) steer = this.touch.steer; th = Math.max(th, this.touch.throttle); br = Math.max(br, this.touch.brake); hand ||= this.touch.hand;
    for (const p of navigator.getGamepads?.() ?? []) {
      if (!p || !p.connected) continue; this.pad = p.id;
      const std = p.mapping === 'standard', ax = p.axes[0] ?? 0, dead = std ? 0.1 : 0.01, v = Math.abs(ax) < dead ? 0 : (ax - Math.sign(ax) * dead) / (1 - dead);
      if (v) steer = Math.sign(v) * Math.abs(v) ** (std ? 1.6 : 1) * this.sens;
      if (std) { th = Math.max(th, p.buttons[7]?.value ?? 0); br = Math.max(br, p.buttons[6]?.value ?? 0); hand ||= !!p.buttons[0]?.pressed; this.look = { x: Math.abs(p.axes[2]) > 0.15 ? p.axes[2] : 0, y: Math.abs(p.axes[3]) > 0.15 ? p.axes[3] : 0 };
        ([[3, 'kCam'], [1, 'kReset'], [8, 'kMap'], [9, 'kPause'], [12, 'kLights'], [14, 'kBL'], [15, 'kBR']] as [number, Action][]).forEach(([b, a]) => { const d = !!p.buttons[b]?.pressed; if (d && !this.prev[b]) this.onAction?.(a); this.prev[b] = d; });
      } else { // volants : pédales séparées, au repos à +1
        const pd = (i: number) => (p.axes[i] === undefined || p.axes[i] === 0 ? 0 : Math.max(0, (1 - p.axes[i]) / 2)); th = Math.max(th, pd(2)); br = Math.max(br, pd(5) || pd(3));
      }
    }
    // la commande de frein devient marche arrière à l'arrêt
    const back = br > 0.05 && th < 0.05 && speed < 0.6;
    if (back) return { throttle: br * (speed < -9 ? 0 : 0.7), brake: 0, steer, handbrake: hand, reverse: true };
    if (th > 0.05 && speed < -0.6) return { throttle: 0, brake: th, steer, handbrake: hand, reverse: true };
    return { throttle: th, brake: br, steer, handbrake: hand, reverse: false };
  }
}
