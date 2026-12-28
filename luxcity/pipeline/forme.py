"""Modelage par surfaces implicites : lissages, maillage régularisé, découpes exactes, matières."""
import numpy as np, math
from shapely.geometry import Polygon
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
from common import *
W3 = np.ones(3)
def pl(x, *p): a = np.array(p); return np.interp(x, a[:, 0], a[:, 1])
def sp(*p):
    a = np.array(p); f = PchipInterpolator(a[:, 0], a[:, 1]); return lambda x: f(np.clip(x, a[0, 0], a[-1, 0]))
def smax(a, b, r): h = np.maximum(r - np.abs(a - b), 0) / r; return np.maximum(a, b) + h * h * r * .25
def smin(a, b, r): return -smax(-a, -b, r)
def poly2(P, r=0.):
    """Distance signée à un polygone (coins arrondis de rayon r)."""
    g = Polygon(P).buffer(0); g = g.buffer(-r).buffer(0) if r else g; g = max(g.geoms, key=lambda q: q.area) if hasattr(g, 'geoms') else g; A = np.asarray(g.exterior.coords); a, b = A[:-1], A[1:]; e = b - a; L2 = (e ** 2).sum(1)
    def f(u, v):
        u, v = np.broadcast_arrays(u, v); sh = u.shape; p = np.stack([u.ravel(), v.ravel()], -1); d = np.full(len(p), 1e9); ins = np.zeros(len(p), bool)
        for q, w, l in zip(a, e, L2):
            t = np.clip(((p - q) @ w) / max(l, 1e-12), 0, 1); d = np.minimum(d, ((p - q - t[:, None] * w) ** 2).sum(1)); q1 = q + w; c = (q[1] > p[:, 1]) != (q1[1] > p[:, 1]); ins ^= c & (p[:, 0] < (q1[0] - q[0]) * (p[:, 1] - q[1]) / np.where(c, q1[1] - q[1], 1) + q[0])
        return (np.where(ins, -1, 1) * np.sqrt(d) - r).reshape(sh)
    return f
def line2(P):
    A = np.asarray(P, 'f8'); a, e = A[:-1], np.diff(A, axis=0)
    def f(u, v, signed=False):
        p = np.stack([u, v], -1); d = np.full(len(p), 1e9)
        sg = np.ones(len(p))
        for q, w in zip(a, e): t = np.clip(((p - q) @ w) / (w @ w), 0, 1); m = ((p - q - t[:, None] * w) ** 2).sum(1); k = m < d; d = np.where(k, m, d); sg = np.where(k, np.sign(w[0] * (p[:, 1] - q[1]) - w[1] * (p[:, 0] - q[0])), sg)
        return np.sqrt(d) * (sg if signed else 1)
    return f
def grad(f, P, e=1e-3):
    g = np.stack([f(*(P + np.eye(3)[k] * e).T) - f(*(P - np.eye(3)[k] * e).T) for k in range(3)], -1); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def mc(f, lo, hi, h, proj=3):
    ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; g = np.meshgrid(*ax, indexing='ij', sparse=True); v = f(*g); V, T, _, _ = marching_cubes(np.broadcast_to(v, [len(a) for a in ax]).astype('f4'), 0.); V = V * h + np.array([a[0] for a in ax])
    # maillage régularisé puis reprojeté sur la surface exacte
    for k in range(proj):
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); c = np.bincount(E[:, 0], minlength=len(V)); m = np.stack([np.bincount(E[:, 0], V[E[:, 1], i], len(V)) for i in range(3)], -1) / np.maximum(c, 1)[:, None]; n = grad(f, V); d = m - V; d -= (d * n).sum(1, keepdims=True) * n; V = V + d * (.5 if k < proj - 1 else 0); n = grad(f, V); V = V - n * np.clip(f(*V.T), -.01, .01)[:, None]
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); n = grad(f, V)
    if (fn * n[T].sum(1)).sum() < 0: T = T[:, ::-1]
    return V, T.astype('i8')
