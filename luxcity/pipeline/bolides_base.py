"""Voitures de prestige vues à Luxembourg, modélisées ici d'après leurs cotes publiées et des photos. Aucun logo de marque n'est reproduit.
Chaque coque est une surface implicite (profil, plan, section, pavillon) dans laquelle optiques, vitrages, prises d'air et joints sont découpés exactement.
Repère : x latéral (+ = gauche), s longitudinal depuis l'essieu avant (+ = arrière), z hauteur. Mètres."""
import numpy as np, sys, math, shapely, shapely.affinity, shapely.ops, multiprocessing as mp
from shapely.geometry import Polygon, LineString
from common import *
from forme import *
import forme
from scipy.interpolate import PchipInterpolator
M.update(rimd=(W3 * .035, .28, .8, 0, 0), rims=(W3 * .45, .25, .95, 0, 0), rimb=(srgb('#7a5a34'), .3, .9, 0, 0), carbon=(W3 * .014, .25, .1, 0, 0), yel=(srgb('#f2c200'), .35, .1, 0, 0), lime=(srgb('#a5d610'), .35, .1, 0, 0), hsp=(W3 * .5, .1, .3, .02, 0), hbez=(W3 * .02, .06, .2, 0, 0), tip=(W3 * .25, .3, .9, 0, 0), grey=(W3 * .12, .45, .4, 0, 0))
MOT = dict(nid=.07, carb=.13, feu=.19, disque=.25, pneu=.31, lame=.37, optique=.43)   # motifs fins dessinés par le jeu (shade.ts)
M.update(nuit=(srgb('#0a1424'), .16, .2, 0, 0), mesh=(W3 * .014, .22, .1, 0, MOT['nid']), lamel=(W3 * .014, .3, .1, 0, MOT['lame']), carbon=(W3 * .018, .22, .1, 0, MOT['carb']), tail=(srgb('#8a070c'), .10, 0, .012, MOT['feu']), disq=(W3 * .42, .28, .9, 0, MOT['disque']), rubber=(W3 * .011, .85, 0, 0, MOT['pneu']), lens=(W3 * .020, .05, .3, 0, MOT['optique']), etr_red=(srgb('#c4141a'), .3, .1, 0, 0), etr_grey=(W3 * .30, .35, .5, 0, 0), etr_lime=(srgb('#a5d610'), .3, .1, 0, 0), etr_yel=(srgb('#f2c200'), .3, .1, 0, 0), jante2=(W3 * .6, .18, .95, 0, 0), rimd2=(W3 * .10, .22, .85, 0, 0), rimb2=(srgb('#b08a5a'), .25, .9, 0, 0), rub0=(W3 * .011, .88, 0, 0, 0))
def S1(*p):
    a = np.array(p); f = PchipInterpolator(a[:, 0], a[:, 1]); d = f.derivative(); lo, hi = a[0, 0], a[-1, 0]; g = lambda x: f(np.clip(x, lo, hi)); g.d = lambda x: np.where((x > lo) & (x < hi), d(np.clip(x, lo, hi)), 0); return g
