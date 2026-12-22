<script lang="ts">
  import { app } from '../app';
  import { dom } from '../game/GameClient';
  import { PAD_BUTTONS, keyLabel, keysFpv, saveSettings, settings, type FpAction } from '../settings';
  import { ui } from '../state.svelte';
  import Ico from './Ico.svelte';
  import { ICON } from './icons';

  /** Ce que voit le héros par-dessus le monde : viseur, boussole, coups reçus, manche tactile, aide des premiers pas. */
  let compass: HTMLCanvasElement | undefined = $state();
  let hits: HTMLElement | undefined = $state();
  let stick: HTMLElement | undefined = $state();
  $effect(() => {
    dom.compass = compass ?? null;
    dom.hits = hits ?? null;
    dom.stick = stick ?? null;
    return () => { dom.compass = dom.hits = dom.stick = null; };
  });

  const fp = ui.fp;
  const doigt = $derived(fp.device === 'touch');
  const pad = $derived(fp.device === 'pad');
  /** nom de la touche sur l'appareil en main ; relu quand les réglages se ferment */
  const touche = $derived.by(() => {
    void ui.overlay;
    const p = fp.device === 'pad';
    return (a: FpAction) => (p ? PAD_BUTTONS[a]?.[1] ?? '' : keyLabel(keysFpv[a]));
  });
  const reprendre = $derived(fp.device === 'kbm' && !fp.locked && !fp.drag && !ui.touch && !ui.paused && !ui.overlay && !ui.dialog && !ui.chatOpen && !ui.end);

  // premiers pas : l'aide reste tant qu'on n'a pas marché et regardé autour de soi, puis ne revient plus
  let aide = $state(!settings.fpSeen);
  let marche = $state(false), regarde = $state(false), frappe = $state(false);
  $effect(() => {
    if (!aide) return;
    let y0 = NaN, pas = 0, fini = 0;
    const t = setInterval(() => {
      const f = app.game?.fps;
      if (!f?.on) return;
      if (Number.isNaN(y0)) y0 = f.yaw;
      if (f.pace && ++pas > 8) marche = true;
      if (Math.abs(f.yaw - y0) > 0.7) regarde = true;
      if (f.hit) frappe = true;
      if (marche && regarde && ++fini > (frappe ? 8 : 60)) {
        aide = false;
        settings.fpSeen = true;
        saveSettings();
      }
    }, 100);
    return () => clearInterval(t);
  });

  const bas = $derived(!ui.hud.hero.dead && ui.hud.hero.hp < 0.3);
</script>

