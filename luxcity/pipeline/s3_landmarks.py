"""Monuments modélisés à la main : Pont Adolphe, Viaduc, Gëlle Fra, statue équestre, kiosque ; remparts ; rails et marquages."""
import numpy as np, pickle, shapely, math, json
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from skimage.measure import marching_cubes
from common import *
CENTRE = S_ == 'c'
gr = pickle.load(open(D + 'ground.pkl', 'rb')); H = np.load(D + 'H.npy').astype('f8'); hf = Height(H); N, W, A = osm(); foot = pickle.load(open(D + 'foot.pkl', 'rb')); G = Geo(); K = Geo(); COL = []; LAMP = []
STONE, RING, COPE, DARK = srgb('#c0a67c'), srgb('#cdb78f'), srgb('#d3c5a6'), srgb('#8f7d60')

class Span:
    """Repère d'ouvrage : s le long de l'axe, y à droite, z vertical."""
    def __init__(s, a, b): a, b = np.array(a) - (OX, OY), np.array(b) - (OX, OY); s.a = a; s.L = np.linalg.norm(b - a); s.u = (b - a) / s.L; s.v = np.array([s.u[1], -s.u[0]])
    def __call__(s, x, y, z): return np.stack(np.broadcast_arrays(s.a[0] + s.u[0] * x + s.v[0] * y, s.a[1] + s.u[1] * x + s.v[1] * y, z), -1).astype('f8')
    def n(s, x, y, z=0): return np.array([s.u[0] * x + s.v[0] * y, s.u[1] * x + s.v[1] * y, z])

def extrude(B, pg, y0, y1, layer, tint, soffit=None, grid=3.0, caps=(1, 1)):
    """Polygone (s, z) extrudé de y0 à y1 : joues finement maillées, intrados lissé."""
    for g in (pg.geoms if hasattr(pg, 'geoms') else [pg]):
        if g.geom_type != 'Polygon' or g.area < .02: continue
        a, b, c, d = g.bounds; xs = np.arange(math.floor(a / grid) * grid, c, grid); zs = np.arange(math.floor(b / grid) * grid, d, grid); X, Y = np.meshgrid(xs, zs); shapely.prepare(g)
        for q in shapely.intersection(g, shapely.box(X.ravel(), Y.ravel(), X.ravel() + grid, Y.ravel() + grid)):
            for p in (q.geoms if hasattr(q, 'geoms') else [q]):
                if p.geom_type != 'Polygon' or p.area < 1e-3: continue
                v, t = tri(p)
                if not len(t): continue
                if caps[0]: G.add(B(v[:, 0], y0, v[:, 1]), B.n(0, -1), v, layer, tint, t[:, ::-1])
                if caps[1]: G.add(B(v[:, 0], y1, v[:, 1]), B.n(0, 1), v, layer, tint, t)
        for r in [g.exterior] + list(g.interiors):
            r = np.asarray(shapely.segmentize(LineString(r.coords), 3.0).coords); 
            if Polygon(r).exterior.is_ccw != (r is not None and True): r = r[::-1]
            hole = not Polygon(r).representative_point().within(g) and len(r) > 3 and not g.exterior.equals(LineString(r)); e = r[1:] - r[:-1]; l = np.hypot(*e.T); k = l > 1e-6; p0, p1, e, l = r[:-1][k], r[1:][k], e[k], l[k]; n = np.stack([e[:, 1], -e[:, 0]], -1) / l[:, None]
            m = (p0 + p1) / 2 + n * .01
            if shapely.contains_xy(g, *m[len(m) // 2]): n = -n
            pv, nx = np.roll(n, 1, 0), np.roll(n, -1, 0); n0 = np.where(((n * pv).sum(-1) > .8)[:, None], n + pv, n); n1 = np.where(((n * nx).sum(-1) > .8)[:, None], n + nx, n); u = np.cumsum(l) - l; ny = max(1, int(abs(y1 - y0) / 3)); Y_ = np.linspace(y0, y1, ny + 1)
            for i in range(len(p0)):
                na, nb = (q / np.linalg.norm(q) for q in (n0[i], n1[i]))
                for ya, yb in zip(Y_[:-1], Y_[1:]):
                    P = B(np.array([p0[i, 0], p1[i, 0], p1[i, 0], p0[i, 0]]), np.array([ya, ya, yb, yb]), np.array([p0[i, 1], p1[i, 1], p1[i, 1], p0[i, 1]])); Nn = np.array([B.n(q[0], 0, q[1]) for q in (na, nb, nb, na)]); t = [0, 1, 2, 0, 2, 3]
                    if np.cross(P[1] - P[0], P[2] - P[0]) @ Nn[0] < 0: t = [0, 2, 1, 0, 3, 2]
                    G.add(P, Nn, [(u[i], ya), (u[i] + l[i], ya), (u[i] + l[i], yb), (u[i], yb)], soffit or layer, tint * .96, t)
def arc(cx, cz, r, a0=0, a1=math.pi, n=40): t = np.linspace(a0, a1, n); return np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], -1)
def archway(cx, half, spring, zlow, n=24): return Polygon(np.concatenate([[(cx + half, zlow)], arc(cx, spring, half, n=n), [(cx - half, zlow)]]))
def strip(B, s0, s1, y0, y1, z, layer, tint, step=3.0, dz=0):
    S = np.linspace(s0, s1, max(2, int((s1 - s0) / step) + 1)); P = np.concatenate([B(S, y0, z(S) + dz), B(S, y1, z(S) + dz)]); n = len(S); i = np.arange(n - 1); G.add(P, [0, 0, 1], np.concatenate([np.stack([S, S * 0 + y0], -1), np.stack([S, S * 0 + y1], -1)]), layer, tint, np.stack([i, i + n + 1, i + n, i, i + 1, i + n + 1], -1))
    return P
