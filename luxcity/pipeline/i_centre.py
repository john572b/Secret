"""Ville haute, plateau Bourbon et gare : volumes officiels, façades composées d'après les photos de l'office du tourisme."""
from facade import *
def zlim(V, e, n, r):
    """Altitudes (bas de toiture, sommet) des toits autour d'un point : une tour."""
    z = [f[0][:, 2] for f in V if f[1][2] > .1 and np.hypot(*(f[4][:2] + (OX, OY) - (e, n))) < r]; return (min(q.min() for q in z), max(q.max() for q in z)) if z else (0., 0.)
def autour(e, n, r, z=-1e9): return lambda f: np.hypot(*(f[4][:2] + (OX, OY) - (e, n))) < r and f[0][:, 2].min() > z
def cherche(W, d, mini=6, ou=None, r=40):
    """Mur le plus long tourné vers la direction d (près de « ou »)."""
    d = np.asarray(d, 'f8') / np.hypot(*d); c = [w for w in W if w[2] @ d > .85 and lg(w) > mini and (ou is None or np.hypot(*(mi(w)[:2] - ou)) < r)]; return max(c, key=lambda w: w[3].area) if c else None
def repere(w): O, u, n, pg = w; a, z0, b, z1 = pg.bounds; return P3(O, u, n), a, b, z0, z1

def spuerkeess(G, hf, geom, foot, **k):
    """Banque et Caisse d'Épargne de l'État, place de Metz (1913) : pierre ocre, arcades, lucarnes, tour ronde crénelée à flèche de cuivre."""
    M = ('ashlar', '#bf9f6c')
    for i, ge in enumerate(geom):
        V = volume(ge); e, n = 77141.3, 74756.7; T = zlim(V, e, n, 3.5)[1] > 0; b, h = zlim(V, e, n, 3.5) if T else (0, 0); r = 4.4
        z = [(pres(e, n, 6), dict(et=((4.6, .9, 2.0, 1, 0), (4.4, .8, 1.7, 1, 0)), bay=3.4, band=(), corn=False, porte=False, socle=0, marge=.3))] if T else []
        classique(G, hf, V, [foot[i]], M, ((5.0, 2.0, 3.5, 1, 0), (4.8, 1.9, 3.1, 1, 2), (4.4, 1.7, 2.7, 0, 0), (4.0, 1.5, 2.2, 0, 0)), 3.5, '#cdb17d', '#e8e2d2', band=(1, 3), dent=True, zones=z, cuivre=autour(e, n, 5) if T else None, refend=True)
        if T:                                                                                  # couronnement : encorbellement, créneaux, arcature, flèche
            c = [e - OX, n - OY]; t = srgb('#c8aa76'); G.lum(.22, .16, .08); G.lathe([*c, 0], [(r, b - 7.2), (r + .15, b - 7), (r + 1.0, b - 5.6), (r + 1.0, b - 3.4), (r + .7, b - 3.4), (r + .7, b - 4.4), (r - .4, b - 4.4)], L['ashlar'], t, 24)
            for j in range(16):
                a = j * math.pi / 8; d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); G.box([*(np.array(c) + d[:2] * (r + .85)), b - 3.4], q * .5, d * .16, [0, 0, .95], L['ashlar'], t); G.box([*(np.array(c) + d[:2] * (r + .5)), b - 7.4], q * .2, d * .42, [0, 0, 1.6], L['ashlar'], t * .9)
                if j % 2: G.fen([*(np.array(c) + d[:2] * (r + .02)), b - 3.3], d[:2], .95, 2.3, 1, '#cdb17d', '#3a3a3a', .97)
            G.noir(); G.lathe([*c, 0], [(r + .6, b - .3), (r + .6, b + .05), (r * .55, b + (h - b) * .45), (.12, h - .2), (0, h)], L['copper'], srgb('#6fae94'), 20); G.lathe([*c, 0], [(0, h - .2), (.35, h + .15), (0, h + .5)], L['copper'], srgb('#6fae94'), 10); G.tube([*c, h], [*c, h + 3], .06, L['copper'], srgb('#6fae94'), 6)
def arbed(G, hf, geom, foot, **k):
    """Ancien siège de l'ARBED (R. Théry, 1922) : palais de pierre à combles d'ardoise, menuiseries vertes, portique à colonnes jumelées et fronton."""
    V = volume(geom[0]); W, b = classique(G, hf, V, foot, ('ashlar', '#c8b083'), ((5.4, 1.9, 3.5, 1, 0), (5.0, 1.6, 3.2, 0, 2), (4.2, 1.5, 2.4, 0, 0), (3.6, 1.3, 1.8, 0, 0)), 3.6, '#d6c193', '#2f7d6c', socle=1.5, band=(1, 3), dent=True, front={1: 'arc'}, refend=True, chaine=True, pil=2, toit=('slate', srgb('#4d4f55')))
    w = cherche(W, (-.87, -.5), 30); p, a, bb, z0, z1 = repere(w); s = (a + bb) / 2; g = sol(hf, w); t = srgb('#dcc89c'); u, n = w[1], w[2]; G.lum(.12, .1, .06)
    for q in (-5.4, -4.0, 4.0, 5.4): o = p(s + q, 1.1, 0); G.lathe([o[0], o[1], 0], [(.62, g + 1.6), (.62, g + 2.0), (.5, g + 2.2), (.44, z1 - 2.0), (.62, z1 - 1.5), (.66, z1 - 1.2)], L['ashlar'], t, 14)
    G.box(p(s, .7, g - .5), [*(u * 6.6), 0], [*(n * .9), 0], [0, 0, 2.1], L['rustic'], t * .9, 1., 'k'); G.box(p(s, .8, z1 - 1.2), [*(u * 6.8), 0], [*(n * .95), 0], [0, 0, 1.5], L['ashlar'], t, 1., 'k'); fronton(G, p, s, z1 + .3, 13.8, L['ashlar'], t, d=1.7, h=3.4); G.box(p(s, .1, z1 + .3), [*(u * 6.2), 0], [*(n * .5), 0], [0, 0, 3.0], L['ashlar'], t, 1., 'k')
    G.noir(); G.lathe(p(s, .9, z1 + 3.6), [(1.2, 0), (.9, .6), (.55, 1.5), (.35, 2.4), (.3, 2.9), (0, 3.2)], L['copper'], srgb('#5b7a6b'), 10); G.fen(p(s, .75, g + .2), n, 2.4, 4.4, 5, '#dcc89c', '#14171a', .5)
