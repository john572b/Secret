"""MINI John Cooper Works Aceman électrique, modélisée ici d'après les cotes publiées (4079 × 1754 × 1514 mm, empattement 2606 mm).
Coque = surface implicite lissée ; panneaux, optiques et vitrages découpés exactement dans cette coque. Aucun logo de marque n'est reproduit.
Repère : x latéral (+ = gauche), s longitudinal depuis l'essieu avant (+ = arrière), z hauteur. Mètres."""
import numpy as np, sys, math, shapely, time
from shapely.geometry import Polygon
from skimage.measure import marching_cubes
from common import *
from forme import *
import forme
H = float(sys.argv[1]) if len(sys.argv) > 1 else .03
def pl(x, *p): a = np.array(p); return np.interp(x, a[:, 0], a[:, 1])
from scipy.interpolate import PchipInterpolator
def sp(*p):
    a = np.array(p); f = PchipInterpolator(a[:, 0], a[:, 1]); return lambda x: f(np.clip(x, a[0, 0], a[-1, 0]))
def smax(a, b, r): h = np.maximum(r - np.abs(a - b), 0) / r; return np.maximum(a, b) + h * h * r * .25
def smin(a, b, r): return -smax(-a, -b, r)
# --- lignes de la coque
Ysz = sp((.14, .775), (.20, .822), (.27, .838), (.36, .838), (.46, .838), (.60, .843), (.72, .850), (.82, .852), (.90, .846), (.96, .830), (1.02, .800), (1.07, .755), (1.12, .70), (1.3, .5))
Xfc = sp((.10, -.56), (.17, -.63), (.215, -.725), (.245, -.750), (.275, -.752), (.31, -.728), (.45, -.734), (.60, -.735), (.72, -.728), (.80, -.708), (.88, -.655), (.93, -.56), (1.0, -.36))
Xrc = sp((.10, 2.92), (.20, 3.02), (.26, 3.20), (.30, 3.292), (.36, 3.322), (.46, 3.326), (.56, 3.318), (.62, 3.292), (.68, 3.276), (.75, 3.288), (.85, 3.283), (.95, 3.256), (1.04, 3.185), (1.10, 3.09), (1.3, 2.8))
Ztc = sp((-.80, .80), (-.66, .885), (-.55, .930), (-.432, .967), (-.332, .989), (-.134, 1.016), (.153, 1.036), (.40, 1.048), (.9, 1.058), (2.2, 1.080), (2.9, 1.092), (3.10, 1.088), (3.3, 1.05))
sW = sp((.90, .06), (1.043, .264), (1.217, .529), (1.36, .772), (1.431, .904), (1.47, 1.00), (1.52, 1.15))
sR = sp((.95, 3.20), (1.06, 3.125), (1.10, 3.095), (1.232, 3.00), (1.39, 2.885), (1.55, 2.77))
Zr = sp((.8, 1.44), (.95, 1.462), (1.08, 1.480), (1.30, 1.497), (1.65, 1.501), (1.96, 1.499), (2.3, 1.487), (2.57, 1.470), (2.72, 1.452), (3.1, 1.41))
def Ys(s, z):
    y = Ysz(z); f = np.exp(-((s + .02) / .42) ** 2) + np.exp(-((s - 2.62) / .45) ** 2); return y + .016 * f * np.exp(-((z - .74) / .2) ** 2) - .010 * np.exp(-((s - 1.3) / .7) ** 2) * np.exp(-((z - .5) / .2) ** 2)
def Yg(s, z): return .704 - .463 * (z - 1.06) - .05 * np.clip((s - 2.25) / .8, 0, 2) ** 2
# relevés sur photos : profil, face, arrière → mètres
def ps(P, f=1.): return [((664 + (x - 1051) * f) * 2.129e-3, (784 + (x - 387) * .0065 - 452 + (452 - y) * f) * 2.129e-3) for x, y in P]
def pf(P, k=1.225): return [((x - 769) * k * 1e-3, .651 + (649 - y) * k * 1e-3) for x, y in P]
def pr(P, k=1.2235): return [((x - 795) * k * 1e-3, .458 + (786 - y) * k * 1e-3) for x, y in P]
fin = poly2([(2.66, 1.41), (2.97, 1.402), (2.985, 1.38), (2.955, 1.30), (2.96, 1.235), (3.095, 1.085), (2.90, 1.085)], .004); blade = poly2([(2.6, 1.43), (2.72, 1.452), (2.99, 1.412), (3.008, 1.396), (3.0, 1.378), (2.86, 1.372), (2.6, 1.39)], .004)
WC = ((0, .331), (2.606, .331)); RA = .378
def F(x, s, z):
    a = np.abs(x); lo = smax(smax(a - Ys(s, z), smax((Xfc(z) + .27 * a * a - s), (s - Xrc(z) + .19 * a * a), .05), .15), (z - Ztc(s) + .07 * a * a) * .97, .085); lo = smax(lo, .165 + .03 * np.clip(-s / .7, 0, 1) - z, .06)
    g = smax(smax((a - Yg(s, z)) * .907, (sW(z) + .60 * a * a - s) * .53, .05), (s - sR(z) + .17 * a * a) * .82, .035); g = smax(g, z - Zr(s) + .085 * a * a, .085); g = np.maximum(g, .93 - z)
    return smin(lo, g, .012)
