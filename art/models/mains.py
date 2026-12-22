"""
Mains de la vue à la première personne : poing fermé sur un manche, main libre et avant-bras, une tenue par arme de héros.

Main droite ; le jeu fait la gauche par symétrie. Poing : le manche suit l'axe y, l'avant est vers +z (repère des armes,
voir armes.py). Main libre : la paume regarde le sol, les doigts partent vers +z, le pouce vers +x.
Avant-bras : modèle à part, du poignet (l'origine) au coude (vers -z) ; le jeu l'oriente vers l'épaule quand la main bouge.
Articulation du poignet, dans le repère de chaque main : POIGNET (reprise dans render/Hands.ts).
"""
from ..lib.sculpt import *
from ..lib.palette import *
from ..lib.figure import *

MAIN = dict(ground=False, grade=(1.0, 0.1), clamp0=False, portee=0.34, lim=((-0.5, -0.5, -0.95), (0.5, 0.5, 0.45)))
POIGNET = dict(poing=(-0.042, -0.018, -0.104), libre=(0, -0.002, -0.015))
LONG = -0.85  # l'avant-bras sort toujours de l'écran avant le coude
VIOLET, VIOLET_CLAIR, SUAIRE, SARCELLE, LAITON = 0x6F3CC0, 0xA878F0, 0x3E2C52, 0x1F8F86, 0xC77B3A


def manchon(prof, ep, c):
    """fourreau tourné autour de l'avant-bras, ouvert aux deux bouts : prof = [(rayon, y)…] du poignet vers le coude"""
    ext = [(r, y) for r, y in prof]
    return lathe(ext + [(r - ep, y) for r, y in ext[::-1]], ep * 0.45, c)


# ------------------------------------------------------------ mains nues : (paume, [doigts…, pouce])

def poing():
    ys = [0.052, 0.018, -0.016, -0.048]
    paume = box(0.026, 0.062, 0.052, 0.024).at(-0.046, 0.002, -0.014)
    for y in ys: paume = paume.u(ball(0.023, 0.0185, 0.024).at(-0.050, y, 0.032), 0.016)
    paume = paume.u(caps((-0.044, -0.002, -0.045), (-0.042, -0.018, -0.110), 0.041, 0.036), 0.03)
    paume = paume.u(ball(0.030, 0.028, 0.036).at(-0.022, 0.032, -0.056), 0.03)
    d = []
    for k, y in enumerate(ys):
        r = [0.0205, 0.0212, 0.0205, 0.0180][k]
        dy = 0.004 * (1.5 - k)
        d += [tube([(-0.050, y, 0.034), (-0.020, y + dy * 0.4, 0.066), (0.024, y + dy, 0.062), (0.050, y + dy, 0.026), (0.045, y + dy, -0.010), (0.026, y + dy, -0.026)], [r, r * 1.04, r, r * 0.96, r * 0.90, r * 0.72])]
    pouce = tube([(-0.026, 0.030, -0.062), (0.014, 0.060, -0.066), (0.050, 0.074, -0.034), (0.060, 0.074, 0.006)], [0.027, 0.0245, 0.0225, 0.0165])
    return paume, d + [pouce]


def libre():
    paume = box(0.047, 0.021, 0.050, 0.020).at(0, 0, 0.060).u(caps((0, -0.001, 0.030), (0, -0.002, -0.020), 0.036, 0.035), 0.03)
    xs = [0.036, 0.012, -0.012, -0.035]
    for x in xs: paume = paume.u(ball(0.020, 0.020, 0.021).at(x, 0.004, 0.104), 0.014)
    paume = paume.u(ball(0.028, 0.022, 0.034).at(0.034, -0.008, 0.040), 0.025)
    d = []
    for k, x in enumerate(xs):
        l = [0.92, 1.05, 0.98, 0.80][k]
        c = 1.0 + 0.14 * k
        d += [tube([(x, 0.004, 0.102), (x * 1.08, 0.007, 0.102 + 0.036 * l), (x * 1.12, 0.007 - 0.018 * c, 0.102 + 0.066 * l), (x * 1.10, 0.007 - 0.044 * c, 0.102 + 0.082 * l)], [0.0195, 0.0190, 0.0178, 0.0138])]
    pouce = tube([(0.036, -0.006, 0.030), (0.068, -0.008, 0.056), (0.082, -0.016, 0.092), (0.078, -0.026, 0.118)], [0.026, 0.0225, 0.0200, 0.0150])
    return paume, d + [pouce]


