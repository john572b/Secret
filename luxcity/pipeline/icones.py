"""Monuments modélisés à la main d'après photos et plans d'architectes : points (LUREF) posés sur les bâtiments officiels qu'ils remplacent.
s2_buildings.py saute ces bâtiments ; s2_icones.py les reconstruit."""
ICONES = dict(
    stade=dict(stade=[(76085, 71322), (76016, 71390)], pr=[(75862, 71418)], drosbach=[(75849, 71640), (75892, 71587)], chateau=[(76497, 71522)]),
    kirch1=dict(parlement=[(78567, 76289), (78513, 76387), (78562, 76410)], cour=[(78234, 76368)], porte=[(78214, 76049), (78216, 76148)], philharmonie=[(78150, 75978)], coque=[(78827, 76530), (78920, 76570)]),
    glacis=dict(mudam=[(77979, 75812)]),
    t03=dict(thungen=[(77931, 75767)]),
    kirch2=dict(bnl=[(79789, 77243)]),
    t06=dict(cloche=[(76892, 72017)]),
)
def indices(foot, pts):
    """Numéros des emprises qui contiennent ces points (à 1 m près)."""
    import shapely
    return sorted({min(range(len(foot)), key=lambda i: foot[i].distance(shapely.Point(p)) if not foot[i].is_empty else 1e9) for p in pts})
def vides():
    """Parties ouvertes à la circulation sous un monument (LUREF) : la place sous le grand toit du Parlement, moins ses colonnes."""
    import shapely, math
    o, p = (78475., 76217.), (78671., 76297.); l = math.hypot(p[0] - o[0], p[1] - o[1]); u = ((p[0] - o[0]) / l, (p[1] - o[1]) / l); P = lambda s, t: (o[0] + u[0] * s - u[1] * t, o[1] + u[1] * s + u[0] * t)
    return shapely.Polygon([P(86, -8), P(151, -8), P(151, 14.5), P(86, 14.5)]).difference(shapely.union_all([shapely.Point(P(87.5 + 7.2 * i, t)).buffer(.35, quad_segs=1) for i in range(10) for t in (-2.6, 9.5)]))
