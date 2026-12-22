"""Décor des Marais et des Terres de cendre, plantes d'eau. Mêmes règles que decor.py : peu de triangles, formes généreuses."""
from ..lib.batir import *
from .decor import LIM, _feuillage

# marais : bois gris-vert, mousses profondes. cendre : bois brûlé, roche prune, braises
ECORCE, ECORCE_SOMBRE = 0x7A6A5C, 0x43394A
CHARBON, CHARBON_CLAIR = 0x2B2230, 0x5C4A55
BASALTE, BASALTE_CLAIR = 0x3F3547, 0x877583
BRAISE, BRAISE_COEUR = 0xFF6A1C, 0xFFC24A
SOL = half((0, -1, 0), 0.03)


def _racines(t, angles, r0, r1, k=0.11):
    for a in angles: t = t.u(caps((r0 * 0.35 * np.sin(a), 0.18, r0 * 0.35 * np.cos(a)), (r1 * np.sin(a), 0.0, r1 * np.cos(a)), 0.085, 0.040), k)
    return t


def _mousse(v, c0, c1, bas, haut, m=0.8, f=3.0):
    """roche ou bois, dégradé du sol à la cime, mousse sur ce qui regarde le ciel"""
    a, b = lin(c0), lin(c1)

    def col(P):
        n = grad(v.f, P, 0.02)[:, 1]
        c = mix(a[None], b[None], smooth(bas, haut, P[:, 1] + 0.1 * noise(P, 4, 2)))
        return mix(c, mix(lin(0x4F7F3E)[None], lin(0x86AE55)[None], smooth(0.65, 1.0, n)), m * smooth(0.40, 0.85, n + 0.15 * noise(P, f, 5)))
    return S(v.f, col)


# ------------------------------------------------------------------------------------------------ marais
def saule():
    """saule pleureur : cime ronde, longues mèches qui retombent"""
    t = tube([(0, 0, 0), (0.10, 0.55, 0.02), (-0.04, 1.15, 0), (0.06, 1.85, 0)], [0.30, 0.21, 0.19, 0.24]).u(caps((0, 1.1, 0), (0.62, 1.95, 0.15), 0.12, 0.07), 0.1).u(caps((0, 1.2, 0), (-0.58, 1.95, -0.12), 0.12, 0.07), 0.1)
    t = _racines(t, (0.2, 1.4, 2.6, 3.9, 5.1), 0.30, 0.50)
    P = [Part(_mousse(t, ECORCE_SOMBRE, ECORCE, 0.0, 1.4, 0.7), 0.1, w=0.8, h=0.030)]
    b = [(0, 2.62, 0, 0.74), (0.62, 2.30, 0.15, 0.56), (-0.62, 2.32, -0.10, 0.56), (0.10, 2.28, 0.62, 0.54), (-0.08, 2.28, -0.62, 0.54)]
    cime = union(*[ball(r, r * 0.80, r).at(x, y, z) for x, y, z, r in b], k=0.12)
    m = []
    for i in range(15):
        a = i * TAU / 15 + 0.2 * (i % 3)
        R, y1 = 0.92 + 0.10 * (i % 2), 0.72 + 0.32 * ((i * 7) % 5) / 4
        s, c = np.sin(a), np.cos(a)
        m.append(tube([(R * 0.72 * s, 2.35, R * 0.72 * c), (R * 1.10 * s, 1.95, R * 1.10 * c), (R * 1.18 * s, 1.40, R * 1.18 * c), (R * 1.10 * s, y1, R * 1.10 * c)], [0.17, 0.165, 0.120, 0.020], n=5))
    v = cime.u(union(*m, k=0.05), 0.10)
    a, b_, c_ = lin(0x2F6048), lin(0x5C9458), lin(0xA9CB72)

    def col(P):
        n = grad(v.f, P, 0.02)[:, 1]
        t = np.clip(0.55 * smooth(0.7, 3.1, P[:, 1]) + 0.45 * smooth(-0.3, 1.0, n) + 0.05 * noise(P, 5, 3), 0, 1)
        return mix(mix(a[None], b_[None], smooth(0, 0.55, t)), c_[None], smooth(0.60, 1.05, t))
    P += [Part(S(v.f, col), 0.12, w=2.6, h=0.040)]
    return dict(parts=P, tris=2300, build=dict(LIM, lim=((-2, -0.1, -2), (2, 4, 2))))


