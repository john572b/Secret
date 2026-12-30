"""Sol : relief LiDAR, chaussées, trottoirs avec bordures, places, parcs, rivières, marquages, rails."""
import numpy as np, pickle, shapely, math, json
from shapely.geometry import LineString, Point, box, Polygon
from shapely.ops import unary_union, linemerge
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, minimum_filter, gaussian_filter, map_coordinates
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
from rasterio import features, transform
from common import *
from s16_ouvrages import ponts
from sols import Carte, nivelle
N, W, A = osm(); Z = ZP; CENTRE = S_ == 'c'; TRAMQ = 'wave' in SECTORS[S_]; PTS = [p for p in ponts() if p.P.intersects(box(X0 - 60, Y0 - 60, X1 + 60, Y1 + 60))] if TRAMQ else []; PW = {w['i'] for p in PTS for w in p.ways} | {i for p in PTS for i in p.extra}; PSOL = unary_union([p.P for p in PTS] or [Point(0, 0).buffer(.01)])
ZF = box(X0 - 150, Y0 - 150, X1 + 150, Y1 + 150)
mnt = np.load(D + 'mnt.npy').astype('f8'); smp = lambda a, e, n: map_coordinates(a, [(N1 - np.atleast_1d(n)) * 2 - .5, (np.atleast_1d(e) - E0) * 2 - .5], order=1, mode='nearest')
bld = pickle.load(open(D + 'bld.pkl', 'rb'))
foot = []
for G in bld.geometry:
    t = [shapely.force_2d(p) for p in G.geoms]; t = [p.buffer(0) for p in t if p.area > .05]; foot.append(unary_union(t))
FANTOMES = [(76730, 75743)]                                              # au relevé de 2023, mais absent de la photo aérienne de 2025 : halle foraine du Glacis
foot = [Polygon() if any(not f.is_empty and f.intersects(Point(x)) for x in FANTOMES) else f for f in foot]
pickle.dump(foot, open(D + 'foot.pkl', 'wb')); B = unary_union(foot).buffer(.02)
lay = lambda t: int(float(t.get('layer', 0) or 0)) if str(t.get('layer', 0)).lstrip('-').isdigit() else 0
MOTOR = dict(primary=3.3, secondary=3.2, tertiary=3.1, unclassified=2.8, residential=2.75, living_street=3.6, service=3.2)
BIG = ('Pont Adolphe', 'Pont Viaduc', 'Passerelle cyclable pont Adolphe')
# --- axes routiers
R = []; RD_ = []
for i, p, t, r in W:
    h = t.get('highway')
    if h and h.replace('_link', '') in MOTOR and (CENTRE and h in MOTOR or not CENTRE) and t.get('tunnel', 'no') == 'no' and t.get('area') != 'yes' and len(p) > 1:
        one = t.get('oneway') == 'yes' or t.get('junction') == 'roundabout'; n = t.get('lanes'); n = int(n) if n and n.isdigit() else (1 if one or h in ('service', 'living_street') else 2)
        w = max(n * MOTOR[h.replace('_link', '')], 3.4) + (.6 if h == 'primary' else .3 if h != 'service' else 0)
        if t.get('bridge', 'no') != 'no' and t.get('name') in BIG: continue
        g = LineString(p)
        if not CENTRE and h.endswith('_link'): h = h[:-5]
        if i in DECK_WAYS or i in PW: RD_.append(dict(id=i, g=g, w=w, n=n, one=one, h=h, name=t.get('name'), s='asphalt', br=True, refs=r, park=t)); continue
        if g.intersects(Z if CENTRE else ZF): R.append(dict(id=i, g=g, w=w, n=n, one=one, h=h, name=t.get('name'), s=t.get('surface', 'asphalt'), br=t.get('bridge', 'no') != 'no', refs=r, park=t))
print('axes', len(R), 'km', round(sum(r['g'].intersection(Z).length for r in R) / 1000, 1))
# --- relief : LiDAR lissé, petits ponts comblés
g0 = np.arange(X0, X1 + .1, STEP); g1 = np.arange(Y0, Y1 + .1, STEP); GX, GY = np.meshgrid(g0, g1)
fine = smp(gaussian_filter(mnt, 1.1), GX, GY); soft = smp(gaussian_filter(mnt, 4), GX, GY)
road0 = unary_union([r['g'].buffer(r['w'] / 2 + 1.5) for r in R if not r['br']]); pts = shapely.points(GX.ravel(), GY.ravel())
m = shapely.contains(road0, pts).reshape(GX.shape); near = np.abs(fine - soft) < .5; H = np.where(m & near, soft, fine)
# profil en long des rues : altitude lue sur l'axe, lissée, puis étendue à la largeur de la chaussée
AX, AZ, AW = [], [], []; MS = gaussian_filter(mnt, 2)
for r in R:
    if r['br'] or r['h'] == 'service' or r['g'].length < 4: continue
    c = np.asarray(shapely.segmentize(r['g'], 1.0).coords); z = smp(MS, *c.T); pad = min(12, len(z) - 1); zz = np.concatenate([2 * z[0] - z[pad:0:-1], z, 2 * z[-1] - z[-2:-pad - 2:-1]]); AX.append(c); AZ.append(gaussian_filter1d(zz, 5)[pad:pad + len(z)]); AW.append(np.full(len(z), r['w'] / 2))
