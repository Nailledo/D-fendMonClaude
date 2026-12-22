<script lang="ts">
  import { onMount } from 'svelte';
  import { ui } from '../state.svelte';
  import { imageUrl } from './images';

  const TIPS = [
    'Cliquez sur un emplacement vide pour construire une tour.',
    'Cliquez sur votre héros puis sur le sol pour le déplacer (ou clic droit).',
    'Clic droit sur un ennemi (appui long au tactile) : votre héros le prend pour cible.',
    'Appeler la vague en avance (Espace) rapporte de l’or en bonus.',
    'Les casernes bloquent les ennemis sur le chemin : déplacez leur point de ralliement.',
    'Q, W et R déclenchent les compétences du héros ; 1 et 2 lancent les sorts.',
    'Les ennemis volants ignorent les soldats : gardez des archers ou des mages à portée.',
    'Une tour vendue pendant la préparation rend tout son prix.',
    'La touche F double la vitesse du jeu.',
  ];
  let tip = $state(TIPS[Math.floor(Math.random() * TIPS.length)]);
  let visible = $state(ui.loading.active);
  let fading = $state(false);

  onMount(() => {
    // le premier écran statique (index.html) laisse la place à celui-ci
    document.getElementById('boot')?.remove();
  });

  $effect(() => {
    if (ui.loading.active) {
      visible = true;
      fading = false;
      tip = TIPS[Math.floor(Math.random() * TIPS.length)];
    } else if (visible) {
      fading = true;
      const t = setTimeout(() => { visible = false; fading = false; }, 350);
      return () => clearTimeout(t);
    }
  });
</script>

{#if visible}
  <div class="loading" class:fading role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(ui.loading.progress * 100)} aria-label="Chargement">
    <div class="center">
      <img class="logo" src={imageUrl('titre')} alt="D-Fend : La Quête de Samuel" width="1160" height="540" />
      {#if ui.loading.title}<div class="map">{ui.loading.title}</div>{/if}
      <div class="bar"><div class="fill" style:width="{Math.round(ui.loading.progress * 100)}%"></div></div>
      <div class="label">{ui.loading.label}</div>
    </div>
    <p class="tip">{tip}</p>
  </div>
{/if}

<style>
  /* le royaume vu du ciel, dans la brume, pendant que tout se prépare */
  .loading { position: fixed; inset: 0; z-index: 80; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: calc(24px + var(--sat)) 16px calc(24px + var(--sab)); background: #c9a468; transition: opacity 0.35s ease; overflow: hidden; }
  .loading::before { content: ''; position: absolute; inset: -30px; background: url('/ui/royaume.webp') center / cover; filter: blur(5px) sepia(0.75) saturate(1.15) brightness(0.95); animation: survol 30s ease-in-out infinite alternate; }
  .loading::after { content: ''; position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 42%, rgba(255, 238, 196, 0.30), rgba(74, 40, 12, 0.72)); }
  @keyframes survol { from { transform: scale(1.02) translateX(-1%); } to { transform: scale(1.14) translateX(2%); } }
  .loading > * { z-index: 1; }
  .fading { opacity: 0; pointer-events: none; }
  .center { width: min(480px, 100%); display: flex; flex-direction: column; align-items: center; gap: 12px; }
  .logo { width: min(100%, 62vh); height: auto; filter: drop-shadow(0 12px 16px rgba(48, 26, 8, 0.6)); }
  .map { font-family: var(--font-display); color: #ffe9b0; font-size: clamp(20px, 3vw, 28px); text-align: center; text-shadow: 0 2px 4px #2c1503; }
  .bar { width: min(400px, 90%); height: 20px; margin-top: 16px; padding: 3px; background: rgba(60, 32, 10, 0.88); border-radius: 999px; box-shadow: 0 0 0 2px #d9b273, 0 0 0 4px #6d4524, 0 8px 18px rgba(48, 26, 8, 0.5); }
  .fill { min-width: 14px; height: 100%; background: var(--toon-gold); border-radius: 999px; box-shadow: 0 0 12px rgba(255, 200, 70, 0.7); transition: width 0.25s ease; }
  .label { color: #fff; font-weight: 800; text-shadow: 0 1px 3px #2c1503; }
  .tip { position: absolute; bottom: calc(26px + var(--sab)); left: 16px; right: 16px; margin: 0 auto; max-width: 560px; text-align: center; color: #fff6e0; font-size: 15px; font-weight: 700; line-height: 1.45; text-shadow: 0 1px 4px #2c1503; }
</style>
