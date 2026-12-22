import * as THREE from 'three';
import { K, ensureModels, model } from '../art/models';
import { WEAPON_STYLE } from '../art/weapons';
import { InstPool, skinMul } from './InstPool';

/**
 * Pose d'une main : vers l'extérieur, vers le haut, vers l'avant (unités de vue), puis tangage, lacet et roulis en degrés.
 * Tangage > 0 : l'arme penche vers l'avant ; lacet > 0 : vers le milieu de l'écran ; roulis > 0 : vers l'extérieur.
 * Les deux mains se décrivent comme la droite : la gauche est son reflet.
 */
type Pose = readonly [number, number, number, number, number, number];
/** un coup : élan, contact, fin du geste */
interface Swing { up: Pose; mid: Pose; end: Pose }
interface Moves {
  idle: Pose;
  /** ennemi tout proche, sans frapper : la garde se lève */
  guard: Pose;
  /** main gauche : au repos, en garde, au lancer d'un sort */
  left: Pose; leftGuard: Pose; leftCast: Pose;
  /** main droite pendant un sort */
  cast: Pose;
  swings: Swing[];
  /** coup lourd (bond, onde de choc) */
  slam: Swing;
  /** bout de l'arme, d'où partent les projectiles ; pied de la lame, pour la traînée */
  tip: number; root: number;
  /** traînée de lame : sa couleur, ou null */
  trail: number | null;
}

const OVERHEAD: Swing = { up: [0.16, 0.2, 0.36, -48, 12, 8], mid: [0.1, 0.06, 0.66, 52, 6, 0], end: [0.06, -0.3, 0.6, 112, 4, -4] };
const SWORD: Moves = {
  idle: [0.3, -0.24, 0.5, 36, 22, -6],
  guard: [0.25, -0.2, 0.5, 18, 46, -32],
  left: [0.29, -0.27, 0.46, 12, 20, 12], leftGuard: [0.24, -0.27, 0.4, 4, 26, 4], leftCast: [0.13, -0.1, 0.56, -62, 12, -8],
  cast: [0.32, -0.2, 0.44, 8, 26, 14],
  swings: [
    { up: [0.34, 0.08, 0.4, -34, 24, 30], mid: [0.08, 0, 0.64, 66, 42, -34], end: [-0.24, -0.25, 0.5, 100, 66, -66] },
    { up: [-0.14, -0.06, 0.4, 22, 74, -78], mid: [0.08, -0.05, 0.64, 82, 22, -6], end: [0.4, -0.12, 0.46, 88, -34, 40] },
  ],
  slam: OVERHEAD,
  tip: 0.98, root: 0.2, trail: 0xfff3d6,
};
const HAMMER: Moves = {
  idle: [0.27, -0.21, 0.5, 18, 26, 2],
  guard: [0.3, -0.12, 0.42, -8, 22, 10],
  left: [0.34, -0.36, 0.52, 8, 62, 10], leftGuard: [0.22, -0.24, 0.6, 0, 78, 4], leftCast: [0.16, -0.17, 0.64, -6, 86, 0],
  cast: [0.3, -0.05, 0.42, -12, 20, 10],
  swings: [
    { up: [0.26, 0.18, 0.36, -46, 14, 16], mid: [0.12, 0.05, 0.66, 56, 12, -12], end: [0, -0.28, 0.58, 108, 14, -26] },
    { up: [0.36, 0.02, 0.36, -6, 6, 58], mid: [0.12, -0.02, 0.66, 74, 34, 4], end: [-0.22, -0.16, 0.54, 92, 62, -34] },
  ],
  slam: OVERHEAD,
  tip: 0.62, root: 0.4, trail: 0xffe2a8,
};
const STAFF: Moves = {
  idle: [0.26, -0.27, 0.5, 38, 10, -8],
  guard: [0.23, -0.23, 0.5, 34, 20, -20],
  left: [0.27, -0.3, 0.4, -4, 16, 6], leftGuard: [0.2, -0.22, 0.46, -28, 16, 0], leftCast: [0.12, -0.1, 0.58, -66, 10, -8],
  cast: [0.22, -0.06, 0.46, 6, 8, -6],
  swings: [
    { up: [0.26, -0.19, 0.34, 20, 8, 2], mid: [0.15, -0.14, 0.62, 50, 10, -10], end: [0.14, -0.17, 0.66, 56, 10, -12] },
    { up: [0.3, -0.2, 0.36, 22, 2, 18], mid: [0.13, -0.13, 0.62, 52, 18, -16], end: [0.1, -0.17, 0.64, 60, 20, -22] },
  ],
  slam: OVERHEAD,
  tip: 0.86, root: 0.5, trail: null,
};
/** lance-fioles : tenu presque à l'horizontale, il recule au départ de la fiole */
const LAUNCHER: Moves = {
  idle: [0.25, -0.245, 0.46, 66, 10, -8],
  guard: [0.23, -0.225, 0.47, 73, 10, -8],
  left: [0.2, -0.33, 0.44, 0, 18, 10], leftGuard: [0.17, -0.3, 0.46, -8, 20, 6], leftCast: [0.12, -0.1, 0.56, -60, 12, -6],
  cast: [0.24, -0.16, 0.38, 30, 8, 4],
  swings: [{ up: [0.23, -0.225, 0.5, 73, 10, -8], mid: [0.22, -0.215, 0.52, 73, 10, -8], end: [0.24, -0.17, 0.35, 42, 10, -4] }],
  slam: OVERHEAD,
  tip: 0.8, root: 0.4, trail: null,
};
/** arc : tenu de la main gauche, penché ; la droite tient la corde, sa pose se déduit de l'encoche */
const BOW: Moves = {
  idle: [0.11, -0.235, 0.58, -4, -14, 42],
  guard: [-0.012, -0.2, 0.6, -9, -17, 30],
  left: [0.3, -0.36, 0.3, 30, 10, 10], leftGuard: [0.3, -0.36, 0.3, 30, 10, 10], leftCast: [0.26, -0.2, 0.36, 10, 10, 10],
  cast: [0.05, -0.06, 0.6, -34, -10, 24],
  swings: [], slam: OVERHEAD,
  tip: 0.1, root: 0, trail: null,
};
const MOVES: (Moves | null)[] = [null, SWORD, BOW, HAMMER, STAFF, STAFF, LAUNCHER];

