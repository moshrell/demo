// Rückfahrt mit fertigem Auto, Schlüssel für Schlüssel, Bon nach dem Absenden, Folienblende auf niedrigen Handys
const L = require('./lib.cjs'); const { ok, sleep } = L; const fs = require('fs');
const strip = async (p, name, act, ms) => { // Filmstreifen: jedes 4. Bild
  const url = await p.evaluate(async ({ act, ms }) => { const cv = document.querySelector('[data-bgcv]'); const T = []; let i = 0, on = true; const w = cv.width > cv.height ? 220 : 130, h = Math.round(w * cv.height / cv.width);
    const rec = () => { if (!on) return; if (i++ % 4 === 0) { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').drawImage(cv, 0, 0, w, h); T.push(c); } requestAnimationFrame(rec); }; rec();
    document.querySelector(act).click(); await new Promise((r) => setTimeout(r, ms)); on = false; const o = document.createElement('canvas'); const k = 14; o.width = w * k; o.height = h * Math.ceil(T.length / k); const x = o.getContext('2d'); T.forEach((c, j) => x.drawImage(c, (j % k) * w, Math.floor(j / k) * h)); return o.toDataURL(); }, { act, ms });
  if (process.env.SHOTS) fs.writeFileSync(`${process.env.SHOTS}/z-${name}.png`, Buffer.from(url.split(',')[1], 'base64')); };
(async () => {
  const b = await L.launch();
  for (const [n, w, h] of [['m', 360, 651], ['d', 1440, 810]]) {
    const p = await L.open(b, { w, h, dpr: 2 }); const shot = (x) => L.shot(p, `z-${n}-${x}`); await shot('box');
    await p.click('[data-station="lack"]'); await sleep(500); if (await p.isVisible('#sheet-klasse')) await p.click('#sheet-klasse [data-kl="limo"]'); await sleep(4200);
    let frueh = null; const probe = p.evaluate(() => new Promise((res) => { const g = window.__gl; const t0 = performance.now(); const f = () => { if (g.stage.shot && g.stage.shot.op < 0.9 && g.view.kind === 'box') return res(g.boxes.shown); if (performance.now() - t0 > 4000) return res('nie'); requestAnimationFrame(f); }; f(); }));
    await strip(p, `${n}-zurueck`, '[data-st-add]', 2200); frueh = await probe; ok(/box-fertig/.test(frueh), `${n}: Auto glänzt schon beim Abheben (${frueh.split('/').pop()})`);
    await p.click('[data-station="felgen"]'); await sleep(3200); await p.click('dialog[open] [data-close]'); await sleep(2200); ok(!/ov-rad/.test(await p.evaluate(() => window.__gl.boxes.shown)), `${n}: nur angesehen bleibt müde`);
    await p.click('[data-station="folie"]'); await sleep(2600); await shot('folie');
    ok(await p.evaluate(() => { const s = document.querySelector('dialog[open] .seg').getBoundingClientRect(), k = document.querySelector('dialog[open] .st__bar').getBoundingClientRect(); return s.bottom <= k.top + 1; }), `${n}: Finish ganz sichtbar`); await p.click('dialog[open] [data-close]'); await sleep(1500);
    await strip(p, `${n}-stimmen`, '.dock [data-open="stimmen"]', 2600); await sleep(600); await shot('key0'); const pos = [];
    for (let i = 1; i <= 6; i++) { if (i === 1) await strip(p, `${n}-weiter`, '[data-page="1"]', 900); else { await p.click('[data-page="1"]'); await sleep(900); } if (i < 6) await shot(`key${i}`); pos.push(await p.evaluate(() => { const c = window.__gl.stage.shot.cam; return Math.round(c.tx) + '/' + Math.round(c.ty); })); }
    ok(new Set(pos).size === 6, `${n}: sechs verschiedene Schlüssel ${pos.join(' ')}`); await p.click('[data-page="-1"]'); await sleep(900); await p.click('dialog[open] [data-close]'); await sleep(2200); ok(await p.evaluate(() => !window.__gl.stage.shot), `${n}: vom letzten Schlüssel zurück`);
    await p.click('[data-open="auftrag"]:visible'); await sleep(2600); const d = new Date(); d.setDate(d.getDate() + 3); if (!d.getDay()) d.setDate(d.getDate() + 1);
    await p.fill('#o-name', 'Anna Beispiel'); await p.fill('#o-tel', '0511 1234567'); await p.fill('#o-date', d.toISOString().slice(0, 10)); await p.check('input[name="privacy"]'); await p.click('button[type="submit"]'); await sleep(1800); ok(await p.isVisible('[data-done]'), `${n}: Bon nach dem Absenden`);
    await p.click('dialog[open] [data-close]'); await sleep(1800); await p.click('[data-open="auftrag"]:visible'); await sleep(2300); ok(await p.isVisible('[data-done]'), `${n}: ohne neue Leistung bleibt der Bon`); await p.click('dialog[open] [data-close]'); await sleep(1800);
    await p.click('[data-station="felgen"]'); await sleep(600); if (await p.evaluate(() => document.getElementById('sheet-klasse').open)) await p.click('#sheet-klasse [data-kl="limo"]'); await sleep(3300); await p.click('[data-st-add]'); await sleep(2500); await p.click('[data-open="auftrag"]:visible'); await sleep(2300);
    ok(!(await p.isVisible('[data-done]')) && await p.isVisible('[data-order]') && /Felgen/.test(await p.textContent('[data-ticket]')), `${n}: neue Leistung → neuer Auftrag`); await shot('neu');
    ok(!p.errs.length, `${n}: keine Fehler ${p.errs.slice(0, 3)}`); await p.context().close();
  }
  await b.close(); L.done();
})();
