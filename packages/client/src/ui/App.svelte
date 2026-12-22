<script lang="ts">
  import { ui } from '../state.svelte';
  import Title from './Title.svelte';
  import StoryMap from './StoryMap.svelte';
  import Survival from './Survival.svelte';
  import Multi from './Multi.svelte';
  import Lobby from './Lobby.svelte';
  import Hud from './Hud.svelte';
  import Settings from './Settings.svelte';
  import Encyclopedia from './Encyclopedia.svelte';
  import Leaderboard from './Leaderboard.svelte';
  import Help from './Help.svelte';
  import Atelier from './Atelier.svelte';
  import HeroTree from './HeroTree.svelte';
  import SkinPick from './SkinPick.svelte';
  import Loading from './Loading.svelte';
</script>

{#if ui.screen === 'title'}
  <Title />
{:else if ui.screen === 'story'}
  <StoryMap />
{:else if ui.screen === 'survival'}
  <Survival />
{:else if ui.screen === 'multi'}
  <Multi />
{:else if ui.screen === 'lobby'}
  <Lobby />
{:else if ui.screen === 'game'}
  <Hud />
{/if}

{#if ui.overlay === 'settings'}<Settings />{/if}
{#if ui.overlay === 'encyclo'}<Encyclopedia />{/if}
{#if ui.overlay === 'leaderboard'}<Leaderboard />{/if}
{#if ui.overlay === 'help'}<Help />{/if}
{#if ui.overlay === 'atelier'}<Atelier />{/if}
{#if ui.overlay === 'herotree'}<HeroTree />{/if}
{#if ui.overlay === 'skin'}<SkinPick />{/if}

<Loading />

<div class="toasts" class:boss={ui.screen === 'game' && ui.hud.boss.on} class:vue={ui.fpv && ui.touch}>
  {#each ui.toasts as t (t.id)}
    <div class="toast {t.kind}">{t.text}{#if t.n > 1}<b>&nbsp;×{t.n}</b>{/if}</div>
  {/each}
</div>

<style>
  .toasts { position: fixed; top: calc(76px + env(safe-area-inset-top, 0px)); left: 50%; transform: translateX(-50%); display: flex; flex-direction: column; gap: 6px; align-items: center; z-index: 60; width: min(560px, calc(100vw - 32px)); pointer-events: none; }
  .toasts.vue { top: calc(98px + env(safe-area-inset-top, 0px)); }
  @media (max-width: 640px) { .toasts.vue { top: calc(160px + env(safe-area-inset-top, 0px)); } }
  .toast { padding: 6px 20px 8px; color: var(--ink); border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 18px 22px / 7px 8px stretch; font-weight: 800; line-height: 1.3; animation: pop 0.22s ease; text-align: center; text-wrap: balance; }
  .toast.warn { border-image-source: url('/ui/etiquette-kraft.webp'); }
  .toast.danger { color: var(--bad); }
  .toast.good { color: var(--good); }
  .toast.enemy { color: var(--magic); }
  @media (max-width: 640px) { .toasts { top: calc(112px + env(safe-area-inset-top, 0px)); font-size: 0.92em; } }
  /* barre de vie d'un boss en haut : les messages passent dessous */
  .toasts.boss { top: calc(154px + env(safe-area-inset-top, 0px)); }
</style>
