// Standbilder des Instruments (Ladebild und Ersatz ohne WebGL) aus der echten Szene.
// Aufruf nach Änderungen an src/scripts/cockpit.js: DEMO_BASE=/ npx astro build && node tools/instrument-bild.mjs, danach neu bauen.
import { chromium } from 'playwright-core';
import { createServer } from 'node:http';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { extname, join } from 'node:path';
import sharp from 'sharp';
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2' };
const srv = createServer((q, r) => {
  let p = join('dist', decodeURIComponent(q.url.split('?')[0]));
  if (p.endsWith('/')) p += 'index.html';
  if (!existsSync(p)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPE[extname(p)] ?? 'application/octet-stream' }); r.end(readFileSync(p));
}).listen(0);
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--enable-unsafe-swiftshader'] });
for (const [name, w, h, bw, bh, ow] of [['instrument', 390, 844, 2.2, 2.14, 880], ['instrument-breit', 1440, 900, 3.68, 2.16, 1472]]) {
  const pg = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
  await pg.addInitScript(() => { window.__standbild = 0; });
  await pg.goto(`http://localhost:${srv.address().port}/`);
  await pg.waitForFunction(() => document.querySelector('#stage').cockpit, null, { timeout: 60000 });
  const { url, sw, sh } = await pg.evaluate(() => {
    const s = document.querySelector('#stage'), c = s.cockpit;
    c.at(8); c.show('Motor läuft', 'Alles bereit', 'green');
    return { url: c.canvas.toDataURL('image/png'), sw: s.clientWidth, sh: s.clientHeight };
  });
  const png = Buffer.from(url.split(',')[1], 'base64');
  const m = await sharp(png).metadata(), k = m.width / sw;
  // gleicher Ausschnitt wie die Kamera: Kasten bw x bh passt vollständig in die Bühne
  const f = Math.min(sw / bw, sh / bh) * k, cw = Math.min(m.width, Math.round(bw * f)), ch = Math.round(bh * f);
  await sharp(png).extract({ left: Math.round((m.width - cw) / 2), top: Math.round((m.height - ch) / 2), width: cw, height: ch })
    .resize(ow, Math.round((ow * bh) / bw), { fit: 'fill' }).webp({ quality: 80 }).toFile(`public/img/${name}.webp`);
  console.log(name, cw, ch);
  await pg.close();
}
await b.close(); srv.close();