def rail(B, s0, s1, z, prof, layer, tint, step=3.0):
    """Profil (y, dz) balayé le long de l'ouvrage."""
    S = np.linspace(s0, s1, max(2, int((s1 - s0) / step) + 1)); n = len(S)
    for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
        d = np.array([yb - ya, zb - za]); m = np.hypot(*d)
        if m < 1e-6: continue
        nn = B.n(0, -d[1] / m, d[0] / m); P = np.concatenate([B(S, ya, z(S) + za), B(S, yb, z(S) + zb)]); i = np.arange(n - 1); G.add(P, nn, np.concatenate([np.stack([S, S * 0 + za + ya], -1), np.stack([S, S * 0 + za + ya + m], -1)]), layer, tint, np.stack([i, i + n, i + n + 1, i, i + n + 1, i + 1], -1))
def deckrails(B, s0, s1, z, e, corb=1.25):
    """Corniche à modillons, garde-corps en pierre et couronnement, des deux côtés."""
    for sg in (-1, 1):
        o = [(e - .55, -1.15), (e - .4, -1.15), (e - .4, -.75), (e - .15, -.6), (e + .1, -.45), (e + .1, -.2), (e, -.15), (e, .95), (e + .06, .97), (e + .06, 1.12), (e - .42, 1.12), (e - .42, .97), (e - .36, .95), (e - .36, .1)]; q = [(y * sg, h) for y, h in o]; rail(B, s0, s1, z, q[::-1] if sg > 0 else q, L['ashlar'], COPE)
        for s in np.arange(s0 + .6, s1 - .3, corb): G.box(B(s, sg * (e - .28), float(z(np.array(s))) - 1.12), B.n(.2, 0), B.n(0, .3), [0, 0, .5], L['ashlar'], COPE * .92, skip='t')
        for s in np.arange(s0 + 2, s1, 6.0): G.box(B(s, sg * (e - .18), float(z(np.array(s))) - .1), B.n(.32, 0), B.n(0, .26), [0, 0, 1.34], L['ashlar'], COPE)

def sills(B, zf, zones):
    for s0, sg in ((0., -1), (B.L, 1)):
        for ya, yb, la, ti, dz in zones:
            Y = np.linspace(ya, yb, max(2, int(abs(yb - ya) / .5) + 1)); m = len(Y); a = B(s0 - sg * .15, Y, float(zf(s0)) + dz + .004); e = B(s0 + sg * 1.3, Y, 0); e[:, 2] = hf(e[:, 0] + OX, e[:, 1] + OY) + dz - .004
            q = np.arange(m - 1); I_ = np.stack([q, q + m, q + m + 1, q, q + m + 1, q + 1], -1); G.add(np.concatenate([a, e]), [0, 0, 1], np.concatenate([np.stack([Y * 0, Y], -1), np.stack([Y * 0 + 1.45, Y], -1)]), L[la], srgb(ti), I_)
