"""Pièces communes aux personnages : yeux, mains, dents…"""
from .sculpt import *
from .palette import *
from .figure import *


def yeux(x, y, z, r=0.05, iris=IRIS_BLEU, blanc=BLANC, tourne=14, paupiere=None, colere=0.0, ferme=0.25, regard=0.0, reflet=True, part=CORPS, pivot=(0, 0, 0)):
    """deux grands yeux : blanc, iris, pupille, reflet, et une paupière (colere > 0 : penchée vers le nez).
    ferme : part de l'œil couverte par la paupière ; iris=None : pupille seule"""
    k = dict(part=part, pivot=pivot)
    pose = lambda v: v.rot(0, tourne, 0).at(x, y, z).mir()
    P = [Part(pose(ball(r, r * 1.2, r * 0.62, blanc)), 0.7, w=1.0, h=r * 0.12, ao=0.35, **k)]
    zi = r * 0.40
    if iris is not None:
        P += [Part(pose(ball(r * 0.66, r * 0.82, r * 0.40, iris).paint(lambda Q, c: c * (0.75 + 0.9 * smooth(r * 0.5, -r * 0.7, Q[:, 1]))[:, None]).at(-regard, -r * 0.05, zi)), 0.8, w=0.8, h=r * 0.10, ao=0, **k)]
        P += [Part(pose(ball(r * 0.36, r * 0.48, r * 0.24, NOIR).at(-regard, -r * 0.05, zi + r * 0.26)), 0.9, w=0.7, h=r * 0.07, ao=0, **k)]
        zr = zi + r * 0.42
    else:
        P += [Part(pose(ball(r * 0.34, r * 0.46, r * 0.30, NOIR).at(-regard, -r * 0.1, zi + r * 0.04)), 0.9, w=0.7, h=r * 0.07, ao=0, **k)]
        zr = zi + r * 0.24
    if reflet:
        g = ball(r * 0.15, r * 0.18, r * 0.12, BLANC)
        # même côté pour les deux yeux : la lumière vient d'en haut à gauche
        a = g.at(-regard + r * 0.16, r * 0.28, zr).rot(0, tourne, 0).at(x, y, z)
        b = g.at(regard + r * 0.16, r * 0.28, zr).rot(0, -tourne, 0).at(-x, y, z)
        P += [Part(a.u(b), 0.9, emis=0.7, w=0.3, h=r * 0.05, ao=0, **k)]
    if paupiere is not None:
        coque = ball(r * 1.13, r * 1.33, r * 0.80, paupiere)
        lim = r * 1.2 * (1 - 2 * ferme)
        P += [Part(pose(coque.inter(half((colere, -1, 0), -lim / math.sqrt(1 + colere * colere)), r * 0.08)), 0.15, w=0.8, h=r * 0.12, ao=0.6, **k)]
    return P


def poing(x, y, z, r, c, doigts=4, vers=1):
    """main fermée sur un manche vertical : paume, pouce, doigts enroulés (côté x > 0)"""
    m = ball(r, r * 0.95, r * 1.05, c).at(x, y, z)
    m = m.u(ball(r * 0.36, r * 0.44, r * 0.52, c).at(x - r * 0.52, y + r * 0.10, z + r * 0.82), r * 0.3)
    for k in range(doigts):
        m = m.u(ball(r * 0.34, r * 1.05 / doigts, r * 0.46, c).at(x + r * (0.32 - 0.05 * k), y + r * (0.62 - 1.24 * k / max(1, doigts - 1)), z + r * 0.72), r * 0.14)
    return m


def cone(a, b, r, bout=0.006, c=OS):
    """pointe : corne, dent, griffe"""
    return caps(a, b, r, bout, c)


def lever(parts, deg, y, z=0.0):
    """relève un groupe de pièces (la tête) vers la caméra, qui regarde le jeu d'en haut"""
    return [Part(p.vol.at(0, -y, -z).rot(-deg, 0, 0).at(0, y, z), p.gloss, p.emis, p.part, p.pivot, p.h, p.w, p.skin, p.ao, p.name) for p in parts]
