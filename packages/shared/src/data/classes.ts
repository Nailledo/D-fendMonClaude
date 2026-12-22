import { DmgType } from '../types';
import type { HeroSkillDef } from './heroes';

/**
 * Arbre du héros : six classes, une page d'arbre chacune.
 *
 * Tous les héros commencent identiques : l'Aventurier (mêmes statistiques, Coup puissant, Second souffle, Élan héroïque).
 * L'apparence (neuf personnages sans nom, qui portent le pseudo du joueur) n'est qu'un « skin ».
 *
 * Chaque classe a sa **page**, payée avec les mêmes points : passer d'une classe à l'autre ne coûte rien et ne perd rien.
 * - Au pied de l'arbre, la **maîtrise** : la compétence de la classe. Son premier rang donne la classe.
 * - Trois **voies** en montent. Chacune porte une technique, deux passifs et un ultime, ouverts par les points déjà
 *   dépensés plus bas dans la voie (`GATES`). Chaque point dépensé dans une voie donne aussi son **don** (statistiques).
 * - Une compétence a trois **rangs** (+15 % de puissance par rang) ; au troisième, elle s'**éveille** : un effet au choix
 *   parmi deux, qu'on peut changer à tout moment.
 * - La **volonté**, au cœur de l'arbre, ouvre un quatrième emplacement de passif.
 *
 * On part au combat avec un **équipement** : la maîtrise, une technique et un ultime (de n'importe quelles voies apprises),
 * et trois passifs (quatre avec la volonté).
 *
 * Indices des nœuds : 0 maîtrise ; voie j, étage k → 1 + 4 j + k (0 technique, 1 et 2 passifs, 3 ultime) ; 13 volonté.
 */

/** Style d'animation : 1 épée, 2 arc, 3 marteau, 4 bâton. */
export type WeaponStyle = 1 | 2 | 3 | 4 | 5 | 6;

/**
 * Effets d'un éveil. La simulation les applique tous de la même façon, quelle que soit la compétence
 * (voir `Sim.heroSkill`), et `wakeText` en tire la description : ce qui est écrit est ce qui se passe.
 */
export interface SkillMods {
  /** puissance (dégâts, soins, boucliers, invocations), rayon, durée : fractions en plus */
  pow?: number;
  area?: number;
  dur?: number;
  /** recharge en moins (fraction) */
  cd?: number;
  /** la compétence se répète après 0,7 s, à cette fraction de sa puissance */
  echo?: number;
  /** le sol reste en feu (secondes) */
  burn?: number;
  /** ralentissement (fraction, 3 s), étourdissement (secondes), armure retirée (fraction, 5 s), dégâts subis en plus (fraction, 4 s) */
  slow?: number;
  stun?: number;
  shred?: number;
  curse?: number;
  /** part des dégâts rendue au héros en PV */
  leech?: number;
  /** bouclier du héros et des soldats proches (fraction des PV du héros) */
  shield?: number;
  /** cadence du héros en plus pendant 6 s (fraction) */
  rage?: number;
  /** achève les ennemis touchés sous ce seuil de PV (hors boss) */
  exec?: number;
  /** invocations, coups, rebonds, obus… en plus */
  count?: number;
}
export interface Wake { name: string; mods: SkillMods; /** ce que `count` ajoute, en clair */ more?: string }

export interface ClassSkill extends HeroSkillDef {
  id: string;
  /** les deux éveils au choix, au rang III (absents : compétences de l'Aventurier) */
  wake?: [Wake, Wake];
}

const pc = (v: number) => `${Math.round(Math.abs(v) * 100)} %`;
const num = (v: number) => String(Math.round(v * 10) / 10).replace('.', ',');
/** Description d'un éveil, écrite d'après ses effets. */
export function wakeText(w: Wake): string {
  const m = w.mods, t: string[] = [];
  if (w.more) t.push(w.more);
  if (m.echo) t.push(`se répète aussitôt, à ${pc(m.echo)} de sa puissance`);
  if (m.pow) t.push(`${m.pow > 0 ? '+' : '−'}${pc(m.pow)} de puissance`);
  if (m.area) t.push(`zone plus large de ${pc(m.area)}`);
  if (m.dur) t.push(`dure ${pc(m.dur)} de plus`);
  if (m.cd) t.push(`recharge plus courte de ${pc(m.cd)}`);
  if (m.burn) t.push(`laisse le sol en feu ${num(m.burn)} s`);
  if (m.stun) t.push(`étourdit ${num(m.stun)} s`);
  if (m.slow) t.push(`ralentit de ${pc(m.slow)} pendant 3 s`);
  if (m.shred) t.push(`brise l’armure (−${pc(m.shred)}, 5 s)`);
  if (m.curse) t.push(`les ennemis touchés subissent ${pc(m.curse)} de dégâts en plus pendant 4 s`);
  if (m.exec) t.push(`achève les ennemis sous ${pc(m.exec)} de PV (sauf les boss)`);
  if (m.leech) t.push(`rend au héros ${pc(m.leech)} des dégâts infligés`);
  if (m.shield) t.push(`bouclier de ${pc(m.shield)} des PV du héros, pour lui et les soldats proches`);
  if (m.rage) t.push(`le héros attaque ${pc(m.rage)} plus vite pendant 6 s`);
  const s = t.join(' ; ');
  return s ? s.charAt(0).toUpperCase() + s.slice(1) + '.' : '';
}

/** Statistiques que les nœuds font progresser (par rang). */
export type StatKind = 'hp' | 'dmg' | 'rate' | 'armor' | 'regen' | 'cd' | 'range' | 'speed' | 'skill' | 'summon';

const pct = (v: number) => String(Math.round(v * 1000) / 10).replace('.', ',') + ' %';
export const STAT_LABEL: Record<StatKind, (v: number) => string> = {
  hp: (v) => `+${pct(v)} de PV`,
  dmg: (v) => `+${pct(v)} de dégâts`,
  rate: (v) => `+${pct(v)} de cadence`,
  armor: (v) => `+${pct(v)} d’armure`,
  regen: (v) => `+${pct(v)} de régénération`,
  cd: (v) => `−${pct(v)} de recharge`,
  range: (v) => `+${String(Math.round(v * 100) / 100).replace('.', ',')} de portée`,
  speed: (v) => `+${pct(v)} de vitesse`,
  skill: (v) => `+${pct(v)} de puissance des compétences`,
  summon: (v) => `+${pct(v)} de puissance des invocations`,
};