def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def ell(cx, cy, rx, ry, n=22, rot=0.): a = np.arange(n) / n * 2 * np.pi; c, s = math.cos(rot), math.sin(rot); return [(cx + rx * math.cos(q) * c - ry * math.sin(q) * s, cy + rx * math.cos(q) * s + ry * math.sin(q) * c) for q in a]
def band(P, w): return list(np.asarray(LineString(P).buffer(w / 2, cap_style='flat', join_style='mitre').exterior.coords)[:-1])
def coque(c):
    """Surface implicite générique : caisse (capot, ailes, flancs, bouts) unie au pavillon."""
    ZC, ZF, AF, W, PR, XF, XR, RC, YB = (S1(*c[k]) for k in ('ZC', 'ZF', 'AF', 'W', 'PR', 'XF', 'XR', 'RC', 'YB')); 
    if 'rj_' in c: p, q = c['RC'][0], c['RC'][1]; k = (q[1] - p[1]) / (q[0] - p[0]); RC = S1((p[0] - .7, p[1] - .7 * k), *c['RC'])
    RS = S1(*c['RS']) if 'RS' in c else RC; ZB = S1(*c.get('ZB', [(-1.2, .13), (4, .13)])); cf, cr, rc, rs, rg, rj, tum, zb, cw, cwr, cro = (c.get(k, v) for k, v in dict(cf=.26, cr=.16, rc=.12, rs=.09, rg=.07, rj=.03, tum=.42, zb=.9, cw=.35, cwr=.15, cro=.06).items()); s0, s1 = c.get('mid', (1.1, 1.9)); b0, b1 = c.get('bute', (.35, .6))
    fl = c.get('fl', .016); lw = c.get('flw', .05); wc = [(0, c['Rf']), (c['wb'], c['Rr'])]; ga = c.get('ga', .036); PL_ = [(np.array(q[0], 'f8'), *q[1:]) for q in c.get('plis', [])]
    def EX(s, z):
        """Reliefs de flanc : bourrelet des passages de roue, arêtes vives (h > 0) et creux (h < 0)."""
        s, z = np.broadcast_arrays(s, z); e = np.zeros(s.shape)
        for s_, R_ in wc: q = np.hypot(s - s_, z - R_) - R_ - ga; e = np.maximum(e, fl * st(lw, .016, q) * st(.10, .30, z))
        for A, h_, wh, wb in PL_:
            dv = z - np.interp(s, A[:, 0], A[:, 1]); f = st(A[0, 0], A[0, 0] + .3, s) * st(A[-1, 0], A[-1, 0] - .3, s); u = np.where(dv > 0, dv / wh, -dv / wb); e = e + h_ * f * (np.exp(-u) if h_ > 0 else np.exp(-u * u))
        return e
    F_ = EX
    def Yg(s, z): return YB(s) - tum * np.maximum(z - zb, -.03)
    def F(x, s, z):
        a = np.abs(x); af = AF(s); t = st(.2, 1, a / af); zt = ZC(s) + (ZF(s) - ZC(s)) * t - .9 * np.maximum(a - af, 0) ** 2 - .02 * (1 - t) * (a / af) ** 2; sl = np.sqrt(1 + (ZF.d(s) * t + ZC.d(s) * (1 - t)) ** 2)
        lo = smax(smax(a - W(s) - PR(z) - EX(s, z), smax((XF(z) + cf * a * a - s) / np.sqrt(1 + np.minimum(XF.d(z) ** 2, 9)), (s - XR(z) + cr * a * a) / np.sqrt(1 + np.minimum(XR.d(z) ** 2, 9)), .05), rc), (z - zt) / sl, rs); lo = smax(lo, ZB(s) - z, .05)
        s2 = s - cw * a * a * st(s1, s0, s) + cwr * a * a * st(s0, s1, s); k = st(b0, b1, a); rl = RC(s2) * (1 - k) + RS(s2) * k; sl = np.sqrt(1 + (RC.d(s2) * (1 - k) + RS.d(s2) * k) ** 2)
        g = smax((a - Yg(s, z)) * .92, (z - rl + cro * a * a) / sl, rg); g = np.maximum(np.maximum(g, c.get('zg', .7) - z), np.maximum(c['RC'][0][0] - (.62 if 'rj_' in c else 0) + .02 + cw * a * a - s, s - min(c['RC'][-1][0], c['tail'] - .08))); r = smin(lo, g, rj); return c['plus'](a, s, z, r) if 'plus' in c else r
    F.Yg = Yg; F.W = W; F.top = lambda s: ZC(s); return F
def champ(c, F, ft, P, signe=False):
    v, poly = ft['v'], ft['f']; poly = (lambda u, w: ft['f'](u, w, True)) if signe else poly; x, s, z = P.T; a = np.abs(x); far = np.ones(len(P))
    if v == 'f': m = s < ft.get('m', -.25); u, w = a, z
    elif v == 'r': m = s > ft.get('m', c['wb'] + .2); u, w = a, z
    elif v == 's': m = a > ft.get('m', .5); u, w = s, z
    else: m = z > ft.get('m', .5); u, w = a, s
    if 'z0' in ft: m = m & (z > ft['z0'])
    if 's0' in ft: m = m & (s > ft['s0'])
    if 's1' in ft: m = m & (s < ft['s1'])
    if m.any(): far[m] = poly(u[m], w[m])
    if 'in_' in ft: far = np.where(m, np.maximum(far, a - F.Yg(s, z) + ft['in_']), far)
    if 'out' in ft: far = np.where(m, np.maximum(far, F.Yg(s, z) - ft['out'] - a), far)
    return far
def T_(v, P, mat, d=0., r=.008, **k): return dict(v=v, p=P, mat=mat, d=d, r=r, **k)
def J_(v, P, w=.0065, **k): return dict(v=v, l=P, w=w, mat='gap', near=True, **k)
def L_(v, P, mat, w, **k): return dict(v=v, l=P, w=w, mat=mat, **k)
def lathe_x(to, prof, mat, seg=24, c=(0, 0, 0)):
    a = np.arange(seg + 1) / seg * 2 * np.pi; ca, sa = np.cos(a), np.sin(a)
    for (r0, x0), (r1, x1) in zip(prof[:-1], prof[1:]):
        P = np.concatenate([np.stack([0 * a + x, r * ca, r * sa], -1) for r, x in ((r0, x0), (r1, x1))]) + c; m = math.hypot(r1 - r0, x1 - x0) or 1; n = np.tile(np.stack([0 * a - (r1 - r0) / m, (x1 - x0) / m * ca, (x1 - x0) / m * sa], -1), (2, 1)); j = np.arange(seg); t = np.concatenate([np.stack([j, j + 1, j + seg + 2], -1), np.stack([j, j + seg + 2, j + seg + 1], -1)]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * n[t].sum(1)).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit(to, P, n, t, mat)
def plaque(to, g, f, n, mat):
    for q in (g.geoms if hasattr(g, 'geoms') else [g]):
        if q.geom_type != 'Polygon' or q.area < 1e-7: continue
        v, t = tri(q); P = np.array([f(*p) for p in v]); n_ = np.array(n, 'f8')
        if len(t): fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) @ n_; t[fn < 0] = t[fn < 0][:, ::-1]; emit(to, P, np.tile(n_, (len(P), 1)), t, mat)