{#if bas}<div class="blesse" aria-hidden="true"></div>{/if}
<div class="coups" bind:this={hits} aria-hidden="true">{#each Array(4) as _}<i><svg viewBox="0 0 200 60"><path d="M6 52C40 14 72 3 100 3s60 11 94 49c-32-22-62-29-94-29S38 30 6 52z" /></svg></i>{/each}</div>

<div class="boussole"><canvas bind:this={compass} aria-hidden="true"></canvas></div>

<svg class="viseur v{fp.aim}" class:vise={!!fp.cast} viewBox="-24 -24 48 48" aria-hidden="true">
  {#each [0, 90, 180, 270] as a}<g transform="rotate({a})"><path class="ombre" d="M-7-15C-3-17 3-17 7-15" /><path class="trait" d="M-7-15C-3-17 3-17 7-15" /></g>{/each}
  <circle r="2.6" />
</svg>

{#if fp.cast}
  <p class="sous viser">Relâchez pour lancer <b>{fp.cast}</b></p>
{:else if fp.use}
  {#if doigt}
    <button class="sous agir ui" class:non={!fp.use.ok} onclick={() => { app.game?.fpAction('use', true); }}>{@render agir()}</button>
  {:else}
    <p class="sous agir" class:non={!fp.use.ok}><span class="kbd">{touche('use')}</span>{@render agir()}</p>
  {/if}
{/if}

{#snippet agir()}<b>{fp.use?.text}</b>{#if fp.use?.cost}<span class="prix"><Ico k="coin" fb={ICON.coin} />{fp.use.cost}</span>{/if}{/snippet}

{#if reprendre}
  <p class="reprendre">Cliquez dans l’image pour reprendre la vue</p>
{:else if aide && !ui.dialog && !ui.paused}
  <div class="aide" class:doigt>
    {#if doigt}
      <p class:fait={marche}><b>À gauche</b>, le pouce fait marcher</p>
      <p class:fait={regarde}><b>À droite</b>, il tourne la tête</p>
      <p class:fait={frappe}>L’arrêt devant un ennemi <b>suffit pour frapper</b></p>
    {:else if pad}
      <p class:fait={marche}><b>Manche gauche</b> pour marcher</p>
      <p class:fait={regarde}><b>Manche droit</b> pour regarder</p>
      <p class:fait={frappe}><span class="kbd">RT</span> pour frapper</p>
    {:else}
      <p class:fait={marche}><span class="zqsd"><span class="kbd">{touche('fwd')}</span><span class="kbd">{touche('left')}</span><span class="kbd">{touche('back')}</span><span class="kbd">{touche('right')}</span></span> pour marcher</p>
      <p class:fait={regarde}><svg class="souris" viewBox="0 0 20 28"><rect x="1.5" y="1.5" width="17" height="25" rx="8.5" /><path d="M10 6v5" /></svg> {fp.drag ? 'glissez pour regarder' : 'pour regarder'}</p>
      <p class:fait={frappe}><svg class="souris" viewBox="0 0 20 28"><path class="plein" d="M10 1.5A8.5 8.5 0 0 0 1.5 10v3H10z" /><rect x="1.5" y="1.5" width="17" height="25" rx="8.5" /></svg> clic pour frapper</p>
    {/if}
  </div>
{/if}

{#if doigt}
  <div class="manche" bind:this={stick} aria-hidden="true"><i></i></div>
  <div class="repos" aria-hidden="true"></div>
{:else}
  <ul class="sorties">
    {#if !pad}<li><span class="kbd">{touche('map')}</span> Coup d’œil à la carte</li>{/if}
    <li><span class="kbd">{touche('fpv')}</span> Quitter cette vue</li>
  </ul>
{/if}

<style>
  /* ===== boussole : un ruban de parchemin, le cap au milieu ===== */
  .boussole { position: absolute; z-index: 3; top: calc(var(--b) + var(--sat)); left: 50%; transform: translateX(-50%); width: min(460px, 40vw); height: 46px; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 20px 24px / 7px 9px stretch; }
  canvas { display: block; width: 100%; height: 100%; }

  /* ===== viseur : un point, et quatre traits de plume qui se resserrent sur l'ennemi à portée ===== */
  .viseur { position: absolute; left: 50%; top: 50%; width: 48px; height: 48px; margin: -24px 0 0 -24px; overflow: visible; }
  .viseur circle { fill: #fff7df; stroke: rgba(48, 26, 8, 0.85); stroke-width: 1.4; }
  .viseur path { fill: none; stroke-linecap: round; opacity: 0; transform: translateY(-7px); transition: transform 0.14s cubic-bezier(0.2, 1.5, 0.4, 1), opacity 0.12s; }
  .viseur .ombre { stroke: rgba(48, 26, 8, 0.75); stroke-width: 5; }
  .viseur .trait { stroke: #fff7df; stroke-width: 2.6; }
  .v1 path { opacity: 0.6; }
  .v2 path { opacity: 1; transform: none; }
  .v2 .trait { stroke: #ffc53d; }
  .v2 circle { fill: #ffc53d; }
  .vise { opacity: 0.35; }

  /* ===== sous le viseur : ce qu'on peut faire ici ===== */
  .sous { position: absolute; left: 50%; top: calc(50% + 46px); transform: translateX(-50%); display: flex; align-items: center; gap: 9px; margin: 0; padding: 7px 18px 8px; white-space: nowrap; font: inherit; font-size: 1.02em; color: var(--ink); background: none; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 18px 22px / 7px 8px stretch; animation: vient 0.16s ease-out; }
  .sous b { font-weight: 900; }
  .sous .kbd { font-size: 0.95em; }
  .viser { color: var(--on-dark); border: 0; border-radius: 99px; background: var(--plaque); box-shadow: 0 2px 6px rgba(48, 26, 8, 0.5); top: calc(50% + 40px); padding: 4px 16px 6px; font-size: 0.95em; }
  .prix { display: inline-flex; align-items: center; gap: 2px; font-family: var(--font-display); font-size: 1.12em; color: var(--gold); }
  .non b { opacity: 0.65; }
  .non .prix { color: var(--bad); }
  button.agir { min-height: 46px; cursor: pointer; touch-action: manipulation; }
  @keyframes vient { from { opacity: 0; transform: translate(-50%, 6px); } }

  /* ===== coups reçus : une touche d'encre rouge du côté du coup ===== */
  .coups { position: absolute; left: 50%; top: 50%; width: 0; height: 0; }
  .coups i { position: absolute; left: 0; top: 0; opacity: 0; transform: rotate(var(--a, 0deg)); }
  .coups svg { position: absolute; left: calc(-0.5 * min(30vh, 34vw)); top: calc(-1 * min(35vh, 42vw)); width: min(30vh, 34vw); height: auto; fill: #c3271c; filter: drop-shadow(0 0 5px rgba(120, 10, 0, 0.65)); }
  .coups i:global(.go) { animation: coup 0.85s ease-out; }
  @keyframes coup { 0% { opacity: 0; } 8% { opacity: var(--f, 1); } 45% { opacity: calc(var(--f, 1) * 0.8); } 100% { opacity: 0; } }
  .blesse { position: absolute; inset: 0; background: radial-gradient(ellipse at center, transparent 52%, rgba(178, 20, 16, 0.42)); animation: souffle 1.5s ease-in-out infinite; }
  @keyframes souffle { 50% { opacity: 0.45; } }

  /* ===== reprise, premiers pas, sorties ===== */
  .reprendre { position: absolute; left: 50%; top: calc(50% + 46px); transform: translateX(-50%); margin: 0; padding: 9px 24px 11px; white-space: nowrap; font-family: var(--font-display); font-size: 1.25em; color: var(--ink); border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 20px 24px / 8px 9px stretch; animation: vient 0.2s ease-out; }
  .aide { position: absolute; left: 50%; bottom: calc(118px + var(--sab)); transform: translateX(-50%); display: flex; align-items: center; gap: 24px; padding: 9px 24px 11px; color: var(--ink); font-weight: 700; white-space: nowrap; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 20px 24px / 8px 9px stretch; animation: vient 0.3s ease-out; }
  .aide p { margin: 0; display: flex; align-items: center; gap: 7px; transition: opacity 0.3s; }
  .aide b { font-weight: 900; }
  .aide .fait { opacity: 0.38; }
  .zqsd { display: grid; grid-template-columns: repeat(3, 1.75em); gap: 3px 2px; justify-items: center; }
  .zqsd .kbd:first-child { grid-column: 2; }
  .zqsd .kbd:nth-child(2) { grid-column: 1; }
  .souris { width: 20px; height: 28px; fill: none; stroke: var(--ink); stroke-width: 2.2; stroke-linecap: round; }
  .souris .plein { fill: #e8a435; stroke: none; }
  .aide.doigt { bottom: auto; top: calc(102px + var(--sat)); flex-direction: column; align-items: flex-start; gap: 5px; padding: 9px 20px 11px; font-size: 0.95em; }
  .aide.doigt p { display: block; }
  .sorties { position: absolute; left: calc(var(--b) + 6px + var(--sal)); top: calc(var(--b) + 62px + var(--sat)); margin: 0; padding: 0; list-style: none; display: grid; gap: 7px; color: #fff; font-weight: 800; font-size: 0.9em; text-shadow: 0 1px 2px #2c1503, 0 0 7px rgba(48, 26, 8, 0.85); }
  .sorties .kbd { margin-right: 5px; text-shadow: none; }

  /* ===== manche sous le pouce ===== */
  .repos, .manche i { border-radius: 50%; }
  .repos { position: absolute; left: calc(26px + var(--sal)); bottom: calc(30px + var(--sab)); width: 116px; height: 116px; border: 3px solid rgba(255, 247, 223, 0.45); background: radial-gradient(circle, rgba(255, 247, 223, 0.5) 24%, transparent 26%); box-shadow: 0 0 0 1.5px rgba(48, 26, 8, 0.3), inset 0 0 0 1.5px rgba(48, 26, 8, 0.3); }
  .manche { position: fixed; left: 0; top: 0; width: 0; height: 0; opacity: 0; }
  .manche:global(.on) { opacity: 1; }
  .manche:global(.on) + .repos { opacity: 0; }
  .manche::before { content: ''; position: absolute; left: -58px; top: -58px; width: 116px; height: 116px; border-radius: 50%; border: 3px solid rgba(255, 247, 223, 0.85); background: rgba(48, 26, 8, 0.22); box-shadow: 0 0 0 1.5px rgba(48, 26, 8, 0.45); }
  .manche i { position: absolute; left: -29px; top: -29px; width: 58px; height: 58px; background: url('/ui/cuir.webp') center / contain no-repeat; filter: drop-shadow(0 3px 5px rgba(48, 26, 8, 0.5)); }

  /* au doigt et sur les fenêtres étroites, le ruban passe sous le bandeau de vague */
  :global(.hud.touch) .boussole { top: calc(56px + var(--sat)); width: min(340px, 46vw); height: 34px; }
  @media (max-width: 640px) {
    :global(.hud.touch) .boussole { top: calc(116px + var(--sat)); width: calc(100vw - 40px); }
    .aide:not(.doigt) { flex-direction: column; align-items: flex-start; gap: 6px; }
    .aide.doigt { top: calc(164px + var(--sat)); }
  }
  @media (max-width: 1000px) and (min-width: 641px) {
    :global(.hud:not(.touch)) .boussole { width: 34vw; }
  }
  @media (max-height: 520px) { .aide.doigt { font-size: 0.86em; } }
  @media (prefers-reduced-motion: reduce) { .blesse { animation: none; } }
</style>
