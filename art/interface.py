"""
Objets de l'interface (icônes, titre) : sculptés comme les modèles du jeu, rendus en images par Cycles.
  python art/interface.py [nom…] [-j n] [--sortie dossier]
Sans nom : tout. Sortie : packages/client/public/ui/*.webp (fond transparent).
"""
import math
import os
import subprocess
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
SORTIE = os.path.join(os.path.dirname(ICI), 'packages', 'client', 'public', 'ui')
from art.lib.batir import *
from art.models import armes

RUBIS, RUBIS_CLAIR, RUBIS_FONCE = 0xD3203A, 0xFF6A6E, 0x7C1230
NUIT, NUIT_CLAIR = 0x27306A, 0x4A5CB8
EMERAUDE, EMERAUDE_CLAIR = 0x3FAE4C, 0xA8EE62


def tourne(parts, rx=0, ry=0, rz=0, k=1.0, x=0, y=0, z=0):
    """repose un groupe de morceaux"""
    return [Part(p.vol.scale(k).rot(rx, ry, rz).at(x, y, z), p.gloss, p.emis, h=(p.h or 0.012) * max(k, 0.7), w=p.w, ao=p.ao) for p in parts]


def plat(vol, prof):
    """volume 2D (vu de face) bombé en z : une goutte de peinture épaisse"""
    return S(lambda Q: np.maximum(vol.f(Q * np.array([1, 1, 0], F)), np.abs(Q[:, 2]) - prof), vol.c)


def coeur2(k=1.0, y=0.0):
    a = lambda s: caps((0.158 * s * k, 0.120 * k + y, 0), (0.0, -0.285 * k + y, 0), 0.195 * k, 0.050 * k)
    return a(1).u(a(-1), 0.050 * k)


def coeur(c0=RUBIS_FONCE, c1=RUBIS_CLAIR, c=RUBIS, k=1.0, ep=1.0, gloss=0.9):
    v = coeur2(k).etire(1, 1, 0.95 * ep)
    v = S(v.f, lambda Q: mix(mix(lin(c0)[None], lin(c)[None], smooth(-0.42 * k, -0.05 * k, Q[:, 1])), lin(c1)[None], smooth(0.10 * k, 0.34 * k, Q[:, 1]) * 0.8))
    return [Part(v, gloss, w=2, h=0.012 * k)]


def medaille(c0, c1, r=0.52):
    """médaillon : émail bombé dans un anneau d'or"""
    fond = lathe([(0, -0.05), (r * 0.94, -0.05), (r * 0.94, 0.02), (r * 0.6, 0.075), (0, 0.09)], 0.02).rot(90, 0, 0)
    fond = S(fond.f, lambda Q: mix(lin(c0)[None], lin(c1)[None], smooth(-r, r * 0.8, Q[:, 1] - 0.25 * Q[:, 0])))
    return [Part(fond, 0.75, w=2, h=0.013), Part(torus(r, 0.060).rot(90, 0, 0).at(0, 0, 0.02).grad(0xDD8A12, OR_CLAIR, -r, r), 0.97, w=2, h=0.011)]


def etoile(c0, c1, c2, gloss=0.95):
    n = [((0.52 if k % 2 == 0 else 0.255) * math.sin(k * math.pi / 5), (0.52 if k % 2 == 0 else 0.255) * math.cos(k * math.pi / 5)) for k in range(10)]
    v = slab(n, 0.16, 0.10, e=0.085)
    # arêtes adoucies : chaque branche a un dos
    v = S(lambda Q, f=v.f: f(Q) + 0.10 * smooth(0.02, 0.30, np.hypot(Q[:, 0], Q[:, 1])) * np.abs(Q[:, 2]) / 0.16)
    return [Part(S(v.f, lambda Q: mix(mix(lin(c0)[None], lin(c1)[None], smooth(-0.5, 0.1, Q[:, 1])), lin(c2)[None], smooth(0.15, 0.5, Q[:, 1] - Q[:, 0] * 0.4))), gloss, w=2, h=0.012)]


def crane(k=1.0, c=OS, y=0.0):
    v = ball(0.300, 0.275, 0.29, c).at(0, 0.075, 0).u(box(0.165, 0.115, 0.15, 0.06, c).at(0, -0.195, 0.05), 0.09)
    v = v.u(ball(0.075, 0.055, 0.08, c).at(0.185, -0.075, 0.185).mir(), 0.05)
    v = v.cut(ball(0.098, 0.105, 0.17).rot(0, 0, 10).at(0.125, 0.020, 0.260).mir(), 0.025, 0x2A1228)
    v = v.cut(caps((0, -0.055, 0.32), (0, -0.095, 0.32), 0.030, 0.046), 0.012, 0x2A1228)
    for x in (-0.085, 0.0, 0.085): v = v.cut(box(0.011, 0.060, 0.09, 0.008).at(x, -0.290, 0.20), 0.008, 0x5A3548)
    v = v.at(0, y, 0)
    return [Part(v.scale(k), 0.55, w=3, h=0.010 * k)]


