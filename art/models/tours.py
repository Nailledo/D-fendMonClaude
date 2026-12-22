"""Tours : chaque niveau garde la silhouette du précédent et ajoute un étage, un habitant, de l'or.
Les habitants sont des modèles à part (equipage.py), posés par `hab` et animés par le jeu."""
from ..lib.batir import *

LIM = dict(lim=((-1.6, -0.1, -1.6), (1.6, 4.8, 1.6)))


PORTE = 19


def hab(k, x, y, z, s=1.0, ry=0, c=None, t=0):
    """place d'un habitant : métier (METIERS dans art/crew.ts), taille, orientation, couleur du tissu ; t=1 : tourne avec la machine"""
    d = dict(k=k, x=x, y=y, z=z, s=s)
    if ry: d['ry'] = ry
    if c: d['c'] = c
    if t: d['t'] = 1
    return d


def _porte(z, h=0.44, w=0.19, y=0.0, x=0.0, ry=0.0, bat=False):
    """porte en bois cintrée dans son arc de pierre ; bat : le vantail s'ouvre (partie 19, charnière à gauche)"""
    f = lambda v: v.at(0, y, z).rot(0, ry, 0).at(x, 0, 0)
    arc = lambda r: S(lambda Q: np.where(Q[:, 1] < h - w, np.abs(Q[:, 0]) - r, np.hypot(Q[:, 0], Q[:, 1] - (h - w)) - r))
    ep = lambda t: S(lambda Q: np.abs(Q[:, 2]) - t)
    cadre = arc(w + 0.055).inter(ep(0.055), 0.03).cut(arc(w - 0.01), 0.012).inter(half((0, -1, 0), 0.0), 0.01)
    vant = arc(w).inter(ep(0.022), 0.012).inter(half((0, -1, 0), 0.0), 0.01)
    k = dict(part=PORTE, pivot=(x - w, y, z)) if bat else {}
    fond = [Part(f(arc(w).inter(ep(0.010), 0.004).inter(half((0, -1, 0), 0.0), 0.01).at(0, 0, -0.012).col(0x1B1420)), 0.0, w=0.3, h=0.012, ao=0)] if bat else []
    return fond + [Part(f(cadre.col(PIERRE_CLAIRE)), 0.2, w=0.7, h=0.012), Part(f(planches(vant, 0, 0.085).at(0, 0, 0.014 if bat else 0)), 0.25, w=0.7, h=0.010, **k),
            Part(f(ball(0.022, c=OR).at(0.10, h * 0.46, 0.030).u(box(w * 0.92, 0.018, 0.012, 0.008, ACIER_FONCE).at(0, h * 0.30, 0.022)).u(box(w * 0.92, 0.018, 0.012, 0.008, ACIER_FONCE).at(0, h * 0.62, 0.022)).at(0, 0, 0.014 if bat else 0)), 0.8, w=0.5, h=0.008, **k)]


def _fenetre(r, y, ry, k=1.0):
    """petite fenêtre cintrée éclairée"""
    f = lambda v: v.scale(k).at(0, y, r).rot(0, ry, 0)
    v = caps((0, -0.05, 0), (0, 0.05, 0), 0.060)
    return [Part(f(v.off(0.030).inter(S(lambda Q: np.abs(Q[:, 2]) - 0.034), 0.02).col(PIERRE_CLAIRE)), 0.2, w=0.4, h=0.011 * k),
            Part(f(v.inter(S(lambda Q: np.abs(Q[:, 2]) - 0.046), 0.012).grad(0xFFA02E, FENETRE, -0.08, 0.08)), 0.5, emis=0.85, w=0.3, h=0.010 * k, ao=0)]


def _palissade(R, y, h, n, lien=True):
    P = [Part(S(lambda Q, v=caps((0, y, R), (0, y + h, R), TAU * R / n * 0.52, TAU * R / n * 0.46).ring(n): v.f(Q)).paint(lambda Q, c: mix(lin(BOIS)[None], lin(BOIS_CLAIR)[None], np.clip(0.75 * _h(Q, n) + 0.5 * smooth(y + h * 0.6, y + h * 1.2, Q[:, 1]), 0, 1))), 0.2, w=3.0, h=0.012)]
    if lien: P += [Part(torus(R + TAU * R / n * 0.36, 0.022, CUIR_FONCE).at(0, y + h * 0.42, 0), 0.25, w=0.8, h=0.010)]
    return P


