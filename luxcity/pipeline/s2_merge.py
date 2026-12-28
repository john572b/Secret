"""Réunit les parts produites en parallèle par s2_buildings.py."""
import pickle, os, numpy as np
from common import *
q = [pickle.load(open(D + f'bpart{k}.pkl', 'rb')) for k in range(4)]; m = {}; n = 0; I = []
for g, w, i in q: I.append(g['I'] + n); n += len(g['P'])
for k in 'PNUMC': m[k] = np.concatenate([g[k] for g, _, _ in q])
m['I'] = np.concatenate(I).astype('u4'); np.savez(D + 'buildings.npz', **m); w = np.concatenate([w for _, w, _ in q]); np.save(D + 'windows.npy', w); pickle.dump(sum((i for _, _, i in q), []), open(D + 'binfo.pkl', 'wb')); print(n, 'sommets', len(m['I']) // 3, 'triangles', len(w), 'ouvertures', np.bincount(w[:, 7].astype(int)))
