"""Mobilier urbain modélisé ici, en deux niveaux : « près » (arrondis, visserie, pictogrammes) et « loin » (volumes seuls). Avant vers +x, hauteur z."""
import math, numpy as np, shapely, bpy
from shapely.geometry import Polygon, Point, LineString, box as rect
from shapely import affinity
from common import srgb, tri
A = lambda *p: np.array(p, 'f8')
def mt(c, r=.5, m=0., e=0., p=0.): return (srgb(c) if isinstance(c, str) else np.ones(3) * c, r, m, e, p)
NID, LAM, OPT = .07, .37, .43                      # motifs dessinés par le shader (voir MOTIFS dans shade.ts)
ANT, FON, ZN, INOX, ALU = mt('#3c4245', .42, .4), mt('#34393b', .5, .3), mt('#8d9295', .42, .75), mt('#b9bdbf', .24, .9), mt('#a5abae', .33, .8)
BOIS = [mt(c, .62) for c in ('#8f6038', '#84552f', '#9a6a40', '#7b4f2c')]; NOIR, CAOU, BLANC = mt('#08090a', .6), mt('#101112', .8), mt('#e9eae6', .35); ROUGE, BLEU, JAUNE, VERT = mt('#b3121a', .35), mt('#0f4a9c', .35), mt('#f2b705', .32), mt('#2f8f4a', .4); ECRAN = mt('#0b1418', .08); VITRE = mt('#1b2a2c', .06)
class K:
    def __init__(s, pres): s.pres, s.P, s.N, s.C = pres, [], [], []
    def add(s, P, N, t, m):
        P = np.asarray(P, 'f8').reshape(-1, 3); N = np.broadcast_to(np.asarray(N, 'f8'), P.shape); t = np.asarray(t, 'i8').reshape(-1, 3)
        if not len(t): return
        fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); k = np.linalg.norm(fn, axis=1) > 1e-10; t, fn = t[k], fn[k]; f = (fn * N[t].sum(1)).sum(1) < 0; t = np.where(f[:, None], t[:, ::-1], t); i = t.reshape(-1); s.P.append(P[i]); s.N.append(N[i]); c = np.zeros((len(i), 8)); c[:, :3] = m[0]; c[:, 3:7] = m[1:5]; s.C.append(c)
    def rbox(s, c, h, m, b=.012, R=None):
        """Boîte centrée en c, demi-cotes h, arêtes adoucies de b."""
        c, h = A(*c), A(*h); R = np.eye(3) if R is None else np.asarray(R); b = min(b, h.min() * .9) if s.pres else 0
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for q in (-1, 1):
                P = np.zeros((4, 3)); P[:, ax] = q * h[ax]; P[:, u] = A(-1, 1, 1, -1) * (h[u] - b); P[:, v] = A(-1, -1, 1, 1) * (h[v] - b); n = np.zeros(3); n[ax] = q; s.add(P @ R.T + c, n @ R.T, [[0, 1, 2], [0, 2, 3]], m)
                if b:
                    for w in (-1, 1): E = np.zeros((4, 3)); E[:2, ax] = q * h[ax]; E[:2, u] = w * (h[u] - b); E[2:, ax] = q * (h[ax] - b); E[2:, u] = w * h[u]; E[:, v] = A(-1, 1, 1, -1) * (h[v] - b); n2 = np.zeros(3); n2[u] = w; s.add(E @ R.T + c, np.array([n, n, n2, n2]) @ R.T, [[0, 1, 2], [0, 2, 3]], m)
        if b:
            for q in np.array(np.meshgrid((-1, 1), (-1, 1), (-1, 1))).T.reshape(-1, 3): P = np.tile(q * (h - b), (3, 1)).astype('f8'); P[range(3), range(3)] = q * h; s.add(P @ R.T + c, (np.eye(3) * q) @ R.T, [[0, 1, 2]], m)
    def tour(s, o, prof, m, n=18, ax='z', vif=.6):
        """Révolution ; les angles plus vifs que `vif` gardent une arête nette."""
        n = n if s.pres else max(5, n // 3); a = np.arange(n + 1) / n * 2 * math.pi; p = np.array(prof, 'f8'); d = np.diff(p, axis=0); k = np.linalg.norm(d, axis=1) > 1e-9; seg = [(p[i], p[i + 1], A(d[i][1], -d[i][0]) / np.linalg.norm(d[i])) for i in np.nonzero(k)[0]]
        for i, (q, r, f) in enumerate(seg):
            n0 = f if i == 0 or seg[i - 1][2] @ f < 1 - vif / 2 else (f + seg[i - 1][2]); n1 = f if i == len(seg) - 1 or seg[i + 1][2] @ f < 1 - vif / 2 else (f + seg[i + 1][2]); P, N = [], []
            for (rr, z), nn in ((q, n0), (r, n1)): nn = nn / np.linalg.norm(nn); P.append(np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a + z]); N.append(np.c_[nn[0] * np.cos(a), nn[0] * np.sin(a), 0 * a + nn[1]])
            P, N = np.concatenate(P), np.concatenate(N); j = np.arange(n); t = np.concatenate([np.c_[j, j + 1, j + n + 2], np.c_[j, j + n + 2, j + n + 1]]); q_ = {'z': [0, 1, 2], 'x': [2, 0, 1], 'y': [1, 2, 0]}[ax]; s.add(P[:, q_] + o, N[:, q_], t, m)
    def tube(s, pts, r, m, n=8, bouts=True):
        p = np.array(pts, 'f8'); n = n if s.pres else 4; T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); e = np.cross(T[0], [0, 0, 1.] if abs(T[0][2]) < .9 else [1., 0, 0]); a = np.arange(n) / n * 2 * math.pi; P, N = [], []; r = np.broadcast_to(r, (len(p),))
        for q, t, rr in zip(p, T, r): e = e - t * (e @ t); e /= np.linalg.norm(e); f = np.cross(t, e); d = np.cos(a)[:, None] * e + np.sin(a)[:, None] * f; P.append(q + d * rr); N.append(d)
        j = np.arange(n); k = (j + 1) % n; t = np.concatenate([np.concatenate([np.c_[j, k, k + n], np.c_[j, k + n, j + n]]) + i * n for i in range(len(p) - 1)]); s.add(np.concatenate(P), np.concatenate(N), t, m)
        if bouts:
            for i, q in ((0, -1), (-1, 1)): s.add(P[i], T[i] * q, [[0, x, x + 1] for x in range(1, n - 1)], m)
    def dalle(s, g, o, m, u=(0, 1, 0), v=(0, 0, 1), ep=.0, cotes=None):
        """Polygone posé en o dans le plan (u, v), épaisseur ep vers l'arrière."""
        u, v, o = A(*u), A(*v), A(*o); n = np.cross(u, v)
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type != 'Polygon' or q.area < 1e-7: continue
            p, t = tri(q); p = np.asarray(p)[:, :2]; W = o + p[:, :1] * u + p[:, 1:2] * v; s.add(W, n, t, m)
            if ep:
                s.add(W - n * ep, -n, t, cotes or m)
                for r in [q.exterior, *q.interiors]: c = np.array(r.coords); a, b = c[:-1], c[1:]; d = b - a; l = np.linalg.norm(d, axis=1, keepdims=True); k = np.c_[d[:, 1], -d[:, 0]] / np.maximum(l, 1e-9) * (1 if r.is_ccw else -1) * (1 if r is q.exterior else -1); pa, pb = (o + x[:, :1] * u + x[:, 1:] * v for x in (a, b)); P = np.stack([pa, pb, pb - n * ep, pa - n * ep], 1).reshape(-1, 3); N = np.repeat(k[:, :1] * u + k[:, 1:] * v, 4, 0); i = np.arange(len(a))[:, None] * 4; s.add(P, N, np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]), cotes or m)
    def texte(s, t, h, o, m, u=(0, 1, 0), v=(0, 0, 1)):
        if (t, h) not in TX:
            bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.align_x = c.align_y = 'CENTER'; c.size = h; c.resolution_u = 3; c.offset = h * .018; ob = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(ob); me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); TX[t, h] = np.array([q.co[:2] for q in me.vertices]), np.array([q.vertices[:] for q in me.loop_triangles])
        p, t_ = TX[t, h]; u, v = A(*u), A(*v); s.add(A(*o) + p[:, :1] * u + p[:, 1:] * v, np.cross(u, v), t_, m)
    def vis(s, pts, n, r=.009, m=INOX):
        if s.pres:
            for p in pts: s.tour(p, [(r, 0), (r, .004), (r * .6, .007), (0, .007)] if n > 0 else [(0, -.007), (r * .6, -.007), (r, -.004), (r, 0)], m, 8, 'x')
