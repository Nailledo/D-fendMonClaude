"""Lieux de la carte : grotte des monstres et château du roi (mêmes repères que l'ancien art en code)."""
from ..lib.batir import *
from .tours import _banniere
from .armes import bouclier


def grotte():
    """gueule de pierre ouverte dans la colline ; elle regarde vers +z"""
    c0, c1 = 0x6E6A86, 0xBDB8C8
    B = [(0, 3.05, -0.7, 1.9, 0.75, 1.1), (1.05, 2.95, -0.35, 1.05, 0.70, 0.85), (-1.15, 2.90, -0.30, 1.10, 0.72, 0.85),
         (2.25, 2.25, -0.55, 0.95, 0.95, 1.00), (-2.30, 2.20, -0.60, 0.95, 1.00, 1.00), (2.20, 1.10, -0.25, 0.80, 1.05, 0.90), (-2.20, 1.05, -0.25, 0.82, 1.05, 0.90),
         (3.05, 0.95, -0.95, 0.85, 1.10, 1.00), (-3.10, 0.95, -0.95, 0.85, 1.10, 1.00), (2.45, 0.35, 0.30, 0.75, 0.55, 0.65), (-2.45, 0.35, 0.32, 0.78, 0.55, 0.65),
         (0, 2.95, -2.4, 2.9, 1.0, 1.7), (2.4, 1.6, -2.4, 1.2, 1.7, 1.7), (-2.4, 1.6, -2.4, 1.2, 1.7, 1.7), (0, 1.7, -3.6, 2.6, 1.8, 0.8)]
    v = None
    for i, (x, y, z, a, b, c) in enumerate(B):
        r = rocher(a, b, c, i * 3 + 1, c0, c1, 0.0, 0.10).at(x, y, z)
        v = r if v is None else v.u(r, 0.20)
    tun = S(lambda Q: np.maximum(np.where(Q[:, 1] < 1.25, np.abs(Q[:, 0]) - 1.48, np.hypot(Q[:, 0], (Q[:, 1] - 1.25) * 1.30) - 1.48), np.maximum(-2.75 - Q[:, 2], 0) * 0 + (-2.6 - Q[:, 2])))
    base = v

    def peint(P, c):
        n = grad(base.f, P, 0.03)[:, 1]
        m = smooth(0.45, 0.70, n + 0.12 * noise(P, 3.0, 5)) * smooth(1.3, 2.4, P[:, 1])
        c = mix(lin(c0)[None], lin(c1)[None], smooth(0.0, 3.6, P[:, 1] + 0.3 * noise(P, 2.5, 8)))
        c = mix(c, mix(lin(MOUSSE)[None], lin(MOUSSE_CLAIRE)[None], smooth(0.75, 1.0, n)), m)
        # l'intérieur plonge dans le noir
        ded = smooth(0.10, -0.06, tun.f(P)) * smooth(0.35, -0.9, P[:, 2])
        return mix(c, lin(0x120C1C)[None], np.clip(ded * 1.05, 0, 1))
    P = [Part(v.cut(tun, 0.14).inter(half((0, -1, 0), 0.05)).paint(peint), 0.15, w=3.0, h=0.062)]
    P += [Part(box(1.6, 0.03, 1.5, 0.02, 0x3A2A2A).at(0, -0.005, -1.2).paint(lambda Q, c: mix(lin(0x8B6B4A)[None], lin(0x120C1C)[None], smooth(0.2, -1.3, Q[:, 2]))), 0.05, w=0.3, h=0.04), Part(box(1.6, 1.5, 0.05, 0.03, 0x0C0814).at(0, 1.2, -2.55), 0.0, w=0.2, h=0.06)]
    # étais de bois, linteau et crâne à cornes
    b = union(*[tube([(s * 1.42, 0, 0.30), (s * 1.36, 1.1, 0.34), (s * 1.30, 2.10, 0.32)], [0.165, 0.140, 0.150]) for s in (1, -1)], tube([(-1.75, 2.10, 0.36), (-0.6, 2.23, 0.42), (0.6, 2.20, 0.42), (1.75, 2.12, 0.36)], [0.150, 0.165, 0.160, 0.150]))
    P += [Part(b.paint(lambda Q, c: mix(lin(BOIS_FONCE)[None], lin(BOIS)[None], 0.5 + 0.5 * noise(Q * np.array([6, 1.5, 6], F), 2.0, 3))), 0.2, w=1.6, h=0.034)]
    P += [Part(union(*[torus(0.165, 0.036).rot(8 * s, 0, 40 * s).at(s * 1.32, 2.10, 0.36) for s in (1, -1)]).col(LIN), 0.1, w=0.7, h=0.022)]
    cr = ball(0.30, 0.27, 0.27, OS).at(0, 2.42, 0.62).u(box(0.17, 0.13, 0.16, 0.06, OS).at(0, 2.18, 0.70), 0.08).cut(ball(0.085, 0.090, 0.14).at(0.115, 2.40, 0.86).mir(), 0.02, 0x2A1626).cut(ball(0.032, 0.050, 0.10).at(0, 2.27, 0.88), 0.01, 0x2A1626)
    P += [Part(cr, 0.4, w=1.4, h=0.018), Part(tube([(0.24, 2.52, 0.60), (0.52, 2.60, 0.60), (0.72, 2.82, 0.62), (0.70, 3.08, 0.66)], [0.095, 0.085, 0.055, 0.012], 0x8A6E5A).mir(), 0.4, w=1.0, h=0.018)]
    P += [Part(ball(0.040, c=0xFF5A3A).at(0.115, 2.40, 0.815).mir(), 0.5, emis=1.0, w=0.3, h=0.010, ao=0)]
    # des yeux luisent au fond
    y = union(*[ball(0.052 * k, 0.070 * k, 0.03).at(x + s * 0.085 * k, h, z) for x, h, z, k in ((-0.55, 0.62, -1.5, 1.1), (0.50, 0.85, -1.9, 1.3), (0.10, 0.45, -1.2, 0.9), (-0.15, 1.30, -2.2, 1.1)) for s in (1, -1)])
    P += [Part(y.col(0xFFD83A), 0.3, emis=1.0, w=0.8, h=0.014, ao=0)]
    # torches et éboulis
    for s in (1, -1):
        P += [Part(tube([(s * 1.95, 0, 1.05), (s * 1.98, 0.6, 1.02), (s * 2.02, 1.12, 1.00)], [0.065, 0.055, 0.080], BOIS_FONCE).u(torus(0.085, 0.030, ACIER_FONCE).at(s * 2.02, 1.12, 1.00)), 0.3, w=0.5, h=0.020), flamme(s * 2.02, 1.18, 1.00, 0.125)]
    eb = union(*[rocher(r, r * 0.68, r * 0.9, i, c0, c1).at(x, r * 0.25, z) for i, (x, z, r) in enumerate(((3.55, 0.75, 0.46), (-3.6, 0.7, 0.50), (3.0, 1.35, 0.26), (-2.95, 1.45, 0.28), (2.35, 1.75, 0.17), (-2.3, 1.95, 0.18), (3.7, 1.7, 0.18), (-3.75, 1.75, 0.20), (2.0, 2.35, 0.11), (-1.95, 2.6, 0.12)))])
    P += [Part(eb, 0.15, w=1.4, h=0.040)]
    ch = [(2.75, 0.62, 0.85, 1.0), (2.98, 0.50, 0.98, 0.7), (-2.72, 0.66, 0.90, 0.9), (-2.95, 0.52, 1.05, 0.65), (1.75, 0.0, 1.45, 0.7)]
    P += [Part(union(*[caps((x, y, z), (x, y + 0.20 * k, z), 0.05 * k, 0.04 * k) for x, y, z, k in ch]).col(CREME), 0.2, w=0.5, h=0.016), Part(union(*[ball(0.15 * k, 0.095 * k, 0.15 * k).inter(half((0, -1, 0), 0.02 * k), 0.02).at(x, y + 0.22 * k, z) for x, y, z, k in ch]).grad(0x2AA8C8, 0x8BF0FF, 0.1, 0.95), 0.6, emis=0.55, w=0.7, h=0.015)]
    return dict(parts=P, tris=15000, build=dict(portee=2.4, lim=((-5.2, -0.3, -5.4), (5.2, 4.8, 3.4)), clamp0=False))


