<script lang="ts">
  import Ico from './Ico.svelte';
  import { DIFFICULTY_NAMES, ENEMIES, ENEMY_INDEX, LEVELS, MAPS, type Difficulty } from '@dfend/shared';
  import { app } from '../app';
  import { audio } from '../audio/Audio';
  import { progress, setDifficulty, ui } from '../state.svelte';
  import { availableStars } from '../meta';
  import { TRAIT_ICON, enemyTraits } from './enemyTraits';
  import HeroBadge from './HeroBadge.svelte';
  import { ICON } from './icons';
  import { imageUrl } from './images';

  // positions des niveaux sur la maquette, en % de l'image (affichées par art/carte.py)
  const POS = [[12.7, 68.7], [24.4, 56.8], [16.1, 39.2], [37.0, 44.4], [47.8, 62.8], [63.6, 49.5], [75.0, 36.1], [87.7, 31.9]];
  const BIOME = ['Vallée d’Aubeclair', 'Vallée d’Aubeclair', 'Vallée d’Aubeclair', 'Marais de Brumenoire', 'Marais de Brumenoire', 'Terres de Cendre', 'Terres de Cendre', 'Citadelle de Kessin'];
  const DIFF_HINT = ['20 vies, ennemis affaiblis : pour découvrir l’histoire.', '20 vies : la difficulté prévue, exigeante.', 'Une seule vie. Aucune erreur permise.'];
  let sel = $state(Math.min(progress.unlocked, LEVELS.length - 1));
  const nightmareFor = (i: number) => (progress.stars[i]?.[1] ?? 0) >= 3 || (progress.stars[i]?.[2] ?? 0) > 0;
  // Cauchemar mémorisé mais pas encore débloqué sur ce niveau : on retombe sur Vétéran
  const diff = $derived<Difficulty>(ui.difficulty === 2 && !nightmareFor(sel) ? 1 : ui.difficulty);
  const stars = (i: number) => Math.max(0, ...(progress.stars[i] ?? [0]));
  const nightmareOk = $derived(nightmareFor(sel));
  const totalStars = $derived(LEVELS.reduce((s, _, i) => s + stars(i), 0));
  const level = $derived(LEVELS[sel]);
  const paths = $derived(MAPS[level.mapId].paths.length);
  const foes = $derived(level.roster.map((r) => ENEMIES[ENEMY_INDEX[r.type]]));
  const boss = $derived(level.boss ? ENEMIES[ENEMY_INDEX[level.boss.type]] : null);
  const best = $derived(progress.stars[sel] ?? []);
  /** ennemis du niveau, le boss en dernier */
  const roster = $derived(boss ? [...foes.filter((f) => f.id !== boss.id), boss] : foes);
  /** traits affichés en pastille, expliqués une fois sous la liste */
  const legend = $derived([...new Set(roster.map((f) => enemyTraits(f)[0]).filter((t): t is string => !!t && !!TRAIT_ICON[t]))]);
  const ROUTE = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="1 4.5" aria-hidden="true"><path d="M4 20c4-1 4-7 8-8s4-7 8-8"/></svg>';
  const LOCK = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2" fill="currentColor"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';

  function play() {
    audio.play('click');
    app.startSolo('story', level.mapId, diff, ui.hero, sel);
  }
  function coop() {
    audio.play('click');
    ui.screen = 'multi';
    app.connect();
  }

  // ---- la carte glisse pour amener le chapitre choisi au centre de la partie visible ----
  let vue: HTMLElement | undefined = $state();
  let cote: HTMLElement | undefined = $state();
  let pose = false;
  function centrer(i: number, doux = true) {
    if (!vue) return;
    const im = vue.firstElementChild as HTMLElement, r = vue.getBoundingClientRect(), p = cote!.getBoundingClientRect();
    // panneau à droite (ordinateur, paysage) ou dessous (portrait)
    const w = p.top > r.top + 40 ? r.width : p.left - r.left, L = im.offsetWidth, H = im.offsetHeight;
    vue.scrollTo({ left: (POS[i][0] / 100) * L - w / 2, top: (POS[i][1] / 100) * H - r.height / 2, behavior: doux ? 'smooth' : 'auto' });
  }
  $effect(() => {
    const i = sel;
    centrer(i, pose);
    pose = true;
  });
  // glisser la carte à la souris (au tactile, le défilement natif suffit)
  let prise: { x: number; y: number; l: number; t: number } | null = null;
  const saisir = (e: PointerEvent) => { if (e.pointerType === 'mouse' && vue) prise = { x: e.clientX, y: e.clientY, l: vue.scrollLeft, t: vue.scrollTop }; };
  const glisser = (e: PointerEvent) => { if (prise && vue) { vue.scrollLeft = prise.l - (e.clientX - prise.x); vue.scrollTop = prise.t - (e.clientY - prise.y); } };
  const REGIONS: [string, number, number, string][] = [['Vallée d’Aubeclair', 21, 84, '#3f8f3c'], ['Marais de Brumenoire', 45, 83, '#4a6f52'], ['Terres de Cendre', 74, 78, '#6b3d4c']];
