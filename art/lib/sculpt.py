"""
Sculpture par champs de distance : un volume est une fonction « distance à la surface ».
Les volumes se fondent entre eux (union douce), se creusent, se décalent, et gardent une surface
parfaitement lisse : les normales viennent du champ lui-même, pas des triangles.

Repère du jeu : x = gauche du personnage, y = haut, z = devant. Pieds à y = 0. Unités : mètres du jeu.
"""
import math
import numpy as np

F = np.float32


def lin(c):
    """couleur '#rrggbb' ou 0xrrggbb → RVB linéaire"""
    if isinstance(c, str):
        c = int(c.lstrip('#'), 16)
    if isinstance(c, (int, np.integer)):
        s = np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255], F) / 255
        return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4).astype(F)
    return np.asarray(c, F)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == 1 and np.ndim(a) + np.ndim(b) > 0:
        t = t[:, None]
    return a + (b - a) * t


def rot(rx=0, ry=0, rz=0):
    """matrice de rotation (degrés), appliquée dans l'ordre x, y, z"""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


class S:
    """volume : f(P) = distance signée, c(P) = couleur linéaire"""

    def __init__(self, f, c=0xffffff):
        self.f = f
        self.c = c if callable(c) else (lambda P, k=lin(c): np.broadcast_to(k, (len(P), 3)).astype(F))

    # -- placement
    def at(self, x=0, y=0, z=0):
        o = np.array([x, y, z], F)
        return S(lambda P: self.f(P - o), lambda P: self.c(P - o))

    def rot(self, rx=0, ry=0, rz=0):
        M = rot(rx, ry, rz)
        return S(lambda P: self.f(P @ M), lambda P: self.c(P @ M))

    def scale(self, k):
        return S(lambda P: self.f(P / k) * k, lambda P: self.c(P / k))

    def etire(self, sx=1, sy=1, sz=1):
        """étire selon les axes (sert à aplatir oreilles, feuilles, lames)"""
        k = np.array([sx, sy, sz], F)
        m = float(min(sx, sy, sz))
        return S(lambda P: self.f(P / k) * m, lambda P: self.c(P / k))

    def mir(self):
        """symétrique gauche-droite : le volume décrit du côté x > 0 existe des deux côtés"""
        g = lambda P: np.column_stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]])
        return S(lambda P: self.f(g(P)), lambda P: self.c(g(P)))

    def flip(self):
        g = lambda P: P * np.array([-1, 1, 1], F)
        return S(lambda P: self.f(g(P)), lambda P: self.c(g(P)))

    def ring(self, n, phase=0.0):
        """répète le volume n fois autour de l'axe y (décrit vers +z)"""
        def g(P):
            a = np.arctan2(P[:, 0], P[:, 2]) - phase
            st = 2 * np.pi / n
            a = (a + st / 2) % st - st / 2
            r = np.hypot(P[:, 0], P[:, 2])
            return np.column_stack([np.sin(a) * r, P[:, 1], np.cos(a) * r]).astype(F)
        return S(lambda P: self.f(g(P)), lambda P: self.c(g(P)))

    def bend(self, k, axis='x'):
        """courbe le volume vers l'avant (axe x) ou le côté (axe z) en montant : k = déport par m²"""
        def g(P):
            Q = P.copy()
            d = k * np.sign(P[:, 1]) * P[:, 1] ** 2
            if axis == 'x': Q[:, 2] -= d
            else: Q[:, 0] -= d
            return Q
        return S(lambda P: self.f(g(P)) * 0.85, lambda P: self.c(g(P)))

    def twist(self, deg):
        """torsion autour de y (degrés par mètre)"""
        def g(P):
            a = np.radians(deg) * P[:, 1]
            c, s = np.cos(a), np.sin(a)
            return np.column_stack([c * P[:, 0] - s * P[:, 2], P[:, 1], s * P[:, 0] + c * P[:, 2]]).astype(F)
        return S(lambda P: self.f(g(P)) * 0.8, lambda P: self.c(g(P)))

    def warp(self, g, k=0.8):
        """déformation libre : g(P) → P avant évaluation"""
        return S(lambda P: self.f(g(P)) * k, lambda P: self.c(g(P)))

    # -- combinaisons
    def u(self, o, k=0.0, kc=None):
        """union ; k = rayon du fondu, kc = largeur du fondu de couleur (défaut : k)"""
        kc = k if kc is None else kc

        def f(P):
            a, b = self.f(P), o.f(P)
            if k <= 0: return np.minimum(a, b)
            h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
            return b + (a - b) * h - k * h * (1 - h)

        def c(P):
            a, b = self.f(P), o.f(P)
            h = (a <= b).astype(F) if kc <= 0 else smooth(-kc, kc, b - a)
            return mix(o.c(P), self.c(P), h)
        return S(f, c)

    def cut(self, o, k=0.0, col=None):
        """creuse o dans le volume ; col = couleur du creux"""
        def f(P):
            a, b = self.f(P), -o.f(P)
            if k <= 0: return np.maximum(a, b)
            h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
            return b + (a - b) * h + k * h * (1 - h)
        if col is None: return S(f, self.c)
        kl = lin(col)
        return S(f, lambda P: mix(self.c(P), kl[None], smooth(-0.012, 0.004, -o.f(P) - self.f(P))))

    def inter(self, o, k=0.0):
        def f(P):
            a, b = self.f(P), o.f(P)
            if k <= 0: return np.maximum(a, b)
            h = np.clip(0.5 - 0.5 * (b - a) / k, 0, 1)
            return b + (a - b) * h + k * h * (1 - h)
        return S(f, self.c)

    def off(self, r):
        """gonfle (r > 0) : sert aux vêtements et ceintures qui épousent le corps"""
        return S(lambda P: self.f(P) - r, self.c)

    def wear(self, region, r=0.02, col=None, k=0.015):
        """bande qui épouse le volume : le volume gonflé de r, limité à une région"""
        w = self.off(r).inter(region, k)
        return w.col(col) if col is not None else w

    # -- couleur
    def col(self, c):
        return S(self.f, c)

    def paint(self, g):
        """g(P, couleur) → couleur"""
        return S(self.f, lambda P: g(P, self.c(P)))

    def grad(self, c0, c1, y0, y1, axis=1):
        """dégradé de c0 (en y0) à c1 (en y1)"""
        a, b = lin(c0), lin(c1)
        return S(self.f, lambda P: mix(a[None], b[None], smooth(y0, y1, P[:, axis])))


