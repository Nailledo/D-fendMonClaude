"""Ennemis. Le bras droit (x < 0) porte l'arme et frappe."""
from ..lib.sculpt import *
from ..lib.palette import *
from ..lib.figure import *
from ..lib.pieces import *


def gobelin():
    """petit, grosse tête, oreilles immenses, casserole en guise de casque"""
    P = []
    ventre = lin(GOBELIN_CLAIR)
    t = ball(0.235, 0.185, 0.200, GOBELIN).at(0, 0.600, 0.02).u(ball(0.170, 0.105, 0.150, GOBELIN).at(0, 0.520, 0.07), 0.08)
    t = t.u(ball(0.075, 0.050, 0.05, GOBELIN).at(0.115, 0.535, 0.150).mir(), 0.05)
    feuille = caps((0.17, 0.615, -0.01), (0.47, 0.735, -0.10), 0.088, 0.010)
    o = S(lambda Q: np.maximum(feuille.f(Q), np.abs(Q[:, 2] + 0.03 + 0.24 * (Q[:, 0] - 0.17)) - 0.034), GOBELIN)
    creux = caps((0.215, 0.632, 0.0), (0.40, 0.703, -0.055), 0.046, 0.008).at(0, 0, 0.022)
    o = o.cut(creux, 0.014, 0xC9794E)
    t = t.u(o.mir(), 0.035)
    t = t.paint(lambda Q, c: mix(c, ventre[None], 0.75 * smooth(0.60, 0.47, Q[:, 1]) * smooth(0.05, 0.2, Q[:, 2])) * (1 - 0.25 * smooth(0.40, 0.50, np.abs(Q[:, 0])))[:, None])
    t = t.cut(tube([(-0.130, 0.560, 0.185), (-0.07, 0.505, 0.225), (0.0, 0.488, 0.232), (0.07, 0.505, 0.225), (0.130, 0.560, 0.185)], [0.010, 0.026, 0.031, 0.026, 0.010]), 0.008, BOUCHE)
    P += [Part(t, 0.25, w=2.2)]
    P += [Part(tube([(0, 0.600, 0.195), (0, 0.590, 0.275), (0, 0.555, 0.335), (0, 0.515, 0.345)], [0.040, 0.047, 0.044, 0.026]).grad(GOBELIN_FONCE, GOBELIN, 0.49, 0.60), 0.35, w=0.9, h=0.009)]
    d = cone((0.062, 0.470, 0.212), (0.066, 0.530, 0.226), 0.018, 0.004).u(cone((0.020, 0.462, 0.222), (0.019, 0.500, 0.234), 0.015, 0.004)).u(cone((-0.072, 0.474, 0.208), (-0.080, 0.545, 0.222), 0.020, 0.004)).u(cone((-0.030, 0.520, 0.226), (-0.030, 0.488, 0.236), 0.014, 0.004))
    P += [Part(d.col(OS), 0.6, w=0.8, h=0.006, ao=0.3)]
    P += yeux(0.092, 0.640, 0.158, 0.062, iris=None, blanc=IRIS_JAUNE, tourne=16, paupiere=GOBELIN_FONCE, colere=0.55, ferme=0.30, regard=0.012)
    # casserole
    pot = lathe([(0.0, 0.165), (0.150, 0.165), (0.188, 0.135), (0.196, 0.0), (0.212, -0.006), (0.212, -0.026), (0.176, -0.026), (0.170, 0.10), (0.0, 0.12)][::-1], 0.012)
    man = tube([(0.18, 0.02, 0), (0.30, 0.035, 0), (0.40, 0.02, 0)], [0.020, 0.018, 0.026]).cut(cyl(0.010, 0.1).at(0.40, 0.02, 0), 0.004)
    pot = pot.u(man, 0.015).cut(ball(0.035).at(-0.10, 0.18, 0.09), 0.02)
    P += [Part(pot.scale(0.94).rot(0, 128, 0).rot(-20, 0, 9).at(-0.015, 0.735, -0.045).grad(ACIER_FONCE, ACIER, 0.70, 0.90), 0.9, w=1.3, h=0.010)]
    P = lever(P, 14, 0.46)
    # corps
    c = ball(0.135, 0.150, 0.120, GOBELIN).at(0, 0.345, 0).u(ball(0.125, 0.105, 0.115, GOBELIN).at(0, 0.270, 0.025), 0.06)
    P += [Part(c.paint(lambda Q, k: mix(k, ventre[None], 0.85 * np.exp(-((Q[:, 0] / 0.075) ** 2)) * smooth(0.05, 0.11, Q[:, 2]))), 0.2, w=1.0)]
    gilet = S(c.f).off(0.016).inter(between(0.245, 0.435), 0.012).cut(ball(0.075, 0.20, 0.2).at(0, 0.32, 0.17), 0.012)
    P += [Part(gilet.grad(CUIR_FONCE, CUIR, 0.24, 0.42), 0.25, w=1.2, h=0.009)]
    jupe = lathe([(0.03, 0.27), (0.128, 0.262), (0.160, 0.155), (0.135, 0.155), (0.03, 0.20)][::-1], 0.012)
    den = lambda Q: Q * np.column_stack([np.ones(len(Q)), 1 + 0.10 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 7) * smooth(0.25, 0.15, Q[:, 1]), np.ones(len(Q))]).astype(F)
    P += [Part(jupe.warp(den, 0.85).grad(0x7A3B22, 0xB3622F, 0.14, 0.26), 0.15, w=1.1, h=0.009)]
    P += [Part(torus(0.132, 0.019, LIN).etire(1, 1, 0.93).at(0, 0.262, 0.008), 0.15, w=0.8, h=0.008)]
    P += [Part(ball(0.030, 0.034, 0.024, OS).at(0.0, 0.252, 0.142).cut(ball(0.008, 0.009, 0.02).at(0.011, 0.256, 0.163).mir(), 0.003, NOIR), 0.4, w=0.5, h=0.005)]
    for sx, part in ((1, BRAS_G), (-1, BRAS_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.135, 0.415, 0.0))
        P += [Part(m(caps((0.130, 0.405, 0), (0.205, 0.315, 0.0), 0.043, 0.036, GOBELIN).u(caps((0.205, 0.315, 0.0), (0.228, 0.215, 0.045), 0.036, 0.042, GOBELIN), 0.02)), 0.25, w=0.9, h=0.010, **k)]
        P += [Part(m(poing(0.232, 0.185, 0.058, 0.055, GOBELIN)), 0.25, w=1.0, h=0.007, **k)]
        P += [Part(m(torus(0.043, 0.013, CUIR_FONCE).rot(18, 0, 12).at(0.226, 0.243, 0.032)), 0.3, w=0.5, h=0.006, **k)]
    # gourdin clouté tenu vers l'avant
    k = dict(part=BRAS_D, pivot=(-0.135, 0.415, 0.0))
    g = lambda v: v.rot(48, 0, 0).at(-0.232, 0.190, 0.070)
    P += [Part(g(tube([(0, -0.10, 0), (0, 0.05, 0), (0.008, 0.22, 0), (0, 0.38, 0.01)], [0.024, 0.026, 0.052, 0.074]).cut(ball(0.03).at(0.075, 0.30, 0.03), 0.02).grad(BOIS_FONCE, BOIS_CLAIR, 0.15, 0.45)), 0.25, w=1.2, h=0.010, **k)]
    clous = union(*[caps((0, y, 0), (0.115 * np.sin(a), y + 0.01, 0.115 * np.cos(a)), 0.013, 0.005) for a, y in ((0.3, 0.30), (2.1, 0.36), (3.6, 0.28), (5.0, 0.35), (1.2, 0.24))])
    P += [Part(g(clous.col(ACIER)), 0.95, w=0.7, h=0.007, **k)]
    for sx, part in ((1, JAMBE_G), (-1, JAMBE_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.075, 0.22, 0.0))
        j = caps((0.075, 0.20, 0), (0.088, 0.055, -0.005), 0.050, 0.038, GOBELIN).u(ball(0.056, 0.036, 0.085, GOBELIN).at(0.095, 0.032, 0.040), 0.03)
        for a in (-0.034, 0.0, 0.034): j = j.u(ball(0.022, 0.022, 0.028, GOBELIN).at(0.095 + a, 0.024, 0.118 - abs(a) * 0.4), 0.012)
        P += [Part(m(j.inter(half((0, -1, 0), 0), 0.01)), 0.25, w=1.0, h=0.009, **k)]
    return dict(parts=P, tris=9500)


