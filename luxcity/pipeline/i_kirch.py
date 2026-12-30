"""Kirchberg : Parlement européen (KAD), Philharmonie, Porte de l'Europe, tours de la Cour de justice."""
from ico import *
GRIS, GRC, ORANGE, VERT, JAUNE = srgb('#83888c'), srgb('#a9adb0'), srgb('#d4591c'), srgb('#7fa52e'), srgb('#c2b021')
def noyau(G, w, tint=NOIR): G.noir(); G.mur(*w[:3], w[3], L['plaster'], tint, rough=.6)
def seg(w): O, u, n, pg = w; a, z0, b, z1 = pg.bounds; return O + u * a, O + u * b, b - a, z0, z1
def drapeau(G, o, d, cols, sens, H=9.):
    """Mât blanc et drapeau : bandes verticales ou horizontales."""
    G.noir(); G.tube(o, o + [0, 0, H], .055, L['plaster'], BLANC, 6, r1=.035); d = np.array([*d, 0.]); m = len(cols); W_, h = 1.9, 1.25; f = lambda s, z: o + d * (.06 + s) + np.array([-d[1], d[0], 0]) * .13 * math.sin(s * 3.6) + [0, 0, H - .15 - h + z - s * .1]
    for i, c in enumerate(cols):
        for k in range(5):
            s0, s1 = W_ * k / 5, W_ * (k + 1) / 5
            if sens == 'v':
                if not i <= (k + .5) / 5 * m < i + 1 and m > 1: continue
                a, b = 0, h
            else: a, b = h * (1 - (i + 1) / m), h * (1 - i / m)
            G.lum(.12); G.two(f(s0, a), f(s1, a), f(s1, b), f(s0, b), L['plaster'], srgb(c), None, .9)
    G.noir()
DRAP = [(('#2a3f8f',), 'v'), (('#1a1a1a', '#e8c21a', '#c1272d'), 'v'), (('#f2f2f0', '#1f8a55', '#c1272d'), 'h'), (('#d2232a', '#f2f2f0', '#2a5caa'), 'h'), (('#141414', '#c1272d', '#e8b81a'), 'h'), (('#2b6fb3', '#1a1a1a', '#f2f2f0'), 'h'), (('#1c8a4b', '#f2f2f0', '#e8842a'), 'v'), (('#25408f', '#f2f2f0', '#d2232a'), 'v'), (('#1c8a4b', '#f2f2f0', '#c1272d'), 'v'), (('#c1272d', '#f2f2f0', '#1c7a45'), 'h'), (('#c1272d', '#f2f2f0', '#c1272d'), 'h'), (('#f2f2f0', '#c1272d'), 'h'), (('#25408f', '#e8c21a', '#c1272d'), 'v'), (('#d2232a', '#f2f2f0', '#74b4de'), 'h'), (('#c1272d', '#e8b81a', '#c1272d'), 'h'), (('#e8b81a', '#1c7a45', '#c1272d'), 'h'), (('#8d1f2d', '#f2f2f0', '#8d1f2d'), 'h')]

