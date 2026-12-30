"""Kirchberg, Limpertsberg, Cloche d'Or et aéroport : volumes officiels, façades d'après le guide d'architecture du Fonds Kirchberg et l'office du tourisme."""
from facade import *
from i_ville import verriere
from i_centre import cherche, repere, zlim
def EN(f): return f[4][:2] + (OX, OY)
def vitre(G, F, pas=2.4, tint='#6f98a8', mont='#cfd6d9', lum=(.3, .28, .2), e=.1):
    for f in F: verriere(G, f, pas, srgb(tint), srgb(mont), lum, e, .12)
def mur_verre(G, w, pas, tint, mont, lum, e=.1, d=.02):
    O, u, n, pg = w; v, t = tri(shapely.orient_polygons(pg)); verriere(G, (np.c_[O + u * v[:, :1] + n * d, v[:, 1]], np.array([*n, 0.]), t, pg.area, None), pas, srgb(tint), srgb(mont), lum, e)

def gasperi(G, hf, geom, foot, **k):
    """Tour Alcide De Gasperi (1966), premier gratte-ciel du pays, et Centre européen de congrès (Jourda, Perraudin, 2005) : grand toit triangulaire débordant sur mur de verre."""
    V = volume(geom[0]); te, tn = 78255, 75968; T = lambda w: w[3].bounds[3] > zlim(V, te, tn, 12)[1] - 12; zt = zlim(V, te, tn, 12)[1]
    W, b = moderne(G, hf, V, foot, 'rideau', 4.4, 5.0, 3.0, '#cdd1d3', cadre='#33565e', acro=None, toit='#8a7a55', couronne=(1.5, 2.4, '#c9cdd0'), coeur=False, zones=[(lambda w: T(w) and lg(w) < 13, dict(mode='plein', mur='#e9ecee', couronne=None)), (T, dict(mode='rideau', fl=3.75, bay=1.55, all_='#e3e8eb', allh=1.0, cadre='#8fa3ad', lame=(3.1, .16, .22, '#eef1f2'), couronne=(3.4, .15, '#dfe4e7')))])
    for w in W:                                                                                # fente vitrée au milieu des pignons blancs
        if T(w) and 5 < lg(w) < 13: O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; s = (a + bb) / 2; mur_verre(G, (O, u, n, pg.intersection(box(s - .9, z0, s + .9, z1 - 4))), 1.9, '#4d6f80', '#dfe4e7', (.35, .32, .24), .08, .06)
    c = np.array([te - OX, tn - OY]); d = np.array([.48, .877]); G.lum(.1); [G.tube([*(c + d * q), zt], [*(c + d * q), zt + h], .16, L['metal'], ACIER, 6, r1=.05) for q, h in ((-14, 7), (-9, 10), (-3, 13), (3, 8), (9, 11), (14, 6))]; G.noir()
def schuman(G, hf, geom, foot, **k):
    """Bâtiment Robert Schuman (L. Schmit, 1973) : longue barre claire à bandeaux horizontaux, pyramide de verre de l'entrée."""
    o = sorted(range(len(geom)), key=lambda i: -foot[i].area); geom, foot = [geom[i] for i in o], [foot[i] for i in o]; V = volume(geom[0]); moderne(G, hf, V, [foot[0]], 'rideau', 3.45, 4.2, 1.6, '#cfcabd', all_='#d8d4c8', allh=1.35, cadre='#4a4f52', lame=(3.2, .28, .3, '#cfcabd'), acro='#d8d4c8', rez=dict(lame=None, all_=None, bay=3.2))
    if len(geom) > 1: V = volume(geom[1]); vitre(G, [f for f in V if f[1][2] > .1], 1.4, '#7fb0a8', '#5d8a80'); [mur_verre(G, w, 1.4, '#7fb0a8', '#5d8a80', (.3, .28, .2)) for w in murs(V, hf)]
def hemicycle(G, hf, geom, foot, **k):
    """Ancien hémicycle du Parlement européen (1980) : couronne hexagonale de béton clair."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 4.2, 4.6, 2.2, '#c6bfae', 'concrete', all_='#cbc4b3', allh=1.9, cadre='#3a3f42', lame=(2.2, .22, .35, '#cbc4b3'), acro='#c6bfae')
def infinity(G, hf, geom, foot, **k):
    """Infinity (Arquitectonica, 2019) : tour d'habitation à grille blanche, socle commercial aux auvents blancs courbes."""
    for i, ge in enumerate(geom): moderne(G, hf, volume(ge), [foot[i]], 'rideau', 3.35, 5.2, 1.7, '#eceeec', all_='#f2f3f1', allh=.6, cadre='#39434a', lame=(3.4, .55, .62, '#f6f7f5'), acro='#f2f3f1', rez=dict(all_=None, lame=None, bay=3.4, lit=.93), couronne=(1.0, .9, '#f6f6f4'))
