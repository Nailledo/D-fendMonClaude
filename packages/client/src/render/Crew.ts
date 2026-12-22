import * as THREE from 'three';
import { BONES, METIERS, NP, POSE, figer, joieDe, rigOf, sample, solve, type Metier, type Pose, type Rig, type Vif } from '../art/crew';
import { K, model, type CrewSpot } from '../art/models';
import { settings } from '../settings';
import { InstPool, type PoolMats } from './InstPool';
import { crewBones, crewDepthMaterial, crewMaterial } from './materials';

/** couleurs des capuches : on distingue les archers d'une même tour */
const TEINTES: Record<string, number> = { vert: 0x5fb75c, bleu: 0x4aa6d6, rouge: 0xdc5b48, ocre: 0xe0a13c, violet: 0x9a6ad6, sable: 0xd9bf8e };
const teintes = new Map<string, readonly [number, number, number]>();
function teinteDe(c = 'vert') {
  let t = teintes.get(c);
  if (!t) { const k = new THREE.Color(TEINTES[c] ?? TEINTES.vert); teintes.set(c, (t = [k.r, k.g, k.b])); }
  return t;
}

const enum Etat { Repos, Charge, Tenu, Tir, Joie }

interface Membre {
  spot: CrewSpot;
  m: Metier;
  rig: Rig;
  geo: THREE.BufferGeometry;
  cur: Pose;
  etat: Etat;
  t0: number;
  d: number;
  /** dernier tir, et temps entre deux tirs de ce personnage */
  last: number;
  per: number;
  yaw: number;
  vyaw: number;
  phase: number;
  vif: Vif;
  vbal: number;
  ne: number;
}
interface Equipe { cle: string; liste: Membre[]; tour: number; alerte: number; ax: number; az: number; x: number; z: number; yaw: number }

/** coup porté par un travailleur (étincelles, copeaux) */
export interface Coup { x: number; y: number; z: number; k: string }

/** matériaux des équipages, partagés par toutes les scènes et jamais détruits : leurs shaders ne se compilent qu'une fois */
let partages: PoolMats | null = null;
const mats = () => (partages ??= { color: crewMaterial(), depth: crewDepthMaterial() });

const goal: Pose = new Float32Array(NP);
const angle = (d: number) => { d %= Math.PI * 2; return d > Math.PI ? d - Math.PI * 2 : d < -Math.PI ? d + Math.PI * 2 : d; };

/**
 * Habitants des tours : ils guettent, préparent leur tir, tirent à tour de rôle, travaillent, fêtent une amélioration.
 * Tous partagent une texture de poses (une ligne par personnage) : une seule draw call par métier.
 */
export class Crew {
  private pools = new Map<string, InstPool>();
  private equipes = new Map<number, Equipe>();
  private data = new Float32Array(0);
  private tex: THREE.DataTexture | null = null;
  private rows = 0;
  private n = 0;
  /** coups portés depuis la dernière lecture */
  readonly coups: Coup[] = [];

  constructor(private parent: THREE.Object3D) {}

  private grow(rows: number) {
    const old = this.data;
    this.rows = rows;
    this.data = new Float32Array(rows * BONES * 12);
    this.data.set(old);
    this.tex?.dispose();
    this.tex = new THREE.DataTexture(this.data, BONES * 3, rows, THREE.RGBAFormat, THREE.FloatType);
  }

  /** Un lot vide dès le chargement : les shaders des équipages sont prêts avant la première tour (voir `warmup`). */
  prechauffe() {
    const g = model(K.crew('archer'));
    if (!g) return;
    this.grow(32);
    crewBones.value = this.tex;
    const p = this.pool('archer', g.geo);
    p.end();
    p.mesh.userData.ombre = settings.shadows;
  }

  begin() {
    this.n = 0;
    for (const p of this.pools.values()) p.begin();
  }

  end() {
    for (const p of this.pools.values()) p.end();
    if (this.tex) { if (this.n) this.tex.needsUpdate = true; crewBones.value = this.tex; }
  }

  dispose() {
    this.tex?.dispose();
    if (crewBones.value === this.tex) crewBones.value = null;
  }

  private pool(modele: string, geo: THREE.BufferGeometry) {
    let p = this.pools.get(modele);
    if (!p) {
      p = new InstPool(geo, 8, this.parent, settings.shadows, null, mats());
      p.cull = true;
      p.fine = 0.6;
      p.softShadow = true;
      p.begin();
      this.pools.set(modele, p);
    }
    return p;
  }

