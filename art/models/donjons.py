"""Tours de combat, niveaux 2 et 3 et spécialités. Les habitants sont posés par `hab` (voir tours.py)."""
from .tours import *
from .tours import _porte, _fenetre, _banniere, _socle, _mat, _palissade, _plateau, _maison, _bombarde
from .armes import bouclier

IVOIRE = (0xC9C2B4, 0x9A9184, 0xEFE8D6)
LILAS = (0x8E86B8, 0x635A92, 0xB9B2DC)
ROSE = (0xC7A6C4, 0x94709A, 0xEAD2E4)
GLACE = (0x8FB8DC, 0x5E88B8, 0xD6EDFA)
BRAISE = (0x7E5A5E, 0x553842, 0xA98078)
ARDOISE = (0x7C8AA6, 0x545F7E, 0xAEBCD2)


def _corniche(R, y, c=PIERRE_CLAIRE, e=0.14): return Part(lathe([(0.0, y - e), (R - 0.05, y - e), (R, y - e * 0.45), (R - 0.05, y), (0.0, y)], 0.03, c), 0.2, w=0.9)


def _or(R, y, r=0.036): return Part(torus(R, r, OR).at(0, y, 0), 0.9, w=0.7, h=0.012)


def _torches(R, y, angles, r=0.055):
    P = []
    for a in angles:
        x, z = R * np.sin(np.radians(a)), R * np.cos(np.radians(a))
        P += [Part(caps((x * 0.84, y - 0.13, z * 0.84), (x, y, z), 0.032, 0.044, BOIS_FONCE), 0.3, w=0.3), flamme(x, y + 0.03, z, r)]
    return P


def _guerite(x, z, y0, h, r=0.30, toit_h=0.86, c0=VERT_TOIT, c1=VERT_TOIT_CLAIR, tons=TONS, face=True):
    """petite tour au toit pointu"""
    P = [Part(tour_ronde([(0.0, y0), (r, y0), (r * 0.94, y0 + h), (0.0, y0 + h + 0.02)], 6, 0.20, 0.022, tons).at(x, 0, z), 0.18, w=1.0, h=0.015)]
    P += [Part(toit(r * 1.55, y0 + h - 0.03, toit_h, 9, 4, c0, c1).at(x, 0, z), 0.35, w=1.9, h=0.011), Part(ball(0.050, c=OR).at(x, y0 + h + toit_h + 0.01, z), 0.95, w=0.35)]
    if face: P += [Part(caps((x, y0 + h * 0.45, z + r * 0.94), (x, y0 + h * 0.62, z + r * 0.94), 0.062).grad(0xFFA02E, FENETRE, y0 + h * 0.3, y0 + h * 0.8), 0.5, emis=0.85, w=0.3, ao=0)]
    return P


def _echauguette(a, R, y, c0, c1, tons=TONS, k=1.0):
    """tourelle accrochée au mur, en encorbellement"""
    x, z = R * np.sin(np.radians(a)), R * np.cos(np.radians(a))
    f = lambda v: v.scale(k).at(x, y, z)
    P = [Part(f(tour_ronde([(0.0, -0.34), (0.03, -0.32), (0.17, -0.06), (0.185, 0.0), (0.175, 0.36), (0.0, 0.37)], 5, 0.17, 0.018, tons)), 0.18, w=0.8, h=0.014)]
    P += [Part(f(toit(0.27, 0.33, 0.48, 7, 3, c0, c1)), 0.35, w=1.2, h=0.011), Part(f(ball(0.034, c=OR).at(0, 0.82, 0)), 0.95, w=0.3, h=0.009)]
    return P


def _gemme(h, r, c0, c1):
    """cristal à pans adoucis, debout, base à y = 0"""
    b = ball(r * 1.25, h * 0.52, r * 1.25).at(0, h * 0.5, 0)
    f = lambda Q: np.maximum(b.f(Q), np.maximum((np.abs(Q[:, 0]) + np.abs(Q[:, 2])) * 0.72 + np.abs(Q[:, 1] - h * 0.42) * (0.72 * r / (h * 0.58)) - r * 0.80, (np.abs(Q[:, 0] + Q[:, 2]) + np.abs(Q[:, 0] - Q[:, 2])) * 0.56 + np.abs(Q[:, 1] - h * 0.42) * (0.60 * r / (h * 0.58)) - r * 0.80)) * 0.8
    a, c = lin(c0), lin(c1)
    return S(f, lambda Q: mix(a[None], c[None], smooth(0, h, Q[:, 1])))


def _ecu(a, R, y, c=BLEU, k=0.62):
    P = []
    for q in bouclier(c, True, k): P += [Part(q.vol.rot(0, -90, 0).at(0, y, R).rot(0, a, 0), q.gloss, w=0.6, h=0.010)]
    return P