def epees(k=1.0):
    P = []
    for s in (-1, 1):
        for q in armes.epee(0.86, 0.075, 0.17): P += tourne([q], 0, 90, 0) if s > 0 else tourne([q], 0, -90, 0)
        P[-len(armes.epee(0.86, 0.075, 0.17)):] = tourne(P[-5:], 0, 0, 42 * s, k, 0.30 * s * k, -0.30 * k, 0.05 * s)
    return P


def fleche(c0, c1, c2):
    v = slab([(0, 0.50), (0.42, 0.06), (0.20, 0.06), (0.20, -0.42), (-0.20, -0.42), (-0.20, 0.06), (-0.42, 0.06)], 0.13, 0.085, e=0.07)
    return [Part(S(v.f, lambda Q: mix(mix(lin(c0)[None], lin(c1)[None], smooth(-0.45, 0.05, Q[:, 1])), lin(c2)[None], smooth(0.05, 0.5, Q[:, 1]))), 0.85, w=2, h=0.012)]


def piece(k=1.0):
    d = lathe([(0, -0.075), (0.45, -0.075), (0.47, 0), (0.45, 0.075), (0, 0.075)], 0.03).rot(90, 0, 0).cut(cyl(0.355, 0.05, 0.02).rot(90, 0, 0).at(0, 0, 0.095), 0.015)
    d = S(d.f, lambda Q: mix(lin(0xEE9A12)[None], lin(0xFFD95A)[None], smooth(-0.45, 0.40, Q[:, 1])))
    c = plat(coeur2(0.62, 0.02), 0.095).off(0.004).inter(S(lambda Q: np.abs(Q[:, 2]) - 0.085), 0.02)
    P = [Part(d, 0.95, w=2, h=0.011), Part(c.col(0xFFEBA0), 0.95, w=1.5, h=0.010)]
    return tourne(P, k=k)


def bourse():
    v = ball(0.40, 0.34, 0.33).at(0, -0.14, 0).u(lathe([(0, 0.10), (0.14, 0.12), (0.125, 0.20), (0.23, 0.36), (0, 0.33)], 0.03), 0.10)
    v = S(lambda Q, f=v.f: f(Q) - 0.012 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 9) * smooth(-0.1, 0.25, Q[:, 1]))
    v = v.grad(CUIR, CUIR_CLAIR, -0.45, 0.25)
    P = [Part(v, 0.3, w=2, h=0.012), Part(torus(0.150, 0.030, OR).at(0, 0.165, 0), 0.95, w=1, h=0.010)]
    P += tourne([Part(plat(coeur2(0.46), 0.05).off(0.006).col(OR_CLAIR), 0.95, h=0.009)], x=0, y=-0.13, z=0.33)
    for x, y, z, r in ((0.36, -0.36, 0.22, 25), (0.18, -0.43, 0.34, -10)): P += tourne(piece(0.34), 70, r, 0, 1, x, y, z)
    return P


def cadenas():
    P = [Part(tube([(-0.20, -0.02, 0), (-0.20, 0.22, 0), (0, 0.43, 0), (0.20, 0.22, 0), (0.20, -0.02, 0)], [0.062] * 5, ACIER_CLAIR), 0.97, w=1.5, h=0.011)]
    P += [Part(box(0.34, 0.27, 0.15, 0.09).at(0, -0.20, 0).grad(0xDD8A12, OR_CLAIR, -0.5, 0.05).cut(caps((0, -0.15, 0.17), (0, -0.16, 0.17), 0.062), 0.01, 0x3A1C22).cut(caps((0, -0.17, 0.17), (0, -0.30, 0.17), 0.026, 0.036), 0.01, 0x3A1C22), 0.93, w=2, h=0.011)]
    return P


def cadeau():
    P = [Part(box(0.36, 0.25, 0.32, 0.04).at(0, -0.18, 0).grad(RUBIS_FONCE, RUBIS, -0.45, 0.0), 0.5, w=2), Part(box(0.41, 0.075, 0.37, 0.035).at(0, 0.10, 0).grad(RUBIS, RUBIS_CLAIR, 0.02, 0.2), 0.5, w=1.5)]
    P += [Part(box(0.075, 0.262, 0.332, 0.02, OR).at(0, -0.18, 0).u(box(0.372, 0.262, 0.075, 0.02, OR).at(0, -0.18, 0)).u(box(0.080, 0.083, 0.382, 0.02, OR).at(0, 0.10, 0)).u(box(0.422, 0.083, 0.080, 0.02, OR).at(0, 0.10, 0)), 0.9, w=1.5)]
    P += [Part(torus(0.115, 0.045, OR_CLAIR).etire(1.25, 1, 1).rot(90, 0, 0).rot(0, 0, 28).at(0.145, 0.285, 0).mir().u(ball(0.062, c=OR).at(0, 0.20, 0)), 0.9, w=1.2, h=0.010)]
    return P


