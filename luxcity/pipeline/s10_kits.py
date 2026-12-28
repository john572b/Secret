"""Objets instanciables : voiture (CarConcept, Khronos, CC BY 4.0), mobilier Poly Haven (CC0), tram, feux, parasols modélisés ici."""
import bpy, numpy as np, json, gzip, sys, math, mathutils
from common import *
O = sys.argv[1]; K = {}; S = D + 'src/'
def arrays(objs, color, up=True, dec=None, tex=None, xf=None):
    """Fusionne des objets Blender en tableaux ; color(mat) → (rgb linéaire, rugosité, métal, émission, peinture)."""
    P, N, C, M, I = [], [], [], [], []; n = 0; dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        r = dec(o) if callable(dec) else dec; md = None
        if r and r < 1: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = r; dg = bpy.context.evaluated_depsgraph_get()
        e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); nt = len(m.loop_triangles)
        if nt:
            w = np.array(o.matrix_world); v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3); L_ = np.empty(nt * 3, 'i4'); m.loop_triangles.foreach_get('loops', L_); lv = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', lv); cn = np.empty(len(m.loops) * 3, 'f4'); m.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); mi = np.empty(nt, 'i4'); m.loop_triangles.foreach_get('material_index', mi); p = v[lv[L_]] @ w[:3, :3].T + w[:3, 3]; q = cn[L_] @ np.linalg.inv(w[:3, :3]); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); sl = [s.material for s in o.material_slots] or [None]; cc = np.empty((nt * 3, 8)); uv = None
            if m.uv_layers: uv = np.empty(len(m.loops) * 2, 'f4'); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[L_]
            for k in np.unique(mi):
                s = np.repeat(mi == k, 3); mt = sl[min(k, len(sl) - 1)]; c = color(mt.name if mt else '', o.name); cc[s, :3] = c[0]; cc[s, 3:8] = [c[1], c[2], c[3], c[4], 0]
                if tex and uv is not None and mt and (im := tex(mt)) is not None: h, w_ = im.shape[:2]; u = uv[s]; cc[s, :3] = im[(np.floor((u[:, 1] % 1) * h).astype(int)) % h, (np.floor((u[:, 0] % 1) * w_).astype(int)) % w_] * c[0]
            P.append(p); N.append(q); C.append(cc); n += nt * 3
        e.to_mesh_clear()
        if md: o.modifiers.remove(md)
    return np.concatenate(P), np.concatenate(N), np.concatenate(C)
def put(name, P, N, C, lod=None):
    enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
    P = np.asarray(P, 'f4')[:, [0, 2, 1]] * (1, 1, -1); N = np.asarray(N)[:, [0, 2, 1]] * (1, 1, -1); n8 = np.c_[np.round(N * 127), 0 * N[:, 0]].astype('i1'); c8 = np.c_[np.clip(enc(np.clip(C[:, :3], 0, 1)) * 255 + .5, 0, 255), np.clip(C[:, 3] * 255, 0, 255)].astype('u1'); m8 = np.clip(C[:, 4:8] * 255, 0, 255).astype('u1')
    row = np.concatenate([np.ascontiguousarray(np.round(P, 4).astype('f4')).view('u1').reshape(len(P), 12), n8.view('u1'), c8, m8], 1); u, f, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); o = np.argsort(f); rk = np.empty(len(u), 'i8'); rk[o] = np.arange(len(u)); u = u[o]; I = rk[inv.reshape(-1)]; t = I.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; K[name] = (u, t.reshape(-1)); print(name, len(u), len(t), 'bbox', P.min(0).round(2).tolist(), P.max(0).round(2).tolist(), flush=True)
def geo(name, G): m = G.merged(); i = m['I']; mt = np.where(m['M'] == L['metal'], .85, 0.); C = np.c_[m['C'][:, :3], m['C'][:, 3], mt, 0 * mt, 0 * mt, 0 * mt]; put(name, m['P'][i], m['N'][i], C[i])
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def img(m):
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links) and n.image.size[0]:
            if n.image.name not in IM: w, h = n.image.size; a = np.empty(w * h * 4, 'f4'); n.image.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3]; IM[n.image.name] = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) if n.image.colorspace_settings.name == 'sRGB' else a
            return IM[n.image.name]
