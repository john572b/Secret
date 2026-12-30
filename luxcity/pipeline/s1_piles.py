"""Efface du relief les restes de piles et de fosses le long des voies ferrées (le relevé du sol les prend pour du terrain). À lancer après s1_routes.py. Arguments : secteurs ; « voir » d'abord pour seulement les lister."""
import sys, numpy as np, pickle, shapely
from scipy import ndimage as nd
from shapely.geometry import LineString
from shapely.ops import unary_union
from common import *
A_ = sys.argv[1:]; VOIR = A_[0] == 'voir'; _, W, AR = pickle.load(open(D0 + 'osm_all.pkl', 'rb'))
RAIL = unary_union([LineString(p) for i, p, t, *_ in W if t.get('railway') == 'rail' and len(p) > 1 and t.get('tunnel', 'no') == 'no']).buffer(14).union(unary_union([shapely.Polygon(o).buffer(0) for _, o, i, t in AR if t.get('landuse') == 'railway' and len(o) > 3])); shapely.prepare(RAIL)
DQ = np.hypot(*np.mgrid[-7:8, -7:8]) <= 7                                                                 # disque de 28 m
for k in A_[VOIR:]:
    f = D0 + ('' if k == 'c' else k + '/'); H = np.load(f + 'H.npy').astype('f8'); b = SECTORS[k]['box']; gr = pickle.load(open(f + 'ground.pkl', 'rb')); gy, gx = np.mgrid[0:H.shape[0], 0:H.shape[1]]; X, Y = gx * STEP + b[0], gy * STEP + b[1]
    fix = unary_union([r['g'].buffer(r['w'] / 2 + 2) for r in gr['R'] if not r['br']] + [g.buffer(8) for g in gr['tram']] + [gr['water'].buffer(3)]); shapely.prepare(fix); ok = shapely.contains_xy(RAIL, X, Y) & ~shapely.contains_xy(fix, X, Y); D_ = np.zeros(H.shape)
    for sg, ref in ((1, nd.grey_opening(H, footprint=DQ)), (-1, nd.grey_closing(H, footprint=DQ))):
        for seuil in (1.2, 4.):
          l, n = nd.label((sg * (H - ref) > seuil), np.ones((3, 3)))                                  # second passage : souches collées à un talus
          for i, s in enumerate(nd.find_objects(l)):
              q = l[s] == i + 1; a = q.sum() * STEP * STEP; e = sg * float((sg * (H - ref))[s][q].max())
              if a > 320 or abs(e) < 4.5 or ok[s][q].mean() < (.1 if abs(e) > 7 else 1): continue
              m = nd.binary_dilation(l == i + 1, iterations=1 if seuil < 2 else 2) & (D_ == 0); D_[m] = (ref - H)[m]; print(k, 'à', round(float(X[s][q].mean())), round(float(Y[s][q].mean())), round(a), 'm²', round(e, 1), 'm')
    if VOIR or not D_.any(): continue
    np.save(f + 'H.npy', (H + D_).astype('f4')); g = dict(np.load(f + 'ground.npz')); V = g['P'].astype('f8'); u, v = ((V[:, 0] + OX - b[0]) / STEP).clip(0, H.shape[1] - 1.001), ((V[:, 1] + OY - b[1]) / STEP).clip(0, H.shape[0] - 1.001); i0, j0 = u.astype(int), v.astype(int); fu, fv = u - i0, v - j0
    V[:, 2] += (D_[j0, i0] * (1 - fu) + D_[j0, i0 + 1] * fu) * (1 - fv) + (D_[j0 + 1, i0] * (1 - fu) + D_[j0 + 1, i0 + 1] * fu) * fv; g['P'] = V.astype('f4'); np.savez(f + 'ground.npz', **g)
