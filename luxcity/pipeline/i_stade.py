"""Stade de Luxembourg (gmp, 2021) et P+R voisin : façade en losanges pliés, toiture, mâts, tribunes, pelouse ; parking en métal déployé."""
from ico import *
TURQ, ROUGE, BLC = np.array([.10, 1.0, .95]), np.array([1., .07, .05]), np.array([1., .98, .93])
def teinte(x):
    """Éclairage aux couleurs du Luxembourg, d'après les photos de nuit : turquoise, rouge, blanc."""
    K = [(0, TURQ), (.30, TURQ), (.46, ROUGE), (.64, ROUGE), (.78, BLC), (.90, BLC), (1, TURQ)]
    return np.array([np.interp(x, [k for k, _ in K], [c[i] for _, c in K]) for i in range(3)])
def stade(G, hf, **k):
    F = Rep((76005.4, 71315.2), (76169.7, 71292.8)); Lg, Wd = 165.8, 135.5; Z0, H_ = 13.5, 3.5; ZT = Z0 + 3 * H_; ALU = srgb('#d3d7da')
    for ci, (O, u, n, l) in enumerate(F.cotes(0, 0, Lg, Wd)):
        p = P3(O, u, n); m = round(l / 7.53); w = l / m; long = ci % 2 == 0; col = (lambda s: teinte(s / l)) if long else (lambda s: BLC)
        for i in range(m):                                                                   # losanges bombés, sombres la nuit
            for j in range(3):
                x, z = (i + .5) * w, Z0 + (j + .5) * H_; a, b = w / 2 - .30, H_ / 2 - .10; G.lum(col(x) * .10)
                q = [p(x - a, .55, z), p(x + a, .55, z), p(x, -.05, z + b), p(x, -.05, z - b)]; G.quad(q[0], q[1], q[2], q[2], L['plaster'], ALU, [(0, 0), (w, 0), (w / 2, 2), (w / 2, 2)], .55); G.quad(q[3], q[3], q[1], q[0], L['plaster'], ALU * .97, [(w / 2, 0), (w / 2, 0), (w, 2), (0, 2)], .55)
        for i in range(m + 1):                                                               # losanges en creux, éclairés par l'arrière
            for j in range(4):
                x, z = i * w, Z0 + j * H_; a, b = w / 2 - .22, H_ / 2 - .08; c = col(x)
                for sg in (1, -1):
                    if (j == 3 and sg > 0) or (j == 0 and sg < 0): continue
                    for sd in (1, -1):
                        if (i == 0 and sd < 0) or (i == m and sd > 0): continue
                        T_ = np.array([p(x + sd * a, -.15, z), p(x, -.95, z), p(x, -.10, z + sg * b)]); mid = (T_[0] + T_[2]) / 2; N = np.cross(T_[1] - T_[0], T_[2] - T_[0]); N = N / np.linalg.norm(N); N = N if N[:2] @ n > 0 else -N; G.em = np.array([c * 3.7, c * .95, c * 3.0, c * 2.4]); G.add([T_[0], T_[1], T_[2], mid], N, [(0, 0), (3, 0), (3, 1.6), (1.5, .8)], L['plaster'], ALU * 1.02, [0, 1, 3, 1, 2, 3], .5)
        G.noir()
        for i in range(m + 1):                                                               # câbles et nœuds
            for j in range(6):
                for sd in (1, -1):
                    if not (i + j) % 1 and 0 <= i * w + sd * w / 2 <= l + .01:
                        a, b = (p(i * w + w / 2 * (j % 2) * sd, .02, Z0 + j * H_ / 2), p(i * w + w / 2 * ((j + 1) % 2) * sd, .02, Z0 + (j + 1) * H_ / 2)); G.strut(a, b, .07, .05, L['metal'], srgb('#3b4046'), .5, (*n, 0))
            for j in range(4): c = p(i * w, .1, Z0 + j * H_); t = np.arange(8) / 8 * 6.283; G.lum(col(i * w) * .6); G.add(c + np.outer(np.cos(t), [*u, 0]) * .2 + np.outer(np.sin(t), [0, 0, .2]), [*n, 0], np.c_[np.cos(t), np.sin(t)], L['metal'], BLANC, [k for q in range(1, 7) for k in (0, q, q + 1)], .5)
        for z0, z1, o in ((Z0 - .38, Z0 - .02, .25), (ZT, ZT + .34, .3)): G.lum(col(l / 2) * .06); G.box(p(l / 2, o - .3, z0), np.array([*u, 0]) * (l / 2 + .3), np.array([*n, 0]) * .3, [0, 0, z1 - z0], L['metal'], srgb('#bfc5ca'), .6)
        for a in range(0, m):                                                                # paroi claire derrière les panneaux, avec la lumière qui s'y étale
            c = col((a + .5) * w); G.em = np.array([c * 1.5, c * 1.5, c * .8, c * .8]); G.quad(p(a * w, -1.7, Z0), p(a * w + w, -1.7, Z0), p(a * w + w, -1.7, ZT), p(a * w, -1.7, ZT), L['plaster'], BEIGE)
            c = BLC * [1, .9, .72]; G.em = np.array([c * .2, c * .2, c * 1.1, c * 1.1]); G.quad(p(a * w + w, .25, Z0 - .38), p(a * w, .25, Z0 - .38), p(a * w, -1.9, Z0 - .38), p(a * w + w, -1.9, Z0 - .38), L['plaster'], srgb('#d8d2c4'))
        gl = float(np.median(hf(*np.array([p(s, .5, 0)[:2] + (OX, OY) for s in np.linspace(2, l - 2, 30)]).T))) ; zb = Z0 - .4
        for a in range(0, m):                                                                # socle en béton beige : portes, baies vitrées, consoles et panneaux d'entrée
            s0 = a * w; c = BLC * [1, .86, .62]; k = (a * 5 + ci * 3) % 8; hol = k in (1, 2, 4, 6); y = -1.9; G.em = np.array([c * .35, c * .35, c * .95, c * .95])
            if not hol: G.quad(p(s0, y, gl - .6), p(s0 + w, y, gl - .6), p(s0 + w, y, zb), p(s0, y, zb), L['plaster'], BEIGE)
            else:
                e0, e1, zt = s0 + .6, s0 + w - .6, gl + 3.25
                for x0, x1, y0, y1 in ((s0, e0, gl - .6, zb), (e1, s0 + w, gl - .6, zb), (e0, e1, zt, zb)): G.em = np.array([c * .5] * 2 + [c * .95] * 2); G.quad(p(x0, y, y0), p(x1, y, y0), p(x1, y, y1), p(x0, y, y1), L['plaster'], BEIGE)
                G.lum(c * .5); [G.quad(p(x, y - .8 * (q > 0), gl - .5), p(x, y - .8 * (q < 0), gl - .5), p(x, y - .8 * (q < 0), zt), p(x, y - .8 * (q > 0), zt), L['concrete'], BEIGE * .8) for x, q in ((e0, -1), (e1, 1))]; G.quad(p(e1, y, zt), p(e0, y, zt), p(e0, y - .8, zt), p(e1, y - .8, zt), L['concrete'], BEIGE * .8)
                if k in (1, 6): nb = 4; b = (e1 - e0) / nb; [G.fen(p(e0 + b * (q + .5), y - .6, gl + .12), n, b - .06, zt - gl - .15, 3, '#2a2d30', '#17191b', .9) for q in range(nb)]; G.noir(); G.quad(p(e0, y - .8, gl - .5), p(e1, y - .8, gl - .5), p(e1, y - .8, zt), p(e0, y - .8, zt), L['metal'], NOIR)
                else:
                    G.lum(c * .16); G.quad(p(e0, y - .8, gl - .5), p(e1, y - .8, gl - .5), p(e1, y - .8, zt), p(e0, y - .8, zt), L['metal'], srgb('#6f7478')); G.noir()
                    for x in np.arange(e0 + .2, e1 - .1, .42): G.box(p(x, y - .66, gl), np.array([*u, 0]) * .035, np.array([*n, 0]) * .035, [0, 0, zt - gl - .1], L['metal'], srgb('#aeb4b8'), .6)
                    G.noir(); G.box(p((e0 + e1) / 2, y + .09, gl + 3.4), np.array([*u, 0]) * 2.7, np.array([*n, 0]) * .07, [0, 0, .72], L['plaster'], NOIR, .4); G.lum(2.2); g_ = 1 + (a + ci * 5) % 14; G.lettres(f'{g_}   {chr(65 + (g_ * 2) % 24)}·{chr(66 + (g_ * 2) % 24)}', p((e0 + e1) / 2, y + .16, gl + 3.58), [*u, 0], [0, 0, 1], .36, L['plaster'], BLANC, .02)
            G.lum(BLC * .5); G.strut(p(s0 + .3, -1.9, zb - .28), p(s0 + .3, .05, zb - .28), .14, .26, L['metal'], BLANC); G.lum(3.6); G.box(p(s0 + .3, .1, zb - .52), np.array([*u, 0]) * .12, np.array([*n, 0]) * .1, [0, 0, .24], L['metal'], BLANC)
    G.noir()
    # --- toiture : anneau à quatre versants, annexe plate au sud
    c = np.array([F.st(q) for q in ((76030.6, 71347.9), (76154.2, 71331.8), (76164.5, 71410.5), (76040.9, 71426.6))]); s0, t0, s1, t1 = c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max(); ZE, ZI, e = 22.95, 25.8, .4; T0 = 16.1; TOLE = srgb('#e9ecef'); NEIGE = L['plaster']
    ext = [(e, T0), (Lg - e, T0), (Lg - e, Wd - e), (e, Wd - e)]; it = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
    for a in range(4):
        A, B, C_, D_ = ext[a], ext[(a + 1) % 4], it[(a + 1) % 4], it[a]; G.noir(); m = int(np.hypot(B[0] - A[0], B[1] - A[1]) / 7.5); lerp = lambda P, Q, k: np.array(P) + (np.array(Q) - P) * k
        for i in range(m):                                                                   # bacs acier : une bande par trame, joint debout entre deux
            q = [lerp(A, B, i / m), lerp(A, B, (i + 1) / m), lerp(D_, C_, (i + 1) / m), lerp(D_, C_, i / m)]; G.noir(); G.quad(F(*q[0], ZE), F(*q[1], ZE), F(*q[2], ZI), F(*q[3], ZI), NEIGE, TOLE * (1 if i % 2 else .97), None, .75); G.strut(F(*q[0], ZE + .06), F(*q[3], ZI + .06), .12, .12, NEIGE, TOLE, .7)
            G.lum(BLC * .85); G.quad(F(*q[1], ZE - .5), F(*q[0], ZE - .5), F(*q[3], ZI - .7), F(*q[2], ZI - .7), NEIGE, BLANC * .95, None, .8)
            a0, a1 = lerp(A, B, (i + .5) / m), lerp(D_, C_, (i + .5) / m); G.lum(BLC * .6); G.strut(F(*a0, ZE - 1.1), F(*a1, ZI - 1.1), .3, .9, NEIGE, BLANC); b_ = a0 + (a1 - a0) * .28; G.strut(F(*(a0 + (a1 - a0) * .2), 13.9), F(*b_, ZE - .9), .4, .5, NEIGE, BLANC)
        G.lum(BLC * .5); G.quad(F(*C_, ZI - 1), F(*D_, ZI - 1), F(*D_, ZI + .15), F(*C_, ZI + .15), NEIGE, BLANC); G.noir()
        # mâts inclinés vers la pelouse, trois lisses et projecteurs
        d = np.array([(0, 1), (-1, 0), (0, -1), (1, 0)][a]); l = np.hypot(C_[0] - D_[0], C_[1] - D_[1]); m = round(l / 7.5); top = lambda P, k: F(*(np.array(P) + d * 2.9 * k), ZI + 7.0 * k)
        for i in range(m + 1):
            P = lerp(D_, C_, i / m); G.lum(BLC * .8); G.strut(top(P, 0), top(P, 1.03), .30, .42, NEIGE, BLANC, .5); o = top(P, 1.0); dv = F.d(*d); x = F.d(-d[1], d[0]); G.noir(); G.box(o + dv * .35 + [0, 0, -.1], x * .42, dv * .16, [0, 0, .5], NEIGE, NOIR, .5); G.lum(4, 4, 3.8); G.quad(o + dv * .54 - x * .38 + [0, 0, -.06], o + dv * .54 + x * .38 + [0, 0, -.06], o + dv * .54 + x * .38 + [0, 0, .36], o + dv * .54 - x * .38 + [0, 0, .36], L['plaster'], BLANC)
        E0_, E1_ = np.array(D_) + d * 2.9, np.array(C_) + d * 2.9
        for k in (.78, .89, 1.0): P, Q = top(D_, k), top(C_, k); G.lum(BLC * .8); G.tube(P, Q, .11, NEIGE, BLANC, 6, .5)
    G.noir(); q = F.pg([(e, e), (Lg - e, e), (Lg - e, T0), (e, T0)]); G.dalle(q, 21.7, 22.3, L['plaster'], TOLE * .93, .8, bas=False)
    for s_, t_, a, b, h in ((22, 7, 4, 2.2, 1.6), (47, 8, 2.4, 1.6, 1.1), (71, 6.5, 5, 2.4, 1.9), (98, 9, 2, 1.6, 1.0), (124, 7.5, 3.6, 2, 1.5), (146, 8, 2, 1.5, 1.1)): G.box(F(s_, t_, 22.3), F.d(a / 2, 0), F.d(0, b / 2), [0, 0, h], L['metal'], srgb('#b7bcc0'))
    # --- tribunes : seize rangs, sièges rouges en haut, blancs au milieu, bleus en bas
    i0, i1, nr, zf, zh = 17.7, 5.4, 16, 7.1, 13.9; rec = lambda k: (k, T0 + k, Lg - k, Wd - k); BL = [srgb('#1f63ad'), srgb('#2f8fd0'), srgb('#16407a')]; RG = [srgb('#c0202a'), srgb('#a3171f'), srgb('#d2323a')]; SOL = srgb('#b5afa3')
    for r in range(nr):
        k0, k1 = i0 - (i0 - i1) * r / nr, i0 - (i0 - i1) * (r + 1) / nr; z0, z1 = zf + (zh - zf) * r / nr, zf + (zh - zf) * (r + 1) / nr; G.lum(BLC * .55)
        a, b = rec(k0), rec(k1); A = [(a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])]; B = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
        for q in range(4):
            P, Q, P1, Q1 = A[q], A[(q + 1) % 4], B[q], B[(q + 1) % 4]; G.quad(F(*Q, z0), F(*P, z0), F(*P1, z0), F(*Q1, z0), L['concrete'], SOL, n=[0, 0, 1]); G.quad(F(*Q1, z0), F(*P1, z0), F(*P1, z1), F(*Q1, z1), L['concrete'], SOL * .8)
            l = np.hypot(Q[0] - P[0], Q[1] - P[1]); dd = (np.array(Q) - P) / l; nn = np.array([-dd[1], dd[0]]); m = int(l / 1.22)
            for i in range(m):
                x = (i + .5) * l / m
                if abs((x - l / 2 + 7.5) % 15 - 7.5) < .75 or R.random() < .015: continue
                h = r / nr + R.normal(0, .13); c = RG[R.integers(3)] if h > .66 else BLANC if h > .38 else BL[R.integers(3)]; y = np.array(P) + dd * x - nn * (.3 * 1); y2 = y - nn * .14; w = l / m * .44; G.quad(F(*(y + dd * w), z0 + .3), F(*(y - dd * w), z0 + .3), F(*(y2 - dd * w), z0 + .86), F(*(y2 + dd * w), z0 + .86), L['plaster'], c, None, .5)
    a = rec(i0); A = [(a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])]; b = rec(i1); B = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]; c = rec(1.7); C = [(c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3])]
    for q in range(4): P, Q = A[q], A[(q + 1) % 4]; G.lum(BLC * .6); G.quad(F(*Q, 5.2), F(*P, 5.2), F(*P, zf + .05), F(*Q, zf + .05), L['concrete'], srgb('#c9c4b8')); P, Q, P1, Q1 = B[q], B[(q + 1) % 4], C[q], C[(q + 1) % 4]; G.quad(F(*Q, zh), F(*P, zh), F(*P1, zh), F(*Q1, zh), L['concrete'], SOL, n=[0, 0, 1])
    # --- terrain
    cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2; ZG = 5.62; G.lum(BLC * .5); G.quad(F(a[0], a[1], ZG - .06), F(a[2], a[1], ZG - .06), F(a[2], a[3], ZG - .06), F(a[0], a[3], ZG - .06), L['sidewalk'], srgb('#a7a5a0'))
    for i in range(20): x0, x1 = cx - 55 + i * 5.5, cx - 49.5 + i * 5.5; G.lum(BLC * .85); G.quad(F(x0, cy - 36.5, ZG), F(x1, cy - 36.5, ZG), F(x1, cy + 36.5, ZG), F(x0, cy + 36.5, ZG), L['lawn'], srgb('#6f9a4c' if i % 2 else '#5a843c'))
    def ligne(x0, y0, x1, y1): d_ = np.array([x1 - x0, y1 - y0]); l_ = np.hypot(*d_); e_ = d_ / l_ * .07; m_ = np.array([-e_[1], e_[0]]); q = [(x0, y0) - e_ - m_, (x1, y1) + e_ - m_, (x1, y1) + e_ + m_, (x0, y0) - e_ + m_]; G.lum(BLC * 1.1); G.quad(*[F(cx + p_[0], cy + p_[1], ZG + .02) for p_ in q], L['plaster'], BLANC)
    for x0, y0, x1, y1 in ((-52.5, -34, 52.5, -34), (-52.5, 34, 52.5, 34), (-52.5, -34, -52.5, 34), (52.5, -34, 52.5, 34), (0, -34, 0, 34)): ligne(x0, y0, x1, y1)
    for sg in (1, -1):
        for d_, y in ((16.5, 20.16), (5.5, 9.16)): ligne(sg * 52.5, -y, sg * (52.5 - d_), -y); ligne(sg * 52.5, y, sg * (52.5 - d_), y); ligne(sg * (52.5 - d_), -y, sg * (52.5 - d_), y)
        g = lambda x, y, z: F(cx + sg * (52.5 + x), cy + y, ZG + z)
        for q0, q1 in (((0, -3.66, 0), (0, -3.66, 2.44)), ((0, 3.66, 0), (0, 3.66, 2.44)), ((0, -3.66, 2.44), (0, 3.66, 2.44)), ((0, -3.66, 2.44), (2, -3.66, 0)), ((0, 3.66, 2.44), (2, 3.66, 0))): G.tube(g(*q0), g(*q1), .06, L['plaster'], BLANC, 6)
    t = np.linspace(0, 2 * math.pi, 41); [ligne(9.15 * math.cos(p_), 9.15 * math.sin(p_), 9.15 * math.cos(q_), 9.15 * math.sin(q_)) for p_, q_ in zip(t[:-1], t[1:])]
    for s_, t_, d in ((22, T0 + 22, (1, 1)), (Lg - 22, Wd - 22, (-1, -1))):                         # écrans géants
        d = F.d(*d) / math.sqrt(2); x = np.array([-d[1], d[0], 0]); o = F(s_, t_, 19); G.noir(); G.box(o, x * 5, d * .3, [0, 0, 5], L['plaster'], NOIR); G.lum(.5, .9, 1.6); G.quad(o + d * .32 + x * 4.7 + [0, 0, .25], o + d * .32 - x * 4.7 + [0, 0, .25], o + d * .32 - x * 4.7 + [0, 0, 4.7], o + d * .32 + x * 4.7 + [0, 0, 4.7], L['plaster'], srgb('#2b3a4e'))
    N, W, A = osm()                                                                            # parking de surface à l'est (emprises OpenStreetMap)
    for i, o, _, tg in A:
        if i in (1703817906, 1703817908): G.noir(); parking(G, hf, Polygon(o).buffer(0), F)
    G.noir()