def comptes(G, hf, geom, foot, **k):
    """Cour des comptes européenne (P. Noël ; J. Petit, 1988-2013) : façades tramées gris clair et salle ronde de schiste."""
    V = volume(geom[0]); rond = lambda w: lg(w) < 6 and np.hypot(*(mi(w)[:2] - (78683, 76468))) < 24
    moderne(G, hf, V, foot, 'rideau', 3.5, 4.0, 1.6, '#d2cfc6', all_='#d2cfc6', allh=.75, cadre='#4b4438', lame=(3.2, .3, .28, '#dad7cf'), acro='#dad7cf', zones=[(rond, dict(mode='plein', mur='#7f7d78', layer='rubble', lame=None))])
def ancien(G, hf, geom, foot, **k):
    """Palais de la Cour de justice : anneau sur pilotis de D. Perrault (2008) en maille d'or orangée autour du palais d'acier Corten de 1973."""
    V = volume(geom[0]); r = np.random.default_rng(8); toits(G, V, srgb('#55585a'), 'plaster', sous=srgb('#6b5236')); W = murs(V, hf); Z = max(f[0][:, 2].max() for f in V)
    for w in W:
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; l = b - a; p = P3(O, u, n); g = sol(hf, w)
        if l < 1 or z1 - z0 < 1.5 or l < 40 and z0 > g + 4:                                    # palais d'acier au centre
            G.lum(.05, .03, .015); G.mur(O, u, n, pg, L['metal'], srgb('#4a2f22'), rough=.7); l > 4 and lames(G, w, 1.6, .16, .4, 'metal', srgb('#5a3826')); G.noir(); continue
        y = g + 5.2; bas = pg.intersection(box(a - 1, -99, b + 1, y)); bas = bas if bas.geom_type == 'Polygon' else Polygon(); G.mur(O, u, n, bas, L['plaster'], srgb('#1d2023')); vitrage(G, (O, u, n, bas), g + .05, y, 5.1, 3.4, None, trim='#2d2a26', frame='#2d2a26', lit=.9); [G.tube(p(s, .9, g - .3), p(s, .9, y + .3), .22, L['plaster'], srgb('#2f2c29'), 8) for s in np.arange(a + 2, b - 1, 6.8)]
        m = max(1, round(l / 1.7)); q = l / m; ny = max(1, round((z1 - y) / 3.4)); h = (z1 - y) / ny
        for i in range(m):
            for j in range(ny):
                c = srgb(['#c98a35', '#b87527', '#d49a48', '#a8661f'][r.integers(4)]); G.lum(*(c * np.array([1.0, .85, .6]) * r.uniform(.5, .9))); s, z = a + i * q, y + j * h; G.quad(*[p(x, .9, y_) for x, y_ in ((s + .04, z + .04), (s + q - .04, z + .04), (s + q - .04, z + h - .04), (s + .04, z + h - .04))], L['plaster'], c, None, .5)
        G.noir(); G.mur(O, u, n, pg.intersection(box(a - 1, y, b + 1, 999)), L['plaster'], srgb('#241a12'), .5); G.quad(p(a, .9, y), p(a, 0, y), p(b, 0, y), p(b, .9, y), L['plaster'], srgb('#6b5236')); G.box(p((a + b) / 2, .5, z1), [*(u * (l / 2 + .5)), 0], [*(n * .55), 0], [0, 0, .5], L['metal'], srgb('#8f6a35'))
    G.coeur(foot[0], 30, 42, 3)
def erasme(G, hf, geom, foot, **k):
    """Extensions Erasmus, Thomas More et Themis de la Cour (P. Fritsch, J. Herr, B. Paczowski, 1988-1994) : granit rosé, fenêtres carrées."""
    for i, ge in enumerate(geom): moderne(G, hf, volume(ge), [foot[i]], 'trame', 3.5, 4.2, 2.6, '#b8a093', 'tiles', fen_=(1.7, 1.8, .9), cadre='#5a2f2a', acro='#a88f82', toit='#8f8a84')
def melia(G, hf, geom, foot, **k):
    """Hôtel Meliá (J. Clemes, 2007) : bloc de basalte sombre à étroites fentes verticales."""
    moderne(G, hf, volume(geom[0]), foot, 'trame', 3.2, 4.4, 1.55, '#3b3d40', 'tiles', fen_=(.62, 2.35, .5), cadre='#17191b', acro='#2f3133', toit='#55585a', rez=dict(mode='rideau', bay=3, lit=.93))
