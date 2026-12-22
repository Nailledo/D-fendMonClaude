"""
Matières de l'interface « carnet d'aventure » : parchemin, étiquettes, planches, cuir et cire.
Tout est calculé (bruit raccordable, reliefs éclairés), rien n'est dessiné à la main.

    ../.venv-art/bin/python papier.py            → packages/client/public/ui/*.webp

Les cadres sont des images à neuf cases (border-image) : les bords se répètent sans raccord visible.
"""
import os, sys
import numpy as np
from PIL import Image

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, '..', 'packages', 'client', 'public', 'ui')
R = np.random.default_rng(7)

lisse = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * t
rvb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def bruit(h, w, py, px, graine=None):
    """bruit de valeur raccordable : py × px cases sur l'image"""
    r = np.random.default_rng(graine) if graine is not None else R
    g = r.random((py, px))
    y, x = np.arange(h) / h * py, np.arange(w) / w * px
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
    a = lambda i, j: g[(yi + i) % py][:, (xi + j) % px]
    return mix(mix(a(0, 0), a(0, 1), fx), mix(a(1, 0), a(1, 1), fx), fy)


def fbm(h, w, py, px, n=4, graine=None):
    s = t = 0
    for k in range(n):
        s = s + bruit(h, w, py << k, px << k, None if graine is None else graine + k) * 0.5 ** k; t += 0.5 ** k
    return s / t


