// Chargement au fil de la route : parcourt l'itinéraire à vitesse constante, sans dessiner, sous un débit limité, et relève ce qui manque autour de la voiture.
// node tools/stream.cjs [km/h] [Mbit/s] [début km] [secondes] ; demande `npm run dev`.
const { chromium } = require('playwright'); const [kmh = 150, mbit = 50, from = 0, secs = 45] = process.argv.slice(2).map(Number);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 320, height: 180 } }); p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto('http://localhost:5199/?dev&auto=0&q=high'); await p.waitForFunction('globalThis.ready===true', null, { timeout: 90000 });
  const c = await p.context().newCDPSession(p); await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 40, downloadThroughput: mbit * 125000, uploadThroughput: 1e6 });
  const r = await p.evaluate(async ([v, from, secs]) => {
    dev.setMode('pause'); const W = dev.W, P = W.idx.route[0], S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const at = (s) => { let i = 1; while (i < S.length - 1 && S[i] < s) i++; const t = Math.min(1, (s - S[i - 1]) / (S[i] - S[i - 1] || 1)); return [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * t, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * t]; };
    const a = at(from * 1000); await globalThis.at(a[0], a[1]); const t0 = performance.now(), V = { x: 0, y: 0, z: 0 }; let q = a, n = 0, m150 = 0, m300 = 0, peak = 0; const geo0 = dev.info().geo; const cam = dev.scene.position.clone();
    for (;;) { const t = (performance.now() - t0) / 1000; if (t > secs) break; const e = at(from * 1000 + t * v), l = Math.hypot(e[0] - q[0], e[1] - q[1]) || 1; cam.set(e[0], 0, -e[1]); W.update(cam, (e[0] - q[0]) / l * v, -(e[1] - q[1]) / l * v); if (n % 5 === 0) { m150 += W.missing(e[0], -e[1], 150) > 0; m300 += W.missing(e[0], -e[1], 300) > 0; } n++; q = e; peak = Math.max(peak, +W.stats.split('/')[0]); await new Promise((ok) => setTimeout(ok, 40)); }
    return { mesures: Math.ceil(n / 5), manque150: m150, manque300: m300, lotsMax: peak, fin: W.stats, km: ((secs * v) / 1000).toFixed(1), geo0, geo: dev.info().geo, V: undefined };
  }, [kmh / 3.6, from, secs]); console.log(`${kmh} km/h, ${mbit} Mbit/s, dès ${from} km :`, JSON.stringify(r)); await b.close();
})();
