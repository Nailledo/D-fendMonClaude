import * as THREE from 'three';
import { ENEMIES, HERO_IDS } from '@dfend/shared';
import { enemyGeometry } from '../art/enemies';
import { heroGeometry, soldierGeometry } from '../art/units';
import { towerModel } from '../art/towers';
import { crewStill } from './Crew';
import { K, model } from '../art/models';
import { portraitMaterial } from './materials';
import { skinMul } from './InstPool';

/**
 * Rend les modèles 3D en petites images (portraits, encyclopédie).
 * Les modèles importés (ceux qu'on voit en jeu) sont utilisés dès qu'ils sont chargés,
 * sinon l'art construit en code : appeler à nouveau une fois les modèles chargés.
 */
/** Héros jouable avec sa couleur de peau : copie de la géométrie, couleurs des sommets de peau multipliées. */
const tinted = new Map<string, THREE.BufferGeometry>();
function withSkin(geo: THREE.BufferGeometry, skin: number, key: string) {
  const sk = geo.getAttribute('aSkin');
  if (!skin || !sk) return geo;
  const k = key + ':' + skin;
  let g = tinted.get(k);
  if (!g) {
    g = geo.clone();
    const m = skinMul(skin), n = g.attributes.position.count;
    const src = geo.getAttribute('color');
    const c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < 3; j++) c[i * 3 + j] = (src ? src.getComponent(i, j) : 1) * (sk.getX(i) > 0.5 ? m[j] : 1);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
    tinted.set(k, g);
  }
  return g;
}

/**
 * `skin` : couleur de peau des héros jouables (index de SKIN_TONES) ;
 * `heroesOnly` : seulement leurs portraits (à refaire quand le joueur change de couleur de peau).
 */
export function renderPortraits(skin = 0, heroesOnly = false): Record<string, string> {
  const out: Record<string, string> = {};
  const size = 160;
  const canvas = document.createElement('canvas');
  let gl: THREE.WebGLRenderer;
  try {
    gl = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  } catch {
    return out;
  }
  gl.setPixelRatio(1);
  gl.setSize(size, size, false);
  gl.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x665544, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2);
  sun.position.set(2, 4, 3);
  scene.add(sun);
  const cam = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  const mat = portraitMaterial();
  const texMats = new Map<THREE.Texture, THREE.Material>();
  const matFor = (map: THREE.Texture | null) => {
    if (!map) return mat;
    let m = texMats.get(map);
    if (!m) {
      const t = portraitMaterial(map);
      texMats.set(map, (m = t));
    }
    return m;
  };
  /** modèle importé s'il est chargé, sinon art en code */
  const pick = (key: string, fb: () => THREE.BufferGeometry) => {
    const m = model(key);
    return m ? { geo: m.geo, map: m.map } : { geo: fb(), map: null };
  };
  /** faceAt : hauteur relative du visage (le chapeau du narrateur le décale vers le bas) */
  const shot = (key: string, src: { geo: THREE.BufferGeometry; map: THREE.Texture | null }, face: boolean, faceAt = 0.78, habitants: THREE.BufferGeometry[] = []) => {
    const geo = src.geo;
    const mesh = new THREE.Mesh(geo, matFor(src.map));
    scene.add(mesh);
    for (const g of habitants) mesh.add(new THREE.Mesh(g, mat));
    geo.computeBoundingBox();
    const bb = geo.boundingBox!.clone();
    for (const g of habitants) { g.computeBoundingBox(); bb.max.y = Math.max(bb.max.y, g.boundingBox!.max.y); }
    const h = bb.max.y - bb.min.y;
    const w = Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z);
    const cy = face ? bb.min.y + h * faceAt : (bb.max.y + bb.min.y) / 2;
    const span = face ? Math.max(h * 0.42, w * (faceAt < 0.78 ? 0.36 : 0.45)) : Math.max(h, w) * 0.62;
    const d = span / Math.tan((15 * Math.PI) / 180);
    cam.position.set(d * 0.45, cy + d * 0.18, d * 0.9);
    cam.lookAt(0, cy, 0);
    gl.render(scene, cam);
    out[key] = canvas.toDataURL('image/png');
    scene.remove(mesh);
  };
  const hero = (id: string) => {
    const p = pick(K.hero(id), () => heroGeometry(id));
    return (HERO_IDS as string[]).includes(id) ? { geo: withSkin(p.geo, skin, id), map: p.map } : p;
  };
  if (heroesOnly) {
    for (const id of HERO_IDS) { shot(id, hero(id), true); shot('full_' + id, hero(id), false); }
    for (const m of texMats.values()) m.dispose();
    gl.setSize(1, 1, false);
    gl.dispose();
    return out;
  }
  for (const id of [...HERO_IDS, 'ethan', 'roi']) shot(id, hero(id), true);
  // le narrateur n'a pas d'art en code : portrait seulement si son modèle est chargé
  if (model(K.hero('narrateur'))) shot('narrateur', pick(K.hero('narrateur'), () => heroGeometry('nox')), true, 0.66);
  for (const id of [...HERO_IDS, 'ethan', 'roi']) shot('full_' + id, hero(id), false);
  for (const e of ENEMIES) shot('e_' + e.id, pick(K.enemy(e.id), () => enemyGeometry(e.id)), false);
  shot('kessin', pick(K.enemy('kessin1'), () => enemyGeometry('kessin1')), true);
  shot('grolbak', pick(K.enemy('grolbak'), () => enemyGeometry('grolbak')), true);
  shot('vasiere', pick(K.enemy('vasiere'), () => enemyGeometry('vasiere')), true);
  shot('corbeau', pick(K.enemy('corbeau'), () => enemyGeometry('corbeau')), false);
  for (let f = 0; f < 6; f++) for (let l = 0; l < 5; l++) shot(`t_${f}_${l}`, pick(K.tower(f, l), () => towerModel(f, l).base), false, 0.78, crewStill(K.tower(f, l)));
  for (let k = 0; k < 8; k++) shot('s_' + k, pick(K.soldier(k), () => soldierGeometry(k)), false);
  for (const m of texMats.values()) m.dispose();
  // tampon réduit au minimum ; le contexte est rendu au navigateur quand le canevas est libéré
  // (sans forcer sa perte, qui affiche « WebGL context was lost » dans la console)
  gl.setSize(1, 1, false);
  gl.dispose();
  return out;
}
