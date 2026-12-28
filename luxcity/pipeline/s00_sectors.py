"""Découpe le trajet Stade – aéroport en secteurs de carrés de 100 m. Écrit sectors.json (versionné : le reste du pipeline ne lit que lui)."""
import json, os, pickle, shapely, numpy as np
from shapely.geometry import box, LineString
C = (76750, 74450, 77950, 75550); q = [LineString(p) for p in pickle.load(open('/data/route_pts.pkl', 'rb'))]          # aller et retour calculés sur le réseau OSM
U = shapely.union_all(q); U = U.difference(box(76300, 75800, 77480, 79500)).union(U.intersection(box(76700, 75500, 77480, 76020)))
EX = [box(75850, 71200, 76200, 71550), box(83150, 77400, 83700, 77950)]                                                  # stade et aérogare en entier
def sect(x, y):
    if x < 77950 and y < 75000: return 'stade' if y < 72650 else 'hollerich'
    return 'glacis' if x < 77950 else 'kirch1' if x < 79150 else 'kirch2' if x < 80350 else 'neudorf' if x < 81950 else 'findel'
S = {}
for i in range(-15, 75):
    for j in range(-36, 38):
        x, y = C[0] + 100 * i, C[1] + 100 * j; c = box(x, y, x + 100, y + 100)
        if C[0] <= x < C[2] and C[1] <= y < C[3]: continue
        if c.distance(U) < 80 or any(c.intersection(e).area > 1 for e in EX): S.setdefault(sect(x, y), []).append([i, j])
O = {'c': dict(box=C, cells=[[i, j] for i in range(12) for j in range(11)])}
for k in ('stade', 'hollerich', 'glacis', 'kirch1', 'kirch2', 'neudorf', 'findel'):
    a = np.array(S[k]); O[k] = dict(box=[int(v) for v in (C[0] + 100 * a[:, 0].min(), C[1] + 100 * a[:, 1].min(), C[0] + 100 * a[:, 0].max() + 100, C[1] + 100 * a[:, 1].max() + 100)], cells=S[k]); print(k, len(S[k]), O[k]['box'])
json.dump(O, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sectors.json'), 'w'), separators=(',', ':'))
# --- quartiers de la ligne de tram : tout ce qui est à moins de 500 m d'une voie et pas encore construit
H = os.path.dirname(os.path.abspath(__file__)); T = shapely.union_all([LineString(np.array(t['p']) + (77250, 75000)) for t in json.load(open(H + '/tram.json'))]).buffer(500); shapely.prepare(T)
have = {tuple(c) for v in O.values() for c in v['cells']}; new = [(i, j) for i in range(-40, 100) for j in range(-60, 70) if (i, j) not in have and T.intersects(box(C[0] + 100 * i, C[1] + 100 * j, C[0] + 100 * i + 100, C[1] + 100 * j + 100))]
B = 12; G = {}
for i, j in new: G.setdefault((i // B, j // B), []).append((i, j))
touch = lambda a, b: any((i + x, j + y) in b for i, j in a for x in (-1, 0, 1) for y in (-1, 0, 1))
while True:                                                                              # les miettes rejoignent le voisin avec lequel elles partagent le plus de bords
    k = min(G, key=lambda q: len(G[q]))
    if len(G[k]) >= 45: break
    n = {q: sum((i + x, j + y) in set(G[q]) for i, j in G[k] for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))) for q in G if q != k}; b = max(n, key=lambda q: (n[q], -len(G[q]))); G[b] += G.pop(k)
K = sorted(G, key=lambda k: (np.mean([c[1] for c in G[k]]), np.mean([c[0] for c in G[k]]))); W = {}
for k in K: s = set(G[k]); used = {W[q] for q in W if touch(s, set(G[q]))}; W[k] = next(v for v in range(9) if v not in used)          # vagues : deux quartiers voisins ne se construisent jamais en même temps
for n, k in enumerate(sorted(K, key=lambda k: (W[k], K.index(k)))):
    a = np.array(sorted(G[k])); O[f't{n:02d}'] = dict(box=[int(v) for v in (C[0] + 100 * a[:, 0].min(), C[1] + 100 * a[:, 1].min(), C[0] + 100 * a[:, 0].max() + 100, C[1] + 100 * a[:, 1].max() + 100)], cells=a.tolist(), wave=W[k]); print(f't{n:02d}', len(a), O[f't{n:02d}']['box'], 'vague', W[k])
A = np.array([c for v in O.values() for c in v['cells']]); print(len(A), 'carrés', A.min(0), A.max(0)); json.dump(O, open(os.path.join(H, 'sectors.json'), 'w'), separators=(',', ':'))
