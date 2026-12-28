"""Arbres réels détectés dans le LiDAR (hauteur, houppier) et mobilier urbain placé d'après OSM."""
import numpy as np, pickle, shapely, math
from shapely.geometry import Point, LineString, box, Polygon
from shapely.ops import unary_union
from scipy.ndimage import gaussian_filter, maximum_filter, map_coordinates, distance_transform_edt
from rasterio import features, transform
from common import *
gr = pickle.load(open(D + 'ground.pkl', 'rb')); land = pickle.load(open(D + 'land.pkl', 'rb')); foot = pickle.load(open(D + 'foot.pkl', 'rb')); N, W, A = osm(); hf = Height(np.load(D + 'H.npy').astype('f8')); r = np.random.default_rng(5)
mnt, mns = np.load(D + 'mnt.npy'), np.load(D + 'mns.npy'); chm = (mns - mnt).astype('f4'); tf = transform.from_origin(76650, 75650, .5, .5); FB = unary_union(foot)
decks = unary_union([LineString(gr[k]).buffer(13) for k in ('adolphe', 'viaduc')]); rails = unary_union([LineString(p).buffer(7) for i, p, t, _ in W if t.get('railway') == 'rail' and t.get('bridge', 'no') != 'no'] or [Point(0, 0)])
mask = features.rasterize([(g, 1) for g in (FB.buffer(1.6), decks, rails)], chm.shape, transform=tf).astype(bool); chm[mask] = 0; s = gaussian_filter(chm, 1.6); T = []
pk = np.zeros(s.shape, bool)
for lo, hi, w in ((3.2, 8, 7), (8, 15, 11), (15, 60, 15)): pk |= (maximum_filter(s, w) == s) & (s >= lo) & (s < hi)
jj, ii = np.nonzero(pk); e, n = 76650 + (ii + .5) / 2, 75650 - (jj + .5) / 2; h = maximum_filter(chm, 5)[jj, ii]; gap = distance_transform_edt(s > 2.2)[jj, ii] / 2
road = gr['Road']; shapely.prepare(road); P = shapely.points(e, n); near = shapely.distance(P, shapely.get_geometry(P, 0)); order = np.argsort(-h); keep = []; tree = {}
for k in order:                                                                               # espacement minimal selon la taille
    c = (int(e[k] // 6), int(n[k] // 6)); rad = np.clip(.22 * h[k], 1.7, 4.2)
    if any((e[k] - x) ** 2 + (n[k] - y) ** 2 < (rad + q) ** 2 * .55 for a in (-1, 0, 1) for b in (-1, 0, 1) for x, y, q in tree.get((c[0] + a, c[1] + b), ())): continue
    if road.contains(P[k]) or not (X0 - 60 < e[k] < X1 + 60 and Y0 - 60 < n[k] < Y1 + 60) or h[k] > 38: continue
    tree.setdefault(c, []).append((e[k], n[k], rad)); keep.append(k)
k = np.array(keep); wd = gr['wood']; shapely.prepare(wd); inw = shapely.contains(wd, P[k]); rad = np.clip(np.where(inw, .2 * h[k] + .8, .27 * h[k] + .6), 1.5, 6.5)
zg = map_coordinates(mnt, [(75650 - n[k]) * 2 - .5, (e[k] - 76650) * 2 - .5], order=1) - OZ; ins = (e[k] > X0) & (e[k] < X1) & (n[k] > Y0) & (n[k] < Y1); zg = np.where(ins, hf(e[k], n[k]), zg)
kind = np.where(h[k] < 5.5, 3, np.where(inw, r.choice([0, 1, 1, 2], len(k)), r.choice([0, 0, 1, 2], len(k)))); con = inw & (r.random(len(k)) < .06) & (h[k] > 12); kind = np.where(con, 4, kind)
CR = unary_union([r['g'].buffer(r['w'] / 2 + .35) for r in gr['R'] if r['h'] not in ('service', 'living_street')]); shapely.prepare(CR)   # rien de solide sur les chaussées ouvertes
q_ = ~shapely.contains_xy(CR, e[k], n[k]); k, zg, rad, kind = k[q_], zg[q_], rad[q_], kind[q_]
np.save(D + 'trees.npy', np.stack([e[k] - OX, n[k] - OY, zg, h[k], rad, kind, r.random(len(k))], -1).astype('f4')); print('arbres', len(k), 'en bois', int(inw.sum()), 'hauteur médiane', round(float(np.median(h[k])), 1))
# --- mobilier : type, x, y, z, cap, échelle, aléa
O = []; shapely.prepare(FB); axes = [q for q in gr['R'] if q['h'] != 'service']; ax_t = shapely.STRtree([q['g'] for q in axes]); ped = [LineString(p) for i, p, t, _ in W if t.get('highway') in ('pedestrian', 'living_street') and len(p) > 1 and t.get('tunnel', 'no') == 'no']; taken = []
def put(t, e, n, ang, s=1.0, z=None, gap=0):
    if not (X0 + 2 < e < X1 - 2 and Y0 + 2 < n < Y1 - 2) or FB.contains(Point(e, n)): return False
    if gap and any((e - a) ** 2 + (n - b) ** 2 < gap * gap for a, b in taken): return False
    taken.append((e, n)) if gap else None; O.append([t, e - OX, n - OY, float(hf(e, n)) + (.0 if road.contains(Point(e, n)) else .12) if z is None else z, ang, s, r.random()]); return True
LAMP, LANT, BENCH, BOLL, TABLE, PARA, SIGN, BIN, CAR, PLANT, FLAG = range(11); old = lambda e, n: 77030 < e < 77720 and n > 74830
for x, y, z, vx, vy in land['lamps']: O.append([LAMP, x, y, z, math.atan2(vy, vx), 1, r.random()])
def lampside(l, off, step, kind):
    for s in np.arange(step / 2, l.length, step):
        a, b = np.array(l.interpolate(s).coords[0]), np.array(l.interpolate(min(s + .5, l.length)).coords[0]); d = (b - a) / max(np.hypot(*(b - a)), 1e-9); m = np.array([-d[1], d[0]])
        for sg in ((1, -1) if int(s / step) % 2 else (-1, 1)):
            q = a + m * sg * off
            if not road.contains(Point(q)) and FB.distance(Point(q)) > .5 and put(kind, *q, math.atan2(-m[1] * sg, -m[0] * sg), gap=step * .62): break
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
    if t.get('amenity') in ('restaurant', 'cafe', 'bar', 'pub', 'ice_cream') and 76990 < p[0] < 77500 and p[1] > 74900:
        q = shapely.ops.nearest_points(FB.boundary, Point(p))[0]; near = min(ped, key=lambda l: l.distance(q)); c = near.interpolate(near.project(q)); d = np.array([c.x - q.x, c.y - q.y]); m = np.hypot(*d)
        if 3 < m < 40:
            d /= m; u = np.array([-d[1], d[0]])
            for a in (1.7, 4.2)[:1 + (m > 9)]:
                for b in (-3.9, -1.3, 1.3, 3.9): z = np.array([q.x, q.y]) + d * a + u * b; FB.distance(Point(z)) > .9 and put(TABLE, *z, math.atan2(d[1], d[0]) + r.normal(0, .15), gap=2.0) and (b in (-3.9, 1.3)) and put(PARA, *(z + u * 1.25), 0, 1)
for c, nx, ny in ((np.array([77174., 75186.]), 38, 11),):                                       # terrasses de la place d'Armes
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
        if g.is_empty or not g.within(box(X0, Y0, X1, Y1)): continue
        R4 = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = R4[1] - R4[0], R4[3] - R4[0]; a, b = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a); la, lb = np.hypot(*a), np.hypot(*b); a, b = a / la, b / lb
        for y in (np.arange(2.4, lb, 11) if lb > 4 else [lb / 2]):
            for x in np.arange(1.4, la, 2.7):
                z = R4[0] + a * x + b * y
                if r.random() < .6 and g.contains(Point(z)) and put(CAR, *z, math.atan2(b[1], b[0]) + math.pi * (r.random() < .5), gap=2.4): nc += 1
o = np.array(O, 'f4'); o = o[~shapely.contains_xy(CR, o[:, 1] + OX, o[:, 2] + OY) | (o[:, 0] == CAR)]; np.save(D + 'props.npy', o); print('mobilier', dict(zip('mat lanterne banc borne table parasol feu corbeille voiture'.split(), np.bincount(o[:, 0].astype(int), minlength=9).tolist())), nc)