def palais(G, hf, geom, foot, **k):
    """Palais grand-ducal (1572, 1890) : Renaissance flamande en pierre blonde, tourelles à flèches d'ardoise, balcon sur consoles, croisées bleues. Chambre des députés à côté."""
    e0, n0 = 77428.3, 75154.2; e1, n1 = 77437.2, 75141.3; V = volume(geom[0]); M = ('ashlar', '#dcc48f'); tour = lambda w: lg(w) < 2.6 and w[3].bounds[3] - w[3].bounds[1] > 5
    W, b = classique(G, hf, V, [foot[0]], M, ((5.0, 1.5, 2.6, 0, 0), (4.8, 1.7, 3.0, 2, 0), (4.4, 1.6, 2.7, 2, 0), (3.6, 1.2, 1.9, 0, 0)), 3.1, '#e6d2a3', '#1f3d5c', socle=1.2, band=(1, 2), dent=True, zones=[(tour, dict(et=((4.8, 1.0, 2.5, 0, 0), (4.6, 1.0, 2.6, 2, 0)), bay=1.5, marge=.1, porte=False))], toit=('slate', srgb('#5b6068')), pil=2)
    w = cherche(W, (-.82, -.57), 8, (77433, 75148), 14) or cherche(W, (-.8, -.6), 6); p, a, bb, z0, z1 = repere(w); s = (a + bb) / 2; l = bb - a; t = srgb('#e6d2a3'); y = b + 4.7; u, n = w[1], w[2]; G.lum(.1, .08, .05); G.box(p(s, .65, y), [*(u * (l / 2 - .2)), 0], [*(n * .65), 0], [0, 0, .26], L['ashlar'], t, 1., 'k')
    [G.box(p(q, .45, y - .8), [*(u * .16), 0], [*(n * .45), 0], [0, 0, .8], L['ashlar'], t, 1., 'k') for q in np.arange(a + .6, bb - .4, 1.55)]; G.noir()
    F = srgb('#191b1e'); G.strut(p(a + .2, 1.25, y + 1.2), p(bb - .2, 1.25, y + 1.2), .07, .07, L['metal'], F); [G.strut(p(q, 1.25, y + .25), p(q, 1.25, y + 1.2), .035, .035, L['metal'], F) for q in np.arange(a + .25, bb - .1, .24)]
    G.lum(.05)
    for q in (.34, .66):                                                                       # guérites bleues
        o = p(a + l * q, 2.6, 0); z = float(hf(o[0] + OX, o[1] + OY)); B = srgb('#1d3c66'); G.box([o[0], o[1], z], [*(u * .55), 0], [*(n * .55), 0], [0, 0, 2.3], L['plaster'], B, .5); G.lathe([o[0], o[1], z + 2.3], [(.88, 0), (.5, .4), (0, .95)], L['slate'], srgb('#8b949c'), 4, 1., rot=math.atan2(u[1], u[0]) + math.pi / 4, smooth=False); G.quad(*[p(a + l * q + x, 3.17, z + y_) for x, y_ in ((-.32, .1), (.32, .1), (.32, 1.95), (-.32, 1.95))], L['plaster'], NOIR)
    G.noir(); [fleche(G, np.array([e - OX, m - OY]), zlim(V, e, m, 1.6)[1] - 1.0, 1.6, .2, 'metal', srgb('#c9a24a'), 6, False) for e, m in ((e0, n0), (e1, n1), (77445.4, 75169.8)) if zlim(V, e, m, 1.6)[1]]
    c = np.array([77452 - OX, 75156 - OY]); drapeau(G, c, zlim(V, 77450, 75156, 8)[1] - 1, 8.5, haut=2, long=3.2)
    if len(geom) > 1:                                                                          # Chambre des députés (1860) : loggia, balcon, pignon à statues
        V = volume(geom[1]); W, b = classique(G, hf, V, [foot[1]], ('ashlar', '#e6d2a2'), ((5.0, 1.6, 3.0, 0, 0), (4.8, 1.6, 3.0, 1, 2), (3.4, 1.2, 1.4, 0, 0)), 3.4, '#efdfb6', '#2d3f52', socle=1.3, dent=True, pil=2, front={0: 'arc'}); w = cherche(W, (-.57, -.82), 8) or cherche(W, (-.8, -.6), 6)
        if w is not None:
            p, a, bb, z0, z1 = repere(w); s = (a + bb) / 2; t = srgb('#efdfb6'); G.lum(.1, .08, .05); [G.box(p(s, .1, z1 + .1 + i * 1.1), [*(w[1] * (3.4 - i * .95)), 0], [*(w[2] * .35), 0], [0, 0, 1.1], L['ashlar'], t) for i in range(3)]; G.noir(); [G.fen(p(s + q, .46, z1 + .35), w[2], .55, 1.3, 1, '#efdfb6', '#2d3f52') for q in (-.45, .45)]
            for q in (a + .5, bb - .5): o = p(q, .1, z1); G.box(o, [*(w[1] * .4), 0], [*(w[2] * .4), 0], [0, 0, 1.1], L['ashlar'], t); G.lathe(o + (0, 0, 1.1), [(.34, 0), (.24, .9), (.32, 1.35), (.12, 1.6), (.17, 1.85), (0, 2.05)], L['ashlar'], t * .95, 8)
