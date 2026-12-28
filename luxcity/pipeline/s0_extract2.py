"""Extraits du corridor Stade – aéroport. « osm », « lointain » ou un nom de secteur."""
import os, pickle, sys, numpy as np
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIRANGE='YES', GDAL_HTTP_MAX_RETRY='6', CPL_VSIL_CURL_CHUNK_SIZE='1048576', VSI_CACHE='TRUE')
a = sys.argv[1]; os.environ['SECT'] = a if a not in ('osm', 'lointain') else 'c'
from common import *
RAW = os.environ.get('RAW', '/data/raw/'); URL = 'https://download.data.public.lu/resources/bd-l-lidar2024-releve-3d-du-territoire-luxembourgeois/20241223-093912/'; os.makedirs(D, exist_ok=True)
FAR = (73250, 69000, 85538, 80264)                                       # 12 × 11 tuiles de 1024 m
if a == 'osm':
    import osmium; from pyproj import Transformer
    T = Transformer.from_crs(4326, 2169, always_xy=True); lo0, la0, lo1, la1 = 6.075, 49.558, 6.245, 49.655; inb = lambda a, b: lo0 < a < lo1 and la0 < b < la1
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
    h = H(); h.apply_file(RAW + 'osm.pbf', locations=True, idx='flex_mem'); pickle.dump((h.N, h.W, h.A), open(D0 + 'osm_all.pkl', 'wb')); print(len(h.N), len(h.W), len(h.A))
else:
    import rasterio; from rasterio.windows import from_bounds; from rasterio.enums import Resampling
    for k in ('MNT', 'MNS'):
        with rasterio.open(f'/vsicurl/{URL}{k}_Lidar2024.tif') as d:
            if a == 'lointain': np.save(f'{D0}{k.lower()}_far2.npy', d.read(1, window=from_bounds(*FAR, d.transform), out_shape=(1408, 1536), resampling=Resampling.average).astype('f4'))
            else: np.save(f'{D}{k.lower()}.npy', d.read(1, window=from_bounds(X0 - 100, Y0 - 100, X1 + 100, Y1 + 100, d.transform)).astype('f4'))
    if a != 'lointain':
        import pyogrio
        pickle.dump(pyogrio.read_dataframe(RAW + 'gdb/ACT2023v2_Buildings.gdb', layer='ACT2023v2_Buildings3d_Buildings', bbox=(X0 - 40, Y0 - 40, X1 + 40, Y1 + 40)), open(D + 'bld.pkl', 'wb'))
    print(a, 'fini', flush=True)