def arbremort():
    """arbre mort et bossu, un visage dans l'écorce, champignons étagés"""
    t = tube([(0, 0, 0), (-0.10, 0.55, 0.0), (0.10, 1.15, 0.03), (0.00, 1.75, 0), (-0.22, 2.20, 0)], [0.29, 0.20, 0.17, 0.13, 0.035])
    for pts, r in (([(0.08, 1.10, 0), (0.55, 1.45, 0.06), (0.70, 1.95, 0.0), (0.98, 2.25, 0.05)], [0.12, 0.085, 0.065, 0.018]), ([(0.62, 1.60, 0.03), (0.90, 1.62, 0.16), (1.10, 1.80, 0.24)], [0.060, 0.045, 0.014]),
                   ([(0.02, 1.45, 0), (-0.42, 1.60, 0.10), (-0.62, 2.00, 0.12), (-0.55, 2.42, 0.18)], [0.10, 0.075, 0.055, 0.016]), ([(-0.55, 1.80, 0.12), (-0.85, 1.92, 0.05), (-1.00, 2.15, 0.02)], [0.050, 0.036, 0.012]), ([(0.02, 1.60, 0), (0.10, 1.95, -0.25), (0.05, 2.45, -0.35)], [0.08, 0.055, 0.014])):
        t = t.u(tube(pts, r), 0.06)
    t = _racines(t, (0.5, 1.8, 3.0, 4.2, 5.5), 0.30, 0.52)
    t = t.cut(ball(0.050, 0.075, 0.09).rot(0, 0, 18).at(0.045, 0.92, 0.185).u(ball(0.050, 0.070, 0.09).rot(0, 0, -18).at(-0.105, 0.90, 0.185)), 0.03, 0x231A28).cut(ball(0.085, 0.055, 0.10).at(-0.04, 0.68, 0.20), 0.03, 0x231A28)
    P = [Part(_mousse(t, ECORCE_SOMBRE, 0x9A8A78, 0.0, 1.9, 0.85), 0.1, w=2.4, h=0.026)]
    f = union(*[ball(0.15 * k, 0.045 * k, 0.13 * k).at(x, y, z) for x, y, z, k in ((0.20, 0.52, 0.10, 1.0), (0.22, 0.66, 0.02, 0.8), (-0.25, 0.42, -0.08, 0.9))])
    P += [Part(f.grad(0xF0D9A8, 0xE8843C, 0.40, 0.68), 0.35, w=0.6, h=0.020)]
    return dict(parts=P, tris=1900, build=LIM)


def roseaux():
    """massettes : épis bruns et longues feuilles courbées"""
    fe, ti, ep = [], [], []
    for i in range(9):
        a = i * 2.39996
        s, c, h, r = np.sin(a), np.cos(a), 1.02 - 0.09 * (i % 4), 0.06 + 0.035 * (i % 3)
        fe.append(tube([(r * s, 0, r * c), ((r + 0.05) * s, h * 0.55, (r + 0.05) * c), ((r + 0.24) * s, h, (r + 0.24) * c)], [0.042, 0.034, 0.005], n=4))
    for x, z, h, d in ((0.02, 0.03, 1.30, 0.03), (0.17, -0.06, 1.10, 0.08), (-0.15, 0.08, 1.18, -0.07), (-0.04, -0.16, 0.98, -0.02)):
        ti.append(caps((x * 0.6, 0, z * 0.6), (x + d, h, z), 0.020, 0.013))
        ep.append(caps((x + d * 0.86, h - 0.27, z), (x + d * 0.97, h - 0.07, z), 0.052, 0.046))
    P = [Part(union(*fe, *ti, k=0.008).grad(0x3F7A46, 0xA9CF66, 0.0, 0.95), 0.12, part=BALANCE, w=2.0, h=0.018), Part(union(*ep).grad(0x5B3420, 0x9A5B34, 0.7, 1.25), 0.15, part=BALANCE, w=0.7, h=0.014)]
    return dict(parts=P, tris=700, build=LIM)


