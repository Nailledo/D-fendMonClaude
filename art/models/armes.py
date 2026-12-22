"""Armes des héros. Repère : la main est à l'origine, l'arme monte vers +y, le tranchant regarde +z."""
from ..lib.sculpt import *
from ..lib.palette import *
from ..lib.figure import *
from ..lib.pieces import *

ARME = dict(ground=False, grade=(1.0, 0.1), clamp0=False, lim=((-0.7, -0.7, -0.7), (0.7, 1.4, 0.7)))


def _lame(l, g, y0, pointe=0.16, ep=0.020):
    """lame droite aux bords ronds, arête centrale en relief, pointe ogivale"""
    p = [(-g, y0), (g, y0), (g * 0.96, y0 + l - pointe), (g * 0.58, y0 + l - pointe * 0.38), (0, y0 + l), (-g * 0.58, y0 + l - pointe * 0.38), (-g * 0.96, y0 + l - pointe)]
    v = slab(p, ep * 0.72, ep * 0.70, ACIER_CLAIR, e=0.03)
    dos = caps((0, y0, 0), (0, y0 + l - pointe * 0.9, 0), ep * 1.05, ep * 0.8)
    v = v.u(dos.etire(1.0, 1.0, 1.0), ep * 0.9)
    return v.paint(lambda P, c: mix(lin(0x9FB2D2)[None], lin(ACIER_CLAIR)[None], smooth(g * 0.15, g * 0.75, np.abs(P[:, 0])))).rot(0, 90, 0), None


def epee(l, g, garde, gemme=True, poignee=CUIR_FONCE):
    P = []
    lame, _ = _lame(l, g, 0.085)
    P += [Part(lame, 1.0, w=1.8, h=0.007)]
    P += [Part(tube([(0, 0.105, -garde), (0, 0.078, -garde * 0.5), (0, 0.078, garde * 0.5), (0, 0.105, garde)], [0.030, 0.024, 0.024, 0.030], OR).u(ball(0.036, 0.036, 0.040, OR).at(0, 0.082, 0), 0.02), 0.95, w=1.2, h=0.008)]
    pg = cyl(0.026, 0.09, 0.01, 0.024, poignee)
    P += [Part(S(lambda Q, f=pg.f: f(Q) - 0.003 * np.sin(Q[:, 1] * 150 + np.arctan2(Q[:, 0], Q[:, 2]))).col(poignee).at(0, -0.012, 0), 0.3, w=0.9, h=0.007)]
    P += [Part(ball(0.036, c=OR).at(0, -0.118, 0), 0.95, w=0.7, h=0.008)]
    if gemme: P += [Part(ball(0.017, 0.020, 0.020, 0x4FB4FF).at(0.030, 0.082, 0).mir(), 1.0, emis=0.35, w=0.4, h=0.005)]
    return P


def arme1(): return dict(parts=epee(0.86, 0.062, 0.155), tris=2600, build=ARME)
def arme7(): return dict(parts=epee(0.60, 0.056, 0.115, gemme=False, poignee=BOIS), tris=2200, build=ARME)


def arme2():
    """arc à double courbure"""
    pts = [(0, -0.50, 0.055), (0, -0.45, -0.015), (0, -0.30, 0.055), (0, -0.10, 0.100), (0, 0.10, 0.100), (0, 0.30, 0.055), (0, 0.45, -0.015), (0, 0.50, 0.055)]
    P = [Part(tube(pts, [0.014, 0.020, 0.030, 0.034, 0.034, 0.030, 0.020, 0.014], BOIS_CLAIR).paint(lambda Q, c: mix(lin(BOIS)[None], c, smooth(0.05, 0.4, np.abs(Q[:, 1])))), 0.5, w=1.6, h=0.009)]
    P += [Part(caps((0, -0.075, 0.098), (0, 0.075, 0.098), 0.046, c=CUIR_FONCE), 0.3, w=0.8, h=0.009)]
    for s in (-1, 1): P += [Part(torus(0.030, 0.012, OR).rot(28 * s, 0, 0).at(0, 0.33 * s, 0.045), 0.95, w=0.5, h=0.006)]
    P += [Part(caps((0, -0.45, -0.018), (0, 0.45, -0.018), 0.0055, c=CREME), 0.2, w=0.4, h=0.005, ao=0)]
    return dict(parts=P, tris=2600, build=ARME)