/** ouverture de vue pour laquelle les poses sont réglées (tangente du demi-angle) */
const REF_TAN = Math.tan((50 * Math.PI) / 360);
/** part de l'élan avant que l'arme ne parte, part du geste faite au contact, durées de la fin du geste et du retour (s) */
const WIND = 0.6, CONTACT = 0.58, FOLLOW = 0.1, BACK = 0.3;
const DEG = Math.PI / 180;
/** taille des mains à l'écran (les poses donnent leur place, pas leur grosseur) */
const SIZE = 0.7;
/** poignets des mains sculptées (POIGNET dans mains.py) ; épaule droite, d'où part l'avant-bras */
const WRIST = { poing: new THREE.Vector3(-0.042, -0.018, -0.104), libre: new THREE.Vector3(0, -0.002, -0.015) };
const SHOULDER = new THREE.Vector3(-0.34, -0.52, -0.06);
const TRAIL_N = 14;
/** hauteur de l'encoche sur la corde (repère de l'arc) */
const NOCK = 0.075;

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const mix = (a: Pose, b: Pose, t: number): Pose => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t), lerp(a[3], b[3], t), lerp(a[4], b[4], t), lerp(a[5], b[5], t)];
/** courbe élan → contact → fin (le contact est sur la courbe, à CONTACT) */
function along(s: Swing, t: number): Pose {
  return t < CONTACT ? mix(s.up, s.mid, (t / CONTACT) ** 1.4) : mix(s.mid, s.end, 1 - (1 - (t - CONTACT) / (1 - CONTACT)) ** 2);
}

