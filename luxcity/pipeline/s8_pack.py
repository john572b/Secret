"""Empaquetage. « secteur » (SECT=…) : tuiles de 100 m, sommets de 24 octets, plans d'octets différenciés puis gzip.
« réunion DOSSIER » : assemble tous les secteurs, regroupe les tuiles en lots chargés au fil de la route, et écrit les cartes par pages."""
from icones import vides
import numpy as np, json, gzip, os, sys, pickle, cv2, shapely
from shapely.geometry import box, LineString
from common import *
from scipy.ndimage import grey_closing
CH, I0, J0, GW, GH = 100.0, -17, -39, 94, 89; LX, LY = GX0 - OX, GY0 - OY; PK = D0 + 'pack/'; os.makedirs(PK, exist_ok=True)      # carré (i, j) : coin sud-ouest local (LX + 100 i, LY + 100 j)
enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def planes(a):
    """Tableau 2D d'octets → plans différenciés (delta entre sommets voisins)."""
    b = a.view('u1').reshape(len(a), -1).T; d = np.empty_like(b); d[:, 0] = b[:, 0]; d[:, 1:] = b[:, 1:] - b[:, :-1]; return d.tobytes()
def d16(a): d = a.astype('i4'); d[1:] = d[1:] - a[:-1].astype('i4'); d = ((d << 1) ^ (d >> 31)).astype('u4'); return d
class Blob:
    def __init__(s): s.b = bytearray()
    def add(s, x): o = len(s.b); s.b += x; s.b += b'\0' * (-len(s.b) % 4); return o
from leger import gz, tuile, zigzag