export type TreeNode =
  /** `slot` : emplacement en partie (0 maîtrise, 1 technique, 2 ultime) */
  | { kind: 'skill'; slot: 0 | 1 | 2; skill: ClassSkill; costs: number[] }
  | { kind: 'passive'; id: string; name: string; desc: string; costs: number[]; icon: string }
  | { kind: 'will'; name: string; desc: string; costs: number[]; icon: string };
type PassiveNode = Extract<TreeNode, { kind: 'passive' }>;

export interface ClassRoute {
  name: string;
  desc: string;
  /** don de la voie : statistiques gagnées pour chaque point qu'on y dépense */
  gift: [StatKind, number][];
  tech: ClassSkill;
  passives: [PassiveNode, PassiveNode];
  ult: ClassSkill;
}

export interface ClassDef {
  id: string;
  name: string;
  role: string;
  desc: string;
  /** animation */
  style: WeaponStyle;
  /** arme tenue (modèle) : 1 épée longue, 2 arc, 3 marteau et bouclier, 4 bâton à orbe, 5 bâton à crâne, 6 lance-fioles, 7 épée courte */
  weapon: number;
  color: number;
  hp: number;
  hpPerLevel: number;
  dmg: [number, number];
  dmgPerLevel: number;
  dmgType: DmgType;
  cooldown: number;
  armor: number;
  speed: number;
  regen: number;
  /** 0 = mêlée */
  range: number;
  /** compétence de la classe (racine) */
  a: ClassSkill;
  routes: [ClassRoute, ClassRoute, ClassRoute];
}

/** coût de chaque rang */
export const MASTER_COSTS = [1, 1, 2];
export const TECH_COSTS = [1, 1, 2];
export const ULT_COSTS = [2, 1, 2];
export const PASSIVE_COST = 2;
export const WILL_COST = 3;

const sk = (id: string, name: string, short: string, icon: string, desc: string, cd: number, targeted: boolean, range?: number, wake?: [Wake, Wake]): ClassSkill =>
  ({ id, name, short, icon, desc, cd, unlock: 1, targeted, range, wake });
const w = (name: string, mods: SkillMods, more?: string): Wake => ({ name, mods, more });
const pas = (id: string, name: string, desc: string, icon: string): PassiveNode => ({ kind: 'passive', id, name, desc, costs: [PASSIVE_COST], icon });
const route = (name: string, desc: string, gift: ClassRoute['gift'], tech: ClassSkill, a: PassiveNode, b: PassiveNode, ult: ClassSkill): ClassRoute =>
  ({ name, desc, gift, tech, passives: [a, b], ult });

/** L'Aventurier : le héros sans vocation (identique pour tous au départ). */
export const AVENTURIER = {
  name: 'Aventurier', role: 'Sans vocation', style: 1 as WeaponStyle, weapon: 7, color: 0x8d6e63,
  desc: 'Un peu de tout, beaucoup de courage. Choisissez une classe dans l’arbre du héros pour lui donner une voie.',
  hp: 230, hpPerLevel: 19, dmg: [12, 19] as [number, number], dmgPerLevel: 2.3, dmgType: DmgType.Phys, cooldown: 1, armor: 0.25, speed: 3, regen: 5, range: 0,
  skills: [
    sk('coup', 'Coup puissant', 'Coup', 'strike', 'Frappe les ennemis autour de lui.', 10, false),
    sk('souffle', 'Second souffle', 'Souffle', 'breath', 'Récupère 35 % de ses PV.', 25, false),
    sk('elan', 'Élan héroïque', 'Élan', 'ultSword', 'Frappe large autour de lui ; lui et les soldats proches se couvrent d’un bouclier.', 60, false),
  ] as [ClassSkill, ClassSkill, ClassSkill],
};