TX = {}; M = {}
rond = lambda a, b, r=.03, n=5: rect(-a + r, -b + r, a - r, b - r).buffer(r, n); arc = lambda c, r, a, b, n: [(c[0] + r * math.cos(t), c[1], c[2] + r * math.sin(t)) for t in np.linspace(a, b, n)]
def modele(f): M[f.__name__] = f; return f
@modele
def bin(k):
    k.tour((0, 0, 0), [(0, .0), (.17, .0), (.17, .05), (.14, .07), (.14, .10)], FON, 20); k.tour((0, 0, 0), [(.20, .10), (.228, .105), (.232, .12), (.232, .145), (.226, .15)], ANT, 24)
    k.tour((0, 0, 0), [(.225, .15), (.225, .70)], mt('#4b5154', .45, .6, 0, NID), 24); k.tour((0, 0, 0), [(.226, .70), (.236, .705), (.238, .72), (.238, .76), (.232, .775), (.205, .775), (.20, .70), (0, .68)], INOX, 24)
    if k.pres:
        k.tour((0, 0, 0), [(.222, .776), (.228, .790), (.19, .792), (.17, .74)], mt('#15181a', .75), 24)                                                     # bord du sac
        for a in (.5, 2.1, 3.64, 5.24): k.rbox((.208 * math.cos(a), .208 * math.sin(a), .85), (.010, .022, .09), ANT, .004, [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        k.dalle(rond(.055, .075, .012), (.2285, 0, .42), VERT); k.dalle(rond(.034, .005, .004), (.2295, 0, .40), BLANC); k.dalle(Polygon([(-.03, .02), (.03, .02), (.022, -.035), (-.022, -.035)]), (.2295, 0, .445), BLANC); k.vis([(.232, .10, .735), (.232, -.10, .735)], 1, .007); k.tube([(.19, 0, .965), (.245, 0, .965)], .02, INOX, 10)
    k.tour((0, 0, 0), [(.19, .93), (.245, .93), (.25, .945), (.245, .965), (.20, 1.01), (.11, 1.04), (0, 1.05)], ANT, 24, vif=.5)
@modele
def bench(k):
    for i, (x, z, a) in enumerate(((.20, .435, -.10), (.105, .445, 0), (.005, .442, .05), (-.095, .432, .10), (-.215, .55, 1.28), (-.24, .655, 1.30), (-.268, .76, 1.32))): c, s = math.cos(a), math.sin(a); k.rbox((x, 0, z), (.043, .9, .017), BOIS[i % 4], .007, [[c, 0, -s], [0, 1, 0], [s, 0, c]]); k.pres and [k.tour((x - s * .018 * 0, y, z + .016), [(.008, 0), (.008, .003), (0, .004)], INOX, 6) for y in (-.72, 0, .72) if i < 4]
    pied = Polygon([(.24, 0), (.20, 0), (.165, .30), (.10, .37), (-.06, .37), (-.15, .28), (-.21, 0), (-.26, 0), (-.20, .33), (-.235, .50), (-.305, .84), (-.275, .845), (-.195, .52), (-.15, .41), (.23, .415), (.215, .33)]); pied = pied.buffer(.006, 3) if k.pres else pied
    for y in (-.72, 0, .72): k.dalle(pied, (0, y - .02, 0), FON, (1, 0, 0), (0, 0, 1), .0); k.dalle(pied, (0, y - .022, 0), FON, (1, 0, 0), (0, 0, 1), -.044)
    for y in (-.72, .72):
        k.pres and k.tube([(-.235, y, .60), (-.10, y, .655), (.05, y, .665), (.16, y, .655), (.20, y, .62), (.205, y, .54), (.19, y, .42)], .014, FON, 8)
        k.pres and [k.rbox((x, y, .006), (.04, .035, .006), FON, .004) for x in (.22, -.235)]
@modele
def bollard(k):
    k.tour((0, 0, 0), [(.10, 0), (.10, .018), (.088, .03), (.072, .05), (.066, .09), (.060, .11), (.060, .74), (.068, .75), (.071, .765), (.068, .78), (.058, .79), (.058, .855), (.070, .865), (.074, .885), (.072, .92), (.058, .955), (.030, .975), (0, .98)], FON, 20, vif=.9)
    k.tour((0, 0, 0), [(.0612, .66), (.0612, .72)], mt('#e8e9e4', .25), 20); k.tour((0, 0, 0), [(.0605, .60), (.0605, .645)], mt('#a11219', .3), 20)
@modele
def mast(k):
    k.tour((0, 0, 0), [(.19, 0), (.19, .018), (.125, .022), (.12, .05), (.115, .95), (.108, .985), (.088, 1.0), (.088, 1.03), (.082, 1.05), (.055, 7.1), (.055, 7.25)], ANT, 16)
    k.tube([(0, 0, 7.15), (.02, 0, 7.42), (.16, 0, 7.72), (.45, 0, 7.90), (.9, 0, 7.985), (1.66, 0, 8.02)], [.056, .05, .042, .037, .033, .031], ANT, 10)
    k.rbox((2.02, 0, 8.04), (.40, .145, .030), ANT, .025); k.rbox((1.72, 0, 8.03), (.10, .07, .05), ANT, .02); k.rbox((2.08, 0, 8.006), (.30, .115, .008), mt('#d9dbd6', .15, 0, 0, OPT), .003)
    if k.pres:
        for a in np.arange(4) * math.pi / 2 + .785: k.tour((.158 * math.cos(a), .158 * math.sin(a), .018), [(.016, 0), (.016, .016), (.010, .018), (.010, .04), (0, .042)], ZN, 6)
        k.rbox((.118, 0, .58), (.008, .052, .17), ANT, .005); k.tour((.126, 0, .70), [(.012, 0), (.012, .004), (0, .005)], INOX, 8, 'x'); k.dalle(rond(.03, .04, .006), (.1262, 0, .50), JAUNE); k.dalle(Polygon([(.006, .026), (-.014, -.002), (-.001, -.002), (-.008, -.026), (.014, .005), (.002, .005)]), (.1268, 0, .50), NOIR)
        for i in range(7): k.rbox((1.80 + i * .07, 0, 8.072), (.006, .11, .010), ANT, .002)
        for z in (1.9, 1.96): k.tour((0, 0, 0), [(.082, z), (.084, z + .002), (.084, z + .012), (.082, z + .014)], INOX, 16)
def tete(k, x, y, z, on, r=.10, pas=.28, cols=('#19e08a', '#ffab1f', '#ff2a1c'), pieton=False):
    n = len(cols); H = pas * n / 2 + .01; k.dalle(rond(r * 1.62, H + .045, .05), (x - .012, y, z + H), NOIR, ep=.006); k.pres and k.dalle(rond(r * 1.62, H + .045, .05).difference(rond(r * 1.62 - .014, H + .031, .04)), (x - .0115, y, z + H), BLANC)
    for i, c in enumerate(cols):
        zc = z + .01 + pas * (i + .5); k.rbox((x + .035, y, zc), (.055, r * 1.32, pas / 2 - .003), mt('#15181a', .45), .014); lit = i == on; col = srgb(c); g = Point(0, 0).buffer(r * .92, 8 if k.pres else 3)
        if pieton: k.dalle(g, (x + .0915, y, zc), mt(.01, .2)); b = [Point(0, r * .52).buffer(r * .17, 4), rect(-r * .17, -r * .12, r * .17, r * .32), Polygon([(-r * .17, -r * .1), (r * .17, -r * .1), (r * (.34 if i == 0 else .14), -r * .75), (r * (.16 if i == 0 else .03), -r * .75), (0, -r * .3), (-r * (.16 if i == 0 else .03), -r * .75), (-r * (.34 if i == 0 else .14), -r * .75)])]; k.dalle(shapely.union_all(b), (x + .0925, y, zc), (col * (1 if lit else .07), .3, 0, .5 if lit else 0, 0))
        else: k.tour((x + .090, y, zc), [(r * .92, 0), (r * .6, .010), (0, .016)], (col * (1 if lit else .07), .18, 0, .55 if lit else 0, 0 if lit else OPT), 20, 'x', vif=1.5)
        a = np.linspace(-.35, math.pi + .35, 15 if k.pres else 6); L = .17 - .05 * np.abs(np.cos(a)) * 1.2
        for rr, q in ((r * 1.0, 1), (r * .965, -1)): P = np.concatenate([np.c_[0 * a + x + .085, y + rr * np.cos(a), zc + rr * np.sin(a)], np.c_[x + .085 + L, y + rr * np.cos(a), zc + rr * np.sin(a)]]); N = np.tile(np.c_[0 * a, q * np.cos(a), q * np.sin(a)], (2, 1)); j = np.arange(len(a) - 1); m = len(a); k.add(P, N, np.concatenate([np.c_[j, j + 1, j + m + 1], np.c_[j, j + m + 1, j + m]]), NOIR)
def feu(k, on):
    G = mt('#6f7679', .42, .5); k.tour((0, 0, 0), [(.15, 0), (.15, .016), (.085, .02), (.082, .30), (.060, .34), (.057, 3.42), (.050, 3.45), (0, 3.465)], G, 16); tete(k, .10, 0, 2.38, on); [k.rbox((.045, 0, z), (.055, .022, .018), G, .005) for z in (2.50, 3.10)]
    R = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]); q = K(k.pres); tete(q, .10, 0, 1.98, 1 if on == 0 else 0, .085, .215, ('#19e08a', '#ff2a1c'), True)
    for P, N, C in zip(q.P, q.N, q.C): k.P.append(P @ R); k.N.append(N @ R); k.C.append(C)          # feu piéton, tourné vers le côté
    k.rbox((0, .10 * 0 + .078, 1.06), (.045, .022, .085), JAUNE, .014); k.pres and k.tour((0, .100, 1.045), [(.026, 0), (.026, .008), (.02, .014), (0, .015)], INOX, 14, 'y')
    if k.pres: [k.tour((0, 0, 0), [(.0572, z), (.060, z + .002), (.060, z + .016), (.0572, z + .018)], INOX, 16) for z in (.98, 1.12, 2.05, 2.40)]; k.dalle(rond(.03, .045, .006), (.0585, 0, 1.55), BLANC)