# --- découpes
CL = ps([(-80, 660), (60, 645), (172, 612), (187, 545), (222, 470), (270, 425), (340, 404), (480, 400), (522, 410), (545, 440), (590, 600), (602, 628), (652, 630), (690, 607), (738, 589), (1120, 577), (1250, 574), (1290, 585), (1332, 616), (1405, 618), (1420, 540), (1450, 480), (1495, 440), (1560, 412), (1740, 405), (1768, 415), (1785, 445), (1812, 553), (1845, 552), (1905, 545), (2050, 545), (2050, 800), (-80, 800)]); clad = poly2(CL, .012)
DOOR = [line2(ps(p)) for p in ([(676, 302), (650, 372), (638, 440), (640, 560), (650, 628), (650, 662)], [(1137, 296), (1118, 360), (1112, 440), (1118, 577), (1122, 660)], [(1526, 285), (1550, 340), (1560, 400), (1560, 415)], [(212, 368), (290, 416)], [(1812, 440), (1905, 420)])]
SILL = line2(ps([(560, 661), (1442, 656)])); BELT = line2([(.62, 1.062), (1.6, 1.071), (2.95, 1.092)])
HAND = [poly2(ps([(972 + d, 361 - e), (1074 + d, 357 - e), (1056 + d, 379 - e), (992 + d, 379 - e)]), .004) for d, e in ((0, 0), (422, 11))]; HANDT = [line2(ps([(964 + d, 352 - e), (1072 + d, 347 - e), (1076 + d, 355 - e)])) for d, e in ((0, 0), (422, 11))]
FUEL = poly2(ps([(1590, 322), (1690, 322), (1700, 400), (1600, 398)]), .03)
GW = [poly2(ps(p, 1.011), r) for p, r in (([(768, 291), (912, 150), (1121, 146), (1102, 287)], .02), ([(1198, 147), (1432, 150), (1466, 278), (1194, 285)], .02), ([(1472, 147), (1632, 150), (1738, 268), (1518, 276)], .018))]
HL = poly2(pf([(1138, 490), (1172, 450), (1210, 431), (1302, 427), (1360, 444), (1392, 496), (1402, 560), (1391, 598), (1347, 616), (1286, 612), (1222, 583), (1148, 517)], 1.25), .008)
OCT = poly2(pf([(300, 640), (355, 600), (420, 577), (500, 566), (1038, 566), (1118, 577), (1183, 600), (1212, 640), (1222, 690), (1222, 842), (1166, 896), (372, 896), (316, 842), (316, 690)]), .02); LOW = poly2(pf([(60, 892), (100, 893), (188, 905), (205, 938), (300, 940), (328, 935), (375, 893), (1163, 893), (1210, 935), (1238, 940), (1333, 938), (1350, 905), (1438, 893), (1500, 892), (1500, 1300), (60, 1300)]), .006)
INT = poly2(pf([(400, 915), (1138, 915), (1112, 978), (426, 978)]), .008); INT2 = poly2(pf([(392, 868), (1146, 868), (1156, 905), (382, 905)]), .006); BLD = poly2(pf([(1352, 730), (1384, 744), (1388, 778), (1368, 850), (1364, 938), (1340, 950), (1344, 800)]), .003); SLOT = poly2(pf([(1386, 770), (1398, 800), (1396, 905), (1360, 945), (1364, 850)]), .004)
SEAM = line2(pf([(355, 652), (1183, 652)])); NOSE = line2(pf([(400, 478), (560, 473), (769, 471), (978, 473), (1138, 478)], 1.23)); COWLH = line2([(.70, 1.0), (.56, .985)])
TL = poly2(pr([(1262, 352), (1276, 341), (1345, 343), (1386, 378), (1400, 430), (1412, 515), (1396, 553), (1312, 568)]), .012); TLI = poly2(pr([(1280, 366), (1346, 360), (1374, 392), (1384, 470), (1388, 505), (1374, 532), (1316, 548)]), .008); TG = line2(pr([(278, 567), (340, 578), (480, 583), (795, 585), (1110, 583), (1250, 578), (1312, 567)])); REC = poly2(pr([(552, 592), (1038, 592), (1078, 640), (1052, 738), (1020, 760), (570, 760), (538, 738), (512, 640)]), .02)
RB = poly2(pr([(60, 775), (120, 775), (172, 768), (200, 712), (225, 705), (385, 706), (430, 716), (545, 766), (795, 772), (1045, 766), (1160, 716), (1205, 706), (1365, 705), (1390, 712), (1418, 768), (1470, 775), (1530, 775), (1530, 1300), (60, 1300)]), .01)
DIF = [poly2(pr(p), .014) for p in ([(585, 822), (1005, 822), (1032, 856), (1018, 948), (572, 948), (558, 856)], [(1112, 822), (1306, 820), (1350, 856), (1346, 942), (1094, 944), (1090, 860)], [(478, 822), (284, 820), (240, 856), (244, 942), (496, 944), (500, 860)])]; REF = poly2(pr([(1379, 774), (1402, 772), (1402, 904), (1379, 907)]), .004); RG = poly2([(-.545, 1.105), (.545, 1.105), (.405, 1.352), (-.405, 1.352)], .02); REV = poly2(pr([(722, 868), (868, 868), (850, 885), (740, 885)]), .003)
SG = {}
def fields(P, only=None):
    x, s, z = P.T; a = np.abs(x); far = np.full(len(P), 1.); D = {}; side = (a > .55); fr = s < -.12; re = s > 2.95; gh = z > Ztc(s) - .07 * a * a + .001
    
    def put_(n, m, f):
        if only and n != only: return
        o = far.copy(); m = np.broadcast_to(m, len(P))
        if m.any(): o = np.where(m, f(), far)
        D[n] = o
    low = z < 1.10; put_('clad', side, lambda: clad(s, z)); put_('door', side & low & (s > -.62) & (s < 3.12), lambda: np.minimum.reduce([f(s, z) for f in DOOR[:4]])); put_('sill', side & low, lambda: SILL(s, z)); put_('hand', side, lambda: np.minimum(*[f(s, z) for f in HAND])); put_('handt', side, lambda: np.minimum(*[f(s, z) for f in HANDT])); put_('fuel', side & (x > 0) if False else side & (x < 0), lambda: FUEL(s, z)); put_('belt', side & (s > .55) & (z > .98), lambda: BELT(s, z))
    g0 = np.maximum(np.minimum.reduce([f(s, z) for f in GW]), 1.082 - z); put_('gw', (a > .40) & (z > 1.0) & (s > .5) & (a > Yg(s, z) - .035), lambda: g0); put_('front', (s < 1.35) & (z > .98) & (s < sW(z) + .6 * a * a + .06), lambda: np.maximum(a - Yg(s, z) + .062, np.maximum(z - (1.392 + .030 * (1 - (a / .545) ** 2)), sW(np.maximum(1.0, Ztc(s) - .07 * a * a)) * 0 + 1.0 + .052 + .02 * a - z)))
    put_('roof', z > 1.2, lambda: np.maximum(1.399 + .030 * np.clip(1 - (a / .545) ** 2, 0, 1) * np.clip((1.5 - s) / .3, 0, 1) - z, s - 2.70)); put_('pano', z > 1.4, lambda: np.maximum(np.hypot(np.maximum(a - .37, 0), np.maximum(np.abs(s - 1.68) - .36, 0)) - .035, -1.)); put_('rg', re & (z > 1.05) | (s > 2.7) & (z > 1.09), lambda: RG(x, z))
    put_('hl', fr & (z > .6), lambda: HL(a, z)); put_('oct', fr & (s < -.4), lambda: OCT(a, z)); put_('lowf', fr & (s < -.42), lambda: LOW(x, z)); put_('int', fr & (s < -.4), lambda: INT(x, z)); put_('int2', fr & (s < -.4), lambda: INT2(x, z)); put_('bld', fr, lambda: BLD(a, z)); put_('slot', fr, lambda: SLOT(a, z)); put_('seam', fr & (s < -.5), lambda: SEAM(x, z)); put_('nose', fr & (z > .8), lambda: NOSE(x, z))
    put_('tl', re, lambda: TL(a, z)); put_('tli', re, lambda: TLI(a, z)); put_('tg', re, lambda: TG(x, z)); put_('rec', s > 3.05, lambda: REC(x, z)); put_('rb', s > 3.08, lambda: RB(x, z)); put_('dif', s > 3.1, lambda: np.minimum.reduce([f(x, z) for f in DIF])); put_('ref', re, lambda: REF(a, z)); put_('rev', s > 3.1, lambda: REV(x, z)); put_('hatch', (s > 2.95) & (z > .98) & (z < 1.12), lambda: np.abs(z - (1.085 - .02 * a)))
    q = lambda fs, u, v: (lambda A: A[np.argmin(np.abs(A), 0), np.arange(len(P))])(np.stack([f(u, v, True) for f in fs])); w = lambda n, v: np.where(np.isclose(D[n], 1.), 1., v)
    for n, f in dict(door=lambda: q(DOOR[:4], s, z), sill=lambda: q([SILL], s, z), handt=lambda: q(HANDT, s, z), belt=lambda: q([BELT], s, z), seam=lambda: q([SEAM], x, z), nose=lambda: q([NOSE], x, z), tg=lambda: q([TG], x, z), hatch=lambda: z - (1.085 - .02 * a)).items():
        if n == only: SG[n] = w(n, f())
    return D
