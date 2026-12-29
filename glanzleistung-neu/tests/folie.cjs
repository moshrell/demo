// Folie: alle Farben × Finish, mehrfach öffnen/schließen, schnelles Umschalten, kurz ausgefallenes Netz. Das Bild muss immer der Wahl folgen.
const L = require('./lib.cjs'); const { ok, sleep } = L; const fs = require('fs'); const path = require('path');
const C = ['nordlicht', 'chromrose', 'perlmutt', 'pistazie', 'kirsch', 'tiefsee', 'giftgruen', 'graphit'], F = ['matt', 'satin', 'glanz'];
(async () => {
  const b = await L.launch();
  for (const [n, w, h] of [['m', 390, 844], ['d', 1440, 810]]) {
    const p = await L.open(b, { w, h }); const da = (x) => fs.existsSync(path.join(__dirname, `../public/media/${n}/box-${x}.webp`));
    const shown = () => p.evaluate(() => window.__gl.boxes.shown.split('/').slice(-1)[0] && window.__gl.boxes.shown); const setz = (nm, v) => p.evaluate(([nm, v]) => document.querySelector(`dialog[open] input[name="${nm}"][value="${v}"]`).click(), [nm, v]);
    const auf = async () => { await p.click('[data-station="folie"]'); await sleep(500); if (await p.isVisible('[data-kl="limo"]')) await p.click('[data-kl="limo"]'); await sleep(1600); };
    const zu = async () => { await p.click('dialog[open] [data-close]'); await sleep(1300); };
    let fehl = [], n1 = 0, letzte = null;
    for (let r = 0; r < 4; r++) {
      await auf();
      for (const c of r % 2 ? [...C].reverse() : C) { const f = F[(C.indexOf(c) + r) % 3]; await setz('st-color', c); await setz('st-finish', f); await sleep(1100); if (!da(`${c}-${f}`)) continue; n1++; const s = await shown(); const x = await L.px(p, await L.carRegion(p)); if (!s.includes(`box-${c}-${f}`)) fehl.push(`${r}:${c}-${f} zeigt ${s}`); if (letzte && L.dist(letzte, x) < 1.5) fehl.push(`${r}:${c}-${f} Bild gleich`); letzte = x; }
      await zu();
    }
    ok(!fehl.length, `${n}: ${n1} Wechsel über 4 Öffnungen ${fehl.join(' | ')}`);
    await auf(); const gut = C.filter((c) => da(`${c}-glanz`)); await setz('st-finish', 'glanz'); for (let i = 0; i < 14; i++) { await setz('st-color', gut[i % gut.length]); await sleep(60); }
    await sleep(2500); ok((await shown()).includes(`box-${gut[13 % gut.length]}-glanz`), `${n}: schnelles Umschalten endet richtig`);
    await p.context().setOffline(true); await p.evaluate(() => caches?.keys?.()); await setz('st-color', gut[0]); await sleep(900); await p.context().setOffline(false); await setz('st-color', gut[1]); await sleep(1300); await setz('st-color', gut[0]); await sleep(1500);
    ok((await shown()).includes(`box-${gut[0]}-glanz`), `${n}: nach Netzausfall geht der Wechsel weiter`);
    await p.click('[data-st-add]'); await sleep(3500); ok((await shown()).includes(`box-${gut[0]}-glanz`), `${n}: Folie bleibt nach Hinzufügen am Auto`); await L.shot(p, `${n}-folie-am-auto`);
    await p.reload(); await sleep(3500); ok((await shown()).includes(`box-${gut[0]}-glanz`), `${n}: Folie bleibt nach Neuladen: ${await shown()}`);
    await p.context().close();
  }
  await b.close(); L.done();
})();
