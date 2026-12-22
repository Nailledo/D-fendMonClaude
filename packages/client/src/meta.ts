import {
  RENFORT_COUNT, RENFORT_DUR_S, RENFORT_TIERS, perksOf, SPELLS, spellsUnlocked, usableSpells, CLASSES, ITEMS, ITEM_MAX, RANK_COST, TREE, TREE_RANKS,
  activeBuild, branchAlt, branchRank, buildCost, classOf, copyBuild, emptyBuild, fitLoadout, heroPoints, nextCost, nodeOpen, nodeRemovable, nodeStep, passiveSlots,
  sanitizePages, treeCost, withAlt, withRank, type HeroBuild,
} from '@dfend/shared';
import { progress, saveProgress } from './state.svelte';

/**
 * Portefeuille d'étoiles et achats de l'atelier (bannières et doctrines, boutique).
 * Étoiles gagnées = meilleur résultat de chaque niveau dans chaque difficulté + étoiles bonus
 * (survie, victoires sur un niveau déjà parfait). L'arbre se rembourse ; la boutique non.
 */

/** Nom et description d'un sort, selon vos rangs de l'atelier (renforts nommés : miliciens, chevaliers, paladins). */
export function spellText(id: number): { name: string; desc: string } {
  const sp = SPELLS[id];
  if (!sp) return { name: '?', desc: '' };
  const pk = perksOf(progress.tree);
  if (sp.id === 'renfort') {
    const t = RENFORT_TIERS[Math.min(RENFORT_TIERS.length - 1, pk.renfortTier)];
    const n = RENFORT_COUNT + pk.renfortCount;
    return { name: `Renforts : ${t.name}`, desc: `${n} ${t.name.toLowerCase()} viennent bloquer les ennemis pendant ${RENFORT_DUR_S + pk.renfortDur} s.` };
  }
  const more = [pk.spellDmg ? `dégâts +${Math.round(pk.spellDmg * 100)} %` : '', pk.spellArea ? `zones +${Math.round(pk.spellArea * 100)} %` : ''].filter(Boolean).join(', ');
  return { name: sp.name, desc: more ? `${sp.desc} (Atelier : ${more}.)` : sp.desc };
}

export function earnedStars(): number {
  let n = progress.bonusStars;
  for (const l of progress.stars) for (const s of l ?? []) n += s ?? 0;
  return n;
}

export function rank(b: number): number {
  return branchRank(progress.tree[b]);
}
/** Au rang k de la branche b, la seconde doctrine est-elle choisie ? */
export function doctrine(b: number, k: number): boolean {
  return branchAlt(progress.tree[b], k);
}
/** Change de doctrine (gratuit). */
export function setDoctrine(b: number, k: number, second: boolean) {
  if (!TREE[b]?.ranks[k]?.alt || doctrine(b, k) === second) return;
  progress.tree[b] = withAlt(progress.tree[b], k, second);
  saveProgress();
}

export function availableStars(): number {
  return earnedStars() - treeCost(progress.tree) - progress.shopSpent;
}

export function stock(i: number): number {
  return progress.items[i] ?? 0;
}

/** Prochain rang d'une branche : achetable ? */
export function canBuyRank(b: number): boolean {
  const r = rank(b);
  return r < TREE_RANKS && availableStars() >= RANK_COST[r];
}

export function buyRank(b: number): boolean {
  if (!canBuyRank(b)) return false;
  for (let i = progress.tree.length; i < TREE.length; i++) progress.tree[i] = 0;
  progress.tree[b] = withRank(progress.tree[b], rank(b) + 1);
  saveProgress();
  return true;
}

/** Rend toutes les étoiles de l'arbre. */
export function resetTree() {
  progress.tree = TREE.map(() => 0);
  saveProgress();
}

export function canBuyItem(i: number): boolean {
  return stock(i) < ITEM_MAX && availableStars() >= ITEMS[i].price;
}

export function buyItem(i: number): boolean {
  if (!canBuyItem(i)) return false;
  for (let k = progress.items.length; k < ITEMS.length; k++) progress.items[k] = 0;
  progress.items[i] = stock(i) + 1;
  progress.shopSpent += ITEMS[i].price;
  saveProgress();
  return true;
}

/** Objet utilisé en partie (confirmé par la simulation). */
export function consumeItem(i: number) {
  if (stock(i) <= 0) return;
  progress.items[i] = stock(i) - 1;
  saveProgress();
}

/** Ce que le joueur emporte dans une partie : des copies simples, à envoyer telles quelles au serveur ou au worker. */
export function loadout(): { tree: number[]; items: number[]; build: HeroBuild; spells: [number, number] } {
  return { tree: TREE.map((_, b) => progress.tree[b] ?? 0), items: ITEMS.map((_, i) => stock(i)), build: copyBuild(heroBuild()), spells: chosenSpells() };
}

