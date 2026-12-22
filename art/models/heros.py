"""Héros : figurines trapues, grosse tête, grandes mains. Le bras droit (x < 0) tient l'arme."""
from ..lib.sculpt import *
from ..lib.palette import *
from ..lib.figure import *
from ..lib.pieces import *

EP_G, EP_D = (0.215, 0.655, 0.0), (-0.215, 0.655, 0.0)
HA_G, HA_D = (0.095, 0.33, 0.0), (-0.095, 0.33, 0.0)


def samuel():
    P = []
    # ---- tête
    tete = ball(0.228, 0.215, 0.215, PEAU).at(0, 0.925, 0.0)
    tete = tete.u(ball(0.15, 0.10, 0.13, PEAU).at(0, 0.83, 0.075), 0.08)
    tete = tete.u(ball(0.042, 0.036, 0.040, PEAU).at(0, 0.895, 0.228), 0.03)
    joue = lin(PEAU_JOUE)
    tete = tete.paint(lambda P_, c: mix(c, joue[None], 0.75 * np.exp(-(((np.abs(P_[:, 0]) - 0.135) / 0.045) ** 2 + ((P_[:, 1] - 0.868) / 0.035) ** 2)) * (P_[:, 2] > 0.05)))
    tete = tete.cut(tube([(-0.062, 0.838, 0.205), (-0.03, 0.820, 0.222), (0.0, 0.815, 0.227), (0.03, 0.820, 0.222), (0.062, 0.838, 0.205)], [0.007, 0.012, 0.014, 0.012, 0.007]), 0.006, BOUCHE)
    P += [Part(tete, 0.12, w=1.6, skin=True)]
    P += yeux(0.084, 0.925, 0.176, 0.056)
    P += [Part(tube([(0.036, 1.008, 0.205), (0.088, 1.030, 0.196), (0.142, 1.006, 0.168)], [0.014, 0.020, 0.011], POIL_BRUN).mir(), 0.1, w=0.7, h=0.007)]
    # ---- casque : une coque d'acier un peu trop grande, ouverte sur le visage
    coque = ball(0.272, 0.262, 0.268).at(0, 0.965, -0.012).u(cyl(0.262, 0.075, 0.03, 0.27).at(0, 0.885, -0.014), 0.05)
    jour = box(0.186, 0.20, 0.2, 0.10).at(0, 0.872, 0.235)
    casque = coque.cut(jour, 0.012).cut(half((0, 1, 0), 0.80), 0.01).cut(ball(0.235, 0.225, 0.232).at(0, 0.94, -0.005))
    casque = casque.grad(ACIER, ACIER_CLAIR, 0.9, 1.2)
    P += [Part(casque, 0.95, w=1.5)]
    lisere = coque.off(0.012).inter(S(lambda Q: np.abs(jour.f(Q) - 0.016) - 0.02), 0.012).cut(half((0, 1, 0), 0.795), 0.008).cut(half((0, 0, 1), 0.04), 0.01)
    P += [Part(lisere.col(OR), 0.95, w=1.1, h=0.008)]
    crete = torus(0.272, 0.024).rot(0, 0, 90).at(0, 0.958, -0.012).inter(half((0, -1, 0), -1.0), 0.02).inter(half((0, 0, 1), 0.200), 0.03)
    P += [Part(crete.col(OR), 0.95, w=0.8, h=0.009)]
    P += [Part(ball(0.02, c=OR_CLAIR).at(0.245, 0.955, 0.075).mir(), 0.95, w=0.3, h=0.007)]
    # plumet
    pl = tube([(0, 1.20, 0.02), (0, 1.335, -0.03), (0, 1.37, -0.15), (0, 1.27, -0.27), (0, 1.12, -0.335)], [0.030, 0.062, 0.080, 0.070, 0.022], BLEU)
    pl = pl.u(tube([(0.02, 1.25, -0.03), (0.055, 1.30, -0.17), (0.075, 1.17, -0.27)], [0.03, 0.05, 0.012], BLEU).mir(), 0.03).grad(BLEU, BLEU_CLAIR, 1.12, 1.42)
    P += [Part(pl, 0.2, w=1.1)]
    P = lever(P, 10, 0.74)
    # ---- tunique : corps fondu, jupe évasée
    torse = ball(0.185, 0.165, 0.142).at(0, 0.605, 0).u(ball(0.170, 0.14, 0.138).at(0, 0.47, 0.004), 0.09)
    jupe = lathe([(0.05, 0.50), (0.158, 0.49), (0.205, 0.36), (0.226, 0.262), (0.19, 0.262), (0.05, 0.30)][::-1], 0.016)
    plis = lambda Q: Q * np.column_stack([1 + 0.045 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 8) * smooth(0.48, 0.28, Q[:, 1]), np.ones(len(Q)), 1 + 0.045 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 8) * smooth(0.48, 0.28, Q[:, 1])]).astype(F)
    jupe = S(jupe.f).warp(plis, 0.9)
    tunique = S(torse.f).u(jupe, 0.05).grad(BLEU_NUIT, BLEU, 0.24, 0.62)
    P += [Part(tunique, 0.12, w=1.5)]
    P += [Part(jupe.wear(between(0.262, 0.292), 0.009, OR, 0.01), 0.6, w=0.9, h=0.008)]
    # cœur doré sur la poitrine : « chevalier au grand cœur »
    coeur2d = caps((0.034, 0.655, 0.0), (0.0, 0.602, 0.0), 0.038, 0.012).mir()
    coeur = S(lambda Q: coeur2d.f(Q * np.array([1, 1, 0], F)))
    P += [Part(torse.off(0.014).inter(coeur, 0.008).inter(half((0, 0, -1), 0), 0.01).col(OR), 0.7, w=0.6, h=0.007)]
    P += [Part(S(tunique.f).wear(between(0.445, 0.495), 0.014, CUIR), 0.3, w=0.8, h=0.009)]
    P += [Part(box(0.044, 0.038, 0.016, 0.013, OR).cut(box(0.024, 0.018, 0.03, 0.006), 0.004).at(0, 0.47, 0.172), 0.95, w=0.5, h=0.006)]
    # petit four glissé dans la ceinture
    P += [Part(cyl(0.034, 0.022, 0.010, 0.040, LIN).rot(18, 0, 0).at(0.115, 0.505, 0.130), 0.1, w=0.35, h=0.006), Part(ball(0.041, 0.028, 0.041, 0xFF8FB8).rot(18, 0, 0).at(0.115, 0.530, 0.137).u(ball(0.013, c=ROUGE).at(0.113, 0.560, 0.142), 0.004, 0), 0.6, w=0.4, h=0.006)]
    P += [Part(torus(0.115, 0.034, sy=0.9).at(0, 0.735, 0).col(ACIER), 0.9, w=0.7, h=0.009)]
    # ---- cape
    ang = lambda Q: np.arctan2(Q[:, 0], -Q[:, 2])
    ray = lambda Q: np.hypot(Q[:, 0] * 0.92, Q[:, 2])
    def f_cape(Q):
        t = np.clip((0.72 - Q[:, 1]) / 0.56, 0, 1)
        R = 0.165 + 0.165 * t ** 0.9 + 0.014 * t * np.sin(ang(Q) * 9)
        d = np.abs(ray(Q) - R) - 0.012
        larg = np.abs(ang(Q)) * R - (0.165 + 0.13 * t)
        y = np.maximum(Q[:, 1] - 0.72, 0.17 + 0.02 * np.cos(ang(Q) * 9) - Q[:, 1])
        return np.maximum(np.maximum(d, larg * 0.8), y) * 0.75
    P += [Part(S(f_cape).off(0.004).grad(ROUGE_FONCE, ROUGE, 0.12, 0.70), 0.15, w=1.4, h=0.010)]
    # ---- bras : manche, gantelet, main fermée ; épaulière
    for sx, part, piv in ((1, BRAS_G, EP_G), (-1, BRAS_D, EP_D)):
        m = lambda v: v if sx > 0 else v.flip()
        P += [Part(m(caps((0.215, 0.640, 0), (0.272, 0.49, 0.012), 0.066, 0.058, BLEU)), 0.12, part=part, pivot=piv, w=0.8)]
        P += [Part(m(ball(0.108, 0.092, 0.112).inter(half((0, -1, 0), 0.012), 0.012).rot(0, 0, -24).at(0.226, 0.668, 0).grad(ACIER, ACIER_CLAIR, 0.63, 0.76)), 0.95, part=part, pivot=piv, w=0.9)]
        P += [Part(m(torus(0.106, 0.0135).etire(1, 1, 1.04).at(0, -0.012, 0).rot(0, 0, -24).at(0.226, 0.668, 0).col(OR)), 0.95, part=part, pivot=piv, w=0.8, h=0.007)]
        P += [Part(m(cyl(0.052, 0.052, 0.014, 0.078).rot(0, 0, 14).rot(-8, 0, 0).at(0.281, 0.470, 0.018).col(ACIER)), 0.95, part=part, pivot=piv, w=0.7)]
        P += [Part(m(poing(0.297, 0.368, 0.035, 0.068, CUIR_CLAIR)), 0.25, part=part, pivot=piv, w=1.1, h=0.008)]
    # ---- jambes : chausses, bottes d'acier
    for sx, part, piv in ((1, JAMBE_G, HA_G), (-1, JAMBE_D, HA_D)):
        m = lambda v: v if sx > 0 else v.flip()
        P += [Part(m(caps((0.092, 0.31, 0), (0.100, 0.14, 0), 0.074, 0.066, GRIS_TISSU)), 0.1, part=part, pivot=piv, w=0.5)]
        b = caps((0.102, 0.165, -0.008), (0.104, 0.07, -0.008), 0.080, 0.078).u(ball(0.082, 0.070, 0.120).at(0.110, 0.055, 0.045), 0.05).inter(half((0, -1, 0), 0), 0.015)
        P += [Part(m(b.grad(ACIER_FONCE, ACIER, 0, 0.16)), 0.85, part=part, pivot=piv, w=0.9)]
        P += [Part(m(torus(0.078, 0.017).at(0.101, 0.200, -0.006).col(OR)), 0.9, part=part, pivot=piv, w=0.4, h=0.008)]
    return dict(parts=P, tris=12000, height=1.42)