def _h(Q, n):
    from ..lib.batir import _hash
    return _hash(np.floor((np.arctan2(Q[:, 0], Q[:, 2]) + np.pi / n) * n / TAU) % n, 5.0)


def _plateau(R, y, e=0.06):
    d = planches(cyl(R, e, 0.02), 0, 0.17).at(0, y, 0)
    cor = tube([(0, y - 0.34, R * 0.68), (0, y - 0.22, R * 0.76), (0, y - 0.05, R * 0.95)], [0.045, 0.055, 0.060], BOIS_FONCE, n=5).ring(8)
    return [Part(d, 0.2, w=1.0, h=0.015), Part(cor, 0.2, w=1.1, h=0.014), Part(torus(R, 0.042, BOIS_FONCE).at(0, y, 0), 0.25, w=0.9, h=0.012)]


def _banniere(z, y, w=0.20, h=0.46, ry=0.0):
    """bannière à la couleur du joueur, frappée d'un cœur d'or"""
    f = lambda v: v.at(0, y, z).rot(0, ry, 0)
    ond = lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.018 * np.sin(Q[:, 1] * 14) * smooth(0, -h, Q[:, 1])]).astype(F)
    t = slab([(-w, 0), (w, 0), (w, -h), (0, -h * 0.78), (-w, -h)], 0.014, 0.010, e=0.02).warp(ond, 0.85)
    c2 = caps((0.036, -h * 0.36, 0), (0, -h * 0.36 - 0.058, 0), 0.040, 0.012).mir()
    return [Part(f(t), 0.1, part=EQUIPE, w=0.8, h=0.010),
            Part(f(S(lambda Q: np.maximum(c2.f(Q * np.array([1, 1, 0], F)), np.abs(Q[:, 2] - 0.012) - 0.014)).col(OR_CLAIR).warp(ond, 0.85)), 0.8, w=0.35, h=0.008),
            Part(f(caps((-w - 0.05, 0.01, 0.0), (w + 0.05, 0.01, 0.0), 0.022, c=BOIS_FONCE).u(ball(0.032, c=OR).at(w + 0.06, 0.01, 0).mir())), 0.4, w=0.5, h=0.009)]


def _socle(r):
    """pierres et touffes au pied : la tour pousse dans le sol au lieu d'y être posée"""
    P = [Part(union(*[rocher(a, a * 0.62, a * 0.85, i).at(r * np.sin(t), a * 0.20, r * np.cos(t)) for i, (t, a) in enumerate(((0.75, 0.16), (1.15, 0.10), (2.5, 0.17), (2.9, 0.11), (4.0, 0.15), (5.3, 0.18), (5.65, 0.10)))]), 0.15, w=1.0, h=0.016)]
    br = union(*[caps((r * np.sin(t + d) * 0.99, 0.0, r * np.cos(t + d) * 0.99), ((r + 0.13) * np.sin(t + d * 2.3), 0.15 + 0.05 * np.cos(d * 9), (r + 0.13) * np.cos(t + d * 2.3)), 0.032, 0.005) for t in (0.95, 2.1, 3.4, 4.6, 5.95) for d in (-0.09, 0.0, 0.09)])
    P += [Part(br.grad(FEUILLE_FONCEE, HERBE_CLAIRE, 0.0, 0.17), 0.1, w=0.9, h=0.011)]
    return P


def _mat(x, y, z, h, w=0.42, part=BALANCE):
    """mât et fanion à la couleur du joueur"""
    fl = slab([(0, 0.13), (w, 0.0), (0, -0.13)], 0.013, 0.010, e=0.03).warp(lambda Q: Q - np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 0.035 * np.sin(Q[:, 0] * 13)]).astype(F), 0.8)
    return [Part(caps((x, y, z), (x, y + h, z), 0.024, 0.018, BOIS_FONCE), 0.3, w=0.4, h=0.010), Part(ball(0.040, c=OR).at(x, y + h + 0.02, z), 0.95, w=0.4, h=0.009), Part(fl.at(x + 0.015, y + h - 0.16, z), 0.1, part=EQUIPE, w=0.5, h=0.010)]


