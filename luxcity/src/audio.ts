// Son de synthèse : moteur électrique (sifflement calé sur le régime) ou thermique (allumages selon le nombre de cylindres), roulement, vent, pluie, chocs, klaxon.
export class Sound {
  private c: AudioContext | null = null; private master!: GainNode; private osc: OscillatorNode[] = []; private eg!: GainNode; private lp!: BiquadFilterNode; private n: Record<string, { g: GainNode; f: BiquadFilterNode }> = {}; private horn!: GainNode; volume = 0.7; private tick = 0; private cyl = 0; private ice: OscillatorNode[] = []; private ig!: GainNode; private il!: BiquadFilterNode; private rv = 0;
  /** Nombre de cylindres de la voiture conduite, 0 pour l'électrique. */
  engine(cyl: number): void { this.cyl = cyl; }
  start(): void {
    if (this.c) { void this.c.resume(); return; }
    const c = this.c = new AudioContext(); this.master = c.createGain(); this.master.gain.value = this.volume; const comp = c.createDynamicsCompressor(); this.master.connect(comp).connect(c.destination);
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 600; this.eg = c.createGain(); this.eg.gain.value = 0; this.lp.connect(this.eg).connect(this.master);
    ([[1, 0.55, 'sine'], [2, 0.3, 'triangle'], [6, 0.16, 'sine'], [8, 0.1, 'sine'], [12, 0.045, 'sine']] as [number, number, OscillatorType][]).forEach(([m, g, t], i) => { const o = c.createOscillator(), a = c.createGain(); o.type = t; o.detune.value = i * 4 - 7; a.gain.value = g; o.connect(a).connect(this.lp); o.start(); (o as OscillatorNode & { m: number }).m = m; this.osc.push(o); });
    // thermique : ordre moteur, allumage et harmoniques, saturés puis filtrés
    { const sh = c.createWaveShaper(), cv = new Float32Array(257); for (let i = 0; i < 257; i++) cv[i] = Math.tanh((i / 128 - 1) * 2.4); sh.curve = cv; this.il = c.createBiquadFilter(); this.il.type = 'lowpass'; this.il.Q.value = 0.8; this.ig = c.createGain(); this.ig.gain.value = 0; sh.connect(this.il).connect(this.ig).connect(this.master); ([[0.5, 0.34], [1, 0.5], [1.5, 0.16], [2, 0.22], [3, 0.1]] as const).forEach(([m, g], i) => { const o = c.createOscillator(), a = c.createGain(); o.type = i === 1 || i === 3 ? 'sawtooth' : 'triangle'; o.detune.value = i * 5 - 9; a.gain.value = g; o.connect(a).connect(sh); o.start(); (o as OscillatorNode & { m: number }).m = m; this.ice.push(o); }); }
    const b = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    for (const [k, t, f, q] of [['tyre', 'bandpass', 320, 0.6], ['wind', 'lowpass', 700, 0.4], ['rain', 'highpass', 2200, 0.3], ['skid', 'bandpass', 1050, 3.5], ['gravel', 'bandpass', 900, 0.7], ['hit', 'lowpass', 260, 1], ['amb', 'bandpass', 3400, 2]] as [string, BiquadFilterType, number, number][]) { const s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; s.loop = true; s.playbackRate.value = 0.8 + Math.random() * 0.4; fl.type = t; fl.frequency.value = f; fl.Q.value = q; g.gain.value = 0; s.connect(fl).connect(g).connect(this.master); s.start(0, Math.random()); this.n[k] = { g, f: fl }; }
    this.horn = c.createGain(); this.horn.gain.value = 0; for (const f of [392, 494]) { const o = c.createOscillator(); o.type = 'square'; o.frequency.value = f; const a = c.createGain(); a.gain.value = 0.12; o.connect(a).connect(this.horn); o.start(); } this.horn.connect(this.master);
  }
  setVolume(v: number): void { this.volume = v; if (this.c) this.master.gain.setTargetAtTime(v, this.c.currentTime, 0.05); }
  pause(p: boolean): void { if (this.c) void (p ? this.c.suspend() : this.c.resume()); }
  update(rpm: number, load: number, speed: number, slip: number, loose: boolean, rain: number, inside: boolean, horn: boolean, crash: number, blink: boolean, night: number): void {
    const c = this.c; if (!c || c.state !== 'running') return; const t = c.currentTime, S = (p: AudioParam, v: number, k = 0.06) => p.setTargetAtTime(v, t, k), v = Math.abs(speed), m = inside ? 0.55 : 1;
    const f = 38 + rpm / 60; for (const o of this.osc) S(o.frequency, f * (o as OscillatorNode & { m: number }).m, 0.03);
    S(this.lp.frequency, (500 + rpm * 0.32 + load * 1600) * (inside ? 0.7 : 1)); { const r = Math.max(rpm, 850), F = r / 60 * Math.max(3, this.cyl / 2); this.rv += (load - this.rv) * 0.2; for (const o of this.ice) S(o.frequency, F * (o as OscillatorNode & { m: number }).m, 0.025); S(this.il.frequency, (260 + r * 0.16 + this.rv * 2300) * (inside ? 0.6 : 1)); S(this.ig.gain, this.cyl ? (0.035 + 0.075 * this.rv + Math.min(0.05, r / 200000)) * m : 0); }
    S(this.eg.gain, this.cyl ? 0 : (rpm < 30 ? 0.008 : 0.03 + 0.1 * load + Math.min(0.05, rpm / 160000)) * m);
    S(this.n.tyre.g.gain, Math.min(0.2, v * 0.0045) * m); S(this.n.tyre.f.frequency, 180 + v * 11); S(this.n.wind.g.gain, Math.min(0.34, (v / 55) ** 2 * 0.3) * m); S(this.n.rain.g.gain, rain * (inside ? 0.09 : 0.055));
    S(this.n.skid.g.gain, loose ? 0 : Math.min(0.16, slip * 0.16) * Math.min(1, v / 5)); S(this.n.gravel.g.gain, loose ? Math.min(0.24, v * 0.014 + slip * 0.1) : 0); S(this.n.amb.g.gain, 0.006 * (1 - night) * (1 - rain) * (0.5 + 0.5 * Math.sin(t * 7) * Math.sin(t * 1.3)));
    S(this.horn.gain, horn ? 1 : 0, 0.01); if (crash > 1) { this.n.hit.g.gain.setValueAtTime(Math.min(1, crash * 0.09), t); this.n.hit.g.gain.setTargetAtTime(0, t + 0.02, 0.09); }
    if (blink && t - this.tick > 0.38) { this.tick = t; const o = c.createOscillator(), g = c.createGain(); o.frequency.value = 1500; g.gain.setValueAtTime(0.03, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.03); o.connect(g).connect(this.master); o.start(t); o.stop(t + 0.04); }
  }
}
