"""Étapes 3, 8 : occupation du sol, végétation, voies ferrées, points d'intérêt, horizon.

  lc4.npy      occupation du sol 4 m (uint8)           veg8.npy  hauteur des arbres 8 m (m, uint8)
  rail.npz     voies ferrées 3D                        far.npy   relief 64 m avec débord étranger
  places.json  localités, communes, lieux              base8.npy MNT 8 m complété hors frontière
"""
import warnings
import numpy as np, shapely
from concurrent.futures import ThreadPoolExecutor
from common import *

warnings.simplefilter("ignore")
LC = dict(grass=0, farm=1, forest=2, water=3, urban=4, industrial=5, paved=6, bare=7, vineyard=8, rail=9, pitch=10)


def osm_polys():
    import osmium
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, EPSG, always_xy=True)
    wkb = osmium.geom.WKBFactory()
    polys, rails, places, streams = [], [], [], []

    def cls(t):
        n, l, a = t.get("natural"), t.get("landuse"), t.get("amenity")
        if n == "water" or t.get("waterway") == "riverbank" or l in ("reservoir", "basin"): return LC["water"], 9
        if a == "parking" and t.get("parking", "surface") == "surface" or l == "garages" or t.get("highway") in ("pedestrian", "service", "rest_area") and t.get("area") == "yes": return LC["paved"], 8
        if l == "railway": return LC["rail"], 5
        if t.get("leisure") in ("pitch", "track", "playground"): return LC["pitch"], 7
        if n == "wood" or l == "forest": return LC["forest"], 6
        if l == "vineyard": return LC["vineyard"], 5
        if l in ("industrial", "commercial", "retail") or t.get("aeroway") in ("apron", "aerodrome"): return LC["industrial"], 3
        if t.get("aeroway") in ("runway", "taxiway"): return LC["paved"], 8
        if l == "quarry" or n in ("bare_rock", "scree", "sand") or l in ("construction", "brownfield", "landfill"): return LC["bare"], 4
        if l == "residential": return LC["urban"], 2
        if l in ("farmland", "orchard", "allotments", "plant_nursery"): return LC["farm"], 1
        if l in ("meadow", "grass", "cemetery", "village_green", "recreation_ground") or n in ("grassland", "scrub", "heath") or t.get("leisure") in ("park", "garden", "golf_course"): return LC["grass"], 4
        return None
    fp = osmium.FileProcessor(str(RAW / "osm.pbf")).with_areas(osmium.filter.KeyFilter("natural", "landuse", "amenity", "leisure", "waterway", "highway", "aeroway"))
    for o in fp:
        t = o.tags
        if o.is_area():
            c = cls(t)
            if c:
                try:
                    polys.append((c[1], c[0], wkb.create_multipolygon(o)))
                except Exception:
                    pass
        elif o.is_way():
            r = t.get("railway"); w = t.get("waterway")
            if r in ("rail", "tram", "light_rail", "narrow_gauge") or w in ("river", "stream", "canal"):
                ll = [(n.location.lon, n.location.lat) for n in o.nodes if n.location.valid()]
                if len(ll) < 2: continue
                x, y = tr.transform(*np.array(ll).T)
                p = np.c_[x, y]
                if r:
                    rails.append((p, r == "tram", t.get("bridge", "no") != "no", t.get("tunnel", "no") != "no", [n.ref for n in o.nodes if n.location.valid()], t.get("electrified", "no") != "no"))
                elif t.get("tunnel", "no") == "no":
                    streams.append((p, {"river": 7.0, "canal": 7.0}.get(w, 1.6)))
        elif o.is_node():
            pl = t.get("place")
            if pl in ("city", "town", "village", "hamlet", "suburb", "neighbourhood", "quarter", "locality", "isolated_dwelling") and t.get("name"):
                places.append((t["name"], pl, o.location.lon, o.location.lat, t.get("name:lb", ""), t.get("name:de", ""), t.get("name:fr", "")))
            elif t.get("name") and (t.get("tourism") in ("attraction", "museum", "viewpoint") or t.get("historic") in ("castle", "monument", "fort") or t.get("railway") == "station" or t.get("aeroway") == "aerodrome"):
                places.append((t["name"], "poi", o.location.lon, o.location.lat, "", "", ""))
    order = sorted(range(len(polys)), key=lambda i: polys[i][0])
    g = shapely.from_wkb([polys[i][2] for i in order])
    xy = shapely.get_coordinates(g); X, Y = tr.transform(xy[:, 0], xy[:, 1])
    g = shapely.set_coordinates(g, np.c_[X, Y])
    v = np.array([polys[i][1] for i in order])
    out = []
    for q in places:
        x, y = tr.transform(q[2], q[3]); out.append([q[0], q[1], round(x), round(y), q[4], q[5], q[6]])
    return g, v, rails, streams, out


