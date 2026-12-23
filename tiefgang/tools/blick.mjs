// Standbilder mit angehaltener Uhr: node tools/blick.mjs <ausgabe> <was,was> [url]
// was: hausanschluss | einfahrt | keller | baugrube | keller+ (Baugrube mit Keller) | seite | park | poster
import { chromium } from 'playwright-core';
import { writeFileSync } from 'node:fs';
const [out = '/tmp/s', was = 'hausanschluss', url = 'http://localhost:4400/demo/tiefgang/?halt'] = process.argv.slice(2);
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const auf = async (w, h, d = 1) => {
  const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: d, hasTouch: w < 900 });
  p.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|parallel_shader/.test(m.text()) && console.log(`[${m.type()}]`, m.text().slice(0, 900))); p.on('pageerror', (e) => console.log('[pageerror]', e.stack?.slice(0, 700)));
  await p.goto(url); await p.waitForFunction(() => window.__grube, null, { timeout: 120000 }); await p.evaluate((d) => window.__grube.test.scharf(d), d); await p.waitForTimeout(300); return p;
};
for (const n of was.split(',')) {
  if (['hausanschluss', 'einfahrt', 'keller', 'baugrube', 'keller+'].includes(n)) {
    const p = await auf(780, 640); // nur die Bühne, groß
    await p.addStyleTag({ content: '.planer{display:block!important;max-width:none}.vorn,.kopf,.ablauf{display:none!important}.buehne{margin:0!important}.bild{height:640px!important;max-height:none!important}' }); await p.waitForTimeout(200);
    const r = await p.evaluate((n) => { const g = window.__grube; g.groesse(); g.zeige(n === 'keller+' ? 'baugrube' : n, { keller: n === 'keller+', leitungen: ['wasser', 'strom', 'glasfaser'] }, 0); return g.test.info(); }, n); console.log(n, JSON.stringify(r));
    const teile = +(process.env.TEILE ?? 3); let zeit = 0;
    for (let i = 0; i < 6; i++) {
      const d = await p.evaluate((i) => { const g = window.__grube; g.schritt(i); return g.test.dauerSchritt(); }, i); if (d === null) break; zeit += d;
      for (let k = 1; k <= teile; k++) { const info = await p.evaluate(([i, t]) => { const g = window.__grube; g.schritt(i); g.test.lauf(t); g.test.zeichne(); return g.test.info(); }, [i, Math.max(0.1, (d * k) / teile - 0.08)]); await p.locator('.bild').screenshot({ path: `${out}/${n}-${i}${'abcdef'[k - 1]}.png` }); if (k === 1) console.log(` ${i} ${info.titel} ${d.toFixed(1)}s calls ${info.calls} tri ${Math.round(info.dreiecke / 1000)}k`); }
    }
    console.log(` gesamt ${zeit.toFixed(0)}s`); await p.close();
  }
  if (n === 'seite') for (const [k, w, h, d] of [['tel', 390, 780, 2], ['klein', 320, 568, 1], ['quer', 844, 390, 1], ['tab', 820, 1180, 1], ['pc', 1440, 860, 1]]) {
    const p = await auf(w, h, d); await p.evaluate(() => { window.__grube.test.zeichne(); document.querySelectorAll('img[loading]').forEach((i) => { i.loading = 'eager'; }); }); await p.waitForTimeout(700); await p.screenshot({ path: `${out}/s-${k}.png` });
    await p.addStyleTag({ content: w < 900 ? '.buehne{position:relative!important}' : '.buehne{position:relative!important}' }); await p.screenshot({ path: `${out}/s-${k}-lang.png`, fullPage: true }); console.log(k, await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth, document.documentElement.scrollHeight])); await p.close();
  }
  if (n === 'park') { const p = await auf(800, 700); for (const m of ['platte', 'walze', 'mini', 'mittel', 'gross', 'kipper']) { const r = await p.evaluate((m) => window.__grube.test.portraet(m), m); writeFileSync(`${out}/park-${m}.png`, Buffer.from(r.u.split(',')[1], 'base64')); console.log(m, r.breite.toFixed(2), r.hoch); } await p.close(); }
  if (n === 'poster') for (const [k, w, h, d] of [['poster', 390, 780, 3], ['poster-breit', 1440, 900, 2]]) { const p = await auf(w, h, d); await p.evaluate(() => { document.querySelectorAll('#schild,#malen').forEach((e) => e.remove()); window.__grube.test.zeichne(); const u = document.getElementById('grube'); window.__p = u; }); const u = await p.evaluate(() => { window.__grube.test.zeichne(); return document.getElementById('grube').toDataURL('image/png'); }); writeFileSync(`${out}/${k}.png`, Buffer.from(u.split(',')[1], 'base64')); await p.close(); }
}
await b.close();
