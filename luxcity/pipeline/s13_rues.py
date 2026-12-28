"""Vie de la rue, modélisée ici : voitures ordinaires (quatre silhouettes sans marque), passants articulés, panneaux, abribus, vélos, fleurs, drapeaux."""
import numpy as np, math, sys, shapely, bpy
from common import *
from forme import *
import forme
K = {}
def begin(): OUT['body'].clear(); forme.LOCK[0] = None
def end(name, shift=0.):
    q = OUT['body']; P, N, C = (np.concatenate([e[i] for e in q]) for i in range(3)); P = P.copy(); P[:, 1] -= shift; K[name] = (P.astype('f4'), N.astype('f4'), C.astype('f4')); print(name, len(P) // 3, P.min(0).round(2), P.max(0).round(2), flush=True); begin()
def lathe_x(prof, mat, seg=24, c=(0, 0, 0), flat=False):
    a = np.arange(seg + 1) / seg * 2 * np.pi; ca, sa = np.cos(a), np.sin(a)
    for (r0, x0), (r1, x1) in zip(prof[:-1], prof[1:]):
        P = np.concatenate([np.stack([0 * a + x, r * ca, r * sa], -1) for r, x in ((r0, x0), (r1, x1))]) + c; m = math.hypot(r1 - r0, x1 - x0) or 1; n = np.tile(np.stack([0 * a - (r1 - r0) / m, (x1 - x0) / m * ca, (x1 - x0) / m * sa], -1), (2, 1)); j = np.arange(seg); t = np.concatenate([np.stack([j, j + 1, j + seg + 2], -1), np.stack([j, j + seg + 2, j + seg + 1], -1)]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * n[t].sum(1)).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, n, t, mat)
def flat(g, f, n, mat):
    for q in (g.geoms if hasattr(g, 'geoms') else [g]):
        if q.geom_type != 'Polygon' or q.area < 1e-7: continue
        v, t = tri(q); P = np.array([f(*p) for p in v]); n_ = np.array(n, 'f8')
        if len(t): fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) @ n_; t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, np.tile(n_, (len(P), 1)), t, mat)