def secteur():
    bk = np.load(D + 'bake.npz'); bn = np.load(D + 'bake_nuit.npz'); CK = {}
    def mesh(name, group):
        m = load(name); P = m['P']; I = m['I'].reshape(-1, 3).astype('i8')
        if not len(I): return
        C = np.c_[np.clip(enc(np.clip(m['C'][:, :3], 0, 1)) * 255 + .5, 0, 255), np.clip(m['C'][:, 3] * 128, 0, 255)].astype('u1'); zero = np.zeros((len(P), 4), 'u1'); BK, BN = (zero, zero) if name == 'ground' else (bk[name], bn[name]); N = np.c_[np.round(m['N'] / np.maximum(np.linalg.norm(m['N'], axis=1, keepdims=True), 1e-9) * 127), m['M']].astype('i1'); U = np.clip(np.round(m['U'] * 256), -32768, 32767).astype('i2')
        if name == 'ground': U[:] = 0
        for _ in range(4):                                                               # très grands triangles (toits, tablier) : coupés en quatre pour tenir dans une tuile
            e = np.max([np.linalg.norm(P[I[:, q]] - P[I[:, (q + 1) % 3]], axis=1) for q in range(3)], 0) > 90
            if not e.any(): break
            t = I[e]; m = [np.stack([t[:, q], t[:, (q + 1) % 3]], -1) for q in range(3)]; base = len(P); k = len(t); mid = lambda A: np.concatenate([A] + [((A[x[:, 0]].astype('f8') + A[x[:, 1]].astype('f8')) / 2).astype(A.dtype) for x in m]); P, N, U, C, BK, BN = map(mid, (P, N, U, C, BK, BN)); n0, n1, n2 = (base + k * q + np.arange(k) for q in range(3)); I = np.concatenate([I[~e], np.stack([t[:, 0], n0, n2], -1), np.stack([n0, t[:, 1], n1], -1), np.stack([n2, n1, t[:, 2]], -1), np.stack([n0, n1, n2], -1)])
        c = P[I].mean(1); k = np.floor((c[:, :2] - [LX, LY]) / CH).astype(int) + 64; key = k[:, 0] * 256 + k[:, 1]; order = np.argsort(key, kind='stable'); ks, st = np.unique(key[order], return_index=True); st = np.append(st, len(order))
        for q, a, b in zip(ks, st[:-1], st[1:]):
            i_, j_ = int(q) // 256 - 64, int(q) % 256 - 64; cx, cy = LX + i_ * CH + CH / 2, LY + j_ * CH + CH / 2; E = CK.setdefault((i_, j_), dict(c=[cx, cy, float(np.round(np.median(hf(np.clip(np.array([cx]) + OX, X0, X1), np.clip(np.array([cy]) + OY, Y0, Y1)))))], q=[]))
            t = I[order[a:b]]; u, inv = np.unique(t, return_inverse=True); inv = inv.reshape(-1, 3); X = np.round((P[u] - E['c']) * 256); lost = int((np.abs(X) > 32767).any(1).sum()); lost and print('hors gabarit', name, (i_, j_), lost); X = np.clip(X, -32768, 32767).astype('i2'); row = np.concatenate([X.view('u1').reshape(len(u), 6), N[u].view('u1'), U[u].view('u1').reshape(-1, 4), C[u], BK[u], BN[u]], 1)
            w, first, iv = np.unique(row, axis=0, return_index=True, return_inverse=True); rk = np.argsort(np.argsort(first)); w = row[np.sort(first)]; inv = rk[iv.reshape(-1)][inv]; inv = inv[~((inv[:, 0] == inv[:, 1]) | (inv[:, 1] == inv[:, 2]) | (inv[:, 0] == inv[:, 2]))]
            if not len(inv): continue
            fl = inv.reshape(-1); _, f = np.unique(fl, return_index=True); o = fl[np.sort(f)]; rm = np.empty(len(w), 'i8'); rm[o] = np.arange(len(o)); w = w[o]; inv = rm[inv]                         # ordre d'usage : meilleur cache, meilleure compression
            z = w[:, 4:6].copy().view('i2') / 256; E['q'].append((group, w, inv.reshape(-1), float(z.min()), float(z.max())))
    hf = Height(np.load(D + 'H.npy').astype('f8'))
    for n, g in (('ground', 'g'), ('buildings', 'b'), ('landmarks', 'b'), ('decals', 'd')): mesh(n, g)
    W = np.load(D + 'windows.npy'); wb, wn = bk['windows'], bn['windows']; LIT = window_light(W); kx, ky = np.floor((W[:, 0] - LX) / CH).astype(int), np.floor((W[:, 1] - LY) / CH).astype(int); OUT = {}; nv = 0
    for (i_, j_), c in CK.items():
        B = Blob(); NB = Blob(); L_ = []
        for g in 'gbd':
            q = [m for m in c['q'] if m[0] == g]; fine = 0
            if not q: continue
            w = np.concatenate([m[1] for m in q]); off = np.cumsum([0] + [len(m[1]) for m in q]); i = np.concatenate([m[2] + o for m, o in zip(q, off)]).astype('i8'); xy = w[:, :6].copy().view('i2').astype('f8') / 256; tt = i.reshape(-1, 3); e = np.max([np.linalg.norm(xy[tt[:, a_]] - xy[tt[:, (a_ + 1) % 3]], axis=1) for a_ in range(3)], 0)
            if g == 'b': small = e < .7; i = np.concatenate([tt[~small], tt[small]]).reshape(-1); fine = int((~small).sum()) * 3                    # menus détails en fin d'index : ignorés au loin
            nv += len(w); L_.append(dict(g=g, n=len(w), i=len(i), q=fine or len(i), v=B.add(planes(w[:, :22]) + b'\0' * (2 * len(w))), k=NB.add(planes(w[:, 22:])) if g != 'g' else -1, x=B.add(planes(d16(i)[:, None])), z=[round(min(m[3] for m in q), 2), round(max(m[4] for m in q), 2)]))
        R = dict(c=c['c'], m=L_); s = np.nonzero((kx == i_) & (ky == j_))[0]; s = s[np.argsort(W[s, 7], kind='stable')]
        if len(s):
            w = W[s]; f = np.stack([w[:, 0], w[:, 1], w[:, 2], np.arctan2(w[:, 4], w[:, 3]), w[:, 5], w[:, 6], w[:, 14], w[:, 15]], 1).astype('f4'); col = np.c_[enc(np.clip(w[:, 8:11], 0, 1)) * 255, w[:, 7], enc(np.clip(w[:, 11:14], 0, 1)) * 255, LIT[s]].astype('u1'); R['w'] = dict(n=len(s), t=np.bincount(w[:, 7].astype(int), minlength=8).tolist(), f=B.add(planes(f)), c=B.add(planes(np.c_[col, wb[s]])), k=NB.add(planes(wn[s])))
        OUT[i_, j_] = (R, gz(B.b), gz(NB.b))
    from rasterio import features, transform
    gr = pickle.load(open(D + 'ground.pkl', 'rb')); land = pickle.load(open(D + 'land.pkl', 'rb')); cm = dict(asphalt=1, tram=1, sett=2, kerb=3, plaza=3, pave=3, path=3, grass=4, gm=4, rock=5, wood=5, tgrass=5, ballast=5, champ=4, cour=1, water=6)
    R = features.rasterize([(g, cm[n]) for n, g in gr['cls'] if not g.is_empty], (Y1 - Y0, X1 - X0), transform=transform.from_origin(X0, Y1, 1, 1))
    pickle.dump(dict(chunks=OUT, sun=bk['sun'].tolist(), yaw=float(bk['yaw']), day=bk['ground'], night=bn['ground'], surf=R[::-1], H=np.load(D + 'H.npy'), box=(X0, Y0, X1, Y1), cells=SECTORS[S_]['cells'],
        roads=[dict(id=r['id'], g=r['g'], w=r['w'], n=r['n'], o=r['one'], h=r['h'], s=r['name'] or '') for r in gr['R'] + gr.get('Rdeck', [])], land=land, foot=pickle.load(open(D + 'foot.pkl', 'rb')), walk=pickle.load(open(D + 'walk.pkl', 'rb')), trees=np.load(D + 'trees.npy'), props=np.load(D + 'props.npy')), open(f'{PK}{S_}.pkl', 'wb'))
    print(S_, len(OUT), 'tuiles', nv, 'sommets', round(sum(len(a) + len(b) for _, a, b in OUT.values()) / 1e6, 1), 'Mo', flush=True)