def poste(G, hf, geom, foot, **k):
    """Hôtel des Postes (S. de Beggar, 1910) : pierre jaune, rez-de-chaussée à refends et arcades, pavillons à hauts combles, horloge."""
    V = volume(geom[0]); W, b = classique(G, hf, V, foot, ('ashlar', '#ccac70'), ((5.4, 2.1, 3.7, 1, 0), (5.0, 1.7, 3.3, 2, 0), (4.6, 1.6, 2.8, 2, 0), (3.6, 1.2, 1.9, 0, 0)), 3.6, '#d8bc85', '#e4e0d2', socle=1.4, band=(1, 2), dent=True, refend=True, front={1: 'arc'}, chaine=True, toit=('slate', srgb('#5c5e63')), pil=2)
    w = cherche(W, (-1, 0), 14)
    if w is not None: p, a, bb, z0, z1 = repere(w); s = (a + bb) / 2; G.lum(.1, .08, .05); G.box(p(s, .3, z1 - .2), [*(w[1] * 2.6), 0], [*(w[2] * .5), 0], [0, 0, 3.4], L['ashlar'], srgb('#d8bc85')); fronton(G, p, s, z1 + 3.2, 6.2, L['ashlar'], srgb('#d8bc85'), True, .9, 1.7); G.noir(); horloge(G, lambda x, o, z: p(x, o + .8, z), s, z1 + 1.6, 1.05); horloge(G, lambda x, o, z: p(x, o + .1, z), s, b + 4.5, .55)
def cercle(G, hf, geom, foot, **k):
    """Cercle Cité, place d'Armes (P. et P. Funck, 1909) : trois arches, trois grandes baies à rideaux bleus, frise, horloge, tourelle d'angle à flèche."""
    V = volume(geom[0]); M = ('ashlar', '#cdb081'); te, tn = 77242.1, 75178.2; Wm = murs(V, hf); f = cherche(Wm, (-1, 0), 12); cle = None if f is None else mi(f); bas = lambda w: mi(w)[0] < 77240.3 and mi(w)[1] > 75183
    W, b = classique(G, hf, V, foot, M, ((5.4, 1.9, 3.4, 1, 0), (5.8, 1.9, 4.0, 1, 0), (4.0, 1.5, 2.0, 0, 0), (3.4, 1.2, 1.7, 0, 0)), 3.7, '#dcc398', '#4a5a72', socle=1.2, band=(1, 2), dent=True, refend=True, chaine=True, toit=('slate', srgb('#55585e')), saute=lambda w: bas(w) or cle is not None and np.allclose(mi(w), cle), zones=[(pres(te, tn, 4.6), dict(et=((5.4, 1.0, 2.6, 1, 0), (5.0, 1.0, 2.8, 1, 0)), bay=1.9, marge=.15, porte=False))])
    p, a, bb, z0, z1 = repere(f); g = sol(hf, f); s = (a + bb) / 2 + .8; t = srgb('#dcc398'); u, n = f[1], f[2]; G.lum(.09, .075, .045); G.mur(f[0], u, n, f[3], L['ashlar'], srgb(M[1])); y1 = g + 6.4
    for i in (-1, 0, 1):
        x = s + i * 4.1; grande_baie(G, p, x, g + .1, 2.9, 4.9, '#2b2018', '#d6bd90', 2, (.5, .36, .16), 9, .7, '#15100b'); grande_baie(G, p, x, y1 + .9, 2.7, 4.9, '#efe9da', '#d6bd90', 3, (.95, .85, .7), 1.4, .55, '#20303f')
        for q, sg in ((-1, 1), (1, -1)): G.lum(.12, .2, .42); G.quad(*[p(x + q * (1.3 - d), .2, y1 + 1 + h) for d, h in ((0, 0), (.42, 0), (.3, 3.6), (0, 3.6))][::sg], L['plaster'], srgb('#5b86c4'), None, .9)
        G.lum(.09, .075, .045)
    for q in (-6.2, -2.05, 2.05, 6.2): o = p(s + q, .45, 0); G.lathe([o[0], o[1], 0], [(.42, y1 + .3), (.34, y1 + .7), (.3, y1 + 5.4), (.44, y1 + 5.9)], L['ashlar'], t, 12); G.box(p(s + q, .35, g), [*(u * .5), 0], [*(n * .35), 0], [0, 0, 6.4], L['rustic'], t * .95, 1., 'k')
    for y, h, d in ((y1 - .1, .4, .75), (y1 + 5.9, .5, .7), (y1 + 8.2, .45, .8)): G.box(p((a + bb) / 2, d / 2, y), [*(u * (bb - a) / 2), 0], [*(n * d / 2), 0], [0, 0, h], L['ashlar'], t, 1., 'k')
    r = np.random.default_rng(5)
    for q in np.arange(a + .8, bb - .8, .62): h = r.uniform(1.0, 1.4); o = p(q, .05, y1 + 6.5); G.lathe(o, [(.2, 0), (.16, h * .5), (.21, h * .75), (.09, h * .86), (.12, h), (0, h + .14)], L['ashlar'], t * r.uniform(.85, 1), 6)       # frise de figures
    zt = max(z1, y1 + 8.6); G.box(p(s, .1, zt), [*(u * 1.9), 0], [*(n * .5), 0], [0, 0, 3.0], L['ashlar'], t); fronton(G, p, s, zt + 3.0, 4.6, L['ashlar'], t, d=.7, h=1.9); G.noir(); horloge(G, lambda x, o, z: p(x, o + .6, z), s, zt + 1.7, .95)
    bt, ht = zlim(V, te, tn, 1.8); fleche(G, np.array([te - OX, tn - OY]), ht - 1.2, 1.8, .25, 'copper', srgb('#5f8f7c'), 8, False)
