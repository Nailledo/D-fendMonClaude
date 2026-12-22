"""
Écriture du GLB du jeu, compacte et sans surprise (même entrée → mêmes octets).
Position 16 bits, normale 8 bits, couleur linéaire 16 bits, et `_PART` = [n° de morceau, brillance, lumière, peau] ;
la table des morceaux (partie animée, pivot) est dans les `extras` de la primitive.
"""
import json
import struct
import numpy as np


def ecrire(m, path, nom):
    v, n, c, t = m['v'], m['n'], m['c'], m['t']
    table, idx = np.unique(np.round(m['anim'], 4), axis=0, return_inverse=True)
    if len(table) > 255: raise ValueError('trop de pivots différents')
    # sommets rangés dans l'ordre des triangles : meilleur cache de la carte graphique, meilleure compression
    ordre = np.full(len(v), -1, np.int64)
    vus, premiers = np.unique(t.ravel(), return_index=True)
    ordre[vus[np.argsort(premiers)]] = np.arange(len(vus))
    garde = np.argsort(np.where(ordre < 0, len(v), ordre))[:len(vus)]
    t = ordre[t]
    v, n, c, idx = v[garde], n[garde], c[garde], idx.ravel()[garde]
    mat, skin = m['mat'][garde], m['skin'][garde]
    lo, hi = v.min(0), v.max(0)
    ech = np.maximum(hi - lo, 1e-6)
    q = np.round((v - lo) / ech * 65535).astype('<u2')
    pos = np.column_stack([q, np.zeros(len(v), '<u2')]).astype('<u2')
    nor = np.column_stack([np.round(n * 127), np.zeros(len(v))]).astype('i1')
    col = np.round(np.column_stack([np.clip(c, 0, 1), np.ones(len(v))]) * 65535).astype('<u2')
    par = np.column_stack([idx, np.round(mat * 255), np.round(skin * 255)]).astype('u1')
    ind = t.astype('<u2' if len(v) < 65536 else '<u4').ravel()
    bufs = [(pos, 34962, 8), (nor, 34962, 4), (col, 34962, 8), (par, 34962, 4), (ind, 34963, None)]
    blob, views = b'', []
    for a, cible, pas in bufs:
        b = a.tobytes()
        w = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), 'target': cible}
        if pas: w['byteStride'] = pas
        views.append(w)
        blob += b + b'\0' * (-len(b) % 4)
    N = len(v)
    acc = [
        {'bufferView': 0, 'componentType': 5123, 'normalized': True, 'count': N, 'type': 'VEC3', 'min': [0, 0, 0], 'max': [65535, 65535, 65535]},
        {'bufferView': 1, 'componentType': 5120, 'normalized': True, 'count': N, 'type': 'VEC3'},
        {'bufferView': 2, 'componentType': 5123, 'normalized': True, 'count': N, 'type': 'VEC4'},
        {'bufferView': 3, 'componentType': 5121, 'count': N, 'type': 'VEC4'},
        {'bufferView': 4, 'componentType': 5123 if N < 65536 else 5125, 'count': int(ind.size), 'type': 'SCALAR'},
    ]
    f = lambda a: [round(float(x), 6) for x in a]
    g = {
        'asset': {'version': '2.0', 'generator': 'art/build.py'},
        'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
        'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': nom, 'translation': f(lo), 'scale': f(ech)}],
        'meshes': [{'name': nom, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2, '_PART': 3}, 'indices': 4, 'extras': {'parts': [f(r) for r in table]}}]}],
        'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}],
    }
    j = json.dumps(g, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as o:
        o.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(blob)))
        o.write(struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + blob)
