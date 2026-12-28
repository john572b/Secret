"""Écart entre la chaussée générée et le relevé laser, hors ponts et tunnels. Usage : SECT=x chk_routes.py"""
from common import *; from scipy.ndimage import map_coordinates
gr = pickle.load(open(D + 'ground.pkl', 'rb')); H = np.load(D + 'H.npy').astype('f8'); M = np.load(D + 'mnt.npy', mmap_mode='r'); b = SECTORS[S_]['box']; Z = zone_of(S_); shapely.prepare(Z); n = 0
for r in gr['R']:
    if r['br']: continue
    s = np.arange(0, r['g'].length, 2.); P = shapely.get_coordinates(shapely.line_interpolate_point(r['g'], s)) if len(s) else np.zeros((0, 2)); k = shapely.contains_xy(Z, *P.T) if len(P) else np.zeros(0, bool); P = P[k]
    if len(P) < 1: continue
    h = map_coordinates(H, [(P[:, 1] - b[1]) / STEP, (P[:, 0] - b[0]) / STEP], order=1, mode='nearest'); m = M[((b[3] + 100 - P[:, 1]) * 2).astype(int).clip(0, M.shape[0] - 1), ((P[:, 0] - b[0] + 100) * 2).astype(int).clip(0, M.shape[1] - 1)] - OZ; d = h - m; n += len(P); q = np.nonzero(np.abs(d) > 1.0)[0]
    if len(q): j = q[np.argmax(np.abs(d[q]))]; print(S_, r['id'], r['h'], r['name'], len(q) * 2, 'm, écart', round(float(d[j]), 1), 'à', (P[j] - (OX, OY)).round().tolist(), {a: r['park'][a] for a in ('layer', 'covered') if a in r['park']})
print(S_, 'points', n)
