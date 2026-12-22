"""Équipages des tours : petits personnages à vrai squelette, animés par packages/client/src/render/Crew.ts.

`part` est ici un numéro d'os et `pivot` sa place au repos (bras le long du corps). Les os et les longueurs de bras
doivent rester ceux de Crew.ts. Le tissu blanc marqué TEINTE prend la couleur donnée par la tour (`crew` dans tours.py),
celui marqué JOUEUR la couleur du propriétaire. Les outils sont sculptés à l'écart (x = LOIN) pour ne pas salir l'ombre peinte.
"""
from ..lib.batir import *

BASSIN, TORSE, TETE_, BRAS_G_, AVANT_G, BRAS_D_, AVANT_D, ARME, OS_A, OS_B, OS_C, OS_D = range(12)
TAILLE, COU, EPAULE, COUDE, POIGNET, LARGE = 0.20, 0.47, 0.405, 0.245, 0.085, 0.140
LOIN = 0.75
TEINTE, JOUEUR = 1.0, 0.5
PIV = {BASSIN: (0, 0, 0), TORSE: (0, TAILLE, 0), TETE_: (0, COU, 0), BRAS_G_: (LARGE, EPAULE, 0), AVANT_G: (LARGE, COUDE, 0), BRAS_D_: (-LARGE, EPAULE, 0), AVANT_D: (-LARGE, COUDE, 0)}
TISSU, TISSU_CLAIR = 0xC9C9C9, 0xFFFFFF
LIM = dict(lim=((-1.1, -0.45, -0.75), (1.35, 1.7, 1.0)), clamp0=False, ground=False, portee=0.75)


def _os(vol, os, g=0.15, piv=None, **k): return Part(vol, g, part=os, pivot=piv or PIV[os], **k)


def _bras(manche, main=PEAU, poignet=None, teint=0.0, gros=1.0):
    """bras en deux morceaux ronds, raccordés au coude par une même boule"""
    P = []
    for s, h, a in ((1, BRAS_G_, AVANT_G), (-1, BRAS_D_, AVANT_D)):
        x = LARGE * s
        P += [_os(caps((x, EPAULE, 0), (x, COUDE, 0), 0.056 * gros, 0.047 * gros).col(manche), h, w=0.55, h=0.010, ao=0.2, skin=teint)]
        P += [_os(caps((x, COUDE, 0), (x, POIGNET + 0.045, 0), 0.047 * gros, 0.043 * gros).col(manche), a, w=0.5, h=0.010, ao=0.2, skin=teint)]
        P += [_os(ball(0.050 * gros, 0.052 * gros, 0.050 * gros, main).at(x, POIGNET, 0).u(ball(0.020, 0.030, 0.022, main).at(x - 0.030 * s, POIGNET + 0.010, 0.034), 0.014), a, 0.12, w=0.5, h=0.009, ao=0.2)]
        if poignet: P += [_os(torus(0.043 * gros, 0.017, poignet).at(x, POIGNET + 0.050, 0), a, 0.4, w=0.35, h=0.008, ao=0.2)]
    return P


def _jambes(c0=CUIR_FONCE, c1=CUIR, pantalon=0x6B5A48):
    """deux bottes et le bas des chausses"""
    b = ball(0.066, 0.050, 0.095).at(0.075, 0.045, 0.022).u(caps((0.075, 0.05, 0), (0.075, 0.13, 0), 0.056, 0.060), 0.03).cut(half((0, 1, 0), 0.0), 0.01)
    return [_os(b.mir().grad(c0, c1, 0.0, 0.15), BASSIN, 0.3, w=0.7, h=0.011), _os(caps((0.072, 0.13, 0), (0.060, 0.22, 0), 0.054, 0.068, pantalon).mir(), BASSIN, w=0.35, h=0.012)]


def _visage(peau=PEAU, nez=0xEFA27E, r=0.180, y=0.655, z=0.02, yx=0.066, yr=0.038, **k):
    P = [_os(ball(r, r * 0.95, r * 0.95, peau).at(0, y, z).u(ball(0.040, 0.034, 0.038, nez).at(0, y - 0.020, z + r), 0.02), TETE_, 0.12, w=0.9)]
    return P + yeux(yx, y + 0.012, z + r * 0.78, yr, iris=None, part=TETE_, pivot=PIV[TETE_], **k)


def _ceinture(c=CUIR_FONCE, r=0.150): return [_os(torus(r, 0.022, c).at(0, 0.235, 0), TORSE, 0.3, w=0.4, h=0.009), _os(box(0.030, 0.026, 0.014, 0.008, OR).at(0, 0.235, r + 0.014), TORSE, 0.9, w=0.25, h=0.007)]


def _arc(bois0=BOIS, bois1=BOIS_CLAIR, H=0.33, pointes=None):
    """arc debout, corde en deux brins (os A et B, étirés jusqu'à la main), flèche (os C)"""
    g = (LOIN, 0.42, 0.0)
    f = lambda v: v.at(*g)
    a = tube([(0, -H, -0.085), (0, -H * 0.72, 0.005), (0, -H * 0.3, 0.030), (0, 0, 0.0), (0, H * 0.3, 0.030), (0, H * 0.72, 0.005), (0, H, -0.085)], [0.011, 0.021, 0.024, 0.027, 0.024, 0.021, 0.011])
    P = [_os(f(a.grad(bois0, bois1, -0.1, H)), ARME, 0.45, g, w=0.8, h=0.009, ao=0.3), _os(f(caps((0, -0.045, 0.002), (0, 0.045, 0.002), 0.032, c=CUIR_FONCE)), ARME, 0.3, g, w=0.3, h=0.008, ao=0)]
    if pointes: P += [_os(f(ball(0.026, 0.034, 0.026, pointes).at(0, H, -0.085).u(ball(0.026, 0.034, 0.026, pointes).at(0, -H, -0.085))), ARME, 0.9, g, w=0.3, h=0.008, ao=0)]
    for s, os in ((1, OS_A), (-1, OS_B)):
        p = (LOIN, 0.42 + H * s, -0.085)
        P += [_os(caps(p, (LOIN, 0.42, -0.085), 0.0065, c=CREME), os, 0.1, p, w=0.14, h=0.006, ao=0)]
    return P + _fleche()


