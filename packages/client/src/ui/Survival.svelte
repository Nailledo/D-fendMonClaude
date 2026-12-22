<script lang="ts">
  import Fenetre from './Fenetre.svelte';
  import Ico from './Ico.svelte';
  import { DIFFICULTY_NAMES, MAPS, SURVIVAL_MAPS, type Difficulty } from '@dfend/shared';
  import { app } from '../app';
  import { audio } from '../audio/Audio';
  import { setDifficulty, ui } from '../state.svelte';
  import HeroBadge from './HeroBadge.svelte';
  import { imageUrl } from './images';
  import { ICON } from './icons';

  let map = $state(SURVIVAL_MAPS[0]);
  const diff = $derived<Difficulty>(ui.difficulty);
  let top = $state<{ name: string; wave: number }[]>([]);
  const BIOME_DESC: Record<string, string> = {
    carrefour: 'Trois routes s’ouvrent au fil des vagues.',
    brumes: 'Le brouillard du marais cache des surprises.',
    fournaise: 'Quatre chemins, la lave et beaucoup de démons.',
  };
  $effect(() => {
    const m = map, d = diff;
    fetch(`/api/leaderboard?map=${m}&players=1&difficulty=${d}`).then((r) => r.json()).then((j) => (top = j.rows ?? [])).catch(() => (top = []));
  });
  function play() {
    audio.play('click');
    app.startSolo('survival', map, diff, ui.hero);
  }
</script>

<Fenetre titre="Survie" icone="cor" fb={ICON.horn} largeur="960px" onclose={() => (ui.screen = 'title')}>
  <div class="cols">
    <div class="gauche">
      <p class="intro">Des vagues sans fin, une mutation toutes les 5 vagues, un boss toutes les 10. Jusqu’où tiendrez-vous ?</p>
      <div class="maps">
        {#each SURVIVAL_MAPS as m}
          <button class="map {MAPS[m].biome}" class:on={map === m} onclick={() => (map = m)}>
            <i style="background-image:url({imageUrl('royaume')})"></i><b>{MAPS[m].name}</b><span>{BIOME_DESC[m]}</span>
          </button>
        {/each}
      </div>
      <div class="seg">
        {#each DIFFICULTY_NAMES as d, i}<button class:on={diff === i} onclick={() => setDifficulty(i as Difficulty)}>{d}</button>{/each}
      </div>
      <HeroBadge />
    </div>
    <div class="lb">
      <h3><Ico k="trophy" fb={ICON.trophy} /> Meilleurs scores</h3>
      {#if top.length === 0}<p class="vide">Personne n’a encore tenu ici en {DIFFICULTY_NAMES[diff]}. À vous l’honneur !</p>{/if}
      <ol>{#each top.slice(0, 10) as r}<li><span>{r.name}</span><b>vague {r.wave}</b></li>{/each}</ol>
    </div>
  </div>
  {#snippet pied()}
    <button class="btn gold big grow" onclick={play}>Jouer</button>
    <button class="btn" onclick={() => { ui.screen = 'multi'; app.connect(); }}><Ico k="coop" fb={ICON.users} />À plusieurs</button>
  {/snippet}
</Fenetre>

<style>
  .cols { display: grid; grid-template-columns: minmax(0, 1fr) 270px; gap: 22px; }
  .gauche { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
  .intro { margin: 0; font-weight: 700; color: var(--muted); }
  .maps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
  .map { position: relative; cursor: pointer; text-align: left; padding: 0 11px 11px; border: 0; color: #fff; display: flex; flex-direction: column; gap: 5px; border-radius: 16px; background: var(--b); overflow: hidden; box-shadow: 0 0 0 2px var(--line), 0 5px 10px rgba(48, 26, 8, 0.3); transition: transform 0.12s; }
  /* chaque terrain montre sa contrée sur la maquette du royaume */
  .map i { display: block; height: 108px; margin: 0 -11px 4px; background-size: 380%; -webkit-mask: linear-gradient(#000 70%, transparent); mask: linear-gradient(#000 70%, transparent); }
  .map.vallee { --b: #3f7a34; } .map.vallee i { background-position: 12% 45%; }
  .map.marais { --b: #3d5f4c; } .map.marais i { background-position: 47% 60%; }
  .map.cendre { --b: #5a3340; } .map.cendre i { background-position: 90% 22%; }
  .map b { font-family: var(--font-display); font-weight: 400; font-size: 1.3em; line-height: 1; }
  .map span { font-size: 0.88em; font-weight: 700; line-height: 1.3; opacity: 0.95; }
  .map:hover { transform: translateY(-3px); }
  .map.on { box-shadow: 0 0 0 3.5px #ffd976, 0 0 0 6px #a8560e, 0 0 20px rgba(255, 190, 50, 0.7); }
  h3 { margin: 0 0 6px; font-size: 1.35em; display: flex; align-items: center; gap: 6px; }
  h3 :global(.icon) { width: 38px; height: 38px; margin: -6px 0; }
  .vide { margin: 0; color: var(--muted); font-weight: 700; }
  ol { margin: 0; padding: 0; list-style: none; counter-reset: r; }
  li { display: flex; justify-content: space-between; gap: 8px; padding: 6px 2px; border-bottom: 1.5px solid rgba(150, 100, 30, 0.22); font-weight: 700; font-variant-numeric: tabular-nums; counter-increment: r; }
  li::before { content: counter(r); color: var(--faint); width: 1.5em; }
  li span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  li b { color: var(--gold); }
  @media (max-width: 860px) { .cols { grid-template-columns: 1fr; } }
  @media (max-width: 560px) {
    .maps { grid-template-columns: 1fr; gap: 9px; }
    .map { min-height: 84px; padding: 13px 12px 12px 42%; justify-content: center; }
    .map i { position: absolute; left: 0; top: 0; bottom: 0; width: 44%; height: 100%; margin: 0; background-size: 330%; -webkit-mask: linear-gradient(90deg, #000 75%, transparent); mask: linear-gradient(90deg, #000 75%, transparent); }
  }
</style>
