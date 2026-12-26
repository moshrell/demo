// Проверка мелочей, которые отличают «сайт в браузере» от продуманного сайта на телефоне.
// Дополняет pagecheck.mjs (экраны, переполнение) и regress.mjs (сдвиги, контраст, формы).
// Правила, которые здесь проверяются, описаны в скилле site-polish (.claude/skills/site-polish/).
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

// Штампы, которые стоят на каждом втором сайте. Только устойчивые обороты: отдельные слова (Leidenschaft) бывают к месту.
const FLOSKEL = ['herzlich willkommen (auf|bei)', 'Ihr (zuverlässiger|kompetenter|starker) Partner', 'Ihr Partner (für|in Sachen)', 'Rundum-?sorglos', 'Qualität, die (überzeugt|begeistert)',
  'mit Herz und (Hand|Verstand|Seele)', '(höchste|beste)[rn]? Qualität', 'tauchen Sie ein', 'lassen Sie sich (verzaubern|begeistern|inspirieren|verwöhnen)', 'zögern Sie nicht',
  'stehen (wir )?Ihnen (jederzeit )?gerne? zur Verfügung', 'mehr als nur ein', 'steht (bei uns )?(im|an erster) (Mittelpunkt|Stelle)', 'auf ein neues Level', 'Ihre Zufriedenheit ist'];

const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
const ctx = await browser.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 1, hasTouch: true, isMobile: true});
const found = [];
const add = (page, kind, what) => { if (!PIGN.some((re) => re.test(`${page} ${kind}: ${what}`))) found.push({page, kind, what}); };
// Стили смотрим на каждой странице: Astro подключает к ней только её CSS. Одно и то же правило
// с общей таблицы стилей попадает в отчёт один раз, с первой страницей, где встретилось.
const CSS_KINDS = new Set(['автозаполнение', 'hover', 'transition', '100vh', 'анимация', 'тап']);
const cssSeen = new Set();