  /** équipage d'une tour, créé à sa construction et renouvelé à chaque amélioration */
  private equipe(id: number, cle: string, x: number, z: number, yaw: number, time: number): Equipe | null {
    let e = this.equipes.get(id);
    if (e?.cle === cle) return e;
    const spots = model(cle)?.meta.crew ?? [], liste: Membre[] = [];
    spots.forEach((spot, i) => {
      const m = METIERS[spot.k], geo = m && model(K.crew(m.modele))?.geo;
      if (!geo) return;
      const seed = (id * 7.13 + i * 2.37) % 40;
      liste.push({
        spot, m, geo, rig: rigOf(geo), cur: m.repos.slice(), etat: e ? Etat.Joie : Etat.Repos, t0: time + 0.35 + i * 0.12, d: 1.5, last: -99, per: 0,
        yaw: yaw + ((spot.ry ?? 0) * Math.PI) / 180, vyaw: 0, phase: 0, vif: { t: time, seed, tour: seed, choc: 9, bal: 0, pique: 0 }, vbal: 0, ne: time + (e ? 0 : 0.22) + i * 0.1,
      });
    });
    e = { cle, liste, tour: 0, alerte: -99, ax: 0, az: 0, x, z, yaw };
    this.equipes.set(id, e);
    return e;
  }

  /** un ennemi approche : l'équipage se prépare et se tourne vers lui */
  alerte(id: number, x: number, z: number, time: number) {
    const e = this.equipes.get(id);
    if (e) { e.alerte = time; e.ax = x; e.az = z; }
  }

  /** la tour a tiré : à qui le tour ? `out` reçoit le départ du projectile ; renvoie le temps (s) avant qu'il ne parte, ou -1 si personne ne tire */
  shot(id: number, tx: number, tz: number, time: number, ensemble: boolean, out: { x: number; y: number; z: number } | null): number {
    const e = this.equipes.get(id);
    if (!e || !e.liste.length) return -1;
    e.alerte = time; e.ax = tx; e.az = tz;
    const tireurs = e.liste.filter((q) => !q.m.montre), n = tireurs.length;
    if (!n) return -1;
    const tireur = e.liste.indexOf(tireurs[e.tour++ % n]);
    let delai = 0;
    e.liste.forEach((q, i) => {
      if (q.m.montre || (!ensemble && i !== tireur)) return;
      const dt = time - q.last;
      q.per = dt < 7 ? (q.per && dt > q.per * 1.8 ? q.per : Math.max(0.12, dt)) : q.per || 1.4 * (ensemble ? 1 : n);
      q.last = time;
      q.etat = Etat.Tir;
      q.t0 = time;
      q.d = Math.min(q.m.tirT, q.per * 0.42);
      if (i !== tireur || !out) return;
      const p = this.place(e, q, e.yaw), yaw = Math.atan2(tx - p.x, tz - p.z), c = Math.cos(yaw), s = Math.sin(yaw), b = q.m.bout, k = q.spot.s;
      q.yaw += angle(yaw - q.yaw) * 0.7;
      out.x = p.x + (b[0] * c + b[2] * s) * k; out.y = q.spot.y + b[1] * k; out.z = p.z + (-b[0] * s + b[2] * c) * k;
      delai = q.m.delai * Math.min(1, q.d / q.m.tirT);
    });
    return delai;
  }

  /** l'équipage saute de joie (amélioration, or, victoire) */
  fete(id: number, time: number) {
    this.equipes.get(id)?.liste.forEach((q, i) => { if (q.etat !== Etat.Tir) { q.etat = Etat.Joie; q.t0 = time + i * 0.1; q.d = 1.5; } });
  }
  feteTous(time: number) { for (const id of this.equipes.keys()) this.fete(id, time); }

  private tmp = { x: 0, z: 0 };
  private place(e: Equipe, q: Membre, yaw: number) {
    const c = Math.cos(yaw), s = Math.sin(yaw), p = q.spot;
    this.tmp.x = e.x + p.x * c + p.z * s;
    this.tmp.z = e.z - p.x * s + p.z * c;
    return this.tmp;
  }