def pr(G, hf, **k):
    """P+R Stade de Luxembourg (2023) : écrans verticaux en métal déployé sur quatre rangs, toiture nervurée sur poteaux, cages d'escalier en béton, galerie basse côté bus et tram."""
    F = Rep((75796., 71388.4), (75914.9, 71373.0)); Lg, Wd = F.L, 86.5; gl = 10.62; ZM = 25.0; GALV = srgb('#aab3b9'); LAMP_ = np.array([.86, 1., .92]); DK = [14.2, 17.8, 21.4]; TOP = 23.5
    for ci, (O, u, n, l) in enumerate(F.cotes(0, 0, Lg, Wd)):
        p = P3(O, u, n); U, N = np.array([*u, 0]), np.array([*n, 0]); m = round(l / 1.32); w = l / m; h = (ZM - gl - .5) / 4
        for i in range(m):
            for j in range(4):
                x, z = (i + .5) * w, gl + .5 + j * h; a = .16 * math.sin(i * 1.7 + j * 2.3) + .10 * (1 if (i + j) % 2 else -1); hw = w * .43; d0, d1 = .42 + a, .42 - a; t = GALV * R.uniform(.84, 1.08); G.lum(LAMP_ * (.34 if j < 3 else .14)); G.two(p(x - hw, d0, z + .06), p(x + hw, d1, z + .06), p(x + hw, d1, z + h - .08), p(x - hw, d0, z + h - .08), L['plaster'], t, [(x, z), (x + w, z), (x + w, z + h), (x, z + h)], .6)
        for i in range(m + 1): G.noir(); G.box(p(i * w, .3, gl + .3), U * .035, N * .09, [0, 0, ZM - gl - .2], L['plaster'], GALV * .8, .5, 'tb')
        for j in range(5): G.box(p(l / 2, .25, gl + .42 + j * h), U * l / 2, N * .07, [0, 0, .12], L['plaster'], GALV * .85, .5)
        for z in DK + [TOP]: G.lum(LAMP_ * .5); G.box(p(l / 2, -.5, z - .5), U * (l / 2 - .3), N * .28, [0, 0, .62], L['concrete'], srgb('#c4c5c2'))
        for z0, z1 in zip([gl] + DK, DK + [TOP]):                                              # intérieur éclairé derrière les écrans : plafond, fond, poteaux blancs
            c = LAMP_; G.em = np.array([c * .12, c * .12, c * .55, c * .55]); G.quad(p(0, -9, z0), p(l, -9, z0), p(l, -9, z1 - .5), p(0, -9, z1 - .5), L['concrete'], srgb('#6d6f6e')); G.lum(c * 1.2); G.quad(p(l, -.4, z1 - .5), p(0, -.4, z1 - .5), p(0, -9, z1 - .5), p(l, -9, z1 - .5), L['plaster'], srgb('#dfe2e0')); G.lum(c * .5); G.quad(p(0, -.4, z0 + .13), p(l, -.4, z0 + .13), p(l, -9, z0 + .13), p(0, -9, z0 + .13), L['asphalt_new'], srgb('#8b8d8c'))
            for s in np.arange(4, l - 2, 8): G.lum(c * .7); G.box(p(s, -1.5, z0), U * .18, N * .18, [0, 0, z1 - z0 - .4], L['plaster'], BLANC)
            for s in np.arange(1.6, l - 1.5, 2.55): z0 > gl and R.random() < .62 and G.PR.append([8, *p(s, -3.6, z0 + .15), math.atan2(n[1], n[0]), 1, R.random()])
        for z0, z1 in ((gl - .6, gl + .5),): G.noir(); G.quad(p(0, 0, z0), p(l, 0, z0), p(l, 0, z1), p(0, 0, z1), L['concrete'], BETON)
    q = F.pg([(.6, .6), (Lg - .6, .6), (Lg - .6, Wd - .6), (.6, Wd - .6)]); G.lum(LAMP_ * .3); G.dalle(q, TOP - .3, TOP + .1, L['asphalt_new'], srgb('#77797a'), bas=False)
    for t in np.arange(3, Wd - 3, 16.4):                                                         # dernier niveau : places peintes et voitures
        for s in np.arange(4, Lg - 4, 2.5): G.lum(LAMP_ * .5); G.quad(F(s - .06, t, TOP + .12), F(s + .06, t, TOP + .12), F(s + .06, t + 5, TOP + .12), F(s - .06, t + 5, TOP + .12), L['plaster'], BLANC); R.random() < .55 and G.PR.append([8, *F(s + 1.25, t + 2.5, TOP + .14), math.atan2(F.v[1], F.v[0]), 1, R.random()])
    r0, r1, r2, r3 = 5.2, 5.6, Lg - 5.2, Wd - 5.4; q = 7.2; A = [(r0, r1), (r2, r1), (r2, r3), (r0, r3)]; B = [(r0 + q, r1 + q), (r2 - q, r1 + q), (r2 - q, r3 - q), (r0 + q, r3 - q)]; TOLE = srgb('#c7cdd1')
    for i in range(4): G.noir(); a, b, c, d = A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]; G.quad(F(*a, 28.0), F(*b, 28.0), F(*c, 28.95), F(*d, 28.95), L['plaster'], TOLE * [.93, .97, 1, .95][i], None, .7); G.quad(F(*a, 27.55), F(*b, 27.55), F(*b, 28.02), F(*a, 28.02), L['metal'], srgb('#7e868c'))
    s0, t0, s1, t1 = B[0][0], B[0][1], B[2][0], B[2][1]; m = 13
    for i in range(m):                                                                          # longues nappes à faible pente, une noue sur deux
        x0, x1 = s0 + (s1 - s0) * i / m, s0 + (s1 - s0) * (i + 1) / m; z0, z1 = (28.95, 29.5) if i % 2 == 0 else (29.5, 28.95); G.quad(F(x0, t0, z0), F(x1, t0, z1), F(x1, t1, z1), F(x0, t1, z0), L['plaster'], TOLE * (1 if i % 2 else .93), None, .7); G.strut(F(x0, t0, z0 + .05), F(x0, t1, z0 + .05), .2, .12, L['metal'], TOLE * .8)
        z2 = max(z0, z1)
        for t, sg in ((t0, -1), (t1, 1)): P = [F(x0, t, 28.9), F(x1, t, 28.9), F(x1, t, z1 + .01), F(x0, t, z0 + .01)]; G.quad(*(P if sg < 0 else [P[1], P[0], P[3], P[2]]), L['metal'], TOLE * .8, n=F.d(0, sg))
    G.lum(LAMP_ * .9); G.quad(F(*A[3], 27.6), F(*A[2], 27.6), F(*A[1], 27.6), F(*A[0], 27.6), L['metal'], srgb('#8d9499'))
    for s in np.linspace(r0 + .4, r2 - .4, 9):
        for t in np.linspace(r1 + .4, r3 - .4, 6): G.lum(LAMP_ * .3); G.box(F(s, t, TOP), F.d(.13, 0), F.d(0, .13), [0, 0, 4.2], L['metal'], srgb('#5e676d'))
    for s0, s1, t0, t1, z1 in ((38.2, 46.8, -.05, 6.0, 29.7), (72.6, 80.8, -.05, 6.0, 29.7), (1.2, 5.4, 12.5, 17.8, 25.9), (46.5, 56.5, Wd - 5.2, Wd + .05, 25.9), (80, 90, Wd - 5.2, Wd + .05, 25.9), (Lg - 4.4, Lg - .8, 10, 15, 25.9)):        # cages d'escalier et d'ascenseur
        G.lum(.12, .11, .09); q = F.pg([(s0, t0), (s1, t0), (s1, t1), (s0, t1)]); G.dalle(q, gl, z1, L['concrete'], srgb('#d2c9b6'), bas=False); G.noir(); G.box(F((s0 + s1) / 2, (t0 + t1) / 2, z1), F.d((s1 - s0) * .32, 0), F.d(0, 1.1), [0, 0, .5], L['metal'], srgb('#4b5156'))
    # --- galerie basse, côté quais : dalle débordante, vitrines, panneaux clairs
    s0, s1 = 3.6, Lg + 9; ZL = 15.0; q = F.pg([(s0 - .4, -9.6), (s1, -9.6), (s1, .1), (s0 - .4, .1)]); G.lum(1.5, 1.35, 1.05); G.dalle(q, ZL - .1, ZL + .1, L['plaster'], srgb('#d9d6cd')); G.noir(); G.dalle(q, ZL + .02, ZL + .5, L['plaster'], srgb('#d8dadb'), .7, bas=False, cote=(L['plaster'], srgb('#f0f1f1')))
    O = F(s0, -6.4, 0)[:2]; u, n = F.u, -F.v; p = P3(O, u, n); l = s1 - s0 - 1; x = 0; i = 0; G.noir(); G.quad(p(0, -.5, gl - .4), p(l, -.5, gl - .4), p(l, -.5, ZL), p(0, -.5, ZL), L['plaster'], NOIR)
    for sg, x_ in ((-1, 0), (1, l)): G.lum(.25, .22, .16); P = [p(x_, 0, gl - .5), p(x_, -6.5, gl - .5), p(x_, -6.5, ZL), p(x_, 0, ZL)]; G.quad(*(P if sg > 0 else [P[1], P[0], P[3], P[2]]), L['concrete'], srgb('#ddd8cc'))
    while x < l - 3:
        w = [7.5, 4.6, 9.2, 5.2][i % 4]; w = min(w, l - x)
        if i % 2 == 0: G.lum(.5, .44, .32); G.quad(p(x, 0, gl - .5), p(x + w, 0, gl - .5), p(x + w, 0, ZL), p(x, 0, ZL), L['concrete'], srgb('#ddd8cc')); G.noir(); [G.box(p(x + k_, .01, gl), [*(u * .02), 0], [*(n * .012), 0], [0, 0, ZL - gl], L['metal'], srgb('#8f8b82')) for k_ in np.arange(0, w, 1.9)]
        else: k_ = max(2, round(w / 1.5)); [G.fen(p(x + (j + .5) * w / k_, .02, gl + .1), n, w / k_ - .05, ZL - gl - .35, 3, '#3a4a44', '#23302b', .95) for j in range(k_)]
        x += w; i += 1
    for s in np.arange(6, l, 11.5): G.noir(); G.tube(p(s, 2.7, gl), p(s, 2.7, ZL), .12, L['metal'], srgb('#5a6268'))
    G.lum(2.6); G.lettres('P+R  STADE DE LUXEMBOURG', p(l * .47, 3.24, ZL + .06), [*u, 0], [0, 0, 1], .34, L['plaster'], srgb('#33383d'), .03); BLEU = srgb('#0b4ea2')
    o = F(20, -1.0, 18.6); N = F.d(0, -1)
    G.noir(); G.box(o, F.d(2.3, 0), F.d(0, .12), [0, 0, 4.6], L['plaster'], BLEU, .4); G.lum(3.2); G.lettres('P+R', o + N * .13 + [0, 0, 1.5], F.d(1, 0), [0, 0, 1], 1.6, L['plaster'], BLANC, .05)
    for z in (.12, 4.4): G.box(o + N * .13 + [0, 0, z], F.d(2.2, 0), F.d(0, .02), [0, 0, .08], L['plaster'], BLANC)
    G.noir()