if TRAMQ:                                                               # plateforme du tram : profil régulier le long de chaque voie
    for i, p, t, r in W:
        if t.get('railway') != 'tram' or t.get('tunnel', 'no') != 'no' or i in PW or len(p) < 2 or not LineString(p).intersects(ZF): continue
        c = np.asarray(shapely.segmentize(LineString(p), 1.0).coords); z = smp(MS, *c.T); pad = min(12, len(z) - 1); zz = np.concatenate([2 * z[0] - z[pad:0:-1], z, 2 * z[-1] - z[-2:-pad - 2:-1]]); AX.append(c); AZ.append(gaussian_filter1d(zz, 5)[pad:pad + len(z)]); AW.append(np.full(len(z), 1.7))
AX, AZ, AW = np.concatenate(AX), np.concatenate(AZ), np.concatenate(AW); dd, ii = cKDTree(AX).query(np.c_[GX.ravel(), GY.ravel()], k=6); w6 = 1 / (dd + .3) ** 2; zr = (AZ[ii] * w6).sum(1) / w6.sum(1); k = np.clip(1 - (dd[:, 0] - AW[ii[:, 0]] - .8) / 2.6, 0, 1); k = k * k * (3 - 2 * k); H = (H.ravel() * (1 - k) + zr * k).reshape(H.shape)
# chantiers et friches : la fouille du relevé est comblée, le terrain devient une pelouse
lots = [Polygon(o, i).buffer(0) for _, o, i, t in A if len(o) > 3 and t.get('landuse') in ('construction', 'brownfield')]; CHANT = unary_union(lots or [Point(0, 0).buffer(.01)]).intersection(ZF)
fixe = unary_union([r['g'].buffer(r['w'] / 2 + 3.2) for r in R + RD_] + [LineString(p).buffer(5) for i, p, t, r in W if t.get('railway') in ('tram', 'rail') and len(p) > 1] + [p_.P.buffer(6) for p_ in PTS])
H, cb = nivelle(H, GX, GY, CHANT.difference(fixe).difference(B.buffer(2.5)).buffer(-1)); print('chantiers', round(CHANT.area), 'm², comblés jusqu’à', round(cb, 1), 'm')
PONTS = []
for i, p, t, r in W:
    if i in PW: continue
    if not CENTRE and t.get('bridge', 'no') != 'no' and (t.get('highway') in ('residential', 'tertiary', 'living_street', 'service', 'primary', 'secondary', 'unclassified') or TRAMQ and t.get('railway') == 'tram') and i not in DECK_WAYS and i not in OVER:
        P_ = np.array(p, 'f8'); u0, u1 = P_[0] - P_[1], P_[-1] - P_[-2]; u0 /= np.hypot(*u0); u1 /= np.hypot(*u1); P_[0] += u0 * 3; P_[-1] += u1 * 3; g = LineString(P_); w = {'residential': 8, 'tertiary': 10, 'primary': 13, 'secondary': 11}.get(t.get('highway'), 7) / 2 + 2; PONTS.append(g.buffer(w, cap_style='flat')); q = shapely.contains(PONTS[-1], pts); z_ = [max(float(np.median(smp(mnt, *(e_ + np.outer(np.arange(0, 5), u_)).T))) for e_ in (e0,)) for e0, u_ in ((P_[0], u0), (P_[-1], u1))]   # culées lues sur la route, à terre, de part et d'autre
        k = shapely.line_locate_point(g, pts[q]) / g.length; H.ravel()[q] = np.maximum(H.ravel()[q], z_[0] + (z_[1] - z_[0]) * k); continue
    if t.get('bridge', 'no') != 'no' and t.get('highway') in ('residential', 'tertiary', 'living_street', 'service', 'primary') and t.get('name') not in BIG and i not in DECK_WAYS:
        g = LineString(p); w = {'residential': 7, 'tertiary': 9, 'primary': 12}.get(t['highway'], 6) / 2 + 1.5; q = shapely.contains(g.buffer(w, cap_style='flat'), pts); a, b = smp(mnt, *p[0]), smp(mnt, *p[-1])
        k = shapely.line_locate_point(g, pts[q]) / g.length; H.ravel()[q] = np.maximum(H.ravel()[q], a + (b - a) * k)
