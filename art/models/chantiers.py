"""Mines, ferme et campements : ce qui rapporte et ce qui soutient. Beaucoup de vie au sol, peu de hauteur."""
from .donjons import *
from .equipage import TISSU
from .tours import _porte, _fenetre, _banniere, _socle, _mat, _palissade
from .donjons import _gemme, _ecu, _ratelier, _or


def _terre(R=1.28, c0=0x9A6B42, c1=0xC99A62):
    """aire de terre battue au bord irrégulier"""
    d = lathe([(0.0, -0.05), (R, -0.05), (R - 0.10, 0.035), (0.0, 0.05)], 0.03)
    return [Part(S(lambda Q: d.f(Q) + 0.05 * noise(Q * np.array([1, 0, 1], F), 3.1, 3), lambda Q: mix(lin(c0)[None], lin(c1)[None], np.clip(0.55 + 0.5 * noise(Q, 5, 9), 0, 1))), 0.05, w=0.9, h=0.022)]


def _lanterne(x, y, z):
    return [Part(caps((x, y + 0.13, z), (x, y + 0.02, z), 0.012, c=ACIER_FONCE).u(cyl(0.050, 0.012, 0.005, c=ACIER_FONCE).at(x, y + 0.045, z)).u(cyl(0.050, 0.012, 0.005, c=ACIER_FONCE).at(x, y - 0.075, z)), 0.7, w=0.35, h=0.009), Part(ball(0.044, 0.055, 0.044).at(x, y - 0.015, z).grad(FLAMME, FLAMME_COEUR, y - 0.06, y + 0.04), 0.4, emis=1.0, w=0.3, h=0.009, ao=0)]


def _filon(pts, c0, c1, r=0.085, emis=0.15):
    return Part(union(*[_gemme(r * 2.6 * k, r * k, c0, c1).rot(rx, ry, 0).at(x, y, z) for x, y, z, k, rx, ry in pts]), 0.95, emis=emis, w=1.4, h=0.012, ao=0.4)


