"""Monuments du secteur, modélisés à la main (icones.py) : cinquième part des bâtiments, avec leur propre éclairage de nuit."""
import pickle, importlib, sys
from ico import *
from icones import ICONES, indices
DEF = ICONES.get(S_, {})
G = Ico(); INFO = []
if DEF:
    hf = Height(np.load(D + 'H.npy').astype('f8')); foot = pickle.load(open(D + 'foot.pkl', 'rb')); bld = pickle.load(open(D + 'bld.pkl', 'rb')).geometry; MOD = [importlib.import_module(m) for m in ('i_stade', 'i_cloche', 'i_kirch', 'i_ville', 'i_centre', 'i_plateau', 'i_plus') if importlib.util.find_spec(m)]
    for nom, pts in DEF.items():
        f = next((getattr(m, nom) for m in MOD if hasattr(m, nom)), None); idx = indices(foot, pts); n0, w0 = G.n, len(G.W)
        f(G, hf=hf, foot=[foot[i] for i in idx], geom=[bld.iloc[i] for i in idx]); G.noir(); print(nom, 'bâtiments', idx, G.n - n0, 'sommets', len(G.W) - w0, 'ouvertures', len(G.PR), 'objets', flush=True); INFO += [(i, 'icone', nom, 0., 0.) for i in idx]
np.save(D + 'iprops.npy', np.array(G.PR, 'f4').reshape(-1, 7)); pickle.dump((G.merged(), np.array(G.W, 'f4').reshape(-1, 16), INFO), open(D + 'bpart4.pkl', 'wb'))