def _fleche(l=0.42, plume=ROUGE, r=0.011):
    p = (LOIN + 0.25, 0.42, 0.0)
    f = lambda v: v.at(*p)
    pl = box(0.030, 0.003, 0.040, 0.002).at(0.020, 0, 0.050).rot(0, 0, 90).ring(1)
    pl = union(*[box(0.018, 0.0035, 0.038, 0.002).at(0.020, 0, 0.052).rot(0, 0, a) for a in (90, 210, 330)]).col(plume)
    return [_os(f(caps((0, 0, 0), (0, 0, l - 0.05), r, c=BOIS_CLAIR)), OS_C, 0.2, p, w=0.2, h=0.007, ao=0), _os(f(pl), OS_C, 0.1, p, w=0.3, h=0.006, ao=0), _os(f(cone((0, 0, l - 0.06), (0, 0, l + 0.02), 0.026, 0.004, ACIER_CLAIR)), OS_C, 0.95, p, w=0.2, h=0.006, ao=0)]


def _carquois(c=CUIR):
    q = cyl(0.056, 0.150, 0.012, 0.066, c).rot(-12, 0, -20).at(-0.075, 0.375, -0.165)
    e = union(*[caps((-0.125 + i * 0.026, 0.52, -0.20 + (i % 2) * 0.03), (-0.150 + i * 0.030, 0.615, -0.225 + (i % 2) * 0.03), 0.018, 0.015) for i in range(3)]).col(ROUGE)
    return [_os(q, TORSE, 0.3, w=0.5), _os(e, TORSE, 0.1, w=0.35, h=0.008), _os(caps((0.115, 0.42, 0.075), (-0.09, 0.26, 0.135), 0.017, c=CUIR_FONCE), TORSE, 0.3, w=0.25, h=0.008)]


def _capuche(c0=TISSU, c1=TISSU_CLAIR, teint=TEINTE):
    cap = ball(0.222, 0.216, 0.222).at(0, 0.685, -0.015).u(caps((0, 0.80, -0.08), (0, 0.885, -0.235), 0.12, 0.030), 0.08)
    cap = cap.cut(ball(0.150, 0.150, 0.18).at(0, 0.645, 0.185), 0.03).cut(ball(0.183, 0.188, 0.183).at(0, 0.655, 0.01))
    # la pointe ballotte (os D) ; la pèlerine reste sur les épaules
    pointe = (0, 0.86, -0.20)
    P = [_os(cap.grad(c0, c1, 0.46, 0.88), TETE_, w=1.4, skin=teint)]
    P += [_os(caps(pointe, (0, 0.905, -0.345), 0.052, 0.012).grad(c1, c0, 0.86, 0.92), OS_D, 0.15, pointe, w=0.35, h=0.010, skin=teint)]
    P += [_os(lathe([(0.0, 0.40), (0.195, 0.385), (0.215, 0.41), (0.150, 0.50), (0.0, 0.53)], 0.025).grad(c0, c1, 0.38, 0.52), TORSE, w=0.8, skin=teint)]
    return P


def _tunique(c0=CUIR_FONCE, c1=CUIR, teint=0.0, bas=0.150, r=0.175):
    return [_os(lathe([(0.0, bas), (r, bas), (0.155, 0.26), (0.137, 0.42), (0.0, 0.46)], 0.03).grad(c0, c1, bas, 0.42), TORSE, 0.2, w=0.9, skin=teint)]


def archer():
    """archer à capuche"""
    P = _jambes() + _tunique() + _ceinture() + _visage() + _capuche() + _carquois() + _bras(TISSU_CLAIR, PEAU, CUIR_FONCE, TEINTE) + _arc()
    return dict(parts=P, tris=4200, build=LIM)


def elite():
    """tireur d'élite : chapeau à plume, cape aux couleurs du joueur, grand arc doré"""
    P = _jambes(0x2B2A3C, 0x4A4866, 0x3C4A3A) + _tunique(0x1E4A3A, 0x3B8A5E) + _ceinture(0x3A2A1E) + _visage() + _carquois(0x5A3A22)
    ch = lathe([(0.0, 0.0), (0.255, 0.012), (0.270, 0.030), (0.175, 0.050), (0.165, 0.130), (0.115, 0.185), (0.0, 0.195)], 0.022).warp(lambda Q: Q - np.column_stack([0 * Q[:, 0], 0.10 * np.abs(Q[:, 0]) ** 1.5 * 2.2, 0 * Q[:, 0]]).astype(F), 0.8).rot(-9, 0, 0).at(0, 0.735, 0.0)
    P += [_os(ch.grad(0x1E4A3A, 0x4FA66E, 0.72, 0.95), TETE_, 0.2, w=1.4), _os(torus(0.168, 0.018, OR).rot(-9, 0, 0).at(0, 0.800, -0.010), TETE_, 0.9, w=0.4, h=0.008)]
    P += [_os(ball(0.186, 0.10, 0.176, POIL_BRUN).at(0, 0.700, -0.030), TETE_, w=0.5)]
    pl = (0.150, 0.810, -0.03)
    P += [_os(tube([pl, (0.200, 0.920, -0.10), (0.185, 1.00, -0.23), (0.150, 0.985, -0.36)], [0.018, 0.045, 0.038, 0.008], BLANC).grad(0xF2F2F2, ROUGE, 0.95, 1.02), OS_D, 0.15, pl, w=0.5, h=0.010)]
    cape = lathe([(0.0, 0.10), (0.235, 0.10), (0.205, 0.26), (0.160, 0.42), (0.0, 0.47)], 0.03).cut(lathe([(0.0, 0.0), (0.205, 0.0), (0.180, 0.26), (0.135, 0.42), (0.0, 0.44)], 0.03)).inter(half((0, 0, 1), 0.045), 0.03)
    P += [_os(cape.grad(TISSU, TISSU_CLAIR, 0.1, 0.45), TORSE, w=1.0, skin=JOUEUR), _os(torus(0.140, 0.036).at(0, 0.445, 0).col(TISSU_CLAIR), TORSE, w=0.5, skin=JOUEUR), _os(ball(0.028, c=OR).at(0.0, 0.440, 0.165), TORSE, 0.95, w=0.25, h=0.008)]
    P += _bras(0x2F6B4C, 0x5A3A22, OR) + _arc(0x4A2A1C, 0xC98A3E, 0.40, OR)
    return dict(parts=P, tris=4600, build=LIM)


