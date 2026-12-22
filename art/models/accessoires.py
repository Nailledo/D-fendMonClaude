"""Accessoires de carte : tonneau de poudre, camp de mercenaires, clins d'œil cachés, torches."""
from ..lib.batir import *

L = dict(lim=((-1.8, -0.1, -1.8), (1.9, 2.8, 1.8)))


def _tonneau(k=1.0, c0=BOIS, c1=BOIS_CLAIR):
    t = planches(lathe([(0.0, 0), (0.25, 0), (0.325, 0.33), (0.25, 0.66), (0.0, 0.66)], 0.03, soft=5), 0, 0.12, c0, c1).cut(cyl(0.215, 0.05, 0.01).at(0, 0.67, 0), 0.01)
    c = union(torus(0.288, 0.026).etire(1, 1.4, 1).at(0, 0.13, 0), torus(0.288, 0.026).etire(1, 1.4, 1).at(0, 0.53, 0)).col(ACIER_FONCE)
    return [Part(t.scale(k), 0.25, w=1.4, h=0.014 * k), Part(c.scale(k), 0.85, w=0.9, h=0.011 * k)]


def poudre():
    P = _tonneau()
    cr = caps((-0.10, 0.23, 0.31), (0.10, 0.43, 0.31), 0.030).u(caps((0.10, 0.23, 0.31), (-0.10, 0.43, 0.31), 0.030), 0.01).warp(lambda Q: Q + np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.32 - np.sqrt(np.maximum(0.1024 - Q[:, 0] ** 2, 0.001))]).astype(F), 0.85)
    P += [Part(cr.col(ROUGE), 0.4, w=0.8, h=0.009)]
    P += [Part(tube([(0.04, 0.64, 0.0), (0.07, 0.78, 0.02), (0.15, 0.84, 0.0), (0.20, 0.93, 0.0)], 0.020, LIN), 0.1, w=0.5, h=0.009), flamme(0.20, 0.93, 0.0, 0.040)]
    for q in _tonneau(0.66, ROUGE_FONCE, ROUGE): P += [Part(q.vol.rot(0, 30, 0).at(0.50, 0, 0.20), q.gloss, w=q.w * 0.7, h=q.h)]
    P += [Part(rocher(0.20, 0.09, 0.16, 4, 0x2B2836, 0x57516B).at(-0.38, 0.04, 0.24), 0.2, w=0.4, h=0.014)]
    return dict(parts=P, tris=3600, build=L)


