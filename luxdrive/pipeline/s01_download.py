"""Étape 1-2 : téléchargement reprenable, contrôle des licences et de l'intégrité.

L'orthophoto nationale pèse 69 Go (JPEG2000, progression RPCL). On n'en lit que le début :
les paquets des résolutions 0..10 (1,6 m/px) sont recopiés dans un codestream réduit valide.
"""
import hashlib, json, struct, subprocess, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from common import *

ACCEPTED = {"cc-zero", "ODbL-1.0", "Copernicus DEM (libre, attribution)"}


def check_license(key, s):
    if s["license"] not in ACCEPTED:
        raise SystemExit(f"{key}: licence non acceptée {s['license']}")
    if "dataset" not in s:
        return s["license"], "déclarée"
    for t in range(6):
        try:
            d = json.load(urllib.request.urlopen(f"https://data.public.lu/api/1/datasets/{s['dataset']}/", timeout=60))
            break
        except Exception:
            time.sleep(1 + t)
    else:
        return s["license"], "API indisponible, licence déclarée"
    if d["license"] != s["license"]:
        raise SystemExit(f"{key}: licence en ligne {d['license']} différente de {s['license']}")
    return d["license"], "vérifiée en ligne"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def fetch(key, s, prev, refresh):
    p = RAW / s["file"]
    # une source déjà validée reste figée : l'extrait OSM change chaque jour, le monde doit rester reproductible
    if prev and prev.get("url") == s["url"] and p.exists() and p.stat().st_size == prev["size"] and not refresh:
        if sha(p) == prev["sha256"]:
            return prev["size"], prev["sha256"]
    head = subprocess.run(["curl", "-sSIL", "--retry", "5", s["url"]], capture_output=True, text=True).stdout.lower()
    size = int([l.split(":")[1] for l in head.splitlines() if l.startswith("content-length")][-1])
    if not (p.exists() and p.stat().st_size == size):
        if p.exists() and p.stat().st_size > size:
            p.unlink()
        for _ in range(8):
            subprocess.run(["curl", "-sS", "--retry", "5", "-C", "-", "-o", str(p), s["url"]])
            if p.exists() and p.stat().st_size == size:
                break
        else:
            raise SystemExit(f"{key}: téléchargement incomplet")
    if p.suffix == ".zip" and not zipfile.is_zipfile(p):
        raise SystemExit(f"{key}: archive corrompue")
    return size, sha(p)


