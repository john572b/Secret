"""Étapes 10-14, 16 : découpage, compression, index nationaux, manifeste versionné.

Une région (4096 m) = un fichier « LXR1 » : entête JSON, bloc vectoriel gzip, 64 textures WebP.
Les noms portent l'empreinte du contenu : cache HTTP immuable, publication directe sur R2.
Les collisions sont calculées par le client depuis ces mêmes données (aucune donnée en double).
"""
import csv, gzip, hashlib, io, sys, warnings
import numpy as np, shapely, numba
from PIL import Image, ImageFilter
from concurrent.futures import ProcessPoolExecutor
from common import *

warnings.simplefilter("ignore")
G = {}


def zz(a):
    a = np.asarray(a, np.int64)
    return ((a << 1) ^ (a >> 63)).astype(np.uint32)


def planes(a, n=2):
    a = np.asarray(a, np.uint32)
    assert a.size == 0 or int(a.max()) < 1 << (8 * n), int(a.max())
    return np.concatenate([((a >> (8 * k)) & 255).astype(np.uint8) for k in range(n)])


def grid_residual(q):
    p = np.zeros_like(q)
    p[0, 1:] = q[0, :-1]; p[1:, 0] = q[:-1, 0]
    p[1:, 1:] = q[1:, :-1] + q[:-1, 1:] - q[:-1, :-1]
    return zz(q - p).ravel()


