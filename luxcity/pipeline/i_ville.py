"""MUDAM, Fort Thüngen, Bibliothèque nationale, d'Coque : volumes officiels habillés d'après photos."""
from ico import *
PIERRE, VBL, MONT = srgb('#e2d3b4'), srgb('#8fc0cc'), srgb('#3f555c')
def verriere(G, f, pas, tint=VBL, mont=MONT, lum=(0, 0, 0), e=.09, rough=.12):
    """Pan de verre incliné : verre réfléchissant et trame de montants dans le plan de la face."""
    V, n, t, ar, pc = f; h = np.array([-n[1], n[0], 0.]); m = np.linalg.norm(h); x = h / m if m > 1e-3 else np.array([1., 0, 0]); y = np.cross(n, x); o = V[0]; uv = np.stack([(V - o) @ x, (V - o) @ y], -1); G.lum(*lum); G.add(V, n, uv, L['metal'], tint, t, rough); pg = shapely.union_all([Polygon(uv[k]).buffer(.01) for k in t]).buffer(0); G.lum(*(np.array(lum) * .3)); a0, b0, a1, b1 = pg.bounds; P = lambda c: o + x * c[0] + y * c[1] + n * .04; S = [shapely.LineString([(a, b0 - 1), (a, b1 + 1)]) for a in np.arange(math.ceil(a0 / pas) * pas, a1, pas)] + [shapely.LineString([(a0 - 1, b), (a1 + 1, b)]) for b in np.arange(math.ceil(b0 / pas) * pas, b1, pas)]
    for s in S + [shapely.LineString(c) for c in zip(list(pg.exterior.simplify(.05).coords)[:-1], list(pg.exterior.simplify(.05).coords)[1:])] if pg.geom_type == 'Polygon' else S:
        for g in shapely.get_parts(s.intersection(pg.buffer(.02))):
            if g.geom_type == 'LineString' and g.length > .3: G.strut(P(g.coords[0]), P(g.coords[-1]), e, e, L['plaster'], mont, .5, n)
    G.noir()
def mudam(G, hf, geom, foot, **k):
    """Musée d'art moderne (I. M. Pei, 2006) : pierre blonde aveugle, grande pyramide de verre à lanterne carrée, ailes vitrées, pavillon octogonal."""
    V = volume(geom[0]); LUM = np.array([.62, .58, .36])
    for f in V:
        v, n, t, ar, pc = f; z = v[:, 2]
        if n[2] > .985: G.noir(); G.add(v, n, v[:, :2], L['plaster'], srgb('#b9b1a0'), t, .9)
        elif n[2] > .1: verriere(G, f, 1.35 if ar > 4 else .9, lum=LUM * (1.1 if z.max() > 43 else .75))
        elif n[2] < -.1: G.add(v, n, v[:, :2], L['plaster'], PIERRE * .7, t)
    for w in murs(V, hf):
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; l = b - a; p = P3(O, u, n)
        if (z0 > 39.8 and l < 12) or (z1 > 50): v, t = tri(shapely.orient_polygons(pg)); verriere(G, (np.c_[O + u * v[:, :1], v[:, 1]], np.array([*n, 0]), t, pg.area, None), 1.3, lum=LUM * 1.2); continue
        G.lum(.1, .09, .06); G.mur(O, u, n, pg, L['ashlar'], PIERRE, rough=.9); G.noir(); lo = sol(hf, w)
        if l > 24 and z1 - lo > 8:                                                             # grand portail d'entrée et fentes biaises
            s = a + l * .22 if n[0] > .3 else b - l * .25
            G.lum(.9, .8, .45); G.box(p(s, .05, lo), [*(u * 5.2), 0], [*(n * .06), 0], [0, 0, 8.6], L['plaster'], srgb('#d8c79c'), .8, 'k'); G.noir(); [G.fen(p(s + e, .16, lo + .1 + j * 4.1), n, 3.1, 4.0, 3, '#e2d3b4', '#3f4a4e', .95) for e in (-3.4, 0, 3.4) for j in (0, 1)]
            [G.box(p(s + e, .5, lo - .3), [*(u * .5), 0], [*(n * .55), 0], [0, 0, 9.6], L['ashlar'], PIERRE, .9) for e in (-5.7, 5.7)]; G.box(p(s, .5, lo + 8.6), [*(u * 6.2), 0], [*(n * .55), 0], [0, 0, 1.1], L['ashlar'], PIERRE, .9)
    zt = max(f[0][:, 2].max() for f in V); q = max(V, key=lambda f: f[0][:, 2].max())[0]; c = q[q[:, 2] > zt - .5][:, :2].mean(0); G.lum(.2); G.tube([*c, zt - .3], [*c, zt + 3.4], .07, L['metal'], ACIER, 6, r1=.02); G.noir()
    # lanterne carrée au sommet de la pyramide, vitrée
    for a in range(4):
        d = np.array([math.cos(a * math.pi / 2 + .785), math.sin(a * math.pi / 2 + .785)]); e = np.array([-d[1], d[0]]); r = 2.1; A, B = c + d * r - e * r, c + d * r + e * r; v = np.array([[*A, zt - 6], [*B, zt - 6], [*B, zt + .6], [*A, zt + .6]]); verriere(G, (v, np.array([*d, 0]), np.array([[0, 1, 2], [0, 2, 3]]), 20, None), 1.05, lum=LUM * 1.5); v = np.array([[*A, zt + .6], [*B, zt + .6], [*c, zt + 2.6]]); nn = np.cross(v[1] - v[0], v[2] - v[0]); verriere(G, (v, nn / np.linalg.norm(nn), np.array([[0, 1, 2]]), 5, None), 1.05, lum=LUM * 1.2)
    G.coeur(foot[0], 26, 33, 7)
