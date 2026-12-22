import { describe, expect, it } from 'vitest';
import { BOONS, BOON_INDEX, BOON_LEVELS, CLASSES, DmgType, ENEMY_INDEX, HERO_XP, LEAD_PHYS, NODE_COUNT, ROUTE_TOTAL, WILL_NODE, branchAlt, branchRank, buildCost, buildKit, classNodes, emptyBuild, fitLoadout, heroStatBonus, kitWake, nodeGate, nodeOpen, nodeRemovable, perksOf, routeNode, sanitizePages, wakeText, withAlt, heroPassives, heroPoints, heroSkills, sanitizeBuild, type HeroBuild, LEVELS, Prio, TOWERS, Trait, campAura, genStoryWaves, sanitizeProgress, TREE_VERSION, genSurvivalWave, weatherFor, PropKind, PROP_FOUND, ITEMS, Item, TREE, GameState, MAPS, Sim, Ev, Impact, sanitizeMeta, treeCost, Snapshot, buildRuntimeMap, encodeSnapshot, replay, type GameConfig, type LoggedCmd } from '../src';

/** page d'arbre : la maîtrise et la voie `j` jusqu'à l'étage `n` (rangs au maximum), équipée */
const B = (cls: number, j = 0, n = 0, over: Partial<HeroBuild> = {}): HeroBuild => {
  const b = emptyBuild(cls);
  b.r[0] = 1;
  for (let k = 0; k < n; k++) b.r[routeNode(j, k)] = classNodes(CLASSES[cls])[routeNode(j, k)].costs.length;
  return fitLoadout({ ...b, ...over });
};
const full = (cls: number): HeroBuild => { const b = emptyBuild(cls); classNodes(CLASSES[cls]).forEach((n, i) => { b.r[i] = n.costs.length; }); return fitLoadout(b); };

/** nombre d'événements d'un type depuis le dernier appel */
const sim_count = (sim: Sim, type: Ev) => sim.events.splice(0).filter((e) => e[0] === type).length;

const cfg = (over: Partial<GameConfig> = {}): GameConfig => ({
  mode: 'story', mapId: 'pont', difficulty: 1, seed: 42,
  players: [{ id: 0, name: 'Samuel', hero: 'samuel' }], ...over,
});

describe('cartes', () => {
  it('génère des emplacements valides pour chaque carte', () => {
    for (const id of Object.keys(MAPS)) {
      const m = buildRuntimeMap(id, 4);
      expect(m.slots.length, id).toBeGreaterThanOrEqual(MAPS[id].slotCount - 2);
      const s1 = buildRuntimeMap(id, 1);
      expect(s1.slots.filter((s) => !s.locked).length).toBeLessThan(m.slots.length);
    }
  });
});

describe('obstacles', () => {
  it('sont déterministes et hors du chemin, des mares et des emplacements', () => {
    for (const id of Object.keys(MAPS)) {
      const a = buildRuntimeMap(id, 1).obstacles, b = buildRuntimeMap(id, 4).obstacles;
      expect(a, id).toEqual(b);
      const m = buildRuntimeMap(id, 4);
      for (const o of m.obstacles) {
        for (const p of m.paths) expect(Math.sqrt(p.minDist2(o.x, o.z, 1)), id).toBeGreaterThan(o.r + 1.2);
        for (const s of m.slots) expect(Math.hypot(s.x - o.x, s.z - o.z), id).toBeGreaterThan(o.r + 1.5);
      }
    }
  });

  it('le héros ne marche ni dans l’eau ni à travers le décor', () => {
    for (const id of Object.keys(MAPS)) {
      const sim = new Sim(cfg({ mapId: id, mode: 'survival' }));
      const u = sim.heroes[0].u;
      const solids: [number, number, number][] = [...(sim.map.def.pools ?? []), ...sim.map.obstacles.map((o) => [o.x, o.z, o.r] as [number, number, number])];
      // vers le centre de chaque mare et de chaque obstacle
      for (const [x, z] of solids.slice(0, 6)) {
        sim.apply(0, { k: 'hmove', x, z });
        for (let i = 0; i < 20 * 12; i++) {
          sim.step();
          for (const [cx, cz, r] of solids) expect(Math.hypot(u.x - cx, u.z - cz), id).toBeGreaterThan(r - 0.02);
        }
      }
    }
  });
});

