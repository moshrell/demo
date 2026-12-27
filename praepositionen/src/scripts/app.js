import { VERBS } from '../data/verbs.js';
import { T, LANGS, MI } from '../data/i18n.js';
import { tr } from '../data/tr.js';

const PREPS = ['auf', 'über', 'für', 'an', 'um', 'in', 'gegen'];
const KEY = 'praepositionen-v1';
const app = document.getElementById('app');
let S = { lang: 'en', v: {}, rounds: {} };
try { S = { ...S, ...JSON.parse(localStorage.getItem(KEY)) }; } catch {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch {} };

const id = (i) => VERBS[i][0] + ':' + VERBS[i][1];
const stat = (i) => (S.v[id(i)] ||= { s: 0, w: 0, n: 0 });
const all = VERBS.map((_, i) => i);
const learned = () => all.filter((i) => stat(i).s >= 2).length;
const wrongList = () => all.filter((i) => stat(i).w);
const shuffle = (a) => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const t = (k) => T[S.lang][k];
const meaning = (i) => VERBS[i][2][MI[S.lang]];
const de = (x) => `<span lang="de" dir="ltr">${x}</span>`;
const pairName = (i) => `${VERBS[i][0]} ${VERBS[i][1].replace(',', ' / ')}`;
const sentence = (i, k) => { const [text, one] = VERBS[i][3][k % VERBS[i][3].length].split('|'); return { text, ok: (one || VERBS[i][1]).split(',') }; };
const sameVerb = (i) => all.filter((j) => VERBS[j][0] === VERBS[i][0]);
const options = (idx) => [...new Set(idx.flatMap((i) => VERBS[i][1].split(',')))];
const esc = (x) => String(x).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// Пары, где один глагол берёт разные предлоги (смысл решает)
const GROUPS = [['sich freuen'], ['kämpfen'], ['sich engagieren'], ['(sich) streiten'], ['sich entscheiden'], ['sorgen', 'sich sorgen'], ['halten', 'sich halten']]
  .map((names) => all.filter((i) => names.includes(VERBS[i][0])));

// По два случайных предложения на группу (ответы могут совпасть), вперемешку, соседние из разных групп
function pairItems() {
  const items = GROUPS.flatMap((g, n) => shuffle(g.flatMap((i) => VERBS[i][3].map((_, k) => ({ i, k })))).slice(0, 2)
    .map((x) => ({ ...x, g: n, opts: options(g) })));
  let out = shuffle(items);
  for (let tries = 0; tries < 200 && out.some((x, j) => j && x.g === out[j - 1].g); tries++) out = shuffle(items);
  return out;
}

function build(mode) {
  // сначала ошибки и незнакомое
  const ranked = shuffle(all).sort((a, b) => (stat(b).w - stat(a).w) || (stat(a).s - stat(b).s));
  let items = [];
  if (mode === 'fill') items = shuffle(ranked.slice(0, 10)).map((i) => ({ i, k: stat(i).n, type: stat(i).s >= 1 }));
  if (mode === 'mistakes') items = shuffle(wrongList()).slice(0, 10).map((i) => ({ i, k: stat(i).n, type: stat(i).s >= 1 }));
  if (mode === 'sort') items = shuffle(ranked.filter((i, n) => ranked.findIndex((j) => VERBS[j][0] === VERBS[i][0]) === n).slice(0, 10)).map((i) => ({ i, sel: [] }));
  if (mode === 'test') items = shuffle(all).slice(0, 20).map((i) => ({ i, k: Math.floor(Math.random() * 3), type: true }));
  if (mode === 'pairs') items = pairItems();
  return { items, pos: 0 };
}

const accepted = (mode, item) => (mode === 'sort' ? options(sameVerb(item.i)) : sentence(item.i, item.k).ok);
const norm = (x) => x.trim().toLowerCase();
const loose = (x) => norm(x).replace(/ue/g, 'ü').replace(/^uber$/, 'über').replace(/^fur$/, 'für');

function answer(mode, value) {
  const round = S.rounds[mode], item = round.items[round.pos];
  if (!item || item.a) return;
  const good = accepted(mode, item);
  let given, ok;
  if (Array.isArray(value)) {
    if (!value.length) return;
    given = value;
    ok = value.length === good.length && value.every((v) => good.includes(v));
  } else {
    if (!norm(value)) return;
    given = [norm(value)];
    ok = good.includes(loose(value)) && !(mode === 'sort' && good.length > 1);
  }
  for (const j of mode === 'sort' ? sameVerb(item.i) : [item.i]) {
    const st = stat(j);
    st.n++;
    if (ok) { st.s++; if (st.s >= 2) st.w = 0; } else { st.s = 0; st.w = 1; }
  }
  item.a = { v: given, ok };
  if (mode === 'test') round.pos++;
  save(); render();
}

const head = (right = '') => `<div class="row"><a class="back" href="#">${S.lang === 'ar' ? '→' : '←'} ${t('back')}</a><span class="muted">${right}</span></div>`;
const filled = (text, word) => text.replace('_', `<span class="gap">${word}</span>`);