export interface HandsInput {
  camera: THREE.PerspectiveCamera;
  aspect: number;
  /** présence à l'écran, 0 (baissées) à 1 */
  show: number;
  yaw: number; pitch: number;
  stride: number; walk: number;
  /** attaque tenue ; cible à portée ; ennemi au contact ; sort en cours de visée */
  hit: boolean; near: boolean; guard: boolean; prep: boolean;
  /** tireur : il ne lâche son tir que sur une cible */
  ranged: boolean;
  /** délai entre le clic et l'effet vu à l'écran, temps entre deux coups (s) */
  lead: number; period: number;
  frozen: boolean;
  calm: boolean;
}

/** Mains et arme du héros vu de l'intérieur : sculptées en Python (art/models/mains.py), posées et animées ici. */
export class Hands {
  private group = new THREE.Group();
  private right = new THREE.Group();
  private rightArm = new THREE.Group();
  /** reflet : tout ce qui est dedans est décrit comme la main droite */
  private mirror = new THREE.Group();
  private left = new THREE.Group();
  private leftArm = new THREE.Group();
  /** poignet de chaque main, dans son repère */
  private wristR = WRIST.poing;
  private wristL = WRIST.libre;
  private pools: InstPool[] = [];
  private bow: { strings: THREE.Mesh[]; arrow: THREE.Group } | null = null;
  private trail: THREE.Mesh | null = null;
  private trailPts: { a: THREE.Vector3; b: THREE.Vector3; t: number }[] = [];
  private mv: Moves;
  private style: number;
  private disposed = false;
  private ready = false;
  /** l'arme part : le geste fend l'air */
  onSwing: (() => void) | null = null;
  private whooshed = false;

  private t = 0;
  /** coup prévu : début de l'élan et moment du contact ; dernier contact */
  private plan: { start: number; at: number } | null = null;
  private last = -9;
  private swing = 0;
  private lastSwing = 0;
  private slamAt = -9;
  private castAt = -9;
  private guard = 0;
  private prep = 0;
  private draw = 0.12;
  /** décalages amortis : retard sur le regard, choc */
  private sway = { x: 0, y: 0, vx: 0, vy: 0 };
  private jolt = { p: 0, v: 0, side: 1 };
  private prevYaw = NaN;
  private prevPitch = 0;

  constructor(private scene: THREE.Object3D, private kind: number, private skin: number, private team: number) {
    this.style = WEAPON_STYLE[kind] ?? 1;
    this.mv = MOVES[this.style] ?? SWORD;
    this.group.matrixAutoUpdate = false;
    this.group.visible = false;
    this.group.name = 'mains';
    this.mirror.scale.x = -1;
    this.mirror.add(this.left, this.leftArm);
    this.group.add(this.right, this.rightArm, this.mirror);
    for (const g of [this.right, this.rightArm, this.left, this.leftArm]) g.scale.setScalar(SIZE);
    scene.add(this.group);
    void this.load();
  }

  private async load() {
    const k = this.kind, bow = this.style === 2;
    await ensureModels([K.hands(k, 'poing'), K.hands(k, 'libre'), K.hands(k, 'bras'), K.weapon(k), ...(bow ? [K.handBow, K.handArrow] : k === 3 ? [K.handShield] : [])]);
    if (this.disposed) return;
    this.piece(K.hands(k, 'poing'), this.right);
    this.piece(K.hands(k, 'bras'), this.rightArm);
    this.piece(K.hands(k, 'bras'), this.leftArm);
    if (bow || k === 3) this.wristL = WRIST.poing;
    if (bow) {
      this.piece(K.hands(k, 'poing'), this.left);
      this.piece(K.handBow, this.left);
      const arrow = new THREE.Group();
      this.piece(K.handArrow, arrow);
      this.left.add(arrow);
      const geo = new THREE.CylinderGeometry(0.0034, 0.0034, 1, 6).translate(0, 0.5, 0);
      const mat = new THREE.MeshBasicMaterial({ color: 0xf0e2c0 });
      const strings = [0, 1].map(() => this.front(new THREE.Mesh(geo, mat)));
      this.left.add(...strings);
      this.bow = { strings, arrow };
    } else {
      // l'épée longue de l'Épéiste et le lance-fioles, faits pour être vus de haut, boucheraient la vue
      this.piece(K.weapon(k), this.right, k === 1 ? 0.82 : k === 6 ? 0.84 : 1);
      if (k === 3) {
        // le bouclier est modelé pour le bras gauche : il sort du reflet
        this.piece(K.hands(k, 'poing'), this.left);
        const flip = new THREE.Group();
        flip.scale.x = -1;
        this.piece(K.handShield, flip);
        this.left.add(flip);
      } else this.piece(K.hands(k, 'libre'), this.left);
    }
    if (this.mv.trail !== null) this.makeTrail(this.mv.trail);
    this.ready = true;
  }

