"""Contrôle : voit-on à travers un bâtiment ? Un rayon parti de la rue qui entre dans une emprise sous le toit officiel doit rencontrer une surface."""
import numpy as np, shapely
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from scipy.ndimage import map_coordinates
from common import *
import pickle, sys
g = np.load(D + 'buildings.npz'); w = np.load(D + 'windows.npy'); up = np.array([0, 0, 1.]); u = np.stack([-w[:, 4], w[:, 3], 0 * w[:, 3]], -1); c = w[:, :3]; W, H = w[:, 5], w[:, 6]
q = np.stack([c - u * W[:, None] / 2, c + u * W[:, None] / 2, c + u * W[:, None] / 2 + up * H[:, None], c - u * W[:, None] / 2 + up * H[:, None]], 1).reshape(-1, 3); k = np.arange(len(w))[:, None] * 4
I0 = g['I'].reshape(-1, 3); core = np.abs(g['C'][I0[:, 0], :3] - [.05, .046, .042]).max(1) < 2e-3; I0 = I0[~core]   # le noyau intérieur ne compte pas : on juge les vraies façades
parts = [(g['P'], I0), (q, np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]))] + [(m['P'], m['I'].reshape(-1, 3)) for m in (np.load(D + 'ground.npz'), np.load(D + 'landmarks.npz'))]
off = np.cumsum([0] + [len(p) for p, _ in parts]); V = np.concatenate([p for p, _ in parts]).astype('f4'); T = np.concatenate([i + o for (_, i), o in zip(parts, off)]).astype('i4'); S = rs.EmbreeScene(); TriangleMesh(S, V, T)
foot = [f for f in pickle.load(open(D + 'foot.pkl', 'rb')) if not f.is_empty]; F = [shapely.affinity.translate(f.buffer(-1.2), -OX, -OY) for f in foot]; F = [f for f in F if f.area > 12]; mns = np.load(D + 'mns.npy').astype('f8') - OZ; mnt = np.load(D + 'mnt.npy').astype('f8') - OZ
samp = lambda A, x, y: map_coordinates(A, [(N1 - OY - y) * 2 - .5, (x + OX - E0) * 2 - .5], order=0, mode='nearest')
r = np.random.default_rng(3); P = []
for f in F:                                                                                    # points intérieurs, visés depuis l'extérieur
    b = f.bounds; n = int(min(60, 6 + f.area / 12)); x, y = r.uniform(b[0], b[2], n * 3), r.uniform(b[1], b[3], n * 3); m = shapely.contains_xy(f, x, y); P.append(np.c_[x, y][m][:n])
P = np.concatenate(P); h, z0 = samp(mns, *P.T), samp(mnt, *P.T); m = (h - z0 > 4) & shapely.contains_xy(ZP, P[:, 0] + OX, P[:, 1] + OY); dk_ = shapely.union_all([shapely.LineString([np.array(q['a']), np.array(q['a']) + np.array(q['u']) * q['L']]).buffer(q['half'] + 1) for q in pickle.load(open(D + 'land.pkl', 'rb'))['decks']] + [shapely.Polygon(np.array(q['out'][0])[:, :2]).buffer(2) for q in pickle.load(open(D + 'land.pkl', 'rb')).get('pdecks', [])] or [shapely.Point(0, 0).buffer(.1)]); m &= ~shapely.contains_xy(dk_, *P.T)      # maisons sous un pont : le relevé y donne la hauteur du tablier
P, h, z0 = P[m], h[m], z0[m]; K = 12; P3 = np.c_[np.repeat(P, K, 0), 0 * np.repeat(z0, K)]; P3[:, 2] = np.repeat(z0, K) + r.uniform(.6, .75, len(P3)) * np.repeat(h - z0, K) * r.uniform(.3, 1, len(P3)) + .8
rf = S.run(np.c_[P3[:, :2], 0 * P3[:, 2] + 300].astype('f4'), np.tile([[0, 0, -1.]], (len(P3), 1)).astype('f4'), query='DISTANCE'); P3 = P3[300 - rf > P3[:, 2] + .3]   # arbres et grues vus par le relevé de surface : hors volume
a = r.uniform(0, 2 * np.pi, len(P3)); d = np.c_[np.cos(a), np.sin(a), r.uniform(-.12, .02, len(a))]; d /= np.linalg.norm(d, axis=1, keepdims=True)
# du point intérieur vers l'extérieur : sans surface rencontrée sur 60 m, le bâtiment est ouvert de ce côté
q = S.run(P3.astype('f4'), d.astype('f4'), query='DISTANCE'); q = np.asarray(q['tfar'] if isinstance(q, dict) else q); hole = (q > 60) | (q < 0)
# grandes halles : la paroi peut être à plus de 60 m du point ; on compte alors depuis la sortie de l'emprise
FF = [shapely.affinity.translate(f, -OX, -OY) for f in foot]; tr = shapely.STRtree(FF)
for i in np.nonzero(hole & (q > 0))[0]:
    o_, d_ = P3[i, :2], d[i, :2]; h_ = np.hypot(*d_); ray = shapely.LineString([o_, o_ + d_ / h_ * 400]); own = tr.query(shapely.Point(o_), 'intersects')
    if len(own): e_ = max(float(((shapely.get_coordinates(ray.intersection(FF[j])) - o_) @ (d_ / h_)).max(initial=0)) for j in own); hole[i] = q[i] * h_ > e_ + 60 and ZP.buffer(-1).contains(shapely.Point(o_ + d_ / h_ * e_ + (OX, OY)))      # une paroi tournée hors de la zone n'est jamais vue
print('rayons', len(P3), 'sans paroi', int(hole.sum()), f'{100 * hole.mean():.2f} %'); B = np.round(P3[hole][:, :2] / 12).astype(int); u_, n_ = np.unique(B, axis=0, return_counts=True); o = np.argsort(-n_)[:12]; print([(tuple((u_[i] * 12).tolist()), int(n_[i])) for i in o]); assert hole.mean() < .004, 'bâtiments ouverts'
