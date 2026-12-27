"""Étape 7 : bâtiments réels LOD 2.2 (toitures photogrammétriques 2023).

Seuls les pans de toiture sont conservés : les murs se déduisent des arêtes non partagées,
extrudées jusqu'au sol. Coordonnées au pas de 5 cm, sommets dédoublonnés par bâtiment.
"""
import warnings
import numpy as np, shapely
from concurrent.futures import ProcessPoolExecutor
from common import *

warnings.simplefilter("ignore")
GDB = str(RAW / "gdb" / "ACT2023v2_Buildings.gdb")
LAYER = "ACT2023v2_Buildings3d_Buildings"
CH = 3000


def newell(c):
    a, b = c[:-1], c[1:]
    return np.array([((a[:, 1] - b[:, 1]) * (a[:, 2] + b[:, 2])).sum(), ((a[:, 2] - b[:, 2]) * (a[:, 0] + b[:, 0])).sum(),
                     ((a[:, 0] - b[:, 0]) * (a[:, 1] + b[:, 1])).sum()]) / 2


def chunk(k):
    import pyogrio
    out = WORK / "bld" / f"{k:03d}.npz"
    if out.exists():
        return 0
    d = pyogrio.read_dataframe(GDB, layer=LAYER, skip_features=k * CH, max_features=CH, columns=["ZMin", "Height"])
    B, VX, RL, RI = [], [], [], []       # bâtiments, sommets, longueurs d'anneaux, indices
    for g, zmin, H in zip(d.geometry.values, d.ZMin.values, d.Height.values):
        if g is None or g.is_empty:
            continue
        faces = []
        o = np.floor(np.array(g.bounds[:2]))
        cand, floor, top = [], 0.0, (-1e9, 1.0)
        for p in g.geoms:
            c = shapely.get_coordinates(p.exterior, include_z=True)
            if len(c) < 4:
                continue
            c = c - [o[0], o[1], zmin]
            n = newell(c); ln = np.linalg.norm(n)
            if ln < 0.15 or abs(n[2]) / ln < 0.12:      # murs et éclats
                continue
            if c[:, 2].max() < 0.6:
                floor += n[2]; continue
            top = max(top, (c[:, 2].max(), np.sign(n[2])))
            cand.append((n[2], c, p))
        # le sens des faces varie selon la commune : la face de sol donne la référence
        up = -np.sign(floor) if floor else top[1]
        for nz, c, p in cand:
            if nz * up < 0:                              # sous-face de débord
                continue
            step = int(up)
            faces.append([c[::step]] + [(shapely.get_coordinates(h, include_z=True) - [o[0], o[1], zmin])[::step] for h in p.interiors])
        if not faces:
            continue
        vid, vs, rl, ri = {}, [], [], []
        for f in faces:
            rings = []
            for r in f:
                q = np.round(r[:-1] * 20).astype(int)
                ids = []
                for v in map(tuple, q):
                    i = vid.get(v)
                    if i is None:
                        i = vid[v] = len(vs); vs.append(v)
                    if not ids or ids[-1] != i:
                        ids.append(i)
                while len(ids) > 1 and ids[0] == ids[-1]:
                    ids.pop()
                if len(ids) >= 3:
                    rings.append(ids)
                elif r is f[0]:
                    rings = []; break
            for j, ids in enumerate(rings):
                rl.append(len(ids) if j == 0 else -len(ids)); ri.extend(ids)   # négatif = trou
        if not rl:
            continue
        vs = np.array(vs)
        if vs[:, :2].max() > 65000 or vs.min() < 0:
            vs = vs.clip(0, 65000)
        cx, cy = (vs[:, 0].min() + vs[:, 0].max()) / 40, (vs[:, 1].min() + vs[:, 1].max()) / 40
        B.append((o[0], o[1], zmin, H, o[0] + cx, o[1] + cy, len(vs), len(rl), len(ri)))
        VX.append(vs); RL.append(rl); RI.append(ri)
    with atomic(out) as tmp, open(tmp, "wb") as f:
        np.savez(f, B=np.array(B), V=np.concatenate(VX).astype(np.uint16), RL=np.concatenate(RL).astype(np.int16), RI=np.concatenate(RI).astype(np.uint16))
    return len(B)


def main():
    import pyogrio
    (WORK / "bld").mkdir(exist_ok=True)
    n = pyogrio.read_info(GDB, layer=LAYER)["features"]
    ks = range(-(-n // CH))
    with ProcessPoolExecutor(4) as ex:
        for i, c in enumerate(ex.map(chunk, ks)):
            if i % 10 == 0:
                log("bâtiments, lot", i + 1, "/", len(ks))
    t = [np.load(WORK / "bld" / f"{k:03d}.npz") for k in ks]
    log("bâtiments", sum(len(x["B"]) for x in t), "sur", n, "| sommets", sum(len(x["V"]) for x in t), "| pans", sum((x["RL"] > 0).sum() for x in t))


if __name__ == "__main__":
    main()