  private piece(key: string, parent: THREE.Object3D, size = 1) {
    const m = model(key);
    if (!m) return;
    const p = new InstPool(m.geo, 1, parent, false, m.map);
    p.lodMax = 0;
    p.setLod(0);
    p.begin();
    p.push(0, 0, 0, 0, size);
    p.setSkin(0, skinMul(this.skin));
    p.setTeam(0, this.team);
    p.end();
    this.front(p.mesh);
    this.pools.push(p);
  }

  /** Dessiné devant tout le reste : une main ne disparaît jamais dans un mur ou un arbre. */
  private front<T extends THREE.Mesh>(m: T): T {
    m.frustumCulled = false;
    m.renderOrder = -10;
    m.onBeforeRender = (gl) => gl.getContext().depthRange(0, 0.04);
    m.onAfterRender = (gl) => gl.getContext().depthRange(0, 1);
    return m;
  }

  private makeTrail(color: number) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(TRAIL_N * 6), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('aFade', new THREE.BufferAttribute(new Float32Array(TRAIL_N * 4), 2).setUsage(THREE.DynamicDrawUsage));
    const idx: number[] = [];
    for (let i = 0; i < TRAIL_N - 1; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    g.setIndex(idx);
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      uniforms: { uColor: { value: new THREE.Color(color) } },
      vertexShader: 'attribute vec2 aFade; varying vec2 vF; void main() { vF = aFade; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      // plus dense au fil de la lame, effacée vers la garde et vers le début du geste
      fragmentShader: 'uniform vec3 uColor; varying vec2 vF; void main() { float a = vF.x * vF.x * smoothstep(0.0, 0.9, vF.y) * 0.55; gl_FragColor = vec4(uColor * a, a); }',
    });
    this.trail = this.front(new THREE.Mesh(g, m));
    this.trail.renderOrder = 5;
    this.trail.visible = false;
    this.group.add(this.trail);
  }

  // ------------------------------------------------------------ gestes

  /** Coup confirmé par la partie, au moment où ses effets apparaissent. */
  landed() {
    if (this.plan && this.plan.at - this.t < 0.22) this.plan = null;
    else if (this.t - this.last > 0.25) this.lastSwing = this.swing++;
    else return;
    this.last = this.t;
    this.finish();
  }

  private finish() {
    if (this.mv.swings.length) this.lastSwing = this.swing % this.mv.swings.length;
    this.swing++;
  }

  /** Tir de compétence : la corde claque hors cadence. */
  loose() {
    this.last = this.t;
    this.plan = null;
  }

  /** Sort, compétence ou objet : la main gauche se tend ; `heavy` : l'arme s'abat. */
  cast(heavy = false) {
    if (heavy) this.slamAt = this.t;
    else this.castAt = this.t;
  }

  hurt() {
    this.jolt.v += 9;
    this.jolt.side = -this.jolt.side;
  }

  // ------------------------------------------------------------ image

  update(dt: number, o: HandsInput) {
    this.group.visible = this.ready && o.show > 0.01;
    if (!this.group.visible) { this.plan = null; this.prevYaw = NaN; this.trailPts.length = 0; return; }
    dt = Math.min(dt, 0.05);
    if (o.frozen) dt = 0;
    this.t += dt;
    const t = this.t, mv = this.mv, bow = this.style === 2;
    // ---- rythme : le premier coup part au clic, les suivants à la cadence du héros
    const active = o.hit && (!o.ranged || o.near);
    if (this.plan && t >= this.plan.at) { this.last = this.plan.at; this.finish(); this.plan = null; }
    if (!this.plan && active) {
      const at = Math.max(t + o.lead, this.last + o.period);
      this.whooshed = false;
      this.plan = { start: Math.max(t, at - Math.max(o.lead, 0.34)), at };
    } else if (this.plan && !active && this.plan.at - t > o.lead) this.plan = null;
    const k = (target: number, cur: number, tau: number) => cur + (target - cur) * (1 - Math.exp(-dt / tau));
    this.guard = k(o.guard && !o.hit ? 1 : 0, this.guard, 0.11);
    this.prep = k(o.prep ? 1 : 0, this.prep, 0.08);
    const castU = (t - this.castAt) / 0.55, cast = Math.max(this.prep * 0.8, castU >= 0 && castU < 1 ? Math.sin(Math.PI * Math.sqrt(castU)) : 0);

    // ---- poses
    let R = mix(mix(mv.idle, mv.guard, this.guard), mv.cast, cast);
    let L = mix(mix(mv.left, mv.leftGuard, this.guard), mv.leftCast, cast);
    let cutting = false;
    if (!bow) {
      const since = t - this.last, back = Math.min(BACK, o.period * 0.55);
      if (since < FOLLOW + back) {
        const s = mv.swings[this.lastSwing % mv.swings.length];
        R = since < FOLLOW ? along(s, CONTACT + (1 - CONTACT) * (since / FOLLOW)) : mix(s.end, R, ease((since - FOLLOW) / back));
        cutting = since < FOLLOW * 1.2;
      }
      if (this.plan && t >= this.plan.start) {
        const s = mv.swings[this.swing % mv.swings.length], u = (t - this.plan.start) / (this.plan.at - this.plan.start);
        if (u < WIND) R = mix(R, s.up, ease(u / WIND));
        else { R = along(s, ((u - WIND) / (1 - WIND)) * CONTACT); cutting = true; if (!this.whooshed) { this.whooshed = true; this.onSwing?.(); } }
      }
      const slam = (t - this.slamAt) / 0.62;
      if (slam >= 0 && slam < 1) {
        // l'arme monte pendant le bond et s'abat quand l'onde de choc part (0,32 s)
        const s = mv.slam;
        if (slam < 0.36) R = mix(R, s.up, ease(slam / 0.3));
        else if (slam < 0.62) { R = along(s, (slam - 0.36) / 0.26); cutting = true; } else R = mix(s.end, R, ease((slam - 0.62) / 0.38));
      }
    }

    // ---- balancement de la marche, retard sur le regard, respiration, choc
    const calm = o.calm ? 0 : 1, w = this.walkAmp(o.walk) * calm;
    if (Number.isNaN(this.prevYaw)) { this.prevYaw = o.yaw; this.prevPitch = o.pitch; }
    const dy = o.yaw - this.prevYaw, dp = o.pitch - this.prevPitch;
    this.prevYaw = o.yaw; this.prevPitch = o.pitch;
    const s = this.sway;
    s.vx += Math.max(-0.2, Math.min(0.2, dy)) * 5.5 * calm; s.vy += Math.max(-0.2, Math.min(0.2, dp)) * 4.5 * calm;
    for (let n = 0; n < 2; n++) {
      const h = dt / 2;
      s.vx += (-150 * s.x - 19 * s.vx) * h; s.vy += (-150 * s.y - 19 * s.vy) * h;
      s.x += s.vx * h; s.y += s.vy * h;
      const j = this.jolt;
      j.v += (-220 * j.p - 20 * j.v) * h; j.p += j.v * h;
    }
    const sx = Math.max(-0.09, Math.min(0.09, s.x)), sy = Math.max(-0.07, Math.min(0.07, s.y));
    const bobX = Math.cos(o.stride) * 0.017 * w, bobY = -Math.abs(Math.sin(o.stride)) * 0.02 * w, breath = Math.sin(t * 1.9) * 0.0035 * calm;
    const drop = (1 - ease(o.show)) * 0.5;
    const jp = this.jolt.p * calm;
    // écran étroit (téléphone debout) : les mains se rapprochent du centre et s'éloignent un peu
    const narrow = Math.max(0.5, Math.min(1, o.aspect / 1.25)), away = 1 + (1 - narrow) * 0.25, size = SIZE * (1 - (1 - narrow) * 0.4);
    const pose = (g: THREE.Group, p: Pose, side: number) => {
      g.scale.setScalar(size);
      g.position.set(-(p[0] * narrow + (bobX + sx) * side), p[1] + bobY * (side > 0 ? 1 : 0.8) + breath * side - sy - drop - jp * 0.05, p[2] * away - jp * 0.05);
      g.rotation.set((p[3] - jp * 9) * DEG, (p[4] - sx * side * 60) * DEG, (p[5] + jp * 7 * this.jolt.side * side + Math.cos(o.stride) * 1.4 * w) * DEG, 'YXZ');
    };
    if (bow) this.poseBow(pose, o, cast, dt);
    else { pose(this.right, R, 1); pose(this.left, L, -1); }

    // avant-bras : du poignet vers l'épaule, sous l'écran
    const arm = (g: THREE.Group, hand: THREE.Group, wrist: THREE.Vector3) => {
      hand.updateMatrix();
      g.scale.setScalar(size);
      g.position.copy(wrist).applyMatrix4(hand.matrix);
      V1.set(SHOULDER.x * narrow, SHOULDER.y, SHOULDER.z).sub(g.position).normalize();
      g.quaternion.setFromRotationMatrix(M1.lookAt(ZERO, V1, UP));
    };
    arm(this.rightArm, this.right, this.wristR);
    arm(this.leftArm, this.left, this.wristL);

    // ---- fixées à la caméra ; les poses sont réglées pour 50°, quelle que soit l'ouverture choisie
    const f = Math.tan((o.camera.fov * Math.PI) / 360) / (REF_TAN * (o.aspect < 1 ? 1.25 : 1));
    this.group.matrix.copy(o.camera.matrixWorld).multiply(M_FLIP).scale(V1.set(f, f, 1));
    this.group.updateMatrixWorld(true);
    this.updateTrail(cutting);
  }

  private walkAmp(w: number) { return w * w * (3 - 2 * w); }

  /** L'arc : encocher, tendre, lâcher. La main droite suit la corde, sauf quand elle va chercher une flèche. */
  private poseBow(pose: (g: THREE.Group, p: Pose, side: number) => void, o: HandsInput, cast: number, dt: number) {
    const b = this.bow!, t = this.t, since = t - this.last;
    const mv = this.mv;
    const aim = Math.max(this.guard, o.hit ? 1 : o.near ? 0.7 : 0);
    // temps du geste après un tir : la main descend au carquois puis revient encocher
    const fetch = Math.min(0.55, o.period * 0.62), u = since / fetch;
    let want = 0.1 + (o.near ? 0.25 : 0) + cast * 0.7;
    if (this.plan) want = Math.max(want, ease(1 - (this.plan.at - t - 0.04) / Math.max(0.12, Math.min(0.4, this.plan.at - Math.max(this.plan.start, this.last + fetch)))));
    this.draw = u < 1 ? 0 : this.draw + (want - this.draw) * (1 - Math.exp(-dt / (this.plan ? 0.012 : 0.09)));
    let L = mix(mix(mv.idle, mv.guard, aim), mv.cast, cast * 0.7);
    // le tir pousse l'arc vers l'avant
    const kick = since < 0.22 ? Math.sin((since / 0.22) * Math.PI) : 0;
    L = [L[0], L[1] + kick * 0.012, L[2] + kick * 0.035, L[3] - kick * 5, L[4], L[5]];
    pose(this.left, L, -1);
    this.left.updateMatrix();
    // corde : de chaque pointe à l'encoche, qui tremble juste après le tir
    const shake = since < 0.3 ? Math.sin(since * 150) * 0.012 * (1 - since / 0.3) : 0;
    const nz = -0.018 - this.draw * 0.3 + shake;
    b.strings.forEach((m, i) => {
      const y = i ? 0.45 : -0.45, dy = NOCK - y, dz = nz + 0.018, l = Math.hypot(dy, dz);
      m.position.set(0, y, -0.018);
      m.scale.set(1, l, 1);
      m.quaternion.setFromUnitVectors(UP, V1.set(0, dy / l, dz / l));
    });
    // la flèche repose sur le poing, contre le bois
    b.arrow.position.set(0, NOCK, nz);
    b.arrow.rotation.y = Math.atan2(0.036, 0.1 - nz);
    b.arrow.visible = u >= 0.62;
    // main sur la corde (repère de l'arc, sorti du reflet), ou en route vers le carquois
    V1.set(0, NOCK - 0.01, nz - 0.012).applyMatrix4(this.left.matrix);
    const hold: Pose = [V1.x, V1.y, V1.z, L[3], -L[4] + 4, -L[5]];
    const down: Pose = [0.34, -0.42, 0.2, 40, 10, 20];
    const g = u < 0.4 ? ease(u / 0.4) : u < 0.75 ? 1 - ease((u - 0.4) / 0.35) : 0;
    const p = mix(hold, down, Math.max(0, Math.min(1, g)));
    this.right.position.set(-p[0], p[1], p[2]);
    this.right.rotation.set(p[3] * DEG, p[4] * DEG, p[5] * DEG, 'YXZ');
  }

  private updateTrail(cutting: boolean) {
    const m = this.trail;
    if (!m) return;
    const pts = this.trailPts, t = this.t;
    if (cutting) {
      this.right.updateMatrix();
      const at = (y: number) => new THREE.Vector3(0, y, 0.03).applyMatrix4(this.right.matrix);
      pts.unshift({ a: at(this.mv.root), b: at(this.mv.tip), t });
      if (pts.length > TRAIL_N) pts.pop();
    }
    while (pts.length && t - pts[pts.length - 1].t > 0.13) pts.pop();
    m.visible = pts.length > 2;
    if (!m.visible) return;
    const pos = m.geometry.attributes.position as THREE.BufferAttribute, fade = m.geometry.attributes.aFade as THREE.BufferAttribute;
    for (let i = 0; i < TRAIL_N; i++) {
      const p = pts[Math.min(i, pts.length - 1)], a = i < pts.length ? 1 - (t - p.t) / 0.13 : 0;
      pos.setXYZ(i * 2, p.a.x, p.a.y, p.a.z); pos.setXYZ(i * 2 + 1, p.b.x, p.b.y, p.b.z);
      fade.setXY(i * 2, a, 0); fade.setXY(i * 2 + 1, a, 1);
    }
    pos.needsUpdate = fade.needsUpdate = true;
  }

  /** Bout de l'arme dans le monde, d'où partent les projectiles du héros ; faux tant que les mains ne sont pas là. */
  muzzle(out: { x: number; y: number; z: number }): boolean {
    if (!this.group.visible) return false;
    const bow = this.style === 2;
    V1.set(0, bow ? NOCK : this.mv.tip, bow ? 0.35 : 0);
    (bow ? this.left : this.right).localToWorld(V1);
    out.x = V1.x; out.y = V1.y; out.z = V1.z;
    return true;
  }

  dispose() {
    this.disposed = true;
    for (const p of this.pools) p.dispose();
    this.bow?.strings.forEach((m) => { m.geometry.dispose(); (m.material as THREE.Material).dispose(); });
    if (this.trail) { this.trail.geometry.dispose(); (this.trail.material as THREE.Material).dispose(); }
    this.scene.remove(this.group);
  }
}

const M_FLIP = new THREE.Matrix4().makeRotationY(Math.PI);
const M1 = new THREE.Matrix4();
const ZERO = new THREE.Vector3();
const V1 = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