  /** Anime et dessine l'équipage d'une tour. `yaw` : orientation de la tour, `tete` : celle de sa machine. */
  draw(id: number, cle: string, x: number, z: number, yaw: number, tete: number, pop: number, equipe: number, sonne: boolean, dt: number, time: number) {
    const e = this.equipe(id, cle, x, z, yaw, time);
    if (!e || !e.liste.length) return;
    e.x = x; e.z = z; e.yaw = yaw;
    const alerte = time - e.alerte < 1.1 && !sonne;
    for (let i = 0; i < e.liste.length; i++) {
      const q = e.liste[i], age = time - q.ne;
      if (age <= 0) continue;
      const k = this.anime(e, q, i, alerte, sonne, q.spot.t ? tete : yaw, dt, time);
      if (this.n >= this.rows) this.grow(Math.max(32, this.rows * 2));
      solve(q.m, q.rig, q.cur, q.vif, this.data, this.n * BONES * 12);
      const p = this.place(e, q, q.spot.t ? tete : yaw), c = q.cur;
      // arrivée : il tombe sur la plate-forme et s'y tasse
      const a = Math.min(1, age / 0.38), s = q.spot.s * pop * (0.4 + 0.6 * Math.min(1, a * 1.6)), chute = (1 - a) * (1 - a) * 1.1;
      const pool = this.pool(q.m.modele, q.geo);
      const j = pool.push(p.x, q.spot.y * pop + (c[POSE.hop] + k + chute) * s, p.z, q.yaw + c[POSE.yaw], s, this.n++);
      const sq = c[POSE.sq] * (age < 0.55 ? 1 - 0.22 * Math.sin(Math.max(0, (age - 0.3) / 0.25) * Math.PI) * (age > 0.3 ? 1 : 0) : 1);
      if (Math.abs(sq - 1) > 0.002) pool.squash(j, sq);
      pool.setSkin(j, teinteDe(q.spot.c));
      pool.setTeam(j, equipe);
      if (sonne) pool.setTint(j, 0.55, 0.7, 0.55, 0.35);
    }
  }