def mama(G, hf, geom, foot, **k):
    """Hôtel Mama Shelter (m3, 2019) : façade blanche aux ébrasements en losange décalés, socle vitré sombre."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'trame', 3.1, 5.0, 2.9, '#f0efe9', fen_=(1.25, 2.1, .55), cadre='#1c1e20', acro='#f0efe9', rez=dict(mode='rideau', bay=2.9, lit=.95, cadre='#1c1e20')); K = srgb('#c9c7bf')
    for w in W:
        O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; l = bb - a; p = P3(O, u, n); nb = max(1, int((l - .5) / 2.9)); by = (l - .5) / nb
        for j, z in enumerate(np.arange(b + 5.0, z1 - 2.9, 3.1)):
            for i in range(nb):
                s = a + .25 + (i + .5) * by; q = 1 if (i + j) % 2 else -1
                if l > 3 and pg.contains(box(s - 1.3, z + .2, s + 1.3, z + 2.9)): G.quad(*[p(s + q * x, .03, z + y) for x, y in ((.66, .5), (1.3, .15), (1.3, 2.4), (.66, 2.7))][::q], L['plaster'], K)
def caisse(G, hf, geom, foot, **k):
    """Fonds de compensation (A. Schneiders) : trame blanche de hautes fenêtres."""
    moderne(G, hf, volume(geom[0]), foot, 'trame', 3.5, 4.6, 2.2, '#f0efea', fen_=(1.45, 2.6, .45), cadre='#3a3f43', acro='#f0efea', rez=dict(mode='rideau', bay=2.2))
def bei(G, hf, geom, foot, **k):
    """Banque européenne d'investissement : plan en croix de béton (D. Lasdun, 1980) et grande serre arquée de verre (C. Ingenhoven, 2008)."""
    V = volume(geom[0]); o = np.array([77880., 76352.]); d = np.array([.80, .60]); tube = lambda e, n: (e - o[0]) * d[0] + (n - o[1]) * d[1] > 6; FT = [f for f in V if tube(*EN(f))]; V1 = [f for f in V if not tube(*EN(f))]
    moderne(G, hf, V1, foot, 'rideau', 3.5, 3.6, 3.2, '#a8a196', 'concrete', all_='#aca598', allh=1.55, cadre='#2f2c28', acro='#aca598', toit='#8f897c', coeur=False, couronne=(.9, .7, '#b3ac9f'))
    if not FT: return
    P = np.concatenate([f[0] for f in FT]); q = P[:, :2] + (OX, OY) - o; m = np.array([-d[1], d[0]]); s = q @ d; t = q @ m; s0, s1 = np.percentile(s, [0, 100]); s0 = max(s0, 6); t0, t1 = np.percentile(t, [2, 98]); z1 = P[:, 2].max(); Q = lambda a, b, z: np.array([*(o - (OX, OY) + d * a + m * b), z]); g = lambda b: float(np.median(hf(*np.array([Q(a, b, 0)[:2] + (OX, OY) for a in np.linspace(s0, s1, 7)]).T)))
    gb, gh = g(t0), g(t1); cs = [(t0, gb), (t0, z1 - 1.5)] + [(t0 + (t1 - t0) * (.35 + .65 * math.sin(a)), gh + (z1 - gh) * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)]   # coupe : mur droit côté boulevard, voûte côté vallée
    N = max(4, round((s1 - s0) / 9)); X = np.linspace(s0, s1, N + 1); LU = (.55, .48, .32)
    for (ta, za), (tb, zb) in zip(cs[:-1], cs[1:]):
        for i in range(N): v = np.array([Q(X[i], ta, za), Q(X[i + 1], ta, za), Q(X[i + 1], tb, zb), Q(X[i], tb, zb)]); nn = np.cross(v[1] - v[0], v[3] - v[0]); nn = nn / np.linalg.norm(nn); cen = Q((s0 + s1) / 2, t0 + (t1 - t0) * .4, (gb + z1) / 2 - 6); nn = nn if nn @ (v.mean(0) - cen) > 0 else -nn; verriere(G, (v, nn, np.array([[0, 1, 2], [0, 2, 3]]), 50, None), 3.0, srgb('#7fa6b4'), srgb('#dfe5e7'), LU, .14)
    G.lum(.12, .12, .11); nv = max(2, round((s1 - s0) / 28)); dx = (s1 - s0 - 12) / nv                                                                                   # bandes blanches en zigzag sous la verrière, comme vu du ciel
    for i in range(nv):
        A, B = (t0, t1) if i % 2 else (t1, t0); x0 = s0 + 1 + i * dx
        for (ta, za), (tb, zb) in zip(cs[1:-1], cs[2:]):
            X_ = lambda t: x0 + dx * (t - A) / (B - A); v = np.array([Q(X_(ta), ta, za), Q(X_(ta) + 10, ta, za), Q(X_(tb) + 10, tb, zb), Q(X_(tb), tb, zb)]); nn = np.cross(v[1] - v[0], v[3] - v[0]); nn = nn / np.linalg.norm(nn); nn = nn if nn @ (v.mean(0) - Q((s0 + s1) / 2, t0 + (t1 - t0) * .4, (gb + z1) / 2 - 6)) > 0 else -nn; v = v + nn * .22; G.add(v, nn, v[:, :2], L['plaster'], srgb('#e9ecec'), [0, 1, 2, 0, 2, 3], .6)
    G.noir()
    for x, sg in ((s0, -1), (s1, 1)):                                                          # pignons de verre
        pg = shapely.orient_polygons(Polygon(cs + [(t1, min(gb, gh))]).buffer(0)); v, tt = tri(pg); verriere(G, (np.array([Q(x, a, b) for a, b in v]), np.array([*(d * sg), 0.]), tt, pg.area, None), 3.0, srgb('#7fa6b4'), srgb('#dfe5e7'), LU, .12)
    for z in np.arange(max(gb, gh) + 3.6, z1 - 4, 3.6):                                        # planchers visibles à travers le verre
        w = t0 + (t1 - t0) * (.33 + .6 * math.sqrt(max(0, 1 - ((z - gh) / (z1 - gh)) ** 2))); G.lum(.35, .3, .2); G.dalle(shapely.orient_polygons(Polygon([Q(a, b, 0)[:2] for a, b in ((s0 + 1, t0 + 1), (s1 - 1, t0 + 1), (s1 - 1, w - 1.5), (s0 + 1, w - 1.5))]).buffer(0)), z, z + .4, L['plaster'], srgb('#d8d2c4'))
    G.noir(); [drapeau(G, Q(a, t0 - 14, 0)[:2], float(hf(*(Q(a, t0 - 14, 0)[:2] + (OX, OY)))), 11, c, .5) for a, c in zip(np.linspace(s0 + 8, s0 + 58, 9), (('#1b3f94',) * 3, ('#d7263d', '#f4f4f2', '#3aa0d8'), ('#15171a', '#d7263d', '#f2c230'), ('#d7263d', '#f4f4f2', '#1f3c88'), ('#1a8a4a', '#f4f4f2', '#d7263d'), ('#f2c230', '#d7263d', '#f2c230'), ('#f4f4f2', '#3a6fd0', '#f4f4f2'), ('#15171a', '#d7263d', '#f2c230'), ('#1b3f94',) * 3))]
