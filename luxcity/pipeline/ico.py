"""Outils des monuments : géométrie avec lumière propre (nuit), repères, lettres en volume, poutres."""
import numpy as np, math, shapely
from shapely.geometry import Polygon, box
from common import *
from volumes import *

class Ico(Geo):
    """Geo + émission nocturne par sommet, dans l'unité de la lumière cuite (0 à 4)."""
    def __init__(s): super().__init__(); s.E = []; s.em = (0, 0, 0); s.W = []; s.PR = []
    def add(s, P, N, U, layer, tint, I, rough=1.0):
        k = len(np.asarray(P, 'f8').reshape(-1, 3))
        if k: super().add(P, N, U, layer, tint, I, rough); s.E.append(np.broadcast_to(np.asarray(s.em, 'f4'), (k, 3)).copy())
    def box(s, o, ax, ay, az, layer, tint, rough=1.0, skip=''):
        """Boîte de façade : avec ax = sens du mur et ay = normale sortante, la face « k » est le dos caché."""
        ax, ay, az = (np.asarray(q, 'f8') for q in (ax, ay, az)); super().box(o, ax, -ay if np.cross(ax, ay) @ az < 0 else ay, az, layer, tint, rough, skip)
    def lum(s, *c): s.em = np.array(c if len(c) == 3 else c[0] if hasattr(c[0], '__len__') else (c[0],) * 3, 'f4'); return s
    def noir(s): s.em = (0, 0, 0)
    def merged(s): m = super().merged(); m['E'] = np.concatenate(s.E).astype('f4') if s.E else np.zeros((0, 3), 'f4'); return m
    def two(s, a, b, c, d, layer, tint, uv=None, rough=1.0): s.quad(a, b, c, d, layer, tint, uv, rough); s.quad(b, a, d, c, layer, tint, uv and [uv[1], uv[0], uv[3], uv[2]], rough)
    def strut(s, a, b, w, h, layer, tint, rough=.6, up=(0, 0, 1)):
        """Barre de section w × h entre deux points."""
        a, b = np.asarray(a, 'f8'), np.asarray(b, 'f8'); d = b - a; l = np.linalg.norm(d)
        if l < 1e-6: return
        d /= l; x = np.cross(d, up); x = np.cross(d, (1, 0, 0)) if np.linalg.norm(x) < 1e-3 else x; x /= np.linalg.norm(x); y = np.cross(x, d); q = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        for i in range(4): (u0, v0), (u1, v1) = q[i], q[(i + 1) % 4]; k = math.hypot(u1 - u0, v1 - v0); s.quad(a + x * u0 + y * v0, a + x * u1 + y * v1, b + x * u1 + y * v1, b + x * u0 + y * v0, layer, tint, [(0, 0), (k, 0), (k, l), (0, l)], rough)
        s.quad(*[a + x * u + y * v for u, v in q[::-1]], layer, tint, None, rough); s.quad(*[b + x * u + y * v for u, v in q], layer, tint, None, rough)
    def tube(s, a, b, r, layer, tint, seg=8, rough=.6, r1=None):
        """Cylindre (ou cône) entre deux points, sans fonds."""
        a, b = np.asarray(a, 'f8'), np.asarray(b, 'f8'); d = b - a; l = np.linalg.norm(d); d /= l; x = np.cross(d, (0, 0, 1)); x = np.array([1., 0, 0]) if np.linalg.norm(x) < 1e-3 else x / np.linalg.norm(x); y = np.cross(d, x); t = np.arange(seg + 1) / seg * 2 * math.pi; n = np.cos(t)[:, None] * x + np.sin(t)[:, None] * y; i = np.arange(seg); q = seg + 1; r1 = r if r1 is None else r1
        s.add(np.r_[a + n * r, b + n * r1], np.r_[n, n], np.r_[np.c_[t * r, 0 * t], np.c_[t * r, 0 * t + l]], layer, tint, np.stack([i, i + 1, i + q + 1, i, i + q + 1, i + q], -1), rough)
    def plan(s, pg, f, n, layer, tint, rough=1.0): s.poly(pg, f, n, lambda v: v, layer, tint, rough)
    def dalle(s, pg, z0, z1, layer, tint, rough=1.0, bas=True, cote=None):
        """Prisme horizontal : dessus, dessous, chants."""
        up = lambda z: (lambda v: np.c_[v, np.full(len(v), z)])
        for g in shapely.get_parts(shapely.orient_polygons(pg)):
            if g.geom_type != 'Polygon' or g.area < 1e-3: continue
            s.plan(g, up(z1), [0, 0, 1], layer, tint, rough); bas and s.plan(g, up(z0), [0, 0, -1], layer, tint, rough); l, t = cote or (layer, tint)
            for r in [g.exterior, *g.interiors]:
                c = np.asarray(r.coords)[:, :2]; k = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
                for a, b, u0, u1 in zip(c[:-1], c[1:], k[:-1], k[1:]): s.quad([*a, z0], [*b, z0], [*b, z1], [*a, z1], l, t, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], rough)
    def mur(s, O, u, n, pg, layer, tint, out=0., rough=1.0):
        """Panneau vertical : polygone (s, z) dans le plan du mur, décalé de out vers l'extérieur."""
        O, u, n = (np.asarray(q, 'f8')[:2] for q in (O, u, n)); s.poly(pg, lambda v: np.c_[O + u * v[:, :1] + n * out, v[:, 1]], [*n, 0], lambda v: v, layer, tint, rough)
    def lettres(s, txt, o, u, up, h, layer, tint, ep=.12, font='DejaVu Sans', weight='bold', centre=True, rough=.5, serre=1.0):
        """Lettres en relief ; o = milieu (ou début) de la ligne de base, u = sens de lecture, h = hauteur des capitales. Renvoie la largeur."""
        from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
        u, up = (np.asarray(q, 'f8') / np.linalg.norm(q) for q in (u, up)); n = np.cross(u, up); fp = FontProperties(family=font, weight=weight); k = h / TextPath((0, 0), 'H', size=100, prop=fp).get_extents().height; g = Polygon()
        for r in TextPath((0, 0), txt, size=100, prop=fp).to_polygons():
            if len(r) > 3: g = g.symmetric_difference(Polygon(r).buffer(0))
        g = shapely.affinity.scale(g, k * serre, k, origin=(0, 0)).simplify(h * .006); a, _, b, _ = g.bounds; o = np.asarray(o, 'f8') - u * ((a + b) / 2 if centre else a)
        for q in shapely.get_parts(shapely.orient_polygons(g)):
            s.poly(q, lambda v: o + v[:, :1] * u + v[:, 1:] * up + n * ep, n, lambda v: v, layer, tint, rough)
            for r in [q.exterior, *q.interiors]:
                c = np.asarray(r.coords)
                for a_, b_ in zip(c[:-1], c[1:]): p = [o + a_[0] * u + a_[1] * up, o + b_[0] * u + b_[1] * up]; s.quad(p[0], p[1], p[1] + n * ep, p[0] + n * ep, layer, tint, None, rough)
        return b - a
    def fen(s, p, n, w, h, typ=3, trim='#8d8f91', frame='#2c2f33', rnd=None, fl=0):
        """Fenêtre du jeu (verre, intérieur simulé) : p = milieu du bas, sur la façade."""
        t, f = (srgb(q) if isinstance(q, str) else q for q in (trim, frame)); s.W.append([*p, n[0], n[1], w, h, typ, *t, *f, R.random() if rnd is None else rnd, fl])
    def coeur(s, ft, z0, z1, d=.9):
        """Noyau sombre : rien ne se voit à travers le bâtiment."""
        for q in shapely.get_parts(shapely.orient_polygons(ft.buffer(-d, join_style='mitre').simplify(.25))):
            if q.geom_type != 'Polygon' or q.area < 4: continue
            for r in [q.exterior, *q.interiors]:
                c = np.asarray(r.coords)[:, :2]; c = c - (OX, OY) if c[0, 0] > 6e4 else c                 # emprise en LUREF ou locale
                for a, b in zip(c[:-1], c[1:]): s.quad([*a, z0], [*b, z0], [*b, z1], [*a, z1], L['plaster'], np.array([.05, .046, .042]))
