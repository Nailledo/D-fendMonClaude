import { TREE_VERSION, sanitizePages, skinIndex, emptyProgress, migrateTree, type Difficulty, type EndInfo, type HeroId, type LobbyPlayer, type Mode, type Progress, type RoomSettings } from '@dfend/shared';
import type { Line } from './story/dialogs';
import { load, loadRaw, save } from './storage';

export type Screen = 'title' | 'story' | 'survival' | 'multi' | 'lobby' | 'game';
export type Overlay = null | 'settings' | 'encyclo' | 'leaderboard' | 'heroes' | 'help' | 'atelier' | 'herotree' | 'skin';

export interface Selection {
  kind: 'build' | 'tower' | 'enemy' | 'hero' | 'ally' | 'prop';
  /** élément de carte interactive (indice dans map.props) */
  prop?: number;
  slot?: number;
  tower?: number;
  fam?: number;
  level?: number;
  sk?: [number, number];
  owner?: number;
  mine?: boolean;
  enemyType?: number;
  hp?: number;
  /** propriétés de l'ennemi sélectionné (voir Trait) */
  traits?: number;
  /** priorité de ciblage de la tour sélectionnée */
  prio?: number;
}

export interface HudPlayer {
  id: number;
  name: string;
  gold: number;
  connected: boolean;
  active: boolean;
  hero: HeroId;
  speed2: boolean;
  ping: number;
}

export type { Progress } from '@dfend/shared';

// treeV absent d'une sauvegarde = version 1 (avant la branche Intendance)
export const progress: Progress = $state(load<Progress>('progress', { ...emptyProgress(), treeV: 1 }));
export function saveProgress() {
  save('progress', $state.snapshot(progress));
}
// ancienne sauvegarde : branches de l'atelier remplacées depuis (la branche Héros), étoiles rendues
if ((progress.treeV ?? 1) < TREE_VERSION) {
  migrateTree(progress.tree, progress.treeV ?? 1);
  progress.treeV = TREE_VERSION;
  saveProgress();
}

// arbre du héros : une page par classe (une ancienne sauvegarde n'en avait qu'une)
progress.hero = sanitizePages(progress.hero);

export const ui = $state({
  screen: 'title' as Screen,
  overlay: null as Overlay,
  name: loadRaw<string>('name', ''),
  hero: loadRaw<HeroId>('hero', 'samuel'),
  /** couleur de peau du héros (index de SKIN_TONES) */
  skin: skinIndex(loadRaw<number>('skin', 0)),
  /** dernière difficulté choisie ; Normal tant que le joueur n'a terminé aucun niveau */
  difficulty: loadRaw<Difficulty>('difficulty', progress.unlocked === 0 ? 0 : 1),
  netStatus: 'closed' as 'connecting' | 'open' | 'closed',
  error: '',
  room: null as null | { code: string; you: number; players: LobbyPlayer[]; settings: RoomSettings; inGame: boolean },
  game: null as null | { mode: Mode; mapId: string; difficulty: Difficulty; you: number; multi: boolean; level: number },
  paused: false,
  /** vue à la première personne de son héros */
  fpv: false,
  fp: {
    /** pointeur capturé : la souris tourne la tête */
    locked: false,
    /** dernier appareil utilisé : c'est lui qui donne le nom des touches affichées */
    device: 'kbm' as 'kbm' | 'pad' | 'touch',
    /** viseur : rien, ennemi trop loin, ennemi à portée */
    aim: 0,
    /** ce qu'on peut utiliser devant soi */
    use: null as null | { text: string; cost: number; ok: boolean },
    /** sort en cours de visée : il part quand on relâche */
    cast: '',
    /** retour prévu à ses yeux : coup d'œil à la carte, ou héros à terre */
    back: '' as '' | 'map' | 'respawn',
    /** pointeur non capturable dans ce navigateur : on tourne la tête en glissant */
    drag: false,
  },
  /** écran de chargement : actif, avancement (0..1), étape en cours */
  loading: { active: true, progress: 0, label: 'Démarrage…', title: '' },
  hud: {
    gold: 0,
    lives: 20,
    maxLives: 20,
    wave: 0,
    totalWaves: 0,
    nextWave: -1,
    state: 0,
    speed: 1,
    mutations: [] as number[],
    players: [] as HudPlayer[],
    hero: { type: 0, cls: -1, kit: 0, level: 1, xp: 0, hp: 1, cds: [0, 0, 0], cdMax: [0, 0, 0], boons: 0, offer: 0, respawn: 0, dead: false },
    spells: [0, 0],
    /** sorts généraux emportés (index de SPELLS) : emplacement 0 et 1 */
    spellIds: [0, 1] as [number, number],
    /** objets de boutique restants dans la partie */
    items: [] as number[],
    targeting: '' as string,
    /** chapardeurs en fuite avec votre or */
    thief: { n: 0, gold: 0 },
    /** boss en jeu : barre de vie en haut de l'écran */
    boss: { on: false, type: 0, hp: 1, phase: 0, phases: 1 },
    /** incrémenté à chaque entrée en scène / transformation d'un boss (éclair d'écran) */
    bossFx: 0,
    /** Kessin s'adapte : résistances acquises (%) et part des dégâts physiques de la vague en cours */
    adapt: { on: false, phys: 0, magic: 0, share: 0.5 },
    adaptFx: 0,
    /** météo de la vague */
    weather: { rain: false, night: false },
    /** élément de carte sélectionné : état et rechargement (s) */
    prop: { st: 0, cd: 0 },
  },
  sel: null as Selection | null,
  dialog: null as null | { lines: Line[]; i: number },
  end: null as null | EndInfo,
  /** étoiles gagnées pour l'atelier à la fin de la partie */
  starsGained: 0,
  /** points de héros gagnés à la fin de la partie */
  heroPointsGained: 0,
  chat: [] as { from: string; text: string; color: number; t: number }[],
  chatOpen: false,
  toasts: [] as { id: number; text: string; kind: string; n: number }[],
  banner: null as null | { title: string; sub: string; id: number },
  debug: { on: false, fps: 0, calls: 0, tris: 0, ents: 0, ping: 0, kb: 0, res: 100 },
  portraits: {} as Record<string, string>,
  /** icônes 3D générées au démarrage (clé → image) */
  icons: {} as Record<string, string>,
  submitted: false,
  /** écran tactile : interface agrandie, confirmations en deux appuis */
  touch: typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches,
  /** infobulle de l'option armée du menu radial (affichée dans le tiroir au tactile) */
  radialTip: null as null | { title: string; text: string; cost?: number },
  /** niveau visé par l'amélioration survolée (ou armée au tactile) : la fiche de tour montre ce qui change */
  hoverLevel: -1,
  /** réplique affichée au-dessus du héros (voir story/repliques.ts) ; `who` : 'heros' ou un personnage */
  bark: null as null | { who: string; text: string; id: number },
  /** rejouer le prologue au prochain lancement du niveau 1 */
  replayPrologue: false,
  /** incrémenté quand une partie est créée : `app.game` n'est pas réactif, l'interface s'y abonne via ce compteur */
  gameId: 0,
  /** panneau de tour déplié (tactile : replié par défaut) */
  panelOpen: false,
  /** côté du tiroir d'informations au tactile : à l'opposé du menu radial */
  sheet: 'bottom' as 'bottom' | 'top' | 'left' | 'right',
  /** écran bas (téléphone en paysage) : menu radial resserré */
  short: typeof innerHeight !== 'undefined' && innerHeight < 520,
});