def theatre(G, hf, geom, foot, **k):
    """Grand Théâtre (A. Bourbonnais, 1964) : bloc de pierre claire, hautes baies en losange."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'plein', 5, 4.6, 3, '#e6dfcc', 'ashlar', acro='#d9d1bc', toit='#8d897e', rez=dict(mode='rideau', bay=2.6, lit=.93, cadre='#4b3a26'))
    for w in W:
        O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; l = bb - a; p = P3(O, u, n); g = sol(hf, w)
        if l < 14 or z1 - g < 9: continue
        m = int((l - 3) / 3.0); q = (l - 3) / m; y0, y1 = g + 5.8, min(z1 - 1.6, g + 16)
        for i in range(m):
            for j in range(3):
                h = (y1 - y0) / 3; s, z = a + 1.5 + (i + .5) * q, y0 + (j + .5) * h; G.lum(*((.75, .55, .25) if (i * 5 + j * 3) % 7 < 4 else (.12, .1, .06))); G.quad(p(s, .05, z - h * .47), p(s + q * .43, .05, z), p(s, .05, z + h * .47), p(s - q * .43, .05, z), L['metal'], srgb('#2b3a42'), None, .1); G.noir()
                for A, B in (((0, -.5), (.46, 0)), ((.46, 0), (0, .5)), ((0, .5), (-.46, 0)), ((-.46, 0), (0, -.5))): G.strut(p(s + A[0] * q, .14, z + A[1] * h), p(s + B[0] * q, .14, z + B[1] * h), .16, .28, L['ashlar'], srgb('#efe9d8'), .9, up=(*n, 0))
def auchan(G, hf, geom, foot, **k):
    """Kirchberg Shopping Center : longue galerie à voûte de verre, pierre claire et bandeaux vitrés, enseignes."""
    V = volume(geom[0]); vo_ = [f for f in V if .1 < f[1][2] < .985]; V1 = [f for f in V if not .1 < f[1][2] < .985]; vitre(G, vo_, 2.6, '#7fa0a8', '#dfe4e5', (.45, .42, .32)); W, b = moderne(G, hf, V1, foot, 'rideau', 3.8, 5.4, 2.7, '#d5c9b2', 'tiles', all_='#d8ccb6', allh=1.5, cadre='#30444c', acro='#cfc3ac', lame=(8.1, .8, .35, '#d8ccb6'), rez=dict(all_=None, bay=3.4, lit=.94), couronne=(1.1, .5, '#e3dac6'))
    for w in sorted((w for w in W if lg(w) > 40), key=lambda w: -w[3].area)[:4]:
        p, a, bb, z0, z1 = repere(w); u3, up = np.array([*w[1], 0]), np.array([0, 0, 1.]); G.lum(2.2, .25, .2); G.lettres('Auchan', p(a + (bb - a) * .22, .7, z1 + .9), u3, up, 2.4, L['plaster'], srgb('#d8232e'), .35); G.lum(1.3); G.lettres('KIRCHBERG SHOPPING CENTER', p(a + (bb - a) * .62, .7, z1 + .9), u3, up, 1.5, L['plaster'], BLANC, .3); G.noir()
        G.strut(p(a + 2, .5, z1 + .7), p(bb - 2, .5, z1 + .7), .15, .2, L['metal'], ACIER)
def kpmg(G, hf, geom, foot, **k):
    """KPMG (Valentiny HVP, 2015) : résille porteuse triangulée d'acier Corten devant des étages de verre."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'rideau', 3.7, 4.4, 2.0, '#4a3324', all_='#33291f', allh=.7, cadre='#2a211a', acro='#6d4026', toit='#7a756c'); C = srgb('#8a4b26')
    for w in W:
        O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; l = bb - a; p = P3(O, u, n); g = sol(hf, w)
        if l < 9 or z1 - g < 8: continue
        m = max(2, round(l / 6.0)); q = l / m; ny = max(2, round((z1 - g) / 4.6)); h = (z1 - g) / ny; G.lum(.05, .025, .012)
        for j in range(ny):
            for i in range(m):
                s, z = a + i * q, g + j * h; A, B = (s, s + q) if (i + j) % 2 else (s + q, s); G.strut(p(A, .75, z), p(B, .75, z + h), .42, .5, L['metal'], C, .8); i % 2 == 0 and j % 2 == 0 and G.strut(p(s + q / 2, .75, z + h / 2), p(s + q / 2, .75, z + h * 1.5), .26, .4, L['metal'], C, .8)
            G.strut(p(a, .75, g + (j + 1) * h), p(bb, .75, g + (j + 1) * h), .34, .5, L['metal'], C, .8)
        [G.strut(p(s, .75, g), p(s, .75, z1), .45, .55, L['metal'], C, .8) for s in (a + .1, bb - .1)]; G.noir()
