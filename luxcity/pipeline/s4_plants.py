"""Arbres réels détectés dans le LiDAR (hauteur, houppier) et mobilier urbain placé d'après OSM."""
import numpy as np, pickle, shapely, math
from shapely.geometry import Point, LineString, box, Polygon
from shapely.ops import unary_union
from scipy.ndimage import gaussian_filter, maximum_filter, map_coordinates, distance_transform_edt
from rasterio import features, transform
from common import *
gr = pickle.load(open(D + 'ground.pkl', 'rb')); land = pickle.load(open(D + 'land.pkl', 'rb')); foot = pickle.load(open(D + 'foot.pkl', 'rb')); N, W, A = osm(); hf = Height(np.load(D + 'H.npy').astype('f8')); r = np.random.default_rng(5)
mnt, mns = np.load(D + 'mnt.npy'), np.load(D + 'mns.npy'); chm = (mns - mnt).astype('f4'); tf = transform.from_origin(E0, N1, .5, .5); FB = unary_union(foot)
from icones import ICONES, indices
FB = unary_union([FB] + [Polygon(g.exterior) for g in (foot[i] for p in ICONES.get(S_, {}).values() for i in indices(foot, p)) if g.geom_type == 'Polygon' and g.interiors])     # aucun arbre dans la cour d'un monument (mâts et tribunes pris pour des houppiers)
CENTRE = S_ == 'c'; KS = list(SECTORS); shapely.prepare(ZP); decks = unary_union([LineString(gr[k]).buffer(13) for k in ('adolphe', 'viaduc')] if CENTRE else [LineString([a, b]).buffer(d['half'] + 3) for a, b, d in gr['spans']] + [LineString(p).buffer(9) for i, p, t, _ in W if i in OVER] or [Point(0, 0)])
OWN = ZP.buffer(60).difference(unary_union([zone_of(k).buffer(60) for k in KS[:KS.index(S_)]] + [zone_of(k) for k in KS if k != S_])).union(ZP); shapely.prepare(OWN); rails = unary_union([LineString(p).buffer(7) for i, p, t, _ in W if t.get('railway') == 'rail' and t.get('bridge', 'no') != 'no'] or [Point(0, 0)])
TRK = unary_union([LineString(p) for i, p, t, _ in W if t.get('railway') == 'tram' and t.get('tunnel', 'no') == 'no' and len(p) > 1] or [Point(0, 0)]); QUAI = unary_union([Polygon(o).buffer(0) for i, o, _, t in A if t.get('railway') == 'platform' and t.get('tram') == 'yes' and len(o) > 3] or [Point(0, 0)]); BR = unary_union([p_.P.buffer(2) for p_ in gr.get('ponts', [])] or [Point(0, 0)]); NOP = unary_union([TRK.buffer(1.75), QUAI.buffer(.6), BR.buffer(-2)]); shapely.prepare(NOP); STA = QUAI.buffer(9); shapely.prepare(STA)     # rien ne pousse ni ne stationne sur les voies, les quais et les ponts
mask = features.rasterize([(g, 1) for g in (FB.buffer(1.6), decks, rails, TRK.buffer(3.2), QUAI.buffer(1), BR)], chm.shape, transform=tf).astype(bool); chm[mask] = 0; s = gaussian_filter(chm, 1.6); T = []
pk = np.zeros(s.shape, bool)
for lo, hi, w in ((3.2, 8, 7), (8, 15, 11), (15, 60, 15)): pk |= (maximum_filter(s, w) == s) & (s >= lo) & (s < hi)
jj, ii = np.nonzero(pk); e, n = E0 + (ii + .5) / 2, N1 - (jj + .5) / 2; h = maximum_filter(chm, 5)[jj, ii]; gap = distance_transform_edt(s > 2.2)[jj, ii] / 2
road = gr['Road']; shapely.prepare(road); P = shapely.points(e, n); near = shapely.distance(P, shapely.get_geometry(P, 0)); order = np.argsort(-h); keep = []; tree = {}
for k in order:                                                                               # espacement minimal selon la taille
    c = (int(e[k] // 6), int(n[k] // 6)); rad = np.clip(.22 * h[k], 1.7, 4.2)
    if any((e[k] - x) ** 2 + (n[k] - y) ** 2 < (rad + q) ** 2 * .55 for a in (-1, 0, 1) for b in (-1, 0, 1) for x, y, q in tree.get((c[0] + a, c[1] + b), ())): continue
    if road.contains(P[k]) or not shapely.contains_xy(OWN, e[k], n[k]) or h[k] > 38: continue
    tree.setdefault(c, []).append((e[k], n[k], rad)); keep.append(k)
k = np.array(keep); wd = gr['wood']; shapely.prepare(wd); inw = shapely.contains(wd, P[k]); rad = np.clip(np.where(inw, .2 * h[k] + .8, .27 * h[k] + .6), 1.5, 6.5)
zg = map_coordinates(mnt, [(N1 - n[k]) * 2 - .5, (e[k] - E0) * 2 - .5], order=1) - OZ; ins = shapely.contains_xy(ZP, e[k], n[k]); zg = np.where(ins, hf(e[k], n[k]), zg)
kind = np.where(h[k] < 5.5, 3, np.where(inw, r.choice([0, 1, 1, 2], len(k)), r.choice([0, 0, 1, 2], len(k)))); con = inw & (r.random(len(k)) < .06) & (h[k] > 12); kind = np.where(con, 4, kind)
CR = unary_union([r['g'].buffer(r['w'] / 2 + .35) for r in gr['R'] if r['h'] not in ('service', 'living_street')]); shapely.prepare(CR)   # rien de solide sur les chaussées ouvertes
q_ = ~shapely.contains_xy(CR, e[k], n[k]); k, zg, rad, kind = k[q_], zg[q_], rad[q_], kind[q_]
np.save(D + 'trees.npy', np.stack([e[k] - OX, n[k] - OY, zg, h[k], rad, kind, r.random(len(k))], -1).astype('f4')); print('arbres', len(k), 'en bois', int(inw.sum()), 'hauteur médiane', round(float(np.median(h[k])), 1))
# --- mobilier : type, x, y, z, cap, échelle, aléa
O = []; shapely.prepare(FB); axes = [q for q in gr['R'] if q['h'] != 'service']; ax_t = shapely.STRtree([q['g'] for q in axes]); ped = [LineString(p) for i, p, t, _ in W if t.get('highway') in ('pedestrian', 'living_street') and len(p) > 1 and t.get('tunnel', 'no') == 'no']; taken = []
def put(t, e, n, ang, s=1.0, z=None, gap=0):
    if not ZP.contains(Point(e, n)) or FB.contains(Point(e, n)) or t != 26 and NOP.contains(Point(e, n)) or t == 18 and STA.contains(Point(e, n)): return False
    if gap and any((e - a) ** 2 + (n - b) ** 2 < gap * gap for a, b in taken): return False
    taken.append((e, n)) if gap else None; O.append([t, e - OX, n - OY, float(hf(e, n)) + (.0 if road.contains(Point(e, n)) else .12) if z is None else z, ang, s, r.random()]); return True
LAMP, LANT, BENCH, BOLL, TABLE, PARA, SIGN, BIN, CAR, PLANT, FLAG = range(11); old = lambda e, n: CENTRE and 77030 < e < 77720 and n > 74830
for x, y, z, vx, vy in land['lamps']: O.append([LAMP, x, y, z, math.atan2(vy, vx), 1, r.random()])
def lampside(l, off, step, kind, gap=None):
    for s in np.arange(step / 2, l.length, step):
        a, b = np.array(l.interpolate(s).coords[0]), np.array(l.interpolate(min(s + .5, l.length)).coords[0]); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); m = np.array([-d[1], d[0]])
        for sg in ((1, -1) if int(s / step) % 2 else (-1, 1)):
            q = a + m * sg * off
            if not road.contains(Point(q)) and FB.distance(Point(q)) > .5 and put(kind, *q, math.atan2(-m[1] * sg, -m[0] * sg), gap=gap or step * .62): break
for q in axes:
    if q['br']: continue
    c = q['g'].centroid; lampside(q['g'], q['w'] / 2 + .75, 24, LANT if old(c.x, c.y) and q['h'] not in ('primary', 'secondary') else LAMP)
for l in ped: lampside(l, 2.6, 20, LANT)
for i, p, t in N:
    if t.get('amenity') == 'bench': d = t.get('direction'); put(BENCH, *p, math.radians(90 - float(d)) if d and d.replace('.', '').isdigit() else r.random() * 6.28)
    elif t.get('barrier') == 'bollard': put(BOLL, *p, 0)
    elif t.get('amenity') == 'waste_basket': put(BIN, *p, 0)
    elif t.get('highway') == 'traffic_signals' or t.get('crossing') == 'traffic_signals':
        q = Point(p); k = int(ax_t.nearest(q)); g = axes[k]['g']
        if g.distance(q) < 1.5:
            s = g.project(q); a, b = np.array(g.interpolate(max(0, s - .5)).coords[0]), np.array(g.interpolate(min(g.length, s + .5)).coords[0]); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); m = np.array([d[1], -d[0]]); put(SIGN, *(np.array(p) + m * (axes[k]['w'] / 2 + .5)), math.atan2(-d[1], -d[0]), gap=3); axes[k]['one'] or put(SIGN, *(np.array(p) - m * (axes[k]['w'] / 2 + .5)), math.atan2(d[1], d[0]), gap=3)
    if t.get('amenity') in ('restaurant', 'cafe', 'bar', 'pub', 'ice_cream') and (not CENTRE or 76990 < p[0] < 77500 and p[1] > 74900) and ped:
        q = shapely.ops.nearest_points(FB.boundary, Point(p))[0]; near = min(ped, key=lambda l: l.distance(q)); c = near.interpolate(near.project(q)); d = np.array([c.x - q.x, c.y - q.y]); m = np.hypot(*d)
        if 3 < m < 40:
            d /= m; u = np.array([-d[1], d[0]])
            for a in (1.7, 4.2)[:1 + (m > 9)]:
                for b in (-3.9, -1.3, 1.3, 3.9): z = np.array([q.x, q.y]) + d * a + u * b; FB.distance(Point(z)) > .9 and put(TABLE, *z, math.atan2(d[1], d[0]) + r.normal(0, .15), gap=2.0) and (b in (-3.9, 1.3)) and put(PARA, *(z + u * 1.25), 0, 1)