def arbaletrier():
    """arbalétrier : chapel de fer, gambison matelassé, arbalète à étrier (os A et B : la corde, C : le carreau)"""
    gam = lathe([(0.0, 0.14), (0.190, 0.14), (0.165, 0.27), (0.150, 0.42), (0.0, 0.47)], 0.03)
    pli = lambda Q: np.abs(np.cos(np.arctan2(Q[:, 0], Q[:, 2]) * 7))
    gam = S(lambda Q, v=gam: v.f(Q) - 0.008 * pli(Q), lambda Q: mix(lin(TISSU)[None], lin(TISSU_CLAIR)[None], smooth(0.1, 0.5, pli(Q))))
    P = _jambes() + [_os(gam, TORSE, w=1.0, skin=JOUEUR)] + _ceinture() + _visage()
    P += [_os(ball(0.190, 0.150, 0.186, CUIR_FONCE).at(0, 0.690, -0.015).cut(ball(0.150, 0.150, 0.18).at(0, 0.630, 0.185), 0.03), TETE_, 0.2, w=0.6)]
    fer = lathe([(0.0, 0.0), (0.275, -0.030), (0.285, -0.012), (0.190, 0.045), (0.165, 0.125), (0.095, 0.190), (0.0, 0.205)], 0.016).rot(-6, 0, 0).at(0, 0.755, 0.0)
    P += [_os(fer.grad(ACIER_FONCE, ACIER_CLAIR, 0.70, 0.95), TETE_, 0.9, w=1.4, h=0.011), _os(torus(0.186, 0.014, OR).rot(-6, 0, 0).at(0, 0.805, 0.0), TETE_, 0.9, w=0.4, h=0.008)]
    P += _bras(TISSU_CLAIR, CUIR, ACIER_FONCE, JOUEUR)
    g = (LOIN, 0.42, 0.0); f = lambda v: v.at(*g)
    fut = box(0.028, 0.030, 0.230, 0.014).at(0, 0, 0.09).u(caps((0, -0.02, -0.10), (0, -0.065, -0.24), 0.034, 0.044), 0.03).grad(BOIS_FONCE, BOIS_CLAIR, -0.05, 0.05)
    P += [_os(f(fut), ARME, 0.35, g, w=0.8, h=0.009, ao=0.3)]
    P += [_os(f(tube([(-0.250, 0.012, 0.200), (-0.150, 0.012, 0.275), (0, 0.012, 0.300), (0.150, 0.012, 0.275), (0.250, 0.012, 0.200)], [0.012, 0.022, 0.028, 0.022, 0.012], ACIER)), ARME, 0.9, g, w=0.6, h=0.009, ao=0), _os(f(torus(0.045, 0.010, ACIER_FONCE).rot(90, 0, 0).at(0, 0, 0.355)), ARME, 0.8, g, w=0.3, h=0.007, ao=0)]
    for s, os in ((1, OS_A), (-1, OS_B)):
        p = (LOIN + 0.250 * s, 0.432, 0.200)
        P += [_os(caps(p, (LOIN, 0.432, 0.200), 0.0065, c=CREME), os, 0.1, p, w=0.14, h=0.006, ao=0)]
    return dict(parts=P + _fleche(0.30, BLEU_CLAIR, 0.013), tris=4600, build=LIM)


def _robe(c0, c1, r=0.215, teint=0.0):
    """longue robe : le bas reste planté (bassin), le buste se penche"""
    bas = lathe([(0.0, 0.0), (r, 0.0), (r + 0.008, 0.02), (r * 0.80, 0.20), (r * 0.72, 0.27), (0.0, 0.28)], 0.03)
    a, b = lin(c0), lin(c1)
    bas = S(lambda Q, v=bas: v.f(Q) - 0.010 * np.cos(np.arctan2(Q[:, 0], Q[:, 2]) * 9) * smooth(0.22, 0.02, Q[:, 1]), lambda Q: mix(a[None], b[None], smooth(0.0, 0.45, Q[:, 1])))
    haut = lathe([(0.0, 0.17), (r * 0.76, 0.17), (r * 0.70, 0.27), (0.128, 0.43), (0.0, 0.47)], 0.03).grad(c0, c1, 0.0, 0.45)
    return [_os(bas, BASSIN, w=0.9, skin=teint), _os(haut, TORSE, w=0.7, skin=teint)]