def ey(G, hf, geom, foot, **k):
    """EY (Sauerbruch Hutton, 2015) : plan en H, cadres blancs, panneaux rouges, roses et gris, grand toit de verre sur le parvis."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'trame', 3.5, 4.8, 2.7, '#f1efea', fen_=(1.5, 2.75, .4), cadre='#4a4d50', acro='#f1efea', rez=dict(mode='rideau', bay=2.7, lit=.93), toit='#9a9c9b'); r = np.random.default_rng(4); CO = [srgb(c) for c in ('#a8323a', '#c9606a', '#e0a3a6', '#8d8a8c', '#c4bfc0', '#7f2830')]
    for w in W:
        O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; l = bb - a; p = P3(O, u, n); nb = max(1, int((l - .5) / 2.7)); by = (l - .5) / nb
        for z in np.arange(b + 4.8, z1 - 3.2, 3.5):
            for i in range(nb):
                s = a + .25 + (i + .5) * by + .98
                if l > 3 and pg.contains(box(s - .3, z + .3, s + .3, z + 3.2)): G.lum(.04, .02, .02); G.quad(*[p(s + x, .04, z + y) for x, y in ((-.24, .4), (.3, .4), (.3, 3.15), (-.24, 3.15))], L['plaster'], CO[r.integers(6)], None, .5)
    G.noir(); w = max(W, key=lambda w: w[3].bounds[3]); zt = w[3].bounds[3]; hull = foot[0].convex_hull; creux = [q for q in shapely.get_parts(hull.difference(foot[0].buffer(.3))) if q.geom_type == 'Polygon' and q.area > 150]
    if creux:
        q = shapely.affinity.translate(min(creux, key=lambda q: q.centroid.y), -OX, -OY).simplify(.5); v, t = tri(shapely.orient_polygons(q)); verriere(G, (np.c_[v, np.full(len(v), zt - 1)], np.array([0, 0, 1.]), t, q.area, None), 3.0, srgb('#6d8a96'), srgb('#e2e5e6'), (.1, .1, .08), .18); verriere(G, (np.c_[v, np.full(len(v), zt - 1.1)], np.array([0, 0, -1.]), t, q.area, None), 3.0, srgb('#6d8a96'), srgb('#e2e5e6'), (.25, .23, .18), .18)
def arendt(G, hf, geom, foot, **k):
    """Arendt House (Diener & Diener, 2015) : 160 m de bandeaux anthracite aux angles arrondis."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.65, 4.6, 1.8, '#3a3d41', all_='#414448', allh=1.35, cadre='#1d1f21', acro='#414448', rez=dict(all_=None, bay=2.7, lit=.94), couronne=(1.2, .3, '#414448'), nu=.6)