# ------------------------------------------------------------ manches et gants

def fondu(vs, k):
    o = vs[0]
    for v in vs[1:]: o = o.u(v, k)
    return o


def main_nue(paume, doigts):
    chair = fondu([paume] + doigts, 0.007).col(PEAU)
    return [Part(chair, 0.14, w=3.4, h=0.0055, skin=True)]


def gant(paume, doigts, c, k=0.006, bout=False):
    """gant de cuir ; `bout` : mitaine, le bout des doigts reste nu"""
    tout = fondu([paume] + doigts, k)
    P = []
    if bout:
        P += [Part(tout.col(PEAU), 0.14, w=2.6, h=0.0055, skin=True)]
        P += [Part(fondu([paume] + doigts[-1:], 0.01).off(0.0045).col(c), 0.3, w=2.0, h=0.0055)]
    else: P += [Part(tout.off(0.002).col(c), 0.3, w=3.2, h=0.0055)]
    return P


def plaques(doigts, c, libre_=False):
    """écailles d'acier sur le dos des doigts"""
    P = []
    for d in doigts[:-1]:
        zone = half((0, -1, 0), -0.004).inter(half((0, 0, -1), -0.092), 0.004) if libre_ else half((0, 0, -1), -0.030).inter(half((1, 0, 0), 0.030), 0.004)
        P += [Part(d.off(0.0065).inter(zone, 0.005).col(c), 0.95, w=0.6, h=0.0055)]
    return P


def main(k, paume, doigts, ouverte):
    """main habillée : gant, mitaine ou peau nue"""
    if k == 1: return gant(paume, doigts, CUIR) + plaques(doigts, ACIER_CLAIR, libre_=ouverte)
    if k == 2: return gant(paume, doigts, CUIR_FONCE, bout=True)
    if k == 3: return gant(paume, doigts, ACIER_FONCE) + plaques(doigts, ACIER_CLAIR, libre_=ouverte)
    if k == 6: return gant(paume, doigts, CUIR_FONCE, k=0.008)
    return main_nue(paume, doigts)