def _chapeau(c0, c1, bande=OR, teint=0.0):
    """grand chapeau pointu ; le bout retombe et ballotte (os D)"""
    T = lambda v: v.rot(-10, 0, 0).at(0, 0.725, 0.0)
    b = lathe([(0.0, 0.0), (0.285, -0.015), (0.300, 0.010), (0.175, 0.055), (0.0, 0.06)], 0.018).u(tube([(0, 0.02, 0), (0, 0.15, -0.010), (0.004, 0.26, -0.030)], [0.165, 0.122, 0.086]), 0.04)
    piv = (0.004, 0.978, -0.075)
    bout = tube([(0.004, 0.978, -0.075), (0.012, 1.08, -0.125), (0.040, 1.150, -0.220), (0.055, 1.150, -0.300)], [0.086, 0.060, 0.034, 0.012])
    return [_os(T(b).grad(c0, c1, 0.70, 1.0), TETE_, 0.2, w=1.4, skin=teint), _os(bout.grad(c1, c0, 0.98, 1.25), OS_D, 0.2, piv, w=0.6, h=0.011, skin=teint), _os(torus(0.160, 0.020, bande).rot(-10, 0, 0).at(0, 0.785, -0.008), TETE_, 0.95, w=0.5, h=0.008)]


def _barbe(c0, c1, l=0.27):
    b = caps((0, 0.560, 0.115), (0, l, 0.185), 0.122, 0.014).u(caps((0.05, 0.580, 0.170), (0.13, 0.560, 0.140), 0.036, 0.012).mir(), 0.02)
    return [_os(b.grad(c0, c1, l, 0.56), TETE_, w=0.9)]


def _manches(c0, c1, doublure, main=PEAU, teint=0.0):
    """larges manches évasées de mage"""
    P = []
    for s, h, a in ((1, BRAS_G_, AVANT_G), (-1, BRAS_D_, AVANT_D)):
        x = LARGE * s
        P += [_os(caps((x, EPAULE, 0), (x, COUDE, 0), 0.058, 0.052, c1), h, w=0.5, h=0.010, ao=0.2, skin=teint)]
        P += [_os(caps((x, COUDE, 0), (x, POIGNET + 0.055, 0), 0.052, 0.076).grad(c0, c1, 0.12, 0.26).u(torus(0.066, 0.016, doublure).at(x, POIGNET + 0.030, 0), 0.008), a, 0.2, w=0.65, h=0.010, ao=0.2, skin=0.0 if not teint else teint)]
        P += [_os(ball(0.046, 0.050, 0.046, main).at(x, POIGNET, 0), a, 0.12, w=0.4, h=0.009, ao=0.2)]
    return P


def _perle(r, c0, c1, os, p): return _os(ball(r).at(*p).grad(c0, c1, p[1] - r, p[1] + r), os, 1.0, p, emis=0.95, w=0.45, h=0.009, ao=0)


def mage():
    """mage barbu au grand chapeau : bâton (arme), orbe qui se charge (A), deux lucioles (B et C)"""
    P = _robe(0x3E2391, 0x7A4BE0) + _ceinture(OR, 0.158)[:1] + _visage(y=0.635, r=0.165, yx=0.060, yr=0.033) + _barbe(0xC9C6DE, BLANC) + _chapeau(0x5A2FB8, 0x9A6BFF) + _manches(0x55309F, 0x7A4BE0, OR)
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    bat = tube([(0, -0.40, 0), (0.008, -0.10, 0.006), (-0.006, 0.20, -0.006), (0, 0.40, 0)], [0.022, 0.024, 0.024, 0.030]).grad(BOIS_FONCE, BOIS, -0.4, 0.4)
    gr = tube([(0, 0.38, 0), (0.075, 0.46, 0), (0.082, 0.56, 0), (0.030, 0.625, 0)], [0.026, 0.022, 0.017, 0.007], OR).ring(3)
    P += [_os(f(bat), ARME, 0.35, g, w=0.6, h=0.010, ao=0.3), _os(f(gr), ARME, 0.9, g, w=0.7, h=0.009, ao=0)]
    P += [_perle(0.072, 0x9B4DFF, 0xE2B8FF, OS_A, (LOIN, 0.92, 0.0)), _perle(0.036, 0x4FD8FF, 0xD8FBFF, OS_B, (LOIN + 0.3, 0.92, 0.0)), _perle(0.036, 0xFF7AE8, 0xFFE0FA, OS_C, (LOIN + 0.3, 0.70, 0.0))]
    return dict(parts=P, tris=4400, build=LIM)


