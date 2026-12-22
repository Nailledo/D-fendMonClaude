<script lang="ts">
  import Fenetre from './Fenetre.svelte';
  import { HEROES, HERO_IDS, type HeroId } from '@dfend/shared';
  import { heroName, setHero, setName, setSkin, ui } from '../state.svelte';
  import { save } from '../storage';
  import SkinTones from './SkinTones.svelte';

  /** Premier lancement : choix de l'apparence (skin) du héros ; ses pouvoirs viennent ensuite de l'arbre du héros. */
  let pick = $state<HeroId>(ui.hero);
  // la couleur de peau s'applique tout de suite (portraits et personnage de l'accueil)
  let tone = $state(ui.skin);
  let name = $state(ui.name);
  function done() {
    setHero(pick);
    setSkin(tone);
    if (name.trim()) setName(name.trim());
    save('skinChosen2', true);
    ui.overlay = null;
  }
</script>

<Fenetre titre="Votre personnage" largeur="820px" onclose={done}>
  <div class="box">
    <p class="sub">C’est seulement une apparence, que vous pourrez changer à tout moment. Tous débutent en Aventurier ; la classe se choisit ensuite dans l’arbre du héros.</p>
    <label class="pseudo">Votre pseudo <input type="text" maxlength="16" placeholder="Votre pseudo" bind:value={name} /></label>
    <div class="list">
      {#each HERO_IDS as h}
        <button class="hero" class:on={pick === h} onclick={() => (pick = h)} ondblclick={() => { pick = h; done(); }}>
          {#if ui.portraits['full_' + h] || ui.portraits[h]}<img src={ui.portraits['full_' + h] ?? ui.portraits[h]} alt="" />{/if}
          <b>{HEROES[h].title}</b>
        </button>
      {/each}
    </div>
    <SkinTones value={tone} onpick={(k) => { tone = k; setSkin(k); }} />
    <p class="desc"><b>{heroName(name)}</b>, {HEROES[pick].title.toLowerCase()}. {HEROES[pick].desc}</p>
  </div>
  {#snippet pied()}<button class="btn gold big jouer" onclick={done}>Jouer ce personnage</button>{/snippet}
</Fenetre>

<style>
  .box { display: flex; flex-direction: column; gap: 14px; align-items: center; text-align: center; }
  .jouer { margin: 0 auto; min-width: min(340px, 100%); }
  .sub, .desc { margin: 0; max-width: 62ch; font-weight: 700; color: var(--muted); line-height: 1.4; }
  .desc { color: var(--text); min-height: 2.8em; }
  .list { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; width: 100%; }
  .hero { cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 7px; padding: 9px 6px; border: 0; background: none; border-radius: var(--r-sm); color: var(--text); transition: transform 0.12s; }
  .hero:hover { transform: translateY(-2px); }
  .hero.on { background: rgba(255, 197, 58, 0.35); box-shadow: inset 0 0 0 2px var(--gold-lo); }
  .hero.on img { box-shadow: 0 0 0 3px #ffd976, 0 0 0 5px #8a4f1a, 0 0 18px rgba(255, 190, 50, 0.8); }
  .hero img { width: 100%; max-width: 112px; aspect-ratio: 1; border-radius: 50%; box-shadow: 0 0 0 2.5px #e3ac48, 0 4px 8px rgba(48, 26, 8, 0.35); background: var(--page); }
  .hero b { font-family: var(--font-display); font-weight: 400; font-size: 1.05em; line-height: 1.1; }
  .pseudo { display: flex; align-items: center; gap: 10px; font-weight: 900; }
  .pseudo input { width: 200px; }
  @media (max-width: 720px) { .list { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
</style>