R = np.random.default_rng(20)

class Rep:
    """Repère de bâtiment : origine LUREF et axe u ; f(s, t, z) → point local. t est à gauche de u."""
    def __init__(s, o, p): s.o = np.asarray(o, 'f8') - (OX, OY); d = np.asarray(p, 'f8') - o; s.L = float(np.hypot(*d)); s.u = d / s.L; s.v = np.array([-s.u[1], s.u[0]])
    def __call__(s, a, b, z): return np.array([*(s.o + s.u * a + s.v * b), z])
    def st(s, p): d = np.asarray(p, 'f8') - (OX, OY) - s.o; return np.stack([d @ s.u, d @ s.v], -1)
    def d(s, a, b, z=0.): return np.array([*(s.u * a + s.v * b), z])
    def pg(s, pts): return Polygon([s(a, b, 0)[:2] for a, b in pts])
    def cotes(s, s0, t0, s1, t1):
        """Quatre côtés d'un rectangle, sens direct : (origine, u, n, longueur)."""
        c = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]; o = []
        for (a, b), (c_, d_) in zip(c, c[1:] + c[:1]): p, q = s(a, b, 0)[:2], s(c_, d_, 0)[:2]; l = np.hypot(*(q - p)); u = (q - p) / l; o.append((p, u, np.array([u[1], -u[0]]), l))
        return o