describe('simulation', () => {
  it('construit, tire et tue des ennemis', () => {
    const sim = new Sim(cfg());
    const free = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot: free, fam: 0 });
    expect(sim.towers.length).toBe(1);
    sim.apply(0, { k: 'wave' });
    expect(sim.state).toBe(GameState.Running);
    for (let i = 0; i < 20 * 60; i++) sim.step();
    expect(sim.players[0].kills).toBeGreaterThan(0);
  });

  it('les catapultes lancent des rochers, le mortier à flammes garde ses obus incendiaires', () => {
    const impacts = (level: number) => {
      const sim = new Sim(cfg({ seed: 7 }));
      sim.players[0].gold = 5000;
      const free = sim.map.slots.findIndex((s) => !s.locked);
      sim.apply(0, { k: 'build', slot: free, fam: 3 });
      const t = sim.towers[0];
      t.level = level;
      sim.apply(0, { k: 'wave' });
      const seen = new Set<number>();
      for (let i = 0; i < 20 * 90; i++) {
        sim.step();
        for (const e of sim.events) if (e[0] === Ev.Impact) seen.add(e[1]);
        sim.events.length = 0;
      }
      return seen;
    };
    const cata = impacts(0);
    expect(cata.has(Impact.Rock)).toBe(true);
    expect(cata.has(Impact.Shell)).toBe(false);
    const mortar = impacts(3);
    expect(mortar.has(Impact.FireShell)).toBe(true);
    expect(mortar.has(Impact.Rock)).toBe(false);
  });

  it('rembourse intégralement pendant la préparation, partiellement ensuite', () => {
    const sim = new Sim(cfg());
    const gold = sim.players[0].gold;
    const free = sim.map.slots.map((s, i) => ({ s, i })).filter((o) => !o.s.locked);
    sim.apply(0, { k: 'build', slot: free[0].i, fam: 0 });
    for (let i = 0; i < 20 * 10; i++) sim.step(); // bien après le délai d'annulation
    expect(sim.state).toBe(GameState.Waiting);
    sim.apply(0, { k: 'sell', tower: sim.towers[0].id });
    expect(sim.players[0].gold).toBe(gold);
    sim.apply(0, { k: 'build', slot: free[0].i, fam: 0 });
    const cost = gold - sim.players[0].gold;
    sim.apply(0, { k: 'wave' });
    for (let i = 0; i < 20 * 10; i++) sim.step();
    const before = sim.players[0].gold;
    sim.apply(0, { k: 'sell', tower: sim.towers[0].id });
    expect(sim.players[0].gold - before).toBe(Math.floor(cost * 0.6));
  });

  it('refuse les commandes invalides', () => {
    const sim = new Sim(cfg());
    const gold = sim.players[0].gold;
    sim.apply(0, { k: 'build', slot: 9999, fam: 0 });
    sim.apply(0, { k: 'build', slot: 0, fam: 7 as never });
    sim.apply(3, { k: 'build', slot: 0, fam: 0 });
    expect(sim.towers.length).toBe(0);
    expect(sim.players[0].gold).toBe(gold);
  });

  it('perd la partie sans défense', () => {
    const sim = new Sim(cfg());
    sim.apply(0, { k: 'wave' });
    for (let i = 0; i < 20 * 60 * 15 && sim.state !== GameState.Lost; i++) {
      sim.step();
      if (sim.nextWaveT > 0) sim.apply(0, { k: 'wave' });
    }
    expect(sim.state).toBe(GameState.Lost);
  });

  it('est déterministe et rejouable', () => {
    const c = cfg({ mode: 'survival', mapId: 'carrefour', seed: 7 });
    const sim = new Sim(c);
    const log: LoggedCmd[] = [];
    const slots = sim.map.slots.map((s, i) => i).filter((i) => !sim.map.slots[i].locked);
    const push = (cmd: LoggedCmd['c']) => { log.push({ tick: sim.tick, pid: 0, c: cmd }); sim.apply(0, cmd); };
    push({ k: 'build', slot: slots[0], fam: 0 });
    push({ k: 'build', slot: slots[1], fam: 1 });
    push({ k: 'wave' });
    while (sim.state !== GameState.Lost && sim.tick < 20 * 60 * 20) {
      if (sim.tick % 400 === 0) {
        const i = (sim.tick / 400) % slots.length;
        push({ k: 'build', slot: slots[i], fam: (sim.tick / 400) % 4 });
      }
      sim.step();
      sim.events.length = 0;
    }
    const r = replay(c, log, sim.tick + 1);
    expect(r.wave).toBe(sim.wavesSurvived);
  });

  it('encode et décode un snapshot', () => {
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel' }, { id: 1, name: 'B', hero: 'nox' }] }));
    sim.apply(0, { k: 'build', slot: 0, fam: 1 });
    sim.apply(0, { k: 'wave' });
    for (let i = 0; i < 200; i++) sim.step();
    const buf = encodeSnapshot(sim, sim.drainEvents());
    const s = new Snapshot().decode(buf);
    expect(s.tick).toBe(sim.tick);
    expect(s.eCount).toBe(sim.enemies.length);
    expect(s.tCount).toBe(1);
    expect(s.hCount).toBe(2);
    expect(s.pCount).toBe(2);
  });

  it('adapte la difficulté au nombre de joueurs', () => {
    const one = new Sim(cfg());
    const four = new Sim(cfg({ players: [0, 1, 2, 3].map((id) => ({ id, name: 'J' + id, hero: 'samuel' as const })) }));
    one.apply(0, { k: 'wave' });
    four.apply(0, { k: 'wave' });
    for (let i = 0; i < 400; i++) { one.step(); four.step(); }
    expect(four.enemies.length).toBeGreaterThan(one.enemies.length);
    expect(four.enemies[0].maxHp).toBeGreaterThan(one.enemies[0].maxHp);
  });
});

describe('coopération et héros', () => {
  const duo = () => cfg({
    mapId: 'carrefour',
    players: [{ id: 0, name: 'A', hero: 'samuel' }, { id: 1, name: 'B', hero: 'brom' }],
  });

  it('un coéquipier améliore une tour avec son or, mais ne peut pas la vendre', () => {
    const sim = new Sim(duo());
    const free = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot: free, fam: 0 });
    const t = sim.towers[0];
    const goldA = sim.players[0].gold, goldB = sim.players[1].gold;
    sim.apply(1, { k: 'up', tower: t.id });
    expect(t.level).toBe(1);
    expect(sim.players[0].gold).toBe(goldA);
    expect(sim.players[1].gold).toBeLessThan(goldB);
    sim.apply(1, { k: 'sell', tower: t.id });
    expect(sim.towers.length).toBe(1);
    // l'achat du coéquipier n'ouvre pas le remboursement intégral au propriétaire
    const before = sim.players[0].gold;
    sim.apply(0, { k: 'sell', tower: t.id });
    expect(sim.players[0].gold - before).toBeLessThan(t.invested);
  });

  it('la charge de l’épéiste s’arrête à sa portée', () => {
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: B(0) }] }));
    const u = sim.heroes[0].u;
    const x0 = u.x, z0 = u.z;
    sim.apply(0, { k: 'hskill', i: 0, x: x0 + 30, z: z0 });
    expect(Math.hypot(u.x - x0, u.z - z0)).toBeLessThanOrEqual(7.001);
  });

  it('un clic droit sur un ennemi : la mêlée va au contact, le tir reste à portée', () => {
    for (const hero of ['samuel', 'lyra'] as const) {
      const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero, build: B(hero === 'lyra' ? 2 : 0) }] }));
      const u = sim.heroes[0].u;
      sim.apply(0, { k: 'wave' });
      let e: (typeof sim.enemies)[number] | undefined;
      for (let i = 0; i < 20 * 30 && !e; i++) { sim.step(); e = sim.enemies.find((q) => !q.dead && !q.flying && q.dist > 3); }
      expect(e, hero).toBeTruthy();
      sim.apply(0, { k: 'hattack', e: e!.id });
      expect(u.focus, hero).toBe(e);
      let reached = false, minD = Infinity;
      for (let i = 0; i < 20 * 30 && !e!.dead; i++) {
        sim.step();
        const d = Math.hypot(e!.x - u.x, e!.z - u.z);
        minD = Math.min(minD, d);
        if (hero === 'samuel' && u.fighting && u.target === e) reached = true;
        if (hero === 'lyra' && d <= u.range && !u.moving) reached = true;
      }
      expect(reached, hero).toBe(true);
      // l'archer ne va pas au corps à corps
      if (hero === 'lyra') expect(minD).toBeGreaterThan(u.range * 0.5);
    }
  });

  it('un nouvel ordre de déplacement annule la cible imposée', () => {
    const sim = new Sim(cfg());
    const u = sim.heroes[0].u;
    sim.apply(0, { k: 'wave' });
    let e: (typeof sim.enemies)[number] | undefined;
    for (let i = 0; i < 20 * 30 && !e; i++) { sim.step(); e = sim.enemies.find((q) => !q.dead && q.dist > 1); }
    sim.apply(0, { k: 'hattack', e: e!.id });
    expect(u.focus).toBe(e);
    sim.apply(0, { k: 'hmove', x: u.x + 1, z: u.z });
    expect(u.focus).toBe(null);
    // identifiant inconnu : ignoré
    sim.apply(0, { k: 'hattack', e: 99999 });
    expect(u.focus).toBe(null);
  });

  it('un héros qui frappe un ennemi déjà bloqué prend les coups', () => {
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'brom' }] }));
    const hero = sim.heroes[0].u;
    // le héros se poste au milieu du chemin, sans tour ni soldat
    const p = { x: 0, z: 0 };
    sim.map.paths[0].at(sim.map.paths[0].length * 0.35, 0, p);
    sim.apply(0, { k: 'hmove', x: p.x, z: p.z });
    sim.apply(0, { k: 'wave' });
    let hurt = false;
    for (let i = 0; i < 20 * 90 && !hurt; i++) {
      sim.step();
      if (hero.hp < hero.maxHp - 1 || hero.dead) hurt = true;
    }
    expect(hurt).toBe(true);
  });

  it('un héros qui rejoint un soldat au combat attire les coups de l’ennemi', () => {
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'brom' }] }));
    sim.players[0].gold = 5000;
    for (let s = 0; s < sim.map.slots.length; s++) if (!sim.map.slots[s].locked) sim.apply(0, { k: 'build', slot: s, fam: 1 });
    const hero = sim.heroes[0].u;
    sim.apply(0, { k: 'wave' });
    let sent = -1, hurt = false;
    let foe: (typeof sim.enemies)[number] | null = null;
    // on ne regarde que les coups reçus tant que l'ennemi visé est vivant
    for (let i = 0; i < 20 * 120 && !hurt && !(foe && foe.dead); i++) {
      sim.step();
      if (sim.nextWaveT > 0) sim.apply(0, { k: 'wave' });
      if (sent < 0) {
        // un ennemi déjà au contact d'un soldat : le héros se colle derrière lui et l'attaque
        const e = sim.enemies.find((e) => !e.dead && e.def.dmg[1] > 0 && e.fighting && !e.def.ab.cleave);
        if (e) {
          hero.x = hero.hx = e.x + 0.6;
          hero.z = hero.hz = e.z;
          hero.moving = false;
          hero.target = e;
          e.blockers.push(hero);
          foe = e;
          sent = i;
        }
      } else if (hero.hp < hero.maxHp - 0.5 || hero.dead) hurt = true;
    }
    expect(sent).toBeGreaterThanOrEqual(0);
    expect(hurt).toBe(true);
  });
});

