// Viele Bildschirme, Drehen mitten in der Station, Zurück und Doppeltipp in der Fahrt, Entfernen, Neuladen, reduzierte Bewegung
const L = require('./lib.cjs'); const { ok, sleep } = L;
(async () => {
  const b = await L.launch();
  const deckt = (p) => p.evaluate(() => { const cv = document.querySelector('[data-bgcv]'); const c = document.createElement('canvas'); c.width = c.height = 24; const x = c.getContext('2d'); x.drawImage(cv, 0, 0, 24, 24); const d = x.getImageData(0, 0, 24, 24).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / 576 / 3; });
  const kl = async (p) => { await sleep(500); if (await p.isVisible('[data-kl="limo"]:visible') && await p.evaluate(() => document.getElementById('sheet-klasse')?.open)) await p.click('#sheet-klasse [data-kl="limo"]'); };
  for (const [w, h] of [[320, 568], [360, 640], [412, 915], [844, 390], [820, 1180], [1180, 820], [1920, 1080]]) {
    const n = `${w}x${h}`; const p = await L.open(b, { w, h, mobile: w < 900 || h < 500 }); await L.shot(p, `g-${n}-box`);
    for (const id of ['lack', 'folie']) { await p.click(`[data-station="${id}"]`); await kl(p); await sleep(3600); await L.shot(p, `g-${n}-${id}`); ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${n} ${id}: keine waagerechte Rolle`); ok((await deckt(p)) > 12, `${n} ${id}: Bild da`); await p.click('dialog[open] [data-close]'); await sleep(1500); }
    if (p.errs.filter((e) => !/404|Bild fehlt/.test(e)).length) ok(false, `${n}: ${p.errs.slice(0, 3)}`); await p.context().close();
  }
  const p = await L.open(b, { w: 390, h: 844 });
  await p.click('[data-station="lack"]'); await kl(p); await sleep(3500); await p.setViewportSize({ width: 844, height: 390 }); await sleep(2500); await L.shot(p, 'g-gedreht'); ok((await deckt(p)) > 12, 'gedreht in der Station: Bild da'); await p.setViewportSize({ width: 390, height: 844 }); await sleep(2500); await L.shot(p, 'g-zurueckgedreht'); ok(await p.evaluate(() => window.__gl.view.id === 'lack'), 'nach dem Drehen weiter beim Lack'); await p.click('dialog[open] [data-close]'); await sleep(1500);
  const ruhe = async (m) => { await sleep(2600); ok(await p.evaluate(() => { const { stage, view } = window.__gl; return view.kind === 'box' && !stage.shot && !stage.nah && Math.abs(stage.cam.s - stage.base.s) < 1e-3; }), m); };
  await p.click('[data-station="felgen"]'); await sleep(500); await p.goBack(); await ruhe('Zurück mitten in der Fahrt landet sauber in der Box');
  for (let i = 0; i < 5; i++) { await p.click('[data-station="innenraum"]'); await sleep(250 + i * 180); await p.click('dialog[open] [data-close]'); await sleep(200); } await ruhe('fünfmal hektisch auf und zu: Box steht');
  await p.click('[data-station="folie"]'); await sleep(2500); await p.evaluate(() => { document.querySelector('dialog[open] [data-close]').click(); document.querySelector('[data-station="folie"]').click(); }); await sleep(3000); ok(await p.isVisible('#sheet-station'), 'sofort wieder geöffnet: Panel bleibt offen'); await p.goBack(); await ruhe('Zurück-Taste schließt danach nur das Panel');
  await p.click('[data-station="felgen"]'); await sleep(3500); await p.click('[data-st-add]'); await sleep(3500); const k = () => p.evaluate(() => window.__gl.boxes.shown); ok(/ov-rad/.test(await k()), 'Räder am Auto sauber');
  await p.click('[data-station="felgen"]'); await sleep(3500); const weg = await p.$('dialog[open] [data-st-remove]:visible, dialog[open] button:has-text("Entfernen"):visible'); ok(!!weg, 'Entfernen angeboten'); if (weg) { await weg.click(); await sleep(3500); ok(!/ov-rad/.test(await k()), 'nach Entfernen wieder müde'); }
  ok(!p.errs.filter((e) => !/404|Bild fehlt/.test(e)).length, `keine Fehler ${p.errs.slice(0, 3)}`); await p.context().close();
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce', isMobile: true, hasTouch: true }); const q = await c.newPage(); await q.goto(L.BASE + '?gltest=1'); await sleep(2500); await L.shot(q, 'g-ruhig'); ok(await q.isVisible('[data-station="lack"]'), 'reduzierte Bewegung: direkt in der Box');
  await b.close(); L.done();
})();
