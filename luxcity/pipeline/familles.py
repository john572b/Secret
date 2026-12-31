"""Familles d'architecture des immeubles ordinaires : usage OpenStreetMap, gabarit et mitoyenneté choisissent la façade ; la photo aérienne officielle donne la teinte des toits.
La composition des façades (rythme, teintes, balcons) reste inventée ; volumes, hauteurs et implantation sont réels."""
import numpy as np, shapely, cv2, math
from shapely.geometry import Polygon, Point, box
from common import *
P_ = lambda *c: [srgb(x) for x in c]
CLAIR = P_('#f1efea', '#e7e3da', '#f4f2ee', '#dcd6ca', '#d2cabc', '#c4bdb1', '#eae0cd', '#dededc', '#efe7d6', '#cfd2d2')
SOCLE = P_('#6b665f', '#8b8279', '#4f5357', '#b5a68c', '#7c6f60', '#9a9c9c')
ACCENT = P_('#44474a', '#8a5b3c', '#a38a66', '#75837f', '#a9502f', '#c2a052', '#5b4a3e', '#9ba3a6')
ALU = P_('#34383b', '#484d51', '#e9e9e6', '#2c2927', '#8b8e90', '#5a4a3f')
ANNEES70 = P_('#d8cdb8', '#cdc1ac', '#e3ddcf', '#c6baa8', '#dad5cb', '#d3c6b4')
PARAPET = P_('#ab6243', '#728a7e', '#8c7d62', '#dad5ca', '#647889', '#bd9850', '#efede6', '#7f8486')
BRIQUE = P_('#94604c', '#815044', '#a5775f', '#765249', '#a88a74', '#c2b5a5', '#6b5049')
PIERRE = P_('#d6c6a5', '#cbb893', '#ddd3bf', '#c9c4ba', '#b9ad99', '#e2dccf')
CREPI = P_('#f3efe6', '#f0e6cf', '#ecdcb4', '#e9e4da', '#efe9dc', '#e6d0a0', '#dfd9cd', '#f5f3ee', '#e4dccb', '#d9dcd8', '#eccfae', '#dcc7a0', '#d4dbd6')
class Voisinage:
    """Étiquette d'usage du bâtiment et part de murs mitoyens."""
    def __init__(s, A, foot, bld):
        q = [(Polygon(o), t) for _, o, i, t in A if t.get('building') and len(o) > 3]; q = [(p if p.is_valid else p.buffer(0), t) for p, t in q]; s.p = [a for a, _ in q]; s.t = [b for _, b in q]; s.tr = shapely.STRtree(s.p) if q else None; s.foot = foot; s.ft = shapely.STRtree(foot)
    def tag(s, ft):
        if s.tr is None: return {}
        c = ft.representative_point(); k = [i for i in s.tr.query(c, 'intersects')]; return s.t[min(k, key=lambda i: abs(s.p[i].area - ft.area))] if k else {}
    def mitoyen(s, i, ft):
        g = shapely.unary_union([s.foot[k].buffer(.35) for k in s.ft.query(ft.buffer(.5)) if k != i and not s.foot[k].is_empty and s.foot[k].area > 20]); return ft.exterior.intersection(g).length / max(ft.exterior.length, 1) if ft.geom_type == 'Polygon' and not g.is_empty else 0.
_o = None
def toit(ft):
    """Teinte moyenne du toit sur l'orthophoto (RVB 0-255), hors bordure."""
    global _o
    if _o is None: _o = cv2.imread(D0 + 'ortho_far2.png')
    q = ft.buffer(-1.2); q = q if not q.is_empty and q.area > 8 else ft; a, b, c, d = q.bounds; x = np.arange(a + .4, c, 1.2); y = np.arange(b + .4, d, 1.2)
    if not len(x) or not len(y): return None
    X, Y = np.meshgrid(x, y); m = shapely.contains_xy(q, X, Y)
    if m.sum() < 3: return None
    i, j = ((X[m] - 73250) / 1.6).astype(int), ((80264 - Y[m]) / 1.6).astype(int); k = (i >= 0) & (j >= 0) & (i < _o.shape[1]) & (j < _o.shape[0]); return np.median(_o[j[k], i[k]][:, ::-1].astype('f4'), 0) if k.sum() > 2 else None
