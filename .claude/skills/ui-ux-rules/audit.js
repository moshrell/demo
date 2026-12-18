// UI-аудит страницы. Перед запуском прокрутить страницу до низа и обратно (появятся элементы с анимацией появления).
// Запуск: page.evaluate(`(${код})()`) в Playwright или в консоли браузера. Возвращает строки-находки (не больше 8 на вид).
() => {
  const out = [], W = document.documentElement.clientWidth, phone = W < 600;
  const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = (c) => { const f = (v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && +s.opacity > 0 && parseFloat(s.fontSize) > 0 && s.clip !== 'rect(0px, 0px, 0px, 0px)' && !/inset\(50%\)/.test(s.clipPath); };
  const name = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/)[0] : '') + ' «' + (e.textContent || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30) + '»';
  const bgOf = (e) => { const st = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.backgroundImage !== 'none') return null; const c = rgba(s.backgroundColor); if (c[3] > 0) { st.push(c); if (c[3] > 0.99) break; } } let b = [255, 255, 255]; for (const c of st.reverse()) b = b.map((v, i) => v * (1 - c[3]) + c[i] * c[3]); return b; };
  const opac = (e) => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
  const leaves = [...document.querySelectorAll('body *')].filter((e) => vis(e) && opac(e) > 0.05 && !e.closest('svg,canvas,video,picture,[aria-hidden=true]') && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()));
  const noBg = [];
  // 1. контраст текста (на фоне-картинке не меряется: проверить глазами/скрином)
  for (const e of leaves) { const s = getComputedStyle(e), bg = bgOf(e); if (!bg) { noBg.push(name(e)); continue; } const fg = rgba(s.color); let r = ratio(fg.slice(0, 3).map((v, i) => v * fg[3] + bg[i] * (1 - fg[3])), bg); r = 1 + (r - 1) * opac(e); const fs = parseFloat(s.fontSize), big = fs >= 24 || (fs >= 18.66 && +s.fontWeight >= 700), need = big ? 3 : 4.5; if (r < need && !e.closest(':disabled')) out.push(`контраст ${r.toFixed(2)}:1 < ${need}: ${name(e)}`); }
  if (noBg.length) out.push(`контраст не измерен у ${noBg.length} текстов на фото/градиенте, проверить глазами в худшей точке фона: ${noBg.slice(0, 4).join(', ')}`);
  // 2. мелкий шрифт и поля ввода
  for (const e of leaves) { const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < (phone ? 12 : 11)) out.push(`шрифт ${fs}px: ${name(e)}`); }
  if (phone) document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea').forEach((e) => { if (vis(e) && parseFloat(getComputedStyle(e).fontSize) < 16) out.push(`поле со шрифтом < 16px (iOS приблизит страницу): ${name(e)}`); });
  // 3. зоны нажатия (ссылки внутри абзаца не считаются)
  if (phone) document.querySelectorAll('a,button,summary,select,[role=button],input[type=submit]').forEach((e) => { if (!vis(e)) return; if (e.tagName === 'A' && e.closest('p,li,dd,td,small,label') && e.parentElement.textContent.trim().length > e.textContent.trim().length + 3) return; const r = e.getBoundingClientRect(); if (r.height < 44 || r.width < 44) out.push(`зона нажатия ${Math.round(r.width)}×${Math.round(r.height)} < 44: ${name(e)}`); });
  // 4. [hidden], который виден (перебит display)
  document.querySelectorAll('[hidden]').forEach((e) => { if (getComputedStyle(e).display !== 'none') out.push(`[hidden] виден (display перебивает): ${name(e)}`); });
  // 5. выход за край экрана
  if (document.documentElement.scrollWidth > W + 1) out.push(`горизонтальная прокрутка: ширина ${document.documentElement.scrollWidth} > ${W}`);
  document.querySelectorAll('body *').forEach((e) => { if (!vis(e) || e.closest('[style*=overflow],.marquee')) return; const r = e.getBoundingClientRect(); if (r.right > W + 1 && getComputedStyle(e).position !== 'fixed') { for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(n).overflowX)) return; out.push(`за правым краем на ${Math.round(r.right - W)}px: ${name(e)}`); } });
  // 6. линии-разделители: почти невидимые и «зоопарк» толщин/цветов
  const lines = new Map(), faint = new Set();
  document.querySelectorAll('body *').forEach((e) => { if (!vis(e)) return; const s = getComputedStyle(e); for (const side of ['Top', 'Bottom', 'Left', 'Right']) { const w = parseFloat(s[`border${side}Width`]); if (!w || s[`border${side}Style`] === 'none') continue; const c = rgba(s[`border${side}Color`]); if (!c[3]) continue; const bg = bgOf(e.parentElement || e); if (!bg) continue; const eff = c.slice(0, 3).map((v, i) => v * c[3] + bg[i] * (1 - c[3])); const r = ratio(eff, bg); const key = `${w}px ${eff.map(Math.round).join(',')}`; lines.set(key, (lines.get(key) || 0) + 1); if (r < 1.15) faint.add(`${name(e)} (${r.toFixed(2)}:1)`); const isCtl = e.matches('input,select,textarea,[role=checkbox],[role=radio]'); if (isCtl && r < 3) out.push(`рамка поля ${r.toFixed(2)}:1 < 3 (граница элемента управления): ${name(e)}`); } });
  faint.forEach((f) => out.push(`линия почти невидима: ${f}`));
  if (lines.size > 4) out.push(`разных линий/рамок (толщина+цвет): ${lines.size}. Свести к 2–3 токенам: ${[...lines.keys()].slice(0, 8).join(' | ')}`);
  // 7. ритм секций: разные вертикальные отступы у секций одного уровня
  const pads = [...document.querySelectorAll('main > section, main > div > section, body > section')].filter(vis).map((e) => { const s = getComputedStyle(e); return `${parseFloat(s.paddingTop)}/${parseFloat(s.paddingBottom)}`; });
  const uniq = [...new Set(pads)]; if (uniq.length > 3) out.push(`отступы секций (верх/низ, px): ${uniq.join(', ')}. Свести к шкале (обычно 1–2 значения)`);
  // 8. надпись кнопки или ссылки меню переносится на 2 строки (кнопки с блоками внутри, «заголовок + подпись», пропускаются)
  document.querySelectorAll('button,.btn,nav a,[role=button]').forEach((e) => { if (!vis(e) || [...e.children].some((c) => !/inline/.test(getComputedStyle(c).display))) return; const rg = document.createRange(); rg.selectNodeContents(e); const tops = new Set([...rg.getClientRects()].filter((r) => r.width > 2).map((r) => Math.round(r.top / 4))); if (tops.size > 1) out.push(`надпись в 2 строки (если не задумано, сократить или nowrap): ${name(e)}`); });
  // не больше 8 строк на вид находки
  const cnt = {}; return [...new Set(out)].filter((l) => { const k = l.split(/[ :(]/)[0]; cnt[k] = (cnt[k] || 0) + 1; return cnt[k] <= 8; });
}