def champignon(c0, c1, pois):
    def pied(x, z, h, r, dx=0.0): return tube([(x, 0, z), (x + dx * 0.4, h * 0.5, z), (x + dx, h, z)], [r * 1.25, r * 0.85, r])
    F_ = [(0, 0, 0.42, 0.090, 0.03, 0.29), (0.31, 0.10, 0.25, 0.062, 0.05, 0.18), (-0.20, 0.20, 0.17, 0.048, -0.03, 0.125)]
    P = [Part(union(*[pied(x, z, h, r, d) for x, z, h, r, d, _ in F_]).grad(0xCDBFA8, 0xFFF4DC, 0.0, 0.3), 0.15, w=0.7, h=0.020)]
    cap = [ball(R, R * 0.74, R).inter(half((0, -1, 0), R * 0.04), 0.05).cut(ball(R * 0.8, R * 0.30, R * 0.8).at(0, -R * 0.12, 0), 0.03, 0xF3E1C4).rot(0, 0, -d * 140).at(x + d, h, z) for x, z, h, r, d, R in F_]
    v = union(*cap)
    a, b = lin(c0), lin(c1)
    P += [Part(v.paint(lambda Q, c: np.where((grad(v.f, Q, 0.01)[:, 1] > -0.25)[:, None], mix(a[None], b[None], smooth(0.1, 1.0, grad(v.f, Q, 0.02)[:, 1])), c)), 0.55, w=1.6, h=0.020)]
    pt = []
    for x, z, h, r, d, R in F_:
        for k, (q, e) in enumerate(((0.3, 0.9), (1.6, 0.55), (2.9, 0.75), (4.2, 0.6), (5.3, 0.85))[:5 if R > 0.2 else 3]):
            s = R * 0.99
            pt.append(ball(R * (0.17 - 0.02 * (k % 3))).etire(1, 0.6, 1).at(x + d + s * np.sin(q) * np.sin(e), h + s * 0.74 * np.cos(e), z + s * np.cos(q) * np.sin(e)))
    P += [Part(union(*pt).col(pois), 0.35, w=0.7, h=0.013)]
    return dict(parts=P, tris=1300, build=LIM)


def rocher_marais():
    v = union(ball(0.56, 0.42, 0.48).at(0, 0.18, 0), ball(0.31, 0.25, 0.29).at(0.50, 0.09, 0.20), ball(0.19, 0.15, 0.18).at(-0.50, 0.05, 0.24), k=0.05)
    w = S(lambda P: (v.f(P) + 0.045 * noise(P, 5.0, 3)) * 0.8)
    P = [Part(_mousse(w, 0x4C5563, 0x97A39C, 0.0, 0.6, 0.95, 5.0).inter(SOL), 0.08, h=0.024)]
    return dict(parts=P, tris=1000, build=LIM)


def herbe_marais():
    b = []
    for i in range(9):
        a = i * 2.39996
        r, h = 0.05 + 0.03 * (i % 3), 0.52 - 0.05 * (i % 4)
        s, c = np.sin(a), np.cos(a)
        b.append(tube([(r * s, 0, r * c), ((r + 0.05) * s, h * 0.55, (r + 0.05) * c), ((r + 0.21) * s, h * 0.96, (r + 0.21) * c)], [0.036, 0.028, 0.004], n=3))
    return dict(parts=[Part(union(*b, k=0.012).grad(0x2F6A44, 0x9CC468, 0.0, 0.48), 0.1, h=0.013)], tris=560, build=LIM)


