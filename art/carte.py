"""
Carte de campagne : le royaume en relief sort d'une feuille de parchemin, planté avec les modèles du jeu, rendu par Cycles.
  python art/carte.py [--px 1600] [--ech 48] [--sortie dossier]
Écrit royaume.webp et affiche la position des huit niveaux en % de l'image (à recopier dans StoryMap.svelte).
"""
import json
import math
import os
import struct
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
MODELES = os.path.join(os.path.dirname(ICI), 'packages', 'client', 'public', 'models')
SORTIE = os.path.join(os.path.dirname(ICI), 'packages', 'client', 'public', 'ui')
import bpy
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from art import papier
from art.lib.sculpt import lin, mix, smooth

L, H = 8.0, 5.6  # demi-largeur et demi-profondeur du terrain
PAS = 0.028
PITCH = math.radians(52)
# teinte que la lumière donne à une feuille posée à plat : retirée d'avance pour que la mer ait la couleur du parchemin de l'interface
ECLAIRAGE = (1.10, 1.08, 1.10)
lin_img = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
# niveaux (x vers l'est, y vers le nord)
NIVEAUX = [(-5.9, -2.35), (-4.05, -0.75), (-5.35, 1.35), (-2.05, 0.75), (-0.35, -1.55), (2.15, 0.10), (3.95, 1.75), (5.95, 2.35)]


def glb(nom):
    """relit un modèle écrit par art/lib/glb.py : positions, normales, couleurs, triangles"""
    b = open(os.path.join(MODELES, nom + '.glb'), 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); o0 = 20 + n + 8
    T = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(T[a['componentType']]); k = K[a['type']]
        o = o0 + v.get('byteOffset', 0) + a.get('byteOffset', 0); pas = v.get('byteStride', t.itemsize * k)
        r = np.lib.stride_tricks.as_strided(np.frombuffer(b, t, offset=o, count=(pas * (a['count'] - 1)) // t.itemsize + k), (a['count'], k), (pas, t.itemsize)).astype('f4')
        return r / np.iinfo(t).max if a.get('normalized') else r
    p = j['meshes'][0]['primitives'][0]; A = p['attributes']; nd = next(x for x in j['nodes'] if 'mesh' in x)
    v = acc(A['POSITION'])[:, :3] * np.array(nd.get('scale', [1, 1, 1])) + np.array(nd.get('translation', [0, 0, 0]))
    lum = acc(A['_PART'])[:, 2] / 255 if '_PART' in A else np.zeros(len(v))
    return v, acc(A['NORMAL'])[:, :3], acc(A['COLOR_0'])[:, :3], lum, acc(p['indices']).ravel().astype(int).reshape(-1, 3)


def objet(nom, V, T, C, N=None, E=None, rug=0.75, coat=0.0):
    me = bpy.data.meshes.new(nom); me.from_pydata(V.tolist(), [], T.tolist())
    c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.column_stack([C, np.ones(len(V))]).astype('f4').ravel())
    e = me.attributes.new('lum', 'FLOAT', 'POINT'); e.data.foreach_set('value', (E if E is not None else np.zeros(len(V))).astype('f4'))
    me.shade_smooth()
    if N is not None: me.normals_split_custom_set_from_vertices((N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)).tolist())
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'lum'
    nt.links.new(vc.outputs[0], b.inputs['Base Color']); nt.links.new(vc.outputs[0], b.inputs['Emission Color']); nt.links.new(at.outputs['Fac'], b.inputs['Emission Strength'])
    b.inputs['Roughness'].default_value = rug; b.inputs['Coat Weight'].default_value = coat
    me.materials.append(m); return me


CACHE = {}
def poser(nom, x, y, k, tourne=0.0, z=None):
    if nom not in CACHE:
        v, n, c, e, t = glb(nom); CACHE[nom] = objet(nom, np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), t, c, np.column_stack([n[:, 0], -n[:, 2], n[:, 1]]), e * 1.6, 0.6)
    o = bpy.data.objects.new(nom, CACHE[nom]); bpy.context.scene.collection.objects.link(o)
    o.location = (x, y, (hauteur(x, y) if z is None else z) - 0.02); o.scale = (k, k, k); o.rotation_euler = (0, 0, math.radians(tourne)); return o