describe('arbre de compétences et boutique', () => {
  const full = TREE.map(() => 5);

  it('les bonus de l’arbre s’appliquent au joueur qui les a achetés', () => {
    const base = new Sim(cfg());
    const boosted = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', tree: full }] }));
    expect(boosted.players[0].gold).toBe(base.players[0].gold + 100);
    expect(boosted.maxLives).toBe(base.maxLives + 2);
    // l'atelier ne touche plus au héros (il progresse dans son propre arbre)
    expect(boosted.heroes[0].u.maxHp).toBe(base.heroes[0].u.maxHp);
    // soldats de caserne : plus de points de vie
    const slot = base.map.slots.findIndex((s) => !s.locked);
    base.apply(0, { k: 'build', slot, fam: 1 });
    boosted.apply(0, { k: 'build', slot, fam: 1 });
    expect(boosted.units.find((u) => u.tower)!.maxHp).toBeGreaterThan(base.units.find((u) => u.tower)!.maxHp);
    // un arbre plein coûte 9 étoiles par branche
    expect(treeCost(full)).toBe(9 * TREE.length);
  });

  it('les objets se consomment et agissent', () => {
    const items = ITEMS.map(() => 1);
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', items }] }));
    const g0 = sim.players[0].gold;
    sim.apply(0, { k: 'item', i: Item.Bourse, x: 0, z: 0 });
    expect(sim.players[0].gold).toBe(g0 + 150);
    expect(sim.players[0].items[Item.Bourse]).toBe(0);
    // délai entre deux objets, puis stock épuisé
    sim.apply(0, { k: 'item', i: Item.Potion, x: 0, z: 0 });
    expect(sim.players[0].items[Item.Potion]).toBe(1);
    for (let i = 0; i < 25; i++) sim.step();
    sim.apply(0, { k: 'item', i: Item.Bourse, x: 0, z: 0 });
    expect(sim.players[0].gold).toBe(g0 + 150);
    // givre : les ennemis de la zone sont figés
    sim.apply(0, { k: 'wave' });
    let e: (typeof sim.enemies)[number] | undefined;
    for (let i = 0; i < 20 * 30 && !e; i++) { sim.step(); e = sim.enemies.find((q) => !q.dead && q.dist > 2 && !q.def.boss); }
    sim.apply(0, { k: 'item', i: Item.Givre, x: e!.x, z: e!.z });
    expect(e!.stunT).toBeGreaterThan(20);
    const d = e!.dist;
    for (let i = 0; i < 40; i++) sim.step();
    expect(e!.dist).toBe(d);
  });

  it('un client ne peut pas gonfler son arbre ni son stock', () => {
    const m = sanitizeMeta([7, -3, 'x', 2.7, 5, 5, 5, 5], [1e9, -1, null]);
    expect(m.tree).toEqual([5, 0, 0, 2, 5, 5, 5]);
    expect(m.items).toEqual([9, 0, 0, 0]);
    expect(sanitizeMeta('bad', {}).tree.every((v) => v === 0)).toBe(true);
    // rang hors bornes, doctrines là où il n'y en a pas : le rang plafonne, les bits inutiles tombent
    const v = sanitizeMeta([0xffff], []).tree[0];
    expect(branchRank(v)).toBe(5);
    expect([0, 1, 2, 3, 4].map((k) => branchAlt(v, k))).toEqual([false, false, true, false, true]);
  });

  it('doctrines : l’une ou l’autre, au même prix, et l’ancienne valeur garde l’effet d’origine', () => {
    for (const b of TREE) expect(b.ranks.map((r) => !!r.alt), b.id).toEqual([false, false, true, false, true]);
    const alt = withAlt(withAlt(5, 2, true), 4, true);
    expect(treeCost([alt])).toBe(treeCost([5]));
    const a = perksOf([5]), z = perksOf([alt]);
    expect(a.rate[0]).toBeCloseTo(0.2);
    expect(a.nightEye).toBe(false);
    expect(z.rate[0]).toBe(0);
    expect(z.nightEye).toBe(true);
    expect(z.airDmg).toBeCloseTo(0.35);
    // une doctrine choisie avant d'avoir le rang ne donne rien
    expect(perksOf([withAlt(1, 2, true)]).nightEye).toBe(false);
  });
});

