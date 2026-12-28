"""Ouvrages du trajet Stade – aéroport : Pont Rouge, ponts de la route d'Esch et de la rue Merkels, A1 au-dessus de la N1."""
import numpy as np, math, shapely
from shapely.geometry import Polygon, LineString, Point, box
from scipy.ndimage import gaussian_filter1d, map_coordinates
from common import *
RED, CONC, STEEL = srgb('#a3291f'), srgb('#a9a69e'), srgb('#7e8488')
def build(E):
    Span, extrude, strip, rail, sills, G, K, COL, LAMP, hf, gr, W = (E[k] for k in 'Span extrude strip rail sills G K COL LAMP hf gr W'.split()); decks, T0 = [], []; P = {i: (np.array(p), t) for i, p, t, r in W}; ROAD = gr['Road']
    def guard(B, z, y, sg, tint, h=1.15, step=2.0):
        """Garde-corps métallique : lisses et montants."""
        for a, b in ((h - .06, h), (h * .5, h * .5 + .04), (.12, .16)):
            for q in ([(y - .03, b), (y + .03, b)], [(y + .03, a), (y + .03, b)], [(y - .03, b), (y - .03, a)]): rail(B, 0, B.L, z, q, L['metal'], tint, 6.0)
        for s in np.arange(.5, B.L, step): G.box(B(s, y, float(z(np.array(s))) - .3), B.n(.03, 0), B.n(0, .04), [0, 0, h + .3], L['metal'], tint, .6)
    if S_ == 'stade':                                                                    # Stade de Luxembourg : résille de losanges métalliques devant la façade (dessin approché)
        ft = pickle.load(open(D + 'foot.pkl', 'rb')); q = min(ft, key=lambda g: g.distance(Point(76110, 71385))).simplify(1.); q = shapely.geometry.polygon.orient(q, 1.); c = np.asarray(q.exterior.coords); M = np.load(D + 'mns.npy').astype('f8') - OZ; ins = q.buffer(-3).exterior; top = float(np.median([map_coordinates(M, [[(N1 - p[1]) * 2 - .5], [(p[0] - E0) * 2 - .5]], order=1)[0] for p in np.asarray(shapely.segmentize(ins, 4.).coords)])) - .2
        for a, b in zip(c[:-1], c[1:]):
            l_ = np.hypot(*(b - a)); u = (b - a) / l_; n = np.array([u[1], -u[0]]); k = max(1, round(l_ / 5.2)); w = l_ / k; lo = max(float(hf(*(a + u * s + n * 2))) for s in np.linspace(0, l_, 9)) + 4.2; m = max(1, round((top - lo) / 6.4)); h = (top - lo) / m
            for i in range(k):
                for j in range(m):
                    for sg in (1, -1):
                        for x0, z0_, dx in ((i * w + w / 2, lo + j * h, sg * w / 2), (i * w + w / 2 + sg * w / 2, lo + j * h + h / 2, -sg * w / 2)): p = a + u * x0 + n * .55 - (OX, OY); G.box([*p, z0_], np.array([*u, 0]) * .17, np.array([*n, 0]) * .12, [*(u * dx), h / 2], L['metal'], srgb('#d9cfb6'), .5)
            for z_ in (lo, top): p = (a + b) / 2 + n * .55 - (OX, OY); G.box([*p, z_ - .2], np.array([*u, 0]) * (l_ / 2 + .6), np.array([*n, 0]) * .16, [0, 0, .4], L['metal'], srgb('#d9cfb6'), .8)
        print('résille du stade : sommet', round(top + OZ, 1))
    for a, b, d in gr['spans']:
        B = Span(a, b); Ln = B.L; z0, z1 = d['z0'] - OZ, d['z1'] - OZ; z = lambda s, z0=z0, z1=z1, Ln=Ln: z0 + (z1 - z0) * np.asarray(s, 'f8') / Ln; h, kl, kr = d['half'], d['kl'], d['kr']; red = d['k'] == 'rouge'; tr = red and (6.0, 9.2)     # voie du tram, côté sud
        strip(B, 0, Ln, kr, -kl, z, L['asphalt'], srgb('#5d5d5f'))
        for sg, k in ((-1, kl), (1, kr)):
            lo, hi = sorted((sg * k, sg * h)); strip(B, 0, Ln, hi, lo, z, L['sidewalk'], srgb('#a49a8b'), dz=.12); rail(B, 0, Ln, z, [(sg * k, -.02), (sg * k, .12)][::sg], L['granite'], srgb('#b5ada0')); guard(B, z, sg * (h - .12), sg, RED if red else STEEL)
            rail(B, 0, Ln, z, [(sg * h, -.7), (sg * h, .12)][::-sg], L['metal' if red else 'concrete'], RED if red else CONC); COL.append([*B(0, sg * h, 0)[:2], *B(Ln, sg * h, 0)[:2]])
            for s in np.arange(9, Ln - 4, 26): LAMP.append([*B(s, sg * (h - .4), float(z(np.array(s))) + .12), *(B.n(0, -sg)[:2])])
        S = np.linspace(0, Ln, max(2, int(Ln / 6)))
        for s0, s1 in zip(S[:-1], S[1:]): G.quad(B(s0, -h, float(z(s0)) - .7), B(s1, -h, float(z(s1)) - .7), B(s1, h, float(z(s1)) - .7), B(s0, h, float(z(s0)) - .7), L['metal' if red else 'concrete'], (RED if red else CONC) * .8, n=[0, 0, -1])
        gz = lambda s, y=0.: float(hf(*(B(s, y, 0)[:2] + (OX, OY))))
        if red:                                                                       # portique d'acier : deux caissons et béquilles inclinées, portée de 234 m
            c = Ln / 2; f0, f1, t0, t1 = c - 117, c + 117, c - 72, c + 72; zt = lambda s: float(z(s)) - .7
            def depth(s): q = min(abs(s - t0), abs(s - t1)); return 3.6 + 2.6 * max(0, 1 - q / 42) ** 2
            q = np.linspace(-1, Ln + 1, 90); beam = Polygon(np.r_[[(s, zt(s)) for s in q], [(s, zt(s) - depth(s)) for s in q[::-1]]])
            for y0, y1 in ((-9.4, -4.4), (4.4, 9.4)):
                extrude(B, beam, y0, y1, L['metal'], RED, L['metal'], grid=6.0)
                for f, t, sg in ((f0, t0, 1), (f1, t1, -1)):
                    g = min(gz(f, y0), gz(f, y1)) - 1.0; zb = zt(t) - depth(t) + .3; extrude(B, Polygon([(f - 1.6 * sg, g), (f + 1.6 * sg, g), (t + 3.4 * sg, zb), (t - 3.4 * sg, zb)]).buffer(0), y0 + .5, y1 - .5, L['metal'], RED, L['metal'], grid=6.0)
                for f in (f0, f1): g = min(gz(f, y0), gz(f, y1)); G.box(B(f, (y0 + y1) / 2, g - 4), B.n(5.0, 0), B.n(0, 3.4), [0, 0, 5.6], L['concrete'], CONC)
            for s in np.arange(6, Ln - 4, 12): G.box(B(s, 0, zt(s) - 1.6), B.n(.25, 0), B.n(0, 13.0), [0, 0, 1.6], L['metal'], RED * .9)
            T0 += [(B, 0, Ln, y, z) for y in tr]; strip(B, 0, Ln, 11.0, 4.4, z, L['granite'], srgb('#a39c90'), dz=.004)
            lines = [(-5.9, True), (-2.4, True), (.9, True), (4.3, False)]
        else:                                                                         # poutres, culées pleines et piles hors des voies
            q = np.linspace(-1, Ln + 1, 24); beam = Polygon(np.r_[[(s, float(z(s)) - .7) for s in q], [(s, float(z(s)) - 1.5) for s in q[::-1]]])
            for y in np.arange(-h + 1, h - .5, 2.6): extrude(B, beam, y - .3, y + .3, L['concrete'], CONC * .95)
            for s in np.arange(18, Ln - 10, 22):
                e = B(s, 0, 0)[:2] + (OX, OY); g = gz(s) - .6
                if float(z(s)) - g < 3: continue
                for y in (-h * .55, 0, h * .55): G.lathe(B(s, y, g), [(.5, 0), (.5, float(z(s)) - 1.9 - g)], L['concrete'], CONC, 14); COL.append([*B(s - .5, y, 0)[:2], *B(s + .5, y, 0)[:2]]) if False else None
                G.box(B(s, 0, float(z(s)) - 2.0), B.n(.6, 0), B.n(0, h - .6), [0, 0, .55], L['concrete'], CONC)
            lines = [(-kl / 3, True), (kl / 3, True)]
        for s0, sg in ((0., 1), (Ln, -1)):                                             # murs de culée sous les deux bouts
            for y0 in np.arange(-h, h - .01, h / 4):
                g = min(gz(s0 + sg * 6, y0), gz(s0 + sg * 3, y0 + h / 4), gz(s0 + sg * 6, y0 + h / 4)) - 1; G.box(B(s0 - sg * .3, y0 + h / 8, g), B.n(.9, 0), B.n(0, h / 8), [0, 0, max(.5, float(z(s0)) - .72 - g)], L['concrete'], CONC)
        for y, dash in lines:
            for s in (np.arange(1, Ln - 3, 6.) if dash else np.arange(0, Ln - 3, 3.)): q = np.array([s, s + 3, s + 3, s]); K.add(B(q, np.array([y, y, y + .14, y + .14]), z(q) + .012), [0, 0, 1], [(0, 0), (3, 0), (3, .14), (0, .14)], L['paint'], srgb('#d6d4cd'), [0, 2, 1, 0, 3, 2])
        sills(B, z, [(-kl, kr, 'asphalt', '#5d5d5f', 0), (kr, h, 'sidewalk', '#a49a8b', .12), (-h, -kl, 'sidewalk', '#a49a8b', .12)])
        decks.append(dict(a=[*map(float, B.a)], u=[*map(float, B.u)], L=float(Ln), z0=z0, z1=z1, crown=0, half=h, kerb=max(kl, kr), kl=kl, kr=kr)); print('pont', d['k'], round(Ln, 1), 'm')
    # viaducs autoroutiers : tablier de décor à l'altitude relevée, piles hors des chaussées
    mns = np.load(D + 'mns.npy').astype('f8') - OZ
    for i in OVER:
        if i not in P: continue
        l = LineString(P[i][0]); near = l.intersection(ZP.buffer(60))
        if near.is_empty: continue
        n = max(3, int(l.length / 4)); s = np.linspace(0, l.length, n); c = np.array([l.interpolate(x).coords[0] for x in s]); z = map_coordinates(mns, [(N1 - c[:, 1]) * 2 - .5, (c[:, 0] - E0) * 2 - .5], order=1, mode='nearest'); q = np.polyfit(s, z, 2); z = np.polyval(q, s); d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; m = np.stack([d[:, 1], -d[:, 0]], -1); hw = 5.9; c = c - (OX, OY); j = np.arange(n - 1); T = np.stack([j, j + n, j + n + 1, j, j + n + 1, j + 1], -1)
        def band(ya, za, yb, zb, nn, la, ti): A_, B_ = np.c_[c + m * ya, z + za], np.c_[c + m * yb, z + zb]; w = math.hypot(yb - ya, zb - za); G.add(np.r_[A_, B_], nn, np.r_[np.c_[s, 0 * s], np.c_[s, 0 * s + w]], la, ti, T)
        side = lambda k: np.tile(np.c_[m * k, 0 * s], (2, 1))
        band(-hw, 0, hw, 0, [0, 0, 1], L['asphalt'], srgb('#5d5d5f')); band(-hw - .3, -.6, hw + .3, -.6, [0, 0, -1], L['concrete'], CONC * .85); band(-3, -2.2, 3, -2.2, [0, 0, -1], L['concrete'], CONC * .85)
        for k in (-1, 1): band(k * (hw + .3), -.6, k * (hw + .3), .95, side(k), L['concrete'], CONC); band(k * hw, 0, k * hw, .95, side(-k), L['concrete'], CONC); band(k * hw, .95, k * (hw + .3), .95, [0, 0, 1], L['concrete'], CONC); band(k * 3, -2.2, k * 3, -.6, side(k), L['concrete'], CONC * .95)
        for x in np.arange(16, l.length - 8, 26):
            p = np.array(l.interpolate(x).coords[0]); g = float(hf(*p)); zt = float(np.polyval(q, x)) - 2.2
            if zt - g < 3 or not ZP.buffer(20).contains(Point(p)) or ROAD.distance(Point(p)) < 2.2: continue
            G.lathe([p[0] - OX, p[1] - OY, g - 1], [(.95, 0), (.95, zt - g + 1)], L['concrete'], CONC, 18); COL.append([p[0] - OX - .9, p[1] - OY, p[0] - OX + .9, p[1] - OY]); COL.append([p[0] - OX, p[1] - OY - .9, p[0] - OX, p[1] - OY + .9])
    return decks, T0