if not CENTRE:                                                          # culées : la route arrive au niveau du tablier, lu dans le relevé de surface
    mns_ = np.load(D + 'mns.npy').astype('f8')
    SPN = spans(W)
    for a, b, d in SPN:
        l_ = np.hypot(*(b - a)); u_ = (b - a) / l_; d['z0'], d['z1'] = (float(np.median(smp(mns_, *(p_ + np.outer(np.arange(-3, 4), [u_[1], -u_[0]])).T))) for p_ in (a, b)); x_, y_ = GX - a[0], GY - a[1]; s_ = x_ * u_[0] + y_ * u_[1]; v_ = np.abs(x_ * u_[1] - y_ * u_[0]); ends = (v_ < d['half'] + 1.5) & ((s_ > -10) & (s_ < 2.6) | (s_ > l_ - 2.6) & (s_ < l_ + 10)); line = d['z0'] + (d['z1'] - d['z0']) * s_ / l_; k_ = np.clip(np.where(s_ < l_ / 2, (s_ + 10) / 6, (l_ + 10 - s_) / 6), 0, 1); H = np.where(ends, H * (1 - k_) + line * k_, H); print('tablier', d['k'], round(l_, 1), 'm, cotes', round(d['z0'], 2), round(d['z1'], 2))
    for p_ in PTS:                                                      # raccord de la chaussée aux deux bouts de chaque tablier
        for e_, u_, z_ in p_.ends:
            x_, y_ = GX - e_[0], GY - e_[1]; s_ = x_ * u_[0] + y_ * u_[1]; v_ = np.abs(x_ * u_[1] - y_ * u_[0]); hw = 2.5 if p_.ped else 7.5; k_ = np.where((v_ < hw) & (s_ > -7) & (s_ < 14), np.clip((14 - s_) / 9, 0, 1) * np.clip((hw - v_) / 2 + .2, 0, 1), 0); H = H * (1 - k_) + (z_ + OZ) * k_
hf = Height(H - OZ); np.save(D + 'H.npy', (H - OZ).astype('f4'))
if not CENTRE:                                                          # raccord exact des altitudes avec le centre, déjà construit
  for k_ in [q for q in SECTORS if SECTORS[q].get('wave', -1) < SECTORS[S_]['wave'] and zone_of(q).distance(ZP) < 30] if TRAMQ else ('c', 'neudorf') if S_ == 'findel' else ('c',):
    c = SECTORS[k_]['box']; F_ = D0 + ('' if k_ == 'c' else k_ + '/') + 'H.npy'; on = (GX >= c[0]) & (GX <= c[2]) & (GY >= c[1]) & (GY <= c[3])
    if TRAMQ: on &= shapely.intersects_xy(zone_of(k_), GX, GY)
    if on.any():
        from scipy.ndimage import distance_transform_edt
        gc = np.load(F_).astype('f8') + OZ; v = gc[((GY[on] - c[1]) / STEP).astype(int), ((GX[on] - c[0]) / STEP).astype(int)]; dl = np.zeros_like(H); dl[on] = v - H[on]; ds, (a, b) = distance_transform_edt(~on, return_indices=True); print('raccord avec', k_, ': écart max', round(float(np.abs(dl[on]).max()), 2), 'm, médian', round(float(np.median(np.abs(dl[on]))), 3)); H = np.where(on, H + dl, H + dl[a, b] * np.clip(1 - ds * STEP / 12, 0, 1)); hf = Height(H - OZ); np.save(D + 'H.npy', (H - OZ).astype('f4'))