def coupe():
    P = [Part(lathe([(0, -0.14), (0.06, -0.14), (0.24, -0.02), (0.31, 0.20), (0.34, 0.44), (0.28, 0.45), (0.25, 0.22), (0, 0.10)], 0.02).grad(0xDD8A12, OR_CLAIR, -0.15, 0.4), 0.97, w=2, h=0.011)]
    P += [Part(torus(0.125, 0.036, OR).rot(90, 0, 0).at(0.375, 0.24, 0).mir(), 0.95, w=1.2, h=0.010)]
    P += [Part(lathe([(0.055, -0.36), (0.05, -0.25), (0.085, -0.19), (0.05, -0.12)], 0.015, OR), 0.95, w=0.8, h=0.010), Part(lathe([(0.23, -0.50), (0.23, -0.40), (0.15, -0.37), (0.10, -0.33)], 0.02, 0x6B2F3A), 0.6, w=1)]
    P += tourne(etoile(0xDD8A12, OR_CLAIR, 0xFFF6CF), k=0.36, y=0.20, z=0.31)
    return P


def drapeau():
    fl = slab([(0, 0.44), (0.62, 0.40), (0.50, 0.22), (0.62, 0.02), (0, 0.0)], 0.022, 0.018, e=0.03).warp(lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.055 * np.sin(Q[:, 0] * 10)]).astype(F), 0.75).at(-0.24, 0.02, 0)
    P = [Part(fl.grad(BLEU_NUIT, BLEU_CLAIR, 0.0, 0.5), 0.35, w=2), Part(caps((-0.26, -0.52, 0), (-0.26, 0.50, 0), 0.036, 0.030, BOIS), 0.4, w=1, h=0.010), Part(ball(0.066, c=OR).at(-0.26, 0.53, 0), 0.97, w=0.7, h=0.009)]
    P += tourne([Part(plat(coeur2(0.42), 0.05).off(0.004).col(OR_CLAIR), 0.95, h=0.009)], x=0.03, y=0.25, z=0.045)
    P += [Part(rocher(0.17, 0.09, 0.13, 3).at(-0.24, -0.50, 0.02), 0.2, w=0.8)]
    return P


def cible():
    P = [Part(lathe([(0, -0.06), (0.46, -0.06), (0.49, 0), (0.44, 0.05), (0, 0.06)], 0.02, 0xFFF4DC).rot(90, 0, 0), 0.4, w=1.5, h=0.011)]
    # anneaux rouges en relief : bords nets quelle que soit la taille
    P += [Part(torus(R, r).etire(1, 0.55, 1).rot(90, 0, 0).at(0, 0, 0.082).grad(RUBIS_FONCE, 0xEE4A48, -0.45, 0.4), 0.6, w=2.4, h=0.008) for R, r in ((0.41, 0.062), (0.205, 0.058))]
    P += [Part(ball(0.085, 0.085, 0.05, OR).at(0, 0, 0.085), 0.95, w=0.8, h=0.009)]
    P += [Part(caps((0.0, 0.0, 0.05), (0.27, 0.23, 0.56), 0.026, c=BOIS_CLAIR), 0.3, w=0.8, h=0.009)]
    P += [Part(union(*[box(0.105, 0.008, 0.085, 0.006, BLEU_CLAIR).rot(0, 0, q) for q in (20, 110)]).rot(-23, 25, 0).at(0.24, 0.205, 0.50), 0.3, w=1, h=0.008)]
    return P


def livre(c0=0x6A3818, c1=0xB4763A):
    P = [Part(box(0.33, 0.44, 0.030, 0.025).at(0.01, 0, 0.115).u(box(0.33, 0.44, 0.030, 0.025).at(0.01, 0, -0.115)).u(caps((-0.32, -0.42, 0), (-0.32, 0.42, 0), 0.115).inter(box(0.13, 0.44, 0.145, 0.03).at(-0.34, 0, 0), 0.01), 0.03).grad(c0, c1, -0.45, 0.4), 0.55, w=2.4, h=0.011)]
    pages = box(0.30, 0.405, 0.09, 0.012, CREME)
    P += [Part(S(lambda Q, f=pages.f: f(Q) + 0.003 * np.sin(Q[:, 2] * 260), pages.c), 0.1, w=1, h=0.010)]
    co = box(0.085, 0.085, 0.034, 0.02, OR)
    P += [Part(union(*[co.at(x, y, 0.122) for x in (0.27,) for y in (0.37, -0.37)], box(0.022, 0.44, 0.036, 0.012, OR).at(-0.20, 0, 0.118)), 0.95, w=1, h=0.009)]
    P += tourne([Part(torus(0.150, 0.022, OR).rot(90, 0, 0), 0.95, h=0.008)] + [Part(plat(coeur2(0.52), 0.045).off(0.004).col(OR_CLAIR), 0.95, h=0.008)], x=0.06, y=0.0, z=0.140)
    P += [Part(slab([(0, 0), (0.09, 0), (0.09, -0.24), (0.045, -0.19), (0, -0.24)], 0.012, 0.01, RUBIS, e=0.01).at(0.12, -0.38, 0.03), 0.3, w=0.6, h=0.009)]
    return P


