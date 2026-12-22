// Standbilder der Szene mit angehaltener Uhr: node tools/blick.mjs <ausgabe> [url]
// Szenen: Start, laufende Grabung, gezogene Linie, Abwasser, fertig. Bilder ansehen, nicht nur zählen.
import { chromium } from 'playwright-core';
const out = process.argv[2] ?? '/tmp/s', url = process.argv[3] ?? 'http://localhost:4400/demo/tiefgang/?halt', nur = process.argv[4]?.split(',');
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const auf = async (w, h, dsf = 1, touch = false) => {
  const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dsf, hasTouch: touch });
  p.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text()) && console.log(`[${m.type()}]`, m.text().slice(0, 600))); p.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await p.goto(url); await p.waitForFunction(() => window.__grube, null, { timeout: 120000 }); await p.evaluate((d) => window.__grube.test.scharf(d), dsf); await p.waitForTimeout(800); return p;
};
const lauf = (p, s) => p.evaluate((s) => { const t = window.__grube.test; for (let i = 0; i < s * 30; i++) t.schritt(1 / 30); t.zeichne(); return t.zustand(); }, s);
const foto = async (p, n) => { await p.evaluate(() => window.__grube.test.zeichne()); await p.screenshot({ path: `${out}/${n}.png` }); console.log(n); };
const ziehen = async (p, pts) => { const q = await p.evaluate((a) => a.map(([x, z]) => window.__grube.test.pixel(x, z)), pts); await p.mouse.move(...q[0]); await p.mouse.down(); for (const s of q.slice(1)) await p.mouse.move(...s, { steps: 6 }); await p.mouse.up(); };
const will = (n) => !nur || nur.includes(n);
if (will('tel')) {
  const p = await auf(390, 780, 2, true); await foto(p, 'tel-start');
  for (const i of [1, 2, 3]) { await lauf(p, 0.55); await foto(p, `tel-zug${i}`); }
  console.log(await lauf(p, 40)); await foto(p, 'tel-fertig');
  await ziehen(p, [[-1.6, 3.9], [-1.2, 2], [0.4, 0.9], [2.6, 0.4]]); await lauf(p, 3); await foto(p, 'tel-linie');
  await p.locator('label', { hasText: 'Abwasser' }).click(); console.log(await lauf(p, 90)); await foto(p, 'tel-abwasser'); await p.close();
}
if (will('pc')) { const p = await auf(1440, 860); await foto(p, 'pc-start'); await lauf(p, 45); await foto(p, 'pc-fertig'); await p.evaluate(() => window.__grube.test.blick(-0.5, 0.45)); await foto(p, 'pc-links'); await p.close(); }
if (will('rest')) for (const [n, w, h] of [['klein', 320, 568], ['quer', 844, 390], ['tab', 820, 1180]]) { const p = await auf(w, h); await foto(p, n); await p.close(); }
if (will('live')) { // echte Uhr, echte Ereignisse, Rechenzeit der Simulation
  const p = await auf(390, 780, 1, true); await p.evaluate(() => { const g = window.__grube; let n = 0, m = 0, s = 0; for (let i = 0; i < 600; i++) { const a = performance.now(); g.test.schritt(1 / 60); const d = performance.now() - a; n++; s += d; m = Math.max(m, d); } console.info(`x`); window.__zeit = { mittel: s / n, max: m }; });
  console.log('Simulation ms', await p.evaluate(() => window.__zeit));
  await p.evaluate(() => window.__grube.los()); const st = () => p.evaluate(() => ({ ...window.__grube.test.zustand(), text: document.getElementById('sage').textContent, l: document.getElementById('d-l').textContent, p: document.getElementById('d-p').textContent }));
  await ziehen(p, [[-3, 2.8], [0, 2.4], [3, 2.9]]); await lauf(p, 2); console.log('Linie 1', await st());
  await ziehen(p, [[-3, 0], [-1, 0.6]]); await lauf(p, 60); console.log('Linie 2', await st()); await foto(p, 'live-zwei');
  await p.locator('label', { hasText: 'Strom' }).click(); await lauf(p, 60); console.log('flacher', await st()); await foto(p, 'live-strom');
  await p.click('#zu'); await lauf(p, 4); console.log('zu', await st()); await foto(p, 'live-zu');
  await ziehen(p, [[0, 1.5]]); await lauf(p, 20); console.log('Tipp', await st()); await foto(p, 'live-tipp'); await p.close();
}
await b.close();