M.update(steel=(srgb('#8f9599'), .35, .8, 0, 0), dsteel=(srgb('#2a2e31'), .45, .5, 0, 0), wht=(W3 * .78, .35, 0, 0, 0), sred=(srgb('#c3121b'), .35, 0, 0, 0), sblue=(srgb('#1450a0'), .35, 0, 0, 0), sblk=(W3 * .01, .4, 0, 0, 0), syel=(srgb('#f5c400'), .4, 0, 0, 0), rimg=(W3 * .42, .3, .9, 0, 0), head=(W3 * .5, .1, .3, .02, 0), hbez=(W3 * .02, .08, .2, 0, 0), stone=(srgb('#b9a988'), .85, 0, 0, 0), bronze=(srgb('#4d5a48'), .5, .55, 0, 0), leaf=(srgb('#3f5f25'), .8, 0, 0, 0), ger=(srgb('#c81f2d'), .7, 0, 0, 0), pink=(srgb('#d95a86'), .7, 0, 0, 0), flw=(srgb('#efe9df'), .7, 0, 0, 0), terra=(srgb('#8c4f34'), .85, 0, 0, 0), lblue=(srgb('#00a3dd'), .7, 0, 0, 0), cloth=(W3, .9, 0, 0, 1), denim=(srgb('#2b3a52'), .9, 0, 0, 0), beige=(srgb('#7d6c55'), .9, 0, 0, 0), black=(W3 * .014, .85, 0, 0, 0), skin=(srgb('#c98f70'), .6, 0, 0, 0), skin2=(srgb('#8a5a40'), .6, 0, 0, 0), hair=(srgb('#2c1d14'), .7, 0, 0, 0), hair2=(srgb('#8a6238'), .7, 0, 0, 0), shoe=(W3 * .02, .5, 0, 0, 0), shoew=(W3 * .6, .6, 0, 0, 0), bagc=(srgb('#5a2e1e'), .55, 0, 0, 0), adv=(srgb('#f3ead2'), .3, 0, .03, 0), glassy=(srgb('#1c2a2c'), .04, .1, 0, 0), bike=(srgb('#1c74b8'), .35, .2, 0, 0), wood=(srgb('#8a5a35'), .6, 0, 0, 0))
# --- voitures ordinaires
def car(nm, h, wb, fo, ro, hw, ht, sc, zc, rf, rr, rt, belt, nose, deck=None, near=True, van=False):
    """wb empattement, fo/ro porte-à-faux, hw demi-largeur, ht hauteur ; pare-brise (sc,zc)→(rf,ht) ; lunette (rt,belt)→(rr,ht) ; deck : malle."""
    begin(); R0 = .325; RA = .375; WCs = (0, wb); yb = hw - .11; Y = sp((.15, hw - .07), (.30, hw - .012), (.55, hw), (.75, hw - .008), (belt - .08, hw - .035), (belt, yb), (belt + .1, yb - .08)); XF = sp((.15, -fo + .10), (.25, -fo + .01), (.42, -fo), (nose - .10, -fo + .03), (nose, -fo + .10), (nose + .12, -fo + .34)); tail = wb + ro; XR = sp((.15, tail - .16), (.28, tail - .02), (.48, tail), (.62, tail - .03), (belt - .12, tail - .05), (belt, tail - .10), (belt + .15, tail - .22)); ZT = sp((-fo, nose), (-fo + .35, nose + .11), (sc, zc), (sc + .8, belt), (rt - .05, belt + .02), (tail, (deck or belt) - .02)); k = (yb + .0 - (hw - .285)) / (ht - .10 - belt)
    Yg = (lambda z: yb + .0 - .012 - .10 * np.clip(z - belt, -.1, 9)) if van else (lambda z: yb - .012 - k * np.clip(z - belt, -.1, 9))
    def Fg(x, s, z):
        a = np.abs(x); lo = smax(smax(a - Y(z) - .012 * (np.exp(-((s) / .4) ** 2) + np.exp(-((s - wb) / .4) ** 2)) * np.exp(-((z - .62) / .2) ** 2), smax(XF(z) + .22 * a * a - s, s - XR(z) + .14 * a * a, .05), .16), (z - ZT(s) + .05 * a * a) * .97, .08); lo = smax(lo, .18 - z, .05); g1 = (s - sc) * (ht - zc) - (z - zc) * (rf - sc); m1 = math.hypot(ht - zc, rf - sc); g2 = (rt - s) * (ht - belt) - (z - belt) * (rt - rr); m2 = math.hypot(ht - belt, rt - rr)
        g = smax(smax(a - Yg(z), (-g1 / m1) + .30 * a * a, .06), -g2 / m2 + .12 * a * a, .05); g = smax(g, z - ht + .05 * a * a + .035 * ((s - (rf + rr) / 2) / ((rr - rf) / 2 + .2)) ** 2, .09); return smin(lo, np.maximum(g, belt - .1 - z), .015)
    V, T = mc(Fg, (-hw - .06, -fo - .08, .12), (hw + .06, tail + .08, ht + .06), h)
    ws = lambda z: sc + (z - zc) * (rf - sc) / (ht - zc); rs = lambda z: rt - (z - belt) * (rt - rr) / (ht - belt); zt = ht - .13; zb = belt + .035; pB = 1.28 if not van else 1.05
    SW = [Polygon([(ws(zb) + .30, zb), (ws(zt) + .24, zt), (pB - .05, zt), (pB - .05, zb)]), Polygon([(pB + .05, zb), (pB + .05, zt), (min(rs(zt) - .32, wb - .05), zt), (min(rs(zb) - .22, wb + .12), zb)])] + ([Polygon([(wb + .20, zb), (wb + .04, zt), (rs(zt) - .14, zt), (rs(zb) - .16, zb)])] if rs(zb) - wb > .55 and not van else []); SWf = [poly2(np.asarray(p.exterior.coords)[:-1], .02) for p in SW if p.is_valid and p.area > .02]; hl0, hl1 = nose - .10, nose + .035
    HLp = poly2([(hw - .46, hl0 + .03), (hw - .44, hl1 - .01), (hw - .05, hl1 + .05), (hw - .02, hl0 + .04), (hw - .16, hl0)], .012); GR = poly2([(-.44, .40), (.44, .40), (.52, nose - .12), (.44, nose - .02), (-.44, nose - .02), (-.52, nose - .12)], .02); LI = poly2([(-.62, .22), (.62, .22), (.56, .34), (-.56, .34)], .01); TLp = poly2([(hw - .40, belt - .22), (hw - .36, belt - .07), (hw + .02, belt - .05), (hw + .02, belt - .26), (hw - .18, belt - .25)], .012); lk = line2([(pB, belt), (pB, .30)]); l2 = line2([(sc + .28, belt - .03), (sc + .22, .55), (sc + .30, .30)]); l3 = line2([(wb + .02, belt), (wb - .05, .78)])
    def fl(P, n):
        x, s, z = P.T; a = np.abs(x); f = {'arch': lambda: np.where(a > .55, np.min([np.hypot(s - c, z - R0) for c in WCs], 0) - RA, 1.), 'sw': lambda: np.where((a > .4) & (z > belt - .02), np.min([q(s, z) for q in SWf], 0), 1.), 'ws': lambda: np.where((s < rf + .1) & (z > zc - .03), np.maximum(np.maximum(a - Yg(z) + .075, zc + .045 - .02 * a - z), z - ht + .055 + .03 * a), 1.), 'rw': lambda: np.where((s > rr - .1) & (z > belt - .1), np.maximum(np.maximum(a - Yg(z) + .10, belt + .05 - z), z - ht + .10), 1.), 'hl': lambda: np.where(s < -fo + .75, HLp(a, z), 1.), 'gr': lambda: np.where(s < -fo + .4, GR(x, z), 1.), 'li': lambda: np.where(s < -fo + .4, LI(x, z), 1.), 'tl': lambda: np.where(s > tail - .5, TLp(a, z), 1.), 'sill': lambda: np.where(np.abs(z - .25) < .2, z - .27, 1.), 'door': lambda: np.where((a > .55) & (z < belt + .01), np.minimum.reduce([q(s, z) for q in (lk, l2, l3)]), 1.), 'cab': lambda: np.where(z > belt - .1, z - (ZT(s) - .05 * a * a + .004), 1.)}; return f[n]()
    V, T = refine(V, T, np.min([np.abs(fl(V[T].mean(1), n)) for n in ('hl', 'tl', 'gr')], 0) < .02, Fg) if near else (V, T); forme.LOCK[0] = np.zeros(len(V), bool)
    for n in ('arch', 'sw', 'ws', 'rw', 'hl', 'tl', 'gr', 'sill') + (('li', 'cab') if near else ()): V, T = cut(V, T, fl(V, n))
    if near: V, T = cut(V, T, fl(V, 'hl') + .02); V, T = cut(V, T, fl(V, 'door') - .003)
    c = V[T].mean(1); T = T[fl(c, 'arch') > 0]; forme.LOCK[0] = None; c = V[T].mean(1); N0 = grad(Fg, V, 2e-3); lab = np.full(len(T), 'paint', dtype=object); x, s, z = c.T; a = np.abs(x)
    for n, m in (('sill', 'satin'), ('gr', 'gloss'), ('li', 'matte'), ('sw', 'glass'), ('ws', 'glass'), ('rw', 'glass'), ('hl', 'hbez'), ('tl', 'tail')): lab[fl(c, n) < 0] = m
    lab[fl(c, 'hl') < -.02] = 'head'; lab[(fl(c, 'tl') < 0) & (np.abs(z - belt + .13) < .025)] = 'lit'
    if near: lab[(fl(c, 'door') < .003) & (z < belt)] = 'gap'
    dn = -.012 * np.clip(-fl(V, 'gr') / .01, 0, 1); V2 = V + N0 * dn[:, None]; emit('body', V2, split_normals(V2, T, N0, .7), T, lab)
    sg = 24 if near else 10
    for sc_ in WCs:
        for q in (-1, 1):
            b0 = len(OUT['body']); X_ = hw - .115; cen = (q * X_, sc_, R0)
            lathe_x([(.21, -.10), (.30, -.105), (R0, -.08), (R0, .08), (.30, .105), (.225, .10)], 'rubber', sg, cen) if near else lathe_x([(.30, -.105), (R0, -.07), (R0, .07), (.225, .10)], 'rubber', sg, cen); lathe_x([(.225, .10 * q), (.215, .03 * q), (0., .02 * q)], 'dark', sg, cen)
            sp5 = shapely.unary_union([shapely.affinity.rotate(shapely.box(-.032, 0, .032, .215), 72 * i, origin=(0, 0)) for i in range(5)] + [shapely.Point(0, 0).buffer(.06, 4)] + [shapely.Point(0, 0).buffer(.225, 8).difference(shapely.Point(0, 0).buffer(.200, 8))]); flat(sp5, lambda u, v, q=q, cen=cen: (cen[0] + q * .085, cen[1] + u, cen[2] + v), (q, 0, 0), 'rimg')
            a_ = np.radians(np.linspace(-28, 208, 15)); P = np.concatenate([np.c_[0 * a_ + q * (hw - .02), sc_ + RA * np.cos(a_), R0 + RA * np.sin(a_)], np.c_[0 * a_ + q * .55, sc_ + RA * np.cos(a_), R0 + RA * np.sin(a_)], [[q * .55, sc_, R0]]]); n = np.concatenate([np.c_[0 * a_, -np.cos(a_), -np.sin(a_)]] * 2 + [[[q, 0, 0]]]); i = np.arange(14); t = np.concatenate([np.stack([i, i + 1, i + 16], -1), np.stack([i, i + 16, i + 15], -1), np.stack([i + 15, i + 16, 0 * i + 30], -1)]); nn = n[t[:, 0]].copy(); nn[28:] = [q, 0, 0]; fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * nn).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, np.repeat(nn, 3, 0), t, 'well')
    for y, n in ((-fo - .012, -1), (tail + .006, 1)): z0 = .36 if n < 0 else .62; flat(shapely.box(-.26, z0 - .055, .26, z0 + .055), lambda u, v, y=y: (u, y, v), (0, n, 0), 'plate')
    if near: solid('body', rbox((hw + .06, sc + .55, belt + .07), (.095, .05, .065), .04), (hw - .06, sc + .46, belt - .02), (hw + .18, sc + .64, belt + .16), .03, 'paint', True)
    end(nm, wb / 2)
