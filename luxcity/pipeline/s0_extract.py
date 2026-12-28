"""Extraits de la zone depuis les jeux nationaux (voir SOURCES.md) :
   /data/raw/gdb/ACT2023v2_Buildings.gdb, /data/raw/osm.pbf, /data/raw/ortho_1m6.j2k ; le LiDAR 2024 est lu à distance, par fenêtre.
   Seul script du pipeline à avoir besoin du réseau. La lecture des textures et modèles se fait dans src/ (liste dans SOURCES.md)."""
import os, pickle, subprocess, numpy as np
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIRANGE='YES', GDAL_HTTP_MAX_RETRY='6', CPL_VSIL_CURL_CHUNK_SIZE='1048576', VSI_CACHE='TRUE')
import osmium, pyogrio, rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from common import D, X0, Y0, X1, Y1
RAW = os.environ.get('RAW', '/data/raw/'); os.makedirs(D, exist_ok=True)
URL = 'https://download.data.public.lu/resources/bd-l-lidar2024-releve-3d-du-territoire-luxembourgeois/20241223-093912/'
for k in ('MNT', 'MNS'):
    with rasterio.open(f'/vsicurl/{URL}{k}_Lidar2024.tif') as d:
        np.save(f'{D}{k.lower()}.npy', d.read(1, window=from_bounds(76650, 74350, 78050, 75650, d.transform)).astype('f4')); np.save(f'{D}{k.lower()}_far.npy', d.read(1, window=from_bounds(74250, 72000, 80250, 78000, d.transform), out_shape=(750, 750), resampling=Resampling.average).astype('f4'))
pickle.dump(pyogrio.read_dataframe(RAW + 'gdb/ACT2023v2_Buildings.gdb', layer='ACT2023v2_Buildings3d_Buildings', bbox=(X0, Y0, X1, Y1)), open(D + 'bld.pkl', 'wb'))
subprocess.run(['opj_decompress', '-i', RAW + 'ortho_1m6.j2k', '-o', D + 'ortho_far.png', '-d', ','.join(str(int(v / 1.6)) for v in (74250 - 48000, 139000 - 78000, 80250 - 48000, 139000 - 72000))], check=True)
T = Transformer.from_crs(4326, 2169, always_xy=True); lo0, la0, lo1, la1 = 6.1205, 49.6035, 6.1420, 49.6165; inb = lambda a, b: lo0 < a < lo1 and la0 < b < la1
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.N, s.W, s.A = [], [], []
    def node(s, n):
        if len(n.tags) and inb(n.location.lon, n.location.lat): s.N.append((n.id, T.transform(n.location.lon, n.location.lat), dict(n.tags)))
    def way(s, w):
        if not len(w.tags): return
        try: l = [(n.lon, n.lat) for n in w.nodes]
        except Exception: return
        if any(inb(*p) for p in l): s.W.append((w.id, [T.transform(*p) for p in l], dict(w.tags), [n.ref for n in w.nodes]))
    def area(s, a):
        if not len(a.tags): return
        try:
            for o in a.outer_rings():
                l = [(n.lon, n.lat) for n in o]
                if any(inb(*p) for p in l): s.A.append((a.id, [T.transform(*p) for p in l], [[T.transform(n.lon, n.lat) for n in i] for i in a.inner_rings(o)], dict(a.tags)))
        except Exception: pass
h = H(); h.apply_file(RAW + 'osm.pbf', locations=True, idx='flex_mem'); pickle.dump((h.N, h.W, h.A), open(D + 'osm.pkl', 'wb')); print(len(h.N), len(h.W), len(h.A))
