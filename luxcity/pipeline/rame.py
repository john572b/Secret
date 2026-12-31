"""Rame du tram : sept caisses sur 45 m, d'après des photos de la vraie (CAF Urbos de Luxtram). La livrée, les vitres et les portes sont dessinées au pixel près par src/shade.ts."""
import numpy as np, math
from scipy.interpolate import PchipInterpolator
from common import *
W, X0, NOSE = 1.325, 19.4, 2.4
CARS = [(-22.72, -16.36), (-15.84, -9.6), (-9.1, -3.15), (-2.65, 2.65), (3.15, 9.1), (9.6, 15.84), (16.36, 22.72)]
# bas de caisse → faîte : demi-largeur, avancée du nez, hauteur
Z_ = np.array([.30, .42, .54, .80, 1.10, 1.8, 2.5, 2.80, 3.05, 3.25, 3.40, 3.49, 3.53, 3.54]); W_ = np.array([1.17, 1.265, 1.315, 1.325, 1.325, 1.325, 1.31, 1.285, 1.23, 1.12, .93, .66, .34, 0]); F_ = np.array([22.30, 22.60, 22.72, 22.73, 22.62, 22.26, 21.86, 21.65, 21.42, 21.16, 20.86, 20.5, 20.1, 19.6])
def nose():
    """Nez galbé : une superellipse par hauteur. Rend positions et normales lisses, du flanc droit au flanc gauche."""
    t = np.arange(len(Z_)); u = np.interp(np.linspace(0, 1, 34), np.linspace(0, 1, 14), t); z, w, f = (PchipInterpolator(t, v)(u) for v in (Z_, W_, F_)); a = np.linspace(-math.pi / 2, math.pi / 2, 39)
    s, c = np.cos(a), np.sin(a); X = X0 + (f - X0)[:, None] * np.abs(s) ** (2 / NOSE); Y = w[:, None] * np.sign(c) * np.abs(c) ** (2 / NOSE); P = np.stack([X, Y, np.broadcast_to(z[:, None], X.shape)], -1); q = np.pad(P, ((1, 1), (1, 1), (0, 0)), 'reflect', reflect_type='odd'); q[1:-1, 0] = P[:, 0] - (.2, 0, 0); q[1:-1, -1] = P[:, -1] - (.2, 0, 0)
    N = np.cross(q[1:-1, 2:] - q[1:-1, :-2], q[2:, 1:-1] - q[:-2, 1:-1]); m = np.linalg.norm(N, axis=-1, keepdims=True); N = np.where(m > 1e-7, N / np.maximum(m, 1e-9), (0, 0, 1)); N[-1] = (0, 0, 1); N[..., 0] = np.maximum(N[..., 0], 0); return P, N
