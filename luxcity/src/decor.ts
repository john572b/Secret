// Second plan : volumes officiels des bâtiments autour du trajet, fenêtres dessinées par le nuanceur.
import * as THREE from 'three';
import { G, PAGES } from './shade.ts';
import { BASE, fresh, unplane } from './world.ts';
interface Slab { x: number; y: number; o: number; l: number; n: number; i: number; z: [number, number] }
export async function loadDecor(): Promise<THREE.Group> {
  const [J, b] = await Promise.all([fresh(BASE + 'decor.json').then((r) => r.json()) as Promise<Slab[]>, fresh(BASE + 'decor.bin').then((r) => { if (!r.ok) throw new Error('decor'); return r.arrayBuffer(); })]), group = new THREE.Group();
  const m = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, G);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 kc; varying vec4 vC; varying vec3 vPw, vNw;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvC = kc; vPw = (modelMatrix * vec4(position, 1.0)).xyz; vNw = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${PAGES}uniform float uNight; varying vec4 vC; varying vec3 vPw, vNw; float lit = 0.0;`)
      .replace('#include <map_fragment>', /* glsl */`{ vec3 a = vC.rgb; a *= a; if (vC.a > 0.001) { vec2 t = normalize(vec2(-vNw.z, vNw.x)); float sd = vC.a * 41.0; vec2 q = vec2(dot(vPw.xz, t) / 2.7 + sd, vPw.y / 3.05 + sd * 0.37), id = floor(q), f = fract(q), w = fwidth(q) + 1e-4;
          float mx = smoothstep(0.27 - w.x, 0.27 + w.x, f.x) * smoothstep(0.73 + w.x, 0.73 - w.x, f.x), my = smoothstep(0.24 - w.y, 0.24 + w.y, f.y) * smoothstep(0.78 + w.y, 0.78 - w.y, f.y), W = mx * my; float far = clamp(max(w.x, w.y) * 1.6 - 0.6, 0.0, 1.0); W = mix(W, 0.25, far); float h = fract(sin(dot(id + sd, vec2(12.9898, 78.233))) * 43758.5453); a = mix(a, vec3(0.035, 0.042, 0.05), W); lit = W * mix(step(0.66, h), 0.34, far); a *= mix(0.72, 1.0, smoothstep(0.0, 0.10, abs(fract(q.y + 0.03) - 0.5) * 2.0 + w.y)); }
          diffuseColor.rgb = a; }`)
      .replace('#include <opaque_fragment>', 'if (uNight > 0.5) { float h = fract(vC.a * 91.7 + floor(vPw.y / 3.05) * 0.37); outgoingLight = diffuseColor.rgb * mix(vec3(0.055, 0.075, 0.12), vec3(0.20, 0.125, 0.06), vC.a > 0.001 ? 0.45 : 0.0) + mix(vec3(1.0, 0.62, 0.30), vec3(0.95, 0.88, 0.75), h) * lit * 0.85; }\n#include <opaque_fragment>');
  };
  const u = new Uint8Array(b);
  for (const c of J) {
    const d = new Uint8Array(await new Response(new Blob([u.subarray(c.o, c.o + c.l) as BlobPart]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), v = unplane(d, 0, c.n, 16), z = new Uint32Array(unplane(d, c.n * 16, c.i, 4).buffer), I = new Uint32Array(c.i); let a = 0; for (let i = 0; i < c.i; i++) { a += (z[i] >>> 1) ^ -(z[i] & 1); I[i] = a; }
    const g = new THREE.BufferGeometry(), P = new THREE.InterleavedBuffer(new Int16Array(v.buffer), 8), N = new Int8Array(c.n * 4), C = new Uint8Array(c.n * 4); for (let i = 0; i < c.n; i++) { N.set(new Int8Array(v.buffer, i * 16 + 8, 4), i * 4); C.set(v.subarray(i * 16 + 12, i * 16 + 16), i * 4); }
    g.setAttribute('position', new THREE.InterleavedBufferAttribute(P, 3, 0)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('kc', new THREE.BufferAttribute(C, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, (c.z[0] + c.z[1]) * 20, 0), 40 * 420);
    const o = new THREE.Mesh(g, m); o.position.set(c.x, 0, -c.y); o.scale.setScalar(1 / 40); o.updateMatrix(); o.matrixAutoUpdate = false; group.add(o);
  }
  return group;
}