CUTS = [('clad', (0, -.007)), ('door', (.0016,)), ('sill', (.002,)), ('hand', (0, -.004)), ('handt', (.0012,)), ('fuel', (.0012, -.0012)), ('belt', (.006,)), ('gw', (0, -.012)), ('front', (0, -.02)), ('roof', (0,)), ('pano', (0,)), ('rg', (0, -.02)), ('hl', (.002, -.0015, -.016, -.034)), ('oct', (0, -.006, -.022, -.026)), ('lowf', (0, -.006)), ('int', (0, -.004)), ('int2', (0, -.004)), ('bld', (0, -.003)), ('slot', (0, -.004)), ('seam', (.002,)), ('nose', (.0016,)), ('tl', (.002, -.0015)), ('tli', (0,)), ('tg', (.002,)), ('rec', (0, -.014)), ('rb', (0, -.006)), ('dif', (0, -.010)), ('ref', (0, -.003)), ('rev', (0,)), ('hatch', (.0016,))]
V, T = mc(F, (-.93, -.80, .10), (.93, 3.38, 1.56), H); t0 = time.time(); print('coque', len(T), flush=True)
# finesse là où il y a du détail, puis passages de roue ouverts à arête nette
def near(P, w, ks): D = {k: fields(P, k)[k] for k, _ in ks}; return np.min([np.abs(D[k] - o_) for k, o_ in ks], 0) < w
V, T = refine(V, T, near(V[T].mean(1), .022, [(k, 0) for k in ('hl', 'oct', 'bld', 'slot', 'tl', 'tli', 'hand', 'ref', 'rev', 'clad', 'gw', 'int', 'rb', 'lowf', 'rg', 'dif')] + [('hl', -.025)]), F); V, T = refine(V, T, near(V[T].mean(1), .010, [('hl', 0), ('hl', -.016), ('hl', -.034), ('bld', 0), ('tl', 0), ('hand', 0), ('slot', 0), ('rev', 0), ('ref', 0)]), F); print('affinée', len(T), flush=True)
LOCK[0] = np.zeros(len(V), bool); V, T = cut(V, T, np.abs(V[:, 0]) - .57); V, T = cut(V, T, np.where((V[:, 2] > .98) & (V[:, 1] > .1), V[:, 2] - (Ztc(V[:, 1]) - .07 * V[:, 0] ** 2 + .004), 1.))
for c, h in WC:
    V, T = cut(V, T, np.where(np.abs(V[:, 0]) > .56, np.hypot(V[:, 1] - c, V[:, 2] - h) - RA, 1.)); q = V[T].mean(1); T = T[~((np.abs(q[:, 0]) > .57) & (np.hypot(q[:, 1] - c, q[:, 2] - h) < RA))]
