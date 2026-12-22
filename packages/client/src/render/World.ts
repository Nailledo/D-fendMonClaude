import * as THREE from 'three';
import { PATH_HALF_WIDTH, PropKind, Rng, boundaryPoint, type RuntimeMap } from '@dfend/shared';
import { DECOR, THEMES, decorGeometry, spawnGeometry, type BiomeTheme } from '../art/decor';
import { Castle } from './Castle';
import { K, geoFor, model } from '../art/models';
import { slotGeometry } from '../art/towers';
import { settings } from '../settings';
import { InstPool, staticInstances } from './InstPool';
import { Ground, WATER_Y, groundMesh, liquidMaterial, noise, poolGeometry, smooth } from './terrain';

export interface WorldInfo {
  group: THREE.Group;
  theme: BiomeTheme;
  /** entrées des ennemis (bouche du tunnel) ; (ox, oz) : direction de la galerie, vers l'extérieur de la carte */
  entries: { x: number; z: number; path: number; i: number; ox: number; oz: number }[];
  exit: { x: number; z: number };
  slotPool: InstPool;
  lockedPool: InstPool;
  /** hauteur du terrain en (x, z) (interpolée sur la grille) */
  heightAt: (x: number, z: number) => number;
  /** château au bout du chemin (porte, herse, drapeaux) */
  castle: Castle;
  /** pieds des grands arbres, dans la carte et à son bord */
  trees: { x: number; y: number; z: number }[];
  /** même relief en texture (une valeur par sommet de la grille) : les traces au sol l'épousent dans le shader */
  ground: { tex: THREE.DataTexture; w: number; h: number; sx: number; sz: number };
}

/**
 * Taille de chaque élément de décor (multiplicateur de son modèle), dans la zone jouable et en bordure de chemin :
 * proportions cohérentes avec les personnages (~1,7 de haut) au lieu d'une échelle unique pour tout.
 */
const DECOR_SIZE: Record<string, [number, number]> = {
  herbe: [1, 0.8], fleurs: [0.9, 0.75], buisson: [0.8, 0.6], rocher: [0.85, 0.42], roseaux: [0.9, 0.7], champignon: [0.65, 0.45],
  crane: [0.6, 0.45], cristal: [0.32, 0.2], pic: [0.55, 0.32], chene: [0.95, 0.95], arbremort: [0.85, 0.85], arbrecalcine: [0.85, 0.85],
};
/** décor solide : vient des obstacles de la carte (partagés avec la simulation), jamais tiré au hasard ici */
const SOLID = /^(rocher|chene|arbremort|arbrecalcine|pic|cristal)$/;

export interface WorldOptions {
  /** collines et décor tout autour (écran titre, caméra qui tourne) au lieu de dégager le bas de l'écran */
  surround?: boolean;
}

