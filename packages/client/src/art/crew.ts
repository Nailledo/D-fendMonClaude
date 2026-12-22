import * as THREE from 'three';

/**
 * Équipages des tours : squelette et gestes.
 * Un personnage a douze os (art/models/equipage.py). Une pose est un petit tableau de nombres : où sont les mains, comment
 * le buste et la tête se tournent, comment l'outil est tenu. Les coudes sont calculés : les mains arrivent donc toujours
 * exactement sur l'arc, la corde ou le bâton. On passe d'une pose à l'autre en mélangeant les tableaux.
 */
export const BONES = 12;
const BASSIN = 0, TORSE = 1, TETE = 2, BRAS_G = 3, AVANT_G = 4, BRAS_D = 5, AVANT_D = 6, ARME = 7, OS_A = 8, OS_B = 9, OS_C = 10, OS_D = 11;
/** mêmes valeurs que art/models/equipage.py */
const TAILLE = 0.2, COU = 0.47, EPAULE = 0.405, LARGE = 0.14, OS_LONG = 0.16;

/** pose : lacet du corps, saut, buste (x penché en avant, y tourné, z incliné), tête, mains, outil (x piqué, y lacet, z roulis),
 *  corde tendue, flèche en main (et tournée vers le bas quand elle sort du carquois), charge du sort, taille, main gauche sur l'outil, point libre */
const NOMS = ['yaw', 'hop', 'tx', 'ty', 'tz', 'hx', 'hy', 'hz', 'lx', 'ly', 'lz', 'rx', 'ry', 'rz', 'wx', 'wy', 'wz', 'corde', 'fleche', 'bas', 'fx', 'sq', 'deux', 'ax', 'ay', 'az'] as const;
type Nom = (typeof NOMS)[number];
const I = Object.fromEntries(NOMS.map((n, i) => [n, i])) as Record<Nom, number>;
export const NP = NOMS.length;
type V3 = readonly [number, number, number];
type Geste = Partial<Record<Nom, number>> & { l?: V3; r?: V3; a?: V3 };
export type Pose = Float32Array;
type Cle = readonly [number, Pose];

function pose(base: Pose | null, g: Geste): Pose {
  const p = base ? base.slice() : new Float32Array(NP);
  if (!base) { p[I.sq] = 1; p.set([0.17, 0.12, 0.05, -0.17, 0.12, 0.05], I.lx); }
  for (const [k, v] of Object.entries(g)) {
    if (k === 'l') p.set(v as V3, I.lx);
    else if (k === 'r') p.set(v as V3, I.rx);
    else if (k === 'a') p.set(v as V3, I.ax);
    else p[I[k as Nom]] = v as number;
  }
  return p;
}

type Outil = 'arc' | 'arbalete' | 'baton' | 'etoile' | 'boutefeu' | 'boulet' | 'manivelle' | 'epee' | 'manche' | 'lunette' | 'maillets';
export interface Metier {
  /** modèle (`crew:<modele>`) */
  modele: string;
  outil: Outil;
  /** où la main tient l'outil, et où l'autre main se pose quand on le tient à deux mains (repère de l'outil) */
  prise: V3;
  prise2?: V3;
  repos: Pose;
  /** geste joué de temps en temps au repos */
  manie: Cle[];
  /** se préparer (prendre une flèche, charger le sort, recharger) : `charge` dure `chargeT` s au plus */
  charge: Cle[];
  chargeT: number;
  tenu: Pose;
  tir: Cle[];
  tirT: number;
  /** départ du projectile (repère du personnage, tourné vers la cible) et temps du geste avant qu'il ne parte */
  bout: V3;
  delai: number;
  /** travail en boucle : durée, clés, instants des coups portés */
  boucle?: { t: number; cles: Cle[]; coups?: number[] };
  /** le travail continue même quand un ennemi approche */
  tetu?: boolean;
  /** ne tire pas : il montre la cible au tireur */
  montre?: boolean;
  /** sans le mannequin d'entraînement */
  seul?: boolean;
}

// ---------------------------------------------------------------- gestes

const joie = (b: Pose): Cle[] => {
  const h = pose(b, { yaw: 0, hop: 0.16, tx: -0.1, ty: 0, hx: -0.25, hy: 0, l: [0.21, 0.66, 0.08], r: [-0.21, 0.64, 0.1], wx: -0.2, wy: 0, wz: 0.25, corde: 0, fleche: 0, deux: 0, sq: 1.04 });
  const c = pose(h, { hop: 0, tx: 0.08, l: [0.23, 0.5, 0.12], r: [-0.23, 0.5, 0.12], sq: 0.9 });
  return [[0, b], [0.12, c], [0.24, h], [0.36, c], [0.48, h], [0.6, c], [0.72, h], [0.84, c], [1, b]];
};

/** archer : corps de profil, tête vers la cible ; la flèche va de la joue à l'arc */
function arcs(): Metier {
  const repos = pose(null, { l: [0.215, 0.23, 0.12], r: [-0.18, 0.13, 0.05], wx: 0.35, wy: 0.25, wz: -0.25 });
  const tenu = pose(repos, { yaw: -0.51, tx: 0.02, ty: -0.75, hy: 0.51, hx: 0.02, hz: -0.07, l: [0.025, 0.5, 0.42], r: [-0.165, 0.53, 0.1], wx: 0.08, wy: 0.51, wz: 0, corde: 1, fleche: 1 });
  const lache = pose(tenu, { ty: -0.88, tx: -0.06, r: [-0.27, 0.52, -0.05], l: [0.03, 0.515, 0.435], wx: -0.12, corde: 0, fleche: 0 });
  const suite = pose(tenu, { yaw: -0.4, ty: -0.45, tx: 0.03, l: [0.1, 0.42, 0.38], r: [-0.24, 0.42, 0.04], wx: 0.3, wz: 0.15, corde: 0, fleche: 0 });
  const carquois = pose(suite, { yaw: -0.25, ty: -0.12, tx: -0.04, tz: 0.08, hy: 0.3, hx: 0.12, l: [0.17, 0.34, 0.3], r: [-0.13, 0.62, -0.17], wx: 0.45, wy: 0.45, wz: -0.2 });
  const prise = pose(carquois, { fleche: 1, bas: 1, r: [-0.14, 0.68, -0.14] });
  const encoche0 = pose(tenu, { yaw: -0.38, ty: -0.42, hy: 0.38, hx: 0.16, l: [0.09, 0.42, 0.35], r: [0.05, 0.425, 0.275], wx: 0.12, wy: 0.45, corde: 0, bas: 0 });
  const encoche = pose(encoche0, { corde: 1 });
  const gratte = pose(repos, { hz: 0.12, hy: -0.2, r: [-0.17, 0.62, 0.12], tx: 0.03 });
  const essai = pose(repos, { l: [0.12, 0.42, 0.33], r: [0.09, 0.42, 0.24], hx: 0.25, wx: 0, wy: 0.2, wz: 0.2 });
  const tire = pose(essai, { r: [0.02, 0.43, 0.17], corde: 1 });
  return {
    modele: 'archer', outil: 'arc', prise: [0, 0, 0], repos, tenu, bout: [0, 0.52, 0.5], delai: 0,
    manie: [[0, repos], [0.15, gratte], [0.22, pose(gratte, { r: [-0.18, 0.66, 0.1] })], [0.29, gratte], [0.36, pose(gratte, { r: [-0.18, 0.66, 0.1] })], [0.48, repos], [0.6, essai], [0.68, pose(essai, { corde: 1 })], [0.78, tire], [0.82, essai], [1, repos]],
    charge: [[0, suite], [0.26, carquois], [0.36, prise], [0.62, encoche0], [0.68, encoche], [1, tenu]], chargeT: 0.85,
    tir: [[0, lache], [0.35, lache], [1, suite]], tirT: 0.26,
  };
}