def rayons(st_, R):
    """Dessin de jante dans le plan : (nombre, forme) → surface pleine."""
    n, forme_ = st_; U = shapely.unary_union; ring = shapely.Point(0, 0).buffer(R, 32).difference(shapely.Point(0, 0).buffer(R - .016, 32)); rot = lambda g, a: shapely.affinity.rotate(g, a, origin=(0, 0)); hub = shapely.Point(0, 0).buffer(.062, 8)
    if forme_ == 'y': s = U([Polygon([(-.016, .03), (.016, .03), (.013, R * .52), (-.013, R * .52)]), Polygon([(-.013, R * .48), (.013, R * .48), (.065, R), (.043, R)]), Polygon([(.013, R * .48), (-.013, R * .48), (-.065, R), (-.043, R)])])
    elif forme_ == 'v': s = U([Polygon([(-.030, .03), (-.004, .03), (-.030, R), (-.052, R)]), Polygon([(.030, .03), (.004, .03), (.030, R), (.052, R)])])
    elif forme_ == 'etoile': s = Polygon([(-.045, .03), (.045, .03), (.030, R * .6), (.048, R), (-.048, R), (-.030, R * .6)]).difference(Polygon([(-.010, R * .45), (.010, R * .45), (.022, R * .93), (-.022, R * .93)]))
    elif forme_ == 'disque': return shapely.Point(0, 0).buffer(R, 32).difference(U([rot(Polygon([(-.018, R * .62), (.018, R * .62), (.026, R * .86), (-.026, R * .86)]), 360 / n * i) for i in range(n)]))
    else: s = Polygon([(-.020, .03), (.020, .03), (.012, R), (-.012, R)])
    return U([rot(s, 360 / n * i) for i in range(n)] + [ring, hub])
def roue(to, R, w, rj, st_, mat, etr, seg=48, c=(0, 0, 0), q=1, fin=True):
    """Roue : pneu, jante creusée à bord poli, disque ventilé ; face extérieure vers q·x."""
    h = w / 2; X = lambda P: [(r, x * q) for r, x in P]
    if fin:
        lathe_x(to, X([(rj - .012, -h + .01), (rj + .012, -h), (R - .022, -h - .004), (R - .004, -h + .022), (R, -h + .045), (R, h - .045), (R - .004, h - .022), (R - .022, h + .002), (R - .045, h + .007), (rj + .030, h + .005), (rj + .012, h), (rj, h - .004)]), 'rubber', seg, c)
        lathe_x(to, X([(rj + .003, h - .001), (rj + .004, h - .008), (rj - .006, h - .012)]), c_bord(mat), seg, c); lathe_x(to, X([(rj - .006, h - .012), (rj - .014, h - .030), (rj - .020, h - .07), (rj - .03, -h + .02)]), mat, seg, c)
        lathe_x(to, X([(rj * .76, h - .108), (rj * .76, h - .118), (rj * .40, h - .118), (rj * .38, h - .105), (.05, h - .105)]), 'disq', seg, c); lathe_x(to, X([(.050, h - .11), (.046, h - .040), (.036, h - .030), (0, h - .027)]), mat, 20, c); lathe_x(to, X([(.024, h - .0285), (.022, h - .024), (0, h - .0235)]), 'gloss', 16, c); lathe_x(to, X([(rj - .028, h - .17), (0, h - .17)]), 'well', 16, c)
    else: lathe_x(to, X([(rj, -h), (R, -h + .03), (R, h - .03), (rj, h)]), 'rub0', seg, c); lathe_x(to, X([(rj, h - .02), (0, h - .10)]), 'well', seg, c)
    hz = lambda r: h - .014 - .034 * np.maximum(0, 1 - r / rj) ** 1.3 + .010 * np.exp(-((r / rj - .80) / .25) ** 2); G = rayons(st_, rj - .004); G = G if fin else G.simplify(.008); G1 = G.buffer(-.0035, join_style='mitre') if fin else G
    if fin: G1 = shapely.segmentize(G1, .035); G = shapely.segmentize(G, .035)
    plaque(to, G1, lambda u, v: (c[0] + q * float(hz(math.hypot(u, v))), c[1] + u, c[2] + v), (q, 0, 0), mat)
    if fin:
        for H_, dx0, dx1, bis in ((G1, 0, 0, True), (G, .004, .040, False)):   # chanfrein puis tranche des rayons
            for r_ in (H_.geoms if hasattr(H_, 'geoms') else [H_]):
                for rg in r_.interiors:
                    p = np.asarray(rg.simplify(.0012).coords); a0, b0 = p[:-1], p[1:]; d = b0 - a0; l = np.hypot(*d.T); k = l > 1e-5; a0, b0, d, l = a0[k], b0[k], d[k], l[k]; n2 = np.stack([d[:, 1], -d[:, 0]], -1) / l[:, None]; n2[shapely.contains(r_, shapely.points((a0 + b0) / 2 + n2 * 1e-3))] *= -1; f = lambda p, dx, o=0.: np.c_[c[0] + q * (hz(np.hypot(*p.T)) - dx), c[1] + (p + n2 * o)[:, 0], c[2] + (p + n2 * o)[:, 1]]
                    P = np.stack([f(a0, 0), f(b0, 0), f(b0, .004, .0038), f(a0, .004, .0038)] if bis else [f(a0, dx0), f(b0, dx0), f(b0, dx1), f(a0, dx1)], 1).reshape(-1, 3); m = np.c_[0 * l + q * (1. if bis else 0), n2]; m /= np.linalg.norm(m, axis=1, keepdims=True); N = np.repeat(m, 4, 0); j = np.arange(len(l))[:, None] * 4; t = np.concatenate([j + [0, 1, 2], j + [0, 2, 3]]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * N[t[:, 0]]).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit(to, P, N, t, c_bord(mat) if bis else mat)
