"""Chaque monument doit être déclaré dans le secteur qui dessine son bâtiment officiel, et dans aucun autre."""
from common import *; from icones import ICONES; from shapely.geometry import Point
F = {k: (zone_of(k).buffer(30), pickle.load(open('/data/city/' + ('' if k == 'c' else k + '/') + 'foot.pkl', 'rb'))) for k in SECTORS}; bad = 0
for s, D_ in ICONES.items():
    for nom, pts in D_.items():
        for p in pts:
            o = [k for k, (z, ft) in F.items() if (d := min(((f.distance(Point(p)), i) for i, f in enumerate(ft) if not f.is_empty), default=(99, 0)))[0] < 30 and ft[d[1]].intersects(z)]                                    # le plus proche, comme indices() : un repère peut tomber dans une cour
            ok = o[:1] == [s]; bad += not ok; print('ok ' if ok else 'NON', nom, 'déclaré', s, 'dessiné par', o)
raise SystemExit(bad)
