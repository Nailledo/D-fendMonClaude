import { driveGround, driveMove, driveStep, packDrive, toHeading, type Command, type DriveGround, type RuntimeMap, type Snapshot } from '@dfend/shared';
import { PAD_BUTTONS, keysFpv, settings, type FpAction } from '../settings';
import { ui } from '../state.svelte';

/** Ce que la vue du héros demande à la partie. */
export interface FpHost {
  /** partie jouée sur cet appareil : personne d'autre ne regarde le héros */
  readonly local: boolean;
  send(c: Command): void;
  /** touche, bouton de manette ou bouton à l'écran, enfoncé puis relâché */
  fpAction(a: FpAction, down: boolean): void;
  /** clic droit : le héros se rend seul au point visé */
  fpOrder(): void;
  /** plus aucune touche n'est tenue : un sort en cours de visée est abandonné */
  fpDrop(): void;
  /** le joueur quitte la vue (Échap, molette en arrière) */
  exitFirstPerson(): void;
}

const TICK_MS = 50;
/** au-delà, l'écart avec le serveur vient d'un bond (Charge) : la vue y file ; plus loin encore, elle saute */
const DASH = 1.5, JUMP = 12;
const ARROWS: Record<string, FpAction> = { ArrowUp: 'fwd', ArrowDown: 'back', ArrowLeft: 'left', ArrowRight: 'right' };
const MOVES: FpAction[] = ['fwd', 'back', 'left', 'right'];
const PITCH_UP = (55 * Math.PI) / 180, PITCH_DOWN = (-65 * Math.PI) / 180;
/** rayon du manche à l'écran (px) */
export const STICK_R = 58;
/** part de l'écran, à gauche, où le pouce fait marcher le héros */
const STICK_ZONE = 0.44;