def camp():
    """tente ronde rayée, bannière, feu, lances et coffre de solde"""
    P = []
    a, b = lin(0xF3E3BE), lin(0xC9403A)
    n = 8

    def f(Q):
        ang, r = np.arctan2(Q[:, 0], Q[:, 2] + 0.15), np.hypot(Q[:, 0], Q[:, 2] + 0.15)
        y = Q[:, 1]
        pli = 1 + 0.05 * np.cos(ang * n) * smooth(1.5, 0.3, y)
        R = np.where(y < 0.62, 0.90 + 0.05 * (0.62 - y), 1.02 * np.maximum(1 - (y - 0.62) / 1.05, 0) ** 1.25 + 0.03) * pli
        return np.maximum((r - R) * 0.62, np.maximum(-y, y - 1.66))
    toile = S(f, lambda Q: mix(a[None], b[None], smooth(-0.12, 0.12, np.cos(np.arctan2(Q[:, 0], Q[:, 2] + 0.15) * n))))
    por = slab([(-0.26, -0.05), (0.26, -0.05), (0.0, 0.80)], 0.40, 0.03, e=0.06).at(0, 0, 0.80)
    P += [Part(toile.cut(por, 0.03, 0x3A2430), 0.12, w=2.4, h=0.022)]
    P += [Part(torus(0.985, 0.040).at(0, 0.62, -0.15).cut(box(0.24, 0.2, 0.4).at(0, 0.6, 0.9), 0.02).col(OR), 0.7, w=1.0, h=0.018), Part(ball(0.075, c=OR).at(0, 1.72, -0.15), 0.95, w=0.4, h=0.014)]
    P += [Part(caps((1.12, 0, -0.35), (1.12, 2.10, -0.35), 0.038, 0.030, BOIS_FONCE), 0.3, w=0.5, h=0.014), Part(ball(0.060, c=OR).at(1.12, 2.13, -0.35), 0.95, w=0.3, h=0.012)]
    dr = slab([(0, 2.0), (0.52, 1.92), (0.40, 1.74), (0.52, 1.54), (0, 1.50)], 0.018, 0.014, e=0.03).warp(lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.03 * np.sin(Q[:, 0] * 11)]).astype(F), 0.85).at(1.15, 0, -0.35)
    P += [Part(dr.grad(ROUGE_FONCE, ROUGE, 1.5, 2.0), 0.1, w=0.7, h=0.013)]
    P += [Part(union(*[rocher(0.085, 0.065, 0.085, i).at(-0.45 + 0.27 * np.sin(q), 0.035, 1.05 + 0.27 * np.cos(q)) for i, q in enumerate(np.arange(8) * TAU / 8)]), 0.15, w=1.0, h=0.014)]
    P += [Part(caps((-0.62, 0.05, 0.95), (-0.28, 0.13, 1.15), 0.045).u(caps((-0.60, 0.05, 1.17), (-0.32, 0.13, 0.93), 0.045)).col(BOIS_FONCE), 0.2, w=0.5, h=0.013), flamme(-0.45, 0.10, 1.05, 0.105)]
    for z in (-0.32, 0.0, 0.32):
        P += [Part(caps((-0.98, 0.0, z), (-1.16, 1.32, z * 0.7), 0.026, c=BOIS), 0.3, w=0.3, h=0.012), Part(ball(0.050, 0.120, 0.022, ACIER_CLAIR).at(-1.175, 1.43, z * 0.68), 0.95, w=0.4, h=0.011)]
    P += [Part(caps((-1.03, 0.55, -0.45), (-1.03, 0.55, 0.45), 0.036, c=BOIS_FONCE), 0.3, w=0.3, h=0.013)]
    cof = box(0.27, 0.14, 0.18, 0.03, BOIS).at(0.82, 0.14, 0.82)
    P += [Part(planches(cof, 1, 0.095), 0.25, w=0.6, h=0.013), Part(box(0.045, 0.155, 0.195, 0.02, OR).at(0.62, 0.145, 0.82).u(box(0.045, 0.155, 0.195, 0.02, OR).at(1.02, 0.145, 0.82)), 0.95, w=0.5, h=0.012)]
    P += [Part(union(*[ball(0.062, 0.030, 0.062).at(0.82 + x, 0.30 + y, 0.82 + z) for x, y, z in ((-0.12, 0, 0.05), (0.0, 0.01, -0.06), (0.12, 0, 0.04), (0.02, 0.045, 0.03), (-0.07, 0.05, -0.03), (0.09, 0.05, -0.05))]).col(OR_CLAIR), 0.95, w=0.8, h=0.011)]
    return dict(parts=P, tris=9000, build=L)


def mouton():
    """mouton nuage (il regarde vers +x, comme l'ancien)"""
    b = [(0, 0.47, 0, 0.25)] + [(0.27 * np.sin(q) * 0.72, 0.47 + 0.10 * np.cos(q * 2.0), 0.27 * np.cos(q) * 1.05, 0.145) for q in np.arange(8) * TAU / 8] + [(0.0, 0.68, 0.10, 0.14), (0.02, 0.68, -0.12, 0.14), (0.0, 0.33, 0.12, 0.15), (0.0, 0.33, -0.12, 0.15)]
    P = [Part(union(*[ball(r).at(x, y, z) for x, y, z, r in b], k=0.03).grad(0xD8D3E6, 0xFFFFFF, 0.25, 0.62), 0.05, w=2.0, h=0.015)]
    t = ball(0.115, 0.125, 0.115).at(0, 0.60, 0.40).u(ball(0.088, 0.075, 0.085).at(0, 0.545, 0.485), 0.05).u(ball(0.095, 0.036, 0.050).rot(0, 0, -22).at(0.150, 0.615, 0.375).mir(), 0.02)
    P += [Part(t.col(0x4A4058), 0.2, w=1.1, h=0.011)]
    P += [Part(union(ball(0.080).at(0, 0.725, 0.375), ball(0.062).at(0.060, 0.705, 0.375).mir(), k=0.02).col(BLANC), 0.05, w=0.6, h=0.011)]
    P += yeux(0.052, 0.620, 0.490, 0.030, iris=None)
    P += [Part(union(*[caps((x, 0.26, z), (x, 0.045, z), 0.046, 0.042) for x in (-0.12, 0.12) for z in (-0.17, 0.17)]).col(0x4A4058), 0.2, w=0.8, h=0.012)]
    P = [Part(p.vol.rot(0, 90, 0), p.gloss, p.emis, h=p.h, w=p.w, ao=p.ao) for p in P]
    return dict(parts=P, tris=3000, build=L)


