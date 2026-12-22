<script lang="ts">
  import {
    CLASSES, DmgType, GATES, PASSIVE_SLOTS, RANK_DUR, RANK_POW, ROUTE_COUNT, ROUTE_TOTAL, SKILL_RANKS, SKILL_UNLOCK, STAT_LABEL, WILL_GATE, WILL_NODE,
    buildCost, classNodes, classOf, heroSkills, nextCost, nodeGate, nodeRemovable, nodeRoute, nodeStep, passiveSlots, routeNode, routePoints, slotNodes, wakeText,
    type TreeNode,
  } from '@dfend/shared';
  import Fenetre from './Fenetre.svelte';
  import HeroPicker from './HeroPicker.svelte';
  import Ico from './Ico.svelte';
  import { audio } from '../audio/Audio';
  import { canLearn, chooseWake, equipPassive, equipSkill, heroPage, heroPointsTotal, learn, loadout, pagePoints, playClass, resetPage, unlearn } from '../meta';
  import { net } from '../net/Net';
  import { heroName, progress, setHero, setSkin, ui } from '../state.svelte';
  import { CLASS_ICON, FEUILLAGE, nodeIcon, passiveIcon, skillIcon } from './classIcons';
  import { ICON } from './icons';
  import { typo } from './texte';

  /**
   * Arbre du héros : une page par classe, avec un vrai arbre (art/arbre.py) dont les branches portent les compétences.
   * Le feuillage d'une branche pousse avec les points qu'on y met, la sève dorée relie ce qui est appris.
   */
  let cls = $state(Math.max(0, progress.hero.cls));
  /** nœud montré, ou voie (100 + j) */
  let sel = $state(0);
  let apparence = $state(false);
  let rendre = $state(false);

  const c = $derived(CLASSES[cls]);
  const b = $derived(heroPage(cls));
  const nodes = $derived(classNodes(c));
  const total = $derived(heroPointsTotal());
  const left = $derived(pagePoints(cls));
  const known = $derived(!!classOf(b));
  const played = $derived(progress.hero.cls === cls && known);
  const feuille = $derived(FEUILLAGE[cls]);

  // ------------------------------------------------------------ dessin (même table que NOEUDS dans art/arbre.py, en % de l'image)
  const RATIO = 1.12;
  const COTE: [number, number][] = [[24, 61], [9.5, 46], [26, 38], [15, 18]];
  const CIME: [number, number][] = [[50, 47], [40, 30], [60, 30], [50, 10]];
  const mir = ([x, y]: [number, number]): [number, number] => [100 - x, y];
  const POS: [number, number][] = [[50, 85], ...COTE, ...CIME, ...COTE.map(mir), [50, 67]];
  const NOM_VOIE: [number, number][] = [[15, 74], [50, 59.4], [85, 74]];
  /** sève : le chemin du bois jusqu'à chaque nœud */
  const S_COTE: [number, number][][] = [[[50, 85], [49, 77], [45, 71], [37, 66], [24, 61]], [[24, 61], [20, 54.5], [13, 51.5], [9.5, 46]], [[24, 61], [18.5, 48], [22.5, 42.5], [26, 38]], [[24, 61], [18.5, 47], [19, 31], [15, 18]]];
  const S_CIME: [number, number][][] = [[[50, 85], [50, 67], [51, 55], [50, 47]], [[50, 47], [49.5, 40], [45.5, 36], [40, 30]], [[50, 47], [50.5, 40], [54.5, 36], [60, 30]], [[50, 47], [51, 31], [50, 20], [50, 10]]];
  const SEVE = [[], ...S_COTE, ...S_CIME, ...S_COTE.map((l) => l.map(mir)), [[50, 85], [50, 67]] as [number, number][]].map((l) => courbe(l as [number, number][]));
  function courbe(l: [number, number][]) {
    if (l.length < 2) return '';
    const P = (i: number) => l[Math.max(0, Math.min(l.length - 1, i))];
    const f = (x: number, y: number) => `${x.toFixed(2)} ${(y * RATIO).toFixed(2)}`;
    let d = `M${f(...l[0])}`;
    for (let i = 0; i < l.length - 1; i++) {
      const [a, p, q, z] = [P(i - 1), P(i), P(i + 1), P(i + 2)];
      d += `C${f(p[0] + (q[0] - a[0]) / 6, p[1] + (q[1] - a[1]) / 6)} ${f(q[0] - (z[0] - p[0]) / 6, q[1] - (z[1] - p[1]) / 6)} ${f(...q)}`;
    }
    return d;
  }
  /** taille du feuillage de chaque voie : nu, puis il s'étoffe jusqu'à la voie accomplie */
  const pousse = $derived(c.routes.map((_, j) => { const n = routePoints(b, j); return n ? 0.55 + (0.45 * n) / ROUTE_TOTAL : 0; }));

  // ------------------------------------------------------------ nœuds
  const nom = (n: TreeNode) => (n.kind === 'skill' ? n.skill.name : n.name);
  const icone = (n: TreeNode) => (n.kind === 'skill' ? skillIcon(n.skill) : n.kind === 'passive' ? passiveIcon(n) : { k: 'heart', fb: ICON.heart });
  const genre = (n: TreeNode) => (n.kind === 'passive' ? 'Passif' : n.kind === 'will' ? 'Au cœur de l’arbre' : ['Maîtrise de la classe', 'Technique', 'Ultime'][n.slot]);
  const slots = $derived(slotNodes(b));
  const equipe = $derived((i: number) => slots.includes(i) || b.pas.includes(i));
  const etat = $derived((i: number) => (b.r[i] > 0 ? 'appris' : canLearn(cls, i) ? 'pret' : nodeGate(b, i) === 0 && known ? 'ouvert' : i === 0 ? 'pret' : 'ferme'));

  const voie = $derived(sel >= 100 ? sel - 100 : -1);
  const node = $derived(nodes[Math.min(sel, WILL_NODE)]);
  const rang = $derived(sel < 100 ? b.r[sel] : 0);
  const cout = $derived(sel < 100 ? nextCost(b, sel) : 0);
  const manque = $derived(sel < 100 ? nodeGate(b, sel) : 0);
  const CHIFFRE = ['I', 'II', 'III'];
  const pct = (v: number) => `${Math.round(v * 100)} %`;
  const points = (n: number) => `${n} point${n > 1 ? 's' : ''}`;
  const rangs = $derived(node.kind === 'skill'
    ? [node.skill.wake ? 'La compétence' : '', `+${pct(RANK_POW)} de puissance, +${pct(RANK_DUR)} de durée`, `De nouveau +${pct(RANK_POW)}, et un éveil au choix`]
    : []);
  const verbe = $derived(node.kind !== 'skill' ? 'Apprendre' : rang === 0 ? (sel === 0 ? `Devenir ${c.name}` : 'Apprendre') : rang === 2 ? 'Éveiller' : 'Renforcer');
  const pourquoi = $derived.by(() => {
    if (sel >= 100 || !cout) return '';
    if (manque > 0) {
      if (sel === 0) return '';
      if (!known) return `Apprenez d’abord « ${nom(nodes[0])} », au pied de l’arbre.`;
      return sel === WILL_NODE ? `S’ouvre avec ${WILL_GATE} points dans l’arbre : encore ${manque}.` : `S’ouvre avec ${GATES[nodeStep(sel)]} points plus bas dans la voie : encore ${manque}.`;
    }
    return left < cout ? (total ? 'Plus assez de points sur cette page. Rendez-en ailleurs, ou gagnez-en dans l’histoire.' : 'Les points se gagnent en terminant les niveaux de l’histoire.') : '';
  });
  const statLine = $derived(`${c.hp} PV, dégâts ${c.dmgType === DmgType.Magic ? 'magiques' : 'physiques'} ${c.dmg[0]} à ${c.dmg[1]}, ${c.range ? `portée ${String(c.range).replace('.', ',')}` : 'au contact'}, armure ${pct(c.armor)}`);
  const du = $derived(/^[ÉA]/.test(c.name) ? 'de l’' : 'du ');
  const don = (j: number, n: number) => c.routes[j].gift.map(([s, per]) => STAT_LABEL[s](per * n)).join(', ');

  // ------------------------------------------------------------ actions
  function sync() {
    // dans un salon : le serveur doit connaître le nouvel arbre
    if (ui.room && !ui.room.inGame) net.send({ t: 'meta', ...loadout() });
  }
  function page(k: number) {
    if (k === cls && !apparence) return;
    audio.play('click');
    cls = k; sel = 0; rendre = false; apparence = false;
  }
  function voir(i: number) {
    audio.play('click');
    sel = i; apparence = false;
  }
  function apprendre() {
    const premier = !known;
    if (!learn(cls, sel)) { audio.play('deny'); return; }
    audio.play(premier || b.r[sel] >= SKILL_RANKS || nodeStep(sel) === 3 ? 'levelup' : 'upgrade');
    sync();
  }
  function reprendre() {
    if (!unlearn(cls, sel)) { audio.play('deny'); return; }
    audio.play('sell');
    sync();
  }
  function eveil(k: 0 | 1) { audio.play('click'); chooseWake(cls, sel, k); sync(); }
  function equiper(at = -1) {
    if (node.kind === 'skill' && node.slot) equipSkill(cls, node.slot, nodeRoute(sel));
    else equipPassive(cls, sel, at >= 0 ? at : b.pas.length);
    audio.play('build');
    sync();
  }
  function jouer() { if (playClass(cls)) { audio.play('levelup'); sync(); } }
  function vider() {
    if (!rendre) { rendre = true; setTimeout(() => (rendre = false), 2500); return; }
    rendre = false;
    resetPage(cls);
    sel = 0;
    audio.play('sell');
    sync();
  }
  function peau(h: typeof ui.hero) {
    setHero(h);
    if (ui.room && !ui.room.inGame) net.send({ t: 'hero', hero: h, skin: ui.skin });
  }
  function teint(k: number) {
    setSkin(k);
    if (ui.room && !ui.room.inGame) net.send({ t: 'hero', hero: ui.hero, skin: ui.skin });
  }