def c_bord(mat): return {'rimd': 'rimd2', 'rims': 'jante2', 'rimb': 'rimb2'}.get(mat, mat)
def etrier(x, s, R, w, rj, mat, sg, av):
    """Étrier fixe (il ne tourne pas avec la roue) : arc épais autour du disque."""
    h = w / 2; a = np.radians(np.linspace(-34, 34, 9)) + (0. if av else np.pi); r0, r1 = rj * .50, rj * .86; X0, X1 = sg * (x + h - .150), sg * (x + h - .064); ca, sa = np.cos(a), np.sin(a); p = lambda X, r: np.c_[np.full(9, X), s + r * ca, R + r * sa]; i = np.arange(8)
    for A, B, n in ((p(X1, r0), p(X1, r1), np.tile([sg, 0, 0], (9, 1))), (p(X0, r1), p(X1, r1), np.c_[0 * a, ca, sa]), (p(X0, r0), p(X1, r0), -np.c_[0 * a, ca, sa])):
        P = np.concatenate([A, B]); N = np.concatenate([n, n]).astype('f8'); t = np.concatenate([np.stack([i, i + 1, i + 10], -1), np.stack([i, i + 10, i + 9], -1)]); k = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * N[t[:, 0]]).sum(1) < 0; t[k] = t[k][:, ::-1]; emit('body', P, N, t, mat)
    for j, g in ((0, -1), (8, 1)): P = np.array([p(X0, r0)[j], p(X1, r0)[j], p(X1, r1)[j], p(X0, r1)[j]]); n = np.array([0, -sa[j] * g, ca[j] * g]); t = np.array([[0, 1, 2], [0, 2, 3]]); t = t if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else t[:, ::-1]; emit('body', P, np.tile(n, (4, 1)), t, mat)
def BX(to, o, d, mat, sym=False, rot=0.):
    """Pavé : centre o, demi-dimensions d, tangage rot (rad)."""
    c, s = math.cos(rot), math.sin(rot); E = np.diag(np.array(d, 'f8')) @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    for k in ((1, -1) if sym else (1,)):
        for i in range(3):
            for g in (1, -1):
                u, v, n = E[(i + 1) % 3], E[(i + 2) % 3], E[i] * g; P = np.array(o, 'f8') + n + np.array([-u - v, u - v, u + v, -u + v]); n_ = n / np.linalg.norm(n); P[:, 0] *= k; n_ = n_ * (k, 1, 1); t = np.array([[0, 1, 2], [0, 2, 3]]); t = t if (np.cross(P[1] - P[0], P[2] - P[0]) @ n_) > 0 else t[:, ::-1]; emit(to, P, np.tile(n_, (4, 1)), t, mat)
def aile(to, x0, x1, prof, mat, bow=0., n=8):
    """Aileron : profil (s, z) extrudé de x0 à x1, flèche `bow`."""
    X = np.linspace(x0, x1, n + 1); A = np.array(prof, 'f8'); m = len(A); c = A.mean(0)
    for i in range(n):
        for j in range(m):
            p, q = A[j], A[(j + 1) % m]; e = q - p; nn = np.array([0, e[1], -e[0]]) / max(np.hypot(*e), 1e-9); nn = nn if nn[1:] @ ((p + q) / 2 - c) > 0 else -nn; P = np.array([[X[i], p[0] + bow * X[i] ** 2, p[1]], [X[i + 1], p[0] + bow * X[i + 1] ** 2, p[1]], [X[i + 1], q[0] + bow * X[i + 1] ** 2, q[1]], [X[i], q[0] + bow * X[i] ** 2, q[1]]]); t = np.array([[0, 1, 2], [0, 2, 3]]); t = t if np.cross(P[1] - P[0], P[2] - P[0]) @ nn > 0 else t[:, ::-1]; emit(to, P, np.tile(nn, (4, 1)), t, mat)
    for x, g in ((x0, -1), (x1, 1)): plaque(to, Polygon(A), lambda u, v, x=x: (x, u + bow * x * x, v), (g * (1 if x1 > x0 else -1), 0, 0), mat)