function report(mode, round) {
  const done = round.items.filter((x) => x.a);
  const rows = done.map((x) => {
    const good = accepted(mode, x);
    const what = mode === 'sort'
      ? `<b>${de(VERBS[x.i][0])}</b><br><span class="muted">${sameVerb(x.i).map(meaning).join('; ')}</span>`
      : `<span lang="de" dir="ltr" class="de">${filled(sentence(x.i, x.k).text, good.join(' / '))}</span><br><span class="muted">${tr(x.i, x.k, S.lang)}</span>`;
    return `<li class="res ${x.a.ok ? 'yes' : 'no'}"><i aria-hidden="true">${x.a.ok ? '✓' : '✗'}</i><div>${what}<p>${t('yours')}: <b>${de(esc(x.a.v.join(', ')))}</b>${x.a.ok ? '' : `<br>${t('correct')}: <b>${de(good.join(', '))}</b>`}</p></div></li>`;
  }).join('');
  return `${head(t(mode))}<h1>${t('done')}</h1><p class="card">${t('score')}: <b>${done.filter((x) => x.a.ok).length} ${t('of')} ${done.length}</b></p>
  <ul class="card">${rows}</ul><button class="btn" data-restart>${t('again')}</button>`;
}

function home() {
  const n = learned();
  const mode = (href, name, desc, cls = '') => `<a class="mode ${cls}" href="#${href}"><b>${name}</b><span>${desc}</span></a>`;
  return `<div class="lang"><button type="button" id="langbtn" aria-haspopup="listbox" aria-expanded="false" aria-label="${t('language')}"><span>${LANGS.find(([c]) => c === S.lang)[1]}</span><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
  <ul id="langlist" role="listbox" aria-label="${t('language')}" hidden>${LANGS.map(([c, l]) => `<li role="option" tabindex="0" data-lang="${c}" lang="${c}" aria-selected="${c === S.lang}">${l}</li>`).join('')}</ul></div>
  <h1>${t('title')}</h1>
  <p class="muted">${t('sub')} · ${t('learned')}: ${n}</p>
  <div class="bar"><i style="width:${(n / VERBS.length) * 100}%"></i></div>
  ${mode('fill', t('fill'), t('fillD'), 'main')}${mode('pairs', t('pairs'), t('pairsD'))}${mode('sort', t('sort'), t('sortD'))}${mode('test', t('test'), t('testD'))}${mode('mistakes', `${t('mistakes')} · ${wrongList().length}`, t('mistakesD'))}
  <a class="btn ghost" href="#list">${t('list')}</a>`;
}

function exercise(mode) {
  let round = S.rounds[mode];
  if (!round || !round.items.length) { round = S.rounds[mode] = build(mode); save(); }
  if (!round.items.length) return `${head()}<h1>${t(mode)}</h1><p class="card">${t('none')}</p>`;
  if (round.pos >= round.items.length) return report(mode, round);

  const item = round.items[round.pos], i = item.i, a = item.a, done = !!a;
  const good = accepted(mode, item);
  const multi = mode === 'sort' && good.length > 1;
  let top;
  if (mode === 'sort') top = `<div class="card verb">${de(VERBS[i][0])}</div><p class="muted center">${multi ? t('several') : t('one')}</p>`;
  else {
    const word = !done ? '&nbsp;' : a.ok ? loose(a.v[0]) : good[0];
    top = `<div class="card sentence" lang="de" dir="ltr">${filled(sentence(i, item.k).text, word)}</div>`;
    if (mode !== 'test') top += `<p class="muted center">${de(VERBS[i][0])}${mode === 'pairs' ? '' : ' · ' + meaning(i)}</p>`;
  }
  let input;
  if (item.type) {
    input = `<form id="f" autocomplete="off"><label class="muted center" for="in">${t('type')}</label><input type="text" id="in" lang="de" dir="ltr" autocapitalize="none" autocorrect="off" spellcheck="false" value="${done ? esc(a.v[0]) : ''}" ${done ? `readonly class="${a.ok ? 'ok' : 'bad'}"` : ''}><button class="btn" ${done ? 'hidden' : ''}>${mode === 'test' ? t('next') : t('check')}</button></form>`;
  } else {
    const opts = item.opts || PREPS;
    const cls = (p) => (done ? (good.includes(p) && (mode === 'sort' || a.v.includes(p) || !a.ok) ? 'ok' : a.v.includes(p) ? 'bad' : '') : (item.sel || []).includes(p) ? 'sel' : '');
    input = `<div class="grid ${opts.length === 2 ? 'two' : ''}" lang="de" dir="ltr">${opts.map((p) => `<button class="opt ${cls(p)}" data-a="${p}" ${multi && !done ? `aria-pressed="${item.sel.includes(p)}"` : ''} ${done ? 'disabled' : ''}>${p}</button>`).join('')}</div>`;
    if (multi && !done) input += `<button class="btn" data-check ${item.sel.length ? '' : 'disabled'}>${t('check')}</button>`;
  }
  let fb = '';
  if (done) {
    const um = a.ok && mode !== 'sort' && !good.includes(a.v[0]) ? `<p>${t('umlaut')}: ${de(loose(a.v[0]))}</p>` : '';
    const both = mode !== 'sort' && good.length > 1 ? `<p>${t('both')}: ${de(good.join(' / '))}</p>` : '';
    const text = mode === 'sort' ? sameVerb(i).map((j) => `<p>${de(pairName(j))}: ${meaning(j)}</p>`).join('') : `<p class="full">${tr(i, item.k, S.lang)}</p><p class="muted">${de(pairName(i))}</p>`;
    fb = `<div class="note ${a.ok ? 'ok' : 'bad'}" role="status"><b>${a.ok ? t('right') : t('wrong')}.</b>${text}${both}${um}</div>`;
  }
  let nav = '';
  if (mode !== 'test') {
    const prev = round.pos > 0 ? `<button class="btn ghost" data-prev>${t('prev')}</button>` : '';
    const next = done ? `<button class="btn" data-next>${t('next')}</button>` : '';
    if (prev || next) nav = `<div class="nav">${prev}${next}</div>`;
  }
  return `${head(`${t(mode)} · ${round.pos + 1} ${t('of')} ${round.items.length}`)}${top}${input}${fb}${nav}`;
}

