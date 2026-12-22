<script lang="ts">
  import Fenetre from './Fenetre.svelte';
  import { keyLabel, keys, keysFpv } from '../settings';
  import { ui } from '../state.svelte';
</script>

<Fenetre titre="Comment jouer" icone="livre" largeur="740px">
    <h3>Le principe</h3>
    <p>Empêchez les ennemis d’atteindre la porte au bout du chemin. Chaque ennemi qui passe vous coûte des vies, et la partie est perdue à zéro.</p>
    <h3>Construire</h3>
    <ul>
      <li>Cliquez (ou touchez) un <b>emplacement de pierre</b> : un menu circulaire propose six bâtiments. Au tactile, un premier appui sur une tour montre sa portée et son prix, un second la construit.</li>
      <li><b>Archers</b> : rapides, touchent les volants. <b>Caserne</b> : des soldats bloquent les ennemis au sol. <b>Mages</b> : ignorent l’armure. <b>Artillerie</b> : dégâts de zone.</li>
      <li><b>Mine</b> : ne tire pas, mais rapporte de l’or au début de chaque vague ; sa spécialisation Ferme royale soigne la porte ou enrichit vos alliés. <b>Campement</b> : augmente la portée et la cadence des tours voisines ; la Tour de guet repère aussi les camouflés. Investir tôt rapporte, mais laisse le chemin moins défendu.</li>
      <li><b>Priorité de ciblage</b> : chaque tour qui tire vise par défaut l’ennemi le plus avancé (« Premier »). Le bouton cible du menu circulaire, ou <span class="kbd">{keyLabel(keys.prio)}</span>, la fait passer à « Dernier », « Plus fort » ou « Plus proche ».</li>
      <li>Cliquez sur une tour pour l’améliorer (3 niveaux), puis choisir l’une des deux <b>spécialisations</b> et acheter ses compétences.</li>
      <li>La revente rend 60 % de l’investissement, ou 100 % pendant 3 secondes après un achat.</li>
    </ul>
    <h3>Ennemis particuliers</h3>
    <ul>
      <li>Une vague peut doter des ennemis d’une propriété, visible dans l’aperçu de la vague :</li>
      <li><b>Camouflé</b> : les tours et soldats ne le voient que près d’une tour de mages, d’une tour de guet ou de votre héros. Les explosions et les sorts le touchent quand même.</li>
      <li><b>Cuirassé de plomb</b> (gris) : flèches et lames ricochent ; préférez la magie, l’artillerie et les sorts.</li>
      <li><b>Régénérant</b> (pulsation verte) : il se soigne s’il n’est pas blessé pendant un moment ; le poison et la brûlure l’en empêchent.</li>
    </ul>
    <h3>Votre héros</h3>
    <ul>
      <li>Clic droit n’importe où pour le déplacer (au tactile : appui long), ou sélectionnez-le puis touchez le sol. Il bloque et combat les ennemis et gagne des niveaux.</li>
      <li>Clic droit sur un ennemi (au tactile : appui long dessus, ou sélectionnez le héros puis touchez l’ennemi) pour l’attaquer : un héros de mêlée fonce au contact, un héros à distance se place juste à portée de tir. Un anneau rouge marque la cible ; un nouvel ordre de déplacement l’annule.</li>
      <li><b>Apparence</b> : neuf personnages au choix, chacun en six couleurs, vus aussi par vos alliés. Elle ne change rien aux pouvoirs : votre héros porte votre pseudo et commence en Aventurier.</li>
      <li><b>Arbre du héros</b> : six classes, une page chacune, et tous vos points sur chaque page ; vous changez de classe quand vous voulez. Au pied de l’arbre, la maîtrise ; au-dessus, trois voies, chacune avec une technique, deux passifs et un ultime. Chaque point placé dans une voie donne aussi un petit bonus au héros.</li>
      <li><b>Rangs et éveils</b> : une compétence a trois rangs. Au troisième, choisissez l’un de ses deux éveils, qui changent sa façon d’agir. Vous emportez une technique, un ultime et trois passifs (un quatrième avec la Volonté), même pris dans des voies différentes. Un point se rend toujours gratuitement.</li>
      <li>En partie, les compétences se débloquent aux niveaux 1, 3 et 5 du héros : <span class="kbd">{keyLabel(keys.skill1)}</span> <span class="kbd">{keyLabel(keys.skill2)}</span> <span class="kbd">{keyLabel(keys.ult)}</span>.</li>
      <li><b>Faveurs</b> : aux niveaux 2, 4, 6 et 8, deux faveurs vous sont proposées près du portrait du héros. Prenez-en une d’un clic ou avec <span class="kbd">{keyLabel(keys.boon1)}</span> et <span class="kbd">{keyLabel(keys.boon2)}</span> ; elle dure jusqu’à la fin de la partie, et la bataille ne s’arrête pas pendant que vous choisissez.</li>
    </ul>
    <h3>Par les yeux du héros</h3>
    <ul>
      <li><span class="kbd">{keyLabel(keys.fpv)}</span> ou l’œil près de son portrait : vous descendez sur le terrain et menez le héros vous-même. <span class="kbd">{keyLabel(keysFpv.fwd)}</span> <span class="kbd">{keyLabel(keysFpv.left)}</span> <span class="kbd">{keyLabel(keysFpv.back)}</span> <span class="kbd">{keyLabel(keysFpv.right)}</span> pour marcher, la souris pour regarder, clic pour frapper ce que vous avez en face.</li>
      <li>Une compétence ou un sort de zone se vise en gardant sa touche enfoncée : l’anneau au sol montre où il tombera, relâchez pour le lancer. Clic droit : le héros se rend seul au point regardé.</li>
      <li>La boussole montre le château, la grotte et les ennemis proches ; une flèche rouge prévient quand l’un d’eux arrive dans votre dos.</li>
      <li><span class="kbd">{keyLabel(keysFpv.map)}</span> remonte un instant à la carte pour bâtir ou améliorer une tour, puis vous ramène au héros. <span class="kbd">{keyLabel(keysFpv.fpv)}</span> quitte la vue pour de bon.</li>
      <li>Au tactile, le pouce gauche fait marcher, le droit tourne la tête ; à l’arrêt, le héros frappe seul l’ennemi à portée. À la manette : <span class="kbd">Select</span> pour entrer et sortir, <span class="kbd">RT</span> pour frapper.</li>
    </ul>
    <h3>Sorts et vagues</h3>
    <ul>
      <li><span class="kbd">{keyLabel(keys.spell1)}</span> et <span class="kbd">{keyLabel(keys.spell2)}</span> Vos deux sorts généraux (météores et renforts au départ) : les sorts de zone demandent de choisir ensuite un point sur la carte. Les autres s’obtiennent en terminant des niveaux de l’histoire ; choisissez-les à l’Atelier ou dans le salon.</li>
      <li>Le bouton rouge au début du chemin appelle la vague suivante ; survolez-le (ou touchez-le une fois) pour voir les ennemis qui arrivent. L’appeler en avance rapporte de l’or à chaque joueur et recharge les sorts.</li>
    </ul>
    <h3>Atelier : bannières et boutique</h3>
    <ul>
      <li>Les <b>étoiles</b> gagnées en partie se dépensent dans l’<b>Atelier</b> (menu principal, carte de campagne, fin de partie). Elles viennent des niveaux de l’histoire (jusqu’à 3 par niveau et par difficulté), de la survie (1 toutes les 5 vagues) et des victoires sur un niveau déjà parfait (+1).</li>
      <li><b>Bannières</b> : sept corps d’armée (Archers, Casernes, Mages, Artillerie, Intendance, Royaume, Renforts et sorts) de cinq rangs, à apprendre dans l’ordre. Aux rangs 3 et 5, en losange, vous choisissez entre deux doctrines et pouvez en changer librement. Les bonus sont permanents et toutes les étoiles investies peuvent être reprises à tout moment.</li>
      <li><b>Boutique</b> : bourse d’or, potion de vie, fiole de givre et bombe, à usage unique. Ils apparaissent en partie à côté des sorts ; la fiole et la bombe se lancent sur la carte.</li>
    </ul>
    <h3>En coopération</h3>
    <ul>
      <li>Chaque joueur a son or et ses tours (bannières à sa couleur). Les vies sont communes.</li>
      <li>Les ennemis ont plus de PV et sont plus nombreux selon le nombre de joueurs.</li>
      <li><b>Alt + clic</b> pour signaler un point à vos alliés, <span class="kbd">{keyLabel(keys.chat)}</span> pour discuter, et le bouton cadeau pour donner 50 or.</li>
    </ul>
    <h3>Caméra</h3>
    <p>Molette pour zoomer vers le curseur, glisser (clic gauche, droit ou molette) pour déplacer, flèches du clavier.</p>
    <p>Au tactile : glissez un doigt pour déplacer la carte, pincez à deux doigts pour zoomer, touchez deux fois le terrain pour zoomer ou revenir à la vue d’ensemble. En portrait, la carte pivote pour occuper toute la hauteur.</p>
</Fenetre>

<style>
  h3 { margin: 18px 0 4px; font-size: 1.4em; color: var(--gold); }
  p, ul { margin: 6px 0; line-height: 1.5; max-width: 66ch; }
  ul { padding-left: 20px; }
  li { margin: 4px 0; }
  li::marker { color: var(--gold); }
</style>