@modele
def signal_r(k): feu(k, 2)
@modele
def signal_g(k): feu(k, 0)
def poteau(k, h=2.5, r=.030, m=ZN): k.tour((0, 0, 0), [(.055, 0), (.05, .02), (r, .035), (r, h - .01), (r * .8, h), (0, h + .002)], m, 14)
def panneau(k, g, coul, z=2.10, couches=(), x=.040):
    """Tôle à bord tombé, rails et colliers à l'arrière."""
    k.dalle(g, (x + .012, 0, z), coul, ep=.024, cotes=mt('#9aa0a2', .45, .6))
    for i, (q, c) in enumerate(couches): k.dalle(q, (x + .0128 + i * .0009, 0, z), c)
    if k.pres:
        a, b, c, d = g.bounds
        for v in (b * .55, d * .55): w = g.intersection(rect(a, v - .001, c, v + .001)).bounds; k.rbox((x - .018, (w[0] + w[2]) / 2, z + v), (.007, (w[2] - w[0]) / 2 - .02, .014), ALU, .003); k.tour((0, 0, 0), [(.031, z + v - .014), (.035, z + v - .012), (.035, z + v + .012), (.031, z + v + .014)], INOX, 14); k.rbox((-.040, 0, z + v), (.008, .012, .010), INOX, .003)