def _mine(n, c0, c1):
    """colline percée d'une galerie boisée ; le wagonnet va et vient, la roue du puits tourne"""
    P = _terre()
    k = 1.0 + 0.07 * n
    col = union(rocher(0.92, 0.98 * k, 0.70, 3).at(0.0, 0.18, -0.50), rocher(0.56, 0.62 * k, 0.50, 5).at(0.66, 0.10, -0.42), rocher(0.54, 0.70 * k, 0.48, 8).at(-0.66, 0.10, -0.46), rocher(0.36, 0.30, 0.34, 9).at(0.98, 0.02, -0.02), rocher(0.32, 0.26, 0.30, 11).at(-0.98, 0.02, 0.00), k=0.10)
    ouv = S(lambda Q: np.maximum(np.where(Q[:, 1] < 0.34, np.abs(Q[:, 0]) - 0.27, np.hypot(Q[:, 0], Q[:, 1] - 0.34) - 0.27), -Q[:, 2] - 0.35))
    col = col.cut(ouv, 0.03, 0x1B1420)
    g0, g1 = lin(MOUSSE), lin(HERBE)
    P += [Part(col.paint(lambda Q, c: np.where((c.sum(1) < 0.06)[:, None], c, mix(c, mix(g0[None], g1[None], smooth(0.7, 1.2, Q[:, 1])), smooth(0.62, 0.92, Q[:, 1] + 0.10 * noise(Q, 4, 2))))), 0.12, w=2.6, h=0.024)]
    # boisage
    bz = 0.20
    P += [Part(planches(union(box(0.060, 0.32, 0.060, 0.02).at(0.30, 0.32, bz).mir(), box(0.42, 0.070, 0.075, 0.02).at(0, 0.69, bz), caps((0.30, 0.44, bz), (0.10, 0.66, bz), 0.035).mir()), 1, 0.30), 0.2, w=1.0, h=0.013)]
    P += _lanterne(0.44, 0.50, bz + 0.10)
    if n > 1: P += _lanterne(-0.44, 0.50, bz + 0.10)
    # rails et wagonnet
    P += [Part(union(*[box(0.21, 0.016, 0.030, 0.01).at(0, 0.052, z) for z in np.arange(0.02, 1.22, 0.17)]).col(BOIS_FONCE), 0.2, w=0.6, h=0.012), Part(box(0.014, 0.016, 0.60, 0.008).at(0.125, 0.080, 0.60).mir().col(ACIER), 0.9, w=0.5, h=0.011)]
    w = lambda v: v.at(0, 0, 0.86); pv = (0, 0.12, 0.05)
    cu = lathe([(0.0, 0.13), (0.135, 0.13), (0.190, 0.34), (0.165, 0.35), (0.12, 0.17), (0.0, 0.17)], 0.015).etire(1.0, 1.0, 1.25)
    P += [Part(w(planches(cu, 0, 0.075)), 0.25, part=WAGONNET, pivot=pv, w=0.9, h=0.012), Part(w(torus(0.185, 0.018, ACIER_FONCE).etire(1.0, 1.0, 1.25).at(0, 0.335, 0).u(cyl(0.055, 0.018, 0.008, c=ACIER_FONCE).rot(0, 0, 90).at(0.145, 0.115, 0.11).mir()).u(cyl(0.055, 0.018, 0.008, c=ACIER_FONCE).rot(0, 0, 90).at(0.145, 0.115, -0.11).mir())), 0.8, part=WAGONNET, pivot=pv, w=0.8, h=0.010)]
    P += [Part(w(union(*[_gemme(0.17, 0.070, c0, c1).rot(a, b, 0).at(x, y, z) for a, b, x, y, z in ((20, 0, 0.05, 0.30, 0.06), (30, 120, -0.06, 0.30, 0.03), (14, 240, 0.01, 0.33, -0.08), (40, 60, 0.06, 0.29, -0.13), (35, 180, -0.05, 0.28, 0.14))])), 0.95, emis=0.15, part=WAGONNET, pivot=pv, w=0.8, h=0.011, ao=0.2)]
    # veines dans la colline, blocs que l'on pioche
    gros = [(0.60, 0.60, -0.04, 1.8, 50, 20), (0.80, 0.50, -0.06, 1.3, 65, 50), (-0.68, 0.58, -0.06, 1.9, 48, -28), (-0.50, 0.76, -0.04, 1.3, 40, 10), (0.05, 0.98 * k, 0.00, 1.6, 40, 0), (0.27, 0.95 * k, -0.02, 1.1, 55, 30), (-0.92, 0.42, -0.10, 1.2, 60, -50)]
    P += [_filon(gros[:(4, 5, 6, 7)[n]], c0, c1)]
    blocs = [(1.02, 0.92)] + ([(-1.02, 0.92)] if n else [])
    for i, (x, z) in enumerate(blocs): P += [Part(rocher(0.24, 0.20, 0.22, 20 + i).at(x, 0.08, z), 0.15, w=0.6, h=0.016), _filon([(x - 0.06, 0.18, z - 0.04, 1.2, 20, 200), (x + 0.08, 0.19, z + 0.05, 1.3, 25, 40), (x, 0.19, z - 0.12, 0.9, 40, 170)], c0, c1, 0.075)]
    if n: # chevalement et grande roue
        P += [Part(union(caps((0.32, 0.75, -0.75), (0.56, 1.92, -0.52), 0.045), caps((0.98, 0.30, -0.70), (0.68, 1.92, -0.52), 0.045), caps((0.44, 0.75, -0.18), (0.56, 1.92, -0.40), 0.045), caps((0.92, 0.40, -0.12), (0.68, 1.92, -0.40), 0.045), caps((0.48, 1.30, -0.32), (0.80, 1.30, -0.30), 0.032)).col(BOIS), 0.2, w=1.0, h=0.014)]
        r = torus(0.27, 0.036).rot(90, 0, 0).u(union(*[caps((0, 0, 0), (0.26 * np.cos(a), 0.26 * np.sin(a), 0), 0.018) for a in np.arange(6) * TAU / 6]), 0.008).u(ball(0.060, 0.060, 0.050), 0.01)
        P += [Part(r.at(0.62, 1.94, -0.36).grad(ACIER_FONCE if n < 3 else 0xB07A2A, ACIER_CLAIR if n < 3 else OR_CLAIR, 1.6, 2.2), 0.85, part=ROUE, pivot=(0.62, 1.94, -0.36), w=1.1, h=0.011)]
    P += _mat(-0.62, 0.72, -0.50, 0.95, 0.40)
    crew = [hab('mineur', 0.48, 0.04, 0.80, 1.02, 78)] + ([hab('mineur', -0.48, 0.04, 0.80, 1.02, -78)] if n else [])
    return P, crew