CARS = dict(a=dict(wb=2.62, fo=.84, ro=.80, hw=.895, ht=1.46, sc=.36, zc=.98, rf=1.18, rr=2.72, rt=3.22, belt=.99, nose=.72), b=dict(wb=2.70, fo=.88, ro=.92, hw=.925, ht=1.66, sc=.34, zc=1.12, rf=1.06, rr=2.98, rt=3.46, belt=1.14, nose=.84), c=dict(wb=2.86, fo=.86, ro=1.04, hw=.92, ht=1.45, sc=.42, zc=.97, rf=1.36, rr=2.55, rt=3.38, belt=.99, nose=.70, deck=1.02), d=dict(wb=3.10, fo=.90, ro=1.00, hw=.96, ht=1.96, sc=-.10, zc=1.16, rf=.70, rr=3.78, rt=3.98, belt=1.20, nose=.92, van=True))
for k, p in CARS.items(): car('car' + k + '0', .055, **p); car('car' + k + '1', .13, near=False, **p)
# --- passants
def cap(a, b, ra, rb): a, b = np.array(a, 'f8'), np.array(b, 'f8'); d = b - a; L2 = d @ d; return lambda x, y, z: (lambda t: np.sqrt((x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + (z - a[2] - d[2] * t) ** 2) - ra - (rb - ra) * t)(np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / L2, 0, 1))
HL = lambda h: min(h, .05)
def limb(code, b0):
    for i in range(b0, len(OUT['body'])): OUT['body'][i][2][:, 7] = code