describe('priorité de ciblage, propriétés d’ennemis, mine et campement', () => {
  const spawn = (sim: Sim, type: string, dist: number, traits = 0) => {
    const e = (sim as any).spawnEnemy(ENEMY_INDEX[type], 0, 1, 0, dist, traits) as Sim['enemies'][number];
    return e;
  };
  const near = (sim: Sim, x: number, z: number, exclude: number[] = []) => {
    let best = -1, bd = Infinity;
    sim.map.slots.forEach((s, i) => {
      if (s.locked || exclude.includes(i) || sim.towerBySlot[i]) return;
      const d = Math.hypot(s.x - x, s.z - z);
      if (d < bd) { bd = d; best = i; }
    });
    return best;
  };

  it('une tour vise selon sa priorité', () => {
    const sim = new Sim(cfg());
    const a = spawn(sim, 'gobelin', 10), b = spawn(sim, 'brute', 11), c = spawn(sim, 'gobelin', 12);
    const find = (p: number) => (sim as any).findTarget(b.x, b.z, 30, true, null, p);
    expect(find(Prio.First)).toBe(c);
    expect(find(Prio.Last)).toBe(a);
    expect(find(Prio.Strong)).toBe(b);
    expect(find(Prio.Close)).toBe(b);
    const slot = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot, fam: 0 });
    const t = sim.towers[0];
    sim.apply(0, { k: 'prio', tower: t.id, p: Prio.Strong });
    expect(t.prio).toBe(Prio.Strong);
    sim.apply(0, { k: 'prio', tower: t.id, p: 9 });
    expect(t.prio).toBe(Prio.Strong);
  });

  it('un camouflé n’est visé que s’il est repéré', () => {
    const sim = new Sim(cfg());
    const e = spawn(sim, 'brute', 14, Trait.Camo);
    // héros loin de l'ennemi
    sim.heroes[0].u.x = e.x + 30; sim.heroes[0].u.hx = sim.heroes[0].u.x;
    const archer = near(sim, e.x, e.z);
    sim.apply(0, { k: 'build', slot: archer, fam: 0 });
    for (let i = 0; i < 10; i++) { (sim as any).stepSupport(); expect((sim as any).findTarget(e.x, e.z, 3, true)).toBe(null); }
    const mage = near(sim, e.x, e.z);
    sim.players[0].gold = 1000;
    sim.apply(0, { k: 'build', slot: mage, fam: 2 });
    (sim as any).stepSupport();
    expect(e.revealed).toBe(true);
    expect((sim as any).findTarget(e.x, e.z, 3, true)).toBe(e);
  });

  it('le plomb ne craint que la magie et les explosions', () => {
    const sim = new Sim(cfg());
    const e = spawn(sim, 'brute', 10, Trait.Lead);
    const hp = e.hp;
    const phys = sim.damage(e, 50, DmgType.Phys, 0, null);
    expect(phys).toBeGreaterThan(0);
    expect(e.hp).toBeCloseTo(hp - phys);
    const boom = sim.damage(e, 50, DmgType.Phys, 0, null, 0, false, true);
    expect(phys).toBeLessThan(boom * LEAD_PHYS * 1.01);
    expect(sim.damage(e, 50, DmgType.Magic, 0, null)).toBeGreaterThan(0);
  });

  it('un régénérant récupère ses PV quand on cesse de le blesser', () => {
    const sim = new Sim(cfg());
    const e = spawn(sim, 'brute', 3, Trait.Regrow);
    sim.damage(e, 100, DmgType.True, 0, null);
    const hp = e.hp;
    for (let i = 0; i < 20; i++) sim.step();
    expect(e.hp).toBe(hp);
    for (let i = 0; i < 40; i++) sim.step();
    expect(e.hp).toBeGreaterThan(hp);
  });

  it('les vagues de l’histoire et de la survie portent des propriétés', () => {
    const lvl = LEVELS[6];
    const waves = genStoryWaves(lvl, 2);
    expect(waves.some((w) => w.groups.some((g) => (g.traits ?? 0) & Trait.Lead))).toBe(true);
    // le premier niveau n'en a pas
    expect(genStoryWaves(LEVELS[0], 1).every((w) => w.groups.every((g) => !g.traits))).toBe(true);
    const s = genSurvivalWave('vallee', 7, 20, [0]);
    expect(s.groups.some((g) => g.traits)).toBe(true);
  });

  it('une mine rapporte de l’or à chaque vague', () => {
    const sim = new Sim(cfg());
    const slot = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot, fam: 4 });
    expect(sim.towers[0].fam).toBe('mine');
    const g = sim.players[0].gold;
    sim.apply(0, { k: 'wave' });
    expect(sim.players[0].gold).toBe(g + TOWERS.mine[0].income!);
    // une mine ne tire pas et n'a pas de priorité
    sim.apply(0, { k: 'prio', tower: sim.towers[0].id, p: 2 });
    expect(sim.towers[0].prio).toBe(0);
  });

  it('un campement accélère les tours voisines', () => {
    const sim = new Sim(cfg());
    sim.players[0].gold = 2000;
    const s0 = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot: s0, fam: 0 });
    const t = sim.towers[0];
    const s1 = near(sim, t.x, t.z, [s0]);
    const d = Math.hypot(sim.map.slots[s1].x - t.x, sim.map.slots[s1].z - t.z);
    sim.apply(0, { k: 'build', slot: s1, fam: 5 });
    sim.step();
    if (d <= TOWERS.camp[0].range) {
      expect(t.auraRate).toBeCloseTo(TOWERS.camp[0].aura!.rate);
      expect(t.auraRange).toBeCloseTo(TOWERS.camp[0].aura!.range);
    } else expect(t.auraRate).toBe(0);
    expect(campAura(4, [0, 3]).dmg).toBeGreaterThan(0);
    expect(campAura(3, [2, 0]).mark).toBeGreaterThan(0);
  });

  it('l’Intendance de l’atelier enrichit les mines et renforce les campements', () => {
    const W = TREE.findIndex((b) => b.id === 'works');
    expect(W).toBe(4);
    const tree = TREE.map((_, i) => (i === W ? 5 : 0));
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', tree }] }));
    const slot = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot, fam: 4 });
    const g = sim.players[0].gold;
    sim.apply(0, { k: 'wave' });
    // +15 % +20 % +15 % = +50 %
    expect(sim.players[0].gold).toBe(g + Math.round(TOWERS.mine[0].income! * 1.5));
    const a = campAura(0, [0, 0], 0.35, 0.27);
    expect(a.rate).toBeCloseTo(TOWERS.camp[0].aura!.rate * 1.35);
    expect(a.r).toBeCloseTo(TOWERS.camp[0].range * 1.27);
  });

  it('une ancienne sauvegarde rend les étoiles de l’ancienne branche Héros', () => {
    const p = sanitizeProgress({ tree: [1, 0, 0, 0, 5, 2] });
    expect(p.tree).toEqual([1, 0, 0, 0, 0, 2, 0]);
    expect(p.treeV).toBe(TREE_VERSION);
    expect(sanitizeProgress({ tree: [0, 0, 0, 0, 3, 0], treeV: TREE_VERSION }).tree[4]).toBe(3);
  });
});

