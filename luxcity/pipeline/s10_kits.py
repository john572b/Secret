"""Objets instanciables : voitures, passants et mobilier modélisés ici, plus quelques pièces Poly Haven (CC0)."""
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
W4 = np.array([1, 1, 1.])
# --- MINI JCW Aceman (s12) et vie de la rue (s13), modélisés ici
A = np.load(D + 'aceman.npz')
for k in ('body', 'glass', 'wheel', 'steer'): put('car_' + k, *(A[f'{k}_{c}'] for c in 'PNC'))
def light(name, P, N, C, tgt):
    """Copie allégée, soudée par position : sert d'ombre portée."""
    reset(); u, i = np.unique(np.round(P, 4), axis=0, return_inverse=True); t = i.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; m = bpy.data.meshes.new('l'); m.from_pydata(u.tolist(), [], t.tolist()); o = bpy.data.objects.new('l', m); bpy.context.collection.objects.link(o); put(name, *arrays([o], lambda m, o: (W4 * .05, .6, 0, 0, 0), dec=tgt / len(t)))
light('car_shade', A['body_P'], A['body_N'], A['body_C'], 14000)
R = np.load(D + 'rues.npz')
for k in sorted({n[:-2] for n in R.files}):
    if not (len(k) == 5 and k[:3] == 'car') and k in ('basket', 'statue') or k[:3] == 'ped': put(k, *(R[f'{k}_{c}'] for c in 'PNC'))
# --- Poly Haven
def ph(m, name, sel=None, dec=1, col=None, scale=1):
    reset(); bpy.ops.import_scene.gltf(filepath=f'{S}mod/{m}/{m}.gltf'); q = [o for o in bpy.data.objects if o.type == 'MESH' and (sel is None or sel(o.name))]; IM.clear(); P, N, C = arrays(q, col or (lambda m, o: (W4, .6, 0, 0, 0)), dec=dec, tex=None if col else img); put(name, P * scale, N, C)
iron = lambda m, o: (np.array([1., .72, .38]), .3, 0, .22, 0) if 'bulb' in m.lower() else ((W4 * .5, .1, 0, 0, 0) if 'glass' in m.lower() else (np.array([.012, .016, .016]), .42, .6, 0, 0))
ph('street_lamp_01', 'lantern0', dec=.35, col=iron); ph('street_lamp_01', 'lantern1', dec=.05, col=iron); ph('outdoor_table_chair_set_01', 'table0', dec=.5); ph('outdoor_table_chair_set_01', 'table1', dec=.08); ph('modular_street_seating', 'seat_raw', sel=lambda n: n in ('seat', 'seat_back', 'legs_double')); ph('planter_box_01', 'planter', dec=.12)
# --- mobilier urbain (mobilier.py), deux niveaux de détail
from mobilier import tout
for k, v in tout().items(): put(k, *v)
from rame import rame; put('tram', *rame())
from s16_autos import loin; K.update(loin())                   # voitures de prestige vues de loin
B = bytearray(); J = {}
from s8_planes import planes
for k, (u, i) in K.items(): o = len(B); B += planes(u); p = len(B); d = i.astype('i8').copy(); d[1:] -= i[:-1]; B += planes(((d << 1) ^ (d >> 63)).astype('u4')[:, None]); J[k] = dict(n=len(u), i=len(i), v=o, x=p)
t = math.radians(68); X = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]); J['steer'] = (X @ np.array([[-1, 0, 0], [0, -math.cos(t), math.sin(t)], [0, math.sin(t), math.cos(t)]]) @ X.T).round(5).tolist(); J['steerAt'] = [.365, .915, .188]; open(f'{O}/kit.bin', 'wb').write(gzip.compress(bytes(B), 9, mtime=0)); json.dump(J, open(f'{O}/kit.json', 'w')); print(len(gzip.compress(bytes(B))) // 1024, 'ko')