def archers1():
    P = [Part(tour_ronde([(0.0, 0.0), (0.80, 0.0), (0.72, 0.25), (0.62, 0.65), (0.62, 1.05), (0.0, 1.08)], 9, 0.235, 0.034), 0.18, w=2.4, h=0.016)]
    P += _porte(0.69) + _fenetre(0.62, 0.74, 100) + _fenetre(0.62, 0.74, -100)
    P += _plateau(0.84, 1.16) + _palissade(0.80, 1.20, 0.25, 13) + _socle(0.80)
    P += _banniere(0.905, 1.33, 0.17, 0.46)
    P += _mat(-0.52, 1.18, -0.52, 1.28)
    P += [Part(lathe([(0.0, 0), (0.105, 0), (0.125, 0.12), (0.105, 0.24), (0.0, 0.24)], 0.015, BOIS_CLAIR).at(0.48, 1.22, -0.42), 0.2, w=0.4), Part(torus(0.116, 0.012, ACIER_FONCE).at(0.48, 1.40, -0.42), 0.8, w=0.3, h=0.008)]
    P += [Part(union(*[caps((0.45 + i * 0.03, 1.42, -0.42 + (i % 2) * 0.05), (0.42 + i * 0.05, 1.68, -0.45 + (i % 2) * 0.09), 0.016, 0.020) for i in range(4)]).paint(lambda Q, c: mix(lin(BOIS)[None], lin(ROUGE)[None], smooth(1.56, 1.60, Q[:, 1]))), 0.15, w=0.4, h=0.009)]
    return dict(parts=P, tris=9000, build=LIM, meta=dict(muzzleY=1.75, crew=[hab('archer', 0, 1.20, 0.05, 1.22)]))


def archers2():
    P = [Part(tour_ronde([(0.0, 0.0), (0.86, 0.0), (0.77, 0.3), (0.66, 0.85), (0.66, 1.42), (0.76, 1.56), (0.0, 1.60)], 10, 0.245, 0.034), 0.18, w=2.6, h=0.017)]
    P += _porte(0.76, 0.50, 0.21) + _fenetre(0.665, 0.98, 72) + _fenetre(0.665, 0.98, -72) + _fenetre(0.665, 1.02, 180)
    P += [Part(lathe([(0.0, 1.56), (0.86, 1.56), (0.90, 1.62), (0.86, 1.70), (0.0, 1.70)], 0.03, PIERRE_CLAIRE), 0.2, w=0.9)]
    P += [Part(creneaux(0.80, 1.66, 8, 0.36, 0.34, 0.17), 0.2, w=1.6, h=0.016)]
    P += _socle(0.87) + _banniere(0.93, 1.62, 0.19, 0.62)
    P += [Part(torus(0.700, 0.036, OR).at(0, 1.33, 0), 0.9, w=0.7, h=0.012)]
    for a in (52, -52):
        x, z = 0.80 * np.sin(np.radians(a)), 0.80 * np.cos(np.radians(a))
        P += [Part(caps((x * 0.86, 1.12, z * 0.86), (x, 1.24, z), 0.030, 0.040, BOIS_FONCE), 0.3, w=0.3), flamme(x, 1.27, z, 0.052)]
    P += _mat(0, 1.70, -0.30, 1.45, 0.50)
    return dict(parts=P, tris=10500, build=LIM, meta=dict(muzzleY=2.2, crew=[hab('archer', -0.32, 1.70, 0.16, 1.12, -8), hab('archer', 0.34, 1.70, 0.16, 1.12, 8, 'bleu')]))