def P3(O, u, n): return lambda s, o, z: np.array([*(np.asarray(O)[:2] + np.asarray(u)[:2] * s + np.asarray(n)[:2] * o), z])
BLANC, BETON, BEIGE, ACIER, NOIR, VERRE = srgb('#e8eaec'), srgb('#a7a39b'), srgb('#c3b69e'), srgb('#8f979d'), srgb('#15171a'), srgb('#22303a')

# --- habillage des volumes officiels
def toits(G, F, tint, layer='metal', pente=None, sous=None, rough=.8, mini=-1e9):
    """Toits du volume officiel (plats : tint ; pentes : pente) et dessous."""
    for V, n, t, ar, pc in F:
        if abs(n[2]) < .1 or V[:, 2].max() < mini: continue
        if n[2] < 0:
            if sous is not None: G.add(V, n, V[:, :2], L['plaster'], sous, t)
            continue
        ly, c = (layer, tint) if n[2] > .985 or pente is None else pente; h = np.array([-n[1], n[0], 0]); m = np.linalg.norm(h); h = h / m if m > 1e-3 else np.array([1., 0, 0]); G.add(V, n, np.stack([V @ h, V @ np.cross(n, h)], -1), L[ly], c, t, rough)
def acrotere(G, F, tint, h=.5, e=.3, mini=12., zmin=-1e9, layer='metal'):
    """Relevé en bord de toit plat."""
    for V, n, t, ar, pc in F:
        if n[2] < .985 or ar < mini or V[:, 2].mean() < zmin or np.ptp(V[:, 2]) > .8: continue                    # pas de relevé plat sur un toit en pente
        g = shapely.union_all([Polygon(V[k][:, :2]).buffer(.01) for k in t]); g = g.simplify(.05); r = g.difference(g.buffer(-e)); G.dalle(r, V[:, 2].mean() - .05, V[:, 2].mean() + h, L[layer], tint, .7, bas=False)
def vitrage(G, w, z0, z1, fl, bay, ha=None, sill=0., typ=3, trim='#2d3034', frame='#26292d', out=.16, jeu=.05, lit=None, marge=.05):
    """Vitrage posé devant un mur : une vitre par travée et par étage. w = (O, u, n, polygone)."""
    O, u, n, pg = w
    if pg.is_empty: return
    a0, b0, a1, b1 = pg.bounds; p = P3(O, u, n); l = a1 - a0 - 2 * marge
    if l < .5: return
    m = max(1, round(l / bay)); b = l / m; z = max(z0, b0); nz = max(1, round((min(z1, b1) - z) / fl)); f = (min(z1, b1) - z) / nz; h = (ha or f) - jeu if ha is None or ha < f else f - jeu; q = pg.buffer(.05); shapely.prepare(q)
    for j in range(nz):
        for i in range(m):
            s, y = a0 + marge + (i + .5) * b, z + j * f + sill
            if q.contains(box(s - b / 2 + .06, y + .05, s + b / 2 - .06, y + h - .05)): G.fen(p(s, out, y), n, b - jeu, h, typ, trim, frame, lit if lit is None else lit)
