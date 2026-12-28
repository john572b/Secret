"""Ouvrages des quartiers du tram : chaque pont d'OSM devient un tablier à l'altitude relevée au laser (surface 2024), droit ou courbe.
Calculé une fois pour toute la zone, pour que deux quartiers voisins dessinent le même pont. Écrit ponts.pkl."""
import numpy as np, pickle, shapely, math, os
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union
from scipy.ndimage import map_coordinates, median_filter, gaussian_filter1d
from scipy.spatial import cKDTree
from common import *
WIDTH = dict(motorway=3.7, motorway_link=4.2, trunk=3.6, trunk_link=4.2, primary=3.3, secondary=3.2, tertiary=3.1, unclassified=2.8, residential=2.75, living_street=3.6, service=3.2)
# ouvrages achevés après le relevé laser de 2024 (ou mal vus par lui) : cotes des deux bouts lues sur la route et flèche, en mètres
PROFIL = {643092133: (296.7, 297.05, 0), 643084250: (301.43, 303.9, 1.37), 532311327: (297.9, 296.5, 0)}
SANS = {952043544, 952043545, 952043546, 952043548, 952043550, 1050476022}               # rampes du parking à étages de la gare : portées par le bâtiment

class Pont:
    """Tablier : contour P, chaussée R, voie du tram T, voie ferrée F, axes échantillonnés (X, Z)."""
    def __init__(s, **k): s.__dict__.update(k); s.t = None
    def z(s, e, n):
        if s.t is None: s.t = cKDTree(s.X)
        q = np.c_[np.ravel(e), np.ravel(n)]; d, i = s.t.query(q, k=min(6, len(s.X))); d, i = d.reshape(len(q), -1), i.reshape(len(q), -1); w = 1 / (d + .25) ** 2; return ((s.Z[i] * w).sum(1) / w.sum(1)).reshape(np.shape(e))
    def __getstate__(s): return {k: v for k, v in s.__dict__.items() if k != 't'}
    def __setstate__(s, d): s.__dict__.update(d); s.t = None
def ponts():
    f = D0 + 'ponts.pkl'; import s16_ouvrages as m
    if not os.path.exists(f): return []
    class U(pickle.Unpickler):
        def find_class(s, a, b): return m.Pont if b == 'Pont' else super().find_class(a, b)
    return U(open(f, 'rb')).load()
def lanes(t, h):
    n = t.get('lanes'); one = t.get('oneway') == 'yes' or h.startswith('motorway') or t.get('junction') == 'roundabout'; return int(n) if n and n.isdigit() else (2 if h in ('motorway', 'trunk') else 1 if one or h == 'service' else 2)