export const CLASSES: ClassDef[] = [
  {
    id: 'epeiste', name: 'Épéiste', role: 'Mêlée, dégâts', style: 1, weapon: 1, color: 0x3b82f6,
    desc: 'Une lame, un panache, et beaucoup trop de confiance en soi.',
    hp: 245, hpPerLevel: 20, dmg: [13, 21], dmgPerLevel: 2.6, dmgType: DmgType.Phys, cooldown: 0.9, armor: 0.3, speed: 3.1, regen: 5, range: 0,
    a: sk('charge', 'Charge héroïque', 'Charge', 'charge', 'Fonce vers le curseur, dans la limite de sa portée, et blesse tous les ennemis sur son passage.', 12, true, 7,
          [w('Bélier', { stun: 1.4, shred: 0.25 }), w('Sans répit', { cd: 0.3, rage: 0.25 })]),
    routes: [
      route('Duelliste', 'Coups critiques et frappes éclair.', [['dmg', 0.0125], ['rate', 0.0125]],
        sk('tourbillon', 'Tourbillon', 'Tourbillon', 'spin', 'Tournoie en frappant trois fois tous les ennemis autour de lui.', 14, false, undefined,
          [w('Œil du cyclone', { area: 0.3, count: 1 }, 'un quatrième tour de lame'), w('Danse écarlate', { leech: 0.3 })]),
        pas('riposte', 'Riposte', '20 % de chances d’infliger des dégâts doublés.', 'crit'),
        pas('execution', 'Exécution', 'Ses coups critiques infligent le triple des dégâts.', 'skull'),
        sk('lames', 'Mille lames', 'Mille lames', 'blades', 'En un éclair, frappe durement les six ennemis les plus solides autour de lui.', 60, false, undefined,
          [w('Mille et une lames', { count: 3 }, 'frappe trois ennemis de plus'), w('Coup de grâce', { exec: 0.15 })])),
      route('Chevalier', 'Mène les soldats au combat.', [['hp', 0.0125], ['armor', 0.01]],
        sk('ralliement', 'Cri de ralliement', 'Ralliement', 'rally', 'Soigne les soldats proches et augmente leurs dégâts pendant 6 s.', 20, false, undefined,
          [w('Chant de guerre', { dur: 0.6 }), w('Cri protecteur', { shield: 0.25 })]),
        pas('vaillant', 'Cœur vaillant', 'Les soldats proches subissent 15 % de dégâts en moins.', 'shield'),
        pas('inspiration', 'Inspiration', 'Les soldats proches infligent 25 % de dégâts en plus.', 'flag'),
        sk('ethan', 'Pour Ethan !', 'Pour Ethan', 'ultSword', 'Frappe titanesque en zone et bouclier sur les soldats autour.', 60, false, undefined,
          [w('Serment tenu', { echo: 0.5 }), w('Rempart du cœur', { shield: 0.35, area: 0.2 })])),
      route('Lame-tempête', 'Le vent dans la lame : ondes et cyclones.', [['speed', 0.0125], ['skill', 0.0125]],
        sk('onde', 'Onde tranchante', 'Onde', 'wind', 'Une lame d’air traverse les ennemis en ligne et les repousse.', 12, true, undefined,
          [w('Double tranchant', { echo: 0.6 }), w('Bise coupante', { slow: 0.4, shred: 0.2 })]),
        pas('saignement', 'Saignement', 'Ses coups font saigner (dégâts pendant 4 s).', 'drop'),
        pas('fureur', 'Fureur', 'Sous 50 % de ses PV : +30 % de dégâts.', 'roar'),
        sk('cyclone', 'Cyclone', 'Cyclone', 'wind', 'Un cyclone de lames ravage la zone visée pendant 5 s.', 60, true, 9,
          [w('Tempête', { area: 0.3, dur: 0.2 }), w('Aspiration', { slow: 0.55, pow: 0.1 })])),
    ],
  },
  {
    id: 'gardien', name: 'Gardien', role: 'Tank, protection', style: 3, weapon: 3, color: 0x64748b,
    desc: 'Un mur avec des bras. Les ennemis s’y cassent les dents, les soldats s’y abritent.',
    hp: 330, hpPerLevel: 26, dmg: [12, 19], dmgPerLevel: 2.2, dmgType: DmgType.Phys, cooldown: 1, armor: 0.45, speed: 2.6, regen: 6, range: 0,
    a: sk('marteau', 'Coup de marteau', 'Marteau', 'hammer', 'Frappe le sol et étourdit les ennemis autour.', 12, false, undefined,
          [w('Onde de choc', { area: 0.35 }), w('Brise-casque', { shred: 0.35, pow: 0.2 })]),
    routes: [
      route('Bastion', 'Encaisse tout, renvoie les coups.', [['armor', 0.01], ['hp', 0.0125]],
        sk('defi', 'Défi', 'Défi', 'roar', 'Étourdit les ennemis autour et se couvre d’un bouclier.', 16, false, undefined,
          [w('Provocation', { area: 0.35, curse: 0.2 }), w('Mur vivant', { shield: 0.3 })]),
        pas('enclume', 'Peau d’enclume', '+15 % d’armure et régénération plus rapide.', 'shield'),
        pas('epines', 'Épines', 'Renvoie 25 % des dégâts de mêlée reçus.', 'thorns'),
        sk('rempart', 'Rempart', 'Rempart', 'bulwark', 'Bouclier massif sur lui et les soldats proches ; les ennemis autour sont étourdis.', 60, false, undefined,
          [w('Forteresse', { pow: 0.4 }), w('Contrecoup', { echo: 0.6 })])),
      route('Protecteur', 'Garde les soldats en vie.', [['regen', 0.06], ['cd', 0.01]],
        sk('egide', 'Égide', 'Égide', 'bulwark', 'Bouclier sur lui et les soldats proches.', 18, false, undefined,
          [w('Égide partagée', { area: 0.4, pow: 0.15 }), w('Toujours prêt', { cd: 0.3 })]),
        pas('garde', 'Garde rapprochée', 'Les soldats proches subissent 20 % de dégâts en moins.', 'shield'),
        pas('soin', 'Présence apaisante', 'Les soldats proches régénèrent 2 % de leurs PV par seconde.', 'breath'),
        sk('sanctuaire', 'Sanctuaire', 'Sanctuaire', 'sanctuary', 'Soigne entièrement le héros et les soldats proches, et les protège d’un bouclier.', 60, false, undefined,
          [w('Terre sacrée', { cd: 0.25 }), w('Grande lumière', { pow: 0.5, area: 0.3 })])),
      route('Briseur', 'Fait trembler le sol et plier les armures.', [['dmg', 0.0125], ['skill', 0.0125]],
        sk('seisme', 'Séisme', 'Séisme', 'quake', 'Fend le sol autour de lui : dégâts et ennemis ralentis de 50 % pendant 3 s.', 14, false, undefined,
          [w('Réplique', { echo: 0.6 }), w('Faille brûlante', { burn: 4 })]),
        pas('commotion', 'Commotion', '15 % de chances d’étourdir 1 s à chaque coup.', 'crit'),
        pas('lourd', 'Coups lourds', 'Ses coups brisent l’armure (−25 % pendant 4 s).', 'hammer'),
        sk('colere', 'Colère du titan', 'Colère', 'hammer', 'Trois coups de marteau titanesques autour de lui ; les ennemis restent étourdis 3 s.', 60, false, undefined,
          [w('Titan furieux', { rage: 0.4, pow: 0.1 }), w('Fracas', { shred: 0.4, area: 0.2 })])),
    ],
  },
  {
    id: 'archer', name: 'Archer', role: 'Distance, volants', style: 2, weapon: 2, color: 0x16a34a,
    desc: 'Ne rate jamais sa cible, sauf quand on lui parle pendant qu’il vise.',
    hp: 165, hpPerLevel: 13, dmg: [11, 17], dmgPerLevel: 2, dmgType: DmgType.Phys, cooldown: 0.75, armor: 0.1, speed: 3.3, regen: 4, range: 6.5,
    a: sk('perce', 'Flèche perçante', 'Perçante', 'pierce', 'Une flèche qui traverse tous les ennemis en ligne.', 10, true, undefined,
          [w('Flèche jumelle', { echo: 0.6 }), w('Pointe de givre', { slow: 0.4 })]),
    routes: [
      route('Tireur d’élite', 'Un tir, un ennemi en moins.', [['dmg', 0.0125], ['range', 0.08]],
        sk('visee', 'Tir ajusté', 'Ajusté', 'target', 'Un tir dévastateur sur le point visé.', 12, true, 10,
          [w('Point faible', { exec: 0.2 }), w('Main sûre', { cd: 0.3 })]),
        pas('oeil', 'Œil perçant', '20 % de chances d’infliger des dégâts doublés.', 'eye'),
        pas('tirmortel', 'Tir mortel', '6 % de chances que ses flèches tuent net un ennemi (hors boss).', 'skull'),
        sk('jugement', 'Flèche du jugement', 'Jugement', 'target', 'Une flèche céleste frappe l’ennemi le plus solide de la carte (dégâts purs).', 60, false, undefined,
          [w('Double sentence', { echo: 0.6 }), w('Marque céleste', { curse: 0.4, pow: 0.15 })])),
      route('Pisteur', 'Des flèches partout, tout le temps.', [['rate', 0.0125], ['speed', 0.0125]],
        sk('pluie', 'Pluie de flèches', 'Pluie', 'rain', 'Arrose une zone pendant 3 s.', 18, true, undefined,
          [w('Averse', { area: 0.3, dur: 0.35 }), w('Pointes lourdes', { slow: 0.35, shred: 0.15 })]),
        pas('multi', 'Double tir', 'Chaque tir frappe aussi un second ennemi.', 'pierce'),
        pas('portee', 'Vue de faucon', '+1,5 de portée de tir.', 'eye'),
        sk('aube', 'Volée de l’aube', 'Volée', 'dawn', 'Une salve dorée qui frappe tous les ennemis à portée.', 60, false, undefined,
          [w('Salve continue', { echo: 0.5 }), w('Aube dorée', { rage: 0.4 })])),
      route('Trappeur', 'Pièges, filets et poison.', [['skill', 0.0125], ['hp', 0.0125]],
        sk('piege', 'Piège à mâchoires', 'Piège', 'trap', 'Pose un piège au point visé : il blesse les ennemis et les cloue presque sur place pendant 6 s.', 12, true, 8,
          [w('Mâchoires jumelles', { count: 1 }, 'un second piège se pose à côté'), w('Dents d’acier', { pow: 0.4, curse: 0.15 })]),
        pas('venin', 'Flèches empoisonnées', 'Ses flèches empoisonnent (dégâts pendant 4 s).', 'drain'),
        pas('chasseur', 'Chasseur de volants', '+40 % de dégâts contre les volants.', 'bow'),
        sk('filet', 'Grand filet', 'Filet', 'net', 'Un immense filet immobilise tous les ennemis de la zone 3 s (1 s pour les boss) et les blesse.', 60, true, 10,
          [w('Filet barbelé', { pow: 0.6, shred: 0.2 }), w('Mailles serrées', { dur: 0.5 })])),
    ],
  },
  {
    id: 'mage', name: 'Mage', role: 'Magie, zone, détection', style: 4, weapon: 4, color: 0x9333ea,
    desc: 'Lit dans les étoiles, parle aux flammes et voit ce qui se cache.',
    hp: 165, hpPerLevel: 13, dmg: [15, 24], dmgPerLevel: 2.5, dmgType: DmgType.Magic, cooldown: 1.2, armor: 0.05, speed: 3, regen: 4, range: 5.5,
    a: sk('boule', 'Boule de feu', 'Feu', 'fireball', 'Explose au point visé : dégâts magiques en zone, même sur le plomb.', 10, true, 8,
          [w('Brasier', { burn: 4 }), w('Double foyer', { echo: 0.5 })]),
    routes: [
      route('Pyromancien', 'Tout brûle, tôt ou tard.', [['skill', 0.0125], ['dmg', 0.0125]],
        sk('flammes', 'Mur de flammes', 'Flammes', 'flame', 'Embrase une zone pendant 4 s.', 16, true, 8,
          [w('Rideau de feu', { area: 0.3, dur: 0.25 }), w('Fournaise', { pow: 0.35 })]),
        pas('brulure', 'Brûlure', 'Ses attaques enflamment les ennemis (dégâts pendant 4 s).', 'flame'),
        pas('combustion', 'Combustion', 'Les ennemis qu’il tue explosent et blessent leurs voisins.', 'bomb'),
        sk('meteore', 'Météore', 'Météore', 'meteor', 'Un rocher en flammes s’écrase sur la zone visée.', 60, true, undefined,
          [w('Pluie d’étoiles', { echo: 0.6 }), w('Cratère ardent', { area: 0.25, burn: 6 })])),
      route('Cryomancien', 'Le froid qui fige et protège.', [['skill', 0.0125], ['cd', 0.01]],
        sk('nova', 'Nova de givre', 'Givre', 'nova', 'Gèle les ennemis autour de lui pendant 2 s.', 18, false, undefined,
          [w('Hiver profond', { dur: 0.5 }), w('Éclats de glace', { pow: 0.5, curse: 0.15 })]),
        pas('givre', 'Toucher glacé', 'Ses attaques ralentissent les ennemis de 30 %.', 'snow'),
        pas('focalisation', 'Focalisation', 'Recharge des compétences réduite de 20 %.', 'clock'),
        sk('blizzard', 'Blizzard', 'Blizzard', 'snow', 'Une tempête de neige s’abat sur la zone visée pendant 6 s : dégâts et ennemis ralentis de 60 %.', 60, true, 10,
          [w('Nuit polaire', { dur: 0.5 }), w('Grand froid', { area: 0.3, pow: 0.15 })])),
      route('Arcaniste', 'La foudre et le temps suspendu.', [['rate', 0.0125], ['skill', 0.0125]],
        sk('eclair', 'Arc électrique', 'Éclair', 'bolt', 'Un éclair frappe l’ennemi visé puis rebondit sur cinq ennemis proches.', 10, true, 8,
          [w('Fourche', { count: 3 }, 'rebondit trois fois de plus'), w('Surcharge', { stun: 0.6, pow: 0.1 })]),
        pas('clairvoyance', 'Clairvoyance', 'Repère les camouflés de bien plus loin.', 'eye'),
        pas('resonance', 'Résonance', 'Lancer une compétence réduit de 2 s la recharge des autres.', 'clock'),
        sk('prison', 'Prison du temps', 'Prison', 'hourglass', 'Fige les ennemis de la zone 3 s ; ils subissent ensuite 30 % de dégâts en plus pendant 6 s.', 60, true, 10,
          [w('Temps volé', { cd: 0.25 }), w('Fracture', { pow: 0.6 })])),
    ],
  },
  {
    id: 'necro', name: 'Nécromancien', role: 'Invocations, vol de vie', style: 5, weapon: 5, color: 0x7c3aed,
    desc: 'A promis d’arrêter de réveiller les morts. Sauf pour les bonnes causes.',
    hp: 170, hpPerLevel: 14, dmg: [13, 21], dmgPerLevel: 2.2, dmgType: DmgType.Magic, cooldown: 1.2, armor: 0, speed: 3, regen: 4, range: 5.5,
    a: sk('os', 'Os ranimés', 'Squelettes', 'bones', 'Invoque 2 squelettes près du curseur.', 14, true, undefined,
          [w('Troisième serviteur', { count: 1 }, 'un squelette de plus'), w('Os de fer', { pow: 0.4 })]),
    routes: [
      route('Faucheur', 'Vit de la vie des autres.', [['dmg', 0.0125], ['hp', 0.0125]],
        sk('drain', 'Drain de vie', 'Drain', 'drain', 'Aspire la vie des ennemis autour de lui.', 16, false, undefined,
          [w('Soif', { pow: 0.25, leech: 0.3 }), w('Cercle de sang', { area: 0.35 })]),
        pas('vampire', 'Vol de vie', 'Récupère 20 % des dégâts infligés.', 'drain'),
        pas('moisson', 'Moisson', 'Chaque ennemi tué par le héros lui rend 6 % de ses PV.', 'skull'),
        sk('faux', 'Grande faucheuse', 'Faucheuse', 'scythe', 'Une faux spectrale fauche tout autour de lui ; il récupère la moitié des dégâts infligés.', 60, false, undefined,
          [w('Moisson d’âmes', { exec: 0.15 }), w('Double fauche', { echo: 0.5 })])),
      route('Maître des os', 'Une armée qui ne meurt jamais vraiment.', [['summon', 0.016], ['cd', 0.01]],
        sk('golem', 'Colosse d’os', 'Colosse', 'army', 'Assemble un colosse d’os très résistant au curseur.', 22, true, undefined,
          [w('Frères d’os', { count: 1, pow: -0.35 }, 'deux colosses au lieu d’un'), w('Titan d’os', { pow: 0.4, dur: 0.3 })]),
        pas('ossements', 'Os solides', 'Invocations : +40 % de PV et 4 s de plus.', 'bones'),
        pas('legion', 'Légion', 'Os ranimés invoque 3 squelettes, l’Armée des morts 8.', 'army'),
        sk('armee', 'Armée des morts', 'Armée', 'army', 'Invoque 6 squelettes au curseur.', 60, true, undefined,
          [w('Cohorte', { count: 2 }, 'deux squelettes de plus'), w('Garde d’élite', { pow: 0.35 })])),
      route('Fléau', 'Peste et malédictions.', [['skill', 0.0125], ['hp', 0.0125]],
        sk('peste', 'Nuée pestilentielle', 'Peste', 'cloud', 'Un nuage toxique ronge les ennemis de la zone pendant 6 s.', 14, true, 8,
          [w('Miasme tenace', { dur: 0.5 }), w('Grande peste', { area: 0.3, curse: 0.15 })]),
        pas('contagion', 'Contagion', 'Ses attaques empoisonnent (dégâts pendant 4 s).', 'cloud'),
        pas('pourriture', 'Pourriture', 'Ses nuages toxiques durent 3 s de plus et ralentissent de 30 %.', 'skull'),
        sk('malediction', 'Malédiction', 'Malédiction', 'skull', 'Maudit les ennemis de la zone pendant 8 s : 40 % de dégâts subis en plus, ralentis de 40 %.', 60, true, 10,
          [w('Fardeau', { pow: 0.25 }), w('Malheur partagé', { area: 0.35, dur: 0.25 })])),
    ],
  },
  {
    id: 'artificier', name: 'Artificier', role: 'Explosifs, tourelles', style: 6, weapon: 6, color: 0x0d9488,
    desc: 'Mi-alchimiste, mi-ingénieur. Lance des fioles, pose des tourelles, et recule toujours d’un pas avant.',
    hp: 200, hpPerLevel: 17, dmg: [10, 16], dmgPerLevel: 2, dmgType: DmgType.Phys, cooldown: 1.1, armor: 0.2, speed: 2.9, regen: 5, range: 5,
    a: sk('bombe', 'Bombe', 'Bombe', 'bomb', 'Lance une bombe : dégâts explosifs en zone et ennemis sonnés.', 12, true, 7,
          [w('Bombe à clous', { shred: 0.3, pow: 0.15 }), w('Cocktail enflammé', { burn: 4 })]),
    routes: [
      route('Alchimiste', 'Acides, élixirs et fioles instables.', [['skill', 0.0125], ['regen', 0.06]],
        sk('acide', 'Flasque d’acide', 'Acide', 'acid', 'Une flaque d’acide ronge et ralentit les ennemis pendant 4 s.', 12, true, 7,
          [w('Bain d’acide', { area: 0.3, dur: 0.25 }), w('Corrosion', { shred: 0.35 })]),
        pas('instable', 'Mélange instable', 'Ses fioles explosent en petite zone (efficaces contre le plomb).', 'bomb'),
        pas('catalyse', 'Catalyse', 'Bombe et acide : zone +30 % ; l’acide dure 2 s de plus.', 'acid'),
        sk('transmutation', 'Transmutation', 'Transmut.', 'transmute', 'Énorme explosion au point visé ; chaque ennemi touché rapporte 3 or.', 60, true, undefined,
          [w('Réaction en chaîne', { echo: 0.5 }), w('Pierre philosophale', { count: 3 }, 'chaque ennemi touché rapporte 3 or de plus')])),
      route('Ingénieur', 'Des tourelles, encore des tourelles.', [['summon', 0.016], ['armor', 0.01]],
        sk('tourelle', 'Tourelle de forge', 'Tourelle', 'turret', 'Pose une tourelle temporaire qui tire sur les ennemis.', 20, true, undefined,
          [w('Tourelles jumelles', { count: 1, pow: -0.35 }, 'deux tourelles au lieu d’une'), w('Blindage lourd', { pow: 0.35, dur: 0.25 })]),
        pas('mecanique', 'Mécanique fine', 'Tourelles : +40 % de PV et de dégâts.', 'turret'),
        pas('forge', 'Forge portative', 'Les tourelles durent 8 s de plus et enflamment le sol à leur arrivée.', 'flame'),
        sk('usine', 'Atelier mobile', 'Atelier', 'turret', 'Déploie trois tourelles d’un coup autour du point visé.', 60, true, undefined,
          [w('Quatrième poste', { count: 1 }, 'une tourelle de plus'), w('Service après-vente', { dur: 0.5 })])),
      route('Pyrotechnicien', 'Poudre noire et feux d’artifice.', [['cd', 0.01], ['skill', 0.0125]],
        sk('grenades', 'Chapelet de grenades', 'Grenades', 'bomb', 'Trois grenades explosent en ligne vers le point visé.', 12, true, 8,
          [w('Ceinture pleine', { count: 2 }, 'deux grenades de plus'), w('Grenades assommantes', { stun: 0.8 })]),
        pas('poudre', 'Poudre noire', 'Bombes et grenades : +30 % de rayon.', 'bomb'),
        pas('shrapnel', 'Éclats brûlants', 'Bombes et grenades enflamment le sol 3 s.', 'flame'),
        sk('barrage', 'Barrage d’artillerie', 'Barrage', 'meteor', 'Huit obus pleuvent sur la zone visée.', 60, true, undefined,
          [w('Feu roulant', { count: 4 }, 'quatre obus de plus'), w('Obus incendiaires', { burn: 3 })])),
    ],
  },
];