</script>

<Fenetre titre="Arbre du héros" largeur="1240px" haute>
  {#snippet droite()}
    <button class="moi" class:on={apparence} onclick={() => (apparence = !apparence)} title="Changer d’apparence" aria-label="Changer d’apparence">
      {#if ui.portraits[ui.hero]}<img src={ui.portraits[ui.hero]} alt="" />{/if}<span>{heroName()}</span>
    </button>
    <span class="bourse pts" title="Points libres sur cette page. Vous en avez gagné {total} dans l’histoire, et chaque classe dispose de tous vos points."><Ico k="up" fb={ICON.up} />{left}<small>sur {total}</small></span>
  {/snippet}

  <div class="page" style="--cf:{feuille}">
    <!-- marque-pages : une classe, une page -->
    <div class="marques" role="tablist" aria-label="Classes">
      {#each CLASSES as k, i}
        {@const n = buildCost(heroPage(i))}
        <button role="tab" aria-selected={cls === i} class:on={cls === i} style="--cf:{FEUILLAGE[i]}" onclick={() => page(i)} title="{k.name}, {k.role.toLowerCase()}{n ? ` (${points(n)})` : ''}">
          <i>{@html nodeIcon(CLASS_ICON[i])}</i><b>{k.name}</b>
          {#if progress.hero.cls === i}<em aria-label="Classe jouée">{@html ICON.check}</em>{/if}
        </button>
      {/each}
    </div>

    <div class="cadre">
      <div class="arbre">
        {#each [['cote', 0], ['cote', 2], ['cime', 1]] as [img, j] (j)}
          <span class="feuilles {img}" class:droite={j === 2} class:nue={!pousse[j as number]} style="--k:{pousse[j as number]}"></span>
        {/each}
        <img class="bois" src="/ui/arbre-bois.webp" alt="" draggable="false" />
        <svg viewBox="0 0 100 112" aria-hidden="true">
          {#each SEVE as d, i}{#if d}<path {d} pathLength="1" class:monte={b.r[i] > 0}></path>{/if}{/each}
        </svg>
        {#each NOM_VOIE as [x, y], j}
          {@const n = routePoints(b, j)}
          <button class="voie" class:on={voie === j} class:pleine={n >= ROUTE_TOTAL} style="--x:{x}%;--y:{y}%;--col:{16.5 + 33.5 * j}%" onclick={() => voir(100 + j)} aria-label="Voie : {c.routes[j].name}">{c.routes[j].name}</button>
        {/each}
        {#each nodes as n, i}
          {@const r = b.r[i]}
          {@const ic = icone(n)}
          <button class="noeud {n.kind} {etat(i)}" class:ult={n.kind === 'skill' && n.slot === 2} class:pied={i === 0} class:on={sel === i} class:eveille={n.kind === 'skill' && r >= SKILL_RANKS}
            style="left:{POS[i][0]}%;top:{POS[i][1]}%" onclick={() => voir(i)} aria-label="{nom(n)}, {genre(n).toLowerCase()}{r ? `, rang ${r}` : ''}">
            <span class="rondin"><Ico k={ic.k} fb={ic.fb} /></span>
            {#if equipe(i) && r > 0}<span class="cachet" title="Équipé">{@html ICON.check}</span>{/if}
            {#if n.costs.length > 1}<span class="rangs">{#each n.costs as _, k}<i class:plein={k < r}></i>{/each}</span>{/if}
            <span class="nom">{n.kind === 'skill' ? n.skill.short : nom(n)}</span>
          </button>
        {/each}
      </div>
    </div>

    <!-- la page d'en face : ce qu'on regarde -->
    <section class="note" aria-live="polite">
      {#if apparence}
        <h3>Apparence</h3>
        <p class="kind">Elle ne change rien à ses pouvoirs.</p>
        <HeroPicker value={ui.hero} onpick={peau} skin={ui.skin} onskin={teint} />
      {:else if voie >= 0}
        {@const r = c.routes[voie]}
        {@const n = routePoints(b, voie)}
        <h3>{r.name}</h3>
        <p class="kind">Voie {du}{c.name}, {points(n)} sur {ROUTE_TOTAL}</p>
        <p>{typo(r.desc)}</p>
        <div class="don">
          <b>Don de la voie</b>
          <span>{typo(`Chaque point dépensé ici renforce le héros : ${don(voie, 1)}.`)}</span>
          {#if n && n < ROUTE_TOTAL}<span class="fort">{typo(`Pour l’instant : ${don(voie, n)}.`)}</span>{/if}
          <span class:fort={n >= ROUTE_TOTAL}>{typo(`Voie accomplie : ${don(voie, ROUTE_TOTAL)}.`)}</span>
        </div>
      {:else}
        <header>
          <span class="grand"><Ico k={icone(node).k} fb={icone(node).fb} /></span>
          <div>
            <h3>{nom(node)}</h3>
            <p class="kind">{genre(node)}{nodeRoute(sel) >= 0 ? `, voie ${c.routes[nodeRoute(sel)].name}` : ''}</p>
          </div>
        </header>
        {#if sel === 0}<p class="devise">{c.desc}</p><p class="petit">{typo(`${c.name} : ${statLine}.`)}</p>{/if}
        <p>{typo(node.kind === 'skill' ? node.skill.desc : node.desc)}</p>
        {#if node.kind === 'skill'}
          <p class="petit">Recharge {node.skill.cd} s. {node.slot ? `Se débloque au niveau ${SKILL_UNLOCK[node.slot]} du héros, en partie.` : 'Disponible dès le début de la partie.'}</p>
          <ol class="echelle">
            {#each rangs as t, k}<li class:plein={k < rang} class:suivant={k === rang}><i>{CHIFFRE[k]}</i>{typo(t)}</li>{/each}
          </ol>
          {#if node.skill.wake}
            <div class="eveils" role="radiogroup" aria-label="Éveil">
              {#each node.skill.wake as w, k}
                <button role="radio" aria-checked={rang >= SKILL_RANKS && b.ev[sel] === k} class:on={rang >= SKILL_RANKS && b.ev[sel] === k} disabled={rang < SKILL_RANKS} onclick={() => eveil(k as 0 | 1)}>
                  <b>{w.name}</b><span>{typo(wakeText(w))}</span>
                </button>
              {/each}
            </div>
          {/if}
        {/if}
      {/if}
    </section>

    {#if !apparence && voie < 0}
      <div class="actes">
        {#if pourquoi}<p class="petit raison">{pourquoi}</p>{/if}
        <div class="btns">
          {#if cout && !manque}
            <button class="btn gold" disabled={!canLearn(cls, sel)} onclick={apprendre}>{verbe}, {points(cout)}</button>
          {/if}
          {#if rang > 0 && sel !== 0 && node.kind !== 'will' && !equipe(sel)}
            {#if node.kind === 'passive' && b.pas.length >= passiveSlots(b)}
              <span class="remplace">Remplacer
                {#each b.pas as p, at}<button class="mini" onclick={() => equiper(at)} title="Remplacer {nom(nodes[p])}" aria-label="Remplacer {nom(nodes[p])}"><Ico k={icone(nodes[p]).k} fb={icone(nodes[p]).fb} /></button>{/each}
              </span>
            {:else}<button class="btn" class:gold={!cout || left < cout} onclick={() => equiper()}>Équiper</button>{/if}
          {/if}
          {#if nodeRemovable(b, sel)}<button class="btn small" onclick={reprendre}>Rendre {points(node.costs[rang - 1])}</button>{/if}
        </div>
      </div>
    {/if}

    <!-- ce que le héros emporte -->
    <div class="combat">
      <div class="ct"><b>Au combat</b>
        {#if known && !played}<button class="btn small gold" onclick={jouer}>Jouer {c.name}</button>
        {:else if known}<button class="btn small ghost" class:red={rendre} onclick={vider}>{rendre ? 'Tout rendre ?' : `Rendre les ${points(buildCost(b))}`}</button>{/if}
      </div>
      <div class="sac">
        {#each heroSkills(b) as s, k}
          {@const i = slots[k]}
          {@const ic = skillIcon(s)}
          <button class="case" class:ult={k === 2} disabled={i < 0} onclick={() => voir(i)} title="{s.name}{i < 0 ? ' (compétence de l’Aventurier, en attendant mieux)' : ''}">
            <span class="ci"><Ico k={ic.k} fb={ic.fb} /></span><span class="cn">{s.short}</span>
          </button>
        {/each}
        <i class="sep"></i>
        {#each Array.from({ length: PASSIVE_SLOTS + 1 }, (_, k) => k) as k}
          {@const i = b.pas[k] ?? -1}
          {#if k < passiveSlots(b)}
            <button class="case p" disabled={i < 0} onclick={() => voir(i)} title={i >= 0 ? `${nom(nodes[i])} : ${(nodes[i] as { desc: string }).desc}` : 'Emplacement de passif libre'}>
              <span class="ci">{#if i >= 0}<Ico k={icone(nodes[i]).k} fb={icone(nodes[i]).fb} />{/if}</span><span class="cn">{i >= 0 ? nom(nodes[i]) : 'Libre'}</span>
            </button>
          {:else}
            <button class="case p clos" onclick={() => voir(WILL_NODE)} title="Quatrième passif : s’ouvre avec la Volonté"><span class="ci">{@html ICON.lock}</span><span class="cn">Volonté</span></button>
          {/if}
        {/each}
      </div>
    </div>
  </div>
</Fenetre>

<style>
  .page { flex: 1; min-height: 0; display: grid; gap: 4px 18px; grid-template: 'marques cadre note' minmax(0, 1fr) 'marques cadre actes' auto 'marques cadre combat' auto / 164px minmax(0, 1.42fr) minmax(300px, 1fr); }

  /* ---- marque-pages : rubans de tissu glissés entre les pages ---- */
  .marques { grid-area: marques; display: flex; flex-direction: column; gap: 9px; padding-top: 8px; margin-left: -14px; }
  .marques button { position: relative; display: flex; align-items: center; gap: 8px; width: 91%; min-height: 50px; padding: 4px 18px 5px 12px; border: 0; cursor: pointer; font: inherit; text-align: left; color: #fff6df;
    background: linear-gradient(180deg, rgba(255, 246, 220, 0.24), transparent 34%, rgba(50, 20, 4, 0.22)), color-mix(in srgb, var(--cf) 84%, #4a2a10);
    clip-path: polygon(0 0, 100% 0, calc(100% - 14px) 50%, 100% 100%, 0 100%); filter: saturate(0.75) brightness(0.94); transition: width 0.18s, filter 0.18s; }
  .marques button:hover { filter: none; width: 95%; }
  .marques button.on { width: 104%; filter: none; }
  .marques i { flex: none; width: 26px; height: 26px; display: grid; place-items: center; }
  .marques i :global(.icon) { width: 25px; height: 25px; margin: 0; }
  .marques b { flex: 1; min-width: 0; font-family: var(--font-display); font-weight: 400; font-size: 1em; text-shadow: 0 1.5px 1px rgba(50, 20, 4, 0.55); }
  .marques em { position: absolute; right: 18px; top: 4px; width: 17px; height: 17px; display: grid; place-items: center; border-radius: 50%; background: #fff3cf; color: #5b3212; }
  .marques em :global(.icon) { width: 11px; height: 11px; stroke-width: 4; margin: 0; }

  /* ---- l'arbre ---- */
  .cadre { grid-area: cadre; min-height: 0; min-width: 0; display: grid; place-items: center; container-type: size; }
  .arbre { position: relative; width: min(100cqw, calc(100cqh / 1.12)); aspect-ratio: 1 / 1.12; container-type: inline-size; }
  .bois { position: absolute; inset: 0; width: 100%; height: 100%; user-select: none; pointer-events: none; -webkit-mask: linear-gradient(#000 98.1%, transparent 98.7%); mask: linear-gradient(#000 98.1%, transparent 98.7%); }
  .feuilles { --img: url('/ui/arbre-feuilles-cime.webp'); position: absolute; inset: 0; background: var(--img) 0 0 / 100% 100%, var(--cf); background-blend-mode: multiply; -webkit-mask: var(--img) 0 0 / 100% 100%; mask: var(--img) 0 0 / 100% 100%;
    transform-origin: 50% 46%; transform: scale(var(--k)); transition: transform 0.7s cubic-bezier(0.2, 1.5, 0.4, 1), opacity 0.3s; pointer-events: none; }
  .feuilles.cote { --img: url('/ui/arbre-feuilles-cote.webp'); transform-origin: 21% 48%; }
  .feuilles.droite { transform: scale(calc(var(--k) * -1), var(--k)); transform-origin: 50% 48%; }
  .feuilles.nue { opacity: 0; }
  svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; overflow: visible; }
  path { fill: none; stroke: #ffd34d; stroke-width: 1.1; stroke-linecap: round; stroke-dasharray: 1; stroke-dashoffset: 1; opacity: 0; filter: drop-shadow(0 0 1.2px #ffb01f) drop-shadow(0 0 0.3px #fff3bd); transition: stroke-dashoffset 0.8s ease-out, opacity 0.15s; }
  path.monte { stroke-dashoffset: 0; opacity: 0.95; }

  .voie { position: absolute; left: var(--x); top: var(--y); transform: translate(-50%, -50%); padding: 2px 9px 4px; border: 0 solid transparent; border-image: url('/ui/etiquette-kraft.webp') 60 fill / 13px 15px / 4px 5px stretch; cursor: pointer; color: var(--ink);
    font-family: var(--font-display); font-weight: 400; font-size: clamp(12px, 2.7cqw, 17px); line-height: 1.05; white-space: nowrap; }
  .voie:hover, .voie.on { filter: brightness(1.12); }
  .voie.on { text-decoration: underline; text-underline-offset: 3px; }
  .voie.pleine { border-image-source: url('/ui/bouton-or.webp'); border-image-slice: 34 38 fill; color: var(--gold-ink); }

  .noeud { --t: clamp(44px, 11.6cqw, 74px); position: absolute; width: var(--t); height: var(--t); transform: translate(-50%, -50%); padding: 0; border: 0; background: none; cursor: pointer; color: var(--ink); font: inherit; }
  .noeud.passive, .noeud.will { --t: clamp(40px, 9.4cqw, 60px); }
  .noeud.ult, .noeud.pied { --t: clamp(52px, 14cqw, 88px); }
  .rondin { position: absolute; inset: 0; display: grid; place-items: center; border-radius: 50%; background: radial-gradient(circle at 50% 30%, #fff6dc, #e2c48c 75%); box-shadow: 0 0 0 2.5px #f8e6b8, 0 0 0 4.5px #7a4c22, 0 5px 9px rgba(48, 26, 8, 0.45); transition: transform 0.15s; overflow: hidden; }
  .rondin :global(.icon) { width: 100%; height: 100%; margin: 0; vertical-align: 0; }
  .rondin :global(svg.icon) { width: 58%; height: 58%; }
  .noeud:hover .rondin { transform: scale(1.06); }
  .noeud.appris .rondin { box-shadow: 0 0 0 3px #ffd45c, 0 0 0 5px #a5630f, 0 5px 9px rgba(48, 26, 8, 0.5); }
  .noeud.eveille .rondin { box-shadow: 0 0 0 3.5px #ffe07a, 0 0 0 5.5px #a5630f, 0 0 16px 6px rgba(255, 196, 40, 0.75); }
  .noeud.ferme .rondin { background: #dcc294; }
  .noeud.ferme .rondin :global(.icon) { filter: grayscale(0.85) sepia(0.35) brightness(1.05); opacity: 0.5; }
  .noeud.ouvert .rondin :global(.icon), .noeud.pret .rondin :global(.icon) { filter: saturate(0.6) brightness(1.04); opacity: 0.86; }
  /* sceau d'ultime : le médaillon repose sur un soleil de cire */
  .noeud.ult::before { content: ''; position: absolute; inset: -17%; background: url('/ui/sceau-ocre.webp') center / contain no-repeat; filter: drop-shadow(0 3px 4px rgba(48, 26, 8, 0.4)); }
  .noeud.ult.ferme::before { background-image: url('/ui/sceau-gris.webp'); }
  .noeud.pret::after { content: ''; position: absolute; inset: -7px; border-radius: 50%; border: 2.5px solid #f0a81c; animation: bat 1.7s ease-in-out infinite; pointer-events: none; }
  .noeud.ult.pret::after { inset: -17%; }
  @keyframes bat { 0%, 100% { transform: scale(0.96); opacity: 0.95; } 50% { transform: scale(1.1); opacity: 0.25; } }
  .noeud.on .rondin { outline: 3px solid #fff8e2; outline-offset: 5px; }
  .cachet { position: absolute; right: -9%; top: -9%; width: max(17px, 34%); aspect-ratio: 1; display: grid; place-items: center; background: url('/ui/sceau-rouge.webp') center / contain no-repeat; color: #fff2d8; z-index: 1; }
  .cachet :global(.icon) { width: 50%; height: 50%; stroke-width: 4; margin: 0; }
  .rangs { position: absolute; left: 50%; bottom: -5px; transform: translateX(-50%); display: flex; gap: 2px; padding: 2px 4px; border-radius: 9px; background: #6b421e; z-index: 1; }
  .rangs i { width: 8px; height: 8px; border-radius: 50%; background: #3f240e; box-shadow: inset 0 1px 1px rgba(0, 0, 0, 0.5); }
  .rangs i.plein { background: radial-gradient(circle at 40% 30%, #fff0b0, #f5b52e 65%); box-shadow: none; }
  .nom { position: absolute; left: 50%; top: calc(100% + 7px); transform: translateX(-50%); padding: 0 7px 1px; border-radius: 7px; background: rgba(253, 243, 217, 0.94); box-shadow: 0 1px 3px rgba(48, 26, 8, 0.35); font-weight: 900; font-size: clamp(11px, 2.05cqw, 13px); line-height: 1.35; white-space: nowrap; }
  .noeud.passive .nom, .noeud.will .nom { top: calc(100% + 5px); }
  .noeud.ferme .nom { color: var(--faint); }

  /* ---- la note ---- */
  .note { grid-area: note; min-height: 0; overflow: auto; display: flex; flex-direction: column; gap: 7px; padding: 6px 6px 6px 2px; scrollbar-width: thin; scrollbar-color: #a87b42 transparent; }
  .note p { margin: 0; font-weight: 700; line-height: 1.38; }
  .note header { display: flex; align-items: center; gap: 12px; }
  .grand { flex: none; width: 62px; height: 62px; display: grid; place-items: center; border-radius: 50%; overflow: hidden; background: var(--page); box-shadow: var(--cadre); }
  .grand :global(.icon) { width: 100%; height: 100%; margin: 0; }
  .grand :global(svg.icon) { width: 60%; height: 60%; }
  .note h3 { margin: 0; font-size: 1.6em; line-height: 1.02; color: var(--ink); }
  .note .kind { color: color-mix(in srgb, var(--cf) 62%, #3a1c06); font-weight: 900; font-size: 0.92em; }
  .devise { font-style: italic; color: var(--muted); }
  .petit { font-size: 0.86em; color: var(--muted); }
  .don { display: flex; flex-direction: column; gap: 4px; padding: 10px 12px; border-radius: 12px; background: rgba(150, 100, 45, 0.13); font-weight: 700; }
  .fort { font-weight: 900; }
  .echelle { list-style: none; margin: 2px 0 0; padding: 0; display: flex; flex-direction: column; gap: 3px; font-weight: 700; font-size: 0.92em; color: var(--muted); }
  .echelle li { display: flex; align-items: center; gap: 8px; }
  .echelle i { flex: none; width: 27px; height: 27px; display: grid; place-items: center; font-style: normal; font-family: var(--font-display); font-size: 0.86em; color: #f7ecd2; background: url('/ui/sceau-gris.webp') center / contain no-repeat; }
  .echelle .plein { color: var(--text); }
  .echelle .plein i { background-image: url('/ui/sceau-ocre.webp'); }
  .echelle .suivant { color: var(--text); font-weight: 900; }
  .eveils { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 3px; }
  .eveils button { display: flex; flex-direction: column; gap: 2px; padding: 8px 10px 9px; text-align: left; font: inherit; color: var(--text); cursor: pointer; border: 2px dashed #b98f55; border-radius: 12px; background: rgba(255, 248, 226, 0.55); }
  .eveils button:not(:disabled):hover { background: #fffaea; }
  .eveils button.on { border: 2px solid #c97f1c; background: linear-gradient(180deg, #fff3c8, #ffe59c); box-shadow: 0 2px 6px rgba(120, 70, 10, 0.3); }
  .eveils button:disabled { cursor: default; color: var(--muted); }
  .eveils b { font-family: var(--font-display); font-weight: 400; font-size: 1.05em; }
  .eveils span { font-weight: 700; font-size: 0.84em; line-height: 1.3; }

  .actes { grid-area: actes; padding: 4px 4px 8px; display: flex; flex-direction: column; gap: 6px; }
  .actes p { margin: 0; font-weight: 800; }
  .btns { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
  .remplace { display: inline-flex; align-items: center; gap: 6px; font-weight: 800; font-size: 0.9em; }
  .mini { width: 38px; height: 38px; padding: 0; border: 0; border-radius: 50%; overflow: hidden; cursor: pointer; background: var(--page); box-shadow: 0 0 0 2px #7a4c22; }
  .mini:hover { box-shadow: 0 0 0 3px #f0a81c; }
  .mini :global(.icon) { width: 100%; height: 100%; margin: 0; }

  /* ---- au combat ---- */
  .combat { grid-area: combat; padding: 9px 4px 2px; background: url('/ui/trait.webp') 50% 0 / 100% 9px no-repeat; }
  .ct { display: flex; align-items: center; justify-content: space-between; min-height: 36px; }
  .ct b { font-family: var(--font-display); font-weight: 400; font-size: 1.15em; }
  .sac { display: flex; align-items: flex-start; gap: 5px; }
  .case { flex: 1 1 0; min-width: 0; padding: 2px 0; border: 0; background: none; font: inherit; color: var(--text); cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 4px; }
  .case:disabled { cursor: default; }
  .ci { width: 46px; height: 46px; display: grid; place-items: center; border-radius: 13px; overflow: hidden; background: var(--page); box-shadow: 0 0 0 2px #7a4c22, 0 3px 5px rgba(48, 26, 8, 0.35); }
  .ci :global(.icon) { width: 100%; height: 100%; margin: 0; }
  .ci :global(svg.icon) { width: 55%; height: 55%; }
  .case.ult .ci { box-shadow: 0 0 0 2.5px #d8931c, 0 3px 5px rgba(48, 26, 8, 0.35); }
  .case.p .ci { width: 38px; height: 38px; margin-top: 4px; border-radius: 50%; }
  .case:disabled .ci { opacity: 0.7; }
  .case.p:disabled .ci { background: rgba(122, 76, 34, 0.16); box-shadow: inset 0 2px 4px rgba(80, 44, 14, 0.4); opacity: 1; }
  .case.clos .ci { background: rgba(122, 76, 34, 0.3); color: #7a4c22; box-shadow: none; }
  .cn { width: 100%; font-weight: 800; font-size: 11px; line-height: 1.1; text-align: center; color: var(--muted); overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
  .sep { flex: none; width: 2px; height: 44px; border-radius: 2px; background: var(--ink-soft); }

  .moi { display: inline-flex; align-items: center; gap: 8px; padding: 0 10px 0 0; border: 0; background: none; font: inherit; font-weight: 900; color: var(--ink); cursor: pointer; border-radius: 99px; }
  .moi:hover, .moi.on { background: rgba(255, 246, 220, 0.75); }
  .moi img { width: 42px; height: 42px; border-radius: 50%; background: var(--page); box-shadow: var(--cadre); margin: 4px; }

  /* tablette et petite fenêtre : les marque-pages passent au-dessus */
  @media (max-width: 1000px) {
    .page { grid-template: 'marques marques' auto 'cadre note' minmax(0, 1fr) 'cadre actes' auto 'cadre combat' auto / minmax(0, 1fr) minmax(280px, 0.9fr); }
    .marques { flex-direction: row; gap: 5px; margin: -8px 0 0; padding: 0; }
    .marques button, .marques button.on, .marques button:hover { flex: 1 1 0; width: auto; min-width: 0; min-height: 44px; padding: 3px 4px 13px; justify-content: center; clip-path: polygon(0 0, 100% 0, 100% 100%, 50% calc(100% - 9px), 0 100%); }
    .marques button.on { flex: 1.9 1 0; padding-bottom: 18px; }
    .marques button b { display: none; }
    .marques button.on b { display: block; flex: none; }
    .marques em { display: none; }
  }
  /* téléphone debout : l'arbre en entier, l'équipement, puis la note */
  @media (max-width: 640px) {
    .page { flex: none; display: flex; flex-direction: column; gap: 6px; }
    .cadre { flex: none; container-type: inline-size; }
    .arbre { width: 100cqw; margin-bottom: 34px; }
    .noeud.passive .nom { display: none; }
    /* le nom des voies passe sous l'arbre, chacun sous sa branche */
    .voie { left: var(--col); top: calc(100% + 17px); font-size: 14px; padding: 7px 8px 9px; }
    .marques button.on { flex: 2.6 1 0; }
    .note { overflow: visible; padding: 4px; }
    .note { order: 1; }
    .combat { order: 2; padding-bottom: 4px; }
    .actes { order: 3; position: sticky; bottom: -12px; margin: 0 -6px -12px; padding: 16px 10px 12px; background: linear-gradient(180deg, rgba(243, 226, 186, 0), #f3e2ba 16px); box-shadow: 0 14px 0 #f3e2ba; z-index: 3; }
    .moi span { display: none; }
    .eveils { grid-template-columns: 1fr; }
    .ci { width: 42px; height: 42px; }
    .case.p .ci { width: 35px; height: 35px; }
  }
  /* téléphone couché : l'arbre à gauche garde sa taille, on le fait défiler */
  @media (max-height: 520px) and (min-width: 641px) {
    .page { flex: none; display: grid; grid-template: 'cadre marques' auto 'cadre note' auto 'cadre combat' auto 'cadre actes' auto / minmax(0, 0.92fr) minmax(0, 1fr); align-content: start; }
    /* l'arbre défile jusqu'à son pied, puis reste en place */
    .cadre { container-type: inline-size; align-self: start; position: sticky; top: calc(100dvh - 164px - 49vw); }
    .arbre { width: 100cqw; margin-bottom: 34px; }
    .voie { left: var(--col); top: calc(100% + 17px); font-size: 14px; padding: 7px 8px 9px; }
    .note { overflow: visible; }
    .noeud.passive .nom { display: none; }
    .actes { position: sticky; bottom: -12px; padding: 16px 4px 12px; background: linear-gradient(180deg, rgba(243, 226, 186, 0), #f3e2ba 16px); box-shadow: 0 14px 0 #f3e2ba; z-index: 3; }
  }
  @media (prefers-reduced-motion: reduce) { .noeud.pret::after { animation: none; } .feuilles, path { transition: none; } }
</style>