def archers4():
    """tireurs d'élite : très haute tour claire, deux tourelles accrochées, guetteur à la longue-vue"""
    P = [Part(tour_ronde([(0.0, 0.0), (0.90, 0.0), (0.78, 0.40), (0.62, 1.10), (0.62, 2.05), (0.78, 2.28), (0.0, 2.32)], 9, 0.27, 0.034, IVOIRE), 0.18, w=2.4, h=0.018)]
    P += _porte(0.80, 0.58, 0.22) + _fenetre(0.63, 1.22, 58, 1.1) + _fenetre(0.63, 1.22, -58, 1.1) + _fenetre(0.62, 1.80, 150) + _fenetre(0.62, 1.80, -150) + _socle(0.91)
    P += [_corniche(0.90, 2.42, IVOIRE[2]), Part(creneaux(0.83, 2.38, 9, 0.32, 0.30, 0.16, IVOIRE), 0.2, w=1.4, h=0.017), _or(0.665, 1.96), _or(0.745, 0.60, 0.032)]
    P += _echauguette(90, 0.68, 1.55, VERT_TOIT, VERT_TOIT_CLAIR, IVOIRE) + _echauguette(-90, 0.68, 1.55, VERT_TOIT, VERT_TOIT_CLAIR, IVOIRE)
    P += _guerite(0.0, -0.47, 2.40, 0.62, 0.27, 0.86, tons=IVOIRE) + _banniere(0.95, 2.34, 0.21, 1.02)
    return dict(parts=P, tris=13000, build=LIM, meta=dict(muzzleY=3.0, crew=[hab('elite', 0.20, 2.42, 0.34, 1.24), hab('guetteur', -0.42, 2.42, 0.08, 1.0, -20, 'ocre')]))


def archers5():
    """arbalétriers : fort trapu, mantelets d'acier, pointes sous la galerie"""
    P = [Part(tour_ronde([(0.0, 0.0), (1.04, 0.0), (0.96, 0.30), (0.88, 0.90), (0.88, 1.28), (0.98, 1.44), (0.0, 1.48)], 11, 0.25, 0.036), 0.18, w=2.4, h=0.018)]
    P += _porte(0.955, 0.56, 0.23) + _fenetre(0.90, 0.92, 48) + _fenetre(0.90, 0.92, -48) + _socle(1.04) + [_corniche(1.07, 1.60)]
    P += [Part(creneaux(0.99, 1.56, 9, 0.44, 0.36, 0.17), 0.2, w=1.6, h=0.017), _or(0.905, 1.24)]
    # plaques d'acier cloutées sur les merlons, pointes de fer sous la corniche
    pl = box(0.150, 0.110, 0.018, 0.035).at(0, 1.755, 1.090).ring(9)
    P += [Part(pl.grad(ACIER_FONCE, ACIER_CLAIR, 1.62, 1.90), 0.9, w=1.0, h=0.013), Part(ball(0.022, c=OR).at(0.10, 1.755, 1.110).mir().ring(9), 0.95, w=0.6, h=0.009)]
    P += [Part(cone((0, 1.44, 1.00), (0, 1.36, 1.20), 0.050, 0.008).ring(9, np.pi / 9).grad(ACIER_CLAIR, ACIER_FONCE, 1.34, 1.46), 0.9, w=0.8, h=0.011)]
    P += _ecu(-34, 0.945, 0.60, ROUGE, 0.60) + _ecu(34, 0.945, 0.60, ROUGE, 0.60) + _mat(0, 1.60, -0.42, 1.35, 0.52)
    # caisse de carreaux
    P += [Part(planches(box(0.17, 0.10, 0.11, 0.02).at(-0.34, 1.70, -0.46), 0, 0.08), 0.2, w=0.4), Part(union(*[caps((-0.45 + i * 0.055, 1.74, -0.46 + (i % 2) * 0.05), (-0.46 + i * 0.06, 1.93, -0.47 + (i % 2) * 0.07), 0.014, 0.020) for i in range(5)]).col(BLEU_CLAIR), 0.15, w=0.4, h=0.009)]
    return dict(parts=P, tris=12500, build=LIM, meta=dict(muzzleY=2.15, crew=[hab('arbaletrier', -0.52, 1.60, 0.18, 1.06, -16), hab('arbaletrier', 0, 1.60, 0.50, 1.06), hab('arbaletrier', 0.52, 1.60, 0.18, 1.06, 16)]))


def _ratelier(x, z, ry=0):
    """râtelier : trois lances et une hache"""
    f = lambda v: v.rot(0, ry, 0).at(x, 0, z)
    P = [Part(f(caps((-0.26, 0, 0), (-0.26, 0.42, 0), 0.026).u(caps((0.26, 0, 0), (0.26, 0.42, 0), 0.026)).u(caps((-0.30, 0.36, 0), (0.30, 0.36, 0), 0.022)).col(BOIS_FONCE)), 0.25, w=0.4, h=0.011)]
    P += [Part(f(union(*[caps((a, 0.02, 0.07), (a, 0.78, -0.02), 0.014) for a in (-0.16, 0.0, 0.16)]).col(BOIS_CLAIR)), 0.2, w=0.4, h=0.009), Part(f(union(*[ball(0.034, 0.085, 0.014).at(a, 0.84, -0.03) for a in (-0.16, 0.0, 0.16)]).col(ACIER_CLAIR)), 0.95, w=0.4, h=0.009)]
    return P


def caserne2():
    P = _maison() + _guerite(-0.86, -0.36, 0.0, 1.62, 0.36, 0.86, BLEU_NUIT, BLEU_CLAIR) + _socle(1.02) + _mat(0.80, 1.60, 0, 0.62, 0.44) + _ratelier(-0.92, 0.66, 50)
    return dict(parts=P, tris=14000, build=LIM, meta=dict(muzzleY=1.7, crew=[hab('recrue', 0.50, 0, 1.10, 1.0, 74)]))