IM = {}
# --- voiture
reset(); bpy.ops.import_scene.gltf(filepath=S + 'CarConcept.glb'); ob = [o for o in bpy.data.objects if o.type == 'MESH']; W4 = np.array([1, 1, 1.])
def carcol(m, o):
    t = {'Paint 1': (W4, .32, .35, 0, 1), 'Paint 2': (W4 * .012, .35, .2, 0, 0), 'Glass': (W4 * .008, .03, .0, 0, 0), 'Tire': (W4 * .012, .85, 0, 0, 0), 'Rim1': (W4 * .55, .25, 1, 0, 0), 'Rim2': (W4 * .03, .35, .8, 0, 0), 'Disc': (W4 * .4, .35, 1, 0, 0), 'Brakelight': (np.array([.75, .012, .01]), .2, 0, .06, 0), 'Brake': (np.array([.6, .02, .01]), .4, 0, 0, 0), 'Headlight': (np.array([1., .96, .88]), .1, 0, .35, 0), 'Signallight': (np.array([.9, .30, .02]), .2, 0, .02, 0), 'Interior 1': (W4 * .02, .8, 0, 0, 0), 'Interior 2': (W4 * .05, .8, 0, 0, 0), 'Interior 3': (np.array([.25, .03, .03]), .6, 0, 0, 0), 'License': (W4 * .7, .5, 0, 0, 0), 'Mirror': (W4 * .8, .03, 1, 0, 0), 'Hardware': (W4 * .3, .3, 1, 0, 0), 'Mechanical': (W4 * .06, .5, .7, 0, 0), 'Dashboard': (W4 * .02, .6, 0, 0, 0), 'Panel': (W4 * .02, .5, .2, 0, 0), 'Floormat': (W4 * .02, .95, 0, 0, 0)}
    for k, v in t.items():
        if m.startswith(k): return v
    return (W4 * .03, .6, 0, 0, 0)
wheels = {k: [o for o in ob if (lambda q=o: any(q.name.startswith(z) for z in (k,)) or (q.parent and q.parent.name.startswith(k)))()] for k in ('WheelFrontL', 'WheelFrontR', 'WheelRearL', 'WheelRearR')}; allw = [o for v in wheels.values() for o in v]; print({k: [o.name for o in v] for k, v in wheels.items()})
ctr = {k: sum((np.array(o.matrix_world @ mathutils.Vector(c)) for o in v for c in o.bound_box), np.zeros(3)) / (8 * len(v)) for k, v in wheels.items() if v}; print({k: c.round(3).tolist() for k, c in ctr.items()}); body = [o for o in ob if o not in allw and o.name != 'Axles']; glass = [o for o in body if any(s.material and s.material.name.startswith('Glass') for s in o.material_slots)]
P, N, C = arrays([o for o in body if o not in glass], carcol); put('car_body', P, N, C); P, N, C = arrays(glass, carcol); put('car_glass', P, N, C)
if ctr: P, N, C = arrays(wheels['WheelRearL'], carcol); w0 = (P.min(0) + P.max(0)) / 2; put('car_wheel', P - w0, N, C); print('moyeu', w0)
ext = [o for o in ob if not o.name.startswith(('Interior', 'Engine', 'BodyHoodInterior', 'BodyHoodUnder', 'BodyWindshieldWipers')) or o.name == 'InteriorFloor']
for nm, tgt in (('parked0', 16000), ('parked1', 2200)):
    tot = sum(len(o.data.loops) / 3 for o in ext); P, N, C = arrays(ext, carcol, dec=min(1, tgt / tot)); put(nm, P, N, C)
