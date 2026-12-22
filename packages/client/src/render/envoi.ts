import type * as THREE from 'three';

interface Plage { start: number; count: number }
const plages = new WeakMap<THREE.BufferAttribute, Plage>();
const garder = () => {};

/**
 * Envoie à la carte graphique les `n` premières valeurs d'un attribut, et rien de plus : les lots sont réservés pour
 * leur plus grande foule, mais ne servent en général que quelques instances. three.js vide la liste des plages après
 * chaque envoi ; ici elle est gardée et seule sa longueur change, donc rien n'est alloué.
 */
export function envoie(a: THREE.BufferAttribute | null, n: number) {
  if (!a || n <= 0) return;
  let p = plages.get(a);
  if (!p) {
    plages.set(a, (p = { start: 0, count: 0 }));
    a.updateRanges.length = 0;
    a.updateRanges.push(p);
    a.clearUpdateRanges = garder;
  }
  p.count = n;
  a.needsUpdate = true;
}
