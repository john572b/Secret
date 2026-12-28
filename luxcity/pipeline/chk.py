"""Contrôle : la normale des sommets doit s'accorder au sens des triangles."""
from common import *
for k in ('ground', 'buildings', 'landmarks', 'decals'):
    m = load(k); I = m['I'].reshape(-1, 3); P, N = m['P'], m['N']; n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); a = np.linalg.norm(n, axis=1) / 2; b = (n * N[I].mean(1)).sum(1) < 0; print(k, len(I), 'faces inversées', int((b & (a > 1e-4)).sum()), 'aire', round(float(a[b].sum()), 1), 'par matière', {LAYERS[l]: int(c) for l, c in enumerate(np.bincount(m['M'][I[b & (a > 1e-4), 0]], minlength=24)) if c})
