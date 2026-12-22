"""
L'arbre du héros : le tronc et ses trois branches, puis le feuillage de chaque branche, sculptés comme les modèles
du jeu et rendus par Cycles sur fond transparent.
  python art/arbre.py [bois|feuilles-cote|feuilles-cime …] [--sortie dossier]
Sortie : packages/client/public/ui/arbre-*.webp. Le feuillage est gris : l'interface lui donne la teinte de la classe.

Les branches passent par les nœuds de l'écran (NOEUDS, en % de l'image) : garder la même table dans ui/HeroTree.svelte.
"""
import os
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
from art.interface import SORTIE, matiere, studio
from art.lib import figure
from art.lib.batir import *
from art.models.decor import _feuillage

L, H = 1000, 1120
# maîtrise, volonté, puis voie de gauche et voie du milieu : technique, passif, passif, ultime (la droite est le miroir de la gauche)
NOEUDS = dict(maitrise=(50, 85), volonte=(50, 67), gauche=((24, 61), (9.5, 46), (26, 38), (15, 18)), milieu=((50, 47), (40, 30), (60, 30), (50, 10)))


def M(p, z=0.0):
    """un point de l'écran (%) dans le repère de la sculpture"""
    return ((p[0] - 50) / 50, H / L - p[1] / 100 * 2 * H / L, z)


