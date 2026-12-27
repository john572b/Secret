"""Chaîne complète, reprenable. Usage : python run_all.py [--from N] [--force N,N] [--list]

Chaque étape est rejouée si elle n'est pas terminée, si son script ou celui d'une étape amont a
changé, ou si on la force. Les étapes longues reprennent aussi en interne (fichier par région ou lot).
"""
import argparse, hashlib, subprocess, sys
from common import *

STEPS = [  # numéro, script, arguments, rôle, sorties attendues
    (1, "s01_download.py", [], "téléchargement, licences, intégrité", [RAW / "osm.pbf", RAW / "ortho_1m6.j2k"]),
    (2, "s02_terrain.py", [], "relief et canopée LiDAR", [WORK / "dtm8.npy"]),
    (3, "s03_ortho.py", [], "orthophoto", [WORK / "ortho16.png"]),
    (4, "s04_roads.py", [], "réseau routier, ponts, tunnels", [WORK / "roads.npz"]),
    (5, "s05_buildings.py", [], "bâtiments LOD 2.2", [WORK / "bld" / "079.npz"]),
    (6, "s06_layers.py", [], "occupation du sol, végétation, rail, horizon", [WORK / "base8.npy", WORK / "rail.npz"]),
    (7, "s07_pack.py", [], "tuiles, compression, index, manifeste", [OUT / "manifest.json"]),
    (8, "s08_validate.py", [], "contrôles automatiques", [ROOT / "docs" / "validation.json"]),
]
NEEDS = {4: [1, 2], 5: [1], 6: [1, 2, 4], 7: [2, 3, 4, 5, 6], 8: [7], 2: [], 3: [1], 1: []}


def digest(n):
    s = next(x for x in STEPS if x[0] == n)
    h = hashlib.sha256((HERE / s[1]).read_bytes())
    for m in NEEDS[n]:
        h.update(digest(m).encode())
    return h.hexdigest()[:16]


def main():
    a = argparse.ArgumentParser(); a.add_argument("--from", dest="start", type=int, default=1); a.add_argument("--force", default=""); a.add_argument("--list", action="store_true"); o = a.parse_args()
    force = {int(x) for x in o.force.split(",") if x}; st = Stage("steps")
    for n, script, args, role, outs in STEPS:
        d = digest(n); f = st.dir / str(n); ok = f.exists() and f.read_text() == d and all(p.exists() for p in outs) and n not in force
        if o.list or ok or n < o.start:
            print(f"{'fait ' if ok else 'à faire'} {n} {role}"); continue
        log(f"étape {n} : {role}")
        if script == "s05_buildings.py" and not (RAW / "gdb").exists():
            subprocess.run(["unzip", "-n", "-q", str(RAW / "bati3d.gdb.zip"), "-d", str(RAW / "gdb")], check=True)
        if script == "s04_roads.py" and not (RAW / "foot").exists():
            subprocess.run(["unzip", "-n", "-q", str(RAW / "foot.gpkg.zip"), "-d", str(RAW / "foot")], check=True)
        subprocess.run([sys.executable, str(HERE / script), *args], check=True, cwd=HERE)
        st.mark(n, d)


if __name__ == "__main__":
    main()
