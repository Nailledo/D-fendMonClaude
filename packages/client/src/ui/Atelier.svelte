<script lang="ts">
  import Fenetre from './Fenetre.svelte';
  import Ico from './Ico.svelte';
  import SpellPicker from './SpellPicker.svelte';
  import { ITEMS, ITEM_MAX, RANK_COST, TREE, TREE_RANKS, treeCost } from '@dfend/shared';
  import { audio } from '../audio/Audio';
  import { availableStars, buyItem, buyRank, canBuyItem, doctrine, earnedStars, loadout, rank, resetTree, setDoctrine, stock } from '../meta';
  import { net } from '../net/Net';
  import { progress, toast, ui } from '../state.svelte';
  import { nodeIcon } from './classIcons';
  import { BRANCH_ICON, ICON, ITEM_ICON } from './icons';
  import { typo } from './texte';

  /**
   * Atelier : une bannière par corps d'armée. Chaque rang acquis teint un peu plus la toile ; aux rangs 3 et 5,
   * on choisit entre deux doctrines (changement libre).
   */
  let tab = $state<'tree' | 'shop' | 'spells'>('tree');
  /** étoffe de chaque bannière, et emblèmes de ses rangs (doctrines : les deux) */
  const TOILE = ['#5f8c38', '#ab452c', '#8d4f68', '#c56f26', '#4b7f70', '#cf9726', '#7a5233'];
  const EMBLEME: (string | [string, string])[][] = [
    ['strike', 'eye', ['fast', 'orb'], 'up', ['trophy', 'target']],
    ['heart', 'shield', ['regrow', 'potion'], 'strike', ['helmet', 'bulwark']],
    ['book', 'target', ['fast', 'snow'], 'orb', ['eye', 'strike']],
    ['bomb', 'weight', ['target', 'horn'], 'gear', ['cannon', 'fast']],
    ['pick', 'tent', ['bag', 'eye'], 'flag', ['gear', 'gift']],
    ['bag', 'book', ['meteor', 'gift'], 'heart', ['crown', 'shield']],
    ['helmet', 'meteor', ['users', 'heart'], 'target', ['trophy', 'orb']],
  ];
  const embleme = (b: number, k: number) => { const e = EMBLEME[b][k]; return nodeIcon(typeof e === 'string' ? e : e[doctrine(b, k) ? 1 : 0]); };

  let sel = $state<[number, number]>([0, Math.min(rank(0), TREE_RANKS - 1)]);
  const stars = $derived(availableStars());
  const earned = $derived(earnedStars());
  const invested = $derived(treeCost(progress.tree));
  const [b, k] = $derived(sel);
  const node = $derived(TREE[b].ranks[k]);
  const acquis = $derived(rank(b));
  const nom = (b: number, k: number) => { const r = TREE[b].ranks[k]; return doctrine(b, k) && r.alt ? r.alt.name : r.name; };
  let confirmReset = $state(false);

  function pick(b: number, k: number) {
    audio.play('click');
    sel = [b, k];
  }
  function choisir(second: boolean) {
    audio.play('click');
    setDoctrine(b, k, second);
    if (ui.room && !ui.room.inGame) net.send({ t: 'meta', ...loadout() });
  }
  function buy() {
    if (!buyRank(b)) { audio.play('deny'); return; }
    audio.play(rank(b) === TREE_RANKS ? 'levelup' : 'upgrade');
    // le rang suivant de la bannière devient la sélection
    sel = [b, Math.min(rank(b), TREE_RANKS - 1)];
  }
  function reset() {
    if (!confirmReset) { confirmReset = true; setTimeout(() => (confirmReset = false), 3000); return; }
    confirmReset = false;
    resetTree();
    sel = [b, 0];
    audio.play('sell');
    toast(`Bannières rendues : ${invested} étoile${invested > 1 ? 's' : ''} de retour.`, 'good');
  }
  function shop(i: number) {
    if (!buyItem(i)) { audio.play('deny'); return; }
    audio.play('build');
  }
</script>