def man(nm, h, kind):
    begin(); skirt = kind == 1; sk = 'skin2' if kind == 2 else 'skin'; hr = ('hair', 'hair2', 'hair')[kind]; leg = ('black', 'black', 'denim')[kind]; sh = ('shoe', 'shoe', 'shoew')[kind]; W_ = (1., .88, 1.)[kind]
    def torso(x, y, z):
        t = cap((0, .01, 1.0), (0, 0, 1.33), .135 * W_, .15 * W_)(x / 1.22, y / .86, z) * .86; t = smin(t, cap((-.155 * W_, .01, 1.40), (.155 * W_, .01, 1.40), .062, .062)(x, y, z), .07); t = smin(t, cap((0, 0, 1.42), (0, -.01, 1.53), .052, .05)(x, y, z), .03)
        return smin(t, np.maximum(np.hypot(x / 1.15, y) - (.15 + .16 * (1.05 - z)), np.maximum(z - 1.05, .56 - z)) * .9, .05) if skirt else smin(t, np.maximum(np.hypot(x / 1.15, y) - .15, np.maximum(z - 1.02, .86 - z)), .05)
    solid('body', torso, (-.34, -.26, .5), (.34, .26, 1.56), h, None, False, lambda c: np.where(c[:, 2] > 1.446, sk, np.where((c[:, 2] < .95) & (not skirt), leg, 'cloth')).astype(object), (lambda V: V[:, 2] - 1.446, lambda V: V[:, 2] - .95))
    headf = lambda x, y, z: np.sqrt((x / .82) ** 2 + ((y + .005) / .98) ** 2 + ((z - 1.625) / 1.18) ** 2) - .098; hairf = (lambda x, y, z: smin(np.maximum(np.sqrt((x / .92) ** 2 + ((y - .012) / 1.04) ** 2 + ((z - 1.64) / 1.16) ** 2) - .104, np.maximum(-(y + .055), 1.60 - z) - .0), cap((0, .07, 1.60), (0, .085, 1.40), .075, .06)(x / 1.2, y, z), .03)) if skirt else (lambda x, y, z: np.maximum(np.sqrt((x / .90) ** 2 + ((y - .008) / 1.02) ** 2 + ((z - 1.64) / 1.14) ** 2) - .103, np.maximum(-.35 * (z - 1.55) - y - .035 + .0, 1.575 - z)))
    solid('body', headf, (-.12, -.13, 1.48), (.12, .13, 1.78), min(h, .05), sk); solid('body', hairf, (-.16, -.13, 1.3), (.16, .20, 1.80), min(h, .05), hr)
    if kind == 2: solid('body', rbox((0, .185, 1.20), (.145, .075, .21), .05), (-.18, .08, .95), (.18, .29, 1.44), h * 1.2, 'dsteel')
    if kind == 1: solid('body', rbox((-.275, .02, .84), (.05, .13, .10), .03), (-.35, -.14, .71), (-.2, .18, .97), h * 1.2, 'bagc')
    for i, sg in enumerate((1, -1)):
        b0 = len(OUT['body']); f = lambda x, y, z: smin(cap((sg * .088, 0, .93), (sg * .092, -.012, .50), .088 * W_, .060)(x, y, z), cap((sg * .092, -.012, .50), (sg * .095, .012, .09), .058, .040)(x, y, z), .03); solid('body', f, (sg * .09 - .13, -.13, .02), (sg * .09 + .13, .13, 1.04), HL(h), leg); solid('body', rbox((sg * .097, -.045, .045), (.045, .135, .045), .035), (sg * .097 - .08, -.21, -.02), (sg * .097 + .08, .12, .12), h, sh); limb(.2 + .2 * i, b0)
        b0 = len(OUT['body']); X_ = .20 * W_; f = lambda x, y, z: smin(cap((sg * X_, .01, 1.395), (sg * (X_ + .035), .03, 1.12), .058, .045)(x, y, z), cap((sg * (X_ + .035), .03, 1.12), (sg * (X_ + .04), -.035, .87), .044, .030)(x, y, z), .02); solid('body', f, (sg * .23 - .13, -.12, .80), (sg * .23 + .13, .13, 1.48), HL(h), 'cloth'); solid('body', cap((sg * (X_ + .04), -.04, .86), (sg * (X_ + .035), -.06, .79), .032, .026), (sg * .24 - .09, -.13, .73), (sg * .24 + .09, .05, .92), min(h, .04), sk); limb(.6 + .2 * i, b0)
    if nm: end(nm)