def dbank(G, hf, geom, foot, **k):
    """Deutsche Bank (G. Böhm, 1991) : cube de verre, colonnes de béton rose, tourelles et coupole vitrée."""
    V = volume(geom[0]); moderne(G, hf, [f for f in V if not .1 < f[1][2] < .985], foot, 'rideau', 3.8, 4.4, 1.9, '#c79c8b', cadre='#5b6a70', lame=(3.8, .75, .8, '#cf9f8d'), acro='#cf9f8d', all_='#8fa0a6', allh=.7, nu=.5); vitre(G, [f for f in V if .1 < f[1][2] < .985], 1.9, '#7fa3ad', '#d3a797', (.5, .45, .3))
def chambre(G, hf, geom, foot, **k):
    """Chambre de commerce (C. Vasconi, J. Petit, 2003) : lames obliques d'acier et de verre bleu."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'rideau', 3.6, 4.6, 1.8, '#9fb0b8', all_='#4d7f9a', allh=.55, cadre='#5e7f8f', acro='#b9c4c9', toit='#8a9296', nu=.6, zones=[(lambda w: 1 < lg(w) < 7, dict(mode='plein', mur='#d9dcdc'))]); c = max(W, key=lambda w: w[3].area); p, a, bb, z0, z1 = repere(c); G.lum(.08); G.box(p(bb - 1.2, 2.2, sol(hf, c) - .5), [*(c[1] * .5), 0], [*(c[2] * 3.2), 0], [0, 0, z1 - z0 + 7], L['plaster'], srgb('#d3d6d6')); G.noir()
def meier(G, hf, geom, foot, **k):
    """Institut Max-Planck, ancienne HypoVereinsbank (R. Meier, 1993) : cylindre ajouré d'un blanc pur et aile grise."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.7, 4.2, 1.85, '#f4f4f1', all_='#f6f6f4', allh=1.15, cadre='#e9ebeb', lame=(3.7, .5, .7, '#f6f6f4'), acro='#f6f6f4', toit='#d5d5d1', nu=.5, zones=[(lambda w: lg(w) > 30, dict(mode='trame', mur='#b9bcbc', layer='tiles', fen_=(1.5, 1.6, 1.1), lame=None))])
def lblux(G, hf, geom, foot, **k):
    """Ancienne LBLux (W. Kücker, 1990) : brique sombre, porche à arc d'acier vert."""
    moderne(G, hf, volume(geom[0]), foot, 'trame', 3.5, 4.4, 2.4, '#5b4038', 'tiles', fen_=(1.4, 1.9, .9), cadre='#2f5a4a', acro='#4d352e', toit='#7d7a74')
