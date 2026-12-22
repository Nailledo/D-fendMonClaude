import { DT, sec } from './constants';
import { PropKind } from './data/props';
import { boundaryPoint, type RuntimeMap } from './mapgen';

/**
 * Marche directe du héros (vue à la première personne).
 * Les mêmes règles servent à la simulation et à la prédiction du client : le joueur voit son pas tout de suite,
 * et la position prédite retombe sur celle du serveur.
 *
 * Les directions sont des caps sur 8 bits : 0 regarde vers +z, 64 vers +x (cap = atan2(dx, dz)).
 */

/** sans nouvelle du joueur pendant ce temps, le héros s'arrête… */
export const DRIVE_STOP = sec(0.5);
/** … puis reprend sa conduite automatique */
export const DRIVE_FREE = sec(5);
/** vitesse à reculons, et en frappant */
const BACK = 0.7, HITTING = 0.65;
/** allure envoyée sur 2 bits : à l'arrêt, au pas, au trot, pleine vitesse */
const PACE = [0, 0.4, 0.7, 1];

/** cap 8 bits → direction ; arrondi pour être identique d'un moteur JavaScript à l'autre */
const COS: number[] = [], SIN: number[] = [];
for (let i = 0; i < 256; i++) {
  const a = (i / 256) * Math.PI * 2;
  COS.push(Math.round(Math.cos(a) * 1e6) / 1e6);
  SIN.push(Math.round(Math.sin(a) * 1e6) / 1e6);
}
export const headingX = (h: number) => SIN[h & 255];
export const headingZ = (h: number) => COS[h & 255];
/** angle (radians) → cap 8 bits, et inversement */
export const toHeading = (yaw: number) => Math.round((yaw / (Math.PI * 2)) * 256) & 255;
export const fromHeading = (h: number) => (h / 256) * Math.PI * 2;

export interface DriveInput {
  /** cap de la marche */
  dir: number;
  /** cap du regard */
  look: number;
  /** allure, 0 à 3 */
  pace: number;
  /** attaque tenue */
  hit: boolean;
  /** numéro de l'ordre, renvoyé dans l'état de la partie pour mesurer le délai */
  seq: number;
}

/** Ordre de marche sur un seul entier : le journal des parties de survie reste léger. */
export function packDrive(d: DriveInput): number {
  return (d.dir & 255) | ((d.look & 255) << 8) | ((d.pace & 3) << 16) | (d.hit ? 1 << 18 : 0) | ((d.seq & 255) << 19);
}

export function unpackDrive(v: unknown): DriveInput | null {
  if (typeof v !== 'number' || !Number.isInteger(v) || v < 0 || v >= 1 << 27) return null;
  return { dir: v & 255, look: (v >> 8) & 255, pace: (v >> 16) & 3, hit: ((v >> 18) & 1) === 1, seq: (v >> 19) & 255 };
}

/** Distance parcourue en un tick. */
export function driveStep(speed: number, d: Pick<DriveInput, 'dir' | 'look' | 'pace' | 'hit'>): number {
  const turn = (d.dir - d.look) & 255;
  const back = turn > 72 && turn < 184;
  return speed * DT * PACE[d.pace] * (back ? BACK : 1) * (d.hit ? HITTING : 1);
}

/** obstacles fixes (mares, décor solide) : x, z, rayon (marge du corps comprise) */
export function solidsOf(map: RuntimeMap): number[] {
  const c: number[] = [];
  for (const [px, pz, r] of map.def.pools ?? []) c.push(px, pz, r + 0.3);
  for (const o of map.obstacles) c.push(o.x, o.z, o.r + 0.28);
  for (const p of map.props) c.push(p.x, p.z, (p.kind === PropKind.Camp ? 1.1 : 0.4) + 0.28);
  return c;
}

/** rayon d'une tour, marge du corps comprise */
export const TOWER_R = 1.05;

/** Ramène un point hors des obstacles (sur leur bord) ; renvoie vrai s'il a bougé. */
export function pushOutOf(solids: number[], towers: Iterable<{ x: number; z: number }>, p: { x: number; z: number }): boolean {
  let moved = false;
  const out = (cx: number, cz: number, r: number) => {
    const dx = p.x - cx, dz = p.z - cz, d2 = dx * dx + dz * dz;
    if (d2 >= r * r) return;
    const d = Math.sqrt(d2);
    moved = true;
    if (d < 1e-4) { p.x = cx + r; return; }
    p.x = cx + (dx / d) * (r + 0.01);
    p.z = cz + (dz / d) * (r + 0.01);
  };
  for (let pass = 0; pass < 2; pass++) {
    for (let i = 0; i < solids.length; i += 3) out(solids[i], solids[i + 1], solids[i + 2]);
    for (const t of towers) out(t.x, t.z, TOWER_R);
  }
  return moved;
}

/** mur droit : (x, z) sur le mur, (dx, dz) vers l'extérieur de la carte, demi-largeur */
interface Wall { x: number; z: number; dx: number; dz: number; w: number }

/** Ce qui arrête un héros à pied, en plus des tours : obstacles, bords de la carte, château et collines des entrées. */
export interface DriveGround { solids: number[]; walls: Wall[]; hw: number; hh: number }

export function driveGround(map: RuntimeMap): DriveGround {
  const { hw, hh } = map.def;
  const walls: Wall[] = [];
  // devant la porte du château : la façade s'étend de part et d'autre du chemin
  const p = map.paths[0], ex = boundaryPoint(p, hw, hh, true), j = Math.min(p.count - 1, ex.i + 10);
  wall(p.xs[j] - p.xs[ex.i], p.zs[j] - p.zs[ex.i], ex, 0.2, 11);
  // bouche des galeries d'où sortent les ennemis
  for (const q of map.paths) {
    const b = boundaryPoint(q, hw, hh, false), k = Math.min(q.count - 1, b.i + 3);
    wall(q.xs[b.i] - q.xs[k], q.zs[b.i] - q.zs[k], b, -0.9, 7);
  }
  function wall(dx: number, dz: number, at: { x: number; z: number }, off: number, w: number) {
    const l = Math.sqrt(dx * dx + dz * dz) || 1;
    dx /= l; dz /= l;
    walls.push({ x: at.x + dx * off, z: at.z + dz * off, dx, dz, w });
  }
  return { solids: solidsOf(map), walls, hw, hh };
}

/** Avance d'un pas en glissant le long des obstacles. */
export function driveMove(g: DriveGround, towers: Iterable<{ x: number; z: number }>, p: { x: number; z: number }, dir: number, step: number) {
  p.x += headingX(dir) * step;
  p.z += headingZ(dir) * step;
  pushOutOf(g.solids, towers, p);
  for (const w of g.walls) {
    const ox = p.x - w.x, oz = p.z - w.z;
    const a = ox * w.dx + oz * w.dz;
    if (a <= 0 || Math.abs(ox * w.dz - oz * w.dx) > w.w) continue;
    p.x -= w.dx * a;
    p.z -= w.dz * a;
  }
  p.x = Math.max(-g.hw, Math.min(g.hw, p.x));
  p.z = Math.max(-g.hh, Math.min(g.hh, p.z));
}