def archers3():
    P = [Part(tour_ronde([(0.0, 0.0), (0.92, 0.0), (0.82, 0.35), (0.70, 1.0), (0.70, 1.80), (0.84, 2.0), (0.0, 2.04)], 10, 0.265, 0.036), 0.18, w=2.8, h=0.018)]
    P += _porte(0.81, 0.56, 0.23) + _fenetre(0.705, 1.10, 68, 1.1) + _fenetre(0.705, 1.10, -68, 1.1) + _fenetre(0.70, 1.55, 130) + _fenetre(0.70, 1.55, -130)
    P += [Part(lathe([(0.0, 1.98), (0.95, 1.98), (1.00, 2.05), (0.95, 2.14), (0.0, 2.14)], 0.03, PIERRE_CLAIRE), 0.2, w=0.9)]
    P += [Part(creneaux(0.89, 2.10, 9, 0.36, 0.34, 0.18), 0.2, w=1.6, h=0.017)]
    P += [Part(torus(0.745, 0.042, OR).at(0, 1.72, 0), 0.9, w=0.7, h=0.012), Part(torus(0.800, 0.038, OR).at(0, 0.50, 0), 0.9, w=0.7, h=0.012)]
    P += _socle(0.93) + _banniere(1.02, 2.06, 0.22, 0.80)
    for a in (50, -50):
        x, z = 0.86 * np.sin(np.radians(a)), 0.86 * np.cos(np.radians(a))
        P += [Part(caps((x * 0.84, 1.36, z * 0.84), (x, 1.50, z), 0.034, 0.046, BOIS_FONCE), 0.3, w=0.3), flamme(x, 1.53, z, 0.060)]
    # guérite au toit vert à l'arrière
    P += [Part(tour_ronde([(0.0, 2.10), (0.30, 2.10), (0.28, 2.75), (0.0, 2.78)], 6, 0.20, 0.022).at(0, 0, -0.42), 0.18, w=1.0, h=0.015)]
    P += [Part(toit(0.46, 2.72, 0.84, 9, 4).at(0, 0, -0.42), 0.35, w=2.2, h=0.011), Part(ball(0.050, c=OR).at(0, 3.58, -0.42), 0.95, w=0.4)]
    P += [Part(caps((0, 2.38, -0.13), (0, 2.50, -0.13), 0.070).grad(0xFFA02E, FENETRE, 2.3, 2.56), 0.5, emis=0.85, w=0.3, ao=0)]
    return dict(parts=P, tris=12500, build=LIM, meta=dict(muzzleY=2.65, crew=[hab('archer', -0.46, 2.14, 0.14, 1.08, -14), hab('archer', 0, 2.14, 0.42, 1.08, 0, 'rouge'), hab('archer', 0.46, 2.14, 0.14, 1.08, 14, 'bleu')]))


def _maison():
    """le corps de la caserne, commun aux trois premiers niveaux"""
    P = [Part(mur(0.80, 0.20, 0.62, 0.34, 0.20, 0.026), 0.18, w=1.4, h=0.016)]
    P += [Part(box(0.74, 0.30, 0.56, 0.05, CREME).at(0, 0.66, 0).paint(lambda Q, c: c * (0.92 + 0.06 * noise(Q, 9, 2))[:, None]), 0.1, w=1.0, h=0.016)]
    col = union(*[caps((x, 0.36, 0.565), (x, 0.96, 0.565), 0.052) for x in (-0.72, -0.30, 0.30, 0.72)], caps((-0.76, 0.93, 0.57), (0.76, 0.93, 0.57), 0.055), caps((0.35, 0.44, 0.575), (0.67, 0.86, 0.575), 0.038), caps((-0.67, 0.86, 0.575), (-0.35, 0.44, 0.575), 0.038))
    P += [Part(union(col, S(lambda Q: col.f(Q * np.array([1, 1, -1], F)))).col(BOIS_FONCE), 0.25, w=1.6, h=0.014)]
    pig = slab([(-0.50, 0.94), (0.50, 0.94), (0, 1.60)], 0.72, 0.04, e=0.05).rot(0, 90, 0)
    P += [Part(planches(pig, 2, 0.16), 0.2, w=0.8, h=0.016)]
    P += [Part(toit_long(0.94, 0.84, 0.86, 0.94, 7, 4), 0.35, w=3.4, h=0.013)]
    P += [Part(tube([(-0.95, 1.80, 0), (-0.5, 1.755, 0), (0, 1.735, 0), (0.5, 1.755, 0), (0.95, 1.80, 0)], [0.055, 0.050, 0.050, 0.050, 0.055], BOIS_FONCE).u(ball(0.075, c=OR).at(0.97, 1.81, 0).mir()), 0.4, w=1.0, h=0.013)]
    P += _porte(0.615, 0.72, 0.235, bat=True)
    # écu et épées croisées au-dessus de la porte
    from .armes import bouclier, _lame
    for q in bouclier(BLEU, True, 0.62): P += [Part(q.vol.rot(0, -90, 0).rot(-20, 0, 0).at(0, 1.10, 0.83), q.gloss, w=0.7, h=0.009)]
    for s in (-1, 1):
        lame, _ = _lame(0.44, 0.040, 0.0, 0.11, 0.014)
        P += [Part(lame.rot(0, 90, 0).at(0, -0.06, 0).rot(0, 0, 48 * s).rot(-20, 0, 0).at(0, 1.10, 0.80), 0.95, w=0.5, h=0.009)]
    return P


