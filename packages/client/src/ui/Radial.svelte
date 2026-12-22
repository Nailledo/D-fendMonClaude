<script lang="ts">
  import Ico from './Ico.svelte';
  import { FAMILIES, PRIO_NAMES, PROP_INFO, PropKind, SHOOTERS, TOWERS } from '@dfend/shared';
  import { app } from '../app';
  import { ui } from '../state.svelte';
  import { keyLabel, keys } from '../settings';
  import { FAMILY_COLOR, FAMILY_ICON, ICON } from './icons';
  import { ownCampAura, ownMineIncome, sellValue as sellOf } from './towerStats';
  import { UPGRADE_ICON } from './skillIcons';
  import { fit } from './fit';
  import { radialRadius } from './radialLayout';

  type Tip = { title: string; text: string; cost?: number };
  const sel = $derived(ui.sel!);
  const gold = $derived(ui.hud.gold);
  let tip = $state<Tip | null>(null);
  /** option armée au tactile : un premier appui la montre, un second la confirme */
  let armed = $state<string | null>(null);
  /** infobulle à gauche quand le menu est dans le tiers droit de l'écran */
  let flip = $state(false);
  const place = (e: PointerEvent) => (flip = (e.currentTarget as HTMLElement).getBoundingClientRect().left > window.innerWidth * 0.6);
  const g = () => app.game;
  const R = $derived(radialRadius(sel, ui.touch, ui.touch && ui.short));
  const at = (angleDeg: number, r = R) => {
    const a = (angleDeg * Math.PI) / 180;
    return `left:${Math.cos(a) * r}px;top:${Math.sin(a) * r}px`;
  };

  const fam = $derived(sel.fam !== undefined ? FAMILIES[sel.fam] : 'archer');
  const lvl = $derived(sel.level ?? 0);
  const sk = $derived(sel.sk ?? [0, 0]);
  /** avant la première vague, la revente rend tout */
  const prep = $derived(ui.hud.state === 0);
  const sellValue = $derived(sellOf(sel.fam ?? 0, lvl, sk as [number, number], prep));
  const famKeys = $derived([keys.buildArcher, keys.buildBarracks, keys.buildMage, keys.buildArtillery, keys.buildMine, keys.buildCamp]);
  const PRIO_SHORT = ['1er', 'Dernier', 'Fort', 'Proche'];
  const PRIO_DESC = [
    'vise l’ennemi le plus avancé sur le chemin.',
    'vise l’ennemi le moins avancé : utile en fin de chemin.',
    'vise l’ennemi qui a le plus de PV.',
    'vise l’ennemi le plus proche de la tour.',
  ];
  const statLine = (fi: string, l: number) => {
    const t = TOWERS[fi as keyof typeof TOWERS][l];
    if (t.income !== undefined) return `+${ownMineIncome(l)} or au début de chaque vague ; ne tire pas`;
    if (t.aura) { const a = ownCampAura(l); return `tours voisines (rayon ${+a.r.toFixed(1)}) : portée +${Math.round(a.range * 100)} %, cadence +${Math.round(a.rate * 100)} %${t.detect ? ' ; repère les camouflés' : ''}`; }
    if (t.soldiers) return `${t.soldiers.count} soldats de ${t.soldiers.hp} PV, ${t.soldiers.dmg[0]} à ${t.soldiers.dmg[1]} dégâts, armure ${Math.round(t.soldiers.armor * 100)} %.`;
    const dps = ((t.dmg[0] + t.dmg[1]) / 2 / t.cooldown) * (t.burst ?? 1);
    return `${t.dmg[0]} à ${t.dmg[1]} dégâts ${t.dmgType === 1 ? 'magiques' : 'physiques'}${t.splash ? ' de zone' : ''}, portée ${t.range}, ${dps.toFixed(0)} par seconde.${t.hitsAir ? ' Touche les volants.' : ' Au sol seulement.'}`;
  };

  // une autre sélection (autre emplacement, tour améliorée…) désarme
  $effect(() => {
    void sel.kind; void sel.slot; void sel.prop; void sel.level; void sel.sk?.[0]; void sel.sk?.[1];
    armed = null;
    ui.radialTip = null;
    if (app.game) { app.game.hoverFam = -1; app.game.hoverLevel = -1; }
    ui.hoverLevel = -1;
  });
  $effect(() => () => {
    ui.radialTip = null;
    if (app.game) { app.game.hoverFam = -1; app.game.hoverLevel = -1; }
    ui.hoverLevel = -1;
  });

  function preview(t: Tip, famHover = -1, levelHover = -1) {
    tip = t;
    if (app.game) { app.game.hoverFam = famHover; app.game.hoverLevel = levelHover; }
    ui.hoverLevel = levelHover;
  }
  /** Au tactile, le premier appui arme l'option (aperçu de portée et prix), le second exécute. */
  function act(key: string, t: Tip, run: () => void, famHover = -1, levelHover = -1) {
    if (ui.touch && armed !== key) {
      armed = key;
      preview(t, famHover, levelHover);
      ui.radialTip = t;
      navigator.vibrate?.(8);
      return;
    }
    armed = null;
    ui.radialTip = null;
    run();
  }
