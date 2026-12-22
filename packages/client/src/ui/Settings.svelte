<script lang="ts">
  import Fenetre from './Fenetre.svelte';
  import { ICON } from './icons';
  import { audio } from '../audio/Audio';
  import { ACTION_LABELS, DEFAULT_KEYS, DEFAULT_KEYS_FPV, FP_LABELS, applyPreset, keyLabel, keys, keysFpv, resetKeys, resetKeysFpv, saveKeys, saveKeysFpv, saveSettings, settings, type Quality } from '../settings';
  import { ui } from '../state.svelte';
  import { app } from '../app';

  let tab = $state<'gfx' | 'audio' | 'keys' | 'access'>('gfx');
  const s = $state({ ...settings });
  const k = $state({ ...keys });
  const kv = $state({ ...keysFpv });
  /** jeu de touches affiché : celui de la carte, ou celui de la vue du héros */
  let vue = $state(ui.fpv);
  const jeu = $derived<Record<string, string>>(vue ? kv : k);
  const defauts = $derived<Record<string, string>>(vue ? DEFAULT_KEYS_FPV : DEFAULT_KEYS);
  const noms = $derived<Record<string, string>>(vue ? FP_LABELS : ACTION_LABELS);
  const lignes = $derived(Object.keys(noms));
  let capturing = $state<string | null>(null);
  let needReload = $state(false);

  function commit() {
    const reload = s.antialias !== settings.antialias || s.shadows !== settings.shadows || s.quality !== settings.quality || s.decorDensity !== settings.decorDensity;
    if (s.lights !== settings.lights && app.renderer) app.renderer.postFailed = false;
    Object.assign(settings, s);
    saveSettings();
    audio.applyVolumes();
    document.documentElement.style.setProperty('--scale', String(settings.textScale));
    document.documentElement.classList.toggle('show-keys', settings.showKeys);
    // résolution : appliquée tout de suite
    app.renderer?.applyPixelRatio();
    if (reload) needReload = true;
  }
  function preset(q: Quality) {
    applyPreset(q);
    Object.assign(s, settings);
    needReload = true;
  }
  function poser(a: string, code: string) {
    jeu[a] = code;
    if (vue) { Object.assign(keysFpv, kv); saveKeysFpv(); } else { Object.assign(keys, k); saveKeys(); }
  }
  function onKey(e: KeyboardEvent) {
    if (!capturing) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.code !== 'Escape' || capturing === 'menu') {
      // échange si conflit
      const other = lignes.find((a) => a !== capturing && jeu[a] === e.code);
      if (other) poser(other, jeu[capturing]);
      poser(capturing, e.code);
    }
    capturing = null;
  }
  function close() {
    commit();
    ui.overlay = null;
  }
  const conflicts = $derived.by(() => {
    const seen = new Map<string, number>();
    for (const a of lignes) seen.set(jeu[a], (seen.get(jeu[a]) ?? 0) + 1);
    return seen;
  });
</script>

<svelte:window onkeydown={onKey} />

