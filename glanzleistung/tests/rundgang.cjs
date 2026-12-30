// Rundgang: jede Leistung und Station in Handy und Desktop, Bilder nach SHOTS. Prüft Fehler, Zustände des Autos, Vorher/Nachher.
const L = require('./lib.cjs'); const { ok, sleep } = L;
(async () => {
  const b = await L.launch();
  for (const [n, w, h] of [['m', 390, 844], ['d', 1440, 810]].filter((x) => !process.env.NUR || process.env.NUR === x[0])) {
    const p = await L.open(b, { w, h }); const s = (x) => L.shot(p, `${n}-${x}`); const key = () => p.evaluate(() => window.__gl.boxes.key);
    await sleep(1600); await s('00-box'); ok(/box-muede/.test(await key()), `${n}: Auto kommt müde an`);
    const station = async (id) => { await p.click(`[data-station="${id}"]`); if (id === 'lack') { await sleep(500); if (await p.isVisible('[data-kl="limo"]')) { await s('01-klasse'); await p.click('[data-kl="limo"]'); } } await sleep(1900); };
    for (const id of ['lack', 'felgen', 'innenraum', 'dachhimmel', 'ozon']) {
      await station(id); await s(`${id}-a`); await sleep(700); await s(`${id}-b`); await sleep(1500); await s(`${id}-c`);
      if (id !== 'ozon') ok(await p.isVisible('[data-vn]'), `${n}: ${id} hat Vorher/Nachher`);
      await p.click('[data-st-add]'); await sleep(1500); if (id === 'lack') await s('lack-wipe'); await sleep(1900);
    }
    ok(/box-fertig.*ov-rad.*ov-innen/.test(await key()), `${n}: Lack, Räder, Innenraum bleiben am Auto: ${await key()}`); await s('10-box-fertig');
    await station('folie'); await sleep(900); await s('folie'); await p.click('[data-close]:visible').catch(() => {}); await sleep(1600);
    for (const id of ['zeiten', 'anfahrt', 'stimmen', 'auftrag']) { await p.click(id === 'auftrag' ? '[data-open="auftrag"]:visible' : `.dock [data-open="${id}"]`); await sleep(2300); await s(id); await p.click(`#sheet-${id} [data-close]`); await sleep(1500); }
    await p.click('.dock [data-open="fragen"]'); await sleep(500); await s('fragen'); await p.click('#sheet-fragen [data-close]'); await sleep(500);
    ok(!p.errs.length, `${n}: keine Fehler ${p.errs.slice(0, 5).join(' | ')}`); await p.context().close();
  }
  await b.close(); L.done();
})();