disc = lambda r, n=12: Point(0, 0).buffer(r, n)
@modele
def sg_noentry(k): poteau(k); panneau(k, disc(.30), BLANC, couches=((disc(.288), ROUGE), (rond(.215, .047, .006), BLANC)))
@modele
def sg_30(k): poteau(k); panneau(k, disc(.30), BLANC, couches=((disc(.292).difference(disc(.222)), ROUGE),)); k.texte('30', .30, (.0545, 0, 2.095), NOIR)
@modele
def sg_park(k): poteau(k); panneau(k, rond(.29, .29, .035), BLANC, couches=((rond(.278, .278, .028), BLEU),)); k.texte('P', .50, (.0545, 0, 2.10), BLANC)
def marcheur(): return shapely.union_all([Point(.012, .118).buffer(.024, 5), LineString([(.008, .075), (-.004, -.02)]).buffer(.026, 4), LineString([(-.004, -.02), (.018, -.085), (.062, -.150)]).buffer(.012, 3), LineString([(-.004, -.02), (-.028, -.085), (-.085, -.145)]).buffer(.012, 3), LineString([(.006, .078), (.050, .030), (.078, .012)]).buffer(.009, 3), LineString([(.004, .078), (-.038, .035), (-.050, -.012)]).buffer(.009, 3)])
@modele
def sg_cross(k): t = Polygon([(-.235, -.205), (.235, -.205), (0, .225)]).buffer(-.012).buffer(.012, 4); b = shapely.union_all([rect(x, -.195, x + .030, -.160) for x in np.arange(-.19, .18, .058)]); poteau(k); panneau(k, rond(.29, .29, .035), BLANC, couches=((rond(.278, .278, .028), BLEU), (t, BLANC), (shapely.union_all([affinity.scale(marcheur(), .92, .92), b]).intersection(t.buffer(-.008)), NOIR)))
@modele
def sg_yield(k): t = lambda q: Polygon([(-.40, .25), (.40, .25), (0, -.44)]).buffer(-.03 - q).buffer(.03, 5); poteau(k); panneau(k, t(0), BLANC, couches=((t(.01).difference(t(.07)), ROUGE),))
@modele
def sg_guide(k):
    poteau(k, 2.66, .036, ANT); k.tour((0, 0, 2.66), [(.036, 0), (.045, .01), (.045, .03), (.02, .055), (0, .06)], ANT, 14)
    for i, (z, s, w) in enumerate(((2.50, 'Vieille Ville', .66), (2.30, 'Casemates', .60), (2.10, 'Pont Adolphe', .68))):
        q = 1 if i % 2 == 0 else -1; g = Polygon([(.045, -.078), (.045 + w, -.078), (.045 + w + .085, 0), (.045 + w, .078), (.045, .078)]); g = g.buffer(-.01).buffer(.01, 3); g = affinity.scale(g, q, 1, origin=(0, 0)); c = ((.045 + w / 2 + .02) * q); k.dalle(g, (.016, 0, z), BLEU, ep=.032, cotes=ALU); k.pres and k.dalle(g.buffer(-.008).difference(g.buffer(-.013)), (.0168, 0, z), BLANC); k.texte(s, .098, (.0172, c, z), BLANC); k.dalle(affinity.scale(g, -1, 1, origin=(0, 0)), (-.0165, 0, z), BLEU, (0, -1, 0)); k.texte(s, .098, (-.0172, c, z), BLANC, (0, -1, 0)); k.tour((0, 0, 0), [(.037, z - .05), (.046, z - .045), (.046, z + .045), (.037, z + .05)], ALU, 14)
@modele
def shelter(k):
    T = mt('#3c4245', .38, .65)
    for y in (-1.9, 0, 1.9): k.rbox((-.62, y, 1.19), (.035, .035, 1.19), T, .010); k.rbox((-.62, y, .012), (.08, .08, .012), T, .005); k.rbox((-.22, y, 2.33), (.40, .025, .035), T, .008)
    k.rbox((.06, 0, 2.42), (.84, 2.14, .030), T, .022); k.rbox((.06, 0, 2.455), (.74, 2.04, .012), mt('#565c5f', .6, .3), .01); k.rbox((.885, 0, 2.40), (.015, 2.10, .050), ALU, .008); k.rbox((.20, 0, 2.386), (.03, 1.70, .006), (A(1, .93, .82), .3, 0, .30, 0), .002); k.texte('Bus', .075, (.901, -1.72, 2.40), NOIR)
    for y0, y1 in ((-1.86, -.04), (.04, 1.86)):                                 # vitrages : bords, pinces et bandes de vigilance
        for z in (.14, 2.24): k.rbox((-.62, (y0 + y1) / 2, z), (.010, (y1 - y0) / 2, .010), ALU, .003)
        for b in ((.95, .035), (1.02, .012), (1.55, .035), (1.62, .012)): n = int((y1 - y0) / .075); g = shapely.union_all([rect(y0 + .02 + i * .075, -b[1] / 2, y0 + .065 + i * .075, b[1] / 2) for i in range(n)]) if k.pres else rect(y0, -b[1] / 4, y1, b[1] / 4); k.dalle(g, (-.616, 0, b[0]), mt('#dfe5e4', .4)); k.dalle(affinity.scale(g, -1, 1, origin=(0, 0)), (-.624, 0, b[0]), mt('#dfe5e4', .4), (0, -1, 0))
    for y in (-1.5, -.9, -.3): k.pres and k.tube([(-.60, y, .46), (-.48, y, .42), (-.24, y, .43)], .016, T, 8)
    for i in range(4): k.rbox((-.44 + i * .085, -.9, .46), (.036, .78, .012), BOIS[i % 4], .006)
    k.pres and [k.tube([(-.47, y, .47), (-.47, y, .62), (-.44, y, .66), (-.22, y, .66), (-.19, y, .62), (-.19, y, .47)], .011, INOX, 8) for y in (-1.15, -.65)]
    k.rbox((.05, 2.0, 1.22), (.64, .075, 1.10), T, .03)                                                                                                      # caisson d'affichage
    for q in (-1, 1):
        o, u = (.05, 2 + q * .0765, 1.25), (-q, 0, 0); k.dalle(rond(.575, .90, .02), o, (srgb('#dfe7ea'), .25, 0, .05, 0), u); o = (.05, 2 + q * .0772, 1.25); k.dalle(rect(-.575, -.90, .575, -.10), o, (srgb('#1f6f8f'), .25, 0, .05, 0), u); k.dalle(Point(-.12, .28).buffer(.25, 10), (.05, 2 + q * .078, 1.25), (srgb('#f0a92c'), .25, 0, .07, 0), u); k.dalle(Polygon([(-.575, -.16), (-.30, .10), (-.10, -.08), (.16, .22), (.40, -.02), (.575, .08), (.575, -.3), (-.575, -.3)]), (.05, 2 + q * .0785, 1.25), (srgb('#14506b'), .25, 0, .04, 0), u); k.texte('Luxembourg', .15, (.05, 2 + q * .079, .78), (A(1, 1, 1), .25, 0, .08, 0), u)
    k.rbox((-.585, -1.0, 1.50), (.018, .30, .40), ALU, .01); k.dalle(rect(-.27, -.37, .27, .37), (-.5665, -1.0, 1.50), BLANC); k.dalle(rect(-.27, .27, .27, .37), (-.566, -1.0, 1.50), BLEU)
    if k.pres: [k.dalle(shapely.union_all([rect(x, z, x + .05 + .01 * ((i * 7 + j) % 3), z + .010) for i, x in enumerate(np.arange(-.25, .2, .085)) for j, z in enumerate(np.arange(-.34, .22, .032))]), (-.5655, -1.0, 1.50), mt('#4a4f53', .5))]
