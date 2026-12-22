<script lang="ts">
  import { ENEMIES, MUTATIONS, TRAITS, type previewWave } from '@dfend/shared';
  import { ui } from '../state.svelte';
  import { TRAIT_ICON, enemyTraits } from './enemyTraits';
  import { TRAIT_COLOR, TRAIT_ICONS } from './icons';

  /** Ce qui arrive à la prochaine vague : portraits, nombres et particularités (au survol du crâne ou du bandeau de vague). */
  let { p, total = 0, delai = 0, bonus = 0, multi = false }: { p: NonNullable<ReturnType<typeof previewWave>>; total?: number; delai?: number; bonus?: number; multi?: boolean } = $props();
</script>

<div class="av">
  <div class="wh"><b>Vague {p.wave}{total ? ` sur ${total}` : ''}</b><span>{delai > 0 ? `dans ${delai} s` : 'quand vous voulez'}</span></div>
  <ul>
    {#each p.entries as en}
      {@const d = ENEMIES[en.type]}
      {@const tr = enemyTraits(d)}
      <li class:boss={d.boss}>
        <span class="po">{#if ui.portraits['e_' + d.id]}<img src={ui.portraits['e_' + d.id]} alt="" />{/if}{#if tr[0] && TRAIT_ICON[tr[0]]}<i>{@html TRAIT_ICON[tr[0]]}</i>{/if}</span>
        <span class="n"><b>{d.name.split(',')[0]}</b>
          <small>{#each TRAITS as T, k}{#if en.traits & (1 << k)}<em style="--tc:{TRAIT_COLOR[k]}" title={T.desc}>{@html TRAIT_ICONS[k]}{T.short}</em>{/if}{/each}{tr.slice(0, 2).join(', ')}</small></span>
        <b class="x">×{en.count}</b>
      </li>
    {/each}
  </ul>
  {#if p.mutations.length}<div class="wm">{#each p.mutations as m}<span><b>{MUTATIONS[m].name}</b> {MUTATIONS[m].desc}</span>{/each}</div>{/if}
  <p class="wf">
    {#if bonus > 0}Lancer maintenant rapporte <b>{bonus} or</b>{multi ? ' à chacun' : ''} et recharge les sorts plus vite.{:else}Construisez d’abord : rien ne bouge tant que vous n’avez pas lancé la vague.{/if}
    {#if ui.touch}<strong>Touchez encore pour lancer</strong>{/if}
  </p>
</div>

<style>
  .av { display: flex; flex-direction: column; gap: 9px; font-size: 14px; text-align: left; }
  .wh { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
  .wh b { font-family: var(--font-display); font-weight: 400; font-size: 1.5em; line-height: 1; }
  .wh span { color: var(--muted); font-weight: 800; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  li { display: flex; align-items: center; gap: 9px; }
  .po { position: relative; flex: none; width: 42px; height: 42px; border-radius: 50%; background: var(--page); box-shadow: 0 0 0 2px #7a4c22, 0 0 0 3.5px #d9b273, 0 2px 4px rgba(48, 26, 8, 0.4); }
  .po img { width: 100%; height: 100%; border-radius: 50%; }
  .po i { position: absolute; right: -4px; bottom: -4px; width: 18px; height: 18px; display: grid; place-items: center; border-radius: 50%; background: var(--panel-hi); box-shadow: 0 0 0 1px var(--line); color: var(--ink); }
  .po i :global(.icon) { width: 12px; height: 12px; margin: 0; }
  li.boss .po { background: radial-gradient(circle at 50% 28%, #f2c9a0, #b8402c 72%, #7c2018); }
  .n { flex: 1; min-width: 0; line-height: 1.2; }
  .n b { font-weight: 900; }
  .n small { display: block; color: var(--muted); font-weight: 700; font-size: 0.88em; }
  .n em { display: inline-flex; align-items: center; gap: 3px; margin-right: 5px; padding: 0 7px 0 4px; border-radius: 99px; background: var(--tc); color: #fff; font-style: normal; font-weight: 900; }
  .n em :global(.icon) { width: 12px; height: 12px; margin: 0; }
  li.boss .n b { color: var(--bad); }
  .x { font-family: var(--font-display); font-weight: 400; font-size: 1.35em; font-variant-numeric: tabular-nums; }
  .wm { display: flex; flex-direction: column; gap: 3px; padding: 6px 10px; border-radius: 10px; background: rgba(106, 63, 191, 0.12); color: var(--magic); font-size: 0.92em; font-weight: 700; }
  .wm b { font-weight: 900; }
  .wf { margin: 0; padding-top: 8px; border-top: 1.5px solid rgba(150, 100, 30, 0.28); color: var(--muted); font-weight: 700; font-size: 0.93em; line-height: 1.35; }
  .wf b { color: var(--gold); font-weight: 900; }
  .wf strong { display: block; margin-top: 4px; color: var(--blue); }
</style>