export const ROUTE_COUNT = 3;
/** étages d'une voie : technique, passif, passif, ultime */
export const ROUTE_LEN = 4;
export const WILL_NODE = 1 + ROUTE_COUNT * ROUTE_LEN;
export const NODE_COUNT = WILL_NODE + 1;
/** points à dépenser plus bas dans la voie pour ouvrir chaque étage */
export const GATES = [0, 2, 4, 6];
/** points à dépenser dans l'arbre pour ouvrir la volonté */
export const WILL_GATE = 15;
export const SKILL_RANKS = 3;
/** puissance gagnée par rang de compétence, durée gagnée par rang */
export const RANK_POW = 0.15;
export const RANK_DUR = 0.1;
export const PASSIVE_SLOTS = 3;
/** niveau du héros (en partie) requis pour chaque emplacement de compétence */
export const SKILL_UNLOCK = [1, 3, 5];
/** indice du nœud de la voie j à l'étage k */
export const routeNode = (j: number, k: number) => 1 + j * ROUTE_LEN + k;
/** voie d'un nœud (-1 : maîtrise et volonté) et étage dans la voie */
export const nodeRoute = (i: number) => (i <= 0 || i >= WILL_NODE ? -1 : Math.floor((i - 1) / ROUTE_LEN));
export const nodeStep = (i: number) => (i <= 0 || i >= WILL_NODE ? -1 : (i - 1) % ROUTE_LEN);