def tube(to, o, r, l, mat='tip', seg=20, noir=True):
    """Sortie d'échappement, axe longitudinal, ouverture vers l'arrière."""
    a = np.arange(seg + 1) / seg * 2 * np.pi; rx, rz = r if hasattr(r, '__len__') else (r, r); j = np.arange(seg); ca, sa = np.cos(a), np.sin(a); o = np.array(o, 'f8')
    for f, (s0, s1), g, m in ((1, (-l, 0), 1, mat), (.86, (-l * .8, 0), -1, 'matte')):
        P = np.concatenate([np.c_[o[0] + rx * f * ca, 0 * a + o[1] + s, o[2] + rz * f * sa] for s in (s0, s1)]); n = np.tile(np.c_[ca, 0 * a, sa] * g, (2, 1)); t = np.concatenate([np.stack([j, j + 1, j + seg + 2], -1), np.stack([j, j + seg + 2, j + seg + 1], -1)]); k = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * n[t[:, 0]]).sum(1) < 0; t[k] = t[k][:, ::-1]; emit(to, P, n, t, m)
    plaque(to, Polygon(np.c_[ca, sa][:-1] * (rx, rz)).difference(Polygon(np.c_[ca, sa][:-1] * (rx * .86, rz * .86))), lambda u, v: (o[0] + u, o[1], o[2] + v), (0, 1, 0), mat); plaque(to, Polygon(np.c_[ca, sa][:-1] * (rx * .86, rz * .86)), lambda u, v: (o[0] + u, o[1] - l * .8, o[2] + v), (0, 1, 0), 'well')
def retro(c, o, d=(.10, .055, .06), mat='paint', pied='gloss', near=True):
    x, s, z = o; h = .022 if near else .05; solid('body', rbox(o, d, min(d) * .85), (x - d[0] - .03, s - d[1] - .03, z - d[2] - .03), (x + d[0] + .03, s + d[1] + .03, z + d[2] + .03), h, None, True, (lambda q: np.where(q[:, 1] > s + d[1] - .012, 'mirror', mat).astype(object)) if near else (lambda q: np.full(len(q), mat, object)), (lambda V: V[:, 1] - (s + d[1] - .012),) if near else ())
    F = c.get('_F'); a = np.arange(.3, x, .004); k = np.nonzero(F(a, np.full(len(a), s), np.full(len(a), z - d[2] * .55)) < 0)[0] if F else []; a0 = (a[k[-1]] if len(k) else x - d[0] - .10) - .02; a1 = x - d[0] * .55; a0 = min(a0, a1 - .05)
    if near: solid('body', rbox(((a0 + a1) / 2, s - .005, z - d[2] * .72), ((a1 - a0) / 2, .030, .014), .012), (a0 - .03, s - .07, z - d[2] * .72 - .04), (a1 + .03, s + .06, z - d[2] * .72 + .04), .013, pied, True)
    else: BX('body', ((a0 + a1) / 2, s, z - d[2] * .72), ((a1 - a0) / 2, .03, .012), pied, True)
def dessus(F, x, s):
    """Hauteur de la carrosserie à l'aplomb de (x, s)."""
    z = np.arange(2.1, .3, -.002); k = np.nonzero(F(np.full(len(z), x), np.full(len(z), s), z) < 0)[0]; return z[k[0]] if len(k) else .3
def filet(to, P, r, mat, n=6, sym=False):
    """Jonc de section ronde le long d'une ligne brisée."""
    P = np.asarray(P, 'f8'); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.array([0, 0, 1.]); u = np.cross(d, up); u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-6); v = np.cross(u, d); a = np.arange(n + 1) / n * 2 * np.pi; rx, rz = r if hasattr(r, '__len__') else (r, r)
    N = (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]); Q = P[:, None] + np.cos(a)[None, :, None] * u[:, None] * rx + np.sin(a)[None, :, None] * v[:, None] * rz; m = n + 1; i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing='ij'); k = (i * m + j).ravel(); t = np.concatenate([np.stack([k, k + 1, k + m + 1], -1), np.stack([k, k + m + 1, k + m], -1)]); Q, N = Q.reshape(-1, 3), N.reshape(-1, 3); w = (np.cross(Q[t[:, 1]] - Q[t[:, 0]], Q[t[:, 2]] - Q[t[:, 0]]) * N[t].sum(1)).sum(1) < 0; t[w] = t[w][:, ::-1]; emit(to, Q, N, t, mat)
    if sym: emit(to, Q * (-1, 1, 1), N * (-1, 1, 1), t[:, ::-1], mat)
def barres(c, F, x, s0, s1, dz=.032, r=(.010, .011), mat='gloss'):
    """Barres de toit posées sur le pavillon."""
    S = np.linspace(s0, s1, 14); z = np.array([dessus(F, x, q) for q in S]); k = np.sin(np.linspace(0, np.pi, 14)) ** .35; filet('body', np.c_[np.full(14, x), S, z + dz * k - .004], r, mat, 6, True)
