"""Étapes 5-6 : réseau routier national praticable.

1. Extraction OSM de toutes les voies carrossables, découpage en graphe aux carrefours.
2. Géométrie : congés dans les virages, densification à 8 m.
3. Altitude : un seul système aux moindres carrés pour tout le pays. Les carrefours sont des
   inconnues partagées, donc aucune marche n'est possible. Le MNT porte les chaussées au sol ;
   sur les ponts et tunnels il est ignoré au profit des altitudes 3D officielles (Ponts et
   Chaussées) ou d'une interpolation entre culées ; les croisements dénivelés imposent un gabarit.
"""
import re, sys, warnings
import numpy as np, scipy.sparse as sp, shapely
from collections import defaultdict
from scipy.spatial import cKDTree
from common import *

warnings.simplefilter("ignore")
CLASSES = ["motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
           "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
           "service", "track", "road", "busway", "raceway"]
CID = {c: i for i, c in enumerate(CLASSES)}
PAVED_LEN = {"motorway": 25, "trunk": 25, "motorway_link": 16, "trunk_link": 16, "primary": 14, "secondary": 13}
BRIDGE, TUNNEL, ONEWAY, ROUNDABOUT, LIT, UNPAVED, RESTRICTED, URBAN, LINK = 1, 2, 4, 8, 16, 32, 64, 128, 256
UNPAVED_S = {"unpaved", "gravel", "fine_gravel", "compacted", "dirt", "ground", "grass", "earth", "mud", "sand", "pebblestone", "woodchips", "rock"}


def num(v, d=None):
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", v or "")
    return float(m.group(1).replace(",", ".")) if m else d


def width_of(t, h, lanes, oneway):
    w = num(t.get("width"))
    svc = t.get("service", "")
    if h in ("motorway", "trunk"):
        base = lanes * 3.6 + (3.4 if h == "motorway" else 1.6)
    elif h in ("motorway_link", "trunk_link"):
        base = lanes * 3.7 + 1.8
    elif h in ("primary", "secondary", "tertiary"):
        per = {"primary": 3.5, "secondary": 3.2, "tertiary": 3.0}[h]
        base = max(lanes * per, 4.2 if oneway else 5.6)
    elif h.endswith("_link"):
        base = max(lanes * 3.5, 4.5)
    elif h == "unclassified":
        base = 4.0 if oneway else 5.0
    elif h in ("residential", "road", "busway"):
        base = 4.0 if oneway else 5.6
    elif h == "living_street":
        base = 5.0
    elif h == "service":
        base = {"driveway": 3.0, "parking_aisle": 5.4, "alley": 3.4}.get(svc, 4.0)
    elif h == "raceway":
        base = 8
    else:
        base = 3.0
    if w and h not in ("motorway", "trunk") and 2.0 <= w <= 30:
        return max(w, 2.6)
    return base