def cathedrale(G, hf, geom, foot, **k):
    """Cathédrale Notre-Dame (1613-1938) : gothique tardif, hautes verrières en ogive, contreforts, trois flèches ; ancien collège des Jésuites accolé."""
    V = volume(geom[0]); f2 = [(77350.9, 74997.2), (77366.2, 74997.2)]; TW = lambda w: any(pres(*q, 5.2)(w) for q in f2) and w[3].bounds[3] > 38
    W, b = classique(G, hf, V, [foot[0]], ('ashlar', '#ccb68c'), ((13.5, 1.7, 7.2, 7, 0), (11, 1.4, 5.0, 7, 0)), 4.6, '#d9c59c', '#3a3a3a', socle=1.1, band=(), sill=3.2, marge=.9, porte=False, toit=('slate', srgb('#474c52')), cuivre=autour(77358.8, 74982.3, 2.6), zones=[(TW, dict(et=((6.5, 1.0, 3.8, 7, 0),), bay=2.6, sill=1.2, band=(1, 2, 3, 4), marge=.4, chaine=True))], lum=(.13, .1, .055))
    for e, n in f2 + [(77358.8, 74982.3)]: h = zlim(V, e, n, 1.2)[1]; c = [e - OX, n - OY]; X = srgb('#2f3336'); G.tube([*c, h - .6], [*c, h + 3.6], .07, L['metal'], X, 6); G.box([*c, h + 2.2], [.85, 0, 0], [0, .06, 0], [0, 0, .12], L['metal'], X); G.box([*c, h + 1.6], [.06, 0, 0], [0, .06, 0], [0, 0, 1.4], L['metal'], X)
    w = cherche(W, (0, -1), 6, (77341, 74966), 12) or cherche(W, (0, -1), 6)
    if w is not None: p, a, bb, z0, z1 = repere(w); g = sol(hf, w); wd = min(bb - a - 1.5, 6.4); grande_baie(G, p, (a + bb) / 2, g + .1, wd, min(z1 - g - .8, 7), '#5a3b22', '#d9c59c', 4, (.6, .42, .2), 2.4, 1.0, '#1c140d')
    for i in range(1, len(geom)): V = volume(geom[i]); classique(G, hf, V, [foot[i]], ('plaster', '#d3c6a6'), ((4.4, 1.5, 2.6, 1, 0), (4.0, 1.4, 2.3, 1, 0), (3.6, 1.3, 2.0, 0, 0)), 3.5, '#bfa673', '#ece7da', band=(1,), chaine=True, socle=1.1)
def mairie(G, hf, geom, foot, **k):
    """Hôtel de Ville, place Guillaume II (J. Rémont, 1838) : néoclassique clair à pilastres de grès, perron aux lions, géraniums, deux grandes cheminées."""
    V = volume(geom[0]); W, b = classique(G, hf, V, foot, ('plaster', '#efe5cf'), ((4.7, 1.5, 3.0, 0, 0), (4.5, 1.4, 2.7, 0, 0)), 3.7, '#c9ac77', '#f4f1e8', socle=1.1, band=(1,), dent=True, pil=1, front={0: 'plat', 1: 'tri'}, toit=('slate', srgb('#6a635f')), porte=False); w = cherche(W, (0, 1), 20); p, a, bb, z0, z1 = repere(w); s = (a + bb) / 2; g = sol(hf, w); u, n = w[1], w[2]; T = srgb('#c9ac77')
    for i in range(4): G.box(p(s, 1.6 - i * .32, g + i * .17), [*(u * (4.2 - i * .3)), 0], [*(n * (1.6 - i * .3)), 0], [0, 0, .17], L['granite'], srgb('#a9a294'))
    G.fen(p(s, .06, g + .7), n, 2.1, 3.3, 5, '#c9ac77', '#4a2f1c', .5)
    for q in (-3.2, 3.2):                                                                      # lions d'Auguste Trémont
        G.box(p(s + q, 1.7, g), [*(u * .5), 0], [*(n * 1.1), 0], [0, 0, 1.0], L['granite'], srgb('#b9b1a0')); B = srgb('#4d4a3c'); o = p(s + q, 1.6, g + 1); G.box(o, [*(u * .27), 0], [*(n * .85), 0], [0, 0, .75], L['metal'], B, .5); G.lathe(p(s + q, 2.3, g + 1.45), [(.3, 0), (.42, .3), (.38, .65), (0, .85)], L['metal'], B, 8, .5); [G.box(p(s + q + d, 2.35, g + 1), [*(u * .09), 0], [*(n * .3), 0], [0, 0, .5], L['metal'], B, .5) for d in (-.18, .18)]
    nb = max(1, int((bb - a - .7) / 3.7)); by = (bb - a - 1) / nb; G.lum(.05, .01, .01); [G.box(p(a + .5 + (j + .5) * by, .3, b + 4.7 + .68), [*(u * .75), 0], [*(n * .16), 0], [0, 0, .32], L['plaster'], srgb('#c21f2b')) for j in range(nb)]; G.noir(); [drapeau(G, p(s + q, .6, 0)[:2], b + 5.2, 4.2, c, math.atan2(n[1], n[0]) + .4, .9, 1.4, v) for q, c, v in ((-1.2, ('#d7263d', '#f4f4f2', '#3aa0d8'), False), (1.2, ('#1b3f94', '#1b3f94', '#1b3f94'), False))]
    zt = max(f[0][:, 2].max() for f in V); c = np.array(foot[0].centroid.coords[0]) - (OX, OY); [G.box([*(c + u * q), zt - 2], [*(u * .5), 0], [*(n * .9), 0], [0, 0, 4.2], L['ashlar'], T) for q in (-7.5, 7.5)]