for n, lv in CUTS:
    if n in ('door', 'sill', 'handt', 'belt', 'seam', 'nose', 'tg', 'hatch'): fields(V, n); V, T = cut(V, T, SG[n], 2e-4)
    for q in lv: V, T = cut(V, T, fields(V, n)[n] - q)
    if n == 'tli':
        for q in (.943, .971, .853, .883): V, T = cut(V, T, np.where((V[:, 1] > 2.95) & (np.abs(V[:, 0]) > .5), V[:, 2] - q, 1.))
print('après découpes', len(T), round(time.time() - t0, 1), flush=True)
LOCK[0] = None; N0 = grad(F, V, 2e-3); D = fields(V); st = lambda f, b: np.clip(-f / b, 0, 1)
arch = np.min([np.hypot(V[:, 1] - c, V[:, 2] - h) for c, h in WC], 0); inner = (np.abs(V[:, 0]) < .60) & (arch < RA + .004)
h = .009 * st(D['clad'], .007) + .008 * st(D['lowf'], .006) * (D['clad'] > 0) + .008 * st(D['rb'], .006) * (D['clad'] > 0)
h -= .004 * (D['door'] < .0014) + .004 * (D['sill'] < .0018) + .015 * st(D['hand'], .004) + .003 * (np.abs(D['fuel']) < .0011) + .003 * (D['handt'] < .001) + .004 * (D['seam'] < .0018) + .003 * (D['nose'] < .0014) + .004 * (D['tg'] < .0018) + .003 * (D['hatch'] < .0014) + .004 * (np.abs(D['hl']) < .0016) + .003 * (np.abs(D['tl']) < .0016)
h += -.004 * st(D['oct'], .006) - .005 * np.clip((-.022 - D['oct']) / .004, 0, 1) - .035 * st(D['int'], .004) - .012 * st(D['int2'], .004) + .006 * st(D['bld'], .003) - .016 * st(D['slot'], .004) - .022 * st(D['rec'], .014) - .012 * st(D['dif'], .010) - .002 * st(D['ref'], .003) - .003 * st(D['gw'], .001)
V1 = V + N0 * h[:, None]; Nn = split_normals(V1, T, N0)
c = V[T].mean(1); d = fields(c); a, s, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; ar = np.min([np.hypot(s - q, z - w) for q, w in WC], 0); nc = N0[T].mean(1)
lab = np.full(len(T), 'paint', dtype=object); gh = z > Ztc(s) - .07 * a * a + .004; gh &= (z > .98) & (s > .1)
S = lambda m, n: lab.__setitem__(m, n)
S(gh, 'gloss'); S(d['roof'] < 0, 'red'); S(d['pano'] < 0, 'pano'); S(d['gw'] < 0, 'glass'); S(d['front'] < 0, 'glass'); S(d['rg'] < 0, 'glass'); S((s > 2.705) & (z > 1.10) & (d['rg'] > 0) & (d['gw'] > 0), 'gloss')
for n, m, lv in (('clad', 'gloss', 0), ('lowf', 'gloss', 0), ('oct', 'gloss', 0), ('int', 'matte', 0), ('int2', 'satin', 0), ('slot', 'matte', 0), ('bld', 'blade', 0), ('rb', 'gloss', 0), ('dif', 'satin', 0), ('ref', 'refl', 0), ('rev', 'white', 0), ('hand', 'matte', 0), ('hl', 'gloss', 0), ('tl', 'gloss', 0), ('tli', 'tail', 0)): S(d[n] < lv, m)
S((d['oct'] < 0) & (d['oct'] > -.022), 'satin'); S((d['hl'] < -.016) & (d['hl'] > -.034), 'drl'); S(d['hl'] <= -.034, 'lens')
u, v = (a - .5715) / .14, (z - .87) ; tz = z; stripe = (d['tli'] < 0) & ((np.abs(tz - .957) < .014) | (np.abs(tz - .868) < .015)); S(stripe, 'lit')
for n, w in (('door', .0016), ('sill', .002), ('handt', .0012), ('seam', .002), ('nose', .0016), ('tg', .002), ('hatch', .0016)): S((d[n] < w) & (lab != 'glass'), 'gap')
S(np.abs(d['fuel']) < .0012, 'gap'); S(np.abs(d['hl']) < .0018, 'gap'); S(np.abs(d['tl']) < .0018, 'gap'); S((d['belt'] < .006) & (d['gw'] > 0), 'gloss')
S((z < .185) & (nc[:, 2] < -.5), 'matte')
g = lab == 'glass'; k3 = np.repeat(g, 3); emit('glass', V1, Nn[k3], T[g], 'glass'); emit('body', V1, Nn[~k3], T[~g], lab[~g])
# garnissage : envers sombre de la coque, visible depuis l'habitacle
li = (~g) & (s > .30) & (s < 3.1) & (z > .30) & (lab != 'well'); Vi = V - N0 * .022; emit('body', Vi, -N0, T[li][:, ::-1], np.where(z[li] > 1.40, 'trim2', 'trim').astype(object))
print({k: int((lab == k).sum()) for k in np.unique(lab.astype(str))}, flush=True)
# intérieur des passages de roue
a_ = np.radians(np.linspace(-32, 212, 41)); i = np.arange(40)
for c, h in WC:
    for sg in (-1, 1):
        S_, Z_ = c + RA * np.cos(a_), h + RA * np.sin(a_); X_ = Ys(S_, np.maximum(Z_, .2)) + .0065; e_ = [np.array([_e for _e in (x_, s_, z_)]) for x_, s_, z_ in zip(X_, S_, Z_)]
        for q in range(40):   # rive réelle : on cherche la peau de la coque
            for _ in range(25): e_[q][0] -= float(F(e_[q][0:1], e_[q][1:2], e_[q][2:3])[0])
        E_ = np.array(e_); E_[:, 0] += .007; P = np.concatenate([E_ * (sg, 1, 1), np.c_[np.full(41, sg * .57), S_, Z_], [[sg * .57, c, h]]]); n = np.concatenate([np.c_[0 * a_, -np.cos(a_), -np.sin(a_)]] * 2 + [[[sg, 0, 0]]]); t = np.concatenate([np.stack([i, i + 1, i + 42], -1), np.stack([i, i + 42, i + 41], -1)]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * n[t[:, 0]]).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, n, t, 'well')
        t = np.stack([i + 41, i + 42, 0 * i + 82], -1); t = t if (np.cross(P[t[0, 1]] - P[t[0, 0]], P[t[0, 2]] - P[t[0, 0]])[0] * sg) > 0 else t[:, ::-1]; emit('body', P, np.tile([sg, 0, 0.], (len(P), 1)), t, 'well')