</script>

{#snippet piece()}<Ico k="coin" fb="" />{/snippet}

<div class="radial ui" class:touch={ui.touch} class:short={ui.touch && ui.short} role="menu" tabindex="-1" onpointerover={place} onpointerleave={() => { if (ui.touch) return; tip = null; ui.hoverLevel = -1; if (app.game) { app.game.hoverFam = -1; app.game.hoverLevel = -1; } }}>
  <div class="ring" style="left:{-R - 2}px;top:{-R - 2}px;width:{R * 2 + 4}px;height:{R * 2 + 4}px"></div>
  {#if sel.kind === 'build'}
    {#each FAMILIES as f, i}
      {@const t = TOWERS[f][0]}
      {@const tp = { title: t.name, text: t.desc + ' ' + statLine(f, 0), cost: t.cost }}
      <button class="opt" class:poor={gold < t.cost} class:armed={armed === 'b' + i} style={at(-90 + i * (360 / FAMILIES.length))}
        onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp, i)}
        onclick={() => act('b' + i, tp, () => g()?.build(i), i)}>
        <span class="face tour" style="--fc:{FAMILY_COLOR[i]}">{#if ui.portraits[`t_${i}_0`]}<img src={ui.portraits[`t_${i}_0`]} alt={t.name} />{:else}<Ico k={'fam_' + i} fb={FAMILY_ICON[i]} />{/if}</span>
        <span class="cost">{@render piece()}{t.cost}</span>
        <span class="kbd">{keyLabel(famKeys[i])}</span>
      </button>
    {/each}
  {:else if sel.kind === 'tower'}
    {#if lvl < 2}
      {@const next = TOWERS[fam][lvl + 1]}
      {@const tp = { title: next.name, text: next.desc + ' ' + statLine(fam, lvl + 1), cost: next.cost }}
      <button class="opt up" class:poor={gold < next.cost} class:armed={armed === 'up'} style={at(-90)}
        onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp, -1, lvl + 1)}
        onclick={() => act('up', tp, () => g()?.upgrade(), -1, lvl + 1)}>
        <span class="face tour" style="--fc:#6cc24a">{#if ui.portraits[`t_${sel.fam}_${lvl + 1}`]}<img src={ui.portraits[`t_${sel.fam}_${lvl + 1}`]} alt={next.name} />{/if}<i class="fl"><Ico k="up" fb={ICON.up} /></i></span><span class="cost">{@render piece()}{next.cost}</span><span class="kbd">{keyLabel(keys.upgrade)}</span>
      </button>
    {:else if lvl === 2}
      {#each [1, 2] as s}
        {@const spec = TOWERS[fam][2 + s]}
        {@const tp = { title: spec.name, text: spec.desc + ' ' + statLine(fam, 2 + s), cost: spec.cost }}
        <button class="opt spec" class:poor={gold < spec.cost} class:armed={armed === 's' + s} style={at(s === 1 ? -125 : -55)}
          onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp, -1, 2 + s)}
          onclick={() => act('s' + s, tp, () => g()?.upgrade(s as 1 | 2), -1, 2 + s)}>
          <span class="face tour" style="--fc:{FAMILY_COLOR[sel.fam ?? 0]}">{#if ui.portraits[`t_${sel.fam}_${2 + s}`]}<img src={ui.portraits[`t_${sel.fam}_${2 + s}`]} alt="" />{:else}<Ico k={'fam_' + (sel.fam ?? 0)} fb={FAMILY_ICON[sel.fam ?? 0]} />{/if}</span>
          <span class="cost">{@render piece()}{spec.cost}</span>
        </button>
      {/each}
    {:else}
      {#each TOWERS[fam][lvl].skills ?? [] as s, i}
        {@const rank = sk[i]}
        {@const cost = rank < 3 ? s.costs[rank] : 0}
        {@const tp = { title: `${s.name} (rang ${rank}/3)`, text: s.desc, cost: rank < 3 ? cost : undefined }}
        <button class="opt skill" class:poor={rank < 3 && gold < cost} class:max={rank >= 3} class:armed={armed === 'k' + i} style={at(i === 0 ? -125 : -55)}
          onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp)}
          onclick={() => rank < 3 && act('k' + i, tp, () => g()?.skill(i as 0 | 1))}>
          {#if UPGRADE_ICON[s.id]}<span class="sicon"><Ico k={'up_' + s.id} fb={UPGRADE_ICON[s.id]} /></span>{:else}<span class="sname">{s.name}</span>{/if}
          <span class="pips">{#each [0, 1, 2] as k}<i class:on={k < rank}></i>{/each}</span>
          {#if rank < 3}<span class="cost">{@render piece()}{cost}</span>{/if}
        </button>
      {/each}
    {/if}
    {#if sel.mine}
      {@const tp = { title: 'Vendre', text: prep ? `Rend ${sellValue} or : remboursement intégral tant que la première vague n’est pas lancée.` : `Rend ${sellValue} or (100 % pendant 3 s après un achat).` }}
      <button class="opt sell" class:armed={armed === 'sell'} style={at(90)} onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp)} onclick={() => act('sell', tp, () => g()?.sell())}>
        <span class="face neutral"><Ico k="sell" fb={ICON.sell} /></span><span class="cost">+{sellValue}</span><span class="kbd">{keyLabel(keys.sell)}</span>
      </button>
      {#if SHOOTERS.includes(sel.fam ?? -1)}
        {@const p = sel.prio ?? 0}
        {@const tp = { title: `Priorité : ${PRIO_NAMES[p]}`, text: `La tour ${PRIO_DESC[p]} Touchez pour passer à « ${PRIO_NAMES[(p + 1) % 4]} ».` }}
        <button class="opt prio" style={at(180)} onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp)} onclick={() => { const n = ((sel.prio ?? 0) + 1) % 4; g()?.setPrio(n); tip = { title: `Priorité : ${PRIO_NAMES[n]}`, text: `La tour ${PRIO_DESC[n]}` }; }}>
          <span class="face neutral"><Ico k="target" fb={ICON.target} /></span><span class="cost plabel">{PRIO_SHORT[p]}</span><span class="kbd">{keyLabel(keys.prio)}</span>
        </button>
      {/if}
      {#if fam === 'barracks'}
        <button class="opt" style={at(180)} onpointerenter={(e) => e.pointerType !== 'touch' && preview({ title: 'Point de ralliement', text: 'Choisissez où vos soldats se postent.' })} onclick={() => g()?.startRally()}>
          <span class="face neutral"><Ico k="flag" fb={ICON.flag} /></span><span class="kbd">{keyLabel(keys.rally)}</span>
        </button>
      {/if}
    {/if}
  {:else if sel.kind === 'prop' && sel.prop !== undefined && g()?.map.props[sel.prop]}
    {@const pi = sel.prop}
    {@const mp = g()!.map.props[pi]}
    {@const info = PROP_INFO[mp.kind]}
    {@const pp = ui.hud.prop}
    {@const ready = pp.cd <= 0 && pp.st === 0}
    {#if mp.kind === PropKind.Camp}
      {@const tp = { title: info.name, text: `${info.desc}${pp.cd > 0 ? ` Ils se reposent : encore ${pp.cd} s.` : ''}`, cost: info.cost }}
      <button class="opt" class:poor={!ready || gold < info.cost} class:armed={armed === 'hire'} style={at(-90)}
        onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp)}
        onclick={() => act('hire', tp, () => g()?.useProp(pi))}>
        <span class="face" style="--fc:{FAMILY_COLOR[5]}"><Ico k="prop_merc" fb={ICON.helmet} /></span>
        <span class="cost" class:plabel={pp.cd > 0}>{#if pp.cd > 0}{pp.cd} s{:else}{@render piece()}{info.cost}{/if}</span>
      </button>
      {@const rp = { title: 'Placement', text: 'Choisissez où se postent les mercenaires, dans la zone autour du camp. Ceux déjà engagés y vont aussi.' }}
      <button class="opt" style={at(90)} onpointerenter={(e) => e.pointerType !== 'touch' && preview(rp)} onclick={() => g()?.startCampRally()}>
        <span class="face neutral"><Ico k="flag" fb={ICON.flag} /></span><span class="kbd">{keyLabel(keys.rally)}</span>
      </button>
    {:else}
      {@const tp = { title: info.name, text: info.desc }}
      <button class="opt" class:poor={!ready} class:armed={armed === 'fire'} style={at(-90)}
        onpointerenter={(e) => e.pointerType !== 'touch' && preview(tp)}
        onclick={() => act('fire', tp, () => g()?.useProp(pi))}>
        <span class="face" style="--fc:#ff8a65"><Ico k="prop_poudre" fb={ICON.bomb} /></span>
        <span class="cost plabel">{info.act}</span>
      </button>
    {/if}
  {/if}
  {#if tip && !ui.touch}
    <div class="tip panel fiche" class:flip style="--tx:{R + 40}px" use:fit>
      <b>{tip.title}</b>{#if tip.cost !== undefined} <span class="tc" class:poor={gold < tip.cost}><Ico k="coin" fb={ICON.coin} />{tip.cost}</span>{/if}
      <div>{tip.text}</div>
    </div>
  {/if}
</div>

<style>
  .radial { position: absolute; left: 0; top: 0; width: 0; height: 0; animation: radialIn 0.2s cubic-bezier(0.2, 1.4, 0.4, 1); }
  @keyframes radialIn { from { transform: scale(0.5) rotate(-14deg); opacity: 0; } }
  /* anneau d'or enchanté autour de l'emplacement */
  .ring { position: absolute; border-radius: 50%; pointer-events: none; background: radial-gradient(farthest-side, transparent 62%, rgba(48, 26, 8, 0.34) 100%);
    box-shadow: 0 0 0 2.5px rgba(255, 224, 140, 0.9), 0 0 0 4px rgba(110, 54, 20, 0.45), 0 0 22px rgba(255, 206, 90, 0.5), inset 0 0 22px rgba(255, 206, 90, 0.3); }
  .opt { position: absolute; transform: translate(-50%, -50%); width: 68px; height: 68px; cursor: pointer; border: 0; padding: 0; background: none; display: grid; place-items: center; transition: transform 0.12s; touch-action: manipulation; }
  .opt:hover { transform: translate(-50%, -50%) scale(1.12); z-index: 2; }
  /* médaillon d'émail cerclé d'or */
  .face { position: relative; width: 68px; height: 68px; display: grid; place-items: center; border-radius: 50%; color: #fff; background: radial-gradient(circle at 50% 26%, #c59058, #7a4c26 65%, #4a2c15);
    box-shadow: inset 0 2px 5px rgba(255, 255, 255, 0.35), 0 0 0 2.5px #ffd976, 0 0 0 4.5px #8a4f1a, 0 7px 13px rgba(48, 26, 8, 0.5); }
  .face :global(svg.icon) { width: 32px; height: 32px; }
  .face :global(.ico3d) { width: 86%; height: 86%; max-width: none; margin: 0; }
  /* la tour elle-même, sur l'émail de sa famille */
  .face.tour { background: radial-gradient(circle at 50% 26%, color-mix(in srgb, var(--fc) 40%, #fff), var(--fc) 55%, color-mix(in srgb, var(--fc) 45%, #4a2c12)); }
  .face.tour img:not(:global(.icon)) { position: absolute; left: 50%; bottom: 4px; width: 112%; max-width: none; transform: translateX(-50%); filter: drop-shadow(0 3px 3px rgba(48, 26, 8, 0.45)); -webkit-mask: linear-gradient(#000 86%, transparent 100%); mask: linear-gradient(#000 86%, transparent 100%); }
  .fl { position: absolute; right: -7px; top: -5px; width: 32px; height: 32px; }
  .fl :global(.icon) { width: 100% !important; height: 100% !important; filter: drop-shadow(0 2px 2px rgba(48, 26, 8, 0.5)); }
  .face.neutral { background: radial-gradient(circle at 50% 26%, #fffaf0, #f0dcae 65%, #cfae72); color: var(--ink); }
  .opt:hover .face { filter: brightness(1.08); }
  .opt.poor .face { filter: saturate(0.4) brightness(0.86); }
  .opt.sell, .opt.sell .face, .opt.prio, .opt.prio .face { width: 56px; height: 56px; }
  .opt.spec, .opt.spec .face { width: 80px; height: 80px; }
  .opt.skill { width: 72px; height: 72px; color: #fff; font-size: 11px; font-weight: 900; line-height: 1.1; text-align: center; border-radius: 50%; background: radial-gradient(circle at 50% 26%, #c59058, #7a4c26 65%, #4a2c15);
    box-shadow: inset 0 2px 5px rgba(255, 255, 255, 0.35), 0 0 0 2.5px #ffd976, 0 0 0 4.5px #8a4f1a, 0 7px 13px rgba(48, 26, 8, 0.5); }
  .opt.skill.poor { filter: grayscale(0.7) brightness(0.8); }
  .opt.skill.max { background: radial-gradient(circle at 50% 26%, #fff3b8, #f5b62c 65%, #b4690f); cursor: default; }
  .sname { padding: 0 6px 8px; }
  .sicon :global(.ico3d) { width: 50px; height: 50px; margin: -8px 0 0; }
  .sicon :global(svg.icon) { width: 32px; height: 32px; margin-top: -6px; }
  .pips { position: absolute; bottom: 9px; display: flex; gap: 4px; }
  .pips i { width: 9px; height: 9px; border-radius: 50%; background: rgba(48, 26, 8, 0.75); box-shadow: 0 0 0 1px rgba(255, 224, 150, 0.7); }
  .pips i.on { background: #ffd24a; box-shadow: 0 0 0 1px #8a4f1a, 0 0 5px #ffd24a; }
  /* prix : la même pièce que la bourse du haut */
  .cost { position: absolute; z-index: 1; bottom: -13px; display: inline-flex; align-items: center; height: 24px; padding: 0 10px 1px; border-radius: 99px; background: var(--plaque); box-shadow: 0 0 0 1.5px #f0c15c, 0 3px 5px rgba(48, 26, 8, 0.45); color: #ffe9a8; font-family: var(--font-display); font-size: 16px; line-height: 1; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .cost :global(.icon) { width: 25px !important; height: 25px !important; margin: 0 2px 0 -11px; }
  .opt.sell .cost { color: #c5f7ac; }
  .opt.poor .cost { color: #ff9a90; box-shadow: 0 0 0 1.5px #b04a5a, 0 3px 5px rgba(48, 26, 8, 0.45); }
  .opt .cost.plabel { font-family: var(--font-ui); font-weight: 900; font-size: 12.5px; color: #fff; }
  .opt .kbd { position: absolute; top: -7px; right: -7px; z-index: 2; }
  .tip { position: absolute; left: var(--tx, 108px); top: -50px; width: min(268px, calc(100vw - 24px)); font-size: 0.9em; z-index: 5; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 10px; animation: pop 0.12s ease; }
  .tip.flip { left: auto; right: var(--tx, 108px); }
  .tip b { font-family: var(--font-display); font-weight: 400; font-size: 1.4em; line-height: 1.05; }
  .tip div { width: 100%; color: var(--muted); font-weight: 700; line-height: 1.4; }
  .tc { display: inline-flex; align-items: center; font-family: var(--font-display); font-size: 1.3em; color: var(--gold); font-variant-numeric: tabular-nums; }
  .tc :global(.icon) { width: 26px; height: 26px; margin: 0; }
  .tc.poor { color: var(--bad); }

  /* tactile : l'option armée gonfle et pulse en attendant la confirmation */
  .touch.short .opt:not(.skill), .touch.short .face { width: 58px; height: 58px; }
  .touch.short .face :global(svg.icon) { width: 26px; height: 26px; }
  .touch .opt .kbd { display: none; }
  .touch .opt:hover { transform: translate(-50%, -50%); }
  .opt.armed, .touch .opt.armed:hover { transform: translate(-50%, -50%) scale(1.18); z-index: 2; }
  .opt.armed .face, .opt.skill.armed { box-shadow: inset 0 2px 5px rgba(255, 255, 255, 0.35), 0 0 0 3.5px #fff6cf, 0 0 0 6px #f0a020, 0 0 22px 6px rgba(255, 206, 90, 0.8); }
  .opt.armed::after { content: ''; position: absolute; inset: -9px; border-radius: 50%; border: 3px solid #fff3c0; animation: armed 1s ease-out infinite; pointer-events: none; }
  @keyframes armed { from { opacity: 1; transform: scale(0.95); } to { opacity: 0; transform: scale(1.3); } }
</style>