def main():
    new = [k for k in SECTORS if 'wave' in SECTORS[k]]; Z = shapely.union_all([zone_of(k) for k in new]); old = shapely.union_all([zone_of(k) for k in SECTORS if k not in new]); shapely.prepare(Z)
    RS = []
    for k in new: b = SECTORS[k]['box']; RS.append((zone_of(k), b[0] - 100, b[3] + 100, np.load(f'{D0}{k}/mns.npy', mmap_mode='r'), np.load(f'{D0}{k}/mnt.npy', mmap_mode='r')))
    def smp(e, n, w):
        o = np.full(len(e), np.nan)
        for z, e0, n1, *a in RS:
            a = a[w]; y, x = (n1 - n) * 2 - .5, (e - e0) * 2 - .5; m = np.isnan(o) & (x > 1) & (y > 1) & (x < a.shape[1] - 2) & (y < a.shape[0] - 2)
            if m.any(): j0, j1, i0, i1 = int(y[m].min()), int(y[m].max()) + 2, int(x[m].min()), int(x[m].max()) + 2; o[m] = map_coordinates(np.asarray(a[j0:j1, i0:i1], 'f8'), [y[m] - j0, x[m] - i0], order=1, mode='nearest')
        return o
    N, W, A = pickle.load(open(D0 + 'osm_all.pkl', 'rb')); C = []
    for i, p, t, r in W:
        h = t.get('highway') or ''; rw = t.get('railway') or ''
        if t.get('bridge', 'no') == 'no' or i in DECK_WAYS or i in OVER or i in SANS or len(p) < 2 or t.get('area') == 'yes': continue
        g = LineString(p)
        if not g.intersects(Z) or g.intersection(old).length > .5 * g.length or g.length < 5: continue
        if h in WIDTH: k = 'route'; n = lanes(t, h); w = max(n * WIDTH[h], 3.4) + (.6 if h == 'primary' else .3); side = .9 if h[:5] in ('motor', 'trunk') else .6 if h == 'service' else 2.0
        elif rw == 'tram': k, n, w, side = 'tram', 0, 2.9, 1.0
        elif rw == 'rail': k, n, w, side = 'rail', 0, 3.6, .9
        elif h in ('footway', 'path', 'cycleway', 'pedestrian', 'track'): k, n, w, side = 'pied', 0, 0, 1.6 if h != 'pedestrian' else 2.5
        else: continue
        C.append(dict(i=i, g=g, k=k, n=n, w=w, side=side, h=h, t=t, r=r, lay=int(t['layer']) if t.get('layer', '').lstrip('-').isdigit() else 1, pg=g.buffer(w / 2 + side, cap_style='flat')))
    # ponts d'un même ouvrage : contours qui se touchent, au même niveau
    par = list(range(len(C))); 
    def fd(a):
        while par[a] != a: a = par[a]
        return a
    for a in range(len(C)):
        for b in range(a):
            if (C[a]['k'] == 'pied') != (C[b]['k'] == 'pied'): continue                    # passerelles à part ; celles qui longent un tablier s'y ajoutent plus bas
            if C[a]['pg'].distance(C[b]['pg']) < .9 and (set(C[a]['r']) & set(C[b]['r']) or C[a]['lay'] == C[b]['lay'] and not C[a]['g'].crosses(C[b]['g'])): par[fd(a)] = fd(b)
    Gp = {}; [Gp.setdefault(fd(a), []).append(C[a]) for a in range(len(C))]; out = []; skip = []; add = {}
    big = {k: unary_union([c['pg'] for c in q]).buffer(2.2) for k, q in Gp.items() if q[0]['k'] != 'pied'}
    for k, q in list(Gp.items()):
        if q[0]['k'] != 'pied': continue
        for c in list(q):
            for b, g in big.items():
                if g.intersection(c['g']).length > .75 * c['g'].length and abs(c['lay'] - Gp[b][0]['lay']) < 1: add.setdefault(b, []).append(c); q.remove(c); break
        if not q: del Gp[k]
    for key, q in Gp.items():
        ped = q[0]['k'] == 'pied'; X, ZZ, ends, bad = [], [], [], []; clear = []
        for part in shapely.get_parts(shapely.line_merge(unary_union([c["g"] for c in q]))):
            c = np.asarray(part.coords); u0, u1 = c[0] - c[1], c[-1] - c[-2]; u0 /= np.hypot(*u0); u1 /= np.hypot(*u1); al = [Point(e).buffer(.4) for e in (c[0], c[-1])]; free = [sum(Point(z).distance(Point(e)) < .4 for y in q for z in (y['g'].coords[0], y['g'].coords[-1])) < 2 for e in (c[0], c[-1])]
            if free[0]: c = np.r_[[c[0] + u0 * 4], c]
            if free[1]: c = np.r_[c, [c[-1] + u1 * 4]]
            s = np.asarray(shapely.segmentize(LineString(c), 1.0).coords); d = np.gradient(s, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; m = np.stack([-d[:, 1], d[:, 0]], -1)
            z = np.stack([smp(*(s + m * o).T, 0) for o in (-1.6, -.8, 0, .8, 1.6)]); gr = smp(*s.T, 1); z = np.sort(z, 0)[1]; ok = np.isfinite(z)
            if ok.mean() < .3: continue
            z = np.interp(np.arange(len(z)), np.nonzero(ok)[0], z[ok]); gr = np.where(np.isfinite(gr), gr, z - 5)
            if ped or np.abs(np.diff(median_filter(z, min(len(z) // 2 * 2 - 1, 21), mode='nearest'))).max(initial=0) > .16:      # passerelle couverte, câbles, passage supérieur : courbe simple, sans les points aberrants
                t_ = np.linspace(-1, 1, len(z)); m_ = np.ones(len(z), bool)
                for _ in range(6): cf = np.polyfit(t_[m_], z[m_], 2 if len(z) > 30 else 1); e_ = np.abs(np.polyval(cf, t_) - z); m_ = e_ <= max(.25, np.quantile(e_, .7))
                z = np.polyval(cf, t_); bad.append(float((e_ > .8).mean()))
            k = min(len(z) // 2 * 2 - 1, 21); z = median_filter(z, k, mode='nearest') if k > 2 else z; pad = min(20, len(z) - 1); zz = np.concatenate([2 * z[0] - z[pad:0:-1], z, 2 * z[-1] - z[-2:-pad - 2:-1]]); z = gaussian_filter1d(zz, 6)[pad:pad + len(z)]
            pf = next((v for k_, v in PROFIL.items() if any(x['i'] == k_ for x in q)), None)
            if pf:                                                       # même profil pour toutes les voies de l'ouvrage, d'ouest en est ou du nord au sud
                e_ = np.concatenate([np.asarray(x['g'].coords) for x in q]); ax = np.linalg.svd(e_ - e_.mean(0), full_matrices=False)[2][0]; ax = ax if ax @ ([1, 0] if abs(ax[0]) > abs(ax[1]) else [0, -1]) > 0 else -ax; a0, a1 = (e_ @ ax).min(), (e_ @ ax).max(); t_ = np.clip((s @ ax - a0) / (a1 - a0), 0, 1); z = pf[0] + (pf[1] - pf[0]) * t_ + pf[2] * 4 * t_ * (1 - t_)
            X.append(s); ZZ.append(z); clear.append(z - gr)
            for f, e, u, y in ((free[0], c[0], u0, z[0]), (free[1], c[-1], u1, z[-1])): f and ends.append((e, u, float(y)))
        if not X: skip.append((q[0]['i'], 'hors relevé')); continue
        if ped and max(bad) > .45: skip.append((q[0]['i'], 'galerie entre bâtiments')); continue
        cl = np.concatenate(clear); c75 = float(np.nanpercentile(cl, 75)); L = sum(x['g'].length for x in q)
        if c75 < 1.6 and not any(x['k'] == 'tram' and c75 > .9 for x in q) or not np.isfinite(np.concatenate(ZZ)).all(): skip.append((q[0]['i'], round(L), round(c75, 1), {x['h'] or x['k'] for x in q})); continue
        ext = lambda c, e: LineString(np.r_[[np.array(c[0]) + (np.array(c[0]) - c[1]) / math.dist(c[0], c[1]) * (4 if any(math.dist(c[0], z[0] - z[1] * 4) < .5 for z in ends) else .3)], np.asarray(c), [np.array(c[-1]) + (np.array(c[-1]) - c[-2]) / math.dist(c[-1], c[-2]) * (4 if any(math.dist(c[-1], z[0] - z[1] * 4) < .5 for z in ends) else .3)]])
        for x in q: x['e'] = ext(x['g'].coords, 0)
        bf = lambda x, w: x['e'].buffer(w, cap_style='flat', join_style='round'); P = unary_union([bf(x, x['w'] / 2 + x['side']) for x in q] + [c['g'].buffer(1.6, cap_style='flat') for c in add.get(key, [])]).buffer(1.2, join_style='mitre').buffer(-1.2, join_style='mitre').buffer(0)
        one = lambda k: unary_union([bf(x, x['w'] / 2) for x in q if x['k'] == k] or [Point(0, 0).buffer(.01)]); R = one('route').buffer(.5, join_style='mitre').buffer(-.5, join_style='mitre').intersection(P); T_ = one('tram').intersection(P).difference(R); F = one('rail').intersection(P).difference(R)
        out.append(Pont(P=P, R=R, T=T_, F=F, X=np.concatenate(X), Z=np.concatenate(ZZ) - OZ, ends=[(e, u, z - OZ) for e, u, z in ends], ways=[dict(i=x['i'], g=x['e'], k=x['k'], n=x['n'], w=x['w'], h=x['h'], name=x['t'].get('name'), one=x['t'].get('oneway') == 'yes' or x['h'].startswith('motorway'), surf=x['t'].get('surface'), r=x['r']) for x in q], clear=c75, ped=ped, extra=[c['i'] for c in add.get(key, [])], big=any(x['h'][:5] in ('motor', 'trunk') for x in q)))
        s = max(np.abs(np.diff(z)).max() if len(z) > 1 else 0 for z in ZZ); print(q[0]['i'], '+'.join(sorted({x['h'] or x['k'] for x in q})), len(q), 'axes', round(L), 'm, dégagement', round(c75, 1), 'pente max', round(100 * s, 1), '%', q[0]['t'].get('name') or '', 'aire', round(P.area), 'courbe' if bad else '', [round(v) for v in q[0]['g'].coords[0]])
    pickle.dump(out, open(D0 + 'ponts.pkl', 'wb')); print(len(out), 'ouvrages ;', len(skip), 'petits franchissements comblés', skip[:12])
if __name__ == '__main__': main()