def arme3():
    """marteau de guerre"""
    P = [Part(caps((0, -0.16, 0), (0, 0.50, 0), 0.029, 0.033, BOIS), 0.3, w=0.9)]
    P += [Part(caps((0, -0.10, 0), (0, 0.08, 0), 0.036, c=CUIR_FONCE), 0.3, w=0.6)]
    P += [Part(ball(0.045, c=OR).at(0, -0.18, 0), 0.95, w=0.5)]
    P += [Part(box(0.105, 0.110, 0.185, 0.045, ACIER).at(0, 0.56, 0).u(box(0.125, 0.130, 0.045, 0.035, ACIER_CLAIR).at(0, 0.56, 0.180), 0.03).u(box(0.125, 0.130, 0.045, 0.035, ACIER_CLAIR).at(0, 0.56, -0.180), 0.03), 0.95, w=1.6)]
    P += [Part(box(0.118, 0.124, 0.050, 0.03, OR).at(0, 0.56, 0), 0.95, w=0.9)]
    P += [Part(ball(0.040, 0.040, 0.040, 0x4FB4FF).at(0.108, 0.56, 0).mir(), 1.0, emis=0.4, w=0.6)]
    P += [Part(cone((0, 0.67, 0), (0, 0.80, 0), 0.05, 0.012, OR), 0.95, w=0.5)]
    return dict(parts=P, tris=2800, build=ARME)


def bouclier(face=BLEU, embleme=True, r=1.0):
    """écu bombé vu de face vers +x"""
    e = [(0, -0.36), (0.16, -0.20), (0.245, 0.02), (0.250, 0.24), (0.0, 0.29), (-0.250, 0.24), (-0.245, 0.02), (-0.16, -0.20)]
    bombe = lambda Q: Q + np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 1.1 * (Q[:, 0] ** 2 + 0.4 * Q[:, 1] ** 2)]).astype(F)
    corps = slab([(x * 0.93, y * 0.94) for x, y in e], 0.026, 0.014, face, e=0.08).warp(bombe, 0.85)
    bord = slab(e, 0.040, 0.018, OR, e=0.09).cut(slab([(x * 0.84, y * 0.86) for x, y in e], 0.2, 0.01, e=0.08), 0.01).warp(bombe, 0.85)
    P = [(corps.paint(lambda Q, c: c * (0.8 + 0.4 * smooth(-0.3, 0.25, Q[:, 1]))[:, None]), 0.6, 1.4), (bord, 0.95, 1.4)]
    if embleme:
        c2 = caps((0.062, 0.095, 0), (0, -0.010, 0), 0.068, 0.018).mir()
        P += [(S(lambda Q: np.maximum(c2.f(Q * np.array([1, 1, 0], F)), np.abs(Q[:, 2] - 0.022) - 0.020)).off(0.004).col(OR_CLAIR).warp(bombe, 0.85), 0.95, 0.9)]
    return [Part(v.scale(r).rot(0, 90, 0), g, w=w, h=0.010) for v, g, w in P]


def arme3b(): return dict(parts=[Part(p.vol.at(0.07, 0.06, 0.03), p.gloss, w=p.w, h=p.h) for p in bouclier()], tris=2200, build=ARME)