function arbaletes(): Metier {
  const repos = pose(null, { r: [-0.09, 0.27, 0.17], wx: -0.35, wy: 0.75, wz: 0.15, deux: 1, corde: 1, fleche: 1 });
  const tenu = pose(repos, { yaw: -0.2, ty: -0.42, hy: 0.2, hz: -0.1, hx: 0.05, r: [-0.075, 0.43, 0.17], wx: 0.04, wy: 0.2, wz: 0 });
  const recul = pose(tenu, { tx: -0.16, ty: -0.5, r: [-0.09, 0.45, 0.1], wx: -0.2, corde: 0, fleche: 0, hx: -0.05 });
  const bas = pose(tenu, { yaw: 0, ty: 0, tx: 0.3, hy: 0, hx: 0.3, r: [-0.05, 0.33, 0.19], wx: 0.95, wy: 0, corde: 0, fleche: 0, deux: 0, l: [0.07, 0.21, 0.3] });
  const arme = pose(bas, { tx: 0.12, l: [0.07, 0.36, 0.22], corde: 1 });
  const carreau = pose(arme, { l: [0.16, 0.24, 0.02], tx: 0.05 });
  const pret = pose(arme, { l: [0.02, 0.36, 0.28], fleche: 1, wx: 0.6 });
  return {
    modele: 'arbaletrier', outil: 'arbalete', prise: [0, -0.055, -0.1], prise2: [0.01, -0.035, 0.1], repos, tenu, bout: [-0.04, 0.5, 0.6], delai: 0,
    manie: [[0, repos], [0.2, pose(repos, { wx: 0.1, wy: 0.2, r: [-0.06, 0.36, 0.17], hx: 0.3 })], [0.45, pose(repos, { wx: 0.1, wy: 0.35, wz: 0.5, r: [-0.06, 0.38, 0.17], hx: 0.3, hz: 0.15 })], [0.7, pose(repos, { hy: 0.5 })], [1, repos]],
    charge: [[0, bas], [0.3, arme], [0.5, carreau], [0.72, pret], [1, tenu]], chargeT: 0.75,
    tir: [[0, recul], [0.3, recul], [1, pose(tenu, { corde: 0, fleche: 0 })]], tirT: 0.22,
  };
}

/** mages au bâton : l'orbe grossit, puis le bâton pique vers la cible et le sort part du bout */
function mages(modele: string): Metier {
  const repos = pose(null, { l: [0.18, 0.15, 0.07], r: [-0.235, 0.36, 0.14], fx: 0.35 });
  const tenu = pose(repos, { tx: -0.1, ty: 0.12, hx: -0.02, l: [0.17, 0.58, 0.24], r: [-0.17, 0.49, 0.24], wx: -0.18, wz: -0.12, fx: 1.25, hop: 0.015 });
  const leve = pose(tenu, { tx: 0.06, l: [0.2, 0.36, 0.25], r: [-0.19, 0.42, 0.23], fx: 0.5, hop: 0 });
  const arme = pose(tenu, { tx: -0.2, ty: -0.3, hy: 0.2, r: [-0.23, 0.56, 0.05], l: [0.13, 0.5, 0.32], wx: -0.7, fx: 1.5 });
  const lance = pose(tenu, { tx: 0.3, ty: 0.32, hx: -0.12, hy: -0.2, r: [-0.05, 0.45, 0.36], l: [0.25, 0.4, -0.13], wx: 0.85, wz: 0, fx: 0, hop: 0.03 });
  const barbe = pose(repos, { l: [0.03, 0.42, 0.26], hx: 0.12, hy: 0.25 });
  return {
    modele, outil: 'baton', prise: [0, -0.04, 0], repos, tenu, bout: [-0.05, 0.84, 0.74], delai: 0.09,
    manie: [[0, repos], [0.2, barbe], [0.3, pose(barbe, { l: [0.03, 0.34, 0.27] })], [0.4, barbe], [0.5, pose(barbe, { l: [0.03, 0.34, 0.27] })], [0.65, repos], [0.75, pose(repos, { hop: 0.0, r: [-0.235, 0.42, 0.14], fx: 0.9 })], [0.8, pose(repos, { fx: 0.9 })], [1, repos]],
    charge: [[0, leve], [0.45, pose(leve, { l: [0.05, 0.5, 0.3], fx: 0.8 })], [0.7, pose(tenu, { l: [0.24, 0.62, 0.2], fx: 1 })], [1, tenu]], chargeT: 0.9,
    tir: [[0, arme], [0.1, arme], [0.26, lance], [0.62, lance], [1, pose(repos, { r: [-0.18, 0.42, 0.24], wx: 0.2, fx: 0.15 })]], tirT: 0.36,
  };
}

/** arcaniste : flotte, l'étoile grossit entre ses mains puis part en rayon */
function etoiles(): Metier {
  const repos = pose(null, { hop: 0.13, l: [0.22, 0.27, 0.17], r: [-0.22, 0.27, 0.17], fx: 0.45 });
  const tenu = pose(repos, { hop: 0.22, tx: -0.14, hx: 0.1, l: [0.16, 0.5, 0.25], r: [-0.16, 0.5, 0.25], fx: 1.35 });
  const leve = pose(repos, { hop: 0.12, tx: 0.08, l: [0.25, 0.42, 0.1], r: [-0.25, 0.42, 0.1], fx: 0.5 });
  const lance = pose(tenu, { tx: 0.26, hx: -0.15, hop: 0.16, l: [0.075, 0.5, 0.37], r: [-0.075, 0.5, 0.37], fx: 1.7 });
  const vide = pose(lance, { tx: 0.12, fx: 0.05, l: [0.2, 0.42, 0.3], r: [-0.2, 0.42, 0.3] });
  return {
    modele: 'arcaniste', outil: 'etoile', prise: [0, 0, 0], repos, tenu, bout: [0, 0.7, 0.5], delai: 0,
    manie: [[0, repos], [0.3, pose(repos, { yaw: 0.5, l: [0.2, 0.58, 0.14], fx: 0.9 })], [0.6, pose(repos, { yaw: -0.5, r: [-0.2, 0.58, 0.14], fx: 0.9 })], [1, repos]],
    charge: [[0, leve], [0.5, pose(tenu, { l: [0.24, 0.52, 0.18], r: [-0.24, 0.52, 0.18], fx: 0.8 })], [1, tenu]], chargeT: 1.2,
    tir: [[0, lance], [0.45, lance], [0.6, vide], [1, vide]], tirT: 0.5,
  };
}