def bandes(G, w, zs, h, d, layer, tint, rough=.6, debord=0.):
    """Bandeaux horizontaux continus aux altitudes zs."""
    O, u, n, pg = w; a0, b0, a1, b1 = pg.bounds; p = P3(O, u, n)
    for z in zs:
        c = pg.intersection(box(a0 - 1, z + .02, a1 + 1, z + h - .02))
        for g in shapely.get_parts(c):
            if g.geom_type == 'Polygon' and g.area > .02: x0, _, x1, _ = g.bounds; G.box(p((x0 + x1) / 2, d / 2, z), [*(u * ((x1 - x0) / 2 + debord)), 0], [*(n * d / 2), 0], [0, 0, h], L[layer], tint, rough, 'k')
def lames(G, w, pas, e, d, layer, tint, z0=-1e9, z1=1e9, rough=.6, phase=.5):
    """Lames ou montants verticaux."""
    O, u, n, pg = w; a0, b0, a1, b1 = pg.bounds; p = P3(O, u, n); m = max(1, round((a1 - a0) / pas)); s_ = (a1 - a0) / m
    for i in range(m + (phase == 0)):
        s = a0 + (i + phase) * s_; c = pg.intersection(shapely.LineString([(np.clip(s, a0 + .02, a1 - .02), max(b0, z0)), (np.clip(s, a0 + .02, a1 - .02), min(b1, z1))]))
        for g in shapely.get_parts(c):
            if g.length > .3: y0, y1 = g.bounds[1], g.bounds[3]; G.box(p(s, d / 2, y0), [*(u * e / 2), 0], [*(n * d / 2), 0], [0, 0, y1 - y0], L[layer], tint, rough, 'kb')
def sol(hf, w): O, u, n, pg = w; a0, _, a1, _ = pg.bounds; return float(np.median(hf(*np.array([O + u * s + n * .7 + (OX, OY) for s in np.linspace(a0, a1, 5)]).T)))
def parking(G, hf, pg, F, bande=16.4, place=2.5, taux=.45):
    """Parking de surface : places peintes en rangées doubles et voitures. F : repère (rangées le long de u)."""
    c = F.st(np.asarray(pg.exterior.coords)); q = pg.buffer(-1.); shapely.prepare(q); t0, t1 = c[:, 1].min(), c[:, 1].max(); s0, s1 = c[:, 0].min(), c[:, 0].max(); W = srgb('#e4e4e0'); z = lambda s, t: float(hf(*(F(s, t, 0)[:2] + (OX, OY)))) + .035
    def trait(a, b, e=.06): d = np.subtract(b, a); d = d / np.hypot(*d) * e; m = (-d[1], d[0]); G.quad(*[F(*k, z(*k)) for k in (np.subtract(a, m), np.subtract(b, m), np.add(b, m), np.add(a, m))], L['plaster'], W, None, .8) if q.contains(shapely.LineString([F(*a, 0)[:2] + (OX, OY), F(*b, 0)[:2] + (OX, OY)])) else None
    for t in np.arange(t0 + 1.2, t1 - 5, bande):
        for k in (0, 1):
            for s in np.arange(s0 + 1, s1, place):
                a, b = t + k * 5, t + k * 5 + 5; trait((s, a), (s, b)); m = F(s + place / 2, (a + b) / 2, 0)[:2] + (OX, OY)
                if R.random() < taux and q.contains(shapely.Point(m).buffer(2.4)): G.PR.append([8, *(m - (OX, OY)), float(hf(*m)) + .03, math.atan2(F.v[1], F.v[0]) + math.pi * (R.random() < .5), 1, R.random()])
        for s in np.arange(s0 + 1, s1 - place, place): trait((s, t + 5), (s + place, t + 5))
