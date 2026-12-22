/**
 * Benchmark de rendu : lance la scène de stress (?bench) dans Chromium et vérifie le budget.
 *   pnpm bench                 (serveur sur http://localhost:3000)
 *   pnpm bench -- --gpu        (utilise le GPU de la machine au lieu du rendu logiciel)
 *   pnpm bench -- --fp         (même scène, par les yeux du héros : huit directions, la plus lourde est jugée)
 *   BENCH_URL=https://defend.sayk.fr pnpm bench
 */
const { chromium } = require('playwright');

const URL = (process.env.BENCH_URL || 'http://localhost:3000') + '/?bench';
const gpu = process.argv.includes('--gpu'), fp = process.argv.includes('--fp');
const MAX_CALLS = 120, MAX_TRIS = 350000;

(async () => {
  const args = gpu ? ['--enable-gpu', '--ignore-gpu-blocklist'] : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
  const browser = await chromium.launch({ headless: !gpu, args });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  // sans la fenêtre du premier lancement, qui cacherait la scène sur l'image
  await page.addInitScript(() => localStorage.setItem('dfend.skinChosen2', 'true'));
  await page.goto(URL);
  await page.waitForTimeout(35000);
  if (fp) {
    const dedans = await page.evaluate(() => {
      const g = window.__dfend.app.game;
      g.toggleFirstPerson();
      return g.fps.on;
    });
    if (!dedans) { console.log('Vue du héros refusée'); process.exit(1); }
    await page.waitForTimeout(3000);
  }
  // mesure des temps de frame sur 10 s (vue du héros : 6 images par direction, le temps que le détail se règle)
  const res = await page.evaluate(async (fp) => {
    const times = [], calls = [], tris = [], d = window.__dfend.ui.debug;
    const image = () => new Promise((f) => requestAnimationFrame(f));
    const moy = (a) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);
    if (fp) {
      const { fps, r } = window.__dfend.app.game, info = r.gl.info.render;
      let last = performance.now();
      for (let k = 0; k < 8; k++) {
        fps.yaw = (k * Math.PI) / 4;
        for (let i = 0; i < 6; i++) { const t = await image(); times.push(t - last); last = t; }
        calls.push(info.calls); tris.push(info.triangles);
      }
      times.sort((a, b) => a - b);
      return { frames: times.length, avg: moy(times), p99: times[Math.floor(times.length * 0.99)], calls: Math.max(...calls), tris: moy(tris), pic: Math.max(...tris), juge: Math.max(...tris), ents: d.ents };
    }
    // la foule change sans cesse : on juge la moyenne des 10 s, pas un instant au hasard
    const mesure = setInterval(() => { calls.push(d.calls); tris.push(d.tris); }, 500);
    let last = performance.now();
    await new Promise((done) => {
      const end = last + 10000;
      const f = (t) => { times.push(t - last); last = t; if (t < end) requestAnimationFrame(f); else done(); };
      requestAnimationFrame(f);
    });
    clearInterval(mesure);
    times.sort((a, b) => a - b);
    return { frames: times.length, avg: moy(times), p99: times[Math.floor(times.length * 0.99)], calls: Math.round(moy(calls)), tris: moy(tris), pic: Math.max(...tris), juge: moy(tris), ents: d.ents };
  }, fp);
  await page.screenshot({ path: fp ? 'tools/out-bench-fp.png' : 'tools/out-bench.png' });
  await browser.close();
  console.log(`Entités : ${res.ents} · draw calls : ${res.calls} · triangles : ${Math.round(res.tris / 1000)}k en moyenne, ${Math.round(res.pic / 1000)}k au plus`);
  console.log(`Frame moyenne : ${res.avg.toFixed(1)} ms (${(1000 / res.avg).toFixed(0)} FPS) · p99 : ${res.p99.toFixed(1)} ms`);
  if (!gpu) console.log('(rendu logiciel : les FPS ne sont pas représentatifs, seuls les draw calls et les triangles comptent)');
  let ok = res.calls <= MAX_CALLS && res.juge <= MAX_TRIS && errors.length === 0;
  if (gpu && res.p99 > 20) ok = false;
  if (errors.length) console.log('Erreurs :', errors.join('\n'));
  console.log(ok ? 'BUDGET RESPECTÉ' : 'BUDGET DÉPASSÉ');
  process.exit(ok ? 0 : 1);
})();