# ------------------------------------------------------------------------------------------------ cendre
def basalte():
    """orgues : colonnes arrondies serrées, cimes usées"""
    C = [(0, 0, 2.30, 0.36), (0.58, 0.16, 1.72, 0.32), (-0.54, 0.22, 1.42, 0.33), (0.10, 0.60, 1.02, 0.30), (0.20, -0.56, 1.88, 0.31), (-0.42, -0.42, 1.95, 0.30), (0.72, 0.62, 0.55, 0.25), (-0.78, 0.68, 0.42, 0.22)]
    A, B_ = lin(BASALTE), lin(BASALTE_CLAIR)

    def colonne(x, z, h, r, q):
        def f(P):
            a = np.arctan2(P[:, 0], P[:, 2]) + q
            R = np.hypot(P[:, 0], P[:, 2]) * (1 + 0.055 * np.cos(6 * a))
            d = np.maximum(R - r * (1.06 - 0.10 * P[:, 1] / h), P[:, 1] + 0.18 * P[:, 0] - h)
            y = P[:, 1] / 0.46 + q
            return (d + 0.020 * (1 - smooth(0, 0.10, np.abs(y - np.round(y))))) * 0.85
        s = S(f)
        return S(lambda P: s.f(P), lambda P: mix(A[None], B_[None], np.clip(0.75 * smooth(0.0, h, P[:, 1]) + 0.55 * smooth(h - 0.14, h + 0.02, P[:, 1] + 0.18 * P[:, 0]), 0, 1))).off(0.0).at(x, 0, z)
    v = None
    for i, (x, z, h, r) in enumerate(C):
        # arêtes douces : la colonne est rognée puis regonflée
        c = colonne(x, z, h, r - 0.035, i * 0.7).off(0.035)
        v = c if v is None else v.u(c, 0.03, 0)
    P = [Part(v.inter(SOL), 0.12, w=2.4, h=0.032)]
    bd = union(*[ball(0.055 * k, 0.030, 0.055 * k).at(x, 0.02, z) for x, z, k in ((0.36, 0.42, 1.2), (-0.22, 0.52, 1.6), (0.42, -0.24, 1.3), (-0.70, 0.02, 1.0))])
    P += [Part(bd.col(BRAISE), 0.2, emis=0.9, w=0.3, h=0.018, ao=0)]
    return dict(parts=P, tris=1500, build=dict(LIM, grade=(0.95, 0.15)))


def _fendu(v, f=2.2, seed=1, e=0.05, haut=9.0):
    """creuse des fissures douces ; renvoie la roche et le masque des braises"""
    fis = lambda P: np.abs(noise(P, f, seed)) + 0.35 * smooth(haut * 0.5, haut, P[:, 1])
    return S(lambda P: (v.f(P) + e * (1 - smooth(0.0, 0.10, fis(P)))) * 0.8, v.c), fis


def rocher_cendre():
    v = union(ball(0.56, 0.44, 0.48).at(0, 0.17, 0), ball(0.31, 0.26, 0.29).at(0.50, 0.09, 0.20), ball(0.19, 0.16, 0.18).at(-0.50, 0.05, 0.24), k=0.04)
    w = S(lambda P: (v.f(P) + 0.05 * noise(P, 4.6, 6)) * 0.8)
    r, fis = _fendu(w, 3.1, 4, 0.05, 1.4)
    a, b = lin(BASALTE), lin(BASALTE_CLAIR)
    r = r.paint(lambda P, c: mix(mix(a[None], b[None], np.clip(0.6 * smooth(0, 0.6, P[:, 1]) + 0.4 * smooth(0.2, 1, grad(w.f, P, 0.02)[:, 1]), 0, 1)), lin(0x2A1822)[None], 1 - smooth(0.02, 0.09, fis(P))))
    P = [Part(r.inter(SOL), 0.12, w=2.4, h=0.022), Part(w.off(-0.030).inter(SOL).paint(lambda P, c: mix(lin(BRAISE)[None], lin(BRAISE_COEUR)[None], smooth(0.05, 0.0, fis(P)) * 0 + 0.35)), 0.2, emis=1.0, w=0.8, h=0.034, ao=0)]
    return dict(parts=P, tris=1250, build=dict(LIM, grade=(0.95, 0.15)))