def caserne3():
    P = _maison() + _guerite(-0.88, -0.36, 0.0, 1.92, 0.36, 0.92, BLEU_NUIT, BLEU_CLAIR) + _guerite(0.88, -0.36, 0.0, 1.92, 0.36, 0.92, BLEU_NUIT, BLEU_CLAIR) + _socle(1.06)
    for s in (-1, 1): P += [Part(torus(0.375, 0.030, OR).at(0.88 * s, 1.70, -0.36), 0.9, w=0.5, h=0.012)]
    P += _torches(0.88, 0.80, (24, -24), 0.050)
    return dict(parts=P, tris=15500, build=LIM, meta=dict(muzzleY=1.9, crew=[hab('recrue', 0.50, 0, 1.12, 1.0, 74), hab('garde', -0.52, 0, 0.98, 1.0, -12)]))


def gardes():
    """gardes royaux : châtelet à deux tours, herse dorée et couronne"""
    P = [Part(mur(0.62, 0.72, 0.46, 0.34, 0.22, 0.028, IVOIRE), 0.18, w=1.4, h=0.017), Part(box(0.66, 0.06, 0.50, 0.03, IVOIRE[2]).at(0, 1.47, 0), 0.2, w=0.6)]
    P += [Part(merlons(0.42, 1.50, 3, 0.20, 0.22, 0.15, IVOIRE).at(0, 0, 0.40), 0.2, w=0.8, h=0.015)]
    for s in (-1, 1):
        t = lambda v: v.at(0.74 * s, 0, 0.12)
        P += [Part(t(tour_ronde([(0.0, 0.0), (0.44, 0.0), (0.38, 0.30), (0.36, 1.55), (0.44, 1.72), (0.0, 1.76)], 7, 0.235, 0.028, IVOIRE)), 0.18, w=1.6, h=0.016)]
        P += [Part(t(creneaux(0.40, 1.72, 6, 0.20, 0.22, 0.13, IVOIRE)), 0.2, w=0.9, h=0.015), Part(t(torus(0.385, 0.030, OR).at(0, 1.50, 0)), 0.9, w=0.5, h=0.012)]
        P += [Part(t(toit(0.40, 1.88, 0.86, 8, 4, BLEU_NUIT, BLEU_CLAIR)), 0.35, w=1.7, h=0.011), Part(t(ball(0.050, c=OR).at(0, 2.75, 0)), 0.95, w=0.35)]
        for q in _banniere(0.385, 1.36, 0.14, 0.56): P += [Part(t(q.vol), q.gloss, part=q.part, w=q.w * 0.8, h=q.h)]
    P += _porte(0.47, 0.82, 0.27, bat=True) + _socle(1.05)
    # couronne au-dessus de la porte
    co = torus(0.130, 0.030).u(union(*[caps((0.130 * np.sin(a), 0.0, 0.130 * np.cos(a)), (0.150 * np.sin(a), 0.150, 0.150 * np.cos(a)), 0.030, 0.012).u(ball(0.026).at(0.152 * np.sin(a), 0.165, 0.152 * np.cos(a)), 0.01) for a in np.arange(5) * TAU / 5]), 0.02)
    P += [Part(co.scale(1.15).at(0, 1.12, 0.50).grad(OR, OR_CLAIR, 1.05, 1.32), 0.95, w=0.9, h=0.011)]
    P += _mat(0, 1.50, -0.25, 1.35, 0.50)
    return dict(parts=P, tris=15000, build=LIM, meta=dict(muzzleY=2.0, crew=[hab('garde', -0.40, 0, 0.96, 1.08, -8), hab('garde', 0.40, 0, 0.96, 1.08, 8)]))