def trinite(G, hf, geom, foot, **k):
    """Église de la Congrégation (1742) et couvent : grand pignon de pierre jaune, portail baroque entre deux oculi."""
    V = volume(geom[0]); W, b = classique(G, hf, V, foot, ('plaster', '#ead9b2'), ((4.4, 1.3, 2.4, 0, 0), (4.0, 1.2, 2.1, 0, 0)), 3.4, '#c2a067', '#efeadd', chaine=True); w = max((w for w in W if w[2][1] > .6 and np.hypot(*(mi(w)[:2] - (77421, 74955))) < 16), key=lambda w: w[3].area, default=None)
    if w is None: return
    p, a, bb, z0, z1 = repere(w); g = sol(hf, w); s = (a + bb) / 2; t = srgb('#cfae6b'); G.lum(.1, .08, .045); G.mur(w[0], w[1], w[2], w[3], L['ashlar'], t, .05); pignon(G, w, 'ashlar', t * 1.05); [G.box(p(q, .2, g), [*(w[1] * .5), 0], [*(w[2] * .2), 0], [0, 0, max(3, z1 - g - 6)], L['ashlar'], t * 1.05, 1., 'k') for q in (a + .6, bb - .6)]; G.noir(); G.fen(p(s, .06, g + .2), w[2], 1.9, 3.6, 5, '#b99659', '#5a3418', .5); G.fen(p(s, .06, g + 7.6), w[2], 1.7, 3.8, 1, '#b99659', '#d8d2c0', .8)
    fronton(G, lambda x, o, z: p(x, o + .1, z), s, g + 4.2, 3.6, L['ashlar'], t * 1.05, True, .5, 1.3); [horloge(G, p, s + q, g + 3.6, .95, '#2a3036', '#2a3036', .15, '#b99659') for q in (-3.4, 3.4)]
def michel(G, hf, geom, foot, **k):
    """Église Saint-Michel (987, 1688) : crépi blond, chaînes de grès, clocher carré à bulbe d'ardoise et horloge."""
    V = volume(geom[0]); te, tn = 77577.3, 75178.3; tr = lambda w: pres(te, tn, 5)(w) and w[3].bounds[3] > zlim(V, te, tn, 3)[0] - 3; W, b = classique(G, hf, V, [foot[0]], ('plaster', '#e6d2a0'), ((14, 1.7, 5.6, 7, 0), (9, 1.2, 3, 7, 0)), 5.2, '#b89a63', '#3c3a36', socle=1.0, band=(), sill=2.6, marge=.9, porte=False, chaine=True, lum=(.13, .1, .05), zones=[(tr, dict(et=((6.0, .9, 1.9, 1, 0),), bay=9, sill=2, band=(2, 4), marge=.2))])
    for w in W:
        if not tr(w) or lg(w) < 3.5: continue
        p, a, bb, z0, z1 = repere(w); horloge(G, p, (a + bb) / 2, z1 - 4.7, .95, '#14211d', '#d9b24a', .12, '#d9b24a')
    b_, h = zlim(V, te, tn, 1.2); fleche(G, np.array([te - OX, tn - OY]), h - .5, .8, .15, 'slate', srgb('#3f444b'), 8)
    for i in range(1, len(geom)): classique(G, hf, volume(geom[i]), [foot[i]], ('plaster', '#e8cc96'), ((3.9, 1.1, 2.1, 1, 0), (3.6, 1.1, 2.0, 1, 0)), 2.9, '#c2a269', '#dfe6ea', chaine=True)
def neumunster(G, hf, geom, foot, **k):
    """Abbaye de Neumünster et église Saint-Jean, au Grund : crépi jaune, encadrements de grès, clocher à longue flèche."""
    V = volume(geom[0]); te, tn = 77709.7, 75124.1; egl = lambda w: (lambda m: (m[0] - 77709.7) * -.555 + (m[1] - 75124) * .832 > -8.5 and m[0] < 77722)(mi(w)); W, b = classique(G, hf, V, foot, ('plaster', '#ecd5a0'), ((4.2, 1.3, 2.3, 0, 0), (3.9, 1.2, 2.1, 0, 0), (3.5, 1.1, 1.8, 0, 0)), 3.5, '#bd9c62', '#f0ece0', chaine=True, toit=('slate', srgb('#464a52')), zones=[(egl, dict(et=((13, 1.6, 6.0, 1, 0), (7, 1.1, 2.4, 1, 0)), bay=6.0, sill=2.6, marge=.8, band=(), porte=False))], lum=(.12, .09, .045))
    fleche(G, np.array([te - OX, tn - OY]), zlim(V, te, tn, 1.2)[1] - .5, .8, .15, 'slate', srgb('#3f444b'), 8)
