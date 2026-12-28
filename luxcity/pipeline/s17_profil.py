"""Profil en long du tram : sol relevé, tabliers et tunnels réunis en une rampe régulière (8 % au plus). Le terrain s'y cale ensuite. Écrit tramz.pkl."""
import numpy as np, pickle, shapely, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.ndimage import map_coordinates, grey_closing, grey_opening, gaussian_filter1d
from shapely.geometry import LineString, Point
from common import *
from circuit import circuit
from s16_ouvrages import ponts
G = .08; DS = 2.0
def main():
    F = lambda k, f: (D0 if k == 'c' else D0 + k + '/') + f; own = {tuple(c): k for k in SECTORS for c in SECTORS[k]['cells']}; M = {k: np.load(F(k, 'mnt.npy'), mmap_mode='r') for k in SECTORS}; PT = [p for p in ponts() if any(w['k'] == 'tram' for w in p.ways)]
    DK = [d for k in ('c', 'glacis') for d in pickle.load(open(F(k, 'land.pkl'), 'rb'))['decks']]; W = pickle.load(open(D0 + 'osm_all.pkl', 'rb'))[1]; TU = shapely.union_all([LineString(p) for i, p, t, r in W if t.get('railway') == 'tram' and t.get('tunnel', 'no') != 'no']).buffer(.6); out = []
    for c in circuit():
        l = LineString(c['p'] + (OX, OY)); s = np.linspace(0, l.length, int(l.length / DS) + 1); P = np.array([l.interpolate(x).coords[0] for x in s]); d = np.gradient(P, axis=0); d /= np.hypot(*d.T)[:, None]; m = np.stack([-d[:, 1], d[:, 0]], -1); z = np.full(len(s), np.nan); K = np.zeros(len(s), int)
        for q, (x, y) in enumerate(P):                                                        # K : 0 sol, 1 tablier, 2 tunnel
            if TU.contains(Point(x, y)): K[q] = 2; continue
            b = next((b for b in PT if b.P.contains(Point(x, y))), None)
            if b: z[q] = np.ravel(b.z(x, y))[0]; K[q] = 1; continue
            for D_ in DK:
                e = (x - OX - D_['a'][0]) * D_['u'][0] + (y - OY - D_['a'][1]) * D_['u'][1]
                if 0 <= e <= D_['L'] and abs((y - OY - D_['a'][1]) * D_['u'][0] - (x - OX - D_['a'][0]) * D_['u'][1]) < D_['half']: z[q] = D_['z0'] + (D_['z1'] - D_['z0']) * e / D_['L'] + D_['crown'] * np.sin(np.pi * e / D_['L']); K[q] = 1; break
            if K[q]: continue
            k = own[int((x - GX0) // 100), int((y - GY0) // 100)]; b_ = SECTORS[k]['box']; o = np.array([-1.2, 0, 1.2]); X, Y = x + m[q, 0] * o, y + m[q, 1] * o; j, i = (b_[3] + 100 - Y) * 2 - .5, (X - b_[0] + 100) * 2 - .5; j0, i0 = int(j.min()) - 1, int(i.min()) - 1; z[q] = np.median(map_coordinates(np.asarray(M[k][j0:j0 + 10, i0:i0 + 10], 'f8'), [j - j0, i - i0], order=1)) - OZ
        ok = K != 2; z = np.interp(s, s[ok], z[ok]); raw = z.copy(); a = grey_closing(z, int(46 / DS) | 1); a = grey_opening(a, int(60 / DS) | 1); a = np.where(K == 1, z, a)
        t = np.arange(-120, 121) * DS; pad = np.pad(a, 120, 'edge'); V = np.lib.stride_tricks.sliding_window_view(pad, 241); a = (np.min(V + G * np.abs(t), 1) + np.max(V - G * np.abs(t), 1)) / 2
        fx = np.nonzero(K == 1)[0]; g = np.abs(np.arange(len(s))[:, None] - fx[None, :]) * DS if len(fx) < 4000 else None; near = g.argmin(1); dn = g.min(1); a = np.where(K == 1, z, np.clip(a, z[fx[near]] - G * .9 * dn, z[fx[near]] + G * .9 * dn))
        n = len(s); D2 = sp.diags([1, -2, 1], [0, 1, 2], shape=(n - 2, n)); w = np.where(K == 1, 400., np.where(K == 2, .02, 1.)); y = sl.spsolve(sp.csc_matrix(sp.diags(w) + 220. * D2.T @ D2), w * a); y = np.where(K == 1, z, y); gr = np.diff(y) / np.diff(s); dz = np.abs(y - raw) * (K == 0); q = np.argsort(-np.abs(gr))[:1]
        big = np.nonzero(dz > 1.2)[0]; seg = np.split(big, np.nonzero(np.diff(big) > 8)[0] + 1) if len(big) else []; print(round(l.length), 'm, pente max', round(100 * float(np.abs(gr).max()), 1), '% à', int(s[q[0]]), '; terrain repris de plus de 1,2 m :', [(int(s[v[0]]), int(s[v[-1]]), round(float((y - raw)[v][np.argmax(dz[v])]), 1)) for v in seg]); out.append(dict(P=P, z=y, raw=raw, K=K, s=s, stops=c['stops']))
    pickle.dump(out, open(D0 + 'tramz.pkl', 'wb'))
if __name__ == '__main__': main()