np.save(D + 'carctr.npy', np.array([ctr[k] for k in ('WheelFrontL', 'WheelFrontR', 'WheelRearL', 'WheelRearR')]))
# --- Poly Haven
def ph(m, name, sel=None, dec=1, col=None, scale=1):
    reset(); bpy.ops.import_scene.gltf(filepath=f'{S}mod/{m}/{m}.gltf'); q = [o for o in bpy.data.objects if o.type == 'MESH' and (sel is None or sel(o.name))]; IM.clear(); P, N, C = arrays(q, col or (lambda m, o: (W4, .6, 0, 0, 0)), dec=dec, tex=None if col else img); put(name, P * scale, N, C)
iron = lambda m, o: (np.array([1., .72, .38]), .3, 0, .22, 0) if 'bulb' in m.lower() else ((W4 * .5, .1, 0, 0, 0) if 'glass' in m.lower() else (np.array([.012, .016, .016]), .42, .6, 0, 0))
ph('street_lamp_01', 'lantern0', dec=.35, col=iron); ph('street_lamp_01', 'lantern1', dec=.05, col=iron); ph('outdoor_table_chair_set_01', 'table0', dec=.5); ph('outdoor_table_chair_set_01', 'table1', dec=.08); ph('modular_street_seating', 'seat_raw', sel=lambda n: n in ('seat', 'seat_back', 'legs_double')); ph('planter_box_01', 'planter', dec=.12)
# --- modèles maison
IR, ZN, WD = srgb('#23282a'), srgb('#8d9296'), srgb('#8a5a35')
G = Geo(); G.lathe([0, 0, 0], [(.13, 0), (.13, .9), (.085, 1.0), (.055, 7.6), (0, 7.62)], L['metal'], IR, 10, .45); a = np.linspace(0, 1, 8); pts = [(0 + 1.75 * t, 7.3 + .75 * math.sin(t * 1.5)) for t in a]
for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]): d = np.array([x1 - x0, 0, z1 - z0]) / 2; n = np.array([-d[2], 0, d[0]]) / np.linalg.norm(d); G.box([(x0 + x1) / 2 - n[0] * .035, 0, (z0 + z1) / 2 - n[2] * .035], d, [0, .035, 0], n * .07, L['metal'], IR, .45)
G.box([2.05, 0, 7.98], [.42, 0, 0], [0, .15, 0], [0, 0, .09], L['metal'], IR, .4); geo('mast', G)
G = Geo(); G.lathe([0, 0, 0], [(.10, 0), (.10, .12), (.075, .16), (.07, .82), (.095, .86), (.095, .93), (.05, 1.0), (0, 1.02)], L['metal'], IR, 12, .45); geo('bollard', G)
G = Geo(); G.lathe([0, 0, 0], [(.2, 0), (.22, .1), (.24, .85), (.26, .87), (.26, .92), (.1, 1.0), (0, 1.0)], L['metal'], srgb('#3a4144'), 14, .5); geo('bin', G)
G = Geo(); G.lathe([0, 0, 0], [(.28, 0), (.28, .07), (.03, .1), (.025, 2.55), (0, 2.6)], L['metal'], srgb('#7a5636'), 8, .5); m0 = G.merged(); c = []; seg = 8
for i in range(seg): a0, a1 = (i + .0) / seg * 2 * math.pi, (i + 1) / seg * 2 * math.pi; e = lambda a, r, z: np.array([r * math.cos(a), r * math.sin(a), z]); c += [(e(a0, 1.75, 2.12), e(a1, 1.75, 2.12), e(a0, 0, 2.62)), (e(a0, 0, 2.60), e(a1, 1.75, 2.10), e(a0, 1.75, 2.10)), (e(a0, 1.75, 1.93), e(a1, 1.75, 1.93), e(a1, 1.75, 2.12)), (e(a0, 1.75, 1.93), e(a1, 1.75, 2.12), e(a0, 1.75, 2.12))]
P2 = np.array(c).reshape(-1, 3); n = np.repeat(np.cross(P2[1::3] - P2[::3], P2[2::3] - P2[::3]), 3, 0); n /= np.linalg.norm(n, axis=1, keepdims=True); C2 = np.tile([1, 1, 1, .9, 0, 0, 1, 0], (len(P2), 1)); i = m0['I']; C1 = np.c_[m0['C'][i], np.tile([.3, 0, 0, 0], (len(i), 1))]; put('parasol', np.concatenate([m0['P'][i], P2]), np.concatenate([m0['N'][i], n]), np.concatenate([C1, C2]).astype('f8'))
def lights(G, x, y, z, d, on):
    G.box([x, y, z], [.13, 0, 0], [0, .15, 0], [0, 0, .86], L['metal'], srgb('#17191a'), .5); out = []
    for k, col in enumerate(('#19e08a', '#ffab1f', '#ff2a1c')):
        o = np.array([x + d * .13, y, z + .15 + k * .28]); a = np.arange(13) / 12 * 2 * math.pi; ring = np.stack([0 * a + .012 * d, .095 * np.cos(a), .095 * np.sin(a)], -1) + o; out += [([o + [.012 * d, 0, 0], ring[j], ring[j + 1]], srgb(col) * (1 if k == on else .06), .55 if k == on else 0) for j in range(12)]; [G.quad(o + [0, .11 * math.cos(p), .11 * math.sin(p)], o + [.16 * d, .11 * math.cos(p), .11 * math.sin(p)], o + [.16 * d, .11 * math.cos(q), .11 * math.sin(q)], o + [0, .11 * math.cos(q), .11 * math.sin(q)], L['metal'], srgb('#101112')) for p, q in zip(np.linspace(.0, math.pi, 7)[:-1], np.linspace(.0, math.pi, 7)[1:])]
    return out
