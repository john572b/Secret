"""Lointain : relief et canopée à 8 m sur 6 km drapés de l'orthophoto, et ciel encodé."""
import numpy as np, cv2, sys, gzip
from common import *
OUT = sys.argv[1]; t, s = np.load(D + 'mnt_far.npy'), np.load(D + 'mns_far.npy'); z = np.maximum(t, np.minimum(s, t + 32)) - OZ; n = 750; e = 74250 + 4 + np.arange(n) * 8 - OX; no = 78000 - 4 - np.arange(n) * 8 - OY
a = np.round(z * 50).astype('i2'); d = a.copy(); d[:, 1:] -= a[:, :-1]; q = d.reshape(-1, 1).view('u1').reshape(-1, 2).T; w = q.copy(); w[:, 1:] = q[:, 1:] - q[:, :-1]; b = w.tobytes(); open(f'{OUT}/far.bin', 'wb').write(gzip.compress(b, 9, mtime=0))
o = cv2.imread(D + 'ortho_far.png'); o = cv2.resize(o, (3072, 3072), interpolation=cv2.INTER_AREA); cv2.imwrite(f'{OUT}/far.jpg', o, [cv2.IMWRITE_JPEG_QUALITY, 80])
n_ = cv2.imread(D + 'src/night4k.hdr', cv2.IMREAD_UNCHANGED)[:1056]; cv2.imwrite(f'{OUT}/skyn.jpg', np.clip(np.sqrt(np.clip(cv2.GaussianBlur(n_, (0, 0), .8), 0, 9) / 9) * 255 + np.random.default_rng(1).uniform(0, 1, n_.shape), 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 90])
k = cv2.imread(D + 'src/sky4k.hdr', cv2.IMREAD_UNCHANGED)[:1056]; k = np.sqrt(np.clip(k, 0, 9) / 9) * 255; k += np.random.default_rng(0).uniform(-.5, .5, k.shape); cv2.imwrite(f'{OUT}/sky.jpg', np.clip(k + .5, 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 93]); import os; print({f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in ('far.bin', 'far.jpg', 'sky.jpg')})