// UI-проверки страницы (выполняются в браузере). dark = прогон в тёмной теме: там же контраст текста,
// потому что regress меряет контраст только в светлой.
const UI = (dark) => {
  const out = [];
  const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = (c) => { const f = (v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && +s.opacity > 0 && !/inset\(50%\)/.test(s.clipPath) && s.clip !== 'rect(0px, 0px, 0px, 0px)'; };
  const name = (e) => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '') + ' «' + (e.textContent || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '»';
  // фон под элементом: смешивание полупрозрачных слоёв вверх по дереву; null = фото/градиент (не меряем)
  const bgOf = (e) => { const st = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.backgroundImage !== 'none') return null; const c = rgba(s.backgroundColor); if (c[3] > 0) { st.push(c); if (c[3] > 0.99) break; } } let b = /dark/.test(getComputedStyle(document.documentElement).colorScheme) && dark ? [0, 0, 0] : [255, 255, 255]; for (const c of st.reverse()) b = b.map((v, i) => v * (1 - c[3]) + c[i] * c[3]); return b; };
  const mix = (c, bg) => c.slice(0, 3).map((v, i) => v * c[3] + bg[i] * (1 - c[3]));
  const skip = (e) => e.closest('svg,canvas,video,picture,[aria-hidden=true],.ki-hinweis');
  const all = [...document.querySelectorAll('body *')].filter((e) => !skip(e) && vis(e));

  // Линии и рамки. Рамки полей ввода: не меньше 3:1 (WCAG 1.4.11). Остальные линии: видимы (от 1,15:1;
  // ровно цвета фона — задуманная невидимая рамка для одинакового размера, не считается),
  // и сочетаний «толщина + цвет» не больше 4 (2–3 роли линий + рамка карточки/кнопки).
  const combos = new Map();
  for (const e of all) {
    const s = getComputedStyle(e);
    const ctl = e.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=hidden]),select,textarea');
    // Обводка вокруг элемента со своим фоном или стеклом: границу задаёт фон, мягкая обводка задумана.
    const filled = rgba(s.backgroundColor)[3] > 0.02 || (s.backdropFilter || 'none') !== 'none' || s.backgroundImage !== 'none';
    let faint = null;
    for (const side of ['Top', 'Bottom', 'Left', 'Right']) {
      const w = parseFloat(s[`border${side}Width`]); if (!(w >= 0.5) || /none|hidden/.test(s[`border${side}Style`])) continue;
      const raw = s[`border${side}Color`], c = rgba(raw); if (c[3] < 0.02) continue;
      const own = rgba(s.backgroundColor), out_ = bgOf(e.parentElement || e); if (!out_) continue;
      if (own[3] > 0.99 && ratio(mix(c, own), own.slice(0, 3)) < 1.05) continue; // рамка цвета своей заливки — задумано невидима
      const r = Math.max(ratio(mix(c, out_), out_), own[3] > 0.99 ? ratio(mix(c, own), own.slice(0, 3)) : 0);
      if (ctl) { const fill = own[3] > 0.99 ? ratio(own.slice(0, 3), out_) : 1; if (Math.max(r, fill) < 3) out.push(['рамка поля', `${r.toFixed(2)}:1 < 3 (край поля не читается ни рамкой, ни заливкой): ${name(e)}`]); continue; }
      const key = `${Math.round(w * 2) / 2}px ${raw}`; combos.set(key, (combos.get(key) || 0) + 1);
      if (r >= 1.02 && r < 1.15 && !filled) faint = `${r.toFixed(2)}:1: ${name(e)}`;
    }
    if (faint) out.push(['линия не видна', faint]);
  }
  if (combos.size > 4) out.push(['зоопарк линий', `${combos.size} сочетаний толщина+цвет (не больше 4, из токенов): ${[...combos.keys()].slice(0, 8).join(' | ')}`]);

  if (!dark) {
    // Ритм: вертикальные отступы секций одного уровня (секции без отступа, например полноэкранные, не считаются)
    const pads = [...new Set([...document.querySelectorAll('main > section, main > div > section, body > section')].filter(vis)
      .map((e) => { const s = getComputedStyle(e); return [parseFloat(s.paddingTop), parseFloat(s.paddingBottom)]; })
      .filter(([t, b]) => t + b > 0).map(([t, b]) => `${Math.round(t)}/${Math.round(b)}`))];
    if (pads.length > 3) out.push(['ритм секций', `отступы секций верх/низ (px): ${pads.join(', ')}. Свести к 1–2 значениям шкалы`]);
    // Надпись кнопки или пункта меню в 2 строки (кнопки с блоками внутри, «заголовок + подпись», пропускаются)
    for (const e of all.filter((e) => e.matches('button,.btn,nav a,[role=button],a[class*=btn],a[class*=button]'))) {
      if ([...e.children].some((c) => !/inline/.test(getComputedStyle(c).display))) continue;
      const rg = document.createRange(); rg.selectNodeContents(e);
      const tops = new Set([...rg.getClientRects()].filter((r) => r.width > 2).map((r) => Math.round(r.top / 4)));
      if (tops.size > 1) out.push(['кнопка в 2 строки', `сократить или nowrap: ${name(e)}`]);
    }
  } else {
    // Контраст текста в тёмной теме
    for (const e of all) {
      if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) || e.closest(':disabled')) continue;
      const s = getComputedStyle(e), bg = bgOf(e); if (!bg) continue;
      let op = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) op *= +getComputedStyle(n).opacity;
      const r = 1 + (ratio(mix(rgba(s.color), bg), bg) - 1) * op, fs = parseFloat(s.fontSize);
      const need = fs >= 24 || (fs >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
      if (r < need) out.push(['контраст', `${r.toFixed(2)}:1 < ${need}: ${name(e)}`]);
    }
  }
  const cnt = {}, seen = new Set();
  return out.filter(([k, w]) => { if (seen.has(k + w)) return false; seen.add(k + w); cnt[k] = (cnt[k] || 0) + 1; return cnt[k] <= 8; });
};

// Тёмная тема: если в CSS есть prefers-color-scheme: dark, каждая страница проверяется ещё и в ней.
let darkCtx = null;
{
  const pg = await ctx.newPage();
  await pg.goto(`http://127.0.0.1:${port}${pages[0] || '/'}`, {waitUntil: 'load'}).catch(() => {});
  const hasDark = await pg.evaluate(() => { const has = (rules) => [...rules].some((r) => (r.media && /prefers-color-scheme:\s*dark/.test(r.media.mediaText)) || (r.cssRules && has(r.cssRules))); return [...document.styleSheets].some((s) => { try { return has(s.cssRules); } catch (e) { console.error('[polish] css', e.message); return false; } }); }).catch(() => false);
  await pg.close();
  if (hasDark) darkCtx = await browser.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 1, hasTouch: true, isMobile: true, colorScheme: 'dark'});
}