/** nain au boutefeu : allume, se bouche les oreilles, puis recharge un boulet */
function canonniers(): Metier {
  const repos = pose(null, { l: [0.2, 0.22, 0.09], r: [-0.235, 0.25, 0.14] });
  const tenu = pose(repos, { tx: 0.06, r: [-0.14, 0.4, 0.29], l: [0.2, 0.27, 0.1], wx: 0.35, wz: -0.1 });
  const feu = pose(tenu, { tx: 0.24, r: [-0.09, 0.42, 0.35], wx: 1.15 });
  const oreilles = pose(tenu, { tx: 0.34, hx: 0.3, r: [-0.215, 0.61, 0.04], l: [0.215, 0.62, 0.04], wx: -0.5, wz: 0.3, sq: 0.8, hop: 0 });
  const ouf = pose(repos, { hx: -0.15, l: [0.17, 0.66, 0.13] });
  const ramasse = pose(repos, { yaw: 0.5, tx: 0.62, hx: 0.2, l: [0.16, 0.15, 0.27], sq: 0.9 });
  const boulet = pose(ramasse, { fx: 1 });
  const porte = pose(repos, { tx: -0.12, l: [0.12, 0.47, 0.27], fx: 1 });
  const pousse = pose(repos, { tx: 0.24, l: [0.04, 0.5, 0.37], fx: 1 });
  return {
    modele: 'artilleur', outil: 'boutefeu', prise: [0, -0.05, 0], repos, tenu, bout: [0, 0.5, 0.4], delai: 0,
    manie: [[0, repos], [0.15, ouf], [0.4, ouf], [0.5, repos], [0.62, pose(repos, { r: [-0.08, 0.36, 0.25], wx: 0.1, hx: 0.15 })], [0.85, pose(repos, { r: [-0.07, 0.34, 0.24], wx: 0.05, hx: 0.05 })], [1, repos]],
    charge: [[0, ouf], [0.22, ramasse], [0.3, boulet], [0.5, porte], [0.66, pousse], [0.7, pose(pousse, { fx: 0 })], [0.8, pose(pousse, { fx: 0, tx: 0.1 })], [1, tenu]], chargeT: 1.7,
    tir: [[0, feu], [0.1, feu], [0.24, oreilles], [0.7, oreilles], [1, ouf]], tirT: 0.75,
  };
}

/** second servant : porte les boulets à deux mains */
function chargeurs(): Metier {
  const repos = pose(null, { l: [0.18, 0.24, 0.13], r: [-0.18, 0.24, 0.13] });
  const oreilles = pose(repos, { tx: 0.34, hx: 0.3, r: [-0.215, 0.61, 0.04], l: [0.215, 0.62, 0.04], sq: 0.8 });
  const ramasse = pose(repos, { yaw: 0.9, tx: 0.66, hx: 0.15, l: [0.09, 0.14, 0.29], r: [-0.09, 0.14, 0.29], sq: 0.9 });
  const porte = pose(repos, { tx: -0.2, l: [0.1, 0.4, 0.27], r: [-0.1, 0.4, 0.27], fx: 1 });
  const pousse = pose(porte, { tx: 0.24, l: [0.08, 0.5, 0.36], r: [-0.08, 0.5, 0.36] });
  const tape = pose(repos, { l: [0.2, 0.26, 0.1], r: [-0.06, 0.42, 0.34], hx: 0.1 });
  return {
    ...canonniers(), outil: 'boulet', repos, tenu: pose(repos, { hx: -0.05, l: [0.17, 0.6, 0.13], r: [-0.18, 0.24, 0.13], tx: 0.03 }),
    manie: [[0, repos], [0.2, tape], [0.28, pose(tape, { r: [-0.06, 0.38, 0.36] })], [0.36, tape], [0.44, pose(tape, { r: [-0.06, 0.38, 0.36] })], [0.6, repos], [0.8, pose(repos, { ty: 0.35, hy: 0.5 })], [1, repos]],
    charge: [[0, repos], [0.2, ramasse], [0.28, pose(ramasse, { fx: 1 })], [0.5, porte], [0.68, pousse], [0.72, pose(pousse, { fx: 0 })], [0.86, tape], [1, repos]], chargeT: 1.7,
    tir: [[0, repos], [0.16, oreilles], [0.72, oreilles], [1, repos]], tirT: 0.75,
  };
}

/** gnome à la manivelle : il tourne de plus en plus vite, puis prend le contrecoup */
function electriciens(): Metier {
  const repos = pose(null, { l: [0.2, 0.24, 0.11], r: [-0.1, 0.36, 0.28], a: [0.05, 0.36, 0.33], fx: 0.25, tx: 0.08 });
  const tenu = pose(repos, { tx: 0.16, l: [0.17, 0.62, 0.12], fx: 1, hx: -0.1 });
  const choc = pose(repos, { tx: -0.3, hx: -0.2, hop: 0.08, l: [0.26, 0.58, 0.08], sq: 1.1, fx: 0 });
  return {
    modele: 'ingenieur', outil: 'manivelle', prise: [0, 0, 0], repos, tenu, bout: [0, 0.6, 0.3], delai: 0,
    manie: [[0, repos], [0.2, pose(repos, { l: [0.12, 0.64, 0.17], hx: -0.2 })], [0.45, pose(repos, { l: [0.12, 0.66, 0.17], hx: -0.3, fx: 0 })], [0.7, pose(repos, { hy: 0.5 })], [1, repos]],
    charge: [[0, repos], [1, tenu]], chargeT: 1.3,
    tir: [[0, choc], [0.2, pose(choc, { tz: 0.14, l: [0.28, 0.52, 0.02] })], [0.35, pose(choc, { tz: -0.14 })], [0.5, pose(choc, { tz: 0.1, hop: 0.03 })], [1, repos]], tirT: 0.5,
  };
}