def loup():
    """encolure énorme, gueule ouverte, tout en avant"""
    P = []
    dos, clair = lin(LOUP_FONCE), lin(LOUP_CLAIR)
    c = ball(0.165, 0.185, 0.210, LOUP).at(0, 0.440, 0.12).u(ball(0.130, 0.140, 0.190, LOUP).at(0, 0.420, -0.20), 0.12)
    c = c.u(ball(0.175, 0.190, 0.150, LOUP).at(0, 0.520, 0.225), 0.08)
    c = c.u(ball(0.108, 0.100, 0.10, LOUP).at(0, 0.60, 0.31), 0.08)
    # mèches de la crinière et de l'échine : grosses, rondes, peu nombreuses
    M = []
    for a in np.linspace(-2.3, 2.3, 9):
        x, y = np.sin(a) * 0.165, 0.525 + np.cos(a) * 0.18
        M.append(caps((x * 0.75, 0.525 + (y - 0.525) * 0.75, 0.235), (x * 1.32, 0.52 + (y - 0.52) * 1.28, 0.085), 0.062, 0.006))
    for z, h in ((0.02, 0.10), (-0.11, 0.085), (-0.23, 0.07)): M.append(caps((0, 0.55, z + 0.03), (0, 0.555 + h, z - 0.085), 0.055, 0.006))
    c = c.u(union(*M, k=0.02).col(LOUP), 0.035)
    peint = lambda Q, k: mix(mix(k, dos[None], 0.85 * smooth(0.52, 0.72, Q[:, 1] - 0.15 * np.abs(Q[:, 0]))), clair[None], np.clip(smooth(0.42, 0.29, Q[:, 1]) + 0.9 * smooth(0.27, 0.34, Q[:, 2]) * smooth(0.56, 0.44, Q[:, 1]), 0, 1))
    P += [Part(c.paint(peint), 0.12, w=2.6, h=0.013)]
    # tête
    t = ball(0.150, 0.130, 0.140, LOUP).at(0, 0.640, 0.400).u(ball(0.075, 0.075, 0.09, LOUP).at(0.095, 0.600, 0.375).mir(), 0.05)
    t = t.u(caps((0, 0.625, 0.480), (0, 0.612, 0.610), 0.080, 0.052, LOUP), 0.05)
    t = t.u(cone((0.105, 0.585, 0.37), (0.215, 0.535, 0.275), 0.060, 0.008).mir().col(LOUP), 0.03)
    or_ = caps((0.085, 0.720, 0.370), (0.135, 0.905, 0.325), 0.066, 0.010, LOUP).cut(caps((0.092, 0.745, 0.415), (0.128, 0.86, 0.375), 0.034, 0.008), 0.012, 0xC98AA0)
    t = t.u(or_.mir(), 0.025)
    t = t.paint(lambda Q, k: mix(mix(k, dos[None], 0.8 * smooth(0.68, 0.78, Q[:, 1])), clair[None], np.clip(smooth(0.635, 0.585, Q[:, 1] + 0.02 * np.sin(Q[:, 0] * 30)) + smooth(0.055, 0.04, np.hypot(np.abs(Q[:, 0]) - 0.058, Q[:, 1] - 0.728)) * (Q[:, 2] > 0.45), 0, 1)))
    P += [Part(t, 0.2, w=1.8, h=0.010)]
    m = caps((0, 0.545, 0.455), (0, 0.515, 0.575), 0.060, 0.040, LOUP_CLAIR).cut(caps((0, 0.590, 0.46), (0, 0.552, 0.60), 0.052, 0.030), 0.008, BOUCHE)
    P += [Part(m, 0.2, w=0.8, h=0.008)]
    P += [Part(caps((0, 0.555, 0.47), (0, 0.532, 0.600), 0.034, 0.022, LANGUE).etire(1, 1, 1), 0.7, w=0.5, h=0.007)]
    d = cone((0.036, 0.582, 0.612), (0.036, 0.528, 0.622), 0.015, 0.003).u(cone((0.052, 0.582, 0.555), (0.052, 0.545, 0.560), 0.012, 0.003)).u(cone((0.029, 0.528, 0.588), (0.030, 0.568, 0.598), 0.011, 0.003)).mir()
    P += [Part(d.col(BLANC), 0.7, w=0.7, h=0.005, ao=0.3)]
    P += [Part(ball(0.036, 0.028, 0.030, NOIR).at(0, 0.652, 0.655), 0.95, w=0.5, h=0.006)]
    P += yeux(0.068, 0.683, 0.500, 0.036, iris=None, blanc=IRIS_JAUNE, tourne=24, paupiere=LOUP_FONCE, colere=0.75, ferme=0.30)
    q = tube([(0, 0.46, -0.34), (0, 0.49, -0.47), (0, 0.60, -0.58), (0, 0.74, -0.61)], [0.045, 0.082, 0.088, 0.012], LOUP)
    P += [Part(q.paint(lambda Q, k: mix(mix(k, dos[None], 0.5), clair[None], smooth(0.60, 0.68, Q[:, 1]))), 0.12, w=1.0, h=0.011)]
    # pattes : trot en diagonale
    for x, z, part, av in ((0.105, 0.20, JAMBE_G, 1), (-0.105, 0.20, JAMBE_D, 1), (0.10, -0.245, JAMBE_D, 0), (-0.10, -0.245, JAMBE_G, 0)):
        if av: v = caps((0, 0.40, 0), (0, 0.22, -0.02), 0.075, 0.048).u(caps((0, 0.22, -0.02), (0, 0.06, 0.0), 0.048, 0.044), 0.03)
        else: v = ball(0.078, 0.115, 0.105).at(0, 0.36, 0.02).u(caps((0, 0.27, 0.02), (0, 0.175, -0.06), 0.055, 0.042), 0.04).u(caps((0, 0.175, -0.06), (0, 0.06, -0.01), 0.042, 0.042), 0.02)
        v = v.u(ball(0.058, 0.042, 0.078).at(0, 0.040, 0.028), 0.03)
        for a in (-0.028, 0.0, 0.028): v = v.u(ball(0.020, 0.022, 0.026).at(a, 0.026, 0.092 - abs(a) * 0.3), 0.008)
        v = v.inter(half((0, -1, 0), 0), 0.01).col(LOUP).paint(lambda Q, k: mix(k, clair[None], smooth(0.17, 0.09, Q[:, 1])))
        P += [Part(v.at(x, 0, z), 0.15, part=part, pivot=(x, 0.40, z), w=0.9, h=0.011)]
    return dict(parts=P, tris=9000)