# ------------------------------------------------------------------ volumes de base

def ball(rx, ry=None, rz=None, c=0xffffff):
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    r = np.array([rx, ry, rz], F)

    def f(P):
        if rx == ry == rz: return np.linalg.norm(P, axis=1) - rx
        a = np.linalg.norm(P / r, axis=1)
        b = np.linalg.norm(P / (r * r), axis=1)
        return a * (a - 1) / np.maximum(b, 1e-6)
    return S(f, c)


def caps(a, b, ra, rb=None, c=0xffffff):
    """boudin de a à b, rayon ra → rb"""
    rb = ra if rb is None else rb
    a, b = np.array(a, F), np.array(b, F)
    d = b - a
    L2 = float(d @ d)

    def f(P):
        t = np.clip((P - a) @ d / L2, 0, 1)
        return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return S(f, c)


def tube(pts, radii, c=0xffffff, n=8):
    """tube lisse le long d'une courbe (Catmull-Rom) passant par pts ; radii : un rayon par point"""
    P0 = np.array(pts, float)
    R0 = np.broadcast_to(np.asarray(radii, float), (len(P0),))
    A = np.vstack([2 * P0[0] - P0[1], P0, 2 * P0[-1] - P0[-2]])
    out, rad = [], []
    for i in range(1, len(A) - 2):
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * A[i] + (A[i + 1] - A[i - 1]) * t + (2 * A[i - 1] - 5 * A[i] + 4 * A[i + 1] - A[i + 2]) * t * t + (3 * A[i] - A[i - 1] - 3 * A[i + 1] + A[i + 2]) * t ** 3))
            s = t * t * (3 - 2 * t)
            rad.append(R0[i - 1] * (1 - s) + R0[i] * s)
    out.append(P0[-1]); rad.append(R0[-1])
    Q, R = np.array(out, F), np.array(rad, F)

    def f(P):
        best = np.full(len(P), 1e9, F)
        for i in range(len(Q) - 1):
            d = Q[i + 1] - Q[i]
            L2 = max(float(d @ d), 1e-9)
            t = np.clip((P - Q[i]) @ d / L2, 0, 1)
            best = np.minimum(best, np.linalg.norm(P - Q[i] - t[:, None] * d, axis=1) - (R[i] + (R[i + 1] - R[i]) * t))
        return best
    return S(f, c)


def box(hx, hy, hz, r=0.02, c=0xffffff):
    """boîte aux arêtes arrondies (demi-tailles)"""
    h = np.array([hx, hy, hz], F) - r

    def f(P):
        q = np.abs(P) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
    return S(f, c)