def couverture(px, pente, r):
    """Matière et teinte du toit d'après la photo : tuile rouge ou brune, ardoise, zinc, gravier clair, toiture plantée."""
    if px is None: px = np.array([95., 97, 102])
    R, V, B = px; lum = px.mean(); chaud = (R - B) / max(lum, 1); vert = (2 * V - R - B) / max(lum, 1)
    if pente:
        if chaud > .34: return 'tuile', srgb(['#9a4e36', '#8c4632', '#a65a3e', '#7f4234'][r.integers(4)])
        if chaud > .15: return 'tuile', srgb(['#6b4a3c', '#5e4338', '#755243'][r.integers(3)])
        if lum > 205: return 'metal', srgb('#8f979b')
        return ('slate' if r.random() < .7 else 'tuile'), srgb(['#474a52', '#43474f', '#4e4f55', '#3f434b'][r.integers(4)]) * r.uniform(.85, 1.1)
    if vert > .10: return 'lawn', srgb('#6d7a4c')
    return 'concrete', srgb('#8f8b84') * float(np.clip(lum / 150, .45, 1.45))
def famille(tag, H, aire, flat, mit, S_, r, centre):
    """Choix de la famille, ou None pour garder la maison de ville classique."""
    b = tag.get('building', 'yes'); u = 'bureau' if b in ('office', 'government', 'public', 'civic') or tag.get('office') else 'logement' if b in ('apartments', 'residential', 'dormitory') else 'commerce' if b in ('retail', 'commercial', 'supermarket') else 'halle' if b in ('industrial', 'warehouse', 'hangar', 'manufacture', 'service', 'sports_hall', 'train_station') else 'ecole' if b in ('school', 'university', 'kindergarten', 'college', 'hospital') else 'maison' if b in ('house', 'detached', 'semidetached_house', 'terrace', 'bungalow') else ''
    affaires = S_.startswith('kirch') or S_ in ('stade', 'findel', 't00', 't01', 't02', 't12', 't13')
    if flat > .5 and (H > 8 or aire > 420):
        if u == 'halle' or H < 12.5 and aire > 1400 and u in ('', 'commerce'): return 'halle'
        if u == '': u = 'logement' if aire < 620 and H < 27 and r.random() < (.45 if affaires else .8) else 'bureau'
        if u in ('logement', 'maison'): return 'resid' if r.random() < (.8 if affaires else .5) else 'resid70'
        if u == 'ecole': return ['brique', 'bandeau', 'pierre'][r.integers(3)]
        q = r.random(); return ('verre' if q < .30 else 'pierre' if q < .60 else 'bandeau' if q < .82 else 'brique') if affaires or H > 22 else ('verre' if q < .14 else 'pierre' if q < .52 else 'bandeau' if q < .80 else 'brique')
    if flat > .5 and H > 5 and u in ('maison', '') and aire < 420: return 'cube' if mit < .5 else 'resid'
    if u == 'logement' and H > 8.5 and mit < .22 and not centre: return 'resid70' if r.random() < .55 else 'resid'
    if not centre and H < 9.2 and aire < 340 and u in ('maison', 'logement', '') and mit < (.42 if u == 'maison' else .16): return 'pavillon'
    if not centre and H < 9.5 and aire < 260 and mit >= .16 and r.random() < .38: return 'rangee'
    return None