for k in range(3): man(f'ped{k}n', .034, k); man(f'ped{k}f', .075, k)
# --- statue de bronze sur socle
man(None, .035, 0); q = [(P * 1.35 + [0, 0, 1.5], N, np.tile(col(['bronze'])[0], (len(P), 1))) for P, N, C in OUT['body']]; begin(); OUT['body'].extend(q); G = Geo(); G.box([0, 0, 0], [.75, 0, 0], [0, .75, 0], [0, 0, .25], L['paint'], M['stone'][0], .85); G.box([0, 0, .25], [.52, 0, 0], [0, .52, 0], [0, 0, 1.12], L['paint'], M['stone'][0], .85); G.box([0, 0, 1.37], [.6, 0, 0], [0, .6, 0], [0, 0, .13], L['paint'], M['stone'][0], .85); G2('body', G); end('statue')
# --- panneaux : face vers +x
def pole(h=2.35, r=.03, m='steel'): G = Geo(); G.lathe([0, 0, 0], [(r, 0), (r, h), (0, h + .01)], L['metal'], M[m][0], 8, .4); G2('body', G)
def text(s, size, m, o=(0, 0), d=.04, z=2.05):
    bpy.ops.wm.read_factory_settings(use_empty=True); cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = size; cu.resolution_u = 2; cu.offset = size * .02; ob = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(ob); me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); v = np.array([q.co[:] for q in me.vertices]); t = np.array([q.vertices[:] for q in me.loop_triangles]); P = np.c_[0 * v[:, 0] + d, v[:, 0] + o[0], v[:, 1] + o[1] + z]; fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])[:, 0]; t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, np.tile([1., 0, 0], (len(P), 1)), t, m)
