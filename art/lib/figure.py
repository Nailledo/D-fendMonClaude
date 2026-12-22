"""
De la sculpture au maillage peint : surface lisse, décimation (Blender), peinture, occlusion.
"""
import bpy
import numpy as np
from skimage.measure import marching_cubes
from .sculpt import S, F, lin, mix, smooth

# parties animées du jeu (voir packages/client/src/render/materials.ts)
CORPS, JAMBE_G, JAMBE_D, BRAS_G, BRAS_D, AILE_G, AILE_D, EQUIPE, BALANCE, TOURNE = range(10)
TETE, CANON_D, CANON_G, CATAPULTE, ROUE, WAGONNET, FLAMME = 12, 13, 14, 15, 16, 17, 18


class Part:
    """morceau peint d'une seule matière.
    gloss : brillance 0..1 ; emis : lumière propre 0..1 ; h : finesse de la sculpture ; tris : part du budget (poids)"""

    def __init__(self, vol, gloss=0.15, emis=0.0, part=CORPS, pivot=(0, 0, 0), h=None, w=1.0, skin=False, ao=1.0, name=''):
        self.vol, self.gloss, self.emis, self.part, self.pivot = vol, gloss, emis, part, pivot
        self.h, self.w, self.skin, self.ao, self.name = h, w, skin, ao, name


def _bounds(f, lim):
    """boîte englobante, cherchée sur une grille grossière"""
    lo, hi = np.array(lim[0], F), np.array(lim[1], F)
    for n in (28, 28):
        ax = [np.linspace(lo[i], hi[i], n, dtype=F) for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
        st = (hi - lo) / (n - 1)
        ok = f(G) < np.linalg.norm(st) * 0.9
        if not ok.any(): raise ValueError('volume vide ou hors limites')
        Q = G[ok]
        lo, hi = Q.min(0) - st, Q.max(0) + st
    return lo, hi


def grid_mesh(f, h, lim):
    """surface lisse du champ f, pas de grille h ; n'évalue finement que près de la surface"""
    lo, hi = _bounds(f, lim)
    B = 8
    nb = np.maximum(1, np.ceil((hi - lo) / (h * B)).astype(int))
    n = nb * B + 1
    vol = np.full(n, 1.0, F)
    cen = np.stack(np.meshgrid(*[lo[i] + (np.arange(nb[i]) + 0.5) * B * h for i in range(3)], indexing='ij'), -1).reshape(-1, 3).astype(F)
    dc = f(cen)
    idx = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3)
    for (i, j, k), d in zip(idx, dc):
        if d < 0: vol[i * B:i * B + B + 1, j * B:j * B + B + 1, k * B:k * B + B + 1] = -1.0
    near = np.abs(dc) < B * h * 1.35
    o = np.stack(np.meshgrid(*[np.arange(B + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
    ids = idx[near]
    for s in range(0, len(ids), 256):
        blk = ids[s:s + 256]
        P = (blk[:, None, :] * B + o[None]).reshape(-1, 3)
        d = f((lo + P * h).astype(F))
        vol[P[:, 0], P[:, 1], P[:, 2]] = d
    V, T, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h))
    return (V + lo).astype(F), T[:, ::-1]


def grad(f, P, e=0.002):
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], F)
    g = sum(ki[None] * f(P + ki * e)[:, None] for ki in k)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def snap(f, V, it=2, lim=0.02):
    for _ in range(it):
        V = V - grad(f, V) * np.clip(f(V), -lim, lim)[:, None]
    return V


def to_bl(P): return np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])


def decimate(V, T, target):
    if len(T) <= target: return V, T
    me = bpy.data.meshes.new('d')
    me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new('d', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = target / len(T)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier='d')
    me = ob.data
    v = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', v)
    me.calc_loop_triangles()
    t = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return v.reshape(-1, 3), t.reshape(-1, 3)


def _dirs(n):
    """directions réparties sur l'hémisphère (z = normale)"""
    i = np.arange(n) + 0.5
    r, a = np.sqrt(i / n), i * 2.39996
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.sqrt(np.maximum(0, 1 - r * r))]).astype(F)


class Scene:
    """distance à l'ensemble du modèle ; chaque partie n'est évaluée que près de sa boîte englobante"""

    def __init__(self, parts, boxes): self.items = [(p.vol.f, lo, hi) for p, (lo, hi) in zip(parts, boxes) if p.ao > 0]

    def near(self, P, cap):
        q = np.full(len(P), cap, F)
        for f, lo, hi in self.items:
            d = np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0), axis=1)
            i = np.flatnonzero(d < q)
            if len(i): q[i] = np.minimum(q[i], f(P[i]))
        return q