def style(f, H, r):
    """Paramètres d'un immeuble : matières, teintes, trame, hauteur d'étage calée sur la hauteur réelle."""
    c = lambda q: q[r.integers(len(q))]; S = dict(fam=f, shops=1, win=9, frame='#2a2d31', ww=1.4, wh=1.5, layer='plaster'); al = c(ALU)
    if f == 'resid':
        S.update(wall=c(CLAIR), gf=3.3, fl=3.0, bay=r.uniform(3.1, 3.9), al=al, socle=c(SOCLE), sl='panneau' if r.random() < .5 else 'plaster', acc=c(ACCENT), garde=[2, 2, 3, 5][r.integers(4)], motif=[['P', 'h', 'h'], ['P', 'P'], ['F', 'P', 'F'], ['P', 'h'], ['h', 'H', 'P'], ['P', 'F']][r.integers(6)], decale=r.random() < .5, panneau=r.random() < .55)
        if r.random() < .28: S.update(layer='brick', wall=c(BRIQUE)); S['sl'] = 'brick' if r.random() < .5 else 'plaster'
        elif r.random() < .2: S.update(layer='panneau', wall=c(PIERRE))
        S['dalle'] = S['wall'] * 1.05 if r.random() < .6 else srgb('#d9d8d4')
    elif f == 'resid70': S.update(layer=['concrete', 'plaster', 'plaster', 'panneau'][r.integers(4)], wall=c(ANNEES70), gf=3.1, fl=2.85, bay=r.uniform(3.3, 4.1), al=srgb('#e9e7e1') if r.random() < .6 else srgb('#5d4a3c'), socle=c(SOCLE), sl='panneau', acc=c(PARAPET), garde=5 if r.random() < .7 else 3, motif=[['P', 'P'], ['P', 'F'], ['F', 'F', 'P'], ['F', 'F']][r.integers(4)], decale=False, panneau=r.random() < .4, filant=r.random() < .55); S['dalle'] = srgb('#cfcac0')
    elif f == 'pierre': S.update(layer=['ashlar', 'panneau', 'concrete'][r.integers(3)], wall=c(PIERRE), gf=4.3, fl=3.6, bay=[1.5, 1.8, 2.7, 2.7][r.integers(4)], al=al, acc=c(P_('#3a3e41', '#5c5142', '#8d9294', '#4b5a5e')), alle=.62 if r.random() < .7 else 0.)
    elif f == 'brique': S.update(layer='brick', wall=c(BRIQUE), gf=4.0, fl=3.45, bay=[1.9, 2.4, 3.0][r.integers(3)], al=al, acc=c(P_('#3a3e41', '#c9c2b2', '#5b4a3e')), alle=.5 if r.random() < .4 else 0., alterne=r.random() < .5)
    elif f == 'bandeau': S.update(layer=['metal', 'concrete', 'panneau', 'plaster'][r.integers(4)], wall=c(P_('#dcdedd', '#c9ccca', '#e6e3db', '#9ba1a4', '#d2c8b4', '#eceae5')), gf=4.2, fl=3.6, bay=[1.35, 1.5, 2.7][r.integers(3)], al=al, acc=c(ACCENT), alle=0.)
    elif f == 'verre': S.update(st='modern', layer='metal', wall=srgb(['#6d747b', '#9aa0a4', '#4b5056', '#b3aa9a', '#5d6a72'][r.integers(5)]), win=3, bay=[1.6, 1.6, 2.8][r.integers(3)], gf=4.6, fl=3.8, wh=2.95, frame='#3a3f44', al=al); S['ww'] = S['bay'] - .1
    elif f == 'halle': S.update(layer='bardage', wall=c(P_('#b9bdbf', '#8d9296', '#dadbd8', '#69717a', '#a9a294', '#c8ccd0', '#7b2f2a', '#3f5a70')), gf=5, fl=5, bay=5.2, al=al, acc=c(P_('#e6e6e2', '#3b4147', '#8a2f27', '#35556e', '#c0a030')), shops=0)
    elif f == 'cube': S.update(wall=c(CLAIR), gf=2.95, fl=2.9, bay=r.uniform(3.2, 4.2), al=c(ALU[:2] + ALU[3:4]), socle=c(SOCLE), sl='panneau', acc=c(ACCENT), garde=2, motif=[['H', 'F'], ['F', 'h'], ['P', 'F']][r.integers(3)], decale=True, panneau=r.random() < .7, shops=0); S['dalle'] = S['wall']
    else: S.update(wall=c(CREPI), gf=2.9, fl=2.75, bay=r.uniform(2.9, 3.6), al=srgb('#efeee9') if r.random() < .55 else c(P_('#5c4334', '#3d4145', '#7a5a42', '#c9c9c5')), socle=c(P_('#8d857a', '#a59c8e', '#6f6a64', '#b7a88f')), acc=c(P_('#5c4334', '#3d4145', '#e8e7e2', '#6e4b35', '#4a5a50')), garde=[3, 5, 2][r.integers(3)], motif=[['F'], ['F', 'f'], ['F', 'F', 'f'], ['F', 'h']][r.integers(4)], shops=int(f == 'rangee')); S['dalle'] = srgb('#cbc6bc')
    n = max(0, round((H - S['gf'] - .5) / S['fl'])); S['nf'] = n
    if n: S['fl'] = float(np.clip((H - S['gf'] - .45) / n, S['fl'] - .3, S['fl'] + .55))
    S['trim'] = S['wall'] * 1.04; S['porte'] = S['garage'] = False; return S