function recrues(): Metier {
  const garde = pose(null, { yaw: -0.25, l: [0.12, 0.36, 0.26], r: [-0.17, 0.36, 0.18], wx: 0.25, wz: -0.1, tx: 0.05, hy: 0.25 });
  const arme = pose(garde, { yaw: -0.4, ty: -0.45, tx: -0.08, r: [-0.24, 0.58, 0.02], l: [0.1, 0.4, 0.28], wx: -0.75, wz: 0.2, hy: 0.6 });
  const coup = pose(garde, { yaw: 0, ty: 0.45, tx: 0.24, hy: -0.2, r: [0.03, 0.38, 0.35], l: [0.22, 0.32, 0.06], wx: 1.35, wz: 0.5, hop: 0.01 });
  const revers = pose(garde, { yaw: 0.1, ty: 0.55, r: [0.14, 0.46, 0.25], l: [0.25, 0.28, 0.02], wx: 0.5, wz: 1.3, hy: -0.4 });
  const taille = pose(garde, { yaw: -0.2, ty: -0.35, tx: 0.18, r: [-0.16, 0.4, 0.33], l: [0.17, 0.36, 0.22], wx: 1.2, wz: -0.9, hy: 0.35 });
  const souffle = pose(garde, { yaw: 0, tx: 0.22, hx: 0.15, hy: 0, l: [0.19, 0.18, 0.12], r: [-0.19, 0.2, 0.12], wx: 1.9 });
  return {
    modele: 'recrue', outil: 'epee', prise: [0, 0, 0], repos: garde, tenu: pose(garde, { l: [0.05, 0.4, 0.3], tx: 0.1, r: [-0.22, 0.44, 0.1], wx: -0.15 }), bout: [0, 0.5, 0.3], delai: 0,
    manie: [[0, garde], [1, garde]], charge: [[0, garde], [1, garde]], chargeT: 0.3, tir: [[0, coup], [1, garde]], tirT: 0.4, tetu: true,
    boucle: { t: 3.4, coups: [0.155, 0.315, 0.375], cles: [[0, garde], [0.1, arme], [0.16, coup], [0.24, coup], [0.32, revers], [0.38, taille], [0.45, taille], [0.54, garde], [0.62, souffle], [0.72, pose(souffle, { sq: 1.03, tx: 0.16 })], [0.8, souffle], [0.9, garde], [1, garde]] },
  };
}

/** sentinelle : au garde-à-vous, regarde à gauche et à droite, salue ; en garde quand l'ennemi approche */
function gardes(): Metier {
  const droit = pose(null, { l: [0.16, 0.33, 0.18], r: [-0.21, 0.27, 0.13], wx: 0.05, wz: -0.06, tx: -0.03 });
  const garde = pose(droit, { yaw: -0.3, l: [0.07, 0.4, 0.3], r: [-0.23, 0.46, 0.06], wx: -0.35, wz: 0.15, tx: 0.12, hy: 0.3, sq: 0.96 });
  const salue = pose(droit, { r: [-0.1, 0.5, 0.25], wx: -0.1, wz: 0, hx: -0.06, tx: -0.06 });
  return {
    ...recrues(), repos: droit, tenu: garde, seul: true, tetu: false, charge: [[0, droit], [1, garde]], chargeT: 0.35, tir: [[0, garde], [1, garde]], tirT: 0.3,
    boucle: { t: 9, cles: [[0, droit], [0.1, pose(droit, { hy: 0.7, ty: 0.15 })], [0.22, pose(droit, { hy: 0.7, ty: 0.15 })], [0.32, pose(droit, { hy: -0.7, ty: -0.15 })], [0.44, pose(droit, { hy: -0.7, ty: -0.15 })], [0.52, droit], [0.58, salue], [0.68, salue], [0.74, droit], [0.78, pose(droit, { hop: 0.05, sq: 1.03 })], [0.81, pose(droit, { sq: 0.95 })], [0.85, droit], [1, droit]] },
  };
}

/** manche à deux mains : pioche, houe */
function manches(modele: string, t: number, doux: boolean): Metier {
  const repos = pose(null, { r: [-0.1, 0.3, 0.23], deux: 1, wx: 0.1 });
  const haut = pose(repos, { tx: doux ? -0.06 : -0.2, hx: -0.05, r: [-0.08, doux ? 0.44 : 0.5, 0.2], wx: doux ? -0.1 : -0.6, wy: 0.15, sq: 1.03 });
  const coup = pose(repos, { tx: doux ? 0.32 : 0.46, hx: 0.1, r: [-0.07, 0.29, 0.21], wx: doux ? 1.3 : 1.45, sq: 0.95 });
  const essuie = pose(repos, { deux: 0, r: [-0.23, 0.27, 0.17], l: [0.12, 0.7, 0.18], wx: 0, hx: -0.18, tx: -0.05 });
  const n = doux ? 3 : 4, cles: Cle[] = [[0, repos]], coups: number[] = [];
  for (let i = 0; i < n; i++) {
    const u = (i / n) * 0.74;
    cles.push([u + 0.09, haut], [u + 0.13, coup], [u + 0.17, coup]);
    coups.push(u + 0.13);
  }
  cles.push([0.8, essuie], [0.93, pose(essuie, { l: [0.03, 0.71, 0.21] })], [1, repos]);
  return {
    modele, outil: 'manche', prise: [0, -0.2, 0], prise2: [0, 0.03, 0], repos, tenu: pose(repos, { hx: -0.1, tx: -0.05, r: [-0.13, 0.36, 0.18], wx: -0.25 }), bout: [0, 0.5, 0.3], delai: 0,
    manie: [[0, repos], [1, repos]], charge: [[0, repos], [1, repos]], chargeT: 0.3, tir: [[0, repos], [1, repos]], tirT: 0.3, tetu: true,
    boucle: { t, cles, coups },
  };
}

function cuistots(): Metier {
  const c: Cle[] = [];
  const base = pose(null, { l: [0.2, 0.24, 0.1], r: [-0.05, 0.46, 0.33], wx: 0.12, tx: 0.14, hx: 0.16 });
  for (let i = 0; i <= 12; i++) { const a = (i / 12) * Math.PI * 6; c.push([(i / 12) * 0.7, pose(base, { r: [-0.05 + 0.055 * Math.cos(a), 0.46, 0.33 + 0.05 * Math.sin(a)], wx: 0.12 - 0.1 * Math.sin(a), wz: 0.1 * Math.cos(a), ty: 0.08 * Math.cos(a) })]); }
  const goute = pose(base, { tx: -0.08, hx: -0.15, r: [-0.02, 0.63, 0.34], wx: -1.35, wz: 0.2 });
  c.push([0.78, goute], [0.86, goute], [0.92, pose(base, { l: [0.18, 0.62, 0.12], hx: -0.1, tx: 0 })], [1, base]);
  return {
    modele: 'cuistot', outil: 'manche', prise: [0, 0.03, 0], repos: base, tenu: base, bout: [0, 0.5, 0.3], delai: 0, manie: [[0, base], [1, base]], charge: [[0, base], [1, base]], chargeT: 0.3, tir: [[0, base], [1, base]], tirT: 0.3, tetu: true,
    boucle: { t: 5, cles: c },
  };
}

