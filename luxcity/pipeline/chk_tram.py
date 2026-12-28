"""Contrôle : chaque bâtiment officiel situé à moins de 500 m d'une voie du tram est-il construit ?"""
import pyogrio, pickle, json, os
from common import *
from circuit import circuit
T = shapely.union_all([shapely.LineString(c['p'] + (OX, OY)) for c in circuit()]).buffer(500); shapely.prepare(T); b = T.bounds
g = pyogrio.read_dataframe('/data/raw/gdb/ACT2023v2_Buildings.gdb', layer='ACT2023v2_Buildings3d_Buildings', bbox=b).geometry.values; q = shapely.bounds(g); c = shapely.points((q[:, 0] + q[:, 2]) / 2, (q[:, 1] + q[:, 3]) / 2); m = shapely.contains(T, c); g, c, q = g[m], c[m], q[m]
F = [f for k in SECTORS for f in pickle.load(open((D0 if k == 'c' else D0 + k + '/') + 'foot.pkl', 'rb')) if not f.is_empty]; t = shapely.STRtree(F); fp = shapely.force_2d(g); area = lambda x: shapely.union_all([p.buffer(0) for p in x.geoms if p.area > .05])
ok = 0; small = 0; miss = []
for x, r, o in zip(fp, q, c):
    a = area(x)
    if a.is_empty or a.area < 8: small += 1; continue
    p = a.representative_point(); hit = any(F[k].distance(p) < .3 for k in t.query(p.buffer(1))); ok += hit
    if not hit: miss.append((round(a.area), round(o.x - OX), round(o.y - OY)))
print('bâtiments officiels à moins de 500 m', len(g), '; construits', ok, '; abris de moins de 8 m² non comptés', small, '; manquants', len(miss), round(100 * ok / max(1, ok + len(miss)), 2), '%', sorted(miss)[-12:])
