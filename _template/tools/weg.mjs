// Путь посетителя: прокрутка и нажатия. Ловит то, чего не видно на странице в покое.
//   node tools/weg.mjs [/страница/ ...]      (после сборки с DEMO_BASE=/, запуск из папки проекта)
// 1. НАКЛАДКА: на каждом шаге прокрутки ни одна строка текста не закрыта картинкой, canvas или блоком из той же закреплённой сцены.
// 2. ДВОЙНАЯ ЛИНИЯ: две горизонтальные линии в 2–16 px друг от друга, между ними пусто.
// 3. ПРЫЖОК: нажали кнопку или вариант ответа, а страница уехала (нажатый элемент сместился больше чем на 60 px).
// 4. ВОПРОСЫ (не ошибки): список того, что машина не решит. На каждый ответить самому, см. site-polish, раздел «Глазами посетителя».
// Выход 1 = есть находки 1–3. Осознанное исключение: regress.config.json → "wegIgnore": [{ "re": "...", "why": "..." }]; "exclude" и "dist" общие с polish.
import { createRequire } from 'node:module';
import http from 'node:http';
import { existsSync, readFileSync, readdirSync, createReadStream } from 'node:fs';
import { join, extname } from 'node:path';
const { chromium } = createRequire(join(process.cwd(), 'package.json'))('playwright-core');
let cfg = {}; try { cfg = JSON.parse(readFileSync('regress.config.json', 'utf8')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
const DIST = cfg.dist || 'dist';
const ignore = (cfg.wegIgnore || []).map((x) => new RegExp(x.re));
const exclude = [].concat(cfg.exclude || []).map((x) => new RegExp(typeof x === 'string' ? x : x.re));
const seiten = (d, u = '/') => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? seiten(join(d, e.name), `${u}${e.name}/`) : e.name === 'index.html' ? [u] : []));
const alle = process.argv.slice(2).length ? process.argv.slice(2) : seiten(DIST).filter((s) => !exclude.some((r) => r.test(s)));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json', '.mp4': 'video/mp4' };
const srv = http.createServer((q, s) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html'; const f = join(DIST, p); if (!existsSync(f)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': MIME[extname(f)] || 'application/octet-stream' }); createReadStream(f).pipe(s); });
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const U = `http://127.0.0.1:${srv.address().port}`;
const chrome = [process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'].find((x) => x && existsSync(x));
const b = await chromium.launch({ ...(chrome ? { executablePath: chrome } : {}), args: ['--no-sandbox', '--use-gl=swiftshader'] });
const funde = new Map(), fragen = new Set();
const melde = (s, wo) => { if (ignore.some((r) => r.test(s))) return; if (!funde.has(s)) funde.set(s, wo); };

const imBrowser = () => {
  const name = (e) => `${e.tagName.toLowerCase()}${e.classList[0] ? '.' + e.classList[0] : ''}`;
  const sichtbar = (e) => { for (let x = e; x && x !== document.documentElement; x = x.parentElement) { const c = getComputedStyle(x); if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < 0.5) return false; } return true; };
  const fest = (e) => { for (let x = e; x && x !== document.body; x = x.parentElement) { const p = getComputedStyle(x).position; if (p === 'sticky' || p === 'fixed') return x; } return null; };
  const deckt = (e) => { if (!sichtbar(e)) return false; const c = getComputedStyle(e); /* auch unsichtbare Eltern: ausgeblendete Karte deckt nichts zu */ if (/^(IMG|CANVAS|VIDEO|IFRAME)$/.test(e.tagName)) return true; const m = c.backgroundColor.match(/[\d.]+/g) || []; return (m.length === 4 ? +m[3] : m.length === 3 ? 1 : 0) > 0.6; };
  window.__weg = {
    naht() {
      const out = [];
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        if (n.data.trim().length < 3) continue;
        const el = n.parentElement; if (!el || /^(SCRIPT|STYLE|NOSCRIPT|OPTION|TEXTAREA)$/.test(el.tagName)) continue;
        const zuD = el.closest('details:not([open])'); if (zuD && !el.closest('summary')) continue;
        const r = document.createRange(); r.selectNodeContents(n);
        // abgeschnittene Zeilen (line-clamp, overflow) sind nicht sichtbar
        let o = -1e6, u = 1e6; for (let x = el; x && x !== document.body; x = x.parentElement) if (/hidden|clip/.test(getComputedStyle(x).overflowY)) { const k = x.getBoundingClientRect(); o = Math.max(o, k.top); u = Math.min(u, k.bottom); }
        const zeilen = [...r.getClientRects()].filter((z) => z.top >= o - 2 && z.bottom <= u + 4).filter((z) => z.width > 12 && z.height > 6 && z.bottom > 0 && z.top < innerHeight && z.right > 0 && z.left < innerWidth);
        if (!zeilen.length || !sichtbar(el)) continue;
        const f = fest(el); let treffer = '', alleZu = true;
        for (const z of zeilen) {
          // innere Punkte der Zeile: Mitte der Großbuchstaben bis Grundlinie
          let zu = 0, wer = null, ges = 0;
          for (const fx of [0.08, 0.3, 0.5, 0.7, 0.92]) for (const fy of [0.32, 0.5, 0.72]) {
            const x = z.left + z.width * fx, y = z.top + z.height * fy;
            if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) continue;
            ges++;
            for (const t of document.elementsFromPoint(x, y)) {
              if (t === el || t.contains(el) || el.contains(t)) break;
              if (!deckt(t)) continue;
              // Kopfleiste oder Fußleiste über vorbeiziehendem Text ist normal: nur melden, wenn beide in derselben festen Szene liegen oder beide frei
              if (fest(t) === f) { zu++; wer = t; }
              break;
            }
          }
          alleZu &&= !ges || zu === ges;
          if (ges && zu / ges > 0.12) treffer ||= `${name(el)} «${n.data.trim().slice(0, 40)}» закрыт: ${name(wer)}`;
        }
        // ganz verdeckt = absichtlich verborgene Ebene (Stapel, Überblendung); teilweise verdeckt = Fehler
        if (treffer && !alleZu) out.push(treffer);
      }
      return out;
    },
    linien() {
      const l = [];
      for (const e of document.body.querySelectorAll('*')) {
        const c = getComputedStyle(e); if (c.position === 'fixed' || c.position === 'sticky') continue; // unter einer klebenden Leiste zieht jede Linie einmal vorbei
        if (e.closest('details:not([open])') && !e.closest('summary')) continue; // zugeklappt: hat Maße, ist aber nicht zu sehen
        const q = e.getBoundingClientRect(); if (q.width < 80 || !sichtbar(e)) continue;
        const seite = (s) => parseFloat(c[`border${s}Width`]) > 0 && c[`border${s}Style`] !== 'none' && !/rgba\(.*, 0\)|transparent/.test(c[`border${s}Color`]);
        if (seite('Left') && seite('Right')) continue; // Rahmen
        if (seite('Top')) l.push({ y: q.top + scrollY, x: q.left, r: q.right, e });
        if (seite('Bottom')) l.push({ y: q.bottom + scrollY, x: q.left, r: q.right, e });
        if (e.tagName === 'HR') l.push({ y: q.top + scrollY, x: q.left, r: q.right, e });
      }
      l.sort((a, z) => a.y - z.y); const out = [];
      for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length && l[j].y - l[i].y <= 16; j++) {
        const d = l[j].y - l[i].y; if (d < 2 || Math.min(l[i].r, l[j].r) - Math.max(l[i].x, l[j].x) < 60) continue;
        out.push(`${name(l[i].e)} и ${name(l[j].e)}, зазор ${Math.round(d)} px`);
      }
      return out;
    },
    fragen() {
      const out = [];
      const txt = (e) => (e?.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60);
      const g = {}; document.querySelectorAll('input[type=radio]').forEach((i) => { (g[(i.form?.id || '') + i.name] ||= []).push(i); });
      Object.values(g).forEach((a) => out.push(`Один ответ из ${a.length}: «${txt(a[0].closest('fieldset')?.querySelector('legend')) || a[0].name}». Может ли у посетителя быть верно сразу несколько?`));
      document.querySelectorAll('input[type=range], input[type=number]').forEach((i) => { if (!i.closest('.of__qty')) out.push(`Число от посетителя: «${txt(i.labels?.[0]) || i.name || i.id}». Откуда обычный человек это знает? Что, если не знает?`); });
      document.querySelectorAll('button:disabled, input:disabled').forEach((i) => out.push(`Недоступно: «${txt(i) || i.getAttribute('aria-label')}». Понятно ли почему, и не захочет ли посетитель нажать?`));
      return out;
    },
  };
};

