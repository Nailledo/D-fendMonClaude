import { ui } from '../state.svelte';

/**
 * Répliques lancées pendant la partie, au-dessus du portrait du héros : le ton du jeu (chevalerie et petits fours)
 * vit aussi entre les dialogues. Une seule à la fois, espacées, jamais pendant un dialogue, sans jamais bloquer le jeu.
 * Le héros est celui du joueur : ses phrases ne supposent ni nom ni genre.
 */
type Moment = 'debut' | 'vague' | 'boss' | 'fuite' | 'peu' | 'chute' | 'niveau' | 'ultime' | 'voleur' | 'rattrape' | 'tour' | 'adapte' | 'phase' | 'nuit' | 'pluie';

const DIT: Record<Moment, { who?: string; p: number; urgent?: boolean; txt: string[] }> = {
  debut: { p: 1, txt: ['Voyons… un archer ici, une caserne là, et mon goûter au milieu.', 'Belle route. Dommage pour ceux qui vont la prendre.', 'On respire, on construit, on ne panique pas.'] },
  vague: { p: 0.4, txt: ['Les voilà ! Personne ne touche aux petits fours.', 'En garde ! Et on garde le sourire.', 'Encore eux ? Ils n’ont donc pas de passe-temps ?', 'Tenez la ligne, je tiens le reste.', 'Allez, on range tout ça avant le dîner.'] },
  boss: { p: 1, urgent: true, txt: ['Celui-là est… nettement plus grand que sur l’affiche.', 'D’accord. Gros. Très gros. On s’adapte.', 'Tout le monde sur le grand !'] },
  fuite: { p: 0.5, txt: ['Hé ! La sortie, c’est de l’autre côté !', 'Il en est passé un. Je n’ai rien vu, vous non plus.', 'La porte ! Surveillez la porte !'] },
  peu: { p: 1, urgent: true, txt: ['La porte ne tiendra plus longtemps !', 'Un dernier effort, ou il faudra expliquer ça au roi.'] },
  chute: { p: 1, urgent: true, txt: ['Je fais… une petite pause. Tenez sans moi !', 'Aïe. Je reviens tout de suite.', 'Dites au roi que… non, rien, j’arrive.'] },
  niveau: { p: 0.45, txt: ['Je me sens en forme !', 'L’entraînement paie. Les petits fours aussi.', 'Ça, c’est nouveau. Voyons ce que ça casse.'] },
  ultime: { p: 1, urgent: true, txt: ['Mon meilleur coup est prêt. Montrez-moi où.', 'Reculez un peu, ça va secouer.'] },
  voleur: { p: 1, urgent: true, txt: ['Mon or ! Rattrapez ce sac à pattes !', 'Au voleur ! C’était pour les petits fours !'] },
  rattrape: { p: 0.8, txt: ['Et voilà. Avec les intérêts, merci.', 'Ce qui est à nous reste à nous.'] },
  tour: { p: 0.6, txt: ['Ça, c’est de la belle ouvrage.', 'J’en veux une pareille dans ma chambre.', 'Qu’ils y viennent, maintenant.'] },
  adapte: { who: 'kessin', p: 0.8, txt: ['Vous frappez toujours pareil. Comme c’est touchant.', 'Mes troupes apprennent. Et vous ?', 'Encore ce coup-là ? Nous y sommes habitués.'] },
  phase: { who: 'kessin', p: 0.8, urgent: true, txt: ['Vous pensiez que c’était fini ? Délicieux.', 'Assez joué.'] },
  nuit: { p: 0.7, txt: ['On n’y voit rien. Restez près des torches.', 'La nuit tombe. Les archers vont râler.'] },
  pluie: { p: 0.7, txt: ['Il pleut. Adieu les flammes, bonjour les rhumes.', 'Bon temps pour la glace, mauvais temps pour le feu.'] },
};

const REPOS = 14_000; // ms entre deux répliques ordinaires
let dernier = -REPOS, id = 0, fin = 0;
const passe: Partial<Record<Moment, number>> = {};

export function dire(m: Moment) {
  const d = DIT[m], t = performance.now();
  if (ui.dialog || ui.end || ui.fpv) return;
  if (t - dernier < (d.urgent ? 3000 : REPOS) || Math.random() > d.p) return;
  dernier = t;
  // jamais deux fois la même d'affilée
  let i = Math.floor(Math.random() * d.txt.length);
  if (i === passe[m]) i = (i + 1) % d.txt.length;
  passe[m] = i;
  ui.bark = { who: d.who ?? 'heros', text: d.txt[i], id: ++id };
  clearTimeout(fin);
  fin = window.setTimeout(() => (ui.bark = null), 4600);
}
export function taire() {
  clearTimeout(fin);
  ui.bark = null;
}