let filter = '';
function list() {
  const rows = all.filter((i) => !filter || VERBS[i][1].split(',').includes(filter));
  return `${head(`${learned()} / ${VERBS.length}`)}<h1>${t('list')}</h1>
  <div class="chips">${['', ...PREPS].map((p) => `<button data-filter="${p}" aria-pressed="${p === filter}">${p || t('all')}</button>`).join('')}</div>
  <ul class="card">${rows.map((i) => `<li><b>${de(pairName(i))}</b><br><span class="muted">${meaning(i)}</span></li>`).join('')}</ul>`;
}

const route = () => location.hash.slice(1);
const MODES = ['fill', 'pairs', 'sort', 'test', 'mistakes'];
function render() {
  const r = route();
  document.documentElement.lang = S.lang;
  document.documentElement.dir = S.lang === 'ar' ? 'rtl' : 'ltr';
  document.title = t('title');
  app.innerHTML = MODES.includes(r) ? exercise(r) : r === 'list' ? list() : home();
}

function langMenu(open) {
  const b = document.getElementById('langbtn'), l = document.getElementById('langlist');
  if (!b) return;
  l.hidden = !open;
  b.setAttribute('aria-expanded', String(open));
  if (open) l.querySelector('[aria-selected=true]').focus({ preventScroll: true });
}
function setLang(code) { S.lang = code; save(); render(); document.getElementById('langbtn')?.focus({ preventScroll: true }); }

document.addEventListener('click', (e) => { if (!e.target.closest('.lang')) langMenu(false); });
document.addEventListener('keydown', (e) => {
  const o = e.target.closest?.('[data-lang]');
  if (e.key === 'Escape') { langMenu(false); return; }
  if (!o) return;
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setLang(o.dataset.lang); }
  if (e.key === 'ArrowDown') { e.preventDefault(); o.nextElementSibling?.focus(); }
  if (e.key === 'ArrowUp') { e.preventDefault(); o.previousElementSibling?.focus(); }
});

app.addEventListener('click', (e) => {
  const o = e.target.closest('[data-lang]');
  if (o) { setLang(o.dataset.lang); return; }
  const b = e.target.closest('button');
  if (!b) return;
  const r = route();
  if (b.id === 'langbtn') langMenu(b.getAttribute('aria-expanded') !== 'true');
  else if (b.dataset.a) {
    const item = S.rounds[r].items[S.rounds[r].pos];
    if (r === 'sort' && accepted(r, item).length > 1) {
      item.sel = item.sel.includes(b.dataset.a) ? item.sel.filter((p) => p !== b.dataset.a) : [...item.sel, b.dataset.a];
      save(); render();
    } else answer(r, b.dataset.a);
  }
  else if ('check' in b.dataset) answer(r, S.rounds[r].items[S.rounds[r].pos].sel);
  else if ('next' in b.dataset || 'prev' in b.dataset) {
    S.rounds[r].pos += 'next' in b.dataset ? 1 : -1; save(); render();
    if (S.rounds[r].pos >= S.rounds[r].items.length) scrollTo(0, 0);
  }
  else if ('restart' in b.dataset) { delete S.rounds[r]; render(); scrollTo(0, 0); }
  else if ('filter' in b.dataset) { filter = b.dataset.filter; render(); }
});
app.addEventListener('submit', (e) => {
  e.preventDefault();
  const r = route();
  answer(r, document.getElementById('in').value);
  if (r === 'test') { const next = document.getElementById('in'); if (next) next.focus(); else scrollTo(0, 0); }
});
addEventListener('hashchange', () => {
  // законченный раунд начинается заново, незаконченный продолжается
  const s = S.rounds[route()];
  if (s && (s.pos >= s.items.length || (s.pos === s.items.length - 1 && s.items[s.pos].a))) delete S.rounds[route()];
  render(); scrollTo(0, 0);
});
delete S.ses;
render();