def atelier():
    """enclume et marteau"""
    e = box(0.34, 0.095, 0.15, 0.03).at(0.02, 0.02, 0).u(S(lambda Q: ball(0.26, 0.085, 0.13).at(-0.33, 0.035, 0).f(Q)), 0.05)
    e = e.u(box(0.13, 0.12, 0.10, 0.03).at(0, -0.16, 0), 0.06).u(box(0.27, 0.060, 0.17, 0.03).at(0, -0.31, 0), 0.06)
    P = [Part(S(e.f, lambda Q: mix(lin(0x5A5048)[None], lin(ACIER_CLAIR)[None], smooth(-0.35, 0.12, Q[:, 1]))), 0.92, w=2.4, h=0.012)]
    P += [Part(planches(lathe([(0, -0.52), (0.28, -0.52), (0.30, -0.37), (0, -0.37)], 0.02), 0, 0.09), 0.25, w=1)]
    m = [Part(caps((0, -0.42, 0), (0, 0.12, 0), 0.036, 0.040, BOIS_CLAIR), 0.35, w=1, h=0.010), Part(box(0.20, 0.095, 0.095, 0.035).at(0, 0.17, 0).grad(ACIER_FONCE, ACIER_CLAIR, 0.05, 0.27), 0.95, w=1.4, h=0.010), Part(box(0.045, 0.108, 0.108, 0.03, OR).at(0, 0.17, 0), 0.95, w=0.8, h=0.010)]
    P += tourne(m, 0, 0, 38, 1, -0.12, 0.36, 0.05)
    P += [Part(ball(0.035, c=0xFFE27A).at(x, y, 0.08), 0.5, emis=1, w=0.3, h=0.007, ao=0) for x, y in ((0.36, 0.26), (0.45, 0.15), (0.30, 0.16))]
    return P


def engrenage(c0=0x6C6258, c1=ACIER_CLAIR):
    v = cyl(0.33, 0.105, 0.04).u(box(0.085, 0.10, 0.10, 0.035).at(0, 0, 0.375).ring(8), 0.03).cut(cyl(0.150, 0.3, 0.02), 0.03).rot(90, 0, 0)
    return [Part(v.grad(c0, c1, -0.45, 0.4), 0.95, w=2.4, h=0.012), Part(torus(0.195, 0.038, OR).rot(90, 0, 0).at(0, 0, 0.095), 0.95, w=1, h=0.010)]


def cor():
    """cor de guerre"""
    a = np.linspace(-0.25, 2.75, 12)
    pts = [(0.36 * math.cos(t) - 0.04, 0.36 * math.sin(t) - 0.12, 0.0) for t in a]
    r = np.linspace(0.185, 0.035, 12) ** 1.0
    v = tube(pts, list(r), OS).paint(lambda Q, c: mix(lin(0x8A5A3A)[None], lin(0xFFF0CC)[None], smooth(-0.35, 0.30, Q[:, 0])))
    x0, y0 = pts[0][0], pts[0][1]
    v = v.cut(ball(0.145, 0.16, 0.145).at(x0 + 0.02, y0 - 0.12, 0), 0.02, 0x4A2230)
    P = [Part(v, 0.6, w=2.4, h=0.011)]
    for i, k in ((0, 1.10), (4, 1.10), (9, 1.25)):
        t = math.degrees(a[i])
        P += [Part(torus(r[i] * k, 0.026, OR).rot(0, 0, t).at(*pts[i]), 0.96, w=0.9, h=0.009)]
    P += [Part(tube([(pts[4][0], pts[4][1] + 0.12, 0.02), (0.30, 0.50, 0.03), (-0.20, 0.52, 0.03), (pts[9][0] - 0.02, pts[9][1] + 0.05, 0.02)], [0.018] * 4, RUBIS), 0.3, w=0.8, h=0.008)]
    return P


def coop():
    P = []
    for s, c in ((-1, RUBIS), (1, BLEU)):
        P += tourne([Part(q.vol.rot(0, -90, 0), q.gloss, w=q.w, h=0.011) for q in armes.bouclier(c, True, 1.55)], 0, 14 * s, -9 * s, 1, 0.20 * s, 0.02 - 0.03 * s, 0.10 * s)
    return P


def carte():
    f = lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.06 * np.sin(Q[:, 0] * 7)]).astype(F)
    v = box(0.44, 0.31, 0.018, 0.012).warp(f, 0.8)
    def col(Q):
        c = mix(lin(0xE8CC92)[None], lin(0xFFF3D2)[None], smooth(-0.3, 0.3, Q[:, 1]))
        c = mix(c, lin(0x7CC24A)[None], smooth(0.20, 0.13, np.hypot(Q[:, 0] + 0.24, Q[:, 1] + 0.05)) * 0.85)
        c = mix(c, lin(0xE2683C)[None], smooth(0.17, 0.10, np.hypot(Q[:, 0] - 0.25, Q[:, 1] - 0.09)) * 0.85)
        ch = np.abs(Q[:, 1] - 0.09 * np.sin(Q[:, 0] * 8) - 0.02)
        return mix(c, lin(0x7A3A22)[None], smooth(0.026, 0.014, ch) * (np.sin(Q[:, 0] * 62) > -0.2))
    P = [Part(S(v.f, col), 0.2, w=3, h=0.008)]
    P += [Part(caps((0.46 * s, -0.33, 0.06 * s * -0.2), (0.46 * s, 0.33, 0.06 * s * -0.2), 0.052).grad(0xC79A58, 0xFFEFC4, -0.35, 0.35), 0.25, w=1, h=0.010) for s in (-1, 1)]
    P += [Part(ball(0.044, c=BOIS_FONCE).at(0.46 * s, y, 0), 0.4, w=0.4, h=0.009) for s in (-1, 1) for y in (0.38, -0.38)]
    P += tourne(coeur(k=0.42), x=0.24, y=0.13, z=0.10)
    return P