for on, nm in ((0, 'signal_g'), (2, 'signal_r')):
    G = Geo(); G.lathe([0, 0, 0], [(.09, 0), (.09, .3), (.055, .35), (.055, 3.4), (0, 3.42)], L['metal'], srgb('#8b9093'), 10, .5); T = lights(G, .1, 0, 2.35, 1, on); m = G.merged(); i = m['I']; mt = np.where(m['M'] == L['metal'], .5, 0.); C = np.c_[m['C'][:, :3], m['C'][:, 3], mt, 0 * mt, 0 * mt, 0 * mt][i]; P3 = np.array([t[0] for t in T]).reshape(-1, 3); put(nm, np.concatenate([m['P'][i], P3]), np.concatenate([m['N'][i], np.tile([1., 0, 0], (len(P3), 1))]), np.concatenate([C, np.repeat([[*t[1], .3, 0, t[2], 0, 0] for t in T], 3, 0)]))
# banc : lattes et piètement
G = Geo()
for k in range(4): G.box([-.19 + k * .125, 0, .43], [.05, 0, 0], [0, .9, 0], [0, 0, .035], L['ashlar'], WD, .6)
for k in range(3): G.box([-.27 - k * .035, 0, .56 + k * .12], [.016, 0, 0], [0, .9, 0], [0, 0, .09], L['ashlar'], WD, .6)
for y in (-.7, .7): G.box([-.03, y, 0], [.2, 0, 0], [0, .03, 0], [0, 0, .43], L['metal'], IR, .5); G.box([-.3, y, .4], [.02, 0, 0], [0, .03, 0], [0, 0, .5], L['metal'], IR, .5)
geo('bench', G)
# --- tram : sept caisses, livrée claire à bandeau vitré, inspiré des rames urbaines de la ville
def tram():
    G = Geo(); GL = []; W, HT = 1.325, 3.35; prof = [(1.18, .28), (1.30, .42), (1.325, .95), (1.325, 1.02), (1.29, 2.55), (1.26, 2.75), (1.05, 3.12), (.62, 3.30), (0, 3.34)]; WH, DK, BL = srgb('#dfe3e4'), srgb('#0d0f12'), srgb('#16181c')
    def ring(x, sx, sz, dx=0): return [np.array([x + dx * (z / 3.3), y * sx, .28 + (z - .28) * sz]) for y, z in prof] + [np.array([x + dx * (z / 3.3), -y * sx, .28 + (z - .28) * sz]) for y, z in prof[-2::-1]]
    Ls = [(-22.6, -16.4), (-15.9, -9.6), (-9.1, -2.9), (-2.4, 2.4 + .5), (3.4, 9.6), (10.1, 16.0), (16.4, 22.6)]
    for q, (a, b) in enumerate(Ls):
        st = [(a, 1, 1), (b, 1, 1)]
        if q == 0: st = [(a, .62, .72), (a + .5, .84, .90), (a + 1.3, .96, .985), (a + 2.4, 1, 1), (b, 1, 1)]
        if q == 6: st = [(a, 1, 1), (b - 2.4, 1, 1), (b - 1.3, .96, .985), (b - .5, .84, .90), (b, .62, .72)]
        rs = [ring(x, s, z) for x, s, z in st]; n = len(rs[0])
        for u in range(len(rs) - 1):
            for k in range(n - 1):
                z = (rs[u][k][2] + rs[u][k + 1][2]) / 2; nose = (q == 0 and u < 2) or (q == 6 and u > 1); band = 1.02 < z < 2.6; col, ro = (DK, .06) if band else ((BL, .3) if z < .4 or z > 3.05 else (WH, .28)); G.quad(rs[u][k], rs[u][k + 1], rs[u + 1][k + 1], rs[u + 1][k], L['ashlar'], col, None, ro)
        for r_, sgn in ((rs[0], 1), (rs[-1], -1)): c = np.mean(r_, 0); [G.add([c, r_[k], r_[k + 1]], [-sgn, 0, 0], [(0, 0)] * 3, L['ashlar'], DK if q in (0, 6) and (r_ is (rs[0] if q == 0 else rs[-1])) else BL, [0, 1, 2], .12) for k in range(n - 1)]
        if q in (1, 3, 5): G.box([(a + b) / 2, 0, 3.28], [2.1, 0, 0], [0, .85, 0], [0, 0, .34], L['metal'], srgb('#b9bdc0'), .4)
        for sg in (-1, 1):
            for x in np.arange(a + 1.1, b - .8, 2.5) if q % 2 == 0 else [(a + b) / 2]: G.box([x, sg * 1.322, .36], [.012, 0, 0], [0, .012, 0], [0, 0, 2.3], L['metal'], BL, .4)
        if q < 6: G.box([b + .25, 0, .4], [.27, 0, 0], [0, 1.16, 0], [0, 0, 2.75], L['ashlar'], srgb('#1b1c1e'), .8)
        if q % 2 == 0: G.box([(a + b) / 2, 0, .06], [1.5, 0, 0], [0, 1.1, 0], [0, 0, .4], L['ashlar'], srgb('#121315'), .7)
    for e in (-1, 1):
        for y in (-.62, .62): G.box([e * 22.52, y, .92], [.08, 0, 0], [0, .16, 0], [0, 0, .1], L['paint'], srgb('#fff4dc'), .1)
    return G
G = tram(); m = G.merged(); i = m['I']; e = np.where(m['M'] == L['paint'], .5, 0.); put('tram', m['P'][i], m['N'][i], np.c_[m['C'][:, :3], m['C'][:, 3], np.where(m['M'] == L['metal'], .7, 0), e, 0 * e, 0 * e][i])
B = bytearray(); J = {}
from s8_planes import planes
for k, (u, i) in K.items(): o = len(B); B += planes(u); p = len(B); d = i.astype('i8').copy(); d[1:] -= i[:-1]; B += planes(((d << 1) ^ (d >> 63)).astype('u4')[:, None]); J[k] = dict(n=len(u), i=len(i), v=o, x=p)
J['ctr'] = np.load(D + 'carctr.npy')[:, [0, 2, 1]].__mul__((1, 1, -1)).tolist(); open(f'{O}/kit.bin', 'wb').write(gzip.compress(bytes(B), 9, mtime=0)); json.dump(J, open(f'{O}/kit.json', 'w')); print(len(gzip.compress(bytes(B))) // 1024, 'ko')