const NODES = new Map<ClassDef, TreeNode[]>();
/** Nœuds de l'arbre d'une classe, dans l'ordre des indices. */
export function classNodes(c: ClassDef): TreeNode[] {
  let n = NODES.get(c);
  if (!n) {
    n = [
      { kind: 'skill', slot: 0, skill: c.a, costs: MASTER_COSTS },
      ...c.routes.flatMap((r): TreeNode[] => [{ kind: 'skill', slot: 1, skill: r.tech, costs: TECH_COSTS }, ...r.passives, { kind: 'skill', slot: 2, skill: r.ult, costs: ULT_COSTS }]),
      { kind: 'will', name: 'Volonté', desc: 'Un quatrième passif équipé en même temps.', costs: [WILL_COST], icon: 'heart' },
    ];
    NODES.set(c, n);
  }
  return n;
}
/** Points que coûte un nœud à son rang `r`. */
export const nodeSpent = (n: TreeNode, r: number) => n.costs.slice(0, r).reduce((a, v) => a + v, 0);

/** Page d'arbre d'une classe (cls -1 : Aventurier, aucune classe). */
export interface HeroBuild {
  cls: number;
  /** rang de chaque nœud */
  r: number[];
  /** éveil choisi (0 ou 1) pour chaque nœud de compétence */
  ev: number[];
  /** voie dont la technique et l'ultime sont équipés (-1 : aucune apprise) */
  tech: number;
  ult: number;
  /** passifs équipés (indices de nœuds) */
  pas: number[];
}

