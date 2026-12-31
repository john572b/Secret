"""Outils communs : repère local, matières, accumulateur de géométrie."""
import json, math, os, pickle, numpy as np, mapbox_earcut as earcut, shapely
from shapely.geometry import Polygon, MultiPolygon, box

SECTORS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sectors.json'))); S_ = os.environ.get('SECT', 'c')
D0 = '/data/city/'; D = D0 if S_ == 'c' else f'{D0}{S_}/'                # données communes, données du secteur
OX, OY, OZ = 77250.0, 75000.0, 290.0                 # origine locale (LUREF, m)
X0, Y0, X1, Y1 = SECTORS[S_]['box']                  # rectangle du secteur
E0, N1 = X0 - 100, Y1 + 100                          # coin nord-ouest des relevés à 50 cm
GX0, GY0 = 76750, 74450                              # origine de la grille de carrés de 100 m
def zone_of(k): return shapely.union_all([box(GX0 + 100 * i, GY0 + 100 * j, GX0 + 100 * i + 100, GY0 + 100 * j + 100) for i, j in SECTORS[k]['cells']])
ZP = zone_of(S_)                                     # zone jouable du secteur
STEP = 2.0                                           # maille du relief (m)

LAYERS = ['asphalt', 'sett', 'sett_square', 'sidewalk', 'granite', 'ashlar', 'rustic', 'rampart', 'oldwall', 'plaster', 'slate',
          'grass', 'forest', 'cliff', 'ashlar_small', 'concrete', 'tiles', 'lawn', 'rubble', 'metal', 'copper', 'paint', 'water', 'asphalt_new', 'brick', 'bardage', 'tuile', 'panneau']            # les quatre dernières sont dessinées par src/shade.ts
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

# ouvrages : id OSM de l'axe, décalage de l'axe, demi-largeur, bords de chaussée gauche et droit
DECKS = {'glacis': [dict(k='rouge', id=9882486, dy=-1.6, half=13.5, kl=9.4, kr=11.0, ea=20, eb=8)], 'stade': [dict(k='esch', id=24387498, dy=0, half=7.4, kl=5.35, kr=5.35)], 'hollerich': [dict(k='merkels', id=50769119, dy=0, half=7.6, kl=5.45, kr=5.45)]}
DECK_WAYS = {9882486, 9882508, 24387498, 50769119}                                        # chaussées portées par ces tabliers
OVER = (103763124, 683461813, 683461812, 683461817, 490731378)                            # A1 au-dessus de la N1 : décor, non praticable
def spans(W):
    P = {i: np.array(p) for i, p, t, r in W}; o = []
    for d in DECKS.get(S_, ()): a, b = P[d['id']][0], P[d['id']][-1]; u = (b - a) / np.hypot(*(b - a)); v = np.array([u[1], -u[0]]); o.append((a + v * d['dy'] - u * d.get('ea', 0), b + v * d['dy'] + u * d.get('eb', 0), d))
    return o
def osm():
    if S_ == 'c': return pickle.load(open(D + 'osm.pkl', 'rb'))
    N, W, A = pickle.load(open(D0 + 'osm_all.pkl', 'rb')); m = 160; inb = lambda p: X0 - m < p[0] < X1 + m and Y0 - m < p[1] < Y1 + m
    return [n for n in N if inb(n[1])], [w for w in W if any(map(inb, w[1]))], [a for a in A if any(map(inb, a[1])) or shapely.box(X0, Y0, X1, Y1).intersects(Polygon(a[1]).buffer(0) if len(a[1]) > 3 else Polygon())]
def load(n): return dict(np.load(D + n + '.npz', allow_pickle=True))

# ---------------------------------------------------------------- nuit
MAST, LANT = np.array([1., .80, .56]), np.array([1., .62, .30])          # teintes des lampes
def lamps(voisins=()):
    """Lampadaires : position de la source, puissance (cd relatives), type. Mêmes formules que src/night.ts."""
    p = np.concatenate([np.load(D + 'props.npy')] + [q[(np.abs(q[:, 1] + OX - (X0 + X1) / 2) < (X1 - X0) / 2 + 40) & (np.abs(q[:, 2] + OY - (Y0 + Y1) / 2) < (Y1 - Y0) / 2 + 40)] for q in (np.load(f'{D0}{"" if k == "c" else k + "/"}props.npy') for k in voisins)]); a = p[p[:, 0] == 0]; b = p[p[:, 0] == 1]
    A = np.c_[a[:, 1] + 2.2 * np.cos(a[:, 4]) * a[:, 5], a[:, 2] + 2.2 * np.sin(a[:, 4]) * a[:, 5], a[:, 3] + 7.88 * a[:, 5]]; B = np.c_[b[:, 1:3], b[:, 3] + 3.27 * b[:, 5]]
    return np.r_[A, B].astype('f8'), np.r_[np.zeros(len(A), int), np.ones(len(B), int)]
def lampE(d, t):
    """Intensité / distance² pour d = source - point (n, 3)."""
    r2 = (d * d).sum(-1); r = np.sqrt(r2); c = d[..., 2] / np.maximum(r, 1e-6)                            # c > 0 : le point est sous la lampe
    k = np.where(t == 0, 150 * np.clip(c * 1.15 + .1, .03, 1), 24 * np.clip(.62 + .38 * c, .2, 1)); f = np.clip((34 - r) / 14, 0, 1); return k * f * f * (3 - 2 * f) / np.maximum(r2, .5)
def window_light(w):
    """Allumage des fenêtres, 0 (éteinte) à 255 : par logement, par plateau de bureau, par vitrine."""
    def h(*k): s = np.sin(sum(np.round(q) * m for q, m in zip(k, (12.9898, 78.233, 37.719)))) * 43758.5453; return s - np.floor(s)
    t = w[:, 7].astype(int); one = h(w[:, 0] * 10, w[:, 1] * 10, w[:, 2] * 10); flat = h(w[:, 0] / 6, w[:, 1] / 6, w[:, 2] / 3.2); fl = h(w[:, 0] / 22, w[:, 1] / 22, w[:, 2] / 3.4)
    p = np.select([(t == 3) | (t == 11), t == 4, t == 5, t == 7, t == 2, t == 12, t == 13], [np.where(fl < .42, .88, .10), .95, .45, .8, .5, 0., .97], np.where(flat < .5, .70, .10)); return np.where(one < p, 70 + 185 * h(w[:, 0] * 7, w[:, 1] * 7, w[:, 2] * 3), 0).astype(int)