def rodeurs():
    """rôdeurs : cabane dans un grand arbre, cible de paille"""
    tr = tube([(-0.30, -0.02, -0.38), (-0.26, 0.60, -0.40), (-0.34, 1.20, -0.34), (-0.24, 1.90, -0.40)], [0.27, 0.19, 0.17, 0.12]).u(union(*[caps((-0.30, 0.10, -0.38), (-0.30 + 0.48 * np.sin(a), 0.0, -0.38 + 0.48 * np.cos(a)), 0.11, 0.03) for a in (0.4, 1.7, 2.9, 4.2, 5.4)]), 0.08).u(tube([(-0.30, 1.30, -0.36), (0.05, 1.68, -0.40), (0.40, 1.95, -0.45)], [0.11, 0.08, 0.06]), 0.06)
    P = [Part(S(lambda Q: tr.f(Q) + 0.012 * np.sin(np.arctan2(Q[:, 0] + 0.30, Q[:, 2] + 0.38) * 9 + Q[:, 1] * 4)).grad(BOIS_FONCE, 0xA8764A, 0.0, 1.8), 0.12, w=1.4, h=0.016)]
    fe = union(*[ball(r, r * 0.82, r).at(x, y, z) for x, y, z, r in ((-0.34, 2.36, -0.44, 0.56), (0.34, 2.28, -0.50, 0.44), (-0.82, 2.06, -0.40, 0.36), (0.02, 2.72, -0.50, 0.44), (-0.10, 2.10, -0.86, 0.42))], k=0.10)
    P += [Part(S(lambda Q: fe.f(Q) - 0.035 * noise(Q, 7, 2)).grad(FEUILLE_FONCEE, FEUILLE_CLAIRE, 1.75, 3.05), 0.12, w=2.2, h=0.022)]
    # plate-forme de guet et échelle
    P += [Part(planches(cyl(0.52, 0.045, 0.02).at(-0.24, 1.32, 0.02), 0, 0.13), 0.2, w=0.8, h=0.014), Part(torus(0.52, 0.030, CUIR).at(-0.24, 1.33, 0.02), 0.2, w=0.6, h=0.012)]
    P += [Part(union(caps((-0.14, 0, 0.72), (-0.14, 1.42, 0.52), 0.024), caps((0.12, 0, 0.72), (0.12, 1.42, 0.52), 0.024), *[caps((-0.14, y, 0.72 - y * 0.141), (0.12, y, 0.72 - y * 0.141), 0.018) for y in np.arange(0.18, 1.3, 0.22)]).col(BOIS_CLAIR), 0.2, w=0.8, h=0.011)]
    # cabane de rondins au toit de feuilles
    cab = union(*[caps((0.22, 0.09 + i * 0.13, 0.02), (1.06, 0.09 + i * 0.13, 0.02), 0.072) for i in range(5)], *[caps((0.22, 0.09 + i * 0.13, 0.02), (0.22, 0.09 + i * 0.13, -0.66), 0.072) for i in range(5)], *[caps((1.06, 0.09 + i * 0.13, 0.02), (1.06, 0.09 + i * 0.13, -0.66), 0.072) for i in range(5)], box(0.40, 0.33, 0.32, 0.03).at(0.64, 0.33, -0.33), k=0.01)
    P += [Part(cab.paint(lambda Q, c: mix(lin(BOIS)[None], lin(BOIS_CLAIR)[None], smooth(-1, 1, np.sin(Q[:, 1] * 48)))), 0.2, w=1.4, h=0.014), Part(toit_long(0.56, 0.52, 0.66, 0.52, 6, 3, SAPIN_FONCE, FEUILLE).at(0.64, 0, -0.32), 0.2, w=1.8, h=0.013)]
    P += _porte(0.10, 0.50, 0.17, x=0.64, bat=True)
    # cible
    ci = cyl(0.23, 0.045, 0.015).rot(76, 0, 0).at(0.98, 0.42, 0.78)
    P += [Part(ci.paint(lambda Q, c: np.where(((np.hypot(Q[:, 0] - 0.98, Q[:, 1] - 0.42) * 14).astype(int) % 2 == 0)[:, None], lin(ROUGE)[None], lin(CREME)[None])), 0.15, w=0.7, h=0.011), Part(union(caps((0.84, 0, 0.70), (0.93, 0.62, 0.72), 0.022), caps((1.12, 0, 0.70), (1.03, 0.62, 0.72), 0.022)).col(BOIS_FONCE), 0.2, w=0.3, h=0.010), Part(caps((0.99, 0.43, 0.79), (0.96, 0.47, 1.00), 0.012, c=BOIS_CLAIR).u(ball(0.026, c=ROUGE).at(0.955, 0.475, 1.02)), 0.2, w=0.3, h=0.008)]
    P += _socle(1.02) + _mat(-0.62, 1.34, 0.10, 0.85, 0.36)
    return dict(parts=P, tris=14500, build=LIM, meta=dict(muzzleY=1.9, crew=[hab('archer', -0.24, 1.36, 0.06, 1.05, -6), hab('archer', 0.42, 0, 0.92, 1.05, 40, 'sable')]))


def _runes(R, y, c=0x8FF4FF): return Part(torus(R, 0.018).u(torus(R * 0.64, 0.014)).u(ball(0.050, 0.02, 0.050).at(0, 0, R * 0.82).ring(6), 0.01).at(0, y, 0).col(c), 0.6, emis=0.9, w=1.0, h=0.009, ao=0)


def _griffes(n, R, y, h, c0, c1, r=0.080, ph=None):
    ph = np.pi / n if ph is None else ph
    g = S(tube([(0, y - 0.12, R), (0, y + h * 0.28, R + 0.20), (0, y + h * 0.68, R + 0.20), (0, y + h, R + 0.03)], [r, r * 0.95, r * 0.70, 0.016]).f).ring(n, ph)
    return Part(g.grad(c0, c1, y, y + h), 0.25, w=1.3, h=0.013)


def _orbite(R, y, n, r, c0, c1, k=0.20):
    """cristaux qui tournent lentement autour de la tour"""
    return Part(union(*[_gemme(r * 3.4, r, c0, c1).at(R * np.sin(a), y + (i % 2) * k, R * np.cos(a)) for i, a in enumerate(np.arange(n) * TAU / n)]), 1.0, emis=0.7, part=TOURNE, pivot=(0, 0, 0), w=0.9, h=0.011, ao=0)