@modele
def bikes(k):
    for n, (y, c, t) in enumerate(((-.75, mt('#1f5d7a', .3, .3), .05), (0, mt('#22262a', .35, .4), -.04), (.75, mt('#a8202a', .3, .3), .06))):
        k.tube([(.02, y + .25, 0), (.02, y + .25, .62)] + arc((.16, y + .25, .62), .14, math.pi, math.pi / 2, 5)[1:] + arc((.56, y + .25, .62), .14, math.pi / 2, 0, 5) + [(.70, y + .25, 0)], .021, INOX, 10)
        a, b, e, s, h = A(-.20, y, .34), A(.84, y, .34), A(.24, y, .29), A(.08, y, .80), A(.62, y, .83); r = [(a, e, .010), (a, s, .009), (e, s + A(-.012, 0, .05), .016), (e, h - A(-.02, 0, .10), .018), (s, h, .015), (h + A(-.02, 0, .10), h - A(-.025, 0, .13), .020), (h - A(-.025, 0, .13), b, .013)]
        for p, q, w in r: k.tube([p, (p + q) / 2, q], w, c, 8)
        k.tube([s + A(-.012, 0, .05), s + A(-.03, 0, .13)], .012, INOX, 8); k.rbox(s + A(-.035, 0, .15), (.13, .055, .022), CAOU, .02); k.rbox(s + A(.06, 0, .148), (.08, .022, .018), CAOU, .016)
        k.tube([h + A(-.02, 0, .10), h + A(-.01, 0, .20)], .013, INOX, 8); H = h + A(-.01, 0, .20); k.tube([H + A(-.13, -.29, 0), H + A(-.04, -.24, .01), H + A(.01, -.10, 0), H + A(.01, .10, 0), H + A(-.04, .24, .01), H + A(-.13, .29, 0)], .011, INOX, 8); [k.tube([H + A(-.13, q * .29, 0), H + A(-.055, q * .25, .008)], .016, CAOU, 8) for q in (-1, 1)]
        for w in (a, b):
            th = np.linspace(0, 2 * math.pi, 29 if k.pres else 11); k.tube(np.c_[w[0] + .325 * np.cos(th), 0 * th + w[1], w[2] + .325 * np.sin(th)], .019, CAOU, 7, False); k.pres and k.tube(np.c_[w[0] + .298 * np.cos(th), 0 * th + w[1], w[2] + .298 * np.sin(th)], .010, INOX, 6, False); k.tour(w - A(0, .035, 0), [(0, 0), (.022, 0), (.022, .07), (0, .07)], INOX, 8, 'y')
            if k.pres: [k.tube([w + A(.02 * math.cos(t), q * .022, .02 * math.sin(t)), w + A(.295 * math.cos(t + .08), 0, .295 * math.sin(t + .08))], .0016, INOX, 3, False) for t, q in zip(np.arange(20) * math.pi / 10, [1, -1] * 10)]
            k.pres and k.tube([w + A(.36 * math.cos(t), 0, .36 * math.sin(t)) for t in np.linspace(.35, 2.9, 12)], .012, c, 6)
        if k.pres: k.tour(e - A(0, .045, 0), [(0, 0), (.085, 0), (.088, .004), (.085, .008), (0, .008)], ANT, 20, 'y'); k.tube([e + A(0, -.06, 0), e + A(.12, -.06, -.11)], .009, INOX, 6); k.tube([e + A(0, .06, 0), e + A(-.12, .06, .11)], .009, INOX, 6); [k.rbox(e + A(q * .12, -q * .10, -q * .11), (.045, .035, .010), CAOU, .006) for q in (1, -1)]; k.tube([e + A(0, -.042, .085), a + A(0, -.042, .035)], .005, FON, 4); k.tube([e + A(0, -.042, -.085), a + A(0, -.042, -.035)], .005, FON, 4); k.rbox(h + A(.05, 0, .02), (.03, .035, .03), ANT, .012); k.rbox(a + A(-.20, 0, .33), (.012, .03, .025), mt('#c2121a', .25, 0, .05), .008)
