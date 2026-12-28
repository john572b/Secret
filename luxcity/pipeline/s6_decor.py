"""Second plan : volumes officiels des bâtiments (murs et toits simples) et arbres relevés, entre le bord de la zone et 650 m au-delà. Écrit decor.bin, decor.json, arbres_loin.bin et loin_bati.npy."""
from leger import gz
import sys, json, gzip, pyogrio, cv2, rasterio.features, rasterio.transform
from common import *
from s2_buildings_face import face
OUT = sys.argv[1]; U = shapely.union_all([zone_of(k) for k in SECTORS]); B = U.buffer(650); shapely.prepare(U); shapely.prepare(B); FE, FN = 73250, 80264; r = np.random.default_rng(7)
ortho = cv2.imread(D0 + 'ortho_far2.png'); x0, y0, x1, y1 = B.bounds; T = {}; done = set(); nb = 0; mask = []; f_ = D0 + 'decor_bld.pkl'
if not os.path.exists(f_): d = pyogrio.read_dataframe('/data/raw/gdb/ACT2023v2_Buildings.gdb', layer='ACT2023v2_Buildings3d_Buildings', bbox=(x0, y0, x1, y1)); g = d.geometry.values; pickle.dump(g[shapely.intersects(B, shapely.force_2d(shapely.box(*shapely.bounds(g).T)))], open(f_, 'wb'))
g = pickle.load(open(f_, 'rb')); foot = shapely.union_all([shapely.make_valid(q) for k in SECTORS for q in pickle.load(open((D0 if k == 'c' else D0 + k + '/') + 'foot.pkl', 'rb')) if not q.is_empty], grid_size=1e-2); shapely.prepare(foot)
WALL = np.array([[239, 230, 210], [233, 214, 166], [232, 217, 196], [239, 236, 228], [217, 212, 201], [228, 196, 168], [201, 208, 204], [214, 185, 143], [176, 172, 165]]) * .82
for q in g:
    bx = shapely.bounds(q); c = shapely.Point((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
    if foot.contains(c) or U.contains(c): continue
    F = [face(shapely.get_coordinates(p, include_z=True)) for p in shapely.get_parts(q)]; F = [(P, n, a) for P, n, a in F if n is not None and a > 1.2 and n[2] > -.6]
    if not F: continue
    zs = np.concatenate([P[:, 2] for P, _, _ in F]); lo, hi = zs.min(), zs.max()
    if hi - lo < 2.4: continue
    nb += 1; mask.append(shapely.box(*bx)); a, b = int((c.x - OX) // 500), int((c.y - OY) // 500); t = T.setdefault((a, b), ([], [], [], [])); px = ortho[np.clip(int((FN - c.y) / 1.6) + np.arange(-2, 3), 0, len(ortho) - 1)][:, np.clip(int((c.x - FE) / 1.6) + np.arange(-2, 3), 0, ortho.shape[1] - 1)].reshape(-1, 3).mean(0)[::-1]; roof = np.clip(px * .85, 20, 190); area = sum(A_ for _, n, A_ in F if n[2] > .3); w = WALL[r.integers(9)] if area < 900 else WALL[[3, 4, 6, 8][r.integers(4)]]; sd = int(r.integers(1, 250)); mid = np.array([c.x, c.y])
    for P, n, A_ in F:
        P = P.copy(); wl = abs(n[2]) < .3
        if wl:
            P[P[:, 2] < lo + 1.2, 2] -= 4
            if n[:2] @ (P[:, :2].mean(0) - mid) < 0 and len(F) < 9: n = -n
        ax = int(np.argmax(np.abs(n))); k = [i for i in range(3) if i != ax]; tr = earcut.triangulate_float64(P[:, k], np.array([len(P)], 'u4')).reshape(-1, 3)
        if not len(tr): continue
        o = sum(len(v) for v in t[0]); t[0].append(P - (OX + 500 * a + 250, OY + 500 * b + 250, OZ)); t[1].append(np.tile(np.r_[n * 127, 0], (len(P), 1))); t[2].append(np.tile(np.r_[w if wl else roof, sd if wl else 0], (len(P), 1))); t[3].append(tr + o)
def planes(a, s): q = a.view('u1').reshape(-1, s).T; w = q.copy(); w[:, 1:] = q[:, 1:] - q[:, :-1]; return w.tobytes()
buf = bytearray(); J = []; nv = nt = 0
for (a, b), t in sorted(T.items()):
    P = np.concatenate(t[0]); I = np.concatenate(t[3]).astype('u4').reshape(-1); V = np.zeros(len(P), np.dtype([('p', '<i2', 4), ('n', 'i1', 4), ('c', 'u1', 4)])); V['p'][:, :3] = np.round(np.c_[P[:, 0], P[:, 2] - 0, -P[:, 1]] * [40, 40, 40]).clip(-32767, 32767); N = np.concatenate(t[1]); V['n'] = np.round(np.c_[N[:, 0], N[:, 2], -N[:, 1], N[:, 3]]); V['c'] = np.concatenate(t[2]).astype('u1')
    d = np.diff(I.astype('i8'), prepend=0); z = ((d << 1) ^ (d >> 63)).astype('<u4'); q = gzip.compress(planes(V, 16) + planes(z, 4), 9, mtime=0); J.append(dict(x=500 * a + 250, y=500 * b + 250, o=len(buf), l=len(q), n=len(V), i=len(I), z=[round(float(P[:, 2].min()), 1), round(float(P[:, 2].max()), 1)])); buf += q; nv += len(V); nt += len(I) // 3
open(f'{OUT}/decor.bin', 'wb').write(buf); json.dump(J, open(f'{OUT}/decor.json', 'w'), separators=(',', ':'))
tf = rasterio.transform.from_origin(FE, FN, 8, 8); sh = (1408, 1536); m = rasterio.features.rasterize([(p, 1) for p in mask], sh, transform=tf, all_touched=True).astype(bool); np.save(D0 + 'loin_bati.npy', m)
# arbres : un par maille de 8 m où le relevé dépasse 5 m, hors bâtiments, au-delà de la bande déjà plantée
t, s = np.load(D0 + 'mnt_far2.npy'), np.load(D0 + 'mns_far2.npy'); h = s - t; U6 = U.buffer(58); inn = rasterio.features.rasterize([(B.difference(U6).intersection(U.buffer(520)), 1)], sh, transform=tf).astype(bool); allb = rasterio.features.rasterize([(shapely.box(*shapely.bounds(q)), 1) for q in g], sh, transform=tf, all_touched=True).astype(bool); ok = (h > 5) & (h < 36) & inn & ~allb; j, i = np.nonzero(ok); dens = r.random(len(j)) < np.where(h[j, i] > 12, .55, .8); j, i = j[dens], i[dens]
e, n = FE + 8 * (i + r.random(len(i))), FN - 8 * (j + r.random(len(i))); H = np.clip(h[j, i] * 1.22, 6, 32) * r.uniform(.85, 1.12, len(i)); R = np.clip(.24 * H + 1, 2, 7); sp = r.choice([0, 1, 1, 2], len(i)); sp = np.where((H > 14) & (r.random(len(i)) < .12), 4, sp); AL = np.c_[e - OX, n - OY, t[j, i] - OZ, H, R, sp, r.random(len(i))].astype('f4').view('u1').reshape(-1, 28).T.copy(); AL[:, 1:] -= AL[:, :-1].copy(); open(f'{OUT}/arbres_loin.bin', 'wb').write(gz(AL.tobytes()))
print(nb, 'bâtiments', nv, 'sommets', nt, 'triangles', len(J), 'dalles', round(len(buf) / 1e6, 1), 'Mo,', len(i), 'arbres')
