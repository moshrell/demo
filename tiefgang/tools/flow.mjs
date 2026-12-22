// Weg eines Besuchers am Telefon, mit echten Ereignissen: node tools/flow.mjs [url]
import { chromium } from 'playwright-core';
const url = process.argv[2] ?? 'http://localhost:4400/demo/tiefgang/?halt', out = process.argv[3] ?? '/tmp/s';
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const c = await b.newContext({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }), p = await c.newPage(); let f = 0;
p.on('pageerror', (e) => { f++; console.log('FEHLER', e.message); }); p.on('console', (m) => m.type() === 'error' && !/404/.test(m.text()) && (f++, console.log('KONSOLE', m.text())));
const ok = (x, t, d = '') => { if (!x) f++; console.log(x ? '  ok ' : 'NEIN ', t, d); }, t = (s) => p.locator(s).first().innerText(), bereit = () => p.waitForFunction(() => window.__grube, null, { timeout: 120000 });
const sims = (s) => p.evaluate((s) => { const g = window.__grube.test; g.lauf(s); g.zeichne(); return g.info(); }, s), foto = (n) => p.screenshot({ path: `${out}/f-${n}.png` });
await p.goto(url); await bereit();
ok(/ab 2\.000 €/.test(await t('#ab')), 'Preis im ersten Blick', await t('#ab')); ok(await p.locator('.arbeiten label').nth(0).evaluate((e) => e.getBoundingClientRect().bottom < innerHeight), 'Auswahl im ersten Blick');
const y0 = async () => p.evaluate(() => scrollY);
for (const [n, titel] of [['einfahrt', 'Boden abtragen'], ['keller', 'Woher kommt das Wasser?'], ['baugrube', 'Mutterboden sichern'], ['hausanschluss', 'Leitungen orten']]) { const y = await y0(); await p.locator(`input[value="${n}"]`).evaluate((e) => e.click()); ok((await t('#schritt')) === titel, `Arbeit ${n}`, `${await t('#ab')} · ${await t('#dauer')}`); ok((await y0()) === y, '  Seite bleibt stehen'); ok(await p.locator(`[data-fuer="${n}"]`).isVisible() && (await p.locator('[data-fuer]:visible').count()) === 1, '  nur passende Fragen'); }
// Bühne klebt oben, wenn man die Fragen beantwortet
await p.locator('#h-laenge').scrollIntoViewIfNeeded(); await p.evaluate(() => scrollBy(0, 260)); await p.waitForTimeout(150);
const bb = await p.locator('#buehne').boundingBox(); ok(Math.abs(bb.y) < 1 && bb.height < 420, 'Bühne bleibt oben', JSON.stringify(bb)); const ab0 = await t('#ab');
await p.locator('input[name=leitungen][value=abwasser]').evaluate((e) => e.click()); await p.waitForTimeout(500); ok((await t('#ab')) !== ab0, 'Abwasser ändert Preis', await t('#ab')); ok(/1,5 m/.test(await t('#was')), 'Modell zeigt neue Tiefe', await t('#was'));
await p.locator('#h-laenge').evaluate((e) => { e.value = 40; e.dispatchEvent(new Event('input', { bubbles: true })); }); ok((await t('[data-aus="h-laenge"]')) === '40 m', 'Regler', await t('#ab')); await p.locator('input[name=h-unklar]').evaluate((e) => e.click()); ok(/15 m/.test(await t('#annahme')), 'Weiß ich nicht', await t('#annahme'));
for (const v of ['wasser', 'strom', 'glasfaser', 'abwasser']) await p.locator(`input[name=leitungen][value=${v}]`).evaluate((e) => e.click()); ok((await p.locator('input[name=leitungen]:checked').count()) >= 1, 'eine Leitung bleibt immer gewählt'); await p.waitForTimeout(450);
// zeichnen
await p.locator('#malen-an').scrollIntoViewIfNeeded(); await p.locator('#malen-an').tap(); await sims(2.5); await foto('malen'); const by = (await p.locator('#grube').boundingBox()).y; ok(by >= -1 && by < 5, 'Modell sichtbar beim Zeichnen', by);
const q = await p.evaluate(() => [[-3.6, 2.6], [-3.9, 1.4], [-2.2, 0.6], [-1.2, -0.6]].map((a) => window.__grube.test.pixel(...a))); await p.mouse.move(q[0][0], q[0][1] + by); await p.mouse.down(); for (const s of q.slice(1)) await p.mouse.move(s[0], s[1] + by, { steps: 8 }); await p.evaluate(() => window.__grube.test.zeichne()); await foto('malen2'); await p.mouse.up();
ok(await p.locator('#malen').isHidden() && await p.locator('#malen-weg').isVisible(), 'Weg übernommen', await t('#schritt')); await sims(14); await foto('weg-graben');
// neu laden: nichts verloren
await p.fill('#anfrage-form-name', 'Maximilian-Alexander von Schönfeld-Großkopf'); await p.fill('#anfrage-form-ort', '30890 Barsinghausen'); const vor = await p.evaluate(() => document.getElementById('plan-zeilen').innerText); await p.reload(); await bereit(); ok((await p.evaluate(() => document.getElementById('plan-zeilen').innerText)) === vor, 'Planung nach Neuladen da'); ok((await p.inputValue('#anfrage-form-name')).startsWith('Maximilian'), 'Name nach Neuladen da'); ok(await p.locator('#malen-weg').isVisible(), 'gezeichneter Weg nach Neuladen da');
// Formular
await p.locator('.of__btn').tap(); ok(await p.locator('#anfrage-form-err-tel').isVisible() && await p.locator('#anfrage-form-err-privacy').isVisible(), 'Fehler sichtbar'); await p.fill('#anfrage-form-tel', '+49 (0) 30 23125 999'); await p.fill('#anfrage-form-mail', 'maximilian.von.schoenfeld@example.com'); await p.locator('input[name=privacy]').check({ force: true }); await p.locator('.of__btn').tap(); ok(await p.locator('[data-done]').isVisible(), 'Bestätigung'); await foto('danke'); console.log((await t('[data-done-list]')).replace(/\n/g, ' | '));
// Tor
await p.locator('#tor').scrollIntoViewIfNeeded(); for (const v of [0.5, 1.2, 1.4, 2, 3]) { await p.locator('#tor').evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event('input')); }, v); console.log('  Tor', v, await t('#tor-text')); } await p.waitForTimeout(500); await p.locator('#torbild').screenshot({ path: `${out}/f-tor.png` });
ok((await p.evaluate(() => document.documentElement.scrollWidth)) === 390, 'keine Querscrollung'); console.log(f ? `${f} FEHLER` : 'alles in Ordnung'); await b.close(); process.exit(f ? 1 : 0);