<Fenetre titre="Atelier" icone="atelier" fb={ICON.tree} largeur="1160px" haute onglet={tab} ononglet={(t) => (tab = t as typeof tab)}
  onglets={[['tree', 'Bannières'], ['shop', 'Boutique'], ['spells', 'Sorts']]}>
  {#snippet droite()}<span class="bourse" title="Étoiles disponibles (gagnées au total : {earned})"><Ico k="star" fb={ICON.star} />{stars}</span>{/snippet}
      {#if tab === 'tree'}
        <div class="salle">
          <div class="mat">
            {#each TREE as br, i}
              {@const r = rank(i)}
              <section class="banniere" class:choisie={b === i} class:finie={r >= TREE_RANKS} style="--bc:{TOILE[i]};--r:{r}" aria-label="{br.name}, rang {r} sur {TREE_RANKS}">
                <div class="toile"></div>
                <header><i>{@html BRANCH_ICON[i]}</i><b>{br.name}</b></header>
                {#each br.ranks as node, j}
                  <button class="rang" class:acquis={j < r} class:suivant={j === r} class:abordable={j === r && stars >= RANK_COST[j]} class:double={!!node.alt} class:on={b === i && k === j}
                    onclick={() => pick(i, j)} aria-label="{br.name}, rang {j + 1} : {nom(i, j)}{node.alt ? ' (doctrine)' : ''}">
                    <span class="ecu">{@html embleme(i, j)}</span>
                    {#if j === r}<span class="prix"><Ico k="star" fb={ICON.star} />{RANK_COST[j]}</span>{/if}
                    <span class="nm">{nom(i, j)}</span>
                  </button>
                {/each}
              </section>
            {/each}
          </div>

          <div class="detail" style="--bc:{TOILE[b]}">
            <div class="dt">
              {#if node.alt}
                <p class="where">{TREE[b].name}, rang {k + 1} : une doctrine au choix. Vous pourrez en changer quand vous voulez.</p>
                <div class="doctrines" role="radiogroup" aria-label="Doctrine">
                  {#each [node, node.alt] as d, i}
                    <button role="radio" aria-checked={doctrine(b, k) === !!i} class:on={doctrine(b, k) === !!i} onclick={() => choisir(!!i)}><b>{d.name}</b><span>{typo(d.desc)}</span></button>
                  {/each}
                </div>
              {:else}
                <b class="titre">{node.name}</b>
                <p class="where">{TREE[b].name}, rang {k + 1}</p>
                <p>{typo(node.desc)}</p>
              {/if}
            </div>
            <div class="acte">
              {#if k < acquis}<span class="tag ok">Acquis</span>
              {:else if k === acquis}<button class="btn gold" disabled={stars < RANK_COST[k]} onclick={buy}>Apprendre <Ico k="star" fb={ICON.star} />{RANK_COST[k]}</button>
              {:else}<span class="tag">Apprenez d’abord le rang {acquis + 1}</span>{/if}
              <button class="btn small ghost" class:red={confirmReset} disabled={invested === 0} onclick={reset}>{confirmReset ? 'Tout rendre ?' : invested ? `Rendre ${invested > 1 ? `les ${invested} étoiles` : 'l’étoile'}` : 'Rien à rendre'}</button>
            </div>
          </div>
        </div>
      {:else if tab === 'spells'}
        <SpellPicker />
        <p class="note">Choisissez deux sorts à emporter : ils prennent les touches des sorts, dans l’ordre. Chaque nouveau sort s’obtient définitivement en terminant un niveau de l’histoire.</p>
      {:else}
        <div class="shop">
          {#each ITEMS as it, i}
            {@const n = stock(i)}
            <div class="item">
              <span class="ii">{@html ITEM_ICON[i]}</span>
              <b>{it.name}</b>
              <p>{it.desc}</p>
              <span class="have">En réserve : <b>{n}</b> / {ITEM_MAX}</span>
              <button class="btn gold" disabled={!canBuyItem(i)} onclick={() => shop(i)}>
                Acheter <Ico k="star" fb={ICON.star} />{it.price}
              </button>
            </div>
          {/each}
        </div>
        <p class="note">Les objets se lancent en partie depuis la barre des sorts ; un objet utilisé est consommé. Les étoiles dépensées en boutique ne sont pas rendues.</p>
      {/if}
    {#if tab !== 'tree' || !earned}<p class="how">Gagnez des étoiles en finissant les niveaux de l’histoire (jusqu’à 3 par niveau et par difficulté), en survie (1 toutes les 5 vagues) et en rejouant un niveau déjà parfait (+1 par victoire à 3 étoiles).</p>{/if}
</Fenetre>

<style>
  /* ---- bannières : pendues à une hampe, teintes de haut en bas au fil des rangs ---- */
  .salle { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 12px; }
  .mat { position: relative; flex: 1; min-height: 400px; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 12px; padding: 15px 10px 0; }
  .mat::before { content: ''; position: absolute; left: -6px; right: -6px; top: 4px; height: 17px; border-radius: 9px; background: linear-gradient(180deg, #c98f4c, #8a5426 55%, #5e3414); box-shadow: 0 4px 6px rgba(48, 26, 8, 0.4), inset 0 1.5px 0 rgba(255, 232, 184, 0.6); z-index: 2; }
  .banniere { position: relative; min-width: 0; display: grid; grid-template-rows: 48px repeat(5, minmax(0, 1fr)) 24px; filter: drop-shadow(0 5px 5px rgba(48, 26, 8, 0.32)); transform-origin: 50% 0; transition: transform 0.25s cubic-bezier(0.2, 1.5, 0.4, 1); }
  .banniere.choisie { transform: scaleY(1.018); }
  /* la toile : lin écru, puis la teinture qui descend jusqu'au dernier rang acquis */
  .toile { position: absolute; inset: 0; clip-path: polygon(0 0, 100% 0, 100% 100%, 50% calc(100% - 22px), 0 100%);
    background: repeating-linear-gradient(90deg, rgba(90, 55, 20, 0.07) 0 1px, transparent 1px 3px), repeating-linear-gradient(0deg, rgba(90, 55, 20, 0.06) 0 1px, transparent 1px 3px), linear-gradient(90deg, rgba(80, 44, 14, 0.2), transparent 12% 88%, rgba(80, 44, 14, 0.2)), #dcc497; }
  .toile::before { content: ''; position: absolute; inset: 0 0 auto; height: calc(56px + (100% - 80px) * var(--r) / 5); background: linear-gradient(180deg, color-mix(in srgb, var(--bc) 82%, #2c1206), var(--bc) 60px); -webkit-mask: linear-gradient(#000 calc(100% - 15px), transparent); mask: linear-gradient(#000 calc(100% - 15px), transparent); transition: height 0.6s cubic-bezier(0.3, 0.8, 0.3, 1); }
  .finie .toile::before { height: 100%; -webkit-mask: none; mask: none; }
  .toile::after { content: ''; position: absolute; inset: 0; background: repeating-linear-gradient(90deg, rgba(255, 240, 205, 0.07) 0 1px, transparent 1px 3px), linear-gradient(90deg, transparent 5px, rgba(255, 226, 150, 0.75) 5px 7px, transparent 7px calc(100% - 7px), rgba(255, 226, 150, 0.75) calc(100% - 7px) calc(100% - 5px), transparent calc(100% - 5px)), linear-gradient(90deg, rgba(40, 14, 2, 0.28), transparent 18%, rgba(255, 240, 205, 0.12) 38%, transparent 60%, rgba(40, 14, 2, 0.26)); }
  .banniere header { position: relative; display: flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 9px 0; color: #fff4d8; text-shadow: 0 1.5px 1px rgba(40, 14, 2, 0.6); min-width: 0; }
  .banniere header i { flex: none; display: grid; place-items: center; }
  .banniere header i :global(.icon) { width: 20px; height: 20px; margin: 0; color: inherit !important; }
  .banniere header b { min-width: 0; font-family: var(--font-display); font-weight: 400; font-size: 0.98em; line-height: 0.95; }
  .rang { position: relative; min-width: 0; padding: 0 8px; border: 0; background: none; cursor: pointer; font: inherit; color: #5d3d1c; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; }
  .ecu { position: relative; width: 42px; height: 42px; display: grid; place-items: center; border-radius: 50%; color: #8a6536; background: rgba(255, 246, 220, 0.5); box-shadow: inset 0 0 0 2px rgba(122, 76, 34, 0.4); transition: transform 0.12s; }
  /* doctrine : un écusson en losange */
  .double .ecu { width: 37px; height: 37px; margin: 3px 0; border-radius: 9px; transform: rotate(45deg); }
  .ecu :global(.icon) { width: 23px; height: 23px; margin: 0; color: inherit !important; }
  .double .ecu :global(.icon) { transform: rotate(-45deg); }
  .rang:hover .ecu { background: rgba(255, 246, 220, 0.85); }
  .acquis .ecu, .acquis:hover .ecu { color: #6b3a10; background: radial-gradient(circle at 50% 28%, #fff0bd, #efb63e 78%); box-shadow: 0 0 0 2px #7d4a12, 0 3px 5px rgba(40, 14, 2, 0.45); }
  .suivant .ecu { color: #6b4420; background: #fff6dc; box-shadow: 0 0 0 2px #9a6a34, 0 3px 5px rgba(40, 14, 2, 0.3); }
  .suivant.abordable .ecu { animation: glow 1.8s ease-in-out infinite; }
  @keyframes glow { 0%, 100% { box-shadow: 0 0 0 2.5px #f0a81c, 0 0 0 3px rgba(240, 168, 28, 0.6); } 50% { box-shadow: 0 0 0 2.5px #f0a81c, 0 0 0 9px rgba(240, 168, 28, 0.16); } }
  .rang.on .ecu { outline: 3px solid #fffaf0; outline-offset: 3px; }
  .nm { position: relative; max-width: 100%; font-weight: 900; font-size: 0.8em; line-height: 1.1; text-align: center; }
  .rang:not(.acquis):not(.suivant) .nm { font-weight: 800; color: #80613a; }
  .acquis .nm { color: #fff4d8; text-shadow: 0 1.5px 1px rgba(40, 14, 2, 0.65); }
  .prix { position: absolute; left: calc(50% + 19px); top: calc(50% - 31px); display: inline-flex; align-items: center; padding: 0 7px 0 2px; border-radius: 99px; background: #6b421e; color: #ffe6a8; font-weight: 900; font-size: 0.8em; z-index: 1; }
  .prix :global(.icon) { width: 17px; height: 17px; margin: 0; }

  .detail { flex: none; display: flex; align-items: center; gap: 18px; min-height: 104px; padding: 13px 4px 0; background: url('/ui/trait.webp') 50% 0 / 100% 10px no-repeat; }
  .dt { flex: 1; min-width: 0; }
  .dt p { margin: 2px 0 0; font-weight: 700; line-height: 1.35; }
  .titre { font-family: var(--font-display); font-weight: 400; font-size: 1.35em; line-height: 1.1; }
  .dt .where { margin: 0; font-size: 0.86em; font-weight: 900; color: color-mix(in srgb, var(--bc) 70%, #3a1c06); }
  .doctrines { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 5px; }
  .doctrines button { display: flex; flex-direction: column; gap: 1px; padding: 7px 12px 8px; text-align: left; font: inherit; color: var(--text); cursor: pointer; border: 2px dashed #b98f55; border-radius: 12px; background: rgba(255, 248, 226, 0.55); }
  .doctrines button:hover { background: #fffaea; }
  .doctrines button.on { border: 2px solid #c97f1c; background: linear-gradient(180deg, #fff3c8, #ffe59c); box-shadow: 0 2px 6px rgba(120, 70, 10, 0.3); }
  .doctrines b { font-family: var(--font-display); font-weight: 400; font-size: 1.05em; }
  .doctrines span { font-weight: 700; font-size: 0.86em; line-height: 1.3; }
  .acte { flex: none; display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 190px; }
  .tag { font-weight: 900; color: var(--muted); font-size: 0.95em; text-align: center; max-width: 190px; }
  .tag.ok { color: var(--good); font-family: var(--font-display); font-weight: 400; font-size: 1.2em; }

  /* ---- boutique ---- */
  .shop { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 12px; }
  .item { display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; padding: 14px 12px; background: var(--panel-hi); border: 1.5px solid var(--line); border-radius: var(--r-sm); box-shadow: 0 2px 5px rgba(48, 26, 8, 0.22); }
  .ii { width: 64px; height: 64px; display: grid; place-items: center; border-radius: 50%; border: 1.5px solid var(--line); background: var(--raised); }
  .ii :global(.icon) { width: 36px; height: 36px; }
  .item > b { font-family: var(--font-display); font-weight: 400; font-size: 1.25em; }
  .item p { margin: 0; flex: 1; font-weight: 700; font-size: 0.88em; color: var(--muted); line-height: 1.35; }
  .have { font-weight: 800; font-size: 0.86em; }
  .note, .how { margin: 0; font-size: 0.84em; font-weight: 700; color: var(--muted); }
  .note { margin-top: 12px; }

  /* petit écran : les écussons seuls, le nom se lit dessous */
  @media (max-width: 900px) {
    .mat { flex: none; min-height: 0; gap: 5px; padding: 14px 2px 0; }
    .banniere { grid-template-rows: 40px repeat(5, 53px) 20px; }
    .toile::before { height: calc(48px + (100% - 68px) * var(--r) / 5); }
    .banniere header b, .nm { display: none; }
    .banniere header { padding: 9px 0 0; }
    .rang { padding: 0; }
    .ecu { width: 36px; height: 36px; }
    .double .ecu { width: 31px; height: 31px; }
    .ecu :global(.icon) { width: 20px; height: 20px; }
    .prix { left: auto; right: -3px; top: -3px; padding: 0 5px 0 1px; }
    .prix :global(.icon) { width: 14px; height: 14px; }
  }
  @media (max-width: 640px) {
    .detail { flex-direction: column; align-items: stretch; gap: 10px; }
    .doctrines { grid-template-columns: 1fr; }
    .acte { flex-direction: row; justify-content: space-between; }
  }
  /* téléphone couché : les bannières à gauche, le détail à droite */
  @media (max-height: 520px) and (min-width: 641px) {
    .salle { flex: none; flex-direction: row; align-items: flex-start; }
    .mat { flex: 0 0 48%; }
    .detail { flex: 1; min-width: 0; position: sticky; top: 0; flex-direction: column; align-items: stretch; background: none; padding-top: 6px; gap: 10px; }
    .doctrines { grid-template-columns: 1fr; }
  }
  @media (prefers-reduced-motion: reduce) { .suivant.abordable .ecu { animation: none; box-shadow: 0 0 0 3.5px #f0a81c; } .toile::before, .banniere { transition: none; } }
</style>