# --- classes
area = lambda f: unary_union([Polygon(o, i).buffer(0) for _, o, i, t in A if len(o) > 3 and f(t)] or [Point(0, 0).buffer(.1)]).intersection(Z if CENTRE else Z.buffer(8, join_style='mitre'))
AD0, AD1 = np.array([76985.5, 74939.0]), np.array([77060.5, 74803.0]); adolphe = LineString([AD0, AD1]).buffer(9.6, cap_style='flat'); SP = spans(W) if CENTRE else SPN
VI0, VI1 = np.array([77500.5, 74486.0]), np.array([77501.5, 74684.0]); viaduc = LineString([VI0, VI1]).buffer(9.4, cap_style='flat')
if not CENTRE: adolphe = unary_union([LineString([a, b]).buffer(d['half'] + .4, cap_style='flat') for a, b, d in SP] or [Point(0, 0).buffer(.1)]); viaduc = Point(0, 0).buffer(.1)
clear = B.buffer(1.1, join_style='mitre')
rp = lambda q: unary_union([r['g'].buffer(r['w'] / 2, cap_style='round', join_style='round') for r in q])
sett = [r for r in R if r['s'] in ('sett', 'cobblestone', 'paving_stones')]; asph = [r for r in R if r not in sett]
LC = Carte(); herbe = LC.zones((91, 80, 92)); PK = area(lambda t: t.get('amenity') == 'parking' and t.get('parking') not in ('underground', 'multi-storey', 'rooftop')).difference(herbe.buffer(-.3))      # les îlots plantés des parkings restent verts
Ra = unary_union([rp(asph), PK, area(lambda t: t.get('highway') == 'service')]).difference(clear)
if not CENTRE: Ra = unary_union([Ra] + [LineString(p).buffer((int(t.get('lanes', 2) or 2) if str(t.get('lanes', 2)).isdigit() else 2) * 1.8 + 1.6, cap_style='flat') for i, p, t, r in W if t.get('highway') in ('motorway', 'motorway_link', 'trunk', 'trunk_link') and i not in PW and t.get('bridge', 'no') == 'no' and t.get('tunnel', 'no') == 'no'] + [LineString(p).buffer(11) for i, p, t, r in W if t.get('aeroway') == 'taxiway'] + [area(lambda t: t.get('aeroway') == 'apron')]).difference(clear)
Ra = Ra.buffer(1.2).buffer(-2.4).buffer(1.2).intersection(Z).difference(adolphe).difference(viaduc)       # arrondit les angles de carrefour
Rs = rp(sett).difference(clear).buffer(.8).buffer(-1.6).buffer(.8).intersection(Z).difference(Ra).difference(adolphe).difference(viaduc)
TW = [(LineString(p), t.get('surface') == 'grass') for i, p, t, r in W if t.get('railway') == 'tram' and t.get('tunnel', 'no') == 'no' and i not in PW and len(p) > 1]; tram = [g for g, _ in TW if g.intersects(Z)]; Tg = unary_union([g.buffer(2.1, cap_style='flat') for g, v in TW if v and not CENTRE] or [Point(0, 0).buffer(.01)])
Tb = unary_union([t.buffer(1.45, cap_style='flat') for t in tram] or [Point(0, 0).buffer(.01)]).union(Tg).intersection(Z).difference(B).difference(adolphe)
ballast = Point(0, 0).buffer(.01).union(unary_union([LineString(p).buffer(8.5) for i, p, t, r in W if t.get('railway') == 'rail' and t.get('tunnel', 'no') == 'no' and t.get('bridge', 'no') == 'no' and len(p) > 1] or [Point(0, 0).buffer(.01)]).buffer(-5.)).intersection(Z) if TRAMQ else Point(0, 0).buffer(.01)
water = unary_union([area(lambda t: t.get('natural') == 'water' or t.get('waterway') == 'riverbank')] + [LineString(p).buffer(1.6 if 'trusse' in (t.get('name') or '') else 4.5).intersection(Z) for i, p, t, r in W if t.get('waterway') in ('river', 'stream') and t.get('tunnel', 'no') == 'no']).difference(B)
if PONTS: water = water.difference(unary_union(PONTS).buffer(2.2))                # la rivière passe sous la chaussée : elle ne la recreuse pas
# plan d'eau : le relevé LiDAR y est bruité, on y pose un niveau lissé le long du cours
wb = water.buffer(1.8); shapely.prepare(wb); wm = shapely.contains_xy(wb, GX, GY); lv = np.where(wm, H, 1e4)
for _ in range(3): lv = np.where(wm, minimum_filter(lv, 5), 1e4)
q0, wt = np.where(wm, lv, 0.), wm.astype('f8')
for _ in range(3): q0 = np.where(wm, gaussian_filter(q0, 7) / np.maximum(gaussian_filter(wt, 7), 1e-6), 0.)
H = np.where(wm, q0 + .1, H); hf = Height(H - OZ); np.save(D + 'H.npy', (H - OZ).astype('f4'))
green = area(lambda t: t.get('landuse') in ('grass', 'village_green', 'flowerbed', 'allotments', 'orchard', 'meadow', 'cemetery') or t.get('leisure') in ('park', 'garden', 'pitch', 'dog_park') and t.get('surface') not in ('paving_stones', 'sett'))
wood = area(lambda t: t.get('natural') in ('wood', 'scrub', 'heath') or t.get('landuse') == 'forest'); rock = area(lambda t: t.get('natural') == 'bare_rock')
plaza = area(lambda t: t.get('highway') == 'pedestrian' or t.get('highway') == 'footway' and t.get('area') == 'yes' or t.get('area:highway') == 'pedestrian' or t.get('place') == 'square')
path = unary_union([LineString(p).buffer({'cycleway': 1.5, 'track': 1.6, 'pedestrian': 2.2}.get(t['highway'], 1.1)) for i, p, t, r in W if i not in PW and t.get('highway') in ('footway', 'path', 'cycleway', 'steps', 'track', 'pedestrian') and t.get('tunnel', 'no') == 'no' and lay(t) < 1 and len(p) > 1] + [LineString(o).buffer(1.1) for _, o, i, t in A if len(o) > 3 and t.get('highway') in ('footway', 'path', 'cycleway') and t.get('area') != 'yes'] or [Point(0, 0).buffer(.01)]).intersection(Z)     # un sentier en boucle reste un sentier
# verdure réelle hors polygones OSM, lue sur l'orthophoto
OF, OE, ON, ps = ('ortho_far.png', 74250, 78000, 6000 / 3750) if CENTRE else ('ortho_far2.png', 73250, 80264, 1.6); o = np.asarray(Image.open(D0 + OF).convert('RGB').crop([int((X0 - OE) / ps) - 2, int((ON - Y1) / ps) - 2, int((X1 - OE) / ps) + 3, int((ON - Y0) / ps) + 3])).astype('f4'); OE += (int((X0 - OE) / ps) - 2) * ps; ON -= (int((ON - Y1) / ps) - 2) * ps
r0, r1, c0, c1 = round((ON - Y1) / ps), round((ON - Y0) / ps), round((X0 - OE) / ps), round((X1 - OE) / ps); q = o[r0:r1, c0:c1]; ex = gaussian_filter((2 * q[..., 1] - q[..., 0] - q[..., 2]) / (q.sum(-1) + 1), 1.2)
tf = transform.from_bounds(X0, Y0, X1, Y1, q.shape[1], q.shape[0]); gm = unary_union([shapely.geometry.shape(s) for s, v in features.shapes((ex > .035).astype('u1'), mask=ex > .035, transform=tf)]).buffer(1.5).buffer(-2.5).buffer(1).simplify(.5)
# terre nue et champs secs : chantiers et cultures d'OpenStreetMap, sols ocre de l'orthophoto (hors emprises bâties)
if False: dry = gaussian_filter((q[..., 0] - q[..., 2]) / (q.sum(-1) + 1), 1.6) > .042; terre = unary_union([shapely.geometry.shape(s) for s, v in features.shapes(dry.astype('u1'), mask=dry, transform=tf)] or [Point(0, 0).buffer(.01)]).buffer(1.5).buffer(-4).buffer(2.5).simplify(.5).union(area(lambda t: t.get('landuse') in ('construction', 'brownfield', 'greenfield', 'farmland'))).difference(B.buffer(3)).difference(plaza)
houppe, champ = LC.zones((70,)), LC.zones((92,), amin=400.)
champ = champ.union(area(lambda t: t.get('landuse') == 'farmland')).buffer(0); green = green.difference(area(lambda t: t.get('leisure') == 'pitch' and t.get('surface') in ('asphalt', 'concrete', 'tartan', 'clay', 'sand', 'acrylic'))); plaza = plaza.difference(herbe)
urban = unary_union([r['g'].buffer(r['w'] / 2 + 2.6) for r in R] + [t.buffer(4) for t in tram]).difference(green)
gy, gx = np.gradient(gaussian_filter(H, .8), STEP); slope = np.hypot(gx, gy)
def poke(p0, p1, crown, w=9.0):
    """Bandes où le terrain affleure sous un tablier : on les retire, sinon il traverse la chaussée du pont."""
    L_ = np.linalg.norm(p1 - p0); u = (p1 - p0) / L_; n = np.array([-u[1], u[0]]); s_ = np.arange(0, L_, .5) + .25; a, b = float(hf(*(p0 - u))), float(hf(*(p1 + u))); zd = a + (b - a) * s_ / L_ + crown * np.sin(np.pi * s_ / L_)
    y = np.linspace(-w, w, 37); q = p0 + s_[:, None, None] * u + y[None, :, None] * n; hit = (hf(q[..., 0].ravel(), q[..., 1].ravel()).reshape(q.shape[:2]).max(1) > zd - .6); print('affleurement sous tablier', hit.sum() / 2, 'm')
    return [Polygon([p0 + u * (t - .25) - n * w, p0 + u * (t + .25) - n * w, p0 + u * (t + .25) + n * w, p0 + u * (t - .25) + n * w]) for t in s_[hit]]