ST = (0xB7B2BC, 0x8A8496, 0xDAD6DC)
STF = (0x9A94A6, 0x6E687E, 0xBDB8C6)


def _tour(x, z, r, h, th, fen=True, tons=ST, loin=False):
    """`loin` : moins de pierres et de tuiles, plus grosses, pour rester rondes avec peu de triangles"""
    d = max(7, int(r * (6 if loin else 7.5)))
    v = [Part(tour_ronde([(0.0, 0.0), (r * 1.22, 0.0), (r * 1.10, 0.5), (r, 1.3), (r, h - 0.55), (r * 1.20, h - 0.05), (0.0, h)], d, 0.92 if loin else 0.62, 0.075 if loin else 0.06, tons).at(x, 0, z), 0.15, w=2.0, h=0.055)]
    v += [Part(creneaux(r * 1.14, h - 0.06, max(7, int(r * 7)), 0.42, 0.46, 0.26, tons).at(x, 0, z), 0.15, w=1.1, h=0.042)]
    v += [Part((toit_jupes(r * 1.12, h + 0.12, th, 3, 0x274C9E, 0x5E9BF2) if loin else toit(r * 1.12, h + 0.12, th, max(8, int(r * 7.5)), 4, 0x274C9E, 0x5E9BF2, 0.070)).at(x, 0, z), 0.35, w=4.2, h=0.040), Part(ball(0.13, c=OR).at(x, h + 0.12 + th, z), 0.95, w=0.5, h=0.03)]
    if fen: v += [Part(caps((x, h * 0.55 - 0.16, z + r), (x, h * 0.55 + 0.16, z + r), 0.21).inter(S(lambda Q: np.abs(np.hypot(Q[:, 0] - x, Q[:, 2] - z) - r) - 0.09), 0.03).col(tons[2]), 0.15, w=0.5, h=0.03), Part(caps((x, h * 0.55 - 0.16, z + r), (x, h * 0.55 + 0.16, z + r), 0.125).inter(S(lambda Q: np.abs(np.hypot(Q[:, 0] - x, Q[:, 2] - z) - r) - 0.12), 0.02).grad(0xFFA02E, FENETRE, h * 0.5, h * 0.6), 0.4, emis=0.85, w=0.4, h=0.03, ao=0)]
    return v