@modele
def post(k):
    k.rbox((0, 0, .36), (.055, .055, .36), ANT, .012); k.rbox((0, 0, .010), (.14, .14, .010), ANT, .005); k.rbox((0, 0, 1.08), (.195, .245, .36), JAUNE, .035); k.rbox((-.005, 0, 1.452), (.215, .262, .018), JAUNE, .016)
    if k.pres:
        k.rbox((.195, 0, 1.30), (.014, .185, .040), mt('#d9a204', .35), .010); k.rbox((.208, 0, 1.288), (.004, .165, .014), NOIR, .003); k.rbox((.214, 0, 1.318), (.006, .175, .016), INOX, .005); k.dalle(rond(.125, .115, .010), (.1962, 0, 1.06), BLANC); k.dalle(rect(-.125, .075, .125, .115).intersection(rond(.125, .115, .010)), (.1968, 0, 1.06), mt('#1d3f78', .4)); k.dalle(shapely.union_all([rect(-.10, z, .02 + .06 * (i % 2), z + .010) for i, z in enumerate(np.arange(-.09, .05, .028))]), (.1968, 0, 1.06), mt('#555555', .5)); k.dalle(rond(.185, .235, .01).exterior.buffer(.0018), (.1958, 0, .98), NOIR); k.tour((.195, .15, .84), [(.014, 0), (.014, .006), (0, .007)], INOX, 10, 'x')
        for q in (-1, 1): R = Polygon([(-.07, -.03), (.0, -.03), (.0, -.055), (.07, 0), (.0, .055), (.0, .03), (-.07, .03)]); k.dalle(R, (0, q * .2458, 1.10), mt('#1d3f78', .4), (-q, 0, 0))
@modele
def meter(k):
    k.rbox((0, 0, .012), (.15, .17, .012), ANT, .005); k.rbox((-.01, 0, .52), (.085, .115, .50), mt('#4b5256', .4, .5), .022); k.rbox((0, 0, 1.24), (.12, .155, .26), mt('#3b4145', .38, .5), .03); k.tube([(-.03, 0, 1.48), (-.03, 0, 1.98)], .020, ANT, 10)
    k.dalle(rond(.16, .16, .02), (.0, 0, 1.84), BLEU, ep=.024, cotes=ALU); k.texte('P', .25, (.0012, 0, 1.84), BLANC); k.dalle(rond(.16, .16, .02), (-.0252, 0, 1.84), BLEU, (0, -1, 0)); k.texte('P', .25, (-.0262, 0, 1.84), BLANC, (0, -1, 0)); c, s = math.cos(.5), math.sin(.5); k.rbox((-.02, 0, 2.03), (.13, .15, .010), mt('#0c1830', .12, .3), .004, [[c, 0, s], [0, 1, 0], [-s, 0, c]])
    if k.pres:
        k.dalle(rond(.072, .048, .006), (.1208, -.035, 1.37), (srgb('#8fb4a0'), .1, 0, .06, 0)); k.dalle(shapely.union_all([rect(-.055, z, .03, z + .007) for z in (-.02, .0, .02)]), (.1213, -.035, 1.37), NOIR)
        [k.rbox((.122, -.075 + i * .028, 1.245 - j * .028), (.005, .010, .010), INOX, .003) for i in range(3) for j in range(4)]; k.rbox((.122, .075, 1.25), (.006, .028, .020), ANT, .004); k.rbox((.127, .075, 1.25), (.003, .020, .003), NOIR, .001); k.tour((.120, .085, 1.36), [(.018, 0), (.018, .008), (0, .009)], mt('#1f9a4c', .3, 0, .05), 14, 'x'); k.tour((.120, .085, 1.31), [(.012, 0), (.012, .008), (0, .009)], ROUGE, 12, 'x'); k.rbox((.118, 0, 1.055), (.010, .070, .035), INOX, .008); k.rbox((.127, 0, 1.052), (.004, .056, .022), NOIR, .003); k.dalle(rond(.085, .10, .008), (.0758, 0, .74), BLANC); k.dalle(shapely.union_all([rect(-.07, z, .05 - .03 * (i % 2), z + .009) for i, z in enumerate(np.arange(-.08, .08, .024))]), (.0762, 0, .74), mt('#555555', .5))
@modele
def cabinet(k):
    V, V2 = mt('#6f776f', .55), mt('#59615a', .55); k.rbox((0, 0, .05), (.165, .445, .05), mt('#8b8b86', .9), .008); k.rbox((0, 0, .62), (.17, .45, .52), V, .012); k.rbox((0, 0, 1.165), (.205, .485, .028), V2, .018)
    for q in (-1, 1): k.rbox((.172, q * .222, .62), (.008, .214, .50), V, .006); k.dalle(rect(-.15, -.06, .15, .06), (.1806, q * .222, 1.02), (V2[0], .5, 0, 0, LAM)); k.dalle(rect(-.15, -.05, .15, .05), (.1806, q * .222, .20), (V2[0], .5, 0, 0, LAM)); k.dalle(rect(-.12, -.10, .12, .10), (0, q * .4506, .95), (V2[0], .5, 0, 0, LAM), (-q, 0, 0)); k.pres and [k.tour((.172, q * .436, z), [(.009, -.03), (.009, .03)], ZN, 8) for z in (.25, .62, 1.0)]
    if k.pres: k.rbox((.186, .035, .66), (.008, .014, .055), INOX, .005); k.tour((.184, .035, .575), [(.010, 0), (.010, .004), (0, .005)], INOX, 10, 'x'); g = Polygon([(-.06, -.05), (.06, -.05), (0, .055)]); k.dalle(g.buffer(.008, 3), (.1806, -.222, .72), NOIR); k.dalle(g, (.1811, -.222, .72), JAUNE); k.dalle(Polygon([(.004, .032), (-.018, -.006), (-.002, -.006), (-.010, -.036), (.017, .003), (.002, .003)]), (.1816, -.222, .72), NOIR); k.dalle(rond(.10, .065, .004), (.1806, .24, .74), mt('#d9d2c0', .7)); k.dalle(rond(.06, .05, .004), (.1809, .30, .50), mt('#2d6ca8', .7)); k.dalle(Point(0, 0).buffer(.035, 6), (.1809, .14, .44), mt('#c9462c', .7))