def only(q): return shapely.union_all([p for p in shapely.get_parts(shapely.set_precision(shapely.make_valid(q), 1e-4)) if p.geom_type == 'Polygon' and p.area > 1e-4], grid_size=1e-4)
cutP = []
for p_ in PTS:                                                              # sous un tablier, le terrain qui affleure est retiré jusqu'au bord exact du pont
    b_ = p_.P.intersection(Z).bounds if p_.P.intersects(Z) else None
    if not b_: continue
    qx, qy = np.meshgrid(np.arange(b_[0] - 1, b_[2] + 1) + .5, np.arange(b_[1] - 1, b_[3] + 1) + .5); shapely.prepare(p_.P); m_ = shapely.contains_xy(p_.P.buffer(1), qx, qy); qx, qy = qx[m_], qy[m_]; m_ = hf(qx, qy) > p_.z(qx, qy) - .75; qx, qy = qx[m_], qy[m_]
    if len(qx): cutP.append(unary_union(shapely.box(qx - .6, qy - .6, qx + .6, qy + .6)).intersection(p_.P))
gm = herbe.union(houppe.difference(urban)).union(CHANT.difference(fixe.buffer(-1.4))).difference(plaza).difference(champ)        # sous un arbre d'alignement, le trottoir reste dallé
svc = unary_union([r['g'].buffer(r['w'] / 2 + 7) for r in R if r['h'] == 'service'] or [Point(0, 0).buffer(.01)]); affaire = area(lambda t: t.get('landuse') in ('retail', 'industrial', 'railway') or t.get('amenity') in ('fuel', 'fire_station', 'bus_station'))
trot = unary_union([r['g'].buffer(r['w'] / 2 + 3.) for r in R if r['h'] != 'service'] + [t.buffer(5) for t in tram] or [Point(0, 0).buffer(.01)])
cour = unary_union([svc, affaire]).intersection(Z).difference(trot).difference(B.buffer(1.4)).buffer(-1.6).buffer(1.6).simplify(.3)          # abords des voies de service, commerces et ateliers : asphalte
if not CENTRE: ballast = only(ballast)
# terrain vague : sol construit sans usage connu, à plus de 10 m d'un bâtiment et de 4 m d'une rue ; une pelouse, plutôt qu'un dallage qui n'existe pas
usage = area(lambda t: 'aeroway' in t or t.get('landuse') == 'railway' or t.get('railway') in ('platform', 'station') or t.get('public_transport') == 'platform' or t.get('leisure') in ('stadium', 'playground') or t.get('leisure') == 'pitch' or t.get('amenity') in ('fuel', 'bus_station', 'marketplace') or t.get('place') == 'square' or t.get('highway') in ('pedestrian', 'platform', 'service') or t.get('highway') == 'footway' and t.get('area') == 'yes')
VAGUE = Z.difference(unary_union([B.buffer(10), Ra.buffer(4), Rs.buffer(4), Tb.buffer(4), plaza, usage, cour, water, rock, green, gm, champ, wood] + [t.buffer(6) for t in tram])); VAGUE = unary_union([p for p in shapely.get_parts(VAGUE) if p.area > 40] or [Point(0, 0).buffer(.01)]); gm = gm.union(VAGUE.buffer(.05)).difference(plaza); print('terrain vague rendu à la pelouse', round(VAGUE.area), 'm²')
bosquet = unary_union([p for p in shapely.get_parts(wood.buffer(-7).buffer(7.5).intersection(wood)) if p.area > 5000] or [Point(0, 0).buffer(.01)])                 # feuilles mortes dans les vrais bois seulement ; herbe sous les rangées d'arbres
Tb, Ra, Rs, water, green, wood, rock, plaza, path, gm, urban, champ, cour = map(only, (Tb, Ra, Rs, water, green, wood, rock, plaza, path, gm, urban, champ, cour))
cls, rest = [], Z.difference(B.buffer(-.35)).difference(unary_union((poke(AD0, AD1, .35) + poke(VI0, VI1, 0) if CENTRE else sum((poke(a, b, 0, d['half'] + .2) for a, b, d in SP), []) + cutP) or [Point(0, 0).buffer(.1)]))
def take(name, g):
    global rest
    if True:                                                             # arrondi au dixième de millimètre : les découpes restent valides sur les grands secteurs
        g = only(shapely.intersection(rest, only(g), grid_size=1e-4)); rest = only(shapely.difference(rest, g, grid_size=1e-4))
    cls.append((name, g)); print(name, round(g.area), end=' | ', flush=True)
