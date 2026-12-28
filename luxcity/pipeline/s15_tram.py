"""Ligne de tram Findel – Stade : les deux voies réelles (OSM), dans le sens de marche, avec leurs arrêts. Écrit tram.json (versionné)."""
import heapq, json, math, os, pickle, numpy as np, shapely
from shapely.geometry import LineString, Point
OX, OY = 77250.0, 75000.0; N, W, A = pickle.load(open('/data/city/osm_all.pkl', 'rb')); HERE = os.path.dirname(os.path.abspath(__file__))
V = {}; G = {}; WAY = {}
for i, p, t, r in W:
    if t.get('railway') != 'tram': continue
    WAY[i] = t
    for (a, pa), (b, pb) in zip(list(zip(r, p))[:-1], list(zip(r, p))[1:]):
        l = math.dist(pa, pb); V[a], V[b] = pa, pb; k = 6 if t.get('service') else 1
        G.setdefault(a, []).append((b, l * k, l, i)); G.setdefault(b, []).append((a, l * k * 8, l, i))      # les voies sont dessinées dans le sens de marche
def path(a, b):
    D, P, Q = {a: 0}, {}, [(0, a)]
    while Q:
        d, u = heapq.heappop(Q)
        if u == b: break
        if d > D[u]: continue
        for v, w, l, i in G[u]:
            # pas de demi-tour sur place : une rame ne rebrousse qu'au terminus
            if u in P: x, y, z = V[P[u][0]], V[u], V[v]; c = ((y[0] - x[0]) * (z[0] - y[0]) + (y[1] - x[1]) * (z[1] - y[1])) / (math.dist(x, y) * math.dist(y, z) + 1e-9)
            else: c = 1
            if c < .5: continue
            if d + w < D.get(v, 1e18): D[v] = d + w; P[v] = (u, i); heapq.heappush(Q, (d + w, v))
    if b not in D: return None
    o = [b]; ws = []
    while o[-1] != a: u, i = P[o[-1]]; ws.append(i); o.append(u)
    return D[b], o[::-1], ws[::-1]
ST = [(i, p, t.get('name', '').strip()) for i, p, t in N if t.get('railway') == 'tram_stop' or t.get('railway') == 'stop' and t.get('tram') == 'yes']
near = lambda p: min(V, key=lambda n: math.dist(V[n], p)); term = lambda s: [near(p) for i, p, n in ST if s in n]
print('terminus', [(n, [round(v) for v in V[n]]) for s in ('Findel', 'Stadion') for n in term(s)])
OUT = []
for s0, s1 in (('Findel', 'Stadion'), ('Stadion', 'Findel')):
    B = min((q for a in term(s0) for b in term(s1) if (q := path(a, b))), key=lambda q: q[0]); c = np.array([V[n] for n in B[1]]); L = LineString(c); wrong = 0
    for a, b, i in zip(B[1][:-1], B[1][1:], B[2]):
        if not any(v == b and l < w * 1.01 and w < 7 * l for v, w, l, j in G[a]): wrong += math.dist(V[a], V[b])
    stops = sorted((round(L.project(Point(p)), 1), n) for i, p, n in ST if L.distance(Point(p)) < 1.2); D = []
    for s, n in stops:
        if not D or s - D[-1][0] > 60: D.append([s, n])
    u = {}; [u.setdefault((WAY[i].get('bridge', 'no'), WAY[i].get('tunnel', 'no'), WAY[i].get('layer', '0')), []).append(math.dist(V[a], V[b])) for a, b, i in zip(B[1][:-1], B[1][1:], B[2])]
    print(s0, '→', s1, round(L.length), 'm,', len(D), 'arrêts, contre le sens', round(wrong), 'm, bornes', [round(v) for v in L.bounds], {k: round(sum(v)) for k, v in u.items()}); print('  ', [(round(s), n) for s, n in D])
    d = np.diff(c, axis=0); h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); print('   plus fort angle', round(math.degrees(np.abs(np.diff(h)).max()), 1), '°')
    OUT.append(dict(p=np.round(c - (OX, OY), 2).tolist(), stops=[[s, n] for s, n in D], ways=list(dict.fromkeys(B[2]))))
json.dump(OUT, open(HERE + '/tram.json', 'w'), separators=(',', ':'), ensure_ascii=False)
