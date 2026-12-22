"""Décor de la vallée. Des centaines d'exemplaires à l'écran : formes généreuses, peu de triangles."""
from ..lib.batir import *
from ..lib.batir import _hash

LIM = dict(lim=((-2.0, -0.1, -2.0), (2.0, 4.0, 2.0)), ombre=lin(0x4A6FA8))


def _feuillage(boules, k, c0, c1, c2, y0, y1, rug=0.02, f=7.0, seed=0):
    v = union(*[ball(r, r * 0.90, r).at(x, y, z) for x, y, z, r in boules], k=k)
    a, b, c = lin(c0), lin(c1), lin(c2)
    w = S(lambda P: (v.f(P) + rug * noise(P, f, seed)) * 0.85)

    def col(P):
        t = smooth(y0, y1, P[:, 1] + 0.10 * noise(P, 4, seed + 1))
        n = grad(v.f, P, 0.02)[:, 1]
        t = np.clip(t * 0.65 + 0.5 * smooth(-0.4, 1.0, n), 0, 1)
        return mix(mix(a[None], b[None], smooth(0, 0.55, t)), c[None], smooth(0.62, 1.05, t))
    return S(w.f, col)


def chene1():
    t = tube([(0, 0, 0), (0.03, 0.5, 0.02), (-0.02, 1.0, 0), (0.02, 1.5, 0)], [0.235, 0.165, 0.160, 0.20]).u(caps((0, 0.85, 0), (0.52, 1.55, 0.12), 0.11, 0.07), 0.10).u(caps((0, 0.95, 0), (-0.48, 1.60, -0.08), 0.10, 0.07), 0.10)
    for a in (0.3, 1.7, 2.9, 4.3, 5.4): t = t.u(caps((0.10 * np.sin(a), 0.16, 0.10 * np.cos(a)), (0.36 * np.sin(a), 0.0, 0.36 * np.cos(a)), 0.085, 0.050), 0.12)
    t = t.cut(ball(0.075, 0.10, 0.08).at(0.03, 0.72, 0.175), 0.03, BOIS_FONCE)
    P = [Part(t.grad(BOIS_FONCE, BOIS, 0.0, 1.0), 0.1, w=0.9, h=0.024)]
    b = [(0, 2.35, 0, 0.72), (0.62, 1.95, 0.18, 0.52), (-0.60, 2.00, -0.10, 0.54), (0.10, 1.95, 0.62, 0.50), (-0.12, 1.98, -0.60, 0.50), (0.38, 2.55, -0.28, 0.42), (-0.36, 2.62, 0.26, 0.42), (0.55, 1.90, -0.45, 0.38), (-0.50, 1.88, 0.48, 0.38)]
    P += [Part(_feuillage(b, 0.09, FEUILLE_FONCEE, FEUILLE, FEUILLE_CLAIRE, 1.5, 3.0), 0.12, w=2.4, h=0.034)]
    return dict(parts=P, tris=2000, build=LIM)


def chene2():
    t = tube([(0, 0, 0), (-0.05, 0.4, 0), (0.05, 0.85, 0.03), (0.0, 1.3, 0)], [0.21, 0.15, 0.14, 0.18]).u(caps((0, 0.7, 0), (-0.42, 1.25, 0.10), 0.09, 0.06), 0.08)
    for a in (0.9, 2.3, 3.6, 5.0): t = t.u(caps((0.09 * np.sin(a), 0.14, 0.09 * np.cos(a)), (0.32 * np.sin(a), 0.0, 0.32 * np.cos(a)), 0.078, 0.046), 0.11)
    P = [Part(t.grad(BOIS_FONCE, BOIS, 0.0, 0.9), 0.1, w=0.9, h=0.024)]
    b = [(0.05, 2.45, 0, 0.55), (0.0, 1.95, 0, 0.72), (0.52, 1.70, 0.15, 0.44), (-0.55, 1.62, 0.05, 0.46), (0.05, 1.65, 0.52, 0.44), (0.0, 1.70, -0.52, 0.46)]
    P += [Part(_feuillage(b, 0.10, 0x4E8F2E, 0x8CC63E, 0xD6EC62, 1.3, 2.9, seed=4), 0.12, w=2.4, h=0.032)]
    p = union(*[ball(0.075).at(x, y, z) for x, y, z in ((0.60, 1.62, 0.50), (-0.35, 1.55, 0.52), (-0.88, 1.68, 0.25), (0.42, 2.42, 0.36), (-0.30, 2.25, 0.55), (0.86, 1.80, -0.12), (-0.1, 1.6, -0.92), (0.35, 2.2, -0.55))])
    P += [Part(p.col(0xE8453A), 0.7, w=1.8, h=0.016)]
    return dict(parts=P, tris=2100, build=LIM)