def mages2():
    P = [Part(tour_ronde([(0.0, 0.0), (0.84, 0.0), (0.70, 0.34), (0.54, 1.00), (0.52, 1.50), (0.74, 1.82), (0.0, 1.86)], 8, 0.25, 0.032, LILAS), 0.2, w=2.4, h=0.017)]
    P += _porte(0.735, 0.50, 0.20) + _fenetre(0.545, 1.10, 70) + _fenetre(0.545, 1.10, -70) + _fenetre(0.53, 1.42, 180) + _socle(0.84)
    P += [Part(lathe([(0.0, 1.80), (0.80, 1.80), (0.86, 1.865), (0.80, 1.94), (0.0, 1.94)], 0.03, 0x6A5FA6), 0.25, w=1.0), _or(0.845, 1.87), _or(0.60, 0.86, 0.030), _runes(0.62, 1.942)]
    P += [_griffes(5, 0.70, 1.90, 0.78, LILAS[1], LILAS[2]), Part(ball(0.040, c=0x7CF0FF).at(0, 2.18, 0.985).ring(5, np.pi / 5), 1.0, emis=0.9, w=0.6, h=0.009, ao=0)]
    P += [_orbite(0.98, 1.22, 4, 0.062, 0x9B4DFF, 0xE2B8FF)] + _banniere(0.88, 1.80, 0.17, 0.62)
    return dict(parts=P, tris=11500, build=LIM, meta=dict(muzzleY=2.6, crew=[hab('mage', -0.33, 1.94, 0.10, 1.08, -10), hab('mage', 0.35, 1.94, 0.10, 1.08, 10)]))


def mages3():
    P = [Part(tour_ronde([(0.0, 0.0), (0.92, 0.0), (0.78, 0.36), (0.60, 1.10), (0.58, 1.85), (0.84, 2.20), (0.0, 2.24)], 9, 0.26, 0.034, LILAS), 0.2, w=2.6, h=0.018)]
    P += _porte(0.81, 0.56, 0.22) + _fenetre(0.61, 1.16, 62, 1.1) + _fenetre(0.61, 1.16, -62, 1.1) + _fenetre(0.59, 1.66, 24) + _fenetre(0.59, 1.66, -24) + _socle(0.92)
    P += [Part(lathe([(0.0, 2.18), (0.92, 2.18), (0.98, 2.25), (0.92, 2.33), (0.0, 2.33)], 0.03, 0x6A5FA6), 0.25, w=1.0), _or(0.965, 2.255, 0.042), _or(0.68, 0.92), _or(0.60, 1.92), _runes(0.72, 2.332)]
    P += [_griffes(6, 0.82, 2.30, 0.86, 0xB98A2C, 0xFFE27A, 0.070), Part(ball(0.042, c=0xFF8AF0).at(0, 2.60, 1.105).ring(6, np.pi / 6), 1.0, emis=0.9, w=0.6, h=0.009, ao=0)]
    P += _echauguette(104, 0.66, 1.42, 0x4A2A9A, 0x9A6BFF, LILAS, 1.05) + _echauguette(-104, 0.66, 1.42, 0x4A2A9A, 0x9A6BFF, LILAS, 1.05)
    P += [_orbite(1.18, 1.30, 5, 0.066, 0x3FA8F0, 0xD8FBFF)]
    # lutrin et grand livre, à l'arrière
    P += [Part(caps((0, 2.33, -0.52), (0, 2.72, -0.50), 0.050, 0.036, OR), 0.8, w=0.4), Part(slab([(-0.24, 0.02), (0, -0.02), (0.24, 0.02), (0.24, 0.05), (0, 0.02), (-0.24, 0.05)], 0.16, 0.012).rot(28, 0, 0).at(0, 2.76, -0.50).col(CREME), 0.15, w=0.5, h=0.011), Part(slab([(-0.27, 0.0), (0, -0.05), (0.27, 0.0), (0.27, 0.02), (0, -0.02), (-0.27, 0.02)], 0.18, 0.010).rot(28, 0, 0).at(0, 2.75, -0.50).col(ROUGE_FONCE), 0.2, w=0.4, h=0.011)]
    P += _banniere(1.0, 2.20, 0.20, 0.82)
    return dict(parts=P, tris=13500, build=LIM, meta=dict(muzzleY=3.0, crew=[hab('mage', -0.46, 2.33, 0.08, 1.06, -14), hab('mage', 0, 2.33, 0.44, 1.10), hab('mage', 0.46, 2.33, 0.08, 1.06, 14)]))


def arcanistes():
    """arcaniste : pierre rose, pétales de cristal, sphère armillaire d'or"""
    P = [Part(tour_ronde([(0.0, 0.0), (0.88, 0.0), (0.74, 0.34), (0.50, 1.05), (0.46, 1.45), (0.70, 1.98), (0.0, 2.02)], 8, 0.25, 0.030, ROSE), 0.2, w=2.4, h=0.017)]
    P += _porte(0.77, 0.52, 0.20) + _fenetre(0.52, 1.10, 66) + _fenetre(0.52, 1.10, -66) + _socle(0.88)
    P += [Part(lathe([(0.0, 1.94), (0.80, 1.94), (0.88, 2.02), (0.80, 2.10), (0.0, 2.10)], 0.03, 0xF0DDEA), 0.3, w=1.0), _or(0.865, 2.025, 0.045), _or(0.50, 1.50), _or(0.62, 0.74), _runes(0.58, 2.102, 0xFF9AEF)]
    pe = _gemme(0.62, 0.115, 0xC23BE8, 0xFFC8FF).rot(26, 0, 0).at(0, 1.98, 0.84)
    P += [Part(pe.ring(6, np.pi / 6), 1.0, emis=0.45, w=1.8, h=0.014, ao=0.2)]
    # anneaux d'or qui tournent autour de l'arcaniste
    P += [Part(torus(0.96, 0.026, OR).rot(0, 0, 24).at(0, 2.62, 0).u(ball(0.070, c=0xFF8AF0).at(0.875, 3.01, 0)).u(ball(0.055, c=OR_CLAIR).at(-0.875, 2.23, 0)), 0.95, part=TOURNE, pivot=(0, 0, 0), w=1.2, h=0.011, ao=0)]
    P += [_orbite(0.92, 1.10, 3, 0.070, 0xC23BE8, 0xFFC8FF)] + _banniere(0.90, 1.96, 0.17, 0.62)
    return dict(parts=P, tris=12000, build=LIM, meta=dict(muzzleY=2.9, crew=[hab('arcaniste', 0, 2.10, 0, 1.28)]))


