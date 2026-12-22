<script lang="ts">
  import Ico from './Ico.svelte';
  import { BOONS, ENEMIES, Item, HEROES, HERO_IDS, ITEMS, MUTATIONS, PLAYER_COLORS, SPELLS, earlyCallBonus, previewWave, ADAPT_SHARE, ADAPT_WEAK, TRAITS, SKILL_UNLOCK, classLook, kitSkills, kitWake, wakeText } from '@dfend/shared';
  import { app } from '../app';
  import { dom } from '../game/GameClient';
  import { PAD_BUTTONS, keyLabel, keys, keysFpv, type FpAction } from '../settings';
  import { heroName, ui } from '../state.svelte';
  import Chat from './Chat.svelte';
  import Dialog from './Dialog.svelte';
  import EndScreen from './EndScreen.svelte';
  import PauseMenu from './PauseMenu.svelte';
  import Radial from './Radial.svelte';
  import TowerPanel from './TowerPanel.svelte';
  import VueHeros from './VueHeros.svelte';
  import { enemyCounters } from './enemyTraits';
  import { ICON, ITEM_ICON, LINE, TRAIT_COLOR, TRAIT_ICONS } from './icons';
  import ApercuVague from './ApercuVague.svelte';
  import { nodeIcon, skillIcon } from './classIcons';
  import { typo } from './texte';
  import { spellFb, spellKey } from './spellIcon';
  import { fit } from './fit';
  import { spellText } from '../meta';

  const h = $derived(ui.hud);
  const SKILL_FP: FpAction[] = ['skill1', 'skill2', 'ult'];
  const hero = $derived(HEROES[HERO_IDS[h.hero.type]]);
  const hcls = $derived(classLook(h.hero.cls));
  const hskills = $derived(kitSkills(h.hero.cls, h.hero.kit));
  /** éveil de chaque compétence (null : pas encore) */
  const eveils = $derived([0, 1, 2].map((k) => kitWake(h.hero.cls, h.hero.kit, k)));
  /** faveurs prises, et les deux proposées */
  const faveurs = $derived(BOONS.filter((_, k) => h.hero.boons & (1 << k)));
  const offre = $derived(h.hero.offer ? [BOONS[h.hero.offer >> 4], BOONS[h.hero.offer & 15]] : null);
  /** au doigt, les cartes restent repliées sous un sceau pour ne pas couvrir la carte */
  let offreOuverte = $state(false);
  $effect(() => { if (!offre) offreOuverte = false; });
  const g = () => app.game;
  const hex = (c: number) => '#' + c.toString(16).padStart(6, '0');
  const multi = $derived(!!ui.game?.multi);
  // la partie est créée après l'affichage du HUD (chargement des modèles) : ui.gameId rend ces valeurs réactives
  const entries = $derived(ui.gameId >= 0 ? app.game?.world.entries.length ?? 0 : 0);
  const me = $derived(h.players.find((p) => p.id === ui.game?.you));
  let adaptOuvert = $state(false);
  let waveEls: HTMLElement[] = $state([]);
  let dmgLayer: HTMLElement | undefined = $state();
  let radialEl: HTMLElement | undefined = $state();
  $effect(() => {
    dom.waves = waveEls;
    dom.dmg = dmgLayer ?? null;
    dom.radial = radialEl ?? null;
  });
  const sel = $derived(ui.sel);

  // ---- aperçu de la vague suivante ----
  const activePlayers = $derived(Math.max(1, h.players.filter((p) => p.active).length));
  const preview = $derived.by(() => {
    const cfg = ui.gameId >= 0 ? app.game?.cfg : undefined;
    if (!cfg || (h.totalWaves && h.wave >= h.totalWaves)) return null;
    return previewWave(cfg, h.wave + 1, activePlayers);
  });
  const bonus = $derived(h.nextWave > 0 ? earlyCallBonus(h.nextWave, activePlayers) : 0);
  /** la vague suivante peut être lancée (préparation, ou compte à rebours en cours) */
  const pret = $derived(!!preview && (h.state === 0 || h.nextWave > 0));
  /** bouton dont l'aperçu est ouvert : -2 bandeau du haut, 0.. crânes (survol, focus ou premier appui tactile) */
  let openWave = $state(-1);
  let flipWave = $state(false);
  function showPreview(i: number, el: HTMLElement) {
    openWave = i;
    flipWave = i >= 0 && el.getBoundingClientRect().left > window.innerWidth * 0.6;
  }
  /** part restante d'une recharge, pour l'anneau de recharge (0..1) */
  const frac = (left: number, total: number) => (total > 0 ? Math.min(1, Math.max(0, left / total)) : 0);
  function waveTap(i: number, e: PointerEvent | MouseEvent) {
    // au tactile, un premier appui montre l'aperçu, le second appelle la vague
    if ((e as PointerEvent).pointerType === 'touch' && openWave !== i) {
      showPreview(i, e.currentTarget as HTMLElement);
      return;
    }
    openWave = -1;
    g()?.callWave();
  }

  // ---- vue du héros ----
  /** touche affichée : celle de la carte, ou celle de la vue du héros sur l'appareil en main */
  const touche = $derived.by(() => {
    void ui.overlay;
    const fpv = ui.fpv, pad = ui.fp.device === 'pad';
    return (carte: string, vue: FpAction) => (!fpv ? keyLabel(carte) : pad ? PAD_BUTTONS[vue]?.[1] ?? '' : keyLabel(keysFpv[vue]));
  });
  /** bouton tenu du doigt dans la vue du héros : il montre où le sort tombera, agit quand on le lâche, et le doigt continue de tourner la tête */
  function tenir(a: FpAction | 'hit') {
    return {
      onpointerdown: (e: PointerEvent) => {
        if (!ui.fpv) return;
        (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
        g()?.fps.hold(a, e);
      },
      onpointermove: (e: PointerEvent) => { if (ui.fpv) g()?.fps.pointerMove(e); },
      onpointerup: (e: PointerEvent) => { if (ui.fpv) g()?.fps.drop(a, e); },
      onpointercancel: (e: PointerEvent) => { if (ui.fpv) g()?.fps.drop(a, e); },
      oncontextmenu: (e: Event) => { if (ui.fpv) e.preventDefault(); },
    };
  }
  /** objets utilisables depuis la vue du héros : ceux qui se lancent */
  const OBJET_FP: Record<number, FpAction> = { [Item.Givre]: 'item3', [Item.Bombe]: 'item4' };
</script>

<div class="hud" class:touch={ui.touch} class:bossOn={h.boss.on} class:fpv={ui.fpv} class:doigt={ui.fpv && ui.fp.device === 'touch'}>
  {#if ui.fpv}<VueHeros />{/if}
  {#if h.lives <= 5 && h.lives > 0 && h.maxLives > 5}<div class="danger" aria-hidden="true"></div>{/if}

  <!-- ce qu'on regarde sans arrêt : vies et or, en haut à gauche -->
  <div class="res verre ui">
    <span class="r life" class:low={h.lives <= 5} title="Vies"><Ico k="heart" fb={ICON.heart} /><b>{h.lives}</b></span>
    <span class="r or" title="Votre or"><Ico k="coin" fb={ICON.coin} /><b>{h.gold}</b></span>
  </div>

  <!-- où en est la partie : bandeau de vague, en haut au centre ; il porte aussi le bouton de lancement -->
  <div class="vague ui" class:pret class:first={h.state === 0}>
    <div class="vb verre">
      <span class="vn" title="Vague"><Ico k="horn" fb={ICON.horn} /><b>{h.wave}</b>{#if h.totalWaves}<small>/ {h.totalWaves}</small>{/if}</span>
      {#if h.totalWaves}
        <span class="piste" aria-hidden="true"><i style="width:{Math.min(100, (h.wave / h.totalWaves) * 100)}%"></i><Ico k="skull" fb={LINE.skull} /></span>
      {/if}
      {#if pret}
        <button class="lancer" aria-label="Lancer la vague {h.wave + 1} ({keyLabel(keys.wave)})"
          onpointerenter={(e) => e.pointerType !== 'touch' && showPreview(-2, e.currentTarget)} onpointerleave={(e) => e.pointerType !== 'touch' && (openWave = -1)}
          onfocus={(e) => !ui.touch && showPreview(-2, e.currentTarget)} onblur={() => (openWave = -1)} onclick={(e) => waveTap(-2, e)}>
          {#if h.nextWave > 0}<span class="dans">{h.nextWave} s</span>{/if}<span>{h.nextWave > 0 && bonus > 0 ? '+' + bonus : 'Lancer'}</span>{#if h.nextWave > 0 && bonus > 0}<Ico k="coin" fb={ICON.coin} />{/if}
          <span class="kbd">{touche(keys.wave, 'wave')}</span>
        </button>
      {/if}
    </div>
    {#if openWave === -2 && preview}
      <div class="wavecard panel fiche haut" role="tooltip"><ApercuVague p={preview} total={h.totalWaves} delai={h.nextWave} {bonus} {multi} /></div>
    {/if}
  </div>

  <!-- boss : barre de vie en haut de l'écran -->
  {#if h.boss.on}
    {@const bd = ENEMIES[h.boss.type]}
    <div class="bossbar" class:low={h.boss.hp < 0.25} role="status" aria-label="{bd?.name} : {Math.round(h.boss.hp * 100)} %">
      <div class="bname">
        <img class="bpic" src={ui.portraits['e_' + bd?.id] ?? ''} alt="" />
        <span>{bd?.name}</span>
        {#if h.boss.phases > 1}
          <span class="pips" title="Phase {h.boss.phase + 1} sur {h.boss.phases}">
            {#each Array(h.boss.phases) as _, k}<i class:done={k < h.boss.phase} class:cur={k === h.boss.phase}></i>{/each}
          </span>
        {/if}
      </div>
      <div class="btrack"><i class="blag" style="width:{h.boss.hp * 100}%"></i><i class="bfill" style="width:{h.boss.hp * 100}%"></i></div>
    </div>
  {/if}
  {#key h.bossFx}{#if h.bossFx}<div class="bossflash" aria-hidden="true"></div>{/if}{/key}

  <!-- ce qui change les règles en ce moment : ciel, mutations, Kessin, voleur -->
  <div class="etat">
    {#if h.thief.n}
      <button class="thief ui" onclick={() => g()?.focusThief()} title="Voir le chapardeur">
        <Ico k="sell" fb={ICON.coin} />
        <span><b class="t1">Au voleur !</b> Rattrapez-le : <b class="loot">{h.thief.gold} or</b></span>
      </button>
    {/if}
    {#if h.weather.rain || h.weather.night || h.mutations.length}
      <div class="puces ui">
        {#if h.weather.night}<span class="puce" title="Nuit : les archers loin d’une torche ou d’un campement perdent 22 % de portée."><Ico k="lune" /><span>Nuit</span></span>{/if}
        {#if h.weather.rain}<span class="puce" title="Pluie : le feu fait moitié moins de dégâts et s’éteint plus vite ; le givre frappe et ralentit 30 % plus fort."><Ico k="pluie" /><span>Pluie</span></span>{/if}
        {#each h.mutations as m}<span class="puce mut" title={MUTATIONS[m]?.desc}>{MUTATIONS[m]?.name}</span>{/each}
      </div>
    {/if}
    {#if h.adapt.on}
      {@const np = Math.round(-h.adapt.phys + ADAPT_WEAK * h.adapt.magic)}
      {@const nm = Math.round(-h.adapt.magic + ADAPT_WEAK * h.adapt.phys)}
      {@const lean = h.adapt.share > ADAPT_SHARE ? 0 : h.adapt.share < 1 - ADAPT_SHARE ? 1 : -1}
      {#key h.adaptFx}
      <button type="button" class="adapt verre ui" class:pop={h.adaptFx > 0} class:warn={lean >= 0} class:ouvert={adaptOuvert} aria-expanded={adaptOuvert} onclick={() => (adaptOuvert = !adaptOuvert)}>
        <span class="ah">{#if ui.portraits.kessin}<img src={ui.portraits.kessin} alt="" />{:else}{@html ICON.eye}{/if}
          {#if np === 0 && nm === 0}<span>{lean === 0 ? 'Étudie vos armes' : lean === 1 ? 'Étudie votre magie' : 'Vous observe'}</span>
          {:else}
            <span class="v" class:moins={np < 0} class:weak={np > 0}>{@html ICON.bow}{np > 0 ? '+' : np < 0 ? '−' : ''}{Math.abs(np)} %</span>
            <span class="v" class:moins={nm < 0} class:weak={nm > 0}>{@html ICON.orb}{nm > 0 ? '+' : nm < 0 ? '−' : ''}{Math.abs(nm)} %</span>
          {/if}
        </span>
        <span class="ax">
          <span class="ameter" aria-hidden="true"><i class="ap" style="width:{h.adapt.share * 100}%"></i><i class="tick" style="left:{(1 - ADAPT_SHARE) * 100}%"></i><i class="tick" style="left:{ADAPT_SHARE * 100}%"></i></span>
          <b>Kessin s’adapte.</b> Ses troupes résistent un peu plus au type de dégâts que vous utilisez le plus (au-delà de {Math.round(ADAPT_SHARE * 100)} %) et craignent davantage l’autre. {lean === 0 ? 'Il étudie vos armes : ajoutez de la magie.' : lean === 1 ? 'Il étudie votre magie : ajoutez des armes.' : 'Vos dégâts sont variés : il n’apprend rien.'}
        </span>
      </button>
      {/key}
    {/if}
  </div>

  <div class="sys ui">
    {#if ui.fpv && ui.touch}<button class="rond sombre" aria-label="Quitter la vue du héros" title="Quitter la vue du héros" onclick={() => g()?.toggleFirstPerson()}>{@html ICON.back}</button>{/if}
    <button class="rond sombre x2" class:or={me?.speed2} aria-pressed={!!me?.speed2} title="Vitesse ×2 ({keyLabel(keys.speed)}){multi ? ' : tous les joueurs doivent voter' : ''}" onclick={() => g()?.toggleSpeed()}>
      ×2{#if multi}<span class="votes">{h.players.filter((p) => p.speed2 && p.active).length}/{h.players.filter((p) => p.active).length}</span>{/if}
    </button>
    <button class="rond sombre" aria-label="Pause, réglages et aide" title="Pause, réglages et aide ({keyLabel(keys.menu)})" onclick={() => (app.game?.host.local ? app.game.setPaused(true) : (ui.paused = true))}>{@html ICON.pause}</button>
  </div>

  {#if h.targeting}
    <div class="targeting ui">
      <span>{h.targeting}</span>
      <button class="btn small" onclick={() => g()?.cancel()}>Annuler</button>
    </div>
  {/if}

  {#if ui.banner}
    {#key ui.banner.id}
      <div class="banner">
        <div class="bt">{ui.banner.title}</div>
        {#if ui.banner.sub}<div class="bs">{ui.banner.sub}</div>{/if}
      </div>
    {/key}
  {/if}

  <!-- boutons d'appel de vague -->
  {#each Array(entries) as _, i}
    <div class="waveanchor" bind:this={waveEls[i]}>
      <button class="wavebtn ui" class:first={h.state === 0} aria-label="Appeler la vague {h.wave + 1} ({keyLabel(keys.wave)})"
        onpointerenter={(e) => e.pointerType !== 'touch' && showPreview(i, e.currentTarget)} onpointerleave={() => (openWave = -1)}
        onfocus={(e) => showPreview(i, e.currentTarget)} onblur={() => (openWave = -1)}
        onclick={(e) => waveTap(i, e)}>
        <Ico k="skull" fb={LINE.skull} />
        {#if h.nextWave > 0}<span class="sec">{h.nextWave} s</span>{/if}
      </button>
      {#if openWave === i && preview}
        <div class="wavecard panel fiche" class:flip={flipWave} role="tooltip" use:fit><ApercuVague p={preview} total={h.totalWaves} delai={h.nextWave} {bonus} {multi} /></div>
      {/if}
    </div>
  {/each}

  <!-- menu radial -->
  <div class="radialAnchor" bind:this={radialEl}>
    {#if sel && (sel.kind === 'build' || sel.kind === 'tower' || sel.kind === 'prop')}<Radial />{/if}
  </div>

  <div class="bas">
  <!-- héros : son portrait est sa jauge (vie sur l'anneau, expérience sur le liseré), ses compétences à côté -->
  <div class="heros ui">
    {#if offre && !h.targeting}
      {#if ui.touch && !offreOuverte}
        <button class="sceau" onclick={() => (offreOuverte = true)} aria-label="Choisir une faveur">{@html ICON.up}</button>
      {:else}
        <div class="offre" role="group" aria-label="Choisissez une faveur">
          <b class="ot">Une faveur pour cette partie</b>
          {#each offre as f, k (f.id)}
            <button class="faveur" onclick={() => { offreOuverte = false; g()?.takeBoon(k as 0 | 1); }}>
              <i>{@html nodeIcon(f.icon)}</i>
              <span><b>{f.name}</b><small>{typo(f.desc)}</small></span>
              {#if !ui.touch}<span class="kbd">{k ? touche(keys.boon2, 'boon2') : touche(keys.boon1, 'boon1')}</span>{/if}
            </button>
          {/each}
        </div>
      {/if}
    {/if}
    {#if ui.bark && !h.targeting && !(offre && (!ui.touch || offreOuverte))}
      {#key ui.bark.id}
        <div class="bulle" class:mechant={ui.bark.who !== 'heros'}>
          {#if ui.bark.who !== 'heros' && ui.portraits[ui.bark.who]}<img src={ui.portraits[ui.bark.who]} alt="" />{/if}<span>{ui.bark.text}</span>
        </div>
      {/key}
    {/if}
    <button class="portrait" class:dead={h.hero.dead} class:bas={h.hero.hp < 0.3 && !h.hero.dead} class:sel={sel?.kind === 'hero'} style="--hp:{h.hero.hp};--xp:{h.hero.xp}" onclick={() => { g()?.selectHero(); g()?.focusHero(); }}
      title="{heroName()}, {hcls.name} niveau {h.hero.level}, {Math.round(h.hero.hp * 100)} % de vie{faveurs.length ? `. Faveurs : ${faveurs.map((f) => f.name).join(', ')}` : ''}. Cliquez pour le sélectionner ({keyLabel(keys.hero)})">
      <i class="an vie"></i><i class="an xp"></i>
      <span class="ph">{#if ui.portraits[hero.id]}<img src={ui.portraits[hero.id]} alt={hero.title} />{/if}</span>
      <span class="lvl">{h.hero.level}</span>
      {#if h.hero.dead}<span class="resp">{h.hero.respawn}</span>{/if}
    </button>
    {#if !ui.fpv}
      <button class="oeil rond sombre" aria-label="Voir par ses yeux" title="Voir par ses yeux ({keyLabel(keys.fpv)})" onclick={() => g()?.toggleFirstPerson()}>{@html ICON.eye}</button>
    {/if}
    <div class="skills">
      {#each hskills as s, i}
        {@const unlock = SKILL_UNLOCK[i]}
        {@const locked = h.hero.level < unlock}
        {@const cd = h.hero.cds[i]}
        {@const ev = eveils[i]}
        <button class="skill" class:ult={i === 2} class:eveil={!!ev} class:locked class:ready={!locked && cd <= 0 && !h.hero.dead} disabled={locked || h.hero.dead} onclick={() => ui.fpv || g()?.heroSkill(i as 0 | 1 | 2)} {...tenir(SKILL_FP[i])}
          title={typo(`${s.name} : ${s.desc}${ev ? ` ${ev.name} : ${wakeText(ev)}` : ''}${locked ? ` Niveau ${unlock} requis.` : ''}`)}>
          {#if locked}
            <Ico k="lock" fb={LINE.lock} /><span class="sn">niv. {unlock}</span>
          {:else}
            <span class="si"><Ico k={skillIcon(s).k} fb={skillIcon(s).fb} /></span>
            {#if cd > 0}<span class="cd" style="--p:{frac(cd, h.hero.cdMax[i])}">{cd}</span>{/if}
            <span class="kbd">{touche(i === 0 ? keys.skill1 : i === 1 ? keys.skill2 : keys.ult, SKILL_FP[i])}</span>
          {/if}
        </button>
      {/each}
    </div>
  </div>

  <!-- sorts -->
  <div class="spells ui">
    {#each h.spellIds as id, i}
      {@const sp = SPELLS[id]}
      {@const st = spellText(id)}
      <button class="spell" class:ready={h.spells[i] <= 0} aria-label={st.name} onclick={() => ui.fpv || g()?.castSpell(i as 0 | 1)} {...tenir(i ? 'spell2' : 'spell1')} title="{st.name} : {st.desc} (recharge {sp.cd} s)">
        <Ico k={spellKey(id)} fb={spellFb(id)} />
        {#if h.spells[i] > 0}<span class="cd" style="--p:{frac(h.spells[i], sp.cd)}">{h.spells[i]}</span>{/if}
        <span class="kbd">{i === 0 ? touche(keys.spell1, 'spell1') : touche(keys.spell2, 'spell2')}</span>
      </button>
    {/each}
    <!-- objets de la boutique emportés dans la partie (au tactile : rangée au-dessus des sorts) -->
    {#if h.items.some((n) => n > 0)}
      <div class="itemrow">
        {#each ITEMS as it, i}
          {#if (h.items[i] ?? 0) > 0 && (!ui.fpv || OBJET_FP[i])}
            <button class="spell item" aria-label="{it.name} ({h.items[i]})" onclick={() => ui.fpv || g()?.useItem(i)} {...OBJET_FP[i] ? tenir(OBJET_FP[i]) : {}} title="{it.name} : {it.desc}">
              {@html ITEM_ICON[i]}
              <span class="cnt">{h.items[i]}</span>
              {#if ui.fpv}<span class="kbd">{touche('', OBJET_FP[i])}</span>{/if}
            </button>
          {/if}
        {/each}
      </div>
    {/if}
  </div>
  </div>

  <!-- vue du héros au doigt : l'attaque sous le pouce droit, les compétences en éventail autour -->
  {#if ui.fpv && ui.fp.device === 'touch'}
    <button class="frapper ui" class:pres={ui.fp.aim === 2} aria-label="Frapper" {...tenir('hit')}>{@html nodeIcon(hcls.weapon === 2 ? 'bow' : 'strike')}</button>
  {/if}
  <!-- retour prévu aux yeux du héros -->
  {#if ui.fp.back === 'map'}
    <button class="redescendre ui" onclick={() => g()?.glance()}>{@html ICON.eye}Reprendre la vue du héros{#if !ui.touch}<span class="kbd">{keyLabel(keysFpv.map)}</span>{/if}</button>
  {:else if ui.fp.back === 'respawn' && h.hero.respawn > 0}
    <p class="redescendre">{@html ICON.eye}Vous reprendrez sa vue dans {h.hero.respawn} s</p>
  {/if}

  <!-- joueurs (multi) -->
  {#if multi}
    <div class="players ui">
      {#each h.players as p}
        <div class="pl" class:off={!p.connected} class:gone={!p.active} style="--c:{hex(PLAYER_COLORS[p.id] ?? 0xffffff)}">
          <b>{p.name}</b>
          <span class="pg"><Ico k="coin" fb={ICON.coin} />{p.gold}</span>
          {#if !p.active}<i>parti</i>{:else if !p.connected}<i>reconnexion…</i>{:else}<span class="ping">{p.ping} ms</span>{/if}
          {#if p.id !== ui.game?.you && p.active}
            <button class="btn small ghost" title="Donner 50 or" onclick={() => g()?.gift(p.id)}><Ico k="gift" fb={ICON.gift} /></button>
          {/if}
        </div>
      {/each}
    </div>
    <div class="chatwrap ui"><Chat /></div>
  {/if}

  <!-- infos sélection -->
  {#if ui.touch && ui.radialTip && (sel?.kind === 'build' || sel?.kind === 'tower' || sel?.kind === 'prop')}
    {@const tp = ui.radialTip}
    <div class="info panel fiche ui tipsheet sheet-{ui.sheet}">
      <div class="tsh"><b>{tp.title}</b>{#if tp.cost !== undefined}<span class="tc" class:poor={h.gold < tp.cost}><Ico k="coin" fb={ICON.coin} />{tp.cost}</span>{/if}</div>
      <div class="small">{tp.text}</div>
      <div class="again">Touchez encore l'icône pour confirmer</div>
    </div>
  {:else if sel?.kind === 'enemy' && sel.enemyType !== undefined}
    {@const d = ENEMIES[sel.enemyType]}
    {@const ct = enemyCounters(d)}
    <div class="info panel fiche ui sheet-{ui.sheet}">
      <div class="row">
        {#if ui.portraits['e_' + d.id]}<img src={ui.portraits['e_' + d.id]} alt="" width="60" height="60" />{/if}
        <div><b class="nom">{d.name}</b><div class="small">{d.desc}</div></div>
      </div>
      <div class="stats">
        <span>PV {Math.round(d.hp)}</span><span>Armure {Math.round(d.armor * 100)} %</span><span>Rés. magie {Math.round(d.mres * 100)} %</span>
        <span>Vitesse {d.speed}</span><span>Vies {d.lives}</span>{#if d.flying}<span>Volant</span>{/if}
      </div>
      <div class="counters">
        <div class="weak"><b>Sensible à</b> {ct.weak.join(', ')}</div>
        {#if ct.strong.length}<div class="strong"><b>Résiste à</b> {ct.strong.join(', ')}</div>{/if}
      </div>
      {#each TRAITS as T, k}
        {#if (sel.traits ?? 0) & (1 << k)}
          <div class="etrait" style="--tc:{TRAIT_COLOR[k]}">{@html TRAIT_ICONS[k]}<div><b>{T.name}</b><span class="small">{T.desc}</span></div></div>
        {/if}
      {/each}
    </div>
  {:else if sel?.kind === 'tower' && sel.fam !== undefined}
    <TowerPanel />
  {:else if sel?.kind === 'build'}
    {#if ui.touch}
      <div class="info panel fiche ui hint sheet-{ui.sheet}">Touchez une tour : portée et prix. Touchez-la encore : construction.</div>
    {:else}
      <div class="info panel fiche ui hint">Survolez un médaillon pour voir ce qu’il fait, cliquez pour bâtir.</div>
    {/if}
  {/if}

  <div class="dmg" bind:this={dmgLayer}>{#each Array(24) as _}<span class="dn"></span>{/each}</div>

  {#if ui.debug.on}
    <div class="debug">
      {ui.debug.fps} FPS, {ui.debug.calls} draw calls, {Math.round(ui.debug.tris / 1000)}k tris, {ui.debug.ents} entités, résolution {ui.debug.res} %, {ui.debug.kb} Ko/s{multi ? ` · ${ui.debug.ping} ms` : ''}
    </div>
  {/if}

  {#if ui.dialog}<Dialog />{/if}
  {#if ui.paused && !ui.end}<PauseMenu />{/if}
  {#if ui.end && !ui.dialog}<EndScreen />{/if}
</div>


<style>
  .hud { position: fixed; inset: 0; pointer-events: none; --bb: 0px; --b: 14px; }

  /* ===== vies et or ===== */
  .res { position: absolute; top: calc(var(--b) + var(--sat)); left: calc(var(--b) + var(--sal)); display: flex; align-items: center; gap: 4px; height: 50px; padding: 0 18px 0 3px; }
  .r { display: flex; align-items: center; gap: 5px; }
  .r + .r { margin-left: 8px; }
  .r :global(.icon) { width: 44px; height: 44px; margin: 0; vertical-align: 0; filter: drop-shadow(0 2px 2px rgba(48, 26, 8, 0.5)); }
  .r b { min-width: 1.2em; font-family: var(--font-display); font-weight: 400; font-size: 1.65em; line-height: 1; color: var(--ink); font-variant-numeric: tabular-nums; }
  .r.or b { min-width: 1.9em; }
  .r.low b { color: var(--bad); }
  .r.low :global(.icon) { animation: coeur 0.8s ease-in-out infinite; }
  @keyframes coeur { 30% { transform: scale(1.22); } 55% { transform: scale(0.96); } }
  .danger { position: absolute; inset: 0; background: radial-gradient(ellipse at center, transparent 58%, rgba(190, 14, 40, 0.42)); animation: danger 1.6s ease-in-out infinite; }
  @keyframes danger { 50% { opacity: 0.45; } }

  /* ===== vague ===== */
  .vague { position: absolute; top: calc(var(--b) + var(--sat)); left: 50%; transform: translateX(-50%); z-index: 4; display: flex; flex-direction: column; align-items: center; pointer-events: none; }
  .vb { pointer-events: auto; display: flex; align-items: center; gap: 10px; height: 50px; padding: 0 20px 0 6px; }
  .pret .vb { padding-right: 5px; }
  .vn { display: flex; align-items: center; gap: 5px; color: var(--ink); white-space: nowrap; }
  .vn :global(.icon) { width: 38px; height: 38px; margin: 0; vertical-align: 0; }
  .vn b { font-family: var(--font-display); font-weight: 400; font-size: 1.65em; line-height: 1; font-variant-numeric: tabular-nums; }
  .vn small { font-size: 0.95em; font-weight: 900; opacity: 0.8; }
  .piste { position: relative; width: clamp(80px, 11vw, 150px); height: 10px; border-radius: 99px; background: rgba(110, 66, 24, 0.3); box-shadow: inset 0 1.5px 3px rgba(70, 36, 10, 0.55); }
  .piste i { display: block; height: 100%; border-radius: 99px; background: var(--toon-gold); transition: width 0.4s; }
  .piste :global(.icon) { position: absolute; right: -12px; top: -8px; width: 28px; height: 28px; margin: 0; filter: drop-shadow(0 2px 2px rgba(48, 26, 8, 0.6)); }
  .lancer { position: relative; margin-left: 10px; height: 40px; display: flex; align-items: center; gap: 5px; padding: 0 14px 1px; border: 0; border-radius: 99px; cursor: pointer; color: var(--gold-ink); background: var(--toon-gold); font-family: var(--font-display); font-size: 1.2em; line-height: 1; white-space: nowrap; font-variant-numeric: tabular-nums;
    box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.75), 0 0 0 1.5px #a86412, 0 3px 6px rgba(48, 26, 8, 0.5); touch-action: manipulation; transition: transform 0.1s, filter 0.12s; }
  .lancer:hover { filter: brightness(1.08); }
  .lancer:active { transform: scale(0.96); }
  .lancer :global(.icon) { width: 26px; height: 26px; margin: 0 -6px 0 -2px; vertical-align: 0; }
  .dans { padding-right: 8px; margin-right: 3px; border-right: 1.5px solid rgba(110, 60, 0, 0.35); font-family: var(--font-ui); font-weight: 900; font-size: 0.8em; }
  .first .lancer { animation: appel 1.5s ease-in-out infinite; }
  @keyframes appel { 50% { box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.75), 0 0 0 1.5px #a86412, 0 0 0 7px rgba(255, 214, 90, 0.4), 0 3px 6px rgba(48, 26, 8, 0.5); } }
  .lancer .kbd { position: absolute; right: -4px; bottom: -9px; }
  .wavecard { position: absolute; left: 54px; top: -40px; width: min(300px, calc(100vw - 28px)); z-index: 6; animation: pop 0.14s ease; pointer-events: none; }
  .wavecard.haut { position: static; margin-top: 14px; }
  .wavecard.flip { left: auto; right: 54px; }

  /* ===== boss ===== */
  .bossbar { position: absolute; top: calc(72px + var(--sat)); left: 50%; transform: translateX(-50%); width: min(440px, 46vw); animation: bossIn 0.6s cubic-bezier(.2,1.4,.4,1); }
  .bname { display: flex; align-items: flex-end; gap: 8px; margin: 0 0 -7px 2px; position: relative; z-index: 1; }
  .bpic { width: 52px; height: 52px; border-radius: 50%; background: radial-gradient(circle at 50% 28%, #f2c9a0, #b8402c 72%, #7c2018); object-fit: cover; box-shadow: 0 0 0 2.5px #f0c15c, 0 3px 7px rgba(48, 26, 8, 0.6); }
  .bname span:not(.pips) { font-family: var(--font-display); font-size: 1.35em; color: #fff; text-shadow: 0 2px 3px #2c1503, 0 0 10px rgba(48, 26, 8, 0.8); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding-bottom: 8px; }
  .pips { display: flex; gap: 5px; margin-left: auto; padding: 0 14px 12px 0; }
  .pips i { width: 12px; height: 12px; transform: rotate(45deg); border-radius: 2px; background: #ffd976; box-shadow: 0 0 0 1.5px #7a3c08; }
  .pips i.done { background: #5a3a28; }
  .pips i.cur { background: #ff5a3c; box-shadow: 0 0 0 1.5px #ffe08a, 0 0 9px #ff8a65; }
  .btrack { position: relative; height: 20px; border-radius: 99px; background: #3b1a0e; overflow: hidden; box-shadow: 0 0 0 2.5px #e3ac48, 0 0 0 4px #5a2c10, var(--shadow-sm); }
  .btrack i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 99px; }
  .blag { background: #ffd180; transition: width 0.9s ease 0.25s; }
  .bfill { background: linear-gradient(180deg, #ff9d86, #e5353f 45%, #a01234); box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.35); transition: width 0.15s; }
  .bossbar.low .bfill { animation: bossLow 0.6s ease-in-out infinite; }
  @keyframes bossLow { 50% { filter: brightness(1.5); } }
  @keyframes bossIn { from { transform: translate(-50%, -30px) scale(0.6); opacity: 0; } }
  .bossflash { position: absolute; inset: 0; background: radial-gradient(ellipse at center, transparent 35%, rgba(200, 20, 0, 0.55)); animation: bossFlash 1.4s ease-out forwards; }
  @keyframes bossFlash { 0% { opacity: 0; } 12% { opacity: 1; } 100% { opacity: 0; } }

  /* ===== ciel, mutations, Kessin, voleur ===== */
  .etat { position: absolute; z-index: 2; top: calc(var(--b) + 60px + var(--sat)); left: calc(var(--b) + var(--sal)); display: flex; flex-direction: column; align-items: flex-start; gap: 8px; }
  .puces { display: flex; flex-wrap: wrap; gap: 6px; max-width: 280px; }
  .puce { display: inline-flex; align-items: center; gap: 4px; height: 30px; padding: 0 11px 0 4px; cursor: help; color: var(--ink); border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 15px 17px / 6px 7px stretch; font-weight: 800; font-size: 0.88em; }
  .puce :global(.icon) { width: 25px; height: 25px; margin: 0; vertical-align: 0; }
  .puce.mut { padding: 0 13px; color: var(--magic); font-weight: 900; }
  .thief { pointer-events: auto; display: inline-flex; align-items: center; gap: 8px; padding: 4px 18px 5px 4px; border: 0; border-radius: 99px; cursor: pointer; background: var(--toon-red); color: #fff; font-weight: 800; line-height: 1.15; text-align: left;
    box-shadow: inset 0 1.5px 0 rgba(255, 255, 255, 0.45), 0 0 0 2px #f0c15c, var(--shadow-sm); animation: thiefIn 0.35s ease-out, thiefPulse 1.1s ease-in-out 0.35s infinite; }
  .thief :global(.icon) { flex: none; width: 42px; height: 42px; margin: 0; }
  .thief .loot { color: var(--gold-hi); white-space: nowrap; }
  .thief .t1 { display: block; font-family: var(--font-display); font-weight: 400; font-size: 1.25em; }
  @keyframes thiefIn { from { transform: translateY(-14px) scale(0.8); opacity: 0; } }
  @keyframes thiefPulse { 50% { transform: scale(1.04); } }
  .adapt { pointer-events: auto; cursor: pointer; display: block; max-width: 268px; padding: 3px 14px 3px 3px; text-align: left; font-size: 0.9em; font-weight: 700; line-height: 1.35; }
  .adapt.warn { border-image-source: url('/ui/etiquette-kraft.webp'); }
  .adapt.pop { animation: adaptPop 0.8s ease-out; }
  @keyframes adaptPop { 20% { transform: scale(1.08); box-shadow: 0 0 0 4px #ff5a3c, var(--shadow-sm); } }
  .ah { display: flex; align-items: center; gap: 10px; min-height: 30px; font-weight: 800; }
  .ah img { width: 32px; height: 32px; border-radius: 50%; background: radial-gradient(circle at 50% 28%, #f2c9a0, #b8402c 72%, #7c2018); }
  .ah :global(svg.icon) { width: 16px; height: 16px; margin-right: 3px; }
  .v { display: inline-flex; align-items: center; opacity: 0.75; font-variant-numeric: tabular-nums; font-weight: 900; }
  .v.moins { color: var(--bad); opacity: 1; }
  .v.weak { color: var(--good); opacity: 1; }
  .ax { display: none; padding: 4px 4px 8px 9px; font-size: 0.95em; opacity: 0.94; }
  .adapt.ouvert .ax, .adapt:hover .ax { display: block; }
  .ameter { position: relative; display: block; height: 8px; margin: 2px 0 7px; border-radius: 99px; background: #8d5aa0; overflow: hidden; }
  .ameter .ap { position: absolute; left: 0; top: 0; bottom: 0; background: #ffb03a; transition: width 0.4s; }
  .ameter .tick { position: absolute; top: 0; bottom: 0; width: 2px; background: #fff; }

  /* ===== vitesse, pause ===== */
  .sys { position: absolute; top: calc(var(--b) + 1px + var(--sat)); right: calc(var(--b) + var(--sar)); display: flex; gap: 10px; }
  .sys .rond { width: 48px; height: 48px; }
  .x2 { font-family: var(--font-display); font-size: 1.15em; line-height: 1; }
  .x2.or { background-image: url('/ui/sceau-ocre.webp'); }
  .votes { position: absolute; bottom: -8px; padding: 1px 7px; border-radius: 99px; background: var(--cuir); color: #fff; font: 900 11px var(--font-ui); font-variant-numeric: tabular-nums; box-shadow: 0 0 0 1.5px #d9b273; }

  /* ===== visée, annonces ===== */
  .targeting { position: absolute; bottom: 118px; left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 12px; padding: 5px 7px 6px 20px; color: var(--ink); border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 20px 24px / 8px 9px stretch; font-weight: 800; white-space: nowrap; animation: pop 0.16s ease; }
  .banner { position: absolute; top: 21%; left: 50%; transform: translateX(-50%); text-align: center; animation: bannerIn 2.6s ease forwards; width: min(760px, 92vw); }
  .bt { font-family: var(--font-display); font-size: clamp(42px, 6.2vw, 74px); line-height: 1.05; padding: 0 0.1em; background: linear-gradient(180deg, #fffbe0 12%, #ffd35a 52%, #f39a1c 88%); -webkit-background-clip: text; background-clip: text; color: transparent;
    filter: drop-shadow(0 2px 0 #8a4308) drop-shadow(0 2px 0 #4a2610) drop-shadow(0 7px 9px rgba(48, 26, 8, 0.6)); }
  .bs { position: relative; display: inline-block; margin-top: 8px; padding: 5px 26px 7px; font-weight: 900; font-size: 1.12em; color: #fff; background: linear-gradient(180deg, #ee4d50, #b01e38); text-shadow: 0 1px 2px rgba(48, 26, 8, 0.7); box-shadow: inset 0 1.5px 0 rgba(255, 255, 255, 0.4), 0 5px 10px rgba(48, 26, 8, 0.4);
    clip-path: polygon(0 0, 100% 0, calc(100% - 12px) 50%, 100% 100%, 0 100%, 12px 50%); }
  @keyframes bannerIn { 0% { opacity: 0; transform: translate(-50%, 14px) scale(0.75); } 12% { opacity: 1; transform: translate(-50%, 0) scale(1.05); } 18% { transform: translate(-50%, 0) scale(1); } 80% { opacity: 1; transform: translate(-50%, 0); } 100% { opacity: 0; transform: translate(-50%, -14px); } }

  /* ===== le crâne à l'entrée du chemin : même action, là où les ennemis arrivent ===== */
  .waveanchor { position: absolute; left: 0; top: 0; width: 0; height: 0; visibility: hidden; }
  .wavebtn { position: absolute; left: -30px; top: -30px; width: 60px; height: 60px; cursor: pointer; border: 0; padding: 0; border-radius: 50%; background: radial-gradient(circle at 50% 30%, #ff8a78, #c01f3c 70%); color: #fff; display: grid; place-items: center; touch-action: manipulation;
    box-shadow: 0 0 0 3px #ffd976, 0 0 0 5px rgba(90, 40, 20, 0.7), 0 8px 14px 3px rgba(48, 26, 8, 0.4); transition: transform 0.1s; }
  .wavebtn :global(svg.icon) { width: 30px; height: 30px; }
  .wavebtn :global(.ico3d) { position: absolute; inset: -5px; width: calc(100% + 10px); height: calc(100% + 10px); margin: 0; }
  .wavebtn:hover { transform: scale(1.08); }
  .wavebtn:active { transform: scale(0.95); }
  .wavebtn.first { animation: beat 1.4s ease-in-out infinite; }
  .wavebtn::after { content: ''; position: absolute; inset: -10px; border-radius: 50%; border: 3px solid #ffe9a8; animation: ping 1.6s ease-out infinite; pointer-events: none; }
  @keyframes beat { 50% { transform: scale(1.08); } }
  @keyframes ping { from { opacity: 0.9; transform: scale(0.85); } to { opacity: 0; transform: scale(1.4); } }
  .wavebtn .sec { position: absolute; bottom: -16px; left: 50%; transform: translateX(-50%); z-index: 1; padding: 1px 9px 2px; border-radius: 99px; background: var(--plaque); box-shadow: 0 0 0 1.5px #f0c15c; color: #fff; font: 900 13px var(--font-ui); white-space: nowrap; font-variant-numeric: tabular-nums; }

  .radialAnchor { position: absolute; left: 0; top: 0; visibility: hidden; }

  /* ===== héros, compétences, sorts : posés sur la scène, sans fond ===== */
  .bas { position: absolute; left: calc(var(--b) + 4px + var(--sal)); bottom: calc(var(--b) + 2px + var(--sab)); display: flex; align-items: flex-end; gap: 26px; }
  .heros { position: relative; display: flex; align-items: flex-end; gap: 14px; }
  .portrait { position: relative; flex: none; width: 88px; height: 88px; padding: 0; border: 0; border-radius: 50%; background: #4a2c15; cursor: pointer; touch-action: manipulation; transition: transform 0.1s; box-shadow: 0 0 0 2px #e3ac48, 0 6px 12px rgba(48, 26, 8, 0.5); }
  .portrait:hover { transform: translateY(-2px); }
  .portrait.sel { box-shadow: 0 0 0 2px #fff3c0, 0 0 16px 4px rgba(255, 214, 90, 0.75); }
  .ph { position: absolute; inset: 11px; border-radius: 50%; overflow: hidden; background: var(--page); box-shadow: 0 0 0 1.5px #e3ac48; }
  .ph img { width: 100%; height: 100%; display: block; }
  .portrait.dead .ph img { filter: grayscale(1) brightness(0.5); }
  .an { position: absolute; inset: 2px; border-radius: 50%; }
  .an.vie { background: conic-gradient(#ff6a62 0, #e5353f calc(var(--hp) * 1turn), rgba(255, 255, 255, 0.10) 0); -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 6.5px), #000 calc(100% - 6px)); mask: radial-gradient(farthest-side, transparent calc(100% - 6.5px), #000 calc(100% - 6px)); }
  .portrait.bas .an.vie { animation: coeurbas 0.8s ease-in-out infinite; }
  @keyframes coeurbas { 50% { filter: brightness(1.7); } }
  .an.xp { inset: -5.5px; background: conic-gradient(#ffe27a calc(var(--xp) * 1turn), transparent 0); -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 3px)); mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 3px)); filter: drop-shadow(0 0 2px rgba(255, 190, 40, 0.9)); }
  .lvl { position: absolute; left: -2px; bottom: -3px; width: 30px; height: 30px; display: grid; place-items: center; border-radius: 50%; background: var(--toon-gold); box-shadow: inset 0 1.5px 0 rgba(255, 255, 255, 0.8), 0 0 0 1.5px #a86412, 0 2px 4px rgba(48, 26, 8, 0.5); color: var(--gold-ink); font-family: var(--font-display); font-size: 17px; line-height: 1; font-variant-numeric: tabular-nums; }
  .oeil { position: absolute; left: 66px; bottom: 62px; width: 32px; height: 32px; }
  .oeil :global(.icon) { width: 17px; height: 17px; }
  .resp { position: absolute; inset: 0; display: grid; place-items: center; font-family: var(--font-display); font-size: 34px; color: #fff; text-shadow: 0 2px 5px #2c1503; }
  .skills { display: flex; align-items: flex-end; gap: 11px; padding-bottom: 5px; }
  .skill, .spell { position: relative; width: 56px; height: 56px; padding: 0; border: 0; cursor: pointer; display: grid; place-items: center; border-radius: 50%; color: #fff; background: radial-gradient(circle at 50% 28%, #a87444, #5a3819 78%);
    box-shadow: 0 0 0 2.5px #5d3a1a, 0 5px 9px rgba(48, 26, 8, 0.45); touch-action: manipulation; transition: transform 0.1s, box-shadow 0.2s, filter 0.2s; }
  .skill:hover:not(:disabled), .spell:hover { transform: translateY(-3px); }
  .skill:active:not(:disabled), .spell:active { transform: scale(0.94); }
  .skill.ready, .spell.ready { box-shadow: 0 0 0 2.5px #ffd976, 0 0 13px 1px rgba(255, 210, 90, 0.65), 0 5px 9px rgba(48, 26, 8, 0.45); }
  .skill.eveil:not(.locked)::after { content: ''; position: absolute; inset: -6px; border-radius: 50%; border: 2px dotted #ffdf86; pointer-events: none; }
  .skill.ult.ready { box-shadow: 0 0 0 3px #ffe9a8, 0 0 18px 4px rgba(255, 180, 50, 0.85), 0 5px 9px rgba(48, 26, 8, 0.45); }
  .si { display: contents; }
  .si :global(svg.icon) { width: 28px; height: 28px; }
  .si :global(.ico3d), .spell :global(.ico3d) { width: 100%; height: 100%; margin: 0; vertical-align: 0; }
  .skill.locked { width: 40px; height: 40px; background: rgba(48, 26, 8, 0.72); box-shadow: inset 0 0 0 1.5px rgba(255, 224, 150, 0.3); cursor: help; }
  .skill.locked :global(.icon) { width: 28px; height: 28px; margin: -6px 0 0; filter: saturate(0.5) brightness(0.9); }
  .sn { position: absolute; bottom: -6px; left: 50%; transform: translateX(-50%); padding: 0 7px; border-radius: 99px; background: var(--plaque); box-shadow: 0 0 0 1px rgba(255, 224, 150, 0.45); color: var(--on-dark); font-size: 11px; line-height: 16px; font-weight: 800; white-space: nowrap; }
  .skill:disabled:not(.locked) { filter: grayscale(0.8) brightness(0.7); cursor: default; }
  .skill .kbd, .spell .kbd { position: absolute; bottom: -5px; right: -5px; }
  /* recharge : voile violet qui se découvre comme une horloge */
  .cd { position: absolute; inset: 0; display: grid; place-items: center; border-radius: inherit; font-family: var(--font-display); font-size: 22px; color: #fff; font-variant-numeric: tabular-nums; text-shadow: 0 2px 4px #2c1503;
    background: conic-gradient(rgba(48, 26, 8, 0.8) calc(var(--p, 1) * 360deg), rgba(48, 26, 8, 0.3) 0); }
  .spells { display: flex; gap: 12px; align-items: flex-end; padding-bottom: 5px; }
  .spell { width: 64px; height: 64px; }
  .spell :global(svg.icon) { width: 32px; height: 32px; }
  .itemrow { display: flex; gap: 11px; align-items: flex-end; margin-left: 8px; }
  .spell.item { width: 48px; height: 48px; background: radial-gradient(circle at 50% 28%, #fff8e2, #dcc08a 80%); color: var(--ink); }
  .spell.item :global(svg.icon) { width: 26px; height: 26px; }
  .cnt { position: absolute; top: -5px; right: -6px; min-width: 21px; height: 21px; padding: 0 5px; display: grid; place-items: center; border-radius: 99px; background: var(--toon-red); box-shadow: 0 0 0 1.5px #ffe9b0; color: #fff; font-weight: 900; font-size: 12px; line-height: 1; }

  /* ===== répliques ===== */
  /* ---- faveur : deux cartes de papier au-dessus du héros ---- */
  .offre { position: absolute; left: 0; bottom: calc(100% + 16px); display: grid; grid-template-columns: repeat(2, 226px); gap: 8px 10px; animation: ouvre 0.3s cubic-bezier(0.2, 1.4, 0.4, 1); }
  .ot { grid-column: 1 / -1; justify-self: start; padding: 2px 13px 4px; border-radius: 99px; background: var(--plaque); color: #ffe3a4; font-family: var(--font-display); font-weight: 400; font-size: 1.02em; box-shadow: 0 2px 5px rgba(48, 26, 8, 0.45); }
  .faveur { position: relative; display: flex; align-items: center; gap: 9px; min-height: 66px; padding: 6px 9px 8px 6px; text-align: left; font: inherit; color: var(--ink); cursor: pointer; background: none;
    border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 20px 24px / 8px 9px stretch; filter: drop-shadow(0 4px 5px rgba(48, 26, 8, 0.4)); transition: transform 0.12s, filter 0.12s; }
  .faveur:hover { transform: translateY(-3px); filter: drop-shadow(0 6px 7px rgba(48, 26, 8, 0.45)) brightness(1.05); }
  .faveur:active { transform: scale(0.97); }
  .faveur i { flex: none; width: 44px; height: 44px; display: grid; place-items: center; color: #fff3d0; background: url('/ui/sceau-ocre.webp') center / contain no-repeat; }
  .faveur i :global(.icon) { width: 23px; height: 23px; margin: 0; filter: drop-shadow(0 1px 1px rgba(80, 40, 6, 0.8)); }
  .faveur span:not(.kbd) { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
  .faveur b { font-family: var(--font-display); font-weight: 400; font-size: 1.05em; line-height: 1.1; }
  .faveur small { font-weight: 700; font-size: 0.8em; line-height: 1.25; color: var(--muted); }
  .faveur .kbd { position: absolute; right: -4px; top: -7px; opacity: 1; }
  .sceau { position: absolute; left: -4px; bottom: calc(100% + 10px); width: 52px; height: 52px; padding: 0; border: 0; display: grid; place-items: center; color: #fff3d0; cursor: pointer; background: url('/ui/sceau-ocre.webp') center / contain no-repeat; animation: appel 1.2s ease-in-out infinite; }
  .sceau :global(.icon) { width: 25px; height: 25px; stroke-width: 3; margin: 0; }
  @keyframes appel { 50% { transform: scale(1.12); filter: brightness(1.15) drop-shadow(0 0 7px #ffcf5a); } }
  .touch .offre { grid-template-columns: repeat(2, min(210px, calc(50vw - 16px))); left: -6px; gap: 7px 6px; }
  .touch .faveur { padding-left: 2px; gap: 5px; }
  .touch .faveur i { width: 38px; height: 38px; }
  @media (max-height: 520px) { .ot { display: none; } }
  .bulle { position: absolute; left: 62px; bottom: calc(100% + 12px); display: flex; align-items: center; gap: 8px; width: max-content; max-width: min(320px, 74vw); padding: 9px 15px 10px; border-radius: 18px 18px 18px 5px; background: #fffaf0; color: var(--text); font-weight: 800; line-height: 1.3; pointer-events: none;
    box-shadow: 0 0 0 1.5px #c79a4e, 0 8px 18px rgba(48, 26, 8, 0.4); animation: bulle 4.6s ease both; transform-origin: 0 100%; }
  .bulle::after { content: ''; position: absolute; left: 4px; bottom: -9px; width: 16px; height: 12px; background: #fffaf0; clip-path: polygon(0 0, 100% 0, 0 100%); }
  .bulle.mechant { background: #4a1512; color: #ffe3d6; box-shadow: 0 0 0 1.5px #ff8a5a, 0 8px 18px rgba(48, 26, 8, 0.5); border-radius: 18px; }
  .bulle.mechant::after { display: none; }
  .bulle img { flex: none; width: 44px; height: 44px; margin: -4px 0 -4px -8px; border-radius: 50%; background: radial-gradient(circle at 50% 28%, #f2c9a0, #b8402c 72%, #7c2018); }
  @keyframes bulle { 0% { opacity: 0; transform: scale(0.5); } 6% { opacity: 1; transform: scale(1.05); } 9% { transform: scale(1); } 92% { opacity: 1; transform: scale(1); } 100% { opacity: 0; transform: translateY(-6px); } }

  /* ===== joueurs (coop) ===== */
  .players { position: absolute; right: calc(var(--b) + var(--sar)); top: calc(78px + var(--sat)); display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
  .pl { display: flex; gap: 8px; align-items: center; height: 34px; padding: 0 12px 0 5px; color: var(--ink); border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 16px 18px / 6px 7px stretch; font-size: 0.9em; }
  .pl::before { content: ''; width: 22px; height: 22px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff, var(--c) 45%); box-shadow: 0 0 0 1.5px rgba(255, 255, 255, 0.7); }
  .pl b { font-weight: 900; }
  .pl.off { opacity: 0.65; }
  .pl.gone { opacity: 0.4; }
  .pl .btn { padding: 0 2px; }
  .pg { display: inline-flex; align-items: center; gap: 2px; font-weight: 900; font-variant-numeric: tabular-nums; }
  .pg :global(.icon), .pl .btn :global(.icon) { width: 22px; height: 22px; margin: 0; }
  .ping { opacity: 0.7; font-size: 0.85em; font-variant-numeric: tabular-nums; }
  .chatwrap { position: absolute; left: calc(var(--b) + var(--sal)); bottom: 178px; width: min(380px, 60vw); }

  /* ===== fiche de la sélection, en bas à droite ===== */
  .info { position: absolute; right: calc(var(--b) + 4px + var(--sar)); bottom: calc(var(--b) + 4px + var(--sab)); width: min(310px, 50vw); font-size: 0.93em; animation: pop 0.16s ease; }
  .nom { font-family: var(--font-display); font-weight: 400; font-size: 1.4em; line-height: 1.05; }
  .info img { flex: none; background: var(--page); box-shadow: var(--cadre); border-radius: 50%; }
  .info.hint { width: auto; font-weight: 800; }
  .tsh { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 4px; }
  .tsh b { font-family: var(--font-display); font-weight: 400; font-size: 1.35em; line-height: 1.05; }
  .tc { display: inline-flex; align-items: center; gap: 2px; font-family: var(--font-display); font-size: 1.25em; color: var(--gold); font-variant-numeric: tabular-nums; }
  .tc.poor { color: var(--bad); }
  .again { margin-top: 6px; color: var(--gold); font-weight: 900; }
  .small { font-size: 0.93em; color: var(--muted); font-weight: 700; line-height: 1.35; }
  .stats { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 9px; font-weight: 800; font-size: 0.86em; font-variant-numeric: tabular-nums; }
  .stats span { padding: 1px 9px; border-radius: 99px; background: rgba(150, 100, 30, 0.16); }
  .counters { display: flex; flex-direction: column; gap: 5px; margin-top: 9px; font-size: 0.88em; font-weight: 700; line-height: 1.35; }
  .counters b { font-weight: 900; }
  .counters .weak b { color: var(--good); }
  .counters .strong b { color: var(--bad); }
  .etrait { display: flex; gap: 8px; align-items: flex-start; margin-top: 8px; padding: 7px 9px; border-radius: 11px; background: color-mix(in srgb, var(--tc) 18%, var(--panel-hi)); }
  .etrait > :global(.icon) { flex: none; width: 22px; height: 22px; color: var(--tc); }
  .etrait div { display: flex; flex-direction: column; gap: 1px; }
  .dmg { position: absolute; inset: 0; overflow: hidden; }

  /* =====================================================================
     Vue du héros : ne reste que ce qui sert au combat, aux mêmes places que sur la carte, loin du viseur
     ===================================================================== */
  .fpv :is(.waveanchor, .radialAnchor, .info, .targeting, .adapt, .puces), .fpv :global(.tp) { display: none !important; }
  .fpv:not(.doigt) .sys { display: none; }
  .fpv button > .kbd { opacity: 1; }
  .fpv .portrait, .fpv .thief { pointer-events: none; }
  .fpv:not(.doigt) .vague { left: auto; right: calc(var(--b) + var(--sar)); transform: none; align-items: flex-end; }
  .fpv:not(.doigt) .etat { top: 25%; }
  .fpv .portrait { width: 76px; height: 76px; }
  .fpv .ph { inset: 9px; }
  .fpv .banner { top: 17%; }
  .fpv .bt { font-size: clamp(30px, 4.2vw, 52px); }
  .fpv .offre { position: fixed; left: calc(var(--b) + 4px + var(--sal)); top: 24%; bottom: auto; grid-template-columns: min(250px, 44vw); }
  /* l'alerte au voleur garde sa place : les cartes de faveur descendent dessous */
  .hud.fpv:has(.thief) .offre { margin-top: 62px; }
  .fpv .bulle { left: 40px; }
  .frapper { position: absolute; right: calc(18px + var(--sar)); bottom: calc(22px + var(--sab)); width: 80px; height: 80px; display: grid; place-items: center; padding: 0; border: 0; border-radius: 50%; color: #fff3d0; background: url('/ui/sceau-rouge.webp') center / contain no-repeat; touch-action: none; filter: drop-shadow(0 4px 7px rgba(48, 26, 8, 0.5)); transition: transform 0.1s; }
  .frapper :global(.icon) { width: 38px; height: 38px; margin: 0; filter: drop-shadow(0 1.5px 1px rgba(60, 10, 0, 0.7)); }
  .frapper.pres { filter: drop-shadow(0 0 9px rgba(255, 210, 90, 0.95)) drop-shadow(0 4px 7px rgba(48, 26, 8, 0.5)); }
  .frapper:active { transform: scale(0.93); }
  /* éventail : distances au centre du sceau rouge, vers la gauche et vers le haut */
  .hud.doigt :is(.bas, .heros, .skills, .spells, .itemrow) { position: static; }
  .hud.doigt :is(.skill, .spell) { position: absolute; right: calc(58px + var(--dx) - var(--t) / 2 + var(--sar)); bottom: calc(62px + var(--dy) - var(--t) / 2 + var(--sab)); width: var(--t); height: var(--t); touch-action: none; }
  .doigt .skill { --t: 52px; }
  .doigt .skill:nth-child(1) { --dx: 90px; --dy: -18px; }
  .doigt .skill:nth-child(2) { --dx: 74px; --dy: 54px; }
  .doigt .skill:nth-child(3) { --dx: 8px; --dy: 91px; }
  .doigt .spell { --t: 50px; }
  .doigt .spell:nth-child(1) { --dx: 150px; --dy: 30px; }
  .doigt .spell:nth-child(2) { --dx: 128px; --dy: 98px; }
  .doigt .spell.item { --t: 44px; }
  .doigt .spell.item:nth-child(1) { --dx: 70px; --dy: 120px; }
  .doigt .spell.item:nth-child(2) { --dx: 12px; --dy: 152px; }
  .doigt .portrait { position: absolute; left: calc(var(--b) + 6px + var(--sal)); top: calc(62px + var(--sat)); width: 58px; height: 58px; }
  .doigt .etat { top: calc(134px + var(--sat)); }
  .doigt .bulle { left: calc(var(--b) + 76px + var(--sal)); top: calc(104px + var(--sat)); bottom: auto; border-radius: 5px 18px 18px 18px; transform-origin: 0 0; }
  .doigt .bulle::after { display: none; }
  .doigt .sceau { position: absolute; left: calc(var(--b) + 8px + var(--sal)); top: calc(134px + var(--sat)); bottom: auto; }
  .doigt .offre { top: calc(134px + var(--sat)); }
  @media (max-width: 640px) {
    .doigt .portrait { top: calc(58px + var(--sat)); width: 50px; height: 50px; }
    .doigt .etat, .doigt .sceau, .doigt .offre { top: calc(162px + var(--sat)); }
    .doigt .bulle { top: calc(162px + var(--sat)); left: auto; right: calc(var(--b) + 6px + var(--sar)); max-width: 48vw; border-radius: 18px 5px 18px 18px; transform-origin: 100% 0; }
  }

  /* retour prévu : après un coup d'œil à la carte, ou quand le héros se relève */
  .redescendre { position: absolute; top: calc(var(--b) + 66px + var(--sat)); left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 8px; margin: 0; padding: 6px 18px 8px 14px; white-space: nowrap; font: inherit; font-weight: 800; color: var(--ink); background: none; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 18px 22px / 7px 8px stretch; }
  button.redescendre { cursor: pointer; }
  button.redescendre .kbd { opacity: 1; }
  .redescendre :global(.icon) { width: 20px; height: 20px; margin: 0; }
  .debug { position: absolute; left: 50%; bottom: 6px; transform: translateX(-50%); background: rgba(48, 26, 8, 0.85); color: var(--on-dark); padding: 3px 10px; border-radius: 99px; font-family: monospace; font-size: 12px; }

  /* =====================================================================
     Tactile : tout ce qui se touche est en bas, sous les pouces (héros à gauche, sorts à droite)
     ===================================================================== */
  .hud.touch { --bb: 80px; --b: 8px; }
  .touch .res, .touch .vb { height: 44px; }
  .touch .r :global(.icon) { width: 36px; height: 36px; }
  .touch .r b, .touch .vn b { font-size: 1.35em; }
  .touch .vn :global(.icon) { width: 32px; height: 32px; }
  .touch .lancer { height: 36px; font-size: 1.08em; }
  .touch .lancer .kbd { display: none; }
  .touch .sys { gap: 9px; top: calc(var(--b) + var(--sat)); }
  .touch .sys .rond { width: 44px; height: 44px; }
  .touch .etat { top: calc(60px + var(--sat)); }
  .touch .puce span { display: none; }
  .touch .puce:not(.mut) { padding: 0 3px; }
  .touch .adapt:hover:not(.ouvert) .ax { display: none; }
  .touch .bas { left: calc(var(--b) + 4px + var(--sal)); right: calc(var(--b) + 2px + var(--sar)); justify-content: space-between; gap: 8px; }
  .touch .heros { gap: 12px; }
  .touch .portrait { width: 72px; height: 72px; }
  .touch .ph { inset: 9px; }
  .touch .lvl { width: 25px; height: 25px; font-size: 14px; }
  .touch .oeil { left: 48px; bottom: 48px; width: 36px; height: 36px; }
  .touch .oeil::before { content: ''; position: absolute; inset: -6px; }
  .touch .redescendre { top: calc(62px + var(--sat)); }
  .touch .skills { gap: 9px; }
  .touch .skill { width: 50px; height: 50px; }
  .touch .skill.locked { width: 36px; height: 36px; }
  .touch .skill.locked :global(.icon) { width: 24px; height: 24px; }
  .touch .spells { position: relative; gap: 10px; }
  .touch .spell { width: 58px; height: 58px; }
  .touch .itemrow { position: absolute; right: 0; bottom: calc(100% + 12px); margin: 0; gap: 9px; }
  .touch .spell.item { width: 46px; height: 46px; }
  .touch .cd { font-size: 18px; }
  .touch .players { top: calc(62px + var(--sat)); }
  .touch .pl { font-size: 0.82em; height: 30px; }
  .touch .ping { display: none; }
  .touch .targeting { bottom: calc(var(--bb) + 26px + var(--sab)); white-space: normal; max-width: calc(100vw - 24px); font-size: 0.92em; }
  .touch .chatwrap { bottom: calc(var(--bb) + 22px + var(--sab)); width: min(340px, calc(100vw - 16px)); }
  .touch .banner { top: 18%; }
  .touch .bossbar { top: calc(62px + var(--sat)); }
  .touch .bpic { width: 40px; height: 40px; }
  .touch .bname span:not(.pips) { font-size: 1.1em; }
  .touch .btrack { height: 15px; }
  /* barre de boss en haut : l'annonce descend d'un cran */
  .bossOn .banner { top: 27%; }
  .touch.bossOn .banner { top: 34%; }

  /* tiroir d'informations : au-dessus des commandes */
  .touch .info, .touch :global(.tp) { left: calc(var(--b) + 6px + var(--sal)); right: calc(var(--b) + 6px + var(--sar)); width: auto; max-width: none; bottom: calc(var(--bb) + 26px + var(--sab)); max-height: 38vh; overflow: auto; }
  .touch .info.hint { text-align: center; color: var(--muted); }
  .touch .sheet-top, .touch :global(.tp.sheet-top) { top: calc(120px + var(--sat)); bottom: auto; }

  /* portrait : le bandeau de vague passe sous les ressources, pistes et légendes disparaissent */
  @media (max-width: 640px) {
    .vague { top: calc(var(--b) + 50px + var(--sat)); left: auto; right: calc(var(--b) + var(--sar)); transform: none; align-items: flex-end; }
    .touch .vb { height: 40px; gap: 6px; padding-right: 16px; }
    .touch .pret .vb { padding-right: 4px; }
    .piste { display: none; }
    .touch .lancer { height: 32px; margin-left: 4px; }
    .touch .bossbar { top: calc(110px + var(--sat)); width: calc(100vw - 32px); }
    .touch .etat { max-width: 52vw; }
    .touch.bossOn .etat { top: calc(168px + var(--sat)); }
    .touch .players { top: calc(104px + var(--sat)); }
  }
  /* paysage sur téléphone : le tiroir passe sur le côté, entre le haut et le bas */
  @media (orientation: landscape) and (max-height: 560px) {
    .hud.touch { --bb: 72px; }
    .touch .info, .touch :global(.tp) { left: auto; width: min(320px, 42vw); top: calc(62px + var(--sat)); bottom: calc(var(--bb) + 18px + var(--sab)); max-height: none; }
    .touch .info.hint, .touch .info.tipsheet { top: auto; }
    .touch :global(.tp:not(.open)) { bottom: auto; }
    .touch .sheet-left, .touch :global(.tp.sheet-left) { left: calc(var(--b) + 6px + var(--sal)); right: auto; }
    .touch .info.sheet-left.hint, .touch .info.sheet-left.tipsheet { top: calc(62px + var(--sat)); bottom: auto; }
    .touch .players { right: auto; left: calc(var(--b) + var(--sal)); }
    .piste { width: 80px; }
  }
  /* très petits écrans */
  @media (max-width: 400px) {
    .touch .heros { gap: 9px; }
    .touch .skills { gap: 6px; }
    .touch .portrait { width: 64px; height: 64px; }
    .touch .skill { width: 44px; height: 44px; }
    .touch .skill.locked { width: 32px; height: 32px; }
    .touch .spells { gap: 8px; }
    .touch .spell { width: 52px; height: 52px; }
  }
  @media (max-width: 1000px) {
    .hud:not(.touch) .piste { display: none; }
  }
</style>
