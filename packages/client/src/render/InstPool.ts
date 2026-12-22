import * as THREE from 'three';
import { SKIN_BASE, SKIN_TONES } from '@dfend/shared';
import { envoie } from './envoi';
import { animDepthMaterial, animMaterial } from './materials';

let sharedDepth: THREE.MeshDepthMaterial | null = null;
const matByMap = new Map<THREE.Texture | null, THREE.MeshToonMaterial>();
/** Matériau animé partagé : un par texture (null = couleurs de sommets seules). */
export function sharedAnimMaterial(map: THREE.Texture | null = null) {
  let m = matByMap.get(map);
  if (!m) {
    m = animMaterial(map);
    matByMap.set(map, m);
  }
  return m;
}
function sharedDepthMat() {
  return (sharedDepth ??= animDepthMaterial());
}

/** Modèles sans peau marquée (décor, tours, ennemis) : attribut aSkin nul, partagé par modèle. */
const noSkins = new WeakMap<THREE.BufferGeometry, THREE.BufferAttribute>();
function noSkin(src: THREE.BufferGeometry) {
  let a = src.getAttribute('aSkin') as THREE.BufferAttribute | undefined;
  if (a) return a;
  a = noSkins.get(src);
  if (!a) noSkins.set(src, (a = new THREE.Float32BufferAttribute(new Float32Array(src.attributes.position.count), 1)));
  return a;
}

const SKIN_ONE: readonly [number, number, number] = [1, 1, 1];
const skinMuls = new Map<number, readonly [number, number, number]>();
/**
 * Multiplicateur de couleur des sommets de peau pour une couleur de peau (index de SKIN_TONES) :
 * rapport, en espace linéaire, entre la couleur voulue et la peau des modèles (l'ombrage peint est conservé).
 */
export function skinMul(skin: number): readonly [number, number, number] {
  if (!skin) return SKIN_ONE;
  let m = skinMuls.get(skin);
  if (!m) {
    const to = new THREE.Color(SKIN_TONES[skin]?.color ?? SKIN_BASE), base = new THREE.Color(SKIN_BASE);
    m = [to.r / base.r, to.g / base.g, to.b / base.b];
    skinMuls.set(skin, m);
  }
  return m;
}

/** Lots dont le modèle a des niveaux de détail (voir `applyLods`). */
const withLods = new Set<InstPool>();
let globalLod = 0;

/**
 * Choisit le niveau de détail de tous les modèles selon leur taille à l'écran :
 * `ppu` = pixels par unité de monde au centre de la vue, `bias` < 1 favorise les modèles simplifiés.
 */
export function applyLods(ppu: number, bias = 1, view: { camera: THREE.PerspectiveCamera; height: number } | null = null) {
  const p = ppu * bias;
  if (view) sortDecor(view.camera, view.height, bias);
  // un personnage fait ~1,5 unité : modèle complet au-delà de ~110 px, version légère sous ~50 px
  const want = p > 72 ? 0 : p > 34 ? 1 : 2;
  // hystérésis : on ne repasse au niveau supérieur qu'avec une marge (pas de clignotement en zoomant)
  if (want < globalLod && p < [72, 34][want] * 1.12) return globalLod;
  globalLod = want;
  for (const pool of withLods) if (!(near.on && (pool.cull || pool.held))) pool.setLod(globalLod);
  return globalLod;
}

/**
 * Vue du héros : triangles accordés, par modèle, aux personnages les plus proches, et à toute la foule.
 * Quand la foule dépasse sa part, la première limite se resserre d'elle-même (`near.k`), puis se relâche.
 * Ces parts valent pour la qualité moyenne ; `near.dose` les suit de « bas » (0,73) à « ultra » (1,6).
 */
