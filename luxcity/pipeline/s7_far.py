"""Lointain : relief à 8 m sur 12 × 11 km, hauteur de la canopée et du bâti à part, photo aérienne, et ciels encodés."""
import numpy as np, cv2, sys, gzip, os
from common import *
OUT = sys.argv[1]; t, s = np.load(D0 + 'mnt_far2.npy'), np.load(D0 + 'mns_far2.npy'); t = np.where(np.isfinite(t) & (t > 0), t, 250); s = np.where(np.isfinite(s) & (s > 0), s, t)
def planes(a): q = a.reshape(-1, 1).view('u1').reshape(-1, 2).T; w = q.copy(); w[:, 1:] = q[:, 1:] - q[:, :-1]; return w.tobytes()
a = np.round((t - OZ) * 50).astype('i2'); d = a.copy(); d[:, 1:] -= a[:, :-1]; open(f'{OUT}/loin.bin', 'wb').write(gzip.compress(planes(d), 9, mtime=0)); dz = np.clip(np.round((s - t) * 5), 0, 160).astype('u1')
if os.path.exists(D0 + 'loin_bati.npy'): dz[np.load(D0 + 'loin_bati.npy')] = 0                 # là, de vrais volumes de bâtiments remplacent le relevé
open(f'{OUT}/loin_d.bin', 'wb').write(gzip.compress(dz.tobytes(), 9, mtime=0))
o = cv2.imread(D0 + 'ortho_far2.png'); o = cv2.resize(o, (3072, 2816), interpolation=cv2.INTER_AREA); cv2.imwrite(f"{OUT}/loin.webp", o, [cv2.IMWRITE_WEBP_QUALITY, 72])
if os.path.exists(D0 + 'src/night4k.hdr') and '--ciel' in sys.argv:
    n_ = cv2.imread(D0 + 'src/night4k.hdr', cv2.IMREAD_UNCHANGED)[:1056]; cv2.imwrite(f'{OUT}/skyn.jpg', np.clip(np.sqrt(np.clip(cv2.GaussianBlur(n_, (0, 0), .8), 0, 9) / 9) * 255 + np.random.default_rng(1).uniform(0, 1, n_.shape), 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 90])
    k = cv2.imread(D0 + 'src/sky4k.hdr', cv2.IMREAD_UNCHANGED)[:1056]; k = np.sqrt(np.clip(k, 0, 9) / 9) * 255; k += np.random.default_rng(0).uniform(-.5, .5, k.shape); cv2.imwrite(f'{OUT}/sky.jpg', np.clip(k + .5, 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 93])
print({f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in ('loin.bin', 'loin_d.bin', 'loin.webp')})