LOCK = [None]
def cut(V, T, f, eps=3e-4):
    """Coupe les triangles le long de f = 0 ; les sommets libres tout proches sont ramenés sur la ligne (pas d'éclats)."""
    if LOCK[0] is not None and len(LOCK[0]) <= len(V):
        lk = np.r_[LOCK[0], np.zeros(len(V) - len(LOCK[0]), bool)]; f = np.array(f, 'f8'); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); a, b = E.T; k = (f[a] * f[b] < 0) & ~lk[a] & (np.abs(f[a]) < .22 * np.abs(f[a] - f[b])); a, b = a[k], b[k]; t = f[a] / (f[a] - f[b]); u, i = np.unique(a, return_index=True); V = V.copy(); V[u] = V[u] + (V[b[i]] - V[u]) * t[i][:, None]; f[u] = 0
        lk |= np.abs(f) < eps; LOCK[0] = lk
    s = np.where(np.abs(f) < eps, 0, np.sign(f)).astype(int); S = s[T]; E = np.stack([S[:, 0] * S[:, 1] < 0, S[:, 1] * S[:, 2] < 0, S[:, 2] * S[:, 0] < 0], 1); k = E.any(1)
    if not k.any(): return V, T
    Tk, Ek = T[k], E[k]; e = np.concatenate([Tk[:, [i, (i + 1) % 3]][Ek[:, i]] for i in range(3)]); e = np.unique(np.sort(e, 1), axis=0); a, b = e.T; t = f[a] / (f[a] - f[b]); nv = V[a] + (V[b] - V[a]) * t[:, None]; key = {(int(p), int(q)): len(V) + i for i, (p, q) in enumerate(e)}; g = lambda p, q: key[(p, q) if p < q else (q, p)]; out = []
    for t3, ee in zip(Tk.tolist(), Ek.tolist()):
        n = sum(ee)
        if n == 1: i = ee.index(True); p, q, r = t3[i], t3[(i + 1) % 3], t3[(i + 2) % 3]; m = g(p, q); out += [(p, m, r), (m, q, r)]
        else: i = (ee.index(False) + 2) % 3; p, q, r = t3[i], t3[(i + 1) % 3], t3[(i + 2) % 3]; m, o = g(p, q), g(r, p); out += [(p, m, o), (m, q, r), (m, r, o)]
    LOCK[0] = None if LOCK[0] is None else np.r_[LOCK[0], np.ones(len(nv), bool)]; return np.concatenate([V, nv]), np.concatenate([T[~k], np.array(out, 'i8')])
