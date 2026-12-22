"""Bâtir : pierres coussinées, tuiles écaille, planches, rochers, petits personnages posés sur les tours."""
from .sculpt import *
from .palette import *
from .figure import *
from .pieces import *

TAU = 2 * np.pi


def _hash(a, b): return np.modf(np.abs(np.sin(a * 127.1 + b * 311.7) * 43758.5453))[0].astype(F)


def _joints(u, v, w, h):
    """appareil de pierres décalées : distance au joint le plus proche, et un hasard par pierre"""
    row = np.floor(v / h)
    q = u / w + 0.5 * (row % 2) + 0.18 * np.sin(row * 2.3)
    col = np.floor(q)
    m = np.minimum((0.5 - np.abs(q - col - 0.5)) * w, (0.5 - np.abs(v / h - row - 0.5)) * h)
    return m, _hash(row, col)


def _pierre(base, uv, w, h, e, tons, j=0.045):
    a, b, c = (lin(t) for t in tons)

    def f(P):
        m, r = _joints(*uv(P), w, h)
        return (base.f(P) - e * smooth(0, j * 1.7, m) * (0.75 + 0.5 * r)) * 0.8

    def c_(P):
        m, r = _joints(*uv(P), w, h)
        k = mix(mix(b[None], a[None], smooth(0.0, 0.45, r)), c[None], smooth(0.6, 1.0, r) * 0.8)
        return k * mix(0.60, 1.0, smooth(0, j, m))[:, None]
    return S(f, c_)


TONS = (PIERRE, PIERRE_FONCEE, PIERRE_CLAIRE)


def tour_ronde(profil, n, h, e=0.03, tons=TONS, soft=5):
    """fût rond en grosses pierres ; n pierres par rang, rangs de hauteur h"""
    R = max(p[0] for p in profil)
    uv = lambda P: (np.arctan2(P[:, 0], P[:, 2]) * n / TAU, P[:, 1])
    base = lathe(profil, 0.03, soft=soft)
    # la largeur est comptée en pierres : u de 1 en 1, ramenée à la taille réelle pour les joints
    w = TAU * R / n
    return _pierre(base, lambda P: (uv(P)[0] * w, P[:, 1]), w, h, e, tons, j=min(w, h) * 0.13)


def mur(hx, hy, hz, w, h, e=0.03, tons=TONS, r=0.05):
    """bloc de maçonnerie centré, posé sur y = 0 (hy = demi-hauteur)"""
    base = box(hx, hy, hz, r).at(0, hy, 0)

    def uv(P):
        cote = np.abs(P[:, 0]) / hx > np.abs(P[:, 2]) / hz
        return np.where(cote, P[:, 2] + 0.31, P[:, 0]), P[:, 1]
    return _pierre(base, uv, w, h, e, tons, j=min(w, h) * 0.12)


def creneaux(R, y, n, w, h, t, tons=TONS):
    """merlons arrondis autour d'une tour"""
    a = lin(tons[2])
    return box(w / 2, h / 2, t / 2, min(w, h, t) * 0.32).at(0, y + h / 2, R).ring(n).col(tons[0]).paint(lambda P, c: mix(c, a[None], smooth(y + h * 0.4, y + h, P[:, 1])))


def _tuile(w, l, e):
    """tuile écaille : bas arrondi, bords doux (plan xy, face vers +z)"""
    return slab([(-w, l), (w, l), (w, -l * 0.15), (w * 0.62, -l * 0.82), (0, -l), (-w * 0.62, -l * 0.82), (-w, -l * 0.15)], e, e * 0.75, e=w * 0.45)


def _teinte(a, b, x, bas, haut, y):
    return mix(a[None], b[None], np.clip(0.12 + 0.75 * x, 0, 1)) * mix(1.18, 0.62, smooth(bas, haut, y))[:, None]