describe('classes du héros', () => {
  const spawn = (sim: Sim, type: string, dist: number, traits = 0) =>
    (sim as any).spawnEnemy(ENEMY_INDEX[type], 0, 1, 0, dist, traits) as Sim['enemies'][number];
  it('sans vocation : Aventurier, compétences de base', () => {
    const sim = new Sim(cfg());
    const h = sim.heroes[0];
    expect(h.cls).toBe(null);
    expect(h.skills.map((s) => s?.id ?? null)).toEqual(['coup', 'souffle', 'elan']);
    expect(h.u.range).toBe(0);
  });

  it('l’arbre : étages ouverts par les points de la voie, équipement, coût', () => {
    const mage = CLASSES.findIndex((c) => c.id === 'mage');
    const ids = (b: HeroBuild) => heroSkills(b).map((s) => s.id);
    expect(ids(B(mage))).toEqual(['boule', 'souffle', 'elan']);
    expect(ids(B(mage, 0, 4))).toEqual(['boule', 'flammes', 'meteore']);
    expect(ids(B(mage, 1, 4))).toEqual(['boule', 'nova', 'blizzard']);
    // sans ultime appris, celui de l'Aventurier reste
    expect(ids(B(mage, 2, 1))).toEqual(['boule', 'eclair', 'elan']);
    expect(heroPassives(B(mage, 0, 4))).toEqual(['brulure', 'combustion']);
    expect(buildCost(B(mage, 0, 4))).toBe(1 + ROUTE_TOTAL);
    // rien ne s'ouvre avant la maîtrise ; les étages, avec 2, 4 et 6 points dans la voie
    expect(nodeOpen(emptyBuild(mage), routeNode(0, 0))).toBe(false);
    const b = B(mage);
    expect(nodeOpen(b, routeNode(0, 0)) && nodeOpen(b, routeNode(2, 0))).toBe(true);
    expect([1, 2, 3].map((k) => nodeGate(b, routeNode(0, k)))).toEqual([2, 4, 6]);
    b.r[routeNode(0, 0)] = 3;
    expect([1, 2, 3].map((k) => nodeGate(b, routeNode(0, k)))).toEqual([0, 0, 2]);
    // on ne reprend pas un point qui fermerait un nœud appris
    b.r[routeNode(0, 2)] = 1;
    b.r[routeNode(0, 3)] = 1;
    expect(nodeRemovable(b, routeNode(0, 0))).toBe(false);
    expect(nodeRemovable(b, 0)).toBe(false);
    expect(nodeRemovable(b, routeNode(0, 3))).toBe(true);
    // une page complète se paie avec les points de l'histoire
    const max = heroPoints(Array.from({ length: LEVELS.length }, () => [3, 3, 3]));
    expect(buildCost(full(mage))).toBeLessThanOrEqual(max);
    expect(heroPoints([[3, 0, 0], [1, 2, 0], undefined as unknown as number[], [0, 0, 0]])).toBe(4);
  });

  it('l’équipement : une technique et un ultime de voies différentes, trois passifs, quatre avec la volonté', () => {
    const b = full(0);
    expect(b.pas.length).toBe(4);
    b.r[WILL_NODE] = 0;
    expect(fitLoadout(b).pas.length).toBe(3);
    const mix = sanitizeBuild({ ...full(0), tech: 1, ult: 2, pas: [routeNode(2, 2), routeNode(0, 1), routeNode(0, 1), 0, 99] });
    expect(heroSkills(mix).map((s) => s.id)).toEqual(['charge', 'ralliement', 'cyclone']);
    expect(mix.pas.slice(0, 2)).toEqual([routeNode(2, 2), routeNode(0, 1)]);
    expect(new Set(mix.pas).size).toBe(4);
    // un passif appris mais non équipé ne joue pas
    expect(heroPassives({ ...full(0), pas: [routeNode(0, 1)] })).toEqual(['riposte']);
  });

  it('un client ne peut pas gonfler sa page : étages fermés coupés, rangs bornés', () => {
    const r = Array(NODE_COUNT).fill(9);
    const all = sanitizeBuild({ cls: 0, r, ev: r, tech: 7, ult: -5, pas: 'x' });
    expect(all.r).toEqual(classNodes(CLASSES[0]).map((n) => n.costs.length));
    expect(all.ev.every((v) => v === 0 || v === 1)).toBe(true);
    // un ultime sans rien dessous
    const lone = Array(NODE_COUNT).fill(0); lone[0] = 1; lone[routeNode(1, 3)] = 3;
    expect(sanitizeBuild({ cls: 0, r: lone }).r[routeNode(1, 3)]).toBe(0);
    for (const bad of [null, {}, { cls: 99, r }, { cls: 0 }, { cls: 0, r: [1, 2] }, { cls: 0, r: r.map((_, i) => (i ? 9 : 0)) }]) expect(sanitizeBuild(bad).cls).toBe(-1);
  });

  it('une ancienne page est convertie sans coûter plus de points, et chaque classe garde la sienne', () => {
    // ancien format : racine, puis 6 nœuds par route (compétence, 3 rangs, passif, 3 rangs, passif, ultime) et 6 fondamentaux
    const costs = [2, 1, 2, 1, 2, 3], ranks = [1, 3, 1, 3, 1, 1];
    for (let j = 0; j < 3; j++) for (let n = 0; n <= 6; n++) for (const noLast of [false, true]) {
      const r = Array(19).fill(0); r[0] = 1;
      let paid = 1;
      for (let k = 0; k < n; k++) if (!(noLast && k === 4)) { r[1 + 6 * j + k] = ranks[k]; paid += costs[k] * ranks[k]; }
      const h = sanitizePages({ cls: 3, r, core: [3, 0, 0, 0, 0, 0] });
      const b = h.pages[3];
      expect(h.cls).toBe(3);
      expect(buildCost(b), `${j}/${n}`).toBeLessThanOrEqual(paid);
      if (n > 0) expect(heroSkills(b)[1].id).toBe(CLASSES[3].routes[j].tech.id);
      if (n > 2) expect(heroPassives(b)).toContain(CLASSES[3].routes[j].passives[0].id);
      if (n === 6) expect(heroSkills(b)[2].id).toBe(CLASSES[3].routes[j].ult.id);
    }
    const two = sanitizePages({ cls: 1, pages: [B(0, 0, 2), B(1, 2, 4), null] });
    expect(two.cls).toBe(1);
    expect(buildCost(two.pages[0])).toBe(1 + 4 + 2);
    expect(buildCost(two.pages[1])).toBe(1 + ROUTE_TOTAL);
    expect(sanitizePages({ cls: 4, pages: two.pages }).cls).toBe(-1);
    // relire ce qu'on a écrit ne change rien
    expect(sanitizePages(JSON.parse(JSON.stringify(two)))).toEqual(two);
  });

  it('un mage arcaniste repère les camouflés de plus loin avec Clairvoyance', () => {
    const mage = CLASSES.findIndex((c) => c.id === 'mage');
    const mk = (n: number) => {
      const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'nox', build: B(mage, 2, n) }] }));
      const u = sim.heroes[0].u;
      const e = spawn(sim, 'gobelin', 3, Trait.Camo);
      u.x = u.hx = e.x + 4; u.z = u.hz = e.z;
      sim.step();
      return e.revealed;
    };
    expect(mk(1)).toBe(false);
    expect(mk(2)).toBe(true);
  });

  it('chaque point dépensé dans une voie renforce le héros', () => {
    const a = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: B(0) }] })).heroes[0];
    const b = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: B(0, 1, 4) }] })).heroes[0];
    const c = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: B(0, 0, 4) }] })).heroes[0];
    expect(b.u.maxHp).toBeGreaterThan(a.u.maxHp * 1.15);
    expect(b.u.armor).toBeGreaterThan(a.u.armor + 0.1);
    expect(c.u.dmgMax).toBeGreaterThan(a.u.dmgMax * 1.15);
    expect(c.u.cdTicks).toBeLessThan(a.u.cdTicks);
    // Duelliste : +1,25 % de dégâts par point
    expect(heroStatBonus(B(0, 0, 1)).dmg).toBeCloseTo(0.05);
  });

  it('éveil : au troisième rang seulement, annoncé dans l’instantané, et choisi librement', () => {
    const b = B(0, 0, 4);
    b.r[routeNode(0, 0)] = 2;
    expect(kitWake(0, buildKit(b), 1)).toBe(null);
    b.r[routeNode(0, 0)] = 3;
    expect(kitWake(0, buildKit(b), 1)?.name).toBe('Œil du cyclone');
    b.ev[routeNode(0, 0)] = 1;
    expect(kitWake(0, buildKit(b), 1)?.name).toBe('Danse écarlate');
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: b }] }));
    const s = new Snapshot();
    s.decode(encodeSnapshot(sim, []));
    expect(s.hKit[0]).toBe(buildKit(b));
    for (const c of CLASSES) for (const k of [c.a, ...c.routes.flatMap((r) => [r.tech, r.ult])]) {
      expect(k.wake?.length, k.id).toBe(2);
      for (const w of k.wake!) expect(wakeText(w).length, `${k.id}/${w.name}`).toBeGreaterThan(8);
    }
  });

  it('éveils en jeu : écho, ralentissement, exécution, sol en feu, deux tourelles', () => {
    const go = (cls: number, j: number, ev: number, slot: 0 | 1 | 2, type = 'brute') => {
      const b = full(cls);
      b.tech = b.ult = j;
      b.ev = b.ev.map(() => ev);
      const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: b }] }));
      const h = sim.heroes[0];
      h.level = 6;
      const e = spawn(sim, type, 8);
      sim.step();
      h.u.x = h.u.hx = e.x + 1.5; h.u.z = h.u.hz = e.z;
      return { sim, h, e, cast: () => sim.apply(0, { k: 'hskill', i: slot, x: e.x, z: e.z }) };
    };
    // Flèche jumelle : un second tir part tout seul 0,7 s plus tard, une seule fois
    const twin = go(2, 0, 0, 0);
    twin.e.hp = twin.e.maxHp = 1e6;
    let shots = 0;
    twin.cast();
    for (let i = 0; i < 60; i++) { shots += sim_count(twin.sim, Ev.HeroSkill); twin.sim.step(); }
    expect(shots).toBe(2);
    // Pointe de givre : ralentit
    const ice = go(2, 0, 1, 0);
    ice.e.hp = ice.e.maxHp = 1e6;
    ice.cast();
    expect(ice.e.slowMul).toBeCloseTo(0.6);
    // Coup de grâce : achève sous 15 % de PV
    const kill = go(0, 0, 1, 2);
    kill.e.maxHp = 1e6; kill.e.hp = 1e5;
    kill.cast();
    expect(kill.e.dead).toBe(true);
    // Brasier : le sol brûle après la boule de feu
    const fire = go(3, 0, 0, 0);
    fire.cast();
    expect((fire.sim as unknown as { zones: unknown[] }).zones.length).toBe(1);
    // Tourelles jumelles
    const tw = go(5, 1, 0, 1);
    const n = tw.sim.units.length;
    tw.cast();
    expect(tw.sim.units.length).toBe(n + 2);
  });

  it('faveurs : deux au choix aux niveaux prévus, une seule prise, jamais deux fois la même', () => {
    const sim = new Sim(cfg());
    const h = sim.heroes[0];
    const add = (xp: number) => (sim as any).addXp(h, xp);
    add(HERO_XP[BOON_LEVELS[0]] - 1);
    add(HERO_XP[10] ?? 1e6);
    add(1e6);
    expect(h.level).toBe(10);
    expect(h.offers.length).toBe(BOON_LEVELS.length);
    const s = new Snapshot();
    s.decode(encodeSnapshot(sim, []));
    expect([s.hOffer[0] >> 4, s.hOffer[0] & 15]).toEqual(h.offers[0]);
    // une faveur qui n'est pas proposée est refusée
    const other = BOONS.findIndex((_, i) => !h.offers[0].includes(i));
    sim.apply(0, { k: 'boon', b: other });
    sim.apply(0, { k: 'boon', b: 'x' as unknown as number });
    expect(h.boons).toEqual([]);
    while (h.offers.length) sim.apply(0, { k: 'boon', b: h.offers[0][1] });
    expect(h.boons.length).toBe(BOON_LEVELS.length);
    expect(new Set(h.boons).size).toBe(h.boons.length);
    // un héros de mêlée ne reçoit pas de portée
    expect(h.boons.includes(BOON_INDEX.lynx)).toBe(false);
    const s2 = new Snapshot();
    s2.decode(encodeSnapshot(sim, []));
    expect(s2.hOffer[0]).toBe(0);
    expect(BOONS.filter((_, i) => s2.hBoons[0] & (1 << i)).length).toBe(BOON_LEVELS.length);
    expect(BOONS.length).toBeLessThanOrEqual(16);
  });

  it('faveurs en jeu : Cuir épais, Dur à cuire une fois par vague', () => {
    const sim = new Sim(cfg());
    const h = sim.heroes[0];
    const hp = h.u.maxHp;
    h.offers.push([BOON_INDEX.cuir, BOON_INDEX.fer], [BOON_INDEX.tenace, BOON_INDEX.fer]);
    sim.apply(0, { k: 'boon', b: BOON_INDEX.cuir });
    expect(h.u.maxHp).toBe(Math.round(hp * 1.2));
    sim.apply(0, { k: 'boon', b: BOON_INDEX.tenace });
    (sim as any).hurtUnit(h.u, 1e6);
    expect(h.u.dead).toBe(false);
    expect(h.u.hp).toBeCloseTo(h.u.maxHp * 0.4);
    (sim as any).hurtUnit(h.u, 1e6);
    expect(h.u.dead).toBe(true);
  });

  it('une tourelle posée sur un bâtiment apparaît à côté', () => {
    const art = CLASSES.findIndex((c) => c.id === 'artificier');
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'brom', build: B(art, 1, 1) }] }));
    const h = sim.heroes[0];
    h.level = 6;
    const slot = sim.map.slots.findIndex((s) => !s.locked);
    sim.apply(0, { k: 'build', slot, fam: 0 });
    const t = sim.towers[0];
    h.u.x = h.u.hx = t.x + 2; h.u.z = h.u.hz = t.z;
    const before = new Set(sim.units);
    sim.apply(0, { k: 'hskill', i: 1, x: t.x, z: t.z });
    const tur = sim.units.filter((u) => !before.has(u));
    // deux tourelles : la voie est au rang III, éveillée en Tourelles jumelles
    expect(tur.length).toBe(2);
    for (const s of sim.map.slots) for (const u of tur) expect(Math.hypot(u.x - s.x, u.z - s.z)).toBeGreaterThan(1.05);
  });

  it('Malédiction : les ennemis maudits subissent plus de dégâts', () => {
    const necro = CLASSES.findIndex((c) => c.id === 'necro');
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'nox', build: B(necro, 2, 4) }] }));
    const h = sim.heroes[0];
    h.level = 6;
    const e = spawn(sim, 'brute', 6);
    const e2 = spawn(sim, 'brute', 30);
    sim.step();
    h.u.x = h.u.hx = e.x + 3; h.u.z = h.u.hz = e.z;
    sim.apply(0, { k: 'hskill', i: 2, x: e.x, z: e.z });
    sim.step();
    expect(e.curseT).toBeGreaterThan(0);
    expect(e2.curseT).toBe(0);
    const h0 = e.hp, h1 = e2.hp;
    sim.damage(e, 30, DmgType.True, 0, null);
    sim.damage(e2, 30, DmgType.True, 0, null);
    // 40 % de base, ×1,3 au rang III, ×1,25 avec l'éveil Fardeau
    expect(h0 - e.hp).toBeCloseTo(1.65 * (h1 - e2.hp), 3);
  });

  it('chaque compétence de chaque voie se lance avec chacun de ses éveils', () => {
    for (let c = 0; c < CLASSES.length; c++) for (let j = 0; j < 3; j++) for (const ev of [0, 1]) {
      const b = full(c), r = CLASSES[c].routes[j], id = `${CLASSES[c].id}/${j}/${ev}`;
      b.tech = b.ult = j;
      b.ev = b.ev.map(() => ev);
      const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', build: b }] }));
      const h = sim.heroes[0];
      expect(h.skills.map((s) => s.id), id).toEqual([CLASSES[c].a.id, r.tech.id, r.ult.id]);
      h.level = 10;
      const e = spawn(sim, 'brute', 6);
      sim.step();
      h.u.x = h.u.hx = e.x + 2; h.u.z = h.u.hz = e.z;
      for (const i of [0, 1, 2] as const) sim.apply(0, { k: 'hskill', i, x: e.x, z: e.z });
      expect(h.cds.every((v) => v > 0), id).toBe(true);
      for (let i = 0; i < 20 * 8; i++) sim.step();
      expect(Number.isFinite(e.hp) && Number.isFinite(h.u.hp), id).toBe(true);
      const s = new Snapshot();
      s.decode(encodeSnapshot(sim, sim.events));
      expect(s.hLevel[0], id).toBe(10);
    }
  });

  it('les identifiants des compétences et des passifs sont uniques', () => {
    const ids = CLASSES.flatMap((c) => classNodes(c).map((n) => (n.kind === 'skill' ? n.skill.id : n.kind === 'passive' ? n.id : 'volonte-' + c.id)));
    expect(new Set(ids).size).toBe(ids.length);
  });
});