function guetteurs(): Metier {
  const oeil = pose(null, { hx: 0.02, tx: 0.05, r: [-0.07, 0.6, 0.31], l: [0.2, 0.24, 0.1], wx: 0.05, wy: 0.02 });
  const bas = pose(null, { r: [-0.2, 0.22, 0.12], wx: 0.9, hx: -0.08 });
  const montre = pose(bas, { l: [0.1, 0.52, 0.36], ty: -0.35, hy: 0.1, tx: 0.08 });
  return {
    modele: 'guetteur', montre: true, outil: 'lunette', prise: [0, -0.03, 0.02], repos: bas, tenu: montre, bout: [0, 0.5, 0.3], delai: 0, manie: [[0, bas], [1, bas]], charge: [[0, bas], [0.4, montre], [0.6, pose(montre, { l: [0.12, 0.46, 0.36] })], [1, montre]], chargeT: 0.7,
    tir: [[0, montre], [1, montre]], tirT: 0.3,
    boucle: { t: 8, cles: [[0, bas], [0.08, oeil], [0.26, pose(oeil, { yaw: 0.8 })], [0.46, pose(oeil, { yaw: -0.8 })], [0.56, pose(oeil, { yaw: -0.4 })], [0.64, bas], [0.76, pose(bas, { l: [0.13, 0.7, 0.2], hx: -0.2 })], [0.9, pose(bas, { l: [0.13, 0.7, 0.2], hx: -0.2, yaw: 0.4 })], [1, bas]] },
  };
}

function tambours(): Metier {
  const p = pose(null, { tx: 0.12, l: [0.14, 0.45, 0.24], r: [-0.14, 0.45, 0.24], wx: 0.5, fx: 0.5 });
  const d = pose(p, { r: [-0.11, 0.36, 0.28], wx: 1.35, tz: 0.06, ty: 0.12, hy: -0.1 }), g = pose(p, { l: [0.11, 0.36, 0.28], fx: 1.35, tz: -0.06, ty: -0.12, hy: 0.1 });
  const D = pose(d, { l: [0.17, 0.56, 0.2], fx: 0 }), G = pose(g, { r: [-0.17, 0.56, 0.2], wx: 0 });
  const deux = pose(p, { r: [-0.18, 0.62, 0.16], l: [0.18, 0.62, 0.16], wx: -0.2, fx: -0.2, tx: -0.08, hx: -0.15 });
  return {
    modele: 'tambour', outil: 'maillets', prise: [0, 0, 0], repos: p, tenu: p, bout: [0, 0.5, 0.3], delai: 0, manie: [[0, p], [1, p]], charge: [[0, p], [1, p]], chargeT: 0.3, tir: [[0, p], [1, p]], tirT: 0.3, tetu: true,
    boucle: { t: 2.4, cles: [[0, deux], [0.03, pose(d, { l: [0.11, 0.36, 0.28], fx: 1.35, ty: 0 })], [0.14, G], [0.2, D], [0.3, G], [0.4, D], [0.5, G], [0.55, D], [0.6, G], [0.7, D], [0.84, deux], [1, deux]] },
  };
}

export const METIERS: Record<string, Metier> = {
  archer: arcs(), elite: { ...arcs(), modele: 'elite', chargeT: 1.05 }, arbaletrier: arbaletes(),
  mage: mages('mage'), givre: mages('givre'), arcaniste: etoiles(),
  artilleur: canonniers(), chargeur: chargeurs(), ingenieur: electriciens(),
  recrue: recrues(), garde: gardes(), mineur: manches('mineur', 5.2, false), fermier: manches('fermier', 5.6, true), cuistot: cuistots(), guetteur: guetteurs(), tambour: tambours(),
};
const JOIES = new Map<Metier, Cle[]>();
export function joieDe(m: Metier) { let j = JOIES.get(m); if (!j) JOIES.set(m, (j = joie(m.repos))); return j; }

/** pose d'une suite de clés à l'instant `u` (0 à 1), adoucie entre deux clés */
export function sample(cles: Cle[], u: number, out: Pose) {
  let i = 0;
  while (i < cles.length - 2 && u > cles[i + 1][0]) i++;
  const a = cles[i], b = cles[Math.min(i + 1, cles.length - 1)];
  const s = b[0] > a[0] ? Math.min(1, Math.max(0, (u - a[0]) / (b[0] - a[0]))) : 1, k = s * s * (3 - 2 * s);
  for (let j = 0; j < NP; j++) out[j] = a[1][j] + (b[1][j] - a[1][j]) * k;
}

// ---------------------------------------------------------------- squelette

export interface Rig {
  /** pivots au repos (x, y, z par os) */
  piv: Float32Array;
  /** le bout qui ballotte suit la tête (1), le buste (2) ou le corps (0) */
  ballant: 0 | 1 | 2;
}
const rigs = new WeakMap<THREE.BufferGeometry, Rig>();
export function rigOf(geo: THREE.BufferGeometry): Rig {
  let r = rigs.get(geo);
  if (!r) {
    const a = geo.getAttribute('aAnim'), piv = new Float32Array(BONES * 3);
    for (let i = 0; i < a.count; i++) { const b = Math.round(a.getX(i)) * 3; piv[b] = a.getY(i); piv[b + 1] = a.getZ(i); piv[b + 2] = a.getW(i); }
    const y = piv[OS_D * 3 + 1];
    rigs.set(geo, (r = { piv, ballant: y > 0.5 ? 1 : y > 0.3 ? 2 : 0 }));
  }
  return r;
}

type M3 = Float32Array;
const m3 = () => new Float32Array(9);
/** lacet, puis piqué, puis roulis */
function euler(x: number, y: number, z: number, o: M3) {
  const cx = Math.cos(x), sx = Math.sin(x), cy = Math.cos(y), sy = Math.sin(y), cz = Math.cos(z), sz = Math.sin(z);
  o[0] = cy * cz + sy * sx * sz; o[1] = -cy * sz + sy * sx * cz; o[2] = sy * cx;
  o[3] = cx * sz; o[4] = cx * cz; o[5] = -sx;
  o[6] = -sy * cz + cy * sx * sz; o[7] = sy * sz + cy * sx * cz; o[8] = cy * cx;
}
const ID = m3(); ID[0] = ID[4] = ID[8] = 1;
const T = m3(), H = m3(), W = m3(), Q = m3(), A = m3();
const main = new Float32Array(3), autre = new Float32Array(3), w = new Float32Array(3), v = new Float32Array(3), u = new Float32Array(3);
const mulV = (m: M3, x: number, y: number, z: number, o: Float32Array, px = 0, py = 0, pz = 0) => {
  o[0] = m[0] * x + m[1] * y + m[2] * z + px; o[1] = m[3] * x + m[4] * y + m[5] * z + py; o[2] = m[6] * x + m[7] * y + m[8] * z + pz;
};