def toit(r, y0, h, n=12, rangs=4, c0=VERT_TOIT, c1=VERT_TOIT_CLAIR, e=0.030, courbe=1.2):
    """toit conique : vraies tuiles arrondies posées par rangs décalés sur un cône un peu creusé"""
    a, b = lin(c0), lin(c1)
    R = lambda t: r * (1 - t) ** courbe
    v = lathe([(0.0, y0 + 0.02)] + [(max(R(t) - e * 0.6, 0.0), y0 + 0.02 + t * h) for t in np.linspace(0, 1, 9)], 0, c0, 0).paint(lambda P, c: c * 0.6)
    dt = 1.0 / rangs
    for i in range(rangs):
        t0, t1 = i * dt * 0.94, min(1.0, (i + 1.35) * dt * 0.94)
        ra, rb = R(t0), R(t1)
        nn = max(5, int(round(n * (ra / r) ** 0.6)))
        pente = np.arctan2(ra - rb, (t1 - t0) * h)
        L = np.hypot(ra - rb, (t1 - t0) * h) / 2
        w = np.pi * ra / nn * 1.10
        tu = _tuile(w, L, e).rot(-np.degrees(pente) - 5, 0, 0).at(0, y0 + (t0 + t1) / 2 * h, (ra + rb) / 2 + e * 0.5)
        ph = np.pi / nn * (i % 2)
        yb, yh = y0 + t0 * h, y0 + t1 * h
        g = tu.ring(nn, ph).paint(lambda P, c, nn=nn, ph=ph, i=i, yb=yb, yh=yh: _teinte(a, b, _hash(np.floor((np.arctan2(P[:, 0], P[:, 2]) - ph + np.pi / nn) * nn / TAU) % nn, i + 2.0), yb, yh, P[:, 1]))
        v = v.u(g, 0.006, 0)
    # pointe : cône plein qui ferme le toit
    v = v.u(caps((0, y0 + h * 0.80, 0), (0, y0 + h, 0), max(R(0.80), 0.03) + e * 0.6, 0.022).col(c1), 0.02)
    return v


def toit_jupes(r, y0, h, rangs=3, c0=VERT_TOIT, c1=VERT_TOIT_CLAIR, e=0.09, n=9):
    """toit conique des versions allégées : un seul volume plein, à jupes arrondies ; les tuiles sont une ondulation et de la peinture"""
    a, b = lin(c0), lin(c1); R = lambda t: r * (1 - t) ** 1.12; pts = [(0.0, y0)]
    for i in range(rangs):
        t0, t1 = i / rangs, (i + 1) / rangs
        pts += [(R(t0) + e * 0.6, y0 + t0 * h), (R(t0) + e * 0.55, y0 + t0 * h + e * 0.9), (max(R(t1) - e * 0.25, 0.02), y0 + t1 * h + e * 0.2)]
    v = lathe(pts + [(0.0, y0 + h + e * 0.3)], 0.03, c0)

    def rang(P): return np.clip((P[:, 1] - y0) / h, 0, 0.999) * rangs

    def f(P):
        q = rang(P); th = np.arctan2(P[:, 0], P[:, 2]) + np.floor(q) * np.pi / n
        return v.f(P) - 0.030 * np.abs(np.cos(th * n / 2)) * smooth(1.0, 0.3, q % 1)

    def c(P):
        q = rang(P); th = np.arctan2(P[:, 0], P[:, 2]) + np.floor(q) * np.pi / n
        k = mix(a[None], b[None], np.clip(0.25 + 0.55 * (P[:, 1] - y0) / h + 0.30 * smooth(0.55, 0.05, q % 1), 0, 1))
        return k * (1 - 0.35 * smooth(0.45, 0.10, np.abs(np.cos(th * n / 2))) * smooth(1.0, 0.2, q % 1) - 0.30 * smooth(0.80, 1.0, q % 1))[:, None]
    return S(f, c)