def epee_rocher():
    from .armes import epee
    P = [Part(rocher(0.56, 0.34, 0.46, 6, mousse=0.8).at(0, 0.16, 0), 0.18, w=1.4, h=0.018)]
    for q in epee(0.86, 0.064, 0.17): P += [Part(q.vol.rot(180, 0, 0).rot(0, 90, 6).at(0.02, 1.30, 0), q.gloss, q.emis, w=q.w, h=q.h)]
    return dict(parts=P, tris=3400, build=L)


def puits():
    P = [Part(tour_ronde([(0.0, 0.0), (0.60, 0.0), (0.55, 0.12), (0.52, 0.45), (0.0, 0.45)], 9, 0.17, 0.028).cut(cyl(0.38, 0.4, 0.02).at(0, 0.62, 0), 0.03), 0.18, w=1.4, h=0.014)]
    P += [Part(torus(0.465, 0.085, PIERRE_CLAIRE).etire(1, 0.75, 1).at(0, 0.50, 0), 0.18, w=1.0, h=0.014), Part(cyl(0.40, 0.012, 0.005, c=0x2D8FD0).at(0, 0.33, 0), 0.9, w=0.4, h=0.014)]
    P += [Part(union(*[caps((x, 0.40, 0), (x * 0.96, 1.32, 0), 0.055, 0.050) for x in (-0.47, 0.47)], caps((-0.50, 1.02, 0), (0.62, 1.02, 0), 0.040)).col(BOIS), 0.25, w=0.9, h=0.014)]
    P += [Part(toit_long(0.72, 0.50, 1.16, 0.46, 5, 3, 0xA8372C, 0xEE7D55, 0.05, 0.028), 0.3, w=2.4, h=0.011)]
    P += [Part(caps((0.06, 1.02, 0), (0.06, 0.80, 0), 0.014, c=LIN), 0.1, w=0.2, h=0.009), Part(planches(cyl(0.085, 0.085, 0.012, 0.105), 0, 0.05).at(0.06, 0.70, 0), 0.25, w=0.5, h=0.010)]
    return dict(parts=P, tris=4600, build=L)


def torche():
    """poteau de torche au bord des emplacements (la flamme est ajoutée par le jeu, à 1,64 m)"""
    P = [Part(tube([(0, 0, 0), (0.025, 0.5, 0.01), (-0.015, 1.0, 0), (0, 1.48, 0)], [0.100, 0.076, 0.070, 0.080], BOIS).grad(BOIS_FONCE, BOIS, 0.0, 1.2), 0.2, w=1.0, h=0.016)]
    P += [Part(lathe([(0.0, 1.44), (0.085, 1.44), (0.115, 1.52), (0.190, 1.64), (0.150, 1.655), (0.0, 1.60)], 0.015, ACIER_FONCE).u(torus(0.092, 0.026, ACIER_FONCE).at(0, 1.42, 0)), 0.85, w=1.2, h=0.012)]
    P += [Part(union(*[rocher(0.10, 0.07, 0.09, i).at(0.12 * np.sin(q), 0.03, 0.12 * np.cos(q)) for i, q in enumerate((0.4, 2.3, 4.4))]), 0.15, w=0.6, h=0.016)]
    return dict(parts=P, tris=800, build=L)