def bois():
    m, v = M(NOEUDS['maitrise']), M(NOEUDS['volonte'])
    t = tube([(0.02, -1.02, 0), (-0.02, -0.80, 0), (0.03, -0.52, 0), (0.0, -0.24, 0)], [0.235, 0.165, 0.160, 0.185])
    g, c = [M(q) for q in NOEUDS['gauche']], [M(q) for q in NOEUDS['milieu']]
    # maîtresses branches : elles s'affinent vers la cime et passent sous les médaillons
    def branche(s):
        X = lambda p: (p[0] * s, p[1], p[2])
        v = tube([X(p) for p in ((-0.04, -0.52, 0), (-0.26, -0.36, 0.02), g[0], (-0.63, 0.06, 0), (-0.62, 0.42, -0.02), g[3])], [0.125, 0.112, 0.095, 0.074, 0.056, 0.030])
        v = v.u(tube([X(p) for p in ((-0.60, -0.10, 0), (-0.74, -0.03, 0.02), g[1], (g[1][0] - 0.05, g[1][1] + 0.17, 0))], [0.060, 0.050, 0.040, 0.018]), 0.05)
        v = v.u(tube([X(p) for p in ((-0.64, 0.10, 0), (-0.55, 0.17, 0.02), g[2], (g[2][0] + 0.07, g[2][1] + 0.16, 0))], [0.056, 0.046, 0.038, 0.016]), 0.05)
        return v.u(tube([X(p) for p in ((-0.36, -0.30, 0), (-0.42, -0.44, 0.05), (-0.55, -0.50, 0.06))], [0.040, 0.026, 0.012]), 0.03)
    t = t.u(branche(-1), 0.07).u(branche(1), 0.07)
    t = t.u(tube([(0, -0.36, 0), (0.02, -0.10, 0), c[0], (0.02, 0.42, 0), (0, 0.66, 0), c[3]], [0.150, 0.110, 0.092, 0.072, 0.054, 0.028]), 0.07)
    for q, s in ((c[1], -1), (c[2], 1)): t = t.u(tube([(0.01, 0.22, 0), (0.09 * s, 0.32, 0.02), q, (q[0] + 0.05 * s, q[1] + 0.16, 0)], [0.056, 0.046, 0.036, 0.015]), 0.05)
    # racines noueuses
    for a, l, y in ((-86, 0.62, -1.035), (-52, 0.44, -1.045), (-12, 0.34, -1.05), (38, 0.42, -1.045), (78, 0.60, -1.035)):
        s, k = np.sin(np.radians(a)), np.cos(np.radians(a))
        t = t.u(tube([(0.10 * s, -0.86, 0.08 * k), (0.30 * s * l / 0.5, -0.975, 0.18 * k), (l * s, y, 0.30 * k)], [0.105, 0.070, 0.022]), 0.09)
    f0 = t.f
    e = S(lambda Q: (f0(Q) + 0.012 * noise(Q * np.array([1, 0.3, 1], F), 16, 5) + 0.006 * noise(Q, 9, 2)) * 0.82)
    a, b, d = lin(0x57331A), lin(0x9A6432), lin(0xD9A562)

    def col(Q):
        r = noise(Q * np.array([1, 0.3, 1], F), 16, 5)
        c = mix(a[None], b[None], smooth(-0.6, 0.3, r))
        c = mix(c, d[None], smooth(0.25, 1.1, r * 0.6 + 0.6 * grad(f0, Q, 0.02)[:, 0] * -1 + 0.35 * Q[:, 1]) * 0.8)
        return mix(c, lin(0x7C9A3E)[None], smooth(0.10, 0.75, noise(Q, 5, 8) - 1.9 * (Q[:, 1] + 0.74)) * 0.55)  # mousse au pied
    arbre = [Part(S(e.f, col), 0.16, w=3, h=0.015)]
    butte = ball(0.84, 0.062, 0.36).at(0, -1.047, 0.02)
    P = [Part(S(lambda Q, f=butte.f: f(Q) + 0.008 * noise(Q, 9, 3)).grad(FEUILLE_FONCEE, 0x9CC84A, -1.09, -0.99), 0.12, w=1.2, h=0.014)]
    br = []
    for i in range(34):
        x = -0.76 + 1.52 * ((i * 0.618) % 1); z = 0.10 + 0.24 * ((i * 0.37) % 1); y = -1.047 + 0.062 * np.sqrt(max(0, 1 - (x / 0.84) ** 2 - (z / 0.36) ** 2))
        br += [caps((x, y - 0.02, z), (x + 0.035 * np.sin(i * 2.4), y + 0.065 + 0.03 * ((i * 0.7) % 1), z + 0.02), 0.013, 0.004)]
    P += [Part(union(*br).grad(FEUILLE_FONCEE, 0xB8DC58, -1.06, -0.91), 0.12, w=0.8, h=0.009)]
    P += [Part(rocher(0.10, 0.07, 0.08, 4).at(0.60, -1.015, 0.18).u(rocher(0.065, 0.045, 0.05, 7).at(0.70, -1.04, 0.22)), 0.2, w=0.8, h=0.010)]
    for x, y, z, k in ((-0.54, -1.02, 0.22, 1.0), (-0.46, -1.035, 0.26, 0.72)):
        P += [Part(caps((x, y - 0.02, z), (x, y + 0.075 * k, z), 0.024 * k, 0.018 * k, CREME), 0.2, w=0.5, h=0.008)]
        ch = ball(0.062 * k, 0.048 * k, 0.062 * k).inter(half((0, -1, 0), 0.012 * k), 0.012 * k).at(x, y + 0.085 * k, z)
        P += [Part(ch.grad(0x9C2A1C, 0xE85A3A, y + 0.06 * k, y + 0.13 * k), 0.6, w=0.7, h=0.008)]
    return [(arbre, 90000, True), (P, 20000, False)]


