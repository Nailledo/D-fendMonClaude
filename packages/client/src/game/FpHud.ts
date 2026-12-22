import { ENEMIES, HERO_UNIT, PLAYER_COLORS, UF_DEAD } from '@dfend/shared';
import type { WorldInfo } from '../render/World';
import type { FirstPerson } from './FirstPerson';
import { STICK_R } from './FirstPerson';
import { dom } from './GameClient';
import type { Frame } from './Interp';

/** demi-angle montré par la boussole (rad) */
const SPAN = (105 * Math.PI) / 180;
const ENCRE = '#4a2c12', ROUGE = '#b3261e';
/** créneau du château, gueule de la grotte : dessinés à la plume, 16 × 16 */
const CHATEAU = new Path2D('M1.5 15V4.5h3V7h2.2V4.5h2.6V7h2.2V4.5h3V15h-4.4v-3.2a2.1 2.1 0 0 0-4.2 0V15z');
const GROTTE = new Path2D('M.8 15C.8 8 3.6 2.2 8 2.2S15.2 8 15.2 15h-3.4c0-4.2-1.3-7-3.8-7s-3.8 2.8-3.8 7z');

const wrap = (a: number) => { a %= Math.PI * 2; return a > Math.PI ? a - Math.PI * 2 : a < -Math.PI ? a + Math.PI * 2 : a; };

/** Boussole, coups reçus et manche tactile : dessinés à chaque image, sans passer par la réactivité de l'interface. */
export class FpHud {
  private n = 0;
  private pulse = 0;

  /** Marque de coup au bord de l'écran ; `rel` : angle par rapport au regard (positif à droite). */
  hit(rel: number, force: number) {
    const box = dom.hits;
    if (!box || !box.children.length) return;
    const el = box.children[this.n++ % box.children.length] as HTMLElement;
    el.style.setProperty('--a', `${(rel * 180) / Math.PI}deg`);
    el.style.setProperty('--f', force.toFixed(2));
    el.classList.remove('go');
    void el.offsetWidth;
    el.classList.add('go');
  }

  draw(dt: number, fps: FirstPerson | null, f: Frame, world: WorldInfo, you: number) {
    this.stick(fps);
    const c = dom.compass;
    if (!c || !fps) return;
    this.pulse += dt * 7;
    const w = c.clientWidth, h = c.clientHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
    if (!w) return;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const g = c.getContext('2d')!;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const pad = 20, half = w / 2 - pad, mid = h / 2;
    /** cap → abscisse, atténué vers les bords */
    const at = (rel: number) => ({ x: w / 2 + (rel / SPAN) * half, k: Math.min(1, (1 - Math.abs(rel) / SPAN) * 5) });
    // graduations : une tous les 15°, plus longue aux quatre coins de la carte
    g.strokeStyle = ENCRE;
    for (let i = 0; i < 24; i++) {
      const rel = wrap(fps.yaw - (i / 24) * Math.PI * 2);
      if (Math.abs(rel) >= SPAN) continue;
      const p = at(rel), long = i % 6 === 0;
      g.globalAlpha = p.k * (long ? 0.6 : 0.3);
      g.lineWidth = long ? 2 : 1.3;
      g.beginPath();
      g.moveTo(p.x, h - 3); g.lineTo(p.x, h - (long ? 11 : 7));
      g.stroke();
    }
    const rel = (x: number, z: number) => wrap(fps.yaw - Math.atan2(x - fps.x, z - fps.z));
    const mark = (path: Path2D, x: number, z: number, color: string) => {
      const r = rel(x, z), p = at(Math.max(-SPAN, Math.min(SPAN, r)));
      g.save();
      g.globalAlpha = Math.abs(r) > SPAN ? 0.35 : 1;
      g.translate(p.x - 8, mid - 10);
      g.fillStyle = color;
      g.fill(path);
      g.restore();
    };
    for (const e of world.entries) mark(GROTTE, e.x, e.z, ENCRE);
    mark(CHATEAU, world.castle.x, world.castle.z, '#a8640f');
    // alliés : une bille à leur couleur ; ennemis : rouge, plus grosse de près
    for (let i = 0; i < f.uN; i++) {
      if (f.uKind[i] !== HERO_UNIT || f.uOwner[i] === you || f.uFlags[i] & UF_DEAD) continue;
      const r = rel(f.uX[i], f.uZ[i]);
      if (Math.abs(r) > SPAN) continue;
      dot(at(r), 4.5, '#' + (PLAYER_COLORS[f.uOwner[i]] ?? 0xffffff).toString(16).padStart(6, '0'), 1);
    }
    let left = 0, right = 0;
    for (let i = 0; i < f.eN; i++) {
      const r = rel(f.eX[i], f.eZ[i]), d = Math.hypot(f.eX[i] - fps.x, f.eZ[i] - fps.z);
      if (d > 26) continue;
      if (Math.abs(r) <= SPAN) dot(at(r), (ENEMIES[f.eType[i]]?.boss ? 6 : 2.4) + Math.max(0, 1 - d / 12) * 2.6, ROUGE, 0.45 + 0.55 * Math.max(0, 1 - d / 26));
      // dans le dos et tout près : l'étiquette le signale du côté où se retourner
      else if (d < 7) { if (r > 0) right = Math.max(right, 1 - d / 9); else left = Math.max(left, 1 - d / 9); }
    }
    for (const [k, s] of [[left, -1], [right, 1]] as const) {
      if (!k) continue;
      const x = s < 0 ? 9 : w - 9;
      g.globalAlpha = 0.55 + 0.45 * Math.abs(Math.sin(this.pulse)) * k;
      g.fillStyle = ROUGE;
      g.beginPath();
      g.moveTo(x + s * 7, mid); g.lineTo(x - s * 5, mid - 9); g.lineTo(x - s * 2, mid); g.lineTo(x - s * 5, mid + 9);
      g.closePath();
      g.fill();
    }
    // cap : une encoche dorée au centre
    g.globalAlpha = 1;
    g.fillStyle = '#c98516';
    g.beginPath();
    g.moveTo(w / 2, h - 1); g.lineTo(w / 2 - 5, h + 5); g.lineTo(w / 2 + 5, h + 5);
    g.moveTo(w / 2 - 5, 0); g.lineTo(w / 2 + 5, 0); g.lineTo(w / 2, 6);
    g.closePath();
    g.fill();

    function dot(p: { x: number; k: number }, r: number, color: string, a: number) {
      g.globalAlpha = p.k * a;
      g.fillStyle = color;
      g.beginPath();
      g.arc(p.x, mid - 1, r, 0, Math.PI * 2);
      g.fill();
    }
  }

  private shown = false;
  private stick(fps: FirstPerson | null) {
    const el = dom.stick;
    const on = !!fps && fps.stick.id >= 0;
    if (!el || (!on && !this.shown)) return;
    this.shown = on;
    el.classList.toggle('on', on);
    if (!on || !fps) return;
    const s = fps.stick;
    el.style.transform = `translate(${s.ox}px, ${s.oy}px)`;
    (el.firstElementChild as HTMLElement).style.transform = `translate(${s.dx}px, ${s.dy}px)`;
    el.style.setProperty('--m', String(Math.min(1, Math.hypot(s.dx, s.dy) / STICK_R)));
  }
}