def caserne1():
    P = _maison() + _mat(-0.78, 1.60, 0, 0.62, 0.44) + _socle(0.98)
    # tonneau
    P += [Part(planches(lathe([(0.0, 0), (0.125, 0), (0.155, 0.17), (0.125, 0.34), (0.0, 0.34)], 0.015, soft=4), 0, 0.075).at(-0.88, 0, 0.72), 0.2, w=0.5, h=0.012), Part(torus(0.143, 0.014, ACIER_FONCE).at(-0.88, 0.09, 0.72).u(torus(0.143, 0.014, ACIER_FONCE).at(-0.88, 0.25, 0.72)), 0.8, w=0.4, h=0.009)]
    return dict(parts=P, tris=12500, build=LIM, meta=dict(muzzleY=1.7, crew=[hab('recrue', 0.52, 0, 1.08, 1.0, 78)]))


def mages1():
    T = (0x8E86B8, 0x635A92, 0xB9B2DC)
    P = [Part(tour_ronde([(0.0, 0.0), (0.80, 0.0), (0.68, 0.30), (0.52, 0.85), (0.50, 1.20), (0.68, 1.50), (0.0, 1.54)], 8, 0.24, 0.032, T), 0.2, w=2.4, h=0.016)]
    P += _porte(0.70, 0.46, 0.19) + _fenetre(0.525, 0.92, 80) + _fenetre(0.525, 0.92, -80) + _socle(0.80)
    P += [Part(lathe([(0.0, 1.48), (0.72, 1.48), (0.78, 1.545), (0.72, 1.62), (0.0, 1.62)], 0.03, 0x6A5FA6), 0.25, w=1.0), Part(torus(0.765, 0.036, OR).at(0, 1.55, 0), 0.95, w=0.9, h=0.011)]
    P += [Part(torus(0.56, 0.018).u(torus(0.36, 0.014)).u(ball(0.050, 0.02, 0.050).at(0, 0, 0.46).ring(6), 0.01).at(0, 1.622, 0).col(0x8FF4FF), 0.6, emis=0.9, w=1.0, h=0.009, ao=0)]
    # griffes de pierre recourbées, serties d'une perle
    g = tube([(0, 1.52, 0.62), (0, 1.78, 0.84), (0, 2.08, 0.86), (0, 2.34, 0.68)], [0.085, 0.080, 0.058, 0.016], T[0])
    g = S(g.f).rot(0, 45, 0).ring(4, np.pi / 4) if False else S(g.f).ring(4, np.pi / 4)
    P += [Part(g.grad(T[1], T[2], 1.5, 2.35), 0.25, w=1.3, h=0.013)]
    P += [Part(ball(0.040, c=0x7CF0FF).at(0, 1.84, 0.945).ring(4, np.pi / 4), 1.0, emis=0.9, w=0.6, h=0.009, ao=0)]
    P += _banniere(0.80, 1.50, 0.16, 0.50)
    return dict(parts=P, tris=10000, build=LIM, meta=dict(muzzleY=2.3, crew=[hab('mage', 0, 1.62, 0, 1.15)]))


