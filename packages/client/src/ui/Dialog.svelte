<script lang="ts">
  import { app } from '../app';
  import { keyLabel, keys } from '../settings';
  import { heroName, ui } from '../state.svelte';
  import { SPEAKERS } from '../story/dialogs';

  const d = $derived(ui.dialog!);
  const line = $derived(d.lines[d.i]);
  // le héros de l'histoire, c'est vous : votre pseudo, votre personnage
  const me = $derived(line.who === 'samuel');
  const sp = $derived(me ? { name: heroName() } : SPEAKERS[line.who]);
  const portrait = $derived(ui.portraits[me ? ui.hero : line.who]);
  const text = $derived(line.text.replace(/\bSamuel\b/g, heroName()));
</script>

<div class="dlg ui" role="button" tabindex="0" onclick={() => app.game?.nextDialog()} onkeydown={() => {}}>
  <div class="box" class:right={line.who === 'kessin' || line.who === 'grolbak' || line.who === 'vasiere'}>
    <!-- le personnage sort du cadre, sa plaque de nom à ses pieds -->
    {#key line.who}
      <div class="por">{#if portrait}<img src={portrait} alt="" />{:else}<span>{sp.name[0]}</span>{/if}</div>
    {/key}
    <div class="txt panel paper">
      <b class="nom">{sp.name}</b>
      {#key d.i}<p>{text}</p>{/key}
      <div class="foot">
        <span class="pts" aria-label="{d.i + 1} sur {d.lines.length}">{#each d.lines as _, k}<i class:on={k <= d.i}></i>{/each}</span>
        <button class="btn small ghost" onclick={(e) => { e.stopPropagation(); app.game?.dialogDone(); }}>Passer{#if !ui.touch}<span class="kbd">{keyLabel(keys.menu)}</span>{/if}</button>
        <span class="suite">Suite{#if !ui.touch}<span class="kbd">{keyLabel(keys.wave)}</span>{/if}</span>
      </div>
    </div>
  </div>
</div>

<style>
  .dlg { position: fixed; inset: 0; display: flex; align-items: flex-end; justify-content: center; padding: 0 18px calc(34px + var(--sab)); background: linear-gradient(180deg, rgba(48, 26, 8, 0) 45%, rgba(48, 26, 8, 0.72)); cursor: pointer; z-index: 30; }
  .box { position: relative; display: flex; align-items: flex-end; width: min(860px, 100%); }
  .box.right { flex-direction: row-reverse; }
  .por { position: relative; z-index: 2; flex: none; width: 212px; height: 212px; margin: 0 -34px -6px 0; display: grid; place-items: center; font-family: var(--font-display); font-size: 80px; color: #fff; animation: entre 0.35s cubic-bezier(0.2, 1.4, 0.4, 1); }
  .por::before { content: ''; position: absolute; inset: 12px; border-radius: 50%; background: radial-gradient(circle at 50% 30%, #fff3d2, #ecc987 58%, #b9843f); box-shadow: 0 0 0 5px #7a4c22, 0 0 0 7.5px #d9b273, 0 12px 22px rgba(48, 26, 8, 0.55); }
  .por img { position: relative; width: 100%; height: 100%; object-fit: cover; -webkit-mask: radial-gradient(circle at 50% 40%, #000 61%, transparent 62%); mask: radial-gradient(circle at 50% 40%, #000 61%, transparent 62%); }
  .right .por { margin: 0 0 -6px -34px; }
  @keyframes entre { from { transform: translateX(-40px) scale(0.85); opacity: 0; } }
  .right .por { animation-name: entred; }
  @keyframes entred { from { transform: translateX(40px) scale(0.85); opacity: 0; } }
  .txt { flex: 1; min-width: 0; position: relative; padding: 14px 10px 0 40px; cursor: pointer; }
  .right .txt { padding: 14px 40px 0 10px; }
  .txt .nom { position: absolute; top: -38px; left: 40px; padding: 5px 26px 7px; font-family: var(--font-display); font-weight: 400; font-size: 1.35em; line-height: 1; color: #fff; text-shadow: 0 1px 3px rgba(48, 26, 8, 0.8); background: linear-gradient(180deg, #a8693a, #7a4522); clip-path: polygon(0 0, 100% 0, calc(100% - 11px) 50%, 100% 100%, 0 100%, 11px 50%); }
  .right .txt .nom { left: auto; right: 40px; background: linear-gradient(180deg, #d24a38, #9c261f); }
  p { margin: 0 0 8px; min-height: 2.7em; font-family: var(--font-story); font-size: 1.42em; line-height: 1.36; max-width: 62ch; text-wrap: pretty; animation: fade 0.3s ease; }
  .foot { display: flex; align-items: center; gap: 10px; }
  .pts { flex: 1; display: flex; flex-wrap: wrap; gap: 5px; }
  .pts i { width: 8px; height: 8px; border-radius: 50%; background: rgba(120, 78, 30, 0.28); }
  .pts i.on { background: var(--gold-lo); }
  .foot .kbd { margin-left: 6px; }
  .foot .btn { flex: none; color: var(--muted); }
  .suite { font-weight: 900; color: var(--gold); animation: suite 1.3s ease-in-out infinite; }
  @keyframes suite { 50% { transform: translateX(4px); } }
  @media (max-width: 640px) {
    .dlg { padding: 0 12px calc(16px + var(--sab)); }
    .box, .box.right { flex-direction: column; align-items: flex-start; }
    .box.right { align-items: flex-end; }
    .por, .right .por { width: 138px; height: 138px; margin: 0 6px -26px; font-size: 54px; }
    .txt, .right .txt { width: 100%; padding: 16px 4px 0; }
    .txt .nom { left: 146px; } .right .txt .nom { left: auto; right: 146px; }
    p { font-size: 1.24em; }
  }
  @media (max-height: 520px) and (orientation: landscape) {
    .dlg { padding-bottom: calc(14px + var(--sab)); }
    .por { width: 140px; height: 140px; font-size: 54px; }
    p { font-size: 1.18em; min-height: 0; }
  }
</style>
