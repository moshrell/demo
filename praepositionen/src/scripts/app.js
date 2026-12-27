import { VERBS } from '../data/verbs.js';
import { T, LANGS, MI } from '../data/i18n.js';

const PREPS = ['auf', 'über', 'für', 'an', 'um', 'in', 'gegen'];
const KEY = 'praepositionen-v1';
const app = document.getElementById('app');
let S = { lang: 'en', meaning: true, v: {}, ses: {} };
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

// Пары, где один глагол берёт разные предлоги (смысл решает)
const GROUPS = [['sich freuen'], ['kämpfen'], ['sich engagieren'], ['(sich) streiten'], ['sich entscheiden'], ['sorgen', 'sich sorgen'], ['halten', 'sich halten']]
  .map((names) => all.filter((i) => names.includes(VERBS[i][0])));
const options = (idx) => [...new Set(idx.flatMap((i) => VERBS[i][1].split(',')))];

function build(mode) {
  // сначала ошибки и незнакомое
  const ranked = shuffle(all).sort((a, b) => (stat(b).w - stat(a).w) || (stat(a).s - stat(b).s));
  let items = [];
  if (mode === 'fill') items = shuffle(ranked.slice(0, 10)).map((i) => ({ i, k: stat(i).n, type: stat(i).s >= 1 }));
  if (mode === 'mistakes') items = shuffle(wrongList()).slice(0, 10).map((i) => ({ i, k: stat(i).n, type: stat(i).s >= 1 }));
  if (mode === 'sort') items = ranked.slice(0, 10).map((i) => ({ i }));
  if (mode === 'test') items = shuffle(all).slice(0, 20).map((i) => ({ i, k: Math.floor(Math.random() * 3), type: true }));
  if (mode === 'pairs') items = shuffle(GROUPS).flatMap((g) => {
    const want = options(g);
    const picks = want.map((p) => shuffle(g.flatMap((i) => VERBS[i][3].map((_, k) => ({ i, k })).filter(({ k }) => sentence(i, k).ok.includes(p))))[0]);
    return shuffle(picks).map((x) => ({ ...x, opts: want }));
  });
  return { items, pos: 0, given: null, log: [] };
}

function accepted(i, mode, item) {
  if (mode === 'sort') return options(all.filter((j) => VERBS[j][0] === VERBS[i][0]));
  return sentence(i, item.k).ok;
}
const norm = (x) => x.trim().toLowerCase();
const loose = (x) => norm(x).replace(/ue/g, 'ü').replace(/^uber$/, 'über').replace(/^fur$/, 'für');

function answer(mode, value) {
  const ses = S.ses[mode], item = ses.items[ses.pos];
  if (ses.given !== null || !norm(value)) return;
  const ok = accepted(item.i, mode, item).includes(loose(value));
  const st = stat(item.i);
  st.n++;
  if (ok) { st.s++; if (st.s >= 2) st.w = 0; } else { st.s = 0; st.w = 1; }
  ses.log.push({ i: item.i, ok, value: norm(value) });
  ses.given = norm(value);
  if (mode === 'test') { ses.pos++; ses.given = null; }
  save(); render();
}

const head = (right = '') => `<div class="row"><a class="back" href="#">${S.lang === 'ar' ? '→' : '←'} ${t('back')}</a><span class="muted">${right}</span></div>`;

function home() {
  const n = learned();
  const mode = (href, name, desc, cls = '') => `<a class="mode ${cls}" href="#${href}"><b>${name}</b><span>${desc}</span></a>`;
  return `<div class="row"><select id="lang" aria-label="Language">${LANGS.map(([c, l]) => `<option value="${c}" ${c === S.lang ? 'selected' : ''}>${l}</option>`).join('')}</select></div>
  <h1>${t('title')}</h1>
  <p class="muted">${t('sub')} · ${t('learned')}: ${n}</p>
  <div class="bar"><i style="width:${(n / VERBS.length) * 100}%"></i></div>
  ${mode('fill', t('fill'), t('fillD'), 'main')}${mode('pairs', t('pairs'), t('pairsD'))}${mode('sort', t('sort'), t('sortD'))}${mode('test', t('test'), t('testD'))}${mode('mistakes', `${t('mistakes')} · ${wrongList().length}`, t('mistakesD'))}
  <a class="btn ghost" href="#list">${t('list')}</a>`;
}

