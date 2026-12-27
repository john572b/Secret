"""Constantes et outils partagés du pipeline LUXEMBOURG DRIVE.

Système de coordonnées : LUREF / Luxembourg TM (EPSG:2169), métrique, officiel.
Découpage : région = 4096 m (unité de téléchargement), tuile = 512 m (unité de scène).
"""
import json, os, pathlib, time, contextlib

CA = "/root/.ccr/ca-bundle.crt"
os.environ.update(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES",
    GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_HTTP_MAX_RETRY="6", GDAL_HTTP_RETRY_DELAY="1",
    GDAL_CACHEMAX="512")
if os.path.exists(CA) and "CURL_CA_BUNDLE" not in os.environ:
    os.environ["CURL_CA_BUNDLE"] = CA

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = pathlib.Path(os.environ.get("LUX_DATA", "/data"))
RAW, WORK = DATA / "raw", DATA / "work"
OUT = pathlib.Path(os.environ.get("LUX_OUT", DATA / "world"))
for d in (RAW, WORK, OUT):
    d.mkdir(parents=True, exist_ok=True)

EPSG = 2169
REGION, TILE = 4096, 512
TPR = REGION // TILE                       # 8 tuiles par côté de région
RX0, RX1, RY0, RY1 = 11, 26, 13, 34        # régions [min, max[ couvrant le pays
X0, Y0 = RX0 * REGION, RY0 * REGION        # coin sud-ouest de la grille nationale
X1, Y1 = RX1 * REGION, RY1 * REGION
WORLD_VERSION = "v1"

SOURCES = json.loads((HERE / "sources.json").read_text())


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


class Stage:
    """Étape reprenable : chaque unité de travail terminée laisse un marqueur atomique."""

    def __init__(self, name):
        self.dir = WORK / ".done" / name
        self.dir.mkdir(parents=True, exist_ok=True)

    def done(self, key="all"):
        return (self.dir / str(key)).exists()

    def mark(self, key="all", info=""):
        tmp = self.dir / f"{key}.tmp"
        tmp.write_text(str(info))
        tmp.rename(self.dir / str(key))


@contextlib.contextmanager
def atomic(path):
    path = pathlib.Path(path)
    tmp = path.with_suffix(path.suffix + ".part")
    yield tmp
    tmp.rename(path)


def country():
    """Polygone national (LUREF), dissous depuis les communes officielles."""
    import shapely
    p = WORK / "country.wkb"
    if p.exists():
        return shapely.from_wkb(p.read_bytes())
    import geopandas as gpd
    g = gpd.read_file(RAW / "communes.geojson").to_crs(EPSG)
    c = shapely.make_valid(shapely.unary_union(g.geometry.buffer(1.0))).buffer(-1.0)
    p.write_bytes(shapely.to_wkb(c))
    return c


def regions():
    import shapely
    from shapely.geometry import box
    c = country().buffer(60)
    shapely.prepare(c)
    return [(rx, ry) for ry in range(RY0, RY1) for rx in range(RX0, RX1)
            if c.intersects(box(rx * REGION, ry * REGION, (rx + 1) * REGION, (ry + 1) * REGION))]