def louvigny(G, hf, geom, foot, **k):
    """Villa Louvigny (1932-1953), ancien siège de Radio Luxembourg : pierre claire, tour octogonale jaune à dalle débordante."""
    V = volume(geom[0]); te, tn = 76742, 75191.5; T = lambda w: pres(te, tn, 13)(w) and w[3].bounds[3] > zlim(V, te, tn, 6)[0] - 1.5; W, b = moderne(G, hf, V, foot, 'trame', 4.6, 4.9, 2.7, '#d9d2c0', 'ashlar', fen_=(1.6, 3.3, .7), acro=None, toit='#8d8a80', cadre='#2a2d30', zones=[(T, dict(mur='#cdaf74', fl=3.7, bay=3.0, fen_=(1.35, 1.6, 1.1), gf=4.9))], coeur=False)
    z = zlim(V, te, tn, 6)[1]; pg = shapely.convex_hull(shapely.MultiPoint([q for w in W if T(w) for q in ((w[0] + w[1] * w[3].bounds[0]), (w[0] + w[1] * w[3].bounds[2]))])); pg.area > 20 and G.dalle(pg.buffer(1.5, join_style='mitre'), z - .2, z + .35, L['plaster'], srgb('#c9b48c'))
def musee(G, hf, geom, foot, **k):
    """Nationalmusée um Fëschmaart (C. Bauer, 2002) : cube aveugle de pierre claire posé sur un rez-de-chaussée vitré, maisons anciennes autour."""
    V = volume(geom[0]); cube = lambda w: mi(w)[1] < 75235 and mi(w)[0] > 77505; r = np.random.default_rng(2); W = murs(V, hf); C = [w for w in W if cube(w)]; classique(G, hf, V, foot, ('plaster', '#e3cfa6'), ((4.0, 1.2, 2.2, 0, 0), (3.6, 1.1, 2.0, 0, 0)), 3.0, '#c4a56c', '#efeadd', saute=cube)
    for w in C:
        O, u, n, pg = w; p, a, bb, z0, z1 = repere(w); g = sol(hf, w); G.lum(.16, .15, .12); y = min(g + 3.8, z1) if z0 < g + 1 else z0; h = pg.intersection(box(a - 1, y, bb + 1, 999)); G.mur(O, u, n, h, L['plaster'], srgb('#ece5d6'), 0, .85) if h.geom_type == 'Polygon' and h.area > 1 else None; G.noir()
        for q in np.arange(y + .62, z1 - .1, .62): bb - a > 4 and G.quad(*[p(x, .012, z) for x, z in ((a, q), (bb, q), (bb, q + .025), (a, q + .025))], L['plaster'], srgb('#b9b09c'))
        if y > g + 2: G.mur(O, u, n, pg.intersection(box(a - 1, -99, bb + 1, y)), L['plaster'], srgb('#20262a')); vitrage(G, w, g + .05, y, 3.7, 2.4, None, trim='#2d3034', lit=.9)
def histnat(G, hf, geom, foot, **k):
    """Musée national d'histoire naturelle, ancien hospice Saint-Jean, au Grund : murs blancs, encadrements de grès doré."""
    classique(G, hf, volume(geom[0]), foot, ('plaster', '#f1ece0'), ((3.8, 1.2, 2.1, 0, 0), (3.5, 1.1, 1.9, 0, 0)), 3.2, '#c39a55', '#efeadd', chaine=True)
def justice(G, hf, geom, foot, **k):
    """Cité judiciaire, plateau du Saint-Esprit (R. et L. Krier, 2008) : pierre blanche, ordonnance classique, tour octogonale à dôme d'ardoise."""
    for i, ge in enumerate(geom):
        V = volume(ge); t = pres(77475.5, 74830, 9.5); classique(G, hf, V, [foot[i]], ('ashlar', '#ece4d0'), ((4.6, 1.5, 2.7, i % 2, 0), (4.0, 1.4, 2.3, 0, 0), (3.8, 1.4, 2.1, 0, 0), (3.4, 1.2, 1.6, 0, 0)), 3.0, '#f3ecda', '#51606c', socle=1.3, band=(1, 3), dent=False, refend=True, toit=('slate', srgb('#4a4e55')), zones=[(t, dict(bay=2.6, et=((5, 1.3, 3, 1, 0), (4.2, 1.2, 2.6, 1, 0))))]); z = zlim(V, 77475.5, 74830, 2.5)[1]
        if z and np.hypot(*(np.array(foot[i].centroid.coords[0]) - (77490, 74815))) < 40: fleche(G, np.array([77475.4 - OX, 74830 - OY]), z - .3, 2.2, 1.0, 'metal', srgb('#8d959b'), 8)
def casino(G, hf, geom, foot, **k):
    """Casino Luxembourg, forum d'art contemporain (P. et P. Funck, 1882) : pierre jaune, baies cintrées jumelées."""
    classique(G, hf, volume(geom[0]), foot, ('ashlar', '#d6b777'), ((4.8, 1.8, 3.2, 1, 0), (4.6, 1.6, 3.0, 0, 0), (3.8, 1.4, 2.0, 0, 0)), 3.3, '#e2c78d', '#23323c', socle=1.1, dent=True, front={1: 'tri'}, chaine=True)
def hamilius(G, hf, geom, foot, **k):
    """Royal-Hamilius (Foster + Partners, 2020) : pierre claire en longues lames verticales, étages vitrés, balcons filants, commerces au rez-de-chaussée."""
    for i, ge in enumerate(geom): moderne(G, hf, volume(ge), [foot[i]], 'rideau', 3.6, 5.2, 1.7, '#e6e1d6', all_='#e6e1d6', allh=.55, lame=(1.7, .42, .55, '#ebe7dd'), acro='#e6e1d6', rez=dict(lame=None, all_=None, bay=3.4, lit=.93), couronne=(.8, .5, '#ebe7dd'))