function exercise(mode) {
  let ses = S.ses[mode];
  if (!ses || !ses.items.length) { ses = S.ses[mode] = build(mode); save(); }
  const name = t(mode);
  if (!ses.items.length) return `${head()}<h1>${name}</h1><p class="card">${t('none')}</p>`;
  if (ses.pos >= ses.items.length) {
    const good = ses.log.filter((l) => l.ok).length;
    const bad = ses.log.filter((l) => !l.ok);
    return `${head(name)}<h1>${t('done')}</h1><p class="card">${t('score')}: <b>${good} ${t('of')} ${ses.log.length}</b></p>
    ${bad.length ? `<ul class="card">${bad.map((l) => `<li><b>${de(pairName(l.i))}</b><br><span class="muted">${meaning(l.i)}</span></li>`).join('')}</ul>` : ''}
    <button class="btn" data-restart>${t('again')}</button>`;
  }
  const item = ses.items[ses.pos], i = item.i, done = ses.given !== null;
  const ok = done && ses.log.at(-1).ok;
  const good = accepted(i, mode, item);
  const count = `${ses.pos + 1} ${t('of')} ${ses.items.length}`;
  let top;
  if (mode === 'sort') top = `<div class="card verb">${de(VERBS[i][0])}</div>`;
  else {
    const gap = `<span class="gap">${done ? (ok ? (good.includes(loose(ses.given)) ? loose(ses.given) : good[0]) : good[0]) : '&nbsp;'}</span>`;
    top = `<div class="card sentence" lang="de" dir="ltr">${sentence(i, item.k).text.replace('_', gap)}</div>`;
  }
  const hint = (mode === 'fill' || mode === 'mistakes')
    ? `<p class="muted" style="text-align:center;min-height:3em">${de(VERBS[i][0])}${S.meaning ? ' · ' + meaning(i) : ''}</p>` : '';
  let input;
  if (item.type && mode !== 'sort' && mode !== 'pairs') {
    input = `<form id="f" autocomplete="off"><input type="text" id="in" lang="de" dir="ltr" autocapitalize="none" autocorrect="off" spellcheck="false" aria-label="${t('type')}" placeholder="${t('type')}" value="${done ? ses.given : ''}" ${done ? `readonly class="${ok ? 'ok' : 'bad'}"` : ''}><button class="btn" style="margin-top:10px" ${done ? 'hidden' : ''}>${mode === 'test' ? t('next') : t('check')}</button></form>`;
  } else {
    const opts = item.opts || PREPS;
    input = `<div class="grid ${opts.length === 2 ? 'two' : ''}" lang="de" dir="ltr">${opts.map((p) => `<button class="opt ${done && good.includes(p) ? 'ok' : done && ses.given === p ? 'bad' : ''}" data-a="${p}" ${done ? 'disabled' : ''}>${p}</button>`).join('')}</div>`;
  }
  let fb = '';
  if (done) {
    const um = ok && !good.includes(ses.given) ? `<br>${t('umlaut')}: ${de(loose(ses.given))}` : '';
    fb = `<div class="note ${ok ? 'ok' : 'bad'}" role="status"><b>${ok ? t('right') : t('wrong')}.</b> ${de(pairName(i))}<br><span>${meaning(i)}</span>${um}</div><button class="btn" data-next>${t('next')}</button>`;
  }
  const toggle = (mode === 'fill' || mode === 'mistakes') ? `<label class="toggle"><input type="checkbox" id="meaning" ${S.meaning ? 'checked' : ''}>${t('meaning')}</label>` : '';
  return `${head(`${name} · ${count}`)}${top}${hint}${input}${fb}${toggle}`;
}

let filter = '';
function list() {
  const rows = all.filter((i) => !filter || VERBS[i][1].split(',').includes(filter));
  return `${head(`${learned()} / ${VERBS.length}`)}<h1>${t('list')}</h1>
  <div class="chips">${['', ...PREPS].map((p) => `<button data-filter="${p}" aria-pressed="${p === filter}">${p || t('all')}</button>`).join('')}</div>
  <ul class="card">${rows.map((i) => `<li><b>${de(pairName(i))}</b><br><span class="muted">${meaning(i)}</span></li>`).join('')}</ul>
  <button class="btn" id="share">${t('share')}</button><p class="muted" id="shared" style="text-align:center">${t('shareD')}</p>`;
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

app.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  const r = route();
  if (b.dataset.a) answer(r, b.dataset.a);
  else if ('next' in b.dataset) { S.ses[r].pos++; S.ses[r].given = null; save(); render(); }
  else if ('restart' in b.dataset) { delete S.ses[r]; render(); }
  else if ('filter' in b.dataset) { filter = b.dataset.filter; render(); }
  else if (b.id === 'share') {
    const url = location.href.split('#')[0];
    const out = document.getElementById('shared');
    if (navigator.share) navigator.share({ title: t('title'), url }).catch(() => {});
    else navigator.clipboard?.writeText(url).then(() => { out.textContent = t('copied'); }, () => { out.textContent = url; });
  }
});
app.addEventListener('submit', (e) => { e.preventDefault(); answer(route(), document.getElementById('in').value); if (route() === 'test') document.getElementById('in')?.focus(); });
app.addEventListener('change', (e) => {
  if (e.target.id === 'lang') { S.lang = e.target.value; save(); render(); }
  if (e.target.id === 'meaning') { S.meaning = e.target.checked; save(); render(); }
});
addEventListener('hashchange', () => {
  // законченный раунд начинается заново, незаконченный продолжается
  const s = S.ses[route()];
  if (s && s.pos + (s.given !== null ? 1 : 0) >= s.items.length) delete S.ses[route()];
  render(); scrollTo(0, 0);
});
render();