def arcaniste():
    """arcaniste en lévitation, sans bâton : il tient une étoile d'énergie entre ses mains (A), trois éclats la nourrissent"""
    P = _robe(0x7A1F7E, 0xD04FC4, 0.200) + _ceinture(OR, 0.150)[:1] + _visage(y=0.640, r=0.165, yx=0.060, yr=0.034) + _manches(0xA8349E, 0xE070D4, 0xFFE27A)
    P += [_os(ball(0.186, 0.185, 0.180).at(0, 0.690, -0.030).cut(ball(0.150, 0.150, 0.18).at(0, 0.625, 0.185), 0.03).u(tube([(0.10, 0.78, 0.03), (0.17, 0.86, -0.04), (0.16, 0.95, -0.14)], [0.07, 0.05, 0.010]).mir(), 0.04).grad(0xD9D3F2, BLANC, 0.6, 0.95), TETE_, 0.2, w=1.2)]
    P += [_os(torus(0.183, 0.017, OR).rot(-8, 0, 0).at(0, 0.735, 0.0), TETE_, 0.95, w=0.4, h=0.008), _os(ball(0.032, 0.040, 0.022, 0xFF6BE8).at(0, 0.752, 0.186), TETE_, 1.0, emis=0.9, w=0.3, h=0.007, ao=0)]
    col = lathe([(0.0, 0.42), (0.130, 0.42), (0.225, 0.56), (0.215, 0.575), (0.120, 0.45), (0.0, 0.45)], 0.010).inter(half((0, 0, 1), 0.05), 0.03)
    P += [_os(col.grad(OR, OR_CLAIR, 0.42, 0.57), TORSE, 0.8, w=0.6, h=0.010)]
    piv = (0, 0.10, -0.15)
    P += [_os(tube([(0.10, 0.14, -0.14), (0.13, -0.02, -0.22), (0.09, -0.14, -0.30)], [0.05, 0.045, 0.012]).mir().grad(0x7A1F7E, 0xE070D4, -0.1, 0.15), OS_D, 0.2, piv, w=0.5, h=0.011)]
    et = ball(0.062).u(cone((0, 0, 0), (0, 0.120, 0), 0.040, 0.006).u(cone((0, 0, 0), (0, -0.120, 0), 0.040, 0.006)).u(cone((0, 0, 0), (0.120, 0, 0), 0.040, 0.006).mir()).u(cone((0, 0, 0), (0, 0, 0.120), 0.040, 0.006).u(cone((0, 0, 0), (0, 0, -0.120), 0.040, 0.006))), 0.02)
    P += [_os(et.grad(0xFF5AE0, 0xFFF0FF, -0.1, 0.1).at(LOIN, 0.9, 0), OS_A, 1.0, (LOIN, 0.9, 0), emis=0.95, w=0.7, h=0.009, ao=0)]
    for os, y in ((ARME, 0.6), (OS_B, 0.4), (OS_C, 0.2)):
        p = (LOIN, y, 0.0)
        P += [_os(caps((0, -0.030, 0), (0, 0.040, 0), 0.030, 0.006).u(caps((0, -0.030, 0), (0, -0.075, 0), 0.030, 0.004)).grad(0xC23BE8, 0xFFC8FF, -0.07, 0.05).at(*p), os, 1.0, p, emis=0.8, w=0.35, h=0.008, ao=0)]
    return dict(parts=P, tris=4400, build=LIM)


def givre():
    """sorcier du givre : capuche de fourrure, longue barbe gelée, bâton à cristal de glace"""
    P = _robe(0x1F5C94, 0x5FB6E8) + _ceinture(ACIER_CLAIR, 0.158)[:1] + _visage(0x8DB6E6, 0x6C94CF, y=0.640, r=0.168, yx=0.062, yr=0.037) + _barbe(0xA9D4F2, BLANC, 0.21) + _manches(0x2F76B4, 0x5FB6E8, BLANC, 0xBFD6EA)
    cap = ball(0.215, 0.215, 0.215).at(0, 0.680, -0.020).u(caps((0, 0.78, -0.07), (0, 0.90, -0.20), 0.13, 0.055), 0.08).cut(ball(0.150, 0.155, 0.18).at(0, 0.640, 0.185), 0.03).cut(ball(0.170, 0.175, 0.170).at(0, 0.640, 0.01))
    P += [_os(cap.grad(0x2F76B4, 0x8FD4F6, 0.48, 0.95), TETE_, 0.15, w=1.2)]
    four = torus(0.158, 0.040).rot(90, 0, 0).rot(-6, 0, 0).at(0, 0.655, 0.125)
    P += [_os(S(lambda Q: four.f(Q) - 0.010 * noise(Q, 26, 3), lambda Q: np.tile(lin(BLANC), (len(Q), 1))), TETE_, 0.05, w=0.9, h=0.011), _os(S(lambda Q, v=torus(0.165, 0.052).at(0, 0.440, 0): v.f(Q) - 0.010 * noise(Q, 24, 5), lambda Q: np.tile(lin(0xF2FAFF), (len(Q), 1))), TORSE, 0.05, w=0.8, h=0.012)]
    piv = (0, 0.88, -0.20)
    P += [_os(caps(piv, (0, 0.86, -0.34), 0.060, 0.020, 0x8FD4F6).u(ball(0.045, c=BLANC).at(0, 0.84, -0.365), 0.01), OS_D, 0.1, piv, w=0.4, h=0.010)]
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    P += [_os(f(tube([(0, -0.40, 0), (0.006, -0.10, 0.006), (-0.006, 0.20, -0.004), (0, 0.42, 0)], [0.022, 0.024, 0.024, 0.032]).grad(0x5A6E8E, 0xB9CBE0, -0.4, 0.4)), ARME, 0.6, g, w=0.6, h=0.010, ao=0.3)]
    P += [_os(f(union(*[caps((0, 0.40, 0), (0.105 * np.sin(a), 0.52, 0.105 * np.cos(a)), 0.026, 0.006) for a in (0.5, 2.6, 4.7)]).grad(0x7CC8F2, 0xE8FBFF, 0.4, 0.54)), ARME, 0.95, g, w=0.4, h=0.009, ao=0)]
    cr = ball(0.060, 0.115, 0.060); cr = S(lambda Q, v=cr: np.maximum(v.f(Q), (np.abs(Q[:, 0]) + np.abs(Q[:, 2])) * 0.72 + np.abs(Q[:, 1]) * 0.36 - 0.052), lambda Q: mix(lin(0x3FA8F0)[None], lin(0xEFFFFF)[None], smooth(-0.09, 0.09, Q[:, 1])))
    P += [_os(cr.at(LOIN, 0.93, 0), OS_A, 1.0, (LOIN, 0.93, 0), emis=0.75, w=0.5, h=0.008, ao=0)]
    fl = union(*[caps((0, 0, 0), (0.045 * np.cos(a), 0.045 * np.sin(a), 0), 0.010, 0.006) for a in np.arange(6) * TAU / 6]).col(0xF0FCFF)
    for os, y in ((OS_B, 0.7), (OS_C, 0.5)): P += [_os(fl.at(LOIN + 0.3, y, 0), os, 0.8, (LOIN + 0.3, y, 0), emis=0.8, w=0.3, h=0.007, ao=0)]
    return dict(parts=P, tris=4400, build=LIM)