def cyl(r, h, e=0.02, r2=None, c=0xffffff):
    """cylindre ou tronc de cône vertical (demi-hauteur h, rayon bas r, haut r2), arêtes arrondies de e"""
    r2 = r if r2 is None else r2
    return lathe([(0, -h), (r, -h), (r2, h), (0, h)], e, c)


def torus(R, r, c=0xffffff, sy=1.0):
    return S(lambda P: np.hypot(np.hypot(P[:, 0], P[:, 2]) - R, P[:, 1] / sy) - r, c)


def _poly(pts):
    """distance signée à un polygone 2D"""
    V = np.array(pts, F)

    def f(x, y):
        d = np.full(len(x), 1e9, F)
        s = np.ones(len(x), F)
        n = len(V)
        for i in range(n):
            a, b = V[i], V[i - 1]
            e = b - a
            wx, wy = x - a[0], y - a[1]
            t = np.clip((wx * e[0] + wy * e[1]) / max(float(e @ e), 1e-12), 0, 1)
            d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
            c1, c2, c3 = y >= a[1], y < b[1], e[0] * wy > e[1] * wx
            s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
        return s * np.sqrt(d)
    return f


def _spline(pts, n):
    P = np.array(pts, float)
    A = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(A) - 2):
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * A[i] + (A[i + 1] - A[i - 1]) * t + (2 * A[i - 1] - 5 * A[i] + 4 * A[i + 1] - A[i + 2]) * t * t + (3 * A[i] - A[i - 1] - 3 * A[i + 1] + A[i + 2]) * t ** 3))
    out.append(P[-1])
    return out


def fillet(pts, e, n=4, closed=False, free=()):
    """arrondit les coins d'une ligne brisée (rayon ~e) ; free : indices laissés tels quels"""
    P = [np.array(p, float) for p in pts]
    out = []
    N = len(P)
    for i, p in enumerate(P):
        if i in free or (not closed and i in (0, N - 1)):
            out.append(p); continue
        a, b = P[i - 1], P[(i + 1) % N]
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p)
        if la < 1e-6 or lb < 1e-6: continue
        q0, q1 = p + (a - p) / la * min(e, la * 0.48), p + (b - p) / lb * min(e, lb * 0.48)
        for j in range(n + 1):
            t = j / n
            out.append(q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t * t)
    return out


def lathe(profile, e=0.02, c=0xffffff, soft=0):
    """solide de révolution autour de y ; profile = [(rayon, hauteur)…] de bas en haut ; soft > 0 : profil en courbe"""
    pts = _spline(profile, soft) if soft else [tuple(p) for p in profile]
    if pts[0][0] > 1e-6: pts = [(0, pts[0][1])] + list(pts)
    if pts[-1][0] > 1e-6: pts = list(pts) + [(0, pts[-1][1])]
    if e and not soft: pts = fillet(pts, e)
    # le polygone est symétrisé pour que l'axe ne compte pas comme un bord
    g = _poly(list(pts) + [(-p[0], p[1]) for p in reversed(pts) if p[0] > 1e-6])
    return S(lambda P: g(np.hypot(P[:, 0], P[:, 2]), P[:, 1]), c)


def slab(poly, h, r=0.01, c=0xffffff, soft=0, e=0.0):
    """forme 2D (plan xy) épaissie en z de ±h, bords arrondis de r, coins arrondis de e"""
    g = _poly(_spline(poly + [poly[0]], soft)[:-1] if soft else fillet(poly, e, closed=True) if e else poly)

    def f(P):
        a, b = g(P[:, 0], P[:, 1]) + r, np.abs(P[:, 2]) - h + r
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
    return S(f, c)


def half(n, d=0.0):
    """demi-espace : points où n·P < d"""
    n = np.array(n, F) / np.linalg.norm(n)
    return S(lambda P: P @ n - d)


def between(y0, y1, axis=1):
    m, h = (y0 + y1) / 2, (y1 - y0) / 2
    return S(lambda P: np.abs(P[:, axis] - m) - h)


def union(*vs, k=0.0, kc=None):
    r = vs[0]
    for v in vs[1:]: r = r.u(v, k, kc)
    return r


def noise(P, f=1.0, seed=0):
    """bruit doux (somme de sinus), dans -1..1 environ : sert aux surfaces taillées à la main"""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(P), F)
    for i in range(5):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        out += np.sin(P @ (d * f * (1 + 0.45 * i)).astype(F) + rng.uniform(0, 6.28)) / (1 + 0.45 * i)
    return out / 3.0
