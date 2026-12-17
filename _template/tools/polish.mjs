// Проверка мелочей, которые отличают «сайт в браузере» от продуманного сайта на телефоне.
// Дополняет pagecheck.mjs (экраны, переполнение) и regress.mjs (сдвиги, контраст, формы).
// Сначала: DEMO_BASE=/ npx astro build
//   node tools/polish.mjs            — все страницы из dist/
//   node tools/polish.mjs /kontakt/  — одна страница
// Каждая находка — повод подумать, а не приказ: если это осознанное решение, объясни его в README.
// Нужен пакет: npm i -D playwright-core; браузер: CHROME=/путь/к/chrome (по умолчанию /usr/bin/google-chrome)
import {chromium} from 'playwright-core';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';

// Настройки берутся из regress.config.json проекта (общий файл): "dist", "exclude" (страницы мимо),
// "polishIgnore": [{ "re": "<страница> <вид>: <что>", "why": "почему так задумано" }] — осознанные исключения.
const CFG = fs.existsSync('regress.config.json') ? JSON.parse(fs.readFileSync('regress.config.json', 'utf8')) : {};
const root = path.resolve(CFG.dist || 'dist');
const only = process.argv[2];
const EXCL = CFG.exclude ? new RegExp(CFG.exclude) : null;
const PIGN = (CFG.polishIgnore || []).map((i) => new RegExp(i.re));
const types = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.woff2': 'font/woff2', '.woff': 'font/woff', '.json': 'application/json', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4'};
const srv = http.createServer((q, r) => {
  let f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'content-type': types[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r);
}).listen(0);
const port = srv.address().port;

const pages = only ? [only] : (function walk(d, acc = []) {
  for (const e of fs.readdirSync(d, {withFileTypes: true})) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p, acc);
    else if (e.name === 'index.html') acc.push('/' + path.relative(root, d).split(path.sep).join('/') + (d === root ? '' : '/'));
  }
  return acc;
})(root).map((p) => p.replace('//', '/')).filter((p) => !EXCL || !EXCL.test(p)).sort();

// Правдоподобные «худшие» данные для немецкого малого бизнеса (не «aaaa»).
const WORST = {
  name: 'Maximilian-Alexander von Schönfeld-Großkopf',
  email: 'maximilian.schoenfeld-grosskopf@beispiel-handwerksbetrieb.de',
  tel: '+49 (0) 5108 123 456 789',
  street: 'Hildesheimer Straße 123 a, Hinterhaus 2. OG',
  text: 'Wir sind eine Familie mit drei Kindern und brauchen den Termin möglichst am späten Nachmittag, weil wir beide bis 16 Uhr arbeiten. Bitte rufen Sie nicht vor 17 Uhr an. 😊',
};

const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
const ctx = await browser.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 1, hasTouch: true, isMobile: true});
const found = [];
const add = (page, kind, what) => { if (!PIGN.some((re) => re.test(`${page} ${kind}: ${what}`))) found.push({page, kind, what}); };
let cssDone = false;

