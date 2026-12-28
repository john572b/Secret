"""Itinéraire Stade – aéroport et retour, uniquement dans la zone et hors tunnels. Écrit route.json (trait du mini-plan, essai de conduite)."""
import heapq, json, math, os, pickle, shapely, numpy as np
from common import *
N, W, A = pickle.load(open(D0 + 'osm_all.pkl', 'rb')); U = shapely.union_all([zone_of(k) for k in SECTORS]).buffer(-4); shapely.prepare(U)
C = dict(primary=1, secondary=1.05, tertiary=1.15, unclassified=1.4, residential=1.5, living_street=3, service=2.4); G, P, T = {}, {}, {}
for i, p, t, r in W:
    h = (t.get('highway') or '').replace('_link', '')
    if h not in C or t.get('tunnel', 'no') != 'no' or t.get('access') in ('no', 'private') and h == 'service': continue
    one = t.get('oneway') == 'yes' or t.get('junction') == 'roundabout'
    for a, b, q, s in zip(r, r[1:], p, p[1:]):
        if not (U.contains(shapely.Point(q)) and U.contains(shapely.Point(s))): continue
        P[a], P[b] = q, s; c = math.dist(q, s) * C[h] * (3 if t.get('access') in ('no', 'private') or t.get('bus') == 'designated' else 1); G.setdefault(a, []).append((b, c, i, 0)); G.setdefault(b, []).append((a, c * (9 if one else 1), i, one)); T[i] = t.get('name') or t.get('ref') or h
def near(x, y): return min(G, key=lambda k: math.hypot(P[k][0] - x, P[k][1] - y))
def way(a, b):
    a, b = near(*a), near(*b); D_ = {a: 0}; pr = {}; Q = [(0, a)]
    while Q:
        d, u = heapq.heappop(Q)
        if u == b: break
        if d > D_[u]: continue
        for v, c, i, w in G[u]:
            if d + c < D_.get(v, 1e18): D_[v] = d + c; pr[v] = (u, i, w); heapq.heappush(Q, (d + c, v))
    o = [b]; names = []; wrong = 0
    while o[-1] != a: u, i, w = pr[o[-1]]; wrong += w * math.dist(P[u], P[o[-1]]); names.append(T[i]); o.append(u)
    names = names[::-1]; print(round(sum(math.dist(P[u], P[v]) for u, v in zip(o, o[1:]))), 'm, à contresens', round(wrong), 'm :', ' → '.join(n for k, n in enumerate(names) if not k or n != names[k - 1])); R = [[round(P[k][0] - OX, 1), round(P[k][1] - OY, 1)] for k in o[::-1]]; i = 1
    while i < len(R) - 1:                                                                      # pointes de raccordement entre chaussées : une voiture coupe, elle ne fait pas demi-tour sur place
        a, b = np.subtract(R[i], R[i - 1]), np.subtract(R[i + 1], R[i]); c = a @ b / (np.hypot(*a) * np.hypot(*b) + 1e-9)
        if c < -.75 and min(np.hypot(*a), np.hypot(*b)) < 12: R.pop(i); i = max(1, i - 1)
        else: i += 1
    return R
S, F = (75950, 71400), (83420, 77790); json.dump([way(S, F), way(F, S)], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.json'), 'w'), separators=(',', ':'))
