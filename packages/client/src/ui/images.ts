import { ui } from '../state.svelte';

/** Objets de l'interface sculptés et rendus hors ligne par art/interface.py (public/ui/<nom>.webp). */
export const IMAGES = ['heart', 'coin', 'horn', 'skull', 'crane', 'star', 'starEmpty', 'trophy', 'lock', 'gift', 'up', 'sell', 'flag', 'target', 'livre', 'atelier', 'engrenage', 'cor', 'coop', 'carte', 'sablier', 'lune', 'pluie', 'coffre', 'meteor', 'reinforce'];
export const imageUrl = (n: string) => `${import.meta.env.BASE_URL}ui/${n}.webp`;

/** Charge et décode les images avant l'accueil : aucune icône qui apparaît en retard. Une image manquante garde l'icône au trait. */
export async function chargerImages() {
  const ok = await Promise.all(IMAGES.map(async (n) => {
    const im = new Image();
    im.src = imageUrl(n);
    try { await im.decode(); return n; } catch { return ''; }
  }));
  ui.icons = { ...ui.icons, ...Object.fromEntries(ok.filter(Boolean).map((n) => [n, imageUrl(n)])) };
}
