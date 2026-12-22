"""Soldats de la caserne. La tunique et le bouclier prennent la couleur du joueur (partie ÉQUIPE)."""
from ..lib.sculpt import *
from ..lib.palette import *
from ..lib.figure import *
from ..lib.pieces import *
from .armes import _lame


def milicien():
    P = []
    joue = lin(PEAU_JOUE)
    t = ball(0.205, 0.200, 0.195, PEAU).at(0, 0.885, 0).u(ball(0.135, 0.085, 0.115, PEAU).at(0, 0.795, 0.065), 0.07).u(ball(0.052, 0.044, 0.050, 0xEFA27E).at(0, 0.862, 0.205), 0.025)
    t = t.u(ball(0.038, 0.050, 0.026, PEAU).at(0.200, 0.875, -0.005).mir(), 0.02)
    P += [Part(t.paint(lambda Q, c: mix(c, joue[None], 0.7 * np.exp(-(((np.abs(Q[:, 0]) - 0.125) / 0.042) ** 2 + ((Q[:, 1] - 0.835) / 0.034) ** 2)) * (Q[:, 2] > 0.05))), 0.12, w=1.4)]
    P += yeux(0.074, 0.905, 0.160, 0.046, iris=None)
    P += [Part(tube([(0.030, 0.972, 0.192), (0.075, 0.982, 0.182), (0.118, 0.962, 0.158)], [0.015, 0.018, 0.010], POIL_ROUX).mir(), 0.15, w=0.6, h=0.007)]
    P += [Part(tube([(0.0, 0.812, 0.205), (0.05, 0.806, 0.205), (0.105, 0.800, 0.170), (0.150, 0.835, 0.130)], [0.024, 0.036, 0.026, 0.006], POIL_ROUX).mir(), 0.2, w=1.0, h=0.008)]
    # chapel de fer : calotte et large bord tombant
    ch = lathe([(0.0, 0.225), (0.10, 0.205), (0.180, 0.13), (0.205, 0.03), (0.290, -0.030), (0.300, -0.052), (0.200, -0.030), (0.0, 0.02)][::-1], 0.014)
    P += [Part(ch.rot(-9, 0, 0).at(0, 1.005, -0.012).grad(ACIER_FONCE, ACIER_CLAIR, 0.94, 1.17), 0.9, w=1.5, h=0.010)]
    P += [Part(torus(0.203, 0.013, CUIR).rot(-9, 0, 0).at(0, 1.042, -0.017), 0.4, w=0.7, h=0.007), Part(ball(0.026, 0.022, 0.026, OR).at(0, 1.232, -0.048), 0.95, w=0.4, h=0.007)]
    P = lever(P, 12, 0.72)
    # gambison à la couleur du joueur, boudiné
    to = ball(0.172, 0.150, 0.138).at(0, 0.585, 0).u(ball(0.160, 0.125, 0.132).at(0, 0.455, 0.004), 0.08).u(lathe([(0.04, 0.46), (0.155, 0.45), (0.200, 0.265), (0.165, 0.265), (0.04, 0.31)][::-1], 0.016), 0.04)
    gam = S(lambda Q, f=to.f: (f(Q) - 0.006 * np.abs(np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 7)) ** 0.7) * 0.9)
    P += [Part(gam, 0.1, part=EQUIPE, w=1.6, h=0.010)]
    P += [Part(to.wear(between(0.425, 0.475), 0.016, CUIR), 0.35, w=0.8, h=0.009)]
    P += [Part(box(0.038, 0.036, 0.015, 0.012, OR).cut(box(0.020, 0.017, 0.03, 0.006), 0.004).at(0, 0.450, 0.158), 0.95, w=0.5, h=0.006)]
    P += [Part(torus(0.105, 0.036, CREME).etire(1, 0.9, 1).at(0, 0.708, 0.005), 0.1, w=0.7, h=0.009)]
    for sx, part in ((1, BRAS_G), (-1, BRAS_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.200, 0.640, 0.0))
        P += [Part(m(ball(0.080, 0.075, 0.080, CREME).at(0.210, 0.625, 0).u(caps((0.210, 0.620, 0), (0.258, 0.475, 0.012), 0.066, 0.056, CREME), 0.03)), 0.1, w=0.8, **k)]
        P += [Part(m(cyl(0.050, 0.045, 0.012, 0.066, CUIR).rot(0, 0, 14).at(0.266, 0.450, 0.016)), 0.35, w=0.6, h=0.009, **k)]
        P += [Part(m(poing(0.280, 0.362, 0.034, 0.060, PEAU)), 0.12, w=1.0, h=0.007, **k)]
    k = dict(part=BRAS_D, pivot=(-0.200, 0.640, 0.0))
    g = lambda v: v.rot(28, 0, 0).at(-0.282, 0.362, 0.058)
    lame, _ = _lame(0.46, 0.050, 0.07, 0.13)
    P += [Part(g(lame), 1.0, w=1.0, h=0.008, **k), Part(g(box(0.024, 0.020, 0.090, 0.016, OR).at(0, 0.066, 0)), 0.95, w=0.5, h=0.008, **k), Part(g(ball(0.030, c=OR).at(0, -0.085, 0)), 0.95, w=0.4, h=0.007, **k)]
    # rondache : bois cerclé, umbo d'acier, quartiers à la couleur du joueur
    k = dict(part=BRAS_G, pivot=(0.200, 0.640, 0.0))
    b = lambda v: v.rot(0, 0, -90).rot(0, -18, 0).at(0.352, 0.440, 0.050)
    dis = ball(0.225, 0.075, 0.225).inter(half((0, -1, 0), 0.0), 0.012)
    P += [Part(b(dis.paint(lambda Q, c: mix(lin(BOIS_CLAIR)[None], lin(BOIS)[None], (np.sin(Q[:, 0] * 95) > 0.72)))), 0.25, w=1.2, h=0.010, **k)]
    P += [Part(b(torus(0.222, 0.022, ACIER)), 0.9, w=0.9, h=0.009, **k), Part(b(ball(0.072, 0.052, 0.072, OR).at(0, 0.070, 0)), 0.95, w=0.6, h=0.009, **k)]
    for sx, part in ((1, JAMBE_G), (-1, JAMBE_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.090, 0.32, 0.0))
        P += [Part(m(caps((0.088, 0.30, 0), (0.094, 0.14, 0), 0.070, 0.062, 0x7A5B45)), 0.1, w=0.5, **k)]
        P += [Part(m(caps((0.096, 0.16, -0.008), (0.098, 0.065, -0.008), 0.074, 0.072, CUIR).u(ball(0.076, 0.064, 0.112, CUIR).at(0.103, 0.050, 0.042), 0.05).inter(half((0, -1, 0), 0), 0.014).grad(CUIR_FONCE, CUIR, 0, 0.14)), 0.4, w=0.8, **k)]
        P += [Part(m(torus(0.072, 0.020, CUIR_CLAIR).at(0.095, 0.182, -0.006)), 0.3, w=0.5, h=0.008, **k)]
    return dict(parts=P, tris=9500)
