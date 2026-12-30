"""Ligne de tram et ouvrages courbes : tabliers relevés au laser (s16), quais, abris, caténaire, têtes de tunnel."""
import numpy as np, math, shapely, json, os
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from common import *
CONC, STEEL, DARKM, GRAN = srgb('#a9a69e'), srgb('#7e8488'), srgb('#2f3338'), srgb('#b5ada0')
LINE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tram.json')))
def grid(pg, g=3.0):
    """Polygone découpé sur une maille fixe : la surface suit la courbure du tablier."""
    if pg.is_empty: return
    a, b, c, d = pg.bounds; X, Y = np.meshgrid(np.arange(math.floor(a / g) * g, c, g), np.arange(math.floor(b / g) * g, d, g)); shapely.prepare(pg); q = shapely.box(X.ravel(), Y.ravel(), X.ravel() + g, Y.ravel() + g); q = q[shapely.intersects(pg, q)]
    for p in shapely.get_parts(shapely.intersection(pg, q)):
        if p.geom_type == 'Polygon' and p.area > 1e-3:
            v, t = tri(p)
            if len(t): yield v, t
def build(E):
    G, K, COL, LAMP, hf, gr, W, ribbon, A = (E[k] for k in 'G K COL LAMP hf gr W ribbon A'.split()); Z = ZP; shapely.prepare(Z); inz = lambda p: Z.contains(Point(p)); O2 = np.array([OX, OY]); decks, signs = [], []; Road = gr['Road']; PTS = gr.get('ponts', [])
    railg = unary_union([LineString(p) for i, p, t, _ in W if t.get('railway') == 'rail' and len(p) > 1 and t.get('tunnel', 'no') == 'no'] or [Point(0, 0)]); GAR = [LineString(np.array(p, 'f8') - (OX, OY)) for i, p, t, _ in W if i in (502041665, 502041671, 477752281, 477752282, 1421344913, 1421344916)]; tramg = unary_union([LineString(q['p']) for q in LINE] + GAR); tl = shapely.affinity.translate(tramg, OX, OY)
    def surf(pg, z, layer, tint, dz=0., up=1, g=3.0):
        for v, t in grid(pg.intersection(Z), g): G.add(np.c_[v - O2, z(v[:, 0], v[:, 1]) + dz], [0, 0, up], v - np.floor(v[0] / 16) * 16, layer, tint, t)
    def wall(p, q, z, lo, hi, n, layer, tint):
        """Bande verticale entre deux points du plan, de z+lo à z+hi, tournée vers n."""
        zp, zq = z(np.array([p[0], q[0]]), np.array([p[1], q[1]])); P, Q = np.array(p) - O2, np.array(q) - O2; w = np.hypot(*(Q - P)); G.add([[*P, zp + lo], [*Q, zq + lo], [*Q, zq + hi], [*P, zp + hi]], [*n, 0], [(0, 0), (w, 0), (w, hi - lo), (0, hi - lo)], layer, tint, [0, 1, 2, 0, 2, 3])
    def flat(p, q, z, h, a, b, n, layer, tint):
        zp, zq = z(np.array([p[0], q[0]]), np.array([p[1], q[1]])); P, Q, n = np.array(p) - O2, np.array(q) - O2, np.array(n); w = np.hypot(*(Q - P)); G.add([[*(P - n * a), zp + h], [*(Q - n * a), zq + h], [*(Q - n * b), zq + h], [*(P - n * b), zp + h]], [0, 0, 1], [(0, 0), (w, 0), (w, b - a), (0, b - a)], layer, tint, [0, 1, 2, 0, 2, 3])
    def edges(pg, step=3.0):
        for g in shapely.get_parts(pg):
            if g.geom_type != 'Polygon': continue
            for r in [shapely.geometry.polygon.orient(g).exterior] + list(shapely.geometry.polygon.orient(g).interiors):
                c = np.asarray(shapely.segmentize(LineString(r.coords), step).coords)
                for p, q in zip(c[:-1], c[1:]):
                    d = q - p; l = np.hypot(*d)
                    if l > 1e-3: yield p, q, np.array([d[1], -d[0]]) / l, l
    for B in PTS:
        P = B.P; z = B.z; big = B.big; road = B.R; tram, fer = B.T, B.F; side = P.difference(unary_union([road, tram, fer]).buffer(.01)); dz = 0. if big else .12; name = next((w['name'] for w in B.ways if w['name']), None) or ('Viaduc du tram' if any(w['k'] == 'tram' for w in B.ways) else 'Passerelle' if B.ped else 'Pont')
        g_, x0, y0 = 2.0, math.floor(P.bounds[0]) - 2, math.floor(P.bounds[1]) - 2; nx, ny = int((P.bounds[2] - x0) / g_) + 3, int((P.bounds[3] - y0) / g_) + 3; gx, gy = np.meshgrid(x0 + np.arange(nx) * g_, y0 + np.arange(ny) * g_); zg = z(gx, gy); shapely.prepare(P); m = shapely.dwithin(P, shapely.points(gx, gy), 3.2)
        def opened(p, q, n):
            c = (p + q) / 2; return any(abs((c - e) @ u) < .7 and abs((c - e) @ [u[1], -u[0]]) < 14 and abs(n @ u) > .9 for e, u, _ in B.ends)
        out = []
        for h in shapely.get_parts(P.simplify(.08)):
            for r in [h.exterior] + list(h.interiors): c = np.asarray(r.coords); out.append([[round(float(a - OX), 2), round(float(b - OY), 2), int(opened(p, q, np.array([(q - p)[1], -(q - p)[0]]) / max(np.hypot(*(q - p)), 1e-9)))] for (a, b), p, q in zip(c, c, np.r_[c[1:], c[:1]])])
        rd = [[np.round(np.asarray(r.coords) - O2, 2).tolist() for r in [h.exterior] + list(h.interiors)] for h in shapely.get_parts((P if big else unary_union([road, tram, fer]).buffer(.05)).simplify(.08)) if h.geom_type == 'Polygon']
        decks.append(dict(n=name, id=B.ways[0]['i'], out=out, road=rd, x0=x0 - OX, y0=y0 - OY, nx=nx, g=g_, z=[int(round(v * 100)) if k else None for v, k in zip(zg.ravel(), m.ravel())], ped=int(B.ped)))
        if not P.intersects(Z): continue
        surf(road, z, L['asphalt'], srgb('#5d5d5f')); surf(tram, z, L['concrete'], srgb('#8e8b84')); surf(fer, z, L['rubble'], srgb('#6b6258')); surf(side, z, L['asphalt' if big else 'concrete' if B.ped else 'sidewalk'], srgb('#5d5d5f' if big else '#a49a8b'), dz)
        surf(P, z, L['concrete'], CONC * .8, -.75, -1, 6.0); beam = P.buffer(-1.2, join_style='mitre') if not B.ped else Point(0, 0).buffer(.01)
        if beam.area > 5:
            surf(beam, z, L['concrete'], CONC * .8, -1.9, -1, 6.0)
            for p, q, n, l in edges(beam, 6.0): inz((p + q) / 2) and wall(p, q, z, -1.9, -.7, n, L['concrete'], CONC * .95)
        if not big and road.area > 1:                                                          # bordure de trottoir
            for p, q, n, l in edges(road, 4.0): c = (p + q) / 2; side.distance(Point(c)) < .05 and inz(c) and wall(p, q, z, -.03, .12, -n, L['granite'], GRAN)
        for p, q, n, l in edges(P):
            c = (p + q) / 2
            if not inz(c): continue
            wall(p, q, z, -.75, dz, n, L['concrete'], CONC)
            if opened(p, q, n): continue
            if big: wall(p, q, z, 0, .95, n, L['concrete'], CONC); wall(p - n * .3, q - n * .3, z, 0, .95, -n, L['concrete'], CONC); flat(p, q, z, .95, 0, .3, n, L['concrete'], CONC)
            else:
                for a, b in ((dz + 1.06, dz + 1.12), (dz + .56, dz + .6), (dz + .1, dz + .14)): wall(p - n * .1, q - n * .1, z, a, b, n, L['metal'], STEEL); wall(p - n * .16, q - n * .16, z, a, b, -n, L['metal'], STEEL); flat(p, q, z, b, .1, .16, n, L['metal'], STEEL)
                d = (q - p) / l
                for s in np.arange(l / max(1, round(l / 1.5)) / 2, l, l / max(1, round(l / 1.5))): a = p + d * s - n * .13; G.box([*(a - O2), float(z(*a)[()] if np.ndim(z(*a)) == 0 else z(*a)[0]) + dz - .05], [*(d * .03), 0], [*(n * .035), 0], [0, 0, 1.15], L['metal'], STEEL, .6)
        for e, u, zz in B.ends:                                                                # culées
            v = np.array([u[1], -u[0]]); c = np.array(e) - u * 2.2
            for sgt in shapely.get_parts(LineString([c - v * 30, c + v * 30]).intersection(P)):
                if sgt.geom_type != 'LineString' or sgt.distance(Point(c)) > .5: continue
                a, b = np.asarray(sgt.coords)[[0, -1]]; k = max(1, int(np.hypot(*(b - a)) / 4))
                for i in range(k):
                    o = a + (b - a) * (i + .5) / k
                    if inz(o): lo = min(float(hf(*(o - u * 3))), float(hf(*o)), zz - 1.5) - 1.2; G.box([*(o - O2), lo], [*(u * .8), 0], [*((b - a) / k / 2), 0], [0, 0, zz - .74 - lo], L['concrete'], CONC)
        bad = unary_union([Road.buffer(1.6), railg.buffer(3.0), tl.buffer(2.2)] + [q.R.union(q.T) for q in PTS if q is not B and q.Z.mean() < B.Z.mean() - 2]); shapely.prepare(bad); done = []
        for w in B.ways:                                                                       # piles
            g = w['g']; r_ = .5 if B.ped else .9; cl = float(np.nanmax([0] + [float(z(*p)[0] if np.ndim(z(*p)) else z(*p)) - float(hf(*p)) for p in np.asarray(shapely.segmentize(g, 10.).coords) if inz(p)])); st = max(26., min(60., cl * 1.7))
            if cl < 3.4 or w['h'] == 'service' and False: continue
            for s in np.arange(st * .55, g.length - 8, st):
                for ds in (0, 3, -3, 6, -6, 9, -9):
                    if not 6 < s + ds < g.length - 6: continue
                    p = np.array(g.interpolate(s + ds).coords[0]); zt = float(np.ravel(z(*p))[0]) - (1.85 if not B.ped else .72); q = float(hf(*p))
                    if zt - q < 2.2: break
                    if bad.contains(Point(p)) or any(math.dist(p, o) < (9 if w['k'] != 'x' else 0) for o in done): continue
                    done.append(p)
                    if inz(p): G.lathe([*(p - O2), q - 1], [(r_, 0), (r_, zt - q + 1)], L['concrete'], CONC, 16); COL.extend([[p[0] - OX - r_, p[1] - OY, p[0] - OX + r_, p[1] - OY], [p[0] - OX, p[1] - OY - r_, p[0] - OX, p[1] - OY + r_]])
                    break
        for w in B.ways:
            g = w['g']
            zf = lambda c: z(c[:, 0], c[:, 1])
            if w['k'] in ('tram', 'rail'):
                for l in shapely.get_parts(g.intersection(Z)):
                    if l.geom_type != 'LineString' or l.length < 1: continue
                    for sg in (-1, 1):
                        for m_ in shapely.get_parts(l.parallel_offset(.7175, 'left' if sg > 0 else 'right')):
                            if not m_.is_empty: w['k'] == 'tram' and ribbon(m_.coords, .16, L['metal'], srgb('#38393a'), .012, zf, .6); ribbon(m_.coords, .065, L['metal'], srgb('#b9bcc0'), .02, zf, .35)
            if w['k'] != 'route': continue
            for k in range(0, w['n'] + 1):
                edge = k in (0, w['n'])
                if edge and not big: continue
                off = (k / w['n'] - .5) * (w['w'] - .5); o = g.parallel_offset(abs(off), 'left' if off > 0 else 'right') if abs(off) > .05 else g
                for l in shapely.get_parts(o.intersection(Z)):
                    if l.geom_type != 'LineString': continue
                    for s in ([0] if edge else np.arange(.5, l.length - 2.5, 6.)): ribbon(shapely.ops.substring(l, s, l.length if edge else s + 3).coords, .15, L['paint'], srgb('#d6d4cd'), .014, zf)
            if big or g.length < 30: continue
            for n_, s in enumerate(np.arange(12, g.length - 6, 28)):
                a, b = np.array(g.interpolate(s - .5).coords[0]), np.array(g.interpolate(s + .5).coords[0]); d = (b - a) / np.hypot(*(b - a)); v = np.array([d[1], -d[0]]) * (1 if w['one'] or n_ % 2 else -1); p = a + v * (w['w'] / 2 + (.6 if w['h'] == 'service' else 2.) - .45)
                if P.contains(Point(p)) and P.exterior.distance(Point(p)) < 1.2 and inz(p): LAMP.append([*(p - O2), float(np.ravel(z(*p))[0]) + dz, *(-v)])
    # ------------------------------------------------ quais
    zbr = lambda p: next((b for b in PTS if b.P.contains(Point(p))), None)
    def zat(p): b = zbr(p); return float(np.ravel(b.z(*p))[0]) if b else float(hf(*p))
    pl = [Polygon(o).buffer(0) for i, o, _, t in A if t.get('railway') == 'platform' and t.get('tram') == 'yes' and len(o) > 3]; SA = [np.array(LineString(LINE[k]['p']).interpolate(s).coords[0]) + O2 for k in (0, 1) for s, _ in LINE[k]['stops']]; SN = [n for k in (0, 1) for _, n in LINE[k]['stops']]
    SA += [np.array((80696., 77990.)), np.array((80712., 78003.)), np.array((77852., 72861.)), np.array((77873., 72867.))]; SN += ['Luxexpo', 'Luxexpo', 'Lycée Bouneweg', 'Lycée Bouneweg']; quais = []; npl = 0                        # avec les quais des voies de garage
    for pg in pl:
        q = pg.difference(tl.buffer(1.42)).difference(Road); q = max(shapely.get_parts(q), key=lambda g: g.area, default=q); c0 = np.array(pg.centroid.coords[0]); k = int(np.argmin([math.dist(c0, a) for a in SA]))
        if q.is_empty or q.area < 25 or math.dist(c0, SA[k]) > 90 or not q.intersects(Z): continue
        quais.append(q); own = inz(c0); npl += own; top = lambda x, y: (np.vectorize(lambda a, b: zat((a, b)))(x, y) if any(b.P.intersects(q) for b in PTS) else hf(x, y)); near = tl.buffer(2.0)
        surf(q.difference(near), top, L['sidewalk'], srgb('#b0aba2'), .29); surf(q.intersection(near), top, L['granite'], srgb('#e2dfd6'), .295)
        for p, r, n, l in edges(q, 3.0): inz((p + r) / 2) and (wall(p, r, top, -.4, .29, n, L['granite'], GRAN), COL.append([*(p - O2), *(r - O2)]))
        if not own: continue
        rr = np.asarray(q.minimum_rotated_rectangle.exterior.coords); e = rr[1:3] - rr[:2]; e = e[np.argmax(np.hypot(*e.T))]; Lq = np.hypot(*e); d = e / Lq; c = np.array(q.centroid.coords[0]); t0 = np.array(tl.interpolate(tl.project(Point(c))).coords[0]) if tl.geom_type == 'LineString' else np.array(shapely.ops.nearest_points(tl, Point(c))[0].coords[0]); n = np.array([-d[1], d[0]]); n = n if n @ (t0 - c) > 0 else -n
        zq = lambda p: float(np.ravel(top(np.array([p[0]]), np.array([p[1]])))[0]) + .29
        for s in ((-Lq * .24, Lq * .24) if Lq > 38 else (0,)):                                  # abris : toit plat, poteaux d'acier, banc
            m_ = c + d * s; back = max((x for x in np.arange(0, 4, .1) if q.contains(Point(m_ - n * x))), default=0); m_ = m_ - n * max(0, back - .75)
            if not q.buffer(.05).contains(Point(m_)): continue
            z_ = zq(m_); D3, N3 = np.array([*d, 0]), np.array([*n, 0]); o = np.array([*(m_ - O2), z_]); G.box(o + N3 * .35 + [0, 0, 2.62], D3 * 4.6, N3 * 1.05, [0, 0, .13], L['metal'], DARKM, .6); G.box(o + N3 * .35 + [0, 0, 2.6], D3 * 4.3, N3 * .8, [0, 0, .03], L['paint'], srgb('#e8e2d2'), .6)
            for x in (-4.2, -1.4, 1.4, 4.2): G.box(o - N3 * .4 + D3 * x, D3 * .05, N3 * .05, [0, 0, 2.64], L['metal'], DARKM, .6)
            for x in (-2.8, 0, 2.8): G.box(o - N3 * .4 + D3 * x + [0, 0, .3], D3 * 1.33, N3 * .012, [0, 0, 1.95], L['metal'], srgb('#59666c'), .25)
            G.box(o - N3 * .05 + [0, 0, .43], D3 * 2.4, N3 * .2, [0, 0, .06], L['metal'], srgb('#8a6a45'), .8); [G.box(o - N3 * .05 + D3 * x, D3 * .04, N3 * .16, [0, 0, .44], L['metal'], DARKM) for x in (-2, 0, 2)]; COL.append([*(m_ - d * 4.3 - n * .4 - O2), *(m_ + d * 4.3 - n * .4 - O2)])
        for sg in (-1, 1):                                                                     # mât au nom de la station
            p = c + d * sg * (Lq / 2 - 3.2)
            if not q.contains(Point(p)): p = np.array(shapely.ops.nearest_points(q.buffer(-.4), Point(p))[0].coords[0]) if not q.buffer(-.4).is_empty else c
            z_ = zq(p); G.box([*(p - O2), z_], [*(d * .05), 0], [*(n * .05), 0], [0, 0, 3.05], L['metal'], DARKM, .6); G.box([*(p - O2), z_ + 2.42], [*(d * 1.12), 0], [*(n * .035), 0], [0, 0, .5], L['metal'], DARKM, .6); signs.append([*map(lambda v: round(float(v), 2), (*(p - O2), z_ + 2.67)), round(math.atan2(d[1], d[0]), 4), SN[k]])
    # ------------------------------------------------ caténaire : seulement là où OSM la relève
    el = unary_union([LineString(p) for i, p, t, _ in W if t.get('railway') == 'tram' and t.get('electrified') == 'contact_line' and t.get('tunnel', 'no') == 'no' and len(p) > 1] or [Point(0, 0)]).buffer(.5); shapely.prepare(el); QU = unary_union(quais or [Point(0, 0)]); RB = unary_union([r['g'].buffer(r['w'] / 2 + .3, cap_style='flat') for r in gr['R']] or [Point(0, 0)]); shapely.prepare(RB); np_ = 0; WIRE = srgb('#3a3d40')
    ls = [LineString(np.array(q['p']) + O2) for q in LINE]
    def bar(a, b, r=.03, tint=WIRE):
        a, b = np.array(a, 'f8'), np.array(b, 'f8'); u = b - a; m = np.linalg.norm(u); u /= max(m, 1e-9); s = np.cross(u, [0, 0, 1]); s = s / max(np.linalg.norm(s), 1e-9) * r; w = np.cross(s, u); w = w / np.linalg.norm(w) * r
        for x, y in ((s, w), (w, s)): G.add([a - x, b - x, b + x, a + x], y / r, [(0, 0), (m, 0), (m, r * 2), (0, r * 2)], L['metal'], tint, [0, 1, 2, 0, 2, 3], .6); G.add([a - x, b - x, b + x, a + x], -y / r, [(0, 0), (m, 0), (m, r * 2), (0, r * 2)], L['metal'], tint, [0, 2, 1, 0, 3, 2], .6)
    for g in ls + [shapely.affinity.translate(q, OX, OY) for q in GAR]:
        s = np.arange(0, g.length, 7.5); c = np.array([g.interpolate(x).coords[0] for x in s]); ok = shapely.contains_xy(el, *c.T); md = (c[1:] + c[:-1]) / 2; own = shapely.contains_xy(Z, *md.T)
        for i in np.nonzero(ok[1:] & ok[:-1] & own)[0]:
            za, zb = zat(c[i]), zat(c[i + 1])
            if abs(za - zb) > 1.5: continue
            for h, r_ in ((5.45, .013), (6.25, .013)): bar([*(c[i] - O2), za + h], [*(c[i + 1] - O2), zb + h], r_)
    g = ls[0]; base = 0
    for s in np.arange(18, g.length, 37.5):
        for ds in (0, 4, -4, 8, -8, 12, -12, 16):
            p = np.array(g.interpolate(s + ds).coords[0])
            if not el.contains(Point(p)): continue
            q = np.array(ls[1].interpolate(ls[1].project(Point(p))).coords[0]); w = np.hypot(*(q - p)); mid = (p + q) / 2 if 3.05 < w < 9 else None; t_ = np.array(g.interpolate(s + ds + 1).coords[0]) - p; t_ /= max(np.hypot(*t_), 1e-9)
            if mid is None: mid = p + np.array([t_[1], -t_[0]]) * 2.3
            if RB.contains(Point(mid)) or QU.contains(Point(mid)): continue
            if not inz(mid): break
            z_ = zat(mid); G.lathe([*(mid - O2), z_ - .3], [(.13, 0), (.13, .5), (.1, .52), (.075, 7.1)], L['metal'], STEEL * .6, 10); np_ += 1; COL.append([*(mid - t_ * .15 - O2), *(mid + t_ * .15 - O2)])
            for k in ([p, q] if 3.05 < w < 9 else [p]):
                e = k - mid; m = max(np.hypot(*e), .1); e = e / m; far = mid + e * (m + .25); bar([*(mid - O2), z_ + 6.75], [*(far - O2), z_ + 6.28], .028); bar([*(mid - O2), z_ + 5.75], [*(far - O2), z_ + 6.25], .028); bar([*(mid + e * m * .45 - O2), z_ + 5.95], [*(far - O2), z_ + 5.47], .018)
            break
    for g in GAR:                                                                              # voies de garage : mâts du côté extérieur, heurtoir au bout
        g = shapely.affinity.translate(g, OX, OY)
        for s in np.arange(9, g.length, 30.):
            p = np.array(g.interpolate(s).coords[0]); t_ = np.array(g.interpolate(min(s + 1, g.length)).coords[0]) - np.array(g.interpolate(max(s - 1, 0)).coords[0]); t_ /= max(np.hypot(*t_), 1e-9)
            for sg in (1, -1):
                mid = p + np.array([t_[1], -t_[0]]) * 2.3 * sg
                if RB.contains(Point(mid)) or QU.buffer(.4).contains(Point(mid)) or tl.distance(Point(mid)) < 1.9 or not inz(mid): continue
                z_ = zat(mid); G.lathe([*(mid - O2), z_ - .3], [(.13, 0), (.13, .5), (.1, .52), (.075, 7.1)], L['metal'], STEEL * .6, 10); np_ += 1; COL.append([*(mid - t_ * .15 - O2), *(mid + t_ * .15 - O2)]); bar([*(mid - O2), z_ + 6.75], [*(p - O2), z_ + 6.28], .028); bar([*(mid - O2), z_ + 5.75], [*(p - O2), z_ + 5.47], .022); break
    for x, y in ((77884.7, 72823.6), (77864.2, 72817.8), (80720.6, 78003.4), (80714.5, 78011.4)):
        if not inz((x, y)): continue
        g = min((shapely.affinity.translate(q, OX, OY) for q in GAR), key=lambda q: q.distance(Point(x, y))); s = g.project(Point(x, y)); e = np.array(g.interpolate(s).coords[0]); u = e - np.array(g.interpolate(s - 2 if s > g.length / 2 else s + 2).coords[0]); u /= np.hypot(*u); v = np.array([-u[1], u[0]]); z_ = zat(e); U3, V3 = np.array([*u, 0]), np.array([*v, 0]); o = np.array([*(e + u * .6 - O2), z_])
        for sd in (-1, 1): G.box(o + V3 * sd * .72, U3 * .12, V3 * .09, [0, 0, 1.0], L['metal'], STEEL * .7, .6)
        G.box(o - U3 * .14 + [0, 0, .72], U3 * .1, V3 * 1.15, [0, 0, .34], L['paint'], srgb('#c4281f'), .5); [G.box(o - U3 * .26 + V3 * x_ + [0, 0, .74], U3 * .02, V3 * .14, [0, 0, .3], L['paint'], srgb('#e8e6e0'), .5) for x_ in (-.8, 0, .8)]
    # ------------------------------------------------ têtes de tunnel : fond noir et cadre de béton
    nt = 0; TW = [(np.array(p), t) for i, p, t, _ in W if t.get('tunnel', 'no') not in ('no', 'building_passage') and len(p) > 1 and (t.get('railway') in ('tram', 'rail') or t.get('highway') in ('motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'service'))]; tn = [tuple(np.round(c, 1)) for p, _ in TW for c in (p[0], p[-1])]
    for p, t in TW:
        for a, b in ((p[0], p[1]), (p[-1], p[-2])):
            if tn.count(tuple(np.round(a, 1))) > 1 or not inz(a): continue
            u = (b - a) / max(np.hypot(*(b - a)), 1e-9); v = np.array([-u[1], u[0]]); sc = np.arange(-6, 16, 1.); zz = np.array([zat(a + u * x) if inz(a + u * x) else np.nan for x in sc])
            if np.isnan(zz).any() or np.nanmax(zz) - zz[:6].min() < 2.6: continue
            i = int(np.argmax(np.diff(zz))); o = a + u * (sc[i] - .3); z0 = float(zz[:max(1, i)].min()); hw = 2.4 if t.get('railway') else 2.6 if t.get('highway') == 'service' else (2 if t.get('oneway') == 'yes' else 1) * 1.9 + 1.4 if (t.get('lanes') or '2') != '1' else 2.8; hh = 4.6 if t.get('highway') != 'service' else 3.4; tp = max(z0 + hh + .8, float(zz.max()) + .5); nt += 1; U3, V3 = np.array([*u, 0]), np.array([*v, 0]); o3 = np.array([*(o - O2), z0 - .3])
            q = o3 - U3 * .02; G.add([q - V3 * hw, q + V3 * hw, q + V3 * hw + [0, 0, hh + .3], q - V3 * hw + [0, 0, hh + .3]], -U3, [(0, 0), (1, 0), (1, 1), (0, 1)], L['paint'], srgb('#050506'), [0, 1, 2, 0, 2, 3])
            for sg in (-1, 1): G.box(o3 + V3 * sg * (hw + .35) - U3 * .2, U3 * .7, V3 * .35, [0, 0, tp - z0 + .3], L['concrete'], CONC)
            G.box(o3 - U3 * .2 + [0, 0, hh + .3], U3 * .7, V3 * (hw + .7), [0, 0, max(.6, tp - z0 - hh)], L['concrete'], CONC)
            if t.get('highway'): COL.append([*(o - v * hw - O2), *(o + v * hw - O2)])
    print('tram :', len(PTS), 'ouvrages', npl, 'quais', np_, 'mâts', nt, 'têtes de tunnel', len(signs), 'panneaux', flush=True); return decks, signs
