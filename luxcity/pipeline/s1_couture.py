"""Couture du relief entre quartiers : l'écart restant au bord commun est repris en douceur sur 16 m dans le quartier construit en dernier."""
import numpy as np, shapely, sys
from scipy.spatial import cKDTree
from common import *
F = lambda k, f: (D0 if k == 'c' else D0 + k + '/') + f; Z = {k: zone_of(k) for k in SECTORS}; R = 16.
order = lambda k: (SECTORS[k].get('wave', -1), list(SECTORS).index(k)); KS = sorted(SECTORS, key=order); G = {k: np.load(F(k, 'H.npy')) for k in KS}
def at(k, P): x0, y0 = SECTORS[k]['box'][:2]; return np.round((P[:, 1] - y0) / STEP).astype(int).clip(0, G[k].shape[0] - 1), np.round((P[:, 0] - x0) / STEP).astype(int).clip(0, G[k].shape[1] - 1)
for n, b in enumerate(KS):
    S_xy, S_d = [], []
    for a in KS[:n]:
        l = Z[a].boundary.intersection(Z[b].boundary) if Z[a].distance(Z[b]) < 1 else None
        if l is None or l.length < 1: continue
        l = shapely.line_merge(l) if l.geom_type != 'LineString' else l; P = np.array([g.interpolate(s).coords[0] for g in shapely.get_parts(l) if g.geom_type == 'LineString' for s in np.arange(0, g.length + .1, STEP)]); S_xy.append(P); S_d.append(G[a][at(a, P)].astype('f8') - G[b][at(b, P)])
    if not S_xy: continue
    P, d = np.concatenate(S_xy), np.concatenate(S_d)
    if np.abs(d).max() < .02: continue
    t = cKDTree(P); x0, y0 = SECTORS[b]['box'][:2]; gy, gx = np.mgrid[0:G[b].shape[0], 0:G[b].shape[1]]; q = np.c_[gx.ravel() * STEP + x0, gy.ravel() * STEP + y0]; r, i = t.query(q, distance_upper_bound=R); m = np.isfinite(r); D_ = np.zeros(len(q)); D_[m] = d[i[m]] * (1 - r[m] / R); D_ = D_.reshape(G[b].shape)
    G[b] = (G[b] + D_).astype(G[b].dtype); np.save(F(b, 'H.npy'), G[b]); g = dict(np.load(F(b, 'ground.npz'))); V = g['P'].astype('f8'); u, v = ((V[:, 0] + OX - x0) / STEP).clip(0, D_.shape[1] - 1.001), ((V[:, 1] + OY - y0) / STEP).clip(0, D_.shape[0] - 1.001); i0, j0 = u.astype(int), v.astype(int); fu, fv = u - i0, v - j0
    V[:, 2] += (D_[j0, i0] * (1 - fu) + D_[j0, i0 + 1] * fu) * (1 - fv) + (D_[j0 + 1, i0] * (1 - fu) + D_[j0 + 1, i0 + 1] * fu) * fv; g['P'] = V.astype('f4'); np.savez(F(b, 'ground.npz'), **g); print(b, 'recousu, écart max', round(float(np.abs(d).max()), 2), 'm sur', int((np.abs(d) > .02).sum()), 'nœuds', flush=True)