// ------------------------------------------------------------ sorts généraux

/** Sorts obtenus en terminant des niveaux de l'histoire (les deux de départ sont toujours là). */
export function unlockedSpells(): boolean[] {
  return spellsUnlocked(progress.stars);
}
/** Les deux sorts emportés : le choix du joueur, ramené aux sorts qu'il a obtenus. */
export function chosenSpells(): [number, number] {
  return usableSpells(progress.spells ?? [], progress.stars);
}
/** Met le sort `i` dans l'emplacement `slot` (0 ou 1). S'il occupait déjà l'autre emplacement, les deux s'échangent. */
export function pickSpell(slot: 0 | 1, i: number): boolean {
  if (!unlockedSpells()[i] || i < 0 || i >= SPELLS.length) return false;
  const cur = chosenSpells();
  if (cur[slot] === i) return true;
  const next: [number, number] = [...cur];
  if (cur[1 - slot] === i) next[1 - slot] = cur[slot];
  next[slot] = i;
  progress.spells = next;
  saveProgress();
  return true;
}

// ------------------------------------------------------------ arbre du héros

/** Page de la classe active (Aventurier si aucune). */
export function heroBuild(): HeroBuild {
  return activeBuild(progress.hero);
}
/** Page d'une classe, active ou non. */
export function heroPage(cls: number): HeroBuild {
  return progress.hero.pages[cls] ?? emptyBuild(cls);
}
export function heroPointsTotal(): number {
  return heroPoints(progress.stars);
}
/** Points libres sur la page d'une classe : chaque page dispose de tous les points gagnés. */
export function pagePoints(cls: number): number {
  return cls < 0 ? heroPointsTotal() : heroPointsTotal() - buildCost(heroPage(cls));
}
/** Points libres sur la page active. */
export function heroPointsLeft(): number {
  return pagePoints(progress.hero.cls);
}
function savePage(b: HeroBuild) {
  const cls = b.cls;
  progress.hero.pages[cls] = fitLoadout(b);
  if (!classOf(b) && progress.hero.cls === cls) progress.hero.cls = -1;
  saveProgress();
}
export function canLearn(cls: number, i: number): boolean {
  const b = heroPage(cls);
  return nodeOpen(b, i) && pagePoints(cls) >= nextCost(b, i);
}
/** Un rang de plus. La première classe apprise devient aussitôt la classe du héros. */
export function learn(cls: number, i: number): boolean {
  if (!canLearn(cls, i)) return false;
  const b = copyBuild(heroPage(cls));
  b.r[i]++;
  savePage(b);
  if (progress.hero.cls < 0) playClass(cls);
  return true;
}
/** Rend un rang (gratuit), tant que rien de plus haut n'en dépend. */
export function unlearn(cls: number, i: number): boolean {
  const b = copyBuild(heroPage(cls));
  if (!nodeRemovable(b, i)) return false;
  b.r[i]--;
  savePage(b);
  return true;
}
/** Le héros part avec cette classe (-1 : Aventurier). */
export function playClass(cls: number): boolean {
  if (cls >= 0 && !classOf(heroPage(cls))) return false;
  progress.hero.cls = cls >= 0 && cls < CLASSES.length ? cls : -1;
  saveProgress();
  return true;
}
/** Éveil d'une compétence (0 ou 1). */
export function chooseWake(cls: number, i: number, k: 0 | 1) {
  const b = copyBuild(heroPage(cls));
  b.ev[i] = k;
  savePage(b);
}
/** Équipe la technique ou l'ultime d'une voie. */
export function equipSkill(cls: number, slot: 1 | 2, route: number) {
  const b = copyBuild(heroPage(cls));
  if (slot === 1) b.tech = route;
  else b.ult = route;
  savePage(b);
}
/** Équipe un passif à la place d'un autre (`at` : emplacement ; déjà équipé ailleurs : les deux s'échangent). */
export function equipPassive(cls: number, i: number, at: number) {
  const b = copyBuild(heroPage(cls));
  if (!(b.r[i] > 0) || nodeStep(i) < 1 || nodeStep(i) > 2 || at < 0 || at >= passiveSlots(b)) return;
  const old = b.pas.indexOf(i);
  if (old >= 0) b.pas[old] = b.pas[at] ?? i;
  b.pas[at] = i;
  savePage(b);
}
/** Vide la page d'une classe : tous ses points redeviennent libres. */
export function resetPage(cls: number) {
  savePage(emptyBuild(cls));
}

/** Étoiles bonus (survie, victoire sur un niveau déjà parfait). */
export function addBonusStars(n: number) {
  if (n <= 0) return;
  progress.bonusStars += n;
  saveProgress();
}
