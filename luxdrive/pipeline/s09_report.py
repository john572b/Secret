"""Rapport de couverture et de praticabilité, écrit depuis les mesures (aucun chiffre saisi à la main)."""
import collections, sys
from common import *

C = ["motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street", "service", "track", "road", "busway", "raceway"]
FR = dict(motorway="Autoroutes", motorway_link="Bretelles d'autoroute", trunk="Voies express", trunk_link="Bretelles de voie express", primary="Routes nationales", primary_link="Bretelles de nationale", secondary="Chemins repris", secondary_link="Bretelles de chemin repris", tertiary="Routes communales principales", tertiary_link="Bretelles communales", unclassified="Routes de campagne", residential="Rues résidentielles", living_street="Zones de rencontre", service="Voies de service et parkings", track="Chemins carrossables", busway="Voies de bus", raceway="Circuits", road="Non classées")
n = lambda v, d=0: f"{v:,.{d}f}".replace(",", "\u202f").replace(".", ",")


def main():
    v = json.loads((ROOT / "docs" / "validation.json").read_text()); src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else WORK / "road-test.json"
    t = json.loads(src.read_text()); R = t["results"]; assert t["regions"] == t["total"] == v["territoire"]["regions"], "test routier incomplet"
    F = [f for r in R for f in r["fails"]]; km = sum(r["km"] for r in R); ok = sum(r["okKm"] for r in R); ne = sum(r["edges"] for r in R)
    cl = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in R:
        for k, a in r["cls"].items(): cl[int(k)] = [x + y for x, y in zip(cl[int(k)], a)]
    small = dict(date=t["date"], regions=t["regions"], secondes=t["seconds"], aretes=ne, km=round(km, 1), km_praticables=round(ok, 1), praticable_pct=round(100 * ok / km, 3), carrefours_franchis=sum(r["junctions"] for r in R), trajets_avec_manoeuvre=sum(r["manoeuvres"] for r in R), heures_simulees=round(sum(r["sim"] for r in R) / 3600), aretes_trop_courtes=sum(r["skipped"] for r in R), echecs=F)
    (ROOT / "docs" / "road-test.json").write_text(json.dumps(small, ensure_ascii=False, indent=0))
    pub = [a for k, a in cl.items() if k <= 12]; pk, po = sum(a[1] for a in pub), sum(a[3] for a in pub)
    r, b, p = v["routes"], v["batiments"], v["controle_ponts_chaussees"]
    L = [f"# Rapport de validation\n\nGénéré par `pipeline/s09_report.py` le {time.strftime('%d/%m/%Y')} à partir des mesures. Seule la section Performances est relevée à la main.\n",
         "## Couverture géographique\n", "| Contrôle | Résultat |", "|---|---|",
         f"| Territoire couvert | {n(v['territoire']['couverte_pct'], 1)} % de {n(v['territoire']['surface_km2'], 1)} km² (surface officielle {n(2586.4, 1)} km²) |",
         f"| Communes avec bâtiments et routes | {v['communes']['avec_batiments']} et {v['communes']['avec_routes']} sur {v['communes']['total']} |",
         f"| Relief issu du LiDAR 2024 | {n(v['relief']['noeuds_lidar_pct'], 1)} % du pays, de {n(v['relief']['min_m'], 1)} à {n(v['relief']['max_m'], 1)} m |",
         f"| Écart entre relief livré et LiDAR à 2 m | médiane {n(v['relief']['ecart_livre_vs_lidar_p50_m'] * 100)} cm, 95e centile {n(v['relief']['p95_m'] * 100)} cm |",
         f"| Bâtiments livrés | {n(b['livres'])} sur {n(b['empreintes_officielles'])} empreintes officielles ({n(b['livres_pct'], 2)} %) |",
         f"| Écart de position des bâtiments | médiane {n(b['ecart_position_p50_m'] * 100, 1)} cm, 99e centile {n(b['p99_m'] * 100)} cm |",
         f"| Adresses officielles à moins de 60 m d'une voie du jeu | {n(v['adresses']['a_moins_de_60_m_pct'], 1)} % de {n(v['adresses']['total'])} |",
         f"| Surfaces arborées reconstruites | {n(v['vegetation']['cellules_arborees_km2'])} km² |", f"| Poids total | {n(v['poids']['total_mo'])} Mo, {v['poids']['fichiers']} fichiers, région médiane {n(v['poids']['region_mediane_mo'], 2)} Mo |\n",
         "## Réseau routier\n", f"{n(r['km_total'])} km de voies carrossables recensées par OpenStreetMap, livrées à {n(r['livrees_pct'], 1)} %.\n", "| Contrôle | Résultat |", "|---|---|",
         f"| Réseau d'État retrouvé (Ponts et Chaussées, {n(p['km'])} km) | {n(p['retrouve_pct'], 2)} %, écart latéral médian {n(p['ecart_lateral_p50_m'] * 100)} cm |",
         f"| Routes publiques reliées en un seul réseau | {n(r['composante_principale_routes_publiques_pct'], 2)} % |", f"| Extrémités suspectes à moins de 2 m d'une autre voie | {r['coupures_suspectes']} |",
         f"| Ponts et tunnels | {n(r['km_ponts'], 1)} km et {n(r['km_tunnels'], 1)} km |", f"| Croisements dénivelés | {n(r['croisements_deniveles'])}, gabarit minimal {n(r['gabarit_min_m'], 2)} m |",
         f"| Pente maximale des autoroutes et bretelles | {n(r['pente_max_autoroutes_et_bretelles_pct'], 1)} % |\n",
         "### Essai de conduite de tout le réseau\n",
         f"Chaque tronçon a été parcouru par le véhicule du jeu, avec la même physique que dans le navigateur, carrefours et changements de région compris, à la vitesse limite du tronçon plafonnée à 90 km/h. Cela représente {n(small['heures_simulees'])} heures de conduite simulée et {n(small['carrefours_franchis'])} carrefours franchis.\n",
         f"**Praticable : {n(small['praticable_pct'], 3)} % des {n(km)} km** ({n(100 * po / pk, 3)} % des routes publiques).\n",
         "Un tronçon échoue si le véhicule sort de la chaussée, tombe, reste bloqué ou se retourne, après une seconde tentative à vitesse réduite et une troisième en sens inverse.\n", "| Catégorie | Longueur (km) | Tronçons | Échecs | Praticable |", "|---|---:|---:|---:|---:|"]
    for k in sorted(cl):
        a = cl[k]; L.append(f"| {FR[C[k]]} | {n(a[1], 1)} | {n(a[0])} | {a[0] - a[2]} | {n(100 * a[3] / a[1], 2)} % |")
    why = collections.Counter(f["why"] for f in F)
    L += [f"\n{n(small['aretes_trop_courtes'])} arêtes de moins de 50 cm, sans longueur testable, sont comptées à part.\n", "### Anomalies restantes\n", f"{len(F)} tronçons en échec : " + ", ".join(f"{b_} × {a_}" for a_, b_ in why.most_common()) + ".\n",
          "Ils sont listés avec leurs coordonnées LUREF dans `docs/road-test.json`. Les cas examinés un à un étaient des épingles de plus de 100° sur des chemins forestiers de 3 m, en forte pente.\n"]
    o = [f for f in F if f["cls"] <= 13]
    if o: L += ["Hors chemins :\n", "| Catégorie | Cause | Est | Nord | Longueur |", "|---|---|---:|---:|---:|"] + [f"| {FR[C[f['cls']]]} | {f['why']} | {f['E']} | {f['N']} | {f['len']} m |" for f in o] + [""]
    L += [(HERE / "report_tail.md").read_text()]
    (ROOT / "docs" / "RAPPORT.md").write_text("\n".join(L)); print(json.dumps({k: x for k, x in small.items() if k != "echecs"}, ensure_ascii=False), len(F))


if __name__ == "__main__":
    main()