def parlement(G, hf, geom, foot, **k):
    """Bâtiment Konrad Adenauer (Heinle Wischer, KAAN, 2020-2024) : grand toit blanc filant sur colonnes fines, façades grises, panneaux orange et verts, tour de verre à trame blanche."""
    F = Rep((78475., 76217.), (78671., 76297.)); r = np.random.default_rng(5); g0 = lambda p: float(hf(*(np.asarray(p)[:2] + (OX, OY)))); GAP = (86., 151.)                        # partie ouverte sous le grand toit : place du Parlement
    for gi, ge in enumerate(geom):
        V = volume(ge); toits(G, V, srgb('#b9bcbd'), 'plaster', pente=('plaster', srgb('#dfe1e2')), rough=.7)
        for w in murs(V, hf):
            O, u, n, pg = w; A, B, l, z0, z1 = seg(w); st = F.st(np.array([A, B]) + (OX, OY)); dehors = n @ F.v < -.95 and abs(st[:, 1]).max() < 3; arr = n @ F.v > .95 and 9 < st[:, 1].mean() < 17 and z1 < 70 and st[:, 0].min() > -5; p = P3(O, u, n); a0 = pg.bounds[0]; tour = z1 > 90
            if (dehors or arr) and not tour:                                                    # le mur s'arrête au bord de la place : dessous, seulement le toit et ses colonnes
                s_ = lambda s: F.st((O + u * s + (OX, OY))[None])[0, 0]; k_ = 1 if u @ F.u > 0 else -1; x = lambda q: a0 + (q - s_(a0)) * k_; g_ = sorted((x(GAP[0]), x(GAP[1]))); pg = pg.difference(box(g_[0], -50, g_[1], 61.2)); 
            for q in shapely.get_parts(pg):
                if q.geom_type != 'Polygon' or q.area < .5: continue
                w_ = (O, u, n, q); a, b0, b, b1 = q.bounds; l = b - a; h = b1 - b0; lo = sol(hf, w_)
                if tour and l > 6 or (tour and b1 > 97):                                       # tour : trame blanche fine, couronne vitrée
                    noyau(G, w_, srgb('#2b343b')); zb = max(66., b0) if b0 < 60 else b0; fl = 3.62
                    if b0 < 60: low = q.intersection(box(a - 1, -50, b + 1, 66)); [G.mur(O, u, n, s, L['plaster'], GRIS, .03, .7) for s in shapely.get_parts(low) if s.geom_type == 'Polygon']; vitrage(G, (O, u, n, low), lo + 5, 64, 3.9, 2.7, 2.5, .8, trim='#6d7276', frame='#3a3f43'); vitrage(G, (O, u, n, low), lo + .1, lo + 4.6, 4.5, 2.7, None, trim='#3a3f43')
                    hi = q.intersection(box(a - 1, zb, b + 1, 200)); top = 94.6
                    if hi.is_empty: continue
                    vitrage(G, (O, u, n, hi), zb, min(top, b1), fl, 1.5, fl - .5, .25, trim='#dfe3e5', frame='#c8cdd0'); G.noir(); m = max(1, round((min(top, b1) - zb) / fl)); f_ = (min(top, b1) - zb) / m; G.lum(.2, .21, .22); bandes(G, (O, u, n, hi), [zb + i * f_ - .3 for i in range(m + 1)], .85, .5, 'plaster', BLANC); lames(G, (O, u, n, hi), 1.5, .2, .42, 'plaster', BLANC, zb, min(top, b1), phase=0); G.noir()
                    if b1 > top: vitrage(G, (O, u, n, hi), top + .5, b1 - .1, 8, 1.5, None, trim='#c8cdd0', frame='#dfe3e5', lit=.12); G.lum(.35, .4, .45); bandes(G, (O, u, n, hi), [b1 - .35], .4, .4, 'plaster', BLANC); G.noir()
                    continue
                noyau(G, w_, GRIS * .8 if h > 6 else GRC)
                if h < 3.2 or l < 2: continue
                gz = max(lo, b0); fl = 4.05; n_ = max(1, int((b1 - 1.4 - gz - 4.6) / fl)); bas = b1 - 1.5 - n_ * fl
                if dehors:                                                                    # façade avenue : travées grises, fenêtres étroites par paires, pignon orange
                    so = F.st(np.array([O + u * a, O + u * b]) + (OX, OY))[:, 0].min()
                    for j in range(n_ + 1):
                        z = bas + (j - 1) * fl if j else gz + .15; hh = fl if j else bas - gz - .2; m = round(l / 2.7); d = l / m
                        for i in range(m):
                            s = a + (i + .5) * d; q_ = i * d
                            if so < 1 and q_ < 19:                                           # cage orange, pan de verre, montant orange
                                if q_ < 8 or 15.6 < q_: G.lum(.32, .1, .02); G.box(p(s, .12, z), [*(u * (d / 2 - .02)), 0], [*(n * .12), 0], [0, 0, hh - .06], L['plaster'], ORANGE, .6, 'k'); G.noir()
                                else: G.fen(p(s, .2, z), n, d - .08, hh - .1, 3, '#1f3440', '#2a3338')
                            elif j == 0: G.fen(p(s, .18, z), n, d - .1, hh - .1, 3, '#33383c', '#26292d')
                            else: G.box(p(s, .06, z), [*(u * (d / 2 - .03)), 0], [*(n * .06), 0], [0, 0, hh - .05], L['plaster'], GRIS * r.uniform(.92, 1.1), .6, 'k'); [G.fen(p(s + e, .2, z + .75), n, .82, 2.55, 3, '#4d5357', '#2a2d30') for e in (-.62, .5)]
                        j and bandes(G, (O, u, n, box(a, 0, b, 200)), [z - .1], .16, .24, 'plaster', GRC * 1.15)
                    continue
                m = max(1, round(l / 2.7)); d = l / m; pv = set()                               # autres façades : bandeaux blancs, allèges, grands panneaux colorés
                if l > 16 and h > 9: i0 = int(r.integers(1, max(2, m - 4))); pv = set(range(i0, i0 + 3 + int(l > 40)))
                c = [VERT, JAUNE, VERT * [.6, 1.2, .4], VERT][int(r.integers(4))] if gi or l < 60 else ORANGE
                for j in range(n_ + 1):
                    z = bas + (j - 1) * fl if j else gz + .15; hh = fl if j else bas - gz - .2
                    if hh < 1.2: continue
                    for i in range(m):
                        s = a + (i + .5) * d
                        if not q.buffer(.1).contains(box(s - .3, z + .3, s + .3, z + hh - .4)): continue
                        if i in pv: G.lum(*(c * .22)); G.box(p(s, .1, z), [*(u * (d / 2 - .02)), 0], [*(n * .1), 0], [0, 0, hh - .3], L['plaster'], c, .55, 'k'); G.noir()
                        else: G.fen(p(s, .18, z + (.05 if j == 0 else .75)), n, d - .1, hh - (.35 if j == 0 else 1.25), 3, '#c9cdcf', '#3a3f43')
                    if j: bandes(G, (O, u, n, q), [z - .28], .5, .95, 'plaster', BLANC)
                bandes(G, (O, u, n, q), [b1 - .5], .5, 1.1, 'plaster', BLANC)
    # grand toit de l'avenue : lame blanche débordante sur colonnes élancées
    G.lum(.55, .55, .52); prof = [(-4.6, 65.05), (-4.4, 64.8), (0, 63.4), (12.2, 63.4), (12.2, 65.9), (0, 65.9), (-4.4, 65.3)]
    for s0, s1 in [(x, min(x + 6, 157)) for x in np.arange(-5, 157, 6)]:
        for (t0, a), (t1, b) in zip(prof, prof[1:] + prof[:1]): G.quad(F(s0, t1, b), F(s1, t1, b), F(s1, t0, a), F(s0, t0, a), L['plaster'], BLANC, None, .5)
        G.lum(.12); [G.box(F(s0, -2.4, 63.9), F.d(.04, 0), F.d(0, 2.1), [0, 0, .12], L['plaster'], GRC)]; G.lum(.55, .55, .52)
    for s in (-5, 157): G.poly(Polygon(prof), lambda v, s=s: np.stack([F(s, t, z) for t, z in v]), F.d(-1 if s < 0 else 1, 0), lambda v: v, L['plaster'], BLANC, .5)
    for s in np.arange(GAP[0] + 1.5, GAP[1] + 3, 7.2):
        for t in (-2.6, 9.5): z = g0(F(s, t, 0)); G.lum(.3); G.tube(F(s, t, z - .3), F(s, t, 64.2), .26, L['plaster'], BLANC, 12)
    G.noir()
    # place du Parlement : dalles claires, mâts et drapeaux, enseigne
    for i in range(28): s = GAP[0] + 4 + (i % 14) * 4.2; t = 17 + (i // 14) * 6; o = F(s, t, 0); o[2] = g0(o); drapeau(G, o, F.u, *DRAP[(i * 5 + i // 14) % len(DRAP)])
    G.lum(1.6, 1.6, 1.5)
    G.lettres('PARLEMENT EUROPÉEN', F(54, -.36, 59.7), F.d(1, 0), [0, 0, 1], 1.5, L['plaster'], BLANC, .1); G.noir()
    vide = box(GAP[0] - 2, -8, GAP[1] + 2, 16); vide = Polygon([F(x, y, 0)[:2] + (OX, OY) for x, y in vide.exterior.coords])
    for f_ in foot: G.coeur(f_.difference(vide), 30, 45, 4.)

OR_ = srgb('#d9b05c')
def cour(G, hf, geom, foot, **k):
    """Tours de la Cour de justice (D. Perrault, 2008 et 2019) : prismes en maille métallique dorée, fentes sombres décalées ; la troisième tour est doublée d'une lame noire plus haute."""
    V = volume(geom[0]); r = np.random.default_rng(8); toits(G, V, srgb('#5a5148'), 'plaster', rough=.8)
    for w in murs(V, hf):
        O, u, n, pg = w; A, B, l, z0, z1 = seg(w); a, _, b, _ = pg.bounds; p = P3(O, u, n)
        if z1 < 60:                                                                            # socle : lames bronze et vitrages
            noyau(G, w, srgb('#3a2f22')); lo = sol(hf, w)
            if z1 - lo > 4: vitrage(G, w, lo + .2, z1 - .8, 4.8, 3.0, None, trim='#3d3122', frame='#2d251b'); lames(G, w, 1.5, .14, .35, 'plaster', OR_ * .5)
            continue
        noire = z1 > 135; T = srgb('#24262a') if noire else OR_; lo = max(sol(hf, w), z0); G.noir(); low = pg.intersection(box(a - 1, -50, b + 1, 200))
        noyau(G, w, srgb('#1b1a19') if noire else srgb('#3b2b14'))
        if l < 2.5 and z1 - z0 > 20 or z1 - z0 < 6: G.mur(O, u, n, pg, L['metal'], T, .04, .35); continue
        fl = 3.55; z_ = max(lo, z0); top = z1 - (.2 if noire else 4.2); m = max(1, round((top - z_) / fl)); f = (top - z_) / m; nb = max(2, round(l / 1.2)); d = l / nb
        for j in range(m):                                                                     # chaque étage : panneaux de maille, fentes vitrées décalées d'un étage à l'autre
            z = z_ + j * f; i = 0
            while i < nb:
                fente = (not noire) and 1 < i < nb - 2 and ((i + (j % 2) * 2 + (j // 3)) % 4 == 0) and j > 0; s = a + (i + .5) * d
                if not pg.buffer(.2).contains(shapely.Point(s, z + f / 2)): i += 1; continue
                if fente: G.fen(p(s, .1, z + .12), n, d * .72, f - .3, 3, '#4a3a20', '#1d1a16')
                else:
                    c = T * r.uniform(.82, 1.2); G.lum(*(np.array([.22, .13, .035]) * (r.uniform(.6, 1.2) if not noire else .1))); e = d / 2 - (.02 if not fente else 0); G.quad(p(s - e, .16, z), p(s + e, .16, z), p(s + e, .16, z + f - .1), p(s - e, .16, z + f - .1), L['plaster'], c, None, .38)
                    if i % 2 == 0: G.box(p(s - e, .2, z), [*(u * .035), 0], [*(n * .06), 0], [0, 0, f - .1], L['plaster'], c * .7, .5, 'kb')
                i += 1
            G.noir(); G.box(p((a + b) / 2, .12, z + f - .1), [*(u * l / 2), 0], [*(n * .1), 0], [0, 0, .1], L['plaster'], T * .45, .6, 'k')
        if not noire: G.lum(.4, .27, .1); G.box(p((a + b) / 2, .1, top), [*(u * (l / 2 + .1)), 0], [*(n * .12), 0], [0, 0, z1 - top + .4], L['metal'], OR_ * .85, .4, 'k'); G.noir(); lames(G, w, .6, .06, .3, 'plaster', OR_ * .5, top, z1)
    tours = [q for q in shapely.get_parts(shapely.union_all([Polygon(f[0][t][:, :2]).buffer(.05) for f in V if f[1][2] > .9 and f[0][:, 2].mean() > 100 for t in f[2]]))]
    [G.coeur(q, 24, q_, 1.2) for q in tours for q_ in (126,)]

def porte(G, hf, geom, foot, **k):
    """Porte de l'Europe (R. Bofill, 2004) : deux tours jumelles de 19 étages, bandes de verre gris-vert entre fins bandeaux argent."""
    for ge in geom:
        V = volume(ge); toits(G, V, srgb('#8d9596'), 'plaster', rough=.8); VG = '#8fa3a0'
        for w in murs(V, hf):
            O, u, n, pg = w; A, B, l, z0, z1 = seg(w); a, _, b, _ = pg.bounds; p = P3(O, u, n); lo = max(sol(hf, w), z0); G.noir()
            if z1 < 90 or z1 - z0 < 5:
                noyau(G, w, srgb('#59645f')); z1 - lo > 3 and vitrage(G, w, lo + .15, z1 - .3, 4.0, 2.4, 3.3, .3, trim='#aab4b2', frame='#4a5552'); z1 - lo > 3 and bandes(G, w, np.arange(z1 - .5, lo + 2, -4.0), .4, .35, 'plaster', GRC); continue
            noyau(G, w, srgb('#53605c')); base = lo + 7.2; m = 19; f = (z1 - .8 - base) / m
            vitrage(G, w, lo + .1, base - .5, 3.3, 2.2, None, trim='#6f8480', frame='#3f4b48')
            for s in np.linspace(a + .5, b - .5, max(2, round(l / 5.5) + 1)): G.lum(.4); G.tube(p(s, .7, lo - .3), p(s, .7, base), .42, L['plaster'], BLANC * .9, 12)
            G.noir()
            for j in range(m):
                z = base + j * f; vitrage(G, (O, u, n, pg), z + 1.05, z + f - .05, f - 1.1, 1.1, None, trim=VG, frame='#7f918e', out=.18)
                G.box(p((a + b) / 2, .28, z), [*(u * (l / 2 + .45)), 0], [*(n * .3), 0], [0, 0, .35], L['plaster'], srgb('#d3dad9'), .5, 'k'); G.quad(p(a, .2, z + .3), p(b, .2, z + .3), p(b, .2, z + 1.08), p(a, .2, z + 1.08), L['plaster'], srgb('#9fb3ae'), None, .3)
            G.box(p((a + b) / 2, .28, z1 - .8), [*(u * (l / 2 + .45)), 0], [*(n * .3), 0], [0, 0, 1.5], L['plaster'], srgb('#c3cbca'), .5)
        for q in shapely.get_parts(shapely.union_all([Polygon(f[0][t][:, :2]).buffer(.05) for f in V if f[1][2] > .9 and f[0][:, 2].mean() > 100 for t in f[2]])): G.coeur(q, 34, 102, 1.4)

def philharmonie(G, hf, geom, foot, **k):
    """Philharmonie (Ch. de Portzamparc, 2005) : amande blanche, 823 colonnes d'acier en trois ou quatre rangs, grand anneau de toit, deux coques en feuille."""
    V = volume(geom[0]); r = np.random.default_rng(4); W_ = srgb('#f7f8f8'); cap = shapely.union_all([Polygon(f[0][t][:, :2]).buffer(.03) for f in V if f[1][2] > .3 and f[0][:, 2].mean() > 50 for t in f[2]]).buffer(-.02); cap = max(shapely.get_parts(cap), key=lambda q: q.area); cap = shapely.orient_polygons(Polygon(cap.exterior))
    cap = shapely.orient_polygons(cap.buffer(-15).buffer(14.6, quad_segs=24).simplify(.05)); z0 = float(np.median([hf(x + OX, y + OY) for x, y in np.asarray(cap.exterior.segmentize(6).coords)[:, :2]])); c0 = np.array(cap.centroid.coords[0])
    def anneau(pg, m=220): q = shapely.orient_polygons(pg).exterior; return np.array([q.interpolate(i / m, normalized=True).coords[0] for i in range(m)])
    haut = lambda P: 56.2 + 1.6 * np.clip((P - c0) @ np.array([.42, .91]) / 45, -1, 1)               # le toit monte vers l'entrée
    # toit : anneau épais débordant, plateau central
    m = 220; ax = shapely.affinity.scale; R0 = anneau(cap, m); nrm = lambda P: np.c_[np.roll(P[:, 1], -1) - np.roll(P[:, 1], 1), np.roll(P[:, 0], 1) - np.roll(P[:, 0], -1)] / np.maximum(1e-6, np.hypot(np.roll(P[:, 1], -1) - np.roll(P[:, 1], 1), np.roll(P[:, 0], 1) - np.roll(P[:, 0], -1)))[:, None]; N0 = nrm(R0); rg = [(-9.5, -1.6), (-1.2, -1.5), (1.1, -.55), (1.7, .35), (1.3, 1.15), (0, 1.6), (-4, 2.0), (-12, 2.3)]; H = haut(R0)
    for (d0, a), (d1, b) in zip(rg[:-1], rg[1:]):
        P, Q = np.c_[R0 + N0 * d0, H + a], np.c_[R0 + N0 * d1, H + b]; P1, Q1 = np.roll(P, -1, 0), np.roll(Q, -1, 0)
        for i in range(m): G.lum(np.array([1.0, .82, .78]) * (1.5 if d0 < -1.3 and a < 0 else .45)); G.quad(P[i], P1[i], Q1[i], Q[i], L['plaster'], W_, None, .5)
    G.noir(); G.plan(Polygon(R0 + N0 * -11.8), lambda v: np.c_[v, haut(v) + 2.3], [0, 0, 1], L['plaster'], srgb('#d7dadb'), .8); sal = shapely.affinity.scale(Polygon(R0), .42, .5); [G.quad([*a, 55], [*b, 55], [*b, 63.4], [*a, 63.4], L['plaster'], W_ * .9, None, .6) for a, b in zip(anneau(sal, 60), np.roll(anneau(sal, 60), -1, 0))]; G.plan(sal, lambda v: np.c_[v, np.full(len(v), 63.4)], [0, 0, 1], L['plaster'], W_ * .9, .8)
    # colonnes : rangs concentriques, sept diamètres… et paroi de verre éclairée derrière
    n_ = 0
    for d, k_ in ((-2.6, 230), (-4.3, 205), (-6.0, 200), (-7.6, 188)):
        P = anneau(cap.buffer(d), k_)
        for i, q in enumerate(P):
            f = r.uniform(.6, 1.15); G.lum(np.array([1.25, .95, .92]) * f if d < -3 else np.array([.75, .62, .62]) * f); G.tube([*q, z0 - .4], [*q, haut(q[None])[0] - 1.45], [.30, .22, .26, .2][n_ % 4], L['plaster'], W_, 7 if d < -3 else 9, .5); n_ += 1
    P = anneau(cap.buffer(-9.6), 90); Q = np.roll(P, -1, 0)
    for i, (a, b) in enumerate(zip(P, Q)):
        l = np.hypot(*(b - a)); u = (b - a) / l; nn = np.array([u[1], -u[0]])
        for j in range(5): z = z0 + .1 + j * 4.2; G.fen([*((a + b) / 2 + nn * .1), z], nn, l - .08, 4.1, 3, '#d9dcdd', '#c9cdcf', .9 if (i + j) % 3 else .35)
        G.lum(.9, .7, .6); G.quad([*a, z0 - .5], [*b, z0 - .5], [*b, 56], [*a, 56], L['plaster'], W_ * .55)
    G.noir()
    # parvis : trois marches sombres autour de l'amande
    for i in range(3): G.dalle(cap.buffer(-1.2 + .45 * (2 - i)).difference(cap.buffer(-9)), z0 - 1, z0 + .05 + i * .14, L['granite'], srgb('#5b5d5f'), .9, bas=False)
    # coques latérales : surfaces officielles lissées, blanches, joints fins
    bas = [f for f in V if f[1][2] > .03 and f[0][:, 2].mean() < 50 and not cap.buffer(-4).contains(shapely.Point(f[4][:2]))]; som = {}
    for v, n, t, ar, pc in bas:
        for q in v: som.setdefault(tuple(np.round(q, 1)), []).append(n * ar)
    for v, n, t, ar, pc in bas:
        if n[2] > .97 and v[:, 2].max() < z0 + 1.5: G.noir(); G.add(v, n, v[:, :2], L['granite'], srgb('#8a8c8d'), t, .9); continue
        N = np.array([sum(q_ for q_ in som[tuple(np.round(q, 1))] if q_ @ n > .5 * np.linalg.norm(q_)) for q in v]); N /= np.linalg.norm(N, axis=1)[:, None]; G.lum(.2, .19, .2); G.add(v, N, v[:, [0, 2]], L['plaster'], W_, t, .55)
    for w in murs(V, hf):
        if w[3].bounds[3] < 50: G.lum(.15); G.mur(*w[:3], w[3], L['plaster'], W_, rough=.55)
    G.lum(1.8, 1.7, 1.7); q = R0[np.argmin((R0 - c0) @ np.array([.42, .91]))]; G.noir(); print('   colonnes', n_, 'sol', round(z0, 1))
