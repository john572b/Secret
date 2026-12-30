"""Monuments modélisés à la main d'après photos et plans d'architectes : points (LUREF) posés sur les bâtiments officiels qu'ils remplacent.
s2_buildings.py saute ces bâtiments ; s2_icones.py les reconstruit."""
ICONES = dict(
    c=dict(spuerkeess=[(77160, 74735), (77062, 74690), (77103, 74668)], arbed=[(77215, 74550)], palais=[(77440, 75150), (77470, 75120)], poste=[(77036, 75150)], cercle=[(77250, 75190)], cathedrale=[(77359, 74985), (77320, 75020)], mairie=[(77390, 75038)], trinite=[(77412, 74935)], michel=[(77595, 75180), (77565, 75155)], neumunster=[(77730, 75070)],
           louvigny=[(76716, 75172)], musee=[(77509, 75239)], histnat=[(77650, 75013)], justice=[(77500, 74790), (77552, 74770), (77475, 74870), (77565, 74855)], casino=[(77021, 75026)], royal20=[(76925, 75224)], hamilius=[(76999, 75195), (76997, 75173), (76997, 75128)]),
    stade=dict(stade=[(76085, 71322), (76016, 71390)], pr=[(75862, 71418)], drosbach=[(75849, 71640), (75892, 71587)]),
    kirch1=dict(parlement=[(78567, 76289), (78513, 76387), (78562, 76410)], cour=[(78234, 76368)], porte=[(78214, 76049), (78216, 76148)], philharmonie=[(78150, 75978)], coque=[(78827, 76530), (78920, 76570)],
                gasperi=[(78279, 75975)], schuman=[(78055, 75948), (78089, 76009)], hemicycle=[(78411, 75975)], infinity=[(78188, 76211), (78122, 76153)], comptes=[(78658, 76463)], ancien=[(78046, 76301)], erasme=[(78102, 76246)], melia=[(78099, 75851)], mama=[(78248, 76273)], caisse=[(78407, 76213)]),
    glacis=dict(mudam=[(77979, 75812)], pescatore=[(77110, 75730)], bei=[(77869, 76299)], theatre=[(77091, 75911)], erasme=[(77963, 76149), (77914, 76108)]),
    t07=dict(gare=[(77535, 73930), (77560, 73900)], alfa=[(77455, 74009)], rotonde=[(77703, 74026), (77710, 74137)]),
    t03=dict(thungen=[(77931, 75767)]),
    kirch2=dict(bnl=[(79789, 77243)], auchan=[(80118, 77646)], kpmg=[(79946, 77323)], ey=[(79690, 77110)], arendt=[(80042, 77396)], dbank=[(79887, 77384)], meier=[(80030, 77560)], lblux=[(80001, 77483)], unicredit=[(79911, 77527)]),
    t04=dict(bglneuf=[(80617, 77754), (80553, 77750)], bgl=[(80498, 77628)], pole=[(80501, 77948)], kinepolis=[(80334, 77676)], luxexpo=[(80310, 77920), (80350, 77941)]),
    t09=dict(chambre=[(79280, 77060)]),
    findel=dict(terminal=[(83497, 77755)]),
    t00=dict(chateau=[(76497, 71522)], cloche=[(76892, 72017)], pwc=[(76653, 71791)], intesa=[(76664, 72055)]),
    t11=dict(deloitte=[(76652, 72189), (76681, 72162)]),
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