for (const p of pages) {
  const page = await ctx.newPage();
  await page.goto(`http://127.0.0.1:${port}${p}`, {waitUntil: 'load'}).catch(() => {});
  await page.waitForTimeout(800);

  const r = await page.evaluate((FLOSKEL) => {
    const out = [];
    // 1. Длинные тире в тексте: на телефоне плохо переносятся (правило Степана, 20.11.2026).
    const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (tw.nextNode()) {
      const n = tw.currentNode; const t = n.nodeValue;
      if (n.parentElement?.closest('script,style,code,pre,.ki-hinweis')) continue;
      if (/—|\s–\s/.test(t)) out.push(['тире', t.trim().slice(0, 70)]);
      // 1b. Немецкие штампы: подходят любой фирме, значит ничего не говорят (references/texte.md).
      const fl = FLOSKEL.find((re) => new RegExp(re, 'i').test(t));
      if (fl) out.push(['штамп в тексте', t.trim().replace(/\s+/g, ' ').slice(0, 90)]);
    }
    // 2. Подсветка нажатия (серая/синяя вспышка при тапе)
    const tapEl = document.querySelector('a[href],button') || document.documentElement;
    const th = getComputedStyle(tapEl).webkitTapHighlightColor || '';
    if (document.querySelector('a,button') && !/rgba\(0, 0, 0, 0\)|transparent/.test(th)) out.push(['тап', 'у ссылок и кнопок нет -webkit-tap-highlight-color: transparent (серая вспышка при тапе)']);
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
        if (/autofill/.test(sel) && /background|box-shadow|border/.test(st.cssText) && !/transparent|inherit|#0000\b|#00000000|rgba\(0, 0, 0, 0\)/.test(st.cssText) && !(/inset/.test(st.cssText) && /text-fill-color/.test(st.cssText))) /* Neutralisieren (inset-Schatten in Feldfarbe + text-fill-color) ist erlaubt */ out.push(['автозаполнение', `${sel.slice(0, 60)} красит поле (правило: не подсвечиваем)`]);
        if (/:hover/.test(sel) && !/autofill/.test(sel) && !inHover && /transform|scale|translate|box-shadow|background/.test(st.cssText)) out.push(['hover', `${sel.slice(0, 60)} без @media (hover: hover): на телефоне залипает после тапа`]);
        if (/(^|\s)all(\s|,|$)/.test(st.transitionProperty || '') && (st.transition || st.transitionProperty)) out.push(['transition', `${sel.slice(0, 60)}: transition all`]);
        if (/100vh/.test(st.cssText) && !/svh|dvh/.test(st.cssText)) out.push(['100vh', `${sel.slice(0, 60)}: 100vh без svh/dvh (на телефоне режется под адресной строкой)`]);
      }
    };
    for (const sh of document.styleSheets) { try { walk(sh.cssRules, false); } catch (e) { console.error('[polish] css', e.message); } }
    return out;
  }, FLOSKEL);
  const seen = new Set();
  for (const [k, w] of r) { const key = k + w; const s = CSS_KINDS.has(k) ? cssSeen : seen; if (!s.has(key)) { s.add(key); add(p, k, w); } }

  // 3b. UI: линии и рамки, ритм секций, надписи кнопок в 2 строки (скилл site-polish, references/layout.md)
  for (const [k, w] of await page.evaluate(UI, false)) add(p, k, w);
  if (darkCtx) {
    const dp = await darkCtx.newPage();
    await dp.goto(`http://127.0.0.1:${port}${p}`, {waitUntil: 'load'}).catch(() => {});
    await dp.waitForTimeout(500);
    for (const [k, w] of await dp.evaluate(UI, true)) add(p, k + ' (тёмная)', w);
    await dp.close();
  }

  // 3c. Крупный шрифт в настройках телефона (Android 130 %, часто у людей 50+): узкий экран, весь текст ×1,3.
  // Одинаковая находка с разных страниц (общая шапка, плитка) попадает в отчёт один раз.
  // Сообщается только то, что сломалось от увеличения: до него этот элемент был цел.
  {
    const gp = await ctx.newPage(); await gp.setViewportSize({width: 360, height: 800});
    await gp.goto(`http://127.0.0.1:${port}${p}`, {waitUntil: 'load'}).catch(() => {});
    await gp.waitForTimeout(500);
    const big = await gp.evaluate(async () => {
      const own = (e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.nodeValue.trim());
      const els = [...document.querySelectorAll('body *')].filter((e) => !e.closest('svg,canvas,video,[aria-hidden=true],.ki-hinweis') && e.checkVisibility({opacityProperty: true, visibilityProperty: true}));
      const name = (e) => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '') + ' «' + e.textContent.trim().replace(/\s+/g, ' ').slice(0, 30) + '»';
      const scrolls = (e) => { for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(n).overflowX)) return true; return false; };
      const broken = () => { const m = new Map(); for (const e of els) {
        const s = getComputedStyle(e), r = e.getBoundingClientRect(); if (r.width < 3 || r.height < 3) continue;
        const has = e.textContent.trim(); if (!has) continue;
        if (own(e) && r.right > innerWidth + 1 && !scrolls(e)) m.set(e, 'за краем экрана');
        else if (/hidden|clip/.test(s.overflowY) && e.scrollHeight > e.clientHeight + parseFloat(s.fontSize) * 0.6 && s.webkitLineClamp === 'none') m.set(e, 'текст обрезан снизу');
        else if (e.matches('a,button,label') && e.clientWidth && e.scrollWidth > e.clientWidth + 2 && s.display !== 'inline') m.set(e, 'надпись вылезает из кнопки');
      } return m; };
      const before = broken();
      const sizes = els.filter((e) => own(e) || e.matches('input,select,textarea')).map((e) => [e, parseFloat(getComputedStyle(e).fontSize)]);
      for (const [e, f] of sizes) e.style.setProperty('font-size', f * 1.3 + 'px', 'important');
      await new Promise((r) => setTimeout(r, 400));
      return [...broken()].filter(([e]) => !before.has(e)).map(([e, w]) => `${w}: ${name(e)}`);
    }).catch((e) => { console.error('[polish] крупный шрифт', e.message); return []; });
    for (const w of [...new Set(big)].filter((w) => !cssSeen.has(w)).slice(0, 8)) { cssSeen.add(w); add(p, 'крупный шрифт', w); }
    await gp.close();
  }

  // 3d. Воздух в заголовках (references/type-contrast.md): телефон и ПК.
  // Просвет меряется по самим буквам (низ «g» одной строки → верх «Ü» следующей), а не по line-height: у шрифтов он разный.
  for (const [wo, w, h] of [['телефон', 390, 844], ['ПК', 1440, 850]]) {
    const hp = await ctx.newPage(); await hp.setViewportSize({width: w, height: h});
    await hp.goto(`http://127.0.0.1:${port}${p}`, {waitUntil: 'load'}).catch(() => {});
    await hp.waitForTimeout(700);
    const messen = () => hp.evaluate(() => {
      const out = [], cv = document.createElement('canvas').getContext('2d'), nm = (t) => '«' + t.trim().replace(/\s+/g, ' ').slice(0, 40) + '»';
      const sichtbar = (e) => { const r = e.getBoundingClientRect(); return r.width > 3 && r.height > 3 && e.checkVisibility({opacityProperty: true, visibilityProperty: true}); };
      const zeilen = (H) => { const L = [], t = document.createTreeWalker(H, 4); while (t.nextNode()) { const n = t.currentNode, s = getComputedStyle(n.parentElement); if (n.parentElement.closest('[aria-hidden=true]')) continue;
        cv.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
        for (let i = 0; i < n.length; i++) { let ch = n.nodeValue[i]; if (ch === '\u00ad') continue; const R = document.createRange(); R.setStart(n, i); R.setEnd(n, i + 1); const q = [...R.getClientRects()].filter((x) => x.width > .5).pop(); if (!q) continue; // на переносе у буквы два прямоугольника
          if (s.textTransform === 'uppercase') ch = ch.toUpperCase();
          const m = cv.measureText(ch), base = q.top + (q.height - m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2 + m.fontBoundingBoxAscent;
          let l = L.find((l) => Math.abs(l.base - base) < 4); if (!l) { if (!ch.trim()) continue; L.push(l = {base, t: '', g: [], f: parseFloat(s.fontSize)}); }
          l.t += ch; if (ch.trim()) l.g.push({l: q.left, r: q.right, o: base - m.actualBoundingBoxAscent, u: base + m.actualBoundingBoxDescent}); } }
        return L.sort((a, b) => a.base - b.base); };
      for (const H of document.querySelectorAll('h1,h2')) {
        if (!sichtbar(H)) continue;
        const L = zeilen(H); let min = 9;
        for (let i = 1; i < L.length; i++) for (const a of L[i - 1].g) for (const b of L[i].g) { const f = L[i].f; if (a.r + f * .15 > b.l && b.r + f * .15 > a.l) min = Math.min(min, (b.o - a.u) / f); }
        if (min < 0.15) out.push(['заголовок слипся', `просвет между строками ${Math.round(min * 100)} % кегля (нужно от 15, лучше 20): ${nm(H.textContent)}`]);
        const gr = L.filter((l) => l.f === L[0]?.f), br = gr.map((l) => Math.max(...l.g.map((g) => g.r)) - Math.min(...l.g.map((g) => g.l))), max = Math.max(...br);
        if (H.matches('h1')) gr.forEach((l, i) => { if (gr.length > 1 && !/\s/.test(l.t.trim()) && br[i] < max * (i === gr.length - 1 ? 0.3 : 0.4)) out.push(['слово одно в строке', `${nm(l.t)} в ${nm(H.textContent)}`]); });
        if (H.matches('h1') && gr.length > (innerWidth < 700 ? 3 : 4)) out.push(['длинный заголовок', `${gr.length} строк: ${nm(H.textContent)}`]);
      }
      // Первый экран: заголовок не липнет к шапке, между ним и следующим за ним нет дыры
      const H = [...document.querySelectorAll('h1')].find(sichtbar), r = H?.getBoundingClientRect();
      if (r && r.top >= 0 && r.top < innerHeight * .7) {
        const L = zeilen(H); if (!L.length) return out;
        const oben = Math.min(...L[0].g.map((g) => g.o)), tel = innerWidth < 700;
        const teile = [...document.querySelectorAll('body *')].filter((e) => !H.contains(e) && !e.contains(H) && sichtbar(e) && (e.matches('img,video,canvas,svg,button,input,select') || [...e.childNodes].some((n) => n.nodeType === 3 && n.nodeValue.trim())))
          .map((e) => ({e, q: e.getBoundingClientRect()})).filter(({q}) => q.right > r.left && q.left < r.right && !(q.top <= r.top && q.bottom >= r.bottom) && q.height < innerHeight * .9);
        const kopf = document.querySelector('header'), k = kopf && !kopf.contains(H) && sichtbar(kopf) ? kopf.getBoundingClientRect() : null;
        if (k && k.bottom < oben + 2 && k.height < innerHeight * .4 && !teile.some(({e, q}) => !kopf.contains(e) && q.bottom <= oben + 2 && q.top >= k.bottom - 2) && oben - k.bottom < (tel ? 24 : 32)) out.push(['заголовок у шапки', `${Math.round(oben - k.bottom)} px от шапки (нужно от ${tel ? 24 : 32}): ${nm(H.textContent)}`]);
        const unter = teile.filter(({e, q}) => q.top >= r.bottom - 4 && !(k && kopf.contains(e))).map(({q}) => q.top).sort((a, b) => a - b)[0];
        // Картинка, сцена или фон в этом промежутке: не дыра (смотреть глазами)
        const bild = unter && [...document.querySelectorAll('body *')].some((e) => { if (!sichtbar(e) || !(e.matches('img,video,canvas,svg') || /url\(/.test(getComputedStyle(e).backgroundImage))) return false; const q = e.getBoundingClientRect(); return q.right > r.left + 40 && q.left < r.right - 40 && Math.min(q.bottom, unter) - Math.max(q.top, r.bottom) > (unter - r.bottom) * .4; });
        if (unter && !bild && unter - r.bottom > (tel ? 96 : 120)) out.push(['дыра под заголовком', `${Math.round(unter - r.bottom)} px пустоты до текста или кнопок: ${nm(H.textContent)}`]);
      }
      return out;
    }).catch((e) => { console.error('[polish] заголовки', e.message); return []; });
    let luft = await messen();
    if (luft.some(([k]) => k === 'дыра под заголовком')) { await hp.waitForTimeout(3000); luft = await messen(); } // текст мог ещё появляться
    for (const [k, t] of luft) { const key = k + t; if (!cssSeen.has(key)) { cssSeen.add(key); add(p, k, `${wo}: ${t}`); } }
    await hp.close();
  }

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