  /** Fait avancer le geste d'un personnage ; renvoie la hauteur du petit pas quand il se tourne. */
  private anime(e: Equipe, q: Membre, i: number, alerte: boolean, sonne: boolean, base: number, dt: number, time: number): number {
    const m = q.m, f = q.vif, actif = alerte && !m.tetu;
    const va = (etat: Etat, d: number, t0 = time) => { q.etat = etat; q.t0 = t0; q.d = d; };
    let u = (time - q.t0) / Math.max(0.01, q.d), vite = 9;
    if (u >= 1) {
      if (q.etat === Etat.Tir) { if (actif) va(Etat.Charge, q.per ? Math.max(0.08, Math.min(m.chargeT, q.per - q.d - 0.05)) : m.chargeT); else va(Etat.Repos, 1); u = 0; }
      else if (q.etat === Etat.Charge) va(Etat.Tenu, 1);
      else if (q.etat === Etat.Joie) va(Etat.Repos, 1);
    }
    if (q.etat === Etat.Repos && actif) { va(Etat.Charge, m.chargeT, time + i * 0.17); u = 0; }
    if (!actif && (q.etat === Etat.Tenu || (q.etat === Etat.Charge && u < 0.3))) va(Etat.Repos, 1);
    f.t = time;
    switch (q.etat) {
      case Etat.Tir: sample(m.tir, u, goal); vite = 60; break;
      case Etat.Charge: sample(m.charge, Math.max(0, u), goal); vite = u < 0 ? 9 : 26; break;
      case Etat.Joie: if (u < 0) goal.set(m.repos); else { sample(joieDe(m), u, goal); vite = 30; } break;
      case Etat.Tenu:
        goal.set(m.tenu);
        // effort de la corde tendue, du sort retenu
        goal[POSE.rx] += Math.sin(time * 31 + f.seed) * 0.003; goal[POSE.ry] += Math.sin(time * 23 + f.seed) * 0.003;
        vite = 14;
        break;
      default:
        if (m.boucle) {
          const avant = q.phase;
          q.phase = ((time + f.seed * 3.7) / m.boucle.t) % 1;
          sample(m.boucle.cles, q.phase, goal);
          vite = 28;
          if (m.boucle.coups) for (const c of m.boucle.coups) if (avant < c && q.phase >= c && q.phase - avant < 0.2) this.frappe(e, q);
        } else {
          // de temps en temps, une petite manie ; sinon on regarde autour de soi
          const T = 11 + (f.seed % 5), c = (time + f.seed * 2.3) % T;
          if (c < 3.6) sample(m.manie, c / 3.6, goal);
          else { goal.set(m.repos); goal[POSE.hy] += Math.sin(time * 0.5 + f.seed * 5) * 0.45; goal[POSE.hx] -= 0.05; }
        }
    }
    if (sonne) { goal.set(m.repos); goal[POSE.hz] = Math.sin(time * 4 + f.seed) * 0.35; goal[POSE.hx] = 0.25; goal[POSE.tz] = Math.sin(time * 4 + f.seed + 0.8) * 0.14; goal[POSE.sq] = 0.94; vite = 8; }
    const k = 1 - Math.exp(-dt * vite);
    for (let j = 0; j < NP; j++) q.cur[j] += (goal[j] - q.cur[j]) * k;
    f.choc += dt;
    const charge = q.cur[POSE.fx];
    f.tour += dt * (m.outil === 'manivelle' ? 1.5 + 15 * Math.max(0, charge) : 1.6 + 6 * Math.max(0, charge));

    // orientation : vers l'ennemi, sinon vers la façade ; la machine emmène ses servants
    let vise = base + ((q.spot.ry ?? 0) * Math.PI) / 180, pique = 0;
    if (alerte && !q.spot.t && !m.tetu) {
      const p = this.place(e, q, base), dx = e.ax - p.x, dz = e.az - p.z, d = Math.max(0.8, Math.hypot(dx, dz));
      vise = Math.atan2(dx, dz);
      // les flèches partent en cloche : l'archer vise un peu au-dessus
      pique = Math.max(-0.22, Math.min(0.6, Math.atan((q.spot.y + 0.3) / d) - (m.outil === 'arc' || m.outil === 'arbalete' ? 0.42 : 0.12)));
      if (m.outil === 'baton') pique *= 0.6;
    }
    f.pique += (pique - f.pique) * (1 - Math.exp(-dt * 8));
    const r = angle(vise - q.yaw), pas = r * (1 - Math.exp(-dt * (q.etat === Etat.Tir ? 26 : 8)));
    q.yaw += pas;
    const vit = dt > 0 ? pas / dt : 0;
    q.vyaw += (vit - q.vyaw) * (1 - Math.exp(-dt * 12));
    // bout du chapeau : un petit ressort en retard sur le corps
    q.vbal += (-(f.bal + Math.max(-0.7, Math.min(0.7, q.vyaw * 0.09))) * 130 - q.vbal * 9) * Math.min(dt, 0.04);
    f.bal = Math.max(-1, Math.min(1, f.bal + q.vbal * Math.min(dt, 0.04)));
    return Math.abs(Math.sin(time * 15 + f.seed)) * 0.045 * Math.min(1, Math.max(0, Math.abs(q.vyaw) - 0.8) / 2.5) * (m.outil === 'etoile' ? 0 : 1);
  }

  private frappe(e: Equipe, q: Membre) {
    q.vif.choc = 0;
    if (this.coups.length > 12) return;
    const c = Math.cos(q.yaw), s = Math.sin(q.yaw), p = this.place(e, q, e.yaw), d = 0.6 * q.spot.s;
    this.coups.push({ x: p.x + s * d, y: q.spot.y + 0.16, z: p.z + c * d, k: q.spot.k });
  }

  /** Oublie les équipages des tours disparues. */
  garde(vivantes: (id: number) => boolean) { for (const id of this.equipes.keys()) if (!vivantes(id)) this.equipes.delete(id); }
}

const figes = new Map<string, THREE.BufferGeometry[]>();
/** Équipage figé dans sa plus belle pose, pour les portraits et les aperçus. */
export function crewStill(cle: string): THREE.BufferGeometry[] {
  let g = figes.get(cle);
  if (!g) {
    g = [];
    for (const spot of model(cle)?.meta.crew ?? []) {
      const m = METIERS[spot.k], geo = m && model(K.crew(m.modele))?.geo;
      if (!geo) continue;
      const [r, v, b] = teinteDe(spot.c);
      g.push(figer(geo, m, { x: spot.x, y: spot.y, z: spot.z, yaw: ((spot.ry ?? 0) * Math.PI) / 180, s: spot.s }, new THREE.Color(r, v, b)));
    }
    figes.set(cle, g);
  }
  return g;
}
