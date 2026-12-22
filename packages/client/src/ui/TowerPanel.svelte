<script lang="ts">
  import Ico from './Ico.svelte';
  import { FAMILIES, PRIO_NAMES, SHOOTERS, TOWERS } from '@dfend/shared';
  import { app } from '../app';
  import { keyLabel, keys } from '../settings';
  import { ui } from '../state.svelte';
  import { FAMILY_COLOR, FAMILY_NAME, ICON } from './icons';
  import { compareStats, towerStats, towerTags } from './towerStats';

  /**
   * Fiche de la tour choisie. Elle ne répète pas les boutons du menu autour de la tour :
   * elle dit ce que fait la tour, et ce que changerait l'amélioration survolée (ui.hoverLevel).
   */
  const sel = $derived(ui.sel!);
  const fi = $derived(sel.fam ?? 0);
  const fam = $derived(FAMILIES[fi]);
  const lvl = $derived(sel.level ?? 0);
  const cur = $derived(TOWERS[fam][lvl]);
  const vise = $derived(ui.hoverLevel > lvl && TOWERS[fam][ui.hoverLevel] ? ui.hoverLevel : -1);
  const mine = $derived(sel.mine !== false);
  const ownerName = $derived(ui.hud.players.find((p) => p.id === sel.owner)?.name ?? 'un allié');
  const image = $derived(ui.portraits[`t_${fi}_${vise >= 0 ? vise : lvl}`]);
  const g = () => app.game;
</script>