def unicredit(G, hf, geom, foot, **k):
    """UniCredit (Atelier 5, 1995) : proue blanche et trame de verre."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.6, 4.2, 1.8, '#f0f1ef', all_='#f2f3f1', allh=.95, cadre='#5b6b74', lame=(5.4, .3, .4, '#f2f3f1'), acro='#f2f3f1')
def bglneuf(G, hf, geom, foot, **k):
    """BGL BNP Paribas (m3, 2016) : lame blanche de quinze étages et longue barre noire de six étages."""
    for i, ge in enumerate(geom):
        V = volume(ge); blanc = max(f[0][:, 2].max() for f in V) - float(hf(*foot[i].centroid.coords[0])) > 40; c = '#f0f1ef' if blanc else '#1f2123'; moderne(G, hf, V, [foot[i]], 'rideau', 3.75, 7.6, 1.5, c, all_=c, allh=.7, cadre='#30373b' if blanc else '#101112', lame=(1.5 if blanc else 3.0, .28, .55, c), acro=c, rez=dict(all_=None, lame=None, bay=3, lit=.94), couronne=(1.4, .55, c))
def bgl(G, hf, geom, foot, **k):
    """Siège historique de BGL (P. Bohler, 1995) : bastion de pierre à redans."""
    V = volume(geom[0]); moderne(G, hf, V, foot, 'trame', 3.7, 4.6, 2.5, '#cdb998', 'ashlar', fen_=(1.6, 2.0, .9), cadre='#33474f', acro='#c0ab89', toit='#8f8a7e', pente=('metal', srgb('#8fa0a4')))
def pole(G, hf, geom, foot, **k):
    """Pôle d'échange Luxexpo (Steinmetz De Meyer, 2020) : parking et gare de bus à résille brune ambrée."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.1, 6.2, 2.2, '#4a3826', all_='#59422b', allh=1.1, cadre='#2a2018', lame=(1.1, .14, .5, '#8a6236'), acro='#59422b', rez=dict(all_=None, lame=None, bay=4.4, lit=.95), couronne=(.9, .6, '#59422b'), lum=(.12, .075, .03))
def kinepolis(G, hf, geom, foot, **k):
    """Kinepolis Kirchberg : grandes boîtes aveugles gris bleu, hall vitré et enseigne lumineuse."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'plein', 5, 5.2, 3, '#4a5661', acro='#38424b', toit='#7d8286', rez=dict(mode='rideau', bay=3.2, lit=.95))
    for w in sorted((w for w in W if lg(w) > 18), key=lambda w: -w[3].area)[:4]: p, a, bb, z0, z1 = repere(w); bandes(G, w, [z1 - 1.1], .5, .2, 'plaster', srgb('#2f6fc4')); G.lum(1.6, 1.7, 2.0); G.lettres('KINEPOLIS', p((a + bb) / 2, .25, z1 - 4.6), [*w[1], 0], [0, 0, 1], min(2.6, lg(w) / 11), L['plaster'], BLANC, .3); G.noir()
def terminal(G, hf, geom, foot, **k):
    """Aérogare de Luxembourg-Findel (Paczowski et Fritsch, 2008) : grand toit carré débordant, percé de coupoles, sur quatre façades de verre."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'rideau', 4.5, 5.2, 3.0, '#cfd4d6', cadre='#5b6a70', acro=None, toit='#c3c6c5', couronne=(1.5, 3.2, '#dde0e0'), lame=(9.0, .5, .9, '#e4e7e7'), rez=dict(lit=.93)); T = [f for f in V if f[1][2] > .9 and f[3] > 400]
    r = foot[0].minimum_rotated_rectangle.exterior.coords; d = np.subtract(r[1], r[0]); d = d / np.hypot(*d); m = np.array([-d[1], d[0]]); c = np.array(foot[0].centroid.coords[0]) - (OX, OY)
    for f in T:                                                                                # coupoles de toiture
        V3, nn, t, ar, pc = f; pg = shapely.union_all([Polygon(V3[q][:, :2]).buffer(.01) for q in t]).buffer(-2.4); D0 = nn @ V3[0]
        for i in range(-12, 13):
            for j in range(-12, 13):
                o = c + d * i * 9 + m * j * 9
                if pg.contains(shapely.Point(o)): z = (D0 - nn[:2] @ o) / nn[2]; G.lum(.35, .33, .26); G.lathe([*o, z], [(1.7, 0), (1.7, .3), (1.2, .75), (0, 1.05)], L['metal'], srgb('#a9c0c8'), 12, .15); G.noir()
def pwc(G, hf, geom, foot, **k):
    """Crystal Park, siège de PwC (2014) : quatre ailes blanches autour d'un cœur de verre."""
    moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.6, 4.6, 1.8, '#e9ecec', all_='#eef0f0', allh=.8, cadre='#40505a', lame=(1.8, .16, .4, '#f2f4f4'), acro='#eef0f0', rez=dict(all_=None, lame=None, bay=3.6, lit=.93), zones=[(lambda w: np.hypot(*(mi(w)[:2] - (76655, 71791))) < 31 and lg(w) < 26, dict(all_=None, lame=None, cadre='#8fa7b0'))])