def essuies(c, F):
    """Deux balais au repos, au bas du pare-brise."""
    g = next((f for f in c['ft'] if f['v'] == 't' and f['mat'] == 'glass'), None)
    if g is None: return
    P = np.array(g['p']); s0 = P[0][1]; b = np.array([q for q in P if q[0] >= 0]); b = b[:len(b) // 2]; f = lambda x: np.interp(x, b[:, 0], b[:, 1])
    for x0, x1 in ((-.02, .56), (-.60, -.06)):
        X = np.linspace(x0, x1, 8); S = np.array([f(abs(q)) for q in X]) + .045 + .05 * (X - x0) / (x1 - x0); filet('body', [(a, q, dessus(F, a, q) + .008) for a, q in zip(X, S)], .006, 'satin', 4)
def pose(F, z, n, x=.2, zd=.05):
    """Avancée maximale de la carrosserie à la hauteur z (n = -1 avant, +1 arrière)."""
    s = np.arange(-1.6, 0, .004) if n < 0 else np.arange(5.2, 2.2, -.004); return max((s[np.argmax(F(np.full(len(s), a), s, np.full(len(s), z + d)) < 0)] * n for a in (0., x) for d in (-zd, 0, zd))) * n + n * .006
def immat(F, z0, z1, near=True, txt=None, av=0.):
    y0, y1 = pose(F, z0, -1), pose(F, z1, 1); y0 = y0 if y0 is None else y0 - av
    for y, z, n in ((y0, z0, -1), (y1, z1, 1)):
        if y is None: continue
        f = lambda u, v, d=0.: (u * -n, y + n * d, z + v); q = shapely.box
        if near: plaque('body', q(-.262, -.057, .262, .057), lambda u, v: f(u, v, 0), (0, n, 0), 'ink'); plaque('body', q(-.215, -.053, .258, .053), lambda u, v: f(u, v, .003), (0, n, 0), 'plate'); plaque('body', q(-.258, -.053, -.215, .053), lambda u, v: f(u, v, .003), (0, n, 0), 'eu'); TX = shapely.unary_union(GL(txt or 'LX 2586')); plaque('body', TX, lambda u, v: f(u, v, .005), (0, n, 0), 'ink')
        else: plaque('body', q(-.258, -.053, .258, .053), lambda u, v: f(u, v, .003), (0, n, 0), 'plate')
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
def GL(t):
    """Caractères d'immatriculation dessinés en barres."""
    out = []; x = -len(t) * .052 / 2 + .022; w, h, e = .030, .070, .011; bar = lambda a, b: LineString([a, b]).buffer(e / 2, cap_style='square'); L_ = {'L': [((0, 1), (0, 0)), ((0, 0), (1, 0))], 'X': [((0, 0), (1, 1)), ((0, 1), (1, 0))], 'P': [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, .5)), ((1, .5), (0, .5))], 'V': [((0, 1), (.5, 0)), ((.5, 0), (1, 1))], 'R': [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, .5)), ((1, .5), (0, .5)), ((.4, .5), (1, 0))], 'F': [((0, 0), (0, 1)), ((0, 1), (1, 1)), ((0, .5), (.8, .5))]}; SP = dict(a=((0, 1), (1, 1)), b=((1, 1), (1, .5)), c=((1, .5), (1, 0)), d=((0, 0), (1, 0)), e=((0, 0), (0, .5)), f=((0, .5), (0, 1)), g=((0, .5), (1, .5)))
    for ch in t:
        for a, b in ([SP[k] for k in SEG[ch]] if ch in SEG else L_.get(ch, [])): out.append(bar((x + (a[0] - .5) * w, (a[1] - .5) * h), (x + (b[0] - .5) * w, (b[1] - .5) * h)))
        x += .052 if ch != ' ' else .03
    return out
