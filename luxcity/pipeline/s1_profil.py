"""Cale le terrain sur le profil du tram (tramz.pkl) : plateforme à la bonne altitude, remblai d'accès large au bout des ponts. À lancer après s1_couture.py, avant les façades et objets."""
import numpy as np, pickle
from scipy.spatial import cKDTree
from common import *
F = lambda k, f: (D0 if k == 'c' else D0 + k + '/') + f; T = pickle.load(open(D0 + 'tramz.pkl', 'rb')); X, Z_, KK, RW, DC = [], [], [], [], []
for t in T:
    dz = np.where(t['K'] == 0, t['z'] - t['raw'], 0); br = np.nonzero(t['K'] == 1)[0]; near = np.abs(np.arange(len(dz))[:, None] - br[None]).min(1) * 2 < 45; big = near & (dz > 1.2)
    w = np.where(np.convolve(big, np.ones(15), 'same') > 0, 15., 2.4); X.append(t['P']); Z_.append(t['z']); KK.append(t['K']); RW.append(w); DC.append(np.convolve(np.pad(np.abs(dz), 2, 'edge'), np.ones(5) / 5, 'valid'))
X, Z_, KK, RW, DC = map(np.concatenate, (X, Z_, KK, RW, DC)); g0 = KK == 0; A = cKDTree(X[g0]); ZA, WA, CA = Z_[g0], RW[g0], DC[g0]; B = cKDTree(X)
for k in SECTORS:
    H = np.load(F(k, 'H.npy')).astype('f8'); x0, y0 = SECTORS[k]['box'][:2]; gy, gx = np.mgrid[0:H.shape[0], 0:H.shape[1]]; q = np.c_[gx.ravel() * STEP + x0, gy.ravel() * STEP + y0]
    d, i = A.query(q, k=4, distance_upper_bound=45); ok = np.isfinite(d[:, 0]); D = np.zeros(len(q))
    if not ok.any(): continue
    d, i = d[ok], np.where(np.isfinite(d[ok]), i[ok], 0); w4 = np.where(np.isfinite(d), 1 / (d + .2) ** 2, 0); z = (ZA[i] * w4).sum(1) / w4.sum(1); h = H.ravel()[ok]; e = z - h; d0 = d[:, 0]; R = WA[i[:, 0]]; dc = CA[i[:, 0]]                                  # dc : écart au droit des rails ; un talus voisin n'est pas aplani
    e = np.where(d0 < 1.8, e, np.clip(e, -dc * 1.1 - .15, dc * np.where(R > 3, 1.4, 1.1) + .15))
    wn = np.clip(1 - (d0 - 2.4) / (2.6 + 1.6 * dc), 0, 1); ww = np.where((R > 3) & (e > 0), np.clip(1 - (d0 - R) / (2.6 + 1.6 * dc), 0, 1), 0); w = np.maximum(wn, ww)
    b, j = B.query(q[ok]); under = KK[j] != 0; w = np.where(under, w * np.clip(1 - d0 / 6, 0, 1), w); D[ok] = e * w; D = D.reshape(H.shape)
    if np.abs(D).max() < .03: continue
    np.save(F(k, 'H.npy'), (H + D).astype('f4')); g = dict(np.load(F(k, 'ground.npz'))); V = g['P'].astype('f8'); u, v = ((V[:, 0] + OX - x0) / STEP).clip(0, D.shape[1] - 1.001), ((V[:, 1] + OY - y0) / STEP).clip(0, D.shape[0] - 1.001); i0, j0 = u.astype(int), v.astype(int); fu, fv = u - i0, v - j0
    V[:, 2] += (D[j0, i0] * (1 - fu) + D[j0, i0 + 1] * fu) * (1 - fv) + (D[j0 + 1, i0] * (1 - fu) + D[j0 + 1, i0 + 1] * fu) * fv; g['P'] = V.astype('f4'); np.savez(F(k, 'ground.npz'), **g)
    fo = pickle.load(open(F(k, 'foot.pkl'), 'rb')); G = list(getattr(fo, 'geoms', fo.values() if isinstance(fo, dict) else fo)) if not isinstance(fo, np.ndarray) else list(fo); lo = D < -.25; n = 0
    try: tr = shapely.STRtree([shapely.points(*p) for p in q.reshape(H.shape + (2,))[lo]]) if lo.any() else None; n = 0 if tr is None else sum(len(tr.query(f.buffer(1.5), 'intersects')) > 0 for f in G if hasattr(f, 'buffer'))
    except Exception as ex: n = repr(ex)[:80]
    print(k, 'calé : de', round(float(D.min()), 2), 'à', round(float(D.max()), 2), 'm ;', int((np.abs(D) > .3).sum()), 'nœuds de plus de 30 cm ; bâtiments au bord d’un sol abaissé :', n, flush=True)