NAMES = dict(c=['Pont Adolphe', 'Viaduc'], glacis=['Pont Grande-Duchesse Charlotte'], stade=["Route d'Esch"], hollerich=['Rue Jean-Baptiste Merkels'])
def ligne(S):
    """Trajet des rames en trois dimensions, calculé par s17_profil.py ; le terrain est calé dessus."""
    out = []; el = shapely.union_all([LineString(p) for i, p, t, _ in pickle.load(open(D0 + 'osm_all.pkl', 'rb'))[1] if t.get('railway') == 'tram' and t.get('electrified') == 'contact_line' and len(p) > 1]).buffer(1.5); shapely.prepare(el)
    for t in pickle.load(open(D0 + 'tramz.pkl', 'rb')):
        P, z, s = t['P'] - (OX, OY), t['z'], t['s']; g = np.diff(z) / np.diff(s); q = int(np.argmax(np.abs(g))); print('tram', round(float(s[-1])), 'm,', len(t['stops']), 'arrêts, en tunnel', int((t['K'] == 2).sum()), 'points, pente max', round(100 * float(g[q]), 1), '% à', int(s[q])); w = shapely.contains_xy(el, *t['P'].T); w = np.r_[0, grey_closing(w.astype(int), 41), 0]; d = np.diff(w.astype(int)); wire = [[round(float(s[a]), 1), round(float(s[b - 1]), 1)] for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]) if s[b - 1] - s[a] > 40]; print('caténaire', wire); out.append(dict(wire=wire, p=np.c_[P, z].round(2).reshape(-1).tolist(), stops=t['stops']))
    return out