# --- petits solides
# rétroviseurs : coque rouge, socle noir, miroir
ms = lambda x, y, z: smax(rbox((.885, .80, 1.095), (.105, .062, .078), .045)(x, y, z), (.775 - x) * .9 + .15 * (z - 1.095), .02)
solid('body', ms, (.74, .70, 1.0), (1.02, .90, 1.20), .011, None, True, lambda c: np.where(c[:, 1] > .852, 'mirror', np.where(c[:, 2] < 1.062, 'gloss', 'red')).astype(object), (lambda V: V[:, 1] - .852, lambda V: V[:, 2] - 1.062))
# becquet et ailerons latéraux
solid('body', lambda x, y, z: smax(smax(fin(y, z), (np.abs(x) - Yg(y, z) - .006) * .9, .012), (Yg(y, z) - .055 - np.abs(x)) * .9, .012), (.42, 2.63, 1.07), (.72, 3.11, 1.43), .013, 'gloss', True)
solid('body', lambda x, y, z: smax(blade(y, z + .085 * x * x), (np.abs(x) - Yg(y, np.maximum(z, 1.36)) - .004) * .9, .012), (-.60, 2.62, 1.33), (.60, 3.03, 1.47), .013, 'gloss')
solid('body', lambda x, y, z: np.maximum(rbox((.80, .80, 1.0), (.05, .035, .06), .015)(x, y, z) , -1.), (.72, .74, .92), (.87, .86, 1.08), .012, 'gloss', True)
# barres de toit
def rail(x, y, z): zc = Zr(y) - .012 + .034 * np.clip(np.minimum((y - 1.13), (2.50 - y)) / .09, 0, 1); return np.maximum(np.hypot((x - .50 + .03 * np.clip((y - 2.) / .6, 0, 1)) / 1.5, z - zc) - .0125, np.maximum(1.12 - y, y - 2.52))
solid('body', rail, (.44, 1.08, 1.38), (.55, 2.56, 1.56), .014, 'satin', True)
solid('body', lambda x, y, z: smax(np.abs(x) - .028 * np.clip((y - 2.42) / .14, .05, 1), np.maximum(z - (1.478 + .055 * np.clip((y - 2.42) / .15, 0, 1)), np.maximum(y - 2.60, 1.44 - z)), .015), (-.06, 2.38, 1.43), (.06, 2.64, 1.56), .010, 'red')
G = Geo(); MT = L['metal']; BK = W3 * .012
def bar(G, p, q, w, h, colr, rough=.5, layer='paint'): p, q = np.array(p, 'f8'), np.array(q, 'f8'); d = (q - p) / 2; e = np.cross(d, [0, 0, 1.]); e /= np.linalg.norm(e); u = np.cross(e, d); u /= np.linalg.norm(u); G.box((p + q) / 2 - u * h / 2, d, e * w / 2, u * h, L[layer], colr, rough)
def ws(x, z): return np.array([x, sW(z) + .6 * x * x - .016, z])
for x0, x1 in ((.50, -.08), (-.12, -.66)): bar(G, ws(x0 - .06, 1.062), ws(x1 + .10, 1.085), .016, .016, BK); bar(G, ws(x0 - .03, 1.068), ws(x1 + .02, 1.098), .007, .02, BK * .5, .9)
bar(G, (.02, 3.115, 1.128), (.20, 3.10, 1.133), .02, .02, BK); bar(G, (-.02, 3.12, 1.13), (.26, 3.095, 1.14), .008, .014, BK * .5, .9)
def front(y, z): return np.array([y, Xfc(z) + .27 * y * y, z])
for z0 in (.268, .292, .316): [bar(G, front(a_, z0) + [0, .012, 0], front(b_, z0) + [0, .012, 0], .014, .006, BK, .6) for a_, b_ in zip(np.linspace(-.40, .40, 9)[:-1], np.linspace(-.40, .40, 9)[1:])]
for x0 in np.linspace(-.36, .36, 13): bar(G, front(x0, .262) + [0, .02, 0], front(x0, .322) + [0, .02, 0.0001], .004, .02, BK, .8)
for sg in (-1, 1): G.quad(*[np.array(p) for p in ((sg * .846, .42, .285), (sg * .846, 2.18, .285), (sg * .872, 2.18, .262), (sg * .872, .42, .262))][::sg], L['paint'], BK * .4, None, .12); G.quad(*[np.array(p) for p in ((sg * .872, .42, .262), (sg * .872, 2.18, .262), (sg * .846, 2.18, .205), (sg * .846, .42, .205))][::sg], L['paint'], BK * .4, None, .15)
bar(G, front(.02, .215) + [0, -.010, 0], front(.02, .275) + [0, -.012, .0], .012, .02, BK * .4, .15); bar(G, front(-.02, .215) + [0, -.010, 0], front(-.02, .275) + [0, -.012, 0], .012, .02, BK * .4, .15)
G2('body', G)
# projecteurs : lentilles et bagues
def ringdisc(to, o, n, up, prof, mat, seg=20):
    n = np.array(n, 'f8'); n /= np.linalg.norm(n); e = np.cross(up, n); e /= np.linalg.norm(e); f = np.cross(n, e); a_ = np.arange(seg + 1) / seg * 2 * np.pi; P, Nn_, T_ = [], [], []
    for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
        dr, dh = r1 - r0, h1 - h0; m = math.hypot(dr, dh) or 1; b = len(P) * (seg + 1) * 2; ca, sa = np.cos(a_)[:, None], np.sin(a_)[:, None]; P.append(np.concatenate([o + n * h0 + (e * ca + f * sa) * r0, o + n * h1 + (e * ca + f * sa) * r1])); q = (e * ca + f * sa) * (dh / m) + n * (-dr / m); q = q * (1 if dr <= 0 else -1) if dr else q; Nn_.append(np.concatenate([q, q])); i = np.arange(seg); T_.append(np.concatenate([np.stack([i, i + 1, i + seg + 2], -1), np.stack([i, i + seg + 2, i + seg + 1], -1)]) + b)
    P, Q, T_ = np.concatenate(P), np.concatenate(Nn_), np.concatenate(T_); fn = np.cross(P[T_[:, 1]] - P[T_[:, 0]], P[T_[:, 2]] - P[T_[:, 0]]); k = (fn * Q[T_].sum(1)).sum(1) < 0; T_[k] = T_[k][:, ::-1]; k = np.linalg.norm(fn, axis=1) > 1e-12; emit(to, P, Q, T_[k], mat)