if CENTRE:
    # ================= PONT ADOLPHE
    B = Span(*gr['adolphe']); Ln = B.L; z0, z1 = float(hf(*(gr['adolphe'][0] - (B.u * 1)))), float(hf(*(gr['adolphe'][1] + (B.u * 1)))); zd = lambda s: z0 + (z1 - z0) * np.asarray(s, 'f8') / Ln + .35 * np.sin(np.pi * np.clip(np.asarray(s, 'f8') / Ln, 0, 1)); sc = Ln / 2; print('Pont Adolphe', round(Ln, 1), 'm, tablier', round(z0 + OZ, 2), round(z1 + OZ, 2), 'vallée', round(float(hf(*(gr['adolphe'][0] + B.u * sc))) + OZ, 1))
    top_ = float(zd(sc)) - 1.1; crown = top_ - 1.5; half, rise = 42.32, 31.0; R0 = (half ** 2 + rise ** 2) / (2 * rise); cz = crown - R0; spring = crown - rise
    a_ = math.asin((spring - cz) / R0); intr = arc(sc, cz, R0, a_, math.pi - a_, 72); low = -46
    face = Polygon([(-1, low), (Ln + 1, low), (Ln + 1, float(zd(Ln)) - 1.1), (sc, top_), (-1, float(zd(0)) - 1.1)]); main_ = Polygon(np.concatenate([[(sc + half, low)], intr, [(sc - half, low)]])); holes = [main_]
    extr = lambda s: cz + (R0 + 1.5) * np.sqrt(np.maximum(0, 1 - ((s - sc) / (R0 + 1.5 + .9)) ** 2))
    for sg in (-1, 1):
        for k in range(4):
            c = sc + sg * (20.6 + 6.55 * k); r = 2.72; t = top_ - 1.55 - r; b = max(float(extr(np.array(c - r))), float(extr(np.array(c + r))), low); lo = Polygon([(c - r, float(extr(np.array(c - r))) + .15), (c + r, float(extr(np.array(c + r))) + .15), (c + r, 60), (c - r, 60)]); holes.append(archway(c, r, t, low).intersection(lo))
        c = sc + sg * (half + 6.4 + 10.8); holes.append(archway(c, 10.8, top_ - 3.0 - 10.8, low, 36))
    pg = face.difference(unary_union(holes)); ring = Polygon(np.concatenate([arc(sc, cz, R0 + 1.45, a_ + .01, math.pi - a_ - .01, 72), intr[::-1]]))
    for y0, y1 in ((-8.9, -3.2), (3.2, 8.9)):
        extrude(B, pg, y0, y1, L['ashlar'], STONE, L['ashlar']); extrude(B, ring, y0 - .14, y1 + .14, L['ashlar'], RING, L['ashlar'])
        for h in holes[1:]:
            o = shapely.LineString(np.asarray(h.exterior.coords)).buffer(.42).difference(h).intersection(box(*(lambda b: (b[0] - 1, b[3] - (b[2] - b[0]) / 2 - .4, b[2] + 1, b[3] + 1))(h.bounds))); extrude(B, o, y0 - .1, y1 + .1, L['ashlar'], RING)
    for sg in (-1, 1):                                                                             # piles-culées saillantes
        for y in (-1, 1):
            s = sc + sg * (half + 3.2)
            for w, d, a, b in ((2.9, 1.2, low, spring + 3), (2.5, .85, spring + 3, top_ - 3.4), (2.8, 1.15, top_ - 3.4, top_ - 2.8), (2.5, .95, top_ - 2.8, top_ + .3)): G.box(B(s, y * 8.9, a), B.n(w, 0), B.n(0, d), [0, 0, b - a], L['rustic'] if b < spring + 4 else L['ashlar'], STONE if w != 2.8 else RING)
            for k in range(5): G.box(B(s - 2 + k, y * 10.0, top_ - 4.6), B.n(.22, 0), B.n(0, .22), [0, 0, 1.25], L['ashlar'], RING)
    S = np.linspace(0, Ln, 53); G.quad(B(0, -9, zd(0) - 1.12), B(Ln, -9, zd(Ln) - 1.12), B(Ln, 9, zd(Ln) - 1.12), B(0, 9, zd(0) - 1.12), L['concrete'], srgb('#8d8576'), [(0, 0), (Ln, 0), (Ln, 18), (0, 18)], n=[0, 0, -1])
    strip(B, 0, Ln, 7.35, .1, zd, L['asphalt'], srgb('#5d5d5f')); strip(B, 0, Ln, .1, -7.35, zd, L['granite'], srgb('#a39c90'), dz=.0)
    for sg in (-1, 1):
        a, b = (7.35, 7.55) if sg > 0 else (-7.55, -7.35); strip(B, 0, Ln, max(a, b), min(a, b), zd, L['granite'], srgb('#b5ada0'), dz=.12); strip(B, 0, Ln, *((9.05, 7.55) if sg > 0 else (-7.55, -9.05)), zd, L['sidewalk'], srgb('#a49a8b'), dz=.12)
        rail(B, 0, Ln, zd, [(sg * 7.35, -.02), (sg * 7.35, .12)][::sg], L['granite'], srgb('#b5ada0'))
    deckrails(B, -.5, Ln + .5, zd, 9.25)
    # passerelle cyclable suspendue sous le tablier
    zp = lambda s: zd(s) - 4.6; strip(B, 1, Ln - 1, 2, -2, zp, L['concrete'], srgb('#7f8182')); G.quad(B(1, -2, zp(0) - .25), B(Ln - 1, -2, zp(Ln) - .25), B(Ln - 1, 2, zp(Ln) - .25), B(1, 2, zp(0) - .25), L['metal'], srgb('#55585b'), n=[0, 0, -1])
    for sg in (-1, 1):
        rail(B, 1, Ln - 1, zp, [(sg * 2, -.25), (sg * 2, .05)][::-sg], L['metal'], srgb('#55585b')); rail(B, 1, Ln - 1, zp, [(sg * 2, 1.15), (sg * 2, 1.22)][::-sg], L['metal'], srgb('#8a8d90'))
        for s in np.arange(3, Ln - 2, 4): G.box(B(s, sg * 2.02, zp(s)), B.n(.03, 0), B.n(0, .03), [0, 0, 3.4], L['metal'], srgb('#6b6e71'))
    ad = dict(a=[*map(float, B.a)], u=[*map(float, B.u)], L=float(Ln), z0=z0, z1=z1, crown=.35, half=9.05, kerb=7.35)
    for sg in (-1, 1): COL.append([*B(0, sg * 9.05, 0)[:2], *B(Ln, sg * 9.05, 0)[:2]]); [LAMP.append([*B(s, sg * 8.75, float(zd(s)) + .12), *(B.n(0, -sg)[:2])]) for s in np.arange(9, Ln, 23)]
    T0 = [(B, 0, Ln, y, zd) for y in (-2.0, -5.4)]
    # marquage du pont
    for s in np.arange(1, Ln - 3, 6): KP = B(np.array([s, s + 3, s + 3, s]), np.array([3.66, 3.66, 3.80, 3.80]), zd(np.array([s, s + 3, s + 3, s])) + .012); K.add(KP, [0, 0, 1], [(0, 0), (3, 0), (3, .14), (0, .14)], L['paint'], srgb('#d6d4cd'), [0, 2, 1, 0, 3, 2])

    # ================= VIADUC (Passerelle, 1861)
    V = Span(*gr['viaduc']); Lv = V.L; za, zb = float(hf(*(gr['viaduc'][0] - V.u))), float(hf(*(gr['viaduc'][1] + V.u))); zv = lambda s: za + (zb - za) * np.asarray(s, 'f8') / Lv
    fv = Polygon([(-1, low), (Lv + 1, low), (Lv + 1, zb - 1.1), (-1, za - 1.1)]); n = 17; bs = Lv / n; hv = [archway(bs * (k + .5), bs / 2 - .95, float(zv(bs * (k + .5))) - 2.3 - (bs / 2 - .95), low, 24) for k in range(n)]
    extrude(V, fv.difference(unary_union(hv)), -8.6, 8.6, L['ashlar_small'], srgb('#ab9269'))
    for h in hv:
        b = h.bounds; o = LineString(np.asarray(h.exterior.coords)).buffer(.4).difference(h).intersection(box(b[0] - 1, b[3] - (b[2] - b[0]) / 2 - .3, b[2] + 1, b[3] + 1)); extrude(V, o, -8.72, 8.72, L['ashlar'], RING * .92)
    for k in range(1, n):
        for y in (-1, 1): s = bs * k; G.box(V(s, y * 8.6, low), V.n(1.25, 0), V.n(0, .8), [0, 0, low * -1 + float(zv(s)) - 9], L['rustic'], STONE * .9)
    strip(V, 0, Lv, 6.6, -6.6, zv, L['asphalt'], srgb('#5d5d5f'))
    for sg in (-1, 1): strip(V, 0, Lv, *((8.75, 6.6) if sg > 0 else (-6.6, -8.75)), zv, L['sidewalk'], srgb('#a49a8b'), dz=.12); rail(V, 0, Lv, zv, [(sg * 6.6, -.02), (sg * 6.6, .12)][::sg], L['granite'], srgb('#b5ada0')); COL.append([*V(0, sg * 8.75, 0)[:2], *V(Lv, sg * 8.75, 0)[:2]]); [LAMP.append([*V(s, sg * 8.45, float(zv(s)) + .12), *(V.n(0, -sg)[:2])]) for s in np.arange(8, Lv, 26)]
    deckrails(V, -.5, Lv + .5, zv, 9.0, 2.5)
    for y in (-2.2, 2.2):
        for s in np.arange(1, Lv - 3, 6): S_ = np.array([s, s + 3, s + 3, s]); K.add(V(S_, np.array([y, y, y + .14, y + .14]), zv(S_) + .012), [0, 0, 1], [(0, 0), (3, 0), (3, .14), (0, .14)], L['paint'], srgb('#d6d4cd'), [0, 2, 1, 0, 3, 2])
    vi = dict(a=[*map(float, V.a)], u=[*map(float, V.u)], L=float(Lv), z0=za, z1=zb, crown=0, half=8.75, kerb=6.6)

    # ================= SCULPTURES (union lisse de capsules → surface)
    def sculpt(caps, res=.06, k=.09):
        c = np.array([[*a, *b, r0, r1] for a, b, r0, r1 in caps], 'f8'); lo = np.minimum(c[:, :3], c[:, 3:6]).min(0) - .5; hi = np.maximum(c[:, :3], c[:, 3:6]).max(0) + .5; g = np.stack(np.meshgrid(*[np.arange(a, b, res) for a, b in zip(lo, hi)], indexing='ij'), -1); f = None
        for q in c:
            a, b = q[:3], q[3:6]; d = b - a; t = np.clip(((g - a) @ d) / max(d @ d, 1e-9), 0, 1); s = np.linalg.norm(g - a - t[..., None] * d, axis=-1) - (q[6] + (q[7] - q[6]) * t); h = np.maximum(k - np.abs(f - s), 0) / k if f is not None else 0; f = s if f is None else np.minimum(f, s) - h * h * k / 4
        v, t, n, _ = marching_cubes(f, 0, spacing=(res,) * 3); return v + lo, n, t
    def put(o, ang, caps, layer, tint, rough, scale=1, res=.06):
        v, n, t = sculpt(caps, res); c, s = math.cos(ang), math.sin(ang); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); a = v[t]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); t = t[:, ::-1] if (fn * n[t[:, 0]]).sum() < 0 else t; G.add((v * scale) @ R.T + o, n @ R.T, v[:, :2], layer, tint, t, rough)
    gz = lambda e, n: float(hf(e, n)) + .12
    # Gëlle Fra
    e, n_ = 77209.0, 74992.0; o = np.array([e - OX, n_ - OY, gz(e, n_)]); GRAN = srgb('#a7a29a')
    for w, h, z in ((4.6, .3, 0), (4.0, .3, .3), (3.4, .3, .6), (2.0, 1.9, .9), (2.15, .22, 2.8), (1.5, .5, 3.02)): G.box(o + [0, 0, z], [w, 0, 0], [0, w, 0], [0, 0, h], L['granite'], GRAN)
    prof = [(1.35, 3.5), (.95, 17.4)]; G.lathe(o, [(r * 1.414, z) for r, z in prof] + [(1.15 * 1.414, 17.4), (1.15 * 1.414, 17.7), (.8, 17.7), (.55, 18.3), (.0, 18.3)], L['granite'], GRAN, 4, rot=math.pi / 4, smooth=False)
    fig = [((0, 0, .05), (0, 0, 1.0), .3, .2), ((-.09, .06, .02), (-.05, 0, .9), .16, .16), ((.12, -.04, .02), (.06, 0, .9), .15, .16), ((0, 0, 1.0), (0, 0, 1.42), .19, .21), ((0, 0, 1.42), (0, 0, 1.62), .2, .08), ((0, 0, 1.62), (0, .02, 1.86), .07, .12), ((0, .0, 1.8), (0, -.08, 1.88), .1, .1),
           ((-.2, 0, 1.52), (-.36, .32, 1.62), .075, .06), ((-.36, .32, 1.62), (-.2, .66, 1.7), .058, .045), ((.2, 0, 1.52), (.36, .32, 1.62), .075, .06), ((.36, .32, 1.62), (.2, .66, 1.7), .058, .045), ((-.1, -.18, .1), (0, -.12, 1.2), .15, .1)] + [((.24 * math.cos(a), .72 + .1 * math.sin(a), 1.72 + .24 * math.sin(a)), (.24 * math.cos(a + .6), .72 + .1 * math.sin(a + .6), 1.72 + .24 * math.sin(a + .6)), .05, .05) for a in np.arange(0, 6.2, .6)]
    put(o + [0, 0, 18.3], math.pi, fig, L['metal'], srgb('#f2c14e') * 1.1, .28, 1.35, .035)
    for sx, pose in ((-1, 0), (1, 1)): put(o + [sx * .9, -2.35, .9], math.pi, [((0, 0, .3), (.1, -.1, .9), .3, .28), ((.1, -.1, .9), (.05, -.05, 1.45), .3, .24), ((.05, -.05, 1.5), (.05, .02, 1.85), .1, .15), ((-.15, .1, .3), (-.2, .7, .75), .17, .14), ((-.2, .7, .75), (-.2, .75, .1), .13, .1), ((.2, .1, .3), (.3, .8, .25), .16, .1), ((-.25, 0, 1.4), (-.4, .4, 1.0), .1, .08), ((.35, 0, 1.4), (.35, .4, .9), .1, .08)], L['metal'], srgb('#4a4234'), .5, 1.1, .05)
    # Guillaume II à cheval, place Guillaume
    e, n_ = 77292.0, 75112.0; o = np.array([e - OX, n_ - OY, gz(e, n_)])
    for a, b, h, z in ((3.1, 2.1, .3, 0), (2.7, 1.7, .3, .3), (2.0, 1.05, .35, .6), (1.75, .85, 2.2, .95), (2.0, 1.1, .3, 3.15)): G.box(o + [0, 0, z], [a, 0, 0], [0, b, 0], [0, 0, h], L['granite'], srgb('#8c8983'))
    horse = [((-.85, 0, 1.55), (.65, 0, 1.6), .42, .42), ((.7, 0, 1.75), (1.35, 0, 2.5), .32, .19), ((1.35, 0, 2.5), (1.85, 0, 2.15), .18, .1), ((-1.15, 0, 1.75), (-1.55, 0, .9), .12, .07), ((-.9, .2, 1.4), (-1.05, .22, .75), .22, .1), ((-1.05, .22, .75), (-.95, .22, .05), .09, .08), ((-.9, -.2, 1.4), (-.75, -.22, .75), .22, .1), ((-.75, -.22, .75), (-.85, -.22, .05), .09, .08), ((.7, .2, 1.4), (.75, .2, .75), .18, .09), ((.75, .2, .75), (.72, .2, .05), .08, .08), ((.75, -.2, 1.4), (1.25, -.2, 1.15), .17, .09), ((1.25, -.2, 1.15), (1.15, -.2, .65), .08, .07),
             ((-.05, 0, 2.05), (0, 0, 2.75), .25, .25), ((0, 0, 2.85), (.03, 0, 3.12), .09, .15), ((0, .3, 2.0), (.35, .42, 1.5), .16, .12), ((.35, .42, 1.5), (.2, .44, .95), .11, .08), ((0, -.3, 2.0), (.35, -.42, 1.5), .16, .12), ((.35, -.42, 1.5), (.2, -.44, .95), .11, .08), ((0, .27, 2.7), (.3, .35, 2.35), .1, .08), ((.3, .35, 2.35), (.65, .1, 2.3), .075, .06), ((0, -.27, 2.7), (.45, -.45, 2.9), .1, .07), ((.45, -.45, 2.9), (.75, -.5, 3.15), .07, .06), ((.7, -.5, 3.2), (1.0, -.52, 3.25), .13, .1)]
    put(o + [0, 0, 3.45], math.radians(180), horse, L['metal'], srgb('#54604f'), .5, 1.2, .05)
    # Kiosque de la place d'Armes
    e, n_ = 77174.0, 75186.0; o = np.array([e - OX, n_ - OY, gz(e, n_)]); oc = math.pi / 8
    G.lathe(o, [(4.3, 0), (4.3, .95), (4.45, .95), (4.45, 1.1), (0, 1.1)], L['ashlar'], srgb('#cdbb97'), 8, rot=oc, smooth=False); G.lathe(o, [(4.75, 4.75), (4.75, 5.1), (4.2, 5.25), (3.1, 5.9), (1.5, 6.35), (.8, 6.5), (.8, 7.1), (1.0, 7.15), (.5, 7.6), (.12, 7.9), (.05, 8.9), (0, 8.9)], L['metal'], srgb('#6f7c78'), 8, rot=oc, smooth=False); G.lathe(o, [(0, 4.7), (4.75, 4.75)][::-1], L['paint'], srgb('#cfc7b4'), 8, rot=oc, smooth=False)
    for k in range(8):
        a = oc + k * math.pi / 4; p = o + [4.05 * math.cos(a), 4.05 * math.sin(a), 1.1]; G.lathe(p, [(.16, 0), (.16, .3), (.09, .4), (.08, 3.1), (.16, 3.3), (.2, 3.6)], L['metal'], srgb('#2f4a40'), 10); a2 = a + math.pi / 4; q = o + [4.05 * math.cos(a2), 4.05 * math.sin(a2), 1.1]; d = (q - p) / 2; m = np.linalg.norm(d); nn = np.array([-d[1], d[0], 0]) / m
        if k != 6: G.box((p + q) / 2 + [0, 0, .95], d, nn * .03, [0, 0, .06], L['metal'], srgb('#2f4a40')); [G.box(p + (q - p) * t + [0, 0, 0], d / m * .015, nn * .015, [0, 0, .95], L['metal'], srgb('#2f4a40')) for t in np.arange(.08, 1, .08)]
        G.box((p + q) / 2 + [0, 0, 3.2], d, nn * .04, [0, 0, .42], L['metal'], srgb('#2f4a40'))

    sills(B, zd, [(.1, 7.35, 'asphalt', '#5d5d5f', 0), (-7.35, .1, 'granite', '#a39c90', 0), (7.35, 9.05, 'sidewalk', '#a49a8b', .12), (-9.05, -7.35, 'sidewalk', '#a49a8b', .12)])
    sills(V, zv, [(-6.6, 6.6, 'asphalt', '#5d5d5f', 0), (6.6, 8.75, 'sidewalk', '#a49a8b', .12), (-8.75, -6.6, 'sidewalk', '#a49a8b', .12)])
    DK = [ad, vi]