def thungen(G, hf, geom, foot, **k):
    """Fort Thüngen (1732) : réduit de pierre blonde, trois tours rondes coiffées de glands dorés."""
    V = volume(geom[0]); PB = srgb('#d9c48f'); toits(G, V, srgb('#8f8a6a'), 'grass', pente=('oldwall', PB * .8), rough=1.)
    for w in murs(V, hf):
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; p = P3(O, u, n); G.lum(.10, .08, .04); G.mur(O, u, n, pg, L['oldwall'], PB, rough=1.); lo = sol(hf, w); l = b - a
        if l > 4: [G.quad(p(s - .3, .03, z), p(s + .3, .03, z), p(s + .3, .03, z + 1.1), p(s - .3, .03, z + 1.1), L['plaster'], NOIR) for z in (z1 - 2.6,) for s in np.arange(a + 2, b - 1, 3.4)]
    for e, m_, r in ((77901.3, 75753, 5.6), (77916.2, 75738, 5.6), (77911.5, 75748, 3.4)):
        g = float(hf(e, m_)); o = [e - OX, m_ - OY, 0]; z1 = max([f[0][:, 2].max() for f in V if f[1][2] > .1 and np.hypot(*(f[4][:2] - np.array(o[:2]))) < r * .9] + [g + 9.5]); G.lum(.16, .13, .07); G.lathe(o, [(r * 1.06, g - 2), (r, g + 3), (r * .985, z1 - 3.4), (r * 1.08, z1 - 3.0), (r * 1.08, z1 - 2.6), (r, z1 - 2.5), (r, z1), (r * 1.09, z1 + .15), (r * 1.09, z1 + .6), (r * .98, z1 + .7), (.8, z1 + 2.5), (0, z1 + 2.6)], L['oldwall'], PB, 32, 1.)
        for i in range(12): a = i * math.pi / 6; d = np.array([math.cos(a), math.sin(a)]); t = np.array([-d[1], d[0]]); q = lambda s, z: np.array([*(np.array(o[:2]) + d * (r * 1.012) + t * s), z]); G.noir(); G.quad(q(-.32, z1 - 1.9), q(.32, z1 - 1.9), q(.32, z1 - .6), q(-.32, z1 - .6), L['plaster'], NOIR, None, .9)
        G.lum(.8, .55, .12); G.lathe(o, [(.25, z1 + 2.4), (.62, z1 + 2.8), (.72, z1 + 3.3), (.5, z1 + 3.5), (.55, z1 + 3.7), (.4, z1 + 4.5), (0, z1 + 5.0)], L['metal'], srgb('#e0ac2e'), 14, .25); G.noir()
    G.coeur(foot[0], 14, 26, 1.5)