def ligne(n, periodes, amp, graine):
    """contour irrégulier raccordable, en pixels"""
    r = np.random.default_rng(graine); x = np.arange(n) / n * 2 * np.pi; y = np.zeros(n)
    for f, a in periodes: y += a * np.sin(f * x + r.random() * 7) * (0.6 + 0.8 * r.random())
    # quelques accrocs francs
    for _ in range(max(2, n // 90)):
        c, l, p = r.random() * n, 3 + r.random() * 7, 0.4 + r.random()
        d = np.abs((np.arange(n) - c + n / 2) % n - n / 2); y += p * 0.75 * np.clip(1 - d / l, 0, 1)
    return y * amp


def ecrit(nom, c, a=None, q=88):
    c = np.clip(c, 0, 1)
    im = np.dstack([c, a if a is not None else np.ones(c.shape[:2])])
    im = Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    if a is None: im = im.convert('RGB')
    p = os.path.join(SORTIE, nom + '.webp'); im.save(p, quality=q, alpha_quality=92, method=6)
    print(f'{nom:14s} {im.width}×{im.height}  {os.path.getsize(p) / 1024:.0f} Ko')


def papier(h, w, graine, clair='#f3e2ba', moyen='#e9d2a0', tache='#cfae74', force=1.0):
    """parchemin : nappes, fibres, mouchetures ; raccordable"""
    n = fbm(h, w, max(2, h // 170), max(2, w // 170), 4, graine)
    c = mix(rvb(clair), rvb(moyen), lisse(0.38, 0.68, n)[..., None])
    t = fbm(h, w, max(2, h // 120), max(2, w // 120), 5, graine + 20)
    c = mix(c, rvb(tache), (lisse(0.58, 0.80, t) * 0.38 * force)[..., None])
    fibres = bruit(h, w, max(4, h // 3), max(2, w // 46), graine + 40) * 0.6 + bruit(h, w, max(2, h // 40), max(4, w // 3), graine + 41) * 0.4
    grain = bruit(h, w, h // 2, w // 2, graine + 42)
    c = c * (1 + ((fibres - 0.5) * 0.050 + (grain - 0.5) * 0.045)[..., None] * force)
    m = bruit(h, w, h // 5, w // 5, graine + 43)
    return mix(c, rvb('#a87b42'), (lisse(0.965, 1.0, m) * 0.55 * force)[..., None])


def feuille(nom, n, coin, marge, amp, brule, graine, teintes=('#f3e2ba', '#e9d2a0', '#cfae74'), epais=False):
    """cadre à neuf cases : feuille aux bords irréguliers et roussis, ombre portée comprise"""
    y, x = np.mgrid[0:n, 0:n].astype(float); m = n - 2 * coin
    # le contour ne varie que le long de la case du milieu, raccordée sur elle-même
    def bord(g, t):
        L = ligne(m, ((1, .35), (2, .5), (3, .45), (5, .4), (9, .28), (17, .16), (31, .10)), amp, g)
        return L[(t.astype(int) - coin) % m]
    r = coin * 0.42
    dx = np.minimum(x - marge - bord(graine, y), n - 1 - marge - x - bord(graine + 1, y))
    dy = np.minimum(y - marge - bord(graine + 2, x), n - 1 - marge - y - bord(graine + 3, x))
    # coins un peu arrondis et usés
    q = np.hypot(np.maximum(r - dx, 0), np.maximum(r - dy, 0)); d = np.where((dx < r) & (dy < r), r - q, np.minimum(dx, dy))
    a = lisse(-0.8, 0.8, d)
    # papier et roussi raccordés sur la case du milieu : aucune couture quand les bords se répètent
    pli = np.ix_((np.arange(n) - coin) % m, (np.arange(n) - coin) % m)
    c = papier(m, m, graine + 60, *teintes, force=0.55)[pli]; roussi = fbm(m, m, 7, 7, 3, graine + 70)[pli]
    b = brule * (0.55 + 0.9 * roussi)
    c = mix(c, rvb('#b98545'), (0.62 * (1 - lisse(0, 1, d / (b * 1.9))))[..., None])
    c = mix(c, rvb('#6f4319'), (0.80 * (1 - lisse(0, 1, d / (b * 0.62))))[..., None])
    c = mix(c, rvb('#fff3d2'), (0.35 * np.exp(-((d - b * 0.55 - 2) / 1.6) ** 2))[..., None])
    # ombre douce, décalée vers le bas
    from scipy.ndimage import gaussian_filter
    o = np.clip(gaussian_filter(np.roll(a, max(2, int(marge * 0.32)), 0), marge * 0.36) * 0.55, 0, 1) * lisse(0, marge * 0.7, np.minimum(np.minimum(x, y), np.minimum(n - 1 - x, n - 1 - y)))
    A = a + o * (1 - a)
    c = (c * a[..., None] + rvb('#2a1606') * (o * (1 - a))[..., None]) / np.maximum(A, 1e-4)[..., None]
    ecrit(nom, c, A)


def planche(nom, w, h, coin, clair, sombre, tranche, graine):
    """bouton : planche de bois poncée, coins arrondis à la main, tranche visible en bas"""
    from scipy.ndimage import gaussian_filter
    s = 2; W, H, C = w * s, h * s, coin * s; y, x = np.mgrid[0:H, 0:W].astype(float)
    e = 7 * s; m = 6 * s  # épaisseur de la tranche, marge d'ombre
    def corps(haut, bas, g):
        i = lambda k, t, N: ligne(N, ((1, .5), (2, .5), (3, .4), (6, .25)), 1.3 * s, k)[t.astype(int)]
        dx = np.minimum(x - m - i(g, y, H), W - 1 - m - x - i(g + 1, y, H)); dy = np.minimum(y - haut - i(g + 2, x, W), bas - y - i(g + 3, x, W)); r = C * 0.62
        return np.where((dx < r) & (dy < r), r - np.hypot(np.maximum(r - dx, 0), np.maximum(r - dy, 0)), np.minimum(dx, dy))
    dessus, tout = corps(m, H - 1 - m - e, graine), corps(m + 2, H - 1 - m, graine)
    # veines : bandes étirées dans la longueur, ondulées autour d'un nœud
    u = y / H * 9 + (fbm(H, W, 2, 3, 3, graine + 5) - 0.5) * 3.4
    v = 0.5 + 0.5 * np.sin(u * 2 * np.pi * 0.9) * 0.6 + (bruit(H, W, H // 3, 5, graine + 6) - 0.5) * 0.5
    c = mix(rvb(clair), rvb(sombre), (0.10 + 0.34 * lisse(0.35, 0.95, v))[..., None])
    c = c * (1 + 0.10 * (1 - y / H * 2)[..., None]) * (1 + (bruit(H, W, H // 2, W // 2, graine + 8)[..., None] - 0.5) * 0.05)
    c = mix(c, np.ones(3), (0.52 * np.exp(-((dessus - 3.2 * s) / (1.1 * s)) ** 2) * lisse(H * .55, H * .15, y))[..., None])
    c = mix(c, rvb(tranche), (0.78 * (1 - lisse(0, 2.3 * s, dessus)))[..., None])
    f = rvb(tranche) * (0.78 + 0.30 * bruit(H, W, 6, W // 9, graine + 9)[..., None]); at, ad = lisse(-1, 1, tout), lisse(-1, 1, dessus)
    c = mix(f, c, ad[..., None]); a = np.maximum(at, ad)
    o = gaussian_filter(np.roll(a, 3 * s, 0), 2.6 * s) * 0.42 * lisse(0, m * 0.8, np.minimum(np.minimum(x, y), np.minimum(W - 1 - x, H - 1 - y)))
    A = a + o * (1 - a); c = (c * a[..., None] + rvb('#2a1606') * (o * (1 - a))[..., None]) / np.maximum(A, 1e-4)[..., None]
    P = np.dstack([c * A[..., None], A]).reshape(h, s, w, s, 4).mean((1, 3)); A = P[..., 3]
    ecrit(nom, P[..., :3] / np.maximum(A, 1e-4)[..., None], A, 90)


def relief(z, k=1.0):
    """éclairage d'un relief : lumière en haut à gauche"""
    gy, gx = np.gradient(z); n = np.dstack([-gx * k, -gy * k, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array([-0.5, -0.65, 0.62]); l /= np.linalg.norm(l); h = l + [0, 0, 1]; h /= np.linalg.norm(h)
    return np.clip(n @ l, 0, 1), np.clip(n @ h, 0, 1)


def rond(nom, base, fonce, graine, cire=False, n=132):
    """pastille : cuir cousu, ou sceau de cire au bord coulé"""
    from scipy.ndimage import gaussian_filter
    s = 3; N = n * s; y, x = np.mgrid[0:N, 0:N] - (N - 1) / 2.0; y = y + 2.0 * s; r = np.hypot(x, y); th = np.arctan2(y, x); R0 = N * 0.44
    rg = np.random.default_rng(graine)
    if cire:
        B = sum(a * np.sin(f * th + rg.random() * 7) for f, a in ((2, .012), (3, .022), (5, .020), (7, .012), (11, .006))) * N
        d = R0 - N * 0.012 + B - r; creux = N * 0.335 - r
        z = np.minimum(1, np.maximum(d, 0) / (N * 0.075)); z = np.sqrt(1 - (1 - z) ** 2) * N * 0.050
        z -= lisse(-N * 0.012, N * 0.014, creux) * N * 0.022
        z += (fbm(N, N, 4, 4, 3, graine) - 0.5) * N * 0.016
    else:
        d = R0 - r; z = np.minimum(1, np.maximum(d, 0) / (N * 0.055)); z = np.sqrt(1 - (1 - z) ** 2) * N * 0.030
        cr = fbm(N, N, 22, 22, 3, graine); z += (cr - 0.5) * N * 0.0085
        # couture : points clairs dans un sillon
        k = 26; dr = (r - N * 0.375) / (N * 0.0105); at = np.abs(((th / (2 * np.pi) * k) % 1) - 0.5)
        sillon = np.exp(-dr ** 2 * 0.5); fil = np.exp(-(dr / 0.85) ** 4) * lisse(0.36, 0.29, at); z += -sillon * N * 0.008 + fil * N * 0.014
    z = gaussian_filter(z, s * (0.9 if cire else 0.55)); l, h = relief(z, 1.15)
    t = lisse(0.2, 0.8, fbm(N, N, 5, 5, 3, graine + 9)); c = mix(rvb(base), rvb(fonce), (0.25 + 0.45 * t if not cire else 0.15 + 0.25 * t)[..., None])
    if not cire: c = mix(c, rvb('#f6dfae'), (fil * 0.92)[..., None]); c = c * (1 + 0.12 * (-y / N * 2))[..., None]
    c = c * (0.42 + 0.80 * l)[..., None] + np.array([1, .95, .85]) * ((h ** (34 if cire else 14)) * (0.55 if cire else 0.10))[..., None]
    a = lisse(-s * .8, s * .8, d); o = gaussian_filter(np.roll(a, int(N * 0.03), 0), N * 0.022) * 0.55
    A = a + o * (1 - a); c = (np.clip(c, 0, 1) * a[..., None] + rvb('#2a1606') * (o * (1 - a))[..., None]) / np.maximum(A, 1e-4)[..., None]
    P = np.dstack([c * A[..., None], A]).reshape(n, s, n, s, 4).mean((1, 3)); A = P[..., 3]
    ecrit(nom, P[..., :3] / np.maximum(A, 1e-4)[..., None], A, 90)


def trait(nom, w=900, h=20):
    """trait de plume : plein au milieu, délié aux bouts, encre qui manque par endroits"""
    y, x = np.mgrid[0:h, 0:w].astype(float); t = x / w
    c = h / 2 + 1.6 * np.sin(t * 9.0) + 0.9 * np.sin(t * 23 + 1); e = (1.1 + 1.5 * np.sin(np.pi * t) ** 0.6) * (0.8 + 0.4 * bruit(h, w, 1, 40, 5))
    a = lisse(0.8, -0.5, np.abs(y - c) - e) * lisse(0, 0.02, t) * lisse(1, 0.98, t) * (0.62 + 0.38 * lisse(0.2, 0.5, bruit(h, w, 7, 220, 6)))
    ecrit(nom, np.ones((h, w, 3)) * rvb('#5b3817'), a * 0.85)


if __name__ == '__main__':
    os.makedirs(SORTIE, exist_ok=True)
    ecrit('papier', papier(512, 512, 11), q=80)
    ecrit('kraft', papier(384, 384, 31, '#d9b67d', '#cba266', '#a97a42', 0.9), q=80)
    feuille('feuille', 720, 96, 34, 9, 19, 100)
    feuille('etiquette', 300, 60, 20, 4.2, 9, 200, ('#f7e8c4', '#eed9aa', '#d9bb84'))
    feuille('etiquette-kraft', 300, 60, 20, 4.2, 9, 300, ('#dcb981', '#cfa86c', '#ab7c44'))
    planche('bouton-or', 300, 96, 30, '#ffd873', '#e09a2c', '#8a4c12', 400)
    planche('bouton-clair', 300, 96, 30, '#f3dcaa', '#d3ad70', '#8f6231', 410)
    planche('bouton-rouge', 300, 96, 30, '#e0644c', '#a93a2c', '#5e1a14', 420)
    planche('bouton-vert', 300, 96, 30, '#9cc262', '#5f8b38', '#34511c', 430)
    rond('cuir', '#c08a4e', '#94602c', 500)
    rond('cuir-sombre', '#7d5230', '#553419', 510)
    rond('sceau-rouge', '#c92f2a', '#8e1a1c', 520, True)
    rond('sceau-ocre', '#c98a34', '#93591b', 530, True)
    rond('sceau-gris', '#8d7a63', '#64543f', 540, True)
    trait('trait')