def ortho(s, keep=10):
    """Reconstruit un J2K limité aux résolutions 0..keep à partir des index PLT."""
    dst = RAW / s["file"]
    if dst.exists():
        return dst.stat().st_size, "reconstruit"
    url = s["url"]

    def rng(a, n):
        for t in range(8):
            r = subprocess.run(["curl", "-sS", "--retry", "3", "-r", f"{a}-{a+n-1}", url], capture_output=True).stdout
            if len(r) == n:
                return r
            time.sleep(1)
        raise SystemExit("ortho: lecture partielle impossible")

    b = rng(0, 8192)
    i = b.find(b"\xff\x4f\xff\x51")
    W, H = struct.unpack(">II", b[i + 8:i + 16])
    p, segs = i + 2, []
    while b[p:p + 2] != b"\xff\x90":
        L = struct.unpack(">H", b[p + 2:p + 4])[0]
        segs.append((b[p:p + 2], b[p + 4:p + 2 + L]))
        p += 2 + L
    levels = dict(segs)[b"\xff\x52"][5]
    red = levels - keep
    need = 0
    for r in range(keep + 1):
        w, h = -(-W >> (levels - r)), -(-H >> (levels - r))
        pp = 64 if r == 0 else 128
        need += -(-w // pp) * -(-h // pp) * 3
    # entête réduit
    w, h = -(-W >> red), -(-H >> red)
    out = bytearray(b"\xff\x4f")
    for m, d in segs:
        if m == b"\xff\x51":
            d = d[:2] + struct.pack(">IIIIIIII", w, h, 0, 0, w, h, 0, 0) + d[34:]
        elif m == b"\xff\x52":
            d = d[:5] + bytes([keep]) + d[6:10] + d[10:10 + keep + 1]
        elif m == b"\xff\x5c":
            d = d[:1] + (d[1:1 + 3 * keep + 1] if d[0] & 31 == 0 else d[1:1 + 2 * (3 * keep + 1)])
        elif m == b"\xff\x64":
            continue
        out += m + struct.pack(">H", len(d) + 2) + d
    out += b"\xff\x90" + struct.pack(">HHIBB", 10, 0, 0, 0, 1) + b"\xff\x93"
    # position des tile-parts : chacune annonce sa longueur
    CH = 1 << 24
    with atomic(dst) as tmp, open(tmp, "wb") as f, ThreadPoolExecutor(12) as ex:
        f.write(out)
        got, pos, buf, base, nxt = 0, p, bytearray(), p, p
        futs = []
        def fill(upto):
            nonlocal nxt
            while base + len(buf) < upto:
                while len(futs) < 12:
                    futs.append(ex.submit(rng, nxt, CH)); nxt += CH
                buf.extend(futs.pop(0).result())
        # Les index PLT (longueurs de paquets) précèdent les données, parfois de plusieurs
        # tile-parts : on suit séparément le flux d'index et le flux de données.
        total, written = 0, 0
        while got < need or written < total:
            fill(pos + 12)
            o = pos - base
            assert buf[o:o + 2] == b"\xff\x90", "tile-part attendue"
            Lp = struct.unpack(">I", buf[o + 6:o + 10])[0]
            if Lp == 0:                     # dernière tile-part : court jusqu'à la fin du fichier
                assert got >= need
                skip = o + 12               # saute les segments d'index restants jusqu'à SOD
                while True:
                    fill(base + skip + 4)
                    if buf[skip:skip + 2] == b"\xff\x93":
                        break
                    skip += 2 + struct.unpack(">H", buf[skip + 2:skip + 4])[0]
                    if skip > 1 << 26:
                        fill(base + skip); del buf[:skip]; base += skip; skip = 0
                skip += 2
                while written < total:
                    if not len(buf) - skip > 0:
                        fill(base + len(buf) + 1)
                    d = buf[skip:skip + total - written]
                    f.write(d); written += len(d)
                    base += len(buf); buf.clear(); skip = 0
                break
            fill(pos + Lp)
            q, cur = o + 12, 0
            while buf[q:q + 2] != b"\xff\x93":
                L = struct.unpack(">H", buf[q + 2:q + 4])[0]
                if buf[q:q + 2] == b"\xff\x58" and got < need:
                    for c in buf[q + 5:q + 2 + L]:
                        cur = (cur << 7) | (c & 127)
                        if not c & 128:
                            if got < need:
                                got += 1; total += cur
                            cur = 0
                q += 2 + L
            q += 2
            end = o + Lp
            n = end - q if got < need else min(end - q, total - written)
            f.write(buf[q:q + n]); written += n
            pos += Lp
            del buf[:pos - base]; base = pos
            log(f"ortho {got}/{need} paquets, {written/1e6:.0f}/{total/1e6:.0f} Mo")
        f.write(b"\xff\xd9")
        for x in futs:
            x.cancel()
    return dst.stat().st_size, "reconstruit"


def main(keys):
    refresh = "--refresh" in keys                  # retélécharge les sources modifiées en amont
    keys = [k for k in keys if k != "--refresh"]
    rep_p = WORK / "sources_check.json"
    rep = json.loads(rep_p.read_text()) if rep_p.exists() else {}
    for k in keys or SOURCES:
        s = SOURCES[k]
        lic, how = check_license(k, s)
        if k == "ortho":
            size, dig = ortho(s)
        elif s.get("remote"):
            size, dig = None, "lecture distante partielle"
        else:
            size, dig = fetch(k, s, rep.get(k), refresh)
        rep[k] = dict(license=lic, license_check=how, size=size, sha256=dig, url=s["url"], checked=time.strftime("%F"))
        rep_p.write_text(json.dumps(rep, indent=1, ensure_ascii=False))
        log(k, lic, how, size, dig[:16])


if __name__ == "__main__":
    main(sys.argv[1:])