else:
    import s3_ponts; DK, T0 = s3_ponts.build(globals())
# ================= REMPARTS ET MURS DE SOUTÈNEMENT
# seuils : raccord sans jour entre tablier et terrain, aux deux bouts de chaque pont
ROAD_CUT = unary_union([r['g'].buffer(r['w'] / 2 + .4, cap_style='flat') for r in gr['R'] if r['h'] not in ('service',)] + ([LineString(gr['adolphe']).buffer(9.4, cap_style='square'), LineString(gr['viaduc']).buffer(9.1, cap_style='square')] if CENTRE else [LineString([a, b]).buffer(d['half'] + .4, cap_style='square') for a, b, d in gr['spans']]) + [p_.P.buffer(.5) for p_ in gr.get('ponts', [])])
from shapely.ops import substring
FB = unary_union(foot); shapely.prepare(FB); RD = gr['Road'].buffer(.4); nw = 0
for i, p, t, r in W:
    k = t.get('barrier')
    if k not in ('retaining_wall', 'wall', 'city_wall') or t.get('tunnel') == 'yes' or len(p) < 2: continue
    g = LineString(p).intersection(ZP).difference(RD)
    g = g.difference(ROAD_CUT)   # un mur ne barre jamais une chaussée
    for l in [substring(m_, a_, min(a_ + 120, m_.length)) for m_ in (g.geoms if hasattr(g, 'geoms') else [g]) if m_.geom_type == 'LineString' for a_ in np.arange(0, m_.length, 120)]:
        if l.geom_type != 'LineString' or l.length < 1.5: continue
        c = np.asarray(shapely.segmentize(l, 3.0).coords); d = np.gradient(c, axis=0) if len(c) > 1 else 0; m = np.hypot(*d.T); d = d / np.maximum(m, 1e-9)[:, None]; nn = np.stack([d[:, 1], -d[:, 0]], -1); zl, zr = hf(*(c - nn * 1.7).T), hf(*(c + nn * 1.7).T); lo = np.minimum(np.minimum(zl, zr), hf(*c.T)) - .6; hi = np.maximum(np.maximum(zl, zr), hf(*c.T)) + (1.05 if k != 'retaining_wall' else .55); th = .32 if k != 'city_wall' else .45; q = c - (OX, OY)
        if len(c) > 3: hi[1:-1] = np.maximum(hi[1:-1], (hi[:-2] + hi[2:]) / 2)
        s = np.concatenate([[0], np.cumsum(np.hypot(*(c[1:] - c[:-1]).T))]); lay, co = (L['rampart'], srgb('#a18a63')) if k == 'city_wall' else (L['rubble'], srgb('#a9946d')); nw += 1; j = np.arange(len(c) - 1); M = len(c); cp = np.concatenate
        for sg in (-1, 1):
            a = q + nn * th * sg; P = cp([np.c_[a, lo], np.c_[a, hi]]); T = np.stack([j, j + 1, j + M + 1, j, j + M + 1, j + M], -1); T = T[:, ::-1] if sg < 0 else T; G.add(P, np.tile(np.c_[nn * sg, nn[:, 0] * 0], (2, 1)), cp([np.c_[s, lo], np.c_[s, hi]]), lay, co, T[:, ::-1])
        P = cp([np.c_[q - nn * (th + .06), hi + .1], np.c_[q + nn * (th + .06), hi + .1]]); G.add(P, [0, 0, 1], cp([np.c_[s, s * 0], np.c_[s, s * 0 + .7]]), L['ashlar'], COPE * .85, np.stack([j, j + M, j + M + 1, j, j + M + 1, j + 1], -1))
        for sg in (-1, 1): a = q + nn * (th + .06) * sg; T = np.stack([j, j + 1, j + M + 1, j, j + M + 1, j + M], -1); G.add(cp([np.c_[a, hi - .04], np.c_[a, hi + .1]]), np.tile(np.c_[nn * sg, nn[:, 0] * 0], (2, 1)), cp([np.c_[s, s * 0], np.c_[s, s * 0 + .14]]), L['ashlar'], COPE * .85, (T[:, ::-1] if sg > 0 else T))
        COL += [[*q[x], *q[x + 1]] for x in range(len(q) - 1)]
