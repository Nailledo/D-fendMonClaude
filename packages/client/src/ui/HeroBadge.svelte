<script lang="ts">
  import { buildCost, chosenRoute, classLook, classOf } from '@dfend/shared';
  import { heroName, progress, ui } from '../state.svelte';
  import { heroBuild, heroPointsLeft } from '../meta';
  import { hex } from './classIcons';

  /** Héros du joueur : apparence + classe, et accès à l'arbre du héros. */
  const b = $derived((progress.hero, heroBuild()));
  const c = $derived(classLook(classOf(b) ? b.cls : -1));
  const spent = $derived(buildCost(b));
  const rt = $derived(classOf(b)?.routes[chosenRoute(b)]?.name ?? '');
  const pts = $derived(heroPointsLeft());
</script>

<button class="badge" style="--cc:{hex(c.color)}" onclick={() => (ui.overlay = 'herotree')}>
  {#if ui.portraits[ui.hero]}<img src={ui.portraits[ui.hero]} alt="" />{/if}
  <span class="tx">
    <b>{heroName()}</b>
    <span class="cl">{c.name}{rt ? `, ${rt}` : ''}{spent ? ` (${spent} point${spent > 1 ? 's' : ''})` : ''}</span>
  </span>
  <span class="go">Améliorer{#if pts > 0}<em>{pts}</em>{/if}</span>
</button>

<style>
  .badge { cursor: pointer; width: 100%; display: flex; align-items: center; gap: 10px; padding: 6px 10px 6px 6px; text-align: left; font: inherit; color: var(--text);
    background: var(--panel-hi); border: 1.5px solid var(--line); border-radius: var(--r-sm); box-shadow: 0 2px 5px rgba(48, 26, 8, 0.22); transition: transform 0.08s; }
  .badge:hover { transform: translateY(-2px); }
  img { width: 48px; height: 48px; flex: none; border-radius: 50%; border: 1.5px solid var(--line); background: var(--page); }
  .tx { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .tx b { font-family: var(--font-display); font-weight: 400; font-size: 1.2em; line-height: 1.05; }
  .cl { font-size: 0.85em; font-weight: 800; color: var(--muted); }
  .go { flex: none; display: inline-flex; align-items: center; gap: 5px; font-weight: 900; font-size: 0.85em; padding: 4px 10px; border: 1.5px solid var(--line); border-radius: 99px; background: var(--toon-gold); color: var(--gold-ink); }
  em { font-style: normal; min-width: 20px; text-align: center; padding: 0 5px; border-radius: 99px; background: var(--toon-red); color: #fff; font-size: 0.9em; }
</style>