def _nain(casque=True, barbe=(POIL_ROUX, 0xF39A4C), tablier=CUIR):
    P = _jambes() + _tunique(0x4A3A5E, 0x7A6596, r=0.200, bas=0.13)
    P += [_os(lathe([(0.0, 0.12), (0.208, 0.12), (0.176, 0.27), (0.145, 0.40), (0.0, 0.42)], 0.02).inter(half((0, 0, -1), -0.055), 0.03).grad(CUIR_FONCE, tablier, 0.12, 0.42), TORSE, 0.25, w=0.7)] + _ceinture(CUIR_FONCE, 0.182)
    P += _visage(0xEFB48C, 0xE58B68, r=0.172, y=0.630)
    b = ball(0.150, 0.150, 0.095).at(0, 0.500, 0.135).u(caps((0.050, 0.44, 0.17), (0.070, 0.29, 0.19), 0.052, 0.022).mir(), 0.03).u(caps((0.03, 0.590, 0.190), (0.14, 0.570, 0.150), 0.036, 0.014).mir(), 0.02)
    P += [_os(b.grad(barbe[0], barbe[1], 0.28, 0.60), TETE_, w=1.1), _os(torus(0.034, 0.010, OR).at(0.066, 0.345, 0.185).mir(), TETE_, 0.9, w=0.3, h=0.007)]
    return P


def artilleur():
    """nain artilleur : boutefeu (arme, braise en A), boulet (B)"""
    P = _nain() + _bras(0x7A6596, CUIR, CUIR_FONCE, 0, 1.12)
    cas = lathe([(0.0, 0.0), (0.205, 0.0), (0.212, 0.035), (0.185, 0.115), (0.105, 0.185), (0.0, 0.200)], 0.020).at(0, 0.690, -0.005)
    P += [_os(cas.grad(0x4C5878, 0xA8B6D4, 0.68, 0.90), TETE_, 0.9, w=1.0, h=0.011), _os(torus(0.210, 0.018, OR).at(0, 0.708, -0.005).u(caps((0, 0.72, 0.205), (0, 0.885, 0.06), 0.018, c=OR)).u(ball(0.026, c=OR).at(0, 0.900, -0.005)), TETE_, 0.95, w=0.6, h=0.008)]
    piv = (0, 0.87, -0.10)
    P += [_os(tube([(0, 0.875, -0.02), (0, 0.96, -0.10), (0, 0.94, -0.24)], [0.030, 0.050, 0.014]).col(TISSU_CLAIR), OS_D, 0.15, piv, w=0.5, h=0.010, skin=JOUEUR)]
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    P += [_os(f(caps((0, -0.24, 0), (0, 0.36, 0), 0.020, 0.018).grad(BOIS_FONCE, BOIS_CLAIR, -0.2, 0.36)), ARME, 0.3, g, w=0.5, h=0.009, ao=0.3), _os(f(tube([(0, 0.33, 0), (0.05, 0.39, 0), (0.02, 0.46, 0)], [0.015, 0.013, 0.010], ACIER_FONCE)), ARME, 0.8, g, w=0.3, h=0.008, ao=0)]
    P += [_os(ball(0.030, 0.034, 0.030).at(LOIN + 0.02, 0.875, 0).grad(FLAMME, FLAMME_COEUR, 0.85, 0.90), OS_A, 0.6, (LOIN + 0.02, 0.87, 0), emis=1.0, w=0.25, h=0.008, ao=0)]
    P += [_os(ball(0.105).at(LOIN + 0.3, 0.6, 0).grad(0x232840, 0x5A668C, 0.5, 0.70), OS_B, 0.95, (LOIN + 0.3, 0.6, 0), w=0.5, h=0.011, ao=0)]
    return dict(parts=P, tris=4600, build=LIM)


def ingenieur():
    """gnome électricien : lunettes de cuivre, cheveux dressés, manivelle (arme)"""
    P = _nain(barbe=(0xD8D8E8, BLANC), tablier=0x4A6A8A) + _bras(0xD9A05A, 0x3A3A48, OR, 0, 1.05)
    ch = union(*[caps((0.11 * np.sin(a) * k, 0.72, 0.09 * np.cos(a) * k - 0.03), (0.25 * np.sin(a) * k, 0.80 + 0.16 * (1.2 - k), 0.20 * np.cos(a) * k - 0.05), 0.060, 0.012) for k in (1.0, 0.45) for a in np.arange(8) * TAU / 8], k=0.02)
    P += [_os(ball(0.170, 0.10, 0.165).at(0, 0.700, -0.02).u(ch, 0.03).inter(half((0, 0, 1), 0.11), 0.02).grad(0xC9CDE6, BLANC, 0.68, 0.95), TETE_, 0.15, w=1.2)]
    P += [_os(torus(0.050, 0.018, OR).rot(90, 0, 0).at(0.066, 0.648, 0.168).mir().u(torus(0.178, 0.013, CUIR_FONCE).at(0, 0.655, 0.0), 0.006), TETE_, 0.9, w=0.6, h=0.008), _os(ball(0.040, 0.040, 0.012, 0x9FF2FF).at(0.066, 0.648, 0.186).mir(), TETE_, 1.0, emis=0.7, w=0.35, h=0.007, ao=0)]
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    # manivelle : tourne autour de l'axe x, poignée à 0,13 du moyeu
    P += [_os(f(caps((0, 0, 0), (0, 0.130, 0), 0.020, c=ACIER).u(caps((-0.02, 0, 0), (0.06, 0, 0), 0.026, c=OR)).u(caps((0, 0.130, 0), (-0.150, 0.130, 0), 0.024, c=BOIS_CLAIR))), ARME, 0.7, g, w=0.6, h=0.009, ao=0.2)]
    return dict(parts=P, tris=4200, build=LIM)