def plate_(g, m, d=.035, z=2.05, back=True):
    flat(g, lambda u, v: (d, u, z + v), (1, 0, 0), m); back and flat(g, lambda u, v: (d - .006, u, z + v), (-1, 0, 0), 'steel')
D_ = lambda r: shapely.Point(0, 0).buffer(r, 10); sq = lambda a, b: shapely.box(-a, -b, a, b)
begin(); pole(); plate_(D_(.30), 'wht'); plate_(D_(.285), 'sred', .038, back=False); plate_(sq(.21, .045), 'wht', .041, back=False); end('sg_noentry')
begin(); pole(); plate_(D_(.30), 'sred'); plate_(D_(.235), 'wht', .038, back=False); text('30', .27, 'sblk', d=.041); end('sg_30')
begin(); pole(); plate_(sq(.29, .29), 'sblue'); text('P', .46, 'wht', d=.038); end('sg_park')
begin(); pole(); plate_(sq(.29, .29), 'sblue'); plate_(Polygon([(-.23, -.2), (.23, -.2), (0, .23)]), 'wht', .038, back=False); [plate_(g, 'sblk', .041, back=False) for g in (shapely.Point(.005, .115).buffer(.026, 6), Polygon([(-.03, .08), (.03, .08), (.028, -.03), (-.022, -.03)]), Polygon([(-.02, -.03), (.0, -.03), (-.055, -.15), (-.08, -.15)]), Polygon([(.004, -.03), (.026, -.03), (.075, -.15), (.05, -.15)]))]; end('sg_cross')
begin(); pole(); plate_(Polygon([(-.34, .26), (.34, .26), (0, -.33)]), 'sred'); plate_(Polygon([(-.235, .195), (.235, .195), (0, -.21)]), 'wht', .038, back=False); end('sg_yield')
begin(); pole(2.6, .035, 'dsteel')
for i, (z, s, w) in enumerate(((2.42, 'Vieille Ville', .62), (2.24, 'Casemates', .56), (2.06, 'Pont Adolphe', .62))):
    y0 = .06; g = Polygon([(y0, -.07), (y0 + w, -.07), (y0 + w + .08, 0), (y0 + w, .07), (y0, .07)]); plate_(g if i % 2 == 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0)), 'sblue', .02, z); text(s, .092, 'wht', ((y0 + w / 2 + .02) * (1 if i % 2 == 0 else -1), 0), .024, z)
end('sg_guide')
# --- abribus, vélos, boîtes, bornes
begin(); G = Geo(); ST = M['dsteel'][0]
for y in (-1.9, 0, 1.9): G.box([-.62, y, 0], [.04, 0, 0], [0, .04, 0], [0, 0, 2.35], L['metal'], ST, .4)
G.box([0, 0, 2.35], [.85, 0, 0], [0, 2.1, 0], [0, 0, .09], L['metal'], ST, .4); G.box([-.35, -.6, .44], [.18, 0, 0], [0, 1.0, 0], [0, 0, .05], L['paint'], M['wood'][0], .6); [G.box([-.35, y, 0], [.03, 0, 0], [0, .03, 0], [0, 0, .44], L['metal'], ST, .4) for y in (-1.4, .2)]; G.box([.05, 2.0, .12], [.62, 0, 0], [0, .07, 0], [0, 0, 2.1], L['metal'], ST, .4); G2('body', G); flat(shapely.box(-.52, .3, .62, 2.1), lambda u, v: (u, 1.925, v), (0, -1, 0), 'adv'); flat(shapely.box(-.52, .3, .62, 2.1), lambda u, v: (u, 2.075, v), (0, 1, 0), 'adv')
for q in (-1, 1): flat(shapely.box(-.42, .55, .52, 1.35), lambda u, v, q=q: (u, 2 + q * .078, v), (0, q, 0), 'sblue'); flat(shapely.Point(.05, 1.62).buffer(.2, 8), lambda u, v, q=q: (u, 2 + q * .078, v), (0, q, 0), 'syel')
for y0, y1 in ((-1.84, -.05), (.05, 1.84)):
    for b in np.arange(.35, 2.2, .46): flat(shapely.box(y0, b, y1, b + .015), lambda u, v: (-.615, u, v), (1, 0, 0), 'wht'); flat(shapely.box(y0, b, y1, b + .015), lambda u, v: (-.625, u, v), (-1, 0, 0), 'wht')
