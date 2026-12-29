// Filmstreifen der Kamerafahrten: hält jedes 4. gezeichnete Bild fest (SHOTS/fahrt-*.png). NUR=lack,felgen… BUEHNE=m|d
const L = require('./lib.cjs'); const fs = require('fs');
(async () => {
  const b = await L.launch(); const n = process.env.BUEHNE || 'm'; const p = await L.open(b, n === 'm' ? { w: 390, h: 844 } : { w: 1440, h: 810 });
  await p.evaluate(() => { const g = window.__gl; window.__s = JSON.parse(sessionStorage.getItem('gl:state:v5') || 'null'); g.state().vehicles[0].cls = 'limo'; });
  for (const id of (process.env.NUR || 'lack,felgen,innenraum,dachhimmel,zeiten,stimmen').split(',')) {
    await L.sleep(1500);
    const url = await p.evaluate(async ({ id, svc }) => {
      const cv = document.querySelector('[data-bgcv]'); const T = []; let i = 0, on = true; const w = cv.width > cv.height ? 220 : 130, h = Math.round(w * cv.height / cv.width);
      const rec = () => { if (!on) return; if (document.body.classList.contains('is-flying') && i++ % 4 === 0) { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').drawImage(cv, 0, 0, w, h); T.push(c); } requestAnimationFrame(rec); };
      rec(); document.querySelector(svc ? `[data-station="${id}"]` : `.dock [data-open="${id}"]`).click(); await new Promise((r) => setTimeout(r, 3800));
      on = false; const o = document.createElement('canvas'); const k = 14; o.width = w * k; o.height = h * Math.ceil(T.length / k); const x = o.getContext('2d'); T.forEach((c, j) => x.drawImage(c, (j % k) * w, Math.floor(j / k) * h)); return o.toDataURL('image/png');
    }, { id, svc: !['zeiten', 'anfahrt', 'stimmen'].includes(id) });
    fs.writeFileSync(`${process.env.SHOTS}/fahrt-${n}-${id}.png`, Buffer.from(url.split(',')[1], 'base64'));
    await p.click(`dialog[open] [data-close]`); await L.sleep(1800);
  }
  console.log(p.errs.filter((e) => !/404/.test(e)).join('\n') || 'keine Fehler'); await b.close();
})();
