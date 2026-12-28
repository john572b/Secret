"""Empaquetage : tuiles de 100 m, sommets de 24 octets, plans d'octets différenciés puis gzip."""
import numpy as np, json, gzip, os, sys, pickle, cv2
from common import *
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); CH = 100.0; bk = np.load(D + 'bake.npz'); bn = np.load(D + 'bake_nuit.npz'); IDX = dict(chunks={}, sun=bk['sun'].tolist(), yaw=float(bk['yaw']), origin=[OX, OY, OZ], zone=[X0 - OX, Y0 - OY, X1 - OX, Y1 - OY], step=STEP)
enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def planes(a):
    """Tableau 2D d'octets → plans différenciés (delta entre sommets voisins)."""
    b = a.view('u1').reshape(len(a), -1).T; d = np.empty_like(b); d[:, 0] = b[:, 0]; d[:, 1:] = b[:, 1:] - b[:, :-1]; return d.tobytes()
def d16(a): d = a.astype('i4'); d[1:] = d[1:] - a[:-1].astype('i4'); d = ((d << 1) ^ (d >> 31)).astype('u4'); return d
class Blob:
    def __init__(s): s.b = bytearray()
    def add(s, x): o = len(s.b); s.b += x; s.b += b'\0' * (-len(s.b) % 4); return o