const FULL = 20_000, CROWD = 90_000;
/** vue d'ensemble : triangles accordés à toutes les copies d'un même modèle (qualité moyenne) */
const HIGH_CROWD = 14_000;
const ppus = new Float32Array(4096), top: number[] = [];
/** Vue du héros : la foule est partout, à des distances très différentes. Chaque lot n'y garde que ce qui est à l'écran. */
const near = { on: false, eye: new THREE.Vector3(), ppu: 0, frustum: new THREE.Frustum(), k: 1, sum: 0, bias: 1, dose: 1 };
/** À appeler avant de remplir les lots ; `view` null : vue d'ensemble, tout est dessiné au même niveau de détail. */
export function cullPools(view: { camera: THREE.PerspectiveCamera; height: number } | null, bias = 1) {
  near.on = !!view;
  near.bias = bias;
  if (!view) { near.k = 1; near.sum = 0; return; }
  near.dose = Math.min(1.6, 0.4 + 0.6 * bias);
  const crowd = CROWD * near.dose;
  if (near.sum > crowd) near.k = Math.max(0.15, near.k * Math.max(0.5, crowd / near.sum));
  else if (near.sum < crowd * 0.7) near.k = Math.min(1, near.k * 1.02);
  near.sum = 0;
  const c = view.camera;
  c.updateMatrixWorld();
  near.eye.copy(c.position);
  near.ppu = (view.height * bias) / (2 * Math.tan((c.fov * Math.PI) / 360));
  near.frustum.setFromProjectionMatrix(_view.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
}

/** Oublie les lots rattachés à `root` (scène quittée), pour qu'ils ne restent pas en mémoire. */
export function forgetPools(root: THREE.Object3D) {
  const inside = (pool: InstPool) => {
    for (let o: THREE.Object3D | null = pool.mesh; o; o = o.parent) if (o === root) return true;
    return false;
  };
  for (const d of decors) if (inside(d.near)) decors.delete(d);
  for (const pool of withLods) if (inside(pool)) withLods.delete(pool);
}

/** Matériaux propres à un lot (équipages des tours), à la place de ceux que partagent les autres. */
export interface PoolMats { color: THREE.Material; depth: THREE.Material }

/**
 * Lot d'instances d'un même modèle. Une seule draw call par modèle,
 * attributs par instance (animation, teinte, couleur d'équipe), aucune allocation par frame.
 */
export class InstPool {
  mesh!: THREE.InstancedMesh;
  private geo!: THREE.BufferGeometry;
  private anim!: Float32Array;
  private tint!: Float32Array;
  private team!: Float32Array;
  private pose!: Float32Array;
  private skin!: Float32Array;
  private mat!: Float32Array;
  private aPose!: THREE.InstancedBufferAttribute;
  private aAnim!: THREE.InstancedBufferAttribute;
  private aTint!: THREE.InstancedBufferAttribute;
  private aTeam!: THREE.InstancedBufferAttribute;
  private aSkin!: THREE.InstancedBufferAttribute;
  count = 0;
  cap = 0;
  private lods: THREE.BufferAttribute[] | null;
  private lod = 0;
  /** décalage du niveau de détail (hors gros plan) */
  lodShift = 0;
  /** niveau minimal imposé (décor lointain dans les vues proches du sol) */
  lodMin = 0;
  /** niveau maximal (0 : toujours complet, seule l'ombre est allégée) */
  lodMax = 2;
  /** lot refait à chaque image : trié dans la vue du héros (voir `cullPools`) */
  cull = false;
  /** part de détail gardée quand la foule grossit : les bâtiments, rares et grands à l'écran, en gardent plus */
  fine = 0;
  /** ombre portée seulement de près : vue de haut, elle se perd dans celle de la tour */
  softShadow = false;
  /** niveau de détail choisi par le décor dans la vue du héros */
  held = false;

  constructor(private src: THREE.BufferGeometry, cap: number, private parent: THREE.Object3D, private shadow = true, private map: THREE.Texture | null = null, private mats: PoolMats | null = null) {
    this.lods = (src.userData.lods as THREE.BufferAttribute[] | undefined) ?? null;
    this.alloc(cap);
    if (this.lods && this.lods.length > 1) {
      withLods.add(this);
      this.setLod(globalLod);
    }
  }

  /** Haut du modèle (unité de taille 1), pour placer ce qui flotte au-dessus. */
  top(): number {
    if (!this.src.boundingBox) this.src.computeBoundingBox();
    return this.src.boundingBox!.max.y;
  }

  /** Niveau de détail : même sommets, index simplifié (les ombres ont un niveau à elles, voir `alloc`). */
  setLod(l: number) {
    if (!this.lods) return;
    const top = this.lods.length - 1;
    let lv = Math.min(Math.max(this.lodMin, l > 0 ? Math.min(l + this.lodShift, this.lodMax) : 0), top);
    if (this.cull && !near.on && this.count > 2) {
      // foule vue de haut : au-delà de sa part de triangles, un même modèle passe au niveau plus léger (il est petit et mêlé aux autres)
      const max = (HIGH_CROWD * near.bias * (1 + 2 * this.fine)) / Math.max(1, this.count);
      // en qualité basse, les modèles les plus fins (plus de 300 triangles au dernier niveau) descendent encore d'un cran
      const last = top > 2 && near.bias < 0.8 && this.lods[3].count > 900 ? 3 : Math.min(2, top);
      while (lv < last && this.lods[lv].count / 3 > max * (lv >= this.lod ? 1.15 : 1)) lv++;
    }
    if (this.softShadow) this.mesh.castShadow = this.shadow && (near.on || lv === 0);
    if (lv === this.lod && this.geo.index === this.lods[lv]) return;
    this.lod = lv;
    this.geo.setIndex(this.lods[lv]);
  }

  private alloc(cap: number) {
    const old = this.mesh;
    // agrandissement en cours d'image : on garde les instances déjà posées (sinon elles disparaissent une image)
    const keep = old ? { mat: this.mat, anim: this.anim, tint: this.tint, team: this.team, pose: this.pose, skin: this.skin } : null;
    this.cap = cap;
    this.geo = new THREE.BufferGeometry();
    this.geo.name = this.src.name;
    for (const k of Object.keys(this.src.attributes)) this.geo.setAttribute(k, this.src.attributes[k]);
    if (!this.geo.getAttribute('aSkin')) this.geo.setAttribute('aSkin', noSkin(this.src));
    if (this.src.index) this.geo.setIndex(this.lods?.[this.lod] ?? this.src.index);
    this.geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4);
    this.anim = new Float32Array(cap * 4);
    this.tint = new Float32Array(cap * 4);
    this.team = new Float32Array(cap * 3);
    this.pose = new Float32Array(cap * 4);
    this.skin = new Float32Array(cap * 3).fill(1);
    this.aAnim = new THREE.InstancedBufferAttribute(this.anim, 4).setUsage(THREE.DynamicDrawUsage);
    this.aTint = new THREE.InstancedBufferAttribute(this.tint, 4).setUsage(THREE.DynamicDrawUsage);
    this.aTeam = new THREE.InstancedBufferAttribute(this.team, 3).setUsage(THREE.DynamicDrawUsage);
    this.geo.setAttribute('iAnim', this.aAnim);
    this.geo.setAttribute('iTint', this.aTint);
    this.aPose = new THREE.InstancedBufferAttribute(this.pose, 4).setUsage(THREE.DynamicDrawUsage);
    this.geo.setAttribute('iTeam', this.aTeam);
    this.geo.setAttribute('iPose', this.aPose);
    this.aSkin = new THREE.InstancedBufferAttribute(this.skin, 3).setUsage(THREE.DynamicDrawUsage);
    this.geo.setAttribute('iSkin', this.aSkin);
    this.mesh = new THREE.InstancedMesh(this.geo, this.mats?.color ?? sharedAnimMaterial(this.map), cap);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.shadow;
    this.mesh.receiveShadow = false;
    this.mesh.customDepthMaterial = this.mats?.depth ?? sharedDepthMat();
    if (this.shadow && this.lods && this.lods.length > 1) {
      // l'ombre portée n'a besoin que de la silhouette : on la dessine avec un index très allégé
      const lods = this.lods, geo = this.geo;
      this.mesh.onBeforeShadow = () => { geo.index = lods[Math.min(this.lod + 2, lods.length - 1)]; };
      this.mesh.onAfterShadow = () => { geo.index = lods[this.lod]; };
    }
    this.mesh.count = 0;
    this.mat = this.mesh.instanceMatrix.array as Float32Array;
    if (keep) {
      this.mat.set(keep.mat.subarray(0, Math.min(keep.mat.length, this.mat.length)));
      this.anim.set(keep.anim); this.tint.set(keep.tint); this.team.set(keep.team); this.pose.set(keep.pose); this.skin.set(keep.skin);
    }
    if (old) {
      this.parent.remove(old);
      old.geometry.dispose();
      old.dispose();
    }
    this.parent.add(this.mesh);
  }

  begin() {
    this.count = 0;
  }

  /** Ajoute une instance : position, orientation (lacet), échelle. */
  push(x: number, y: number, z: number, yaw: number, s: number, phase = 0, speed = 0, flash = 0, mode = 0): number {
    if (this.count >= this.cap) this.alloc(this.cap * 2);
    const i = this.count++;
    const c = Math.cos(yaw) * s, sn = Math.sin(yaw) * s;
    const m = this.mat, o = i * 16;
    m[o] = c; m[o + 1] = 0; m[o + 2] = -sn; m[o + 3] = 0;
    m[o + 4] = 0; m[o + 5] = s; m[o + 6] = 0; m[o + 7] = 0;
    m[o + 8] = sn; m[o + 9] = 0; m[o + 10] = c; m[o + 11] = 0;
    m[o + 12] = x; m[o + 13] = y; m[o + 14] = z; m[o + 15] = 1;
    const a = i * 4;
    this.anim[a] = phase; this.anim[a + 1] = speed; this.anim[a + 2] = flash; this.anim[a + 3] = mode;
    this.tint[a + 3] = 0;
    this.pose[a] = 0; this.pose[a + 1] = 0; this.pose[a + 2] = 0; this.pose[a + 3] = 0;
    const k = i * 3;
    this.skin[k] = 1; this.skin[k + 1] = 1; this.skin[k + 2] = 1;
    return i;
  }

  /** Pose d'une instance vivante : geste (0..1), recul au coup (0..1), roulis (rad), vie (1 normal, 0..1 apparition, -1..0 mort). */
  setPose(i: number, gesture: number, hit: number, roll: number, life: number) {
    const o = i * 4;
    this.pose[o] = gesture; this.pose[o + 1] = hit; this.pose[o + 2] = roll; this.pose[o + 3] = life;
  }

  /** Ajoute une instance orientée selon une direction (projectiles) : l'axe +z du modèle suit (dx, dy, dz). */
  pushDir(x: number, y: number, z: number, dx: number, dy: number, dz: number, s: number): number {
    const i = this.push(x, y, z, 0, s);
    const l = Math.hypot(dx, dy, dz) || 1;
    const fx = dx / l, fy = dy / l, fz = dz / l;
    // droite = haut × avant (le haut du monde, sauf trajectoire verticale)
    let rx = fz, rz = -fx;
    const rl = Math.hypot(rx, rz);
    if (rl < 1e-4) { rx = 1; rz = 0; } else { rx /= rl; rz /= rl; }
    // haut = avant × droite
    const ux = fy * rz, uy = fz * rx - fx * rz, uz = -fy * rx;
    const m = this.mat, o = i * 16;
    m[o] = rx * s; m[o + 1] = 0; m[o + 2] = rz * s;
    m[o + 4] = ux * s; m[o + 5] = uy * s; m[o + 6] = uz * s;
    m[o + 8] = fx * s; m[o + 9] = fy * s; m[o + 10] = fz * s;
    return i;
  }

  /** Échelle non uniforme (apparition/écrasement). */
  squash(i: number, sy: number) {
    const o = i * 16;
    this.mat[o + 4] *= 1; this.mat[o + 5] *= sy;
  }

  setTint(i: number, r: number, g: number, b: number, a: number) {
    const o = i * 4;
    this.tint[o] = r; this.tint[o + 1] = g; this.tint[o + 2] = b; this.tint[o + 3] = a;
  }

  /** Opacité de teinte stockée à l'offset `o` (= instance × 4). */
  tintAlpha(o: number) {
    return this.tint[o + 3];
  }

  /** Couleur de peau (multiplicateur linéaire des sommets de peau, voir skinMul). */
  setSkin(i: number, m: readonly [number, number, number]) {
    const o = i * 3;
    this.skin[o] = m[0]; this.skin[o + 1] = m[1]; this.skin[o + 2] = m[2];
  }

  setTeam(i: number, hex: number) {
    const o = i * 3;
    this.team[o] = ((hex >> 16) & 255) / 255;
    this.team[o + 1] = ((hex >> 8) & 255) / 255;
    this.team[o + 2] = (hex & 255) / 255;
  }

  /** vue du héros : le gros de la foule, en modèle allégé (les plus proches restent dans le lot principal) */
  private rest: InstPool | null = null;

  private copy(i: number, to: InstPool, j: number) {
    for (let k = 0; k < 16; k++) to.mat[j * 16 + k] = this.mat[i * 16 + k];
    for (let k = 0; k < 4; k++) {
      to.anim[j * 4 + k] = this.anim[i * 4 + k];
      to.tint[j * 4 + k] = this.tint[i * 4 + k];
      to.pose[j * 4 + k] = this.pose[i * 4 + k];
    }
    for (let k = 0; k < 3; k++) {
      to.team[j * 3 + k] = this.team[i * 3 + k];
      to.skin[j * 3 + k] = this.skin[i * 3 + k];
    }
  }

  /**
   * Vue du héros : ne garde que ce qui est à l'écran (ombre comprise). Les plus proches gardent leur modèle complet,
   * dans la limite de FULL triangles ; les autres passent dans un second lot, d'autant plus léger qu'ils sont nombreux.
   */
  private cullNear() {
    if (!this.src.boundingSphere) this.src.computeBoundingSphere();
    const bs = this.src.boundingSphere!, m = this.mat, lods = this.lods && this.lods.length > 1 && this.lodMax > 0 ? this.lods : null;
    let n = 0;
    for (let i = 0; i < this.count; i++) {
      const o = i * 16, s = Math.hypot(m[o + 4], m[o + 5], m[o + 6]);
      _ball.center.set(m[o + 12], m[o + 13] + bs.center.y * s, m[o + 14]);
      _ball.radius = bs.radius * s + 1.2;
      if (!near.frustum.intersectsSphere(_ball)) continue;
      if (n !== i) this.copy(i, this, n);
      // pixels par unité du modèle : la taille à laquelle on le voit
      ppus[n++] = (near.ppu * s) / Math.max(0.5, _ball.center.distanceTo(near.eye));
    }
    this.count = n;
    if (!lods || !n) { this.rest?.hide(); return; }
    if (this.softShadow) {
      let max = 0;
      for (let i = 0; i < n; i++) max = Math.max(max, ppus[i]);
      this.mesh.castShadow = this.shadow && max > 90;
    }
    // les plus grands à l'écran d'abord
    const part = FULL * near.dose * Math.max(near.k, this.fine);
    const full = Math.max(1, Math.floor(part / (lods[0].count / 3)));
    let cut = 60 / Math.min(1, near.dose * near.dose);
    if (n > full) {
      top.length = 0;
      for (let i = 0; i < n; i++) top.push(ppus[i]);
      cut = Math.max(cut, top.sort((a, b) => b - a)[full - 1]);
    }
    let k = 0;
    // à distance égale, les premiers venus : jamais plus de `full` modèles complets
    for (let i = 0; i < n; i++) if (ppus[i] >= cut && k < full) { k++; ppus[i] = Infinity; }
    this.use(0);
    if (k === n) { this.rest?.hide(); return; }
    const r = (this.rest ??= new InstPool(this.src, this.cap, this.parent, this.shadow, this.map, this.mats));
    withLods.delete(r);
    if (r.cap < this.cap) r.alloc(this.cap);
    r.begin();
    let j = 0, best = 0;
    for (let i = 0; i < n; i++) {
      if (ppus[i] === Infinity) { if (j !== i) this.copy(i, this, j); j++; } else { best = Math.max(best, ppus[i]); this.copy(i, r, r.count++); }
    }
    this.count = j;
    const light = (lods[1].count / 3) * r.count > part * (r.lod === 1 ? 1.15 : 1);
    r.use(best > 34 && !light ? 1 : 2);
    // au loin, l'ombre d'un personnage ne fait que quelques pixels
    r.mesh.castShadow = this.shadow && best > (this.softShadow ? 90 : 28);
    r.end();
  }

  private weigh() { near.sum += (this.count * (this.geo.index?.count ?? this.geo.attributes.position.count)) / 3; }

  private hide() { this.mesh.count = 0; this.mesh.visible = false; }

  /** Impose un niveau de détail. */
  use(l: number) {
    if (!this.lods) return;
    const lv = Math.min(l, this.lods.length - 1);
    if (lv === this.lod && this.geo.index === this.lods[lv]) return;
    this.lod = lv;
    this.geo.setIndex(this.lods[lv]);
  }

  end() {
    if (this.cull) {
      if (near.on) { this.cullNear(); this.weigh(); if (this.rest?.mesh.visible) this.rest.weigh(); }
      else if (this.rest?.mesh.visible) { this.rest.hide(); if (this.lods) this.setLod(globalLod); }
    }
    this.mesh.count = this.count;
    this.mesh.visible = this.count > 0;
    if (this.count === 0) return;
    envoie(this.mesh.instanceMatrix, this.count * 16);
    envoie(this.aAnim, this.count * 4);
    envoie(this.aTint, this.count * 4);
    envoie(this.aTeam, this.count * 3);
    envoie(this.aPose, this.count * 4);
    envoie(this.aSkin, this.count * 3);
  }

  dispose() {
    this.rest?.dispose();
    withLods.delete(this);
    this.parent.remove(this.mesh);
    this.geo.dispose();
    this.mesh.dispose();
  }
}

