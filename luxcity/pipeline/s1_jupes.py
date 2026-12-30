"""Ferme le jour entre les sols surélevés (trottoir, pelouse) et les sols bas (terre, ballast, rocher). Une fois par secteur, après s1_profil.py."""
from common import *
F_ = D + 'ground.npz'; gr = pickle.load(open(D + 'ground.pkl', 'rb')); g = dict(np.load(F_)); assert 'jupes' not in g, 'déjà fait'
hf = Height(np.load(D + 'H.npy').astype('f8')); cl = {}
for n, p in gr['cls']: cl.setdefault(n, []).append(p)
un = lambda ks: shapely.union_all([p for k in ks for p in cl.get(k, [])] or [shapely.Point(0, 0).buffer(.01)]); HI, MI, GM, LO = un(('kerb', 'pave', 'plaza', 'cour')), un(('grass',)), un(('gm', 'path', 'champ')), un(('wood', 'rock', 'ballast', 'tgrass', 'tram')); UP = shapely.union_all([HI, MI, GM]); [shapely.prepare(x) for x in (HI, MI, GM, LO)]
G = Geo(); n = 0; T = lambda h: srgb(h)
for p in shapely.get_parts(shapely.segmentize(UP, 2.0)):
    if p.geom_type != 'Polygon': continue
    p = shapely.orient_polygons(p)
    for r in [p.exterior, *p.interiors]:
        r = np.asarray(r.coords)[:, :2]; a, b = r[:-1], r[1:]; d = b - a; l = np.hypot(*d.T); k = l > .02; a, b, d, l = a[k], b[k], d[k], l[k]
        if not len(a): continue
        o = np.stack([d[:, 1], -d[:, 0]], -1) / l[:, None]; m = (a + b) / 2; k = shapely.contains_xy(LO, *(m + o * .04).T); a, b, l, o, m = a[k], b[k], l[k], o[k], m[k]
        if not len(a): continue
        i_ = m - o * .04; top = np.where(shapely.contains_xy(HI, *i_.T), .12, np.where(shapely.contains_xy(MI, *i_.T), .1, .06)); za, zb = hf(*a.T), hf(*b.T); u = (np.cumsum(l) - l) % 16; e = lambda q, z: np.stack([q[:, 0] - OX, q[:, 1] - OY, z], -1)
        P = np.stack([e(a, za - .06), e(b, zb - .06), e(b, zb + top), e(a, za + top)], 1).reshape(-1, 3); U = np.stack([np.stack([u, 0 * u], -1), np.stack([u + l, 0 * u], -1), np.stack([u + l, 0 * u + .18], -1), np.stack([u, 0 * u + .18], -1)], 1); s = top > .11
        for q, la, c in ((s, 'granite', '#b5ada0'), (~s, 'forest', '#4c4630')):
            if q.any(): w = np.repeat(q, 4); G.add(P[w], np.repeat(np.c_[o, 0 * l], 4, 0)[w], U.reshape(-1, 2)[w], L[la], T(c), (np.arange(q.sum())[:, None] * 4 + [0, 1, 2, 0, 2, 3]))
        n += len(a)
if n:
    G.save('jupes_'); j = np.load(D + 'jupes_.npz'); base = len(g['P'])
    for k in ('P', 'N', 'U', 'M', 'C'): g[k] = np.concatenate([g[k], j[k].astype(g[k].dtype)])
    g['I'] = np.concatenate([g['I'], (j['I'].astype('i8') + base).astype(g['I'].dtype)]); os.remove(D + 'jupes_.npz')
g['jupes'] = np.array(n); np.savez(F_, **g); print(S_, 'jupes', n)