</script>

<svelte:window onresize={() => centrer(sel, false)} onpointermove={glisser} onpointerup={() => (prise = null)} />

<div class="wrap ui">
  <div class="vue" bind:this={vue} onpointerdown={saisir} role="presentation">
    <div class="carte">
      <img src={imageUrl('royaume')} alt="" draggable="false" />
      {#each REGIONS as [n, x, y, c]}<span class="region" style="left:{x}%;top:{y}%;--c:{c}">{n}</span>{/each}
      {#each LEVELS as l, i}
        {@const locked = i > progress.unlocked}
        {@const done = stars(i) > 0}
        <button class="node" class:locked class:done class:on={sel === i} class:ici={i === progress.unlocked} disabled={locked}
          style="left:{POS[i][0]}%;top:{POS[i][1]}%" aria-label="Chapitre {i + 1} : {l.name}{locked ? ' (verrouillé)' : ''}"
          onclick={() => { sel = i; audio.play('click'); }}>
          <span class="hx">{#if locked}<Ico k="lock" fb={ICON.lock} />{:else}{i + 1}{/if}</span>
          {#if l.boss && !locked}<span class="bossmark" title="Boss"><Ico k="skull" fb="" /></span>{/if}
          {#if done}<span class="stars">{#each [0, 1, 2] as k}<Ico k={k < stars(i) ? 'star' : 'starEmpty'} fb={k < stars(i) ? ICON.star : ICON.starEmpty} />{/each}</span>{/if}
          {#if sel === i && ui.portraits[ui.hero]}<span class="pion"><img src={ui.portraits[ui.hero]} alt="" /></span>{/if}
        </button>
      {/each}
    </div>
  </div>

  <div class="barre">
    <button class="rond" aria-label="Retour à l’accueil" title="Retour à l’accueil" onclick={() => (ui.screen = 'title')}>{@html ICON.back}</button>
    <span class="bourse" title="Étoiles gagnées dans l’histoire"><Ico k="star" fb={ICON.star} />{totalStars}<small>/ {LEVELS.length * 3}</small></span>
    <button class="at verre" onclick={() => (ui.overlay = 'atelier')}><Ico k="atelier" fb={ICON.tree} />Atelier{#if availableStars() > 0}<em>{availableStars()}</em>{/if}</button>
  </div>

  <aside class="cote panel fen" bind:this={cote}>
    <div class="tete">
      <div class="tt"><span>Chapitre {sel + 1}, {BIOME[sel]}</span><h2>{level.name}</h2></div>
    </div>
    <div class="corps">
      <p class="facts">
        <span><Ico k="horn" fb={ICON.horn} />{level.waves} vagues</span>
        <span><Ico k="flag" fb={ROUTE} />{paths} chemin{paths > 1 ? 's' : ''}</span>
        {#if best.some((b) => b > 0)}<span><Ico k="star" fb={ICON.star} />{Math.max(...best.map((b) => b ?? 0))} / 3</span>{/if}
      </p>
      <section>
        <ul class="foes">
          {#each roster as f}
            {@const tr = enemyTraits(f)}
            <li class:boss={f.boss} title="{f.name}{tr.length ? ' : ' + tr.join(', ') : ''}">
              <span class="fp">
                {#if ui.portraits['e_' + f.id]}<img src={ui.portraits['e_' + f.id]} alt="" />{/if}
                {#if tr[0] && TRAIT_ICON[tr[0]]}<span class="tb" title={tr[0]}>{@html TRAIT_ICON[tr[0]]}</span>{/if}
              </span>
              <span class="fn">{f.boss ? f.name.split(',')[0] : f.name}</span>
            </li>
          {/each}
        </ul>
        {#if legend.length}<p class="legend">{#each legend as t}<span><i>{@html TRAIT_ICON[t]}</i>{t}</span>{/each}</p>{/if}
      </section>
      <section>
        <div class="seg diff" role="radiogroup" aria-label="Difficulté">
          {#each DIFFICULTY_NAMES as d, i}
            <button role="radio" aria-checked={diff === i} class:on={diff === i} disabled={i === 2 && !nightmareOk} onclick={() => setDifficulty(i as Difficulty)}
              title={i === 2 && !nightmareOk ? 'Obtenez 3 étoiles en Vétéran sur ce niveau' : DIFF_HINT[i]}>
              {#if i === 2 && !nightmareOk}{@html LOCK}{/if}<span>{d}</span>
            </button>
          {/each}
        </div>
        <p class="hint">{DIFF_HINT[diff]}</p>
      </section>
      <HeroBadge />
    </div>
    <div class="pied">
      <button class="btn gold big" onclick={play}>Jouer</button>
      <button class="btn" onclick={coop} title="Jouer ce chapitre à plusieurs"><Ico k="coop" fb={ICON.users} />À plusieurs</button>
      {#if sel === 0 && progress.seenPrologue}
        <button class="btn" onclick={() => { ui.replayPrologue = true; play(); }}>Revoir le prologue</button>
      {/if}
    </div>
  </aside>
</div>

<style>
  .wrap { position: fixed; inset: 0; background: #efddb2 url('/ui/papier.webp'); --cote: 372px; }
  /* la carte couvre l'écran ; le panneau flotte dessus et la carte se recentre dans ce qui reste visible */
  .vue { position: absolute; inset: 0; overflow: auto; scrollbar-width: none; container-type: size; cursor: grab; overscroll-behavior: contain; }
  .vue::-webkit-scrollbar { display: none; }
  .vue:active { cursor: grabbing; }
  .carte { position: relative; box-sizing: content-box; width: max(100cqw, 160cqh); aspect-ratio: 1.6; padding-right: 0; }
  .carte > img { position: absolute; inset: 0; width: 100%; height: 100%; display: block; user-select: none; }
  .carte::after { content: ''; position: absolute; left: 100%; top: 0; width: var(--cote); height: 100%; }
  .region { position: absolute; transform: translate(-50%, -50%); padding: 4px 20px 6px; font-family: var(--font-display); font-size: clamp(14px, 1.35vw, 20px); color: var(--ink); border: 0 solid transparent; border-image: url('/ui/etiquette-kraft.webp') 60 fill / 17px 22px / 7px 8px stretch; pointer-events: none; white-space: nowrap; }

  .node { position: absolute; transform: translate(-50%, -50%); width: 56px; height: 56px; padding: 0; border: 0; background: none; cursor: pointer; transition: transform 0.14s; }
  .node:hover:not(:disabled) { transform: translate(-50%, -50%) scale(1.1); }
  .node.on { z-index: 3; }
  .hx { display: grid; place-items: center; width: 100%; height: 100%; border-radius: 50%; font-family: var(--font-display); font-size: 27px; line-height: 1; color: #fff; text-shadow: 0 2px 3px rgba(70, 8, 4, 0.85); background: url('/ui/sceau-rouge.webp') center / 122% no-repeat; }
  .done .hx { background-image: url('/ui/sceau-ocre.webp'); text-shadow: 0 2px 3px rgba(74, 36, 6, 0.9); }
  .locked { width: 46px; height: 46px; cursor: default; }
  .locked .hx { background-image: url('/ui/sceau-gris.webp'); }
  .locked .hx :global(.icon) { width: 32px; height: 32px; margin: 0; }
  .ici .hx { animation: ici 1.7s ease-in-out infinite; }
  @keyframes ici { 50% { box-shadow: 0 0 0 11px rgba(255, 226, 130, 0.45); } }
  .bossmark { position: absolute; right: -15px; top: -9px; width: 32px; height: 32px; }
  .bossmark :global(.icon) { width: 100%; height: 100%; margin: 0; filter: drop-shadow(0 2px 3px rgba(48, 26, 8, 0.6)); }
  .stars { position: absolute; left: 50%; bottom: -19px; transform: translateX(-50%); display: flex; }
  .stars :global(.icon) { width: 25px; height: 25px; margin: 0 -2px; filter: drop-shadow(0 2px 2px rgba(48, 26, 8, 0.6)); }
  .stars :global(.icon:nth-child(2)) { transform: translateY(4px); }
  /* votre personnage marque le chapitre choisi */
  .pion { position: absolute; left: 50%; bottom: calc(100% + 10px); width: 62px; height: 62px; margin-left: -31px; border-radius: 50% 50% 50% 6px; rotate: -45deg; background: linear-gradient(45deg, #d98a1a, #ffe58a); box-shadow: 0 5px 12px rgba(48, 26, 8, 0.6); animation: pion 1.8s ease-in-out infinite; }
  .pion img { position: absolute; inset: 5px; width: 52px; height: 52px; rotate: 45deg; border-radius: 50%; background: var(--page); }
  @keyframes pion { 50% { translate: 0 -7px; } }

  .barre { position: absolute; top: calc(14px + var(--sat)); left: calc(14px + var(--sal)); display: flex; align-items: center; gap: 12px; }
  .barre .bourse { height: 44px; }
  .at { display: flex; align-items: center; gap: 5px; height: 44px; padding: 0 16px 0 5px; cursor: pointer; font-weight: 900; }
  .at:hover { filter: brightness(1.06); }
  .at :global(.icon) { width: 40px; height: 40px; margin: 0; }
  .at em { min-width: 23px; height: 23px; margin-left: 3px; padding: 0 6px; display: grid; place-items: center; border-radius: 99px; background: var(--toon-red); box-shadow: 0 0 0 1.5px #ffe9b0; font-style: normal; font-size: 12.5px; line-height: 1; }

  .cote { position: absolute; top: calc(18px + var(--sat)); right: calc(18px + var(--sar)); bottom: calc(18px + var(--sab)); width: calc(var(--cote) - 24px); max-height: none; animation: arrive 0.3s cubic-bezier(0.2, 1.1, 0.4, 1); }
  @keyframes arrive { from { transform: translateX(50px); opacity: 0; } }
  .cote .tete { padding: 0 4px 16px; }
  .tt span { display: block; margin-bottom: 4px; color: var(--muted); font-weight: 800; font-size: 0.92em; }
  .tete .tt h2 { font-size: 1.85em; line-height: 1.05; }
  .cote .corps { gap: 16px; padding: 14px 4px; }
  .facts { margin: 0; display: flex; flex-wrap: wrap; gap: 4px 16px; font-weight: 900; }
  .facts span { display: inline-flex; align-items: center; gap: 4px; }
  .facts :global(.icon) { width: 32px; height: 32px; margin: 0; }
  .foes { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(68px, 1fr)); gap: 11px 4px; }
  .foes li { display: flex; flex-direction: column; align-items: center; gap: 5px; text-align: center; min-width: 0; }
  .fp { position: relative; width: 54px; height: 54px; border-radius: 50%; background: var(--page); box-shadow: 0 0 0 2px #7a4c22, 0 0 0 3.5px #d9b273, 0 3px 5px rgba(48, 26, 8, 0.35); }
  .fp img { width: 100%; height: 100%; border-radius: 50%; display: block; }
  .boss .fp { background: radial-gradient(circle at 50% 28%, #f2c9a0, #b8402c 72%, #7c2018); box-shadow: 0 0 0 2.5px #ff7a5a, 0 3px 7px rgba(120, 10, 40, 0.5); }
  .tb { position: absolute; right: -5px; bottom: -4px; width: 21px; height: 21px; display: grid; place-items: center; border-radius: 50%; background: var(--panel-hi); box-shadow: 0 0 0 1.5px var(--line); }
  .tb :global(.icon) { width: 13px; height: 13px; margin: 0; }
  .fn { font-size: 0.8em; font-weight: 800; line-height: 1.12; }
  .boss .fn { color: var(--bad); }
  .legend { margin: 11px 0 0; display: flex; flex-wrap: wrap; gap: 3px 13px; color: var(--muted); font-size: 0.86em; font-weight: 700; }
  .legend span { display: inline-flex; align-items: center; gap: 4px; }
  .legend :global(.icon) { width: 14px; height: 14px; margin: 0; }
  .diff :global(.icon) { width: 13px; height: 13px; margin-right: 4px; }
  .hint { margin: 7px 4px 0; color: var(--muted); font-size: 0.88em; font-weight: 700; }
  .cote .pied .btn.big { flex: 1 1 100%; }
  .cote .pied .btn:not(.big) { flex: 1; white-space: nowrap; }

  /* portrait : la carte en haut (elle se fait glisser), le chapitre dessous */
  @media (max-width: 760px) and (orientation: portrait) {
    .wrap { --cote: 0px; }
    .vue { bottom: auto; height: 42%; }
    .cote { top: calc(42% - 14px); left: 6px; right: 6px; bottom: calc(6px + var(--sab)); width: auto; animation: none; }
    .cote .corps { padding: 12px 2px; gap: 13px; }
    .cote .tete { padding: 0 2px 13px; }
    .tete .tt h2 { font-size: 1.5em; }
    .cote .pied { padding: 11px 0 0; flex-wrap: nowrap; }
    .cote .pied .btn.big { flex: 1.6; }
    .cote .pied .btn:nth-child(3) { display: none; }
    .barre { gap: 9px; top: calc(10px + var(--sat)); left: 10px; }
    .node { scale: 0.84; }
  }
  @media (max-height: 520px) and (orientation: landscape) {
    .wrap { --cote: 336px; }
    .cote { top: 9px; bottom: 9px; right: calc(9px + var(--sar)); }
    .cote .tete { min-height: 0; padding: 0 2px 12px; }
    .tete .tt h2 { font-size: 1.3em; }
    .tt span { font-size: 0.8em; margin: 0; }
    .cote .corps { padding: 9px 2px; gap: 10px; }
    .cote .pied { padding: 9px 0 0; flex-wrap: nowrap; }
    .cote .pied .btn.big { flex: 1.5; font-size: 1.25em; padding: 7px 14px 9px; }
    .cote .pied .btn:nth-child(3) { display: none; }
    .node { scale: 0.8; }
  }
</style>