def _heaume():
    h = ball(0.200, 0.200, 0.198).at(0, 0.675, -0.005).cut(ball(0.150, 0.130, 0.18).at(0, 0.625, 0.185), 0.02).cut(ball(0.174, 0.176, 0.174).at(0, 0.655, 0.01))
    return [_os(h.grad(ACIER_FONCE, ACIER_CLAIR, 0.52, 0.86), TETE_, 0.9, w=1.0, h=0.011), _os(caps((0, 0.86, 0.10), (0, 0.80, -0.17), 0.020, c=OR), TETE_, 0.9, w=0.3, h=0.008)]


def recrue():
    """recrue de caserne à l'entraînement : épée d'exercice (arme), bouclier rond (A), mannequin de paille (B)"""
    P = _jambes(0x3A3A4E, 0x6A6E88) + _tunique(TISSU, TISSU_CLAIR, JOUEUR) + _ceinture() + _visage() + _heaume() + _bras(0xC9CDD8, CUIR, CUIR_FONCE)
    piv = (0, 0.86, -0.02)
    P += [_os(tube([(0, 0.86, 0.02), (0, 0.98, -0.04), (0, 0.97, -0.17), (0, 0.87, -0.26)], [0.030, 0.050, 0.044, 0.012]).col(TISSU_CLAIR), OS_D, 0.15, piv, w=0.5, h=0.010, skin=JOUEUR)]
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    P += [_os(f(slab([(-0.032, 0.05), (0.032, 0.05), (0.030, 0.40), (0, 0.47), (-0.030, 0.40)], 0.013, 0.008, e=0.02).grad(ACIER, ACIER_CLAIR, 0.05, 0.45)), ARME, 0.95, g, w=0.5, h=0.009, ao=0), _os(f(caps((-0.085, 0.045, 0), (0.085, 0.045, 0), 0.018, c=OR).u(caps((0, -0.055, 0), (0, 0.03, 0), 0.018, c=CUIR_FONCE)).u(ball(0.026, c=OR).at(0, -0.070, 0))), ARME, 0.8, g, w=0.4, h=0.008, ao=0)]
    b = (LOIN, 0.95, 0.0)
    P += [_os(cyl(0.150, 0.018, 0.012).rot(90, 0, 0).at(*b).paint(lambda Q, c: np.where((np.hypot(Q[:, 0] - b[0], Q[:, 1] - b[1]) < 0.125)[:, None], lin(TISSU_CLAIR)[None], lin(TISSU)[None])), OS_A, 0.3, b, w=0.6, h=0.010, ao=0, skin=JOUEUR), _os(torus(0.148, 0.016, ACIER).rot(90, 0, 0).at(*b).u(ball(0.042, 0.042, 0.030, OR).at(b[0], b[1], 0.026)), OS_A, 0.9, b, w=0.5, h=0.009, ao=0)]
    m = (LOIN + 0.05, 0.0, -0.45)
    man = ball(0.095, 0.090, 0.095).at(0, 0.66, 0).u(ball(0.120, 0.165, 0.105).at(0, 0.44, 0), 0.02).u(caps((-0.24, 0.50, 0), (0.24, 0.50, 0), 0.045), 0.02).grad(0xC79A3E, 0xF2D67E, 0.3, 0.75)
    P += [_os(man.at(*m), OS_B, 0.1, m, w=0.9, h=0.012, ao=0.4), _os(caps((0, 0, 0), (0, 0.32, 0), 0.030, c=BOIS_FONCE).u(torus(0.098, 0.017, ROUGE).at(0, 0.565, 0)).u(torus(0.115, 0.016, CUIR_FONCE).at(0, 0.36, 0)).at(*m), OS_B, 0.2, m, w=0.5, h=0.010, ao=0.3)]
    return dict(parts=P, tris=5000, build=LIM)


def _outil(tete, H=0.30, bas=-0.30):
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    return [_os(f(caps((0, bas, 0), (0, H, 0), 0.021, 0.019).grad(BOIS_FONCE, BOIS_CLAIR, bas, H)), ARME, 0.3, g, w=0.45, h=0.009, ao=0.3), _os(f(tete), ARME, 0.9, g, w=0.6, h=0.009, ao=0)]


def mineur():
    """nain mineur : casque à lanterne, pioche"""
    P = _nain(barbe=(POIL_BRUN, 0x9A6238), tablier=0x6E5A40) + _bras(0xC9B48A, CUIR, None, 0, 1.12)
    cas = lathe([(0.0, 0.0), (0.225, -0.008), (0.235, 0.012), (0.190, 0.045), (0.165, 0.125), (0.09, 0.180), (0.0, 0.19)], 0.018).at(0, 0.695, 0.0)
    P += [_os(cas.grad(0xC98A1E, 0xFFD25A, 0.69, 0.88), TETE_, 0.6, w=1.0, h=0.011), _os(cyl(0.042, 0.024, 0.010, c=ACIER_FONCE).rot(90, 0, 0).at(0, 0.790, 0.170), TETE_, 0.8, w=0.35, h=0.008), _os(ball(0.032, 0.032, 0.014, FLAMME_COEUR).at(0, 0.790, 0.198), TETE_, 0.8, emis=1.0, w=0.25, h=0.007, ao=0)]
    pio = tube([(0, 0.255, -0.200), (0, 0.300, -0.10), (0, 0.312, 0), (0, 0.300, 0.10), (0, 0.255, 0.200)], [0.006, 0.026, 0.034, 0.026, 0.006], ACIER)
    return dict(parts=P + _outil(pio), tris=4200, build=LIM)


