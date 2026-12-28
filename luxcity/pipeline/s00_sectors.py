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