def sapin():
    P = [Part(tube([(0, 0, 0), (0, 0.4, 0), (0, 0.9, 0)], [0.20, 0.135, 0.12]).grad(BOIS_FONCE, BOIS, 0, 0.6), 0.1, w=0.5, h=0.024)]
    c = [lin(x) for x in (SAPIN_FONCE, SAPIN, SAPIN_CLAIR)]
    et = [(0.42, 1.22, 0.92, 7, 0.0), (1.05, 1.10, 0.76, 7, 0.45), (1.68, 0.98, 0.58, 6, 0.1), (2.30, 1.02, 0.40, 5, 0.6)]

    def f(P):
        a, r = np.arctan2(P[:, 0], P[:, 2]), np.hypot(P[:, 0], P[:, 2])
        best = np.full(len(P), 9, F)
        for y0, h, R, n, ph in et:
            lob = 0.5 + 0.5 * np.cos(a * n + ph)
            y = P[:, 1] - y0 + 0.13 * (r / R) * (1 - lob) * -1
            t = np.clip(y / h, 0, 1)
            Rr = (R * (0.86 + 0.14 * lob)) * (1 - t) ** 0.88 + 0.02
            d = np.maximum((r - Rr) * 0.80, -(y + 0.16 * r / R - 0.02) * 0.9)
            d = np.maximum(d, y - h)
            k = 0.05
            q = np.clip(0.5 + 0.5 * (best - d) / k, 0, 1)
            best = best + (d - best) * q - k * q * (1 - q)
        return best * 0.8

    def col(P):
        r = np.hypot(P[:, 0], P[:, 2])
        out = np.zeros(len(P), F)
        for y0, h, R, n, ph in et:
            y = (P[:, 1] - y0) / h
            m = (y > -0.12) & (y < 1.0)
            out = np.where(m, np.maximum(out * 0, np.clip(r / (R * np.maximum(1 - y, 0.12)), 0, 1.1) * (0.9 - 0.55 * np.clip(y, 0, 1))), out)
        t = np.clip(out * 0.85 + 0.22 * P[:, 1] / 3.3, 0, 1)
        return mix(mix(c[0][None], c[1][None], smooth(0.05, 0.6, t)), c[2][None], smooth(0.62, 1.0, t))
    P += [Part(S(f, col).off(0.02), 0.12, w=2.4, h=0.030)]
    return dict(parts=P, tris=1800, build=LIM)


def buisson():
    b = [(0, 0.40, 0, 0.36), (0.34, 0.30, 0.08, 0.28), (-0.34, 0.28, 0.05, 0.27), (0.08, 0.27, 0.30, 0.27), (-0.05, 0.27, -0.30, 0.27)]
    P = [Part(_feuillage(b, 0.06, FEUILLE_FONCEE, FEUILLE, FEUILLE_CLAIRE, 0.0, 0.75, 0.014, 13).inter(half((0, -1, 0), 0.02)), 0.12, w=2.0, h=0.022)]
    P += [Part(union(*[ball(0.045).at(x, y, z) for x, y, z in ((0.20, 0.60, 0.26), (-0.22, 0.55, 0.26), (0.52, 0.40, 0.22), (-0.10, 0.76, 0.08), (0.10, 0.42, 0.55), (-0.50, 0.42, 0.18))]).col(0xFF6B9A), 0.5, w=1.6, h=0.011)]
    return dict(parts=P, tris=1500, build=LIM)


def rocher1():
    v = rocher(0.58, 0.46, 0.50, 3, mousse=0.85, rug=0.11).at(0, 0.17, 0).u(rocher(0.31, 0.26, 0.29, 9, mousse=0.85, rug=0.10).at(0.52, 0.09, 0.20), 0.05).u(rocher(0.19, 0.15, 0.18, 5, rug=0.10).at(-0.50, 0.05, 0.26), 0.03)
    return dict(parts=[Part(v.inter(half((0, -1, 0), 0.02)), 0.06, h=0.022)], tris=1100, build=LIM)


def fleurs():
    P, V, G = [], [], []
    for x, z, h, a, c in ((0, 0, 0.36, 0.0, 0xFFFFFF), (0.17, 0.07, 0.28, 0.5, 0xFFFFFF), (-0.16, 0.10, 0.30, 1.0, 0xFF86B4), (0.05, -0.17, 0.32, 0.3, 0xFFD23E)):
        V.append(caps((x * 0.5, 0, z * 0.5), (x, h, z), 0.014, 0.012))
        pet = ball(0.034, 0.014, 0.050, c).at(0, 0, 0.056).ring(6, a).rot(14, 0, -8).at(x, h + 0.01, z)
        G.append((pet, ball(0.030, 0.022, 0.030, 0xFFB81E if c != 0xFFD23E else 0xE0762A).at(x, h + 0.022, z)))
    fe = union(*[caps((0, 0.01, 0), (0.17 * np.sin(a), 0.11, 0.17 * np.cos(a)), 0.034, 0.006) for a in (0.4, 1.7, 2.9, 4.1, 5.3)])
    P += [Part(union(*V).u(fe).grad(FEUILLE_FONCEE, HERBE_CLAIRE, 0, 0.24), 0.1, w=0.9, h=0.012)]
    P += [Part(union(*[p for p, _ in G]), 0.15, w=1.6, h=0.010), Part(union(*[q for _, q in G]), 0.2, w=0.3, h=0.010)]
    return dict(parts=P, tris=1700, build=LIM)


