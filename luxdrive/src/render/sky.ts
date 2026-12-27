// Ciel, soleil, nuit, météo : une seule source pour la lumière, le brouillard et les reflets.
import * as T from 'three';
import { U } from './materials.ts';

export type Weather = 'clear' | 'cloudy' | 'rain' | 'fog';
const mix = (a: number, b: number, t: number) => a + (b - a) * Math.max(0, Math.min(1, t));

export class Sky {
  hour = 14.5; speed = 60; weather: Weather = 'clear';          // speed : secondes de jeu par seconde réelle
  cloud = 0.25; rain = 0; mist = 0; night = 0;
  readonly sun = new T.DirectionalLight(0xffffff, 3); readonly amb = new T.HemisphereLight(0xffffff, 0x445533, 1);
  readonly fog = new T.FogExp2(0xbfd4e8, 0.00006);
  readonly dome: T.Mesh; private rainM: T.LineSegments; private env: T.WebGLRenderTarget | null = null; private envT = -99;
  private scene: T.Scene; private envScene = new T.Scene();
  private u = { uSun: { value: new T.Vector3() }, uCloud: { value: 0 }, uNightS: { value: 0 }, uT: { value: 0 }, uNoise: U.uNoise, uZen: { value: new T.Color() }, uHor: { value: new T.Color() }, uGlow: { value: new T.Color() } };