describe('chapardeur', () => {
  const thief = (sim: Sim) => {
    const len = sim.map.paths[0].length;
    const e = (sim as any).spawnEnemy(ENEMY_INDEX.chapardeur, 0, 1, 0, len * 0.6) as Sim['enemies'][number];
    return e;
  };
  it('vole de l’or, repart en arrière et s’échappe sans coûter de vie', () => {
    const sim = new Sim(cfg());
    sim.players[0].gold = 500;
    const lives = sim.lives;
    const e = thief(sim);
    for (let i = 0; i < 40 && !e.fleeing; i++) (sim as any).stepEnemies();
    expect(e.fleeing).toBe(true);
    expect(e.loot).toBe(75);
    expect(sim.players[0].gold).toBe(425);
    const d0 = e.dist;
    (sim as any).stepEnemies();
    expect(e.dist).toBeLessThan(d0);
    for (let i = 0; i < 20 * 120 && !e.dead; i++) (sim as any).stepEnemies();
    expect(e.dead).toBe(true);
    expect(sim.players[0].gold).toBe(425);
    expect(sim.lives).toBe(lives);
  });
  it('tué en fuite, il rend l’or avec un bonus', () => {
    const sim = new Sim(cfg());
    sim.players[0].gold = 1000;
    const e = thief(sim);
    for (let i = 0; i < 40 && !e.fleeing; i++) (sim as any).stepEnemies();
    expect(sim.players[0].gold).toBe(850);
    const before = sim.players[0].gold;
    sim.damage(e, 9999, DmgType.True, 0, null);
    expect(e.dead).toBe(true);
    // 150 volés, rendus avec 50 % en plus, et la prime
    expect(sim.players[0].gold - before).toBeGreaterThanOrEqual(225);
  });
  it('apparaît dans certaines vagues de l’histoire', () => {
    const n = LEVELS.slice(1).reduce((a, l) => a + genStoryWaves(l, 2).reduce((b, w) => b + w.groups.filter((g) => g.type === ENEMY_INDEX.chapardeur).length, 0), 0);
    expect(n).toBeGreaterThan(5);
    expect(genStoryWaves(LEVELS[0], 1).some((w) => w.groups.some((g) => g.type === ENEMY_INDEX.chapardeur))).toBe(false);
  });
});