def herbe():
    b = []
    for i in range(8):
        a = i * 2.39996
        r, h = 0.05 + 0.025 * (i % 3), 0.42 - 0.035 * (i % 4)
        s, c = np.sin(a), np.cos(a)
        b.append(tube([(r * s, 0, r * c), ((r + 0.045) * s, h * 0.55, (r + 0.045) * c), ((r + 0.16) * s, h, (r + 0.16) * c)], [0.036, 0.030, 0.004], n=3))
    return dict(parts=[Part(union(*b, k=0.012).grad(0x4C9A35, HERBE_CLAIRE, 0.0, 0.40), 0.1, h=0.012)], tris=520, build=LIM)


def emplacement(verrou=False):
    """emplacement de construction : dalle ronde un peu enfoncée dans l'herbe, un marteau d'or au centre"""
    t = (0x857D74, 0x6A635D, 0x9A9288) if verrou else (0xC9BC9F, 0xB3A587, 0xDDD1B4)
    # deux rangs de pavés autour d'une pierre ronde, joints doux
    def pave(Q):
        r, a = np.hypot(Q[:, 0], Q[:, 2]), np.arctan2(Q[:, 0], Q[:, 2])
        ext = r > 0.70
        n = np.where(ext, 12.0, 7.0)
        u = a * n / TAU + np.where(ext, 0.0, 0.3)
        k = np.floor(u)
        m = (0.5 - np.abs(u - k - 0.5)) * TAU * np.maximum(r, 0.30) / n
        m = np.minimum(m, np.abs(r - 0.70))
        m = np.where(r < 0.34, 0.34 - r, np.minimum(m, np.abs(r - 0.34)))
        return m, _hash(k + 30 * ext + 90 * (r < 0.34), 4.0)
    base = lathe([(0.0, -0.05), (1.10, -0.05), (1.08, 0.075), (0.98, 0.12), (0.0, 0.14)], 0.03)
    a, b, c = (lin(x) for x in t)
    f = lambda Q: (base.f(Q) - 0.026 * smooth(0, 0.075, pave(Q)[0])) * 0.8

    def col(Q):
        m, h = pave(Q)
        return mix(mix(b[None], a[None], smooth(0, 0.5, h)), c[None], smooth(0.55, 1, h) * 0.8) * mix(0.62, 1.0, smooth(0, 0.05, m))[:, None]
    P = [Part(S(f, col), 0.12, w=2.4, h=0.016)]
    br = union(*[caps((1.08 * np.sin(q + d), 0.0, 1.08 * np.cos(q + d)), (1.21 * np.sin(q + d * 1.8), 0.15, 1.21 * np.cos(q + d * 1.8)), 0.034, 0.006) for q in (0.5, 1.6, 2.4, 3.5, 4.4, 5.6) for d in (-0.08, 0.0, 0.08)])
    P += [Part(br.grad(FEUILLE_FONCEE, HERBE_CLAIRE, 0.0, 0.17), 0.1, w=0.9, h=0.012)]
    if verrou:
        P += [Part(rocher(0.40, 0.30, 0.36, 2, t[1], t[2], 0.7).at(0.20, 0.28, 0.05).u(rocher(0.26, 0.20, 0.24, 8, t[1], t[2], 0.7).at(-0.36, 0.22, -0.20), 0.04), 0.15, w=1.0, h=0.022)]
        P += [Part(planches(box(0.55, 0.05, 0.09, 0.03), 0, 0.4).rot(0, 35, 9).at(-0.10, 0.27, 0.42), 0.2, w=0.6, h=0.016)]
    else:
        P += [Part(caps((0, 0.185, -0.02), (0, 0.185, 0.23), 0.034, 0.030, BOIS), 0.3, w=0.6, h=0.010), Part(box(0.135, 0.045, 0.070, 0.032, OR).at(0, 0.190, -0.10), 0.9, w=0.8, h=0.010)]
        P[-2:] = [Part(p.vol.rot(0, 32, 0), p.gloss, w=p.w, h=p.h) for p in P[-2:]]
    return dict(parts=P, tris=3000, build=dict(**LIM, clamp0=False))