export function buildWorld(map: RuntimeMap, opts: WorldOptions = {}): WorldInfo {
  const def = map.def;
  const theme = THEMES[def.biome];
  const group = new THREE.Group();
  const rng = new Rng(def.id.length * 7717 + 3);
  const paths = map.paths;
  const pools = def.pools ?? [];

  // entrées : le chemin sort d'une galerie creusée dans la colline ; en amont de la bouche, il passe sous terre
  const entries = paths.map((p, i) => {
    const b = boundaryPoint(p, def.hw, def.hh, false);
    const j = Math.min(p.count - 1, b.i + 3);
    const dx = p.xs[b.i] - p.xs[j], dz = p.zs[b.i] - p.zs[j], l = Math.hypot(dx, dz) || 1;
    return { x: b.x, z: b.z, i: b.i, path: i, ox: dx / l, oz: dz / l };
  });
  // château : sa porte enjambe le chemin juste après la sortie de la zone jouable, il s'étend au-delà
  const ex = boundaryPoint(paths[0], def.hw, def.hh, true);
  const castleAt = (() => {
    const p = paths[0], j = Math.min(p.count - 1, ex.i + 10);
    let dx = p.xs[j] - p.xs[ex.i], dz = p.zs[j] - p.zs[ex.i];
    const l = Math.hypot(dx, dz) || 1;
    dx /= l; dz /= l;
    return { x: ex.x + dx * 2.6, z: ex.z + dz * 2.6, dx, dz };
  })();
  /** emprise du château : le terrain y est aplani (cour, remparts) */
  const castleFlat = (x: number, z: number) => {
    const ox = x - castleAt.x, oz = z - castleAt.z;
    const a = ox * castleAt.dx + oz * castleAt.dz, c = Math.abs(ox * -castleAt.dz + oz * castleAt.dx);
    return (1 - smooth(10.4, 13, c)) * smooth(-4.5, -1.8, a) * (1 - smooth(11.8, 14.5, a));
  };
  /** colline au-dessus de la galerie : plate devant la bouche, elle se relève derrière et sur les côtés */
  const mound = (x: number, z: number) => {
    let h = 0;
    for (const e of entries) {
      const dx = x - e.x, dz = z - e.z;
      const a = dx * e.ox + dz * e.oz, c = Math.abs(dx * -e.oz + dz * e.ox);
      if (a < -3 || a > 22 || c > 14) continue;
      // au-dessus de la galerie (|c| < 2.7), la colline ne commence qu'après le fond de la galerie
      const side = smooth(2.7, 3.9, c);
      const s0 = 3.2 + (-0.7 - 3.2) * side;
      const w = 4.2 + Math.max(0, a) * 0.35;
      const top = (e.z > 0 ? 2.6 : 3.4) + (noise(x * 0.4, z * 0.4) - 0.5) * 0.8;
      h = Math.max(h, top * smooth(s0, s0 + 1.4 + side * 1.6, a) * (1 - smooth(w, w + 5, c)) * (1 - smooth(14, 22, a)));
    }
    return h;
  };
  // ------------------------------------------------ terrain
  const W = 112, H = 84;
  const visible = paths.map((p, k) => ({ xs: p.xs, zs: p.zs, from: Math.max(0, entries[k].i - 1), count: p.count }));
  const relief = (x: number, z: number, dp: number, ds: number) => {
    const outside = Math.max(Math.abs(x) - def.hw, Math.abs(z) - def.hh, 0);
    // collines extérieures : grandes bosses rondes
    let h = outside > 0 ? smooth(0, 11, outside) * (3 + noise(x * 0.11, z * 0.11) * 4.5 + (noise(x * 0.24 + 7, z * 0.24 + 3) - 0.5) * 1.5) : 0;
    // ondulations douces de la plaine jouable
    h += (noise(x * 0.3, z * 0.3) - 0.5) * 0.3;
    h *= smooth(PATH_HALF_WIDTH + 0.4, PATH_HALF_WIDTH + 4, dp);
    h *= 0.35 + 0.65 * smooth(1.6, 3.2, ds);
    // plaine plus basse au sud (vers la caméra) pour ne pas masquer la vue
    if (z > def.hh && !opts.surround) h *= 0.45;
    const mh = mound(x, z);
    if (mh > 0.01) h = Math.max(h, mh);
    h *= 1 - castleFlat(x, z);
    // sol de la galerie : le terrain ne dépasse pas sous la voûte
    for (const e of entries) {
      const dx = x - e.x, dz = z - e.z, a = dx * e.ox + dz * e.oz;
      if (a > -0.5 && a < 3.6 && Math.abs(dx * -e.oz + dz * e.ox) < 2.9) h = Math.min(h, -0.02);
    }
    return h;
  };
  const carve = (x: number, z: number) => {
    let k = 1 - castleFlat(x, z);
    // le chemin remonte au niveau du sol devant chaque galerie
    for (const e of entries) {
      const dx = x - e.x, dz = z - e.z;
      if (Math.abs(dx * -e.oz + dz * e.ox) < 4) k *= 1 - smooth(-2.2, -0.6, dx * e.ox + dz * e.oz);
    }
    return k;
  };
  const ground = new Ground({ w: W, h: H, half: PATH_HALF_WIDTH, paths: visible, pools, slots: map.slots, relief, carve, fine: settings.quality === 'ultra' ? 0.125 : 0.25 });
  const heightAt = ground.heightAt;
  const terrain = groundMesh(theme.fog, def.biome, ground, def.hw, def.hh, settings.quality);
  terrain.receiveShadow = true;
  group.add(terrain);

  // ------------------------------------------------ eau / lave / vase
  const liq = liquidMaterial(theme.liquid, ground);
  for (const [px, pz, r] of pools) {
    const m = new THREE.Mesh(poolGeometry(r), liq);
    m.position.set(px, WATER_Y, pz);
    m.renderOrder = -1; // avant les cercles et traces au sol, qui passent par-dessus
    m.receiveShadow = theme.liquid !== 'lave';
    group.add(m);
  }
  // ------------------------------------------------ décor
  const dens = settings.decorDensity;
  const occupied: [number, number, number][] = map.slots.map((s) => [s.x, s.z, 1.9]);
  const exit = { x: ex.x, z: ex.z };
  occupied.push([exit.x, exit.z, 6], [castleAt.x + castleAt.dx * 5, castleAt.z + castleAt.dz * 5, 11.5]);
  for (const e of entries) occupied.push([e.x, e.z, 4.5], [e.x + e.ox * 2, e.z + e.oz * 2, 4]);
  // éléments interactifs : rien ne pousse dessus
  for (const p of map.props) occupied.push([p.x, p.z, p.kind === PropKind.Camp ? 2.4 : 1.2]);
  const items = new Map<string, { x: number; y: number; z: number; yaw: number; s: number }[]>();
  const pickWeighted = (list: [string, number][]) => {
    let tot = 0;
    for (const [, w] of list) tot += w;
    let r = rng.next() * tot;
    for (const [n, w] of list) if ((r -= w) <= 0) return n;
    return list[0][0];
  };
  const tryPlace = (x: number, z: number, inner: boolean) => {
    // distance au bord de l'herbe (chemin et plages)
    const edge = ground.grassAt(x, z);
    if (edge < 0.85) return;
    for (const [ox, oz, r] of occupied) if ((x - ox) ** 2 + (z - oz) ** 2 < r * r) return;
    const name = pickWeighted(inner ? DECOR[def.biome].inner : DECOR[def.biome].outer);
    if (inner && SOLID.test(name)) return;
    // les grands éléments restent loin du chemin
    if (/chene|sapin|saule|basalte|pic|arbre/.test(name) && edge < 2.2) return;
    const variant = rng.int(0, 2);
    const key = name + '|' + variant;
    const s = inner ? (DECOR_SIZE[name]?.[0] ?? 0.8) * rng.range(0.85, 1.2) : rng.range(0.8, 1.3);
    if (!items.has(key)) items.set(key, []);
    items.get(key)!.push({ x, y: heightAt(x, z) - 0.05, z, yaw: rng.next() * Math.PI * 2, s });
    if (/chene|sapin|saule|basalte/.test(name)) occupied.push([x, z, 1.1 * s]);
  };
  // obstacles solides (rochers, troncs) : toujours dessinés, à l'endroit exact où la simulation les connaît
  for (const o of map.obstacles) {
    const key = o.name + '|' + rng.int(0, 2);
    if (!items.has(key)) items.set(key, []);
    items.get(key)!.push({ x: o.x, y: heightAt(o.x, o.z) - 0.05, z: o.z, yaw: rng.next() * Math.PI * 2, s: o.s });
    occupied.push([o.x, o.z, o.r + 0.4]);
  }
  const innerN = Math.round(def.hw * def.hh * 0.32 * dens);
  for (let i = 0; i < innerN; i++) tryPlace(rng.range(-def.hw, def.hw), rng.range(-def.hh, def.hh), true);
  const outerN = Math.round((opts.surround ? 900 : 650) * dens);
  for (let i = 0; i < outerN; i++) {
    const x = rng.range(-W / 2 + 4, W / 2 - 4), z = rng.range(-H / 2 + 4, H / 2 - (opts.surround ? 4 : 12));
    if (Math.abs(x) < def.hw - 0.5 && Math.abs(z) < def.hh - 0.5) continue;
    if (z > def.hh + 3 && !opts.surround) continue; // dégager le bas de l'écran
    tryPlace(x, z, false);
  }
  // bordures de chemin : petites pierres, herbes et fleurs juste à côté de la terre battue
  const edgeSet = (DECOR[def.biome].inner.map(([n]) => n) as string[]).filter((n) => /herbe|fleurs|rocher|roseaux|champignon|crane|cristal/.test(n));
  if (edgeSet.length) for (const p of paths) {
    for (let d = 1; d < p.length; d += 1.1) {
      if (rng.next() > 0.55 * dens) continue;
      const i = Math.min(p.count - 1, Math.floor(d / 0.25));
      const side = rng.next() < 0.5 ? -1 : 1;
      const off = PATH_HALF_WIDTH + rng.range(0.35, 0.95);
      const x = p.xs[i] + p.nx[i] * side * off, z = p.zs[i] + p.nz[i] * side * off;
      if (!(Math.abs(x) < def.hw && Math.abs(z) < def.hh)) continue;
      if (ground.grassAt(x, z) < 0.22) continue;
      let blocked = false;
      for (const [ox, oz, r] of occupied) if ((x - ox) ** 2 + (z - oz) ** 2 < (r - 0.6) ** 2) { blocked = true; break; }
      if (blocked) continue;
      const name = edgeSet[rng.int(0, edgeSet.length - 1)];
      const key = name + '|' + rng.int(0, 2);
      if (!items.has(key)) items.set(key, []);
      items.get(key)!.push({ x, y: heightAt(x, z) - 0.01, z, yaw: rng.next() * Math.PI * 2, s: (DECOR_SIZE[name]?.[1] ?? 0.45) * rng.range(0.8, 1.2) });
    }
  }
  // rives : galets, touffes de roseaux, nénuphars (rien n'y pousse si le biome n'a pas le modèle)
  const add = (name: string, x: number, y: number, z: number, s: number) => {
    const v = rng.int(0, 1), key = name + '|' + v;
    if (!model(K.decor(def.biome, name, v)) && !model(K.decor(def.biome, name, 0))) return;
    if (!items.has(key)) items.set(key, []);
    items.get(key)!.push({ x, y, z, yaw: rng.next() * Math.PI * 2, s });
  };
  for (const [px, pz, r] of pools) {
    /** point à la distance `d` de la rive (positive vers l'herbe) dans la direction a */
    const rim = (a: number, d: number) => {
      let R = r;
      for (let k = 0; k < 4; k++) R -= ground.shoreAt(px + Math.cos(a) * R, pz + Math.sin(a) * R) - d;
      return [px + Math.cos(a) * R, pz + Math.sin(a) * R] as const;
    };
    const free = (x: number, z: number) => occupied.every(([ox, oz, q]) => (x - ox) ** 2 + (z - oz) ** 2 > (q * 0.75) ** 2);
    for (let i = 0, n = Math.round(r * 3.2); i < n; i++) {
      const [x, z] = rim(((i + rng.next() * 0.9) / n) * Math.PI * 2, rng.range(0.02, 0.34));
      if (rng.next() < 0.75 && free(x, z)) add('galets', x, heightAt(x, z) - 0.03, z, rng.range(0.6, 1.25));
    }
    const a0 = rng.next() * Math.PI * 2;
    for (let c = 0; c < 3; c++) for (let i = 0; i < 3; i++) {
      const [x, z] = rim(a0 + c * 2.1 + i * (0.75 / r), rng.range(-0.12, 0.22));
      if (free(x, z)) add('roseaux', x, heightAt(x, z) - 0.02, z, rng.range(0.7, 1.05));
    }
    for (let i = 0, n = Math.round(r * 1.6); i < n; i++) {
      const [x, z] = rim(a0 + 0.9 + ((i + rng.next() * 0.5) / n) * Math.PI * 2, -rng.range(0.55, 0.3 * r + 0.3));
      add('nenuphar', x, WATER_Y + 0.015, z, rng.range(0.8, 1.25));
    }
  }
  // buissons au pied de la grotte : ils habillent la jonction entre le rocher et la colline
  if (model(K.spawn(def.biome)) && DECOR[def.biome].outer.some(([n]) => n === 'buisson')) for (const e of entries) for (const side of [-1, 1]) for (let i = 0; i < 5; i++) {
    const out = i * 1.05 - 0.9, off = side * rng.range(2.9, 3.5);
    const x = e.x + e.ox * out - e.oz * off, z = e.z + e.oz * out + e.ox * off;
    const key = 'buisson|' + (i % 3);
    if (!items.has(key)) items.set(key, []);
    items.get(key)!.push({ x, y: heightAt(x, z) - 0.12, z, yaw: rng.next() * Math.PI * 2, s: rng.range(0.95, 1.5) });
  }
  const trees: { x: number; y: number; z: number }[] = [];
  /** un seul lot par modèle : les variantes sans modèle à elles rejoignent la première */
  const lots = new Map<THREE.BufferGeometry, { list: { x: number; y: number; z: number; yaw: number; s: number }[]; big: boolean; map: THREE.Texture | null }>();
  for (const [key, list] of items) {
    const [name, v] = key.split('|');
    const big = /chene|sapin|saule|basalte|pic|arbre/.test(name);
    if (big) for (const t of list) if (Math.abs(t.x) < W / 2 + 3 && Math.abs(t.z) < H / 2 + 3) trees.push({ x: t.x, y: t.y, z: t.z });
    // GLB importé (variante demandée, sinon variante 0), sinon art en code
    const g = model(K.decor(def.biome, name, +v)) ?? model(K.decor(def.biome, name, 0));
    const geo = g ? g.geo : decorGeometry(def.biome, name, +v), lot = lots.get(geo);
    if (lot) lot.list.push(...list);
    else lots.set(geo, { list, big, map: g ? g.map : null });
  }
  for (const [geo, l] of lots) staticInstances(geo, l.list, group, l.big && settings.shadows, l.map);

  // ------------------------------------------------ château et entrées
  // sortie vers la caméra (bas de l'écran) : château bas, pour ne pas masquer la carte
  const castle = new Castle(group, def.biome, castleAt.x, castleAt.z, castleAt.dx, castleAt.dz, castleAt.dz > 0.5 && !opts.surround, opts.surround);
  // galerie construite en code (taillée pour la colline du terrain), ouverture tournée vers la carte
  staticInstances(model(K.spawn(def.biome))?.geo ?? spawnGeometry(def.biome), entries.map((e) => ({ x: e.x, y: 0, z: e.z, yaw: Math.atan2(-e.ox, -e.oz), s: 1 })), group, settings.shadows, null, 2.8);

  // ------------------------------------------------ emplacements
  const slotPool = new InstPool((model(K.slot(false, def.biome)) ?? model(K.slot(false)))?.geo ?? slotGeometry(false), map.slots.length, group, false);
  const lockedPool = new InstPool((model(K.slot(true, def.biome)) ?? model(K.slot(true)))?.geo ?? slotGeometry(true), map.slots.length, group, false);
  slotPool.mesh.receiveShadow = true;

  return { group, theme, entries, exit, slotPool, lockedPool, heightAt, castle, trees, ground: { tex: ground.relief, w: W, h: H, sx: ground.nx - 1, sz: ground.nz - 1 } };
}
