<script lang="ts">
  import Ico from './Ico.svelte';
  import { typo } from './texte';
  import { CLASSES, DmgType, ROUTE_TOTAL, SKILL_UNLOCK, STAT_LABEL, wakeText, type ClassSkill } from '@dfend/shared';
  import { FEUILLAGE, passiveIcon, skillIcon } from './classIcons';

  /** Fiche d'une classe de héros : en-tête, statistiques, la compétence de classe, puis les trois voies (technique, passifs, ultime) et les éveils. */
  let { cls }: { cls: number } = $props();
  const c = $derived(CLASSES[cls] ?? CLASSES[0]);
  type Ab = { icon: { k: string; fb: string }; name: string; kind: string; meta: string; desc: string; ult: boolean; wake: [string, string][] };
  const sk = (s: ClassSkill, slot: number, kind: string): Ab => ({
    icon: skillIcon(s), name: s.name, kind, meta: `niveau ${SKILL_UNLOCK[slot]}, recharge ${s.cd} s`, desc: s.desc, ult: slot === 2,
    wake: (s.wake ?? []).map((w) => [w.name, wakeText(w)]),
  });
  const routes = $derived(c.routes.map((r) => {
    const ab: Ab[] = [
      sk(r.tech, 1, 'Technique'),
      ...r.passives.map((n): Ab => ({ icon: passiveIcon(n), name: n.name, kind: 'Passif', meta: '', desc: n.desc, ult: false, wake: [] })),
      sk(r.ult, 2, 'Ultime'),
    ];
    return { name: r.name, desc: r.desc, ab, stats: r.gift.map(([k, per]) => STAT_LABEL[k](per * ROUTE_TOTAL)).join(', ') };
  }));
</script>

{#snippet item(a: Ab)}
  <li class:ult={a.ult}>
    <span class="ic"><Ico k={a.icon.k} fb={a.icon.fb} /></span>
    <div class="tx">
      <b class="nm">{a.name}</b>
      <div class="meta"><span class="kind">{a.kind}</span>{a.meta}</div>
      <p>{typo(a.desc)}</p>
      {#each a.wake as [n, t]}<p class="ev"><b>{n}.</b> {typo(t)}</p>{/each}
    </div>
  </li>
{/snippet}

<div class="sheet" style="--cc:color-mix(in srgb, {FEUILLAGE[cls]} 72%, #3a1c06)">
  <div class="main">
    <div class="hd"><b>{c.name}</b><span>{c.role}</span></div>
    <p class="desc">{c.desc}</p>
    <div class="st">
      <span>PV {c.hp}</span><span>Dégâts {c.dmg[0]}–{c.dmg[1]}</span><span>{c.range ? `Portée ${String(c.range).replace('.', ',')}` : 'Mêlée'}</span>
      <span>{c.dmgType === DmgType.Magic ? 'Magique' : 'Physique'}</span><span>Armure {Math.round(c.armor * 100)} %</span>
    </div>
    <ul class="ab">
      {@render item(sk(c.a, 0, 'Maîtrise'))}
    </ul>
    {#each routes as r}
      <div class="route">
        <div class="rh"><b>Voie : {r.name}</b><span>{r.desc}</span></div>
        <p class="paths">Don de la voie accomplie : {r.stats}</p>
        <ul class="ab">{#each r.ab as a}{@render item(a)}{/each}</ul>
      </div>
    {/each}
  </div>
</div>

<style>
  .sheet { display: flex; gap: 16px; align-items: flex-start; text-align: left; }
  .main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .hd { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
  .st { display: flex; flex-wrap: wrap; gap: 4px; }
  .st span { font-size: 11.5px; font-weight: 900; padding: 0 8px; border: 1.5px solid var(--line); border-radius: 99px; background: var(--panel-hi); }
  .hd b { font-family: var(--font-display); font-weight: 400; font-size: 1.5em; line-height: 1; color: var(--cc); text-shadow: 0 1px 2px rgba(48, 26, 8, 0.45); }
  .hd span { font-size: 0.9em; font-weight: 800; color: var(--muted); }
  .paths { margin: 0; font-size: 0.8em; font-weight: 700; color: var(--muted); }
  .route { display: flex; flex-direction: column; gap: 6px; padding-top: 8px; border-top: 2px dashed color-mix(in srgb, var(--ink) 25%, transparent); }
  .rh { display: flex; align-items: baseline; flex-wrap: wrap; gap: 2px 10px; }
  .rh b { font-weight: 900; color: var(--cc); }
  .rh span { font-size: 0.86em; font-weight: 700; color: var(--muted); }
  .desc { margin: 0; font-size: 0.92em; color: var(--muted); font-weight: 700; line-height: 1.35; }
  .ab { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 330px), 1fr)); gap: 8px; }
  li { display: grid; grid-template-columns: 44px minmax(0, 1fr); gap: 10px; align-items: start; padding: 8px 10px 8px 8px; background: var(--panel-hi); border: 1.5px solid var(--line); border-radius: var(--r-sm); }
  li.ult { background: #fff4d0; border-color: var(--gold-lo); }
  .ic { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 50%; background: var(--page); overflow: hidden; }
  .ic :global(.icon) { width: 44px; height: 44px; margin: 0; vertical-align: 0; }
  .ic :global(svg.icon) { width: 26px; height: 26px; color: #fff; }
  .tx { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
  .nm { font-weight: 900; font-size: 0.98em; line-height: 1.15; }
  .kind { flex: none; margin-right: 6px; font-size: 10px; color: var(--ink); font-weight: 900; padding: 0 7px; border-radius: 99px; border: 1.5px solid var(--line); background: var(--panel); }
  .ult .kind { background: var(--gold-fill); }
  .meta { display: flex; flex-wrap: wrap; align-items: center; row-gap: 2px; margin-top: 2px; font-size: 11.5px; font-weight: 800; color: var(--faint); }
  .tx p { margin: 2px 0 0; font-size: 0.86em; font-weight: 700; line-height: 1.3; color: var(--text); }
  .tx p.ev { color: var(--muted); font-size: 0.8em; }
  .tx p.ev b { color: var(--gold); }
  @media (max-width: 560px) {
    .sheet { gap: 10px; }
  }
</style>