describe('boss', () => {
  it('Kessin change d’arène et appelle sa garde en se transformant', () => {
    const sim = new Sim(cfg({ mapId: 'trone' }));
    const e = (sim as any).spawnEnemy(ENEMY_INDEX.kessin1, 0, 1, 0, 20) as Sim['enemies'][number];
    const n0 = sim.enemies.length;
    sim.damage(e, e.hp + 1, DmgType.True, 0, null);
    expect(e.dead).toBe(false);
    expect(e.type).toBe(ENEMY_INDEX.kessin2);
    expect(e.path).toBe(1);
    expect(sim.enemies.length - n0).toBe(6);
  });
});

describe('Kessin s’adapte', () => {
  it('les ennemis résistent au type de dégâts dominant de la vague précédente', () => {
    const sim = new Sim(cfg({ mapId: 'plaines' }));
    expect(sim.adaptive).toBe(true);
    const e = (sim as any).spawnEnemy(ENEMY_INDEX.diablotin, 0, 1, 0, 10) as Sim['enemies'][number];
    e.armor = 0; e.mres = 0; e.hp = e.maxHp = 1e6;
    expect(sim.damage(e, 100, DmgType.Phys, 0, null)).toBeCloseTo(100);
    (sim as any).adaptWave();
    expect(sim.adapt[0]).toBeCloseTo(0.05);
    expect(sim.damage(e, 100, DmgType.Phys, 0, null)).toBeCloseTo(95);
    expect(sim.damage(e, 100, DmgType.Magic, 0, null)).toBeCloseTo(102.5);
    // vague équilibrée : rien de nouveau, la résistance s'estompe
    sim.damage(e, 100, DmgType.Magic, 0, null);
    (sim as any).adaptWave();
    expect(sim.adapt[0]).toBeCloseTo(0);
    expect(new Sim(cfg()).adaptive).toBe(false);
  });
});

describe('renforts nommés', () => {
  const units = (tree: number[]) => {
    const sim = new Sim(cfg({ players: [{ id: 0, name: 'A', hero: 'samuel', tree }] }));
    const before = new Set(sim.units);
    (sim as any).castSpell(0, 1, 1, 0, 0);
    return sim.units.filter((u) => !before.has(u));
  };
  it('miliciens, puis chevaliers, puis paladins selon l’atelier', () => {
    const m = units([0, 0, 0, 0, 0, 0, 0]);
    expect(m.length).toBe(2);
    expect(m[0].maxHp).toBe(90);
    const c = units([0, 0, 0, 0, 0, 0, 1]);
    expect(c[0].maxHp).toBe(170);
    expect(c[0].armor).toBeCloseTo(0.35);
    const p = units([0, 0, 0, 0, 0, 0, 5]);
    expect(p.length).toBe(3);
    expect(p[0].maxHp).toBe(280);
    expect(p[0].regen).toBeGreaterThan(0);
  });
});

describe('météo', () => {
  it('surtout du soleil, selon le monde', () => {
    let rain = 0, night = 0, ash = 0;
    for (let w = 2; w < 400; w++) {
      const v = weatherFor('vallee', 7, w), c = weatherFor('cendre', 7, w);
      if (v.rain) rain++;
      if (v.night) night++;
      if (c.rain) ash++;
    }
    expect(rain).toBeGreaterThan(20);
    expect(rain).toBeLessThan(110);
    expect(night).toBeLessThan(110);
    expect(ash).toBe(0);
    expect(weatherFor('marais', 7, 1)).toEqual({ rain: false, night: false });
  });
  it('la nuit, les archers loin des torches voient moins loin ; la pluie éteint les feux', () => {
    const sim = new Sim(cfg());
    expect(sim.map.torches.length).toBeGreaterThan(2);
    const t = sim.map.torches[0];
    expect(sim.lit(t.x + 1, t.z)).toBe(true);
    expect(sim.lit(t.x + 30, t.z + 30)).toBe(false);
    const e = (sim as any).spawnEnemy(ENEMY_INDEX.gobelin, 0, 1, 0, 10) as Sim['enemies'][number];
    e.hp = e.maxHp = 1e6;
    e.burnDps = 20; e.burnT = 100;
    (sim as any).stepEnemies();
    const dry = 1e6 - e.hp;
    sim.rain = true;
    (sim as any).stepEnemies();
    expect(1e6 - e.hp - dry).toBeCloseTo(dry * 0.5);
    expect(e.burnT).toBe(97);
  });
});

describe('carte interactive', () => {
  const prop = (sim: Sim, kind: PropKind) => sim.map.props.findIndex((p) => p.kind === kind);
  it('chaque carte a ses éléments, hors des emplacements et des obstacles', () => {
    for (const id of Object.keys(MAPS)) {
      const m = buildRuntimeMap(id, 1);
      expect(m.props.filter((p) => p.kind === PropKind.Poudre).length).toBe(2);
      expect(m.props.filter((p) => p.kind === PropKind.Camp).length).toBe(1);
      expect(m.props.filter((p) => p.kind === PropKind.Secret).length).toBe(2);
      for (const p of m.props) {
        for (const s of m.slots) expect(Math.hypot(s.x - p.x, s.z - p.z)).toBeGreaterThan(1.4);
        for (const o of m.obstacles) expect(Math.hypot(o.x - p.x, o.z - p.z)).toBeGreaterThan(o.r);
      }
      expect(buildRuntimeMap(id, 3).props).toEqual(m.props);
    }
  });
  it('le tonneau n’explose qu’une fois par partie ; le camp coûte de l’or et envoie des mercenaires', () => {
    const sim = new Sim(cfg());
    const i = prop(sim, PropKind.Poudre);
    sim.apply(0, { k: 'prop', i });
    expect(sim.propState[i]).toBe(1);
    sim.apply(0, { k: 'wave' });
    expect(sim.propState[i]).toBe(1);
    const gold0 = sim.players[0].gold;
    sim.apply(0, { k: 'prop', i });
    expect(sim.players[0].gold).toBe(gold0);
    const c = prop(sim, PropKind.Camp);
    const gold = sim.players[0].gold, units = sim.units.length;
    sim.apply(0, { k: 'prop', i: c });
    expect(sim.players[0].gold).toBe(gold - 90);
    expect(sim.units.length).toBe(units + 3);
    sim.apply(0, { k: 'prop', i: c });
    expect(sim.players[0].gold).toBe(gold - 90);
  });
  it('un secret se trouve en insistant, une seule fois', () => {
    const sim = new Sim(cfg());
    const i = prop(sim, PropKind.Secret);
    const gold = sim.players[0].gold;
    for (let k = 0; k < 20; k++) {
      sim.apply(0, { k: 'prop', i });
      sim.propCd[i] = 0;
    }
    expect(sim.propState[i]).toBe(PROP_FOUND);
    expect(sim.players[0].gold).toBeGreaterThan(gold);
    const snap = new Snapshot();
    snap.decode(encodeSnapshot(sim, []));
    expect(snap.propN).toBe(sim.map.props.length);
    expect(snap.propState[i]).toBe(PROP_FOUND);
  });
});