def mine1():
    P, c = _mine(0, 0xC2582A, 0xFFB070)
    return dict(parts=P, tris=11500, build=LIM, meta=dict(muzzleY=1.5, crew=c))


def mine2():
    P, c = _mine(1, 0x5A6A8E, 0xC6D6F0)
    return dict(parts=P, tris=13000, build=LIM, meta=dict(muzzleY=1.8, crew=c))


def mine3():
    P, c = _mine(2, 0x9FB4D8, 0xFFFFFF)
    P += [Part(planches(box(0.15, 0.10, 0.12, 0.02).at(-0.92, 0.14, 0.42), 0, 0.07), 0.2, w=0.4), _filon([(-0.96, 0.20, 0.42, 0.7, 10, 0), (-0.86, 0.20, 0.45, 0.7, 20, 90), (-0.92, 0.22, 0.36, 0.6, 15, 200)], 0x9FB4D8, 0xFFFFFF, 0.075)]
    return dict(parts=P, tris=13500, build=LIM, meta=dict(muzzleY=1.8, crew=c))


def mine4():
    """mine d'or : filons dorés, coffre débordant"""
    P, c = _mine(3, 0xD98A1C, 0xFFE27A)
    co = box(0.20, 0.10, 0.13, 0.025).at(-0.90, 0.14, 0.44)
    P += [Part(planches(co, 0, 0.09, ROUGE_FONCE, ROUGE), 0.25, w=0.6), Part(S(lambda Q: np.maximum(np.hypot(Q[:, 1] - 0.30, Q[:, 2] - 0.31) - 0.12, np.abs(Q[:, 0] + 0.90) - 0.20)).inter(half((0, 0, 1), 0.36), 0.01).col(ROUGE), 0.25, w=0.4), Part(box(0.022, 0.115, 0.145, 0.012, OR).at(-0.77, 0.14, 0.44).u(box(0.022, 0.115, 0.145, 0.012, OR).at(-1.03, 0.14, 0.44)), 0.95, w=0.5, h=0.011)]
    P += [Part(union(ball(0.185, 0.085, 0.115).at(-0.90, 0.235, 0.44), *[cyl(0.036, 0.009, 0.004).rot(a * 9, a * 40, 0).at(-0.90 + 0.13 * np.sin(a * 2.4), 0.30 - 0.03 * (a % 3), 0.44 + 0.08 * np.cos(a * 2.4)) for a in range(9)], *[cyl(0.036, 0.009, 0.004).at(-0.72 + 0.07 * (a % 3), 0.055, 0.60 + 0.06 * (a // 3)) for a in range(5)], k=0.004).grad(OR, OR_CLAIR, 0.05, 0.32), 1.0, w=1.2, h=0.010, ao=0.4)]
    return dict(parts=P, tris=14500, build=LIM, meta=dict(muzzleY=1.9, crew=c))


def ferme():
    """ferme royale : grange, moulin qui tourne, potager"""
    P = _terre(1.30, 0x7A5230, 0xB07E4A)
    g = lambda v: v.scale(0.80).at(-0.44, 0, -0.42)
    P += [Part(g(planches(box(0.66, 0.42, 0.52, 0.04).at(0, 0.42, 0), 0, 0.13, 0xA8302A, 0xE2583A, 0x6A1A1E)), 0.15, w=1.1, h=0.015), Part(g(planches(slab([(-0.52, 0.80), (0.52, 0.80), (0, 1.36)], 0.64, 0.03, e=0.04).rot(0, 90, 0), 2, 0.13, 0xA8302A, 0xE2583A, 0x6A1A1E)), 0.15, w=0.7, h=0.015)]
    P += [Part(g(toit_long(0.80, 0.72, 0.74, 0.76, 7, 4, 0x8A5A2A, 0xE9C46A)), 0.2, w=2.4, h=0.013)]
    P += [Part(g(union(box(0.20, 0.27, 0.02, 0.01).at(0, 0.27, 0.535), k=0).col(0xF6E7C6)), 0.15, w=0.4), Part(g(union(caps((-0.18, 0.04, 0.56), (0.18, 0.50, 0.56), 0.020), caps((0.18, 0.04, 0.56), (-0.18, 0.50, 0.56), 0.020), caps((-0.20, 0.52, 0.555), (0.20, 0.52, 0.555), 0.024)).col(0xA8302A)), 0.15, w=0.5, h=0.010)]
    # moulin de pierre, ailes de toile
    m = (0.66, -0.40)
    P += [Part(tour_ronde([(0.0, 0.0), (0.40, 0.0), (0.30, 0.55), (0.26, 1.35), (0.0, 1.38)], 7, 0.21, 0.024, IVOIRE).at(m[0], 0, m[1]), 0.18, w=1.4, h=0.015), Part(toit(0.38, 1.32, 0.52, 9, 3, 0x8E2A2A, 0xE2583A).at(m[0], 0, m[1]), 0.3, w=1.4, h=0.011), Part(ball(0.040, c=OR).at(m[0], 1.85, m[1]), 0.95, w=0.3)]
    c = (m[0], 1.28, m[1] + 0.36)
    ai = union(*[slab([(0.02, 0.10), (0.17, 0.12), (0.19, 0.66), (0.02, 0.66)], 0.010, 0.008).rot(0, 0, a) for a in (0, 90, 180, 270)]).col(CREME)
    P += [Part(ai.at(*c), 0.1, part=ROUE, pivot=c, w=1.1, h=0.010, ao=0.3), Part(union(*[caps((0, 0, 0), (0, 0.70, 0), 0.020, 0.014).u(union(*[caps((0, y, 0.012), (0.18, y + 0.01, 0.012), 0.010) for y in (0.14, 0.31, 0.48, 0.64)])).rot(0, 0, a) for a in (0, 90, 180, 270)], ball(0.055)).at(*c).col(BOIS_FONCE), 0.3, part=ROUE, pivot=c, w=1.2, h=0.009, ao=0.3)]
    # rangs de choux et de carottes, meule de foin, barrière
    P += [Part(union(*[ball(0.085, 0.070, 0.085).at(0.62 + 0.21 * i, 0.085, 0.52 + 0.24 * j) for i in range(3) for j in range(3) if i + j < 4]).paint(lambda Q, c: mix(lin(FEUILLE)[None], lin(0xC6EC8A)[None], 0.5 + 0.5 * np.sin(np.arctan2((Q[:, 0] - 0.62 + 0.105) % 0.21 - 0.105, (Q[:, 2] - 0.52 + 0.12) % 0.24 - 0.12) * 6))), 0.15, w=1.2, h=0.012)]
    P += [Part(union(*[box(0.30, 0.030, 0.055, 0.02).at(0.83, 0.03, 0.52 + 0.24 * j) for j in range(3)]).col(0x6B3F25), 0.05, w=0.5, h=0.014)]
    ba = cyl(0.19, 0.17, 0.05).rot(0, 0, 90).at(-0.82, 0.21, 0.42)
    P += [Part(ba.paint(lambda Q, c: mix(lin(0xC98F35)[None], lin(0xFFE08A)[None], 0.5 + 0.5 * np.sin(np.hypot(Q[:, 1] - 0.21, Q[:, 2] - 0.42) * 90))), 0.1, w=0.7, h=0.014)]
    P += [Part(union(*[caps((x, 0, 1.16 - abs(x) * 0.22), (x, 0.26, 1.16 - abs(x) * 0.22), 0.024) for x in (-0.86, -0.56, -0.26)], caps((-0.92, 0.18, 0.96), (-0.20, 0.18, 1.12), 0.018), caps((-0.92, 0.10, 0.96), (-0.20, 0.10, 1.12), 0.018)).col(BOIS_CLAIR), 0.2, w=0.6, h=0.010)]
    P += _mat(-0.92, 0.0, -0.10, 1.45, 0.40)
    return dict(parts=P, tris=14500, build=LIM, meta=dict(muzzleY=1.7, crew=[hab('fermier', 0.10, 0.04, 0.62, 1.06, 78)]))


def _feu(x, z, marmite=True):
    """feu de camp ; marmite pendue à son trépied"""
    P = [Part(union(*[rocher(0.055, 0.045, 0.050, i).at(x + 0.15 * np.sin(a), 0.055, z + 0.15 * np.cos(a)) for i, a in enumerate(np.arange(7) * TAU / 7)]), 0.12, w=0.6, h=0.012), Part(union(*[caps((x + 0.11 * np.sin(a), 0.055, z + 0.11 * np.cos(a)), (x, 0.13, z), 0.022) for a in (0.3, 2.4, 4.5)]).col(0x4A2A1C), 0.1, w=0.3, h=0.010)]
    P += [flamme(x, 0.07, z, 0.066), flamme(x + 0.06, 0.06, z + 0.04, 0.045), flamme(x - 0.055, 0.06, z + 0.03, 0.042)]
    if marmite:
        y = 0.25
        po = lathe([(0.0, y - 0.03), (0.10, y - 0.01), (0.148, y + 0.07), (0.130, y + 0.15), (0.145, y + 0.165), (0.120, y + 0.17), (0.105, y + 0.13), (0.0, y + 0.125)], 0.012)
        P += [Part(po.at(x, 0, z).grad(0x2A2C3E, 0x5E6484, y, y + 0.16), 0.7, w=0.7, h=0.011), Part(cyl(0.112, 0.008, 0.004, c=0xE28A2E).at(x, y + 0.128, z), 0.5, emis=0.15, w=0.3, h=0.010)]
        P += [Part(union(*[caps((x + 0.26 * np.sin(a), 0.03, z + 0.26 * np.cos(a)), (x, 0.74, z), 0.017) for a in (1.2, 3.2, 5.2)]).u(caps((x, 0.72, z), (x, y + 0.17, z), 0.007)).col(BOIS_FONCE), 0.2, w=0.5, h=0.009)]
    return P


def _tente(x, z, ry, k=1.0, c0=0xCFC3A6, c1=CREME, raies=True):
    """tente ronde à auvent, rayée à la couleur du joueur"""
    f = lambda v: v.scale(k).rot(0, ry, 0).at(x, 0, z)
    corps = lathe([(0.0, 0.0), (0.56, 0.0), (0.52, 0.42), (0.60, 0.46), (0.30, 0.86), (0.06, 1.18), (0.0, 1.20)], 0.03)
    pli = lambda Q: np.arctan2(Q[:, 0], Q[:, 2])
    corps = S(lambda Q, v=corps: v.f(Q) - 0.014 * np.abs(np.cos(pli(Q) * 5)))
    ent = slab([(-0.17, -0.1), (0.17, -0.1), (0.05, 0.50), (0, 0.54), (-0.05, 0.50)], 0.30, 0.02).at(0, 0, 0.55)
    a, b = lin(c0), lin(c1)
    corps = corps.cut(ent, 0.015, 0x2A1C22).paint(lambda Q, c: np.where((c.sum(1) < 0.1)[:, None], c, mix(a[None], b[None], smooth(0, 1.1, Q[:, 1]))))
    P = [Part(f(corps), 0.1, w=1.7, h=0.015)]
    if raies:
        ra = lathe([(0.0, 0.40), (0.57, 0.42), (0.63, 0.455), (0.325, 0.86), (0.085, 1.18), (0.0, 1.22)], 0.02).inter(S(lambda Q: 0.10 - np.abs(np.sin(pli(Q) * 2.5)) * np.hypot(Q[:, 0], Q[:, 2]) * 0.55 - 0.02), 0.01)
        P += [Part(f(ra), 0.1, part=EQUIPE, w=1.3, h=0.013)]
    P += [Part(f(ball(0.055, c=OR).at(0, 1.25, 0)), 0.95, w=0.35, h=0.011), Part(f(torus(0.585, 0.018, CUIR_FONCE).at(0, 0.445, 0)), 0.2, w=0.5, h=0.011)]
    P += [Part(f(caps((0, 0.42, 0.60), (0, 0.02, 0.82), 0.011, c=CREME).ring(5, np.pi / 5).u(caps((0, 0.0, 0.82), (0, 0.09, 0.80), 0.022, c=BOIS_FONCE).ring(5, np.pi / 5))), 0.15, w=0.5, h=0.009)]
    return P


def camp1():
    P = _terre() + _tente(-0.42, -0.46, 24, 0.98) + _feu(0.35, 0.45) + _mat(0.62, 0.03, -0.62, 1.75, 0.50)
    P += [Part(caps((-0.62, 0.13, 0.70), (-0.18, 0.13, 0.86), 0.090).grad(BOIS_FONCE, BOIS_CLAIR, 0.04, 0.22), 0.15, w=0.5, h=0.013)]
    P += [Part(planches(box(0.13, 0.11, 0.13, 0.02).rot(0, 20, 0).at(0.90, 0.14, 0.02), 1, 0.08), 0.2, w=0.4), Part(ball(0.15, 0.17, 0.13).at(0.72, 0.18, -0.22).u(torus(0.05, 0.020).at(0.72, 0.325, -0.22), 0.02).grad(0xB08F5E, 0xE9D09B, 0.0, 0.35), 0.1, w=0.4)]
    return dict(parts=P, tris=10500, build=LIM, meta=dict(muzzleY=1.4, crew=[hab('cuistot', 0.40, 0.04, 0.12, 1.02)]))


def _pieux(n0, n1, R=1.12, h=0.62):
    v = union(*[caps((R * np.sin(a), 0, R * np.cos(a)), (R * np.sin(a), h + 0.05 * np.sin(i * 2.3), R * np.cos(a)), 0.075).u(cone((R * np.sin(a), h + 0.05 * np.sin(i * 2.3), R * np.cos(a)), (R * np.sin(a), h + 0.17 + 0.05 * np.sin(i * 2.3), R * np.cos(a)), 0.074, 0.010), 0.01) for i, a in enumerate(np.radians(np.arange(n0, n1, 8.2)))])
    return [Part(v.grad(BOIS_FONCE, BOIS_CLAIR, 0.0, h + 0.15), 0.18, w=1.8, h=0.015), Part(tube([(1.02 * np.sin(a), 0.38, 1.02 * np.cos(a)) for a in np.radians(np.linspace(n0, n1, 7))], 0.022, CUIR_FONCE, n=5), 0.2, w=0.6, h=0.012)]


def camp2():
    P = _terre() + _tente(-0.44, -0.40, 24, 0.94) + _tente(0.52, -0.52, -20, 0.74, 0x9FB0CE, 0xDCE6F6) + _pieux(112, 250) + _feu(0.35, 0.45) + _mat(0.05, 0.03, -0.90, 1.95, 0.52) + _ratelier(-0.86, 0.52, 64)
    return dict(parts=P, tris=13500, build=LIM, meta=dict(muzzleY=1.5, crew=[hab('cuistot', 0.40, 0.04, 0.12, 1.02), hab('garde', -0.36, 0.04, 0.74, 1.0, -10)]))


def camp3():
    P = _terre() + _tente(-0.44, -0.40, 24, 0.94) + _tente(0.52, -0.52, -20, 0.80, 0xC96A5A, 0xF2B8A0) + _pieux(104, 258, 1.14, 0.68) + _feu(0.35, 0.45) + _mat(0.05, 0.03, -0.90, 2.05, 0.56) + _ratelier(-0.98, 0.18, 84)
    # enclume et billot
    P += [Part(cyl(0.12, 0.12, 0.02, c=BOIS_FONCE).at(1.02, 0.14, 0.30), 0.2, w=0.4), Part(box(0.13, 0.035, 0.055, 0.02).at(1.02, 0.36, 0.30).u(box(0.06, 0.05, 0.045, 0.02).at(1.02, 0.30, 0.30), 0.02).u(cone((1.12, 0.36, 0.30), (1.27, 0.375, 0.30), 0.045, 0.012), 0.02).col(0x6E7894), 0.9, w=0.5, h=0.011)]
    return dict(parts=P, tris=14500, build=LIM, meta=dict(muzzleY=1.6, crew=[hab('cuistot', 0.40, 0.04, 0.12, 1.02), hab('recrue', -0.30, 0.04, 0.84, 1.0, -66)]))


def guet():
    """tour de guet : pilotis, plate-forme couverte, guetteur à la longue-vue"""
    P = _terre(1.10)
    pi = lambda y: 0.62 - 0.115 * y
    P += [Part(union(*[caps((pi(0) * sx, 0, pi(0) * sz), (pi(2.0) * sx, 2.02, pi(2.0) * sz), 0.070, 0.060) for sx in (-1, 1) for sz in (-1, 1)]).grad(BOIS_FONCE, BOIS_CLAIR, 0, 2.1), 0.2, w=1.4, h=0.015)]
    tr = []
    for y0, y1 in ((0.30, 1.05), (1.10, 1.85)):
        a, b = pi(y0), pi(y1)
        tr += [caps((-a, y0, a), (b, y1, b), 0.028), caps((a, y0, a), (-b, y1, b), 0.028), caps((-a, y0, -a), (b, y1, -b), 0.028), caps((a, y0, -a), (a - (a - b), y1, b), 0.028), caps((-a, y0, a), (-b, y1, -b), 0.028)]
    P += [Part(union(*tr).col(BOIS), 0.2, w=1.2, h=0.012)]
    y = 2.08
    P += [Part(planches(box(0.66, 0.045, 0.66, 0.02).at(0, y, 0), 0, 0.15), 0.2, w=0.9, h=0.014)]
    ra = lambda h: union(caps((-0.62, h, 0.62), (0.62, h, 0.62), 0.036), caps((-0.62, h, -0.62), (0.62, h, -0.62), 0.036), caps((0.62, h, -0.62), (0.62, h, 0.62), 0.036), caps((-0.62, h, -0.62), (-0.62, h, 0.62), 0.036))
    P += [Part(union(ra(y + 0.30), *[caps((x, y, z), (x, y + 0.30, z), 0.024) for a in (-0.31, 0.0, 0.31) for x, z in ((a, 0.62), (a, -0.62), (0.62, a), (-0.62, a))]).col(BOIS_CLAIR), 0.2, w=1.3, h=0.012)]
    P += [Part(union(*[caps((0.60 * sx, y, 0.60 * sz), (0.60 * sx, y + 1.42, 0.60 * sz), 0.045) for sx in (-1, 1) for sz in (-1, 1)]).col(BOIS_FONCE), 0.2, w=0.9, h=0.013)]
    P += [Part(toit(1.02, y + 1.36, 0.78, 12, 4, VERT_TOIT, VERT_TOIT_CLAIR), 0.3, w=2.4, h=0.013), Part(ball(0.058, c=OR).at(0, y + 2.15, 0), 0.95, w=0.35)]
    # échelle, cloche, feu de veille
    P += [Part(union(caps((0.30, 0, 0.96), (0.30, 2.06, 0.64), 0.026), caps((0.54, 0, 0.96), (0.54, 2.06, 0.64), 0.026), *[caps((0.30, h, 0.96 - h * 0.155), (0.54, h, 0.96 - h * 0.155), 0.018) for h in np.arange(0.18, 2.0, 0.23)]).col(BOIS_CLAIR), 0.2, w=0.9, h=0.011)]
    P += [Part(lathe([(0.0, -0.02), (0.10, -0.10), (0.085, -0.07), (0.060, 0.03), (0.0, 0.055)], 0.012, OR).at(-0.42, y + 1.20, 0.52).u(caps((-0.42, y + 1.25, 0.52), (-0.42, y + 1.38, 0.52), 0.010, c=BOIS_FONCE)), 0.95, w=0.5, h=0.010)]
    P += _feu(-0.65, 0.65, False)
    for q in _banniere(0.70, y - 0.02, 0.19, 0.60): P += [q]
    return dict(parts=P, tris=13500, build=LIM, meta=dict(muzzleY=2.7, crew=[hab('guetteur', 0, y + 0.045, 0.12, 1.12, 0, 'ocre')]))


def commandement():
    """tente de commandement : grand pavillon, tambours de guerre, étendards"""
    P = _terre(1.32) + _tente(0, -0.38, 0, 1.42, 0xB8302E, 0xF07A5A)
    P += [Part(torus(0.845, 0.030, OR).at(0, 0.635, -0.38), 0.95, w=0.9, h=0.012), Part(ball(0.040, c=OR).at(0, 0.575, 0.86).ring(14).at(0, 0, -0.38), 0.95, w=0.9, h=0.011)]
    for x in (-0.98, 0.98): P += _mat(x, 0.03, -0.28, 1.70, 0.44 if x > 0 else 0.44)
    d = (-0.56, 0.98)
    P += [Part(lathe([(0.0, 0.06), (0.19, 0.06), (0.225, 0.20), (0.205, 0.36), (0.0, 0.36)], 0.02).at(d[0], 0, d[1]).col(TISSU), 0.3, part=EQUIPE, w=0.7, h=0.013), Part(torus(0.212, 0.022, OR).at(d[0], 0.355, d[1]).u(torus(0.198, 0.020, OR).at(d[0], 0.070, d[1])), 0.95, w=0.5, h=0.010), Part(cyl(0.200, 0.012, 0.006, c=CREME).at(d[0], 0.368, d[1]), 0.2, w=0.4, h=0.011)]
    # table des cartes
    P += [Part(planches(box(0.24, 0.022, 0.16, 0.01).at(0.86, 0.36, 0.42), 0, 0.08), 0.2, w=0.4), Part(union(*[caps((0.86 + 0.19 * a, 0.03, 0.42 + 0.11 * b), (0.86 + 0.16 * a, 0.35, 0.42 + 0.09 * b), 0.020) for a in (-1, 1) for b in (-1, 1)]).col(BOIS_FONCE), 0.2, w=0.4, h=0.010), Part(box(0.17, 0.006, 0.11, 0.004, CREME).rot(0, 8, 0).at(0.86, 0.388, 0.42).u(caps((0.80, 0.392, 0.40), (0.92, 0.392, 0.46), 0.007, c=ROUGE)), 0.1, w=0.3, h=0.009)]
    return dict(parts=P, tris=13500, build=LIM, meta=dict(muzzleY=2.0, crew=[hab('tambour', -0.56, 0.04, 0.50, 1.0), hab('garde', 0.42, 0.04, 0.88, 1.06, 10)]))