@modele
def board(k):
    for y in (-.62, .62): k.tour((0, y, 0), [(.07, 0), (.07, .012), (.034, .016), (.034, 2.10), (.028, 2.12), (0, 2.13)], ANT, 14)
    k.rbox((0, 0, 1.40), (.035, .58, .62), ANT, .012); r = np.random.default_rng(3)
    for q in (-1, 1):
        u = (0, q, 0); x = lambda e: (q * (.0352 + e), 0, 1.40); k.dalle(rond(.545, .585, .012), x(0), mt('#e9e6dc', .3), u); k.dalle(rect(-.545, .47, .545, .585), x(.0006), BLEU, u); k.texte('Stad Lëtzebuerg', .078, (q * .037, 0, 1.925), BLANC, u)
        plan = rect(-.50, -.54, .16, .43); k.dalle(plan, x(.0006), mt('#d7dccb', .3), u); riv = LineString([(-.5, .30), (-.33, .22), (-.22, .02), (-.28, -.15), (-.10, -.30), (.04, -.36), (.16, -.50)]); rues = shapely.union_all([LineString(p).buffer(w, 2) for p, w in ((((-.5, -.30), (.16, .28)), .012), (((-.12, -.54), (.02, .43)), .010), (((-.5, .06), (.16, .02)), .008), (((-.38, .43), (-.02, -.54)), .007), (((.16, -.20), (-.20, .43)), .007))]); f = riv.buffer(.018, 3).intersection(plan); k.dalle(f, x(.0012), mt('#7fb2d6', .3), u)
        if k.pres: b = shapely.union_all([affinity.rotate(rect(a, c, a + .045 + .03 * r.random(), c + .035 + .025 * r.random()), 40) for a in np.arange(-.49, .12, .075) for c in np.arange(-.52, .40, .068)]).difference(rues.buffer(.008)).difference(riv.buffer(.035)).intersection(plan.buffer(-.005)); k.dalle(b, x(.0012), mt('#c9a98c', .35), u); k.dalle(rues.intersection(plan).difference(f), x(.0015), BLANC, u); k.dalle(Point(-.06, -.05).buffer(.022, 6), x(.002), ROUGE, u); k.dalle(shapely.union_all([rect(.20, z, .36 + .14 * r.random(), z + .012) for z in np.arange(-.20, .22, .030)]), x(.0006), mt('#5a5f63', .5), u)
        k.dalle(rect(.20, .26, .505, .43), x(.0006), mt('#7f9a6a', .35), u); k.dalle(Polygon([(.20, .26), (.20, .34), (.27, .38), (.33, .33), (.42, .40), (.505, .32), (.505, .26)]), x(.0012), mt('#8d8069', .4), u); k.dalle(rect(.20, -.53, .505, -.25), x(.0006), mt('#b9c6cf', .35), u)
@modele
def charge(k):
    C = mt('#c9ced0', .35, .2); k.rbox((0, 0, .012), (.17, .23, .012), ANT, .005); k.rbox((0, 0, .80), (.125, .185, .78), C, .035); k.rbox((.005, 0, 1.585), (.128, .188, .014), mt('#1f8f8a', .3), .012); k.rbox((.122, 0, 1.33), (.008, .150, .165), ECRAN, .007)
    k.dalle(rond(.145, .006, .005), (.1262, 0, 1.13), (srgb('#27d6a0'), .2, 0, .35, 0)); k.dalle(rond(.095, .055, .006), (.1306, 0, 1.38), (srgb('#4fb7d8'), .1, 0, .10, 0))
    if k.pres:
        k.texte('22 kW', .05, (.1312, 0, 1.38), (A(1, 1, 1), .2, 0, .2, 0)); [k.tour((.128, q * .07, 1.24), [(.016, 0), (.016, .006), (0, .007)], INOX, 12, 'x') for q in (-1, 1)]; k.dalle(Polygon([(.018, .075), (-.050, -.010), (-.004, -.010), (-.022, -.080), (.050, .015), (.006, .015)]), (.1258, 0, .36), mt('#1f8f8a', .35))
        for q in (-1, 1): k.tour((.02, q * .183, 1.00), [(.055, 0), (.055, .016), (.045, .022), (.045, .012), (0, .012)] if q > 0 else [(0, -.012), (.045, -.012), (.045, -.022), (.055, -.016), (.055, 0)], NOIR, 18, 'y'); k.tube([(.02, q * .19, 1.0), (.02, q * .27, 1.0), (.02, q * .295, .96), (.02, q * .285, .70), (.025, q * .27, .30), (.03, q * .25, .14), (.05, q * .22, .12), (.07, q * .20, .22), (.07, q * .195, .60)], .013, CAOU, 8); k.tube([(.02, q * .20, 1.0), (.02, q * .265, 1.0)], .030, CAOU, 12)
    for q in (-1, 1): a = .0
@modele
def manhole(k):
    F = mt('#3b3e40', .55, .6); k.tour((0, 0, 0), [(.345, 0), (.345, .006), (.312, .008), (.308, .002)], F, 30); k.tour((0, 0, 0), [(.300, .002), (.300, .007), (.268, .007), (.266, .003), (0, .003)], F, 30)
    if k.pres: k.dalle(shapely.union_all([affinity.rotate(rect(x - .022, y - .007, x + .022, y + .007), 45 if (i + j) % 2 else -45) for i, x in enumerate(np.arange(-.25, .26, .05)) for j, y in enumerate(np.arange(-.25, .26, .05)) if math.hypot(x, y) < .235]), (0, 0, .0062), mt('#55595b', .42, .7), (1, 0, 0), (0, 1, 0), .003); [k.dalle(rect(-.02, -.007, .02, .007), (x, 0, .0066), NOIR, (1, 0, 0), (0, 1, 0)) for x in (-.245, .245)]
@modele
def parasol(k):
    k.rbox((0, 0, .035), (.30, .30, .035), mt('#8d8c86', .9), .012); k.tour((0, 0, 0), [(.05, .07), (.048, .30), (.026, .31), (.026, 2.60), (.034, 2.62), (.03, 2.68), (0, 2.70)], mt('#8a6238', .5), 14); T = (A(1, 1, 1), .9, 0, 0, 1.); n = 8; e = lambda a, r, z: A(r * math.cos(a), r * math.sin(a), z)
    for i in range(n):
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi; J = 5 if k.pres else 1; G = np.linspace(0, 1, J + 1)
        for s0, s1 in zip(G[:-1], G[1:]):
            z = lambda s, t: 2.62 - .46 * s - .05 * math.sin(math.pi * s) - .05 * s * math.sin(math.pi * t); H = 4 if k.pres else 1
            for h in range(H): t0, t1 = h / H, (h + 1) / H; q = lambda s, t: e(a0, 1.75 * s, 0) * (1 - t) + e(a1, 1.75 * s, 0) * t + A(0, 0, z(s, t)); P = np.array([q(s0, t0), q(s1, t0), q(s1, t1), q(s0, t1)]); N = np.cross(P[2] - P[0], P[3] - P[1] + 1e-9); N /= np.linalg.norm(N); N *= np.sign(N[2]); k.add(P, N, [[0, 1, 2], [0, 2, 3]], T); k.add(P - N * .004, -N, [[0, 1, 2], [0, 2, 3]], (A(.75, .75, .75), .95, 0, 0, 1.))
        for h in range(4 if k.pres else 1): H = 4 if k.pres else 1; t0, t1 = h / H, (h + 1) / H; p0, p1 = (e(a0, 1.75, 0) * (1 - t) + e(a1, 1.75, 0) * t + A(0, 0, 2.16 - .05 * math.sin(math.pi * t)) for t in (t0, t1)); d = A(0, 0, -.15 - .03 * (h % 2)); N = A(math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0); P = [p0, p1, p1 + d, p0 + d]; k.add(P, N, [[0, 1, 2], [0, 2, 3]], T); k.add(np.array(P) - N * .004, -N, [[0, 1, 2], [0, 2, 3]], T)
        k.pres and k.tube([e(a0, .05, 2.58), e(a0, 1.0, 2.30), e(a0, 1.74, 2.135)], .009, mt('#8a6238', .5), 5); k.pres and k.tube([e(a0, .035, 1.95), e(a0, .85, 2.335)], .007, mt('#8a6238', .5), 5)