def rame():
    V = []
    def tri(P, N, col, ro, me=0., em=0., w=0.):
        P, N = np.asarray(P, 'f8').reshape(-1, 3, 3), np.broadcast_to(N, np.shape(P)).reshape(-1, 3, 3).astype('f8'); k = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N.sum(1)).sum(1) < 0; P = np.where(k[:, None, None], P[:, ::-1], P); N = np.where(k[:, None, None], N[:, ::-1], N); C = np.empty((len(P) * 3, 8)); C[:, :3] = col; C[:, 3:] = (ro, me, em, 0, w); V.append((P.reshape(-1, 3), N.reshape(-1, 3), C))
    def grid(P, N, *a, **k):
        i = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3); tri(i(P), i(N), *a, **k)
    def solid(G, em=0.):
        m = G.merged(); i = m['I']; C = np.zeros((len(i), 8)); C[:, :4] = m['C'][i]; C[:, 4] = np.where(m['M'][i] == L['metal'], .7, 0); C[:, 5] = em; V.append((m['P'][i], m['N'][i], C))
    skin = dict(col=(.5, .5, .5), ro=.1, w=1.); NZ, NN = nose(); DK, GR = srgb('#15171a'), srgb('#6b7073')
    # section courante : flanc, carénage de toit, chéneau où sont logés les équipements
    side = [(1.17, .30), (1.265, .42), (1.315, .54), (1.325, .80), (1.325, 1.8), (1.31, 2.5), (1.285, 2.80), (1.235, 3.03), (1.165, 3.22), (1.13, 3.27)]; q = np.array(side); d = np.gradient(q, axis=0); n = np.stack([d[:, 1], -d[:, 0]], -1); n /= np.linalg.norm(n, axis=1)[:, None]
    for k, (a, b) in enumerate(CARS):
        a_, b_ = (-X0 if k == 0 else a), (X0 if k == 6 else b)
        for sg in (-1, 1):
            P = np.array([[(x, sg * w, z) for x in (a_, b_)] for w, z in side]); N = np.array([[(0, sg * u, v)] * 2 for u, v in n]); grid(P, N, **skin)
            G = Geo(); o = 1.13 * sg; i = 1.07 * sg; G.quad([a_, o, 3.27], [b_, o, 3.27], [b_, i, 3.27], [a_, i, 3.27], L['ashlar'], srgb('#b7babc'), None, .35, [0, 0, 1]); G.quad([a_, i, 3.27], [b_, i, 3.27], [b_, i, 3.08], [a_, i, 3.08], L['ashlar'], DK, None, .7, [0, -sg, 0]); solid(G)
        G = Geo(); G.quad([a_, -1.07, 3.08], [b_, -1.07, 3.08], [b_, 1.07, 3.08], [a_, 1.07, 3.08], L['ashlar'], srgb('#3b3e41'), None, .7, [0, 0, 1]); L_ = b_ - a_; m = (a_ + b_) / 2
        for u, l, h, c in {0: [(-.22, 1.05, .30, GR), (.27, .8, .26, srgb('#8d9294'))], 1: [(-.25, 1.2, .33, srgb('#9aa0a2')), (.26, 1.1, .28, GR)], 2: [(-.27, .95, .28, GR), (.24, 1.2, .33, srgb('#a5abad'))], 3: [(-.33, .55, .22, GR), (.33, .55, .22, GR)]}[k if k < 4 else 6 - k]:
            u *= -1 if k > 3 else 1; G.box([m + u * L_, 0, 3.1], [l, 0, 0], [0, .86, 0], [0, 0, h], L['ashlar'], c, .5)
            for r in np.arange(-l + .16, l - .1, .18): G.box([m + u * L_ + r, 0, 3.1 + h], [.05, 0, 0], [0, .62, 0], [0, 0, .015], L['ashlar'], DK, .8)
        # abouts de caisse, châssis et bogies
        for x, s in ((a, -1), (b, 1)):
            if (k, s) not in ((0, -1), (6, 1)): r = np.array([(x, -w, z) for w, z in side] + [(x, w, z) for w, z in side[::-1]]); c = r.mean(0); tri([[c, r[j], r[(j + 1) % len(r)]] for j in range(len(r))], (s, 0, 0), DK, .5)
        G.box([m, 0, .24], [(b - a) / 2 - .5, 0, 0], [0, 1.08, 0], [0, 0, .12], L['ashlar'], DK, .8, 't')
        if k % 2 == 0:
            G.box([m, 0, .10], [1.45, 0, 0], [0, 1.0, 0], [0, 0, .3], L['ashlar'], srgb('#0e0f10'), .8)
            for x in (m - .9, m + .9):
                for sg in (-1, 1): t = np.arange(17) / 16 * 2 * math.pi; r = np.stack([x + .29 * np.cos(t), 0 * t + sg * .80, .29 + .29 * np.sin(t)], -1); i = r - (0, sg * .13, 0); [G.quad(r[j], r[j + 1], i[j + 1], i[j], L['metal'], srgb('#77797a'), None, .3, [math.cos(t[j]), 0, math.sin(t[j])]) for j in range(16)]; [G.add([[x, sg * .8, .29], r[j], r[j + 1]], [0, sg, 0], [(0, 0)] * 3, L['metal'], srgb('#4a4b4c'), [0, 1, 2], .5) for j in range(16)]
        solid(G)
        if k < 6:                                                                              # soufflet : plis réguliers
            c = CARS[k + 1][0]; xs = np.linspace(b - .02, c + .02, 13); sec = np.array([(1.12, .34), (1.22, .5), (1.24, 1.8), (1.2, 2.75), (1.1, 3.02), (.9, 3.1), (0, 3.12)]); sec = np.concatenate([sec * (-1, 1), sec[-2::-1]]); nn = np.gradient(sec, axis=0); nn = np.stack([-nn[:, 1], nn[:, 0]], -1); nn /= np.linalg.norm(nn, axis=1)[:, None]; e = np.where(np.arange(13) % 2, 1., .955)
            P = np.array([[(x, y * f, 1.7 + (z - 1.7) * f) for y, z in sec] for x, f in zip(xs, e)])
            for j in range(12): s = (e[j] - e[j + 1]) * 12; N = np.array([[(s, y, z) for y, z in nn]] * 2); N /= np.linalg.norm(N, axis=-1, keepdims=True); grid(P[j:j + 2], N, srgb('#24262a'), .75)
    for s in (-1, 1):
        S = np.array([s, s, 1]); grid(NZ * S, NN * S, **skin); G = Geo(); r = NZ[np.argmin(np.abs(NZ[:, 0, 2] - 3.08)):, :, :]                                            # cloison sous le capot
        e = np.array([(X0, y, z) for y, z in zip(NZ[:, 0, 1], NZ[:, 0, 2]) if z > 3.0] + [(X0, y, z) for y, z in zip(NZ[::-1, -1, 1], NZ[::-1, -1, 2]) if z > 3.0]) * S; c = np.array([X0 * s, 0, 3.05]); tri([[c, e[j], e[j + 1]] for j in range(len(e) - 1)], (-s, 0, 0), srgb('#b7babc'), .4)
        G.box([s * 21.5, 0, .22], [.75, 0, 0], [0, .8, 0], [0, 0, .14], L['ashlar'], DK, .8)                                                                                       # dessous et chasse-corps
        for y in (-1, 1): G.box([s * 20.35, y * 1.40, 2.62], [.10, 0, 0], [0, .10, 0], [0, 0, .11], L['ashlar'], srgb('#0b0c0d'), .2); G.box([s * 20.35, y * 1.33, 2.66], [.03, 0, 0], [0, .06, 0], [0, 0, .04], L['ashlar'], DK, .5)                # rétrovision par caméra
        a, b = np.array([22.60, -.12, 1.12]), np.array([22.16, .34, 2.02]); u = b - a; v = np.array([0, .018, 0]); o = np.array([.045, 0, .02]); G.quad(*[(p + o) * S for p in (a - v, a + v, b + v, b - v)], L['ashlar'], srgb('#08090a'), None, .4, np.array([s * .88, 0, .47]))                    # essuie-glace
        solid(G)
    # pantographe : repère .5 dans la dernière colonne, le jeu le replie hors caténaire
    G = Geo(); M = srgb('#8a8f92')
    def bar(a, b, r): a, b = np.array(a, 'f8'), np.array(b, 'f8'); u = b - a; u /= np.linalg.norm(u); s = np.array([0, 1., 0]) if abs(u[1]) < .9 else np.array([1., 0, 0]); w = np.cross(u, s); w /= np.linalg.norm(w); [G.quad(a + p * r, b + p * r, b + q_ * r, a + q_ * r, L['metal'], M, None, .4, (p + q_) / np.linalg.norm(p + q_)) for p, q_ in ((s, w), (w, -s), (-s, -w), (-w, s))]
    for y in (-.32, .32): bar([-.55, y, 3.36], [.62, y * .7, 4.38], .028); bar([.62, y * .7, 4.38], [-.12, y * .9, 5.36], .02)
    bar([.62, -.24, 4.38], [.62, .24, 4.38], .03); bar([-.55, -.34, 3.36], [-.55, .34, 3.36], .04)
    for x in (-.24, 0): bar([x, -.55, 5.40], [x, .55, 5.40], .022); bar([x, -.55, 5.40], [x, -.82, 5.24], .018); bar([x, .55, 5.40], [x, .82, 5.24], .018)
    solid(G); V[-1][2][:, 7] = .5; return tuple(np.concatenate(v) for v in zip(*V))
if __name__ == '__main__': P, N, C = rame(); print(len(P) // 3, 'triangles', P.min(0).round(2), P.max(0).round(2))
