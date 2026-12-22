<script lang="ts">
  import Ico from './Ico.svelte';
  import { LEVELS } from '@dfend/shared';
  import { audio } from '../audio/Audio';
  import { app } from '../app';
  import { progress, setName, ui } from '../state.svelte';
  import { ICON } from './icons';
  import { imageUrl } from './images';
  import { availableStars, heroPointsLeft } from '../meta';
  import { loadRaw } from '../storage';
  import { account, loginUrl, logout } from '../account.svelte';

  let editing = $state(false);
  let name = $state(ui.name);
  let input: HTMLInputElement | undefined = $state();
  const stars = $derived(progress.stars.reduce((s, l) => s + Math.max(0, ...(l ?? [0])), 0));
  const next = $derived(Math.min(progress.unlocked, LEVELS.length - 1));
  // étoiles à dépenser dans l'atelier (pastille sur le bouton)
  const wallet = $derived(availableStars());
  const heroPts = $derived(heroPointsLeft());
  // premier lancement : choix de l'apparence du héros
  $effect(() => {
    if (!ui.loading.active && !ui.overlay && !loadRaw<boolean>('skinChosen2', false)) ui.overlay = 'skin';
  });
  const storyLabel = $derived(progress.unlocked === 0 ? 'Commencer' : progress.finished ? 'Rejouer l’histoire' : 'Continuer');
  const storySub = $derived(
    progress.finished ? `Campagne terminée, ${stars} étoiles sur ${LEVELS.length * 3}` : `Chapitre ${next + 1}, ${LEVELS[next].name}`,
  );

  function go(screen: typeof ui.screen) {
    audio.unlock();
    audio.play('click');
    if (screen === 'multi') {
      if (!ui.name) setName('Chevalier' + Math.floor(Math.random() * 100));
      app.connect();
    }
    ui.screen = screen;
  }
  function overlay(o: typeof ui.overlay) {
    audio.unlock();
    audio.play('click');
    ui.overlay = o;
  }
  function edit() {
    name = ui.name;
    editing = true;
    queueMicrotask(() => input?.focus());
  }
  function commit() {
    setName(name.trim());
    editing = false;
  }
</script>