def bruit(X, Y, f, seed=0):
    r = np.random.default_rng(seed); s = np.zeros_like(X)
    for i in range(6):
        a = r.uniform(0, 6.28); k = f * (1 + 0.6 * i); s += np.sin((X * math.cos(a) + Y * math.sin(a)) * k + r.uniform(0, 6.28)) / (1 + 0.6 * i)
    return s / 2.6


def lisse(pts, n=26):
    """courbe de Catmull-Rom qui passe par tous les niveaux"""
    p = np.array([2 * np.array(pts[0]) - pts[1], *pts, 2 * np.array(pts[-1]) - pts[-2]]); out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


t0 = time.time(); a = sys.argv; opt = lambda n, d: a[a.index(n) + 1] if n in a else d
bpy.ops.wm.read_factory_settings(use_empty=True)
xs, ys = np.arange(-L - 1.5, L + 1.5, PAS), np.arange(-H - 2.0, H + 3.0, PAS); X, Y = np.meshgrid(xs, ys)
# ---- côte, contrées
cote = (np.abs(X / (L - 0.45)) ** 3.4 + np.abs(Y / (H - 0.8)) ** 3.4) ** (1 / 3.4) + 0.085 * bruit(X, Y, 1.5, 3) + 0.03 * bruit(X, Y, 5, 4)
terre = cote < 1.0
d = np.where(terre, distance_transform_edt(terre), -distance_transform_edt(~terre)) * PAS
route = lisse(NIVEAUX)
dr = np.full(X.shape, 9.0)
for q in route[::1]: dr = np.minimum(dr, np.hypot(X - q[0], Y - q[1]))
onde = 0.85 * bruit(X, Y, 0.8, 8) + 0.30 * bruit(X, Y, 2.4, 17)
marais = smooth(-3.65, -2.65, X + onde - 0.22 * Y)
cendre = smooth(0.75, 1.65, X + onde + 0.30 * Y)
vallee = 1 - np.maximum(marais * (1 - cendre), cendre)
marais = marais * (1 - cendre)
# ---- relief
Z = 0.42 * smooth(-0.05, 0.45, d) - 0.55 * smooth(0.0, -1.2, d)
Z += smooth(0.3, 1.2, d) * (0.10 * bruit(X, Y, 1.3, 1) + 0.05 * bruit(X, Y, 3.2, 2)) * (1 - 0.7 * marais)
mont = smooth(1.5, 3.8, Y) * smooth(0.1, 1.0, d) * smooth(0.35, 1.1, dr)
Z += mont * (0.45 + 0.35 * np.abs(bruit(X, Y, 2.3, 5))) * (0.6 + 0.9 * cendre + 0.1 * vallee)
# volcan de la citadelle
rv = np.hypot(X - 4.75, Y - 3.75); vol = np.maximum(0, 1 - rv / 1.35) ** 1.35 * 1.9; cr = smooth(0.34, 0.16, rv)
Z += vol * (1 - 0.0 * cr) - cr * 0.55
# mares du marais, lave des cendres
mar = np.zeros_like(X)
for (px, py, pr) in ((-1.35, -0.45, 0.42), (-1.75, -2.35, 0.55), (0.55, -2.65, 0.40), (-0.55, 0.85, 0.36), (0.45, 1.95, 0.34), (-2.1, 2.1, 0.30)):
    mar = np.maximum(mar, smooth(pr, pr * 0.62, np.hypot(X - px, (Y - py) * 1.25) + 0.07 * bruit(X, Y, 4.5, 9)))
lav = np.zeros_like(X)
for (px, py, pr) in ((3.55, -1.15, 0.50), (5.55, -0.55, 0.42), (2.35, 2.25, 0.34), (5.45, 1.25, 0.30)):
    lav = np.maximum(lav, smooth(pr, pr * 0.62, np.hypot(X - px, (Y - py) * 1.2) + 0.08 * bruit(X, Y, 4.5, 11)))