def bnl(G, hf, geom, foot, **k):
    """Bibliothèque nationale (Bolles + Wilson, 2019) : béton rouge en patchwork, proue haute, socle de gabions, cadres de fenêtres blancs."""
    V = volume(geom[0]); r = np.random.default_rng(12); RG = [srgb(c) for c in ('#b5423a', '#a63a34', '#c04a40', '#93332f', '#b04d45', '#86393a')]; toits(G, V, srgb('#77746a'), 'plaster', pente=('metal', srgb('#aab4b8')), rough=.9)
    for w in murs(V, hf):
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; l = b - a; p = P3(O, u, n); lo = max(sol(hf, w), z0 - .5); G.noir()
        if l < 1.2 or z1 - z0 < 2.2: G.mur(O, u, n, pg, L['plaster'], RG[1], rough=.9); continue
        est = pg.area > 250 and (O + u * (a + b) / 2)[0] + OX > 79815; ent = est and n[0] > .5 and n[1] < -.2; zg = lo + 7.6 if z1 - lo > 11 and not est else lo; zg = z1 if z1 - lo < 11 and z0 < lo + 1 and l > 15 else zg      # gabions en bas, rouge en haut
        for g in shapely.get_parts(pg.intersection(box(a - 1, -50, b + 1, zg))):
            if g.geom_type == 'Polygon' and g.area > .2: G.mur(O, u, n, g, L['rubble'], srgb('#b89a6c'), .25 if zg < z1 else 0, 1.)
        if zg < z1 and not est: bandes(G, w, [zg - .1], .15, .3, 'plaster', srgb('#8f7a58'))
        z = zg
        while z < z1:                                                                          # panneaux préfabriqués de longueurs et de rouges variés
            h = float(r.choice([1.7, 2.3, 3.1])); s = a - r.uniform(0, 4)
            while s < b:
                d = float(r.choice([2.4, 3.6, 5.2, 7.5]))
                for g in shapely.get_parts(pg.intersection(box(s, z, s + d - .03, z + h - .03))):
                    if g.geom_type == 'Polygon' and g.area > .05: G.lum(.05, .012, .01); G.mur(O, u, n, shapely.orient_polygons(g), L['plaster'], RG[r.choice(6, p=[.3, .22, .2, .1, .1, .08])] * r.uniform(.9, 1.08), .03, .95)
                s += d
            z += h
        G.noir(); G.mur(O, u, n, pg, L['plaster'], NOIR); pb = pg.buffer(-.5)
        def cadre(s, y, w_, h_, vit=None):
            if not pb.contains(box(s, y, s + w_, y + h_)): return
            for q, x, hw, z_, hh in ((0, s + w_ / 2, w_ / 2, y, .35), (0, s + w_ / 2, w_ / 2, y + h_ - .35, .35), (0, s + .18, .18, y, h_), (0, s + w_ - .18, .18, y, h_)): G.lum(.2); G.box(p(x, .3, z_), [*(u * hw), 0], [*(n * .32), 0], [0, 0, hh], L['plaster'], BLANC, .7, 'k')
            G.noir(); m = max(1, round((w_ - .7) / 1.7)); d = (w_ - .7) / m; [G.fen(p(s + .35 + (i + .5) * d, .2, y + .35), n, d - .04, h_ - .7, 3, '#e8eaec', '#2c2f33') for i in range(m)]
        if ent:                                                                                # façade du tram : grand retrait blanc triangulaire et verrière d'entrée
            T = Polygon([(a + 1, lo), (b - 1.5, lo), (b - 1.5, lo + 6.2), (a + 1, lo + 11.2)]).intersection(pg); G.lum(.75, .72, .66); G.mur(O, u, n, T, L['plaster'], BLANC, .12, .7); G.noir(); m = max(2, round(l * .55 / 2.4))
            for i in range(m): s = a + l * .22 + i * 2.4; [G.fen(p(s + 1.2, .25, lo + .1 + j * 3.1), n, 2.32, 3.0, 3, '#2a2d30', '#2a2d30', .95) for j in range(2) if T.buffer(-.1).contains(box(s, lo + .15 + j * 3.1, s + 2.3, lo + 3 + j * 3.1))]
            for i in range(24):
                for j in range(9):
                    s, y = b - 13.6 + i * .5, lo + .2 + j * .62
                    if (i + j * 3) % 4 < 2 and s > a: G.quad(p(s, .16, y), p(s + .46, .16, y), p(s + .46, .16, y + .58), p(s, .16, y + .58), L['plaster'], srgb('#6d6a68') if (i * 7 + j) % 3 else srgb('#a5a19c'), None, .8)
            for q in range(3): cadre(b - 22 + q * 5.8 - q % 2, lo + 13 + (q % 2) * 1.2, 4.6, 2.6)
            for q in range(6): cadre(b - 14 + q * 1.7, z1 - 5.2, 1.05, 2.4)
        else:
            for y in np.arange(zg + 1.2, z1 - 2.8, 3.7):                                       # longs bandeaux et fenêtres carrées
                if l > 40: L_ = l * r.uniform(.45, .62); cadre(a + l * .08, y, L_, 2.7); [cadre(a + l * .08 + L_ + 5 + i * r.uniform(6, 8), y, float(r.choice([1.8, 3.2, 4.2])), 2.4) for i in range(4)]
                elif l > 7: [cadre(a + 1 + i * 5.4 + r.uniform(0, 1.4), y, float(r.choice([1.6, 2.6, 3.8])), 2.4) for i in range(int(l / 5.4))]
        G.lum(.25); bandes(G, w, [z1 - .22], .24, .16, 'plaster', BLANC) if zg < z1 else None; G.noir()
    G.coeur(foot[0], 45, 60, 2)
