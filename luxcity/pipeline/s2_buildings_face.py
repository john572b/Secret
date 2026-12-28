"""Plan moyen et aire d'une face de bâtiment."""
import numpy as np
def face(P):
    P = np.asarray(P, 'f8'); P = P[:-1] if np.allclose(P[0], P[-1]) else P; n = np.zeros(3)
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += np.cross(a - P[0], b - P[0])
    m = np.linalg.norm(n); return (P, n / m, m / 2) if m > 1e-6 else (P, None, 0)
