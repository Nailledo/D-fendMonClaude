import * as THREE from 'three';

/**
 * Rend la mémoire de la carte graphique occupée par une scène que l'on quitte : maillages, instances et textures qui n'appartiennent
 * qu'à elle (`userData.dispose`). Sans cela, chaque partie laissait derrière elle 130 maillages et leurs tampons.
 * Les modèles eux-mêmes restent en mémoire vive : la partie suivante les renvoie à la carte sans les télécharger de nouveau.
 */
export function liberer(...racines: (THREE.Object3D | null | undefined)[]) {
  for (const racine of racines) racine?.traverse((o) => {
    (o as THREE.Mesh).geometry?.dispose();
    if ((o as THREE.InstancedMesh).isInstancedMesh) (o as THREE.InstancedMesh).dispose();
    (o.userData.dispose as (() => void) | undefined)?.();
  });
}
