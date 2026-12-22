// Проверка сценария из ТЗ числами (без картинок): модель → услуги → Summe → форма → подтверждение,
// горизонтальная прокрутка, ошибки консоли, запасные режимы. Сначала: DEMO_BASE=/ npm run build
import {chromium} from 'playwright-core'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = path.resolve('dist'); const types = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.woff2': 'font/woff2'};
const srv = http.createServer((q, r) => { let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, {'content-type': types[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r); }).listen(0);
const url = `http://127.0.0.1:${srv.address().port}/`;
const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
// облачный Chrome считает WebGL программно, а сайт таким браузерам отдаёт кадры: для проверки живой сцены выдаём себя за видеокарту
const GPU = () => { const g = WebGL2RenderingContext.prototype.getParameter; WebGL2RenderingContext.prototype.getParameter = function (p) { return p === 0x9246 ? 'Test GPU' : g.call(this, p); }; };
let fail = 0; const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fail++; };
async function run(name, {W, H, reduced = false, query = ''}) {
  const ctx = await browser.newContext({viewport: {width: W, height: H}, hasTouch: W < 900, isMobile: W < 700, reducedMotion: reduced ? 'reduce' : 'no-preference'});
  await ctx.addInitScript(GPU); const page = await ctx.newPage(); const errs = [];
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); }); page.on('pageerror', (e) => errs.push(e.message));
  await page.goto(url + query); await page.waitForFunction('window.__szeneFertig === true', null, {timeout: 180000}); await page.waitForTimeout(800);
  const sum = () => page.evaluate(() => document.querySelector('[data-leiste-summe]').textContent);
  const tick = (id) => page.evaluate((id) => document.querySelector(`.pos[data-id=${id}] input`).click(), id);
  console.log(`— ${name} (${W}×${H}${reduced ? ', reduced-motion' : ''}${query ? ', ' + query : ''})`);
  ok((await page.evaluate(() => document.querySelector('#szene').dataset.live)) === (query ? '0' : '1'), 'сцена: ' + (query ? 'запасные кадры' : 'живая'));
  await page.evaluate(() => document.querySelector('#service').scrollIntoView({behavior: 'instant'})); await page.waitForTimeout(500);
  // клик по зоне, пока лента не прилипла, страницу не двигает
  await page.evaluate(() => scrollTo({top: 0, behavior: 'instant'})); await page.waitForTimeout(200);
  const y0 = await page.evaluate(() => { document.querySelector('.zchip[data-zone=motor]').click(); return scrollY; }); await page.waitForTimeout(900);
  ok((await page.evaluate(() => scrollY)) === y0, 'клик по зоне: страница на месте');
  ok(await page.evaluate(() => document.querySelector('#szene').dataset.roentgen === '1'), 'клик по зоне: машина открылась без прокрутки');
  await page.evaluate(() => document.querySelector('#service').scrollIntoView({behavior: 'instant'})); await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('input[name=modell_chip][value="987"]').click());
  ok(await page.evaluate(() => document.querySelector('.pos[data-id=ims-lager]').hidden), '987: IMS-Lager скрыт');
  await tick('kleine-wartung'); await page.waitForTimeout(1800); ok((await sum()) === 'ab 590 €', 'Kleine Wartung → ' + await sum());
  await tick('zuendkerzen'); await page.waitForTimeout(1800); ok((await sum()) === 'ab 830 €', '+ Zündkerzen → ' + await sum());
  // долистал вниз, выбрал следующую зону: список начинается с первой услуги сразу под лентой зон
  await page.evaluate(() => scrollBy({top: 500, behavior: 'instant'})); await page.waitForTimeout(200);
  await page.evaluate(() => document.querySelector('.zchip[data-zone=bremsen]').click()); await page.waitForTimeout(700);
  const lage = await page.evaluate(() => { const unten = document.querySelector('.zonen').getBoundingClientRect().bottom; return [document.querySelector('[data-fuer]').getBoundingClientRect().top - unten, [...document.querySelectorAll('#zone-bremsen .pos')].find((e) => !e.hidden).getBoundingClientRect().top - unten].map(Math.round); });
  ok(Math.abs(lage[0]) <= 2 && lage[1] < 60, `новая зона начинается с первой услуги (зазоры ${lage}px)`);
  await tick("bremsfluessigkeit"); await page.waitForTimeout(1800);
  ok((await sum()) === 'ab 950 €', '+ Bremsflüssigkeit → ' + await sum());
  await page.evaluate(() => document.querySelector('input[name=modell_chip][value="996"]').click()); await page.waitForTimeout(3500);
  ok((await sum()) === 'ab 1.040 €', 'модель 996 → ' + await sum());
  // свой список моделей: открыть, выбрать, закрыть клавишей
  const liste = async (id, wert) => { await page.evaluate((id) => document.querySelector(`#${id}-knopf`).click(), id); const innen = await page.evaluate((id) => { const r = document.querySelector(`#${id}-liste`).getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.height > 140; }, id); await page.evaluate(([id, w]) => [...document.querySelectorAll(`#${id}-liste li`)].find((l) => l.textContent === w).click(), [id, wert]); await page.waitForTimeout(1500); return innen; };
  const y1 = await page.evaluate(() => scrollY);
  ok(await liste('p-modell', 'Boxster / Cayman 987') && (await sum()) === 'ab 950 €', 'список над услугами: 987 → ' + await sum());
  ok(await liste('f-modell', '911 · 996') && (await sum()) === 'ab 1.040 €', 'список в форме: 996 → ' + await sum());
  ok((await page.evaluate(() => scrollY)) === y1, 'выбор модели: страница на месте');
  await page.evaluate(() => document.querySelector('#p-modell-knopf').click()); await page.keyboard.press('Escape');
  ok(await page.evaluate(() => document.querySelector('#p-modell-liste').hidden && document.activeElement.id === 'p-modell-knopf'), 'Escape закрывает список');
  ok(await page.evaluate(() => { const l = document.querySelector('.zonen'), h = l.offsetHeight; const i = [...l.querySelectorAll('i')], alt = i.map((e) => e.textContent); i.forEach((e) => (e.textContent = '3')); const h2 = l.offsetHeight; i.forEach((e, k) => (e.textContent = alt[k])); return h === h2; }), 'счётчики не меняют высоту ленты зон');
  // короткий список (одна-две услуги): машина остаётся открытой и на месте
  for (const z of ['getriebe', 'abgas']) { await page.evaluate((z) => { document.querySelector(`.zchip[data-zone=${z}]`).click(); const l = document.querySelector('.zonen'); scrollTo({top: l.getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(l).top) + 1, behavior: 'instant'}); document.querySelector(`.zchip[data-zone=${z}]`).click(); }, z); await page.waitForTimeout(900);
    ok(await page.evaluate(() => { const s = document.querySelector('#szene'); return s.dataset.roentgen === '1' && Math.abs(s.getBoundingClientRect().top) < 2; }), `короткий список ${z}: машина открыта и закреплена`); }
  // услуга только для некоторых моделей: при смене модели пауза и подсказка, потом возвращается
  const modell = async (m) => { await page.evaluate((m) => document.querySelector(`input[name=modell_chip][value="${m}"]`).click(), m); await page.waitForTimeout(1500); };
  await tick('ims-lager'); await page.waitForTimeout(1500); const mitIms = await sum(); await modell('987');
  ok(await page.evaluate(() => /IMS/.test(document.querySelector('[data-entfaellt]').textContent)), 'смена модели: сказано, какая услуга отпала'); await modell('996');
  ok((await sum()) === mitIms, 'модель вернули: услуга снова отмечена → ' + await sum()); await tick('ims-lager'); await page.waitForTimeout(1500);
  // большое ТО уже включает свечи и тормозную жидкость: не считать дважды
  await tick('grosse-wartung'); await page.waitForTimeout(1500);
  ok(await page.evaluate(() => { const g = JSON.parse(document.querySelector('.pos[data-id=grosse-wartung]').dataset.preise)['996']; return document.querySelector('[data-leiste-summe]').textContent === 'ab ' + new Intl.NumberFormat('de-DE').format(g) + ' €'; }), 'Große Wartung: входящие услуги не суммируются → ' + await sum());
  await tick('grosse-wartung'); await page.waitForTimeout(1500); ok((await sum()) === 'ab 1.040 €', 'Große Wartung снята: прежний выбор вернулся → ' + await sum());
  await page.reload(); await page.waitForFunction('window.__szeneFertig === true', null, {timeout: 180000}); await page.waitForTimeout(600);
  ok((await sum()) === 'ab 1.040 €', 'после перезагрузки выбор сохранён → ' + await sum());
  await page.evaluate(() => document.querySelector('.leiste [data-ziel]').click()); await page.waitForTimeout(900);
  ok(await page.evaluate(() => !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)), 'переход к форме не открывает клавиатуру');
  const weg = await page.waitForFunction(() => getComputedStyle(document.querySelector('.leiste')).visibility === 'hidden', null, {timeout: 6000}).then(() => true, () => false);
  ok(weg, 'у формы нижней кнопки нет');
  ok(await page.evaluate(() => document.querySelectorAll('[data-wahl] li').length === 3 && document.querySelector('#f-modell').value === '996'), 'форма: модель и 3 услуги подставлены');
  await page.evaluate(() => document.querySelector('.ta__senden').click());
  ok(await page.evaluate(() => !document.querySelector('#e-name').hidden && !document.querySelector('#e-privacy').hidden && document.activeElement.id === 'f-name'), 'пустая отправка: ошибки у имени и согласия, фокус на имени');
  await page.fill('#f-name', 'Erika Mustermann'); await page.fill('#f-tel', '030 23125 123'); await page.fill('#f-jahr', '2003');
  await page.evaluate(() => { document.querySelector('input[name=privacy]').click(); document.querySelector('.ta__senden').click(); });
  ok(await page.evaluate(() => !document.querySelector('[data-fertig]').hidden && /1\.040/.test(document.querySelector('[data-fertig]').textContent) && /Werktag/.test(document.querySelector('[data-fertig] h3').textContent)), 'подтверждение: список, сумма, срок звонка');
  ok(await page.evaluate(() => !document.documentElement.hasAttribute('data-wahl-da') && !document.querySelector('.pos input:checked')), 'после отправки выбор снят, нижней кнопки нет');
  await page.evaluate(() => { document.querySelector('[data-neu]').click(); document.querySelector('.pos[data-id=kleine-wartung] input').click(); document.querySelector('[data-diagnose]').click(); });
  ok(await page.evaluate(() => /Fehlerdiagnose/.test(document.querySelector('[data-wahl]').textContent) && /Kleine/.test(document.querySelector('[data-wahl]').textContent)), 'ссылка «Diagnose» добавляет диагностику к уже выбранному');
  for (const sel of ['#warum', '#werkstatt', '#kontakt']) { await page.evaluate((s) => document.querySelector(s).scrollIntoView({behavior: 'instant'}), sel); await page.waitForTimeout(150); }
  const m = await page.evaluate(() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, small: [...document.querySelectorAll('a.btn, .kopf__tel, button, .zchip, .chip span, summary, .pos__kopf')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height < 43.5; }).map((e) => e.className + ':' + Math.round(e.getBoundingClientRect().height))}));
  ok(m.sw <= m.cw, `нет горизонтальной прокрутки (${m.sw}/${m.cw})`);
  ok(m.small.length === 0, 'зоны нажатия ≥ 44 px' + (m.small.length ? ' — малы: ' + [...new Set(m.small)].join(', ') : ''));
  ok(errs.length === 0, 'консоль без ошибок' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await ctx.close();
}
await run('телефон', {W: 390, H: 844});
await run('узкий телефон', {W: 320, H: 640});
await run('телефон, меньше движения', {W: 390, H: 844, reduced: true});
await run('телефон, без 3D', {W: 390, H: 844, query: '?ohne3d'});
await run('ПК', {W: 1440, H: 810});
await browser.close(); srv.close();
console.log(fail ? `\nПровалено проверок: ${fail}` : '\nВсе проверки пройдены');
process.exit(fail ? 1 : 0);
