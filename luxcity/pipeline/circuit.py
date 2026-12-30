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
GARAGE = dict(luxexpo=[80613, 77930, 80655, 77968], bouneweg=[77820, 72940, 77850, 72991])          # gorges d'aiguillage : une seule rame y manœuvre à la fois
def navettes(P):
    """Demi-tours des rames courtes par les vraies voies de garage de Luxexpo et de Lycée Bouneweg. P : tracé des deux sens (est, nord locaux).
    Rend, par sens, deux débuts et deux fins de parcours : points, abscisse de raccord sur la voie principale, abscisse de l'arrêt sur la voie de garage."""
    W = {i: np.array(p) - (OX, OY) for i, p, t, r in pickle.load(open(D0 + 'osm_all.pkl', 'rb'))[1] if t.get('railway') == 'tram'}; L = [LineString(p) for p in P]
    def suite(*ids):                                                       # voies mises bout à bout, chacune retournée au besoin
        q = [W[i] for i in ids]; c = q[0] if len(q) == 1 or min(np.hypot(*(q[0][-1] - q[1][k])) for k in (0, -1)) < .3 else q[0][::-1]
        for b in q[1:]:
            b = b if np.hypot(*(c[-1] - b[0])) < .3 else b[::-1]; assert np.hypot(*(c[-1] - b[0])) < .3, ids; c = np.r_[c, b[1:]]
        return c
    def vers(c, but): return c if np.hypot(*(c[-1] - but)) < .5 else c[::-1]
    lux, bou = {'a': suite(502041665), 'b': suite(502041671)}, {'a': suite(477752282, 1421344916), 'b': suite(477752281, 1421344913)}; buf = dict(la=W[502041665][-1], lb=W[502041671][-1], ba=W[477752282][0], bb=W[477752281][-1])
    # du heurtoir vers la ligne ; les arrivées sont ces mêmes tracés, parcourus à l'envers
    S0 = [np.r_[vers(lux['a'], W[502041665][0]), suite(542588020, 502041679)[::1][1:] if np.hypot(*(suite(542588020, 502041679)[0] - W[502041665][0])) < .5 else suite(542588020, 502041679)[::-1][1:]], vers(lux['b'], W[502041671][0])]
    N0 = [suite(477752282, 1421344916, 1077627778, 1012548244), vers(bou['b'], W[1421344913][0])]
    E0 = [vers(bou['a'], buf['ba']), suite(1012548243, 1077627786, 1421344913, 477752281)]
    E1 = [vers(lux['a'], buf['la']), suite(542588026, 542588021, 502041671)]
    F = lambda c, h: c if np.hypot(*(c[0] - h)) < .5 else c[::-1]
    S0 = [F(S0[0], buf['la']), F(S0[1], buf['lb'])]; N0 = [F(N0[0], buf['ba']), F(N0[1], buf['bb'])]; E0 = [F(E0[0], buf['ba'])[::-1], F(E0[1], buf['bb'])[::-1]]; E1 = [F(E1[0], buf['la'])[::-1], F(E1[1], buf['lb'])[::-1]]; out = []
    for k, (deb, fin) in enumerate(((S0, E0), (N0, E1))):
        o = dict(k=k, start=[], end=[])
        for nm, segs in (('start', deb), ('end', fin)):
            for c in segs:
                j = c[-1] if nm == 'start' else c[0]; assert L[k].distance(Point(j)) < .3, (k, nm, L[k].distance(Point(j))); g = LineString(c); q = [Point(77852.3 - OX, 72860.9 - OY), Point(77873.3 - OX, 72866.6 - OY)] if (nm == 'start') == (k == 1) else []; d0 = next((g.project(p) for p in q if g.distance(p) < .5), None); st = d0 if d0 is not None else 26. if nm == 'start' else g.length - 26.;       # arrêt relevé sur la voie, sinon au bout du quai de service
                o[nm].append(dict(p=c, s=L[k].project(Point(j)), stop=st))
        out.append(o)
    return out
if __name__ == '__main__':
    for c in circuit(): l = LineString(c['p']); d = np.diff(c['p'], axis=0); h = np.unwrap(np.arctan2(*d.T)); print(round(l.length), 'm', len(c['p']), 'points', c['stops'][:2], c['stops'][-1], 'angle max', round(np.degrees(np.abs(np.diff(h)).max()), 1), c['p'][0].round(1), c['p'][-1].round(1))
    for o in navettes([c['p'] for c in circuit()]):
        for nm in ('start', 'end'):
            for q in o[nm]: d = np.diff(q['p'], axis=0); h = np.unwrap(np.arctan2(*d.T)); print(o['k'], nm, len(q['p']), 'points', round(LineString(q['p']).length), 'm, raccord à', round(q['s']), 'angle max', round(np.degrees(np.abs(np.diff(h)).max()), 1), q['p'][0].round(), q['p'][-1].round())