def coque(G, hf, geom, foot, **k):
    """d'Coque (R. Taillibert, 2002) : coques nervurées gris argent en coquillage, longs vitrages arqués."""
    for ge in geom:
        V = volume(ge); som = {}; hz = [f for f in V if f[1][2] > .12]
        for v, n, t, ar, pc in hz:
            for q in v: som.setdefault(tuple(np.round(q, 1)), []).append(n * ar)
        for v, n, t, ar, pc in hz:
            N = np.array([sum(q_ for q_ in som[tuple(np.round(q, 1))] if q_ @ n > .8 * np.linalg.norm(q_)) for q in v]); N /= np.linalg.norm(N, axis=1)[:, None]; G.noir(); G.add(v, N, v[:, :2], L['plaster'], srgb('#a9b0b4'), t, .42)
        for f in V:
            if f[1][2] < -.1: G.add(f[0], f[1], f[0][:, :2], L['plaster'], srgb('#c9b08a'), f[2], .7)
        for w in murs(V, hf):
            O, u, n, pg = w; a, z0, b, z1 = pg.bounds; lo = max(sol(hf, w), z0); G.noir(); G.mur(O, u, n, pg, L['plaster'], srgb('#27323a'), rough=.4)
            if b - a > 1.2 and z1 - lo > 2.2: vitrage(G, w, lo + .05, z1, 2.6, 1.8, None, trim='#d5d9db', frame='#c9ced1', out=.12); lames(G, w, 3.6, .22, .4, 'plaster', BLANC)
            r_ = pg.exterior
            for q0, q1 in zip(list(r_.coords)[:-1], list(r_.coords)[1:]):
                if min(q0[1], q1[1]) > lo + 1.6 and abs(q1[0] - q0[0]) > .4: p = P3(O, u, n); G.lum(.3); G.strut(p(q0[0], .3, q0[1]), p(q1[0], .3, q1[1]), .8, .6, L['plaster'], BLANC, .5)
        G.noir()