def luxexpo(G, hf, geom, foot, **k):
    """Luxexpo The Box : longue verrière bleue inclinée, marquise sombre, tour-signal, mâts à drapeaux, halles à sheds."""
    for i, ge in enumerate(geom): moderne(G, hf, volume(ge), [foot[i]], 'plein', 5, 5, 4, '#c3c7c9', acro='#aeb4b7', toit='#8d9294', lum=(.05, .05, .055))
    F = Rep((80312., 77961.), (80371., 77898.)); s1 = F.L; h0 = np.median([float(hf(*(F(s, -6, 0)[:2] + (OX, OY)))) for s in np.linspace(4, s1 - 4, 9)]); H = 15.; sg = -1 if F.pg([(0, 0), (s1, 0), (s1, -9), (0, -9)]).intersection(shapely.affinity.translate(shapely.union_all(foot), -OX, -OY)).area < 200 else 1
    P = lambda s, t, z: F(s, sg * t, h0 + z); v = np.array([P(-2, 2.6, 0), P(s1 + 2, 2.6, 0), P(s1 + 1, .4, H), P(-1, .4, H)]); nn = np.cross(v[1] - v[0], v[3] - v[0]); nn = nn / np.linalg.norm(nn); nn = nn if nn[2] > 0 else -nn; verriere(G, (v, nn, np.array([[0, 1, 2], [0, 2, 3]]), 99, None), 2.6, srgb('#3f7fc0'), srgb('#8fb4d6'), (.16, .26, .42), .12)
    for a, b, c in ((P(-2, 2.6, 0), P(-1, .4, H), P(-1, -1, 0)), (P(s1 + 2, 2.6, 0), P(s1 + 1, .4, H), P(s1 + 1, -1, 0))): v = np.array([a, b, c]); q = np.cross(v[1] - v[0], v[2] - v[0]); q = q / np.linalg.norm(q); q = q if q @ (v.mean(0) - P(s1 / 2, 3, 5)) > 0 else -q; G.add(v, q, v[:, :2], L['plaster'], srgb('#4f7fae'), [0, 1, 2])
    m = s1 / 2; u3, n3 = np.array([*F.u, 0]), np.array([*(F.v * sg), 0]); D3 = srgb('#24282b'); G.box(P(m, 11, 4.2), u3 * 13, n3 * 6, [0, 0, .7], L['plaster'], D3, .5); G.lum(.9, .8, .6); G.box(P(m, 9.5, .1), u3 * 11, n3 * 2.5, [0, 0, 4.0], L['plaster'], srgb('#d9cfb8')); G.noir()
    [G.tube(P(m + x, 16, -.3), P(m + x, 16, 4.3), .2, L['plaster'], D3, 8) for x in np.linspace(-12, 12, 7)]; [G.box(P(m, 17.5 + j * .8, .75 - j * .15), u3 * 15, n3 * .8, [0, 0, .15], L['granite'], srgb('#b9b4a8')) for j in range(1, 6)]
    for c in ((-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)): G.box(P(m + c[0], 5 + c[1], 0), u3 * .2, n3 * .2, [0, 0, 27], L['plaster'], D3)
    for z in np.arange(3.2, 20, 3.2): G.lum(.12, .2, .32); G.box(P(m, 5, z - 3.0), u3 * 2.1, n3 * 2.1, [0, 0, 2.9], L['metal'], srgb('#5d8fbe'), .12, 'tb'); G.noir(); G.box(P(m, 5, z - .1), u3 * 2.3, n3 * 2.3, [0, 0, .2], L['plaster'], D3)
    G.box(P(m, 5, 19.4), u3 * 2.45, n3 * 2.45, [0, 0, 7.6], L['plaster'], D3); up = np.array([0, 0, 1.])
    for n_ in (n3, -n3, u3, -u3): u_ = np.cross(up, n_); [(G.lum(1.5), G.lettres(tx, P(m, 5, z) + n_ * 2.46, u_, up, .74, L['plaster'], BLANC, .08, serre=.8)) for tx, z in (('LUXEXPO', 24.4), ('THE BOX', 22.6))]
    G.noir(); LU3, EU = ('#d7263d', '#f4f4f2', '#3aa0d8'), ('#1b3f94',) * 3
    for i, x in enumerate(np.linspace(2, s1 - 2, 10)):
        o = P(x, 26, 0)[:2]; abs(x - m) > 3 and drapeau(G, o, float(hf(*(o + (OX, OY)))), 10, (LU3, EU, ('#f4f4f2',) * 3)[i % 3], .9)