def sablier():
    P = [Part(cyl(0.30, 0.045, 0.02).at(0, 0.44, 0).u(cyl(0.30, 0.045, 0.02).at(0, -0.44, 0)).grad(BOIS_FONCE, BOIS_CLAIR, -0.5, 0.5), 0.5, w=1.5)]
    P += [Part(torus(0.30, 0.026, OR).at(0, 0.44, 0).u(torus(0.30, 0.026, OR).at(0, -0.44, 0)), 0.95, w=1, h=0.010)]
    P += [Part(union(*[caps((0.25 * math.sin(a), -0.42, 0.25 * math.cos(a)), (0.25 * math.sin(a), 0.42, 0.25 * math.cos(a)), 0.026) for a in (0.9, 2.6, 3.9, 5.4)]).col(OR), 0.95, w=1, h=0.010)]
    P += [Part(lathe([(0, -0.38), (0.21, -0.36), (0.21, -0.22), (0.04, 0), (0.21, 0.22), (0.21, 0.36), (0, 0.38)], 0.03, 0xBFE6FF, soft=5).paint(lambda Q, c: mix(lin(0xFFB53A)[None], c, np.clip(smooth(-0.20, -0.14, Q[:, 1]) - smooth(-0.02, 0.0, Q[:, 1]) * smooth(0.16, 0.12, Q[:, 1]), 0, 1))), 0.95, w=2, h=0.010)]
    return P


def lune():
    v = plat(ball(0.44).cut(ball(0.40).at(0.20, 0.10, 0), 0.03), 0.17)
    v = ball(0.44, 0.44, 0.24).cut(ball(0.38, 0.38, 0.60).at(0.21, 0.10, 0), 0.05)
    return [Part(v.grad(0xE8A33A, 0xFFF4C0, -0.42, 0.42), 0.8, w=2)] + tourne(etoile(0xF2B32C, 0xFFE27A, 0xFFFFFF), k=0.30, x=0.24, y=0.16, z=0.05)


def pluie():
    v = union(ball(0.22, 0.20, 0.20).at(0.02, 0.24, 0), ball(0.17).at(-0.24, 0.13, 0), ball(0.18).at(0.27, 0.14, 0), ball(0.36, 0.13, 0.17).at(0.02, 0.06, 0), k=0.06)
    P = [Part(v.grad(0x8E9CC4, 0xFFFFFF, -0.05, 0.38), 0.3, w=2)]
    P += [Part(ball(0.062).at(x, y, 0.02).u(caps((x, y, 0.02), (x + 0.035, y + 0.16, 0.02), 0.052, 0.008), 0.02).grad(0x2E7BE0, 0x9BDcFF, y - 0.06, y + 0.14), 0.95, w=0.8, h=0.009) for x, y in ((-0.24, -0.24), (0.02, -0.36), (0.26, -0.22))]
    return P


def coffre():
    c = planches(box(0.42, 0.19, 0.27, 0.03).at(0, -0.20, 0), 1, 0.13)
    k = planches(caps((-0.39, 0, 0), (0.39, 0, 0), 0.27).inter(box(0.42, 0.30, 0.27, 0.03), 0.02).cut(half((0, 1, 0), 0.0), 0.01), 1, 0.13).rot(-38, 0, 0).at(0, 0.02, -0.06)
    P = [Part(c, 0.35, w=1.6), Part(k, 0.35, w=1.6)]
    b = union(*[box(0.045, 0.205, 0.285, 0.02).at(x, -0.20, 0) for x in (-0.38, 0.38)], box(0.435, 0.035, 0.285, 0.02).at(0, -0.035, 0))
    P += [Part(b.col(OR), 0.95, w=1, h=0.011), Part(union(*[torus(0.275, 0.034).rot(0, 0, 90).cut(half((0, 1, 0), 0.0), 0.01).rot(-38, 0, 0).at(x, 0.02, -0.06) for x in (-0.38, 0.38)]).col(OR), 0.95, w=1, h=0.011)]
    P += [Part(ball(0.37, 0.12, 0.23, OR_CLAIR).at(0, 0.0, 0.0), 0.95, w=1)]
    for i, (x, z, r) in enumerate(((-0.22, 0.10, 20), (0.05, 0.16, -35), (0.24, 0.05, 50), (-0.05, -0.02, 10))): P += tourne(piece(0.30), 62, r, 0, 1, x, 0.12 + 0.03 * (i == 3), z)
    P += [Part(box(0.075, 0.085, 0.03, 0.02, OR_CLAIR).at(0, -0.09, 0.285).cut(caps((0, -0.08, 0.32), (0, -0.115, 0.32), 0.018), 0.005, 0x3A1C22), 0.95, w=0.7, h=0.009)]
    return P