def load_osm():
    import osmium
    ways, feats = [], []
    fp = osmium.FileProcessor(str(RAW / "osm.pbf"), osmium.osm.NODE | osmium.osm.WAY).with_locations()
    for o in fp:
        t = o.tags
        if o.is_node():
            h = t.get("highway")
            if h in ("traffic_signals", "stop", "give_way", "street_lamp", "speed_camera", "bus_stop") or t.get("traffic_sign") or t.get("barrier") in ("toll_booth",):
                feats.append((h or "sign", o.id, o.location.lon, o.location.lat, t.get("traffic_sign", ""), t.get("direction", t.get("traffic_signals:direction", ""))))
            continue
        h = t.get("highway")
        if h not in CID or t.get("area") == "yes":
            continue
        ids, ll = [], []
        for n in o.nodes:
            if n.location.valid() and (not ids or ids[-1] != n.ref):
                ids.append(n.ref); ll.append((n.location.lon, n.location.lat))
        if len(ids) < 2:
            continue
        br = t.get("bridge", "no") not in ("no",) or (t.get("man_made") == "bridge")
        tu = t.get("tunnel", "no") in ("yes", "covered", "avalanche_protector") and not br
        ow = t.get("oneway")
        rnd = t.get("junction") in ("roundabout", "circular")
        oneway = ow in ("yes", "1", "true") or rnd or (h in ("motorway", "motorway_link") and ow != "no")
        if ow == "-1":
            ids.reverse(); ll.reverse(); oneway = True
        lanes = int(num(t.get("lanes"), {"motorway": 2, "trunk": 2 if oneway else 2}.get(h, 1 if oneway or h in ("track",) else 2)))
        fl = BRIDGE * br | TUNNEL * tu | ONEWAY * oneway | ROUNDABOUT * rnd | LIT * (t.get("lit") in ("yes", "24/7", "automatic"))
        s = t.get("surface", "")
        fl |= UNPAVED * (s in UNPAVED_S or (h == "track" and s == "" and t.get("tracktype") != "grade1"))
        acc = t.get("motor_vehicle", t.get("vehicle", t.get("access", "yes")))
        fl |= RESTRICTED * (acc in ("no", "private", "forestry", "agricultural"))
        ms = t.get("maxspeed", "")
        ms = int(num(ms, 0)) if ms[:1].isdigit() else {"LU:urban": 50, "LU:rural": 90, "LU:motorway": 130, "none": 130, "walk": 10}.get(ms, 0)
        layer = int(num((t.get("layer") or "0").lstrip("-"), 0)) * (-1 if (t.get("layer") or "").startswith("-") else 1)
        if layer == 0:
            layer = 1 if br else -1 if tu else 0
        lanes = max(1, min(8, lanes))
        ways.append((ids, ll, CID[h], lanes, width_of(t, h, lanes, oneway), ms, fl, layer, t.get("name", ""), t.get("ref", "") or t.get("int_ref", ""), o.id))
    return ways, feats


def fillet(p, maxdev=0.6):
    """Remplace les sommets anguleux par une courbe tangente, écart au tracé borné."""
    if len(p) < 3:
        return p
    out = [p[0]]
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1], p[i], p[i + 1]
        u, v = a - b, c - b
        lu, lv = np.hypot(*u), np.hypot(*v)
        if lu < 1 or lv < 1:
            out.append(b); continue
        u, v = u / lu, v / lv
        cos = -(u @ v)
        ang = np.arccos(np.clip(cos, -1, 1))
        if ang < 0.05 or ang > 1.75:
            out.append(b); continue
        t = min(0.45 * lu, 0.45 * lv, 2 * maxdev / max(np.sin(ang / 2), 1e-3), 40)
        n = max(2, int(np.ceil(ang / 0.09)), )
        n = min(n, 10)
        P, Q = b + u * t, b + v * t
        s = np.linspace(0, 1, n + 1)[:, None]
        out.extend((1 - s) ** 2 * P + 2 * s * (1 - s) * b + s ** 2 * Q)
    out.append(p[-1])
    q = np.array(out)
    keep = np.r_[True, np.hypot(*np.diff(q, axis=0).T) > 0.05]
    keep[-1] = True
    q = q[keep]
    return q


def densify(p, step=10.0):
    p = np.array(shapely.simplify(shapely.linestrings(p), 0.05).coords)
    d = np.hypot(*np.diff(p, axis=0).T)
    n = np.maximum(1, np.ceil(d / step)).astype(int)
    out = [p[:1]]
    for i, k in enumerate(n):
        s = (np.arange(1, k + 1) / k)[:, None]
        out.append(p[i] + (p[i + 1] - p[i]) * s)
    return np.concatenate(out)