@numba.njit(cache=True)
def rdp(p, txy, tz, maxlen):
    n = len(p); keep = np.zeros(n, np.bool_); keep[0] = keep[n - 1] = True
    st = [(0, n - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        dx, dy, dz = p[b, 0] - p[a, 0], p[b, 1] - p[a, 1], p[b, 2] - p[a, 2]
        L2 = dx * dx + dy * dy; best, bi = 0.0, -1
        for i in range(a + 1, b):
            t = ((p[i, 0] - p[a, 0]) * dx + (p[i, 1] - p[a, 1]) * dy) / L2 if L2 > 1e-9 else 0.0
            t = min(1.0, max(0.0, t))
            e = np.sqrt((p[i, 0] - p[a, 0] - t * dx) ** 2 + (p[i, 1] - p[a, 1] - t * dy) ** 2) / txy
            v = abs(p[i, 2] - p[a, 2] - t * dz) / tz
            e = max(e, v)
            if e > best: best, bi = e, i
        if best > 1 or L2 > maxlen * maxlen:
            if bi < 0 or best <= 1: bi = (a + b) // 2
            keep[bi] = True; st.append((a, bi)); st.append((bi, b))
    return keep


class Block:
    def __init__(self):
        self.idx, self.buf, self.n = {}, [], 0

    def add(self, name, arr):
        b = np.ascontiguousarray(arr).tobytes()
        self.idx[name] = [self.n, len(b)]; self.buf.append(b); self.n += len(b)

    def done(self):
        return gzip.compress(b"".join(self.buf), 9, mtime=0)


def write(name, data, ext):
    h = hashlib.sha256(data).hexdigest()[:10]
    d = OUT / name; d.parent.mkdir(parents=True, exist_ok=True)
    fn = f"{name}.{h}.{ext}"
    if not (OUT / fn).exists():
        with atomic(OUT / fn) as t:
            t.write_bytes(data)
    return [fn, len(data)]


def init():
    d = np.load(WORK / "roads.npz")
    G.update({k: d[k] for k in ("xyz", "off", "ix", "cls", "flags", "width", "lanes", "speed", "layer", "name", "ref")})
    G["str"] = json.loads((WORK / "roads_strings.json").read_text())
    x = G["xyz"]; o = G["off"]
    p = x[G["ix"]]
    G["bb"] = np.c_[np.minimum.reduceat(p[:, 0], o[:-1]), np.minimum.reduceat(p[:, 1], o[:-1]), np.maximum.reduceat(p[:, 0], o[:-1]), np.maximum.reduceat(p[:, 1], o[:-1])]
    r = np.load(WORK / "rail.npz"); G["rail"] = {k: r[k] for k in r.files}
    p = G["rail"]["xyz"][G["rail"]["ix"]]; o = G["rail"]["off"]
    G["rbb"] = np.c_[np.minimum.reduceat(p[:, 0], o[:-1]), np.minimum.reduceat(p[:, 1], o[:-1]), np.maximum.reduceat(p[:, 0], o[:-1]), np.maximum.reduceat(p[:, 1], o[:-1])]
    G["pts"] = json.loads((WORK / "road_points.json").read_text())
    B, V, RL, RI = [], [], [], []
    for f in sorted((WORK / "bld").glob("*.npz")):
        z = np.load(f); B.append(z["B"]); V.append(z["V"]); RL.append(z["RL"]); RI.append(z["RI"])
    G["B"], G["V"], G["RL"], G["RI"] = map(np.concatenate, (B, V, RL, RI))
    for k, c in (("vo", 6), ("ro", 7), ("io", 8)):
        G[k] = np.r_[0, np.cumsum(G["B"][:, c].astype(int))]
    G["base"] = np.load(WORK / "base8.npy", mmap_mode="r"); G["veg"] = np.load(WORK / "veg8.npy", mmap_mode="r"); G["lc"] = np.load(WORK / "lc4.npy", mmap_mode="r")


def lines(bk, pre, chains, ox, oy, tol=(0.06, 0.04)):
    n, fx, dx = [], [], []
    for p in chains:
        q = p[rdp(p, tol[0], tol[1], 240.0)]
        c = np.round((q - [ox, oy, 0]) * [100, 100, 100]).astype(np.int64)
        n.append(len(c)); fx.append(c[0]); dx.append(np.diff(c, axis=0))
    fx = np.array(fx).reshape(-1, 3); dx = np.concatenate(dx).reshape(-1, 3) if dx else np.zeros((0, 3), int)
    bk.add(pre + "n", np.array(n, np.uint16)); bk.add(pre + "f", fx.astype(np.int32))
    for k, a in enumerate("xyz"):
        bk.add(pre + "d" + a, planes(zz(dx[:, k]), 2))
    return sum(n)


def region(r):
    rx, ry = r
    if not G: init()
    ox, oy = rx * REGION, ry * REGION
    j, i = (oy - Y0) // 8, (ox - X0) // 8
    bk, hd = Block(), dict(rx=rx, ry=ry)
    z = np.array(G["base"][j:j + 513, i:i + 513])
    z = np.where(np.isnan(z), np.nanmedian(z), z)
    bk.add("dtm", planes(grid_residual(np.round(z * 10).astype(np.int64))))
    bk.add("veg", G["veg"][j:j + 512, i:i + 512])
    l = np.array(G["lc"][j * 2:j * 2 + 1024, i * 2:i * 2 + 1024])
    bk.add("lc", (l[:, ::2] | (l[:, 1::2] << 4)).astype(np.uint8))
    # routes : toute arête touchant la région et sa marge d'influence
    b = G["bb"]; m = 26
    e = np.flatnonzero((b[:, 0] < ox + REGION + m) & (b[:, 2] > ox - m) & (b[:, 1] < oy + REGION + m) & (b[:, 3] > oy - m))
    ch = [G["xyz"][G["ix"][G["off"][k]:G["off"][k + 1]]] for k in e]
    ext = shapely.box(ox - m, oy - m, ox + REGION + m, oy + REGION + m)
    ls = np.array([shapely.linestrings(c[:, :2]) for c in ch], dtype=object)
    hit = shapely.intersects(ls, ext) if len(ls) else np.zeros(0, bool)
    e = e[hit]; ch = [c for c, h in zip(ch, hit) if h]
    hd["nr"] = len(e); hd["nrv"] = lines(bk, "r", ch, ox, oy)
    un, ni = np.unique(G["name"][e], return_inverse=True); ur, ri = np.unique(G["ref"][e], return_inverse=True)
    hd["names"] = [G["str"]["names"][k] for k in un]; hd["refs"] = [G["str"]["refs"][k] for k in ur]
    bk.add("rcls", G["cls"][e].astype(np.uint8)); bk.add("rflg", G["flags"][e].astype(np.uint16))
    bk.add("rwid", np.round(G["width"][e] * 5).clip(0, 255).astype(np.uint8)); bk.add("rlan", G["lanes"][e].astype(np.uint8))
    bk.add("rspd", G["speed"][e].clip(0, 255).astype(np.uint8)); bk.add("rlay", G["layer"][e].astype(np.int8))
    bk.add("rnam", ni.astype(np.uint16)); bk.add("rref", ri.astype(np.uint16)); bk.add("rgid", e.astype(np.uint32))
    bk.add("rna", G["ix"][G["off"][e]].astype(np.uint32)); bk.add("rnb", G["ix"][G["off"][e + 1] - 1].astype(np.uint32))
    # rail
    b = G["rbb"]; R = G["rail"]
    t = np.flatnonzero((b[:, 0] < ox + REGION) & (b[:, 2] > ox) & (b[:, 1] < oy + REGION) & (b[:, 3] > oy))
    lines(bk, "t", [R["xyz"][R["ix"][R["off"][k]:R["off"][k + 1]]] for k in t], ox, oy)
    bk.add("tflg", R["flags"][t].astype(np.uint8)); hd["nt"] = len(t)
    # bâtiments, triés par tuile
    B = G["B"]
    s = np.flatnonzero((np.floor(B[:, 4] / REGION) == rx) & (np.floor(B[:, 5] / REGION) == ry))
    tl = (np.floor((B[s, 5] - oy) / TILE) * TPR + np.floor((B[s, 4] - ox) / TILE)).astype(int)
    s = s[np.argsort(tl, kind="stable")]; tl = np.sort(tl)
    hd["nb"] = len(s)
    bk.add("btile", np.searchsorted(tl, np.arange(TPR * TPR + 1)).astype(np.uint32))
    # l'origine peut déborder légèrement de la région : décalage de 256 m
    bk.add("bo", np.c_[B[s, 0] - ox + 256, B[s, 1] - oy + 256].T.clip(0, 65535).astype(np.uint16))
    bk.add("bz", np.round(B[s, 2] * 20).astype(np.uint16)); bk.add("bn", B[s, 6].astype(np.uint16)); bk.add("br", B[s, 7].astype(np.uint16))
    dv, rl, hw = [], [], []
    for k in s:
        v = G["V"][G["vo"][k]:G["vo"][k + 1]].astype(int)
        dv.append(np.diff(v, axis=0, prepend=np.zeros((1, 3), int)))
        rl.append(G["RL"][G["ro"][k]:G["ro"][k + 1]])
        ii = G["RI"][G["io"][k]:G["io"][k + 1]].astype(int)
        mx = np.r_[-1, np.maximum.accumulate(ii)[:-1]]
        hw.append(mx + 1 - ii)
    dv = np.concatenate(dv) if dv else np.zeros((0, 3), int)
    for k, a in enumerate("xyz"):
        bk.add("bv" + a, planes(zz(dv[:, k])))
    bk.add("brl", planes(zz(np.concatenate(rl).astype(int)) if rl else np.zeros(0, int)))
    bk.add("bri", planes(zz(np.concatenate(hw)) if hw else np.zeros(0, int)))
    hd["pts"] = [[a[0], round(a[1] - ox, 1), round(a[2] - oy, 1), a[3], a[4]] for a in G["pts"] if ox <= a[1] < ox + REGION and oy <= a[2] < oy + REGION]
    gz = bk.done()
    im = Image.open(WORK / "ortho" / f"{rx}_{ry}.jpg")
    tex, tb = [], []
    at = 0
    a = np.asarray(im).copy()
    # hors des prises de vue (blanc ou noir) : prairie neutre au lieu d'un aplat
    sm = a.min(-1); void = ((sm >= 249) | (a.max(-1) <= 6))
    if void.any():
        from scipy.ndimage import binary_opening, binary_dilation
        void = binary_dilation(binary_opening(void, iterations=3), iterations=5)
        rng = np.random.default_rng(rx * 100 + ry)
        n = np.asarray(Image.fromarray((rng.random((52, 52)) * 255).astype(np.uint8)).resize((2048, 2048), Image.BICUBIC)).astype(np.float32)[..., None] / 255 - 0.5
        g = np.clip(np.array([104, 118, 76]) * (1 + 0.45 * n) + rng.normal(0, 4, (2048, 2048, 1)), 0, 255).astype(np.uint8)
        a = np.where(void[..., None], g, a); im = Image.fromarray(a)
    for ty in range(TPR):
        for tx in range(TPR):
            c = im.crop((tx * 256, (TPR - 1 - ty) * 256, tx * 256 + 256, (TPR - ty) * 256))
            f = io.BytesIO(); c.save(f, "WEBP", quality=52, method=6)
            d = f.getvalue(); tex.append([at, len(d)]); tb.append(d); at += len(d)
    hd.update(v=1, gz=len(gz), arrays=bk.idx, tex=tex)
    h = json.dumps(hd, ensure_ascii=False, separators=(",", ":")).encode()
    h += b" " * (-(len(h) + 8) % 8)
    data = b"LXR1" + len(h).to_bytes(4, "little") + h + gz + b"".join(tb)
    return r, write(f"r/{rx}_{ry}", data, "bin"), dict(gz=len(gz), tex=at, head=len(h), nb=len(s), nr=len(e))


def national():
    out = {}
    # LUREF -> WGS 84 : polynôme de degré 3 ajusté sur PROJ, pour l'affichage GPS du client
    from pyproj import Transformer
    ge, gn = np.meshgrid(np.linspace(48000, 107000, 40), np.linspace(56000, 139000, 40))
    lo, la = Transformer.from_crs(EPSG, 4326, always_xy=True).transform(ge.ravel(), gn.ravel())
    x, y = (ge.ravel() - 77000) / 3e4, (gn.ravel() - 98000) / 4e4
    M = np.c_[x * 0 + 1, x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3]
    co = [np.linalg.lstsq(M, v, rcond=None)[0] for v in (la, lo)]
    err = max(np.abs(M @ co[0] - la).max() * 111200, np.abs(M @ co[1] - lo).max() * 71800)
    log("ajustement WGS 84 : erreur max %.3f m" % err); assert err < 1
    out["wgs"] = [c.tolist() for c in co]
    j = json.loads((WORK / "far.json").read_text()); far = np.load(WORK / "far.npy")
    out["far"] = write("far", gzip.compress(planes(grid_residual(np.round(far * 10).astype(np.int64))).tobytes(), 9, mtime=0), "bin")
    out["farGrid"] = j
    nat = Image.open(WORK / "ortho16.png"); a = np.asarray(nat).astype(np.float32)
    valid = (a.max(-1) > 6) & (a.min(-1) < 249)
    mean = a[valid].mean(0)
    pad = (X0 - j["x0"]) // 32
    small = nat.resize((nat.width // 2, nat.height // 2), Image.BOX)
    W, H = small.width + 2 * pad, small.height + 2 * pad
    rng = np.random.default_rng(1)
    noise = Image.fromarray((rng.random((H // 24 + 1, W // 24 + 1)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    n = (np.asarray(noise).astype(np.float32) / 255 - 0.5)[..., None]
    big = np.clip(mean * (1 + 0.35 * n) + n * [-8, 6, -10], 0, 255)
    s = np.asarray(small); v = np.asarray(Image.fromarray(valid).resize((small.width, small.height)).filter(ImageFilter.MinFilter(3)))
    big[pad:pad + small.height, pad:pad + small.width][v > 0] = s[v > 0]
    f = io.BytesIO(); Image.fromarray(big.astype(np.uint8)).save(f, "WEBP", quality=62, method=6)
    out["farTex"] = write("far", f.getvalue(), "webp")
    # graphe national (hors chemins ruraux) : itinéraires et carte
    if not G: init()
    e = np.flatnonzero((G["cls"] != 14) & (G["cls"] != 17))
    ch = [G["xyz"][G["ix"][G["off"][k]:G["off"][k + 1]]] for k in e]
    na, nb = G["ix"][G["off"][e]], G["ix"][G["off"][e + 1] - 1]
    un, inv = np.unique(np.r_[na, nb], return_inverse=True)
    bk = Block()
    L = np.array([np.hypot(*np.diff(c[:, :2], axis=0).T).sum() for c in ch])
    lines(bk, "g", [np.c_[c[:, :2] / 10, c[:, 2] * 0] for c in ch], X0 / 10, Y0 / 10, (0.12, 1.0))   # unité : 10 cm
    bk.add("a", inv[:len(e)].astype(np.uint32)); bk.add("b", inv[len(e):].astype(np.uint32)); bk.add("len", np.round(L * 10).astype(np.uint32))
    bk.add("cls", G["cls"][e].astype(np.uint8)); bk.add("flg", G["flags"][e].astype(np.uint16)); bk.add("spd", G["speed"][e].clip(0, 255).astype(np.uint8)); bk.add("gid", e.astype(np.uint32))
    uu, ui = np.unique(G["name"][e], return_inverse=True); ur, ri = np.unique(G["ref"][e], return_inverse=True)
    bk.add("nam", ui.astype(np.uint16)); bk.add("ref", ri.astype(np.uint16))
    bk.add("str", np.frombuffer(json.dumps(dict(names=[G["str"]["names"][k] for k in uu], refs=[G["str"]["refs"][k] for k in ur]), ensure_ascii=False).encode(), np.uint8))
    out["graph"] = write("graph", bk.done(), "bin"); out["graphIdx"] = bk.idx; out["graphN"] = [len(un), len(e)]
    # recherche
    import geopandas as gpd
    com = gpd.read_file(RAW / "communes.geojson").to_crs(EPSG)
    nc = [c for c in com.columns if c.upper() in ("COMMUNE", "NAME", "COMMUNE_NAME")][0]
    cg = com.geometry.simplify(40)
    outl = [dict(n=n, p=[np.round(np.array(q.exterior.coords)).astype(int).ravel().tolist() for q in (g.geoms if g.geom_type == "MultiPolygon" else [g]) if q.area > 1e5]) for n, g in zip(com[nc], cg)]
    pts = com.geometry.representative_point()
    places = json.loads((WORK / "places.json").read_text())
    seen = {}
    st, ad = {}, []
    with open(RAW / "addresses.csv", encoding="utf-8-sig") as fh:
        for q in csv.DictReader(fh, delimiter=";"):
            try: x, y = float(q["coord_est_luref"]), float(q["coord_nord_luref"])
            except ValueError: continue
            k = (q["rue"], q["localite"], q["commune"]); s_ = st.setdefault(k, len(st)); ad.append((s_, q["numero"], round(x), round(y)))
    A = np.array([(a[0], a[2], a[3]) for a in ad]); keys = list(st)
    med = [np.median(A[A0:A1, 1:], 0).astype(int).tolist() for A0, A1 in []]
    o = np.argsort(A[:, 0], kind="stable"); A = A[o]; nums = [ad[k][1] for k in o]
    bd = np.searchsorted(A[:, 0], np.arange(len(keys) + 1))
    streets = [[k[0], k[1], k[2], *np.median(A[bd[i]:bd[i + 1], 1:], 0).astype(int).tolist()] for i, k in enumerate(keys)]
    out["search"] = write("search", gzip.compress(json.dumps(dict(communes=[[n, round(p.x), round(p.y)] for n, p in zip(com[nc], pts)], places=places, streets=streets, outlines=outl), ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0), "bin")
    out["addr"] = write("addr", gzip.compress(json.dumps(dict(o=bd.tolist(), n=nums, x=np.diff(A[:, 1], prepend=0).tolist(), y=np.diff(A[:, 2], prepend=0).tolist()), ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0), "bin")
    log("national", {k: v[1] for k, v in out.items() if isinstance(v, list) and isinstance(v[0], str)}, "rues", len(streets), "adresses", len(nums))
    return out


def main(only=None):
    # sans argument : tout le pays ; « national » : index seuls ; « 16_15 … » : régions choisies
    rs = [tuple(map(int, a.split("_"))) for a in only if a != "national"] if only else regions()
    mp = OUT / "manifest.json"
    man = json.loads(mp.read_text()) if mp.exists() else dict(regions={})
    man.update(version=WORLD_VERSION, epsg=EPSG, region=REGION, tile=TILE, bounds=[X0, Y0, X1, Y1], built=time.strftime("%F"),
               attribution="© Contributeurs OpenStreetMap (ODbL) · Administration du cadastre et de la topographie, Ponts et Chaussées (CC0) · Copernicus DEM GLO-30 © DLR/Airbus/ESA")
    tot = dict(gz=0, tex=0, head=0, nb=0, nr=0)
    with ProcessPoolExecutor(4, initializer=init) as ex:
        nat = ex.submit(national)
        for k, (r, f, st) in enumerate(ex.map(region, rs)):
            man["regions"][f"{r[0]}_{r[1]}"] = f
            for q in tot: tot[q] += st[q]
            if k % 20 == 0: log("région", k + 1, "/", len(rs), r, f[1], st)
        man.update(nat.result())
    mp.write_text(json.dumps(man, ensure_ascii=False, separators=(",", ":")))
    live = {f[0] for f in man["regions"].values()} | {v[0] for v in man.values() if isinstance(v, list) and v and isinstance(v[0], str)}
    for p in list(OUT.rglob("*.bin")) + list(OUT.rglob("*.webp")):          # versions périmées
        if str(p.relative_to(OUT)) not in live: p.unlink()
    log("total", tot, "| octets", sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()))


if __name__ == "__main__":
    main(sys.argv[1:])