def surf(x, z, d=0.):
    p = np.array([x, -.75, z]); 
    for _ in range(60): p[1] += max(-1, float(F(p[0:1], p[1:2], p[2:3])[0])) * .8
    n = grad(F, p[None], 2e-3)[0]; return p + n * d, n
for sg in (-1, 1):
    p, n = surf(sg * .655, .822, .001); n = n * .4 + np.array([0, -1, 0]) * .8; ringdisc('body', p, n, (0, 0, 1.), [(.036, 0), (.034, .006), (.029, .006), (.028, .002)], 'chrome'); ringdisc('body', p, n, (0, 0, 1.), [(.028, .002), (.018, .008), (.0, .011)], 'bulb')
    p, n = surf(sg * .555, .828, .001); n = n * .4 + np.array([0, -1, 0]) * .8; ringdisc('body', p, n, (0, 0, 1.), [(.016, 0), (.014, .004), (.0, .005)], 'chrome', 14)
# plaques luxembourgeoises (jaunes), numéro fictif
import bpy
def plate(o, e, n):
    e, n = np.array(e, 'f8'), np.array(n, 'f8'); n /= np.linalg.norm(n); u = np.cross(n, e); G = Geo(); R_ = lambda x0, x1, z0, z1, d, m: (lambda p: emit('body', p, np.tile(n, (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), m))(np.array([o + e * a_ + u * b_ + n * d for a_, b_ in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])); R_(-.262, .262, -.057, .057, .004, 'ink'); R_(-.258, .258, -.053, .053, .006, 'plate'); R_(-.258, -.215, -.053, .053, .007, 'eu')
    bpy.ops.wm.read_factory_settings(use_empty=True); cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'JC 2586'; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = .098; cu.resolution_u = 2; cu.offset = .0016; ob = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(ob); m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m.calc_loop_triangles(); v = np.array([q.co[:] for q in m.vertices]); t = np.array([q.vertices[:] for q in m.loop_triangles]); v[:, 0] *= 1.08; P = o + v[:, :1] * e + v[:, 1:2] * u + n * .008 + e * .02; fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) @ n; t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, np.tile(n, (len(P), 1)), t, 'ink')
plate(np.array([.005, -.762, .497]), (1, 0, 0) if False else (-1, 0, 0) if False else (1, 0, 0), (0, -1, .03)); plate(np.array([0, 3.305, .606]), (-1, 0, 0), (0, 1, .02))
# --- habitacle (conduite à gauche)
X = .365
solid('body', lambda x, y, z: smax(np.hypot((y - .92) / 1.25, z - .905) - .115, np.abs(x) - .70, .05), (-.74, .70, .75), (.74, 1.12, 1.06), .026, None, False, lambda c: np.where((c[:, 0] < -.05) & (c[:, 1] > .9) & (np.floor(c[:, 0] * 22) % 2 == np.floor(c[:, 2] * 45) % 2) & (c[:, 0] < -.22), 'redknit', 'knit').astype(object))
solid('body', rbox((0, .62, .92), (.68, .36, .05), .04), (-.74, .22, .84), (.74, 1.0, 1.0), .03, 'trim'); solid('body', rbox((0, .95, .66), (.66, .16, .16), .06), (-.72, .74, .46), (.72, 1.16, .86), .03, 'trim')
solid('body', rbox((0, 1.02, .745), (.135, .045, .042), .035), (-.18, .94, .68), (.18, 1.1, .81), .014, 'gloss'); solid('body', rbox((0, 1.45, .43), (.11, .42, .15), .05), (-.16, 1.0, .25), (.16, 1.92, .62), .025, 'trim2'); solid('body', rbox((0, 1.65, .33), (.74, 1.25, .03), .02), (-.8, .36, .27), (.8, 2.94, .39), .06, 'matte')
for x in (X, -X):
    solid('body', lambda a_, y, z, x=x: smin(rbox((x, 1.62, .53), (.25, .27, .09), .06)(a_, y, z), smin(tilt(rbox((x, 1.92, .86), (.235, .07, .33), .06), (1.92, .56), -.30)(a_, y, z), tilt(rbox((x, 1.915, 1.29), (.125, .045, .10), .04), (1.92, .56), -.30)(a_, y, z), .05), .06), (x - .30, 1.28, .40), (x + .30, 2.36, 1.42), .032, None, False, lambda c, x=x: np.where((np.abs(np.abs(c[:, 0] - x) - .155) < .012), 'redknit', 'seat').astype(object))
    G = Geo(); [G.box([x + dx, 1.5, .33], [.02, 0, 0], [0, .2, 0], [0, 0, .12], L['paint'], BK, .7) for dx in (-.17, .17)]; G2('body', G)
