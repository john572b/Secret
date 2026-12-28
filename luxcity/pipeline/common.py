"""Outils communs : repère local, matières, accumulateur de géométrie."""
import math, pickle, numpy as np, mapbox_earcut as earcut, shapely
from shapely.geometry import Polygon, MultiPolygon, box

D = '/data/city/'
OX, OY, OZ = 77250.0, 75000.0, 290.0                 # origine locale (LUREF, m)
X0, Y0, X1, Y1 = 76750, 74450, 77950, 75550          # zone jouable
STEP = 2.0                                           # maille du relief (m)

LAYERS = ['asphalt', 'sett', 'sett_square', 'sidewalk', 'granite', 'ashlar', 'rustic', 'rampart', 'oldwall', 'plaster', 'slate',
          'grass', 'forest', 'cliff', 'ashlar_small', 'concrete', 'tiles', 'lawn', 'rubble', 'metal', 'copper', 'paint', 'water', 'asphalt_new']
L = {n: i for i, n in enumerate(LAYERS)}

def srgb(h):
    """'#rrggbb' → couleur linéaire."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

class Geo:
    """Triangles : position (E, N, Z locaux), normale, uv en mètres, matière, teinte linéaire."""
    def __init__(s): s.P, s.N, s.U, s.M, s.C, s.I, s.n = [], [], [], [], [], [], 0
    def add(s, P, N, U, layer, tint, I, rough=1.0):
        P = np.asarray(P, 'f8').reshape(-1, 3); k = len(P)
        if not k: return
        N = np.asarray(N, 'f8'); N = np.broadcast_to(N, (k, 3)); s.P.append(P); s.N.append(N); U = np.asarray(U, 'f8').reshape(-1, 2); s.U.append(U - np.round(U.mean(0) / 16) * 16)          # les tuiles de texture divisent 16 m
        s.M.append(np.broadcast_to(np.asarray(layer, 'u1'), (k,))); c = np.empty((k, 4)); c[:, :3] = tint; c[:, 3] = rough; s.C.append(c)
        s.I.append(np.asarray(I, 'i8').reshape(-1) + s.n); s.n += k
    def quad(s, a, b, c, d, layer, tint, uv=None, rough=1.0, n=None):
        """a,b,c,d en sens direct vu de l'extérieur ; uv métriques par défaut."""
        a, b, c, d = (np.asarray(q, 'f8') for q in (a, b, c, d))
        if n is None:
            n = np.cross(c - a, d - b); m = np.linalg.norm(n)
            if m < 1e-9: return
            n = n / m
        if uv is None: w = np.linalg.norm(b - a); h = np.linalg.norm(d - a); u0 = a[0] * .71 + a[1] * .71; uv = [(u0, 0), (u0 + w, 0), (u0 + w, h), (u0, h)]
        s.add([a, b, c, d], n, uv, layer, tint, [0, 1, 2, 0, 2, 3], rough)
    def box(s, o, ax, ay, az, layer, tint, rough=1.0, skip=''):
        """Boîte : centre de la base o, demi-axes ax, ay, hauteur az."""
        o, ax, ay, az = (np.asarray(q, 'f8') for q in (o, ax, ay, az)); p = lambda i, j, k: o + i * ax + j * ay + k * az
        F = {'f': ((-1, -1), (1, -1)), 'r': ((1, -1), (1, 1)), 'k': ((1, 1), (-1, 1)), 'l': ((-1, 1), (-1, -1))}
        for f, (q, r) in F.items():
            if f not in skip:
                z = o[2]; w = np.linalg.norm(p(*r, 0) - p(*q, 0)); h = np.linalg.norm(az); s.quad(p(*q, 0), p(*r, 0), p(*r, 1), p(*q, 1), layer, tint, [(0, z), (w, z), (w, z + h), (0, z + h)], rough)
        if 't' not in skip: s.quad(p(-1, -1, 1), p(1, -1, 1), p(1, 1, 1), p(-1, 1, 1), layer, tint, None, rough)
        if 'b' not in skip: s.quad(p(-1, 1, 0), p(1, 1, 0), p(1, -1, 0), p(-1, -1, 0), layer, tint, None, rough)
    def lathe(s, o, prof, layer, tint, seg=12, rough=1.0, scale=(1, 1), rot=0, smooth=True):
        """Révolution d'un profil [(rayon, z)...]."""
        o = np.asarray(o, 'f8'); a = np.arange(seg + 1) / seg * 2 * math.pi + rot; ca, sa = np.cos(a) * scale[0], np.sin(a) * scale[1]
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            dr, dz = r1 - r0, z1 - z0; m = math.hypot(dr, dz)
            if m < 1e-9: continue
            if smooth:
                P = np.concatenate([np.stack([ca * r, sa * r, np.full(seg + 1, z)], -1) for r, z in ((r0, z0), (r1, z1))]) + o
                N = np.tile(np.stack([np.cos(a) * dz / m, np.sin(a) * dz / m, np.full(seg + 1, -dr / m)], -1), (2, 1)); u = a * max(r0, r1); U = np.concatenate([np.stack([u, np.full(seg + 1, v)], -1) for v in (z0 + o[2], z0 + o[2] + m)])
                i = np.arange(seg); T = np.stack([i, i + 1, i + seg + 2, i, i + seg + 2, i + seg + 1], -1); s.add(P, N, U, layer, tint, T, rough)
            else:
                for i in range(seg):
                    q = lambda k, r, z: o + (ca[k] * r, sa[k] * r, z); w = (a[i + 1] - a[i]) * max(r0, r1)
                    s.quad(q(i, r0, z0), q(i + 1, r0, z0), q(i + 1, r1, z1), q(i, r1, z1), layer, tint, [(i * w, z0), (i * w + w, z0), (i * w + w, z0 + m), (i * w, z0 + m)], rough)
    def poly(s, pg, f, n, uv, layer, tint, rough=1.0):
        """Polygone plan : f(xy)->pos, uv(xy)->uv."""
        for g in (pg.geoms if hasattr(pg, 'geoms') else [pg]):
            if g.geom_type != 'Polygon' or g.area < 1e-4: continue
            v, t = tri(g)
            if len(t): s.add(f(v), n, uv(v), layer, tint, t, rough)
    def merged(s):
        c = lambda a, w: np.concatenate(a) if a else np.zeros((0,) + w)
        P, N, I = c(s.P, (3,)), c(s.N, (3,)), c(s.I, ()).astype('i8').reshape(-1, 3); k = (np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]) * N[I].sum(1)).sum(1) < 0; I[k] = I[k][:, ::-1]; s.I = [I.reshape(-1)]   # la normale fait foi
        return dict(P=c(s.P, (3,)).astype('f4'), N=c(s.N, (3,)).astype('f4'), U=c(s.U, (2,)).astype('f4'), M=c(s.M, ()).astype('u1'), C=c(s.C, (4,)).astype('f4'), I=c(s.I, ()).astype('u4'))
    def save(s, name): m = s.merged(); np.savez(D + name + '.npz', **m); print(name, len(m['P']), 'sommets', len(m['I']) // 3, 'triangles', flush=True)

def tri(g):
    """Triangule un polygone avec trous, sens direct."""
    r = [np.asarray(g.exterior.coords)[:-1, :2]] + [np.asarray(i.coords)[:-1, :2] for i in g.interiors]; v = np.concatenate(r).astype('f8')
    t = earcut.triangulate_float64(v, np.cumsum([len(q) for q in r]).astype('u4')).reshape(-1, 3).astype('i8')
    if len(t):
        a = v[t]; k = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); t[k < 0] = t[k < 0][:, ::-1]; t = t[np.abs(k) > 1e-7]
    return v, t

class Height:
    """Relief à maille régulière ; interpolation bilinéaire identique au rendu et à la physique."""
    def __init__(s, g): s.g = g
    def __call__(s, e, n):
        x = np.clip((np.asarray(e, 'f8') - X0) / STEP, 0, s.g.shape[1] - 1.000001); y = np.clip((np.asarray(n, 'f8') - Y0) / STEP, 0, s.g.shape[0] - 1.000001)
        i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; g = s.g
        return (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b

def osm(): return pickle.load(open(D + 'osm.pkl', 'rb'))
def load(n): return dict(np.load(D + n + '.npz', allow_pickle=True))