const zeros = () => Array<number>(NODE_COUNT).fill(0);
export const emptyBuild = (cls = -1): HeroBuild => ({ cls, r: zeros(), ev: zeros(), tech: -1, ult: -1, pas: [] });
export const EMPTY_BUILD: HeroBuild = emptyBuild();
export const copyBuild = (b: HeroBuild): HeroBuild => ({ ...b, r: [...b.r], ev: [...b.ev], pas: [...b.pas] });

/** Points dépensés dans la voie j, sous l'étage `below` (par défaut : toute la voie). */
export function routePoints(b: HeroBuild, j: number, below = ROUTE_LEN): number {
  if (b.cls < 0) return 0;
  const nodes = classNodes(CLASSES[b.cls]);
  let n = 0;
  for (let k = 0; k < below; k++) n += nodeSpent(nodes[routeNode(j, k)], b.r[routeNode(j, k)] ?? 0);
  return n;
}
/** Coût total d'une voie : la voie est accomplie quand `routePoints` l'atteint. */
export const ROUTE_TOTAL = nodeCostSum();
function nodeCostSum() {
  const sum = (a: number[]) => a.reduce((x, v) => x + v, 0);
  return sum(TECH_COSTS) + 2 * PASSIVE_COST + sum(ULT_COSTS);
}

export function buildCost(b: HeroBuild): number {
  if (b.cls < 0) return 0;
  return classNodes(CLASSES[b.cls]).reduce((n, nd, i) => n + nodeSpent(nd, b.r[i] ?? 0), 0);
}
/** Coût du rang suivant d'un nœud (0 : au maximum). */
export const nextCost = (b: HeroBuild, i: number) => (b.cls < 0 ? 0 : classNodes(CLASSES[b.cls])[i].costs[b.r[i] ?? 0] ?? 0);

/** Points qui manquent plus bas pour ouvrir un nœud (0 : ouvert). La maîtrise d'abord : sans elle, tout est fermé. */
export function nodeGate(b: HeroBuild, i: number): number {
  if (i === 0) return 0;
  if (!(b.r[0] > 0)) return 1;
  if (i === WILL_NODE) return Math.max(0, WILL_GATE - (buildCost(b) - nodeSpent(classNodes(CLASSES[b.cls])[i], b.r[i])));
  const k = nodeStep(i);
  return Math.max(0, GATES[k] - routePoints(b, nodeRoute(i), k));
}
/** Un nœud peut-il recevoir un rang de plus ? Sans tenir compte des points disponibles. */
export function nodeOpen(b: HeroBuild, i: number): boolean {
  return b.cls >= 0 && (b.r[i] ?? 0) < classNodes(CLASSES[b.cls])[i].costs.length && nodeGate(b, i) === 0;
}
const legal = (b: HeroBuild) => b.r.every((r, i) => !r || nodeGate(b, i) === 0);
/** Peut-on reprendre un rang sans fermer un nœud déjà appris ? */
export function nodeRemovable(b: HeroBuild, i: number): boolean {
  if (b.cls < 0 || !(b.r[i] > 0)) return false;
  const c = copyBuild(b);
  c.r[i]--;
  return (i > 0 || c.r[0] > 0) && legal(c);
}
export const passiveSlots = (b: HeroBuild) => PASSIVE_SLOTS + (b.r[WILL_NODE] ? 1 : 0);