end('shelter')
def tube(G, p, q, r, c, m='metal'):
    p, q = np.array(p, 'f8'), np.array(q, 'f8'); d = q - p; l = np.linalg.norm(d); d /= l; e = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); e /= np.linalg.norm(e); f = np.cross(d, e); a = [e * math.cos(t) * r + f * math.sin(t) * r for t in np.arange(6) * math.pi / 3]
    for i in range(5 + 1): G.quad(p + a[i], p + a[(i + 1) % 6], q + a[(i + 1) % 6], q + a[i], L[m], c, None, .4)
begin()
for k, c in ((-.75, 'bike'), (0, 'bike'), (.75, 'sred')):
    G = Geo(); tube(G, (0, k + .22, 0), (0, k + .22, .78), .022, M['steel'][0]); tube(G, (.7, k + .22, 0), (.7, k + .22, .78), .022, M['steel'][0]); tube(G, (0, k + .22, .78), (.7, k + .22, .78), .022, M['steel'][0]); a, b, e, s_, h_ = (-.18, k, .34), (.86, k, .34), (.26, k, .30), (.14, k, .82), (.70, k, .84); C_ = M[c][0]
    for p, q, r in ((a, e, .012), (a, s_, .010), (e, s_, .018), (e, (h_[0], k, .72), .022), (s_, h_, .018), (h_, b, .015), (h_, (.68, k, 1.0), .012)): tube(G, p, q, r, C_, 'paint')
    tube(G, (.66, k - .27, 1.02), (.66, k + .27, 1.02), .013, BKc := W3 * .02, 'paint'); G.box([.10, k, .92], [.13, 0, 0], [0, .06, 0], [0, 0, .05], L['paint'], W3 * .015, .6); G2('body', G)
    for w in (a, b): forme_b = len(OUT['body']); lathe_x([(.30, -.018), (.335, -.012), (.335, .012), (.30, .018), (.30, -.018)], 'rubber', 18); q = OUT['body'][forme_b:]; del OUT['body'][forme_b:]; OUT['body'].extend([(P[:, [1, 0, 2]] * (1, 1, 1) + w, N[:, [1, 0, 2]], C) for P, N, C in q]); OUT['body'][-4:] = [(P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3), N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3), C) for P, N, C in OUT['body'][-4:]]
end('bikes')
begin(); G = Geo(); G.box([0, 0, 0], [.10, 0, 0], [0, .10, 0], [0, 0, .75], L['metal'], ST, .4); G2('body', G); solid('body', rbox((0, 0, 1.10), (.20, .25, .38), .06), (-.25, -.3, .68), (.25, .3, 1.52), .05, 'syel'); flat(shapely.box(-.16, 1.28, .16, 1.32), lambda u, v: (.202, u, v), (1, 0, 0), 'sblk'); flat(shapely.box(-.12, .95, .12, 1.12), lambda u, v: (.202, u, v), (1, 0, 0), 'wht'); end('post')
begin(); G = Geo(); G.box([0, 0, 0], [.09, 0, 0], [0, .13, 0], [0, 0, 1.45], L['metal'], ST, .4); G.box([0, 0, 1.45], [.02, 0, 0], [0, .14, 0], [0, 0, .28], L['paint'], M['sblue'][0], .4); G2('body', G); flat(shapely.box(-.07, 1.12, .07, 1.3), lambda u, v: (.092, u, v), (1, 0, 0), 'glassy'); text('P', .2, 'wht', d=.023, z=1.59); end('meter')
begin(); G = Geo(); G.box([0, 0, 0], [.17, 0, 0], [0, .45, 0], [0, 0, 1.15], L['paint'], srgb('#6d746c'), .6); G.box([0, 0, 1.15], [.20, 0, 0], [0, .48, 0], [0, 0, .05], L['paint'], srgb('#5b625b'), .6); G2('body', G); [flat(shapely.box(y - .008, .06, y + .008, 1.1), lambda u, v: (.172, u, v), (1, 0, 0), 'gap') for y in (0,)]; end('cabinet')
begin(); G = Geo(); [G.box([0, y, 0], [.035, 0, 0], [0, .035, 0], [0, 0, 2.0], L['metal'], ST, .4) for y in (-.6, .6)]; G.box([0, 0, .8], [.03, 0, 0], [0, .57, 0], [0, 0, 1.15], L['metal'], ST, .4); G2('body', G)
for q in (-1, 1): flat(shapely.box(-.5, .87, .5, 1.88), lambda u, v, q=q: (q * .033, u, v), (q, 0, 0), 'flw'); flat(shapely.box(-.44, 1.0, .1, 1.72), lambda u, v, q=q: (q * .036, u, v), (q, 0, 0), 'leaf'); flat(shapely.box(.16, 1.0, .44, 1.72), lambda u, v, q=q: (q * .036, u, v), (q, 0, 0), 'stone'); flat(shapely.box(-.5, 1.77, .5, 1.88), lambda u, v, q=q: (q * .036, u, v), (q, 0, 0), 'sblue')
end('board')
begin(); G = Geo(); G.box([0, 0, 0], [.13, 0, 0], [0, .2, 0], [0, 0, 1.55], L['paint'], W3 * .6, .4); G2('body', G); flat(shapely.box(-.15, 1.1, .15, 1.45), lambda u, v: (.132, u, v), (1, 0, 0), 'glassy'); flat(shapely.box(-.15, .7, .15, .78), lambda u, v: (.132, u, v), (1, 0, 0), 'leaf'); end('charge')
begin(); flat(D_(.31), lambda u, v: (u, v, 0), (0, 0, 1), 'dsteel'); [flat(shapely.box(-.2, y - .012, .2, y + .012), lambda u, v: (u, v, .004), (0, 0, 1), 'gap') for y in np.arange(-.18, .2, .09)]; end('manhole')
# fleurs : bacs et suspensions, géraniums
RN = np.random.default_rng(4)
def blobs(n, box_, r0, mats, seg=.0):
    for i in range(n):
        c = np.array([RN.uniform(a, b) for a, b in box_]); r = r0 * RN.uniform(.7, 1.25); t = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.]]); F_ = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]); a = RN.uniform(0, 6.28); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); emit('body', t @ R.T * r * (1, 1, .75) + c, t @ R.T, F_, mats[RN.integers(len(mats))])