let D: Float32Array, off = 0, piv: Float32Array;
/** os `b` : rotation `m`, place du pivot, étirement ; écrit trois lignes de matrice 3 × 4 */
function put(b: number, m: M3, x: number, y: number, z: number, sx = 1, sy = 1, sz = 1) {
  const o = off + b * 12, X = piv[b * 3], Y = piv[b * 3 + 1], Z = piv[b * 3 + 2];
  for (let r = 0; r < 3; r++) {
    const a = m[r * 3] * sx, e = m[r * 3 + 1] * sy, c = m[r * 3 + 2] * sz;
    D[o + r * 4] = a; D[o + r * 4 + 1] = e; D[o + r * 4 + 2] = c;
    D[o + r * 4 + 3] = (r === 0 ? x : r === 1 ? y : z) - a * X - e * Y - c * Z;
  }
}
const cache = (b: number) => put(b, ID, 0, 0.3, 0, 0, 0, 0);

/** bras à deux os : le coude part vers l'extérieur et l'arrière ; un bras un peu court s'étire */
function bras(haut: number, bas: number, cote: number, h: Float32Array) {
  mulV(T, LARGE * cote, EPAULE - TAILLE, 0, v, 0, TAILLE, 0);
  const sx = v[0], sy = v[1], sz = v[2];
  let dx = h[0] - sx, dy = h[1] - sy, dz = h[2] - sz;
  let d = Math.hypot(dx, dy, dz) || 1e-4;
  dx /= d; dy /= d; dz /= d;
  const k = Math.min(1.35, Math.max(1, d / (OS_LONG * 1.985))), L = OS_LONG * k;
  if (d > L * 2) { d = L * 2; h[0] = sx + dx * d; h[1] = sy + dy * d; h[2] = sz + dz * d; }
  d = Math.max(d, 0.05);
  // direction du coude, perpendiculaire à la ligne épaule-main
  let px = 0.75 * cote, py = -0.65 + Math.min(0.75, Math.max(0, dy + 0.3)), pz = -0.6;
  const q = px * dx + py * dy + pz * dz;
  px -= q * dx; py -= q * dy; pz -= q * dz;
  const n = Math.hypot(px, py, pz) || 1; px /= n; py /= n; pz /= n;
  const e = Math.sqrt(Math.max(0, L * L - (d * d) / 4));
  const ex = sx + dx * d * 0.5 + px * e, ey = sy + dy * d * 0.5 + py * e, ez = sz + dz * d * 0.5 + pz * e;
  os(haut, sx, sy, sz, ex, ey, ez, px, py, pz, k);
  os(bas, ex, ey, ez, h[0], h[1], h[2], px, py, pz, k);
}
function os(b: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, px: number, py: number, pz: number, k: number) {
  let yx = ax - bx, yy = ay - by, yz = az - bz;
  const l = Math.hypot(yx, yy, yz) || 1; yx /= l; yy /= l; yz /= l;
  // devant de l'os : à l'opposé du coude
  let zx = -px, zy = -py, zz = -pz;
  const q = zx * yx + zy * yy + zz * yz; zx -= q * yx; zy -= q * yy; zz -= q * yz;
  const n = Math.hypot(zx, zy, zz) || 1; zx /= n; zy /= n; zz /= n;
  A[0] = yy * zz - yz * zy; A[3] = yz * zx - yx * zz; A[6] = yx * zy - yy * zx;
  A[1] = yx; A[4] = yy; A[7] = yz; A[2] = zx; A[5] = zy; A[8] = zz;
  put(b, A, ax, ay, az, 1, k, 1);
}

/** brin tendu entre deux points : au repos il part du pivot selon l'axe `ax` (0 x, 1 y, 2 z), sens `s`, longueur `l` */
function brin(b: number, x: number, y: number, z: number, tx: number, ty: number, tz: number, ax: 0 | 1 | 2, s: number, l: number) {
  let dx = tx - x, dy = ty - y, dz = tz - z;
  const d = Math.hypot(dx, dy, dz) || 1e-4; dx = (dx / d) * s; dy = (dy / d) * s; dz = (dz / d) * s;
  // deux axes perpendiculaires quelconques
  const hx = Math.abs(dy) < 0.9 ? 0 : 1, hy = hx ? 0 : 1;
  let ux = hy * dz, uy = -hx * dz, uz = hx * dy - hy * dx;
  const n = Math.hypot(ux, uy, uz) || 1; ux /= n; uy /= n; uz /= n;
  const vx = dy * uz - dz * uy, vy = dz * ux - dx * uz, vz = dx * uy - dy * ux;
  const j = (ax + 1) % 3, k = (ax + 2) % 3;
  Q[ax] = dx; Q[3 + ax] = dy; Q[6 + ax] = dz; Q[j] = ux; Q[3 + j] = uy; Q[6 + j] = uz; Q[k] = vx; Q[3 + k] = vy; Q[6 + k] = vz;
  put(b, Q, x, y, z, ax === 0 ? d / l : 1, ax === 1 ? d / l : 1, ax === 2 ? d / l : 1);
}

/** petits mouvements propres à chacun, tenus par l'appelant */
export interface Vif {
  t: number;
  /** hasard propre au personnage */
  seed: number;
  /** angle de la manivelle, du tourbillon des perles */
  tour: number;
  /** secondes depuis le dernier coup porté (mannequin qui tremble) */
  choc: number;
  /** balancement du bout de chapeau, du panache */
  bal: number;
  /** piqué vers la cible (rad, positif vers le bas) */
  pique: number;
}