def gare(G, hf, geom, foot, **k):
    """Gare centrale (Rüdell, Jüsgen, Scheuffel, 1913) : baroque mosellan en grès jaune, tour-horloge à clocher de cuivre vert, grande verrière cintrée, marquise et verrière sud."""
    V = volume(geom[0]); te, tn = 77527.6, 73945.1; T = pres(te, tn, 5.4); zb, zh = zlim(V, te, tn, 3.4); haut = lambda w: T(w) and w[3].bounds[3] > 20; ver = lambda f: f[4][0] + OX < 77521 and f[4][1] + OY < 73914 and f[0][:, 2].max() < 17
    P0 = [f for f in V if ver(f)]; V1 = [f for f in V if not ver(f)]; Wm = murs(V1, hf); f = cherche(Wm, (-.94, .33), 10, (77518, 73934), 14) or cherche(Wm, (-1, 0), 9, (77518, 73934), 16); m0 = mi(f)
    W, b = classique(G, hf, V1, foot, ('ashlar', '#d2b47b'), ((6.4, 2.2, 4.2, 1, 0), (4.4, 1.6, 2.5, 0, 0), (4.0, 1.4, 2.0, 0, 0)), 3.9, '#dfc593', '#ece6d6', socle=1.3, band=(1,), dent=True, refend=True, chaine=True, toit=('slate', srgb('#494f58')), cuivre=autour(te, tn, 4.6, zb - .5), saute=lambda w: np.allclose(mi(w), m0), front={0: 'arc'}, lum=(.16, .12, .06), zones=[(haut, dict(et=((6.4, 1.0, 2.6, 1, 0), (6.5, .8, 2.4, 0, 0)), bay=3, marge=.6, band=(4, 5), porte=False, front={}))])
    p, a, bb, z0, z1 = repere(f); g = sol(hf, f); s = (a + bb) / 2; t = srgb('#dfc593'); u, n = f[1], f[2]; l = bb - a; G.lum(.16, .12, .06); G.mur(f[0], u, n, f[3], L['ashlar'], srgb('#d2b47b')); pignon(G, f, 'ashlar', t, .9, 1.1); wb = min(l - 5.5, 10.5); grande_baie(G, p, s, g + 5.4, wb, min(z1 - g - 9, 10.5), '#5a4a38', '#dfc593', 9, (1.5, 1.05, .5), 1.5, .8)
    G.lum(.16, .12, .06); [G.box(p(s + q * (wb / 2 + 1.5), .45, g), [*(u * .95), 0], [*(n * .45), 0], [0, 0, z1 - g - 6.5], L['rustic'], t, 1., 'k') for q in (-1, 1)]; [G.lathe(p(s + q * (wb / 2 + 1.5), .4, z1 - 6.5), [(.9, 0), (.6, .5), (.75, 1.2), (.3, 2.0), (.36, 2.4), (0, 2.9)], L['ashlar'], t, 8) for q in (-1, 1)]; fronton(G, p, s, z1 - 3.6, 5.2, L['ashlar'], t, True, .7, 1.6); G.noir()
    for q in np.linspace(-wb / 2 + 1.1, wb / 2 - 1.1, 5): G.fen(p(s + q, .1, g + .1), n, 1.75, 3.5, 5, '#dfc593', '#3c2a1c', .95)
    G.box(p(s, 2.3, g + 4.3), [*(u * (wb / 2 + 2)), 0], [*(n * 2.3), 0], [0, 0, .28], L['metal'], srgb('#3c4a4a'), .5); G.lum(.8, .65, .4); G.quad(*[p(s + x, o, g + 4.28) for x, o in ((-wb / 2 - 1.8, 4.4), (wb / 2 + 1.8, 4.4), (wb / 2 + 1.8, .3), (-wb / 2 - 1.8, .3))], L['plaster'], srgb('#e8dcc0')); G.noir()
    for w in W:                                                                                # horloges sur les quatre faces
        if haut(w) and lg(w) > 3 and w[3].bounds[3] > zb - 3: q, a, bb, _, z1 = repere(w); horloge(G, q, (a + bb) / 2, z1 - 2.6, 1.35, nuit=1.8, cercle='#b99a5e')
    c = [te - OX, tn - OY]; C = srgb('#6fae94'); G.lum(.10, .15, .11)                          # clocher de cuivre : balustrade, lanterne à arcades, bulbe, flèche
    for r0, z in ((3.7, zb), (2.6, zb + (zh - zb) * .42)):
        G.lathe([*c, 0], [(r0 * .9, z - .1), (r0 * 1.08, z + .15), (r0 * 1.08, z + .4), (r0 * .8, z + .55)], L['copper'], C, 8, rot=math.pi / 8, smooth=False)
        for j in range(8): d = np.array([math.cos(j * math.pi / 4), math.sin(j * math.pi / 4)]); G.box([*(np.array(c) + d * r0), z + .4], [.12, 0, 0], [0, .12, 0], [0, 0, 1.0], L['copper'], C); e_ = np.array([-d[1], d[0]]); G.strut([*(np.array(c) + (d - e_ * .41) * r0), z + 1.35], [*(np.array(c) + (d + e_ * .41) * r0), z + 1.35], .16, .14, L['copper'], C)
    zl = zb + (zh - zb) * .16
    for j in range(8): d = np.array([math.cos(j * math.pi / 4), math.sin(j * math.pi / 4)]); G.quad(*[[*(np.array(c) + d * 2.35 + np.array([-d[1], d[0]]) * x), z] for x, z in ((-.42, zl), (.42, zl), (.42, zl + 2.4), (-.42, zl + 2.4))], L['plaster'], srgb('#16201c'))
    G.noir(); G.tube([*c, zh - .5], [*c, zh + 3.2], .08, L['copper'], C, 6); G.lathe([*c, 0], [(0, zh), (.42, zh + .45), (0, zh + .9)], L['copper'], C, 10); G.box([*c, zh + 2.4], [.9, 0, 0], [0, .05, 0], [0, 0, .5], L['copper'], C)
    for V3, nn, t_, ar, pc in P0:                                                              # verrière sud ondulée : verre et arcs d'acier blanc
        if nn[2] > .1: verre(G, V3, nn, t_, ar)
    for q in np.linspace(0, 1, 9): o = np.array([77512.5, 73912.]) * (1 - q) + np.array([77500.5, 73880.]) * q - (OX, OY); z = float(hf(*(o + (OX, OY)))); G.tube([*o, z], [*o, z + 6.2], .13, L['plaster'], srgb('#8f979d'), 8)
    for i in range(1, len(geom)):                                                              # abris des quais : dalle sur poteaux, sous-face de bois
        V = volume(geom[i]); R = np.concatenate([f[0][f[2].ravel()] for f in V if f[1][2] > .1]); m0 = R[:, :2].mean(0); ax = np.linalg.svd(R[:, :2] - m0, full_matrices=False)[2][0]; pf = np.polyfit((R[:, :2] - m0) @ ax, R[:, 2], 1); zd = lambda P: np.polyval(pf, (np.asarray(P)[..., :2] - m0) @ ax)     # toit redressé : une seule pente douce
        for f_ in V:
            V3, nn, t_, ar, pc = f_
            if nn[2] > .1: V3 = np.c_[V3[:, :2], zd(V3)]; nn = np.array([0, 0, 1.]); G.add(V3, nn, V3[:, :2], L['plaster'], srgb('#a8adaf'), t_, .7); G.lum(.35, .26, .14); G.add(V3 - (0, 0, .45), -nn, V3[:, :2], L['plaster'], srgb('#b07a45'), t_[:, ::-1], .8); G.noir()
        for q in shapely.get_parts(foot[i]):
            c_ = np.asarray(shapely.orient_polygons(q).exterior.coords)[:, :2] - (OX, OY); [G.quad([*A, zd(A) - .45], [*B, zd(B) - .45], [*B, zd(B)], [*A, zd(A)], L['plaster'], srgb('#6d757a')) for A, B in zip(c_[:-1], c_[1:])]
            r = q.minimum_rotated_rectangle.exterior.coords; e = max(((np.array(r[j]), np.array(r[j + 1])) for j in range(4)), key=lambda e: np.hypot(*(e[1] - e[0]))); L_ = np.hypot(*(e[1] - e[0])); d = (e[1] - e[0]) / L_; cc = np.array(q.centroid.coords[0])
            for x in np.arange(-L_ / 2 + 4, L_ / 2 - 2, 9.):
                o = cc + d * x
                if q.contains(shapely.Point(o)): z = float(hf(*o)); G.tube([*(o - (OX, OY)), z], [*(o - (OX, OY)), zd(o - (OX, OY)) - .3], .16, L['plaster'], srgb('#566066'), 8)