for c, nx, ny in ((np.array([77174., 75186.]), 38, 11),) if CENTRE else ():                                       # terrasses de la place d'Armes
    for a in np.arange(-nx, nx, 2.7):
        for b in (-ny, -ny + 2.6, ny, ny - 2.6):
            u = np.array([.985, .17]); v = np.array([-.17, .985]); z = c + u * a + v * b
            if abs(a) > 7 and FB.distance(Point(z)) > 1.5: put(TABLE, *z, r.random() * 6.28, gap=2.2) and r.random() < .5 and put(PARA, *(z + u * 1.3), 0, 1)
nc = 0                                                                                        # voitures en stationnement le long des rues larges
for q in axes:
    if q['h'] not in ('residential', 'unclassified', 'tertiary') or q['s'] != 'asphalt': continue
    l = q['g']; off = q['w'] / 2 - .95
    if q['w'] < 5: continue
    for s in np.arange(9, l.length - 9, 5.6):
        if r.random() < .42: continue
        a, b = np.array(l.interpolate(s - 1).coords[0]), np.array(l.interpolate(s + 1).coords[0]); d = (b - a) / 2; m = np.array([d[1], -d[0]]); z = a + d + m * (q['w'] / 2 + .25); 
        if FB.distance(Point(z)) > 1.4 and put(CAR, *z, math.atan2(d[1], d[0]), gap=5.2): O[-1][3] = float(hf(*z)) + .06; nc += 1