/** Écrit les douze os du personnage dans `data` à partir de `at` (en nombres). */
export function solve(m: Metier, rig: Rig, p: Pose, f: Vif, data: Float32Array, at: number) {
  D = data; off = at; piv = rig.piv;
  const respire = Math.sin(f.t * 1.9 + f.seed) * 0.5;
  const lx = p[I.lx], ly = p[I.ly], lz = p[I.lz], rx = p[I.rx], ry = p[I.ry], rz = p[I.rz];
  put(BASSIN, ID, 0, 0, 0);
  euler(p[I.tx] + f.pique * 0.35, p[I.ty], p[I.tz], T);
  put(TORSE, T, 0, TAILLE, 0, 1 + respire * 0.012, 1 + respire * 0.014, 1 + respire * 0.02);
  // la tête est posée sur le cou, mais regarde où elle veut
  mulV(T, 0, COU - TAILLE, 0, v, 0, TAILLE + respire * 0.006, 0);
  const nx = v[0], ny = v[1], nz = v[2];
  euler(p[I.hx] + f.pique * 0.6 + respire * 0.015, p[I.hy], p[I.hz], H);
  put(TETE, H, nx, ny, nz);
  if (rig.ballant === 1) { mulV(H, piv[OS_D * 3], piv[OS_D * 3 + 1] - COU, piv[OS_D * 3 + 2], v, nx, ny, nz); euler(p[I.hx] + Math.abs(f.bal) * -0.3 + Math.sin(f.t * 2.3 + f.seed) * 0.05, p[I.hy] + f.bal, p[I.hz], Q); }
  else if (rig.ballant === 2) { mulV(T, piv[OS_D * 3], piv[OS_D * 3 + 1] - TAILLE, piv[OS_D * 3 + 2], v, 0, TAILLE, 0); euler(p[I.tx] + 0.1, p[I.ty] + f.bal * 0.5, p[I.tz], Q); }
  else { v[0] = piv[OS_D * 3]; v[1] = piv[OS_D * 3 + 1]; v[2] = piv[OS_D * 3 + 2]; euler(0.25 + Math.sin(f.t * 2.1 + f.seed) * 0.18, f.bal, 0, Q); }
  put(OS_D, Q, v[0], v[1], v[2]);

  // mains : elles suivent le buste au souffle, et tournent autour de la poitrine avec la visée
  const cp = Math.cos(f.pique), sp = Math.sin(f.pique), yaw = p[I.wy], cy = Math.cos(yaw), sy = Math.sin(yaw);
  const place = (x: number, y: number, z: number, o: Float32Array) => {
    y += respire * 0.006 - 0.42;
    // piqué autour d'un axe horizontal perpendiculaire à la visée, à hauteur de poitrine
    const a = x * sy + z * cy, b = x * cy - z * sy, a2 = a * cp + y * sp;
    o[0] = b * cy + a2 * sy; o[1] = y * cp - a * sp + 0.42; o[2] = a2 * cy - b * sy;
  };
  place(lx, ly, lz, autre); place(rx, ry, rz, main);
  euler(p[I.wx] + f.pique, p[I.wy], p[I.wz], W);
  const g = m.outil === 'arc' ? autre : main, pr = m.prise;
  mulV(W, -pr[0], -pr[1], -pr[2], w, g[0], g[1], g[2]);
  const deux = p[I.deux];
  if (deux > 0.01 && m.prise2) {
    mulV(W, m.prise2[0], m.prise2[1], m.prise2[2], v, w[0], w[1], w[2]);
    for (let i = 0; i < 3; i++) autre[i] += (v[i] - autre[i]) * deux;
  }
  const fx = p[I.fx], t = f.t;
  if (m.outil === 'manivelle') {
    w[0] = p[I.ax]; w[1] = p[I.ay]; w[2] = p[I.az];
    euler(f.tour, 0, 0, W);
    mulV(W, -0.12, 0.13, 0, main, w[0], w[1], w[2]);
  }
  bras(BRAS_G, AVANT_G, 1, autre);
  bras(BRAS_D, AVANT_D, -1, main);
  const pw = ARME * 3, PX = piv[pw], PY = piv[pw + 1], PZ = piv[pw + 2];
  /** point du repère de l'outil au repos, une fois l'outil en main */
  const surOutil = (x: number, y: number, z: number, o: Float32Array) => mulV(W, x - PX, y - PY, z - PZ, o, w[0], w[1], w[2]);
  if (m.outil !== 'boulet' && m.outil !== 'etoile') put(ARME, W, w[0], w[1], w[2]);

  switch (m.outil) {
    case 'arc': {
      const tend = p[I.corde] ** 2;
      mulV(W, 0, 0, -0.085, u, w[0], w[1], w[2]);
      const mx = u[0] + (main[0] - u[0]) * tend, my = u[1] + (main[1] - u[1]) * tend, mz = u[2] + (main[2] - u[2]) * tend;
      const b = tend > 0.05 ? Math.min(1, Math.hypot(mx - u[0], my - u[1], mz - u[2]) / 0.3) : 0;
      // l'arc plie un peu : ses pointes reviennent vers l'archer
      for (const [o, s] of [[OS_A, 1], [OS_B, -1]] as const) {
        const h = Math.abs(piv[o * 3 + 1] - PY);
        surOutil(piv[o * 3], PY + s * h, piv[o * 3 + 2], v);
        brin(o, v[0], v[1], v[2], mx, my, mz, 1, -s, h);
      }
      put(ARME, W, w[0], w[1], w[2], 1, 1 - b * 0.03, 1 + b * 0.18);
      const fl = p[I.fleche];
      if (fl < 0.04) cache(OS_C);
      else {
        const ba = p[I.bas], ox = main[0] + (mx - main[0]) * tend, oy = main[1] + (my - main[1]) * tend, oz = main[2] + (mz - main[2]) * tend;
        let dx = w[0] - ox, dy = w[1] + 0.02 - oy, dz = w[2] - oz;
        const n = Math.hypot(dx, dy, dz) || 1; dx = dx / n * (1 - ba) + 0.1 * ba; dy = dy / n * (1 - ba) - ba; dz = dz / n * (1 - ba) + 0.25 * ba;
        brin(OS_C, ox, oy, oz, ox + dx, oy + dy, oz + dz, 2, 1, Math.hypot(dx, dy, dz));
        if (fl < 0.96) { const o = off + OS_C * 12; for (let r = 0; r < 3; r++) { const c = r === 0 ? ox : r === 1 ? oy : oz; for (let k = 0; k < 4; k++) D[o + r * 4 + k] = k < 3 ? D[o + r * 4 + k] * fl : c + (D[o + r * 4 + 3] - c) * fl; } }
      }
      break;
    }
    case 'arbalete': {
      const z = 0.2 - 0.17 * p[I.corde];
      surOutil(PX, PY + 0.026, PZ + z, u);
      for (const [o, s] of [[OS_A, 1], [OS_B, -1]] as const) { surOutil(piv[o * 3], piv[o * 3 + 1], piv[o * 3 + 2], v); brin(o, v[0], v[1], v[2], u[0], u[1], u[2], 0, -s, 0.25); }
      if (p[I.fleche] > 0.3) { surOutil(PX, PY + 0.045, PZ + z, u); put(OS_C, W, u[0], u[1], u[2]); } else cache(OS_C);
      break;
    }
    case 'baton': {
      surOutil(piv[OS_A * 3], piv[OS_A * 3 + 1], piv[OS_A * 3 + 2], u);
      const s = Math.max(0, 0.35 + fx * 0.75) * (1 + Math.sin(t * 13 + f.seed) * 0.05 * fx) * (fx < 0.03 ? 0 : 1);
      euler(0, f.tour * 0.6, 0, Q);
      put(OS_A, Q, u[0], u[1], u[2], s, s, s);
      // deux lucioles tournent autour de l'orbe, d'autant plus près qu'il est chargé
      for (const [o, k] of [[OS_B, 0], [OS_C, Math.PI]] as const) {
        const a = f.tour + k, r = 0.24 - 0.09 * Math.min(1, fx), q = 0.75 + 0.3 * Math.min(1, fx);
        euler(0, -a, a * 0.5, Q);
        put(o, Q, u[0] + Math.cos(a) * r, u[1] + Math.sin(a * 1.7 + k) * 0.09, u[2] + Math.sin(a) * r, q, q, q);
      }
      break;
    }
    case 'etoile': {
      const x = (autre[0] + main[0]) / 2, y = (autre[1] + main[1]) / 2 + 0.03, z = (autre[2] + main[2]) / 2 + 0.11;
      const s = Math.max(0, 0.2 + fx * 0.8) * (1 + Math.sin(t * 17 + f.seed) * 0.08);
      euler(f.tour * 0.4, f.tour * 0.7, 0, Q);
      put(OS_A, Q, x, y, z, s, s, s);
      // trois éclats en orbite, aspirés par l'étoile quand elle se charge
      const c = Math.min(1, Math.max(0, (fx - 0.45) / 0.9));
      for (const [o, k] of [[ARME, 0], [OS_B, 2.1], [OS_C, 4.2]] as const) {
        const a = f.tour * 0.8 + k, r = 0.42 - 0.2 * c;
        euler(0.35, a, 0.3, Q);
        put(o, Q, x * c + Math.cos(a) * r, 0.42 + (y - 0.42) * c + Math.sin(t * 2 + k) * 0.06, z * c + Math.sin(a) * r, 1, 1, 1);
      }
      break;
    }
    case 'boutefeu':
    case 'boulet': {
      if (m.outil === 'boutefeu') {
        surOutil(piv[OS_A * 3], piv[OS_A * 3 + 1], piv[OS_A * 3 + 2], u);
        const s = 1 + Math.sin(t * 19 + f.seed) * 0.12 + Math.sin(t * 31) * 0.08;
        put(OS_A, ID, u[0], u[1], u[2], s, s * 1.15, s);
      } else { cache(ARME); cache(OS_A); }
      if (fx > 0.02) {
        const deuxMains = m.outil === 'boulet' ? 0.5 : 0;
        put(OS_B, ID, autre[0] + (main[0] - autre[0]) * deuxMains, autre[1] + 0.05 + (main[1] - autre[1]) * deuxMains, autre[2] + 0.075 + (main[2] - autre[2]) * deuxMains, fx, fx, fx);
      } else cache(OS_B);
      cache(OS_C);
      break;
    }
    case 'epee': {
      euler(0.05, 0.35 + p[I.ty] * 0.3, 0, Q);
      mulV(Q, 0, 0, 0.055, u, autre[0], autre[1], autre[2]);
      put(OS_A, Q, u[0], u[1], u[2]);
      if (m.seul) { cache(OS_B); cache(OS_C); break; }
      const s = f.choc < 1.2 ? Math.exp(-f.choc * 3.6) * Math.sin(f.choc * 26) * 0.42 : 0;
      euler(Math.abs(s) * 0.8, Math.PI + s, s * 0.4, Q);
      put(OS_B, Q, 0, 0, 0.6);
      cache(OS_C);
      break;
    }
    case 'maillets': euler(p[I.fx], 0, 0, Q); put(OS_A, Q, autre[0], autre[1], autre[2]); cache(OS_B); cache(OS_C); break;
    default: cache(OS_A); cache(OS_B); cache(OS_C);
  }
}