<Fenetre titre="Réglages" icone="engrenage" fb={ICON.gear} largeur="720px" haute onclose={close} onglet={tab} ononglet={(t) => { commit(); tab = t as typeof tab; }}
  onglets={[['gfx', 'Image'], ['audio', 'Son'], ['keys', 'Commandes'], ['access', 'Confort']]} attrs={{ 'data-capturing': capturing ? '1' : undefined }}>
    <div class="body">
      {#if tab === 'gfx'}
        <div class="seg presets">
          {#each [['bas', 'Bas'], ['moyen', 'Moyen'], ['haut', 'Haut'], ['ultra', 'Ultra']] as [q, label]}
            <button class:on={s.quality === q} onclick={() => preset(q as Quality)}>{label}</button>
          {/each}
        </div>
        <label>Échelle de résolution : {Math.round(s.resScale * 100)} %<input type="range" min="0.5" max="2" step="0.05" bind:value={s.resScale} onchange={commit} /></label>
        <label>Densité du décor : {Math.round(s.decorDensity * 100)} %<input type="range" min="0.2" max="1.5" step="0.05" bind:value={s.decorDensity} onchange={commit} /></label>
        <label>Limite d’images par seconde
          <select bind:value={s.fpsCap} onchange={commit}>
            <option value={0}>Illimitée (synchro écran)</option><option value={30}>30</option><option value={60}>60</option><option value={120}>120</option>
          </select>
        </label>
        <label class="check"><input type="checkbox" bind:checked={s.shadows} onchange={commit} /> Ombres</label>
        <label class="check"><input type="checkbox" bind:checked={s.lights} onchange={commit} /> Effets de lumière (halo, rayons, poussières)</label>
        <label class="check"><input type="checkbox" bind:checked={s.antialias} onchange={commit} /> Bords très lisses (MSAA, plus coûteux)</label>
        <label class="check"><input type="checkbox" bind:checked={s.dynRes} onchange={commit} /> Résolution dynamique (baisse la résolution si le jeu ralentit)</label>
        {#if needReload}<p class="warn">Certains réglages s’appliquent au rechargement. <button class="btn small" onclick={() => location.reload()}>Recharger</button></p>{/if}
      {:else if tab === 'audio'}
        <label>Volume général : {Math.round(s.volMaster * 100)} %<input type="range" min="0" max="1" step="0.05" bind:value={s.volMaster} oninput={commit} /></label>
        <label>Musique : {Math.round(s.volMusic * 100)} %<input type="range" min="0" max="1" step="0.05" bind:value={s.volMusic} oninput={commit} /></label>
        <label>Effets : {Math.round(s.volSfx * 100)} %<input type="range" min="0" max="1" step="0.05" bind:value={s.volSfx} oninput={commit} /></label>
        <button class="btn small" onclick={() => { audio.unlock(); audio.play('upgrade'); }}>Tester le son</button>
      {:else if tab === 'keys'}
        <div class="seg jeux" role="tablist" aria-label="Jeu de touches">
          <button role="tab" aria-selected={!vue} class:on={!vue} onclick={() => { vue = false; capturing = null; }}>Sur la carte</button>
          <button role="tab" aria-selected={vue} class:on={vue} onclick={() => { vue = true; capturing = null; }}>Par les yeux du héros</button>
        </div>
        {#if vue}
          <p class="muted">Appuyez sur <b>{keyLabel(k.fpv)}</b> pendant la partie, ou sur l’œil près du portrait, pour jouer à la place de votre héros. La souris tourne la tête, clic gauche pour frapper, clic droit pour envoyer le héros au point visé. Tenez la touche d’un sort pour le viser, relâchez pour le lancer. Une manette fonctionne aussi. Cliquez sur une touche ci-dessous pour la changer.</p>
        {:else}
          <p class="muted">Tout se joue à la souris : clic gauche pour sélectionner/construire, clic droit pour déplacer le héros (sur un ennemi : l’attaquer), molette pour zoomer, glisser pour déplacer la caméra. Au tactile : appui long pour déplacer le héros (sur un ennemi : l’attaquer), pincement pour zoomer. Cliquez sur une touche pour la changer.</p>
        {/if}
        <div class="keys">
          {#each lignes as a (a)}
            <div class="krow">
              <span>{noms[a]}</span>
              <button class="kb" class:cap={capturing === a} class:conf={(conflicts.get(jeu[a]) ?? 0) > 1} onclick={() => (capturing = a)}>
                {capturing === a ? 'Appuyez sur une touche…' : keyLabel(jeu[a])}
              </button>
              {#if jeu[a] !== defauts[a]}<button class="btn small ghost" aria-label="Touche par défaut" title="Par défaut" onclick={() => poser(a, defauts[a])}>↺</button>{/if}
            </div>
          {/each}
        </div>
        <button class="btn small" onclick={() => { if (vue) { resetKeysFpv(); Object.assign(kv, keysFpv); } else { resetKeys(); Object.assign(k, keys); } }}>Tout réinitialiser</button>
        {#if vue}
          <label>Sensibilité du regard : {Math.round(s.fpSens * 100)} %<input type="range" min="0.2" max="3" step="0.05" bind:value={s.fpSens} oninput={commit} /></label>
          <label>Champ de vision (de haut en bas) : {s.fpFov}°<input type="range" min="60" max="95" step="1" bind:value={s.fpFov} oninput={commit} /></label>
          <label class="check"><input type="checkbox" bind:checked={s.fpInvertY} onchange={commit} /> Inverser le haut et le bas</label>
          <label class="check"><input type="checkbox" bind:checked={s.fpAuto} onchange={commit} /> Frapper tout seul l’ennemi à portée quand le héros est à l’arrêt (toujours actif au doigt)</label>
        {:else}
          <label class="check"><input type="checkbox" bind:checked={s.edgeScroll} onchange={commit} /> Déplacer la caméra aux bords de l’écran</label>
        {/if}
      {:else}
        <label>Taille du texte : {Math.round(s.textScale * 100)} %<input type="range" min="0.85" max="1.4" step="0.05" bind:value={s.textScale} onchange={commit} /></label>
        <label class="check"><input type="checkbox" bind:checked={s.damageNumbers} onchange={commit} /> Afficher les chiffres de dégâts</label>
        <label class="check"><input type="checkbox" bind:checked={s.reduceShake} onchange={commit} /> Réduire les tremblements d’écran</label>
        <label class="check"><input type="checkbox" bind:checked={s.showKeys} onchange={commit} /> Toujours afficher les raccourcis clavier (sinon : au survol, ou en maintenant Alt)</label>
        <label class="check"><input type="checkbox" bind:checked={s.colorblind} onchange={commit} /> Mode daltonien (motifs sur les couleurs de joueurs)</label>
      {/if}
    </div>
</Fenetre>

<style>
  .body { display: flex; flex-direction: column; gap: 16px; }
  label { display: flex; flex-direction: column; gap: 6px; font-weight: 700; }
  label.check { flex-direction: row; align-items: center; gap: 10px; font-weight: 400; }
  .jeux { align-self: flex-start; }
  .muted { color: var(--muted); margin: 0; font-size: 0.9em; }
  .warn { color: var(--gold); font-weight: 700; margin: 0; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .keys { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 18px; }
  .krow { display: flex; align-items: center; gap: 6px; font-size: 0.92em; }
  .krow span { flex: 1; }
  .kb { min-width: 96px; cursor: pointer; padding: 5px 8px; border: 1.5px solid var(--line); border-radius: var(--r-xs); background: var(--panel-hi); box-shadow: 0 2px 5px rgba(48, 26, 8, 0.22); color: var(--text); font-weight: 900; }
  .kb:hover { background: #fff; }
  .kb.cap { background: var(--toon-gold); }
  .kb.conf { background: #ffd9d3; color: var(--bad); }
  @media (max-width: 600px) { .keys { grid-template-columns: 1fr; } }
</style>