@modele
def flowers(k):
    r = np.random.default_rng(4); B = mt('#5a4332', .7); k.rbox((0, 0, .27), (.30, .73, .24), mt('#3a3e40', .6, .3), .02)
    for i in range(5): z = .09 + i * .092; [k.rbox((q * .315, 0, z), (.014, .75, .040), BOIS[i % 4], .006) for q in (-1, 1)]; [k.rbox((0, q * .765, z), (.30, .014, .040), BOIS[(i + 1) % 4], .006) for q in (-1, 1)]
    for x in (-.315, .315): [k.rbox((x, y, .27), (.024, .024, .27), FON, .006) for y in (-.765, .765)]
    k.dalle(rect(-.29, -.72, .29, .72), (0, 0, .495), mt('#2b1d13', .95), (1, 0, 0), (0, 1, 0)); F = [mt(c, .7) for c in ('#3f6b2a', '#4d7d33', '#335a24', '#5b8a3c')]; G = [mt(c, .6) for c in ('#c4162c', '#d22a3a', '#e25585', '#f1eee6')]
    for i in range(420 if k.pres else 90):
        c = A(r.uniform(-.30, .30), r.uniform(-.73, .73), 0); c[2] = .50 + .24 * r.random() * (1 - .5 * (c[0] / .33) ** 2); a, t, s = r.uniform(0, 6.28), r.uniform(-.2, .9), r.uniform(.035, .060) * (1 if k.pres else 2.1); u = A(math.cos(a), math.sin(a), 0); w = A(-math.sin(a) * math.cos(t), math.cos(a) * math.cos(t), math.sin(t)); n = np.cross(u, w); k.add([c - u * s, c - w * s * .8, c + u * s, c + w * s * .8], n * np.sign(n[2] + 1e-6) + A(0, 0, .4), [[0, 1, 2], [0, 2, 3]], F[i % 4]); k.pres and k.add([c - u * s, c - w * s * .8, c + u * s, c + w * s * .8], -n * np.sign(n[2] + 1e-6), [[0, 1, 2], [0, 2, 3]], F[2])
    for i in range(46 if k.pres else 30):
        c = A(r.uniform(-.28, .28), r.uniform(-.71, .71), r.uniform(.68, .86)); m = G[r.choice(4, p=(.4, .3, .2, .1))]; k.pres and k.tube([c * A(1, 1, 0) + A(0, 0, .55), c], .003, F[1], 3)
        for j in range(7 if k.pres else 1): o = c + r.normal(0, .020 if k.pres else 0, 3); s = .019 if k.pres else .045; a = np.arange(6) / 6 * 6.283 + r.random(); k.add(np.r_[[o + A(0, 0, s * .7)], np.c_[o[0] + s * np.cos(a), o[1] + s * np.sin(a), 0 * a + o[2]], [o - A(0, 0, s * .6)]], np.r_[[[0, 0, 1]], np.c_[np.cos(a), np.sin(a), 0 * a + .4], [[0, 0, -1]]], [[0, 1 + i_, 1 + (i_ + 1) % 6] for i_ in range(6)] + [[7, 1 + i_, 1 + (i_ + 1) % 6] for i_ in range(6)], m)
@modele
def flag(k):
    k.tour((0, 0, 0), [(.12, 0), (.12, .02), (.075, .03), (.070, .30), (.058, .34), (.034, 7.85), (.036, 7.87), (.066, 7.90), (.075, 7.94), (.060, 7.985), (.0, 8.0)], mt('#d4d7d8', .3, .5), 14, vif=1.); k.pres and k.tube([(.062, 0, 1.2), (.050, 0, 4.5), (.046, 0, 7.75)], .004, BLANC, 4); k.pres and k.rbox((.066, 0, 1.25), (.014, .010, .05), INOX, .005)
    n = 36 if k.pres else 12; R = 9 if k.pres else 3; u = np.linspace(0, 2.4, n + 1); v = np.linspace(0, 1.44, R + 1); U, V = np.meshgrid(u, v, indexing='ij'); W = (.13 * np.sin(U * 4.4 - V * .9) + .045 * np.sin(U * 9.1 + V * 2.2)) * np.minimum(1, U * 1.1); P = np.stack([W, .045 + U * .95, 7.72 - V - .13 * U * U / 2.4 + .03 * np.sin(U * 3)], -1); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(dv, du); N /= np.linalg.norm(N, axis=-1, keepdims=True); N *= np.sign(N[..., :1].mean()); j = np.arange(n)[:, None] * (R + 1)
    for b, c in enumerate(('#c8102e', '#f2f2ee', '#3aa0d8')):
        t = np.concatenate([np.stack([j + r, j + r + 1, j + r + R + 2], -1).reshape(-1, 3) for r in range(b * R // 3, (b + 1) * R // 3)] + [np.stack([j + r, j + r + R + 2, j + r + R + 1], -1).reshape(-1, 3) for r in range(b * R // 3, (b + 1) * R // 3)]); [k.add(P.reshape(-1, 3) + N.reshape(-1, 3) * q * .002, N.reshape(-1, 3) * q, t, mt(c, .8)) for q in (1, -1)]
def tout():
    """{nom: (P, N, C)}, avec un suffixe « _l » pour les versions de loin."""
    o = {}
    for n, f in M.items():
        for p in (True, False): k = K(p); f(k); N = np.concatenate(k.N); o[n + ('' if p else '_l')] = np.concatenate(k.P), N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), np.concatenate(k.C)
    return o
if __name__ == '__main__':
    o = tout(); np.savez('/data/city/mobilier.npz', **{f'{k}_{c}': a for k, v in o.items() for c, a in zip('PNC', v)})
    for k, v in o.items(): print(k, len(v[0]) // 3, v[0].min(0).round(2).tolist(), v[0].max(0).round(2).tolist())