def ecorce(ob):
    """écorce mate : longs sillons creusés dans le sens du bois"""
    m = ob.data.materials[0]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    co, mp, no, bu, ra, mu = (nt.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'Mapping', 'TexNoise', 'Bump', 'ValToRGB', 'Mix'))
    mp.inputs['Scale'].default_value = (17, 17, 2.4); no.inputs['Scale'].default_value = 1.6; no.inputs['Detail'].default_value = 5; no.inputs['Distortion'].default_value = 0.7
    nt.links.new(co.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], no.inputs['Vector'])
    bu.inputs['Strength'].default_value = 0.85; bu.inputs['Distance'].default_value = 0.035
    nt.links.new(no.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
    e = ra.color_ramp.elements; e[0].position = 0.36; e[0].color = (0.30, 0.24, 0.20, 1); e[1].position = 0.60; e[1].color = (1.12, 1.08, 1.0, 1)
    nt.links.new(no.outputs[0], ra.inputs[0])
    mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0
    src = b.inputs['Base Color'].links[0].from_socket
    A, B = [q for q in mu.inputs if q.type == 'RGBA'][:2]; O = [q for q in mu.outputs if q.type == 'RGBA'][0]
    nt.links.new(src, A); nt.links.new(ra.outputs[0], B); nt.links.new(O, b.inputs['Base Color']); nt.links.new(O, b.inputs['Emission Color'])
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    b.inputs['Roughness'].default_value = 0.85; b.inputs['Coat Weight'].default_value = 0.0


COTE = [(-0.66, 0.74, -0.25, 0.215), (-0.46, 0.8, -0.28, 0.165), (-0.74, 0.56, -0.22, 0.135), (-0.62, 0.85, -0.3, 0.115), (-0.77, 0.86, -0.28, 0.105), (-0.42, 0.56, -0.24, 0.145),
        (-0.73, 0.22, -0.22, 0.145), (-0.68, 0.36, -0.26, 0.15), (-0.46, 0.34, -0.22, 0.14), (-0.6, 0.52, -0.28, 0.17), (-0.775, 0.38, -0.24, 0.1), (-0.32, 0.67, -0.26, 0.09), (-0.44, 0.17, -0.24, 0.1)]
CIME = [(0, 0.77, -0.25, 0.195), (-0.19, 0.78, -0.28, 0.14), (0.2, 0.77, -0.28, 0.145), (0, 0.62, -0.26, 0.17), (-0.22, 0.5, -0.22, 0.15), (0.23, 0.5, -0.22, 0.15),
        (-0.1, 0.865, -0.28, 0.1), (0.12, 0.86, -0.28, 0.105), (0, 0.42, -0.26, 0.12), (-0.3, 0.64, -0.24, 0.09), (0.31, 0.65, -0.24, 0.09)]


def feuille_mesh():
    """une feuille : ovale pointu, plié sur sa nervure"""
    import bpy
    n, V, T = 7, [], []
    for i in range(n + 1):
        t = i / n; w = 0.30 * np.sin(np.pi * t ** 0.82) ** 0.85; y = t; z = 0.16 * np.sin(np.pi * t * 0.9) - 0.10 * t
        V += [(-w, y, z + 0.30 * w), (0, y, z), (w, y, z + 0.30 * w)]
        if i: k = 3 * i; T += [(k - 3, k - 2, k + 1, k), (k - 2, k - 1, k + 2, k + 1)]
    me = bpy.data.meshes.new('feuille'); me.from_pydata(V, [], T)
    for f in me.polygons: f.use_smooth = True
    m = bpy.data.materials.new('f'); m.use_nodes = True; nt = m.node_tree
    b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); o = nt.nodes.new('ShaderNodeObjectInfo')
    nt.links.new(o.outputs['Color'], b.inputs['Base Color']); nt.links.new(o.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.18
    b.inputs['Roughness'].default_value = 0.7
    me.materials.append(m)
    return me


def feuilles(boules, seed, taille=0.105):
    """bouquets : des feuilles posées sur des boules, plus claires en haut et vers l'avant"""
    import bpy
    import mathutils
    rng = np.random.default_rng(seed); me = feuille_mesh(); C = np.array(boules)
    y0, y1 = (C[:, 1] - C[:, 3]).min(), (C[:, 1] + C[:, 3]).max()
    for (x, y, z, r) in boules:
        for couche, dens in ((0.72, 60), (1.0, 105)):
            n = int(dens * (r / 0.17) ** 2)
            for k in range(n):
                u = rng.normal(size=3); u /= np.linalg.norm(u)
                if u[2] < -0.25: u[2] *= -1
                p = np.array([x, y, z]) + u * r * couche
                if (np.linalg.norm(C[:, :3] - p, axis=1) < C[:, 3] * 0.72).any(): continue
                # la feuille s'écarte du bouquet et retombe un peu
                d = u + np.array([0, -0.55, 0.25]) + rng.normal(size=3) * 0.38; d /= np.linalg.norm(d)
                q = mathutils.Vector((d[0], -d[2], d[1])).to_track_quat('Y', 'Z')
                o = bpy.data.objects.new('f', me); bpy.context.scene.collection.objects.link(o)
                o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q @ mathutils.Quaternion((0, 1, 0), float(rng.normal() * 0.5))
                o.location = (p[0], -p[2], p[1]); e = taille * rng.uniform(0.75, 1.2); o.scale = (e, e, e)
                v = 0.20 + 0.50 * np.clip(0.45 * (p[1] - y0) / (y1 - y0) + 0.55 * (0.5 + 0.5 * u[1]), 0, 1) + rng.normal() * 0.075
                v = float(np.clip(v * (0.55 if couche < 1 else 1.0), 0.05, 0.85)); o.color = (v, v, v, 1)


IMAGES = {'bois': bois, 'feuilles-cote': lambda: feuilles(COTE, 3), 'feuilles-cime': lambda: feuilles(CIME, 9)}


def sans_eclats(a, part=0.004):
    """efface les éclats détachés : le bout d'une branche fine que la grille du champ a coupé"""
    from scipy import ndimage
    lab, n = ndimage.label(a > 24)
    t = ndimage.sum_labels(np.ones_like(a), lab, range(1, n + 1))
    garde = np.isin(lab, 1 + np.flatnonzero(t > part * t.sum()))
    return np.where(ndimage.binary_dilation(garde, iterations=3), a, 0)


def rendre(nom, sortie):
    import bpy
    from PIL import Image, ImageFilter
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P = IMAGES[nom]()
    for k, (parts, tris, bark) in enumerate(P or []):
        m = figure.build(parts, tris, lim=((-1.2, -1.4, -0.7), (1.2, 1.35, 0.7)), ground=False, grade=(1.0, 0.1), clamp0=False, portee=0.35)
        ob = to_object(m, f'{nom}{k}'); matiere(ob, f'mat{k}')
        if bark: ecorce(ob)
    chemin = os.path.join(sortie, f'arbre-{nom}.webp')
    studio(L, H, 2 * H / L, chemin, ech_s=int(os.environ.get('ECH', 48)))
    im = Image.open(chemin).convert('RGBA'); c = np.asarray(im).astype(np.float32); a = c[..., 3]
    if nom == 'bois': a[:] = sans_eclats(a)
    if nom != 'bois':  # gris : la teinte vient de l'interface
        g = c[..., :3] @ np.array([0.30, 0.59, 0.11]); v = a > 200
        lo, hi = np.percentile(g[v], (3, 98)); g = np.clip((g - lo) / (hi - lo), 0, 1) * 170 + 85
        c[..., :3] = g[..., None]
    # un trait d'encre autour, comme les autres dessins du carnet
    bord = np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.9))).astype(np.float32)
    encre = np.array([74, 42, 20] if nom == 'bois' else [60, 60, 60], np.float32)
    k = (a / 255)[..., None]; A = np.maximum(a, bord * 0.80)
    c[..., :3] = (c[..., :3] * k + encre * (np.maximum(A - a, 0) / 255)[..., None]) / np.maximum(A / 255, 1e-3)[..., None]
    c[..., 3] = A
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(chemin, quality=84, method=6, alpha_quality=90)
    print(nom, os.path.getsize(chemin) // 1024, 'ko', flush=True)


def main():
    a = sys.argv[1:]
    sortie = a[a.index('--sortie') + 1] if '--sortie' in a else SORTIE
    noms = [x for x in a if x in IMAGES] or list(IMAGES)
    if len(noms) == 1: return rendre(noms[0], sortie)
    p = [subprocess.Popen([sys.executable, os.path.abspath(__file__), n, '--sortie', sortie]) for n in noms]
    if any([q.wait() for q in p]): sys.exit('échec')


if __name__ == '__main__': main()