<div class="titlescreen ui">
  <h1 class="logo"><img src={imageUrl('titre')} alt="D-Fend : La Quête de Samuel" width="1160" height="540" /></h1>

  <nav class="jouer" aria-label="Jouer">
    <button class="cta" onclick={() => go('story')}>
      <span class="go">{@html ICON.play}</span>
      <span class="lbl"><b>{storyLabel}</b><span>{storySub}</span></span>
    </button>
    <div class="modes">
      <button class="mode" onclick={() => go('survival')}><Ico k="cor" fb={ICON.horn} /><span class="lbl"><b>Survie</b><span>Vagues sans fin</span></span></button>
      <button class="mode" onclick={() => go('multi')}><Ico k="coop" fb={ICON.users} /><span class="lbl"><b>À plusieurs</b><span>Jusqu’à 4 joueurs</span></span></button>
    </div>
  </nav>

  <nav class="dock" aria-label="Préparer sa partie">
    <button onclick={() => overlay('herotree')}><i class="por">{#if ui.portraits[ui.hero]}<img src={ui.portraits[ui.hero]} alt="" />{:else}{@html ICON.helmet}{/if}</i>{#if heroPts > 0}<em>{heroPts}</em>{/if}<span>Héros</span></button>
    <button onclick={() => overlay('atelier')}><i><Ico k="atelier" fb={ICON.tree} /></i>{#if wallet > 0}<em>{wallet}</em>{/if}<span>Atelier</span></button>
    <button onclick={() => overlay('encyclo')}><i><Ico k="livre" fb={ICON.book} /></i><span>Encyclopédie</span></button>
    <button onclick={() => overlay('leaderboard')}><i><Ico k="trophy" fb={ICON.trophy} /></i><span>Classement</span></button>
  </nav>

  <div class="haut">
    <div class="profil">
      {#if editing}
        <form onsubmit={(e) => { e.preventDefault(); commit(); }}>
          <label class="sr" for="pname">Votre nom</label>
          <input id="pname" bind:this={input} type="text" maxlength="16" placeholder="Votre nom" bind:value={name} onblur={commit} onkeydown={(e) => e.key === 'Escape' && (editing = false)} />
        </form>
      {:else}
        <button class="who verre" onclick={edit} title="Modifier votre nom">
          <b>{ui.name || 'Choisir un nom'}</b>{@html ICON.edit}
          <span class="et"><Ico k="star" fb={ICON.star} />{stars}<small>/ {LEVELS.length * 3}</small></span>
        </button>
      {/if}
      {#if account.status !== 'off'}
        <div class="acct" aria-live="polite">
          {#if account.user}
            <span class="dot {account.status}" aria-hidden="true"></span>
            <span>{account.status === 'loading' ? 'Chargement…' : account.status === 'saving' ? 'Sauvegarde…' : account.status === 'error' ? 'Hors ligne' : 'Sauvegardé'}</span>
            <span class="as" title="Compte Discord">{account.user.name}</span>
            <button class="out" onclick={() => void logout()}>Déconnexion</button>
          {:else}
            <a class="discord" href={loginUrl()} title="Sauvegarder votre progression sur votre compte">Se connecter avec Discord</a>
          {/if}
        </div>
      {/if}
    </div>
    <button class="rond sombre" aria-label="Aide" title="Comment jouer" onclick={() => overlay('help')}>{@html ICON.help}</button>
    <button class="rond sombre" aria-label="Réglages" title="Réglages" onclick={() => overlay('settings')}>{@html ICON.gear}</button>
  </div>
</div>

<style>
  /* la scène 3D reste au centre : logo en haut à gauche, jouer en bas à gauche, préparer en bas à droite */
  .titlescreen { position: fixed; inset: 0; --m: clamp(16px, 3.2vw, 44px); }
  .logo { position: absolute; top: calc(clamp(10px, 2.5vh, 26px) + var(--sat)); left: calc(var(--m) - 12px); margin: 0; width: min(clamp(300px, 36vw, 560px), 62vh); animation: pose 0.7s cubic-bezier(0.2, 1.3, 0.4, 1); }
  .logo img { display: block; width: 100%; height: auto; filter: drop-shadow(0 12px 14px rgba(48, 26, 8, 0.42)); }
  @keyframes pose { from { transform: translateY(-40px) scale(0.86); opacity: 0; } }

  .jouer { position: absolute; left: calc(var(--m) + var(--sal)); bottom: calc(var(--m) + var(--sab)); width: min(430px, calc(100vw - 2 * var(--m))); display: flex; flex-direction: column; gap: 14px; animation: monte 0.5s ease 0.1s both; }
  @keyframes monte { from { transform: translateY(26px); opacity: 0; } }
  .cta { position: relative; display: flex; align-items: center; gap: 15px; min-height: 92px; padding: 0 24px 9px 16px; text-align: left; cursor: pointer; color: var(--gold-ink); background: none; border: 0 solid transparent; border-image: url('/ui/bouton-or.webp') 34 38 fill / 34px 38px / 6px 7px stretch; transition: transform 0.1s, filter 0.12s; }
  .cta:hover { filter: brightness(1.06); transform: translateY(-2px); }
  .cta:active { transform: translateY(3px); }
  .go { flex: none; width: 72px; height: 72px; margin: -4px 0; display: grid; place-items: center; color: #fff; background: url('/ui/sceau-rouge.webp') center / contain no-repeat; }
  .go :global(.icon) { width: 28px; height: 28px; margin: 0 0 0 4px; fill: #fff; }
  .lbl { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
  .lbl b { font-family: var(--font-display); font-weight: 400; font-size: 2em; line-height: 1; }
  .lbl span { font-weight: 800; }
  .modes { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .mode { display: flex; align-items: center; gap: 9px; min-height: 74px; padding: 0 12px 8px 8px; text-align: left; cursor: pointer; color: var(--ink); background: none; border: 0 solid transparent; border-image: url('/ui/bouton-clair.webp') 34 38 fill / 28px 32px / 5px 6px stretch; transition: transform 0.1s, filter 0.12s; }
  .mode:hover { filter: brightness(1.15); transform: translateY(-2px); }
  .mode:active { transform: translateY(2px); }
  .mode :global(.icon) { flex: none; width: 62px; height: 62px; margin: -8px 0; }
  .mode .lbl { gap: 3px; }
  .mode .lbl b { font-size: 1.5em; }
  .mode .lbl span { font-size: 0.9em; color: var(--muted); }

  /* les objets eux-mêmes, posés au bord de la scène */
  .dock { position: absolute; right: calc(var(--m) + var(--sar)); bottom: calc(var(--m) - 4px + var(--sab)); display: flex; gap: clamp(6px, 1.2vw, 18px); animation: monte 0.5s ease 0.2s both; }
  .dock button { position: relative; width: 104px; display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 0; border: 0; background: none; cursor: pointer; }
  .dock i { width: 84px; height: 84px; display: grid; place-items: center; transition: transform 0.18s cubic-bezier(0.2, 1.6, 0.4, 1); }
  .dock i :global(.icon) { width: 100%; height: 100%; margin: 0; filter: drop-shadow(0 7px 7px rgba(48, 26, 8, 0.5)); }
  .dock i.por { width: 74px; height: 74px; margin: 5px; border-radius: 50%; overflow: hidden; background: var(--page); box-shadow: 0 0 0 4px #7a4c22, 0 0 0 6px #d9b273, 0 8px 13px rgba(48, 26, 8, 0.5); }
  .dock i.por img { width: 100%; height: 100%; display: block; }
  .dock button:hover i { transform: translateY(-6px) scale(1.07); }
  .dock span { padding: 2px 12px 3px; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 14px 17px / 6px 7px stretch; color: var(--ink); font-weight: 900; font-size: 0.92em; white-space: nowrap; }
  .dock em { position: absolute; top: 0; right: 8px; min-width: 25px; height: 25px; padding: 0 6px; display: grid; place-items: center; border-radius: 99px; background: var(--toon-red); box-shadow: 0 0 0 2px #ffe9b0, 0 3px 5px rgba(48, 26, 8, 0.4); color: #fff; font-style: normal; font-weight: 900; font-size: 13px; line-height: 1; }

  .haut { position: absolute; top: calc(16px + var(--sat)); right: calc(16px + var(--sar)); display: flex; align-items: flex-start; gap: 10px; }
  .haut .rond { width: 46px; height: 46px; }
  .profil { display: flex; flex-direction: column; align-items: flex-end; gap: 8px; }
  .profil input { width: 180px; height: 46px; border-radius: 99px; padding: 0 18px; }
  .who { display: flex; align-items: center; gap: 8px; height: 46px; padding: 0 14px 0 18px; cursor: pointer; }
  .who b { font-family: var(--font-display); font-weight: 400; font-size: 1.25em; line-height: 1; }
  .who > :global(svg.icon) { width: 15px; height: 15px; opacity: 0.65; }
  .et { display: flex; align-items: center; gap: 2px; margin-left: 6px; font-weight: 900; font-variant-numeric: tabular-nums; }
  .et :global(.icon) { width: 32px; height: 32px; margin: 0; }
  .et small { margin-left: 3px; opacity: 0.7; font-size: 0.85em; }
  .acct { display: flex; align-items: center; gap: 8px; max-width: calc(100vw - 40px); padding: 4px 14px; border: 0 solid transparent; border-image: var(--etiquette) 60 fill / 14px 17px / 6px 7px stretch; color: var(--ink); font-weight: 800; font-size: 0.84em; }
  .acct:has(.discord) { padding: 0; border-image: none; }
  .discord { display: inline-block; padding: 8px 18px 12px; border: 0 solid transparent; border-image: url('/ui/bouton-clair.webp') 34 38 fill / 15px 17px / 4px 5px stretch; color: var(--ink); text-decoration: none; white-space: nowrap; }
  .discord:hover { filter: brightness(1.08); }
  .dot { flex: none; width: 9px; height: 9px; border-radius: 50%; background: #7be05a; box-shadow: 0 0 6px #7be05a; }
  .dot.saving, .dot.loading { background: var(--gold-fill); box-shadow: none; }
  .dot.error { background: #ff6a62; box-shadow: none; }
  .as { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 140px; opacity: 0.75; }
  .out { border: 0; background: none; padding: 0; cursor: pointer; color: inherit; font: inherit; text-decoration: underline; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }

  /* téléphone en portrait : logo en haut, scène visible, tout ce qui se touche en bas */
  @media (max-width: 760px) and (orientation: portrait) {
    .titlescreen { --m: 16px; }
    .logo { top: calc(70px + var(--sat)); left: 50%; width: min(86vw, 420px); translate: -50% 0; }
    .haut { left: 12px; right: 12px; top: calc(12px + var(--sat)); }
    .profil { flex: 1; align-items: flex-start; }
    .who { height: 44px; padding: 0 12px 0 16px; }
    .haut .rond { width: 44px; height: 44px; }
    .jouer { right: 16px; width: auto; bottom: calc(116px + var(--sab)); gap: 11px; }
    .cta { min-height: 76px; }
    .go { width: 52px; height: 52px; }
    .lbl b { font-size: 1.65em; }
    .mode { min-height: 58px; padding-right: 8px; }
    .mode :global(.icon) { width: 50px; height: 50px; }
    .mode .lbl b { font-size: 1.25em; }
    .mode .lbl span { font-size: 0.8em; }
    .dock { left: 8px; right: 8px; bottom: calc(10px + var(--sab)); justify-content: space-between; gap: 0; }
    .dock button { width: 25%; }
    .dock i { width: 66px; height: 66px; }
    .dock i.por { width: 58px; height: 58px; margin: 4px; }
    .dock span { font-size: 0.8em; padding: 1px 9px 2px; }
  }
  /* téléphone en paysage */
  @media (max-height: 520px) and (orientation: landscape) {
    .titlescreen { --m: 14px; }
    .logo { width: min(34vw, 300px); left: 10px; top: 6px; }
    .jouer { width: min(330px, 46vw); gap: 10px; }
    .cta { min-height: 64px; }
    .go { width: 44px; height: 44px; }
    .go :global(.icon) { width: 20px; height: 20px; }
    .lbl b { font-size: 1.4em; }
    .lbl span { font-size: 0.88em; }
    .mode { min-height: 50px; }
    .mode :global(.icon) { width: 42px; height: 42px; }
    .mode .lbl b { font-size: 1.15em; }
    .mode .lbl span { display: none; }
    .dock button { width: 74px; }
    .dock i { width: 56px; height: 56px; }
    .dock i.por { width: 50px; height: 50px; margin: 3px; }
    .dock span { font-size: 0.74em; padding: 1px 8px 2px; }
  }
</style>