def avant_bras(k):
    a = lambda v: v.rot(90, 0, 0)  # décrit debout, le coude en bas
    P = []
    bras = lambda c, r0=0.044, r1=0.064: caps((0, 0.0, 0), (0, LONG, 0), r0, r1 + 0.012, c)
    if k == 1:  # épéiste : manche bleue, crispin d'acier liseré d'or
        P += [Part(a(bras(BLEU)).grad(BLEU_NUIT, BLEU, -0.25, 0.0), 0.12, w=1.0, h=0.008)]
        cr = manchon([(0.050, -0.012), (0.057, -0.060), (0.072, -0.130), (0.092, -0.196)], 0.012, ACIER)
        P += [Part(a(cr.paint(lambda Q, c: mix(lin(ACIER_CLAIR)[None], c, smooth(-0.02, -0.14, Q[:, 1])))), 0.95, w=1.8, h=0.007)]
        P += [Part(a(torus(0.091, 0.0085, OR).at(0, -0.196, 0).u(torus(0.052, 0.0075, OR).at(0, -0.014, 0))), 0.95, w=1.0, h=0.006)]
        P += [Part(a(ball(0.0095, c=OR_CLAIR).at(0, -0.105, 0.070).ring(6)), 0.95, w=0.5, h=0.005)]
    elif k == 7:  # aventurier : chemise retroussée, bracelet de cuir
        P += [Part(a(bras(PEAU, 0.041, 0.054)), 0.14, w=1.0, h=0.008, skin=True)]
        P += [Part(a(manchon([(0.049, -0.030), (0.053, -0.062), (0.054, -0.098)], 0.011, CUIR)), 0.35, w=1.0, h=0.006)]
        P += [Part(a(torus(0.0505, 0.0042, CUIR_CLAIR).at(0, -0.040, 0).u(torus(0.0545, 0.0042, CUIR_CLAIR).at(0, -0.088, 0))), 0.3, w=0.7, h=0.005)]
        P += [Part(a(box(0.017, 0.019, 0.008, 0.005, OR).cut(box(0.009, 0.011, 0.02, 0.003), 0.003).at(0, -0.064, 0.056).rot(0, 150, 0)), 0.95, w=0.4, h=0.005)]
        rou = torus(0.064, 0.020, CREME).at(0, -0.215, 0).u(torus(0.067, 0.019, CREME).at(0, -0.245, 0), 0.010).u(caps((0, -0.25, 0), (0, LONG, 0), 0.068, 0.078, CREME), 0.016)
        P += [Part(a(S(lambda Q, f=rou.f: f(Q) - 0.0025 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 9 + Q[:, 1] * 30)).col(CREME)), 0.08, w=1.3, h=0.008)]
    elif k == 2:  # archer : manche verte, brassard lacé, mitaine
        P += [Part(a(bras(FEUILLE_FONCEE, 0.045, 0.070)), 0.10, w=1.0, h=0.008)]
        br = manchon([(0.050, -0.018), (0.056, -0.080), (0.066, -0.170), (0.073, -0.235)], 0.012, CUIR)
        P += [Part(a(br.paint(lambda Q, c: mix(c, lin(CUIR_CLAIR)[None], 0.6 * smooth(0.02, -0.06, np.abs(Q[:, 1] + 0.125) - 0.07)))), 0.35, w=1.5, h=0.007)]
        P += [Part(a(torus(0.0505, 0.006, OR).at(0, -0.020, 0).u(torus(0.0735, 0.006, OR).at(0, -0.233, 0))), 0.9, w=0.8, h=0.006)]
        lac = [caps((-0.024, -0.05 - 0.042 * i, 0.055 + 0.004 * i), (0.024, -0.085 - 0.042 * i, 0.058 + 0.004 * i), 0.0045, c=CREME).mir() for i in range(4)]
        P += [Part(a(fondu(lac, 0.002).rot(0, 160, 0)), 0.1, w=0.7, h=0.005)]
        P += [Part(a(box(0.020, 0.055, 0.006, 0.005, FEUILLE).rot(6, 0, 0).at(0, -0.130, 0.067).rot(0, -30, 0)), 0.2, w=0.4, h=0.005)]
    elif k == 3:  # gardien : gantelet de plates
        P += [Part(a(bras(GRIS_TISSU, 0.045, 0.066)), 0.12, w=0.8, h=0.008)]
        for i, (r0, r1, y) in enumerate([(0.054, 0.066, -0.010), (0.064, 0.078, -0.082), (0.074, 0.096, -0.154)]):
            P += [Part(a(manchon([(r0, y), (r0 + 0.007, y - 0.038), (r1, y - 0.088)], 0.013, ACIER).grad(ACIER_FONCE, ACIER, -0.3, 0.02)), 0.95, w=1.2, h=0.007)]
            P += [Part(a(torus(r1 - 0.002, 0.0075, OR).at(0, y - 0.088, 0)), 0.95, w=0.7, h=0.006)]
        P += [Part(a(ball(0.018, 0.018, 0.012, 0x4FB4FF).at(0, -0.120, 0.082).rot(0, 160, 0)), 1.0, emis=0.4, w=0.4, h=0.005)]
    elif k == 4:  # mage : large manche violette bordée d'or, main nue
        P += [Part(a(bras(PEAU, 0.039, 0.046)), 0.14, w=0.6, h=0.008, skin=True)]
        ma = manchon([(0.128, -0.055), (0.112, -0.130), (0.098, -0.240), (0.094, LONG)], 0.012, VIOLET)
        pli = lambda Q: Q * np.column_stack([1 + 0.05 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 7) * smooth(-0.36, -0.08, Q[:, 1])] * 3).astype(F)
        ma = S(ma.f).warp(pli, 0.9)
        P += [Part(a(ma.grad(VIOLET, VIOLET_CLAIR, -0.30, -0.05)), 0.12, w=2.0, h=0.008)]
        P += [Part(a(S(torus(0.128, 0.012).at(0, -0.057, 0).f).warp(pli, 0.9).col(OR)), 0.9, w=1.1, h=0.007)]
        P += [Part(a(torus(0.0425, 0.006, OR).at(0, -0.022, 0)), 0.95, w=0.5, h=0.005), Part(a(ball(0.012, c=0xC9A2FF).at(0, -0.022, 0.046).rot(0, 150, 0)), 1.0, emis=0.6, w=0.3, h=0.005)]
    elif k == 5:  # nécromancien : manche en lambeaux, bandelettes, bracelet d'os
        P += [Part(a(bras(PEAU, 0.039, 0.048)), 0.14, w=0.6, h=0.008, skin=True)]
        band = fondu([torus(0.0435 + 0.0008 * i, 0.0075, LIN).rot(9 if i % 2 else -7, 0, 6).at(0, -0.012 - 0.021 * i, 0) for i in range(4)], 0.005)
        P += [Part(a(band), 0.06, w=1.1, h=0.0055)]
        dent = lambda Q: 0.018 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 8) + 0.012 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 3 + 1)
        su = manchon([(0.112, -0.085), (0.098, -0.160), (0.090, -0.280), (0.086, LONG)], 0.011, SUAIRE)
        su = S(lambda Q, f=su.f: np.maximum(f(Q), (Q[:, 1] + 0.120 + dent(Q)) * 0.7))
        P += [Part(a(su.grad(SUAIRE, 0x6A4C8C, -0.34, -0.10)), 0.10, w=1.9, h=0.0075)]
        P += [Part(a(ball(0.011, 0.018, 0.012, OS).at(0, -0.102, 0.052).ring(9)), 0.35, w=1.0, h=0.0055)]
        P += [Part(a(ball(0.021, 0.022, 0.019, OS).cut(ball(0.007, c=NOIR).at(0.009, 0.001, 0.015).mir(), 0.002, NOIR).at(0, -0.100, 0.060).rot(0, 155, 0)), 0.35, w=0.5, h=0.004)]
    elif k == 6:  # artificier : gros gant, cercle de laiton, manche sarcelle
        P += [Part(a(bras(SARCELLE, 0.046, 0.072)), 0.12, w=0.9, h=0.008)]
        cu = manchon([(0.052, -0.014), (0.062, -0.070), (0.080, -0.140), (0.090, -0.180)], 0.016, CUIR_CLAIR)
        P += [Part(a(cu), 0.3, w=1.5, h=0.007)]
        P += [Part(a(torus(0.089, 0.011, LAITON).at(0, -0.178, 0).u(torus(0.054, 0.009, LAITON).at(0, -0.018, 0))), 0.95, w=1.0, h=0.006)]
        P += [Part(a(ball(0.010, c=OR_CLAIR).at(0, -0.130, 0.083).ring(8)), 0.95, w=0.6, h=0.005)]
        roue = cyl(0.026, 0.008, 0.003, c=LAITON).u(box(0.006, 0.008, 0.033, 0.003, LAITON).ring(8), 0.003).rot(90, 0, 0)
        P += [Part(a(roue.at(0, -0.085, 0.074).rot(0, 160, 0)), 0.95, w=0.6, h=0.0045)]
    return dict(parts=P, tris=4200, build=MAIN)


