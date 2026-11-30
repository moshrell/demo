// Salon Mittwoch: Terminanfrage ohne Kalender (24.11.2026).
// Schritt 1: Leistung (aus dem Rechner oder aus der Liste), Schritt 2: Kontakt + Wunschzeit (optional), dann Bestätigung.
const MOD = '[salon-mittwoch/anfrage]';
const card = document.querySelector('#termin .card');
const $ = (s) => card.querySelector(s);
const panels = [...card.querySelectorAll('.panel')];
const stepsLi = [...card.querySelectorAll('.steps li')];
const next = $('.next');
const back = $('.back');
const info = $('.info');
const foot = $('.foot');
const fromCalc = $('.from-calc');
const selList = $('.sel');
const pick = $('.pick');
const select = pick.querySelector('select');
const form = card.querySelector('form');
const recapList = $('.recap-list');
const recapSum = $('.recap-sum strong');
const windows = [...card.querySelectorAll('.windows button')];
const required = [...form.querySelectorAll('[required]')];
const errOf = (el) => form.querySelector(`#e-${el.id.replace('f-', '')}`);
const KEY = 'form:' + location.pathname;

const st = { items: [], when: new Set(), step: 0, calc: false };
let ready = false;

const minutes = () => st.items.reduce((s, i) => s + i.min, 0);
const total = () => st.items.reduce((s, i) => s + i.price, 0);
const approx = () => st.items.some((i) => i.ab || i.consult);
const dur = (m) => (m >= 60 ? `${Math.floor(m / 60)} Std.${m % 60 ? ` ${m % 60} Min.` : ''}` : `${m} Min.`);
const sumText = () => `${approx() ? 'ab ' : ''}${total()} €`;
const telOk = (v) => v.replace(/[^\d]/g, '').length >= 6;

function validate(focus) {
  let first = null;
  for (const el of required) {
    let bad = !el.checkValidity() || (el.type !== 'checkbox' && !el.value.trim());
    if (el.name === 'tel' && !bad) bad = !telOk(el.value);
    el.setAttribute('aria-invalid', String(bad));
    errOf(el).hidden = !bad;
    if (bad && !first) first = el;
  }
  if (first && focus) first.focus();
  return !first;
}
for (const el of required) {
  for (const ev of ['input', 'change']) {
    el.addEventListener(ev, () => { if (el.getAttribute('aria-invalid') === 'true') validate(false); });
  }
}

function save() {
  if (!ready) return;
  try {
    const f = { name: form.elements.name.value, tel: form.elements.tel.value, note: form.elements.note.value };
    if (st.step >= 2 || (!st.items.length && !f.name && !f.tel && !f.note)) { sessionStorage.removeItem(KEY); return; }
    sessionStorage.setItem(KEY, JSON.stringify({ v: 2, step: st.step, items: st.items, calc: st.calc, when: [...st.when], f }));
  } catch (e) { console.error(MOD, 'Zwischenspeicher', e); }
}

function render() {
  next.disabled = st.step === 0 && !st.items.length;
  info.innerHTML = '';
  if (st.items.length) {
    const s = document.createElement('span');
    s.className = 'sum';
    s.append('Summe ', Object.assign(document.createElement('b'), { textContent: sumText() }));
    info.append(s, Object.assign(document.createElement('span'), { className: 'meta', textContent: `ca. ${dur(minutes())}` }));
  }
  recapList.innerHTML = '';
  for (const i of st.items) {
    recapList.append(Object.assign(document.createElement('li'), { textContent: `${i.name} · ${i.ab ? 'ab ' : ''}${i.price} €` }));
  }
  recapSum.textContent = sumText();
  card.querySelector('.done-sum strong').textContent = sumText();
  save();
}

function go(n) {
  st.step = n;
  panels.forEach((p) => { p.hidden = Number(p.dataset.step) !== n; });
  stepsLi.forEach((li, i) => li.classList.toggle('on', i <= n));
  back.hidden = n !== 1;
  foot.hidden = n === 2;
  next.innerHTML = n === 1 ? 'Anfrage senden <span class="arr">→</span>' : 'Weiter <span class="arr">→</span>';
  render();
}

function setItems(items, calc) {
  st.items = items;
  st.calc = calc && items.length > 0;
  fromCalc.hidden = !st.calc;
  pick.hidden = st.calc;
  selList.innerHTML = '';
  for (const i of items) {
    const li = document.createElement('li');
    li.append(
      Object.assign(document.createElement('span'), { textContent: i.name }),
      Object.assign(document.createElement('span'), { textContent: `${i.price} €` }),
    );
    selList.append(li);
  }
  render();
}

select.addEventListener('change', () => setItems(select.value ? [JSON.parse(select.value)] : [], false));
window.addEventListener('mittwoch:selection', (e) => {
  if (st.step < 2) { setItems(e.detail.items, true); if (st.step > 0) go(0); }
});

windows.forEach((b) => b.addEventListener('click', () => {
  const w = b.dataset.w;
  st.when.has(w) ? st.when.delete(w) : st.when.add(w);
  b.setAttribute('aria-pressed', String(st.when.has(w)));
  save();
}));

form.addEventListener('input', save);
form.addEventListener('submit', (e) => { e.preventDefault(); next.click(); });

next.addEventListener('click', () => {
  if (st.step === 0) { if (st.items.length) go(1); return; }
  if (!validate(true)) return;
  const name = form.elements.name.value.trim();
  const what = st.items.map((i) => i.name).join(' + ');
  const order = ['Vormittag', 'Mittag', 'Nachmittag'];
  const when = order.filter((w) => st.when.has(w));
  card.querySelector('.done-title').textContent = 'Ihre Anfrage ist da.';
  card.querySelector('.summary').textContent =
    `${name}, ${what} (ca. ${dur(minutes())}). ` +
    (when.length ? `Wunschzeit: ${when.map((w) => w.toLowerCase() + 's').join(' oder ')}. ` : '') +
    'Wir rufen Sie innerhalb eines Werktags an und machen den Termin mit Ihnen fest.';
  go(2);
});
back.addEventListener('click', () => go(0));

card.querySelector('.restart').addEventListener('click', () => {
  try { sessionStorage.removeItem(KEY); } catch (e) { console.error(MOD, 'Zwischenspeicher', e); }
  setItems([], false);
  select.value = '';
  form.reset();
  required.forEach((el) => { el.removeAttribute('aria-invalid'); errOf(el).hidden = true; });
  st.when.clear();
  windows.forEach((b) => b.setAttribute('aria-pressed', 'false'));
  go(0);
});

const pre = window.__mittwochSelection;
if (pre?.items?.length) setItems(pre.items, true);

let start = 0;
try {
  const raw = sessionStorage.getItem(KEY);
  const d = raw && !pre?.items?.length ? JSON.parse(raw) : null;
  if (d && d.v === 2) {
    if (Array.isArray(d.items) && d.items.length) {
      setItems(d.items, !!d.calc);
      if (!d.calc) select.value = JSON.stringify(d.items[0]);
    }
    for (const k of ['name', 'tel', 'note']) if (d.f?.[k]) form.elements[k].value = d.f[k];
    for (const w of d.when || []) st.when.add(w);
    windows.forEach((b) => b.setAttribute('aria-pressed', String(st.when.has(b.dataset.w))));
    start = st.items.length ? Math.min(Number(d.step) || 0, 1) : 0;
  }
} catch (e) { console.error(MOD, 'Wiederherstellen', e); }
ready = true;
go(start);
