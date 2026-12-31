"""Lumière indirecte par lancer de rayons (Embree) : ciel photographié, rebonds du soleil et visibilité du soleil, par sommet et sur le sol."""
import numpy as np, math, sys, time, json, os
from multiprocessing import Pool
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
import cv2, shapely
from common import *
LIGHT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'light.json'))); QUICK = 'quick' in sys.argv; NIGHT = 'nuit' in sys.argv
az, el = math.radians(LIGHT['az']), math.radians(LIGHT['el']); SUN = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)]); ES = np.array(LIGHT['sun'])   # éclairement solaire normal
sky = cv2.imread(D0 + ('src/night1k.hdr' if NIGHT else 'src/sky1k.hdr'), cv2.IMREAD_UNCHANGED)[..., ::-1].astype('f4'); lum = sky.sum(-1); lum[256:] = 0; v, u = np.unravel_index(lum.argmax(), lum.shape); skyaz = (u + .5) / 1024 * 2 * math.pi - math.pi; yaw = math.atan2(-SUN[1], SUN[0]) - skyaz
if NIGHT: LIGHT['sky'] = LIGHT['ciel_nuit']; yaw = .6
sky = np.minimum(sky, 6) * np.array(LIGHT['sky']); small = cv2.resize(sky, (64, 32), interpolation=cv2.INTER_AREA)
def skyrad(d): a = np.arctan2(-d[:, 1], d[:, 0]) - yaw; i = ((a / (2 * math.pi) + .5) * 64).astype(int) % 64; j = np.clip(((.5 - np.arcsin(np.clip(d[:, 2], -1, 1)) / math.pi) * 32).astype(int), 0, 15); return small[j, i]
def crowns():
    t = np.load(D + 'trees.npy'); a = np.array([[0, 0, 1], [.9, 0, .1], [0, .9, .1], [-.9, 0, .1], [0, -.9, .1], [0, 0, -.8]], 'f4'); f = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1], [5, 2, 1], [5, 3, 2], [5, 4, 3], [5, 1, 4]]); P = a[None] * np.stack([t[:, 4] * .85, t[:, 4] * .85, t[:, 3] * .36], -1)[:, None]; P[..., 0] += t[:, None, 0]; P[..., 1] += t[:, None, 1]; P[..., 2] += (t[:, 2] + t[:, 3] * .62)[:, None]; return P.reshape(-1, 3), (f[None] + np.arange(len(t))[:, None, None] * 6).reshape(-1, 3)
def panes():
    w = np.load(D + 'windows.npy'); n = np.c_[w[:, 3:5], 0 * w[:, 0]]; u = np.c_[-w[:, 4], w[:, 3], 0 * w[:, 0]]; c = w[:, :3] - n * .16; h = np.c_[0 * w[:, :2], w[:, 6]]; s = u * w[:, 5:6] / 2; P = np.stack([c - s, c + s, c + s + h, c - s + h], 1).reshape(-1, 3); i = np.arange(len(w))[:, None] * 4; return P, np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])
M_ = 130; NEIGH = [k for k in SECTORS if k != S_ and os.path.exists(f'{D0}{"" if k == "c" else k + "/"}landmarks.npz') and zone_of(k).distance(ZP) < 5]
def scene():
    V, I, C = [], [], []; n = 0
    for q in NEIGH:                                                                               # voisins : ils font de l'ombre et renvoient la lumière à travers le raccord
        for k in ('ground', 'buildings', 'landmarks'):
            m = np.load(f'{D0}{"" if q == "c" else q + "/"}{k}.npz'); P_ = m['P']; i = m['I'].reshape(-1, 3).astype('i8'); c = P_[i[:, 0]]; i = i[(c[:, 0] > X0 - OX - M_) & (c[:, 0] < X1 - OX + M_) & (c[:, 1] > Y0 - OY - M_) & (c[:, 1] < Y1 - OY + M_)]
            if not len(i): continue
            u, v = np.unique(i, return_inverse=True); V.append(P_[u]); I.append(v.reshape(-1, 3) + n); C.append(m['C'][i, :3].mean(1) * (.8 if k == 'ground' else .9)); n += len(u)
    for k in ('ground', 'buildings', 'landmarks'):
        m = load(k); i = m['I'].reshape(-1, 3).astype('i8'); V.append(m['P']); I.append(i + n); C.append(m['C'][i, :3].mean(1) * (.8 if k == 'ground' else .9)); n += len(m['P'])
    for (P, i), c in ((crowns(), (.045, .075, .02)), (panes(), (.05, .055, .06))): V.append(P); I.append(i + n); C.append(np.tile(c, (len(i), 1))); n += len(P)
    return np.concatenate(V).astype('f4'), np.concatenate(I).astype('i4'), np.concatenate(C).astype('f4')
