"""Autres immeubles repères de la Cloche d'Or et du boulevard Royal, d'après les photos de clochedor.lu et de Paperjam."""
from facade import *
from i_centre import repere
def bloc(pts, z0, z1):
    """Prisme droit au format de volume() : pts en repère local, sens trigonométrique."""
    P = np.asarray(shapely.orient_polygons(Polygon(pts)).exterior.coords)[:-1]; n = len(P); v, t = tri(Polygon(P)); A = Polygon(P).area; o = []
    for z, s in ((z0, -1), (z1, 1)): V = np.c_[v, np.full(len(v), z)]; o.append((V, np.array([0, 0, float(s)]), t if s > 0 else t[:, ::-1], A, V[t[0]].mean(0)))
    for i in range(n): a, b = P[i], P[(i + 1) % n]; l = math.dist(a, b); V = np.array([[*a, z0], [*b, z0], [*b, z1], [*a, z1]]); o.append((V, np.array([(b - a)[1] / l, -(b - a)[0] / l, 0]), np.array([[0, 1, 2], [0, 2, 3]]), l * (z1 - z0), V[:3].mean(0)))
    return o
def deloitte(G, hf, geom, foot, **k):
    """D.Square, siège de Deloitte (P. Bretz, 2019) : tour blanche à trame carrée, percée d'une grande fenêtre urbaine."""
    KW = dict(mode='trame', fl=3.6, gf=4.6, bay=3.0, mur='#e9e7e1', fen_=(1.95, 2.25, .75), cadre='#2c3135', toit='#a9a8a3', acro='#e9e7e1')
    o = sorted(range(len(geom)), key=lambda i: -max(f[0][:, 2].max() for f in volume(geom[i])))
    for i in o[1:]: moderne(G, hf, volume(geom[i]), [foot[i]], **KW)
    i = o[0]; V = volume(geom[i]); H = max(f[0][:, 2].max() for f in V if f[3] > 250 and f[1][2] > .9); r = [np.array(c) - (OX, OY) for c in foot[i].minimum_rotated_rectangle.exterior.coords[:4]]
    if math.dist(r[0], r[1]) < math.dist(r[1], r[2]): r = r[1:] + r[:1]
    A, B, C, D = r; u = B - A; w = D - A; q = lambda s, t: A + u * s + w * t; g = float(np.median(hf(*np.array([c + (OX, OY) for c in r]).T))); n = round((H - g - 4.6) / 3.6); fl = (H - g - 4.6) / n; KW['fl'] = fl; b = max(2, n // 3); y0 = g + 4.6 + b * fl; y1 = H - max(2, round(n * .3)) * fl; L_ = math.dist(A, B); m = max(1, int((L_ - .5) / 3)); a = round(m * .33) / m; z = 1 - a
    R = lambda s0, s1: [q(s0, 0), q(s1, 0), q(s1, 1), q(s0, 1)]; print('   trou', round(y0 - g, 1), round(y1 - g, 1), 'toit', round(H - g, 1), 'largeur', round(L_ * (z - a), 1), flush=True)
    for pts, za, zb, bs in ((R(0, 1), min(f[0][:, 2].min() for f in V), y0, g), (R(0, a), y0, y1, y0 - 4.6), (R(z, 1), y0, y1, y0 - 4.6), (R(0, 1), y1, H, y1 - 4.6)):
        ft = [shapely.affinity.translate(Polygon(pts), OX, OY)]
        sol_ = hf if zb == y0 else (lambda e, n, z=za: np.full(np.shape(e), z) if np.ndim(e) else z)                    # les blocs hauts reposent sur le bloc du bas : leurs murs ne descendent pas au terrain
        moderne(G, sol_, bloc(pts, za, zb), ft, **{**KW, 'acro': '#e9e7e1' if zb == H else None}, base=bs)
    t = [f for f in V if f[0][:, 2].min() > H - .5]; t and toits(G, t, srgb('#a9a8a3'), 'plaster')
    d = np.array([*(u / np.linalg.norm(u)), 0]); nn = np.array([d[1], -d[0], 0]); up = np.array([0, 0, 1.])
    for c0, uu, no in ((q(.5, 0), d, nn), (q(.5, 1), -d, -nn)): G.lum(1.2); G.lettres('Deloitte.', np.array([*c0, H - 1.6]) + no * .12, uu, up, 1.5, L['plaster'], srgb('#15181a'), .15); G.noir()
def intesa(G, hf, geom, foot, **k):
    """Immeuble de bureaux blanc à grandes nervures verticales évasées sous la corniche."""
    V = volume(geom[0]); W, b = moderne(G, hf, V, foot, 'rideau', 3.6, 4.8, 1.55, '#eceae4', all_='#8d9295', allh=.8, cadre='#33393d', acro='#f2f0ea', rez=dict(all_=None, lit=.93)); K = srgb('#f2f0ea')
    for w in W:
        O, u, n, pg = w; a, z0, bb, z1 = pg.bounds; l = bb - a; p = P3(O, u, n); g = sol(hf, w)
        if l < 5 or z1 - g < 12 or z0 > g + 3: continue
        m = max(2, round(l / 3.1)); G.lum(.05)
        for s in np.linspace(a, bb, m + 1): G.strut(p(s, .35, g - .3), p(s, .35, z1 - 4), .42, .7, L['plaster'], K, .7, up=(*n, 0)); [G.strut(p(s, .35, z1 - 4), p(s + e, 1.15, z1), .36, .6, L['plaster'], K, .7, up=(*n, 0)) for e in (-.55, .55)]
        bandes(G, w, [z1 - .1], .7, 1.4, 'plaster', K); G.noir()
def royal20(G, hf, geom, foot, **k):
    """Royal20, boulevard Royal : façade de verre blanc à facettes ondulantes."""
    est = lambda w: (mi(w)[0] > 76915); moderne(G, hf, volume(geom[0]), foot, 'rideau', 3.5, 4.6, 1.5, '#dfe3e4', cadre='#e8eced', acro='#eef0f0', zones=[(est, dict(all_='#f3f5f5', allh=.45, lame=(1.5, .1, .28, '#f5f7f7'), lum=(.16, .16, .15)))])