/** Équipement cohérent : ce qui n'est pas appris est retiré, les emplacements libres sont remplis. */
export function fitLoadout(b: HeroBuild): HeroBuild {
  const learned = (k: number) => Array.from({ length: ROUTE_COUNT }, (_, j) => j).filter((j) => b.r[routeNode(j, k)] > 0);
  const t = learned(0), u = learned(3);
  if (!t.includes(b.tech)) b.tech = t[0] ?? -1;
  if (!u.includes(b.ult)) b.ult = u[0] ?? -1;
  const isPas = (i: number) => (nodeStep(i) === 1 || nodeStep(i) === 2) && b.r[i] > 0;
  const pas = [...new Set(b.pas)].filter(isPas);
  for (let i = 1; i < WILL_NODE; i++) if (isPas(i) && !pas.includes(i)) pas.push(i);
  b.pas = pas.slice(0, passiveSlots(b));
  return b;
}

/**
 * Ancien arbre (19 nœuds : une seule route, des nœuds de statistiques, des fondamentaux) : la classe, la compétence, les passifs
 * et l'ultime appris sont repris. La nouvelle page ne coûte jamais plus que l'ancienne ; le reste des points redevient libre.
 */
function convert(cls: number, r: unknown[]): number[] {
  const out = zeros(), had = (i: number) => Number(r[i]) > 0;
  if (!had(0)) return out;
  out[0] = 1;
  for (let j = 0; j < ROUTE_COUNT; j++) {
    const o = 1 + j * 6;
    if (!had(o)) continue;
    const a = had(o + 2), z = had(o + 4), u = had(o + 5);
    out[routeNode(j, 0)] = u && !z ? 3 : a ? 2 : 1;
    out[routeNode(j, 1)] = a ? 1 : 0;
    out[routeNode(j, 2)] = z ? 1 : 0;
    out[routeNode(j, 3)] = u ? 1 : 0;
    break; // une seule route à l'époque
  }
  return out;
}

/** Page reçue d'une source non sûre : rangs bornés, étages ouverts dans l'ordre (sinon coupés), équipement cohérent. */
export function sanitizeBuild(raw: unknown): HeroBuild {
  const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const int = (v: unknown, max: number, min = 0) => {
    const n = Math.floor(Number(v));
    return Number.isFinite(n) ? Math.max(min, Math.min(max, n)) : min;
  };
  const cls = Number.isInteger(o.cls) && (o.cls as number) >= 0 && (o.cls as number) < CLASSES.length ? (o.cls as number) : -1;
  if (cls < 0 || !Array.isArray(o.r)) return emptyBuild();
  const want = o.r.length === 19 ? convert(cls, o.r) : o.r.length === NODE_COUNT ? (o.r as unknown[]) : null;
  if (!want) return emptyBuild();
  const b = emptyBuild(cls);
  // du pied vers la cime : un étage ne dépend que de ce qui est plus bas, la volonté de tout le reste
  classNodes(CLASSES[cls]).forEach((n, i) => { if (nodeGate(b, i) === 0) b.r[i] = int(want[i], n.costs.length); });
  if (!b.r[0]) return emptyBuild();
  const ev = Array.isArray(o.ev) ? o.ev : [];
  b.ev = b.ev.map((_, i) => int(ev[i], 1));
  b.tech = int(o.tech, ROUTE_COUNT - 1, -1);
  b.ult = int(o.ult, ROUTE_COUNT - 1, -1);
  b.pas = Array.isArray(o.pas) ? o.pas.slice(0, 8).map((v) => int(v, NODE_COUNT - 1)) : [];
  return fitLoadout(b);
}

/** Toutes les pages du joueur (une par classe) et la classe avec laquelle il part (-1 : Aventurier). */
export interface HeroPages { cls: number; pages: HeroBuild[] }
export const emptyPages = (): HeroPages => ({ cls: -1, pages: CLASSES.map((_, i) => emptyBuild(i)) });
/** Page active. */
export const activeBuild = (h: HeroPages): HeroBuild => h.pages[h.cls] ?? emptyBuild();

/** Pages lues d'une source non sûre. Une ancienne sauvegarde (un seul arbre, sans pages) devient la page de sa classe. */
export function sanitizePages(raw: unknown): HeroPages {
  const out = emptyPages();
  const o = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const put = (p: unknown, i: number) => {
    if (i < 0 || i >= CLASSES.length || !p || typeof p !== 'object') return;
    const b = sanitizeBuild({ ...p, cls: i });
    if (classOf(b)) out.pages[i] = b;
  };
  if (Array.isArray(o.pages)) o.pages.slice(0, CLASSES.length).forEach(put);
  else put(o, Number.isInteger(o.cls) ? (o.cls as number) : -1);
  const cls = Number.isInteger(o.cls) ? (o.cls as number) : -1;
  if (out.pages[cls] && classOf(out.pages[cls])) out.cls = cls;
  return out;
}

/**
 * Points de héros gagnés dans l'histoire, par niveau : 1 pour la première victoire, +1 en Vétéran, +1 en Cauchemar,
 * et +1 par difficulté terminée avec 3 étoiles (6 au plus par niveau, 48 en tout ; une page complète en coûte 46).
 */
export function heroPoints(stars: readonly (readonly number[] | undefined)[]): number {
  let n = 0;
  for (const s of stars) {
    if (!s) continue;
    if (s.some((v) => v > 0)) n++;
    if ((s[1] ?? 0) > 0) n++;
    if ((s[2] ?? 0) > 0) n++;
    for (const v of s) if (v >= 3) n++;
  }
  return n;
}

/** Classe du héros (null : Aventurier). */
export function classOf(b: HeroBuild | undefined): ClassDef | null {
  return b && b.cls >= 0 && b.r[0] > 0 ? CLASSES[b.cls] ?? null : null;
}
/** Voie où le joueur a mis le plus de points (-1 : aucune). */
export function mainRoute(b: HeroBuild | undefined): number {
  if (!b || !classOf(b)) return -1;
  let best = -1, n = 0;
  for (let j = 0; j < ROUTE_COUNT; j++) { const p = routePoints(b, j); if (p > n) { n = p; best = j; } }
  return best;
}

/** Nœuds équipés dans les trois emplacements (-1 : compétence de l'Aventurier). */
export function slotNodes(b: HeroBuild): [number, number, number] {
  return classOf(b) ? [0, b.tech >= 0 ? routeNode(b.tech, 0) : -1, b.ult >= 0 ? routeNode(b.ult, 3) : -1] : [-1, -1, -1];
}

/**
 * Compétences équipées, résumées en onze bits (pour l'instantané réseau) :
 * bit 0 classe, bits 1-2 voie de la technique (+1), bits 3-4 voie de l'ultime (+1), bits 5-7 emplacements éveillés, bits 8-10 éveil choisi.
 */
