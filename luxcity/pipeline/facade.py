"""Façades des monuments : le volume officiel garde sa forme, la composition (étages, travées, baies, moulures) vient des photos.
classique() : pierre, fenêtres en creux, corniches. moderne() : murs-rideaux, bandeaux, trames percées."""
import pickle
from scipy.ndimage import map_coordinates
from ico import *

class Voisins:
    """Murs mitoyens : dit si un point est caché par un autre bâtiment."""
    def __init__(s): s.f = pickle.load(open(D + 'foot.pkl', 'rb')); s.t = shapely.STRtree(s.f); s.m = np.load(D + 'mns.npy').astype('f8') - OZ
    def __call__(s, p, z, soi):
        q = shapely.Point(p + np.array([OX, OY])); k = [i for i in s.t.query(q) if s.f[i].contains(q) and not any(s.f[i].equals(o) for o in soi)]
        return bool(k) and map_coordinates(s.m, [[(N1 - q.y) * 2 - .5], [(q.x - E0) * 2 - .5]], order=1, mode='nearest')[0] > z - .3
VOIS = None
def voisins():
    global VOIS; VOIS = VOIS or Voisins(); return VOIS

def percer(G, O, u, n, pg, trous, layer, tint, rough=1.0):
    """Mur plan percé, sans jonction en T : grille calée sur les ouvertures (s0, z0, s1, z1)."""
    a0, b0, a1, b1 = pg.bounds; hu = sorted({round(x, 3) for h in trous for x in (h[0], h[2])}); hv = sorted({round(x, 3) for h in trous for x in (h[1], h[3])}); n3 = np.array([n[0], n[1], 0.])
    def lines(lo, hi, q, mx):
        c = [lo] + [x for x in q if lo + .02 < x < hi - .02] + [hi]; o = [c[0]]
        for x in c[1:]:
            if x - o[-1] < .015: continue
            k = max(1, math.ceil((x - o[-1]) / mx)); s = o[-1]; o += [s + (x - s) * i / k for i in range(1, k + 1)]
        return np.array(o)
    U, V = lines(a0, a1, hu, 5.), lines(b0, b1, hv, 5.); f = lambda q: np.c_[O[0] + u[0] * q[:, 0], O[1] + u[1] * q[:, 0], q[:, 1]]; nu, nv = len(U), len(V); cu, cv = (U[1:] + U[:-1]) / 2, (V[1:] + V[:-1]) / 2; free = np.ones((nv - 1, nu - 1), bool)
    for h in trous: free[np.ix_((cv > h[1]) & (cv < h[3]), (cu > h[0]) & (cu < h[2]))] = False
    j, i = np.nonzero(free)
    if len(i) and pg.area < .995 * (a1 - a0) * (b1 - b0):
        bx = shapely.box(U[i], V[j], U[i + 1], V[j + 1]); shapely.prepare(pg); ins = shapely.contains(pg.buffer(.004), bx)
        for c in shapely.intersection(pg, bx[~ins]):
            for q in shapely.get_parts(c):
                if q.geom_type == 'Polygon' and q.area > 2e-3: v, t = tri(q); G.add(f(v), n3, v, layer, tint, t, rough) if len(t) else None
        i, j = i[ins], j[ins]
    if len(i): q = np.stack([j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i], -1); k, inv = np.unique(q, return_inverse=True); inv = inv.reshape(-1, 4); uv = np.stack([U[k % nu], V[k // nu]], -1); G.add(f(uv), n3, uv, layer, tint, inv[:, [0, 1, 2, 0, 2, 3]], rough)
def moulure(G, p, a, b, z, prof, layer, tint, rough=1.0):
    """Moulure horizontale : profil (saillie, hauteur) de a à b ; p = P3 du mur."""
    for (o0, h0), (o1, h1) in zip(prof[:-1], prof[1:]): G.quad(p(a, o0, z + h0), p(b, o0, z + h0), p(b, o1, z + h1), p(a, o1, z + h1), layer, tint, [(a, h0), (b, h0), (b, h1 + abs(o1 - o0)), (a, h1 + abs(o1 - o0))], rough)
    for s, sg in ((a, 1), (b, -1)):
        d = p(a, 0, 0) - p(b, 0, 0); d = d / np.linalg.norm(d) * sg; P = [p(s, o, z + h) for o, h in prof] + [p(s, 0, z + prof[0][1])]; G.add(P, d, [(o, h) for o, h in prof] + [(0, 0)], layer, tint, [k for i in range(1, len(P) - 1) for k in ((0, i, i + 1) if sg < 0 else (0, i + 1, i))], rough)
CORN = [(0, -.55), (.07, -.55), (.07, -.4), (.16, -.32), (.16, -.2), (.42, -.08), (.46, -.08), (.46, .08), (0, .12)]; BAND = [(0, 0), (.1, .04), (.1, .26), (0, .32)]; FIN = [(0, 0), (.06, .02), (.06, .14), (0, .17)]
def fronton(G, p, s, z, w, layer, tint, arc=False, d=.24, h=None):
    """Fronton triangulaire ou cintré au-dessus d'une baie."""
    h = h or w * .24; pts = [(s - w / 2, z), (s + w / 2, z)] + ([(s + w / 2 * math.cos(t), z + h * math.sin(t)) for t in np.linspace(.25, math.pi - .25, 7)] if arc else [(s, z + h)]); v = np.array(pts); n = p(0, 1, 0) - p(0, 0, 0)
    G.add([p(a, d, b) for a, b in v], n, v, layer, tint, [k for i in range(1, len(v) - 1) for k in (0, i, i + 1)])
    for a, b in zip(v, np.roll(v, -1, 0)): G.quad(p(b[0], 0, b[1]), p(b[0], d, b[1]), p(a[0], d, a[1]), p(a[0], 0, a[1]), layer, tint * 1.04)
def pignon(G, w, layer, tint, e=.45, d=.5, mini=1.5):
    """Rampants d'un pignon : couvertine le long des arêtes hautes inclinées."""
    O, u, n, pg = w; p = P3(O, u, n); c = np.asarray(shapely.orient_polygons(pg).exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        if a[0] - b[0] > .3 and math.hypot(*(a - b)) > mini and abs(a[1] - b[1]) > .15: G.strut(p(a[0], d / 2 - .1, a[1]), p(b[0], d / 2 - .1, b[1]), d, e, L[layer], tint, .9)
def couverture(G, V, toit, plat=None, sous=None, cuivre=None):
    """Toits : ardoise en pente, zinc à plat. cuivre(face) → vrai pour les parties de cuivre vert."""
    for V3, n, t, ar, pc in V:
        if abs(n[2]) < .1 or n[2] < 0 and sous is None: continue
        if n[2] < 0: G.add(V3, n, V3[:, :2], L['plaster'], sous, t); continue
        cu = cuivre is not None and cuivre((V3, n, t, ar, pc)); ly, c = ('copper', srgb('#6fae94')) if cu else toit if n[2] < .985 else (plat or ('metal', srgb('#6d7278'))); h = np.array([-n[1], n[0], 0.]); m = np.linalg.norm(h); h = h / m if m > 1e-3 else np.array([1., 0, 0]); G.add(V3, n, np.stack([V3 @ h, V3 @ np.cross(n, h)], -1), L[ly], c, t)
ARDOISE = ('slate', srgb('#474a52'))
def lucarne(G, w, cadre, joue, frame='#e8e6de'):
    O, u, n, pg = w; a, z0, b, z1 = pg.bounds; l = b - a; front = l > .75 and z1 - z0 > .8 and pg.area > .55 * l * (z1 - z0); percer(G, O, u, n, pg, [], *((L['ashlar'], cadre) if front else (L['slate'], joue)))
    if front: w_, h = min(l - .3, 1.5), min(pg.area / l - .3, 1.8); w_ > .4 and h > .45 and G.fen(P3(O, u, n)((a + b) / 2, 0, z0 + .16), n, w_, h, 6, cadre, frame)
def base_de(hf, W, zlo):
    """Niveau du rez-de-chaussée : médiane du terrain au pied des murs, pondérée par leur longueur."""
    z = [(sol(hf, w), w[3].bounds[2] - w[3].bounds[0]) for w in W if w[3].bounds[1] < zlo + 2 and w[3].bounds[2] - w[3].bounds[0] > 3]
    if not z: return zlo
    z.sort(); c = np.cumsum([l for _, l in z]); return z[int(np.searchsorted(c, c[-1] * .5))][0]
def classique(G, hf, V, foot, mur=('ashlar', '#c9ad7c'), et=((4.6, 1.7, 2.8, 1, 0), (4.2, 1.5, 2.6, 0, 0)), bay=3.3, trim=None, frame='#efeadd', socle=.95, band=(1,), corn=True, dent=False, chaine=False, pil=0, front={}, toit=ARDOISE, plat=None, cuivre=None, zones=(), base=None, lum=(.05, .042, .026), porte=True, jeu=.3, sill=.9, marge=.5, saute=None, refend=False, cadre=None):
    """et : étages (hauteur, largeur, hauteur de baie, type 0 droite / 1 cintrée / 2 croisée / 7 ogive, décor 0 / 1 volets / 2 balcon) ; le dernier se répète.
    zones : (condition(mur), réglages) pour une tour, un avant-corps… ; front : étage → 'tri' ou 'arc'. Renvoie les murs et le niveau du sol."""
    aig = [f for f in V if .012 < f[1][2] <= .1 and np.ptp(f[0][:, 2]) > 4 and f[3] < .8 * np.ptp(f[0][:, 2]) * max(np.hypot(*np.ptp(f[0][:, :2], 0)), .1)]                 # flèches presque verticales : de l'ardoise, pas du mur
    for V3, n, t, ar, pc in aig: h = np.array([-n[1], n[0], 0.]) / np.hypot(n[0], n[1]); G.add(V3, n, np.stack([V3 @ h, V3 @ np.cross(n, h)], -1), L[toit[0]], toit[1], t)
    V = [f for f in V if not any(f is q for q in aig)]
    W = murs(V, hf); zlo = min(f[0][:, 2].min() for f in V); b0 = base_de(hf, W, zlo) if base is None else base; vo = voisins(); couverture(G, V, toit, plat, srgb(mur[1]) * .8, cuivre)
    dft = dict(mur=mur, et=et, bay=bay, trim=trim, frame=frame, socle=socle, band=band, corn=corn, dent=dent, chaine=chaine, pil=pil, front=front, lum=lum, porte=porte, sill=sill, marge=marge, refend=refend, nu=False, dz=0., cadre=cadre)
    for w in W:
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; l = b - a; p = P3(O, u, n); s_ = dft
        for c, r in zones:
            if c(w): s_ = {**dft, **r}; break
        ly, ti = L[s_['mur'][0]], srgb(s_['mur'][1]) if isinstance(s_['mur'][1], str) else s_['mur'][1]; tr = ti * 1.07 if s_['trim'] is None else srgb(s_['trim']); lo = sol(hf, w); touche = z0 < lo + 1.
        if saute is not None and saute(w): continue
        if not touche and l < 3.4 and z1 - z0 < 4 and not s_['nu'] and s_ is dft: G.noir(); lucarne(G, w, tr, toit[1]); continue
        trous = []; por = []; ets = s_['et']
        if l > 1.5 and z1 - max(z0, lo) > 2 and not s_['nu']:
            nb = max(1, int((l - 2 * s_['marge'] + .3) / s_['bay'])); by = (l - 2 * s_['marge']) / nb; z = b0 + s_['dz']; k = 0
            while z - 3.2 > lo and touche: z -= ets[-1][0]; k -= 1
            bandz = []
            while z < z1 - 1.2:
                h, bw, bh, ty, fl = ets[min(max(k, 0), len(ets) - 1)]; k in s_['band'] and bandz.append(z); sl = min(s_['sill'], max(.25, h - bh - .7))
                for j in range(nb):
                    s = a + s_['marge'] + (j + .5) * by; pr = s_['porte'] and touche and k == 0 and j == nb // 2 and l > 9; ww, hh, zb, tt = (min(1.7, by - .5), min(3.0, h - .7), lo + .1, 5) if pr else (min(bw, by - .3), bh, z + sl, ty)
                    if ww < .45 or zb < lo + .35 and not pr: continue
                    if not pg.contains(box(s - ww / 2 - .1, zb + (.5 if pr else -.1), s + ww / 2 + .1, zb + hh + .12)) or vo(p(s, .7, 0)[:2], zb + hh / 2, foot): continue
                    trous.append((s - ww / 2, zb, s + ww / 2, zb + hh)); pr and por.append((s - ww / 2 - .2, s + ww / 2 + .2)); G.fen(p(s, 0, zb), n, ww, hh, tt, tr, '#3a2a20' if pr else s_['frame'], None, fl)
                    f_ = s_['front'].get(k)
                    if f_ and not pr: G.lum(s_['lum']); fronton(G, p, s, zb + hh + .26, ww + .7, L['ashlar'], tr, f_ == 'arc'); G.noir()
                z += h; k += 1
            G.lum(s_['lum'])
            for y in bandz: c = pg.intersection(shapely.LineString([(a - 1, y - .1), (b + 1, y - .1)])); [moulure(G, p, g.bounds[0], g.bounds[2], y - .22, BAND, L['ashlar'], tr) for g in shapely.get_parts(c) if g.length > .8 and y > lo + 2]
        G.lum(s_['lum']); percer(G, O, u, n, pg, trous, ly, ti)
        if l < .9 or s_['nu']: G.noir(); continue
        if touche and s_['socle'] and l > 1.2:                                                 # soubassement interrompu aux portes, posé sur la pente
            cuts = [a] + [x for d in sorted(por) for x in d] + [b]
            for x0, x1 in zip(cuts[::2], cuts[1::2]):
                if x1 - x0 < .15: continue
                m = max(1, int((x1 - x0) / 6)); e = np.linspace(x0, x1, m + 1); ze = np.array([float(hf(*(p(s, .5, 0)[:2] + (OX, OY)))) for s in e]) + s_['socle']
                if ze.max() > z1 - .5: continue
                for i in range(m): A, B, y0, y1 = e[i], e[i + 1], ze[i], ze[i + 1]; h = s_['socle'] + .7; G.quad(p(A, .09, y0 - h), p(B, .09, y1 - h), p(B, .09, y1), p(A, .09, y0), L['rustic'] if s_['refend'] else L['ashlar'], tr * .84, [(A, 0), (B, 0), (B, h), (A, h)]); G.quad(p(A, .09, y0), p(B, .09, y1), p(B, 0, y1 + .05), p(A, 0, y0 + .05), L['ashlar'], tr * .84)
        plat_ = pg.intersection(shapely.LineString([(a, z1 - .06), (b, z1 - .06)])).length > .8 * l
        if s_['corn'] and l > 1. and z1 - max(z0, lo) > 2.2:
            if plat_:
                moulure(G, p, a - .02, b + .02, z1, CORN, L['ashlar'], tr)
                if s_['dent'] and l < 160: [G.box(p(s, .17, z1 - .42), [*(u * .14), 0], [*(n * .13), 0], [0, 0, .24], L['ashlar'], tr, 1., 'kb') for s in np.arange(a + .35, b - .2, .75)]
            else: pignon(G, w, 'ashlar', tr)
        hmur = z1 - max(z0, lo) - .6
        if s_['chaine'] and l > 3.5 and hmur > 3:                                              # chaînes d'angle : assises alternées
            for s0, sg in ((a, 1), (b, -1)):
                for i, y in enumerate(np.arange(max(z0, lo) + .1, z1 - .9, .56)):
                    q = .62 if i % 2 else .4
                    if pg.contains(box(min(s0 + sg * .02, s0 + sg * q), y, max(s0 + sg * .02, s0 + sg * q), y + .5)): G.box(p(s0 + sg * q / 2, .03, y), [*(u * q / 2), 0], [*(n * .035), 0], [0, 0, .52], L['ashlar'], tr, 1., 'kb')
        if s_['pil'] and trous and l > 5:                                                      # pilastres entre les travées
            y0 = b0 + s_['dz'] + (ets[0][0] if s_['pil'] > 1 else 0.); y0 = max(y0, z0, lo); nb = max(1, int((l - 2 * s_['marge'] + .3) / s_['bay'])); by = (l - 2 * s_['marge']) / nb
            for j in range(nb + 1):
                s = np.clip(a + s_['marge'] + j * by, a + .3, b - .3)
                if z1 - y0 > 3 and pg.contains(box(s - .28, y0 + .1, s + .28, z1 - .7)): G.box(p(s, .06, y0), [*(u * .26), 0], [*(n * .07), 0], [0, 0, z1 - .55 - y0], L['ashlar'], tr, 1., 'kb'); G.box(p(s, .1, z1 - 1.0), [*(u * .34), 0], [*(n * .11), 0], [0, 0, .45], L['ashlar'], tr * 1.03, 1., 'k')
        G.noir()
    return W, b0
def horloge(G, p, s, z, r, fond='#f2efe4', aig='#15171a', nuit=1.4, cercle=None):
    """Cadran de tour : disque clair rétroéclairé la nuit, heures et aiguilles."""
    n = p(0, 1, 0) - p(0, 0, 0); t = np.linspace(0, 2 * math.pi, 25)[:-1]; G.lum(nuit, nuit * .93, nuit * .7); G.add([p(s, .1, z)] + [p(s + r * math.cos(a), .1, z + r * math.sin(a)) for a in t], n, np.zeros((25, 2)), L['plaster'], srgb(fond), [k for i in range(24) for k in (0, i + 1, (i + 1) % 24 + 1)], .6); G.noir()
    for i in range(24): a, b = t[i], t[(i + 1) % 24]; G.quad(p(s + r * math.cos(a), .16, z + r * math.sin(a)), p(s + r * 1.12 * math.cos(a), .16, z + r * 1.12 * math.sin(a)), p(s + r * 1.12 * math.cos(b), .16, z + r * 1.12 * math.sin(b)), p(s + r * math.cos(b), .16, z + r * math.sin(b)), L['plaster'], srgb(cercle or aig), None, .6)
    def trait(a, r0, r1, e): d = np.array([math.cos(a), math.sin(a)]); m = np.array([-d[1], d[0]]) * e; q = [d * r0 - m, d * r1 - m, d * r1 + m, d * r0 + m]; G.quad(*[p(s + x, .14, z + y) for x, y in q], L['plaster'], srgb(aig), None, .6)
    [trait(i * math.pi / 6, r * .78, r * .94, r * .035) for i in range(12)]; trait(2.35, -.1 * r, r * .55, r * .05); trait(.45, -.12 * r, r * .8, r * .035)
def grande_baie(G, p, s, z, w, h, frame='#4a3a2c', trim='#d8c49c', nx=7, lum=(1.1, .85, .45), pas=1.1, saillie=.5, verre='#22303a', d=.12):
    """Grande baie cintrée (gare, salle des fêtes) : verre, petits bois, archivolte."""
    r = w / 2; y = z + h - r; T = [(s + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, math.pi, 25)]; pg = shapely.orient_polygons(Polygon([(s - r, z), (s + r, z)] + T)); G.lum(*lum); v, t = tri(pg); n = p(0, 1, 0) - p(0, 0, 0); G.add([p(a, d, b) for a, b in v], n, v, L['metal'], srgb(verre), t, .1); G.noir()
    F = [shapely.LineString([(x, z), (x, z + h)]) for x in np.linspace(s - r, s + r, nx + 1)[1:-1]] + [shapely.LineString([(s - r, b), (s + r, b)]) for b in np.arange(z + pas, z + h, pas)]
    for f in F:
        for g in shapely.get_parts(f.intersection(pg)): g.geom_type == 'LineString' and g.length > .1 and G.strut(p(g.coords[0][0], d + .05, g.coords[0][1]), p(g.coords[-1][0], d + .05, g.coords[-1][1]), .1, .1, L['plaster'], srgb(frame), .6)
    G.lum(.12, .1, .06); q = [(s + r, z)] + T + [(s - r, z)]; [G.strut(p(q0[0], saillie / 2, q0[1]), p(q1[0], saillie / 2, q1[1]), .5, saillie, L['ashlar'], srgb(trim), .9, up=n) for q0, q1 in zip(q[:-1], q[1:])]; G.noir()
def fleche(G, o, z0, h, r, layer, tint, seg=8, boule=True, lum=None, rot=None):
    """Flèche conique, boule et croix."""
    lum and G.lum(*lum); G.lathe([*o, 0], [(r, z0), (r * .98, z0 + .15), (.06, z0 + h), (0, z0 + h)], L[layer], tint, seg, 1., rot=math.pi / seg if rot is None else rot, smooth=seg > 8); G.noir()
    if boule: G.lathe([*o, 0], [(0, z0 + h - .3), (.28, z0 + h), (0, z0 + h + .3)], L['metal'], srgb('#c9a24a'), 8, .3); G.tube([*o, z0 + h], [*o, z0 + h + 2.2], .05, L['metal'], srgb('#c9a24a'), 6); G.box([*o, z0 + h + 1.4], [.5, 0, 0], [0, .04, 0], [0, 0, .09], L['metal'], srgb('#c9a24a'), .4)
def drapeau(G, o, z, h=9., cols=('#d7263d', '#f4f4f2', '#3aa0d8'), a=.4, haut=1.5, long=2.4, vert=False):
    """Mât et drapeau à trois bandes horizontales (ou verticales)."""
    G.tube([*o, z], [*o, z + h], .06, L['plaster'], BLANC, 6, .4, .04); d = np.array([math.cos(a), math.sin(a), 0]); m = np.array([-d[1], d[0], 0]); q = lambda i, j: np.array([*o, z + h - .1 - haut * j]) + d * (long * i) + m * (.16 * math.sin(i * 5.5)); G.lum(.12)
    for k, c in enumerate(cols):
        for i in range(4): A, B, C, D_ = ((i / 4, k / 3), ((i + 1) / 4, k / 3), ((i + 1) / 4, (k + 1) / 3), (i / 4, (k + 1) / 3)); (A, B, C, D_) = [((k + x) / 3, y) for x, y in ((0, i / 4), (1, i / 4), (1, (i + 1) / 4), (0, (i + 1) / 4))] if vert else (A, B, C, D_); G.two(q(*D_), q(*C), q(*B), q(*A), L['plaster'], srgb(c), None, .8)
    G.noir()

def moderne(G, hf, V, foot, mode='rideau', fl=3.6, gf=4.6, bay=2.7, mur='#c9ccce', layer='plaster', all_=None, allh=.9, lame=None, toit='#8b8f92', acro='#9aa0a4', rez=None, cadre='#2b2f33', zones=(), base=None, saute=None, fen_=(1.5, 1.9, .9), nu=1.1, coeur=True, lum=(.03, .03, .03), lit=None, pente=None, couronne=None):
    """mode : 'rideau' (verre toute hauteur, allège all_ × allh), 'bande' (bandeaux filants mur / verre), 'trame' (mur percé de baies fen_ = largeur, hauteur, allège), 'plein'.
    lame = (pas, épaisseur, saillie, teinte) ; rez = réglages du rez-de-chaussée ; zones = (condition(mur), réglages)."""
    W = murs(V, hf); zlo = min(f[0][:, 2].min() for f in V); b0 = base_de(hf, W, zlo) if base is None else base; vo = voisins(); toits(G, V, srgb(toit), 'plaster', pente=pente, sous=srgb(mur) * .8, rough=.9); acro and acrotere(G, V, srgb(acro), .7, .3)
    dft = dict(mode=mode, fl=fl, gf=gf, bay=bay, mur=mur, layer=layer, all_=all_, allh=allh, lame=lame, cadre=cadre, rez=rez, fen_=fen_, lum=lum, lit=lit, couronne=couronne, dz=0.)
    def pan(w, q, s_, zf, h, f0):
        """Une bande de hauteur [zf, zf + n·h] du mur w dans le style s_."""
        O, u, n, _ = w; m = s_['mode']; a, z0, b, z1 = q.bounds; l = b - a; ti = srgb(s_['mur']); p = P3(O, u, n)
        if m == 'plein' or l < nu: G.lum(s_['lum']); G.mur(O, u, n, q, L[s_['layer']], ti, rough=.85); G.noir(); return
        if m in ('trame', 'bande'):
            fw, fh, al = s_['fen_']; nb = max(1, int((l - .5) / s_['bay'])); by = (l - .5) / nb; tr = []; z = zf; bd = m == 'bande'
            if bd: nb = max(1, round((l - .1) / s_['bay'])); by = (l - .1) / nb; fw = by
            while z < z1 - 1.2:
                for j in range(nb):
                    s = a + (.05 if bd else .25) + (j + .5) * by; zb = z + al
                    if q.buffer(.03).contains(box(s - fw / 2, zb, s + fw / 2, zb + fh)) and not vo(p(s, .7, 0)[:2], zb + 1, foot): tr.append((s - fw / 2, zb, s + fw / 2, zb + fh)); G.fen(p(s, 0, zb), n, fw, fh, 3, s_['mur'] if isinstance(s_['mur'], str) else ti, s_['cadre'], s_['lit'])
                z += h
            G.lum(s_['lum']); percer(G, O, u, n, q, tr, L[s_['layer']], ti, .85); G.noir()
        else:
            G.lum(s_['lum']); G.mur(O, u, n, q, L['plaster'], srgb('#2a3036'), rough=.5); G.noir()
            if vo(p((a + b) / 2, .8, 0)[:2], (max(z0, zf) + z1) / 2, foot): return
            vitrage(G, (O, u, n, q), zf + (s_['allh'] if s_['all_'] else 0), z1, h, s_['bay'], h - s_['allh'] if s_['all_'] else None, trim=s_['cadre'], frame=s_['cadre'], out=.12, lit=s_['lit'])
            if s_['all_']: G.lum(s_['lum']); bandes(G, (O, u, n, q), np.arange(zf, z1 - .3, h), s_['allh'], .14, 'plaster', srgb(s_['all_']), .6); G.noir()
        if s_['lame'] and l > 2: pas, e, d, c = s_['lame']; G.lum(s_['lum']); lames(G, (O, u, n, q), pas, e, d, 'plaster', srgb(c), max(zf, z0), z1, .6, 0); G.noir()
    for w in W:
        O, u, n, pg = w; a, z0, b, z1 = pg.bounds; s_ = dft
        for c, r in zones:
            if c(w): s_ = {**dft, **r}; break
        if saute is not None and saute(w): continue
        lo = sol(hf, w); touche = z0 < lo + 1.; zf = b0 + s_['dz']; sep = zf + s_['gf']
        if z1 - max(z0, lo) < 1.5 or b - a < .8: G.lum(s_['lum']); G.mur(O, u, n, pg, L[s_['layer']] if s_['mode'] != 'rideau' else L['plaster'], srgb(s_['mur'])); G.noir(); continue
        while zf - 2.5 > lo and touche: zf -= s_['fl']
        if touche and sep < z1 - 1.5:                                                          # rez-de-chaussée puis étages
            for g in shapely.get_parts(pg.intersection(box(a - 1, -200, b + 1, sep))): g.geom_type == 'Polygon' and g.area > .3 and pan(w, g, {**s_, **(s_['rez'] or {})}, zf, s_['gf'] if zf > sep - s_['gf'] - .1 else s_['fl'], 0)
            for g in shapely.get_parts(pg.intersection(box(a - 1, sep, b + 1, 999))): g.geom_type == 'Polygon' and g.area > .3 and pan(w, g, s_, sep, s_['fl'], 1)
        else: zq = sep + math.floor((z0 - sep) / s_['fl'] + .02) * s_['fl'] if z0 > sep else zf; pan(w, pg, s_, zq if zq > z0 - .3 or z0 <= sep else z0, s_['fl'] if z0 > sep else s_['gf'], 0)
        if s_['couronne']: h, d, c = s_['couronne']; G.lum(s_['lum']); bandes(G, w, [z1 - h], h, d, 'plaster', srgb(c), .6, d); G.noir()
    if coeur:
        zc = zlo + .6 * (max(q[0][:, 2].max() for q in V) - zlo); R = [(Polygon(q[0][t][:, :2]).buffer(.03), q[0][t][:, 2].min()) for q in V if q[1][2] > .1 for t in q[2]]
        haut = shapely.union_all([r for r, z in R if z > zc + .3]); bas = [z for r, z in R if z <= zc + .3 and r.area > 1]                                   # le noyau ne dépasse jamais d'une partie basse
        for f in foot:
            f = shapely.affinity.translate(f, -OX, -OY)
            for g in shapely.get_parts(f.intersection(haut)): g.geom_type == 'Polygon' and g.area > 12 and G.coeur(g, zlo - .5, zc, nu + .4)
            if bas and (zb := np.percentile(bas, 10) - .6) > zlo + 2:
                for g in shapely.get_parts(f.difference(haut.buffer(.5))): g.geom_type == 'Polygon' and g.area > 12 and G.coeur(g, zlo - .5, zb, nu + .4)
    return W, b0
def mi(w): O, u, n, pg = w; a, z0, b, z1 = pg.bounds; return np.array([*(O + u * (a + b) / 2 + (OX, OY)), (z0 + z1) / 2])
def lg(w): return w[3].bounds[2] - w[3].bounds[0]
def pres(e, n, r): return lambda w: math.hypot(*(mi(w)[:2] - (e, n))) < r
