"""Lecture des volumes officiels LOD2.2 : faces orientées vers l'extérieur, murs regroupés par plan et prolongés jusqu'au terrain."""
import numpy as np, shapely, math
from shapely.geometry import Polygon
from shapely.ops import unary_union
from common import OX, OY, OZ, tri
LOC = np.array([OX, OY, OZ])
def face(P):
    P = np.asarray(P, 'f8'); P = P[:-1] if np.allclose(P[0], P[-1]) else P; n = np.zeros(3)
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += np.cross(a - P[0], b - P[0])
    m = np.linalg.norm(n); return (P, n / m, m / 2) if m > 1e-6 else (P, None, 0)
def outward(F, own_tri):
    """Oriente chaque face vers l'extérieur par parité d'intersections."""
    a, b, c = own_tri[:, 0], own_tri[:, 1], own_tri[:, 2]; e1, e2 = b - a, c - a; out = []
    for P, n, p in F:
        d = n + np.array([.0137, .0219, .0171]); h = np.cross(d, e2); det = (e1 * h).sum(-1); ok = np.abs(det) > 1e-9; f = 1 / np.where(ok, det, 1); s = p + n * .02 - a
        u = f * (s * h).sum(-1); q = np.cross(s, e1); v = f * (q @ d); t = f * (e2 * q).sum(-1); k = (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum(); out.append(-n if k & 1 else n)
    return out
def volume(geom):
    """Faces d'un bâtiment : liste de (sommets, normale sortante, triangles, aire, point intérieur), en repère local."""
    F, T = [], []
    for p in geom.geoms:
        P, n, ar = face(np.asarray(p.exterior.coords) - LOC)
        if n is None or ar < .02: continue
        ax = np.argmax(np.abs(n)); keep = [i for i in range(3) if i != ax]; q = Polygon(P[:, keep], [np.asarray(h.coords)[:, keep] - LOC[keep] for h in p.interiors]).buffer(0)
        if q.is_empty: continue
        q = max(q.geoms, key=lambda g: g.area) if hasattr(q, 'geoms') else q; d = n @ P[0]; v, t = tri(q)
        if not len(t): continue
        V = np.empty((len(v), 3)); V[:, keep] = v; V[:, ax] = (d - v @ n[keep]) / n[ax]; T.append(V[t]); F.append((V, n, V[t[np.argmax([Polygon(v[k]).area for k in t])]].mean(0), t, ar))
    no = outward([f[:3] for f in F], np.concatenate(T)); o = []
    for (V, _, pc, t, ar), n in zip(F, no): k = (np.cross(V[t[0, 1]] - V[t[0, 0]], V[t[0, 2]] - V[t[0, 0]]) @ n) < 0; o.append((V, n, t[:, ::-1] if k else t, ar, pc))
    return o
def murs(F, hf=None, mini=.15):
    """Murs coplanaires réunis : liste de (origine 2D, direction 2D vue de dehors, normale 2D, polygone (s, z))."""
    grp = {}; zlo = min(f[0][:, 2].min() for f in F); out = []
    for V, n, t, ar, pc in F:
        if abs(n[2]) > .1: continue
        m = math.hypot(n[0], n[1]); nx, ny = n[0] / m, n[1] / m; a = round(math.degrees(math.atan2(ny, nx)) / 2) % 180; grp.setdefault((a, round((V[0, 0] * nx + V[0, 1] * ny) / .12)), []).append((V, t, nx, ny))
    for g in grp.values():
        n = np.array(g[0][2:]); u = np.array([-n[1], n[0]]); O = n * (g[0][0][0, :2] @ n); pg = []
        for V, t, *_ in g: uv = np.stack([(V[:, :2] - O) @ u, V[:, 2]], -1); pg += [Polygon(uv[k]).buffer(.012, join_style='mitre') for k in t]
        for p in shapely.get_parts(unary_union(pg).buffer(-.011, join_style='mitre').simplify(.03).buffer(0)):
            if p.geom_type != 'Polygon' or p.area < mini: continue
            if hf is not None:                                                             # pente : le mur descend jusqu'au terrain
                r = np.asarray(shapely.orient_polygons(p).exterior.coords); add = []
                for (s0, y0), (s1, y1) in zip(r[:-1], r[1:]):
                    if s1 - s0 < .12 or (y0 + y1) / 2 > zlo + .8 or abs(y1 - y0) > .5: continue
                    e = np.linspace(s0, s1, max(2, int((s1 - s0) / 1.5) + 2)); lo = float(hf(*np.array([O + u * s + n * .35 + LOC[:2] for s in e]).T).min())
                    if lo < min(y0, y1) - .05: add.append(Polygon([(s0, lo - .4), (s1, lo - .4), (s1, y1 + .02), (s0, y0 + .02)]))
                if add: p = unary_union([p] + add).buffer(0); p = max(p.geoms, key=lambda g: g.area) if hasattr(p, 'geoms') else p
            out.append((O, u, n, p))
    return out