def propre(m, n): return m['E'] if 'E' in m else np.zeros((n, 3), 'f4')
V, I, C = scene(); TN = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]); TN /= np.maximum(np.linalg.norm(TN, axis=1, keepdims=True), 1e-9); TC = V[I].mean(1); RAD = None; SC = None
def ini():
    global SC; SC = rs.EmbreeScene(); TriangleMesh(SC, V, I)
def sunvis(P, N):
    r = np.zeros(len(P), 'f4'); k = np.nonzero(N @ SUN > .001)[0]
    if len(k): r[k] = SC.run((P[k] + N[k] * .03).astype('f4'), np.tile(SUN.astype('f4'), (len(k), 1)), query='OCCLUDED') < 0
    return r
LP, LT = lamps(NEIGH); LC = np.where(LT[:, None] == 0, MAST, LANT)
def lampvis(P, N):
    """Lumière directe des lampadaires (couleur) et part visible des plus proches."""
    from scipy.spatial import cKDTree
    d, j = cKDTree(LP).query(P, 6, distance_upper_bound=33); E = np.zeros((len(P), 3), 'f4'); a = np.zeros(len(P)); b = np.zeros(len(P)); o = P + N * .06
    for k in range(6):
        m = np.nonzero(j[:, k] < len(LP))[0]
        if not len(m): break
        l = j[m, k]; v = LP[l] - o[m]; r = np.linalg.norm(v, axis=1); c = lampE(v, LT[l]); nl = (N[m] * v).sum(1) / r; q = c * np.maximum(nl, .06); vis = SC.run(o[m].astype('f4'), (v / r[:, None]).astype('f4'), query='DISTANCE') >= r - .35; a[m] += q * vis; b[m] += q; E[m] += (c * np.maximum(nl, 0) * vis)[:, None] * LC[l]
    return np.c_[E, np.where(b > 1e-4, a / np.maximum(b, 1e-4), 1)].astype('f4')
def w_lamp(a): return lampvis(*a)
def frame(N): s = np.where(N[:, 2:3] >= 0, 1., -1.); a = -1 / (s + N[:, 2:3]); b = N[:, :1] * N[:, 1:2] * a; return np.c_[1 + s * N[:, :1] ** 2 * a, s * b, -s * N[:, :1]], np.c_[b, s + N[:, 1:2] ** 2 * a, -N[:, 1:2]]
def gather(P, N, n, seed):
    """Éclairement indirect / π, moyenne sur l'hémisphère pondérée par le cosinus (suite de Fibonacci tournée)."""
    g = np.random.default_rng(seed); T, B = frame(N); E = np.zeros((len(P), 3), 'f4'); ro = g.random(len(P)) * 2 * math.pi; o = (P + N * .04).astype('f4')
    for k in range(n):
        r2 = (k + .5) / n; ph = k * 2.399963 + ro; r = math.sqrt(r2); d = (T * (r * np.cos(ph))[:, None] + B * (r * np.sin(ph))[:, None] + N * math.sqrt(1 - r2)).astype('f4'); h = SC.run(o, d, query='INTERSECT'); m = h < 0; L = np.zeros_like(E); up = d[:, 2] > 0
        L[m & up] = skyrad(d[m & up]); L[m & ~up] = ((.006, .007, .009) if NIGHT else (.12, .13, .09)); q = h[~m]; L[~m] = RAD[q] * ((TN[q] * d[~m]).sum(1) < .0)[:, None]; E += L
    return E / n
def w_sun(a): return sunvis(*a)
def w_g(a): return gather(*a)
def split(P, N, n=None): s = 40000; return [((P[i:i + s], N[i:i + s]) if n is None else (P[i:i + s], N[i:i + s], n, i)) for i in range(0, len(P), s)]
def run(f, jobs):
    if not jobs: return np.zeros({'w_g': (0, 3), 'w_lamp': (0, 4)}.get(f.__name__, 0), 'f4')                # quartier sans bâtiment
    with Pool(4, ini) as p: return np.concatenate(p.map(f, jobs, chunksize=1))
t0 = time.time(); alb = C / math.pi; 
if NIGHT:
    direct = alb * run(w_lamp, split(TC, TN))[:, :3]; w = np.load(D + 'windows.npy'); t = w[:, 7].astype(int); lv = window_light(w) / 255; tint = np.array([[1, .62, .32]] * 3 + [[1, .86, .66], [1, .74, .46], [1, .62, .32], [1, .62, .32], [.7, .5, .4]] + [[1, .66, .38]] * 3 + [[1, .86, .66], [0, 0, 0], [1, .82, .58], [1, .64, .34], [1, .62, .32]]); e = np.array([.55, .55, .6, .8, 1.5, .5, .5, .15, .6, .55, .55, .75, 0, 1.3, .55, .55])[t]; direct[len(direct) - len(w) * 2:] = np.tile(tint[t] * (lv * e)[:, None], (2, 1))