def fill_outside(dtm8):
    """Complète le relief au-delà de la frontière avec Copernicus GLO-30, raccordé au LiDAR."""
    import rasterio
    from rasterio.merge import merge
    from pyproj import Transformer
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from rasterio.warp import reproject, Resampling
    from rasterio.transform import from_origin
    pad = 24576                                    # débord d'horizon
    fx0, fy0 = X0 - pad, Y0 - pad
    nx, ny = (X1 - X0 + 2 * pad) // 64 + 1, (Y1 - Y0 + 2 * pad) // 64 + 1
    names = [f"Copernicus_DSM_COG_10_N{la}_00_E{lo:03d}_00_DEM" for la in (49, 50) for lo in (5, 6)]
    src = [rasterio.open(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif") for n in names]
    m, tf = merge(src)
    def warp(res, x0, y0, w, h):
        dst = np.full((h, w), np.nan, np.float32)
        reproject(m[0], dst, src_transform=tf, src_crs=src[0].crs, dst_transform=from_origin(x0 - res / 2, y0 + (h - 1) * res + res / 2, res, res),
                  dst_crs=f"EPSG:{EPSG}", resampling=Resampling.average if res > 40 else Resampling.bilinear, dst_nodata=np.nan)
        return dst[::-1]
    far = warp(64, fx0, fy0, nx, ny)
    H, W = dtm8.shape
    c32 = warp(32, X0, Y0, (W - 1) // 4 + 1, (H - 1) // 4 + 1)
    from scipy.ndimage import zoom, map_coordinates
    base = dtm8.copy()
    nan = np.isnan(base)
    d, (j, i) = distance_transform_edt(nan, return_indices=True)
    jj, ii = np.nonzero(nan & (d < 700))
    cop = map_coordinates(np.nan_to_num(c32, nan=300), [jj / 4, ii / 4], order=1)
    copb = map_coordinates(np.nan_to_num(c32, nan=300), [j[jj, ii] / 4, i[jj, ii] / 4], order=1)
    off = base[j[jj, ii], i[jj, ii]] - copb       # décalage géoïde/canopée mesuré à la frontière
    w = np.exp(-d[jj, ii] * 8 / 600)
    med = np.median(off)
    base[jj, ii] = cop + off * w + med * (1 - w)
    log("Copernicus vs LiDAR à la frontière : décalage médian %.2f m" % med)
    # relief lointain : LiDAR agrégé là où il existe
    k = 8
    ok = ~np.isnan(dtm8)
    a = np.nan_to_num(dtm8)
    from scipy.ndimage import uniform_filter
    s = uniform_filter(a, k, mode="nearest"); c = uniform_filter(ok.astype(np.float32), k, mode="nearest")
    lid = np.where(c > 0.5, s / np.maximum(c, 1e-6), np.nan)[::k, ::k]
    o = pad // 64
    sub = far[o:o + lid.shape[0], o:o + lid.shape[1]]
    far += med
    far[o:o + lid.shape[0], o:o + lid.shape[1]] = np.where(np.isnan(lid), sub, lid)
    far = np.where(np.isnan(far), np.nanmedian(far), far)
    np.save(WORK / "far.npy", far.astype(np.float32)); np.save(WORK / "base8.npy", base)
    json.dump(dict(x0=fx0, y0=fy0, step=64, w=nx, h=ny), open(WORK / "far.json", "w"))
    return base


def rail3d(rails):
    """Voies ferrées : profil lissé, ouvrages interpolés entre culées."""
    import scipy.sparse as sp
    from s04_roads import sample_dtm, densify, cg
    vid, V, ch, meta = {}, [], [], []
    for p, tram, br, tu, ids, el in rails:
        q = densify(p, 12.0)
        c = []
        for k, xy in enumerate(q):
            if k in (0, len(q) - 1):
                n = ids[0] if k == 0 else ids[-1]
                if n not in vid:
                    vid[n] = len(V); V.append(xy)
                c.append(vid[n])
            else:
                c.append(len(V)); V.append(xy)
        ch.append(np.array(c)); meta.append(tram | br << 1 | tu << 2 | el << 3)
    V = np.array(V); dtm = sample_dtm(V)
    good = [i for i, c in enumerate(ch) if not np.isnan(dtm[c]).any() and len(c) > 1]
    ch = [ch[i] for i in good]; meta = np.array([meta[i] for i in good])
    free = np.ones(len(V), bool)
    for c, m in zip(ch, meta):
        if not m & 6: free[c] = False
    n = len(V); w0 = np.where(free, 1e-4, 1.0); z0 = np.nan_to_num(dtm, nan=300)
    a = np.concatenate([c[:-2] for c in ch if len(c) > 2]); b = np.concatenate([c[1:-1] for c in ch if len(c) > 2]); d = np.concatenate([c[2:] for c in ch if len(c) > 2])
    d1 = np.maximum(np.hypot(*(V[b] - V[a]).T), 1); d2 = np.maximum(np.hypot(*(V[d] - V[b]).T), 1)
    r = np.arange(len(a)); wc = 30.0 ** 2 / 10
    C = sp.coo_matrix((np.r_[wc / d1, -wc * (1 / d1 + 1 / d2), wc / d2], (np.r_[r, r, r], np.r_[a, b, d])), shape=(len(a), n)).tocsr()
    z, _ = cg((sp.diags(w0) + C.T @ C).tocsr(), w0 * z0, z0)
    np.savez_compressed(WORK / "rail.npz", xyz=np.c_[V, z], off=np.r_[0, np.cumsum([len(c) for c in ch])], ix=np.concatenate(ch), flags=meta)
    log("rail %.0f km, écart MNT p95 %.2f m" % (sum(np.hypot(*np.diff(V[c], axis=0).T).sum() for c in ch) / 1000, np.percentile(np.abs(z - z0)[~free], 95)))


def main():
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    import pyogrio
    g, v, rails, streams, places = osm_polys()
    log("polygones", len(g), "rails", len(rails), "cours d'eau", len(streams), "lieux", len(places))
    json.dump(places, open(WORK / "places.json", "w"), ensure_ascii=False)
    W, H = (X1 - X0) // 4, (Y1 - Y0) // 4
    tf = from_origin(X0, Y1, 4, 4)
    sh = [(a, int(b)) for a, b in zip(g, v)]
    sh += [(shapely.linestrings(p).buffer(3.0), LC["rail"]) for p, *_ in rails]
    sh += [(shapely.linestrings(p).buffer(w), LC["water"]) for p, w in streams if w > 3]
    lc = rasterize(sh, out_shape=(H, W), transform=tf, fill=0, dtype="uint8")[::-1]
    np.save(WORK / "lc4.npy", lc)
    log("occupation du sol", {k: round(float((lc == c).sum()) * 16e-6, 1) for k, c in LC.items()}, "km²")
    # végétation : canopée LiDAR privée des bâtiments, ouvrages et chaussées
    fp = pyogrio.read_dataframe(RAW / "foot" / "ACT2023v2_Buildings3d_Footprints.gpkg", columns=[])
    d = dict(np.load(WORK / "roads.npz"))
    ch = [d["xyz"][d["ix"][a:b], :2] for a, b in zip(d["off"][:-1], d["off"][1:])]
    hw = d["width"] / 2 + np.where(d["cls"] == 14, 0.4, 1.4)
    keep = (d["flags"] & 2) == 0
    masks = [shapely.buffer(shapely.force_2d(fp.geometry.values), 1.5), np.array([shapely.linestrings(c).buffer(w, cap_style="flat") for c, w, k in zip(ch, hw, keep) if k])]
    m = np.concatenate(masks); tree = shapely.STRtree(m)
    nv = np.zeros(((Y1 - Y0) // 8, (X1 - X0) // 8), np.uint8)

    def one(r):
        rx, ry = r
        c = np.load(WORK / f"chm2_{rx}_{ry}.npy")[64:64 + 2048, 64:64 + 2048].copy()
        bx = shapely.box(rx * REGION, ry * REGION, (rx + 1) * REGION, (ry + 1) * REGION)
        hit = m[tree.query(bx)]
        if len(hit):
            k = rasterize([(x, 1) for x in hit], out_shape=(2048, 2048), transform=from_origin(rx * REGION, (ry + 1) * REGION, 2, 2), dtype="uint8")[::-1]
            c[k > 0] = 0
        wat = lc[(ry * REGION - Y0) // 4:, (rx * REGION - X0) // 4:][:1024, :1024] == LC["water"]
        c[np.repeat(np.repeat(wat, 2, 0), 2, 1)] = 0
        b = np.sort(c.reshape(512, 4, 512, 4).transpose(0, 2, 1, 3).reshape(512, 512, 16), -1)
        h = np.where(b[..., 9] > 10, b[..., 13], 0) // 4          # au moins 6 cellules sur 16 à plus de 2,5 m
        h = h.clip(0, 45)
        return rx, ry, (h // 2 * 2).astype(np.uint8)
    with ThreadPoolExecutor(4) as ex:
        for rx, ry, h in ex.map(one, regions()):
            nv[(ry * REGION - Y0) // 8:, (rx * REGION - X0) // 8:][:512, :512] = h
    np.save(WORK / "veg8.npy", nv)
    log("cellules arborées %.0f km²" % ((nv > 0).sum() * 64e-6))
    rail3d(rails)
    fill_outside(np.load(WORK / "dtm8.npy"))


if __name__ == "__main__":
    main()
