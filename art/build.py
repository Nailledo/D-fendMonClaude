"""
Construit les modèles du jeu : python art/build.py [clé…] [--sortie dossier] [--apercu]
Sans clé : tous les modèles. Un processus par modèle (paramètre -j).
"""
import json
import os
import subprocess
import sys
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
SORTIE = os.path.join(os.path.dirname(ICI), 'packages', 'client', 'public', 'models')


# taille à l'écran : la caméra est haute, les unités sont grossies pour rester lisibles
ECHELLES = {'enemy': 1.16, 'soldier': 1.14, 'hero': 1.08, 'weapon': 1.08, 'tower': 1.14}


def catalogue():
    from art.models import CATALOGUE
    return CATALOGUE


def un(cle, sortie, apercu):
    import bpy
    from art.lib import figure, glb, preview
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = catalogue()[cle]()
    d.setdefault('echelle', ECHELLES.get(cle.split(':')[0], 1.0))
    m = figure.build(d['parts'], d['tris'], **d.get('build', {}))
    k = d.get('echelle', 1.0)
    if k != 1.0: # agrandit le modèle fini, pivots compris
        m['v'] *= k; m['anim'][:, 1:] *= k
        if 'muzzleY' in d.get('meta', {}): d['meta']['muzzleY'] = round(d['meta']['muzzleY'] * k, 3)
        for c in d.get('meta', {}).get('crew', []): c.update({a: round(c[a] * k, 3) for a in 'xyzs'})
    h = float(m['v'][:, 1].max())
    nom = cle.replace(':', '-') + '.glb'
    glb.ecrire(m, os.path.join(sortie, nom), cle)
    meta = {'file': nom, 'height': round(h, 3), 'tris': int(len(m['t'])), 'blender': True, **d.get('meta', {})}
    with open(os.path.join(sortie, nom + '.json'), 'w') as f: json.dump({cle: meta}, f, ensure_ascii=False)
    if apercu: preview.planche(figure.to_object(m, cle), m, os.path.join(apercu, cle.replace(':', '-') + '.png'), h)
    print(f'{cle:26s} {len(m["t"]):6d} tris  {len(m["v"]):6d} sommets  h={h:.2f}  {time.time() - t:5.1f}s', flush=True)


def main():
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    sortie, apercu, j = opt('--sortie', SORTIE), opt('--apercu'), int(opt('-j', 4))
    os.makedirs(sortie, exist_ok=True)
    if apercu: os.makedirs(apercu, exist_ok=True)
    pris = {opt('--sortie'), opt('--apercu'), opt('-j')}
    cles = [x for x in a if not x.startswith('-') and x not in pris]
    if '--un' in a: return un(cles[0], sortie, apercu)
    cat = list(catalogue())
    cles = [c for c in cat if any(c == x or (x.endswith(":") and c.startswith(x)) for x in cles)] if cles else cat
    procs, rate = [], []
    file = list(cles)
    while file or procs:
        while file and len(procs) < j:
            c = file.pop(0)
            cmd = [sys.executable, os.path.abspath(__file__), c, '--un', '--sortie', sortie] + (['--apercu', apercu] if apercu else [])
            procs.append((c, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
        for c, p in list(procs):
            if p.poll() is None: continue
            s = p.stdout.read()
            print('\n'.join(l for l in s.splitlines() if l.startswith(c)) or s[-1800:], flush=True)
            if p.returncode: rate.append(c)
            procs.remove((c, p))
        time.sleep(0.05)
    # manifeste : les entrées construites ici remplacent les anciennes
    man = os.path.join(sortie, 'manifest.json')
    d = json.load(open(man)) if os.path.exists(man) else {'version': 1, 'models': {}}
    for c in cles:
        f = os.path.join(sortie, c.replace(':', '-') + '.glb.json')
        if os.path.exists(f):
            d['models'].update(json.load(open(f))); os.remove(f)
    json.dump(d, open(man, 'w'), ensure_ascii=False, indent=1)
    if rate: sys.exit('échec : ' + ', '.join(rate))


if __name__ == '__main__':
    main()