# double face de sécurité : les murs fins sont vus des deux côtés par leur couronnement
# ================= RAILS, PASSAGES PIÉTONS, LIGNES
def ribbon(c, w, layer, tint, dz, z=None, rough=1.0, tgt=None, pas=1.0):
    c = np.asarray(shapely.segmentize(LineString(c), pas).coords)
    if len(c) < 2: return
    d = np.gradient(c, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; nn = np.stack([-d[:, 1], d[:, 0]], -1); a, b = c + nn * w / 2, c - nn * w / 2; s = np.concatenate([[0], np.cumsum(np.hypot(*(c[1:] - c[:-1]).T))]); za, zb = (hf(*a.T), hf(*b.T)) if z is None else (z(c), z(c)); M = len(c); j = np.arange(M - 1)
    (tgt or K).add(np.concatenate([np.c_[a - (OX, OY), za + dz], np.c_[b - (OX, OY), zb + dz]]), [0, 0, 1], np.concatenate([np.c_[s, s * 0], np.c_[s, s * 0 + w]]), layer, tint, np.stack([j, j + M, j + M + 1, j, j + M + 1, j + 1], -1), rough)
zone = ZP; brg = LineString([gr['adolphe'][0], gr['adolphe'][1]]).buffer(12, cap_style='flat') if CENTRE else unary_union([LineString([a, b]).buffer(d['half'] + 1, cap_style='flat') for a, b, d in gr['spans']] or [Point(0, 0)])
TR = []
for g in gr['tram']:
    for l in shapely.get_parts(g.intersection(zone).difference(brg)):
        if l.length < 2: continue
        TR.append(np.asarray(l.coords).tolist())
        for sg in (-1, 1):
            q = l.parallel_offset(.7175, 'left' if sg > 0 else 'right')
            for m in shapely.get_parts(q): ribbon(m.coords, .16, L['metal'], srgb('#38393a'), .01, rough=.6); ribbon(m.coords, .065, L['metal'], srgb('#b9bcc0'), .016, rough=.35)
for (Bx, a, b, y, zf_) in T0:
    zz = lambda c: zf_((c - (OX, OY) - Bx.a) @ Bx.u)
    for sg in (-1, 1): l = np.array([Bx(a, y + sg * .7175, 0)[:2], Bx(b, y + sg * .7175, 0)[:2]]) + (OX, OY); ribbon(l, .16, L['metal'], srgb('#38393a'), .01, zz, .6); ribbon(l, .065, L['metal'], srgb('#b9bcc0'), .016, zz, .35)
cr = {i: (p, t) for i, p, t in N if t.get('highway') == 'crossing' and t.get('crossing') != 'unmarked'}; Rs = gr['R']; WHT = srgb('#dedcd5'); ends = [Point(q) for r in Rs for q in (r['g'].coords[0], r['g'].coords[-1])]; cnt = {}
for r in Rs:
    if r['h'] in ('service',): continue
    for j, q in enumerate(r['g'].coords): cnt[(round(q[0], 1), round(q[1], 1))] = cnt.get((round(q[0], 1), round(q[1], 1)), 0) + (1 if j in (0, len(r['g'].coords) - 1) else 2)
junc = unary_union([Point(k).buffer(9) for k, v in cnt.items() if v > 2]); nz = 0; zeb = []
for r in Rs:
    if r['s'] != 'asphalt' or r['h'] == 'service': continue
    c = np.asarray(r['g'].coords)
    for j, nid in enumerate(r['refs']):
        if nid in cr and j < len(c) and zone.contains(Point(c[j])):
            d = c[min(j + 1, len(c) - 1)] - c[max(j - 1, 0)]; d = d / max(np.hypot(*d), 1e-9); m = np.array([-d[1], d[0]]); hw = r['w'] / 2 - .35; nz += 1; zeb.append(Point(c[j]).buffer(3.2))
            for s in np.arange(-hw + .25, hw, 1.0): q = c[j] + m * s; ribbon([q - d * 1.6, q + d * 1.6], .5, L['paint'], WHT, .012) if gr['Road'].contains(Point(q)) else None
# voies ferrées : lit de ballast sombre, traverses, rails ; quais relevés, en dalle à bord clair
QUAIS = [q for q in (Polygon(o, i_).buffer(0) for _, o, i_, t in A if len(o) > 3 and (t.get('railway') == 'platform' or t.get('public_transport') == 'platform' and t.get('train') == 'yes') and t.get('tram') != 'yes' and t.get('highway') is None) if q.area > 140 and q.intersects(zone)]
VF = [LineString(p) for i, p, t, _ in W if t.get('railway') == 'rail' and t.get('bridge', 'no') == 'no' and t.get('tunnel', 'no') == 'no' and len(p) > 1]; VFU = unary_union(VF or [Point(0, 0)]).buffer(1.7); QUAIS = [q for q in QUAIS if q.distance(VFU) < 4]
km = 0
for g in VF:
    for l in shapely.get_parts(g.intersection(zone).difference(gr['Road'])):
        if l.geom_type != 'LineString' or l.length < 2: continue
        km += l.length / 1000; ribbon(l.coords, 2.9, L['rubble'], srgb('#4e4a46'), .1, pas=2.5)
        for sg in (-1, 1):
            for m in shapely.get_parts(l.parallel_offset(.7175, 'left' if sg > 0 else 'right')): m.is_empty or ribbon(m.coords, .11, L['metal'], srgb('#d2cdc6'), .27, rough=.35, pas=2.5)
        s_ = np.arange(.6, l.length - .3, 1.3)
        if not len(s_): continue
        c_ = shapely.get_coordinates(shapely.line_interpolate_point(l, s_)); u_ = shapely.get_coordinates(shapely.line_interpolate_point(l, np.minimum(s_ + .3, l.length))) - shapely.get_coordinates(shapely.line_interpolate_point(l, s_ - .3)); u_ /= np.maximum(np.hypot(*u_.T), 1e-9)[:, None]; v_ = np.stack([-u_[:, 1], u_[:, 0]], -1)
        q_ = np.stack([c_ - v_ * 1.25 - u_ * .15, c_ + -v_ * 1.25 + u_ * .15, c_ + v_ * 1.25 + u_ * .15, c_ + v_ * 1.25 - u_ * .15], 1).reshape(-1, 2); I_ = (np.arange(len(c_))[:, None] * 4 + [0, 2, 3, 0, 1, 2]); a_ = q_[I_[0]]
        if (a_[1, 0] - a_[0, 0]) * (a_[2, 1] - a_[0, 1]) < (a_[1, 1] - a_[0, 1]) * (a_[2, 0] - a_[0, 0]): I_ = I_[:, ::-1]
        K.add(np.c_[q_ - (OX, OY), hf(*q_.T) + .17], [0, 0, 1], q_ - (OX, OY), L['concrete'], srgb('#a8a298'), I_)
for q in QUAIS:
    q = q.difference(VFU.buffer(.1)).buffer(-.05).simplify(.1)
    for p in shapely.get_parts(q):
        if p.geom_type != 'Polygon' or p.area < 60 or not zone.contains(p.representative_point()): continue
        x0_, y0_, x1_, y1_ = p.bounds; gx_, gy_ = np.meshgrid(np.arange(x0_, x1_, 2.), np.arange(y0_, y1_, 2.)); k_ = shapely.contains_xy(p, gx_, gy_); e_, n_ = gx_[k_], gy_[k_]
        if len(e_) < 6: continue
        M_ = np.c_[np.ones(len(e_)), e_ - x0_, n_ - y0_]; h_ = hf(e_, n_); co_ = np.linalg.lstsq(M_, h_, rcond=None)[0]; r_ = float(np.percentile(h_ - M_ @ co_, 97)); zp = lambda c: np.c_[np.ones(len(c)), c[:, 0] - x0_, c[:, 1] - y0_] @ co_ + min(r_, .8) + .12
        v_, t_ = tri(p); G.add(np.c_[v_ - (OX, OY), zp(v_)], [0, 0, 1], v_ - (OX, OY), L['sidewalk'], srgb('#a5a29b'), t_)
        for r in [p.exterior, *p.interiors]:
            c = np.asarray(shapely.segmentize(LineString(r.coords), 12.).coords)[:, :2]; c = c if shapely.LinearRing(r.coords).is_ccw == (r is p.exterior) else c[::-1]; a, b = c[:-1], c[1:]; d = b - a; m_ = np.hypot(*d.T); k = m_ > .02; a, b, d, m_ = a[k], b[k], d[k], m_[k]; o = np.stack([d[:, 1], -d[:, 0]], -1) / m_[:, None]; za, zb = zp(a), zp(b)
            G.add(np.stack([np.c_[a - (OX, OY), za - 1.5], np.c_[b - (OX, OY), zb - 1.5], np.c_[b - (OX, OY), zb], np.c_[a - (OX, OY), za]], 1).reshape(-1, 3), np.repeat(np.c_[o, 0 * m_], 4, 0), np.stack([np.c_[0 * m_, 0 * m_], np.c_[m_, 0 * m_], np.c_[m_, 0 * m_ + 1.5], np.c_[0 * m_, 0 * m_ + 1.5]], 1).reshape(-1, 2), L['concrete'], srgb('#8f8c86'), np.arange(len(a))[:, None] * 4 + [0, 1, 2, 0, 2, 3])
        inn = p.buffer(-.9)
        for r in [g_.exterior for g_ in shapely.get_parts(inn) if g_.geom_type == 'Polygon' and g_.area > 20]: ribbon(r.coords, .22, L['paint'], srgb('#e9e6dc'), .012, z=zp, pas=6.)
print('voies', round(km, 1), 'km, quais de gare', len(QUAIS))
# bout de la zone : barrière de chantier en travers de chaque rue qui continue au-delà
OUTL = unary_union([zone_of(k) for k in SECTORS]).buffer(-1.6, join_style='mitre').boundary
for l in shapely.get_parts(shapely.line_merge(OUTL.intersection(unary_union([gr['Road'].buffer(.3)])).intersection(ZP))):
    if l.geom_type != 'LineString' or l.length < 1.5: continue
    c = np.asarray(l.coords)
    for a, b in zip(c[:-1], c[1:]):
        m_ = np.hypot(*(b - a)); n_ = max(1, int(round(m_ / .5))); u_ = (b - a) / max(m_, 1e-9); COL.append([*(a - (OX, OY)), *(b - (OX, OY))])
        for k in range(n_):
            o = a + u_ * m_ * (k + .5) / n_; z_ = float(hf(*o)); h_ = np.array([*u_, 0]) * m_ / n_ / 2; v_ = np.array([-u_[1], u_[0], 0]) * .03; co = srgb('#b3231c') if k % 2 else srgb('#e8e6e0')
            for q in (.42, .82): G.box([o[0] - OX, o[1] - OY, z_ + q], h_, v_, [0, 0, .24], L['paint'], co, .5)
            if k % 4 == 0: G.box([o[0] - OX, o[1] - OY, z_ - .1], np.array([*u_, 0]) * .04, v_ * 1.5, [0, 0, 1.25], L['metal'], srgb('#5a5d60')); G.box([o[0] - OX, o[1] - OY, z_ - .02], np.array([*u_, 0]) * .12, v_ * 14, [0, 0, .12], L['concrete'], srgb('#77777a'))
cut = unary_union([junc] + zeb)
for r in Rs:
    if r['s'] != 'asphalt' or r['h'] in ('service', 'living_street') or r['n'] < 2: continue
    for k in range(1, r['n']):
        off = (k / r['n'] - .5) * (r['w'] - .4); g = r['g'].parallel_offset(abs(off), 'left' if off > 0 else 'right') if abs(off) > .05 else r['g']
        for l in shapely.get_parts(g.intersection(zone).difference(cut).difference(brg)):
            for s in np.arange(.5, l.length - 2.5, 6.0): ribbon(shapely.ops.substring(l, s, s + 3).coords, .13, L['paint'], WHT * .92, .012)
for i, p, t in N:                                                                              # lignes d'effet des feux
    if t.get('highway') == 'traffic_signals':
        q = Point(p); r = min((r for r in Rs), key=lambda r: r['g'].distance(q))
        if r['g'].distance(q) < 1 and zone.contains(q) and not any(z.contains(q) for z in zeb):
            s = r['g'].project(q); a, b = (np.array(r['g'].interpolate(x).coords[0]) for x in (max(s - 1, 0), min(s + 1, r['g'].length))); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); m = np.array([-d[1], d[0]]); lo, hi = (-r['w'] / 2 + .3, r['w'] / 2 - .3) if r['one'] else (-r['w'] / 2 + .3, -.1); ribbon([np.array(p) + m * lo, np.array(p) + m * hi], .4, L['paint'], WHT, .012)
import parkings; BAY = parkings.places(A, Rs, gr['Road'].intersection(gr['pk'].buffer(.4))); pickle.dump(BAY, open(D + 'bays.pkl', 'wb')); print('places de parking', len(BAY), 'traits', parkings.peinture(BAY, zone.difference(brg), hf, K, L['paint'], WHT, OX, OY))
import s3_tram; PDK, SIGNS = s3_tram.build(globals())
G.save('landmarks'); K.save('decals'); print('murs', nw, 'zébras', nz)
pickle.dump(dict(pdecks=PDK, signs=SIGNS, decks=DK, col=COL, lamps=LAMP, tram=TR, tramdeck=[[*map(float, Bx(a, y, 0)[:2])] + [*map(float, Bx(b, y, 0)[:2])] for Bx, a, b, y, _ in T0]), open(D + 'land.pkl', 'wb'))