def givres():
    """sorcier du givre : tour gelée, neige, stalactites, cristaux au pied"""
    P = [Part(tour_ronde([(0.0, 0.0), (0.88, 0.0), (0.74, 0.34), (0.56, 1.00), (0.54, 1.50), (0.74, 1.92), (0.0, 1.96)], 8, 0.25, 0.030, GLACE), 0.45, w=2.4, h=0.017)]
    P += _porte(0.77, 0.52, 0.20) + _fenetre(0.565, 1.10, 66) + _fenetre(0.565, 1.10, -66)
    ne = lathe([(0.0, 1.90), (0.84, 1.90), (0.90, 1.97), (0.84, 2.05), (0.0, 2.05)], 0.05)
    P += [Part(S(lambda Q: ne.f(Q) - 0.030 * noise(Q, 6, 4)).grad(0xC9E4F6, BLANC, 1.86, 2.04), 0.15, w=1.2, h=0.016)]
    st = union(*[cone((0.80 * np.sin(a), 1.92, 0.80 * np.cos(a)), (0.82 * np.sin(a), 1.92 - l, 0.82 * np.cos(a)), 0.052, 0.006) for a, l in zip(np.arange(16) * TAU / 16, (0.34, 0.20, 0.42, 0.24, 0.30, 0.46, 0.22, 0.36, 0.26, 0.40, 0.20, 0.32, 0.44, 0.24, 0.38, 0.22))])
    P += [Part(st.grad(0xEFFBFF, 0x8FD4F6, 1.45, 1.92), 0.95, emis=0.15, w=1.3, h=0.012, ao=0.3)]
    P += [Part(union(*[_gemme(h, r, 0x3FA8F0, 0xEFFFFF).rot(t, 0, 0).at(0, 1.98, 0.80).rot(0, a, 0) for a, h, r, t in ((36, 0.62, 0.10, 16), (108, 0.78, 0.12, 10), (180, 0.92, 0.13, 6), (252, 0.78, 0.12, 10), (324, 0.62, 0.10, 16))]), 1.0, emis=0.35, w=1.8, h=0.014, ao=0.2)]
    # cristaux et congères au pied
    P += [Part(union(*[_gemme(h, r, 0x2F8EDC, 0xD6F6FF).rot(t, 0, 0).at(0, -0.02, 0.86).rot(0, a, 0) for a, h, r, t in ((48, 0.50, 0.10, 24), (64, 0.32, 0.07, 34), (150, 0.56, 0.11, 22), (170, 0.34, 0.08, 34), (238, 0.48, 0.10, 24), (300, 0.40, 0.09, 28))]), 1.0, emis=0.25, w=1.4, h=0.014, ao=0.4)]
    P += [Part(union(*[ball(a, a * 0.36, a * 0.7).at(0.90 * np.sin(t), 0.0, 0.90 * np.cos(t)) for t, a in ((0.55, 0.20), (1.9, 0.26), (3.4, 0.24), (4.6, 0.22), (5.7, 0.20))]).col(0xF2FAFF), 0.1, w=0.7, h=0.016)]
    P += [_or(0.60, 0.78, 0.028), _runes(0.56, 2.075, 0xBFF4FF), _orbite(0.90, 1.16, 4, 0.052, 0x6FC8F6, 0xFFFFFF)] + _banniere(0.92, 1.86, 0.17, 0.58)
    return dict(parts=P, tris=12500, build=LIM, meta=dict(muzzleY=2.8, crew=[hab('givre', 0, 2.05, 0.04, 1.24)]))


def bombarde2():
    P = [Part(tour_ronde([(0.0, 0.0), (1.04, 0.0), (0.96, 0.28), (0.88, 0.80), (0.98, 0.98), (0.0, 1.0)], 11, 0.25, 0.036), 0.18, w=2.3, h=0.018)]
    P += [_corniche(1.05, 1.10), Part(creneaux(0.98, 1.06, 8, 0.36, 0.24, 0.17, TONS).inter(half((0, 0, 1), 0.72), 0.03), 0.2, w=1.2, h=0.017), _or(0.905, 0.86)]
    P += _porte(0.955, 0.50, 0.21) + _socle(1.05) + _bombarde(1.08, 1.12) + _mat(-0.72, 1.10, -0.66, 1.05, 0.42)
    return dict(parts=P, tris=12500, build=LIM, meta=dict(muzzleY=1.95, crew=[hab('artilleur', 0.22, 1.13, -0.60, 1.0, -14, None, 1), hab('chargeur', -0.34, 1.13, -0.54, 1.0, 26, None, 1)]))