interface DecorItem { x: number; y: number; z: number; yaw: number; s: number }

/** Décors posés, triés quand la caméra bouge : hors de l'écran, près, loin. */
const decors = new Set<StaticDecor>();
const frustum = new THREE.Frustum();
const _view = new THREE.Matrix4();
const _ball = new THREE.Sphere();
/** caméra au dernier tri ; le tri voit assez large pour rester juste entre deux */
const seen = { pos: new THREE.Vector3(1e9, 0, 0), rot: new THREE.Quaternion(), proj: new THREE.Matrix4(), low: false };

function sortDecor(cam: THREE.PerspectiveCamera, height: number, bias: number) {
  const low = near.on || globalLod === 0;
  const still = low === seen.low && seen.pos.distanceToSquared(cam.position) < 2.25 && Math.abs(seen.rot.dot(cam.quaternion)) > 0.9998 && seen.proj.equals(cam.projectionMatrix);
  if (!still) {
    seen.pos.copy(cam.position);
    seen.rot.copy(cam.quaternion);
    seen.proj.copy(cam.projectionMatrix);
    seen.low = low;
    cam.updateMatrixWorld();
    frustum.setFromProjectionMatrix(_view.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
  }
  // au moins 110 px par unité : modèle complet
  const max = low ? (height * bias) / (2 * Math.tan((cam.fov * Math.PI) / 360) * 110) : Infinity;
  for (const d of decors) if (!still || d.fresh) d.sort(cam.position, max * max);
}

/**
 * Décor immobile (arbres, rochers…). Seul ce qui est à l'écran, ou dont l'ombre peut y tomber, est dessiné.
 * Vu de haut, tout est à la même distance : un seul lot. Près du sol, les éléments proches gardent leur modèle complet
 * et les autres passent dans un lot allégé.
 */
class StaticDecor {
  near: InstPool;
  private far: InstPool | null = null;
  /** jamais trié depuis sa création */
  fresh = true;

  /** `big` : grand modèle unique, vu en détail d'autant plus loin (0 : décor ordinaire) */
  constructor(private geo: THREE.BufferGeometry, private items: DecorItem[], private parent: THREE.Object3D, private shadow: boolean, private map: THREE.Texture | null, private big = 0) {
    this.near = this.pool();
    if (!big) this.near.lodShift = 1; // le décor est nombreux et de formes simples : un niveau plus léger que les personnages
    this.near.held = true;
    this.fill(() => this.near);
    decors.add(this);
  }

  private pool() {
    const p = new InstPool(this.geo, Math.max(1, this.items.length), this.parent, this.shadow, this.map);
    p.mesh.receiveShadow = true;
    p.mesh.instanceMatrix.setUsage(THREE.StaticDrawUsage);
    return p;
  }

  private fill(where: (it: DecorItem) => InstPool | null) {
    this.near.begin();
    this.far?.begin();
    for (const it of this.items) where(it)?.push(it.x, it.y, it.z, it.yaw, it.s, it.x * 1.3 + it.z * 0.7, 0, 0, 0);
    this.near.end();
    this.far?.end();
  }

  /** `max2` : carré de la distance jusqu'à laquelle le modèle complet se voit. */
  sort(eye: THREE.Vector3, max2: number) {
    this.fresh = false;
    if (near.on) this.near.use(0);
    if (this.big) max2 *= this.big * this.big;
    if (max2 < Infinity && !this.far && this.geo.userData.lods) { this.far = this.pool(); this.far.lodMin = 2; this.far.setLod(2); }
    this.fill((it) => {
      // 3,5 : taille d'un grand arbre et de son ombre ; 2,5 : trajet de la caméra avant le prochain tri
      _ball.center.set(it.x, it.y + it.s, it.z);
      _ball.radius = 3.5 * it.s + 2.5;
      if (!frustum.intersectsSphere(_ball)) return null;
      return this.far && (it.x - eye.x) ** 2 + (it.y - eye.y) ** 2 + (it.z - eye.z) ** 2 >= max2 * it.s ? this.far : this.near;
    });
  }
}

export function staticInstances(geo: THREE.BufferGeometry, items: DecorItem[], parent: THREE.Object3D, shadow: boolean, map: THREE.Texture | null = null, big = 0) {
  return new StaticDecor(geo, items, parent, shadow, map, big);
}