<div class="tp panel fiche ui sheet-{ui.touch ? ui.sheet : 'none'}" class:open={!ui.touch || ui.panelOpen} role="region" aria-label="Tour sélectionnée" style="--fc:{FAMILY_COLOR[fi]}">
  <div class="th">
    <span class="im">{#if image}<img src={image} alt="" />{/if}</span>
    <div class="ti">
      <b>{vise >= 0 ? TOWERS[fam][vise].name : cur.name}</b>
      <span class="ni" title={lvl > 2 ? 'Spécialisation' : `Niveau ${lvl + 1} sur 3`}>{#each [0, 1, 2] as k}<i class:on={k <= lvl} class:vise={vise >= 0 && k > lvl && k <= vise}></i>{/each}{#if lvl > 2}<i class="et on"></i>{:else if vise > 2}<i class="et vise"></i>{/if}
        <small>{mine ? FAMILY_NAME[fi] : `à ${ownerName}`}</small></span>
    </div>
    {#if ui.touch}
      <button class="rond plus" class:open={ui.panelOpen} aria-label={ui.panelOpen ? 'Réduire' : 'Détails'} aria-expanded={ui.panelOpen} onclick={() => (ui.panelOpen = !ui.panelOpen)}>{@html ICON.down}</button>
    {/if}
  </div>
  {#if !ui.touch || ui.panelOpen}
    <div class="stats">
      {#if vise >= 0}
        {#each compareStats(fam, lvl, vise) as r}<span class="k">{r.label}</span><span class="v">{#if r.from !== r.text}<s>{r.from}</s>{/if}<b class:better={r.better} class:worse={r.worse}>{r.text}</b></span>{/each}
      {:else}
        {#each towerStats(fam, lvl) as r}<span class="k">{r.label}</span><span class="v"><b>{r.text}</b></span>{/each}
      {/if}
    </div>
    <div class="tags">{#each towerTags(fam, vise >= 0 ? vise : lvl) as t}<span>{t}</span>{/each}</div>
    {#if SHOOTERS.includes(fi) && mine}
      <div class="prio">
        <span class="pl"><Ico k="target" fb={ICON.target} /> Vise en priorité <span class="kbd">{keyLabel(keys.prio)}</span></span>
        <div class="seg" role="radiogroup" aria-label="Priorité de ciblage">
          {#each ['1er', 'Dernier', 'Fort', 'Proche'] as n, p}
            <button role="radio" title={PRIO_NAMES[p]} aria-checked={(sel.prio ?? 0) === p} class:on={(sel.prio ?? 0) === p} onclick={() => g()?.setPrio(p)}>{n}</button>
          {/each}
        </div>
      </div>
    {/if}
    {#if !mine}<p class="note">Vous pouvez l’améliorer avec votre or ; seul {ownerName} peut la vendre.</p>{/if}
  {/if}
</div>

<style>
  .tp { position: absolute; right: 18px; bottom: 18px; width: min(280px, calc(100vw - 20px)); display: flex; flex-direction: column; gap: 9px; font-size: 0.93em; max-height: calc(100vh - 140px); overflow: visible; animation: pop 0.16s ease; }
  .th { display: flex; align-items: center; gap: 11px; }
  .im { position: relative; flex: none; width: 58px; height: 58px; border-radius: 50%; background: radial-gradient(circle at 50% 26%, color-mix(in srgb, var(--fc) 40%, #fff), var(--fc) 55%, color-mix(in srgb, var(--fc) 45%, #4a2c12)); box-shadow: 0 0 0 2.5px #e3ac48, 0 3px 6px rgba(48, 26, 8, 0.35); }
  .im img { position: absolute; left: 50%; bottom: 3px; width: 118%; transform: translateX(-50%); -webkit-mask: linear-gradient(#000 88%, transparent 100%); mask: linear-gradient(#000 88%, transparent 100%); }
  .ti { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 5px; }
  .ti b { font-family: var(--font-display); font-weight: 400; font-size: 1.45em; line-height: 1; }
  .ni { display: flex; align-items: center; gap: 4px; }
  .ni i { width: 13px; height: 13px; border-radius: 50%; background: rgba(120, 78, 30, 0.25); box-shadow: inset 0 1px 2px rgba(90, 50, 20, 0.4); }
  .ni i.on { background: radial-gradient(circle at 40% 30%, #fff0a8, #f0a020 70%); box-shadow: 0 0 0 1px #a86412; }
  .ni i.vise { background: #8fd866; box-shadow: 0 0 0 1px #2f8a3a; animation: vise 0.9s ease-in-out infinite; }
  .ni i.et { border-radius: 3px; transform: rotate(45deg) scale(0.9); margin-left: 3px; }
  @keyframes vise { 50% { opacity: 0.45; } }
  .ni small { margin-left: 5px; font-weight: 800; color: var(--muted); font-size: 0.92em; }
  .stats { display: grid; grid-template-columns: 1fr auto; gap: 3px 12px; align-items: baseline; font-variant-numeric: tabular-nums; }
  .k { color: var(--muted); font-weight: 700; }
  .v { text-align: right; font-weight: 700; white-space: nowrap; }
  .v b { font-weight: 900; }
  .v s { margin-right: 7px; color: var(--faint); font-size: 0.92em; }
  .better { color: var(--good); }
  .worse { color: var(--bad); }
  .tags { display: flex; gap: 5px; flex-wrap: wrap; }
  .tags span { padding: 1px 10px; border-radius: 99px; background: rgba(150, 100, 30, 0.16); font-weight: 800; font-size: 0.88em; }
  .prio { display: flex; flex-direction: column; gap: 5px; }
  .pl { display: flex; align-items: center; gap: 4px; font-weight: 800; color: var(--muted); font-size: 0.92em; }
  .pl :global(.icon) { width: 22px; height: 22px; margin: 0; }
  .prio .seg > button { padding: 6px 4px; font-size: 0.9em; min-height: 32px; }
  .note { margin: 0; font-size: 0.9em; font-weight: 700; color: var(--muted); }
  .plus { width: 38px; height: 38px; }
  .plus :global(.icon) { transition: transform 0.15s; transform: rotate(180deg); }
  .plus.open :global(.icon) { transform: none; }
  :global(.touch) .im { width: 48px; height: 48px; }
</style>