for (const s of alle) for (const [W, H] of [[360, 640], [360, 740], [412, 860], [844, 390], [1366, 768]]) {
  const p = await b.newPage({ viewport: { width: W, height: H }, isMobile: W < 900, hasTouch: W < 900 });
  p.on('dialog', (d) => d.dismiss());
  await p.goto(U + s, { waitUntil: 'load' });
  await p.waitForTimeout(700);
  await p.evaluate(imBrowser);
  await p.addStyleTag({ content: '*{pointer-events:auto!important;scroll-behavior:auto!important}' }).catch(() => {});
  const hoehe = await p.evaluate(() => document.documentElement.scrollHeight);
  // шаг в треть экрана; очень длинные сцены чуть крупнее
  const schritt = Math.max(H * 0.33, (hoehe - H) / 90);
  let zuvor = new Set();
  for (let y = 0; y <= hoehe; y += schritt) {
    await p.evaluate((v) => scrollTo(0, v), y);
    await p.waitForTimeout(130);
    let jetzt = new Set(await p.evaluate(() => window.__weg.naht()));
    // дефект, а не кадр перехода: подождать и проверить ещё раз
    if (jetzt.size) { await p.waitForTimeout(550); const nochmal = new Set(await p.evaluate(() => window.__weg.naht())); jetzt = new Set([...jetzt].filter((x) => nochmal.has(x))); }
    jetzt.forEach((x) => melde(`${s} НАКЛАДКА: ${x}`, `${W}x${H}, прокрутка ${Math.round(y)}`));
    zuvor = jetzt;
  }
  (await p.evaluate(() => window.__weg.linien())).forEach((x) => melde(`${s} ДВОЙНАЯ ЛИНИЯ: ${x}`, `${W}x${H}`));
  if (W === 360 && H === 640) (await p.evaluate(() => window.__weg.fragen())).forEach((x) => fragen.add(`${s} ${x}`));
  if (H === 740 || W === 1366) {
    const n = await p.evaluate(() => { let i = 0; document.querySelectorAll('button:not([type=submit]):not(:disabled), label:has(input[type=radio]), label:has(input[type=checkbox]), summary').forEach((e) => { const q = e.getBoundingClientRect(); if (q.width && q.height && !e.closest('header, nav')) e.dataset.weg = String(i++); }); return i; });
    for (let i = 0; i < Math.min(n, 60); i++) {
      const vor = await p.evaluate((i) => { const e = document.querySelector(`[data-weg="${i}"]`); if (!e || !e.offsetParent) return null; const q0 = e.getBoundingClientRect(); scrollTo(0, scrollY + q0.top - innerHeight * 0.55); return new Promise((ok) => setTimeout(() => { const q = e.getBoundingClientRect(); if (q.top < 0 || q.bottom > innerHeight) return ok(null); const t = (e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 40); (e.matches('label') ? e.querySelector('input') : e).click(); ok({ top: q.top, t }); }, 180)); }, i);
      if (!vor) continue;
      await p.waitForTimeout(650);
      const nach = await p.evaluate((i) => { const e = document.querySelector(`[data-weg="${i}"]`); return e && e.offsetParent ? e.getBoundingClientRect().top : null; }, i);
      if (nach !== null && Math.abs(nach - vor.top) > 60) melde(`${s} ПРЫЖОК: «${vor.t}» уехал после нажатия`, `${W}x${H}, на ${Math.round(nach - vor.top)} px`);
    }
  }
  await p.close();
}
await b.close(); srv.close();
if (fragen.size) { console.log('ВОПРОСЫ ПОСЕТИТЕЛЯ (решить самому, не ошибки):'); fragen.forEach((f) => console.log('  ? ' + f)); }
if (funde.size) { console.log(`\nНАХОДКИ: ${funde.size}`); funde.forEach((wo, f) => console.log(`  - ${f}  [${wo}]`)); process.exit(1); }
console.log('\nПуть посетителя: находок нет.');