for _, o, i, t in A:
    if t.get('amenity') == 'parking' and t.get('parking') in (None, 'surface', 'street_side', 'lane'):
        g = Polygon(o).buffer(-1.2)
        if g.is_empty or not g.within(ZP): continue
        R4 = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = R4[1] - R4[0], R4[3] - R4[0]; a, b = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a); la, lb = np.hypot(*a), np.hypot(*b); a, b = a / la, b / lb
        for y in (np.arange(2.4, lb, 11) if lb > 4 else [lb / 2]):
            for x in np.arange(1.4, la, 2.7):
                z = R4[0] + a * x + b * y
                if r.random() < .6 and g.contains(Point(z)) and put(CAR, *z, math.atan2(b[1], b[0]) + math.pi * (r.random() < .5), gap=2.4): nc += 1
# --- équipements relevés dans OSM, panneaux d'après les règles de circulation, fleurs
FLW, FLG, BASK, S_NO, S_30, S_P, S_X, S_Y, S_G, SHEL, BIKE, POST, METER, CAB, BOARD, CHG, STAT, MAN = 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26
def road_at(p, lim=14):
    q = Point(p); k = int(ax_t.nearest(q)); g = axes[k]['g']; s = g.project(q); a, b = np.array(g.interpolate(max(0, s - .6)).coords[0]), np.array(g.interpolate(min(g.length, s + .6)).coords[0]); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); c = (a + b) / 2
    return (axes[k], c, d, np.array([d[1], -d[0]]), s) if g.distance(q) < lim else None                     # axe, point, sens, droite
