"""Trajet complet des rames : arrivée au terminus, départ en marche inverse par la vraie jonction d'aiguillage, puis l'autre voie."""
import json, os, pickle, numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import substring
from common import D0, OX, OY
def circuit():
    T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tram.json'))); W = {i: np.array(p) - (OX, OY) for i, p, t, r in pickle.load(open(D0 + 'osm_all.pkl', 'rb'))[1] if t.get('railway') == 'tram'}; a, b = (np.array(t['p']) for t in T)
    def join(p, q): return np.r_[p, q[1:] if np.hypot(*(p[-1] - q[0])) < .3 else q[::-1][1:]]
    A, B = LineString(a), LineString(join(b, W[1364058174])); Bs = LineString(join(W[1299852483] if np.hypot(*(W[1299852483][-1] - b[0])) < .3 else W[1299852483][::-1], b))          # B : prolongée au-delà des quais de l'aéroport ; Bs : au-delà de ceux du stade
    def hop(R, x, F):
        """Quitte R pour F par l'aiguillage x."""
        x = x if R.distance(Point(x[0])) < R.distance(Point(x[-1])) else x[::-1]; e = (R.distance(Point(x[0])), F.distance(Point(x[-1])), R.project(Point(x[0])), F.project(Point(x[-1]))); assert max(e[:2]) < .3, e
        return np.r_[np.asarray(substring(R, 0, e[2]).coords), x[1:-1], np.asarray(substring(F, e[3], F.length).coords)]
    x = join(W[1254908195], W[1452869570]) if min(np.hypot(*(W[1254908195][-1] - W[1452869570][k])) for k in (0, -1)) < .3 else join(W[1254908195][::-1], W[1452869570]); Rb = LineString(np.asarray(Bs.coords)[::-1])
    c0 = LineString(hop(LineString(hop(LineString(np.asarray(B.coords)[::-1]), x, A)), W[1135156055], Rb)); c1 = LineString(join(np.asarray(Bs.coords), W[1364058174])); out = []
    fin, sta = Point(b[-1]), Point(b[0])
    for l, t, first, last in ((c0, 0, fin, sta), (c1, 1, sta, fin)):
        src = LineString(T[t]['p']); P = [first] + [Point(src.interpolate(s)) for s, _ in T[t]['stops'][1:-1]] + [last]; s0, s1 = l.project(first), l.project(last); l = substring(l, max(0, s0 - 25), min(l.length, s1 + 25)); c = np.asarray(l.coords); c = c[np.r_[True, np.hypot(*np.diff(c, axis=0).T) > .05]]; l = LineString(c); assert l.project(first) > 23 and l.length - l.project(last) > 23
        assert max(l.distance(p) for p in P) < .3; out.append(dict(p=c, stops=[[round(l.project(p), 1), n] for p, (_, n) in zip(P, T[t]['stops'])]))
    return out
if __name__ == '__main__':
    for c in circuit(): l = LineString(c['p']); d = np.diff(c['p'], axis=0); h = np.unwrap(np.arctan2(*d.T)); print(round(l.length), 'm', len(c['p']), 'points', c['stops'][:2], c['stops'][-1], 'angle max', round(np.degrees(np.abs(np.diff(h)).max()), 1), c['p'][0].round(1), c['p'][-1].round(1))
