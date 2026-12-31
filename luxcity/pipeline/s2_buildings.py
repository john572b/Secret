"""Bâtiments : volumes et toits officiels LOD2.2, façades composées (travées, étages, soubassement, corniche, lucarnes, vitrines)."""
import numpy as np, pickle, shapely, math, json, sys, os
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from scipy.ndimage import map_coordinates
from common import *
from types import SimpleNamespace
import familles as FM
bld = pickle.load(open(D + 'bld.pkl', 'rb')); foot = pickle.load(open(D + 'foot.pkl', 'rb')); N, W, A = osm(); hf = Height(np.load(D + 'H.npy').astype('f8')); mns = np.load(D + 'mns.npy').astype('f8') - OZ
gr = pickle.load(open(D + 'ground.pkl', 'rb')); G = Geo(); WIN = []
VOIS = FM.Voisinage(A, foot, bld); ftree = shapely.STRtree(foot); Z = ZP; CENTRE = S_ == 'c'
def top(e, n): return map_coordinates(mns, [(N1 - np.atleast_1d(n)) * 2 - .5, (np.atleast_1d(e) - E0) * 2 - .5], order=1, mode='nearest')
shop = [(p, t) for i, p, t in N if t.get('shop') or t.get('amenity') in ('restaurant', 'cafe', 'bar', 'fast_food', 'pub', 'pharmacy', 'bank', 'ice_cream') or t.get('tourism') == 'hotel']
shop = shop or [((0., 0.), {})]; shopP = shapely.points([p for p, t in shop]); shopT = shapely.STRtree(shopP)
ped = unary_union([LineString(p) for i, p, t, r in W if t.get('highway') in ('pedestrian', 'living_street') and len(p) > 1 and (p[0][0] < 77420 or not CENTRE)] or [Point(0, 0)]).buffer(9); shapely.prepare(ped)
drive = unary_union([gr['Road'], ped.buffer(-6)]).buffer(14); shapely.prepare(drive)
# --- monuments et immeubles identifiés : (E, N) → style
SAND, BLOND, GREYST = srgb('#c9ad7c'), srgb('#dcc591'), srgb('#b9ab92')
NAMED = {'spuerkeess': ((76970, 74642), dict(st='stone', wall=srgb('#bd9f6f'), layer='ashlar', win=2, bay=3.1, gf=4.6, fl=4.4, ww=2.0, wh=2.9, frame='#e8e2d2', shops=0)),
         'arbed': ((77092, 74706), dict(st='stone', wall=srgb('#c4ab80'), layer='ashlar', win=2, bay=3.4, gf=4.8, fl=4.6, ww=2.1, wh=3.0, frame='#d9d2c0', shops=0)),
         'palais': ((77438, 75159), dict(st='stone', wall=BLOND, layer='ashlar', win=0, bay=3.4, gf=4.4, fl=4.3, ww=1.45, wh=2.6, frame='#24405e', shops=0)),
         'chambre': ((77456, 75118), dict(st='stone', wall=BLOND, layer='ashlar', win=2, bay=3.2, gf=4.6, fl=4.5, ww=1.6, wh=2.8, frame='#2d3f52', shops=0)),
         'mairie': ((77261, 75076), dict(st='stone', wall=srgb('#d8cbb0'), layer='ashlar', win=0, bay=3.3, gf=4.4, fl=4.4, ww=1.4, wh=2.6, frame='#f1ede2', shops=0)),
         'cercle': ((77234, 75197), dict(st='stone', wall=srgb('#cfb384'), layer='ashlar', win=1, bay=3.4, gf=4.8, fl=4.8, ww=1.7, wh=3.1, frame='#4a3a2c', shops=0)),
         'cathedrale': ((77351, 74983), dict(st='church', wall=srgb('#c3ad86'), layer='ashlar', win=7, bay=4.2, gf=3.5, fl=11, ww=1.5, wh=6.5, frame='#3a3a3a', shops=0)),
         'michel': ((77579, 75183), dict(st='church', wall=srgb('#d8c49c'), layer='ashlar_small', win=7, bay=5, gf=3, fl=11, ww=1.4, wh=5, frame='#3a3a3a', shops=0)),
         'trinite': ((77404, 74924), dict(st='church', wall=srgb('#d6c6a4'), layer='ashlar', win=7, bay=4.6, gf=3, fl=10, ww=1.4, wh=5, frame='#3a3a3a', shops=0)),
         'poste': ((77029, 75173), dict(st='stone', wall=srgb('#c2a878'), layer='rustic', win=1, bay=3.4, gf=5, fl=4.6, ww=1.9, wh=3.2, frame='#33414a', shops=0)),
         'casino': ((77021, 75026), dict(st='stone', wall=srgb('#d5bf94'), layer='ashlar', win=1, bay=3.4, gf=4.6, fl=4.4, ww=1.6, wh=2.9, frame='#efeadd', shops=0))}
GLASS = dict(st='modern', wall=srgb('#8f9498'), layer='metal', win=3, bay=1.6, gf=4.6, fl=3.8, ww=1.5, wh=2.95, frame='#3a3f44', shops=0)
if not CENTRE: NAMED = {k: v for k, v in dict(                                               # repères du trajet
    aerogareA=((83489, 77736), dict(GLASS, wall=srgb('#b9bdbf'), bay=3.0, ww=2.86, fl=4.6, wh=3.7)), aerogareB=((83297, 77533), dict(GLASS, wall=srgb('#c4c7c8'), bay=3.0, ww=2.86, fl=4.2, wh=3.3))).items() if Z.contains(Point(v[0]))}
CHURCH = dict(st='church', wall=srgb('#d8c49c'), layer='ashlar_small', win=7, bay=5, gf=3, fl=11, ww=1.4, wh=5, frame='#3a3a3a', shops=0); near = {}
for k, (p, s) in NAMED.items():
    i = int(ftree.nearest(Point(p))); near[i] = (k, s)
for _, o, i, t in A:
    if t.get('amenity') == 'place_of_worship' and t.get('building'):
        q = Polygon(o)
        for j in ftree.query(q, 'intersects'):
            if foot[j].intersection(q).area > .5 * foot[j].area and j not in near: near[int(j)] = ('eglise', CHURCH)