def occlusion(scene, V, N, size, ground=True):
    """part de ciel visible, par lancer de cônes dans les champs de distance (aucun bruit)"""
    up = np.where(np.abs(N[:, 1:2]) < 0.9, np.array([[0, 1, 0]], F), np.array([[1, 0, 0]], F))
    A = np.cross(up, N); A /= np.linalg.norm(A, axis=1, keepdims=True)
    Bt = np.cross(N, A)
    out = np.zeros(len(V), F)
    D = _dirs(14)
    for d in D:
        R = A * d[0] + Bt * d[1] + N * d[2]
        vis = np.ones(len(V), F)
        for t in (0.035 * size, 0.08 * size, 0.16 * size, 0.28 * size):
            P = (V + N * 0.008 * size + R * t).astype(F)
            q = scene.near(P, t * 0.42)
            if ground: q = np.minimum(q, P[:, 1] + 0.02)
            vis = np.minimum(vis, np.clip(q / (t * 0.42), 0, 1))
        out += vis
    return out / len(D)


OMBRE = lin(0x6a5aa8)


def build(parts, tris, lim=((-1.2, -0.1, -1.2), (1.2, 2.2, 1.2)), h=0.012, ombre=OMBRE, ground=True, grade=(0.74, 0.55), clamp0=True, portee=None, lisse=0.0):
    """sculpte et peint chaque partie ; renvoie les tableaux du modèle complet
    `lisse` : version allégée ; les normales ignorent le relief plus fin que ses grands triangles (en multiples du pas de la partie)"""
    raw = []
    for p in parts:
        V, T = grid_mesh(p.vol.f, p.h or h, lim)
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2
        raw.append((p, V, T, a))
    # budget : selon la surface, avec un minimum pour que les petites pièces restent rondes
    share = np.array([(a ** 0.55) * p.w for p, _, _, a in raw])
    mini = np.array([min(110 + 60 * p.w, tris * 0.5) for p in parts])
    share = np.maximum(share / share.sum() * tris, mini)
    share = mini + (share - mini) * max(0.0, tris - mini.sum()) / max(1.0, (share - mini).sum())
    scene = Scene(parts, [(V.min(0), V.max(0)) for _, V, _, _ in raw])
    H = max(V[:, 1].max() for _, V, _, _ in raw)
    size = portee or max(H, 0.4)  # rayon des ombres douces peintes
    out = {k: [] for k in ('v', 'n', 'c', 'anim', 'mat', 'skin')}
    tri, base = [], 0
    for (p, V, T, a), n in zip(raw, share):
        V, T = decimate(V, T, max(60, int(n)))
        V = snap(p.vol.f, V)
        N = grad(p.vol.f, V)
        # faces retournées par la décimation : réorientées selon la normale du champ
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        bad = (fn * N[T].sum(1)).sum(1) < 0
        T[bad] = T[bad][:, ::-1]
        col = np.asarray(p.vol.c(V), F).copy()
        if p.emis < 0.5:
            ao = occlusion(scene, V, N, size, ground)
            k = mix(1.0, np.clip(ao * 1.18, 0, 1) ** 1.25, p.ao)
            # arêtes : la peinture s'éclaircit sur les bosses, fonce dans les creux
            e = 0.02 * size
            lap = np.mean([p.vol.f(V + s * e * ax) for ax in np.eye(3, dtype=F) for s in (-1, 1)], axis=0) / e
            edge = np.clip(lap * 1.6, -0.35, 0.5)
            ciel = 0.86 + 0.2 * (N[:, 1] * 0.5 + 0.5)
            bas = mix(grade[0], 1.0, smooth(0, grade[1] * H, V[:, 1]))
            col = col * (ciel * bas * (1 + 0.55 * edge))[:, None]
            col = col * mix(ombre[None] * 0.62, np.ones((1, 3), F), k)
        if lisse: N = grad(p.vol.f, V, (p.h or h) * lisse)
        out['v'].append(V); out['n'].append(N); out['c'].append(np.clip(col, 0, 1))
        out['anim'].append(np.tile(np.array([p.part, *p.pivot], F), (len(V), 1)))
        out['mat'].append(np.tile(np.array([p.gloss, p.emis], F), (len(V), 1)))
        out['skin'].append(np.full(len(V), 1.0 if p.skin else 0.0, F))
        tri.append(T + base); base += len(V)
    r = {k: np.concatenate(v) for k, v in out.items()}
    r['t'] = np.concatenate(tri)
    if clamp0:
        r['v'][:, 1] = np.maximum(r['v'][:, 1], 0.0)
    return r


def to_object(m, name):
    """objet Blender (planches de contrôle, retouche à la main)"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(to_bl(m['v']).tolist(), [], m['t'].tolist())
    n = len(m['v'])
    c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set('color', np.column_stack([m['c'], np.ones(n, F)]).ravel())
    a = me.attributes.new('_MAT', 'FLOAT2', 'POINT'); a.data.foreach_set('vector', m['mat'].ravel())
    me.color_attributes.active_color = me.color_attributes['Color']
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(to_bl(m['n']).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob
