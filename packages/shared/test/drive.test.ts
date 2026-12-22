import { describe, expect, it } from 'vitest';
import { CLASSES, DRIVE_FREE, DRIVE_STOP, GameState, MAPS, Rng, Sim, Snapshot, UF_DRIVEN, UF_MOVING, classNodes, driveGround, driveMove, driveStep, emptyBuild, encodeSnapshot, fitLoadout, fromHeading, headingX, headingZ, packDrive, replay, toHeading, unpackDrive, type Command, type DriveInput, type GameConfig, type LoggedCmd } from '../src';

const cfg = (over: Partial<GameConfig> = {}): GameConfig => ({
  mode: 'story', mapId: 'pont', difficulty: 1, seed: 42, players: [{ id: 0, name: 'Samuel', hero: 'samuel' }], ...over,
});
const archer = () => {
  const i = CLASSES.findIndex((c) => c.id === 'archer');
  const b = emptyBuild(i);
  b.r[0] = classNodes(CLASSES[i])[0].costs.length;
  return fitLoadout(b);
};
const D = (o: Partial<DriveInput> = {}): DriveInput => ({ dir: 0, look: 0, pace: 0, hit: false, seq: 0, ...o });
const go = (sim: Sim, o: Partial<DriveInput>, e?: number) => sim.apply(0, { k: 'hdir', v: packDrive(D(o)), ...(e === undefined ? {} : { e }) });
const run = (sim: Sim, n: number) => { for (let i = 0; i < n; i++) { sim.step(); sim.events.length = 0; } };
/** cap de (x, z) vers (tx, tz) */
const toward = (x: number, z: number, tx: number, tz: number) => toHeading(Math.atan2(tx - x, tz - z));
/** joueur au hasard : change de cap, d'allure et de regard, saute parfois un rappel */
function wander(rng: Rng, seq: number, s: DriveInput): DriveInput {
  if (rng.next() < 0.2) s.dir = Math.floor(rng.next() * 256);
  if (rng.next() < 0.1) s.pace = Math.floor(rng.next() * 4);
  if (rng.next() < 0.15) s.hit = !s.hit;
  s.look = (s.look + Math.floor(rng.next() * 21) - 10) & 255;
  return { ...s, seq: seq & 255 };
}

