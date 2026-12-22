<script lang="ts">
  import Ico from './Ico.svelte';
  import { DIFFICULTY_NAMES, LEVELS, PLAYER_COLORS } from '@dfend/shared';
  import { app } from '../app';
  import { progress, ui } from '../state.svelte';
  import { ICON } from './icons';

  const e = $derived(ui.end!);
  const multi = $derived(!!ui.game?.multi);
  const level = $derived(ui.game?.level ?? -1);
  const hasNext = $derived(e.mode === 'story' && e.won && level + 1 < LEVELS.length && level + 1 <= progress.unlocked);
  $effect(() => {
    if (e.mode === 'survival' && !multi && !ui.submitted) void app.submitScore();
  });
  const hex = (c: number) => '#' + c.toString(16).padStart(6, '0');
  const total = $derived(e.stats.reduce((s, p) => s + p.damage, 0) || 1);
</script>

<div class="overlay-bg">
  {#if e.won}<div class="rayons" aria-hidden="true"></div>{/if}
  <div class="bloc">
    <!-- le résultat déborde du parchemin : étoiles d'abord, titre sur un ruban -->
    {#if e.mode === 'story' && e.won}
      <div class="stars">{#each [0, 1, 2] as k}<span class:on={k < e.stars} style="animation-delay:{0.25 + k * 0.28}s"><Ico k={k < e.stars ? 'star' : 'starEmpty'} fb={k < e.stars ? ICON.star : ICON.starEmpty} /></span>{/each}</div>
    {:else if e.mode !== 'story'}
      <div class="embl"><Ico k="trophy" fb={ICON.trophy} /></div>
    {:else}
      <div class="embl"><Ico k="skull" fb={ICON.skull} /></div>
    {/if}
    <h1 class="ruban" class:perdu={e.mode === 'story' && !e.won}>{e.mode === 'story' ? (e.won ? 'Victoire !' : 'Défaite…') : `${e.wave} vague${e.wave > 1 ? 's' : ''} tenue${e.wave > 1 ? 's' : ''}`}</h1>
    <div class="panel end">
      {#if e.mode === 'story'}
        <p class="sous">{#if e.won}Chapitre {level + 1}{LEVELS[level] ? ', ' + LEVELS[level].name : ''} : la route est libre.{:else}Les forces de Kessin ont franchi la porte. Relevez-vous, le royaume compte sur vous.{/if}</p>
      {:else}
        <p class="sous">Survie en {DIFFICULTY_NAMES[e.difficulty]}. Les ménestrels en parleront.</p>
      {/if}
      {#if ui.starsGained > 0 || ui.heroPointsGained > 0}
        <div class="gains">
          {#if ui.starsGained > 0}<button onclick={() => (ui.overlay = 'atelier')}><Ico k="star" fb={ICON.star} /><span><b>+{ui.starsGained}</b> étoile{ui.starsGained > 1 ? 's' : ''}<small>À dépenser à l’atelier</small></span></button>{/if}
          {#if ui.heroPointsGained > 0}<button onclick={() => (ui.overlay = 'herotree')}>{#if ui.portraits[ui.hero]}<img src={ui.portraits[ui.hero]} alt="" />{/if}<span><b>+{ui.heroPointsGained}</b> point{ui.heroPointsGained > 1 ? 's' : ''} de héros<small>À dépenser dans son arbre</small></span></button>{/if}
        </div>
      {/if}
      <table>
        <thead><tr><th>Joueur</th><th>Éliminations</th><th>Dégâts</th><th>Or gagné</th></tr></thead>
        <tbody>
          {#each e.stats as s}
            <tr><td>{s.name}</td><td>{s.kills}</td><td class="dmgcell">{#if e.stats.length > 1}<span class="bar"><i style="width:{(s.damage / total) * 100}%; background:{hex(PLAYER_COLORS[s.id] ?? 0xf2b33d)}"></i></span>{/if}{s.damage}</td><td>{s.gold}</td></tr>
          {/each}
        </tbody>
      </table>
      <div class="btns">
        {#if hasNext && !multi}
          <button class="btn gold big" onclick={() => app.startSolo('story', LEVELS[level + 1].mapId, e.difficulty, app.game?.cfg.players[0].hero ?? ui.hero, level + 1)}>Chapitre suivant</button>
        {/if}
        {#if !multi}<button class="btn" class:gold={!hasNext} class:big={!hasNext} onclick={() => app.restart()}>{e.mode === 'story' && !e.won ? 'Réessayer' : 'Rejouer'}</button>{/if}
        <button class="btn" onclick={() => app.leaveGame()}>{multi ? 'Retour au salon' : 'Quitter'}</button>
      </div>
    </div>
  </div>
</div>

<style>
  .bloc { position: relative; width: min(540px, 100%); display: flex; flex-direction: column; align-items: center; animation: ouvre 0.35s cubic-bezier(0.2, 1.3, 0.4, 1); }
  /* rayons de soleil derrière une victoire */
  .rayons { position: absolute; left: 50%; top: 32%; width: 170vmax; height: 170vmax; margin: -85vmax; border-radius: 50%; pointer-events: none; background: repeating-conic-gradient(rgba(255, 224, 130, 0.22) 0 9deg, transparent 9deg 18deg); -webkit-mask: radial-gradient(closest-side, #000, transparent 65%); mask: radial-gradient(closest-side, #000, transparent 65%); animation: tourne 60s linear infinite; }
  @keyframes tourne { to { rotate: 360deg; } }
  .stars { display: flex; justify-content: center; margin-bottom: -22px; z-index: 2; }
  .stars span { width: 112px; height: 112px; margin: 0 -5px; animation: starIn 0.5s cubic-bezier(0.2, 1.7, 0.4, 1) both; }
  .stars span:nth-child(2) { width: 134px; height: 134px; margin-top: -26px; }
  .stars span:nth-child(1) { rotate: -10deg; } .stars span:nth-child(3) { rotate: 10deg; }
  .stars :global(.icon), .embl :global(.icon) { width: 100%; height: 100%; margin: 0; filter: drop-shadow(0 8px 10px rgba(48, 26, 8, 0.55)); }
  @keyframes starIn { from { transform: scale(2.4) rotate(-50deg); opacity: 0; } }
  .embl { width: 122px; height: 122px; margin-bottom: -26px; z-index: 2; }
  .ruban { position: relative; z-index: 3; margin: 0 0 -20px; padding: 7px 52px 11px; font-size: 2.7em; line-height: 1.05; text-align: center; color: #fff; text-shadow: 0 3px 5px rgba(48, 26, 8, 0.65); background: linear-gradient(180deg, #f2575a, #b01e38); box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.4); clip-path: polygon(0 0, 100% 0, calc(100% - 22px) 50%, 100% 100%, 0 100%, 22px 50%); }
  .ruban.perdu { background: linear-gradient(180deg, #8a7258, #54402c); }
  .end { width: 100%; padding: 20px 6px 0; display: flex; flex-direction: column; gap: 15px; text-align: center; }
  .sous { margin: 0; font-weight: 800; font-size: 1.08em; color: var(--muted); }
  .gains { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; }
  .gains button { display: flex; align-items: center; gap: 9px; padding: 7px 14px 7px 7px; border: 1.5px solid var(--line); border-radius: 16px; background: var(--panel-hi); color: var(--text); font-weight: 800; text-align: left; cursor: pointer; transition: transform 0.1s; animation: pop 0.3s ease 1.1s both; }
  .gains button:hover { transform: translateY(-2px); }
  .gains :global(.icon), .gains img { flex: none; width: 48px; height: 48px; margin: 0; border-radius: 50%; }
  .gains img { background: var(--page); }
  .gains b { font-family: var(--font-display); font-weight: 400; font-size: 1.45em; line-height: 1; color: var(--gold); }
  .gains small { display: block; color: var(--muted); font-size: 0.86em; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-weight: 800; }
  th, td { padding: 6px; text-align: right; }
  td { border-top: 1.5px solid rgba(150, 100, 30, 0.25); }
  th:first-child, td:first-child { text-align: left; }
  th { font-size: 0.86em; font-weight: 800; color: var(--muted); }
  .dmgcell { white-space: nowrap; }
  .bar { width: 60px; height: 8px; margin-right: 8px; background: rgba(120, 78, 30, 0.2); border-radius: 99px; overflow: hidden; display: inline-block; vertical-align: middle; }
  .bar i { display: block; height: 100%; }
  .btns { display: flex; justify-content: center; align-items: center; flex-wrap: wrap; gap: 11px; }
  .btns .big { flex: 1 1 100%; }
  .btns .btn:not(.big) { flex: 1; }
  @media (max-width: 560px) {
    .stars span { width: 88px; height: 88px; } .stars span:nth-child(2) { width: 106px; height: 106px; }
    .ruban { font-size: 2.1em; padding: 6px 38px 9px; }
    .end { padding: 20px 2px 0; }
    .bar { display: none; }
  }
  @media (max-height: 520px) {
    .stars span { width: 62px; height: 62px; } .stars span:nth-child(2) { width: 74px; height: 74px; margin-top: -14px; }
    .embl { width: 70px; height: 70px; }
    .ruban { font-size: 1.7em; }
    .end { padding: 12px 4px 0; gap: 6px; }
    .end :global(.btn) { min-height: 40px; padding-block: 4px; }
  }
</style>
