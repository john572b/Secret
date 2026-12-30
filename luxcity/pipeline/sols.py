"""Nature des sols d'après la carte officielle d'occupation du sol 2024 (LIS-L, 20 cm, CC0) : pelouses, champs, cours. Et remise à niveau des chantiers."""
import numpy as np, shapely
from rasterio import features, transform
from scipy.ndimage import gaussian_filter, distance_transform_edt
import scipy.sparse as sp, scipy.sparse.linalg as sl
from common import *
P_ = .4; MIN = 8.
class Carte:
    """Fenêtre de la carte sur le secteur courant, au pas de 40 cm."""
    def __init__(s):
        q = np.load(D0 + 'lis2024.npz'); a, B = q['a'], q['box']; m = 10; s.x0, s.y1 = X0 - m, Y1 + m; j0, i0 = int(round((B[3] - s.y1) / P_)), int(round((s.x0 - B[0]) / P_)); s.a = np.asarray(a[j0:j0 + int((Y1 - Y0 + 2 * m) / P_), i0:i0 + int((X1 - X0 + 2 * m) / P_)]); s.tf = transform.from_origin(s.x0, s.y1, P_, P_)
    def zones(s, classes, sig=1.8, amin=MIN):
        """Surfaces lissées des classes demandées, sans miettes ni trous minuscules."""
        m = gaussian_filter(np.isin(s.a, classes).astype('f4'), sig) > .5; o = []
        for g, v in features.shapes(m.astype('u1'), mask=m, transform=s.tf):
            p = shapely.geometry.shape(g)
            if p.area > amin: o.append(shapely.Polygon(p.exterior, [h for h in p.interiors if shapely.Polygon(h).area > amin]))
        return shapely.union_all(shapely.make_valid(shapely.simplify(np.array(o, object), .45))) if o else shapely.Point(0, 0).buffer(.01)
def nivelle(H, GX, GY, zone):
    """Comble les fouilles : dans la zone, le relief devient la surface tendue entre ses bords (équation de Laplace)."""
    if zone.is_empty: return H, 0.
    shapely.prepare(zone); m = shapely.contains_xy(zone, GX, GY); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False; n = int(m.sum())
    if n < 9: return H, 0.
    k = np.full(H.shape, -1); k[m] = np.arange(n); j, i = np.nonzero(m); R, C, b = [np.arange(n)], [np.arange(n)], np.zeros(n); V = [np.full(n, 4.)]
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        q = k[j + dj, i + di]; t = q >= 0; R.append(np.nonzero(t)[0]); C.append(q[t]); V.append(np.full(int(t.sum()), -1.)); b += np.where(t, 0, H[j + dj, i + di])
    x = sl.spsolve(sp.csc_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(n, n)), b); o = H.copy(); o[m] = x; return o, float(np.abs(x - H[m]).max())
