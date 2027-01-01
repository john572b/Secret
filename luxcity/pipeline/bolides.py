"""Fabrique les voitures de prestige (près, loin, roue, habitacle) → bolides.npz.   Usage : bolides.py [modèle…] [pres]"""
from bolides_base import *
from bolides_def import MODELES
def faire(a):
    nm, near = a; np.seterr(all='ignore'); c = MODELES[nm]; o = {}
    try: R = batir(nm, c, near)
    except Exception as e: import traceback; print('ÉCHEC', nm, traceback.format_exc()[-900:], flush=True); raise
    for k, (P, N, C) in R.items():
        P, N, C = alleger(P, N, C, dict(body=44000, glass=3600, wheel=2600, cab=9000)[k] if near else 3600, .0015 if near else .02); P = P.copy()
        if k != 'wheel': P[:, 1] -= c['wb'] / 2
        o[f'{nm}_{k if near else "far"}'] = (P.astype('f4'), N.astype('f4'), C.astype('f4'))
    return nm, near, o
if __name__ == '__main__':
    L_ = [a for a in sys.argv[1:] if a in MODELES] or list(MODELES); f = D + 'bolides.npz'; Z = dict(np.load(f)) if __import__('os').path.exists(f) else {}
    with mp.Pool(4) as p:
        for nm, near, o in p.imap_unordered(faire, [(n, k) for n in L_ for k in ((True, False) if 'pres' not in sys.argv else (True,))]):
            for k, (P, N, C) in o.items(): Z[k + '_P'], Z[k + '_N'], Z[k + '_C'] = P, N, C
            print(nm, 'près' if near else 'loin', {k.split('_')[1]: len(v[0]) // 3 for k, v in o.items()}, *[v[0].min(0).round(2).tolist() + v[0].max(0).round(2).tolist() for k, v in o.items() if k.endswith(('body', 'far'))], flush=True)
    np.savez(f, **Z)