def toit_long(hx, hz, y0, h, n=8, rangs=4, c0=BLEU_NUIT, c1=BLEU_CLAIR, creux=0.10, e=0.034):
    """toit à deux pans, faîtage ensellé le long de x ; tuiles arrondies"""
    a, b = lin(c0), lin(c1)
    ens = lambda P: creux * (1 - np.clip(P[:, 0] / hx, -1, 1) ** 2)
    pente = np.arctan2(hz, h)
    L = np.hypot(hz, h)

    def plie(P):
        return np.column_stack([P[:, 0], P[:, 1] + ens(P), np.abs(P[:, 2])]).astype(F)
    # sous-toiture : deux planches épaisses
    v = box(hx * 0.985, L / 2, 0.045, 0.02, BOIS_FONCE).rot(-np.degrees(pente), 0, 0).at(0, y0 + h / 2, hz / 2 - 0.02)
    w = hx / n
    for i in range(rangs):
        s0, s1 = i / rangs * 0.97, min(1.02, (i + 1.35) / rangs * 0.97)
        l = (s1 - s0) * L / 2
        dec = 0.5 * (i % 2)
        m = n - 1 if i % 2 else n - 0.5
        cx = lambda P, dec=dec, m=m: np.clip(np.floor(P[:, 0] / (2 * w) + 0.5 + dec) - dec, -(n - 1) / 2 - dec * 0, (n - 1) / 2) if False else np.clip(np.round(P[:, 0] / (2 * w) - (0.5 if (n + i) % 2 == 0 else 0.0)) + (0.5 if (n + i) % 2 == 0 else 0.0), -(n - 1 + (i % 2)) / 2, (n - 1 + (i % 2)) / 2)
        tu = _tuile(w * 1.04, l, e).rot(-np.degrees(pente) - 4, 0, 0).at(0, y0 + (s0 + s1) / 2 * h, hz * (1 - (s0 + s1) / 2) + 0.045)
        yb, yh = y0 + s0 * h, y0 + s1 * h
        g = S(lambda P, tu=tu, cx=cx: tu.f(np.column_stack([P[:, 0] - cx(P) * 2 * w, P[:, 1], P[:, 2]]).astype(F)),
              lambda P, cx=cx, i=i, yb=yb, yh=yh: _teinte(a, b, _hash(cx(P) + 20, i + 3.0), yb, yh, P[:, 1]))
        v = v.u(g.inter(S(lambda P: np.abs(P[:, 0]) - hx), 0.02), 0.006, 0)
    return S(lambda P: v.f(plie(P)) * 0.92, lambda P: v.c(plie(P)))


def merlons(hx, y, n, w, h, t, tons=TONS):
    """ligne de merlons arrondis le long de x"""
    pas = 2 * hx / n
    b = box(w / 2, h / 2, t / 2, min(w, h, t) * 0.32).at(0, y + h / 2, 0)

    def rep(P):
        k = np.clip(np.round(P[:, 0] / pas - 0.5) + 0.5, -(n - 1) / 2, (n - 1) / 2) if n % 2 == 0 else np.clip(np.round(P[:, 0] / pas), -(n - 1) / 2, (n - 1) / 2)
        return np.column_stack([P[:, 0] - k * pas, P[:, 1], P[:, 2]]).astype(F)
    a0, a1 = lin(tons[0]), lin(tons[2])
    return S(lambda P: b.f(rep(P)), lambda P: mix(a0[None], a1[None], smooth(y + h * 0.4, y + h, P[:, 1])))


def planches(v, axe=0, l=0.13, c0=BOIS, c1=BOIS_CLAIR, fonce=BOIS_FONCE, e=0.010, phase=0.0):
    """creuse des joints de planches dans un volume, une teinte par planche"""
    a, b, d = lin(c0), lin(c1), lin(fonce)

    def g(P):
        q = P[:, axe] / l + phase
        k = np.floor(q)
        return (0.5 - np.abs(q - k - 0.5)) * l, k
    return S(lambda P: v.f(P) + e * (1 - smooth(0, l * 0.13, g(P)[0])),
             lambda P: mix(d[None], mix(a[None], b[None], _hash(g(P)[1], 3.0)), smooth(0, l * 0.11, g(P)[0])))


