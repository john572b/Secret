"""Voitures de prestige : bolides.npz → un fichier détaillé par modèle, un index commun, et les versions lointaines à joindre au mobilier.   Usage : s16_autos.py <dossier>"""
import numpy as np, gzip, json, sys
from common import D
from s8_planes import planes
def rangs(P, N, C, flip=True):
    """Sommets de 24 octets (position, normale, teinte, matière) et triangles indexés ; repère du jeu : avant = −z, droite = +x."""
    enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); s = -1 if flip else 1
    P = np.asarray(P, 'f4')[:, [0, 2, 1]] * (s, 1, -s); N = np.asarray(N)[:, [0, 2, 1]] * (s, 1, -s); n8 = np.c_[np.round(N * 127), 0 * N[:, 0]].astype('i1'); c8 = np.c_[np.clip(enc(np.clip(C[:, :3], 0, 1)) * 255 + .5, 0, 255), np.clip(C[:, 3] * 255, 0, 255)].astype('u1'); m8 = np.clip(C[:, 4:8] * 255, 0, 255).astype('u1')
    row = np.concatenate([np.ascontiguousarray((np.round(P * 2048) / 2048).astype('f4')).view('u1').reshape(len(P), 12), n8.view('u1'), c8, m8], 1); u, f, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); o = np.argsort(f); rk = np.empty(len(u), 'i8'); rk[o] = np.arange(len(u)); t = rk[inv.reshape(-1)].reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; return u[o], t.reshape(-1)
def coder(K):
    B = bytearray(); J = {}
    for k, (u, i) in K.items(): o = len(B); B += planes(u); p = len(B); d = i.astype('i8').copy(); d[1:] -= i[:-1]; B += planes(((d << 1) ^ (d >> 63)).astype('u4')[:, None]); J[k] = dict(n=len(u), i=len(i), v=o, x=p)
    return gzip.compress(bytes(B), 9, mtime=0), J
def modeles(): Z = np.load(D + 'bolides.npz'); return Z, sorted({n.split('_')[0] for n in Z.files})
def loin():
    Z, M = modeles(); return {f'{m}_far': rangs(*(Z[f'{m}_far_{c}'] for c in 'PNC')) for m in M}
def un(a):
    m, O = a; Z = np.load(D + 'bolides.npz'); K = {k: rangs(*(Z[f'{m}_{k}_{c}'] for c in 'PNC'), flip=k != 'wheel') for k in ('body', 'glass', 'wheel', 'cab')}; b, J = coder(K); open(f'{O}/auto_{m}.bin', 'wb').write(b); return m, J, len(b)
if __name__ == '__main__':
    import multiprocessing as mp
    O = sys.argv[1]; Z, M = modeles()
    with mp.Pool(4) as p: R = p.map(un, [(m, O) for m in M], 1)
    json.dump({m: J for m, J, _ in R}, open(f'{O}/autos.json', 'w')); print({m: n // 1024 for m, _, n in R}, sum(n for *_, n in R) // 1024, 'ko')