def bombarde3():
    """grand obusier : deux étages, engrenage, pièce cerclée d'or"""
    P = [Part(tour_ronde([(0.0, 0.0), (1.10, 0.0), (1.02, 0.30), (0.92, 0.90), (0.92, 1.18), (1.04, 1.38), (0.0, 1.40)], 12, 0.26, 0.038), 0.18, w=2.5, h=0.019)]
    P += [_corniche(1.12, 1.50), Part(creneaux(1.05, 1.46, 9, 0.38, 0.26, 0.18, TONS).inter(half((0, 0, 1), 0.78), 0.03), 0.2, w=1.3, h=0.018), _or(0.945, 1.22, 0.044), _or(1.00, 0.48, 0.036)]
    P += _porte(1.015, 0.52, 0.22) + _socle(1.10) + _torches(1.06, 0.98, (32, -32))
    # roue dentée qui oriente la pièce
    d = torus(0.21, 0.050).rot(90, 0, 0).u(union(*[box(0.040, 0.050, 0.045, 0.015).at(0.275 * np.cos(a), 0.275 * np.sin(a), 0) for a in np.arange(10) * TAU / 10]), 0.012).u(union(*[caps((0, 0, 0), (0.20 * np.cos(a), 0.20 * np.sin(a), 0), 0.026) for a in np.arange(5) * TAU / 5]), 0.01).u(ball(0.075, 0.075, 0.060), 0.01)
    P += [Part(d.at(0, 0.96, 1.00).grad(0xB07A2A, OR_CLAIR, 0.7, 1.3), 0.9, part=ROUE, pivot=(0, 0.96, 1.00), w=1.3, h=0.011)]
    P += _bombarde(1.48, 1.26, 0x4A2A3A, 0xA65A62, 4) + _mat(-0.78, 1.50, -0.72, 1.10, 0.46)
    return dict(parts=P, tris=14500, build=LIM, meta=dict(muzzleY=2.45, crew=[hab('artilleur', 0.24, 1.53, -0.66, 1.0, -14, None, 1), hab('chargeur', -0.36, 1.53, -0.60, 1.0, 26, None, 1)]))


def mortier():
    """mortier à flammes : une gueule de dragon qui crache des boulets de feu"""
    P = [Part(tour_ronde([(0.0, 0.0), (1.08, 0.0), (1.00, 0.28), (0.90, 0.86), (0.90, 1.10), (1.02, 1.30), (0.0, 1.32)], 11, 0.26, 0.038, BRAISE), 0.18, w=2.4, h=0.019)]
    P += _porte(0.995, 0.52, 0.22) + _socle(1.08) + [_corniche(1.09, 1.42, BRAISE[2])]
    P += [Part(cone((0, 1.36, 1.02), (0, 1.86, 1.10), 0.095, 0.012).ring(9, np.pi / 9).inter(half((0, 0, 1), 0.80), 0.02).grad(BRAISE[1], 0xD8B49A, 1.36, 1.84), 0.25, w=1.3, h=0.014)]
    # veines de lave
    for a in (40, -40, 90, -90, 150, -150): P += [Part(tube([(0, 0.34, 1.00), (0.05, 0.56, 0.955), (-0.03, 0.74, 0.920), (0.02, 0.96, 0.905)], [0.010, 0.030, 0.026, 0.008]).rot(0, a, 0).grad(0xFF5A1E, 0xFFD26A, 0.3, 1.0), 0.4, emis=0.95, w=0.35, h=0.012, ao=0)]
    y = 1.40
    P += [Part(planches(cyl(0.82, 0.05, 0.02), 0, 0.19, 0x6B3A2A, 0xA8603E).at(0, y + 0.02, 0), 0.2, part=TETE, w=0.9, h=0.015)]
    P += [Part(box(0.085, 0.22, 0.30, 0.05, ACIER_FONCE).at(0.35, y + 0.26, -0.04).mir().u(box(0.34, 0.06, 0.32, 0.03, 0x3A3444).at(0, y + 0.10, -0.04), 0.02), 0.7, part=TETE, w=1.0, h=0.014), Part(ball(0.075, c=OR).at(0.44, y + 0.40, -0.04).mir(), 0.95, part=TETE, w=0.4, h=0.011)]
    T = lambda v: v.rot(48, 0, 0).at(0, y + 0.42, -0.06)
    pot = lathe([(0.0, -0.34), (0.20, -0.30), (0.335, -0.10), (0.345, 0.10), (0.27, 0.34), (0.29, 0.46), (0.345, 0.56), (0.33, 0.62), (0.0, 0.62)], 0.03, soft=4).cut(cyl(0.215, 0.32, 0.02).at(0, 0.56, 0), 0.02, 0xFF6A1E)
    P += [Part(T(pot.paint(lambda Q, c: np.where((c.sum(1) > 2.9)[:, None], mix(lin(0x7A1F22)[None], lin(0xE2583A)[None], smooth(-0.3, 0.5, Q[:, 1])), c))), 0.75, part=CANON_D, w=1.9, h=0.014)]
    P += [Part(T(cyl(0.210, 0.02, 0.005).at(0, 0.30, 0).grad(0xFF8A1E, 0xFFE27A, 0, 0.4)), 0.2, emis=1.0, part=CANON_D, w=0.4, h=0.012, ao=0)]
    # dents, yeux et cornes du dragon ; crête dorée
    P += [Part(T(cone((0, 0.60, 0.29), (0, 0.76, 0.24), 0.050, 0.008, OS).ring(8)), 0.4, part=CANON_D, w=0.8, h=0.010), Part(T(tube([(0.16, 0.28, -0.26), (0.24, 0.16, -0.42), (0.27, -0.06, -0.50)], [0.070, 0.050, 0.010], OS).mir()), 0.35, part=CANON_D, w=0.7, h=0.011)]
    P += [Part(T(ball(0.050, 0.075, 0.075, 0xFFD24A).at(0.265, 0.24, -0.145).mir()), 0.8, emis=0.6, part=CANON_D, w=0.5, h=0.010), Part(T(ball(0.020, 0.050, 0.022, NOIR).at(0.308, 0.255, -0.165).mir()), 0.8, part=CANON_D, w=0.3, h=0.008, ao=0)]
    P += [Part(T(torus(0.350, 0.030, OR).at(0, 0.02, 0).u(torus(0.285, 0.026, OR).at(0, 0.38, 0))), 0.95, part=CANON_D, w=0.8, h=0.012)]
    P += _torches(1.04, 1.02, (24, -24), 0.062)
    P += [Part(union(*[ball(0.080).at(x, y + z0, z) for x, z0, z in ((-0.62, 0.12, 0.00), (-0.62, 0.12, 0.17), (-0.62, 0.25, 0.085))]).grad(0x5A1F1A, 0xFF7A2E, y, y + 0.35), 0.5, emis=0.35, part=TETE, w=0.7, h=0.013)]
    P += _mat(-0.76, 1.42, -0.70, 1.15, 0.46)
    return dict(parts=P, tris=14000, build=LIM, meta=dict(muzzleY=2.4, crew=[hab('artilleur', 0.22, 1.45, -0.62, 1.0, -14, None, 1), hab('chargeur', -0.36, 1.45, -0.56, 1.0, 26, None, 1)]))