total = 0
def mesh(name, group):
    m = load(name); P = m['P']; I = m['I'].reshape(-1, 3).astype('i8'); C = np.c_[np.clip(enc(np.clip(m['C'][:, :3], 0, 1)) * 255 + .5, 0, 255), np.clip(m['C'][:, 3] * 128, 0, 255)].astype('u1'); BK = bk[name] if name != 'ground' else np.zeros((len(P), 4), 'u1'); BN = bn[name] if name != 'ground' else np.zeros((len(P), 4), 'u1'); N = np.c_[np.round(m['N'] / np.maximum(np.linalg.norm(m['N'], axis=1, keepdims=True), 1e-9) * 127), m['M']].astype('i1'); U = np.clip(np.round(m['U'] * 256), -32768, 32767).astype('i2')
    if name == 'ground': U[:] = 0
    c = P[I].mean(1); k = np.floor((c[:, :2] + 800) / CH).astype(int); key = k[:, 0] * 64 + k[:, 1]; order = np.argsort(key, kind='stable'); ks, st = np.unique(key[order], return_index=True); st = np.append(st, len(order))
    for q, a, b in zip(ks, st[:-1], st[1:]):
        cx, cy = (q // 64) * CH - 800 + CH / 2, (q % 64) * CH - 800 + CH / 2; t = I[order[a:b]]; u, inv = np.unique(t, return_inverse=True); inv = inv.reshape(-1, 3); X = np.round((P[u] - [cx, cy, 0]) * 256); X = np.clip(X, -32768, 32767).astype('i2'); row = np.concatenate([X.view('u1').reshape(len(u), 6), N[u].view('u1'), U[u].view('u1').reshape(-1, 4), C[u], BK[u], BN[u]], 1)
        w, first, iv = np.unique(row, axis=0, return_index=True, return_inverse=True); rk = np.argsort(np.argsort(first)); w = row[np.sort(first)]; inv = rk[iv.reshape(-1)][inv]; bad = (inv[:, 0] == inv[:, 1]) | (inv[:, 1] == inv[:, 2]) | (inv[:, 0] == inv[:, 2]); inv = inv[~bad]
        if not len(inv): continue
        # renumérote dans l'ordre d'usage : meilleur cache et meilleure compression
        fl = inv.reshape(-1); _, f = np.unique(fl, return_index=True); o = fl[np.sort(f)]; rm = np.empty(len(w), 'i8'); rm[o] = np.arange(len(o)); w = w[o]; inv = rm[inv]
        z = w[:, 4:6].copy().view('i2') / 256; IDX['chunks'].setdefault(f'{q // 64}_{q % 64}', dict(c=[cx, cy], m=[]))['m'].append((group, w, inv.reshape(-1), float(z.min()), float(z.max())))
for n, g in (('ground', 'g'), ('buildings', 'b'), ('landmarks', 'b'), ('decals', 'd')): mesh(n, g)
W = np.load(D + 'windows.npy'); wb, wn = bk['windows'], bn['windows']; LIT = window_light(W); NU = bytearray(); kx, ky = np.floor((W[:, 0] + 800) / CH).astype(int), np.floor((W[:, 1] + 800) / CH).astype(int)
for key, c in IDX['chunks'].items():
    B = Blob(); NB = Blob(); L_ = []; a, b = map(int, key.split('_'))
    for g in 'gbd':
        q = [m for m in c['m'] if m[0] == g]; fine = 0
        if not q: continue
        w = np.concatenate([m[1] for m in q]); off = np.cumsum([0] + [len(m[1]) for m in q]); i = np.concatenate([m[2] + o for m, o in zip(q, off)]).astype('i8'); xy = w[:, :6].copy().view('i2').astype('f8') / 256; tt = i.reshape(-1, 3); e = np.max([np.linalg.norm(xy[tt[:, a_]] - xy[tt[:, (a_ + 1) % 3]], axis=1) for a_ in range(3)], 0)
        if g == 'b': small = e < .7; i = np.concatenate([tt[~small], tt[small]]).reshape(-1); fine = int((~small).sum()) * 3                    # menus détails en fin d'index : ignorés au loin
        L_.append(dict(g=g, n=len(w), i=len(i), q=fine or len(i), v=B.add(planes(w[:, :22]) + b'\0' * (2 * len(w))), k=NB.add(planes(w[:, 22:])) if g != 'g' else -1, x=B.add(planes(d16(i)[:, None])), z=[min(m[3] for m in q), max(m[4] for m in q)]))
    s = np.nonzero((kx == a) & (ky == b))[0]; s = s[np.argsort(W[s, 7], kind='stable')]
    if len(s):
        w = W[s]; f = np.stack([w[:, 0], w[:, 1], w[:, 2], np.arctan2(w[:, 4], w[:, 3]), w[:, 5], w[:, 6], w[:, 14], w[:, 15]], 1).astype('f4'); col = np.c_[enc(np.clip(w[:, 8:11], 0, 1)) * 255, w[:, 7], enc(np.clip(w[:, 11:14], 0, 1)) * 255, LIT[s]].astype('u1'); tn = np.bincount(w[:, 7].astype(int), minlength=8).tolist(); c['w'] = dict(n=len(s), t=tn, f=B.add(planes(f)), c=B.add(planes(np.c_[col, wb[s]])), k=NB.add(planes(wn[s])))
    c['m'] = L_; z = gzip.compress(bytes(B.b), 9, mtime=0); open(f'{OUT}/{key}.bin', 'wb').write(z); total += len(z); z = gzip.compress(bytes(NB.b), 9, mtime=0); c['k'] = [len(NU), len(z)]; NU += z
open(f'{OUT}/nuit.bin', 'wb').write(NU); print('nuit', len(NU))
H = np.load(D + 'H.npy'); h16 = np.round(H * 200).astype('i2'); d = h16.copy(); d[:, 1:] -= h16[:, :-1]; z = gzip.compress(planes(d.reshape(-1, 1)), 9, mtime=0); open(f'{OUT}/height.bin', 'wb').write(z); IDX['h'] = [H.shape[1], H.shape[0]]
g = bk['ground'][::-1]; cv2.imwrite(f'{OUT}/bake.png', g[..., [2, 1, 0]]); cv2.imwrite(f'{OUT}/bakesun.png', g[..., 3]); g = bn['ground'][::-1]; cv2.imwrite(f'{OUT}/nuit.png', g[..., [2, 1, 0]]); cv2.imwrite(f'{OUT}/nuitlamp.png', g[..., 3])
land = pickle.load(open(D + 'land.pkl', 'rb')); foot = pickle.load(open(D + 'foot.pkl', 'rb')); gr = pickle.load(open(D + 'ground.pkl', 'rb'))
import shapely
from shapely.geometry import box as sb, LineString
S = []; U = shapely.union_all(foot).buffer(.02).simplify(.15).intersection(sb(X0 - 40, Y0 - 40, X1 + 40, Y1 + 40))
for p in shapely.get_parts(U):
    for r in [p.exterior] + list(p.interiors): q = np.asarray(r.coords) - (OX, OY); S += np.c_[q[:-1], q[1:], np.zeros(len(q) - 1)].tolist()
S += [[*q, 1] for q in land['col']]; S = np.array(S, 'f4'); CR = shapely.union_all([r['g'].buffer(min(r['w'] / 2, 1.9), cap_style='flat') for r in gr['R'] if r['h'] not in ('service', 'living_street')]); shapely.prepare(CR); hit = shapely.intersects(CR, shapely.linestrings(np.stack([S[:, :2], S[:, 2:4]], 1).astype('f8') + (OX, OY))); print('murs retirés des chaussées', int(hit.sum()), '/', len(S)); S[hit & (S[:, 4] == 0), 4] = 2; S = S[~hit | (S[:, 4] == 2)]; S.tofile(f'{OUT}/walls.bin'); np.load(D + 'trees.npy').tofile(f'{OUT}/trees.bin'); np.load(D + 'props.npy').tofile(f'{OUT}/props.bin')
# carte des surfaces (1 m) : 1 chaussée, 2 pavé, 3 trottoir/place, 4 herbe, 5 bois, 6 eau
from rasterio import features, transform
cm = dict(asphalt=1, tram=1, sett=2, kerb=3, plaza=3, pave=3, path=3, grass=4, gm=4, rock=5, wood=5, water=6); R = features.rasterize([(g, cm[n]) for n, g in gr['cls'] if not g.is_empty], (Y1 - Y0, X1 - X0), transform=transform.from_origin(X0, Y1, 1, 1)); cv2.imwrite(f'{OUT}/surf.png', R)
net = [dict(p=np.round(np.asarray(r['g'].coords) - (OX, OY), 2).tolist(), w=r['w'], n=r['n'], o=r['one'], h=r['h'], s=r['name'] or '') for r in gr['R']]; IDX.update(decks=land['decks'], net=net, tram=[(np.array(t) - (OX, OY)).round(2).tolist() for t in land['tram']], tramdeck=land['tramdeck'], walk=pickle.load(open(D + 'walk.pkl', 'rb')))
# plan de l'interface
im = np.zeros((1100, 1200, 3), 'u1'); im[:] = (30, 27, 24); pal = {1: (78, 74, 70), 2: (88, 82, 74), 3: (58, 54, 50), 4: (46, 62, 44), 5: (38, 54, 36), 6: (110, 82, 52)}
for k, c in pal.items(): im[R == k] = c
big = cv2.resize(im, (2400, 2200), interpolation=cv2.INTER_LINEAR)
for p in shapely.get_parts(shapely.union_all(foot)): cv2.fillPoly(big, [np.round(np.c_[(np.asarray(p.exterior.coords)[:, 0] - X0) * 2, (Y1 - np.asarray(p.exterior.coords)[:, 1]) * 2] * 16).astype('i4')], (112, 104, 98), cv2.LINE_AA, 4)
for q in ('adolphe', 'viaduc'): a, b = gr[q]; cv2.line(big, *[tuple(int(v) for v in ((p[0] - X0) * 2, (Y1 - p[1]) * 2)) for p in (a, b)], (120, 114, 108), 34, cv2.LINE_AA)
cv2.imwrite(f'{OUT}/map.jpg', big, [cv2.IMWRITE_JPEG_QUALITY, 85]); json.dump(IDX, open(f'{OUT}/index.json', 'w'), separators=(',', ':')); print(len(IDX['chunks']), 'tuiles', round(total / 1e6, 1), 'Mo', sum(m['n'] for c in IDX['chunks'].values() for m in c['m']), 'sommets')