def pic():
    """aiguille de roche tordue par la chaleur, griffue"""
    v = tube([(0, -0.1, 0), (0.05, 0.6, 0), (-0.06, 1.35, 0.04), (0.22, 2.20, 0.02)], [0.50, 0.36, 0.23, 0.035]).u(tube([(0.36, -0.1, 0.16), (0.52, 0.45, 0.22), (0.50, 0.98, 0.20), (0.72, 1.30, 0.22)], [0.27, 0.19, 0.12, 0.025]), 0.08).u(tube([(-0.38, -0.1, 0.12), (-0.50, 0.32, 0.16), (-0.50, 0.68, 0.14), (-0.66, 0.92, 0.18)], [0.22, 0.15, 0.09, 0.02]), 0.08)
    w = S(lambda P: (v.f(P) + 0.045 * noise(P * np.array([1, 0.55, 1], F), 3.6, 2)) * 0.8)
    r, fis = _fendu(w, 2.4, 9, 0.05, 1.7)
    a, b = lin(BASALTE), lin(BASALTE_CLAIR)
    r = r.paint(lambda P, c: mix(mix(a[None], b[None], np.clip(0.65 * smooth(0, 2.1, P[:, 1]) + 0.35 * smooth(-0.1, 0.8, grad(w.f, P, 0.02)[:, 1]), 0, 1)), lin(0x2A1822)[None], 1 - smooth(0.02, 0.09, fis(P))))
    P = [Part(r.inter(SOL), 0.12, w=2.4, h=0.026), Part(w.off(-0.032).inter(half((0, 1, 0), 1.1)).inter(SOL).col(BRAISE), 0.2, emis=1.0, w=0.8, h=0.036, ao=0)]
    return dict(parts=P, tris=1500, build=dict(LIM, grade=(0.95, 0.15)))


def cristal(c0, c1, c2):
    """gerbe de cristaux aux arêtes polies, lueur au pied"""
    v, a, b, d = None, lin(c0), lin(c1), lin(c2)
    for i, (x, z, h, r, rx, rz) in enumerate(((0, 0, 1.45, 0.20, 3, -4), (0.22, 0.08, 1.02, 0.155, 8, -24), (-0.22, 0.04, 0.92, 0.150, 6, 26), (0.05, 0.24, 0.74, 0.130, 30, 4), (0.02, -0.22, 0.86, 0.135, -26, -6), (0.34, -0.16, 0.50, 0.105, -14, -40), (-0.30, 0.24, 0.46, 0.100, 24, 38))):
        def f(P, h=h, r=r, q=i):
            t = np.arctan2(P[:, 0], P[:, 2]) + q
            t = np.abs(np.mod(t, TAU / 6) - TAU / 12)
            R = np.hypot(P[:, 0], P[:, 2]) * np.cos(t - 0 * t)
            R = np.hypot(P[:, 0], P[:, 2]) * np.cos(TAU / 12 - t)
            return np.maximum(R - (r - 0.03) * (0.82 + 0.18 * np.clip(P[:, 1] / (h * 0.7), 0, 1)), (R * 0.95 + (P[:, 1] - h) * 0.62) / 1.13) - 0.03
        s = S(f, lambda P, h=h: mix(mix(a[None], b[None], smooth(0.0, h * 0.75, P[:, 1])), d[None], smooth(h * 0.70, h * 1.02, P[:, 1]))).rot(rx, 0, rz).at(x, -0.05, z)
        v = s if v is None else v.u(s, 0.012, 0)
    P = [Part(v.inter(SOL), 0.95, emis=0.42, w=2.2, h=0.024, ao=0.6)]
    P += [Part(union(*[ball(r, r * 0.6, r * 0.9).at(x, 0.02, z) for x, z, r in ((0.42, 0.26, 0.13), (-0.44, -0.08, 0.15), (0.10, 0.46, 0.11), (0.0, -0.42, 0.14))]).grad(BASALTE, BASALTE_CLAIR, 0, 0.12).inter(SOL), 0.12, w=0.6, h=0.024)]
    return dict(parts=P, tris=1300, build=LIM)


def crane():
    """crâne à moitié pris dans la cendre, un os à côté"""
    v = ball(0.215, 0.195, 0.225).at(0, 0.215, -0.02).u(box(0.115, 0.075, 0.085, 0.045).at(0, 0.080, 0.125), 0.07)
    v = v.cut(ball(0.062, 0.066, 0.10).at(0.084, 0.205, 0.195).mir(), 0.02, 0x2A1626).cut(ball(0.022, 0.034, 0.08).at(0, 0.128, 0.215), 0.008, 0x2A1626)
    v = v.cut(union(*[caps((x, 0.015, 0.23), (x, 0.055, 0.23), 0.008) for x in (-0.055, -0.018, 0.018, 0.055)]), 0.006, 0x6B4A44)
    o = caps((0.26, 0.035, 0.18), (0.56, 0.045, -0.06), 0.030).u(union(*[ball(0.048).at(x, 0.045, z) for x, z in ((0.235, 0.165), (0.265, 0.215), (0.60, -0.055), (0.555, -0.100))]), 0.015)
    c = lambda s: s.paint(lambda P, k: np.where((k.mean(1) > 0.9)[:, None], mix(lin(0xB08E7C)[None], lin(OS)[None], smooth(0.0, 0.26, P[:, 1])), k))
    P = [Part(c(v.rot(-12, 14, 6)).inter(SOL), 0.3, w=1.7, h=0.013), Part(c(o).inter(SOL), 0.3, w=0.6, h=0.014)]
    return dict(parts=P, tris=1000, build=LIM)