def side(p, off, kind, away=False, gap=1.5, lim=14, turn=0.):
    R_ = road_at(p, lim)
    if not R_: return put(kind, *p, r.random() * 6.28, gap=gap)
    ax, c, d, m, _ = R_; sg = 1 if (np.array(p) - c) @ m >= 0 else -1; q = c + m * sg * max(ax['w'] / 2 + off, abs((np.array(p) - c) @ m)); return put(kind, *q, math.atan2(-m[1] * sg, -m[0] * sg) + turn, gap=gap)
for i, p, t in N:
    am, hw_ = t.get('amenity'), t.get('highway')
    if hw_ == 'bus_stop': side(p, 1.9, SHEL if t.get('shelter') != 'no' else S_P * 0 + BOARD, gap=6)
    elif am in ('bicycle_parking', 'bicycle_rental'): side(p, 1.2, BIKE, gap=3)
    elif am == 'post_box': side(p, .8, POST)
    elif am == 'vending_machine' and 'parking' in t.get('vending', ''): side(p, .7, METER)
    elif am == 'charging_station': side(p, .7, CHG)
    elif t.get('man_made') == 'flagpole': put(FLG, *p, .9)
    elif t.get('information') in ('board', 'map'): side(p, 1.2, BOARD)
    elif t.get('information') == 'guidepost': put(S_G, *p, r.random() * 6.28, gap=2)
    elif t.get('artwork_type') == 'statue' and all(np.hypot(p[0] - e, p[1] - n) > 25 for e, n in ((77281, 75107), (77150, 74984))): put(STAT, *p, r.random() * 6.28, gap=3)
    elif hw_ == 'give_way': side(p, .55, S_Y)
    if (hw_ == 'crossing' and t.get('crossing') not in ('traffic_signals', 'unmarked')):
        R_ = road_at(p, 3)
        if R_: ax, c, d, m, _ = R_; [put(S_X, *(c - d * sg * 2.6 + m * sg * (ax['w'] / 2 + .55)), math.atan2(-d[1] * sg, -d[0] * sg), gap=2.5) for sg in ((1,) if ax['one'] else (1, -1))]
for q in axes:
    l = q['g']; e0, e1 = np.array(l.interpolate(max(0, l.length - 4)).coords[0]), np.array(l.interpolate(max(0, l.length - 5)).coords[0]); d = e0 - e1
    if l.length < 22 or q['br']: continue
    m = np.array([d[1], -d[0]])
    if q['one'] and r.random() < .7: [put(S_NO, *(e0 + m * sg * (q['w'] / 2 + .55)), math.atan2(d[1], d[0]), gap=4) for sg in (1, -1)]
    if q['h'] in ('residential', 'living_street', 'unclassified') and r.random() < .3: a, b = np.array(l.interpolate(6).coords[0]), np.array(l.interpolate(7).coords[0]); f = b - a; put(S_30, *(a + np.array([f[1], -f[0]]) * (q['w'] / 2 + .55)), math.atan2(-f[1], -f[0]), gap=8)
