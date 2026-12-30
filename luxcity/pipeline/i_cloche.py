"""Cloche d'Or Shopping Center (Fabeck, 2019) : socle à lames beiges et bronze décalées, angle de verre facetté, dômes bleutés, deux tours sombres, enseigne CLO CHE DOR."""
from ico import *
def cloche(G, hf, geom, foot, **k):
    F = Rep((76768.5, 72048.), (76935., 71897.5)); Lg, Wd = F.L, 120.5; V = volume(geom[0]); ft = foot[0]; NOI = srgb('#1b1c1e'); BGE = [srgb(c) for c in ('#b9a987', '#a99873', '#c6b897', '#8d7c5b', '#9c8b68')]; GRIS = srgb('#5f5b53'); VB = srgb('#5d87a0'); ZT = 24.0
    g = lambda s, t: float(hf(*(F(s, t, 0)[:2] + (OX, OY)))); r = np.random.default_rng(3)
    # --- toitures : végétalisée au centre, dômes de verre
    tri_, plats = [], []
    for f in V:
        n, t, ar, z = f[1], f[2], f[3], f[0][:, 2]; (tri_ if z.max() > 28.6 and z.max() < 36 and ar < 45 and n[2] > -.1 and (abs(n[2]) < .985 or ar < 6) and np.linalg.norm(f[0][0] - f[0][1:], axis=1).max() < 12 else plats).append(f)
    tour = [q for q in shapely.get_parts(shapely.union_all([Polygon(f[0][k_][:, :2]).buffer(.05) for f in plats if f[1][2] > .9 and f[0][:, 2].mean() > 60 for k_ in f[2]]))]; T_ = shapely.union_all(tour).buffer(.3)
    toits(G, [f for f in plats if f[0][:, 2].mean() < 40], srgb('#6d6a4c'), 'grass', rough=1.); vus = set()
    for f in tri_:
        n = f[1]; G.lum(np.array([.55, .75, .9]) * r.uniform(.5, 1.3)); G.add(f[0], n, f[0][:, :2] * .3, L['metal'], srgb('#9cc6dc') * r.uniform(.7, 1.2), f[2], .15); c = f[0]
        for a, b in zip(c, np.roll(c, -1, 0)):
            e = tuple(sorted((tuple(np.round(a, 1)), tuple(np.round(b, 1)))))
            if e not in vus: vus.add(e); G.lum(.35); G.strut(a, b, .14, .14, L['plaster'], srgb('#c9d3d8'), .5, n)
    G.noir()
    for O, u, n, pg in murs([f for f in plats]):                                                 # murs en retrait au-dessus du socle : bardage noir
        q = pg.intersection(box(-1e4, 23.4, 1e4, 40)); c = (pg.centroid.x * u + O) + n * .6
        if q.is_empty or q.area < 1 or T_.buffer(.5).contains(shapely.Point(c - n * 1.4)) and pg.bounds[3] > 40: continue
        for s in shapely.get_parts(q): s.geom_type == 'Polygon' and (G.mur(O, u, n, s, L['plaster'], NOI, rough=.6), lames(G, (O, u, n, s), 1.2, .05, .06, 'plaster', NOI * 1.7))
    # --- façades du socle
    for ci, (O, u, n, l) in enumerate(F.cotes(0, 0, Lg, Wd)):
        p = P3(O, u, n); U, N = np.array([*u, 0]), np.array([*n, 0]); gz = lambda s: float(hf(*(p(s, .8, 0)[:2] + (OX, OY)))); lo = min(gz(s) for s in np.linspace(0, l, 40)) - .6
        verre = lambda s: (ci == 0 and s < 26) or (ci == 3 and s > l - 58)                       # angle ouest : grande entrée facettée
        a, b = (26, l) if ci == 0 else (0, l - 58) if ci == 3 else (0, l); G.quad(p(a, 0, lo), p(b, 0, lo), p(b, 0, ZT), p(a, 0, ZT), L['plaster'], NOI, None, .5); G.quad(p(0, 0, ZT - 4.6), p(l, 0, ZT - 4.6), p(l, 0, ZT), p(0, 0, ZT), L['plaster'], NOI, None, .5)
        G.box(p(l / 2, -.1, ZT - .05), U * (l / 2 + .1), N * .25, [0, 0, .25], L['metal'], srgb('#77736a'), .6)
        baies = [(38, 50), (64, 78), (92, 104), (118, 131), (147, 164), (176, 188)] if ci == 0 else [(14, 26), (48, 62), (84, 96)] if ci in (1, 3) else [(20, 34), (60, 72), (100, 116), (150, 164), (190, 204)]
        gl0 = gz(l / 2); rg = [(ZT - 4.4, ZT - .25), (ZT - 8.6, ZT - 4.55), (max(gl0 + .4, ZT - 13.2), ZT - 8.75)]
        for q, (z0, z1) in enumerate(rg):                                                      # trois rangs de lames, joints et pieds décalés
            s = .2 + q * .7
            while s < l - .4:
                w = float(r.choice([1.1, 1.5, 2.2, 3.0])); w = min(w, l - .2 - s); m = s + w / 2; vide = r.random() < (.05 if q == 0 else .1 if q == 1 else .16) or (q > 0 and verre(m)) or (q == 2 and any(x0 - .5 < m < x1 + .5 for x0, x1 in baies)) or (ci == 0 and q == 0 and m > l - 31.5)
                if not vide:
                    d0 = r.choice([0, 0, .5, 1.1]) * (1 if q < 2 else .5); c = BGE[r.integers(5)] if r.random() < .9 else GRIS; h = z1 - z0 + d0; e = r.uniform(.12, .3); G.em = np.array([[.16, .13, .08]] * 4) * 1.0; G.box(p(m, e / 2, z0 - d0), U * (w / 2 - .05), N * (e / 2), [0, 0, h], L['plaster'], c, .55, 'k')
                    for x in np.arange(-w / 2 + .3, w / 2 - .1, .38): G.box(p(m + x, e + .012, z0 - d0), U * .03, N * .012, [0, 0, h], L['plaster'], c * .8, .6, 'ktb')
                s += w
        G.noir()
        for x0, x1 in baies:                                                                     # vitrines du rez-de-chaussée
            if verre((x0 + x1) / 2): continue
            m = round((x1 - x0) / 2.4); w = (x1 - x0) / m
            for i in range(m):
                gl = gz(x0 + (i + .5) * w); h1 = min(4.2, ZT - 9.2 - gl); G.fen(p(x0 + (i + .5) * w, .24, gl + .1), n, w - .06, h1, 3, '#141517', '#0f1011', .97); h1 + gl < ZT - 10 and G.fen(p(x0 + (i + .5) * w, .24, gl + h1 + .15), n, w - .06, ZT - 9 - gl - h1, 3, '#141517', '#0f1011', .97)
            G.lum(1.4, 1.2, .9); G.box(p((x0 + x1) / 2, 1.2, ZT - 8.95), U * (x1 - x0) / 2, N * 1.2, [0, 0, .3], L['plaster'], srgb('#2a2b2d')); G.noir()
        if ci in (0, 3):                                                                         # verre facetté incliné sous l'auvent noir
            x0, x1 = (0, 26) if ci == 0 else (l - 58, l); m = round((x1 - x0) / 3.0); w = (x1 - x0) / m; nz = 4; gl = gz((x0 + x1) / 2); z0, z1 = gl + .1, ZT - 4.6; zz = np.linspace(z0, z1, nz + 1); back = lambda j: -5.2 + 3.6 * j / nz
            cl = lambda s, o: s if not ((ci == 0 and s < -o) or (ci == 3 and s > l + o)) else (-o if ci == 0 else l + o)       # les deux pans se rejoignent dans l'angle
            Pt = lambda i, j: p(cl(x0 + (i - .5 * (j % 2)) * w, back(j)), back(j) + .35 * math.sin(i * 2.1 + j * 1.3), zz[j]); kk = 0
            for j in range(nz):
                for i in range(0, m + 1):
                    A, B, C, D_ = Pt(i, j), Pt(i + 1, j), Pt(i, j + 1), Pt(i + 1, j + 1); T = [(A, B, C), (B, D_, C)] if j % 2 else [(A, B, D_), (A, D_, C)]
                    for t in T:
                        nn = np.cross(t[1] - t[0], t[2] - t[0]); mm = np.linalg.norm(nn); kk += 1
                        if mm < .05: continue
                        noir_ = r.random() < .2; G.lum(0 if noir_ else np.array([1.0, 1.05, 1.0]) * r.uniform(.45, 1.3)); G.add(list(t), nn / mm if nn[:2] @ n > 0 else -nn / mm, [(0, 0), (3, 0), (1.5, 3)], L['plaster'], NOI * .8 if noir_ else srgb('#86b2cb') * r.uniform(.75, 1.15), [0, 1, 2], .1); G.lum(.25)
                        for a_, b_ in ((t[0], t[1]), (t[1], t[2])): G.strut(a_, b_, .1, .1, L['plaster'], srgb('#2d3338'), .5, (*n, .01))
            G.lum(.5, .55, .55); G.quad(p(x1, 0, z1), p(x0, 0, z1), p(cl(x0, -5.2), -5.2, z1), p(cl(x1, -5.2), -5.2, z1), L['metal'], NOI, None, .3); G.noir()
    # --- enseignes et écran
    sg = [(0, 194, 225), (1, 0, 34), (2, 191, 225), (3, 0, 33)]
    for ci, x0, x1 in sg:
        O, u, n, l = F.cotes(0, 0, Lg, Wd)[ci]; p = P3(O, u, n); U, N = np.array([*u, 0]), np.array([*n, 0]); x1 = min(x1, l); G.noir(); G.box(p((x0 + x1) / 2, .2, 19.6), U * (x1 - x0) / 2, N * .22, [0, 0, 11.1], L['plaster'], NOI * .8, .35)
        X = x0 + 7.2 if ci in (0, 2) else x1 - 8 if ci == 3 else 8
        for i, t in enumerate(('CLO', 'CHE', 'DOR')):
            for j, ch in enumerate(t): G.lum(3.4); G.lettres(ch, p(X + (j - 1) * 3.3, .44, 27.1 - i * 3.1), U, [0, 0, 1], 2.15, L['plaster'], BLANC, .12, font='DejaVu Sans')
        if ci in (0, 2):                                                                         # écran géant, image abstraite
            a, b = x0 + 14.2, x1 - .7; nx, nz = 24, 12
            for i in range(nx):
                for j in range(nz):
                    v = math.sin(i * .5 + j * .35) * .5 + .5; c = srgb('#1d2f86') * (1 - v) + srgb('#c02a78') * v; d = (i - 11) ** 2 / 40 + (j - 6) ** 2 / 9; c = c if d > 1 else srgb('#f3b23c') * (1.1 - d * .5); G.lum(3.2); G.quad(p(a + (b - a) * i / nx, .46, 20.3 + 9.6 * j / nz), p(a + (b - a) * (i + 1) / nx, .46, 20.3 + 9.6 * j / nz), p(a + (b - a) * (i + 1) / nx, .46, 20.3 + 9.6 * (j + 1) / nz), p(a + (b - a) * i / nx, .46, 20.3 + 9.6 * (j + 1) / nz), L['plaster'], np.clip(c, 0, .9), None, .4)
    G.noir()
    # --- tours : verre sombre, balcons filants gris clair, étage de transfert sur béquilles blanches
    for ft_ in tour:
        q = np.asarray(ft_.minimum_rotated_rectangle.exterior.coords)[:4]; c = q.mean(0); st = F.st(q + (OX, OY)); s0, t0, s1, t1 = st[:, 0].min(), st[:, 1].min(), st[:, 0].max(), st[:, 1].max(); zb, zt, fl = 28.4, 69.6, 3.17; m = int((zt - zb) / fl); fl = (zt - zb) / m
        G.dalle(F.pg([(s0 + .8, t0 + .8), (s1 - .8, t0 + .8), (s1 - .8, t1 - .8), (s0 + .8, t1 - .8)]), 23.6, zb, L['plaster'], NOI, bas=False)
        for ci, (O, u, n, l) in enumerate(F.cotes(s0, t0, s1, t1)):
            p = P3(O, u, n); U, N = np.array([*u, 0]), np.array([*n, 0])
            for i in range(round(l / 6)): a, b = i * l / round(l / 6), (i + 1) * l / round(l / 6); G.lum(.5); [G.strut(p(x, .1, zb - .3), p((a + b) / 2, .1, 23.7), .42, .42, L['plaster'], BLANC) for x in (a + .2, b - .2)]
            G.noir(); G.quad(p(0, 0, zb), p(l, 0, zb), p(l, 0, zt), p(0, 0, zt), L['plaster'], srgb('#2c2e31'), None, .5); vitrage(G, (O, u, n, box(0, zb, l, zt)), zb, zt, fl, 2.1, fl - .75, .35, trim='#33363a', frame='#26282b')
            for j in range(m + 1):                                                               # nez de dalle, balcons alternés
                z = zb + j * fl; G.noir(); G.box(p(l / 2, .3, z - .16), U * (l / 2 + .3), N * .3, [0, 0, .34], L['plaster'], srgb('#8b8a86'), .7)
                if j == m: continue
                k_ = 0; x = (j % 3) * 2.1
                while x < l - 4: w = [6.3, 8.4, 4.2][(k_ + j) % 3]; w = min(w, l - x); G.box(p(x + w / 2, .95, z - .14), U * w / 2, N * .75, [0, 0, .28], L['plaster'], srgb('#9a9994'), .7); G.box(p(x + w / 2, 1.66, z + .14), U * w / 2, N * .03, [0, 0, 1.0], L['metal'], srgb('#4b5258'), .3); x += w + [4.2, 2.1, 6.3][(k_ + ci) % 3]; k_ += 1
        G.dalle(F.pg([(s0, t0), (s1, t0), (s1, t1), (s0, t1)]), zt - .1, zt + .9, L['plaster'], srgb('#55575a')); G.dalle(F.pg([(s0 + 5, t0 + 5), (s1 - 5, t0 + 5), (s1 - 5, t1 - 5), (s0 + 5, t1 - 5)]), zt, 72.8, L['plaster'], srgb('#3c3e41'), bas=False)
    G.coeur(ft, 6, 19, 6.5)
