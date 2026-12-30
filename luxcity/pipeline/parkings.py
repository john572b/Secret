"""Places de stationnement : rangées de part et d'autre des allées relevées dans OpenStreetMap, à défaut dans la longueur du terrain."""
import numpy as np, math, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
OUVERT = (None, 'surface', 'street_side', 'lane'); DEJA = {1703817906, 1703817908}      # parking du stade : dessiné avec le monument
def surfaces(A): return [(i, Polygon(o, h).buffer(0), t) for i, o, h, t in A if len(o) > 3 and t.get('amenity') == 'parking' and t.get('parking') in OUVERT]
class Rangs:
    """Cases déjà prises, pour ne jamais superposer deux places."""
    def __init__(s): s.g = {}; s.B = []
    def add(s, c, u, w, l):
        """Case : centre, axe du véhicule, largeur, longueur."""
        k = (int(c[0] // 6), int(c[1] // 6)); n = np.array([-u[1], u[0]]); P = Polygon([c + u * l / 2 + n * w / 2, c - u * l / 2 + n * w / 2, c - u * l / 2 - n * w / 2, c + u * l / 2 - n * w / 2]); Q = P.buffer(-.12)
        if any(Q.intersects(q) for a in (-1, 0, 1) for b in (-1, 0, 1) for q in s.g.get((k[0] + a, k[1] + b), ())): return False
        s.g.setdefault(k, []).append(P); s.B.append((c, u, w, l)); return True
def places(A, R, libre):
    """Liste (centre, axe, largeur, longueur). `libre` : surface d'asphalte réellement dégagée."""
    S = Rangs(); AL = [r for r in R if r['h'] == 'service' and not r['br']]; T = shapely.STRtree([r['g'] for r in AL]) if AL else None; RT = unary_union([r['g'].buffer(r['w'] / 2 + .1) for r in R if r['h'] != 'service'] or [Point(0, 0)]); shapely.prepare(libre)
    for i, g, t in surfaces(A):
        if i in DEJA: continue
        g = g.intersection(libre).difference(RT)
        for g in shapely.get_parts(g):
            if g.geom_type != 'Polygon' or g.area < 11: continue
            q = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = q[1] - q[0], q[3] - q[0]; o = q[0]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); la, lb = np.hypot(*a), np.hypot(*b); a, b = a / la, b / lb; full = g.area / (la * lb); G = g.buffer(.35); shapely.prepare(G); ok = lambda c, u, w, l: G.contains(Polygon([c + u * sx * l / 2 + np.array([-u[1], u[0]]) * sy * w / 2 for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]))
            if lb < 8 and full > .55:                                                     # bande le long d'une rue
                para = t.get('orientation') == 'parallel' or lb < 3.6; w, l = (min(lb, 2.4), 5.6) if para else (2.5, min(lb, 5.2)); st = l if para else w; n = int(la // st)
                for k in range(n): c = o + a * ((la - n * st) / 2 + (k + .5) * st) + b * (lb / 2); u = a if para else b; ok(c, u, w * .9, l * .9) and S.add(c, u, w, l)
                continue
            near = [AL[k]['g'].intersection(g) for k in T.query(g, 'intersects')] if T is not None else []; near = [x for y in near for x in shapely.get_parts(y) if x.geom_type == 'LineString' and x.length > 6]; n0 = len(S.B)
            if near:
                al = unary_union([x.buffer(2.5, cap_style='flat') for x in near]); shapely.prepare(al)
                for x in sorted(near, key=lambda x: -x.length):
                    c_ = np.asarray(x.simplify(.4).coords)
                    for p0, p1 in zip(c_[:-1], c_[1:]):
                        L_ = np.hypot(*(p1 - p0))
                        if L_ < 5: continue
                        d = (p1 - p0) / L_; m = np.array([-d[1], d[0]]); n = int((L_ - 1) // 2.5)
                        for sg in (1, -1):
                            run = []
                            for k in range(n + 1):                                        # pas de place isolée : au moins trois à la suite
                                c = p0 + d * ((L_ - n * 2.5) / 2 + (k + .5) * 2.5) + m * sg * 5.35
                                if k < n and ok(c, m, 2.3, 4.8) and not al.intersects(Point(c).buffer(1.1)): run.append(c); continue
                                if len(run) > 2: [S.add(x, m * sg, 2.5, 5.) for x in run]
                                run = []
            if (len(S.B) - n0) * 12.5 < .16 * g.area and g.area > 120:                    # allées non relevées : doubles rangées dans la longueur
                al = unary_union([x.buffer(3., cap_style='flat') for x in near] or [Point(0, 0)]); shapely.prepare(al); rows = [y for m_ in np.arange(0, lb, 16.) for y in (m_ + 2.7, m_ + 13.6)] if lb > 14 else [2.7] + ([lb - 2.7] if lb > 16 else [])
                for y in rows:
                    for x in np.arange(1.6, la - 1.2, 2.5):
                        c = o + a * x + b * y
                        if ok(c, b, 2.3, 4.8) and not al.intersects(Point(c).buffer(1.6)): S.add(c, b, 2.5, 5.)
    return S.B
def peinture(B, zone, hf, K, layer, tint, OX, OY):
    """Traits de séparation : une bande blanche de 10 cm entre deux places."""
    vu = set(); P, U, I = [], [], []; shapely.prepare(zone)
    for c, u, w, l in B:
        n = np.array([-u[1], u[0]])
        for sg in (1, -1):
            m = c + n * sg * w / 2; k = (round(m[0] / .7), round(m[1] / .7))
            if any((k[0] + a, k[1] + b) in vu for a in (-1, 0, 1) for b in (-1, 0, 1)) or not zone.contains(Point(m)): continue
            vu.add(k); b = len(P); e = n * .05
            for q in (-.5, 0, .5):
                for s in (1, -1): x = m + u * q * l + e * s; P.append([x[0] - OX, x[1] - OY, float(hf(*x)) + .014]); U.append([q * l + 4, .1 * (s > 0)])
            up = np.cross([*(u * l), 0], [*(e), 0])[2] > 0; I += [b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4, b + 3, b + 5, b + 4] if up is False else [b, b + 2, b + 1, b + 1, b + 2, b + 3, b + 2, b + 4, b + 3, b + 3, b + 4, b + 5]
    if P:
        P = np.array(P); I = np.array(I).reshape(-1, 3); nz = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])[:, 2]; I[nz < 0] = I[nz < 0][:, ::-1]; K.add(P, [0, 0, 1], np.array(U), layer, tint, I.reshape(-1), 1.)
    return len(vu)
