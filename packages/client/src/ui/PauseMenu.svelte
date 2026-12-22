<script lang="ts">
  import { app } from '../app';
  import Ico from './Ico.svelte';
  import { ICON } from './icons';
  import { net } from '../net/Net';
  import { ui } from '../state.svelte';

  const local = $derived(!!app.game?.host.local);
  const canFull = typeof document !== 'undefined' && !!document.fullscreenEnabled;
  let isFull = $state(typeof document !== 'undefined' && !!document.fullscreenElement);
  function toggleFull() {
    if (document.fullscreenElement) void document.exitFullscreen().then(() => (isFull = false));
    else void document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => (isFull = true)).catch(() => {});
  }
  function resume() {
    if (local) app.game?.setPaused(false);
    else ui.paused = false;
  }
</script>

<div class="overlay-bg">
  <div class="panel fen" style="--fw:340px" role="dialog" aria-label={local ? 'Pause' : 'Menu'}>
    <div class="tete"><h2 class="c">{local ? 'Pause' : 'Menu'}</h2></div>
    <div class="corps">
      {#if !local}<p class="muted">La partie continue pendant que ce menu est ouvert.</p>{/if}
      <button class="btn gold big" onclick={resume}>Reprendre</button>
      <div class="deux">
        <button class="tuile" onclick={() => (ui.overlay = 'settings')}><Ico k="engrenage" fb={ICON.gear} />Réglages</button>
        <button class="tuile" onclick={() => (ui.overlay = 'help')}><Ico k="livre" fb={ICON.help} />Comment jouer</button>
      </div>
      <div class="fins">
      {#if local}<button class="btn" onclick={() => app.restart()}>Recommencer la partie</button>{/if}
      {#if canFull}<button class="btn" onclick={toggleFull}>{isFull ? 'Quitter le plein écran' : 'Plein écran'}</button>{/if}
      <button class="btn red" onclick={() => { if (!local) { net.send({ t: 'leave' }); ui.room = null; } app.leaveGame(); if (!local) ui.screen = 'multi'; }}>
        {local ? 'Quitter la partie' : 'Quitter le salon'}
      </button>
      </div>
    </div>
  </div>
</div>

<style>
  .c { justify-content: center; font-size: 2.1em !important; }
  .corps { gap: 11px; }
  .muted { margin: 0; color: var(--muted); font-size: 0.93em; font-weight: 700; text-align: center; }
  .deux { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .fins { display: flex; flex-direction: column; gap: 11px; }
  .tuile { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 9px 6px 10px; border: 1.5px solid var(--line); border-radius: var(--r-sm); background: var(--panel-hi); color: var(--text); font-weight: 900; font-size: 0.93em; cursor: pointer; transition: transform 0.1s; }
  .tuile:hover { transform: translateY(-2px); }
  .tuile :global(.icon) { width: 54px; height: 54px; margin: 0; }
  /* téléphone couché : tout tient sans défiler */
  @media (max-height: 520px) {
    .panel { --fw: 520px !important; }
    .c { font-size: 1.6em !important; }
    .tuile { flex-direction: row; justify-content: center; padding: 6px; }
    .tuile :global(.icon) { width: 38px; height: 38px; }
    .fins { flex-flow: row wrap; }
    .fins .btn { flex: 1 1 200px; }
  }
</style>