def nav(S):
    """Voies de garage des rames courtes, en trois dimensions : altitude de la voie principale là où elles la suivent, sinon du sol."""
    from circuit import navettes, GARAGE; T = pickle.load(open(D0 + 'tramz.pkl', 'rb')); LN = [LineString(t['P']) for t in T]; own = {tuple(c): k for k in S for c in S[k]['cells']}; hf = {}; R = []
    def sol(e, n):
        k = own.get((int((e - GX0) // 100), int((n - GY0) // 100)))
        if k is None: assert "APERCU" in os.environ; return 0.           # aperçu partiel : quartier absent
        b = S[k]['box']; H = S[k]['H']; u, v = (e - b[0]) / STEP, (n - b[1]) / STEP; i, j = int(u), int(v); u -= i; v -= j; return float((H[j, i] * (1 - u) + H[j, i + 1] * u) * (1 - v) + (H[j + 1, i] * (1 - u) + H[j + 1, i + 1] * u) * v)
    for o in navettes([t['P'] - (OX, OY) for t in T]):
        for nm in ('start', 'end'):
            for q in o[nm]:
                g = LineString(q['p'] + (OX, OY)); s = np.linspace(0, g.length, int(g.length / 2) + 1); P = np.array([g.interpolate(x).coords[0] for x in s]); z = []
                for p in P: d = [l.distance(shapely.Point(p)) for l in LN]; k = int(np.argmin(d)); z.append(float(np.interp(LN[k].project(shapely.Point(p)), T[k]['s'], T[k]['z'])) if d[k] < .4 else sol(*p))
                z = np.array(z); z = np.convolve(np.pad(z, 4, 'edge'), np.ones(9) / 9, 'valid'); w = np.minimum(1, np.abs(s - (s[-1] if nm == 'start' else 0)) / 16); j = float(np.interp(q['s'], T[o['k']]['s'], T[o['k']]['z'])); z += (j - z[-1 if nm == 'start' else 0]) * (1 - w); q['p'] = np.c_[P - (OX, OY), z].round(2).reshape(-1).tolist(); q['s'] = round(q['s'], 2); q['stop'] = round(q['stop'], 2); print('garage', o['k'], nm, round(g.length), 'm, pente max', round(100 * float(np.abs(np.diff(z) / 2).max()), 1), '%')
        R.append(dict(start=o['start'], end=o['end']))
    return dict(ways=R, zones=[[a - OX, b - OY, c - OX, d - OY] for a, b, c, d in GARAGE.values()])
def reunion(OUT):
    os.makedirs(OUT, exist_ok=True); [os.remove(f'{OUT}/{f}') for f in os.listdir(OUT) if f.startswith(('tuiles', 'jour_', 'nuit_')) or f in ('nuit.bin', 'height.bin', 'index.json', 'walls.bin', 'bake.png', 'bakesun.png', 'nuit.png', 'nuitlamp.png', 'surf.png', 'map.jpg')]
    S = {k: pickle.load(open(f'{PK}{k}.pkl', 'rb')) for k in SECTORS if os.path.exists(f'{PK}{k}.pkl') and k in os.environ.get('APERCU', k).split()}; print('secteurs', *S); U = shapely.union_all([zone_of(k) for k in S]); A0, B0 = GX0 + 100 * I0, GY0 + 100 * J0
    cells = [(tuple(c), k) for k in S for c in S[k]['cells']]; pg = {c: n for n, (c, _) in enumerate(cells)}; NP = int(np.ceil(np.sqrt(len(cells)))); PX = 102; atl = {k: np.zeros((NP * PX, NP * PX, 4), 'u1') for k in ('day', 'night')}; HP = np.zeros((len(cells), 51 * 51), 'i2'); SF = np.zeros((NP * 100, NP * 100), 'u1')
    canv = {k: np.zeros((GH * 100, GW * 100, 4), 'u1') for k in atl}
    for k, q in S.items():
        x, y = q['box'][0] - A0, q['box'][1] - B0
        for i, j in q['cells']:
            a, b = (i - I0) * 100, (j - J0) * 100
            for l in atl: canv[l][b:b + 100, a:a + 100] = q[l][b - y:b - y + 100, a - x:a - x + 100]
    for n, ((i, j), k) in enumerate(cells):
        q = S[k]; x, y = q['box'][0] - A0, q['box'][1] - B0; a, b = (i - I0) * 100, (j - J0) * 100; u, v = n % NP, n // NP; SF[v * 100:v * 100 + 100, u * 100:u * 100 + 100] = q['surf'][b - y:b - y + 100, a - x:a - x + 100]; HP[n] = np.round(q['H'][(b - y) // 2:(b - y) // 2 + 51, (a - x) // 2:(a - x) // 2 + 51] * 200).astype('i2').reshape(-1)
        for l in atl:
            p = np.pad(canv[l][b:b + 100, a:a + 100], ((1, 1), (1, 1), (0, 0)), 'edge')
            if (i - 1, j) in pg: p[1:-1, 0] = canv[l][b:b + 100, a - 1]
            if (i + 1, j) in pg: p[1:-1, -1] = canv[l][b:b + 100, a + 100]
            if (i, j - 1) in pg: p[0, 1:-1] = canv[l][b - 1, a:a + 100]
            if (i, j + 1) in pg: p[-1, 1:-1] = canv[l][b + 100, a:a + 100]
            atl[l][v * PX:v * PX + PX, u * PX:u * PX + PX] = p
    for l, f in (('day', 'sol_jour'), ('night', 'sol_nuit')): cv2.imwrite(f'{OUT}/{f}.webp', atl[l][..., [2, 1, 0]], [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(f'{OUT}/{f}_a.webp', atl[l][..., 3], [cv2.IMWRITE_WEBP_QUALITY, 85])
    d = HP.astype('i4').reshape(-1, 51, 51); d[:, 1:] -= d[:, :-1].copy(); d[:, :, 1:] -= d[:, :, :-1].copy(); open(f'{OUT}/relief.bin', 'wb').write(gz(planes(zigzag(d).reshape(-1, 1)))); cv2.imwrite(f'{OUT}/surf.png', SF, [cv2.IMWRITE_PNG_COMPRESSION, 9]); reel = lambda a, f: open(f'{OUT}/{f}', 'wb').write(gz(planes(a.astype('f4'))))
    # lots : blocs de 3 × 3 carrés d'un même secteur
    lots = {}; CKS = []; from multiprocessing import Pool
    J = [(k, c, (*S[k]['chunks'][c], (HP[pg[c]] / 200).astype('f4') if c in pg else None)) for k in S for c in S[k]['chunks']]; raw = sum(len(a[1]) + len(a[2]) for *_, a in J)
    with Pool(4) as p: Z = p.map(tuile, [a for *_, a in J], chunksize=8)
    print('tuiles allégées', round(raw / 1e6, 1), '→', round(sum(len(a) + len(b) for a, b in Z) / 1e6, 1), 'Mo', flush=True)
    for (k, (i, j), (r, *_)), (a, b) in zip(J, Z): lots.setdefault((list(S).index(k), i // 3, j // 3), []).append((r, a, b))
    L = sorted(lots); small = []
    def flush(g):
        D_, N_ = bytearray(), bytearray(); n = flush.n
        for r, a, b in g: r['o'] = [n, len(D_), len(a)]; r['k'] = [len(N_), len(b)]; D_ += a; N_ += b; CKS.append(r)
        flush.h.update(D_); flush.h.update(N_); open(f'{OUT}/jour_{n}.bin', 'wb').write(D_); open(f'{OUT}/nuit_{n}.bin', 'wb').write(N_); flush.n += 1; flush.t += len(D_) + len(N_)
    import hashlib; flush.h = hashlib.sha1(); flush.n = flush.t = 0; cur, cs = [], None
    for q in L:                                                                                # les petits blocs voisins se regroupent
        sz = sum(len(a) for _, a, _ in lots[q])
        if cur and (cs != q[0] or sum(len(a) for _, a, _ in cur) + sz > 2.2e6): flush(cur); cur = []
        cur += lots[q]; cs = q[0]
    flush(cur); TAG = flush.h.hexdigest()[:6]                                                    # le nom porte l'empreinte : un ancien lot gardé en cache ne se mélange jamais à un nouvel index
    for n in range(flush.n): [os.rename(f'{OUT}/{f}_{n}.bin', f'{OUT}/{f}_{TAG}_{n}.bin') for f in ('jour', 'nuit')]
    PD = list({d['id']: d for k in S for d in S[k]['land'].get('pdecks', [])}.values())
    # rues uniques, coupées au bord de la zone
    seen, net = set(), []
    for k in S:
        for r in S[k]['roads']:
            if r['id'] in seen or not r['g'].intersects(U): continue
            seen.add(r['id'])
            for l in shapely.get_parts(shapely.line_merge(r['g'].intersection(U.buffer(-3)))):
                if l.geom_type != 'LineString' or l.length < 3: continue
                c = np.asarray(l.coords); c = c if r['g'].project(shapely.Point(c[0])) <= r['g'].project(shapely.Point(c[-1])) else c[::-1]; net.append(dict(p=np.round(c - (OX, OY), 2).tolist(), w=round(r['w'], 2), n=r['n'], o=r['o'], h=r['h'], s=r['s']))
    F = shapely.union_all([shapely.make_valid(f) for k in S for f in S[k]['foot'] if not f.is_empty], grid_size=1e-3); F = F.difference(vides()); FU = F.buffer(.02).simplify(.15).intersection(U.buffer(40)); W = []
    for p in shapely.get_parts(FU):
        if p.geom_type != 'Polygon': continue
        for r in [p.exterior] + list(p.interiors): q = np.asarray(r.coords) - (OX, OY); W += np.c_[q[:-1], q[1:], np.zeros(len(q) - 1)].tolist()
    W += [[*q[:4], 1] for k in S for q in S[k]['land']['col']]; W = np.array(W, 'f4'); CR = shapely.union_all([shapely.make_valid(r['g'].buffer(min(r['w'] / 2, 1.9), cap_style='flat')) for k in S for r in S[k]['roads'] if r['h'] not in ('service', 'living_street')], grid_size=1e-3); shapely.prepare(CR); OUTB = U.buffer(-3); shapely.prepare(OUTB)
    ls = shapely.linestrings(np.stack([W[:, :2], W[:, 2:4]], 1).astype('f8') + (OX, OY)); hit = shapely.intersects(CR, ls) & shapely.intersects(OUTB, ls); dk = shapely.union_all([LineString([np.array(d['a']) + (OX, OY), np.array(d['a']) + np.array(d['u']) * d['L'] + (OX, OY)]).buffer(d['half'] + .3, cap_style='flat') for k in S for d in S[k]['land']['decks']]); dk = shapely.union_all([dk] + [shapely.Polygon(np.array(o)[:, :2] + (OX, OY)).buffer(.3) for d in PD for o in d['out'][:1]]); hit &= ~(shapely.intersects(dk, ls) & (W[:, 4] == 1)); print('murs retirés des chaussées', int(hit.sum()), '/', len(W)); W[hit & (W[:, 4] == 0), 4] = 2; W = W[~hit | (W[:, 4] == 2)]; reel(W, 'walls.bin')
    reel(np.concatenate([S[k]['trees'] for k in S]), 'trees.bin'); PR = np.concatenate([S[k]['props'] for k in S]).astype('f4'); RT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.json')))
    ax = shapely.union_all([r['g'] for k in S for r in S[k]['roads'] if r['h'] not in ('service', 'living_street')]); shapely.prepare(ax); rt = shapely.MultiLineString([np.array(q) + (OX, OY) for q in RT]); shapely.prepare(rt); pt = shapely.points(PR[:, 1:3].astype('f8') + (OX, OY)); lg = 1.5 * np.c_[np.cos(PR[:, 4]), np.sin(PR[:, 4])]; c0 = PR[:, 1:3].astype('f8') + (OX, OY); vo = shapely.linestrings(np.stack([c0 - lg, c0 + lg], 1)); no = (PR[:, 0] == 8) & (shapely.dwithin(ax, vo, 2.25) | shapely.dwithin(rt, vo, 3.0)); print('voitures garées retirées des voies', int(no.sum()), '/', int((PR[:, 0] == 8).sum())); reel(PR[~no], 'props.bin')
    IDX = dict(tag=TAG, chunks=CKS, sun=(s0 := next(iter(S.values())))['sun'], yaw=s0['yaw'], origin=[OX, OY, OZ], grid=[LX + 100 * I0, LY + 100 * J0, GW, GH], cells=[[i - I0, j - J0] for (i, j), _ in cells], atlas=NP, step=STEP, lots=flush.n, decks=[dict(d, n=NAMES[k][i]) for k in S for i, d in enumerate(S[k]['land']['decks'])], net=net, pdecks=PD, line=ligne(S), nav=nav(S), signs=[q for k in S for q in S[k]['land'].get('signs', [])], walk=[w for k in S for w in S[k]['walk']], route=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.json'))))
    # plan de l'interface : une page de 80 px par carré
    M = 80; im = np.zeros((NP * M, NP * M, 3), 'u1'); im[:] = (30, 27, 24); pal = {1: (78, 74, 70), 2: (88, 82, 74), 3: (58, 54, 50), 4: (46, 62, 44), 5: (38, 54, 36), 6: (110, 82, 52)}; ft = [p for p in shapely.get_parts(F) if p.geom_type == 'Polygon']; tr = shapely.STRtree(ft)
    for n, ((i, j), k) in enumerate(cells):
        u, v = n % NP, n // NP; s = SF[v * 100:v * 100 + 100, u * 100:u * 100 + 100][::-1]; t = np.zeros((100, 100, 3), 'u1'); t[:] = (30, 27, 24); x, y = GX0 + 100 * i, GY0 + 100 * j
        for a, c in pal.items(): t[s == a] = c
        t = cv2.resize(t, (M, M), interpolation=cv2.INTER_LINEAR); f = lambda q: np.round(np.c_[q[:, 0] - x, y + 100 - q[:, 1]] * M / 100 * 16).astype('i4')
        for d in [d for q in S for d in S[q]['land']['decks']]: a = np.array(d['a']) + (OX, OY); q = f(np.array([a, a + np.array(d['u']) * d['L']])); cv2.line(t, tuple(map(int, q[0])), tuple(map(int, q[1])), (120, 114, 108), int(d['half'] * 2 * M / 100), cv2.LINE_AA, 4)
        for d in PD: q = np.array(d['out'][0])[:, :2] + (OX, OY); (q[:, 0].max() > x and q[:, 0].min() < x + 100 and q[:, 1].max() > y and q[:, 1].min() < y + 100) and cv2.fillPoly(t, [f(q)], (120, 114, 108), cv2.LINE_AA, 4)
        for p in tr.query(box(x, y, x + 100, y + 100), 'intersects'): cv2.fillPoly(t, [f(np.asarray(ft[p].exterior.coords))], (112, 104, 98), cv2.LINE_AA, 4)
        im[v * M:v * M + M, u * M:u * M + M] = t
    cv2.imwrite(f'{OUT}/plan.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 85]); open(f'{OUT}/monde.bin', 'wb').write(gz(json.dumps(IDX, separators=(',', ':')).encode()))
    print(len(CKS), 'tuiles', flush.n, 'lots', round(flush.t / 1e6, 1), 'Mo', len(cells), 'carrés', len(net), 'rues', len(W), 'murs', sum(m['n'] for c in CKS for m in c['m']), 'sommets', {f: os.path.getsize(f'{OUT}/{f}') // 1024 for f in ('monde.bin', 'sol_jour.webp', 'sol_nuit.webp', 'sol_nuit_a.webp', 'relief.bin', 'surf.png', 'plan.jpg', 'walls.bin', 'trees.bin', 'props.bin')})
if __name__ == '__main__': secteur() if sys.argv[1] == 'secteur' else reunion(sys.argv[2])