Tram = Tb.difference(Rs); Road = unary_union([Ra, Rs, Tram]).buffer(0)
Raised0 = Z.difference(Road); kerb = Road.buffer(.17, join_style='mitre').difference(Road).difference(water).difference(wood).difference(unary_union([green, gm]))
take('tgrass', Tram.intersection(Tg.difference(Ra.buffer(.4)))) if not CENTRE else None; take('tram', Tram); take('asphalt', Ra); take('sett', Rs); take('water', water); take('kerb', kerb.difference(wood.buffer(.5)))
take('path', path.intersection(unary_union([green, wood, gm, champ])).difference(plaza)); take('plaza', plaza); take('rock', rock); take('ballast', ballast) if TRAMQ else None; take('wood', bosquet.difference(urban)); take('grass', green.union(wood.difference(bosquet).difference(urban))); take('champ', champ.difference(urban)); take('gm', gm); take('cour', cour); take('pave', rest); print()
green = unary_union([green, gm, champ])
pickle.dump(dict(cls=cls, R=R, tram=tram, ponts=PTS, adolphe=(AD0, AD1), viaduc=(VI0, VI1), spans=SP, Rdeck=RD_, Road=Road, water=water, wood=wood, green=green, chant=CHANT, pk=PK, plaza=plaza), open(D + 'ground.pkl', 'wb'))
# --- maillage
T = lambda h: srgb(h)
STY = dict(tgrass=('grass', T('#557338'), 0), ballast=('rubble', T('#77726b'), .02), tram=('granite', T('#a39c90'), 0), asphalt=('asphalt', T('#5d5d5f'), 0), sett=('sett', T('#7d766d'), 0), water=('water', T('#2f3a30'), -.25), kerb=('granite', T('#b5ada0'), .12), path=('lawn', T('#a99a80'), .06), champ=('grass', T('#727a42'), .06), cour=('asphalt', T('#6a6a6b'), .12),
           plaza=('sett_square', T('#a79c8b'), .12), rock=('cliff', T('#a88f6b'), 0), wood=('forest', T('#4d4b2d'), 0), grass=('grass', T('#557338'), .1), gm=('grass', T('#506e36'), .06), pave=('sidewalk', T('#97948d'), .12))