def fermee(k):
    p, d = poing()
    return dict(parts=main(k, p, d, False), tris=3000, build=MAIN)


def ouverte(k):
    p, d = libre()
    return dict(parts=main(k, p, d, True), tris=3000, build=MAIN)


def arc():
    """l'arc de près, sans sa corde : le jeu la tend entre les pointes et la main"""
    from .armes import arme2
    d = arme2()
    return dict(parts=d['parts'][:-1], tris=5200, build=dict(MAIN, portee=0.4, lim=((-0.7, -0.7, -0.7), (0.7, 0.7, 0.7))))


def bouclier():
    """le bouclier du gardien vu de derrière : planches, traverse et sangles de cuir où passe le bras"""
    from .armes import bouclier as ecu
    P = ecu()
    bombe = lambda Q: Q + np.column_stack([0 * Q[:, 0], 0 * Q[:, 0], 1.1 * (Q[:, 0] ** 2 + 0.4 * Q[:, 1] ** 2)]).astype(F)
    e = [(0, -0.36), (0.16, -0.20), (0.245, 0.02), (0.250, 0.24), (0.0, 0.29), (-0.250, 0.24), (-0.245, 0.02), (-0.16, -0.20)]
    dos = slab([(x * 0.88, y * 0.89) for x, y in e], 0.010, 0.006, BOIS, e=0.08)
    rainure = lambda Q: np.abs((Q[:, 0] + 0.2125) % 0.085 - 0.0425) - 0.0425
    dos = S(lambda Q, f=dos.f: f(Q) + 0.007 * smooth(-0.007, 0.0, rainure(Q)))
    veine = lambda Q: 0.5 + 0.5 * np.sin(Q[:, 0] * 260 + 5 * np.sin(Q[:, 1] * 14 + np.floor((Q[:, 0] + 0.2125) / 0.085) * 2.1))
    dos = dos.col(BOIS).paint(lambda Q, c: mix(lin(BOIS_FONCE)[None], mix(lin(BOIS)[None], lin(BOIS_CLAIR)[None], 0.55 * veine(Q)), smooth(0.0, -0.008, rainure(Q))))
    pose = lambda v: v.warp(bombe, 0.85).rot(0, 90, 0)
    P += [Part(pose(dos.at(0, 0, -0.030)), 0.2, w=2.2, h=0.007)]
    P += [Part(pose(box(0.205, 0.030, 0.012, 0.010, CUIR).at(0, 0.130, -0.048)), 0.3, w=1.0, h=0.007)]
    P += [Part(pose(box(0.170, 0.026, 0.012, 0.010, CUIR).at(0, -0.110, -0.048)), 0.3, w=0.9, h=0.007)]
    clous = union(*[ball(0.012, 0.012, 0.008, OR_CLAIR).at(x, y, -0.062) for y, l in ((0.130, 0.18), (-0.110, 0.145)) for x in (-l, 0, l)])
    P += [Part(pose(clous), 0.95, w=0.7, h=0.005)]
    return dict(parts=[Part(p.vol.at(0.07, 0.06, 0.03), p.gloss, w=p.w, h=p.h) for p in P], tris=6500, build=dict(MAIN, portee=0.4, lim=((-0.7, -0.7, -0.7), (0.7, 0.7, 0.7))))