def meteore():
    P = medaille(0x7A1E2E, 0xFF9A3A)
    fl = tube([(-0.12, -0.10, 0.22), (0.10, 0.12, 0.20), (0.28, 0.32, 0.12), (0.40, 0.44, 0.06)], [0.225, 0.20, 0.115, 0.012]).u(tube([(-0.24, 0.02, 0.2), (-0.06, 0.24, 0.16), (0.06, 0.40, 0.10)], [0.12, 0.09, 0.010]), 0.05).u(tube([(0.04, -0.22, 0.2), (0.26, -0.04, 0.16), (0.42, 0.10, 0.08)], [0.12, 0.09, 0.010]), 0.05)
    fl = S(fl.f, lambda Q: mix(lin(0xFFE98A)[None], lin(0xFF7A1E)[None], smooth(-0.10, 0.50, Q[:, 0] + Q[:, 1])))
    P += [Part(fl, 0.4, emis=0.9, w=2, h=0.011, ao=0), Part(rocher(0.20, 0.19, 0.19, 5, 0x4A2A34, 0x9C6A62).at(-0.13, -0.11, 0.30), 0.35, w=2, h=0.011)]
    return P


def renforts():
    P = medaille(0x7A4A20, 0xE9C27C)
    P += tourne(epees(0.74), y=0.02, z=0.22)
    P += tourne([Part(q.vol.rot(0, -90, 0), q.gloss, w=q.w, h=0.010) for q in armes.bouclier(RUBIS, True, 0.98)], y=0.02, z=0.42)
    return P


VUES = {  # nom : (morceaux, tangage, lacet, roulis)
    'heart': (coeur, 8, -20, 0), 'coin': (piece, 6, -30, 0), 'horn': (epees, 6, -14, 0),
    'skull': (lambda: medaille(RUBIS_FONCE, 0xF0523E) + tourne(crane(0.98), 6, 0, 0, 1, 0, 0.02, 0.10), 4, -10, 0),
    'crane': (crane, 8, -22, 0),
    'star': (lambda: etoile(0xE8930F, 0xFFC02E, 0xFFF3B0), 8, -18, 0), 'starEmpty': (lambda: etoile(0x6B5235, 0x9A7B52, 0xC9AB7C, 0.35), 8, -18, 0),
    'trophy': (coupe, 12, -20, 0), 'lock': (cadenas, 8, -22, 0), 'gift': (cadeau, 20, -32, 0), 'up': (lambda: fleche(0x1E7A3C, EMERAUDE, EMERAUDE_CLAIR), 6, -18, 0),
    'sell': (bourse, 14, -16, 0), 'flag': (drapeau, 4, -14, 0), 'target': (cible, 6, -26, 0),
    'livre': (livre, 10, -28, -8), 'atelier': (atelier, 16, -24, 0), 'engrenage': (engrenage, 8, -22, 0), 'cor': (cor, 6, -14, 0), 'coop': (coop, 6, 0, 0),
    'carte': (carte, 14, -16, -6), 'sablier': (sablier, 12, -18, 8), 'lune': (lune, 4, -14, 0), 'pluie': (pluie, 4, -12, 0), 'coffre': (coffre, 22, -26, 0),
    'meteor': (meteore, 0, 0, 0), 'reinforce': (renforts, 0, 0, 0),
}


def matiere(ob, name='mat', metal=0.55):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    c = nt.nodes.new('ShaderNodeVertexColor'); c.layer_name = 'Color'
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = '_MAT'
    s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(a.outputs['Vector'], s.inputs[0])
    def plage(sortie, a0, a1, b0, b1):
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = a0; r.inputs[2].default_value = a1; r.inputs[3].default_value = b0; r.inputs[4].default_value = b1
        nt.links.new(sortie, r.inputs[0]); return r.outputs[0]
    nt.links.new(plage(s.outputs[0], 0.1, 1.0, 0.62, 0.20), b.inputs['Roughness'])
    nt.links.new(plage(s.outputs[0], 0.88, 0.97, 0.0, metal), b.inputs['Metallic'])
    nt.links.new(c.outputs[0], b.inputs['Base Color']); nt.links.new(c.outputs[0], b.inputs['Emission Color'])
    lum = nt.nodes.new('ShaderNodeMath'); lum.operation = 'ADD'  # l'or garde sa couleur même dans l'ombre
    nt.links.new(plage(s.outputs[1], 0.0, 1.0, 0.10, 0.9), lum.inputs[0]); nt.links.new(plage(s.outputs[0], 0.88, 0.97, 0.0, 0.16), lum.inputs[1])
    nt.links.new(lum.outputs[0], b.inputs['Emission Strength'])
    b.inputs['Coat Weight'].default_value = 0.35; b.inputs['Coat Roughness'].default_value = 0.12
    ob.data.materials.clear(); ob.data.materials.append(m)