W_ = dict(P=(8, 2.15, 2.22, .06), H=(10, 1.05, 2.15, .10), h=(10, 1.0, 1.85, .45), F=(9, 1.75, 1.42, .88), f=(10, .82, 1.05, 1.2))
def percer(S, c, r):
    """Ouvertures d'un mur. c : contexte du mur (repère, contour, voisins). Rend les trous, les seuils, les fenêtres et le décor à poser."""
    f = S['fam']; holes, doors, WIN, deco = [], [], [], []; a0, a1, wd, z1, pg, touch, base = c.a0, c.a1, c.a1 - c.a0, c.z1, c.pg, c.touch, c.base; al, acc, trim = S['al'], S.get('acc', S['wall']), S['trim']
    def pose(s, z, w, h, t, fl=0, tr=None, fr=None, porte=False):
        gl = c.sol(s); e = -.01 if t in (3, 11) else .1
        if not porte and z < gl + .40: return False
        if not pg.contains(box(s - w / 2 - .05, z + (.4 if porte else -.05), s + w / 2 + .05, z + h + .06)) or c.oth(s, z + h * .5) or c.oth(s, z + .3, 1.4) or any(q[0] < s + w / 2 + e and q[2] > s - w / 2 - e and q[1] < z + h and q[3] > z for q in holes): return False
        holes.append((s - w / 2, z, s + w / 2, z + h)); WIN.append([*c.pt(s), z, c.nx, c.ny, w, h, t, *(trim if tr is None else tr), *(al if fr is None else fr), r.random(), fl])
        if porte: doors.append((s - w / 2 - .1, s + w / 2 + .1))
        return True
    libre = lambda s, w, z, o: all(not c.dans(x, o) and not c.oth(x, z + 1, o) for x in (s - w / 2, s, s + w / 2))
    z0 = S['z0']; Z = [(z0, S['gf'], 0)]
    while Z[-1][0] + Z[-1][1] < z1 - 1.9: Z.append((Z[-1][0] + Z[-1][1], S['fl'], Z[-1][2] + 1))
    while Z[0][0] > base + 2.3 and touch: Z.insert(0, (Z[0][0] - S['fl'], S['fl'], Z[0][2] - 1))
    rez = Z[0][2] if touch else -9
    if f == 'halle':
        t = np.arange(a0 + 4, a1 - 3, 6.5)
        if touch and wd > 9:
            for s in t:
                q = r.random(); g = c.sol(s) + .1
                if q < .34 and z1 - g > 4.6: pose(s, g, 3.7, 3.9, 12, 0, trim, acc, True)
                elif q < .42: pose(s, g, 1.05, 2.2, 12, 0, trim, acc, True)
        hb = min(1.25, (z1 - base) * .2); zb = z1 - 1.15 - hb
        if wd > 6 and zb > base + 2.6:
            nb = max(1, int((wd - 1.2) / 2.6)); b = (wd - 1.0) / nb; [pose(a0 + .5 + b * (j + .5), zb, b - .05, hb, 11) for j in range(nb)]
        if wd > 14 and touch and r.random() < .5:                                               # bureaux en angle
            for j in range(4): pose(a0 + 1.5 + 2.1 * j, z0 + .95, 1.95, 1.6, 11)
        deco.append(('bande', z1 - .62, .40, acc)); return holes, doors, WIN, deco
    nb = max(1, int((wd - .5) / S['bay'])); bay = (wd - .4) / nb; X = [a0 + .2 + bay * (j + .5) for j in range(nb)]
    shop = S['shops'] and c.shop
    if shop and touch:
        ns = max(1, round(wd / 4.6)); bs = (wd - .3) / ns
        for j in range(ns):
            s = a0 + .15 + bs * (j + .5); g = c.sol(s) + .05; h = min(S['gf'] - .72, z1 - g - .4); h > 2 and bs > 1.7 and pose(s, g, bs - .5, h, 4, 0, srgb(['#2b2d30', '#3a3d40', '#d9d6cf'][r.integers(3)]), srgb('#202224'), True)
    if touch and c.street and not shop and f in ('resid', 'resid70', 'pierre', 'brique', 'bandeau', 'verre') and not S['porte'] and wd > 5.5:
        j = nb // 2; s = X[j]; g = c.sol(s) + .05
        if pose(s, g, min(2.3, bay - .3) if bay > 2.2 else 2.2, 2.55, 13, 0, S.get('dalle', trim), al, True): S['porte'] = True
        if f.startswith('resid') and wd > 13 and not S['garage']:
            s = X[-1] if r.random() < .5 else X[0]; S['garage'] = pose(s, c.sol(s) + .05, 2.9, 2.25, 12, 0, trim, acc, True)
    if touch and f in ('pavillon', 'rangee', 'cube') and wd > 3:
        if c.street and not S['garage'] and wd > 7.5 and f != 'rangee': s = a0 + 1.95 if r.random() < .5 else a1 - 1.95; S['garage'] = pose(s, c.sol(s) + .05, 2.6, 2.1, 12, 0, trim, acc, True)
        if (c.street or wd > 6) and not S['porte'] and not shop: s = X[nb // 2 if nb > 2 else -1]; S['porte'] = pose(s, c.sol(s) + .12, 1.15, 2.2, 5, 0, S['dalle'], acc, True)
    if f in ('pierre', 'brique', 'bandeau', 'verre'):
        for z, fh, k in Z:
            if k == rez and shop: continue
            t, w, h, sl, fl = {'pierre': (11, bay - (.42 if bay < 2.2 else .7), fh - 1.35, .75, S.get('alle', 0) / 3), 'brique': (11, min(1.35, bay - .6), fh - 1.35, .7, S.get('alle', 0) / 3), 'bandeau': (11, bay - .05, 1.72, .95, 0), 'verre': (3, bay - .09, fh - .85, .65, 0)}[f]
            if k == rez: h = min(fh - 1.2, h + .3)
            for j, s in enumerate(X):
                if S.get('alterne') and k % 2: s += min(.35, (bay - w) / 2 - .12)
                pose(s, z + sl, w, h, t, fl, None if f != 'bandeau' else trim, al if fl == 0 else acc)
        if f == 'bandeau':
            for z, fh, k in Z: k > rez and deco.append(('filet', z + .90, .06, acc))
        return holes, doors, WIN, deco
    # logements : motif répété par travée, symétrique autour de l'axe
    m = S['motif']; k0 = r.integers(len(m)); av = c.street or r.random() < .75
    for z, fh, k in Z:
        if k == rez and shop: continue
        for j, s in enumerate(X):
            q = m[(min(j, nb - 1 - j) + k0) % len(m)]
            if bay < 2.55 and q in 'PF': q = 'h'
            if S.get('decale') and k % 2 and q in 'hH': s += .32 if j % 2 else -.32
            t, w, h, sl = W_[q]; w = min(w, bay - .5); h = min(h, fh - sl - .38); fl = 0
            if f in ('pavillon', 'rangee', 'cube') and q == 'P' and k <= rez: h = min(h, 2.15)
            if t == 8:
                zz = z + sl; sur = k > rez and zz > c.sol(s) + 2.3
                if k <= rez and touch and f.startswith('resid') and c.street: t, w, h, sl = W_['F']; w = min(w, bay - .5)
                elif sur:
                    ex = min(.62 if not S.get('filant') else bay / 2 - w / 2 + .02, s - w / 2 - a0 - .05, a1 - s - w / 2 - .05); ok = av and ex > .05 and libre(s, w + 2 * ex, zz, 1.6); fl = S['garde'] + ex / 3 if ok else 4
            elif t == 9 and k == 1 and f in ('pavillon', 'rangee') and not S.get('balc') and r.random() < .14 and libre(s, 3, z, 1.6) and z > c.sol(s) + 2.3: t, w, h, sl = W_['P']; h = min(h, fh - .45); ex = max(0, min(.7, s - w / 2 - a0 - .1, a1 - s - w / 2 - .1)); fl = S['garde'] + ex / 3; S['balc'] = True
            if pose(s, z + sl, w, h, t, fl, S['dalle'] if t == 8 and S['garde'] != 5 or t != 8 else acc) and S.get('panneau') and q in 'hHF' and k > (rez if touch else -9):
                x0 = s + w / 2 + .02 if j % 2 == k % 2 else s - w / 2 - .02 - .55; deco.append(('panneau', x0, z + sl, .55, h, acc))
    return holes, doors, WIN, deco