def fermier():
    """fermière au chapeau de paille, houe"""
    P = _jambes(0x5A3A22, 0x8A5A34, 0x4A6EA8) + _tunique(0x3A62A8, 0x6A9AE0, r=0.185) + _ceinture() + _visage() + _bras(0xF2E2C2, PEAU, None)
    ch = lathe([(0.0, 0.0), (0.310, -0.020), (0.322, 0.000), (0.180, 0.045), (0.160, 0.125), (0.085, 0.170), (0.0, 0.178)], 0.016).rot(-8, 0, 0).at(0, 0.745, 0.0)
    P += [_os(S(ch.f, lambda Q: mix(lin(0xC98F35)[None], lin(0xFFE08A)[None], 0.5 + 0.5 * np.sin(np.hypot(Q[:, 0], Q[:, 2]) * 160))), TETE_, 0.1, w=1.3, h=0.011), _os(torus(0.168, 0.020, ROUGE).rot(-8, 0, 0).at(0, 0.800, -0.008), TETE_, 0.2, w=0.4, h=0.008)]
    P += [_os(ball(0.186, 0.120, 0.180, 0xC96A2E).at(0, 0.690, -0.025), TETE_, w=0.5)]
    piv = (0, 0.62, -0.17)
    P += [_os(tube([(0, 0.62, -0.16), (0, 0.52, -0.23), (0, 0.40, -0.22)], [0.050, 0.046, 0.016], 0xC96A2E).u(torus(0.030, 0.010, ROUGE).at(0, 0.45, -0.225)), OS_D, 0.15, piv, w=0.5, h=0.010)]
    houe = tube([(0, 0.29, 0.0), (0, 0.300, 0.09), (0, 0.250, 0.15)], [0.022, 0.018, 0.016], ACIER_FONCE).u(slab([(-0.065, 0.03), (0.065, 0.03), (0.080, -0.09), (-0.080, -0.09)], 0.012, 0.006).rot(22, 0, 0).at(0, 0.215, 0.160).col(ACIER), 0.01)
    return dict(parts=P + _outil(houe), tris=4000, build=LIM)


def cuistot():
    """cuistot du camp : toque, moustache, louche"""
    P = _jambes() + _tunique(0xD9D4CC, BLANC, r=0.215, bas=0.13) + _ceinture(ROUGE, 0.190)[:1] + _visage() + _bras(0xF6F2EA, PEAU, None, 0, 1.08)
    P += [_os(cyl(0.150, 0.045, 0.012, c=0xF2EEE6).at(0, 0.790, 0.0).u(union(*[ball(0.085, 0.080, 0.085).at(0.085 * np.sin(a), 0.880, 0.085 * np.cos(a)) for a in np.arange(5) * TAU / 5], ball(0.11).at(0, 0.90, 0), k=0.02), 0.02).grad(0xCFCBD6, BLANC, 0.76, 0.93), TETE_, 0.1, w=1.1)]
    P += [_os(caps((0.02, 0.590, 0.195), (0.13, 0.605, 0.150), 0.036, 0.010).mir().col(POIL_BRUN), TETE_, 0.2, w=0.5, h=0.009), _os(torus(0.135, 0.030, ROUGE).at(0, 0.450, 0), TORSE, 0.2, w=0.4)]
    l = ball(0.062, 0.055, 0.062).at(0, -0.33, 0).cut(ball(0.050, 0.055, 0.050).at(0, -0.300, 0), 0.005).col(ACIER)
    return dict(parts=P + _outil(l, 0.14, -0.30), tris=3800, build=LIM)


def guetteur():
    """guetteur : capuchon court, longue-vue (arme, le long de z)"""
    P = _jambes() + _tunique(0x4A3524, 0x8A6238) + _ceinture() + _visage() + _capuche() + _bras(TISSU_CLAIR, PEAU, CUIR_FONCE, TEINTE)
    g = (LOIN, 0.40, 0.0); f = lambda v: v.at(*g)
    lv = caps((0, 0, -0.10), (0, 0, 0.03), 0.030, c=CUIR).u(caps((0, 0, 0.03), (0, 0, 0.17), 0.038, c=OR), 0.004).u(caps((0, 0, 0.17), (0, 0, 0.30), 0.047, c=CUIR), 0.004).u(torus(0.047, 0.012, OR).rot(90, 0, 0).at(0, 0, 0.335))
    P += [_os(f(lv), ARME, 0.7, g, w=0.8, h=0.009, ao=0), _os(f(ball(0.040, 0.040, 0.012, 0xBFF0FF).at(0, 0, 0.340)), ARME, 1.0, g, emis=0.6, w=0.25, h=0.007, ao=0)]
    return dict(parts=P, tris=4000, build=LIM)


def tambour():
    """tambour de guerre : deux mailloches (arme et A)"""
    P = _jambes(0x3A3A4E, 0x6A6E88) + _tunique(TISSU, TISSU_CLAIR, JOUEUR) + _ceinture() + _visage() + _heaume() + _bras(0xC9CDD8, CUIR, OR)
    piv = (0, 0.86, -0.02)
    P += [_os(tube([(0, 0.86, 0.02), (0, 0.98, -0.04), (0, 0.97, -0.17), (0, 0.87, -0.26)], [0.030, 0.050, 0.044, 0.012]).col(ROUGE), OS_D, 0.15, piv, w=0.5, h=0.010)]
    for os, z in ((ARME, 0.0), (OS_A, -0.35)):
        g = (LOIN, 0.40, z)
        P += [_os(caps((0, -0.05, 0), (0, 0.24, 0), 0.016, c=BOIS_CLAIR).u(ball(0.052, 0.046, 0.052, CREME).at(0, 0.26, 0), 0.006).at(*g), os, 0.25, g, w=0.5, h=0.009, ao=0)]
    return dict(parts=P, tris=3900, build=LIM)


EQUIPAGE = {f.__name__: f for f in (archer, elite, arbaletrier, mage, arcaniste, givre, artilleur, ingenieur, recrue, mineur, fermier, cuistot, guetteur, tambour)}