def studio(px, py, ech, chemin, centre=(0, 0, 0), ech_s=48):
    """trois lumières, fond transparent, caméra de face"""
    import bpy
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = ech_s; sc.render.film_transparent = True
    try: sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: sc.cycles.use_denoising = False
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('FILS', 1))
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    # ciel en dégradé : clair au-dessus, violet dessous (c'est lui que l'or reflète)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1
    nt.links.new(sp.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0.28; e[0].color = (0.16, 0.10, 0.26, 1); e[1].position = 0.80; e[1].color = (1.0, 0.98, 0.95, 1)
    k = cr.color_ramp.elements.new(0.52); k.color = (0.50, 0.46, 0.58, 1)
    nt.links.new(cr.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.85
    for loc, en, col, t in (((-2.2, -3.2, 3.6), 210, (1, 0.95, 0.86), 1.6), ((3.2, 1.6, 1.8), 190, (0.72, 0.80, 1.0), 1.4), ((0.6, -4, -1.6), 26, (1, 0.72, 0.80), 2.0)):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); sc.collection.objects.link(l)
        l.data.energy = en * (ech / 1.15) ** 2; l.data.color = col; l.data.size = t * ech
        l.location = [c + x * ech / 1.15 for c, x in zip(centre, loc)]
        import mathutils
        l.rotation_euler = (mathutils.Vector(centre) - l.location).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ech * max(1, px / py)
    cam.location = (centre[0], centre[1] - 12, centre[2]); cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = px, py
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    tmp = chemin[:-5] + '.png'; sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    im = Image.open(tmp).convert('RGBA'); im.save(chemin, quality=88, method=6, alpha_quality=95); os.remove(tmp)


def icone(nom, sortie, px=176):
    import bpy
    t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    f, rx, ry, rz = VUES[nom]
    P = tourne(f(), 0, 0, 0)
    P = [Part(p.vol.rot(0, 0, rz).rot(0, ry, 0).rot(rx, 0, 0), p.gloss, p.emis, h=p.h, w=p.w, ao=p.ao) for p in P]
    m = figure_build(P)
    lo, hi = m['v'].min(0), m['v'].max(0); c = (lo + hi) / 2
    ob = to_object(m, nom); matiere(ob)
    studio(px, px, float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.03, os.path.join(sortie, nom + '.webp'), (float(c[0]), 0.0, float(c[1])))
    print(f'{nom:12s} {time.time() - t:5.1f}s', flush=True)


def figure_build(P, tris=26000):
    from art.lib import figure
    return figure.build(P, tris, lim=((-1.1, -1.1, -1.1), (1.1, 1.1, 1.1)), ground=False, grade=(1.0, 0.1), clamp0=False, portee=0.5)


def police():
    """la police des titres du jeu, en TTF pour Blender"""
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(ICI, '..', 'packages', 'client', 'src', 'fonts', 'dfend-titres.woff2')); f.flavor = None
    p = os.path.join('/tmp', f'dfend-titres-{os.getpid()}.ttf'); f.save(p); return p


