"""Étape 15 : contrôle automatique du monde généré, avec des références indépendantes.

Produit docs/validation.json, lu par s09_report.py. Chaque mesure est recalculée depuis les
fichiers livrés ou comparée à une source officielle distincte de celle qui a servi à générer.
"""
import gzip, warnings
import numpy as np, shapely
from scipy.spatial import cKDTree
from common import *

warnings.simplefilter("ignore")
CL = ["motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street", "service", "track", "road", "busway", "raceway"]


def lxr(p):
    b = p.read_bytes(); assert b[:4] == b"LXR1"; n = int.from_bytes(b[4:8], "little"); h = json.loads(b[8:8 + n]); raw = gzip.decompress(b[8 + n:8 + n + h["gz"]])
    return h, lambda k, t=np.uint8: np.frombuffer(raw[h["arrays"][k][0]:h["arrays"][k][0] + h["arrays"][k][1]], t), len(b)


def main():
    import pyogrio, geopandas as gpd
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V = {}
    man = json.loads((OUT / "manifest.json").read_text())
    C = country()
    cells = shapely.union_all([shapely.box(int(a) * REGION, int(b) * REGION, (int(a) + 1) * REGION, (int(b) + 1) * REGION) for a, b in (k.split("_") for k in man["regions"])])
    V["territoire"] = dict(surface_km2=round(C.area / 1e6, 1), officielle_km2=2586.4, couverte_pct=round(100 * C.intersection(cells).area / C.area, 3), regions=len(man["regions"]))
    d8 = np.load(WORK / "dtm8.npy"); jj, ii = np.mgrid[0:d8.shape[0]:8, 0:d8.shape[1]:8]
    ins = shapely.contains_xy(C, X0 + ii * 8.0, Y0 + jj * 8.0)
    V["relief"] = dict(noeuds_lidar_pct=round(100 * float((~np.isnan(d8[::8, ::8]))[ins].mean()), 3), min_m=round(float(np.nanmin(d8)), 1), max_m=round(float(np.nanmax(d8)), 1))
    # relief livré contre MNT 2 m d'origine (points aléatoires)
    rng = np.random.default_rng(0); err = []
    for k in rng.choice(sorted(man["regions"]), 24, replace=False):
        rx, ry = map(int, k.split("_")); h, g, _ = lxr(OUT / man["regions"][k][0]); q = g("dtm"); m = q.size // 2; r = q[:m].astype(np.int64) | (q[m:].astype(np.int64) << 8); r = ((r >> 1) ^ -(r & 1)).reshape(513, 513)
        z = np.cumsum(np.cumsum(r, 0), 1) / 10.0
        f = np.load(WORK / "dtm2" / f"{k}.npy"); a, b = rng.integers(4, 508, 4000), rng.integers(4, 508, 4000); u = f[64 + b * 4, 64 + a * 4]; ok = ~np.isnan(u); err.append(np.abs(z[b, a] - u)[ok])
    err = np.concatenate(err); V["relief"].update(ecart_livre_vs_lidar_p50_m=round(float(np.median(err)), 3), p95_m=round(float(np.percentile(err, 95)), 3))
    # réseau livré : décompte unique des arêtes, toutes régions
    d = dict(np.load(WORK / "roads.npz")); n = len(d["cls"]); seen = np.zeros(n, bool); sizes = []
    for k, (f, _) in man["regions"].items():
        h, g, nb = lxr(OUT / f); seen[g("rgid", np.uint32)] = True; sizes.append(nb)
    X = d["xyz"]; off, ix = d["off"], d["ix"]; e = np.repeat(np.arange(n), np.diff(off)); a = np.ones(len(ix), bool); a[off[1:] - 1] = False; i = np.flatnonzero(a); p, q = X[ix[i]], X[ix[i + 1]]; L = np.hypot(*(q - p)[:, :2].T); km = np.bincount(e[i], L, n) / 1000
    V["routes"] = dict(aretes=n, livrees_pct=round(100 * float(km[seen].sum() / km.sum()), 3), km_total=round(float(km.sum()), 1), km_par_classe={c: round(float(km[d["cls"] == j].sum()), 1) for j, c in enumerate(CL) if (d["cls"] == j).any()},
                       km_ponts=round(float(km[d["flags"] & 1 > 0].sum()), 1), km_tunnels=round(float(km[d["flags"] & 2 > 0].sum()), 1), croisements_deniveles=len(d["cross"]), gabarit_min_m=round(float(d["gap"].min()), 2))
    A, B = ix[off[:-1]], ix[off[1:] - 1]; N = len(X); nc, lab = connected_components(coo_matrix((np.ones(n), (A, B)), shape=(N, N)), directed=False); w = np.bincount(lab[A], km, nc); big = w.argmax()
    paved = d["cls"] <= 12; nc2, lab2 = connected_components(coo_matrix((np.ones(paved.sum()), (A[paved], B[paved])), shape=(N, N)), directed=False); w2 = np.bincount(lab2[A[paved]], km[paved], nc2)
    V["routes"].update(composante_principale_pct=round(100 * float(w[big] / w.sum()), 3), composante_principale_routes_publiques_pct=round(100 * float(w2.max() / w2.sum()), 3))
    # extrémités isolées à moins de 3 m d'une autre chaussée : coupures suspectes
    deg = np.bincount(np.r_[A, B], minlength=N); dead = np.flatnonzero(deg == 1); far_border = shapely.distance(shapely.points(X[dead, :2]), C.boundary) > 60; dead = dead[far_border]
    seg = shapely.linestrings(np.stack([p[:, :2], q[:, :2]], 1)); t = shapely.STRtree(seg); s, r = t.query(shapely.points(X[dead, :2]), predicate="dwithin", distance=2.0); own = np.full(N, -1); own[A] = np.arange(n); own[B] = np.where(deg[B] == 1, np.arange(n), own[B])
    es = e[i][r]; me = np.where(own[dead[s]] >= 0, own[dead[s]], -2); dz = np.abs(X[dead[s], 2] - (p[r, 2] + q[r, 2]) / 2); sus = np.unique(dead[s][(es != me) & (dz < 2) & (A[es] != dead[s]) & (B[es] != dead[s])]); V["routes"]["coupures_suspectes"] = int(len(sus)); V["routes"]["exemples_coupures"] = X[sus[:8], :2].round().astype(int).tolist()
    G = np.abs(q - p)[:, 2] / np.maximum(L, 0.05); pc = d["cls"][e[i]] <= 12
    V["routes"].update(pente_max_autoroutes_et_bretelles_pct=round(100 * float(G[d["cls"][e[i]] <= 3].max()), 1), pente_p99_routes_pct=round(100 * float(np.percentile(G[pc], 99)), 1), ecart_route_lidar_p95_m=round(float(np.percentile(np.abs(X[:, 2] - d["dtm"])[~d["free"]], 95)), 3))
    # référence indépendante : réseau officiel des Ponts et Chaussées
    pch = pyogrio.read_dataframe(RAW / "pch.gpkg", layer="RoadNetwork_arcs"); P, TL, Z = [], [], []
    for g, st in zip(pch.geometry.values, pch.STL.values):
        for l in g.geoms:
            c = np.array(l.coords)[:, :3]; m = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; u = np.arange(5, m[-1], 10.0)
            if len(u): P.append(np.c_[np.interp(u, m, c[:, 0]), np.interp(u, m, c[:, 1])]); Z.append(np.interp(u, m, c[:, 2])); TL += [st] * len(u)
    P = np.concatenate(P); Z = np.concatenate(Z); TL = np.array(TL); ins = shapely.contains_xy(C, P[:, 0], P[:, 1]); maj = d["cls"][e[i]] <= 13; ts = shapely.STRtree(seg[maj]); hw = d["width"][e[i]][maj] / 2; pts = shapely.points(P); near, dist = ts.query_nearest(pts, return_distance=True, all_matches=False); idx = near[1]; ok = dist < np.maximum(hw[idx], 3) + 1
    V["controle_ponts_chaussees"] = dict(km=round(len(P) / 100, 1), retrouve_pct=round(100 * float(ok[ins].mean()), 2), par_categorie={k: round(100 * float(ok[ins & (TL == k)].mean()), 2) for k in np.unique(TL)}, ecart_lateral_p50_m=round(float(np.median(dist[ok])), 2))
    # adresses officielles : une voie carrossable à proximité
    import csv
    ad = np.array([(float(r["coord_est_luref"]), float(r["coord_nord_luref"])) for r in csv.DictReader(open(RAW / "addresses.csv", encoding="utf-8-sig"), delimiter=";") if r["coord_est_luref"]]); _, da = ts.query_nearest(shapely.points(ad), return_distance=True, all_matches=False)
    V["adresses"] = dict(total=len(ad), a_moins_de_60_m_pct=round(100 * float((da < 60).mean()), 2), a_moins_de_150_m_pct=round(100 * float((da < 150).mean()), 2))
    # bâtiments livrés contre empreintes cadastrales
    f = pyogrio.read_dataframe(RAW / "foot" / "ACT2023v2_Buildings3d_Footprints.gpkg", columns=["area", "zmin"]); c = shapely.get_coordinates(shapely.centroid(shapely.envelope(f.geometry.values))); nb, pos = 0, []
    for k, (fn, _) in man["regions"].items():
        rx, ry = map(int, k.split("_")); h, g, _ = lxr(OUT / fn); m = h["nb"]; nb += m
        if not m: continue
        o = g("bo", np.uint16).reshape(2, m).T.astype(float) - 256; bn = g("bn", np.uint16).astype(int); vo = np.r_[0, np.cumsum(bn)]
        def pl(x): b = g(x); z = b.size // 2; r = b[:z].astype(np.int64) | (b[z:].astype(np.int64) << 8); return (r >> 1) ^ -(r & 1)
        cs = [np.cumsum(pl(x)) for x in ("bvx", "bvy")]
        cc = np.zeros((m, 2))
        for j, s_ in enumerate(cs): v = s_ - np.repeat(np.r_[0, s_][vo[:-1]], bn); cc[:, j] = (np.minimum.reduceat(v, vo[:-1]) + np.maximum.reduceat(v, vo[:-1])) / 40
        pos.append(o + cc + [rx * REGION, ry * REGION])
    pos = np.concatenate(pos); dd, _ = cKDTree(pos).query(c)
    V["batiments"] = dict(livres=nb, empreintes_officielles=len(f), livres_pct=round(100 * nb / len(f), 2), ecart_position_p50_m=round(float(np.median(dd)), 3), p99_m=round(float(np.percentile(dd, 99)), 2))
    com = gpd.read_file(RAW / "communes.geojson").to_crs(EPSG); tr = shapely.STRtree(com.geometry.values); pb = np.unique(tr.query(shapely.points(pos), predicate="within")[1]); mid = (p[:, :2] + q[:, :2]) / 2; pr = np.unique(tr.query(shapely.points(mid[::5]), predicate="within")[1])
    V["communes"] = dict(total=len(com), avec_batiments=len(pb), avec_routes=len(pr)); V["vegetation"] = dict(cellules_arborees_km2=round(float((np.load(WORK / "veg8.npy") > 0).sum()) * 64e-6))
    tot = sum(x.stat().st_size for x in OUT.rglob("*") if x.is_file()); V["poids"] = dict(total_mo=round(tot / 1e6, 1), region_mediane_mo=round(float(np.median(sizes)) / 1e6, 2), region_max_mo=round(max(sizes) / 1e6, 2), fichiers=sum(1 for x in OUT.rglob("*") if x.is_file()))
    (ROOT / "docs" / "validation.json").write_text(json.dumps(V, ensure_ascii=False, indent=1)); print(json.dumps(V, ensure_ascii=False, indent=1))
    bad = [k for k, c_ in {"territoire": V["territoire"]["couverte_pct"] < 99.99, "arêtes": V["routes"]["livrees_pct"] < 100, "gabarits": V["routes"]["gabarit_min_m"] < 4.2, "bâtiments": V["batiments"]["livres_pct"] < 99.5, "communes": len(pb) < len(com)}.items() if c_]
    if bad: raise SystemExit("contrôles en échec : " + ", ".join(bad))


if __name__ == "__main__":
    main()