for _, o_, i, t in A:
    if t.get('amenity') == 'parking' and t.get('parking') in (None, 'surface', 'street_side', 'lane'): z = Polygon(o_).exterior.interpolate(1); side((z.x, z.y), .8, S_P, gap=12)
for l in ped: lampside(l, 2.1, 19, FLW, 2.4)
for q in axes:
    if q['h'] in ('primary', 'secondary', 'tertiary', 'residential') and not q['br']: lampside(q['g'], q['w'] / 2 + 1.6, 85, CAB, 2.4)
for k in [k for k, v in enumerate(O) if v[0] == LANT and r.random() < .45]: O.append([BASK, *O[k][1:]])
for q in axes:                                                                                # regards de chaussée
    for s in np.arange(9, q['g'].length - 4, 26): a, b = np.array(q['g'].interpolate(s).coords[0]), np.array(q['g'].interpolate(s + .5).coords[0]); d = (b - a) * 2; put(MAN, *(a + np.array([d[1], -d[0]]) * r.uniform(-.25, .25) * q['w']), r.random() * 6.28, z=float(hf(*(a + np.array([d[1], -d[0]]) * 0)))) if not q['br'] else None
for v in O:
    if v[0] == MAN: v[3] = float(hf(v[1] + OX, v[2] + OY)) + .012
# --- cheminements des passants : trottoirs et rues piétonnes, hors bâtiments et chaussées
FR = unary_union([FB.buffer(.55), unary_union([q['g'].buffer(q['w'] / 2 + (4.5 if q['br'] else .25), cap_style='flat') for q in axes if q['h'] != 'living_street']), Polygon([(0, 0), (1, 0), (0, 1)]), QUAI.buffer(.5), BR]); L_ = []
for q in axes:
    if q['h'] == 'living_street' or q['br']: continue
    for sg in (1, -1): L_.append(shapely.offset_curve(q['g'], sg * (q['w'] / 2 + 1.35)))
L_ += [LineString(p) for i, p, t, _ in W if t.get('highway') in ('pedestrian', 'living_street', 'footway', 'path') and len(p) > 1 and t.get('tunnel', 'no') == 'no' and t.get('covered', 'no') == 'no' and t.get('bridge', 'no') == 'no' and t.get('indoor', 'no') == 'no']
WK = [g for g in shapely.get_parts(shapely.line_merge(unary_union([g for l in L_ if not l.is_empty for g in shapely.get_parts(l)]).difference(FR).intersection(ZP.buffer(-1.5)))) if g.geom_type == 'LineString' and g.length > 14]
def flat(g): z = np.array([float(hf(*g.interpolate(s).coords[0])) for s in np.arange(0, g.length, 1.)]); return np.abs(np.diff(z)).max() < .42 if len(z) > 1 else False
WK = [(np.array(g.simplify(.12).coords) - (OX, OY)).round(2).tolist() for g in WK if flat(g)]; pickle.dump(WK, open(D + 'walk.pkl', 'wb')); print('cheminements', len(WK), 'soit', round(sum(LineString(w).length for w in WK)), 'm')
ip = np.load(D + 'iprops.npy') if os.path.exists(D + 'iprops.npy') else np.zeros((0, 7), 'f4'); O += [list(q) for q in ip]; o = np.array(O, 'f4'); o = o[~shapely.contains_xy(CR, o[:, 1] + OX, o[:, 2] + OY) | np.isin(o[:, 0], (CAR, MAN))]; np.save(D + 'props.npy', o); print('mobilier', dict(zip('mat lanterne banc borne table parasol feu corbeille voiture'.split(), np.bincount(o[:, 0].astype(int), minlength=9).tolist())), nc, np.bincount(o[:, 0].astype(int)).tolist())