for (const p of pages) {
  const page = await ctx.newPage();
  await page.goto(`http://127.0.0.1:${port}${p}`, {waitUntil: 'load'}).catch(() => {});
  await page.waitForTimeout(800);

  const r = await page.evaluate((checkCss) => {
    const out = [];
    // 1. Длинные тире в тексте: на телефоне плохо переносятся (правило Степана, 20.11.2026).
    const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (tw.nextNode()) {
      const n = tw.currentNode; const t = n.nodeValue;
      if (n.parentElement?.closest('script,style,code,pre,.ki-hinweis')) continue;
      if (/—|\s–\s/.test(t)) out.push(['тире', t.trim().slice(0, 70)]);
    }
    // 2. Подсветка нажатия (серая/синяя вспышка при тапе)
    const tapEl = document.querySelector('a[href],button') || document.documentElement;
    const th = getComputedStyle(tapEl).webkitTapHighlightColor || '';
    if (checkCss && document.querySelector('a,button') && !/rgba\(0, 0, 0, 0\)|transparent/.test(th)) out.push(['тап', 'у ссылок и кнопок нет -webkit-tap-highlight-color: transparent (серая вспышка при тапе)']);
    if (!checkCss) return out;
    // 3. CSS: автозаполнение, залипающий hover, transition: all, 100vh, анимация свойств вёрстки
    const layoutProps = /(^|;|\s)(width|height|top|left|right|bottom|margin[a-z-]*|padding[a-z-]*)\s*:/;
    const walk = (rules, inHover) => {
      for (const rule of rules) {
        if (rule.media) { walk(rule.cssRules, inHover || /hover\s*:\s*hover/.test(rule.media.mediaText)); continue; }
        if (rule.cssRules && !rule.keyText && !(rule instanceof CSSKeyframesRule)) { walk(rule.cssRules, inHover); }
        if (rule instanceof CSSKeyframesRule) {
          for (const k of rule.cssRules) if (layoutProps.test(k.style.cssText)) { out.push(['анимация', `@keyframes ${rule.name} двигает ${k.style.cssText.match(layoutProps)[2]} (дороже, чем transform)`]); break; }
          continue;
        }
        const sel = rule.selectorText || ''; const st = rule.style; if (!st) continue;
        if (/autofill/.test(sel) && /background|box-shadow|color|border/.test(st.cssText) && !/transparent|inherit|#0000\b|#00000000|rgba\(0, 0, 0, 0\)/.test(st.cssText) && !(/inset/.test(st.cssText) && /text-fill-color/.test(st.cssText))) /* Neutralisieren (inset-Schatten in Feldfarbe + text-fill-color) ist erlaubt */ out.push(['автозаполнение', `${sel.slice(0, 60)} красит поле (правило: не подсвечиваем)`]);
        if (/:hover/.test(sel) && !/autofill/.test(sel) && !inHover && /transform|scale|translate|box-shadow|background/.test(st.cssText)) out.push(['hover', `${sel.slice(0, 60)} без @media (hover: hover): на телефоне залипает после тапа`]);
        if (/(^|\s)all(\s|,|$)/.test(st.transitionProperty || '') && (st.transition || st.transitionProperty)) out.push(['transition', `${sel.slice(0, 60)}: transition all`]);
        if (/100vh/.test(st.cssText) && !/svh|dvh/.test(st.cssText)) out.push(['100vh', `${sel.slice(0, 60)}: 100vh без svh/dvh (на телефоне режется под адресной строкой)`]);
      }
    };
    for (const sh of document.styleSheets) { try { walk(sh.cssRules, false); } catch (e) { console.error('[polish] css', e.message); } }
    return out;
  }, !cssDone);
  cssDone = true; // таблицы стилей общие: проверяем один раз, кроме того, что зависит от страницы
  const seen = new Set();
  for (const [k, w] of r) { const key = k + w; if (!seen.has(key)) { seen.add(key); add(p, k, w); } }

  // 4a. Инвариант «Summe»: 40 случайных нажатий +/−, после каждого итог на экране = Σ количество × цена,
  // итог не отрицательный, количество в пределах min/max. Работает для форм с [data-total] и полями data-cents.
  const sumIssues = await page.evaluate(async () => {
    const bad = []; const num = (t) => { const m = (t || '').replace(/\s/g, '').match(/-?[\d.]+(,\d+)?/); return m ? Math.round(parseFloat(m[0].replace(/\./g, '').replace(',', '.')) * 100) : NaN; };
    for (const [fi, form] of [...document.querySelectorAll('form')].entries()) {
      const tot = form.querySelector('[data-total]'); const qty = [...form.querySelectorAll('input[data-cents]')]; const steps = [...form.querySelectorAll('button[data-step]')];
      if (!tot || !qty.length || !steps.length) continue;
      let seed = 7 + fi; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      for (let k = 0; k < 40; k++) {
        steps[Math.floor(rnd() * steps.length)].click(); await new Promise((r) => setTimeout(r, 15));
        const want = qty.reduce((s, i) => s + (Number(i.value) || 0) * Number(i.dataset.cents), 0); const shown = num(tot.textContent);
        const out = qty.find((i) => Number(i.value) < Number(i.min || 0) || (i.max && Number(i.value) > Number(i.max)));
        if (shown !== want || shown < 0 || out) { bad.push(`форма ${fi + 1}: после ${k + 1} нажатий на экране «${tot.textContent.trim()}», ожидалось ${(want / 100).toFixed(2)} €${out ? `, количество вне пределов: ${out.name}=${out.value}` : ''}`); break; }
      }
      qty.forEach((i) => { i.value = '0'; i.dispatchEvent(new Event('input', {bubbles: true})); });
    }
    return bad;
  });
  for (const b of sumIssues) add(p, 'summe', b);

  // 4. Худшие данные в формах: не вылезает ли форма за экран и видна ли кнопка отправки
  const forms = await page.$$('form');
  for (const [i, f] of forms.entries()) {
    await f.evaluate((form, W) => {
      for (const el of form.querySelectorAll('input,textarea')) {
        const t = (el.type || '').toLowerCase(), n = (el.name + ' ' + el.autocomplete + ' ' + el.id).toLowerCase();
        if (['checkbox', 'radio', 'hidden', 'submit', 'button', 'file', 'range', 'date', 'time', 'number'].includes(t)) continue;
        el.value = el.tagName === 'TEXTAREA' ? W.text : t === 'email' || /mail/.test(n) ? W.email : t === 'tel' || /tel|phone/.test(n) ? W.tel : /str|addr|adress/.test(n) ? W.street : W.name;
        el.dispatchEvent(new Event('input', {bubbles: true}));
      }
    }, WORST);
    await page.waitForTimeout(200);
    const res = await f.evaluate((form) => {
      const bad = []; const vw = innerWidth;
      for (const el of form.querySelectorAll('*')) {
        const r = el.getBoundingClientRect(); if (!r.width) continue;
        if (el.closest('[aria-hidden="true"]') || /sr-only|visually-hidden/.test(el.className) || (getComputedStyle(el).clip || 'auto') !== 'auto' || /inset\(50%|inset\(100%/.test(getComputedStyle(el).clipPath) || (getComputedStyle(el).position === 'absolute' && (r.width <= 2 || r.height <= 2))) continue;
        if (r.right > vw + 1) bad.push('за краем: ' + (el.name || el.className || el.tagName).toString().slice(0, 30));
        if (el.scrollWidth > el.clientWidth + 2 && !['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName) && getComputedStyle(el).overflowX !== 'visible') bad.push('обрезано: ' + (el.className || el.tagName).toString().slice(0, 30));
      }
      const sub = form.querySelector('[type=submit],button:not([type=button])');
      if (sub) { const r = sub.getBoundingClientRect(); const top = document.elementFromPoint(r.left + r.width / 2, Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2))); if (r.width && top && !sub.contains(top) && r.top >= 0 && r.top < innerHeight) bad.push('кнопку отправки что-то перекрывает: ' + (top.className || top.tagName)); }
      return bad.slice(0, 6);
    });
    for (const b of res) add(p, 'худшие данные', `форма ${i + 1}: ${b}`);
  }
  await page.close();
}
await browser.close(); srv.close();

const by = {};
for (const f of found) (by[f.kind] ||= []).push(f);
console.log(`polish: ${pages.length} стр., находок: ${found.length}`);
for (const [k, list] of Object.entries(by)) {
  console.log(`\n## ${k} (${list.length})`);
  const lim = process.env.POLISH_ALL ? Infinity : 12;
  for (const f of list.slice(0, lim)) console.log(`- ${f.page}  ${f.what}`);
  if (list.length > lim) console.log(`  … ещё ${list.length - 12}`);
}
process.exitCode = found.length ? 1 : 0;