def batir(nm, c, near=True):
    """Coque découpée, passages de roue, accessoires, habitacle ; remplit OUT."""
    for k in OUT: OUT[k].clear()
    OUT.setdefault('cab', []).clear(); F = coque(c) if 'F' not in c else c['F']; c['_F'] = F; h = c.get('h', .042) if near else .115; tail = c['tail']; WC = [(0, c['Rf'], c['Rf'] + c.get('ga', .036)), (c['wb'], c['Rr'], c['Rr'] + c.get('ga', .036))]; am = c.get('am', .56)
    FT = [dict(f, f=poly2(f['p'], f['r'])) for f in c['ft'] if 'p' in f and (near or not f.get('near'))]; FL = [dict(f, f=line2(f['l'])) for f in c['ft'] if 'l' in f and (near or not f.get('near'))]; V, T = mc(F, (-c['hw'] - .08, -c['fo'] - .1, .05), (c['hw'] + .08, tail + .1, c['ht'] + .08), h, 3 if near else 2)
    if near:
        q = V[T].mean(1); m = np.zeros(len(T), bool)
        for f in FT:
            if f['mat'] != 'gap' and (f.get('fin') or f['d']): m |= np.abs(champ(c, F, f, q)) < .03
        V, T = refine(V, T, m, F); q = V[T].mean(1); m = np.zeros(len(T), bool)
        for f in FT:
            if f.get('fin'): m |= np.abs(champ(c, F, f, q)) < .014
        V, T = refine(V, T, m, F)
        for e_ in (.06, .03):
            q = V[T].mean(1); m = np.zeros(len(T), bool); k = np.abs(q[:, 0]) > am
            for s_, zc, ra in WC: d_ = np.hypot(q[:, 1] - s_, q[:, 2] - zc) - ra; m |= k & (d_ > -.03) & (d_ < .03 + e_)
            for P_, *_ in c.get('plis', []):
                if _[0] > 0: P_ = np.asarray(P_, 'f8'); m |= k & (q[:, 1] > P_[0, 0]) & (q[:, 1] < P_[-1, 0]) & (np.abs(q[:, 2] - np.interp(q[:, 1], P_[:, 0], P_[:, 1])) < e_ * .5)
            V, T = refine(V, T, m, F)
        for e_ in (.035, .016):
            q = V[T].mean(1); m = np.zeros(len(T), bool)
            for f in FL:
                if f['mat'] != 'gap' or e_ > .02: m |= champ(c, F, f, q) < e_
            V, T = refine(V, T, m, F)
    arch = lambda P, i: np.where(np.abs(P[:, 0]) > am, c['arc'](P, i) if 'arc' in c else np.hypot(P[:, 1] - WC[i][0], P[:, 2] - WC[i][1]) - WC[i][2], 1.); forme.LOCK[0] = np.zeros(len(V), bool); V, T = cut(V, T, np.abs(V[:, 0]) - am - .01)
    for i in (0, 1): V, T = cut(V, T, arch(V, i)); T = T[arch(V[T].mean(1), i) > 0]
    for f in FT:
        V, T = cut(V, T, champ(c, F, f, V))
        if near and abs(f['d']) > .005: V, T = cut(V, T, champ(c, F, f, V) + (.012 if 'rr' in f else min(abs(f['d']) * f.get('ra', .35), .03)))
    if near:
        for f in FL:
            for g in (1, -1): d_ = champ(c, F, f, V, True); V, T = cut(V, T, np.where(np.abs(d_) < .06, g * d_ - f['w'] / 2, np.abs(d_)))
    V, T = cut(V, T, V[:, 2] - c.get('zs', .16)); forme.LOCK[0] = None; N0 = grad(F, V, 2e-3); dz = np.zeros(len(V)); sc = np.zeros(len(V), bool)
    for f in FT:
        if f['d'] and near: q = champ(c, F, f, V); r = f['rr'] if 'rr' in f else max(min(abs(f['d']) * f.get('ra', .35), .03), 1e-3) if abs(f['d']) > .005 else 1e-3; k = np.clip(-q / r, 0, 1); dz = dz * (1 - k) + f['d'] * (k * k * (3 - 2 * k) if 'rr' in f else k); sc |= (k > .0) & ('rr' in f)
    V1 = V + N0 * dz[:, None]
    if sc.any():                                                # creux modelés : normales de la surface déplacée
        fn = np.cross(V1[T[:, 1]] - V1[T[:, 0]], V1[T[:, 2]] - V1[T[:, 0]]); nv = np.stack([sum(np.bincount(T[:, j], fn[:, i], len(V1)) for j in range(3)) for i in range(3)], -1); nv /= np.maximum(np.linalg.norm(nv, axis=1, keepdims=True), 1e-12); N0 = np.where(sc[:, None], nv, N0)
    Nn = split_normals(V1, T, N0, .80 if near else .6); q = V[T].mean(1); lab = np.full(len(T), 'paint', object)
    for f in FT: lab[champ(c, F, f, q) < 0] = c.get('grille', 'mesh') if f['mat'] == 'well' and f['v'] in 'fr' else f['mat']
    for f in FL: lab[champ(c, F, f, q) < f['w'] / 2 * (1 if near else 2.5)] = f['mat']
    lab[(q[:, 2] < c.get('zs', .16)) | (N0[T].mean(1)[:, 2] < -.75)] = 'matte'; g = lab == 'glass'; k3 = np.repeat(g, 3)
    if near: emit('glass', V1, Nn[k3], T[g], 'glass'); emit('body', V1, Nn[~k3], T[~g], lab[~g]); s0, s1 = c['cab']; li = ~g & (q[:, 1] > s0) & (q[:, 1] < s1) & (q[:, 2] > .3) & (np.abs(q[:, 0]) < F.Yg(q[:, 1], q[:, 2]) + .3); emit('cab', V - N0 * .025, -N0, T[li][:, ::-1], np.where(q[li, 2] > c['ht'] - .12, 'trim2', 'trim').astype(object))
    else: emit('body', V1, Nn, T, lab)
    n = 25 if near else 9; a_ = np.radians(np.linspace(-30, 210, n)); i = np.arange(n - 1)
    for s_, zc, ra in WC:                                       # passages de roue
        for sg in (-1, 1):
            if 'arc' in c: continue
            S_, Z_ = s_ + ra * np.cos(a_), zc + ra * np.sin(a_); X_ = np.full(n, c['hw'] + .05)
            for _ in range(60): X_ = np.clip(X_ - np.clip(F(X_, S_, Z_), -.02, .05) * .8, am - .02, c['hw'] + .06)
            E = np.c_[X_ * sg, S_, Z_]; P = np.concatenate([E, np.c_[np.full(n, sg * (am - .02)), S_, Z_], [[sg * (am - .02), s_, zc]]]); nn = np.concatenate([np.c_[0 * a_, -np.cos(a_), -np.sin(a_)]] * 2 + [[[sg, 0, 0]]]); t = np.concatenate([np.stack([i, i + 1, i + n + 1], -1), np.stack([i, i + n + 1, i + n], -1), np.stack([i + n, i + n + 1, 0 * i + 2 * n], -1)]); m = nn[t[:, 0]].copy(); m[2 * (n - 1):] = [sg, 0, 0]; k = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * m).sum(1) < 0; t[k] = t[k][:, ::-1]; emit('body', P, np.repeat(m, 3, 0), t, 'well')
    c['acc'](c, F, near)
    if near and c.get('essuie', True): essuies(c, F)
    if near:
        for s_, R, w, tr, av in ((0, c['Rf'], c['wf'], c['tf'], False), (c['wb'], c['Rr'], c['wr'], c['tr'], True)):
            for sg in (-1, 1): etrier(tr, s_, R, w, c['rj'] * R / c['Rr'], {'yel': 'etr_yel', 'lime': 'etr_lime', 'caliper': 'etr_red', 'grey': 'etr_grey'}[c.get('etr', 'yel')], sg, av)
    if near: roue('wheel', c['Rr'], c['wr'], c['rj'], c['st'], c['jm'], c.get('etr', 'yel'), 40); cabine(c, F)
    else:
        for s_, R, w, tr in ((0, c['Rf'], c['wf'], c['tf']), (c['wb'], c['Rr'], c['wr'], c['tr'])):
            for sg in (-1, 1): roue('body', R, w, c['rj'] * R / c['Rr'], c['st'], c['jm'], 'yel', 12, (sg * tr, s_, R), sg, False)
    return {k: tuple(np.concatenate([e[j] for e in v]) for j in range(3)) for k, v in OUT.items() if v}