cou = lisse([(4.75, 3.45), (4.55, 2.75), (5.05, 2.05), (5.45, 1.25), (5.75, 0.4), (5.55, -0.55)], 18)
for q in cou: lav = np.maximum(lav, smooth(0.13, 0.05, np.hypot(X - q[0], Y - q[1]) + 0.02 * bruit(X, Y, 8, 13)))
lav = np.maximum(lav, cr)
ruis = lisse([(-3.0, 4.6), (-3.35, 3.2), (-2.75, 2.0), (-3.05, 0.2), (-2.45, -1.6), (-2.95, -3.2), (-2.7, -5.0)], 26); riv = np.zeros_like(X)
for q in ruis: riv = np.maximum(riv, smooth(0.20, 0.09, np.hypot(X - q[0], Y - q[1]) + 0.03 * bruit(X, Y, 5, 15)))
eau = np.maximum(mar, riv * (d > 0)); creux = np.maximum(eau, lav * (1 - cr))
ch = smooth(0.185, 0.12, dr + 0.018 * bruit(X, Y, 7, 6)); creux *= 1 - ch
Zl = gaussian_filter(Z, 6); Z = mix(Z, Zl - 0.055, ch); Z -= 0.13 * creux
Z = gaussian_filter(Z, 1.1)
hauteur = lambda x, y: float(map_coordinates(Z, [[(y - ys[0]) / PAS], [(x - xs[0]) / PAS]], order=1)[0])
# ---- couleurs peintes
A = lambda h: np.broadcast_to(lin(h)[None, None], (*X.shape, 3)); m3 = lambda k: k[..., None]
b1, b2 = 0.5 + 0.5 * bruit(X, Y, 1.7, 20), 0.5 + 0.5 * bruit(X, Y, 6.0, 21)
C = mix(A(0x57A83A), A(0x96D24A), m3(np.clip(0.65 * b1 + 0.35 * b2, 0, 1)))
C = mix(C, mix(A(0x3E6B4C), A(0x7E9A52), m3(np.clip(0.6 * b1 + 0.4 * b2, 0, 1))), m3(marais))
C = mix(C, mix(A(0x463A4C), A(0x86707A), m3(np.clip(0.6 * b1 + 0.4 * b2, 0, 1))), m3(cendre))
gy, gx = np.gradient(Z, PAS); pente = np.hypot(gx, gy)
roc = mix(A(0x8C8AA0), A(0xC9C6D2), m3(b2)); C = mix(C, mix(roc, mix(A(0x3A2F40), A(0x6E5B68), m3(b2)), m3(cendre)), m3(smooth(0.75, 1.35, pente) * smooth(0.25, 0.6, d)))
C = mix(C, A(0xFFFFFF), m3(smooth(1.15, 1.35, Z) * vallee))
C = mix(C, mix(A(0xF0D79A), A(0xCDB27A), m3(marais + cendre)), m3(smooth(0.26, 0.10, d)))
C = mix(C, mix(mix(A(0xB98A52), A(0xE8C68A), m3(b2)), A(0xB59A8E), m3(cendre * 0.7)), m3(ch))
C = mix(C, C * 0.62, m3(np.clip(smooth(0.255, 0.185, dr) - ch, 0, 1) * 0.8))
C = mix(C, mix(mix(A(0x57C9EE), A(0x2E8FD8), m3(eau)), A(0x5E8A52), m3(marais * 0.75)), m3(smooth(0.35, 0.6, eau) * (1 - ch)))
C = mix(C, mix(A(0xFF5A1E), A(0xFFC24A), m3(np.clip(b2 * 1.3 - 0.1, 0, 1))), m3(smooth(0.35, 0.6, lav) * (1 - ch)))
# ocre des pentes à l'ombre : occlusion simple par écart au relief lissé
occ = np.clip((gaussian_filter(Z, 9) - Z) * 2.2, 0, 0.5); C = C * m3(1 - occ)
nx = len(xs); ny = len(ys); I = np.arange(nx * ny).reshape(ny, nx)
T = np.concatenate([np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:]], -1).reshape(-1, 3), np.stack([I[:-1, :-1], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 3)])
sol = objet('sol', np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]), T, C.reshape(-1, 3), E=(smooth(0.35, 0.6, lav) * (1 - ch)).ravel() * 1.5, rug=0.8)
bpy.context.scene.collection.objects.link(bpy.data.objects.new('sol', sol))
# ---- la mer est la feuille elle-même : côtes, vagues, rose des vents et serpent dessinés à la plume
def feuille_marine(pas=0.0095):
    x, y = np.arange(xs[0], xs[-1], pas), np.arange(ys[0], ys[-1], pas); gx, gy = np.meshgrid(x, y); h, l = gx.shape
    D = map_coordinates(d, [(gy - ys[0]) / PAS, (gx - xs[0]) / PAS], order=1)
    c = papier.papier(h, l, 77, '#f3e2ba', '#e8d09c', '#c9a468', 0.9)[::-1]
    encre = np.zeros_like(D); plume = lambda q, e: smooth(e + 0.010, e - 0.006, np.abs(q))
    use = lambda f, k: 0.55 + 0.45 * smooth(-0.35, 0.25, bruit(gx, gy, f, k))
    # la côte, puis des traits parallèles de plus en plus légers et espacés
    for q, e, a in ((0.02, 0.026, 0.95), (0.15, 0.012, 0.75), (0.30, 0.010, 0.55), (0.49, 0.009, 0.38), (0.73, 0.008, 0.24)):
        encre = np.maximum(encre, plume(D + q + 0.018 * bruit(gx, gy, 5, 30), e) * a * use(3.0, 31 + int(q * 9)))
    ombre = smooth(-0.55, 0.0, D) * (D < 0.06) * 0.42
    def pose(x0, y0, r): return (gx - x0) / r, (gy - y0) / r / 0.985
    def trace(q, e, a, k):
        nonlocal encre; encre = np.maximum(encre, plume(q * k, e) * a)
    # vaguelettes : deux arches jointes
    r2 = np.random.default_rng(4); mis = []
    for _ in range(3000):
        x0, y0 = r2.uniform(-7.8, 7.8), r2.uniform(-6.6, 6.9)
        if val(d, x0, y0) > -1.05 or any(math.hypot(x0 - a, (y0 - b) * 1.7) < 1.15 for a, b in mis) or math.hypot(x0 + 6.85, y0 + 4.95) < 1.15 or math.hypot(x0 - 1.1, (y0 - 5.5) * 1.5) < 1.5: continue
        mis.append((x0, y0)); u, v = pose(x0, y0, 0.17); f = np.abs(u) < 2.0
        trace(np.where(f, v - np.sqrt(np.maximum(1 - (np.abs(np.abs(u) - 1)) ** 2, 0)) * 0.75, 9), 0.011, 0.55, 0.17)
    # rose des vents
    u, v = pose(-6.85, -4.95, 0.80); R, T = np.hypot(u, v), np.arctan2(v, u)
    for q, e in ((1.0, 0.010), (0.93, 0.006), (0.44, 0.007)): trace(R - q, e, 0.8, 0.80)
    def branche(n, dec, long, large, plein):
        nonlocal encre
        a = (T - dec + np.pi / n) % (2 * np.pi / n) - np.pi / n; px_, py_ = R * np.cos(a), R * np.sin(a); w = large * np.minimum(px_ / (long * 0.22), (long - px_) / (long * 0.78)); dedans = np.abs(py_) < w
        moitie = dedans & (py_ > 0)
        encre = np.maximum(np.where(dedans, 0.10, encre), np.maximum(moitie * plein, np.where(np.abs(np.abs(py_) - w) * 0.8 < 0.010, 0.85, 0) * (px_ > 0) * (px_ < long)))
    branche(4, np.pi / 4, 0.72, 0.11, 0.45); branche(4, 0.0, 1.16, 0.15, 0.85)
    # serpent de mer : trois bosses, une tête, des écailles
    u, v = pose(1.1, 5.38, 0.34)
    for x0, r in ((-2.4, 0.62), (-0.55, 0.88), (1.55, 0.78)):
        q = np.hypot(u - x0, v); a = q - r; corps = (np.abs(a) < 0.22) & (v > 0); encre = np.maximum(encre, corps * 0.22)
        encre = np.maximum(encre, plume(np.where(v > -0.02, np.abs(a) - 0.22, 9) * 0.34, 0.010) * 0.9)
        encre = np.maximum(encre, corps * (a < 0.03) * 0.26 * (np.sin(np.arctan2(v, u - x0) * 26) > 0.1))
        encre = np.maximum(encre, plume(np.where(np.abs(np.abs(u - x0) - r) < 0.52, v + 0.05 + 0.05 * np.sin(u * 14), 9) * 0.34, 0.008) * 0.6)
    t = np.linspace(0, 1, 40); cx, cy_, ce = 3.45 + 0.30 * np.sin(t * 2.6) * -1, t * 1.55, 0.25 - 0.09 * t; q = np.full_like(u, 9.0)
    for a, b, e in zip(cx, cy_, ce): q = np.minimum(q, np.hypot(u - a, v - b) - e)
    q = np.minimum(q, np.hypot((u - 3.62) / 1.5, v - 1.62) - 0.24); q = np.minimum(q, np.maximum(np.hypot((u - 3.13), v - 1.95) - 0.17, -(v - 1.72)))
    q = np.where(v > 0, q, 9); encre = np.maximum(encre, (q < 0) * 0.22); encre = np.maximum(encre, plume(q * 0.34, 0.011) * 0.95); encre = np.maximum(encre, (np.hypot(u - 3.62, v - 1.70) < 0.055) * 1.0)
    c = c * m3(1 - ombre * 0.55); c = mix(c, papier.rvb('#5a3413')[None, None], m3(np.clip(encre, 0, 1) * 0.88))
    return c


