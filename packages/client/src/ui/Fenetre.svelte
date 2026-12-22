<script lang="ts">
  import type { Snippet } from 'svelte';
  import Ico from './Ico.svelte';
  import { ICON } from './icons';
  import { ui } from '../state.svelte';

  /**
   * Cadre commun à toutes les fenêtres et pages de menu : retour toujours en haut à gauche, titre,
   * monnaie utile à droite, contenu qui défile, actions collées en bas (`pied`).
   */
  let { titre, icone = '', fb = '', largeur = '760px', haute = false, onclose, droite, pied, children, attrs = {}, onglets = [], onglet = '', ononglet }: {
    titre: string; icone?: string; fb?: string; largeur?: string; haute?: boolean;
    onclose?: () => void; droite?: Snippet; pied?: Snippet; children: Snippet; attrs?: Record<string, string | undefined>;
    /** onglets [identifiant, nom], rattachés au bandeau : ils restent visibles quand le contenu défile */
    onglets?: string[][]; onglet?: string; ononglet?: (id: string) => void;
  } = $props();
  const fermer = () => (onclose ? onclose() : (ui.overlay = null));
  // en partie, Échap est géré par le jeu (GameClient)
  function touche(e: KeyboardEvent) {
    if (e.code !== 'Escape' || ui.screen === 'game' || e.defaultPrevented) return;
    e.preventDefault();
    fermer();
  }
</script>

<svelte:window onkeydown={touche} />

<div class="overlay-bg" role="presentation" onpointerdown={(e) => { if (e.target === e.currentTarget) fermer(); }}>
  <div class="panel fen" class:haute style="--fw:{largeur}" role="dialog" aria-label={titre} {...attrs}>
    <div class="tete">
      <button class="rond" aria-label="Retour" title="Retour" onclick={fermer}>{@html ICON.back}</button>
      <h2>{#if icone}<Ico k={icone} {fb} />{/if}{titre}</h2>
      {@render droite?.()}
    </div>
    {#if onglets.length}
      <div class="onglets" role="tablist">
        {#each onglets as [id, nom]}<button role="tab" aria-selected={onglet === id} class:on={onglet === id} onclick={() => ononglet?.(id)}>{nom}</button>{/each}
      </div>
    {/if}
    <div class="corps">{@render children()}</div>
    {#if pied}<div class="pied">{@render pied()}</div>{/if}
  </div>
</div>

<style>
  .haute { height: min(100%, 940px); }
  .onglets { flex: none; display: flex; gap: 4px; padding: 10px 6px 0; overflow-x: auto; scrollbar-width: none; border-bottom: 2px solid rgba(110, 66, 24, 0.45); }
  .onglets button { flex: 1; min-height: 40px; padding: 5px 14px 6px; border: 1.5px solid rgba(110, 66, 24, 0.3); border-bottom: 0; border-radius: 9px 9px 0 0; background: rgba(150, 100, 45, 0.16); color: var(--muted); font-weight: 900; white-space: nowrap; cursor: pointer; }
  .onglets button:hover { background: rgba(255, 246, 220, 0.5); }
  .onglets button.on { background: var(--panel-hi); color: var(--text); border-color: rgba(110, 66, 24, 0.55); box-shadow: inset 0 3px 0 #b3382c; }
  @media (max-width: 640px) { .onglets { padding: 6px 8px 0; } .onglets button { padding: 4px 10px; font-size: 0.92em; } }
</style>