def rocher(rx, ry, rz, seed=0, c0=PIERRE_FONCEE, c1=PIERRE_CLAIRE, mousse=0.0, rug=0.16):
    """gros galet sculpté : bosses larges, aucune arête vive"""
    b = ball(rx, ry, rz)
    m = min(rx, ry, rz)
    v = S(lambda P: (b.f(P) + m * rug * noise(P, 2.6 / m, seed) + m * rug * 0.35 * noise(P, 6.0 / m, seed + 7)) * 0.75)

    def c(P):
        k = mix(lin(c0)[None], lin(c1)[None], smooth(-0.7 * ry, 0.9 * ry, P[:, 1] + 0.12 * m * noise(P, 5 / m, seed + 3)))
        if mousse:
            n = grad(v.f, P)[:, 1]
            k = mix(k, mix(lin(MOUSSE)[None], lin(MOUSSE_CLAIRE)[None], smooth(0.7, 1.0, n)), mousse * smooth(0.34, 0.84, n + 0.10 * noise(P, 2.2 / m, seed + 5)))
        return k
    return S(v.f, c)


def poser(parts, x=0, y=0, z=0, ry=0, k=1.0, part=None, pivot=(0, 0, 0), w=0.7):
    """place un petit personnage (ou un accessoire) sur un bâtiment"""
    out = []
    for p in parts:
        out.append(Part(p.vol.scale(k).rot(0, ry, 0).at(x, y, z), p.gloss, p.emis, p.part if part is None else part, pivot, (p.h or 0.012) * k, p.w * w, p.skin, p.ao, p.name))
    return out


def flamme(x, y, z, r=0.05):
    """torche : flamme qui vacille (partie animée)"""
    f = ball(r, r * 1.1, r).at(0, r, 0).u(caps((0, r, 0), (0, r * 3.6, 0), r * 0.75, r * 0.08), r * 0.5).grad(FLAMME_COEUR, FLAMME, r * 0.4, r * 3.0)
    return Part(f.at(x, y, z), 0.2, emis=1.0, part=FLAMME_, pivot=(x, y, z), w=0.35, h=r * 0.18, ao=0)


FLAMME_ = 18