def sample_dtm(xy):
    z = np.full(len(xy), np.nan)
    rk = np.floor(xy / REGION).astype(int)
    key = rk[:, 0] * 1000 + rk[:, 1]
    order = np.argsort(key, kind="stable")
    ks, st = np.unique(key[order], return_index=True)
    st = np.r_[st, len(order)]
    for k, a, b in zip(ks, st[:-1], st[1:]):
        rx, ry = divmod(k, 1000)
        f = WORK / "dtm2" / f"{rx}_{ry}.npy"
        if not f.exists():
            continue
        g = np.load(f)
        idx = order[a:b]
        fx = (xy[idx, 0] - rx * REGION + 128) / 2
        fy = (xy[idx, 1] - ry * REGION + 128) / 2
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        u, v = fx - i, fy - j
        c = np.stack([g[j, i], g[j, i + 1], g[j + 1, i], g[j + 1, i + 1]])
        w = np.stack([(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v])
        ok = ~np.isnan(c)
        sw = (w * ok).sum(0)
        z[idx] = np.where(sw > 0.2, (np.where(ok, c, 0) * w).sum(0) / np.maximum(sw, 1e-9), np.nan)
    return z


def cg(A, b, x, tol=1e-7, it=4000):
    """Résolution SPD : factorisation directe PARDISO, sinon gradient conjugué."""
    try:
        import pypardiso
        A = A.tocsr(); A.sort_indices()
        return pypardiso.PyPardisoSolver(mtype=11).solve(A, b), 0
    except ImportError:
        pass
    from scipy.sparse.linalg import cg as _cg, LinearOperator
    d = 1 / A.diagonal()
    M = LinearOperator(A.shape, lambda v: d * v)
    x, info = _cg(A, b, x0=x, rtol=tol, maxiter=it, M=M)
    return x, info


def main():
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, EPSG, always_xy=True)
    ways, feats = load_osm()
    log("voies OSM carrossables", len(ways))
    cnt = defaultdict(int)
    for w in ways:
        ids = w[0]
        for n in ids:
            cnt[n] += 1
        cnt[ids[0]] += 1; cnt[ids[-1]] += 1
    allll = np.array([c for w in ways for c in w[1]])
    X, Y = tr.transform(allll[:, 0], allll[:, 1])
    XY = np.c_[X, Y]
    # --- découpage aux carrefours
    node_id, nodes_xy = {}, []
    E, k = [], 0
    for ids, ll, *at in ways:
        p = XY[k:k + len(ids)]; k += len(ids)
        a = 0
        for i in range(1, len(ids)):
            if i == len(ids) - 1 or cnt[ids[i]] > 1:
                if ids[a] == ids[i] and i - a < 3:
                    continue
                E.append((ids[a], ids[i], p[a:i + 1], at)); a = i
    log("arêtes", len(E))
    # --- sommets : les carrefours sont partagés, l'intérieur est propre à l'arête
    pts, off, eu, ev, inner = [], [0], [], [], []
    vid, vxy = {}, []
    chains = []
    nv = 0
    blocks = []
    for (na, nb, p, at) in E:
        dev = 0.9 if at[0] <= CID["primary"] else 0.5
        q = densify(fillet(p, dev))
        for n, c in ((na, q[0]), (nb, q[-1])):
            if n not in vid:
                vid[n] = len(vxy); vxy.append(c)
        blocks.append(q[1:-1])
    N0 = len(vxy)
    pos = N0
    for (na, nb, p, at), q in zip(E, blocks):
        chains.append(np.r_[vid[na], np.arange(pos, pos + len(q)), vid[nb]]); pos += len(q)
    V = np.concatenate([np.array(vxy)] + [b for b in blocks if len(b)])
    log("sommets", len(V), "dont carrefours", N0)
    cls = np.array([e[3][0] for e in E]); fl = np.array([e[3][4] for e in E]); hw = np.array([e[3][2] for e in E]) / 2
    # --- MNT : médiane de 5 échantillons en travers
    tang = np.zeros((len(V), 2)); half = np.zeros(len(V))
    for i, c in enumerate(chains):
        t = V[c[2:]] - V[c[:-2]] if len(c) > 2 else np.zeros((0, 2))
        tang[c[1:-1]] = t
        tang[c[0]] = V[c[1]] - V[c[0]]; tang[c[-1]] = V[c[-1]] - V[c[-2]]
        half[c] = np.maximum(half[c], hw[i])
    L = np.maximum(np.hypot(*tang.T), 1e-6); nrm = np.c_[-tang[:, 1], tang[:, 0]] / L[:, None]
    S = np.stack([sample_dtm(V + nrm * (half * f)[:, None]) for f in (-0.5, -0.25, 0, 0.25, 0.5)])
    dtm = np.nanmedian(S, 0)
    log("sommets sans MNT (hors territoire)", int(np.isnan(dtm).sum()))
    # coupe le réseau à la frontière : une arête doit rester entièrement couverte par le MNT
    ok = [not np.isnan(dtm[c]).any() for c in chains]
    cut = []
    keepE = []
    for i, good in enumerate(ok):
        if good:
            keepE.append(i); continue
        c = chains[i]; g = ~np.isnan(dtm[c])
        # conserve les morceaux couverts d'au moins 3 sommets
        s = None
        for j in range(len(c) + 1):
            if j < len(c) and g[j]:
                s = j if s is None else s
            elif s is not None:
                if j - s >= 3:
                    cut.append((i, c[s:j]))
                s = None
    idx = keepE + [i for i, _ in cut]
    chains = [chains[i] for i in keepE] + [c for _, c in cut]
    E = [E[i] for i in idx]; cls, fl, hw = cls[idx], fl[idx], hw[idx]
    log("arêtes entières", len(keepE), "tronquées à la frontière", len(cut))
    used = np.zeros(len(V), bool)
    for c in chains:
        used[c] = True
    remap = np.cumsum(used) - 1
    V, dtm = V[used], dtm[used]
    chains = [remap[c] for c in chains]
    n = len(V)
    # --- catégories de sommets
    ground = np.zeros(n, bool); struct_ = np.zeros(n, bool)
    for i, c in enumerate(chains):
        if fl[i] & (BRIDGE | TUNNEL):
            struct_[c[1:-1]] = True
        else:
            ground[c] = True
    # nœud interne à un ouvrage (aucune chaussée au sol incidente)
    endstruct = ~ground
    free = struct_ | endstruct
    log("sommets d'ouvrages", int(free.sum()))
    # --- altitude officielle PCH sur les ouvrages des routes d'État
    import pyogrio
    pch = pyogrio.read_dataframe(RAW / "pch.gpkg", layer="RoadNetwork_arcs")
    P = []
    for g in pch.geometry.values:
        for ls in g.geoms:
            c = np.array(ls.coords)[:, :3]
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
            if d[-1] < 0.1:
                continue
            s = np.arange(0, d[-1], 4.0)
            q = np.c_[np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1]), np.interp(s, d, c[:, 2])]
            dr = np.gradient(q[:, :2], axis=0) if len(q) > 1 else np.zeros((1, 2)) + np.diff(c[:, :2], axis=0)[0]
            P.append(np.c_[q, dr / np.maximum(np.hypot(*dr.T), 1e-6)[:, None]])
    P = np.concatenate(P)
    tree = cKDTree(P[:, :2])
    major = np.zeros(n, bool); T = np.zeros((n, 2))
    for i, c in enumerate(chains):
        if cls[i] <= CID["tertiary_link"]:
            major[c] = True
        d = V[c[1:]] - V[c[:-1]]
        T[c[:-1]] = d; T[c[-1]] = d[-1]
    T /= np.maximum(np.hypot(*T.T), 1e-6)[:, None]
    # seuls les sommets majeurs proches (5 m) et parallèles sont rapprochés
    mi = np.flatnonzero(major)
    dist, j = tree.query(V[mi], k=6, distance_upper_bound=5.0)
    zp = np.full(n, np.nan)
    par = np.zeros(dist.shape, bool); fin = np.isfinite(dist)
    par[fin] = np.abs((T[np.repeat(mi, 6).reshape(-1, 6)[fin]] * P[j[fin], 3:5]).sum(1)) > 0.94
    first = np.where(par.any(1), par.argmax(1), -1)
    s = first >= 0
    zp[mi[s]] = P[j[s, first[s]], 2]
    gd = (zp - dtm)[~free & ~np.isnan(zp)]
    bias = np.median(gd)
    log("PCH vs MNT au sol : n", len(gd), "biais médian %.3f m, |écart| p50 %.2f p95 %.2f" % (bias, np.median(np.abs(gd - bias)), np.percentile(np.abs(gd - bias), 95)))
    zp -= bias
    # --- cible sur ouvrages : interpolation harmonique entre culées
    A_i, A_j, A_w = [], [], []
    for i, c in enumerate(chains):
        d = np.hypot(*(V[c[1:]] - V[c[:-1]]).T)
        A_i.append(c[:-1]); A_j.append(c[1:]); A_w.append(1 / np.maximum(d, 0.2))
    ai, aj, aw = map(np.concatenate, (A_i, A_j, A_w))
    W = sp.coo_matrix((np.r_[aw, aw], (np.r_[ai, aj], np.r_[aj, ai])), shape=(n, n)).tocsr()
    Lp = sp.diags(np.asarray(W.sum(1)).ravel()) - W
    F = np.flatnonzero(free); G = np.flatnonzero(~free)
    Af = Lp[F][:, F] + sp.diags(np.full(len(F), 1e-7)); bf = -Lp[F][:, G] @ dtm[G] + 1e-7 * dtm[F]
    zf, _ = cg(Af.tocsr(), bf, dtm[F].copy(), 1e-10, 20000)
    tgt = dtm.copy(); tgt[F] = zf
    # parkings et voies de service souterrains : profondeur par niveau, rampe bornée depuis l'entrée
    from scipy.sparse.csgraph import dijkstra
    D = sp.coo_matrix((np.r_[1 / aw, 1 / aw], (np.r_[ai, aj], np.r_[aj, ai])), shape=(n, n)).tocsr()
    dist = dijkstra(D, indices=np.flatnonzero(~free & (np.asarray((W[:, F]).sum(1)).ravel() > 0)), min_only=True, limit=400)
    ug = np.zeros(n)
    for i, c in enumerate(chains):
        if fl[i] & TUNNEL and cls[i] in (CID["service"], CID["track"]):
            ug[c] = np.maximum(ug[c], max(1, -E[i][3][5]))
    s_ = free & (ug > 0)
    depth = np.minimum(3.2 * ug + 1.4, 0.13 * np.where(np.isfinite(dist), dist, 400))
    tgt[s_] = np.minimum(tgt[s_], dtm[s_] - depth[s_])
    use = free & ~np.isnan(zp) & (np.abs(zp - tgt) < 14)
    # --- termes de courbure (le long des arêtes et à travers les carrefours)
    lam_len = np.array([PAVED_LEN.get(CLASSES[k], 11 if k < CID["residential"] else 9 if k < CID["track"] else 7) for k in cls], float)
    a3, b3, c3, l3 = [], [], [], []
    inc = defaultdict(list)
    for i, c in enumerate(chains):
        if len(c) > 2:
            a3.append(c[:-2]); b3.append(c[1:-1]); c3.append(c[2:]); l3.append(np.full(len(c) - 2, lam_len[i]))
        inc[c[0]].append((c[1], i)); inc[c[-1]].append((c[-2], i))
    ja, jb, jc, jl = [], [], [], []
    for v, lst in inc.items():
        if len(lst) < 2:
            continue
        dirs = V[[q for q, _ in lst]] - V[v]
        dirs /= np.maximum(np.hypot(*dirs.T), 1e-6)[:, None]
        cosm = dirs @ dirs.T
        done = set()
        pairs = sorted(((cosm[x, y], x, y) for x in range(len(lst)) for y in range(x)), key=lambda t: t[0])
        for co, x, y in pairs:
            if co > -0.7 or x in done or y in done:
                continue
            done |= {x, y}
            ja.append(lst[x][0]); jb.append(v); jc.append(lst[y][0]); jl.append(min(lam_len[lst[x][1]], lam_len[lst[y][1]]))
    a3 = np.concatenate(a3 + [np.array(ja, int)]); b3 = np.concatenate(b3 + [np.array(jb, int)]); c3 = np.concatenate(c3 + [np.array(jc, int)]); l3 = np.concatenate(l3 + [np.array(jl, float)])
    d1 = np.maximum(np.hypot(*(V[b3] - V[a3]).T), 1.0); d2 = np.maximum(np.hypot(*(V[c3] - V[b3]).T), 1.0)
    h = (d1 + d2) / 2
    wc = l3 ** 2 / np.sqrt(h * 8)           # longueur de lissage l3 indépendante du pas
    m = len(a3); r = np.arange(m)
    C = sp.coo_matrix((np.r_[wc / d1, -wc * (1 / d1 + 1 / d2), wc / d2], (np.r_[r, r, r], np.r_[a3, b3, c3])), shape=(m, n)).tocsr()
    cell = np.asarray(W.astype(bool).sum(1)).ravel()
    dv = np.zeros(n)                          # longueur portée par chaque sommet
    np.add.at(dv, ai, 0.5 / aw); np.add.at(dv, aj, 0.5 / aw)
    w0 = np.where(free, 0.01, 1.0) * np.clip(dv / 8, 0.15, 2)
    w0 = np.where(s_, 0.15 * np.clip(dv / 8, 0.15, 2), w0)
    w0 = np.where(use, 0.5 * np.clip(dv / 8, 0.15, 2), w0)
    t0 = np.where(use, zp, tgt)
    # ouvrage ou mur de soutènement non décrit dans OSM : le relevé officiel 3D prime sur le LiDAR
    hid = ~free & ~np.isnan(zp) & (np.abs(zp - dtm) > 0.8) & (np.abs(zp - dtm) < 25)
    t0 = np.where(hid, zp, t0); w0 = np.where(hid, 0.6 * w0, w0)
    log("sommets corrigés par l'altitude officielle", int(hid.sum()))
    CtC = (C.T @ C)
    # --- croisements dénivelés : gabarit minimal
    segs = shapely.linestrings(np.stack([V[ai], V[aj]], 1))
    lay = np.concatenate([np.full(len(c) - 1, E[i][3][5]) for i, c in enumerate(chains)])
    ecl = np.concatenate([np.full(len(c) - 1, cls[i]) for i, c in enumerate(chains)])
    st = shapely.STRtree(segs)
    up = np.flatnonzero(lay != 0)
    q, t = st.query(segs[up], predicate="crosses")
    q = up[q]
    good = (lay[q] > lay[t]) & (ai[q] != ai[t]) & (ai[q] != aj[t]) & (aj[q] != ai[t]) & (aj[q] != aj[t])
    also = (lay[t] > lay[q]) & (lay[t] == 0) & (ai[q] != ai[t]) & (ai[q] != aj[t]) & (aj[q] != ai[t]) & (aj[q] != aj[t])
    U = np.r_[q[good], t[also]]; D = np.r_[t[good], q[also]]
    uq = np.unique(np.c_[U, D], axis=0); U, D = uq.T
    log("croisements dénivelés", len(U))
    p0, p1, q0, q1 = V[ai[U]], V[aj[U]], V[ai[D]], V[aj[D]]
    r_, s_ = p1 - p0, q1 - q0
    den = r_[:, 0] * s_[:, 1] - r_[:, 1] * s_[:, 0]
    tu_ = ((q0 - p0)[:, 0] * s_[:, 1] - (q0 - p0)[:, 1] * s_[:, 0]) / den
    td_ = ((q0 - p0)[:, 0] * r_[:, 1] - (q0 - p0)[:, 1] * r_[:, 0]) / den
    clear = np.where((ecl[U] >= CID["track"]) | (ecl[D] >= CID["service"]), 4.4, 5.2)
    K = len(U); r = np.arange(K)
    X_ = sp.coo_matrix((np.r_[1 - tu_, tu_, -(1 - td_), -td_], (np.r_[r, r, r, r], np.r_[ai[U], aj[U], ai[D], aj[D]])), shape=(K, n)).tocsr()
    z = t0.copy(); act = np.zeros(K, bool)
    for it in range(7):
        wk = sp.diags(np.where(act, 40.0, 0.0))
        # un ouvrage contraint suit la contrainte plutôt que sa cible
        A = (sp.diags(w0) + CtC + X_.T @ wk @ X_).tocsr()
        b = w0 * t0 + X_.T @ (wk @ (clear + 0.15))
        z, info = cg(A, b, z, 1e-8, 6000)
        gap = X_ @ z
        bad = gap < clear - 0.05
        log(f"itération {it}: cg={info}, gabarits insuffisants {int(bad.sum())}/{K}, min {gap.min() if K else 0:.2f} m")
        new = act | (gap < clear)
        if (new == act).all():
            # renforce les contraintes encore violées en libérant le voisinage
            if not bad.any():
                break
            touch = np.unique(np.r_[ai[U[bad]], aj[U[bad]], ai[D[bad]], aj[D[bad]]])
            w0[touch] *= 0.2
            for _ in range(3):
                nb = np.unique(W[touch].indices); touch = nb; w0[nb] *= 0.6
        act = new
    # --- indicateurs
    grade = np.abs(z[aj] - z[ai]) * aw
    dev = np.abs(z - dtm)[~free]
    log("écart route/MNT au sol p50 %.2f p95 %.2f p99 %.2f max %.1f m" % (*np.percentile(dev, [50, 95, 99]), dev.max()))
    log("pente p50 %.3f p99 %.3f max %.2f" % (*np.percentile(grade, [50, 99]), grade.max()))
    # --- agglomération : densité de bâtiments
    if not (WORK / "bld_centroids.npy").exists():
        g = pyogrio.read_dataframe(RAW / "foot" / "ACT2023v2_Buildings3d_Footprints.gpkg", columns=["area"])
        c = shapely.centroid(g.geometry.values[g["area"].values > 30])
        np.save(WORK / "bld_centroids.npy", np.c_[shapely.get_x(c), shapely.get_y(c)])
    fp = np.load(WORK / "bld_centroids.npy")
    if fp is not None:
        kt = cKDTree(fp)
        mid = np.array([V[c[len(c) // 2]] for c in chains])
        nb = kt.query_ball_point(mid, 70, return_length=True)
        urb = (nb >= 8) & (cls != CID["motorway"]) & (cls != CID["motorway_link"]) & (cls != CID["track"])
        fl = fl | URBAN * urb
    ms = np.array([e[3][3] for e in E])
    dflt = {"motorway": 130, "trunk": 90, "motorway_link": 70, "trunk_link": 70, "living_street": 20, "service": 30, "track": 40}
    d_ = np.array([dflt.get(CLASSES[k], 90) for k in cls])
    d_ = np.where((fl & URBAN) > 0, np.minimum(d_, 50), d_)
    ms_src = ms > 0
    ms = np.where(ms_src, ms, d_)
    offs = np.r_[0, np.cumsum([len(c) for c in chains])]
    ix = np.concatenate(chains)
    names = sorted({e[3][6] for e in E}); refs = sorted({e[3][7] for e in E})
    ni = {s: i for i, s in enumerate(names)}; ri = {s: i for i, s in enumerate(refs)}
    np.savez_compressed(WORK / "roads.npz", xyz=np.c_[V, z], dtm=dtm, free=free, off=offs, ix=ix, cls=cls, flags=fl,
                        width=hw * 2, lanes=np.array([e[3][1] for e in E]), speed=ms, speed_src=ms_src, layer=np.array([e[3][5] for e in E]),
                        name=np.array([ni[e[3][6]] for e in E]), ref=np.array([ri[e[3][7]] for e in E]), way=np.array([e[3][8] for e in E]),
                        cross=np.c_[U, D], gap=X_ @ z, clear=clear)
    (WORK / "roads_strings.json").write_text(json.dumps(dict(names=names, refs=refs), ensure_ascii=False))
    f = np.array([(a[2], a[3]) for a in feats]); fx, fy = tr.transform(f[:, 0], f[:, 1])
    (WORK / "road_points.json").write_text(json.dumps([(a[0], round(x, 2), round(y, 2), a[4], a[5]) for a, x, y in zip(feats, fx, fy)]))
    tot = np.add.reduceat(1 / aw, np.r_[0, np.cumsum([len(c) - 1 for c in chains])[:-1]])
    for k in range(len(CLASSES)):
        if (cls == k).any():
            print(f"   {CLASSES[k]:15s} {tot[cls == k].sum()/1000:8.1f} km  {(cls == k).sum()} arêtes")
    log("total %.0f km" % (tot.sum() / 1000))


if __name__ == "__main__":
    main()