solid('body', lambda a_, y, z: smin(rbox((0, 2.44, .53), (.62, .26, .10), .06)(a_, y, z), tilt(rbox((0, 2.72, .88), (.60, .07, .28), .06), (2.72, .6), -.24)(a_, y, z), .06), (-.68, 2.14, .38), (.68, 3.0, 1.22), .045, 'seat')
for sg in (-1, 1): solid('body', rbox((sg * .69, 1.35, .74), (.035, .32, .045), .025), (sg * .69 - .06, 1.0, .66), (sg * .69 + .06, 1.72, .82), .022, 'trim2')
solid('body', rbox((0, .985, 1.335), (.125, .012, .035), .011), (-.15, .95, 1.28), (.15, 1.02, 1.39), .010, 'gloss'); emit('body', np.array([[x, .9985, z] for x, z in ((-.112, 1.309), (.112, 1.309), (.112, 1.361), (-.112, 1.361))]), np.tile([0., 1, 0], (4, 1)), np.array([[0, 2, 1], [0, 3, 2]]), 'mirror')
# écran rond central : 24 cm, graduations et aiguille lumineuses
o = np.array([0, 1.055, .985]); n = np.array([0, .97, .22]); n /= np.linalg.norm(n); ringdisc('body', o, n, (0, 0, 1.), [(.124, -.02), (.124, .004), (.120, .007), (0, .007)], 'scr', 48); e = np.array([-1., 0, 0]); u = np.cross(n, e); u = u if u[2] > 0 else -u; o2 = o + n * .0085
def arc(r0, r1, a0, a1, m, k=24): a_ = np.radians(np.linspace(a0, a1, k + 1)); P = np.concatenate([o2 + r * (np.cos(a_)[:, None] * e + np.sin(a_)[:, None] * u) for r in (r0, r1)]); i = np.arange(k); t = np.concatenate([np.stack([i, i + 1, i + k + 2], -1), np.stack([i, i + k + 2, i + k + 1], -1)]); fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) @ n; t[fn < 0] = t[fn < 0][:, ::-1]; emit('body', P, np.tile(n, (len(P), 1)), t, m)
arc(.0725, .0745, -50, 230, 'ui', 48); [arc(.060, .070, a_ - .7, a_ + .7, 'ui', 1) for a_ in np.linspace(-50, 230, 29)]; arc(.094, .098, 150, 205, 'uir', 12); arc(.094, .100, -22, 28, 'ui', 12); arc(.082, .090, 262, 278, 'ui', 4)
# volant : jante à méplat, moyeu, branches ; axe local z vers le conducteur
def rim(x, y, z): r = np.hypot(x, y * 1.02); return np.hypot(r - .178, z * .95) - .0165
solid('steer', rim, (-.22, -.22, -.04), (.22, .22, .04), .011, None, False, lambda c: np.where((np.abs(np.degrees(np.arctan2(c[:, 1], c[:, 0])) - 90) < 4), 'redknit', 'seat').astype(object)); solid('steer', lambda x, y, z: smax(np.hypot(x, y) - .072, np.abs(z + .005) - .026, .02), (-.1, -.1, -.05), (.1, .1, .05), .010, 'trim2')
solid('steer', lambda x, y, z: smin(rbox((0, .004, -.008), (.172, .021, .011), .009)(x, y, z), rbox((0, -.09, -.010), (.016, .085, .009), .007)(x, y, z), .015), (-.19, -.19, -.04), (.19, .05, .03), .009, 'satin'); [solid('steer', rbox((sg * .112, .004, .006), (.026, .016, .006), .005), (sg * .112 - .035, -.02, -.01), (sg * .112 + .035, .03, .02), .007, 'gloss') for sg in (-1, 1)]
G = Geo(); bar(G, (X, .86, .82), (X, 1.10, .905), .06, .06, BK, .7); G2('body', G)
# --- roue 225/40 R19 : axe x, face extérieure vers +x
def wheel():
    k = .807e-3; R0 = .331; prof = [(.243, -.10), (.262, -.112), (.300, -.113), (.322, -.104), (.3305, -.085), (R0, -.06), (R0, .06), (.3305, .085), (.322, .104), (.300, .113), (.272, .111), (.262, .104)]
    a_ = np.arange(65) / 64 * 2 * np.pi; ca, sa = np.cos(a_), np.sin(a_)
    def lathe(prof, mat, smooth=True):
        pr_ = np.array(prof); tn = np.gradient(pr_, axis=0) if smooth else None
        for i in range(len(pr_) - 1):
            (r0, x0), (r1, x1) = pr_[i], pr_[i + 1]; P = np.concatenate([np.stack([0 * a_ + x, r * ca, r * sa], -1) for r, x in ((r0, x0), (r1, x1))]); q = []
            for j in (i, i + 1): t_ = tn[j] if smooth else pr_[i + 1] - pr_[i]; m = np.hypot(*t_); q.append(np.stack([0 * a_ - t_[0] / m, t_[1] / m * ca, t_[1] / m * sa], -1))
            q = np.concatenate(q); j = np.arange(64); t = np.concatenate([np.stack([j, j + 1, j + 66], -1), np.stack([j, j + 66, j + 65], -1)]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * q[t].sum(1)).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('wheel', P, q, t, mat)
    lathe(prof, 'rubber')
    for x in (-.045, -.015, .015, .045): lathe([(R0 + .0006, x - .0035), (R0 + .0006, x + .0035)], 'gap', False)
    lathe([(.264, .106), (.270, .108), (.274, .104)], 'dark'); lathe([(.262, .104), (.252, .092), (.246, .03), (.236, -.02), (.238, -.09)][::-1], 'dark'); lathe([(.168, .030), (.168, .010), (.07, .010)], 'disc', False); lathe([(.07, .030), (.168, .030)][::-1], 'disc', False)
    rot = lambda P, g: [(x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)) for x, y in P]; px = lambda P: [(x * k, -y * k) for x, y in P]   # image → plan (droite, haut)
    face = shapely.Point(0, 0).buffer(.262, 48); hole = Polygon(px([(-97, -304), (92, -304), (-3, -183)])).buffer(-.002).buffer(.002); PL = Polygon(px([(-74, 152), (90, 92), (98, 262), (15, 327), (-74, 268)])); SIL = Polygon(px([(-108, -300), (100, -300), (130, -345), (0, -380), (-130, -345)])); cw = Polygon(px([(-8, 135), (45, 128), (52, 160), (2, 185)]))
    for i in range(5): h_ = shapely.affinity.rotate(hole, 72 * i, origin=(0, 0)); face = face.difference(h_)
    dish = lambda v: .088 + .016 * np.clip((np.hypot(v[:, 0], v[:, 1]) - .05) / .2, 0, 1)
    def ext(g, x1, x0, mat, side=None, bev=0):
        for q in (g.geoms if hasattr(g, 'geoms') else [g]):
            if q.geom_type != 'Polygon' or q.area < 1e-6: continue
            q = shapely.segmentize(q, .03); v, t = tri(q); P = np.c_[dish(v) + x1, v[:, 0], v[:, 1]]; n = np.tile([1., 0, 0], (len(v), 1)); fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])[:, 0]; t[fn < 0] = t[fn < 0][:, ::-1]; emit('wheel', P, n, t, mat)
            for rg in [q.exterior, *q.interiors]:
                w = np.asarray(rg.coords); a0, b0 = w[:-1], w[1:]; d_ = b0 - a0; l = np.hypot(*d_.T); m = l > 1e-6; a0, b0, d_, l = a0[m], b0[m], d_[m], l[m]; n2 = np.stack([d_[:, 1], -d_[:, 0]], -1) / l[:, None]; mid = shapely.points((a0 + b0) / 2 + n2 * 1e-4); n2[shapely.contains(q, mid)] *= -1; A, B = np.c_[dish(a0) + x1, a0], np.c_[dish(b0) + x1, b0]; A0, B0 = np.c_[dish(a0) + x0, a0], np.c_[dish(b0) + x0, b0]; P = np.stack([A, B, B0, A0], 1).reshape(-1, 3); Nq = np.repeat(np.c_[0 * l, n2], 4, 0); j = np.arange(len(l))[:, None] * 4; t = np.concatenate([j + [0, 1, 2], j + [0, 2, 3]]); fn = (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * Nq[t[:, 0]]).sum(1); t[fn < 0] = t[fn < 0][:, ::-1]; emit('wheel', P, Nq, t, side or mat)
    pls = [shapely.affinity.rotate(PL, 72 * i, origin=(0, 0)) for i in range(5)]; cws = [shapely.affinity.rotate(cw, 72 * i, origin=(0, 0)) for i in range(5)]; U = shapely.unary_union
    ext(face.difference(U(cws)), 0, -.045, 'dark'); ext(U([p.difference(c) for p, c in zip(pls, cws)]).buffer(-.002), .006, 0, 'gloss')
    red = U([p.buffer(-.001).difference(p.buffer(-.0055)).intersection(shapely.affinity.rotate(Polygon(px([(-140, 262), (160, 256), (160, 420), (-140, 420)])), 72 * i, origin=(0, 0))) for i, p in enumerate(pls)]); ext(red, .0072, 0, 'blade')
    sil = U([shapely.affinity.rotate(SIL, 72 * i, origin=(0, 0)) for i in range(5)]).intersection(shapely.Point(0, 0).buffer(.268, 48).difference(shapely.Point(0, 0).buffer(.238, 48))); ext(sil, .003, -.02, 'alu')
    ext(shapely.Point(0, 0).buffer(.030, 12), .012, 0, 'gloss'); ext(shapely.Point(0, 0).buffer(.031, 12).difference(shapely.Point(0, 0).buffer(.0285, 12)), .0125, 0, 'blade'); ext(U([shapely.Point(.056 * math.cos(q), .056 * math.sin(q)).buffer(.0125, 5) for q in np.radians(np.arange(5) * 72 + 18)]), .004, -.01, 'gap')
    G = Geo(); [G.box([.02, .15 * math.cos(q), .15 * math.sin(q)], [.032, 0, 0], np.array([0, math.cos(q), math.sin(q)]) * .036, np.array([0, -math.sin(q), math.cos(q)]) * .075, L['paint'], M['caliper'][0], .35) for q in (.0,)]; m = G.merged(); globals()['CAL'] = m
wheel()
R = {}
for k_, q in OUT.items():
    if q: P, N, C = (np.concatenate([e_[i] for e_ in q]) for i in range(3)); P = P.copy(); (k_ in ('body', 'glass')) and P.__setitem__((slice(None), 1), P[:, 1] - 1.303); R[k_ + '_P'], R[k_ + '_N'], R[k_ + '_C'] = P.astype('f4'), N.astype('f4'), C.astype('f4'); print(k_, len(P) // 3, 'triangles', P.min(0).round(3), P.max(0).round(3), flush=True)
np.savez(D + 'aceman.npz' if isinstance(D, str) else '/data/city/aceman.npz', **R)