def fleche():
    """flèche encochée : la corde à l'origine, la pointe vers +z"""
    P = [Part(caps((0, 0, 0.0), (0, 0, 0.60), 0.0085, 0.0085, BOIS_CLAIR), 0.3, w=1.0, h=0.0045)]
    P += [Part(ball(0.012, c=CUIR_FONCE).at(0, 0, 0.004), 0.3, w=0.4, h=0.004)]
    fer = slab([(0, 0.075), (0.026, -0.012), (0.008, 0.004), (-0.008, 0.004), (-0.026, -0.012)], 0.0045, 0.0035, ACIER_CLAIR, e=0.006).rot(90, 0, 0)
    P += [Part(fer.at(0, 0, 0.615), 0.95, w=0.9, h=0.004)]
    P += [Part(torus(0.0095, 0.0045, OR).rot(90, 0, 0).at(0, 0, 0.600), 0.95, w=0.5, h=0.004)]
    plume = slab([(0.006, 0.0), (0.032, -0.012), (0.034, 0.070), (0.006, 0.125)], 0.0022, 0.0018, FEUILLE, e=0.006).rot(90, 0, 0)
    P += [Part(fondu([plume.rot(0, 0, a) for a in (90, 210, 330)], 0.001).at(0, 0, 0.030), 0.2, w=1.6, h=0.0038)]
    return dict(parts=P, tris=1500, build=dict(MAIN, portee=0.15, lim=((-0.1, -0.1, -0.1), (0.1, 0.1, 0.8))))
