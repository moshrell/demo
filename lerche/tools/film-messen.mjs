// Wie flüssig folgt der Film dem Finger? node tools/film-messen.mjs [url] [CPU-Drossel] [WxH]
// je Geschwindigkeit: neue Bilder je Sekunde, mittlerer/größter Abstand zwischen gezeigtem und verlangtem Bild, Bild am Ende genau getroffen?
import { chromium } from 'playwright-core';
const url = process.argv[2] || 'http://localhost:8101/demo/lerche/', drossel = +(process.argv[3] || 1);
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const [vw, vh] = (process.argv[4] || '390x700').split('x').map(Number), tel = vw < 900;
const p = await b.newPage({ viewport: { width: vw, height: vh }, isMobile: tel, hasTouch: tel, deviceScaleFactor: tel ? 2 : 1 });
p.on('pageerror', (e) => console.log('Fehler:', e.message)); p.on('console', (m) => m.type() === 'error' && console.log('Konsole:', m.text()));
await p.goto(url); await p.waitForTimeout(2500); await p.evaluate(() => scrollTo(0, 60)); await p.waitForTimeout(6000);
if (drossel > 1) await (await p.context().newCDPSession(p)).send('Emulation.setCPUThrottlingRate', { rate: drossel });
for (const [name, von, bis, v] of [['Start', 0, 1000, 500], ['langsam', 1000, 2200, 250], ['Finger', 2200, 5200, 700], ['zurück', 5200, 2800, 700], ['Wisch', 2800, 9000, 3500], ['Wisch zurück', 9000, 1500, 3500]]) {
  const r = await p.evaluate(async ([von, bis, v]) => {
    const k = document.querySelector('#kino'), s = Math.sign(bis - von); scrollTo({ top: von, behavior: 'instant' }); await new Promise((r) => setTimeout(r, 1500));
    return await new Promise((fertig) => {
      const t0 = performance.now(), D = []; let n = 0, f = 0, alt = -1, prev = t0, lang = 0, raster = 0;
      const lauf = (t) => {
        const y = von + s * v * (t - t0) / 1000, ende = s * (bis - y) <= 0; scrollTo({ top: ende ? bis : y, behavior: 'instant' });
        const z = k.stand(); f++; if (z.shown !== alt) { n++; alt = z.shown; } D.push(Math.abs(z.want - z.shown)); raster += z.raster ? 1 : 0; lang = Math.max(lang, t - prev); prev = t;
        if (!ende) return requestAnimationFrame(lauf);
        const sek = (t - t0) / 1000; setTimeout(() => { const e = k.stand(); fertig({ bildschirm: Math.round(f / sek), neu: Math.round(n / sek), abstand: +(D.reduce((a, b) => a + b) / D.length).toFixed(1), max: Math.max(...D), raster, 'längste Pause ms': Math.round(lang), 'am Ende': e.shown === e.want && !e.raster ? 'genau' : JSON.stringify(e) }); }, 1200);
      }; requestAnimationFrame(lauf);
    });
  }, [von, bis, v]);
  console.log(name.padEnd(13), JSON.stringify(r));
}
await b.close();
