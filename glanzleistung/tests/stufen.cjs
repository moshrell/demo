// Jede Stufe und jeder Reifenglanz sieht anders aus, wechselt von selbst sichtbar, und die Anfahrt ist ein einziger Zoom ohne Versatz
const L = require('./lib.cjs'); const { ok, sleep } = L;
(async () => {
  const b = await L.launch();
  for (const [n, w, h] of [['m', 360, 651], ['d', 1440, 810]]) {
    const p = await L.open(b, { w, h, dpr: 2 }); const s = (x) => L.shot(p, `s-${n}-${x}`);
    const pix = () => p.evaluate(() => { const c = document.querySelector('[data-bgcv]'); const o = document.createElement('canvas'); o.width = 60; o.height = 60; const x = o.getContext('2d'); x.drawImage(c, 0, 0, 60, 60); return [...x.getImageData(0, 0, 60, 60).data]; });
    const diff = (a, c) => a.reduce((m, v, i) => m + Math.abs(v - c[i]), 0) / a.length;
    for (const [id, nm, werte] of [['lack', 'st-level', ['I', 'III', 'II']], ['felgen', 'st-opt', ['matt', 'glänzend', 'seidig']], ['innenraum', 'st-level', ['I', 'III', 'II']]]) {
      // Fahrt: Kamera monoton, keine Sprünge
      const spur = p.evaluate(() => new Promise((res) => { const T = []; const t0 = performance.now(); const f = () => { const { stage } = window.__gl; T.push(Math.log(stage.cam.s)); if (performance.now() - t0 < 3000) requestAnimationFrame(f); else res(T); }; f(); }));
      await p.click(`[data-station="${id}"]`); await sleep(500); if (await p.evaluate(() => document.getElementById('sheet-klasse').open)) await p.click('#sheet-klasse [data-kl="limo"]'); const T = await spur;
      ok(T.every((v, i) => !i || v >= T[i - 1] - 1e-3), `${n} ${id}: Zoom läuft nur in eine Richtung`);
      await sleep(2200); await s(`${id}-0`); let alt = await pix();
      for (const v of werte) { await p.evaluate(([a, c]) => document.querySelector(`dialog[open] input[name="${a}"][value="${c}"]`).click(), [nm, v]); await sleep(2000); const neu = await pix(); await s(`${id}-${v}`); ok(diff(alt, neu) > 0.12, `${n} ${id} ${v}: Bild ändert sich (${diff(alt, neu).toFixed(2)})`); alt = neu; }
      await p.click('[data-vn-set="0"]'); await sleep(500); ok(diff(alt, await pix()) > 0.4, `${n} ${id}: Vorher zeigt müde`); await s(`${id}-vorher`); await p.click('[data-vn-set="1"]'); await sleep(1700); ok(diff(alt, await pix()) < 0.3, `${n} ${id}: Nachher wieder wie gewählt`);
      await p.click('dialog[open] [data-close]'); await sleep(1800);
    }
    ok(!p.errs.length, `${n}: keine Fehler ${p.errs.slice(0, 3)}`); await p.context().close();
  }
  await b.close(); L.done();
})();