def verre(G, V3, nn, t, ar, tint='#a9c4cc', pas=2.0, lum=(.28, .26, .2)):
    """Pan de verrière : verre clair et trame d'acier."""
    from i_ville import verriere; verriere(G, (V3, nn, t, ar, None), pas, srgb(tint), srgb('#d5dadc'), lum, .1, .15)
def alfa(G, hf, geom, foot, **k):
    """Hôtel Alfa, place de la Gare (1932) : pierre, balcons de fer forgé, comble d'ardoise bleue, tourelles."""
    classique(G, hf, volume(geom[0]), foot, ('ashlar', '#c6ad82'), ((5.2, 2.6, 3.8, 1, 0), (3.8, 1.5, 2.7, 0, 2), (3.7, 1.5, 2.6, 0, 2), (3.7, 1.5, 2.6, 0, 2), (3.6, 1.2, 2.1, 0, 0)), 3.1, '#d5c096', '#eceff0', socle=.9, band=(1, 4), dent=True, toit=('slate', srgb('#3f4d6b')))
def rotonde(G, hf, geom, foot, **k):
    """Rotondes de Bonnevoie (1875) : anciennes remises à locomotives, pierre blonde, hautes baies cintrées, lanterneau."""
    for i, ge in enumerate(geom): classique(G, hf, volume(ge), [foot[i]], ('oldwall', '#d2c09a'), ((7.5, 2.3, 4.6, 1, 0),), 4.4, '#dccba4', '#3a4146', socle=.8, band=(), porte=False, marge=.4, toit=('slate', srgb('#55595f')))
def pescatore(G, hf, geom, foot, **k):
    """Fondation Pescatore (1892) : château néo-Renaissance de pierre jaune et combles d'ardoise."""
    for i, ge in enumerate(geom): classique(G, hf, volume(ge), [foot[i]], ('ashlar', '#d3b880'), ((4.4, 1.5, 2.7, 1, 0), (4.2, 1.4, 2.6, 2, 0), (3.8, 1.3, 2.2, 0, 0)), 3.3, '#c4a066', '#efeadd', chaine=True, front={1: 'tri'}, toit=('slate', srgb('#4a4f5a')))