def _bombarde(y, k=1.0, c0=0x3A4160, c1=0x7F8BB0, bagues=2):
    """plaque tournante, affût et bombarde (partie qui vise), posés à la hauteur y"""
    f = lambda v: v.scale(k).at(0, y, 0)
    P = [Part(planches(cyl(0.80, 0.05, 0.02), 0, 0.19).at(0, y + 0.02, 0), 0.2, part=TETE, w=0.9, h=0.015), Part(torus(0.80, 0.022, ACIER_FONCE).at(0, y + 0.055, 0), 0.7, part=TETE, w=0.6, h=0.012)]
    aff = box(0.075, 0.17, 0.36, 0.05, BOIS).at(0.255, 0.24, -0.02).mir().u(box(0.26, 0.055, 0.30, 0.03, BOIS_FONCE).at(0, 0.12, -0.03), 0.02)
    P += [Part(f(aff.paint(lambda Q, c: mix(c, lin(BOIS_CLAIR)[None], 0.7 * smooth(0.26, 0.42, Q[:, 1])))), 0.25, part=TETE, w=1.1, h=0.014)]
    roue = torus(0.185, 0.040, BOIS_FONCE).rot(0, 0, 90).u(caps((0, -0.17, 0), (0, 0.17, 0), 0.026, c=BOIS).u(caps((0, 0, -0.17), (0, 0, 0.17), 0.026, c=BOIS)), 0.01).u(ball(0.060, c=OR), 0.01).at(0.385, 0.225, 0.04).mir()
    P += [Part(f(roue), 0.4, part=TETE, w=1.3, h=0.012)]
    T = lambda v: f(v.rot(62, 0, 0).at(0, 0.41, -0.05))
    fut = lathe([(0.0, -0.36), (0.14, -0.33), (0.245, -0.20), (0.262, 0.0), (0.225, 0.25), (0.215, 0.42), (0.265, 0.50), (0.270, 0.57), (0.215, 0.60), (0.0, 0.60)], 0.02, soft=4).cut(cyl(0.150, 0.30, 0.02).at(0, 0.52, 0), 0.02, 0x15101C)
    P += [Part(T(fut.paint(lambda Q, c: np.where((c.sum(1) > 2.9)[:, None], mix(lin(c0)[None], lin(c1)[None], smooth(-0.3, 0.5, Q[:, 1])), c))), 0.95, part=CANON_D, w=1.8, h=0.013)]
    b = union(torus(0.262, 0.030).at(0, -0.06, 0), torus(0.232, 0.028).at(0, 0.27, 0), ball(0.060).at(0, -0.40, 0), *([torus(0.285, 0.034).at(0, 0.535, 0), torus(0.250, 0.026).at(0, 0.12, 0)] if bagues > 2 else [])).col(OR)
    P += [Part(T(b), 0.95, part=CANON_D, w=1.0, h=0.011), Part(T(cyl(0.147, 0.02, 0.005, c=0x10121E).at(0, 0.36, 0)), 0.0, part=CANON_D, w=0.4, h=0.011, ao=0)]
    # œil peint : la bombarde a une tête
    P += [Part(T(ball(0.022, 0.06, 0.055, BLANC).at(0.236, 0.13, -0.055).mir()), 0.7, part=CANON_D, w=0.4, h=0.009), Part(T(ball(0.016, 0.028, 0.030, NOIR).at(0.254, 0.150, -0.050).mir()), 0.8, part=CANON_D, w=0.3, h=0.007, ao=0)]
    # mèche, boulets empilés, tonneau de poudre : ils tournent avec la pièce
    P += [Part(union(*[ball(0.085).at(x, y + z0, z) for x, z0, z in ((-0.60, 0.12, -0.06), (-0.60, 0.12, 0.12), (-0.60, 0.26, 0.03))]).col(0x343A52), 0.9, part=TETE, w=0.8, h=0.013)]
    P += [Part(planches(lathe([(0.0, 0.0), (0.095, 0.0), (0.120, 0.13), (0.095, 0.26), (0.0, 0.26)], 0.015, soft=4), 0, 0.06, ROUGE_FONCE, ROUGE).at(0.58, y + 0.045, -0.22), 0.25, part=TETE, w=0.5, h=0.012), Part(torus(0.111, 0.012, OR).at(0.58, y + 0.11, -0.22).u(torus(0.111, 0.012, OR).at(0.58, y + 0.24, -0.22)), 0.9, part=TETE, w=0.4, h=0.009)]
    return P


def bombarde1():
    P = [Part(tour_ronde([(0.0, 0.0), (0.98, 0.0), (0.92, 0.25), (0.86, 0.62), (0.90, 0.72), (0.0, 0.74)], 11, 0.24, 0.034), 0.18, w=2.2, h=0.017)]
    P += [Part(torus(0.90, 0.046, BOIS_FONCE).at(0, 0.76, 0), 0.25, w=0.9, h=0.012)]
    sac = ball(0.235, 0.110, 0.125).at(0, 0.86, 0.90).ring(7, 0.0).inter(half((0, 0, 1), 0.62), 0.03)
    P += [Part(sac.grad(0xB08F5E, 0xE9D09B, 0.78, 0.98), 0.1, w=1.2, h=0.015)]
    P += _porte(0.955, 0.44, 0.19) + _socle(1.0) + _bombarde(0.75) + _mat(-0.70, 0.76, -0.62, 1.05, 0.40)
    return dict(parts=P, tris=10500, build=LIM, meta=dict(muzzleY=1.6, crew=[hab('artilleur', 0.12, 0.80, -0.55, 1.02, -8, None, 1)]))