val = lambda G, x, y: float(map_coordinates(G, [[(y - ys[0]) / PAS], [(x - xs[0]) / PAS]], order=1)[0])
F_ = feuille_marine() / np.array(ECLAIRAGE); F_ = np.clip(F_, 0, 1)
im = bpy.data.images.new('feuille', F_.shape[1], F_.shape[0], float_buffer=True); im.colorspace_settings.name = 'Non-Color'
im.pixels.foreach_set(np.dstack([lin_img(F_), np.ones(F_.shape[:2])]).astype('f4').ravel())
me = bpy.data.meshes.new('mer'); x0, x1, y0, y1 = xs[0], xs[-1], ys[0], ys[-1]
me.from_pydata([(x0, y0, 0.10), (x1, y0, 0.10), (x1, y1, 0.10), (x0, y1, 0.10)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='uv')
for k, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[k].uv = q
m = bpy.data.materials.new('mer'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = im
nt.links.new(ti.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 1.0; b.inputs['Specular IOR Level'].default_value = 0.0; me.materials.append(m)
bpy.context.scene.collection.objects.link(bpy.data.objects.new('mer', me))

# ---- habitants : lieux d'abord, puis semis
LIEUX = [('castle-vallee-low', -6.02, -0.55, 0.115, 78, 0.95), ('spawn-vallee', -6.35, 2.15, 0.20, 40, 0.7), ('tower-0-1', -4.75, -1.55, 0.26, 20, 0.35), ('tower-1-0', -3.35, -1.35, 0.27, -20, 0.4),
         ('tower-0-0', -4.55, 0.55, 0.25, 0, 0.3), ('spawn-marais', -1.15, 1.95, 0.18, 0, 0.6), ('tower-2-0', -1.15, -1.05, 0.24, 0, 0.3), ('prop-camp', 0.45, -0.85, 0.22, 20, 0.4),
         ('tower-3-0', 1.45, -0.75, 0.26, 0, 0.35), ('spawn-cendre', 3.15, 0.95, 0.19, -20, 0.6), ('castle-cendre-low', 6.12, 3.22, 0.105, -150, 0.85), ('prop-puits', -4.75, -2.65, 0.26, 0, 0.3)]
occupe = [(x, y, r) for _, x, y, _, _, r in LIEUX] + [(x, y, 0.42) for x, y in NIVEAUX]
for n, x, y, k, r, _ in LIEUX:
    try: poser(n, x, y, k, r)
    except Exception as e: print('absent', n, e)
rng = np.random.default_rng(12)
SEMIS = {'v': [('decor-vallee-chene-0', 0.20, 3), ('decor-vallee-chene-1', 0.20, 3), ('decor-vallee-sapin-0', 0.21, 5), ('decor-vallee-buisson-0', 0.20, 2), ('decor-vallee-rocher-0', 0.20, 1), ('decor-vallee-fleurs-0', 0.24, 1)],
         'm': [('decor-marais-saule-0', 0.21, 3), ('decor-marais-arbremort-0', 0.21, 2), ('decor-marais-champignon-0', 0.30, 2), ('decor-marais-champignon-2', 0.30, 2), ('decor-marais-roseaux-0', 0.26, 2), ('decor-marais-rocher-0', 0.22, 1)],
         'c': [('decor-cendre-basalte-0', 0.24, 3), ('decor-cendre-pic-0', 0.25, 4), ('decor-cendre-cristal-0', 0.26, 2), ('decor-cendre-cristal-1', 0.24, 1), ('decor-cendre-arbrecalcine-0', 0.22, 2), ('decor-cendre-rocher-0', 0.24, 1), ('decor-cendre-crane-0', 0.24, 1)]}
pos, essais = [], 0
while len(pos) < 430 and essais < 14000:
    essais += 1; x, y = rng.uniform(-L, L), rng.uniform(-H, H)
    # bosquets : la densité suit un bruit, les clairières restent vides
    if val(d, x, y) < 0.34 or val(dr, x, y) < 0.36 or val(eau, x, y) > 0.05 or val(lav, x, y) > 0.03 or math.sin(x * 1.9 + 1.3) * math.cos(y * 2.3) + 0.35 * rng.uniform(-1, 1) < (-0.25 if y > 1.6 else 0.12): continue
    if math.hypot(x - 4.75, y - 3.75) < 1.1 or any(math.hypot(x - a, y - b) < r for a, b, r in occupe) or any(math.hypot(x - a, y - b) < 0.21 for a, b in pos): continue
    pos.append((x, y)); z = 'c' if val(cendre, x, y) > 0.5 else 'm' if val(marais, x, y) > 0.5 else 'v'
    c = SEMIS[z]; p = np.array([q[2] for q in c], float); n, k, _ = c[rng.choice(len(c), p=p / p.sum())]
    poser(n, x, y, k * rng.uniform(0.85, 1.25), rng.uniform(0, 360))
for q in ((-1.35, -0.45), (-1.75, -2.35), (0.55, -2.65), (-0.55, 0.85)):
    for i in range(3): poser('decor-marais-nenuphar-%d' % (i % 2), q[0] + rng.uniform(-0.2, 0.2), q[1] + rng.uniform(-0.14, 0.14), 0.24, rng.uniform(0, 360))
print(len(pos), 'plantes', round(time.time() - t0, 1), 's')

# ---- lumière de fin d'après-midi, caméra inclinée
sc = bpy.context.scene; px = int(opt('--px', 1600)); W = 2 * L - 0.2; asp = 1.6
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--ech', 48)); sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 5
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.74, 0.78, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.62
l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(l); l.data.energy = 3.3; l.data.color = (1, 0.90, 0.74); l.data.angle = 0.06; l.rotation_euler = (math.radians(48), 0, math.radians(-42))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = W; cy = 0.10
cam.location = (0, cy - 20 * math.cos(PITCH), 0.3 + 20 * math.sin(PITCH)); cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0)
sc.render.resolution_x, sc.render.resolution_y = px, round(px / asp); sc.render.image_settings.file_format = 'PNG'
s = opt('--sortie', SORTIE); os.makedirs(s, exist_ok=True); tmp = os.path.join(s, 'carte.png'); sc.render.filepath = tmp
bpy.ops.render.render(write_still=True)
from PIL import Image
Image.open(tmp).convert('RGB').save(os.path.join(s, 'royaume.webp'), quality=84, method=6); os.remove(tmp)
P = [(50 + 100 * x / W, 50 - 100 * ((y - cy) * math.sin(PITCH) + (hauteur(x, y) - 0.3) * math.cos(PITCH)) / (W / asp)) for x, y in NIVEAUX]
print('POS =', [[round(a, 1), round(b, 1)] for a, b in P]); print(round(time.time() - t0, 1), 's')