def titre(sortie):
    """le titre du jeu : lettres d'or gonflées sur une planche de bois sombre, l'écu de Samuel pour trait d'union"""
    import bpy
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    from art.lib import figure
    ft = bpy.data.fonts.load(police())

    def mot(txt, taille, x, z, ep, bis, dec, prof, cols, rug, metal=0.0, coat=0.6, roul=0.0, arc=0.0):
        cu = bpy.data.curves.new(txt, 'FONT'); cu.body = txt; cu.font = ft; cu.size = taille; cu.align_x = 'CENTER'
        cu.extrude = ep; cu.bevel_depth = bis; cu.bevel_resolution = 6; cu.offset = dec; cu.resolution_u = 14; cu.space_character = 1.03
        o = bpy.data.objects.new(txt, cu); bpy.context.scene.collection.objects.link(o)
        o.location = (x, prof, z); o.rotation_euler = (math.pi / 2, 0, 0); o.rotation_euler[1] = roul
        m = bpy.data.materials.new(txt); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeMapRange'); cr = nt.nodes.new('ShaderNodeValToRGB')
        nt.links.new(g.outputs['Position'], s.inputs[0]); nt.links.new(s.outputs[2], r.inputs[0]); r.inputs[1].default_value = z; r.inputs[2].default_value = z + taille * 0.72
        nt.links.new(r.outputs[0], cr.inputs[0]); cr.color_ramp.elements[0].color = (*lin(cols[0]), 1); cr.color_ramp.elements[1].color = (*lin(cols[-1]), 1)
        if len(cols) == 3: cr.color_ramp.elements.new(0.5).color = (*lin(cols[1]), 1)
        nt.links.new(cr.outputs[0], b.inputs['Base Color']); nt.links.new(cr.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.10
        b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.1
        cu.materials.append(m); return o
    for txt, x, rl in (('D', -1.74, 0.05), ('FEND', 0.74, -0.012)):
        mot(txt, 1.50, x, 0.0, 0.10, 0.055, 0.0, 0.0, (0xE07C12, 0xFFC02E, 0xFFF0A0), 0.28, 0.35, roul=rl)
        o = mot(txt, 1.50, x, 0.0, 0.08, 0.150, 0.022, 0.24, (0x3E2110, 0x6E4120, 0xA36E3A), 0.5, roul=rl)
        # le biseau fait des pointes aux angles aigus du N : ramenées à la hauteur des autres lettres
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); y = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', y); y = y.reshape(-1, 3)
        h = np.percentile(y[:, 1], [2, 97]); y[:, 1] = np.clip(y[:, 1], h[0] - 0.02, h[1] + 0.02); me.vertices.foreach_set('co', y.ravel()); me.shade_smooth()
        n = bpy.data.objects.new(txt + '-fond', me); n.location = o.location; n.rotation_euler = o.rotation_euler; bpy.context.scene.collection.objects.link(n); o.hide_render = True
    # écu : trait d'union
    P = tourne([Part(q.vol.rot(0, -90, 0), q.gloss, w=q.w, h=0.010) for q in armes.bouclier(BLEU, True, 1.40)], 0, 0, 5, 1.0)
    m = figure.build(P, 30000, lim=((-1.3, -1.3, -0.8), (1.3, 1.3, 0.8)), ground=False, grade=(1.0, 0.1), clamp0=False, portee=0.5)
    ob = to_object(m, 'ecu'); matiere(ob); ob.location = (-1.045, -0.24, 0.55)
    # ruban du sous-titre
    rub = slab([(-1.36, 0.17), (1.36, 0.17), (1.36, -0.17), (-1.36, -0.17)], 0.05, 0.035, e=0.03)
    pli = slab([(-0.30, 0.17), (0.22, 0.17), (0.22, -0.17), (-0.30, -0.17), (-0.17, 0.0)], 0.04, 0.03, e=0.02)
    arc = lambda Q: Q + np.column_stack([0 * Q[:, 0], 0.055 * Q[:, 0] ** 2, 0 * Q[:, 0]]).astype(F)
    v = rub.warp(arc, 0.9)
    R = [Part(v.grad(RUBIS_FONCE, 0xEE4A48, -0.35, 0.18), 0.55, w=2, h=0.012)]
    q = pli.at(-1.36, -0.12, 0).u(S(lambda Q, f=pli.f: f((Q - np.array([1.36, -0.12, 0], F)) * np.array([-1, 1, 1], F)), pli.c)).warp(arc, 0.9)
    R += [Part(S(lambda Q, f=q.f: f(Q + np.array([0, 0, 0.10], F)), q.c).grad(0x5A0E26, 0xA82236, -0.5, 0.1), 0.5, w=1.4, h=0.012)]
    m = figure.build(R, 16000, lim=((-1.8, -0.9, -0.4), (1.8, 0.5, 0.4)), ground=False, grade=(1.0, 0.1), clamp0=False, portee=0.5)
    ob = to_object(m, 'ruban'); matiere(ob); ob.location = (0.06, -0.16, -0.27)
    s = mot('La Quête de Samuel', 0.265, 0.06, -0.365, 0.02, 0.006, 0.0, -0.24, (0xFFE9B0, 0xFFFFFF), 0.4, coat=0.2)
    # le texte suit la courbe du ruban
    cb = bpy.data.curves.new('arc', 'CURVE'); cb.dimensions = '3D'; sp = cb.splines.new('POLY'); xs = np.linspace(-1.36, 1.36, 40); sp.points.add(39)
    for p, x in zip(sp.points, xs): p.co = (x, -0.055 * x * x, 0, 1)
    c2 = bpy.data.objects.new('arc', cb); bpy.context.scene.collection.objects.link(c2); c2.location = (0.06, -0.24, -0.355); c2.rotation_euler = (math.pi / 2, 0, 0); c2.hide_render = True
    s.location = (0, 0, 0); s.rotation_euler = (0, 0, 0); s.data.align_x = 'CENTER'; s.data.follow_curve = c2; s.parent = c2; s.location = (0, 0, 0)
    studio(1160, 540, 2.21, os.path.join(sortie, 'titre.webp'), (0.03, 0, 0.27), 36)
    print(f'titre        {time.time() - t0:5.1f}s', flush=True)


def main():
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    sortie, j = opt('--sortie', SORTIE), int(opt('-j', 4)); os.makedirs(sortie, exist_ok=True)
    noms = [x for x in a if not x.startswith('-') and x not in (opt('--sortie'), opt('-j'))] or [*VUES, 'titre']
    if '--un' in a: return titre(sortie) if noms[0] == 'titre' else icone(noms[0], sortie)
    procs, rate = [], []
    while noms or procs:
        while noms and len(procs) < j:
            n = noms.pop(0); procs.append((n, subprocess.Popen([sys.executable, os.path.abspath(__file__), n, '--un', '--sortie', sortie], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        for n, p in list(procs):
            if p.poll() is None: continue
            s = p.stdout.read(); print('\n'.join(l for l in s.splitlines() if l.startswith(n)) or s[-1500:], flush=True)
            if p.returncode: rate.append(n)
            procs.remove((n, p))
        time.sleep(0.05)
    if rate: sys.exit('échec : ' + ', '.join(rate))


if __name__ == '__main__': main()