def archer(capuche=0x3C8F4E, capuche2=0x74C465):
    """petit archer à capuche, arc bandé (buste ; les jambes sont cachées par le parapet)"""
    P = [Part(ball(0.185, 0.175, 0.175, PEAU).at(0, 0.66, 0.02).u(ball(0.040, 0.034, 0.038, 0xEFA27E).at(0, 0.640, 0.200), 0.02), 0.12, w=1.0)]
    P += yeux(0.070, 0.672, 0.160, 0.040, iris=None)
    cap = ball(0.225, 0.220, 0.225).at(0, 0.685, -0.015).u(caps((0, 0.80, -0.08), (0, 0.90, -0.27), 0.12, 0.015), 0.08)
    cap = cap.cut(ball(0.150, 0.150, 0.18).at(0, 0.645, 0.185), 0.03).u(lathe([(0.0, 0.42), (0.20, 0.42), (0.235, 0.46), (0.15, 0.55), (0.0, 0.58)], 0.02), 0.06).cut(ball(0.185, 0.19, 0.185).at(0, 0.655, 0.01))
    P += [Part(cap.grad(capuche, capuche2, 0.42, 0.88), 0.15, w=1.5)]
    P += [Part(lathe([(0.0, 0.0), (0.17, 0.0), (0.150, 0.25), (0.135, 0.44), (0.0, 0.46)], 0.03).grad(CUIR_FONCE, CUIR, 0.05, 0.42), 0.2, w=0.7)]
    P += [Part(caps((0.13, 0.40, 0.02), (0.13, 0.42, 0.24), 0.052, 0.044, capuche).u(caps((-0.13, 0.40, 0.02), (-0.205, 0.40, 0.12), 0.052, 0.044, capuche)).u(caps((-0.205, 0.40, 0.12), (-0.02, 0.43, 0.19), 0.044, 0.040, capuche), 0.02), 0.15, w=0.8)]
    P += [Part(ball(0.050).at(0.13, 0.43, 0.29).u(ball(0.047).at(0.01, 0.43, 0.215)).col(PEAU), 0.12, w=0.6, h=0.009)]
    arc = tube([(0.13, 0.10, 0.19), (0.13, 0.17, 0.27), (0.13, 0.43, 0.345), (0.13, 0.69, 0.27), (0.13, 0.76, 0.19)], [0.012, 0.022, 0.026, 0.022, 0.012], BOIS_CLAIR)
    P += [Part(arc, 0.5, w=0.8, h=0.009)]
    P += [Part(tube([(0.13, 0.11, 0.195), (0.03, 0.43, 0.205), (0.13, 0.75, 0.195)], 0.006, CREME, n=4), 0.1, w=0.3, h=0.006, ao=0)]
    P += [Part(caps((0.03, 0.435, 0.205), (0.145, 0.435, 0.47), 0.010, c=BOIS), 0.2, w=0.3, h=0.007), Part(cone((0.145, 0.435, 0.46), (0.165, 0.435, 0.53), 0.024, 0.004, ACIER_CLAIR), 0.95, w=0.3, h=0.006)]
    q = cyl(0.060, 0.16, 0.012, 0.070, CUIR).rot(-14, 0, 18).at(-0.09, 0.34, -0.17)
    P += [Part(q, 0.3, w=0.5)]
    P += [Part(union(*[caps((-0.17 + i * 0.028, 0.50, -0.23 + (i % 2) * 0.03), (-0.19 + i * 0.03, 0.60, -0.26 + (i % 2) * 0.03), 0.020, 0.016) for i in range(3)]).col(ROUGE), 0.1, w=0.4, h=0.008)]
    return P


def mage():
    """petit mage barbu au grand chapeau"""
    P = [Part(ball(0.165, 0.160, 0.155, PEAU).at(0, 0.62, 0.02).u(ball(0.045, 0.038, 0.046, 0xEFA27E).at(0, 0.600, 0.185), 0.02), 0.12, w=0.9)]
    P += yeux(0.062, 0.640, 0.145, 0.034, iris=None)
    b = caps((0, 0.545, 0.10), (0, 0.27, 0.175), 0.125, 0.012).u(caps((0.05, 0.565, 0.165), (0.13, 0.545, 0.135), 0.036, 0.012).mir(), 0.02)
    P += [Part(b.grad(0xC9C6DE, BLANC, 0.27, 0.56), 0.15, w=0.9)]
    ch = lathe([(0.0, 0.0), (0.285, -0.015), (0.300, 0.010), (0.175, 0.055), (0.0, 0.06)], 0.018).u(tube([(0, 0.02, 0), (0, 0.20, -0.02), (0.02, 0.38, -0.08), (0.05, 0.47, -0.20)], [0.165, 0.110, 0.060, 0.016]), 0.04).rot(-10, 0, 0).at(0, 0.725, 0.0)
    P += [Part(ch.grad(0x5A2FB8, 0x9A6BFF, 0.70, 1.20), 0.2, w=1.6)]
    P += [Part(torus(0.158, 0.020, OR).rot(-10, 0, 0).at(0, 0.785, -0.008), 0.95, w=0.6, h=0.008)]
    P += [Part(lathe([(0.0, 0.0), (0.215, 0.0), (0.160, 0.28), (0.125, 0.47), (0.0, 0.50)], 0.03).grad(0x3E2391, 0x7A4BE0, 0.0, 0.46), 0.15, w=0.9)]
    P += [Part(caps((0.13, 0.42, 0.02), (0.215, 0.38, 0.19), 0.050, 0.072, 0x7A4BE0).mir(), 0.15, w=0.8), Part(ball(0.044, c=PEAU).at(0.228, 0.385, 0.255).mir(), 0.12, w=0.5, h=0.009)]
    return P
