"""Étape 9 : couleur du sol, orthophoto officielle ré-échantillonnée à 2 m par région."""
import subprocess
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from common import *

Image.MAX_IMAGE_PIXELS = None
OX, OY, PX = 48000.0, 139000.0, 1.6
W, H = 36875, 51875


def strip(job):
    ry, half = job
    rxs = [r[0] for r in regions() if r[1] == ry and (r[0] < 19) == (half == 0)]
    d = WORK / "ortho"; d.mkdir(exist_ok=True)
    rxs = [rx for rx in rxs if not (d / f"{rx}_{ry}.jpg").exists()]
    if not rxs:
        return job
    c0 = max(0, int((min(rxs) * REGION - OX) / PX) - 4); c1 = min(W, int(((max(rxs) + 1) * REGION - OX) / PX) + 4)
    r0 = max(0, int((OY - (ry + 1) * REGION) / PX) - 4); r1 = min(H, int((OY - ry * REGION) / PX) + 4)
    t = WORK / f"o_{ry}_{half}.ppm"
    subprocess.run(["opj_decompress", "-i", str(RAW / "ortho_1m6.j2k"), "-o", str(t), "-d", f"{c0},{r0},{c1},{r1}", "-threads", "2"],
                   check=True, stdout=subprocess.DEVNULL)
    im = Image.open(t).convert("RGB")
    for rx in rxs:
        l = (rx * REGION - OX) / PX - c0; top = (OY - (ry + 1) * REGION) / PX - r0
        # transform : gère proprement les bords hors image (noir)
        s = REGION / PX / 2048
        big = im.transform((2048, 2048), Image.AFFINE, (s, 0, l, 0, s, top), Image.BICUBIC)
        with atomic(d / f"{rx}_{ry}.jpg") as tmp:
            big.save(tmp, "JPEG", quality=93, subsampling=0)
    t.unlink()
    return job


def main():
    jobs = sorted({(r[1], 0 if r[0] < 19 else 1) for r in regions()})
    with ThreadPoolExecutor(2) as ex:
        for i, j in enumerate(ex.map(strip, jobs)):
            log("ortho", i + 1, "/", len(jobs))
    # vue nationale 16 m/px (terrain lointain et carte)
    S = REGION // 16
    nat = Image.new("RGB", ((RX1 - RX0) * S, (RY1 - RY0) * S))
    for rx, ry in regions():
        nat.paste(Image.open(WORK / "ortho" / f"{rx}_{ry}.jpg").resize((S, S), Image.BOX), ((rx - RX0) * S, (RY1 - 1 - ry) * S))
    nat.save(WORK / "ortho16.png")
    log("ortho nationale", nat.size)


if __name__ == "__main__":
    main()