WALLS = ['#f2ecdc', '#f0e4c4', '#ead9ac', '#e8cf97', '#dcb87c', '#e9dfcd', '#f1efe8', '#e4e1d9', '#d6d2c8', '#e6cdb4', '#d3a588', '#d9cbb0', '#ccd3cf', '#f4f1ea', '#ebe1cc', '#cfd6da', '#c9b28c', '#e3d7c6']
FRAMES = ['#f1efe8', '#f1efe8', '#f1efe8', '#e4e0d4', '#39424a', '#2f3a33', '#5a3f2c', '#2b3b4d', '#7c3f33']
MOD = [('tiles', '#cfc5b4'), ('concrete', '#c4beb3'), ('tiles', '#a69c8d'), ('concrete', '#d9d4ca'), ('ashlar', '#cdb68f'), ('tiles', '#8d8a86'), ('tiles', '#dcd6ca')]

def outward(F, own_tri):
    """Oriente chaque face vers l'extérieur par parité d'intersections."""
    a, b, c = own_tri[:, 0], own_tri[:, 1], own_tri[:, 2]; e1, e2 = b - a, c - a; out = []
    for P, n, p in F:
        d = n + np.array([.0137, .0219, .0171]); h = np.cross(d, e2); det = (e1 * h).sum(-1); ok = np.abs(det) > 1e-9; f = 1 / np.where(ok, det, 1); s = p + n * .02 - a
        u = f * (s * h).sum(-1); q = np.cross(s, e1); v = f * (q @ d); t = f * (e2 * q).sum(-1); k = (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum(); out.append(-n if k & 1 else n)
    return out
def face(P):
    P = np.asarray(P, 'f8'); P = P[:-1] if np.allclose(P[0], P[-1]) else P; n = np.zeros(3)
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += np.cross(a - P[0], b - P[0])
    m = np.linalg.norm(n); return (P, n / m, m / 2) if m > 1e-6 else (P, None, 0)

def wall(O, u, n, pg, holes, layer, tint):
    """Mur plan percé : grille partagée calée sur les ouvertures (aucune jonction en T)."""
    a0, b0, a1, b1 = pg.bounds; hu = sorted({round(x, 3) for h in holes for x in (h[0], h[2])}); hv = sorted({round(x, 3) for h in holes for x in (h[1], h[3])})
    def lines(lo, hi, q, mx):
        c = [lo] + [x for x in q if lo + .02 < x < hi - .02] + [hi]; o = [c[0]]
        for x in c[1:]:
            if x - o[-1] < .015: continue
            k = max(1, math.ceil((x - o[-1]) / mx)); s = o[-1]; o += [s + (x - s) * i / k for i in range(1, k + 1)]
        return np.array(o)
    U, V = lines(a0, a1, hu, 3.6), lines(b0, b1, hv, 3.6); f = lambda uv: np.stack([O[0] + u[0] * uv[:, 0], O[1] + u[1] * uv[:, 0], uv[:, 1]], -1); rect = pg.area > .995 * (a1 - a0) * (b1 - b0); nu, nv = len(U), len(V)
    cu, cv = (U[1:] + U[:-1]) / 2, (V[1:] + V[:-1]) / 2; free = np.ones((nv - 1, nu - 1), bool)
    for h in holes: free[np.ix_((cv > h[1]) & (cv < h[3]), (cu > h[0]) & (cu < h[2]))] = False
    j, i = np.nonzero(free)
    if not len(i): return
    if not rect:
        bx = shapely.box(U[i], V[j], U[i + 1], V[j + 1]); shapely.prepare(pg); ins = shapely.contains(pg.buffer(.004), bx)
        for c in shapely.intersection(pg, bx[~ins]):
            for s in (c.geoms if hasattr(c, 'geoms') else [c]):
                if s.geom_type == 'Polygon' and s.area > 2e-3: v, t = tri(s); G.add(f(v), n, v + [u[2], 0], layer, tint, t) if len(t) else None
        i, j = i[ins], j[ins]
        if not len(i): return
    q = np.stack([j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i], -1); uq, inv = np.unique(q, return_inverse=True); inv = inv.reshape(-1, 4); uv = np.stack([U[uq % nu], V[uq // nu]], -1)
    G.add(f(uv), n, uv + [u[2], 0], layer, tint, inv[:, [0, 1, 2, 0, 2, 3]])

def sweep(O, u, n, a, b, z, prof, layer, tint, rough=1.0):
    """Moulure : profil (saillie, hauteur) extrudé de a à b le long du mur."""
    p = lambda s, o, h: np.array([O[0] + u[0] * s + n[0] * o, O[1] + u[1] * s + n[1] * o, z + h])
    for (o0, h0), (o1, h1) in zip(prof[:-1], prof[1:]): G.quad(p(a, o0, h0), p(b, o0, h0), p(b, o1, h1), p(a, o1, h1), layer, tint, [(a, h0), (b, h0), (b, h1 + abs(o1 - o0)), (a, h1 + abs(o1 - o0))], rough)
    for s, sg in ((a, 1), (b, -1)):
        P = [p(s, o, h) for o, h in prof] + [p(s, 0, prof[0][1])]; I = [k for i in range(1, len(P) - 1) for k in ((0, i, i + 1) if sg < 0 else (0, i + 1, i))]; G.add(P, np.array([-u[0] * sg, -u[1] * sg, 0]), [(o, h) for o, h in prof] + [(0, 0)], layer, tint, I, rough)
CORN = [(0, -.5), (.06, -.5), (.06, -.36), (.13, -.3), (.13, -.2), (.3, -.1), (.34, -.1), (.34, .03), (0, .06)]; GUT = [(.3, -.02), (.42, 0), (.46, .1), (.4, .12), (.0, .1)]

AWN = ['#7d1f24', '#1f4a3c', '#22344f', '#c9b48a', '#3a3533', '#a4572c', '#e2d9c4']
Z30 = Z.buffer(30); KS = list(SECTORS); PREV = [zone_of(k).buffer(30) for k in KS[:KS.index(S_)]]          # un bâtiment à cheval appartient au premier secteur qui le touche
PART, NP = int(sys.argv[1]), int(sys.argv[2])
from icones import ICONES, indices
ICO = set(sum((indices(foot, p) for p in ICONES.get(S_, {}).values()), []))                          # monuments refaits à la main par s2_icones.py
EXT = [0.]
stats = dict(modern=0, classic=0, stone=0, church=0, low=0); INFO = []
for bi, (geom, ft) in enumerate(zip(bld.geometry, foot)):
    if bi % NP != PART or bi in ICO or ft.is_empty or ft.area < 6 or not ft.intersects(Z30) or (not CENTRE and any(ft.intersects(q) for q in PREV)): continue
    r = np.random.default_rng(7919 * bi + 13); loc = np.array([OX, OY, OZ]); F = []; T = []
    for p in geom.geoms:
        P, n, ar = face(np.asarray(p.exterior.coords) - loc)
        if n is None or ar < .02: continue
        ax = np.argmax(np.abs(n)); keep = [i for i in range(3) if i != ax]; q = Polygon(P[:, keep], [np.asarray(h.coords)[:, keep] - loc[keep] for h in p.interiors])
        if not q.is_valid: q = q.buffer(0)
        if q.is_empty: continue
        q = max(q.geoms, key=lambda g: g.area) if hasattr(q, 'geoms') else q
        if q.geom_type != 'Polygon': continue
        d = n @ P[0]
        def lift(v, ax=ax, keep=keep, n=n, d=d): o = np.empty((len(v), 3)); o[:, keep] = v; o[:, ax] = (d - v @ n[keep]) / n[ax]; return o
        v, t = tri(q)
        if not len(t): continue
        V3 = lift(v); T.append(V3[t]); F.append((V3, n, V3[t[np.argmax([Polygon(v[k]).area for k in t])]].mean(0), t, ar))
    if not T: continue
    T = np.concatenate(T); no = outward([(f[0], f[1], f[2]) for f in F], T); zlo, zhi = T[..., 2].min(), T[..., 2].max(); c = ft.representative_point(); ground = float(np.min(hf(*np.array(ft.exterior.coords if ft.geom_type == 'Polygon' else ft.convex_hull.exterior.coords).T)))
    roofA = sum(f[4] for f, n in zip(F, no) if n[2] > .1); flatA = sum(f[4] for f, n in zip(F, no) if n[2] > .985); eave = np.median([f[0][:, 2].min() for f, n in zip(F, no) if n[2] > .1] or [zhi]); H = eave - ground; flat = flatA / max(roofA, 1)
    # --- style
    key, S = near.get(bi, (None, None)); east = CENTRE and (c.x > 77560 or c.y < 74760); royal = CENTRE and 76750 < c.x < 77010 and c.y > 74950
    if S: st = S['st']
    elif H < 3.4: st = 'low'
    elif flat > .55 and (H > 9 or ft.area > 500): st = 'modern'
    elif not CENTRE and ft.area > 650 and sum(f[4] for f, n in zip(F, no) if n[2] > .93) > .5 * roofA: st = 'modern'      # halles et centres d'affaires à toit presque plat
    else: st = 'classic'
    rf = np.random.default_rng(6700417 * (bi + 1)); fam = None
    if S is None and st in ('modern', 'classic'):
        tg = VOIS.tag(ft); fam = FM.famille(tg, H, ft.area, flat, VOIS.mitoyen(bi, ft), S_, rf, CENTRE)
        if fam is None and st == 'modern': fam = 'resid' if H < 22 else 'pierre'
    plat = fam in ('resid', 'resid70', 'pierre', 'brique', 'bandeau', 'verre', 'halle', 'cube')
    if fam: st = 'modern' if plat and flat > .5 or fam in ('halle', 'verre') else 'classic'
    stats[st] += 1
    if fam: S = FM.style(fam, H, rf); S['z0'] = float(np.median(hf(*np.array(ft.exterior.coords if ft.geom_type == 'Polygon' else ft.convex_hull.exterior.coords).T))) + .15; S['porte'] = S['garage'] = False
    belle = fam is None and st == 'classic' and H > 8.6 and rf.random() < (.62 if S_ in ('c', 'glacis', 'hollerich', 't06', 't07', 't08', 't11') else .3)
    if S is None:
        if st == 'modern':
            ly, co = MOD[r.integers(len(MOD))]; rib = r.random() < .4; S = dict(wall=srgb(co), layer=ly, win=3, bay=1.5 if rib else 2.7, gf=4.2, fl=3.55, ww=1.38 if rib else 1.8, wh=2.05 if rib else 2.0, frame='#2a2d31' if r.random() < .7 else '#8b8d8e', shops=1)
            if not CENTRE and H < 13 and ft.area > 1400 and r.random() < .7: S = dict(wall=srgb(['#b9bdbf', '#8d9296', '#d8d9d6', '#6f777d', '#a9a294'][r.integers(5)]), layer='metal', win=3, bay=5.2, gf=4.8, fl=4.2, ww=3.9, wh=1.5, frame='#3a3f44', shops=0)      # halle : bardage et bandeaux
            elif not CENTRE and (H > 24 or H > 12 and ft.area > 900) and r.random() < (.75 if H > 24 else .45): S = dict(GLASS, wall=srgb(['#6d747b', '#9aa0a4', '#4b5056', '#b3aa9a', '#5d6a72'][r.integers(5)]), bay=[1.6, 1.6, 2.8][r.integers(3)], shops=1); S['ww'] = S['bay'] - .1
        else:
            stone = r.random() < (.55 if royal or CENTRE and c.y < 74760 else .2); co = srgb(['#cdb283', '#d6bf94', '#c7b08a', '#c0a274'][r.integers(4)]) if stone else srgb(WALLS[r.integers(len(WALLS))]) * r.uniform(.86, 1.0)
            S = dict(wall=co, layer='ashlar' if stone else 'plaster', win=1 if r.random() < .12 else 0, bay=r.uniform(2.35, 3.0), gf=r.uniform(3.5, 4.1), fl=r.uniform(3.1, 3.5), ww=r.uniform(1.02, 1.25), wh=r.uniform(1.75, 2.1), frame=FRAMES[r.integers(len(FRAMES))], shops=1)
    trim = (srgb(['#cbb48a', '#d8cbb0', '#e6e0d2', '#dcd8ce', '#c9bfae', '#efece4'][r.integers(6)]) if rf.random() < .72 else S['wall'] * 1.12) if S['layer'] == 'plaster' else S['wall'] * 1.06;
    if belle: S['win'] = 15; S['bay'] = max(S['bay'], 2.55); S['fl'] = max(S['fl'], 3.35); S['wh'] = max(S['wh'], 2.05); S['ww'] = min(S['ww'], 1.2)
    if fam: trim = S['trim']
    frame = srgb(S['frame']); shut = not fam and st == 'classic' and r.random() < .22 and not royal; balc = not fam and st in ('classic', 'stone') and r.random() < .4; pil = not fam and st == 'classic' and r.random() < .55; band = not fam and st in ('classic', 'stone') and r.random() < .7
    r.integers(4), r.uniform(); px_ = FM.toit(ft); rl, slate = FM.couverture(px_, True, rf); rp, plate = FM.couverture(px_, False, rf)
    if key: rl, slate = 'slate', srgb('#474a52')
    if key == 'spuerkeess' : slate = srgb('#4a4d53')
    ridge = []
    for (V3, _, pc, t, ar), n in zip(F, no):
        if n[2] < -.1:                                                                    # dessous de porche, d'encorbellement ou d'avant-toit : ferme le volume
            if V3[:, 2].min() > ground + 1.8: tt = t if (np.cross(V3[t[0, 1]] - V3[t[0, 0]], V3[t[0, 2]] - V3[t[0, 0]]) @ n) > 0 else t[:, ::-1]; G.add(V3, n, V3[:, :2], L['plaster'], S['wall'] * .85, tt)
            continue
        if n[2] > .1:
            tt = t if (np.cross(V3[t[0, 1]] - V3[t[0, 0]], V3[t[0, 2]] - V3[t[0, 0]]) @ n) > 0 else t[:, ::-1]
            if n[2] > .985: G.add(V3, n, V3[:, :2], L[rp] if st == 'modern' or flat > .5 else L['metal'], plate if st == 'modern' or flat > .5 else srgb('#6d7278'), tt)
            else:
                h = np.array([-n[1], n[0], 0]) / math.hypot(n[0], n[1]); s = np.cross(n, h); copper = (key == 'spuerkeess' and pc[2] > ground + 34) or (key in ('michel', 'eglise') and n[2] < .45 and ar < 60)
                G.add(V3, n, np.stack([V3 @ h, V3 @ s], -1), L['copper'] if copper else L[rl], srgb('#5f9a80') if copper else slate, tt)
                if st == 'classic' and ar > 14: k = np.argmax(V3[:, 2]); ridge.append((V3[k], h))
    rr = np.random.default_rng(104729 * bi + 7)
    for (V3, _, pc, t, ar), n in zip(F, no):
        if st in ('classic', 'stone') and .45 < n[2] < .93 and ar > 22 and rr.random() < .75:   # fenêtres de toit affleurantes
            h = np.array([-n[1], n[0], 0]) / math.hypot(n[0], n[1]); s = np.cross(n, h); q2 = np.stack([(V3 - pc) @ h, (V3 - pc) @ s], -1); pgR = unary_union([Polygon(q2[k]).buffer(.01) for k in t]).buffer(-.9); y = rr.uniform(-.5, .5)
            for x in np.arange(-6, 6.1, 2.7)[:5]:
                if pgR.is_empty or not pgR.contains(Point(x, y)) or rr.random() < .35: continue
                o = pc + h * x + s * y; G.box(o, h * .42, s * .62, n * .09, L['metal'], srgb('#3a3d40'), .5); G.quad(*[o + n * .1 + h * a * .35 + s * b * .55 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], L['paint'], srgb('#20262d'), None, .05)
        if n[2] > .985 and ar > 90 and st in ('modern', 'stone'):                                # toits plats : édicule technique, groupes froids, gaines
            q2 = V3[:, :2] - pc[:2]; pgR = unary_union([Polygon(q2[k]).buffer(.01) for k in t]).buffer(-2.6); a = rr.uniform(0, 3.14) if ft.area < 0 else math.atan2(*(np.asarray(ft.minimum_rotated_rectangle.exterior.coords)[1] - np.asarray(ft.minimum_rotated_rectangle.exterior.coords)[0])[::-1]); e1 = np.array([math.cos(a), math.sin(a), 0]); e2 = np.array([-e1[1], e1[0], 0])
            for k in range(int(min(9, 2 + ar / 110))):
                b = pgR.bounds if not pgR.is_empty else None
                if b is None: break
                x, y = rr.uniform(b[0], b[2]), rr.uniform(b[1], b[3]); w, d, hh = ((2.2, 1.6, 2.3) if k == 0 and ar > 260 else (rr.uniform(.5, 1.3), rr.uniform(.45, .8), rr.uniform(.7, 1.3)))
                if not pgR.contains(Point(x, y)): continue
                o = np.array([pc[0] + x, pc[1] + y, pc[2]]); G.box(o, e1 * w, e2 * d, [0, 0, hh], L['metal'], srgb(['#a9adb0', '#8e9396', '#c2c4c4'][rr.integers(3)]), .7)
                if k and rr.random() < .6: G.lathe(o + [0, 0, hh], [(min(w, d) * .75, 0), (min(w, d) * .75, .09), (min(w, d) * .6, .1), (0, .06)], L['metal'], srgb('#2c2f31'), 10, .6)
    if ridge and ft.area > 45:
        ridge.sort(key=lambda q: -q[0][2])
        for P, h in ridge[:1 + (r.random() < .45)] if not fam else ridge[:int(rf.random() < .7)]:
            q = P[:2] + h[:2] * (.9 if ft.contains(Point(*(P[:2] + h[:2] * .9 + loc[:2]))) else -.9)
            if ft.contains(Point(*(q + loc[:2]))): 
                G.box([q[0], q[1], P[2] - 1.4], h * .27, np.array([-h[1], h[0], 0]) * .48, [0, 0, 2.5], L['brick' if fam else 'rustic'] if r.random() < .5 else L['plaster'], trim * .8 if not fam else FM.BRIQUE[bi % 7] if bi % 2 else trim * .7); G.box([q[0], q[1], P[2] + 1.1], h * .33, np.array([-h[1], h[0], 0]) * .54, [0, 0, .12], L['ashlar'], trim * .7)
                for s in () if fam else (-.24, .24): G.lathe([q[0] - h[1] * s, q[1] + h[0] * s, P[2] + 1.22], [(.11, 0), (.09, .42), (.12, .45), (.07, .45)], L['plaster'], srgb('#a8583c'), 8)
    style = np.random.default_rng(15485863 + bi); quoin = not fam and st == 'classic' and style.random() < .45; dent = not fam and (st == 'stone' or style.random() < .3) and st != 'church'; mode = style.integers(3); mode = 9 if fam in ('resid', 'resid70', 'halle', 'cube', 'brique') else 0 if fam == 'bandeau' and mode == 2 else mode; fin_c = srgb(['#2e3236', '#8d8f8e', '#b7a88c', '#6b4a34', '#d6d4ce'][style.integers(5)]); fin_m = style.random() < .5
    # --- murs regroupés par plan
    grp = {}
    for (V3, _, pc, t, ar), n in zip(F, no):
        if abs(n[2]) > .1: continue
        m = math.hypot(n[0], n[1]); nx, ny = n[0] / m, n[1] / m; a = round(math.degrees(math.atan2(ny, nx)) / 2) % 180; grp.setdefault((a, round((V3[0, 0] * nx + V3[0, 1] * ny) / .12)), []).append((V3, t, nx, ny))
    for g in grp.values():
        nx, ny = g[0][2], g[0][3]; n = np.array([nx, ny, 0.]); u2 = np.array([-ny, nx]); O2 = n[:2] * (g[0][0][0, :2] @ n[:2]); pgs = []
        for V3, t, _, _ in g: uv = np.stack([(V3[:, :2] - O2) @ u2, V3[:, 2]], -1); pgs += [Polygon(uv[k]).buffer(.012, join_style='mitre') for k in t]
        un = unary_union(pgs).buffer(-.011, join_style='mitre').simplify(.03).buffer(0)
        for pg in (un.geoms if hasattr(un, 'geoms') else [un]):
            if pg.geom_type != 'Polygon' or pg.area < .15: continue
            # le volume officiel a un fond plat : dans une pente, le mur s'arrête en l'air ; on le descend jusqu'au terrain
            ring = np.asarray(shapely.orient_polygons(pg).exterior.coords); add = []
            for (s0, y0), (s1, y1) in zip(ring[:-1], ring[1:]):
                if s1 - s0 < .12 or (y0 + y1) / 2 > zlo + .8 or abs(y1 - y0) > .5: continue
                e_ = np.linspace(s0, s1, max(2, int((s1 - s0) / 1.5) + 2)); q_ = np.array([O2 + u2 * s + n[:2] * .35 + loc[:2] for s in e_]); lo = float(hf(*q_.T).min())
                if lo < min(y0, y1) - .05: add.append(Polygon([(s0, lo - .4), (s1, lo - .4), (s1, y1 + .02), (s0, y0 + .02)])); EXT[0] += (s1 - s0) * (min(y0, y1) - lo)
            if add:
                pg = unary_union([pg] + add).buffer(0); pg = max(pg.geoms, key=lambda g: g.area) if hasattr(pg, 'geoms') else pg
            a0, z0, a1, z1 = pg.bounds; wd = a1 - a0; u = np.array([u2[0], u2[1], (nx * 37.7 + ny * 17.3) % 5]); O = O2; ptxy = lambda s, o=.0: O + u2 * s + n[:2] * o + loc[:2]
            ss = np.linspace(a0 + .1, a1 - .1, max(2, int(wd / 2) + 2)); gp = np.array([ptxy(s, .7) for s in ss]); gz = hf(*gp.T) + .12; touch = z0 < gz.max() + 1.0
            oth = lambda s, z, o=.6: (lambda q: any(k != bi and foot[k].contains(Point(q)) for k in ftree.query(Point(q))) and top(*q)[0] > z - .3)(ptxy(s, o))
            if not touch and wd < 3.2 and z1 - z0 < 3.6:                                  # lucarne
                front = wd > .75 and z1 - z0 > .8 and pg.area > .62 * wd * (z1 - z0); wall(O, u, n, pg, [], L['paint'] if front and st != 'modern' else L[rl], srgb('#d8d3c6') if front and st != 'modern' else slate)
                if front: w, h = min(wd - .28, 1.5), min(pg.area / wd - .3, 1.7); (w > .4 and h > .45) and WIN.append([*(ptxy((a0 + a1) / 2, .09) - loc[:2]), z0 + .16, nx, ny, w, h, 6, *srgb('#d8d3c6'), *(frame if S['frame'][1] == 'f' else srgb('#ece9df')), r.random(), 0])
                continue
            wn = len(WIN); lay_ = L[S['layer']]; tint = S['wall']; holes = []; doors = []; base = float(np.median(gz)) if touch else z0; street = touch and shapely.contains_xy(drive, *ptxy((a0 + a1) / 2, 3)); half = st != 'low' and wd > 1.6 and z1 - base > 2.2
            soc = (S['z0'] + S['gf'] - .12, S['sl'], S['socle']) if touch and fam in ('resid', 'resid70') and S['nf'] > 1 else None; deco = []; is_shop = False
            if half and fam:
                ctx = SimpleNamespace(a0=a0, a1=a1, z1=z1, base=base, pg=pg, touch=touch, street=street, oth=oth, nx=nx, ny=ny, pt=lambda s: ptxy(s) - loc[:2], sol=lambda s: float(hf(*ptxy(s, .6))) + .1, dans=lambda s, o: ft.contains(Point(*ptxy(s, o))), shop=street and wd > 3.5 and (shapely.contains_xy(ped, *ptxy((a0 + a1) / 2, 2)) and rf.random() < .8 or len(shopT.query(LineString([ptxy(a0), ptxy(a1)]).buffer(5), 'intersects')) > 0))
                holes, doors, W1, deco = FM.percer(S, ctx, rf); WIN += W1
            elif st == 'low' and touch and wd > 2.5 and wd < 26 and z1 - base > 1.9 and ft.area < 420 and shapely.contains_xy(drive, *ptxy((a0 + a1) / 2, 5)):        # garages : une porte par box
                nb = max(1, int(wd / 2.75)); b_ = wd / nb; hg = min(2.1, z1 - base - .3); cg = [srgb('#e4e3de'), srgb('#6b6f72'), srgb('#5a4334'), srgb('#8f9a96')][rf.integers(4)]
                for j in range(nb):
                    s = a0 + b_ * (j + .5); g_ = float(hf(*ptxy(s, .6))) + .14
                    if hg > 1.7 and pg.contains(box(s - b_ / 2 + .12, g_ + .4, s + b_ / 2 - .12, g_ + hg + .05)) and not oth(s, g_ + 1): holes.append((s - b_ / 2 + .14, g_, s + b_ / 2 - .14, g_ + hg)); WIN.append([*(ptxy(s) - loc[:2]), g_, nx, ny, b_ - .28, hg, 12, *(tint * 1.0), *cg, rf.random(), 0])
            elif half and st != 'church':
                is_shop = S['shops'] and street and wd > 3.5 and (shapely.contains_xy(ped, *ptxy((a0 + a1) / 2, 2)) and r.random() < .8 or len(shopT.query(LineString([ptxy(a0), ptxy(a1)]).buffer(5), 'intersects')) > 0)
                H1 = z1 - base; top_ = z1 - (.75 if st != 'modern' else .5); nb = max(1, int((wd - .5) / S['bay'])); bay = (wd - .4) / nb; ww = min(S['ww'], bay - .35) if st != 'modern' or S['bay'] > 2 else bay - .09; zf = base; k = 0; door_i = nb // 2 if street and not is_shop and r.random() < .85 else -1; bi_ = r.integers(1, 3)
                while zf < top_ - 1.2 and ww > .45:
                    fh = S['gf'] if k == 0 and touch else S['fl']
                    if k == 0 and touch and is_shop:
                        ns = max(1, round(wd / 4.4)); bs = (wd - .3) / ns
                        for j in range(ns):
                            s = a0 + .15 + bs * (j + .5); zz = float(hf(*ptxy(s, .6))) + .14; w, h = bs - .55, min(S['gf'] - .75, z1 - zz - .4)
                            if h > 2 and w > 1.2 and pg.contains(box(s - w / 2 - .05, zz + .3, s + w / 2 + .05, zz + h + .05)) and not oth(s, zz + 1): holes.append((s - w / 2, zz, s + w / 2, zz + h)); doors.append((s - w / 2, s + w / 2)); WIN.append([*(ptxy(s) - loc[:2]), zz, nx, ny, w, h, 4, *(trim if r.random() < .5 else srgb(['#2b2d30', '#3b2a22', '#23352f', '#4a1f22'][r.integers(4)])), *srgb(['#1f2123', '#2c2a28', '#6b5a41'][r.integers(3)]), r.random(), 0])
                    else:
                        wh = min(S['wh'] * (1 if k < 2 else .94 if k == 2 else .85), top_ - zf - .75, fh - .85); sill = (.95 if touch and k == 0 and st != 'modern' else .85) if S['bay'] > 2 or st != 'modern' else .75
                        if wh > .8:
                            for j in range(nb):
                                s = a0 + .2 + bay * (j + .5); isd = k == 0 and touch and j == door_i; w, h, zb = (max(min(1.35, bay - .4), .9), min(2.75, S['gf'] - .7), float(hf(*ptxy(s, .6))) + .16) if isd else (ww, wh, zf + sill)
                                gl = float(hf(*ptxy(s, .6)))
                                if not isd and zb < gl + .45: continue
                                if not pg.contains(box(s - w / 2 - .12, zb - (0 if isd else .12), s + w / 2 + .12, zb + h + .12)) and not (isd and pg.contains(box(s - w / 2 - .1, zb + .4, s + w / 2 + .1, zb + h + .1))): continue
                                if oth(s, zb + h * .5) or oth(s, zb + .3, 1.4): continue
                                holes.append((s - w / 2, zb, s + w / 2, zb + h)); fl = (2 if balc and k == bi_ and not isd else (1 if k == 1 and j % 2 == (nb // 2) % 2 else 0) if S['win'] == 15 else 1 if shut and k > 0 and bay > ww * 1.95 else 0)
                                if isd: doors.append((s - w / 2 - .15, s + w / 2 + .15))
                                WIN.append([*(ptxy(s) - loc[:2]), zb, nx, ny, w, h, 5 if isd else S['win'], *trim, *(srgb(['#3a2a20', '#22382f', '#27364a', '#5b2226', '#4a3a2a'][r.integers(5)]) if isd else frame), r.random(), fl])
                    zf += fh; k += 1
                if belle and street and touch and H1 > 9.5 and 5.2 < wd < 17 and rf.random() < .34:                # bow-window sur les étages courants
                    j = nb // 2 if nb % 2 else (nb // 2 if rf.random() < .5 else nb // 2 - 1); s = a0 + .2 + bay * (j + .5); w = min(2.7, bay * 1.02 + .3); ne = int((z1 - 1.0 - base - S['gf']) // S['fl']); zb = base + S['gf']; ne = min(ne, 3)
                    if ne > 0 and s - w / 2 > a0 + .2 and s + w / 2 < a1 - .2 and not any(oth(x, zb + 1, 1.7) for x in (s - w / 2, s, s + w / 2)):
                        keep = [i for i in range(wn, len(WIN)) if not (abs((np.array(WIN[i][:2]) - O) @ u2 - s) < w / 2 + WIN[i][5] / 2 and zb - .1 < WIN[i][2] < zb + ne * S['fl'])]; gone = [i for i in range(wn, len(WIN)) if i not in keep]
                        for i in gone: a_ = (np.array(WIN[i][:2]) - O) @ u2; holes[:] = [h for h in holes if not (abs((h[0] + h[2]) / 2 - a_) < .02 and abs(h[1] - WIN[i][2]) < .02)]
                        WIN[wn:] = [WIN[i] for i in keep]; [WIN.append([*(ptxy(s) - loc[:2]), zb + S['fl'] * q, nx, ny, w, S['fl'], 14, *trim, *frame, rf.random(), (1 if q == 0 else 0) + (2 if q == ne - 1 else 0)]) for q in range(ne)]
                if band and touch and H1 > 6 and k > 1: sweep(O, u, n, a0, a1, base + S['gf'] - .12, [(0, 0), (.07, .03), (.07, .17), (0, .22)], L['ashlar'], trim)
            elif st == 'church' and half and wd > 3:
                nb = max(1, int(wd / S['bay'])); bay = wd / nb
                for j in range(nb):
                    s = a0 + bay * (j + .5); h = min(S['wh'], (z1 - base) * .55); zb = base + min(3.2, (z1 - base) * .3)
                    if h > 1.6 and pg.contains(box(s - S['ww'] / 2 - .3, zb - .3, s + S['ww'] / 2 + .3, zb + h + .3)) and not oth(s, zb + h / 2): holes.append((s - S['ww'] / 2, zb, s + S['ww'] / 2, zb + h)); WIN.append([*(ptxy(s) - loc[:2]), zb, nx, ny, S['ww'], h, 7, *trim, *frame, r.random(), 0])
            if soc and soc[0] < z1 - 1.5:                                                    # rez-de-chaussée d'une autre matière
                for z_a, z_b, l_, t_ in ((-1e3, soc[0], L[soc[1]], soc[2]), (soc[0], 1e4, lay_, tint)):
                    q = pg.intersection(box(a0 - 1, z_a, a1 + 1, z_b))
                    for q in (q.geoms if hasattr(q, 'geoms') else [q]): q.geom_type == 'Polygon' and q.area > .02 and wall(O, u, n, q, [(h[0], max(h[1], z_a), h[2], min(h[3], z_b)) for h in holes if h[3] > z_a and h[1] < z_b], l_, t_)
            else: wall(O, u, n, pg, holes, lay_, tint)
            if st in ('low',) or wd < .9: continue
            for d_ in deco:                                                                  # panneaux d'accent, filets et bandes hautes
                if d_[0] == 'panneau':
                    _, x, zb, w, h, co = d_
                    if pg.contains(box(x - .02, zb - .02, x + w + .02, zb + h + .02)) and not any(q[0] < x + w and q[2] > x and q[1] < zb + h and q[3] > zb for q in holes): sweep(O, u, n, x, x + w, zb, [(0, 0), (.022, 0), (.022, h), (0, h)], L['paint'], co, .55)
                elif d_[0] in ('bande', 'filet') and pg.contains(box(a0 + .05, d_[1] - .02, a1 - .05, d_[1] + d_[2] + .02)) and not any(q[1] < d_[1] + d_[2] and q[3] > d_[1] for q in holes): sweep(O, u, n, a0, a1, d_[1], [(0, 0), (.04, 0), (.04, d_[2]), (0, d_[2])], L['metal'], d_[3], .5)
            p3 = lambda s, o, z: np.array([*(O + u2 * s + n[:2] * o), z])
            if touch and st != 'modern' and (not fam or fam in ('pavillon', 'rangee')):                                                   # soubassement interrompu aux portes
                ph = .38 if fam else .62 if st == 'classic' else .95; cuts = [a0 - .05] + [x for d in sorted(doors) for x in d] + [a1 + .05]
                for a, b in zip(cuts[::2], cuts[1::2]):
                    if b - a < .12: continue
                    ns = max(1, int((b - a) / 4)); e = np.linspace(a, b, ns + 1); ze = hf(*np.array([ptxy(s, .5) for s in e]).T) + .12 + ph; col = S['socle'] if fam else trim * .82
                    if ze.max() > z1 - .5: continue
                    for q in range(ns):
                        s0, s1, y0, y1 = e[q], e[q + 1], ze[q], ze[q + 1]; G.quad(p3(s0, .07, y0 - ph - .8), p3(s1, .07, y1 - ph - .8), p3(s1, .07, y1), p3(s0, .07, y0), L['ashlar'], col, [(s0, 0), (s1, 0), (s1, ph + .8), (s0, ph + .8)]); G.quad(p3(s0, .07, y0), p3(s1, .07, y1), p3(s1, 0, y1 + .04), p3(s0, 0, y0 + .04), L['ashlar'], col)
            if pil and touch and wd > 4:
                for a, b in ((a0, a0 + .42), (a1 - .42, a1)):
                    zt = z1 - .45
                    if pg.contains(box(a + .05, base + 1, b - .05, zt - .1)) and not oth((a + b) / 2, zt): G.quad(p3(a, .035, base - .3), p3(b, .035, base - .3), p3(b, .035, zt), p3(a, .035, zt), L['rustic'], trim, [(a, 0), (b, 0), (b, zt - base + .3), (a, zt - base + .3)]); [G.quad(p3(x, .035 * (s < 0), base - .3), p3(x, .035 * (s > 0), base - .3), p3(x, .035 * (s > 0), zt), p3(x, .035 * (s < 0), zt), L['rustic'], trim) for x, s in ((a, 1), (b, -1))]
            if touch and st in ('classic', 'stone') and not fam and wd > 3 and z1 - base > 6:               # cordons d'étage, chaînes d'angle, denticules, descente d'eau
                lv = [base + S['gf'] - .12 + S['fl'] * q for q in range(1, int((z1 - 1.2 - base - S['gf']) / S['fl']) + 1)]
                if style.random() < .55 and not balc:
                    for z in lv:
                        if pg.contains(box(a0 + .05, z - .02, a1 - .05, z + .2)) and not any(q[1] < z + .16 and q[3] > z for q in holes): sweep(O, u, n, a0, a1, z, [(0, 0), (.045, .02), (.045, .12), (0, .15)], L['ashlar'], trim)
                if quoin and not pil:
                    for a, sg in ((a0, 1), (a1, -1)):
                        z = base + .7; q = 0
                        while z < z1 - .75:
                            w = .52 if q % 2 else .34; b0, b1 = (a, a + w) if sg > 0 else (a - w, a)
                            if pg.contains(box(b0 + .02, z, b1 - .02, z + .36)) and not any(k[0] < b1 and k[2] > b0 and k[1] < z + .36 and k[3] > z for k in holes) and not oth((b0 + b1) / 2, z + .2): G.quad(p3(b0, .035, z), p3(b1, .035, z), p3(b1, .035, z + .34), p3(b0, .035, z + .34), L['ashlar'], trim, [(b0, z), (b1, z), (b1, z + .34), (b0, z + .34)]); G.quad(p3(b0, 0, z + .36), p3(b0, .035, z + .34), p3(b1, .035, z + .34), p3(b1, 0, z + .36), L['ashlar'], trim); e_ = b1 if sg > 0 else b0; G.quad(p3(e_, 0, z), p3(e_, .035, z), p3(e_, .035, z + .34), p3(e_, 0, z + .34), L['ashlar'], trim)
                            z += .38; q += 1
                if dent and pg.contains(box(a0 + .1, z1 - .62, a1 - .1, z1 - .4)) and not oth((a0 + a1) / 2, z1):
                    for s in np.arange(a0 + .2, a1 - .15, .34): G.box(p3(s, .13, z1 - .3), np.array([*u2, 0]) * .08, n * .09, [0, 0, .17], L['ashlar'], trim)
                if street and style.random() < .8:
                    s = a0 + .16 if style.random() < .5 else a1 - .16; gl = float(hf(*ptxy(s, .3))) + .1
                    if not oth(s, z1 - 1) and pg.contains(box(s - .05, gl + 1, s + .05, z1 - .7)): G.lathe(p3(s, .13, gl), [(.055, 0), (.055, z1 - .45 - gl)], L['metal'], srgb('#6a6f73'), 6, .6); [G.box(p3(s, .08, z), np.array([*u2, 0]) * .075, n * .08, [0, 0, .04], L['metal'], srgb('#4e5357')) for z in np.arange(gl + 1.2, z1 - 1, 3.1)]
            if st == 'modern' and wd > 4 and z1 - base > 6 and not oth((a0 + a1) / 2, (base + z1) / 2):
                zf = (S['z0'] if fam else base) + (S['gf'] if touch else 0); fl_ = []
                while zf < z0 + 1: zf += S['fl']
                while zf < z1 - 1.5: fl_.append(zf); zf += S['fl']
                clear = lambda s0, s1, z, h: pg.contains(box(s0 + .02, z, s1 - .02, z + h))
                if mode == 0:                                                               # nez de dalle filants
                    for z in fl_: clear(a0, a1, z - .1, .3) and sweep(O, u, n, a0, a1, z - .12, [(0, 0), (.16, 0), (.16, .2), (0, .24)], L['metal' if fin_m else 'concrete'], fin_c)
                elif mode == 1 and fl_:                                                     # lames verticales entre les travées
                    nb = max(1, int((wd - .5) / S['bay'])); bay = (wd - .4) / nb
                    for j in range(nb + 1): s = a0 + .2 + bay * j; clear(s - .06, s + .06, fl_[0], z1 - .5 - fl_[0]) and G.box(p3(s, .14, fl_[0] - .1), np.array([*u2, 0]) * .045, n * .16, [0, 0, z1 - .35 - fl_[0]], L['metal'], fin_c, .6)
                elif fl_:                                                                    # allèges en retrait et montants plats
                    for z in fl_: clear(a0, a1, z - .06, .16) and sweep(O, u, n, a0, a1, z - .06, [(0, 0), (.05, 0), (.05, .1), (0, .12)], L['metal'], fin_c * .7)
                    for s in np.linspace(a0 + .15, a1 - .15, max(2, int(wd / 5.4) + 1)): clear(s - .1, s + .1, fl_[0], z1 - .5 - fl_[0]) and not any(q[0] < s + .16 and q[2] > s - .16 for q in holes) and G.box(p3(s, .06, fl_[0]), np.array([*u2, 0]) * .13, n * .07, [0, 0, z1 - .4 - fl_[0]], L[S['layer']], S['wall'] * .9)
            for w0 in WIN[wn:]:                                                              # vitrines : store banne ou enseigne drapeau
                if w0[7] != 4 or st == 'modern' and style.random() < .5: continue
                s = (np.array(w0[:2]) - O) @ u2; w, zt = w0[5], w0[2] + w0[6]
                if style.random() < .34:
                    c = srgb(AWN[style.integers(len(AWN))]); z = zt + .12; d = 1.15; a, b = s - w / 2 - .05, s + w / 2 + .05
                    if z < z1 - .3:
                        ns = max(2, int(w / .32))
                        for k in range(ns):
                            x0, x1 = a + (b - a) * k / ns, a + (b - a) * (k + 1) / ns; cc = c if k % 2 or c.sum() > 1.6 else np.array([.78, .74, .66])
                            for q in (0, 1): e = -.012 * q; P = [p3(x0, d, z - .62 + e), p3(x1, d, z - .62 + e), p3(x1, .02, z + e), p3(x0, .02, z + e)]; G.quad(*(P[::-1] if q else P), L['paint'], cc, None, .9)
                            P = [p3(x0, d, z - .84), p3(x1, d, z - .84), p3(x1, d, z - .62), p3(x0, d, z - .62)]; G.quad(*P, L['paint'], cc, None, .9); G.quad(*P[::-1], L['paint'], cc, None, .9)
                elif style.random() < .55:
                    c = srgb(AWN[style.integers(len(AWN))]); x = s + w / 2 + .12; z = zt + .35
                    if z < z1 - 1.2 and x < a1: G.box(p3(x, .42, z), np.array([*u2, 0]) * .04, n * .34, [0, 0, .62], L['paint'], c, .5); G.box(p3(x, .06, z + .28), np.array([*u2, 0]) * .02, n * .06, [0, 0, .05], L['metal'], srgb('#202223'))
            if z1 - base > 4 or not touch and wd > 3.2:                                     # corniche sur les bords hauts horizontaux
                q = np.asarray(shapely.orient_polygons(pg).exterior.coords)
                for (s0, y0), (s1, y1) in zip(q[:-1], q[1:]):
                    if s0 > s1 and abs(y0 - y1) < .06 and s0 - s1 > 1.2 and y0 > base + 3 and not oth((s0 + s1) / 2, y0):
                        if st == 'modern': sweep(O, u, n, s1 - .05, s0 + .05, y0, [(0, -.25), (.05, -.25), (.05, .12), (-.2, .12)], L['metal'], S['al'] if fam and S['al'].sum() < 1.6 else srgb('#77787a'))
                        elif fam: sweep(O, u, n, s1 - .25, s0 + .25, y0, [(0, -.2), (.24, -.06), (.26, .06), (0, .08)], L['plaster'], srgb('#e9e7e1')); sweep(O, u, n, s1 - .3, s0 + .3, y0, [(a - .06, b) for a, b in GUT], L['metal'], srgb('#5b6066'))
                        else: sweep(O, u, n, s1 - .3, s0 + .3, y0, CORN, L['ashlar'], trim); sweep(O, u, n, s1 - .3, s0 + .3, y0, GUT, L['metal'], srgb('#5b6066'))
    if H > 3 and ft.area > 14:                                                             # noyau plein, 90 cm derrière les façades : rien ne se voit à travers
        zt = min([f[0][:, 2].min() for f, n in zip(F, no) if n[2] > .1 and f[4] > 4] or [eave]) - .4; zt = zt if zt > ground + 2.6 else ground + min(H, 6) * .7
        for q in shapely.get_parts(shapely.orient_polygons(ft.buffer(-.9, join_style='mitre').simplify(.25))):
            if q.geom_type != 'Polygon' or q.area < 4: continue
            for rg in [q.exterior] + list(q.interiors):
                c_ = np.asarray(rg.coords) - loc[:2]
                for a_, b_ in zip(c_[:-1], c_[1:]): G.quad([*a_, ground - .5], [*b_, ground - .5], [*b_, zt], [*a_, zt], L['plaster'], np.array([.05, .046, .042]))
    INFO.append((bi, st, key, float(H), float(ground), fam or ('belle' if belle else None)))
pickle.dump((G.merged(), np.array(WIN, 'f4').reshape(len(WIN), 16), INFO), open(D + f'bpart{PART}.pkl', 'wb')); print(PART, stats, len(WIN), 'murs prolongés', round(EXT[0]), 'm²', flush=True)