cx, cy = np.meshgrid(np.arange(X0, X1, STEP), np.arange(Y0, Y1, STEP)); cells = shapely.box(cx.ravel(), cy.ravel(), cx.ravel() + STEP, cy.ravel() + STEP); tree = shapely.STRtree(cells)
nrm = lambda e, n: (lambda a, b: np.stack([-a, -b, np.ones_like(a)], -1) / np.sqrt(a * a + b * b + 1)[..., None])((hf(e + 1, n) - hf(e - 1, n)) / 2, (hf(e, n + 1) - hf(e, n - 1)) / 2)
G = Geo(); offs = np.zeros(0)
def emit(v, t, name):
    l, c, dz = STY[name]; e, n = v[:, 0], v[:, 1]; z = hf(e, n); nn = nrm(e, n); G.add(np.stack([e - OX, n - OY, z + dz], -1), nn, np.stack([e - OX, n - OY], -1), L[l], c, t)
for name, g in cls:
    for pg in (g.geoms if hasattr(g, 'geoms') else [g]):
        if pg.geom_type != 'Polygon' or pg.area < .02: continue
        shapely.prepare(pg); q = tree.query(pg, 'intersects'); full = shapely.contains_properly(pg, cells[q]); f = q[full]
        if len(f):
            e, n = cx.ravel()[f], cy.ravel()[f]; v = np.stack([np.stack([e + a * STEP, n + b * STEP], -1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1).reshape(-1, 2); uq, inv = np.unique(v, axis=0, return_inverse=True); inv = inv.reshape(-1, 4)
            emit(uq, inv[:, [0, 1, 2, 0, 2, 3]].reshape(-1), name)
        for c in shapely.intersection(pg, cells[q[~full]]):
            for s in (c.geoms if hasattr(c, 'geoms') else [c]):
                if s.geom_type == 'Polygon' and s.area > 1e-3:
                    v, t = tri(s)
                    if len(t): emit(v, t.reshape(-1), name)
# faces verticales des bordures
GR_ = unary_union([green, wood]); shapely.prepare(GR_)
up = unary_union([g.buffer(.01) for n, g in cls if n in ('kerb', 'pave', 'plaza', 'grass', 'gm', 'champ', 'cour')]); shapely.prepare(up)
def rings(g):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.geom_type == 'Polygon': yield np.asarray(shapely.orient_polygons(p).exterior.coords); yield from (np.asarray(i.coords) for i in shapely.orient_polygons(p).interiors)
for r in rings(shapely.segmentize(Road.simplify(.02), 2.0)):
    a, b = r[:-1], r[1:]; d = b - a; l = np.hypot(*d.T); k = l > .02; a, b, d, l = a[k], b[k], d[k], l[k]; o = np.stack([d[:, 1], -d[:, 0]], -1) / l[:, None]; mid = (a + b) / 2 + o * .05   # l'extérieur est à droite
    k = shapely.contains_xy(up, mid[:, 0], mid[:, 1]); a, b, l, o = a[k], b[k], l[k], o[k]; za, zb = hf(*a.T), hf(*b.T); u = np.cumsum(l) - l
    if not len(a): continue
    P = np.stack([np.stack([b[:, 0] - OX, b[:, 1] - OY, zb - .03], -1), np.stack([a[:, 0] - OX, a[:, 1] - OY, za - .03], -1), np.stack([a[:, 0] - OX, a[:, 1] - OY, za + .12], -1), np.stack([b[:, 0] - OX, b[:, 1] - OY, zb + .12], -1)], 1).reshape(-1, 3)
    nn = np.repeat(np.concatenate([-o, np.zeros((len(o), 1))], 1), 4, 0); U = np.stack([np.stack([u + l, 0 * u], -1), np.stack([u, 0 * u], -1), np.stack([u, 0 * u + .15], -1), np.stack([u + l, 0 * u + .15], -1)], 1); i = np.arange(len(a))[:, None] * 4
    gs = shapely.contains_xy(GR_, *((a + b) / 2 + o * .25).T); U = U - np.floor(U[:, :1] / 16) * 16
    for q, la, ti in ((~gs, 'granite', '#b5ada0'), (gs, 'forest', '#4c4630')): m_ = np.repeat(q, 4); G.add(P[m_], nn[m_], U.reshape(-1, 2)[m_], L[la], T(ti), (np.arange(q.sum())[:, None] * 4 + [0, 1, 2, 0, 2, 3]))
print('mailles', flush=True)
# berges et sous-face : aucun jour entre l'eau, le sol et les emprises bâties
for r in rings(shapely.segmentize(water.simplify(.05), 2.0)):
    a, b = r[:-1], r[1:]; d = b - a; l = np.hypot(*d.T); k = l > .02; a, b, d, l = a[k], b[k], d[k], l[k]
    if not len(a): continue
    o = np.stack([d[:, 1], -d[:, 0]], -1) / l[:, None]; za, zb = hf(*a.T), hf(*b.T); u = (np.cumsum(l) - l) % 16; e3 = lambda p, z: np.stack([p[:, 0] - OX, p[:, 1] - OY, z], -1)
    P = np.stack([e3(b, zb - .7), e3(a, za - .7), e3(a, za + .13), e3(b, zb + .13)], 1).reshape(-1, 3); U = np.stack([np.stack([u + l, 0 * u], -1), np.stack([u, 0 * u], -1), np.stack([u, 0 * u + .8], -1), np.stack([u + l, 0 * u + .8], -1)], 1)
    k = np.repeat(shapely.contains_xy(Z, *((a + b) / 2 + o * .1).T), 4)     # pas de berge en travers de la rivière au bord du secteur
    if not k.any(): continue
    P, U, o = P[k], U.reshape(-1, 2)[k], o[k[::4]]; a = a[k[::4]]
    G.add(P, np.repeat(np.concatenate([-o, np.zeros((len(o), 1))], 1), 4, 0), U.reshape(-1, 2), L['rubble'], T('#7d7058'), np.arange(len(a))[:, None] * 4 + [0, 1, 2, 0, 2, 3])
print('berges', flush=True)
ux, uy = np.meshgrid(np.arange(X0, X1, 4.), np.arange(Y0, Y1, 4.)); B3 = B.buffer(3); shapely.prepare(B3); k = shapely.contains_xy(B3, ux + 2, uy + 2) & (np.ones(ux.shape, bool) if CENTRE else shapely.contains_xy(ZP.buffer(2), ux + 2, uy + 2)); ux, uy = ux[k], uy[k]; v = np.stack([np.stack([ux + a, uy + b], -1) for a, b in ((0, 0), (4, 0), (4, 4), (0, 4))], 1).reshape(-1, 2)
z = np.min([hf(*(v + d).T) for d in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))], 0) - .35; G.add(np.stack([v[:, 0] - OX, v[:, 1] - OY, z], -1), [0, 0, 1], v - (OX, OY), L['sidewalk'], T('#8b8274'), np.arange(len(ux))[:, None] * 4 + [0, 1, 2, 0, 2, 3])
G.save('ground')
if not CENTRE: print('dalles', len(ux), flush=True)
json.dump(dict(slope=float(slope.max()), z=[float(H.min()), float(H.max())]), open(D + 'ground.json', 'w'))