begin(); G = Geo(); G.box([0, 0, 0], [.32, 0, 0], [0, .75, 0], [0, 0, .5], L['paint'], srgb('#4b4f50'), .7); G2('body', G); blobs(90, ((-.28, .28), (-.7, .7), (.48, .72)), .085, ['leaf']); blobs(110, ((-.31, .31), (-.74, .74), (.56, .86)), .042, ['ger', 'ger', 'pink', 'flw']); end('flowers')
begin()
for y in (-1, 1): G = Geo(); G.lathe([0, y * .42, 2.52], [(.05, 0), (.19, .1), (.22, .2), (0, .2)], L['paint'], W3 * .02, 10, .8); tube(G, (0, 0, 2.95), (0, y * .42, 2.95), .012, ST); tube(G, (0, y * .42, 2.70), (0, y * .42, 2.95), .006, ST); G2('body', G); blobs(26, ((-.18, .18), (y * .42 - .18, y * .42 + .18), (2.62, 2.80)), .075, ['leaf']); blobs(46, ((-.25, .25), (y * .42 - .25, y * .42 + .25), (2.50, 2.86)), .042, ['ger', 'ger', 'pink'])
end('basket')
# drapeau luxembourgeois : rouge, blanc, bleu clair, plis figés
begin(); G = Geo(); G.lathe([0, 0, 0], [(.06, 0), (.035, 7.8), (.07, 7.85), (0, 7.95)], L['metal'], W3 * .7, 8, .35); G2('body', G); u = np.linspace(0, 2.4, 15); w = lambda a: .16 * np.sin(a * 4.2) * np.minimum(1, a * 1.2); dr = lambda a: -.10 * a * a / 2.4
for k, m in enumerate(('sred', 'wht', 'lblue')):
    for q in (1, -1): zt = 7.6 - k * .48; P = np.concatenate([np.stack([w(u) + q * .004, .05 + u * .96, dr(u) + z] , -1) for z in (zt - .48, zt)]); i = np.arange(14); t = np.concatenate([np.stack([i, i + 1, i + 16], -1), np.stack([i, i + 16, i + 15], -1)]); n = np.tile(np.stack([np.ones(15), -np.gradient(w(u), u), 0 * u], -1), (2, 1)) * q; n /= np.linalg.norm(n, axis=1, keepdims=True); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * n[t[:, 0]]).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, n, t, m)
end('flag')
np.savez(D + 'rues.npz' if isinstance(D, str) else '/data/city/rues.npz', **{f'{k}_{c}': a for k, v in K.items() for c, a in zip('PNC', v)})