export function buildKit(b: HeroBuild): number {
  if (!classOf(b)) return 0;
  let k = 1 | ((b.tech + 1) << 1) | ((b.ult + 1) << 3);
  slotNodes(b).forEach((i, s) => { if (i >= 0 && b.r[i] >= SKILL_RANKS) k |= (32 << s) | (b.ev[i] ? 256 << s : 0); });
  return k;
}
/** Éveil actif d'un emplacement, lu dans le kit (null : pas encore éveillé). */
export function kitWake(cls: number, kit: number, slot: number): Wake | null {
  return kit & (32 << slot) ? kitSkills(cls, kit)[slot].wake?.[kit & (256 << slot) ? 1 : 0] ?? null : null;
}

/** Compétences des trois emplacements, d'après la classe (-1 : aucune) et le kit : celles de l'Aventurier tant que la classe n'a pas mieux. */
export function kitSkills(cls: number, kit: number): ClassSkill[] {
  const c = cls >= 0 ? CLASSES[cls] : null;
  if (!c || !(kit & 1)) return [...AVENTURIER.skills];
  const t = ((kit >> 1) & 3) - 1, u = ((kit >> 3) & 3) - 1;
  return [c.a, c.routes[t]?.tech ?? AVENTURIER.skills[1], c.routes[u]?.ult ?? AVENTURIER.skills[2]];
}
export function heroSkills(b: HeroBuild | undefined): ClassSkill[] {
  return b ? kitSkills(b.cls, buildKit(b)) : kitSkills(-1, 0);
}

/** Ce que le rang et l'éveil apportent à la compétence de chaque emplacement. */
export interface SkillUse { pow: number; dur: number; mods: SkillMods }
export function skillUse(rank: number, wake?: Wake): SkillUse {
  const m = rank >= SKILL_RANKS && wake ? wake.mods : {};
  const up = Math.max(0, rank - 1);
  return { pow: (1 + RANK_POW * up) * (1 + (m.pow ?? 0)), dur: (1 + RANK_DUR * up) * (1 + (m.dur ?? 0)), mods: m };
}
export function heroUses(b: HeroBuild): SkillUse[] {
  const sk = heroSkills(b);
  return slotNodes(b).map((i, s) => (i < 0 ? skillUse(1) : skillUse(b.r[i], sk[s].wake?.[b.ev[i] ? 1 : 0])));
}

/** Passifs équipés (identifiants). */
export function heroPassives(b: HeroBuild | undefined): string[] {
  const c = classOf(b);
  if (!c || !b) return [];
  const nodes = classNodes(c);
  return b.pas.map((i) => nodes[i]).filter((n): n is PassiveNode => n?.kind === 'passive').map((n) => n.id);
}

export const noBonus = (): Record<StatKind, number> => ({ hp: 0, dmg: 0, rate: 0, armor: 0, regen: 0, cd: 0, range: 0, speed: 0, skill: 0, summon: 0 });
/** Dons des voies : chaque point dépensé dans une voie renforce le héros. */
export function heroStatBonus(b: HeroBuild | undefined): Record<StatKind, number> {
  const out = noBonus();
  const c = classOf(b);
  if (!c || !b) return out;
  c.routes.forEach((r, j) => { const n = routePoints(b, j); for (const [s, per] of r.gift) out[s] += per * n; });
  return out;
}

/** Arme et animation (Aventurier compris). */
export function classLook(cls: number): { style: WeaponStyle; weapon: number; color: number; name: string } {
  const c = cls >= 0 ? CLASSES[cls] : null;
  return c ? { style: c.style, weapon: c.weapon, color: c.color, name: c.name } : { style: AVENTURIER.style, weapon: AVENTURIER.weapon, color: AVENTURIER.color, name: AVENTURIER.name };
}

// ---------------------------------------------------------------- faveurs (en partie)

/** Niveaux du héros, en partie, où il reçoit une faveur au choix parmi deux. */
export const BOON_LEVELS = [2, 4, 6, 8];
export interface Boon {
  id: string;
  name: string;
  desc: string;
  icon: string;
  /** statistiques ajoutées pour la partie ; les autres effets sont dans la simulation */
  stats?: Partial<Record<StatKind, number>>;
  /** réservée aux héros de mêlée ou à distance */
  only?: 'melee' | 'ranged';
}
/** L'index sert d'identifiant réseau (16 au plus) : on ajoute à la fin. */
export const BOONS: Boon[] = [
  { id: 'fer', name: 'Bras de fer', desc: '+15 % de dégâts d’attaque.', icon: 'strike', stats: { dmg: 0.15 } },
  { id: 'cuir', name: 'Cuir épais', desc: '+20 % de PV.', icon: 'heart', stats: { hp: 0.2 } },
  { id: 'esprit', name: 'Esprit vif', desc: 'Compétences rechargées 12 % plus vite.', icon: 'clock', stats: { cd: 0.12 } },
  { id: 'savoir', name: 'Main experte', desc: '+15 % de puissance pour les compétences et les invocations.', icon: 'orb', stats: { skill: 0.15, summon: 0.15 } },
  { id: 'leste', name: 'Main leste', desc: '+12 % de cadence d’attaque.', icon: 'fast', stats: { rate: 0.12 } },
  { id: 'bottes', name: 'Bottes de sept lieues', desc: '+25 % de vitesse, +50 % de régénération.', icon: 'wind', stats: { speed: 0.25, regen: 0.5 } },
  { id: 'meneur', name: 'Meneur', desc: 'Les soldats proches frappent 15 % plus fort et encaissent 10 % de mieux.', icon: 'flag' },
  { id: 'etendard', name: 'Porte-étendard', desc: 'Les tours proches du héros tirent 10 % plus vite.', icon: 'rally' },
  { id: 'prime', name: 'Chasseur de primes', desc: 'Chaque ennemi vaincu par le héros rapporte 2 or.', icon: 'transmute' },
  { id: 'tenace', name: 'Dur à cuire', desc: 'Survit une fois par vague à un coup mortel, avec 40 % de ses PV.', icon: 'bulwark' },
  { id: 'lynx', name: 'Œil de lynx', desc: '+0,8 de portée d’attaque.', icon: 'eye', stats: { range: 0.8 }, only: 'ranged' },
  { id: 'garde', name: 'Garde haute', desc: '+10 % d’armure.', icon: 'shield', stats: { armor: 0.1 }, only: 'melee' },
];
export const BOON_INDEX: Record<string, number> = Object.fromEntries(BOONS.map((b, i) => [b.id, i]));
/** rayon des faveurs Meneur et Porte-étendard */
export const BOON_RADIUS = 4.5;