def brute():
    """colosse : épaules énormes, petite tête basse, mâchoire en avant, tronc clouté"""
    P = []
    clair = lin(ORQUE_CLAIR)
    c = ball(0.350, 0.270, 0.255, ORQUE).at(0, 0.930, -0.02).u(ball(0.300, 0.260, 0.260, ORQUE).at(0, 0.640, 0.03), 0.14)
    c = c.u(ball(0.150, 0.110, 0.080, ORQUE).at(0.135, 0.960, 0.180).mir(), 0.06)
    c = c.u(ball(0.17, 0.13, 0.15, ORQUE).at(0.21, 1.09, -0.05).mir(), 0.08)
    c = c.cut(ball(0.018, 0.022, 0.03).at(0, 0.60, 0.295), 0.02, ORQUE_FONCE)
    c = c.paint(lambda Q, k: mix(mix(k, clair[None], 0.8 * np.exp(-((Q[:, 0] / 0.19) ** 2)) * smooth(0.12, 0.24, Q[:, 2]) * smooth(0.90, 0.72, Q[:, 1])), lin(ORQUE_FONCE)[None], 0.55 * smooth(1.05, 1.2, Q[:, 1])))
    P += [Part(c, 0.25, w=2.0, h=0.016)]
    # tête
    t = ball(0.155, 0.150, 0.155, ORQUE).at(0, 1.170, 0.170).u(ball(0.160, 0.085, 0.125, ORQUE).at(0, 1.075, 0.225), 0.05)
    t = t.u(caps((-0.10, 1.215, 0.285), (0.10, 1.215, 0.285), 0.034, c=ORQUE), 0.035).u(ball(0.050, 0.042, 0.045, ORQUE).at(0, 1.150, 0.325), 0.02)
    t = t.u(caps((0.13, 1.18, 0.15), (0.265, 1.225, 0.08), 0.050, 0.010, ORQUE).cut(caps((0.16, 1.19, 0.18), (0.235, 1.215, 0.13), 0.022, 0.006), 0.01, 0xB06A50).mir(), 0.02)
    t = t.cut(tube([(-0.105, 1.060, 0.300), (-0.05, 1.090, 0.345), (0, 1.096, 0.352), (0.05, 1.090, 0.345), (0.105, 1.060, 0.300)], [0.010, 0.013, 0.014, 0.013, 0.010]), 0.008, BOUCHE)
    t = t.paint(lambda Q, k: mix(k, clair[None], 0.55 * smooth(1.10, 1.02, Q[:, 1])))
    P += [Part(t, 0.25, w=1.6, h=0.011)]
    P += [Part(tube([(0.078, 1.060, 0.325), (0.092, 1.105, 0.358), (0.088, 1.165, 0.355)], [0.025, 0.021, 0.005], OS).mir(), 0.6, w=0.8, h=0.007, ao=0.4)]
    P += yeux(0.064, 1.183, 0.300, 0.032, iris=None, blanc=0xFF7A2A, tourne=10, paupiere=ORQUE_FONCE, colere=0.5, ferme=0.28)
    P += [Part(ball(0.060, 0.050, 0.060, 0x2A2030).at(0, 1.315, 0.12).u(tube([(0, 1.33, 0.11), (0, 1.44, 0.06), (0, 1.45, -0.05), (0, 1.36, -0.13)], [0.040, 0.050, 0.042, 0.010], 0x2A2030), 0.02), 0.4, w=0.8, h=0.010)]
    P += [Part(torus(0.045, 0.014, OR).at(0, 1.362, 0.095), 0.95, w=0.4, h=0.007)]
    P = P[:1] + lever(P[1:], 14, 1.10, 0.10)
    # pagne et ceinture
    P += [Part(S(c.f).wear(between(0.440, 0.530), 0.026, CUIR, 0.015), 0.35, w=1.2, h=0.013)]
    P += [Part(ball(0.082, 0.074, 0.046, OS).at(0, 0.495, 0.300).u(box(0.042, 0.032, 0.03, 0.014, OS).at(0, 0.430, 0.310), 0.02).cut(ball(0.022, 0.025, 0.04).at(0.030, 0.492, 0.342).mir(), 0.006, NOIR).cut(ball(0.009, 0.014, 0.03).at(0, 0.455, 0.345), 0.003, NOIR), 0.5, w=0.9, h=0.008)]
    jupe = lathe([(0.05, 0.50), (0.262, 0.485), (0.300, 0.270), (0.262, 0.270), (0.05, 0.36)][::-1], 0.018)
    den = lambda Q: Q * np.column_stack([np.ones(len(Q)), 1 + 0.13 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 6 + 0.6) * smooth(0.46, 0.27, Q[:, 1]), np.ones(len(Q))]).astype(F)
    P += [Part(jupe.warp(den, 0.8).grad(0x6E2A2A, 0xB5432F, 0.25, 0.47), 0.15, w=1.2, h=0.013)]
    # baudrier
    b = S(c.f).off(0.022).inter(S(lambda Q: np.abs((Q[:, 0] * 0.78 + Q[:, 1] * 0.62) - 0.52) - 0.040), 0.012).inter(between(0.52, 1.13), 0.012)
    P += [Part(b.col(CUIR_FONCE), 0.35, w=1.1, h=0.012)]
    for sx, part in ((1, BRAS_G), (-1, BRAS_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.36, 1.03, 0.0))
        br = ball(0.150, 0.150, 0.150, ORQUE).at(0.375, 1.010, 0).u(caps((0.40, 0.95, 0), (0.480, 0.745, 0.03), 0.118, 0.092, ORQUE), 0.06).u(caps((0.480, 0.745, 0.03), (0.500, 0.505, 0.105), 0.092, 0.112, ORQUE), 0.04)
        P += [Part(m(br), 0.25, w=1.3, h=0.014, **k)]
        P += [Part(m(lathe([(0.128, -0.085), (0.140, -0.02), (0.130, 0.085)], 0.018, CUIR).rot(16, 0, 4).at(0.498, 0.550, 0.090)), 0.35, w=0.8, h=0.012, **k)]
        P += [Part(m(cone((0.10, 0, 0), (0.205, 0.01, 0), 0.028, 0.006, ACIER).u(cone((0.09, 0.0, 0.08), (0.16, 0.01, 0.15), 0.026, 0.006, ACIER)).rot(16, 0, 4).at(0.498, 0.560, 0.092)), 0.95, w=0.6, h=0.009, **k)]
        P += [Part(m(poing(0.512, 0.405, 0.135, 0.128, ORQUE)), 0.25, w=1.2, h=0.012, **k)]
    k = dict(part=BRAS_G, pivot=(0.36, 1.03, 0.0))
    ep = ball(0.200, 0.165, 0.200).inter(half((0, -1, 0), 0.02), 0.02).rot(0, 0, -22).at(0.375, 1.075, 0)
    P += [Part(ep.grad(ACIER_FONCE, ACIER, 0.98, 1.22), 0.9, w=1.0, h=0.013, **k)]
    P += [Part(torus(0.196, 0.021, CUIR_FONCE).at(0, -0.012, 0).rot(0, 0, -22).at(0.375, 1.075, 0), 0.3, w=0.8, h=0.011, **k)]
    P += [Part(cone((0.36, 1.20, 0), (0.44, 1.415, 0), 0.052, 0.008).u(cone((0.48, 1.13, 0), (0.655, 1.260, 0), 0.046, 0.008)).col(OS), 0.6, w=0.8, h=0.010, **k)]
    # tronc clouté cerclé de fer
    k = dict(part=BRAS_D, pivot=(-0.36, 1.03, 0.0))
    g = lambda v: v.rot(38, 0, -10).at(-0.512, 0.405, 0.165)
    tr = tube([(0, -0.24, 0), (0, 0.05, 0), (0.015, 0.40, 0), (0, 0.80, 0.02)], [0.050, 0.052, 0.112, 0.150])
    tr = S(lambda Q, f=tr.f: f(Q) - 0.006 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 7 + 9 * Q[:, 1]) * smooth(0.1, 0.4, Q[:, 1])).cut(caps((0, 0.93, 0.02), (0, 1.2, 0.02), 0.095, 0.10), 0.025, BOIS_CLAIR)
    P += [Part(g(tr.grad(BOIS_FONCE, BOIS, 0.0, 0.7)) if False else g(tr.paint(lambda Q, c_: np.where((c_ == lin(0xffffff)[None]).all(1)[:, None], mix(lin(BOIS_FONCE)[None], lin(BOIS)[None], smooth(0.0, 0.75, Q[:, 1])), c_))), 0.25, w=1.4, h=0.014, **k)]
    P += [Part(g(lathe([(0.150, 0.50), (0.158, 0.60)], 0.012).u(lathe([(0.172, 0.72), (0.176, 0.81)], 0.012)).col(ACIER)), 0.9, w=0.9, h=0.011, **k)]
    pt = union(*[cone((0.10 * np.sin(a), y, 0.10 * np.cos(a)), (0.265 * np.sin(a), y + 0.03, 0.265 * np.cos(a)), 0.038, 0.007) for a, y in ((0.4, 0.66), (1.9, 0.68), (3.3, 0.65), (4.9, 0.67), (1.1, 0.46), (2.7, 0.44), (4.2, 0.47), (5.7, 0.45))])
    P += [Part(g(pt.col(OS)), 0.6, w=1.0, h=0.010, **k)]
    for sx, part in ((1, JAMBE_G), (-1, JAMBE_D)):
        m = lambda v: v if sx > 0 else v.flip()
        k = dict(part=part, pivot=(sx * 0.155, 0.42, 0.0))
        P += [Part(m(caps((0.155, 0.40, 0), (0.180, 0.15, -0.01), 0.125, 0.100, ORQUE).u(ball(0.100, 0.070, 0.135, ORQUE).at(0.190, 0.055, 0.045), 0.05).u(union(*[ball(0.036, 0.040, 0.045, ORQUE).at(0.190 + a, 0.040, 0.168 - abs(a) * 0.4) for a in (-0.062, 0, 0.062)]), 0.02).inter(half((0, -1, 0), 0), 0.012)), 0.25, w=1.0, h=0.013, **k)]
        P += [Part(m(union(*[cone((0.190 + a, 0.040, 0.190 - abs(a) * 0.4), (0.190 + a, 0.024, 0.228 - abs(a) * 0.4), 0.020, 0.006) for a in (-0.062, 0, 0.062)]).col(OS)), 0.5, w=0.4, h=0.008, **k)]
        P += [Part(m(lathe([(0.108, 0.13), (0.116, 0.19), (0.114, 0.25)], 0.016, CUIR).at(0.176, 0, -0.008)), 0.3, w=0.7, h=0.012, **k)]
    return dict(parts=P, tris=12000, build=dict(lim=((-1.2, -0.1, -1.0), (1.2, 2.0, 1.4))))