def _cote(vol, x, z, ry=0): return vol.rot(0, ry, 0).at(x, 0, z)


def chateau(bas=False, loin=False):
    """château : châtelet, courtines, tours, cour et donjon (`bas` : version sans donjon, devant la caméra ; `loin` : allégé pour la vue de jeu)"""
    k = 0.75 if bas else 1.0
    P = []
    tour = lambda *a: _tour(*a, loin=loin)
    gtH = 5.6 * k
    for s in (-1, 1): P += tour(s * 2.45, -0.7, 1.15, gtH, 2.3 * k, False)
    # bloc de la porte, percé d'un arc
    H = 5.8
    arc = lambda r: S(lambda Q: np.where(Q[:, 1] < 2.25, np.abs(Q[:, 0]) - r, np.hypot(Q[:, 0], (Q[:, 1] - 2.25) * 1.28) - r))
    trou = arc(1.36).inter(S(lambda Q: -1.62 - Q[:, 2]))
    noir = lin(0x120C14)
    bloc = mur(1.8, H / 2, 1.15, 0.74, 0.48, 0.05, ST).at(0, 0, -0.6)
    P += [Part(bloc.cut(trou, 0.05).paint(lambda Q, c: mix(c, noir[None], smooth(0.10, -0.05, trou.f(Q)) * smooth(0.45, -0.7, Q[:, 2]))), 0.15, w=2.0, h=0.05)]
    vous = arc(1.72).cut(arc(1.36), 0.03).inter(S(lambda Q: np.abs(Q[:, 2] - 0.55) - 0.17), 0.05).inter(half((0, -1, 0), 0.0), 0.02)

    def joint(Q):
        a = np.arctan2(Q[:, 1] - 2.25, Q[:, 0])
        u = np.where(Q[:, 1] < 2.25, Q[:, 1] / 0.56, 4.0 + a / 0.349)
        return np.abs(u - np.round(u)) * 0.5, np.floor(u + 0.5 * 0)
    P += [Part(S(lambda Q: (vous.f(Q) + 0.035 * (1 - smooth(0, 0.08, joint(Q)[0]))) * 0.85, lambda Q: mix(lin(STF[1])[None], lin(ST[2])[None], smooth(0, 0.06, joint(Q)[0]))), 0.15, w=1.3, h=0.04)]
    P += [Part(merlons(1.6, H, 4, 0.46, 0.50, 0.30, ST).at(0, 0, 0.35), 0.15, w=0.7, h=0.04)]
    for q in bouclier(BLEU, True, 1.75): P += [Part(q.vol.rot(0, -90, 0).at(0, 4.25, 0.66), q.gloss, w=0.8, h=0.024)]
    # pont-levis et chaînes
    P += [Part(planches(box(1.45, 0.07, 0.85, 0.03), 0, 0.42).at(0, 0.05, 1.15), 0.2, w=0.8, h=0.035), Part(box(1.50, 0.05, 0.07, 0.03, ACIER_FONCE).at(0, 0.11, 0.62).u(box(1.50, 0.05, 0.07, 0.03, ACIER_FONCE).at(0, 0.11, 1.72)), 0.8, w=0.4, h=0.03)]
    A, B_ = np.array([1.30, 0.16, 1.90]), np.array([1.30, 3.75, 0.66])
    ch = union(*[torus(0.085, 0.030).etire(0.8, 1, 1.45).rot(90, 0, 0).rot(0, 90 * (i % 2), 0).rot(-19, 0, 0).at(*(A + (B_ - A) * t)) for i, t in enumerate(np.linspace(0.02, 0.98, 19))])
    P += [Part(ch.mir().col(ACIER_FONCE), 0.9, w=1.3, h=0.024)]
    for s in (-1, 1): P += [Part(caps((s * 1.95, 1.85, 0.62), (s * 1.95, 2.20, 0.80), 0.045, 0.075, BOIS_FONCE), 0.3, w=0.3, h=0.022), flamme(s * 1.95, 2.24, 0.80, 0.115)]
    for s in (-1, 1):
        for q in _banniere(0, 0, 0.36, 1.35 * k): P += [Part(q.vol.at(s * 2.45, gtH - 0.55 * k, 0.60), q.gloss, part=q.part, w=0.7, h=0.024)]
    # courtines
    wH, cx = 3.6 * k, 8.6
    for s in (-1, 1):
        x0, x1 = 3.35, cx - 1.1
        P += [Part(mur((x1 - x0) / 2, wH / 2, 0.60, 1.05, 0.62, 0.06, ST).at(s * (x0 + x1) / 2, 0, -0.85), 0.15, w=1.6, h=0.055)]
        P += [Part(box((x1 - x0) / 2, 0.11, 0.70, 0.05, ST[2]).at(s * (x0 + x1) / 2, wH, -0.85), 0.15, w=0.5, h=0.05), Part(merlons((x1 - x0) / 2, wH + 0.06, 6, 0.42, 0.46, 0.28, ST).at(s * (x0 + x1) / 2, 0, -0.36), 0.15, w=0.9, h=0.045)]
        P += tour(s * cx, -1.0, 1.3, 5.0 * k, 2.4 * k)
        P += [Part(mur(0.60, wH / 2, 3.8, 1.05, 0.62, 0.06, ST).at(s * cx, 0, -5.9), 0.15, w=1.5, h=0.065), Part(merlons(3.6, wH - 0.02, 8, 0.46, 0.46, 0.28, ST).rot(0, 90, 0).at(s * (cx + 0.42), 0, -5.9), 0.15, w=0.8, h=0.05)]
        P += tour(s * cx, -10.4, 1.15, 4.4 * k, 2.0 * k, False)
    P += [Part(mur(cx - 0.8, wH / 2, 0.60, 1.05, 0.62, 0.06, ST).at(0, 0, -10.4), 0.15, w=1.2, h=0.07), Part(merlons(cx - 1.2, wH - 0.02, 14, 0.46, 0.46, 0.28, ST).at(0, 0, -9.95), 0.15, w=0.8, h=0.05)]
    P += [Part(box(8.4, 0.06, 5.2, 0.04, 0xE2C690).at(0, 0.02, -5.6), 0.05, w=0.3, h=0.09, ao=0)]
    # maisons de la cour
    for hx, hz, ry, c0, c1 in ((-5.0, -4.2, 6, 0xA8372C, 0xEE7D55), (5.2, -4.0, -9, 0xA8372C, 0xEE7D55), (-5.6, -7.6, 0, 0x2A7F62, 0x63C99A), (5.4, -7.8, 3, 0xB56A22, 0xF2B455)):
        m = lambda v: _cote(v, hx, hz, ry)
        hh = 2.6 * k
        P += [Part(m(box(1.15, hh / 2, 0.95, 0.07, CREME).at(0, hh / 2, 0)), 0.1, w=0.6, h=0.06)]
        P += [Part(m(union(*[caps((x, 0, 0.97), (x, hh, 0.97), 0.085) for x in (-1.08, 0, 1.08)], caps((-1.12, hh * 0.55, 0.97), (1.12, hh * 0.55, 0.97), 0.075)).col(BOIS_FONCE)), 0.2, w=0.6, h=0.045)]
        P += [Part(m(toit_long(1.45, 1.35, hh - 0.12, 1.35, 5, 3, c0, c1, 0.12, 0.070)), 0.3, w=3.6, h=0.042)]
        P += [Part(m(box(0.17, 0.50, 0.17, 0.05, STF[0]).at(0.7, hh + 1.05, -0.3)), 0.15, w=0.3, h=0.045)]
        P += [Part(m(box(0.17, 0.20, 0.05, 0.05).at(0.52, hh * 0.78, 0.99).u(box(0.17, 0.20, 0.05, 0.05).at(-0.52, hh * 0.78, 0.99)).col(FENETRE)), 0.4, emis=0.8, w=0.3, h=0.03, ao=0)]
    if not bas:
        kx, kz = 0.6, -6.2
        P += [Part(mur(2.6, 3.7, 2.3, 1.15, 0.70, 0.07, ST).at(kx, 0, kz), 0.15, w=2.0, h=0.065), Part(box(2.80, 0.20, 2.50, 0.08, ST[2]).at(kx, 7.35, kz), 0.15, w=0.6, h=0.06)]
        for z, r, l in ((2.32, 0, 2.6), (-2.32, 0, 2.6)): P += [Part(merlons(l, 7.50, 6, 0.50, 0.52, 0.30, ST).at(kx, 0, kz + z), 0.15, w=0.6, h=0.05)]
        for s in (-1, 1): P += [Part(merlons(2.2, 7.50, 5, 0.50, 0.52, 0.30, ST).rot(0, 90, 0).at(kx + s * 2.62, 0, kz), 0.15, w=0.6, h=0.05)]
        P += [Part(toit_long(2.25, 2.0, 7.50, 2.1, 6, 4, 0x274C9E, 0x5E9BF2, 0.14, 0.085).at(kx, 0, kz), 0.35, w=3.6, h=0.050)]
        for s in (-1, 1): P += [Part(caps((kx + s * 2.5, 0, kz + 2.35), (kx + s * 2.5, 6.6, kz + 2.25), 0.34, 0.24, STF[2]), 0.15, w=0.6, h=0.06)]
        f = union(*[caps((kx + x, y, kz + 2.36), (kx + x, y + 0.42, kz + 2.36), 0.21) for x, y in ((-1.4, 5.1), (1.4, 5.1), (-1.4, 3.1), (1.4, 3.1))])
        P += [Part(f.off(0.09).inter(S(lambda Q: np.abs(Q[:, 2] - kz - 2.36) - 0.08), 0.03).col(ST[2]), 0.15, w=0.6, h=0.035), Part(f.inter(S(lambda Q: np.abs(Q[:, 2] - kz - 2.36) - 0.11), 0.02).col(FENETRE), 0.4, emis=0.85, w=0.5, h=0.03, ao=0)]
        for q in _banniere(0, 0, 0.62, 2.5): P += [Part(q.vol.at(kx, 6.95, kz + 2.62), q.gloss, part=q.part, w=0.7, h=0.034)]
        P += tour(kx - 2.3, kz - 1.6, 1.35, 10.2, 3.2)
    return dict(parts=P, tris=(24500 if not bas else 19000) if loin else (52000 if not bas else 40000), build=dict(lisse=2.4 if loin else 0.0, portee=3.0, lim=((-10.6, -0.2, -12.4), (10.6, 14.2, 2.6)), ground=True, grade=(0.80, 0.22)))