def cabine(c, F):
    """Habitacle simplifié : planche, instrumentation, sièges, console ; volant à part (commun)."""
    c['n0'] = len(OUT['cab']); x, s, z = c['oeil']; w = c.get('lc', .62); u = c.get('sel', .7); y = s - .60; h = z - .27; to = 'cab'                  # y : fond de planche, h : dessus de planche
    solid(to, lambda a, q, r: smax(np.hypot((q - y) / 1.5, r - h + .10) - .105, np.abs(a) - w, .05), (-w - .05, y - .24, h - .26), (w + .05, y + .24, h + .06), .04, 'trim'); BX(to, (0, y - .28, h - .06), (w, .22, .02), 'trim'); solid(to, rbox((x, y + .10, h + .005), (.17, .07, .045), .04), (x - .2, y - .02, h - .07), (x + .2, y + .2, h + .08), .025, 'trim2')
    BX(to, (0, y + .165, h - .13), (.13, .008, .075), 'scr'); BX(to, (0, y + .178, h - .13), (.11, .001, .055), 'ui') if False else None; solid(to, rbox((0, s - .02, h - .40), (.11, .55, .14), .05), (-.15, s - .62, h - .58), (.15, s + .58, h - .22), .045, 'trim2'); BX(to, (0, s + .3, .2), (w + .05, 1.0, .02), 'matte')
    for q in (x, -x): solid(to, lambda a, t, r, q=q: smin(rbox((q, s + .10, h - .42), (.23, .27, .08), .06)(a, t, r), tilt(rbox((q, s + .36, h - .02), (.21, .06, .42), .055), (s + .36, h - .4), -.32)(a, t, r), .06), (q - .28, s - .22, h - .56), (q + .28, s + .72, h + .48), .045, 'seat')
    n0 = c['n0']; keep = []
    for P, N, C in OUT[to][n0:]: q = P.reshape(-1, 3, 3).mean(1); k = np.repeat(F(*q.T) < -.02, 3); keep.append((P[k], N[k], C[k]))
    OUT[to][n0:] = keep
    BX(to, (x, y + .19, h - .14), (.025, .10, .025), 'trim', False, -.3); BX(to, (0, s - .32 + c.get('rv', 0), z + .075), (.11, .010, .028), 'gloss'); plaque(to, shapely.box(-.10, -.024, .10, .024), lambda a, b: (a, s - .309 + c.get('rv', 0), z + .075 + b), (0, 1, 0), 'mirror')

def alleger(P, N, C, cible, err=.0012):
    """Simplifie en gardant arêtes vives, matières et silhouettes (meshoptimizer)."""
    import meshoptimizer as mo
    if len(P) // 3 <= cible: return P, N, C
    P = np.round(P, 5); row = np.c_[P, np.round(N, 2), np.round(C, 4)]; u, f, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); I = inv.reshape(-1).astype('u4'); t = I.reshape(-1, 3); p = P[f].astype('f4'); _, w = np.unique(p, axis=0, return_inverse=True); w = w.reshape(-1)[t]; t = t[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]; I = np.ascontiguousarray(t.reshape(-1)); A = np.ascontiguousarray(np.c_[N[f], np.sqrt(np.clip(C[f][:, :3], 0, 1)), C[f][:, 3:8]].astype('f4')); W = np.array([.75] * 3 + [.8] * 3 + [.5, .5, 2, 1, 1][:A.shape[1] - 6], 'f4'); D_ = np.zeros(len(I), 'u4')
    from meshoptimizer.simplifier import lib; import ctypes as ct; g = lib.meshopt_simplifyWithAttributes; g.restype = ct.c_size_t; V, z = ct.c_void_p, ct.c_size_t; g.argtypes = [V, V, z, V, z, z, V, z, V, z, V, z, ct.c_float, ct.c_uint, V]; p = np.ascontiguousarray(p); q = lambda a: a.ctypes.data
    n = g(q(D_), q(I), len(I), q(p), len(p), 12, q(A), A.shape[1] * 4, q(W), len(W), None, int(cible * 3), err, 0, None); j = f[D_[:n]]; return P[j], N[j], C[j]