else: vis = run(w_sun, split(TC, TN)); direct = alb * ES * (vis * np.maximum(TN @ SUN, 0))[:, None]
if NIGHT:                                                                                      # monuments éclairés : leur lumière se répand autour
    b = sum(len(load(k)['I']) // 3 for k in ('buildings', 'landmarks')); m = load('buildings'); i = m['I'].reshape(-1, 3); k = len(I) - len(crowns()[1]) - len(panes()[1]) - b; direct[k:k + len(i)] += C[k:k + len(i)] * propre(m, len(m['P']))[i].mean(1)
RAD = direct.astype('f4'); print(len(I), 'triangles', round(time.time() - t0), 's', flush=True)
nl = len(I) - len(crowns()[1]) - len(panes()[1]); e1 = run(w_g, split(TC, TN, 10 if QUICK else 16)); RAD = (direct + C * e1).astype('f4'); print('rebond 1', round(time.time() - t0), 's', flush=True)
nr = 16 if QUICK else 80 if NIGHT else 56; w_v = w_lamp if NIGHT else w_sun; vz = (lambda x: x[:, 3]) if NIGHT else (lambda x: x); out = {}
def pack(E, s): return np.c_[np.clip(np.sqrt(np.maximum(E, 0) / 4) * 255 + .5, 0, 255), s * 255].astype('u1')
for k in ('buildings', 'landmarks', 'decals'):
    m = load(k); P, N = m['P'], m['N'] / np.maximum(np.linalg.norm(m['N'], axis=1, keepdims=True), 1e-6)
    # recule légèrement les sommets vers le centre de leur triangle : pas d'échantillon exactement dans un angle
    c = np.zeros_like(P); w = np.zeros(len(P)); i = m['I'].reshape(-1, 3); tc = P[i].mean(1)
    for q in range(3): np.add.at(c, i[:, q], tc); np.add.at(w, i[:, q], 1)
    d = c / np.maximum(w, 1)[:, None] - P; l = np.linalg.norm(d, axis=1, keepdims=True); P2 = P + d * np.minimum(.12 / np.maximum(l, 1e-6), .4); out[k] = pack(run(w_g, split(P2, N, nr)) + (propre(m, len(P)) if NIGHT else 0), vz(run(w_v, split(P2, N)))); print(k, len(P), round(time.time() - t0), 's', flush=True)
w = np.load(D + 'windows.npy'); n = np.c_[w[:, 3:5], 0 * w[:, 0]]; P = w[:, :3] + n * .1 + np.c_[0 * w[:, :2], w[:, 6] / 2]; out['windows'] = pack(run(w_g, split(P, n, nr)), vz(run(w_v, split(P, n))))
hf = Height(np.load(D + 'H.npy').astype('f8')); e, nn = np.meshgrid(np.arange(X0, X1) + .5, np.arange(Y0, Y1) + .5); P = np.stack([e.ravel() - OX, nn.ravel() - OY, hf(e.ravel(), nn.ravel()) + .16], -1); gx, gy = hf(e + 1, nn) - hf(e - 1, nn), hf(e, nn + 1) - hf(e, nn - 1); Ng = np.stack([-gx / 2, -gy / 2, np.ones_like(gx)], -1).reshape(-1, 3); Ng /= np.linalg.norm(Ng, axis=1, keepdims=True)
ZB = ZP.buffer(3); shapely.prepare(ZB); on = shapely.contains_xy(ZB, e.ravel(), nn.ravel()); P, Ng = P[on], Ng[on]      # seulement les carrés du secteur
E = run(w_g, split(P, Ng, 12 if QUICK else 96 if NIGHT else 40)); s = vz(run(w_v, split(P, Ng))); E_, s_ = np.zeros((len(on), 3), 'f4'), np.zeros(len(on), 'f4'); E_[on], s_[on] = E, s; E, s = E_, s_; print('sol', round(time.time() - t0), 's', flush=True)
import pickle; from scipy.ndimage import distance_transform_edt                                # l'intérieur des bâtiments reprend la valeur du bord
F = shapely.union_all(pickle.load(open(D + 'foot.pkl', 'rb'))); shapely.prepare(F); ins = (shapely.contains_xy(F, e.ravel(), nn.ravel()) | ~on).reshape(e.shape); _, (jj, ii) = distance_transform_edt(ins, return_indices=True); g = pack(E, s).reshape(*e.shape, 4)[jj, ii]; g[..., 3] = s.reshape(e.shape)[jj, ii] * 255
g[..., :3] = cv2.bilateralFilter(g[..., :3].copy(), 5, 22 if NIGHT else 14, 1.4); out['ground'] = g; np.savez(D + ('bake_nuit.npz' if NIGHT else 'bake.npz'), yaw=yaw, sun=SUN, **out); print('fini', round(time.time() - t0), 's')
