"""Matières : albédo neutre (la teinte vient du modèle), normale + rugosité + relief, 1024 px."""
import numpy as np, cv2, os, sys, glob
from PIL import Image, ImageFile
from common import *
SRC = D + 'src/tex/'; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); N = 1024
M = dict(asphalt='clean_asphalt', sett='patterned_cobblestone', sett_square='square_cobblestone', sidewalk='concrete_pavement', granite='granite_tile', ashlar='sandstone_blocks_08', rustic='sandstone_blocks_05', rampart='rustic_stone_wall', oldwall='old_stone_wall', plaster='painted_plaster_wall', slate='roof_slates_03',
         grass='grass_ground', forest='forest_leaves_03', cliff='cliff_side', ashlar_small='white_sandstone_blocks_02', concrete='concrete_tile_facade', tiles='rectangular_facade_tiles', lawn='gravel_floor', rubble='yellow_stone_wall', asphalt_new='asphalt_02')
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def rd(t, k):
    f = glob.glob(f'{SRC}{t}_{k}.*'); 
    if not f: return None
    a = cv2.imread(f[0], cv2.IMREAD_UNCHANGED); a = a.astype('f4') / (65535 if a.dtype == np.uint16 else 255); a = a[..., None].repeat(3, -1) if a.ndim == 2 else a[..., :3]; a = cv2.resize(a[..., ::-1], (N, N), interpolation=cv2.INTER_AREA); return slate_fix(a) if t == 'roof_slates_03' else a
def slate_fix(a):
    """Remplace la rangée de faîtage par des rangs ordinaires, au pas mesuré."""
    global PER
    if 'PER' not in globals(): l = a.mean((1, 2))[120:]; l = l - np.convolve(l, np.ones(61) / 61, 'same'); c = [(l[:-k] * l[k:]).sum() for k in range(24, 60)]; PER = 24 + int(np.argmax(c)); print('rang', PER)
    k = PER * 3; a = a.copy(); a[:80] = a[k:k + 80]; return a
ImageFile.MAXBLOCK = 1 << 24
g = np.random.default_rng(1)
def noise(o=6): 
    a = np.zeros((N, N), 'f4')
    for k in range(o): s = 4 << k; b = g.random((s, s), 'f4'); b = np.pad(b, 2, mode='wrap'); r = N // s; b = cv2.resize(b, ((s + 4) * r, (s + 4) * r), interpolation=cv2.INTER_CUBIC)[2 * r:2 * r + N, 2 * r:2 * r + N]; a += (b - .5) * .6 ** k
    return a
sheet = []
for i, n in enumerate(LAYERS[:24]):
    if n in M:
        a = lin(rd(M[n], 'd')); sat = {'grass': .75, 'cliff': .3, 'forest': .8, 'ashlar': .6, 'rustic': .6, 'rubble': .7, 'rampart': .75, 'sidewalk': .5, 'sett_square': .45, 'asphalt': .3, 'slate': .4}.get(n, .5); l = a @ np.array([.2126, .7152, .0722]); a = l[..., None] + (a - l[..., None]) * sat; ao = rd(M[n], 'a'); a = a * (.35 + .65 * ao) if ao is not None else a
        if n in ('ashlar', 'plaster', 'asphalt', 'sidewalk', 'tiles', 'concrete', 'granite'): lo = cv2.resize(cv2.GaussianBlur(np.tile(cv2.resize(a.astype('f4'), (64, 64), interpolation=cv2.INTER_AREA), (3, 3, 1)), (0, 0), 8)[64:128, 64:128], (N, N), interpolation=cv2.INTER_CUBIC); a = a / np.maximum(lo, 1e-3) * a.mean((0, 1))       # efface les grandes taches répétitives
        a = a / (a.mean((0, 1)) if n not in ('forest', 'cliff', 'grass') else (a @ np.array([.2126, .7152, .0722])).mean()) * .4; nr = rd(M[n], 'n'); ro = rd(M[n], 'r')[..., 0]
    else:
        b = noise(); nr = np.dstack([.5 + 0 * b, .5 + 0 * b, 1 + 0 * b])
        if n == 'metal': a = np.dstack([.4 + b * .04] * 3); ro = .42 + b * .12
        elif n == 'copper': a = np.dstack([.4 * (1 + b * .9), .4 * (1 + b * .45), .4 * (1 + b * .5)]); ro = .62 + b * .2; s = (np.arange(N) % 256 < 9)[None, :, None]; a = np.where(s, a * .55, a); gx = np.zeros((N, N), 'f4'); gx[:, (np.arange(N) % 256) < 5] = -.7; gx[:, ((np.arange(N) % 256) >= 5) & ((np.arange(N) % 256) < 10)] = .7; nr = np.dstack([.5 + gx * .5, .5 + 0 * gx, 1 + 0 * gx])
        elif n == 'paint': a = np.dstack([.4 * (1 - np.clip(noise() * 2.2 - .45, 0, .8))] * 3); ro = .6 + b * .1
        else: a = np.dstack([.4 + 0 * b] * 3); ro = .06 + 0 * b; gx = np.gradient(noise(7)); nr = np.dstack([.5 + gx[1] * 9, .5 + gx[0] * 9, 1 + 0 * b])
    a8 = np.clip(enc(np.clip(a, 0, 1)) * 255 + .5, 0, 255).astype('u1'); p = np.clip(np.dstack([nr[..., 0], nr[..., 1], ro]) * 255 + .5, 0, 255).astype('u1'); cv2.imwrite(f'{OUT}/{i:02d}_a.webp', a8[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 84]); Image.fromarray(p).save(f'{OUT}/{i:02d}_n.jpg', quality=70, subsampling=0, keep_rgb=True, optimize=True, progressive=True); t = cv2.resize(a8, (300, 300), interpolation=cv2.INTER_AREA).copy(); cv2.putText(t, n, (6, 20), 0, .6, (255, 0, 0), 2); sheet.append(t)
cv2.imwrite(D + 'planche_textures.jpg', np.vstack([np.hstack(sheet[r * 6:r * 6 + 6]) for r in range(4)])[..., ::-1])
