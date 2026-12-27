"""Étape 3-4 : relief et végétation depuis le LiDAR 2024 (lecture distante du COG).

Produit, sur la grille nationale LUREF :
  dtm2/<rx>_<ry>.npy  MNT 2 m (marge 128 m) pour l'altitude des routes
  dtm8.npy            MNT 8 m, nœuds alignés sur la grille (float32, NaN hors pays)
  chm8.npy            hauteur de canopée 8 m (uint8, 0,25 m), MNS - MNT
"""
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from common import *

M = 128  # marge en mètres


def read(url, x0, y0, n, res):
    """Grille n x n de cellules `res`, coin bas gauche (x0, y0), ligne 0 = sud."""
    import rasterio
    from rasterio.windows import from_bounds
    with rasterio.open("/vsicurl/" + url) as d:
        a = d.read(1, window=from_bounds(x0, y0, x0 + n * res, y0 + n * res, d.transform),
                   out_shape=(n, n), boundless=True, fill_value=-9999, out_dtype="float32")
    a[(a < 100) | (a > 700)] = np.nan
    return a[::-1]


def work(r):
    rx, ry = r
    d = WORK / "dtm2"; d.mkdir(exist_ok=True)
    p = d / f"{rx}_{ry}.npy"
    if p.exists():
        return r
    n = (REGION + 2 * M) // 2
    x0, y0 = rx * REGION - M - 1, ry * REGION - M - 1      # centres de cellules sur x pair
    for t in range(5):
        try:
            g = read(SOURCES["mnt"]["url"], x0, y0, n, 2)
            s = read(SOURCES["mns"]["url"], x0, y0, n, 2)
            break
        except Exception as e:
            err = e
    else:
        raise err
    c = np.nan_to_num(s - g, nan=0).clip(0, 60)
    np.save(WORK / f"chm2_{rx}_{ry}.npy", (c * 4).astype(np.uint8))
    with atomic(p) as tmp, open(tmp, "wb") as f:
        np.save(f, g)
    return r


def main():
    rs = regions()
    with ProcessPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(work, rs)):
            if i % 25 == 0:
                log("terrain", i + 1, "/", len(rs))
    W, H = (X1 - X0) // 8 + 1, (Y1 - Y0) // 8 + 1
    dtm = np.full((H, W), np.nan, np.float32)
    chm = np.zeros((H, W), np.uint8)
    import warnings; warnings.simplefilter("ignore")
    for rx, ry in rs:
        g = np.load(WORK / "dtm2" / f"{rx}_{ry}.npy"); c = np.load(WORK / f"chm2_{rx}_{ry}.npy")
        k = M // 2
        nn = REGION // 8 + 1
        # nœud 8 m : moyenne locale 5x5 cellules de 2 m centrées sur le nœud
        acc = np.zeros((nn, nn)); cnt = np.zeros((nn, nn))
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                v = g[k + dy:k + dy + nn * 4:4, k + dx:k + dx + nn * 4:4][:nn, :nn]
                ok = ~np.isnan(v); acc += np.where(ok, v, 0); cnt += ok
        v = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
        j, i = (ry * REGION - Y0) // 8, (rx * REGION - X0) // 8
        cur = dtm[j:j + nn, i:i + nn]
        dtm[j:j + nn, i:i + nn] = np.where(np.isnan(v), cur, v)
        # canopée : cellule 8 m, centile haut de 16 échantillons
        q = c[k:k + (nn - 1) * 4, k:k + (nn - 1) * 4].reshape(nn - 1, 4, nn - 1, 4)
        chm[j:j + nn - 1, i:i + nn - 1] = np.sort(q.transpose(0, 2, 1, 3).reshape(nn - 1, nn - 1, 16), -1)[..., 12]
    np.save(WORK / "dtm8.npy", dtm); np.save(WORK / "chm8.npy", chm)
    log("terrain ok, nœuds valides", int((~np.isnan(dtm)).sum()), "altitudes", np.nanmin(dtm), np.nanmax(dtm))


if __name__ == "__main__":
    main()