/** pose figée d'un personnage, cuite dans une géométrie simple (portraits, aperçus) : mêmes attributs que les autres modèles */
export function figer(geo: THREE.BufferGeometry, m: Metier, at: { x: number; y: number; z: number; yaw: number; s: number }, teinte: THREE.Color): THREE.BufferGeometry {
  const d = new Float32Array(BONES * 12), rig = rigOf(geo), p = m.boucle ? m.repos : m.tenu;
  solve(m, rig, p, { t: 0, seed: 0, tour: 0.8, choc: 9, bal: 0, pique: 0 }, d, 0);
  const lod = (geo.userData.lods as THREE.BufferAttribute[] | undefined)?.[1];
  const g = lod ? new THREE.BufferGeometry() : geo.clone(), pos = geo.attributes.position, nor = geo.attributes.normal, col = geo.attributes.color, an = geo.getAttribute('aAnim'), sk = geo.getAttribute('aSkin'), n = pos.count;
  if (lod) g.setIndex(lod);
  const P = new Float32Array(n * 3), N = new Float32Array(n * 3), C = new Float32Array(n * 3), S = new Float32Array(n * 3), a4 = new Float32Array(n * 4);
  const yaw = at.yaw + p[I.yaw], c = Math.cos(yaw), s = Math.sin(yaw);
  for (let i = 0; i < n; i++) {
    const o = Math.round(an.getX(i)) * 12, x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i), a = nor.getX(i), b = nor.getY(i), e = nor.getZ(i);
    const X = d[o] * x + d[o + 1] * y + d[o + 2] * z + d[o + 3], Y = d[o + 4] * x + d[o + 5] * y + d[o + 6] * z + d[o + 7] + p[I.hop], Z = d[o + 8] * x + d[o + 9] * y + d[o + 10] * z + d[o + 11];
    P[i * 3] = at.x + (X * c + Z * s) * at.s; P[i * 3 + 1] = at.y + Y * at.s; P[i * 3 + 2] = at.z + (-X * s + Z * c) * at.s;
    const nx = d[o] * a + d[o + 1] * b + d[o + 2] * e, ny = d[o + 4] * a + d[o + 5] * b + d[o + 6] * e, nz = d[o + 8] * a + d[o + 9] * b + d[o + 10] * e, l = Math.hypot(nx, ny, nz) || 1;
    N[i * 3] = (nx * c + nz * s) / l; N[i * 3 + 1] = ny / l; N[i * 3 + 2] = (-nx * s + nz * c) / l;
    const t = sk.getX(i), ti = t > 0.75, jo = t > 0.25 && !ti;
    C[i * 3] = col.getX(i) * (ti ? teinte.r : 1); C[i * 3 + 1] = col.getY(i) * (ti ? teinte.g : 1); C[i * 3 + 2] = col.getZ(i) * (ti ? teinte.b : 1);
    S[i * 3 + 1] = sk.getY(i); S[i * 3 + 2] = sk.getZ(i);
    a4[i * 4] = jo ? 7 : 0;
  }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3));
  g.setAttribute('aSkin', new THREE.BufferAttribute(S, 3)); g.setAttribute('aAnim', new THREE.BufferAttribute(a4, 4)); g.setAttribute('aWeight', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
  return g;
}
export const POSE = I;