export function reducedMotion() {
  return settings.reduceShake || matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Vue à la première personne : lit clavier, souris, manette et doigts, envoie la marche et le regard au serveur,
 * et fait avancer le héros sans attendre sa réponse. Les règles de marche sont celles de la simulation (shared/drive.ts) ;
 * l'écart qui reste est rattrapé en douceur.
 */
export class FirstPerson {
  on = false;
  yaw = 0;
  pitch = 0;
  /** position montrée à l'écran */
  x = 0;
  z = 0;
  /** le joueur mène le héros (faux : le héros exécute un ordre donné au sol, la vue le suit) */
  leading = false;
  /** allure en cours (0 à 3) et attaque tenue, pour les gestes des mains */
  pace = 0;
  hit = false;
  /** commandes en attente : menu, dialogue ou discussion ouverte */
  blocked = false;
  /** ennemi visé (identifiant, -1 : aucun) et s'il est à portée : renseignés par la partie à chaque image */
  aimId = -1;
  aimNear = false;

  private down = new Set<FpAction>();
  private mouseHit = false;
  private hitUntil = 0;
  private touchHit = false;
  /** manche à l'écran et doigt qui tourne la tête */
  stick = { id: -1, ox: 0, oy: 0, dx: 0, dy: 0 };
  private lookId = -1;
  private lookAt = { x: 0, y: 0 };
  /** sans capture du pointeur (refusée par le navigateur), on tourne la tête en glissant */
  private noLock = false;
  private everLocked = false;
  private releasing = false;
  private pad = { fwd: 0, side: 0, hit: false, was: [] as boolean[] };

  private ground: DriveGround;
  private towers: { x: number; z: number }[] = [];
  private speed = 3;
  private gameSpeed = 1;
  private hist: { t: number; x: number; z: number }[] = [];
  private err = { x: 0, z: 0 };
  private off = { x: 0, z: 0 };
  private seq = 0;
  private acked = -1;
  private sentAt = new Float64Array(256);
  /** temps entre un ordre et la position qui en tient compte (ms) */
  lag = 60;
  private last = { dir: 0, look: 0, pace: 0, hit: false, aim: -1 };
  private lastSent = 0;
  private orderAt = 0;
  private disposers: (() => void)[] = [];

  constructor(private host: FpHost, private map: RuntimeMap, private canvas: HTMLElement) {
    this.ground = driveGround(map);
    const on = (t: EventTarget, type: string, fn: (e: never) => void) => {
      t.addEventListener(type, fn as EventListener);
      this.disposers.push(() => t.removeEventListener(type, fn as EventListener));
    };
    on(document, 'pointerlockchange', () => this.lockChange());
    on(document, 'pointerlockerror', () => this.lockFailed());
    on(document, 'mousemove', (e: MouseEvent) => {
      if (!this.on || !this.locked || this.blocked) return;
      // certains navigateurs livrent parfois un déplacement aberrant après une capture
      if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return;
      this.turn(e.movementX, e.movementY, 0.0022);
    });
  }

  dispose() {
    this.leave();
    for (const d of this.disposers) d();
  }

  get locked() {
    return document.pointerLockElement === this.canvas;
  }

  // ------------------------------------------------------------ entrée et sortie

  /** `busy` : le héros exécute un ordre, on le laisse finir */
  enter(x: number, z: number, yaw: number, s: Snapshot, hi: number, busy: boolean) {
    this.on = true;
    this.blocked = false;
    this.x = x; this.z = z;
    this.yaw = yaw;
    this.pitch = -0.08;
    this.eyeY = NaN;
    this.px = x; this.pz = z;
    this.walk = 0;
    this.off.x = this.off.z = this.err.x = this.err.z = 0;
    this.hist.length = 0;
    this.seq = (s.hSeq[hi] + 1) & 255;
    this.acked = -1;
    this.sentAt.fill(0);
    this.leading = false;
    this.onSnapshot(s, hi, performance.now());
    if (!busy) this.lead();
    if (ui.touch) this.device('touch');
    this.lock();
  }

  /** Le joueur prend la conduite : le héros tient sa place et n'agit plus de lui-même. */
  private lead() {
    this.leading = true;
    this.hist = [{ t: performance.now(), x: this.x, z: this.z }];
    this.err.x = this.err.z = 0;
    this.lastSent = 0;
  }

  leave() {
    if (!this.on) return;
    this.releaseAll();
    this.on = false;
    if (this.leading) this.host.send({ k: 'hfree' });
    this.leading = false;
    this.unlock();
  }

  /** Capture le pointeur ; sans effet au doigt et à la manette. */
  lock() {
    if (!this.on || this.locked || this.noLock || ui.touch || ui.fp.device === 'pad') return;
    const fail = () => this.lockFailed();
    const el = this.canvas as HTMLElement & { requestPointerLock?: (o?: unknown) => Promise<void> | void };
    if (!el.requestPointerLock) { fail(); return; }
    try {
      // mouvement brut de la souris si possible (sans l'accélération du système)
      const p = el.requestPointerLock({ unadjustedMovement: true });
      p?.catch?.(() => { try { (el.requestPointerLock!() as Promise<void> | undefined)?.catch?.(fail); } catch { fail(); } });
    } catch { fail(); }
  }

  /** Pointeur jamais obtenu : ce navigateur le refuse, on tournera la tête en glissant. */
  private lockFailed() {
    if (!this.everLocked) this.noLock = ui.fp.drag = true;
  }

  private unlock() {
    if (!this.locked) return;
    this.releasing = true;
    document.exitPointerLock();
  }

  private lockChange() {
    const l = this.locked;
    ui.fp.locked = l;
    if (l) {
      this.everLocked = true;
      this.noLock = ui.fp.drag = false;
      if (!this.on || this.blocked) this.unlock();
      return;
    }
    const own = this.releasing;
    this.releasing = false;
    this.releaseAll();
    if (own || !this.on || this.blocked) return;
    // Échap libère le pointeur sans que la page reçoive la touche : c'est une sortie de la vue.
    // Changer de fenêtre le libère aussi : la vue reste, un clic la reprend.
    setTimeout(() => { if (this.on && !this.blocked && !this.locked && document.hasFocus()) this.host.exitFirstPerson(); }, 90);
  }

  /** Menu, dialogue ou discussion : tout se relâche, le pointeur est rendu, puis repris à la fermeture. */
  setBlocked(v: boolean) {
    if (!this.on || v === this.blocked) return;
    this.blocked = v;
    this.releaseAll();
    if (v) this.unlock();
    else this.lock();
  }

  releaseAll() {
    this.host.fpDrop();
    this.down.clear();
    this.mouseHit = this.touchHit = this.pad.hit = false;
    this.hitUntil = 0;
    this.stick.id = this.lookId = -1;
    this.stick.dx = this.stick.dy = 0;
    this.pad.fwd = this.pad.side = 0;
  }

  // ------------------------------------------------------------ clavier

  static actionOf(code: string): FpAction | null {
    for (const a of Object.keys(keysFpv) as FpAction[]) if (keysFpv[a] === code) return a;
    return ARROWS[code] ?? null;
  }

  /** Vrai si la touche sert ici (elle ne doit pas défiler la page ni changer de champ). */
  keyDown(e: KeyboardEvent): boolean {
    const a = FirstPerson.actionOf(e.code);
    if (!a) return false;
    if (e.repeat || this.blocked) return true;
    this.device('kbm');
    this.press(a, true);
    return true;
  }

  keyUp(code: string) {
    const a = FirstPerson.actionOf(code);
    if (a) this.press(a, false);
  }

  /** Action enfoncée ou relâchée (clavier, manette, bouton à l'écran). */
  press(a: FpAction, down: boolean) {
    if (down ? this.down.has(a) : !this.down.delete(a)) return;
    if (down) this.down.add(a);
    if (!MOVES.includes(a)) this.host.fpAction(a, down);
  }

  /** Bouton d'attaque à l'écran. */
  attack(down: boolean) {
    this.touchHit = down;
    if (down) this.hitUntil = performance.now() + 220;
  }

  /** Bouton à l'écran enfoncé : il agit, et le même doigt peut continuer à tourner la tête. */
  hold(a: FpAction | 'hit', e: PointerEvent) {
    if (this.blocked) return;
    if (e.pointerType === 'touch') this.device('touch');
    if (this.lookId < 0) { this.lookId = e.pointerId; this.lookAt = { x: e.clientX, y: e.clientY }; }
    if (a === 'hit') this.attack(true); else this.press(a, true);
  }

  drop(a: FpAction | 'hit', e: PointerEvent) {
    if (a === 'hit') this.attack(false); else this.press(a, false);
    if (e.pointerId === this.lookId) this.lookId = -1;
  }

  private device(d: 'kbm' | 'pad' | 'touch') {
    if (ui.fp.device !== d) ui.fp.device = d;
  }

  // ------------------------------------------------------------ souris et doigts

  private turn(dx: number, dy: number, k: number) {
    k *= settings.fpSens;
    this.yaw -= dx * k;
    this.pitch = Math.max(PITCH_DOWN, Math.min(PITCH_UP, this.pitch - dy * k * (settings.fpInvertY ? -1 : 1)));
  }

  pointerDown(e: PointerEvent) {
    if (this.blocked) return;
    if (e.pointerType === 'touch') {
      this.device('touch');
      const box = this.canvas.getBoundingClientRect();
      if (this.stick.id < 0 && e.clientX - box.left < box.width * STICK_ZONE) this.stick = { id: e.pointerId, ox: e.clientX, oy: e.clientY, dx: 0, dy: 0 };
      else if (this.lookId < 0) { this.lookId = e.pointerId; this.lookAt = { x: e.clientX, y: e.clientY }; }
      return;
    }
    this.device('kbm');
    if (e.button === 2) { this.host.fpOrder(); return; }
    if (e.button !== 0) return;
    if (!this.locked && !this.noLock) { this.lock(); return; }
    this.mouseHit = true;
    this.hitUntil = performance.now() + 220;
    if (this.noLock) { this.lookId = e.pointerId; this.lookAt = { x: e.clientX, y: e.clientY }; }
  }

  pointerMove(e: PointerEvent) {
    if (e.pointerId === this.stick.id) {
      const s = this.stick;
      s.dx = e.clientX - s.ox; s.dy = e.clientY - s.oy;
      const l = Math.hypot(s.dx, s.dy);
      // le manche suit le pouce qui s'éloigne : revenir en arrière répond tout de suite
      if (l > STICK_R) { const k = (l - STICK_R) / l; s.ox += s.dx * k; s.oy += s.dy * k; s.dx -= s.dx * k; s.dy -= s.dy * k; }
    } else if (e.pointerId === this.lookId) {
      const k = e.pointerType === 'touch' ? 0.0052 * (this.aimNear ? 0.6 : 1) : 0.0045;
      this.turn(e.clientX - this.lookAt.x, e.clientY - this.lookAt.y, k);
      this.lookAt = { x: e.clientX, y: e.clientY };
    }
  }

  pointerUp(e: PointerEvent) {
    if (e.pointerId === this.stick.id) { this.stick.id = -1; this.stick.dx = this.stick.dy = 0; }
    if (e.pointerId === this.lookId) this.lookId = -1;
    if (e.pointerType !== 'touch' && e.button === 0) this.mouseHit = false;
  }

  // ------------------------------------------------------------ manette

  /** Lue à chaque image, aussi en vue d'ensemble : Select y fait entrer dans la vue du héros. */
  pollPad(dt: number) {
    const gp = navigator.getGamepads?.().find((g) => g && g.connected && g.mapping === 'standard');
    if (!gp) { this.pad.fwd = this.pad.side = 0; this.pad.hit = false; return; }
    const ax = (i: number) => { const v = gp.axes[i] ?? 0, a = Math.abs(v); return a < 0.18 ? 0 : (Math.sign(v) * (a - 0.18)) / 0.82; };
    const pressed = gp.buttons.map((b) => b.pressed || b.value > 0.35);
    const used = pressed.some(Boolean) || [0, 1, 2, 3].some((i) => ax(i));
    if (used && this.on) this.device('pad');
    const was = this.pad.was;
    for (const [a, def] of Object.entries(PAD_BUTTONS) as [FpAction | 'hit', [number, string]][]) {
      const now = !!pressed[def[0]], before = !!was[def[0]];
      if (now === before) continue;
      if (a === 'hit') { this.pad.hit = now && !this.blocked; if (now) this.hitUntil = performance.now() + 220; } else if (a === 'fpv') { if (now) this.host.fpAction('fpv', true); } else if (this.on && !this.blocked) this.press(a, now);
      else if (!now) this.press(a, false);
    }
    this.pad.was = pressed;
    if (!this.on || this.blocked) return;
    this.pad.side = ax(0);
    this.pad.fwd = -ax(1);
    // le regard ralentit sur un ennemi : on le garde plus facilement au centre
    const lx = ax(2), ly = ax(3), slow = this.aimNear ? 0.6 : 1;
    if (lx || ly) this.turn(lx * Math.abs(lx) * dt * 1000 * slow, ly * Math.abs(ly) * dt * 640 * slow, 0.0032);
  }

  // ------------------------------------------------------------ marche

  /** Direction voulue dans le repère du regard : en avant, à droite, allure 0 à 3. */
  private want() {
    let fwd = (this.down.has('fwd') ? 1 : 0) - (this.down.has('back') ? 1 : 0);
    let side = (this.down.has('right') ? 1 : 0) - (this.down.has('left') ? 1 : 0);
    let m = fwd || side ? 1 : 0;
    if (!m) {
      const touch = this.stick.id >= 0;
      fwd = touch ? -this.stick.dy / STICK_R : this.pad.fwd;
      side = touch ? this.stick.dx / STICK_R : this.pad.side;
      m = Math.min(1, Math.hypot(fwd, side));
    }
    return { fwd, side, pace: m > 0.82 ? 3 : m > 0.5 ? 2 : m > 0.14 ? 1 : 0 };
  }

  /** État reçu du serveur : mesure du délai, puis écart entre sa position et celle qu'on montrait à ce moment-là. */
  onSnapshot(s: Snapshot, hi: number, now: number) {
    if (hi < 0) return;
    this.speed = s.hSpeed[hi];
    this.gameSpeed = s.speed || 1;
    this.towers = [];
    for (let i = 0; i < s.tCount; i++) this.towers.push(this.map.slots[s.tSlot[i]]);
    const q = s.hSeq[hi];
    if (q !== this.acked) {
      this.acked = q;
      const at = this.sentAt[q];
      if (at) this.lag += (Math.max(0, Math.min(600, now - at - TICK_MS)) - this.lag) * 0.3;
    }
    if (!this.on || !this.leading || !this.hist.length) return;
    let ui_ = -1;
    for (let i = 0; i < s.uCount; i++) if (s.uId[i] === s.hUnit[hi]) { ui_ = i; break; }
    if (ui_ < 0) return;
    const t = now - this.lag, h = this.hist;
    let k = h.length - 1;
    while (k > 0 && h[k].t > t) k--;
    const a = h[k], b = h[Math.min(h.length - 1, k + 1)];
    const u = b.t > a.t ? Math.max(0, Math.min(1, (t - a.t) / (b.t - a.t))) : 0;
    this.err.x = s.uX[ui_] - (a.x + (b.x - a.x) * u);
    this.err.z = s.uZ[ui_] - (a.z + (b.z - a.z) * u);
    if (Math.hypot(this.err.x, this.err.z) > JUMP) this.correct(1);
  }

  private correct(k: number) {
    const cx = this.err.x * k, cz = this.err.z * k;
    this.err.x -= cx; this.err.z -= cz;
    this.x += cx; this.z += cz;
    for (const h of this.hist) { h.x += cx; h.z += cz; }
  }

  /** `unit` : héros dans l'image interpolée (`busy` : il exécute un ordre) ; `frozen` : partie en pause. */
  update(dt: number, unit: { x: number; z: number; busy: boolean }, frozen: boolean) {
    const now = performance.now();
    const w = this.blocked ? { fwd: 0, side: 0, pace: 0 } : this.want();
    const auto = (settings.fpAuto || ui.fp.device === 'touch') && this.aimNear && !w.pace && this.leading;
    const hit = !this.blocked && (this.mouseHit || this.touchHit || this.pad.hit || now < this.hitUntil || auto);
    // une touche reprend la main ; l'ordre au sol accompli aussi
    if (!this.leading && (w.pace || hit || (!unit.busy && now - this.orderAt > 500))) this.lead();
    this.pace = this.leading ? w.pace : 0;
    this.hit = hit;
    if (!this.leading) {
      // le héros marche seul : la vue le suit, en résorbant l'écart laissé par la conduite directe
      const k = Math.exp(-dt / 0.15);
      this.off.x *= k; this.off.z *= k;
      this.x = unit.x + this.off.x;
      this.z = unit.z + this.off.z;
      return;
    }
    const look = toHeading(this.yaw);
    const d = { dir: w.pace ? toHeading(this.yaw - Math.atan2(w.side, w.fwd)) : look, look, pace: w.pace, hit };
    if (!frozen) {
      if (d.pace) driveMove(this.ground, this.towers, this, d.dir, driveStep(this.speed, d) * dt * 20 * this.gameSpeed);
      this.correct(1 - Math.exp(-dt / (Math.hypot(this.err.x, this.err.z) > DASH ? 0.06 : 0.15)));
      this.hist.push({ t: now, x: this.x, z: this.z });
      while (this.hist.length > 2 && this.hist[1].t < now - 900) this.hist.shift();
      this.push(d, now);
    }
  }

  /** Envoie la marche : aussitôt qu'une touche change, à petits pas quand le regard tourne, et un rappel régulier. */
  private push(d: { dir: number; look: number; pace: number; hit: boolean }, now: number) {
    const l = this.last, aim = d.hit ? this.aimId : -1;
    const change = d.pace !== l.pace || d.hit !== l.hit || aim !== l.aim;
    const turned = d.look !== l.look || d.dir !== l.dir;
    const active = d.pace > 0 || d.hit;
    const since = now - this.lastSent;
    const every = active ? 90 : this.host.local ? 2000 : 160;
    if (!(change && since > 25) && !(turned && since >= every) && since < (active ? 250 : 2000)) return;
    this.last = { ...d, aim };
    this.lastSent = now;
    this.seq = (this.seq + 1) & 255;
    this.sentAt[this.seq] = now;
    const v = packDrive({ ...d, seq: this.seq });
    this.host.send(aim >= 0 ? { k: 'hdir', v, e: aim } : { k: 'hdir', v });
  }

  /** Un ordre au sol vient de partir : le héros y va seul, la vue le suit sans à-coup. */
  follow(unit: { x: number; z: number }) {
    this.leading = false;
    this.orderAt = performance.now();
    this.off.x = this.x - unit.x;
    this.off.z = this.z - unit.z;
  }

  // ------------------------------------------------------------ caméra

  /** cycle du pas (deux pas par tour), ampleur de la marche : partagés avec les mains */
  stride = 0;
  walk = 0;
  /** à chaque pied posé */
  onStep: (() => void) | null = null;
  private eyeY = NaN;
  private rec = { p: 0, vp: 0, r: 0, vr: 0 };
  private px = 0;
  private pz = 0;

  /** Choc : la tête part en arrière et penche du côté opposé au coup. */
  kick(force: number, side = 0) {
    if (reducedMotion()) return;
    this.rec.vp += force * 11;
    this.rec.vr -= side * force * 13;
  }

  /** Pose des yeux : hauteur du sol lissée, léger balancement de la marche, recul des coups. */
  camera(dt: number, floor: number, eyeH: number) {
    const y = floor + eyeH;
    this.eyeY = Number.isNaN(this.eyeY) || Math.abs(this.eyeY - y) > 1.5 ? y : this.eyeY + (y - this.eyeY) * (1 - Math.exp(-dt / 0.09));
    const dist = Math.hypot(this.x - this.px, this.z - this.pz);
    this.px = this.x; this.pz = this.z;
    const v = dt > 0 && dist < 1 ? dist / dt : 0;
    this.walk += (Math.min(1, v / 2.6) - this.walk) * (1 - Math.exp(-dt / 0.12));
    const before = Math.floor(this.stride / Math.PI);
    if (v > 0.3) this.stride += (dist / 1.1) * Math.PI;
    if (Math.floor(this.stride / Math.PI) !== before) this.onStep?.();
    // ressort amorti du recul
    const k = 190, c = 21, r = this.rec, h = Math.min(dt, 0.033);
    r.vp += (-k * r.p - c * r.vp) * h; r.p += r.vp * h;
    r.vr += (-k * r.r - c * r.vr) * h; r.r += r.vr * h;
    const calm = reducedMotion() ? 0 : this.walk;
    const side = Math.cos(this.stride) * 0.022 * calm;
    const lx = Math.sin(this.yaw), lz = Math.cos(this.yaw);
    return {
      x: this.x - lz * side, y: this.eyeY - Math.abs(Math.cos(this.stride)) * 0.045 * calm, z: this.z + lx * side,
      yaw: this.yaw, pitch: Math.max(-1.35, Math.min(1.2, this.pitch + r.p)), roll: r.r + Math.cos(this.stride) * 0.004 * calm, fov: settings.fpFov,
    };
  }
}
