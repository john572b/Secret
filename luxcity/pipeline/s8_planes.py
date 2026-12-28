import numpy as np
def planes(a):
    """Tableau 2D → plans d'octets différenciés."""
    b = np.ascontiguousarray(a).view('u1').reshape(len(a), -1).T; d = np.empty_like(b); d[:, 0] = b[:, 0]; d[:, 1:] = b[:, 1:] - b[:, :-1]; return d.tobytes()
