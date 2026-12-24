// Clip für die Portfolio-Karte: npm run build (DEMO_BASE=/), dann node tools/preview.mjs <ziel.mp4> [WxH=1280x800] [CRF=26] [nur=Bild,Bild → JPEGs statt Clip]
// Echte Seite, Bild für Bild: erst das Vorspann-Video, dann Scrollen. Vor jedem Foto wird gewartet, bis der Film genau das verlangte Bild zeigt.
import {chromium} from 'playwright-core'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import {spawn} from 'node:child_process';
const [ziel, size = '1280x800', crf = '26', nur] = process.argv.slice(2), [W, H] = size.split('x').map(Number), FPS = 24, root = path.resolve('dist');
const types = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.mp4': 'video/mp4'};
const srv = http.createServer((q, r) => {
  let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  const n = fs.statSync(f).size, m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''), a = m ? +m[1] : 0, e = m && m[2] ? +m[2] : n - 1;
  r.writeHead(m ? 206 : 200, {'content-type': types[path.extname(f)] || 'application/octet-stream', 'accept-ranges': 'bytes', 'content-length': e - a + 1, ...(m && {'content-range': `bytes ${a}-${e}/${n}`})}); fs.createReadStream(f, {start: a, end: e}).pipe(r);
}).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/`, b = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox']});
const auf = 96, wahl = nur?.split(',').map(Number);
const ff = nur ? null : spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', crf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', ziel], {stdio: ['pipe', 'inherit', 'inherit']});
let nr = 0; const foto = async (p) => { const j = await p.screenshot({type: 'jpeg', quality: 95}); if (nur) fs.writeFileSync(`${ziel}_${String(nr).padStart(4, '0')}.jpg`, j); else if (!ff.stdin.write(j)) await new Promise((o) => ff.stdin.once('drain', o)); };
const will = (n) => !wahl || wahl.includes(n);
// 1. Vorspann
{ const p = await b.newPage({viewport: {width: W, height: H}});
  await p.addInitScript(() => { HTMLMediaElement.prototype.play = function () { return Promise.resolve(); }; addEventListener('DOMContentLoaded', () => { const v = document.querySelector('#kinoAuf'); v.autoplay = false; v.pause(); Object.defineProperty(v, 'remove', {value() {}}); v.classList.add = () => {}; v.style.cssText = 'opacity:1!important;visibility:visible!important'; }); });
  await p.goto(url); await p.waitForFunction(() => document.querySelector('#kinoAuf').readyState >= 2); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1500);
  for (let f = 0; f < auf; f++, nr++) if (will(nr)) { await p.evaluate((t) => new Promise((o) => { const v = document.querySelector('#kinoAuf'); if (Math.abs(v.currentTime - t) < .001) return o(); v.addEventListener('seeked', () => requestAnimationFrame(() => requestAnimationFrame(o)), {once: true}); v.currentTime = t; }), (f + .5) / 24); await foto(p); }
  await p.close(); }
// 2. Scrollen: [Sekunde, Ort]; Zahl = Zeit im Film, sonst Abschnitt
const p = await b.newPage({viewport: {width: W, height: H}, reducedMotion: 'reduce'}); await p.goto(url); await p.waitForFunction(() => document.querySelector('#kino')?.stand?.().shown === 0, null, {timeout: 60000});
await p.evaluate(() => { document.querySelectorAll('img').forEach((i) => { i.loading = 'eager'; }); return Promise.all([...document.images].map((i) => i.decode().catch(() => {}))); });
const g = await p.evaluate(() => { const y = (s) => document.querySelector(s).getBoundingClientRect().top + scrollY, a = document.querySelector('#ascent'); return {top: y('#ascent'), span: a.offsetHeight - innerHeight, hours: y('#hours'), res: y('#reserve'), win: y('.dawn')}; });
const Z = (T) => g.top + g.span * T / 8.3;
const K = [[0, Z(0)], [.5, Z(0)], [2.6, Z(1.1)], [3.6, Z(1.1)], [6.4, Z(3.4)], [7.5, Z(3.4)], [9.3, Z(4.5)], [10.4, Z(4.62)], [12, Z(5.6)], [12.8, Z(5.6)], [15.6, Z(8.3)], [16.6, Z(8.3)], [18.2, g.win - 150], [21, g.win - 150]];
const klick = [[18.6, '.dawn', 1], [19.3, '.seat', 3], [19.9, '.seat', 4]], ease = (x) => x * x * x * (x * (x * 6 - 15) + 10);
const yAt = (t) => { for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const [a, u] = K[i - 1], [c, v] = K[i]; return u + (v - u) * ease((t - a) / (c - a)); } return K.at(-1)[1]; };
const N = Math.round(K.at(-1)[0] * FPS), t0 = Date.now();
for (let f = 0; f < N; f++, nr++) {
  const t = f / FPS; for (const k of klick) if (t >= k[0] && !k[3]) { k[3] = 1; await p.evaluate(([, s, n]) => document.querySelectorAll(s)[n].querySelector('input')?.click(), k); await p.waitForTimeout(60); }
  if (!will(nr)) continue;
  await p.evaluate((y) => scrollTo({top: y, behavior: 'instant'}), yAt(t));
  await p.evaluate(() => new Promise((o) => requestAnimationFrame(() => requestAnimationFrame(o))));
  if (t < K[11][0] + .9) await p.waitForFunction(() => { const s = document.querySelector('#kino').stand(); return s.shown === s.want; }, null, {timeout: 20000, polling: 'raf'}).catch(() => console.log('Bild fehlt', nr));
  await foto(p); if (f % 60 === 0) console.log(f, '/', N, Math.round((Date.now() - t0) / 1000) + ' s');
}
if (ff) { ff.stdin.end(); await new Promise((o) => ff.on('close', o)); } await b.close(); srv.close(); console.log('fertig', ziel);