// un appareil hybride bascule selon le dernier pointeur utilisé
if (typeof window !== 'undefined') {
  addEventListener('pointerdown', (e: PointerEvent) => {
    const t = e.pointerType === 'touch' || e.pointerType === 'pen';
    if (e.pointerType && t !== ui.touch) ui.touch = t;
  }, { capture: true, passive: true });
  addEventListener('resize', () => { ui.short = innerHeight < 520; });
}

let toastId = 0;
export function toast(text: string, kind = 'info', ms = 3200) {
  const id = ++toastId;
  // la même annonce répétée se compte au lieu de s'empiler
  const same = ui.toasts.findIndex((t) => t.text === text);
  const n = same >= 0 ? ui.toasts[same].n + 1 : 1;
  if (same >= 0) ui.toasts.splice(same, 1);
  ui.toasts.push({ id, text, kind, n });
  if (ui.toasts.length > 4) ui.toasts.shift();
  setTimeout(() => {
    const i = ui.toasts.findIndex((t) => t.id === id);
    if (i >= 0) ui.toasts.splice(i, 1);
  }, ms);
}

let bannerId = 0;
export function banner(title: string, sub = '', ms = 2600) {
  const id = ++bannerId;
  ui.banner = { title, sub, id };
  setTimeout(() => {
    if (ui.banner?.id === id) ui.banner = null;
  }, ms);
}

export function setName(n: string) {
  ui.name = n.slice(0, 16);
  save('name', ui.name);
}
export function setDifficulty(d: Difficulty) {
  ui.difficulty = d;
  save('difficulty', d);
}
/** Les héros n'ont pas de nom : le vôtre porte votre pseudo. */
export function heroName(name = ui.name): string {
  return name.trim() || 'Héros sans nom';
}

export function setHero(h: HeroId) {
  ui.hero = h;
  save('hero', h);
}
let skinHook: ((k: number) => void) | null = null;
/** Rappel quand la couleur de peau change (portraits à refaire). */
export function onSkinChange(f: (k: number) => void) {
  skinHook = f;
}
export function setSkin(k: number) {
  const v = skinIndex(k);
  if (v === ui.skin) return;
  ui.skin = v;
  save('skin', ui.skin);
  skinHook?.(v);
}