  constructor(scene: T.Scene) {
    this.scene = scene; scene.fog = this.fog;
    const mat = new T.ShaderMaterial({
      side: T.BackSide, depthWrite: false, fog: false, uniforms: this.u,
      vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position * 1000.0, 1.0); gl_Position = p; }',
      fragmentShader: `varying vec3 vD; uniform vec3 uSun, uZen, uHor, uGlow; uniform float uCloud, uNightS, uT; uniform sampler2D uNoise;
        float h(vec3 p) { return fract(sin(dot(p, vec3(12.9, 78.2, 37.7))) * 43758.5); }
        void main() { vec3 d = normalize(vD); float y = max(d.y, 0.0), s = max(dot(d, uSun), 0.0);
          vec3 c = mix(uHor, uZen, pow(y, 0.48)); c += uGlow * (pow(s, 6.0) * 0.22 + pow(s, 60.0) * 0.5) * (1.0 - 0.8 * uCloud);
          c += uGlow * smoothstep(0.99965, 0.9998, dot(d, uSun)) * 9.0 * (1.0 - uCloud);
          if (uNightS > 0.05 && d.y > 0.0) { vec3 q = floor(d * 260.0); float r = h(q); c += vec3(0.9, 0.95, 1.0) * step(0.9977, r) * h(q + 3.0) * uNightS * (1.0 - uCloud) * smoothstep(0.0, 0.2, y); }
          if (d.y > 0.01) { vec2 p = d.xz / (d.y + 0.12) * 0.09 + uT * 0.0007; float n = texture2D(uNoise, p).b * 0.6 + texture2D(uNoise, p * 2.7 + 0.3).g * 0.28 + texture2D(uNoise, p * 7.1).g * 0.12;
            float k = smoothstep(0.66 - uCloud * 0.42, 0.86 - uCloud * 0.3, n) * smoothstep(0.01, 0.16, d.y);
            vec3 cc = mix(uHor * 1.05 + uGlow * 0.12, uHor * 0.55, uCloud * 0.6 + (n - 0.6) * 0.5); c = mix(c, cc, k * 0.92); }
          gl_FragColor = vec4(c, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` });
    this.dome = new T.Mesh(new T.IcosahedronGeometry(1, 4), mat); this.dome.frustumCulled = false; this.dome.renderOrder = -10;
    scene.add(this.dome, this.sun, this.sun.target, this.amb);
    this.envScene.add(this.dome.clone());
    this.sun.castShadow = true; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.06;
    this.shadowRange(75);
    const n = 2600, p = new Float32Array(n * 6);
    for (let i = 0; i < n; i++) { const x = (Math.random() - 0.5) * 44, y = Math.random() * 22, z = (Math.random() - 0.5) * 44; p.set([x, y, z, x, y, z], i * 6); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3));
    const e = new Float32Array(n * 2); for (let i = 0; i < n; i++) e[i * 2 + 1] = 1; g.setAttribute('e', new T.BufferAttribute(e, 1));
    this.rainM = new T.LineSegments(g, new T.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { uT: this.u.uT, uV: { value: new T.Vector3() }, uC: { value: new T.Color() }, uA: { value: 0 } },
      vertexShader: 'attribute float e; uniform float uT; uniform vec3 uV; varying float vA; void main() { vec3 p = position; p.y = mod(p.y - uT * 11.0, 22.0) - 9.0; p.xz = mod(p.xz - uV.xz + 22.0, 44.0) - 22.0; p += e * vec3(0.03, 0.55, 0.0); vA = 1.0 - e * 0.7; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }',
      fragmentShader: 'varying float vA; uniform vec3 uC; uniform float uA; void main() { gl_FragColor = vec4(uC, vA * uA); }' }));
    this.rainM.frustumCulled = false; this.rainM.visible = false; scene.add(this.rainM);
  }

  shadowRange(r: number): void { const c = this.sun.shadow.camera; c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = 10; c.far = 700; c.updateProjectionMatrix(); }

  update(dt: number, cam: T.Vector3, focus: T.Vector3, E: number, N: number, renderer: T.WebGLRenderer): void {
    this.hour = (this.hour + dt * this.speed / 3600) % 24;
    const w = this.weather, k = Math.min(1, dt * 0.25);
    this.cloud += ((w === 'clear' ? 0.22 : w === 'cloudy' ? 0.75 : 0.98) - this.cloud) * k;
    this.rain += ((w === 'rain' ? 1 : 0) - this.rain) * k; this.mist += ((w === 'fog' ? 1 : w === 'rain' ? 0.18 : 0) - this.mist) * k;
    U.uWet.value += ((this.rain > 0.3 ? 1 : 0) - U.uWet.value) * Math.min(1, dt * 0.12);
    // position solaire à 49,8° N, déclinaison de printemps
    const H = (this.hour - 13) / 24 * Math.PI * 2, lat = 0.869, dec = 0.25;
    const sy = Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H);
    const sx = -Math.cos(dec) * Math.sin(H), sn = Math.cos(lat) * Math.sin(dec) - Math.sin(lat) * Math.cos(dec) * Math.cos(H);
    const d = this.u.uSun.value.set(sx, sy, -sn).normalize();
    const day = Math.max(0, Math.min(1, (sy + 0.06) / 0.26)), dusk = Math.exp(-((sy - 0.02) ** 2) / 0.012);
    this.night = 1 - Math.max(0, Math.min(1, (sy + 0.1) / 0.17)); U.uNight.value = this.night; this.u.uNightS.value = this.night;
    const c = this.cloud, g = 1 - 0.55 * c;
    const zen = this.u.uZen.value.setRGB(mix(0.004, 0.10, day), mix(0.007, 0.25, day), mix(0.02, 0.60, day)), hor = this.u.uHor.value.setRGB(mix(0.012, 0.52, day) + dusk * 0.42, mix(0.018, 0.68, day) + dusk * 0.12, mix(0.04, 0.88, day));
    const grey = (q: T.Color, a: number) => { const l = (q.r * 0.3 + q.g * 0.6 + q.b * 0.1) * 0.95; q.lerp(new T.Color(l, l * 1.01, l * 1.04), a); };
    grey(zen, c * 0.85); grey(hor, c * 0.8); if (c > 0.5) zen.lerp(hor, (c - 0.5) * 1.1);
    this.u.uGlow.value.setRGB(1, mix(0.62, 0.93, day), mix(0.32, 0.82, day)).multiplyScalar(day * 1.0 + dusk * 0.8);
    this.u.uCloud.value = c; this.u.uT.value += dt; U.uSky.value.copy(hor).lerp(zen, 0.35); U.uSunDir.value.copy(d); U.uTime.value += dt;
    // la lune prend le relais la nuit, très faiblement
    const moon = sy < -0.05, L = moon ? this.tmp.set(-d.x * 0.5, 0.7, 0.5).normalize() : d;
    this.sun.color.setRGB(1, mix(0.55, 0.95, day), mix(0.28, 0.86, day)); if (moon) this.sun.color.setRGB(0.55, 0.68, 1);
    this.sun.intensity = moon ? 0.12 * g : Math.max(0, Math.min(1, sy / 0.12)) * 3.5 * (1 - 0.88 * c);
    // ancrage de l'ombre sur la grille de texels : pas de scintillement
    const st = 0.15, f = this.tmp2.copy(focus); f.x = Math.round((f.x + E) / st) * st - E; f.z = Math.round((f.z - N) / st) * st + N;
    this.sun.position.copy(f).addScaledVector(L, 320); this.sun.target.position.copy(f); this.sun.target.updateMatrixWorld();
    this.amb.color.copy(zen).lerp(hor, 0.75); grey(this.amb.color, 0.45); this.amb.groundColor.setRGB(0.34, 0.31, 0.25).multiplyScalar(0.06 + day);
    this.amb.intensity = mix(0.9, 1.75, day) * (1 + 0.45 * c);
    this.fog.color.copy(hor).multiplyScalar(0.97); this.fog.density = mix(0.000055, 0.00012, c) + this.mist ** 2 * 0.011 + this.rain * 0.0004;
    this.dome.position.copy(cam);
    const rm = this.rainM.material as T.ShaderMaterial;
    this.rainM.visible = this.rain > 0.02; this.rainM.position.copy(cam); rm.uniforms.uV.value.set((cam.x + E) % 44, 0, (cam.z - N) % 44); rm.uniforms.uA.value = this.rain * 0.34; rm.uniforms.uC.value.copy(hor).multiplyScalar(1.2).addScalar(0.03);
    this.envT += dt;
    if (this.envT > 4 || !this.env) {
      this.envT = 0;
      const p = this.pm ??= new T.PMREMGenerator(renderer), old = this.env;
      this.env = p.fromScene(this.envScene, 0, 0.1, 2000); this.scene.environment = this.env.texture; this.scene.environmentIntensity = 0.3; old?.dispose();
    }
  }
  private pm: T.PMREMGenerator | null = null; private tmp = new T.Vector3(); private tmp2 = new T.Vector3();
}