def herse():
    """herse de fer, pointes en bas"""
    x = [-1.15 + i * 2.3 / 6 for i in range(7)]
    v = union(*[caps((a, 0.08, 0), (a, 3.22, 0), 0.060) for a in x], *[caps((-1.27, 0.55 + 0.8 * i, 0), (1.27, 0.55 + 0.8 * i, 0), 0.052) for i in range(4)])
    P = [Part(v.col(0x4A5270), 0.9, w=1.6, h=0.028), Part(union(*[cone((a, 0.10, 0), (a, -0.12, 0), 0.085, 0.012) for a in x]).col(ACIER), 0.9, w=1.0, h=0.024), Part(union(*[ball(0.085, 0.085, 0.080).at(a, 0.55 + 0.8 * i, 0.02) for a in x[1::2] for i in range(4)]).col(OR), 0.95, w=1.0, h=0.024)]
    return dict(parts=P, tris=3600, build=dict(lim=((-1.6, -0.3, -0.4), (1.6, 3.6, 0.4)), ground=False, clamp0=False, grade=(1.0, 0.1)))


def drapeau():
    """mât et étendard du château ; l'étendard ondule"""
    ond = lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.05 * np.sin(Q[:, 0] * 7)]).astype(F)
    et = slab([(0.03, 1.60), (1.08, 1.50), (0.86, 1.30), (1.08, 1.08), (0.03, 1.02)], 0.022, 0.018, e=0.04).warp(ond, 0.85)
    P = [Part(caps((0, 0, 0), (0, 1.62, 0), 0.040, 0.032, BOIS_FONCE), 0.3, w=0.6, h=0.016), Part(ball(0.075, c=OR).at(0, 1.68, 0), 0.95, w=0.5, h=0.014), Part(et, 0.1, part=EQUIPE, w=1.2, h=0.018)]
    return dict(parts=P, tris=1100, build=dict(lim=((-0.4, -0.1, -0.4), (1.4, 2.0, 0.4)), ground=False, grade=(1.0, 0.1)))