def arbrecalcine():
    """arbre brûlé : branches griffues, braises dans les fentes du tronc"""
    t = tube([(0, 0, 0), (0.10, 0.50, 0), (-0.08, 1.10, 0.02), (0.06, 1.70, 0), (0.28, 2.15, 0)], [0.27, 0.18, 0.15, 0.10, 0.025])
    for pts, r in (([(-0.06, 1.05, 0), (-0.50, 1.32, 0.08), (-0.62, 1.80, 0.05), (-0.92, 2.10, 0.10)], [0.11, 0.080, 0.055, 0.014]), ([(-0.58, 1.55, 0.06), (-0.86, 1.55, 0.18), (-1.06, 1.72, 0.22)], [0.055, 0.040, 0.012]),
                   ([(0.02, 1.38, 0), (0.44, 1.52, 0.10), (0.58, 1.95, 0.12), (0.52, 2.35, 0.20)], [0.09, 0.066, 0.046, 0.013]), ([(0.05, 1.55, 0), (0.0, 1.90, -0.26), (0.08, 2.40, -0.30)], [0.07, 0.050, 0.013])):
        t = t.u(tube(pts, r), 0.05)
    t = _racines(t, (0.4, 1.7, 3.1, 4.3, 5.4), 0.28, 0.48)
    r, fis = _fendu(t, 3.0, 3, 0.045, 2.2)
    a, b = lin(CHARBON), lin(CHARBON_CLAIR)
    r = r.paint(lambda P, c: mix(a[None], b[None], np.clip(0.6 * smooth(0, 2.2, P[:, 1]) + 0.4 * smooth(0, 1, grad(t.f, P, 0.02)[:, 1]), 0, 1)))
    P = [Part(r, 0.12, w=2.4, h=0.026), Part(t.off(-0.028).inter(half((0, 1, 0), 1.15)).col(BRAISE), 0.2, emis=1.0, w=0.7, h=0.034, ao=0)]
    return dict(parts=P, tris=1800, build=dict(LIM, grade=(0.95, 0.15)))


# ------------------------------------------------------------------------------------------------ eau
def _feuille(r, a, x, z, c0, c1, y=0.0):
    """feuille ronde fendue, bord relevé"""
    # épaisse sous l'eau, où personne ne la voit : une feuille trop mince aurait des normales fausses
    v = lathe([(0.0, -0.07), (r * 0.90, -0.07), (r, 0.010), (r * 0.985, 0.040), (r * 0.86, 0.030), (0.0, 0.022)], 0.012)
    v = v.cut(slab([(0, -r * 0.05), (r * 0.34, -r * 1.2), (-r * 0.34, -r * 1.2)], 0.2, 0.01).rot(90, 0, 0), 0.02)
    A, B_ = lin(c0), lin(c1)
    nerv = lambda P: np.abs(np.mod(np.arctan2(P[:, 0], P[:, 2]) * 9 / TAU, 1) - 0.5) * 2
    return v.paint(lambda P, c: mix(A[None], B_[None], np.clip(0.25 + 0.75 * smooth(0.2, 1.0, np.hypot(P[:, 0], P[:, 2]) / r) - 0.35 * (1 - smooth(0, 0.16, 1 - nerv(P))), 0, 1))).rot(0, np.degrees(a), 0).at(x, y, z)