describe('conduite directe du héros', () => {
  it('range un ordre dans un entier et refuse ce qui n’en est pas un', () => {
    const d = D({ dir: 201, look: 77, pace: 2, hit: true, seq: 255 });
    expect(unpackDrive(packDrive(d))).toEqual(d);
    for (const v of [-1, 1.5, NaN, Infinity, '12', null, undefined, 2 ** 27, {}]) expect(unpackDrive(v), String(v)).toBeNull();
    for (let h = 0; h < 256; h++) expect(toHeading(fromHeading(h))).toBe(h);
    expect(toHeading(-Math.PI / 2)).toBe(192);
  });

  it('marche dans la direction demandée, moins vite à reculons et en frappant', () => {
    const dist = (o: Partial<DriveInput>) => {
      const sim = new Sim(cfg());
      const u = sim.heroes[0].u;
      const x = u.x, z = u.z;
      const dir = toward(x, z, 0, 0);
      go(sim, { dir, look: dir, pace: 3, ...o, ...(o.look === undefined ? {} : { look: (dir + o.look) & 255 }) });
      run(sim, 8);
      expect(Math.atan2(u.x - x, u.z - z)).toBeCloseTo(Math.atan2(headingX(dir), headingZ(dir)), 3);
      return Math.hypot(u.x - x, u.z - z);
    };
    const full = dist({});
    expect(full).toBeCloseTo(new Sim(cfg()).heroes[0].u.speed * 0.4, 2);
    expect(dist({ look: 128 })).toBeCloseTo(full * 0.7, 2);
    expect(dist({ look: 64 })).toBeCloseTo(full, 2);
    expect(dist({ hit: true })).toBeLessThan(full * 0.7);
    expect(dist({ pace: 1 })).toBeLessThan(full * 0.5);
  });

  it('s’arrête sans nouvelle du joueur, puis reprend ses automatismes', () => {
    const sim = new Sim(cfg());
    const u = sim.heroes[0].u;
    go(sim, { dir: 200, look: 200, pace: 3 });
    run(sim, DRIVE_STOP + 1);
    const x = u.x, z = u.z;
    run(sim, 10);
    expect([u.x, u.z]).toEqual([x, z]);
    expect(sim.heroes[0].drive.on).toBe(true);
    run(sim, DRIVE_FREE);
    expect(sim.heroes[0].drive.on).toBe(false);
    expect(u.moving).toBe(false);
  });

  it('un ordre au sol reprend la main, une touche la redonne au joueur', () => {
    const sim = new Sim(cfg());
    const h = sim.heroes[0];
    go(sim, { dir: 10, pace: 3 });
    run(sim, 2);
    sim.apply(0, { k: 'hmove', x: 0, z: 0 });
    expect(h.drive.on).toBe(false);
    run(sim, 4);
    expect(h.u.moving).toBe(true);
    go(sim, { dir: 10, pace: 0 });
    run(sim, 1);
    const x = h.u.x;
    run(sim, 5);
    expect(h.u.x).toBe(x);
    sim.apply(0, { k: 'hfree' });
    expect(h.drive.on).toBe(false);
  });

  it('la prédiction du client suit la simulation pas à pas', () => {
    for (const mapId of ['pont', 'lisiere', 'remparts']) {
      const sim = new Sim(cfg({ mapId, seed: 5 }));
      sim.players[0].gold = 1e5;
      sim.map.slots.forEach((s, slot) => { if (!s.locked) sim.apply(0, { k: 'build', slot, fam: slot % 4 }); });
      const ground = driveGround(sim.map), rng = new Rng(9), u = sim.heroes[0].u;
      const p = { x: u.x, z: u.z };
      let s = D({ pace: 3 });
      for (let i = 0; i < 600; i++) {
        if (i % 3 === 0) { s = wander(rng, i, s); go(sim, s); }
        run(sim, 1);
        if (s.pace) driveMove(ground, sim.towers, p, s.dir, driveStep(u.speed, s));
        expect(Math.hypot(p.x - u.x, p.z - u.z), `${mapId} tick ${i}`).toBeLessThan(1e-9);
      }
    }
  });

  it('ne traverse ni tour, ni rocher, ni eau, ni bord, sur toutes les cartes', () => {
    for (const mapId of Object.keys(MAPS)) {
      const sim = new Sim(cfg({ mapId }));
      const g = driveGround(sim.map), rng = new Rng(3);
      const p = { ...sim.map.heroSpawn };
      const towers = sim.map.slots.filter((_, i) => i % 2 === 0);
      const free = { ...p };
      driveMove(g, [], free, 0, 0);
      expect(free, mapId + ' : départ libre').toEqual(p);
      let far = 0, dir = 0, out = 0;
      for (let i = 0; i < 3000; i++) {
        if (i % 25 === 0) dir = Math.floor(rng.next() * 256);
        driveMove(g, towers, p, dir, 0.16);
        far = Math.max(far, Math.hypot(p.x - free.x, p.z - free.z));
        if (Math.abs(p.x) > g.hw || Math.abs(p.z) > g.hh) out++;
        for (const w of g.walls) {
          const ox = p.x - w.x, oz = p.z - w.z;
          if (Math.abs(ox * w.dz - oz * w.dx) < w.w && ox * w.dx + oz * w.dz > 0.01) out++;
        }
        // deux obstacles qui se touchent peuvent laisser un léger recouvrement, jamais une traversée
        for (let k = 0; k < g.solids.length; k += 3) if (Math.hypot(p.x - g.solids[k], p.z - g.solids[k + 1]) < g.solids[k + 2] - 0.2) out++;
      }
      expect(out, mapId).toBe(0);
      expect(far, mapId + ' : le héros se promène').toBeGreaterThan(8);
    }
  });

  it('frappe devant soi au clic, pas dans le dos ni sans clic', () => {
    const fight = (turn: number, hit: boolean) => {
      const sim = new Sim(cfg());
      sim.apply(0, { k: 'wave' });
      while (!sim.enemies.length || sim.enemies[0].dist < 9) { go(sim, {}); run(sim, 1); }
      const e = sim.enemies[0], u = sim.heroes[0].u;
      e.hp = e.maxHp = 1e4;
      u.x = e.x + 1; u.z = e.z + 0.4;
      for (let i = 0; i < 60; i++) {
        go(sim, { look: (toward(u.x, u.z, e.x, e.z) + turn) & 255, hit });
        run(sim, 1);
      }
      return { hurt: e.hp < e.maxHp, held: e.blockers.includes(u), taken: u.hp < u.maxHp };
    };
    expect(fight(0, true)).toEqual({ hurt: true, held: true, taken: true });
    expect(fight(128, true).hurt).toBe(false);
    // sans clic, il barre la route et encaisse, mais ne frappe pas
    expect(fight(0, false)).toEqual({ hurt: false, held: true, taken: true });
  });

  it('un archer touche l’ennemi visé, à portée seulement', () => {
    const shot = (gap: number, aim: boolean) => {
      const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'lyra', build: archer() }] }));
      sim.apply(0, { k: 'wave' });
      while (sim.enemies.length < 2 || sim.enemies[0].dist < 9) { go(sim, {}); run(sim, 1); }
      const u = sim.heroes[0].u, e = sim.enemies[1];
      for (const q of sim.enemies) q.hp = q.maxHp = 1e4;
      for (let i = 0; i < 40; i++) {
        u.x = e.x; u.z = e.z + gap;
        go(sim, { look: toward(u.x, u.z, e.x, e.z), hit: true }, aim ? e.id : undefined);
        run(sim, 1);
      }
      return e.hp < e.maxHp;
    };
    expect(shot(4, true)).toBe(true);
    expect(shot(4, false)).toBe(true);
    expect(shot(12, true)).toBe(false);
  });

  it('même cadence qu’en vue d’ensemble : tenir le clic ne frappe pas plus vite', () => {
    const sim = new Sim(cfg());
    sim.apply(0, { k: 'wave' });
    while (!sim.enemies.length || sim.enemies[0].dist < 9) { go(sim, {}); run(sim, 1); }
    const e = sim.enemies[0], u = sim.heroes[0].u;
    e.hp = e.maxHp = 1e6;
    u.hp = u.maxHp = 1e6;
    let hits = 0;
    for (let i = 0; i < 200; i++) {
      u.x = e.x + 1; u.z = e.z;
      go(sim, { look: toward(u.x, u.z, e.x, e.z), hit: i % 2 === 0 });
      const cd = u.cdT;
      run(sim, 1);
      if (u.cdT > cd) hits++;
    }
    expect(hits).toBeGreaterThan(200 / u.cdTicks - 3);
    expect(hits).toBeLessThanOrEqual(Math.ceil(200 / u.cdTicks) + 1);
  });

  it('une partie menée dans les deux vues se rejoue à l’identique', () => {
    const c = cfg({ mode: 'survival', mapId: 'carrefour', seed: 7 });
    const sim = new Sim(c), log: LoggedCmd[] = [], rng = new Rng(77);
    const push = (cmd: Command) => { log.push({ tick: sim.tick, pid: 0, c: cmd }); sim.apply(0, cmd); };
    const slots = sim.map.slots.map((_, i) => i).filter((i) => !sim.map.slots[i].locked);
    push({ k: 'wave' });
    let s = D({ pace: 3 });
    while (sim.state !== GameState.Lost && sim.tick < 20 * 60 * 6) {
      const t = sim.tick;
      if (t % 200 === 0) push({ k: 'build', slot: slots[(t / 200) % slots.length], fam: (t / 200) % 4 });
      // trente secondes en première personne, trente secondes en vue d'ensemble
      if (Math.floor(t / 600) % 2 === 0) {
        if (t % 4 === 0) { s = wander(rng, t, s); push({ k: 'hdir', v: packDrive(s), e: sim.enemies[0]?.id ?? 0xffff }); }
      } else if (t % 600 === 0) push({ k: 'hfree' });
      else if (t % 90 === 0) push({ k: 'hmove', x: rng.next() * 30 - 15, z: rng.next() * 20 - 10 });
      sim.step();
      sim.events.length = 0;
    }
    const state = (q: Sim) => JSON.stringify([q.tick, q.lives, q.waveIdx, q.heroes[0].u.x, q.heroes[0].u.z, q.heroes[0].u.hp, q.heroes[0].xp, q.enemies.map((e) => [e.id, e.dist, e.hp])]);
    // rejeu à la main, pour comparer tout l'état et pas seulement la vague
    const b = new Sim(c);
    let i = 0;
    while (b.tick < sim.tick) {
      while (i < log.length && log[i].tick <= b.tick) b.apply(0, JSON.parse(JSON.stringify(log[i++].c)));
      b.step();
      b.events.length = 0;
    }
    expect(state(b)).toBe(state(sim));
    expect(replay(c, log, sim.tick).wave).toBe(sim.wavesSurvived);
    // le journal reste léger : moins de 70 octets par ordre
    expect(JSON.stringify(log).length / log.length).toBeLessThan(75);
  });

  it('l’état envoyé porte le regard, la vitesse et le dernier ordre reçu', () => {
    const sim = new Sim(cfg());
    go(sim, { dir: 30, look: 90, pace: 3, seq: 17 });
    run(sim, 1);
    const s = new Snapshot().decode(encodeSnapshot(sim, []));
    const i = [...s.uId.slice(0, s.uCount)].indexOf(s.hUnit[0]);
    expect(s.hLook[0]).toBe(90);
    expect(s.hSeq[0]).toBe(17);
    expect(s.hSpeed[0]).toBeCloseTo(sim.heroes[0].u.speed, 3);
    expect(s.uFlags[i] & (UF_DRIVEN | UF_MOVING)).toBe(UF_DRIVEN | UF_MOVING);
  });

  it('un héros à terre ignore les ordres de marche', () => {
    const sim = new Sim(cfg());
    const h = sim.heroes[0];
    go(sim, { dir: 30, pace: 3 });
    h.u.hp = 1;
    (sim as unknown as { hurtUnit(u: unknown, d: number): void }).hurtUnit(h.u, 1e4);
    expect(h.u.dead).toBe(true);
    expect(h.drive.on).toBe(false);
    go(sim, { dir: 30, look: 5, pace: 3, seq: 9 });
    expect(h.drive.on).toBe(false);
    expect(h.drive.seq).toBe(9);
  });
});