def refine(V, T, m, f):
    """Subdivise les triangles marqués (raccord conforme avec les voisins) et reprojette les nouveaux sommets."""
    E = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), 2); n = len(V); K = E[..., 0] * n + E[..., 1]; u = np.unique(K[m]); mk = np.isin(K, u); id_ = np.searchsorted(u, K) + n; id_[~mk] = -1; nv = (V[u // n] + V[u % n]) / 2
    for _ in range(3): nv = nv - grad(f, nv) * np.clip(f(*nv.T), -.01, .01)[:, None]
    c = mk.sum(1); out = [T[c == 0]]; t, i = T[c == 3], id_[c == 3]; out += [np.stack(q, 1) for q in ((t[:, 0], i[:, 0], i[:, 2]), (i[:, 0], t[:, 1], i[:, 1]), (i[:, 2], i[:, 1], t[:, 2]), (i[:, 0], i[:, 1], i[:, 2]))]
    for k in range(3):
        a_, b_, c_ = k, (k + 1) % 3, (k + 2) % 3; q = (c == 1) & mk[:, a_]; t, i = T[q], id_[q]; out += [np.stack((t[:, a_], i[:, a_], t[:, c_]), 1), np.stack((i[:, a_], t[:, b_], t[:, c_]), 1)]
        q = (c == 2) & ~mk[:, c_]; t, i = T[q], id_[q]; out += [np.stack((t[:, a_], i[:, a_], t[:, c_]), 1), np.stack((i[:, a_], t[:, b_], i[:, b_]), 1), np.stack((i[:, a_], i[:, b_], t[:, c_]), 1)]
    return np.concatenate([V, nv]), np.concatenate(out)
# matières : (rgb linéaire, rugosité, métal, émission, peinture)
c_ = srgb; M = dict(paint=(W3, .30, .25, 0, 1), red=(c_('#c01219'), .28, .1, 0, 0), gloss=(W3 * .0045, .10, .0, 0, 0), satin=(W3 * .012, .42, .0, 0, 0), matte=(W3 * .010, .85, 0, 0, 0), gap=(W3 * .003, .9, 0, 0, 0), well=(W3 * .008, .95, 0, 0, 0), drl=(np.array([1., .97, .92]), .1, 0, .22, 0), lens=(W3 * .010, .04, .2, 0, 0), chrome=(W3 * .55, .12, 1, 0, 0), bulb=(np.array([.9, .95, 1.]), .1, .2, .03, 0),
         tail=(c_('#6d0509'), .12, 0, .012, 0), lit=(c_('#ff1a10'), .12, 0, .06, 0), refl=(c_('#a8101a'), .15, 0, .01, 0), blade=(c_('#c8201c'), .35, 0, 0, 0), glass=(W3 * .010, .03, 0, 0, 0), pano=(W3 * .004, .04, 0, 0, 0), plate=(c_('#f2c21a'), .5, 0, 0, 0), ink=(W3 * .01, .5, 0, 0, 0), eu=(c_('#123a9c'), .5, 0, 0, 0), white=(W3 * .8, .4, 0, 0, 0), mirror=(W3 * .75, .02, 1, 0, 0),
         trim=(W3 * .045, .8, 0, 0, 0), trim2=(W3 * .075, .7, 0, 0, 0), knit=(W3 * .055, .9, 0, 0, 0), seat=(W3 * .05, .55, 0, 0, 0), redknit=(c_('#b5352b'), .85, 0, 0, 0), rubber=(W3 * .011, .88, 0, 0, 0), alu=(W3 * .6, .22, 1, 0, 0), dark=(W3 * .010, .22, .1, 0, 0), caliper=(c_('#c4141a'), .35, .1, 0, 0), disc=(W3 * .35, .3, 1, 0, 0), scr=(W3 * .004, .06, 0, 0, 0), ui=(W3 * .9, .3, 0, .03, 0), uir=(c_('#ff4a30'), .3, 0, .03, 0))
def col(names): return np.array([[*M[n][0], *M[n][1:], 0] for n in names], 'f8')
OUT = {k: [] for k in ('body', 'glass', 'wheel', 'steer', 'lite')}
def emit(to, V, N, T, mat):
    P = V[T].reshape(-1, 3); Q = N if len(N) == len(P) else N[T].reshape(-1, 3); C = np.repeat(col(mat if len(mat) == len(T) else [mat] * len(T)) if not isinstance(mat, str) else np.tile(col([mat]), (len(T), 1)), 3, 0); OUT[to].append((P, Q, C))
def split_normals(V, T, Nv, lim=.86):
    """Normales lisses de la surface, sauf sur les arêtes vives créées par les reliefs."""
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); q = Nv[T]; d = (q * fn[:, None]).sum(-1); return np.where((d < lim)[..., None], fn[:, None], q).reshape(-1, 3)
def solid(to, f, lo, hi, h, mat, sym=False, paintf=None, cuts=()):
    V, T = mc(f, lo, hi, h, 3)
    for q in cuts: V, T = cut(V, T, q(V))
    N = grad(f, V)
    for k in ((1, -1) if sym else (1,)):
        q = V * (k, 1, 1); n = N * (k, 1, 1); t = T if k > 0 else T[:, ::-1]; emit(to, q, n, t, paintf(V[T].mean(1)) if paintf else mat)
def rbox(c, h, r): c, h = np.array(c), np.array(h) - r; return lambda x, y, z: (lambda q: np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r)([np.abs(x - c[0]) - h[0], np.abs(y - c[1]) - h[1], np.abs(z - c[2]) - h[2]])
def tilt(f, o, a):
    """Rotation autour de l'axe latéral passant par o = (s, z)."""
    ca, sa = math.cos(a), math.sin(a); return lambda x, y, z: f(x, o[0] + (y - o[0]) * ca + (z - o[1]) * sa, o[1] - (y - o[0]) * sa + (z - o[1]) * ca)
def G2(to, G, mats=None):
    m = G.merged(); i = m['I']; C = np.c_[m['C'][i][:, :3], m['C'][i][:, 3], np.where(m['M'][i] == L['metal'], .85, 0.), 0 * i, 0 * i, 0 * i]; OUT[to].append((m['P'][i], m['N'][i], C))