def nenuphar(fleur=True, c0=0x3F9A4A, c1=0x8FD25C, petale=0xFF6FAE, bout=0xFFD9EA):
    """trois feuilles, une fleur"""
    L = [(0.36, 0.4, 0, 0), (0.25, 2.3, 0.52, 0.20), (0.19, 4.4, -0.34, 0.42)] if fleur else [(0.32, 1.2, 0, 0), (0.22, 3.6, -0.46, 0.14)]
    P = [Part(union(*[_feuille(r, a, x, z, c0, c1) for r, a, x, z in L]), 0.35, w=1.6, h=0.013)]
    if fleur:
        a, b = lin(petale), lin(bout)
        f = [ball(0.052, 0.022, 0.105).at(0, 0, 0.105).rot(-t, 0, 0).ring(n, q).at(0, 0.055, 0) for n, t, q in ((8, 22, 0.0), (6, 48, 0.3), (5, 70, 0.0))]
        P += [Part(union(*f).paint(lambda Q, c: mix(a[None], b[None], smooth(0.03, 0.20, np.hypot(Q[:, 0], np.hypot(Q[:, 1] - 0.05, Q[:, 2]))))).at(0.02, 0, 0.02), 0.25, emis=0.12, w=1.5, h=0.011, ao=0.25), Part(ball(0.040, 0.034, 0.040, 0xFFC93A).at(0.02, 0.105, 0.02), 0.3, w=0.25, h=0.012)]
    return dict(parts=P, tris=850 if fleur else 340, build=dict(LIM, lim=((-1, -0.1, -1), (1, 0.6, 1)), clamp0=False))


def galets(c0=PIERRE_FONCEE, c1=PIERRE_CLAIRE, mousse=0.5):
    """pierres rondes de la rive"""
    G = [(0, 0, 0.21, 0.13), (0.27, 0.10, 0.14, 0.09), (-0.23, 0.12, 0.12, 0.075), (0.09, 0.24, 0.08, 0.05)]
    v = union(*[rocher(r, h, r * 0.88, i + 3, c0, c1, mousse, 0.07).rot(0, 40 * i, 0).at(x, h * 0.45, z) for i, (x, z, r, h) in enumerate(G)])
    return dict(parts=[Part(v.inter(SOL), 0.25, h=0.016)], tris=380, build=LIM)


# ------------------------------------------------------------------------------------------------ lieux
def habiller(d, biome):
    """repeint un bâtiment ou une grotte de la vallée aux couleurs d'un autre biome : pierre, mousse ou suie, fenêtres et torches gardées"""
    for p in d['parts']:
        if p.emis > 0: continue

        def peint(P, c, v=p.vol):
            sat = c.max(1) - c.min(1)
            pierre = 1 - smooth(0.10, 0.22, sat / np.maximum(c.max(1), 0.05) * 0.5)
            n = grad(v.f, P, 0.02)[:, 1]
            # sol de la cour : terre du biome
            c = np.where(((P[:, 1] < 0.10) & (P[:, 2] < -0.35) & (n > 0.9) & (c.sum(1) > 1.0))[:, None], lin(0x8E7B56 if biome == 'marais' else 0x8A6656)[None], c)
            if biome == 'marais':
                k = c * mix(np.ones(3, F)[None], np.array([0.66, 0.80, 0.68], F)[None], pierre)
                vert = mix(lin(0x3F6E3C)[None], lin(0x7FA850)[None], smooth(0.6, 1.0, n))
                m = pierre * np.maximum(smooth(0.70, 1.15, n + 0.55 * noise(P, 1.3, 4)), smooth(1.5, 0.0, P[:, 1] + 1.1 * noise(P, 1.1, 8)) * 0.65)
                return mix(k, vert, np.clip(m, 0, 1) * 0.85)
            # rien ne verdit ici : mousse et herbe deviennent cendre
            vert = smooth(1.05, 1.35, c[:, 1] / np.maximum(c[:, 0], 0.01)) * smooth(1.2, 1.6, c[:, 1] / np.maximum(c[:, 2], 0.01))
            c = mix(c, mix(lin(0x6A565C)[None], lin(0xA89088)[None], smooth(0.05, 0.45, c[:, 1])), vert)
            k = c * mix(np.array([0.86, 0.72, 0.74], F)[None], np.array([0.40, 0.31, 0.37], F)[None], pierre)
            return mix(k, lin(0xB79A92)[None], pierre * 0.45 * smooth(0.65, 1.0, n + 0.2 * noise(P, 2.0, 4)))
        p.vol = p.vol.paint(peint)
    return d