def arme4():
    """bâton de mage : bois noueux, croissant d'or, orbe"""
    P = [Part(tube([(0, -0.34, 0), (0.012, -0.1, 0.006), (-0.008, 0.2, -0.006), (0.006, 0.45, 0.004), (0, 0.62, 0)], [0.022, 0.028, 0.026, 0.030, 0.040], BOIS_FONCE), 0.3, w=1.2)]
    P += [Part(torus(0.044, 0.018, OR).at(0, 0.60, 0), 0.95, w=0.5)]
    arc = [(0, 0.80 - 0.150 * np.cos(a), 0.150 * np.sin(a)) for a in np.linspace(-2.45, 2.45, 9)]
    P += [Part(tube(arc, [0.010, 0.018, 0.026, 0.034, 0.038, 0.034, 0.026, 0.018, 0.010], OR), 0.95, w=1.2, h=0.009)]
    P += [Part(ball(0.090, c=0xB26BFF).at(0, 0.80, 0).paint(lambda Q, c: mix(c, lin(0xF0D4FF)[None], smooth(0.78, 0.90, Q[:, 1]))), 1.0, emis=0.75, w=1.0, h=0.009)]
    return dict(parts=P, tris=2600, build=ARME)


def arme5():
    """bâton de nécromancien : crâne et flamme verte"""
    P = [Part(tube([(0, -0.34, 0), (0.014, -0.1, 0), (-0.012, 0.2, 0), (0, 0.46, 0)], [0.022, 0.027, 0.026, 0.034], 0x4A3050), 0.3, w=1.1)]
    cr = ball(0.105, 0.098, 0.112, OS).at(0, 0.60, 0).u(box(0.062, 0.045, 0.060, 0.022, OS).at(0, 0.515, 0.030), 0.03)
    cr = cr.cut(ball(0.031, 0.034, 0.05).at(0.040, 0.590, 0.100).mir(), 0.008, 0x1A2A18).cut(ball(0.012, 0.018, 0.04).at(0, 0.545, 0.105), 0.004, 0x1A2A18)
    P += [Part(cr, 0.4, w=1.5, h=0.008)]
    P += [Part(ball(0.017, c=0xA8FF5E).at(0.040, 0.590, 0.092).mir(), 0.9, emis=1.0, w=0.4, h=0.005, ao=0)]
    for a in (0, 120, 240): P += [Part(tube([(0, 0.44, 0.03), (0, 0.50, 0.12), (0, 0.62, 0.155), (0, 0.72, 0.115)], [0.024, 0.026, 0.020, 0.006], 0x4A3050).rot(0, a + 60, 0), 0.4, w=0.6, h=0.009)]
    P += [Part(ball(0.055, 0.050, 0.055).at(0, 0.735, 0).u(caps((0, 0.75, 0), (0.012, 0.90, 0), 0.040, 0.006), 0.03).grad(0xD9FF8A, 0x5BE04A, 0.70, 0.88), 0.6, emis=1.0, w=0.8, h=0.008, ao=0)]
    return dict(parts=P, tris=2800, build=ARME)


def arme6():
    """lance-fioles de laiton"""
    P = [Part(lathe([(0.030, -0.14), (0.034, 0.10), (0.046, 0.16), (0.044, 0.34), (0.066, 0.42), (0.074, 0.47), (0.050, 0.48)], 0.014, OR), 0.9, w=1.2)]
    P += [Part(caps((0, -0.12, 0), (0, 0.06, 0), 0.036, c=CUIR_FONCE), 0.3, w=0.7)]
    roue = cyl(0.070, 0.017, 0.008, c=0xC77B3A).u(box(0.018, 0.017, 0.090, 0.007, 0xC77B3A).ring(8), 0.006).rot(90, 0, 0)
    P += [Part(roue.at(0, 0.28, 0.055), 0.9, w=0.9, h=0.008), Part(ball(0.024, c=OR_CLAIR).at(0, 0.28, 0.076), 0.95, w=0.4, h=0.007)]
    P += [Part(ball(0.105, c=0x2FE0C0).at(0, 0.575, 0).u(caps((0, 0.66, 0), (0, 0.72, 0), 0.034, c=0xBFF7EC), 0.02).paint(lambda Q, c: mix(c, lin(0xCFFFF2)[None], smooth(0.58, 0.68, Q[:, 1]) * 0.8)), 1.0, emis=0.45, w=1.1, h=0.010)]
    P += [Part(cyl(0.030, 0.024, 0.008, c=BOIS_CLAIR).at(0, 0.755, 0), 0.2, w=0.4)]
    return dict(parts=P, tris=2600, build=ARME)
