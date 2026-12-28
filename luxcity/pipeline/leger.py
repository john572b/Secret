"""Allège les tuiles avant l'écriture des lots : le jeu refait les mêmes prédictions (`mesh` dans src/world.ts).
Sol : hauteur = écart au relief déjà chargé, plan arrondi à 1,6 cm, index comptés depuis le plus haut sommet vu. Bâtiments : v = écart à la hauteur.
Lumière : rouge et bleu relatifs au vert ; le grain du lancer de rayons est retenu sous un seuil invisible."""
import gzip, numpy as np, deflate
from numba import njit
gz = lambda b: deflate.gzip_compress(bytes(b), 12)
@njit(cache=True)
def tient(x, t):
    """Garde la valeur précédente tant que l'écart reste sous t."""
    o = x.copy()
    for i in range(1, len(x)):
        if abs(x[i] - o[i - 1]) <= t: o[i] = o[i - 1]
    return o
def plans(B, o, n, s): return np.cumsum(B[o:o + s * n].reshape(s, n), axis=1, dtype='u1')
def delta(p): d = p.copy(); d[:, 1:] = p[:, 1:] - p[:, :-1]; return d.tobytes()
def lumiere(v, tg, tc, ts):
    r, g0, b, s = v.astype('i2'); g = tient(g0, tg); c = [np.clip(g + tient(x - g, tc), 0, 255) for x in (r, b)]; t = tient(s, ts)                 # jamais hors de 0..255 : un noir ne revient pas en rouge
    assert max(abs(c[0] - r).max(initial=0), abs(c[1] - b).max(initial=0)) <= tc and abs(g - g0).max(initial=0) <= tg and abs(t - s).max(initial=0) <= ts; return np.stack([c[0] - g, g, c[1] - g, t]).astype('u1')
def zigzag(e): e = ((e + 32768) & 65535) - 32768; return ((e << 1) ^ (e >> 31)).astype('u2')
def pred(x, y, c, h):
    """Hauteur du relief (page de 51 × 51, float32) sous un sommet, en 1/256 m autour du centre de la tuile."""
    a = np.clip((x / 256 + 50) / 2, 0, 49.9999); b = np.clip((y / 256 + 50) / 2, 0, 49.9999); i, j = a.astype(int), b.astype(int); u, v = a - i, b - j; h = h.reshape(51, 51).astype('f8'); return np.floor(((h[j, i] * (1 - u) + h[j, i + 1] * u) * (1 - v) + (h[j + 1, i] * (1 - u) + h[j + 1, i + 1] * u) * v - c[2]) * 256 + .5).astype('i4')
def tuile(a):
    r, jour, nuit, H = a; B, K = (np.frombuffer(gzip.decompress(x), 'u1') for x in (jour, nuit)); B2, K2 = bytearray(B.tobytes()), bytearray(K.tobytes())
    for m in r['m']:
        n, o = m['n'], m['v']; v = plans(B, o, n, 24); p = v[:6].T.copy().view('<i2').astype('i4')
        if m['g'] == 'g':
            q = np.clip(np.round(p[:, :2] / 4) * 4, -32768, 32764).astype('<i2'); v[:4] = q.copy().view('u1').reshape(n, 4).T; e = p[:, 2] - (pred(q[:, 0].astype('f8'), q[:, 1].astype('f8'), r['c'], H) if H is not None else 0); v[4:6] = zigzag(e).view('u1').reshape(n, 2).T
            for c in range(6, 9): v[c] = tient(v[c].astype('i1').astype('i2'), 1).astype('i1').view('u1')
            x = plans(B, m['x'], m['i'], 4).T.copy().view('<u4')[:, 0].astype('i8'); i = np.cumsum((x >> 1) ^ -(x & 1)); t = np.maximum.accumulate(np.r_[-1, i])[:-1] + 1 - i; assert t.min() >= 0; B2[m['x']:m['x'] + 4 * m['i']] = t.astype('<u4').view('u1').reshape(-1, 4).T.tobytes()
        else:
            w = v[12:14].T.copy().view('<u2')[:, 0].astype('i4'); v[12:14] = ((w - p[:, 2]) & 65535).astype('<u2').view('u1').reshape(n, 2).T; v[18:22] = lumiere(v[18:22], 3, 3, 8)
            K2[m['k']:m['k'] + 4 * n] = delta(lumiere(plans(K, m['k'], n, 4), 2, 2, 6))
        B2[o:o + 24 * n] = delta(v)
    return gz(B2), gz(K2)
