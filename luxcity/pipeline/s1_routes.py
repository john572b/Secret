"""Rend à la chaussée l'altitude du relevé là où un ruisseau busé ou un bout de passerelle l'a déformée. À lancer après s1_profil.py ; quartiers du tram seulement. Arguments : secteurs."""
import sys, numpy as np, pickle
from scipy.ndimage import map_coordinates, gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree
from common import *
from s16_ouvrages import ponts
E = np.array([e for p in ponts() if not p.ped for e, u, z in p.ends]); TE = cKDTree(E); T = pickle.load(open(D0 + 'tramz.pkl', 'rb')); big = np.concatenate([t['P'][(t['K'] == 0) & (np.abs(t['z'] - t['raw']) > 1.)] for t in T]); TB = cKDTree(big)
for k in sys.argv[1:]:
    f = D0 + k + '/'; H = np.load(f + 'H.npy').astype('f8'); M = np.load(f + 'mnt.npy').astype('f8') - OZ; gr = pickle.load(open(f + 'ground.pkl', 'rb')); b = SECTORS[k]['box']; Z = zone_of(k); hot = []
    for r in gr['R']:
        if r['br'] or r['h'] == 'service' or r['g'].length < 6: continue
        s = np.arange(0, r['g'].length, 1.); P = shapely.get_coordinates(shapely.line_interpolate_point(r['g'], s)); h = map_coordinates(H, [(P[:, 1] - b[1]) / STEP, (P[:, 0] - b[0]) / STEP], order=1, mode='nearest'); m = map_coordinates(M, [(b[3] + 100 - P[:, 1]) * 2 - .5, (P[:, 0] - b[0] + 100) * 2 - .5], order=1, mode='nearest'); d = np.abs(h - m); q = np.nonzero(d > .9)[0]
        for v in np.split(q, np.nonzero(np.diff(q) > 3)[0] + 1):
            if len(v) < 3 or not Z.contains(shapely.Point(P[v[0]])) or TE.query(P[v])[0].min() < 32 or TB.query(P[v])[0].min() < 20: continue
            i0, i1 = max(0, v[0] - 14), min(len(s) - 1, v[-1] + 14); hot.append((P[i0:i1 + 1], gaussian_filter1d(np.where(np.isfinite(m), m, h), 3)[i0:i1 + 1], r['w'] / 2, np.clip(np.minimum(np.arange(i1 - i0 + 1), np.arange(i1 - i0 + 1)[::-1]) / 5, 0, 1))); print(k, r['id'], r['name'], len(v), 'm repris, écart', round(float((h - m)[v][np.argmax(d[v])]), 1), 'à', (P[v[0]] - (OX, OY)).round().tolist(), flush=True)
    if not hot: continue
    D_ = np.zeros(H.shape); gy, gx = np.mgrid[0:H.shape[0], 0:H.shape[1]]; X, Y = gx * STEP + b[0], gy * STEP + b[1]
    for P, m, hw, e in hot:
        c = (X > P[:, 0].min() - 12) & (X < P[:, 0].max() + 12) & (Y > P[:, 1].min() - 12) & (Y < P[:, 1].max() + 12); d, i = cKDTree(P).query(np.c_[X[c], Y[c]]); w = np.clip(1 - (d - hw - 1.2) / 4, 0, 1) * e[i]; n = (m[i] - H[c]) * w; o = D_[c]; D_[c] = np.where(np.abs(n) > np.abs(o), n, o)
    np.save(f + 'H.npy', (H + D_).astype('f4')); g = dict(np.load(f + 'ground.npz')); V = g['P'].astype('f8'); u, v = ((V[:, 0] + OX - b[0]) / STEP).clip(0, H.shape[1] - 1.001), ((V[:, 1] + OY - b[1]) / STEP).clip(0, H.shape[0] - 1.001); i0, j0 = u.astype(int), v.astype(int); fu, fv = u - i0, v - j0
    V[:, 2] += (D_[j0, i0] * (1 - fu) + D_[j0, i0 + 1] * fu) * (1 - fv) + (D_[j0 + 1, i0] * (1 - fu) + D_[j0 + 1, i0 + 1] * fu) * fv; g['P'] = V.astype('f4'); np.savez(f + 'ground.npz', **g)