def tesla():
    """canon tesla : bobine de cuivre et sphère électrique, actionnées à la manivelle"""
    P = [Part(tour_ronde([(0.0, 0.0), (1.04, 0.0), (0.96, 0.28), (0.84, 0.84), (0.84, 1.10), (0.98, 1.30), (0.0, 1.32)], 11, 0.26, 0.036, ARDOISE), 0.2, w=2.3, h=0.019)]
    P += _porte(0.955, 0.52, 0.21) + _socle(1.04) + [_corniche(1.05, 1.42, ARDOISE[2]), _or(0.865, 1.14)]
    # paratonnerres et leurs perles
    P += [Part(caps((0, 1.36, 0.96), (0, 1.86, 1.00), 0.034, 0.024).ring(8, np.pi / 8).inter(half((0, 0, 1), 0.84), 0.02).grad(0x8A4E2A, 0xE09A5A, 1.4, 1.85), 0.9, w=0.9, h=0.012), Part(ball(0.058, c=0x9FF2FF).at(0, 1.90, 1.00).ring(8, np.pi / 8).inter(half((0, 0, 1), 0.90), 0.01), 1.0, emis=0.85, w=0.6, h=0.010, ao=0)]
    y = 1.40
    P += [Part(planches(cyl(0.80, 0.05, 0.02), 0, 0.19).at(0, y + 0.02, 0), 0.2, part=TETE, w=0.9, h=0.015)]
    P += [Part(lathe([(0.0, y), (0.34, y), (0.30, y + 0.16), (0.17, y + 0.24), (0.14, y + 0.95), (0.20, y + 1.02), (0.0, y + 1.05)], 0.025).at(0, 0, 0.10).grad(0x3A4468, 0x8A9AC4, y, y + 1.0), 0.8, part=TETE, w=1.1, h=0.014)]
    bo = union(*[torus(0.235 - 0.012 * i, 0.044).at(0, y + 0.32 + i * 0.105, 0.10) for i in range(6)])
    P += [Part(bo.grad(0xA8562A, 0xFFB26A, y + 0.25, y + 0.95), 0.95, part=TETE, w=1.5, h=0.012)]
    P += [Part(ball(0.250).at(0, y + 1.22, 0.10).paint(lambda Q, c: mix(lin(0x3FA8F0)[None], lin(0xE8FFFF)[None], 0.5 + 0.5 * np.sin(Q[:, 1] * 30 + 3 * np.sin(Q[:, 0] * 14)))), 1.0, emis=0.8, part=CANON_D, w=1.0, h=0.014, ao=0), Part(torus(0.265, 0.026, OR).rot(90, 0, 0).at(0, y + 1.22, 0.10).u(torus(0.265, 0.026, OR).at(0, y + 1.22, 0.10)), 0.95, part=CANON_D, w=0.8, h=0.011)]
    # caisson de la manivelle (devant l'ingénieur) et câble
    P += [Part(box(0.17, 0.17, 0.10, 0.03, 0x5A6A94).at(0.0, y + 0.22, -0.26).u(torus(0.075, 0.018, OR).rot(90, 0, 0).at(0.0, y + 0.27, -0.365), 0.004), 0.7, part=TETE, w=0.7, h=0.012), Part(tube([(0.17, y + 0.20, -0.24), (0.34, y + 0.10, -0.10), (0.30, y + 0.30, 0.08), (0.16, y + 0.55, 0.12)], 0.026, 0x2A2436), 0.5, part=TETE, w=0.4, h=0.010)]
    P += _mat(-0.74, 1.42, -0.66, 1.10, 0.44)
    return dict(parts=P, tris=13000, build=LIM, meta=dict(muzzleY=2.65, crew=[hab('ingenieur', -0.05, 1.45, -0.62, 1.05, 0, None, 1)]))