def drosbach(G, hf, geom, foot, **k):
    """Drosbach : tour ronde de verre sombre cerclée de bandeaux blancs, ailes rayonnantes à bandeaux."""
    for g, ft in zip(geom, foot):
        V = volume(g); toits(G, V, srgb('#8d9094'), 'concrete'); W_ = murs(V, hf); zt = max(f[0][:, 2].max() for f in V); G.coeur(ft, 5, min(zt, 30) - 4)
        for w in W_:
            O, u, n, pg = w; gl = sol(hf, w); a0, b0, a1, b1 = pg.bounds; G.mur(O, u, n, pg, L['plaster'], srgb('#24282c'), rough=.4); vitrage(G, w, max(gl + .3, b0), b1, 3.75, 1.9, 2.5, .7)
            bandes(G, w, np.arange(gl + 3.6, b1 - .6, 3.75), 1.0, .34, 'plaster', BLANC)
            if b1 > 45: bandes(G, w, [b1 - 1.2], 1.2, .5, 'plaster', srgb('#2b2f34'))
def chateau(G, hf, geom, foot, **k):
    """Château d'eau du Ban de Gasperich : cylindre blanc à résille ajourée."""
    for g, ft in zip(geom, foot):
        V = volume(g); z1 = max(f[0][:, 2].max() for f in V); c = np.array(ft.centroid.coords[0]) - (OX, OY); r = math.sqrt(ft.area / math.pi); z0 = float(hf(*(c + (OX, OY)))) - .5; G.lathe([*c, 0], [(r - .6, z0), (r - .6, z1 - .4), (0, z1 - .4)], L['plaster'], srgb('#8e9292'), 28); m = 20; h = 2 * math.pi * r / m
        for j in range(int((z1 - z0) / h)):
            for i in range(m):
                P = lambda a, z, q=r: np.array([*(c + q * np.array([math.cos(a), math.sin(a)])), z]); a = (i + .5 * (j % 2)) / m * 2 * math.pi; b = math.pi / m; z = z0 + (j + .5) * h
                if R.random() < .8: G.lum(.25); G.strut(P(a - b, z - h / 2), P(a + b * R.uniform(-.3, .3), z + h / 2), .5, .3, L['plaster'], BLANC, .6, (*(P(a, 0)[:2] - c), 0)); G.strut(P(a + b * R.uniform(-.3, .3), z + h / 2), P(a + b, z - h / 2), .5, .3, L['plaster'], BLANC, .6, (*(P(a, 0)[:2] - c), 0))
            G.lum(.2); G.lathe([*c, 0], [(r + .14, z0 + j * h - .18), (r + .14, z0 + j * h + .18)], L['plaster'], BLANC, 28)
        G.noir()
