// Прокрутка → высота. От высоты зависят сцена, лента альтиметра, приборы и видимость станций.
import film from '../data/film.json';
import { APEX, altAt, altFilm, horizon, pressure, temperature, tplus } from './atmosphere';
import { windowDates } from './windows';

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;
const root = document.documentElement;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

root.classList.add('js');
history.scrollRestoration = 'manual';
if (!location.hash) scrollTo(0, 0);

const ascent = $('#ascent');
const stations = [...document.querySelectorAll<HTMLElement>('.station')];
const N = stations.length - 1;
const kino = document.querySelector<HTMLElement>('#kino'); // Film-Fassung: Stationen liegen ungleichmäßig, Zeit statt Anteil
const AT = kino ? film.at : stations.map((_, i) => i), ENDE = kino ? film.end : N;
const scale = $('#tapeScale');
const odoCols = [...document.querySelectorAll<HTMLElement>('.odo__strip')];
const gTime = $('#gTime'), gTemp = $('#gTemp'), gPress = $('#gPress'), gHor = $('#gHor');
const PX_KM = 130; // пикселей ленты на километр

document.querySelectorAll<HTMLElement>('.tape__km').forEach((e) => { e.style.bottom = `${Number(e.dataset.km) * PX_KM}px`; });
scale.style.height = `${(APEX / 1000) * PX_KM}px`;

let target = 0, alt = 0, p = 0, post = 0, yaw = 0, yawTo = 0, zt = 0, postWeich = 0;

function measure() {
  const r = ascent.getBoundingClientRect();
  const span = r.height - root.clientHeight; // clientHeight, nicht innerHeight: beim Einklappen der Adresszeile sonst ein Sprung im Film
  p = Math.min(1, Math.max(0, -r.top / span)); if (p > 0.9995) p = 1;
  target = kino ? altFilm(zt) : altAt(p);
  post = Math.min(1, Math.max(0, (-r.top - span) / (root.clientHeight * 0.7)));
}

const setText = (el: HTMLElement, v: string) => { if (el.textContent !== v) el.textContent = v; };

// переменные на корне пересчитывают стили всей страницы: писать только при изменении
const vars: Record<string, string> = {};
const setVar = (k: string, v: string) => { if (vars[k] !== v) { vars[k] = v; root.style.setProperty(k, v); } };

// Фильм: на станции снизу (на широком экране слева) выезжает табличка с текстом и отодвигает картинку вверх (вправо). Текст никогда не лежит на картинке и не затемняет её.
let filmAn = false, quer = false, mass: number[] = []; // mass: Höhe der Tafeln (hoch) oder Breite (quer)
const leiste = $('.gauges');
// насколько картинка уезжает вверх на каждой станции, доля высоты таблички: так, чтобы главное в кадре осталось видно целиком
const SCHUB = [0, 0, 0.8, 0.6, 0.75, 0.5, 0.85];
function messen() { if (!filmAn) return; root.style.setProperty('--bar', `${leiste.offsetHeight}px`); mass = stations.map((s) => (quer ? s.offsetWidth : s.offsetHeight)); }
const kopf0 = [...stations[0].querySelectorAll<HTMLElement>('.way, h1')], fuss0 = [...stations[0].querySelectorAll<HTMLElement>('.station__body, .station__act')];
const weichS = (x: number) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
function tafeln() {
  let schub = 0;
  stations.forEach((s, i) => {
    const d = Math.abs(zt - AT[i]);
    if (!i) { // старт: заголовок гаснет в небе, строка и кнопка уходят вниз вместе с землёй, раньше, чем капсула дойдёт до них
      const o = 1 - weichS((d - 0.05) / 0.16), u = 1 - weichS(d / 0.09);
      s.style.visibility = o < 0.02 ? 'hidden' : 'visible'; kopf0.forEach((k) => { k.style.opacity = o.toFixed(3); });
      fuss0.forEach((k) => { k.style.opacity = u.toFixed(3); k.style.visibility = u < 0.02 ? 'hidden' : 'inherit'; if (!still) k.style.transform = `translate3d(0, ${(zt * 900).toFixed(1)}px, 0)`; });
      return;
    }
    let e = 1 - weichS((d - 0.26) / 0.22);
    if (i === N && p >= 0.999) e = 1 - weichS(post * 4.4); // weg, bevor die Überschrift des nächsten Blatts über die Leiste steigt
    s.style.visibility = e < 0.002 ? 'hidden' : 'visible';
    s.style.transform = quer ? `translate3d(${((e - 1) * mass[i]).toFixed(1)}px, 0, 0)` : `translate3d(0, ${((1 - e) * mass[i]).toFixed(1)}px, 0)`;
    schub += e * mass[i] * (quer ? 0.5 : SCHUB[i]);
  });
  kino!.style.transform = quer ? `translate3d(${schub.toFixed(1)}px, 0, 0)` : `translate3d(0, ${(-schub).toFixed(1)}px, 0)`;
}

function paint() {
  // лента и счётчик
  scale.style.transform = `translate3d(0, ${(alt / 1000) * PX_KM}px, 0)`;
  const v = Math.round(alt / 5) / 2; // младший разряд счётчика: десятки метров
  let carry = Math.max(0, (v % 1 - 0.7) / 0.3); // разряд стоит на месте и проворачивается только в конце шага
  for (let k = 0; k < 4; k++) {
    const d = Math.floor(v / 10 ** k) % 10;
    const roll = carry;
    odoCols[3 - k].style.transform = `translate3d(0, ${-(d + roll) * 1.5}em, 0)`;
    carry = d === 9 ? roll : 0;
  }
  const m = Math.round(alt);
  setText(gTime, tplus(m));
  const t = Math.round(temperature(m));
  setText(gTemp, `${t > 0 ? '+' : t < 0 ? '−' : ''}${Math.abs(t)} °C`);
  setText(gPress, `${Math.round(pressure(m))} hPa`);
  setText(gHor, `${Math.round(horizon(m))} km`);

  if (filmAn) tafeln(); else stations.forEach((s, i) => { // станции: видна та, чья высота сейчас в центре
    const d = Math.abs((kino ? zt : p * N) - AT[i]);
    let o = 1 - Math.min(1, Math.max(0, (d - 0.2) / 0.22));
    if (i === N && p >= 0.999) o = Math.max(0, 1 - post * 3); // уходит раньше, чем первый лист доезжает до текста
    s.style.opacity = o.toFixed(3);
    s.style.visibility = o < 0.02 ? 'hidden' : 'visible';
    if (!still) (s.firstElementChild as HTMLElement).style.transform = `translate3d(0, ${((AT[i] - (kino ? zt : p * N)) * 120).toFixed(1)}px, 0)`;
  });
  setVar('--alt', filmAn ? '0' : (alt / APEX).toFixed(4)); setVar('--post', post.toFixed(3));
  root.classList.toggle('is-post', post > 0.5);
}

let prev = performance.now();
function tick(now: number) {
  const dt = Math.min(0.05, (now - prev) / 1000); prev = now;
  const weich = still ? 1 : 1 - Math.exp(-dt * (kino ? 9 : 7));
  if (kino) { zt += (p * ENDE - zt) * weich; if (Math.abs(p * ENDE - zt) < 0.002) zt = p * ENDE; }
  measure();
  postWeich += (post - postWeich) * weich;
  alt = kino ? target : alt + (target - alt) * weich;
  if (Math.abs(target - alt) < 0.5) alt = target;
  yaw += (yawTo - yaw) * (1 - Math.exp(-dt * 6));
  paint();
  requestAnimationFrame(tick);
}
measure(); zt = p * ENDE; measure(); alt = target; postWeich = post; paint();
requestAnimationFrame(tick);

// ── сцена ────────────────────────────────────────────────────────────────────
const canvas = $('#sky') as unknown as HTMLCanvasElement;
let live = false, laeuft = false;
const hoch = matchMedia('(orientation: portrait)');
function buehne() {
  const f = filmAn = !!kino && hoch.matches;
  root.classList.toggle('kino-an', f);
  stations.forEach((s) => { s.style.cssText = ''; (s.firstElementChild as HTMLElement).style.transform = ''; });
  [...kopf0, ...fuss0].forEach((k) => { k.style.cssText = ''; });
  messen();
  if (f) { if (!laeuft) { laeuft = true; import('./kino').then(({ initKino }) => initKino(kino!, () => ({ T: zt, post: Math.min(1, postWeich * 1.9) }), still)).catch((e) => console.error('[kino]', e)); } return; }
  if (live) return; live = true;
  import('./scene').then(({ initScene }) => {
    if (!initScene(canvas, () => ({ alt, yaw, post }), still)) { root.classList.add('no-gl'); canvas.dataset.live = '0'; }
  }).catch(() => { root.classList.add('no-gl'); canvas.dataset.live = '0'; });
}
buehne(); hoch.addEventListener('change', buehne);
addEventListener('resize', messen); document.fonts?.ready.then(messen);

// на потолке: провести пальцем в сторону, чтобы осмотреться
let dragX: number | null = null, dragY = 0, dragYaw = 0;
addEventListener('pointerdown', (e) => { if (p > 0.97 && post < 0.3) { dragX = e.clientX; dragY = e.clientY; dragYaw = yawTo; } });
addEventListener('pointermove', (e) => {
  if (dragX === null) return;
  const dx = e.clientX - dragX;
  if (Math.abs(dx) > Math.abs(e.clientY - dragY)) yawTo = Math.max(-170, Math.min(170, dragYaw - dx * 0.35));
});
const drop = () => { dragX = null; };
addEventListener('pointerup', drop); addEventListener('pointercancel', drop);

// ── план полёта ──────────────────────────────────────────────────────────────
const plan = $('#plan') as unknown as HTMLDialogElement;
$('.plan-open').addEventListener('click', () => plan.showModal());
$('.plan__close').addEventListener('click', () => plan.close());
plan.addEventListener('click', (e) => {
  const a = (e.target as HTMLElement).closest('a');
  if (!a) { if (e.target === plan) plan.close(); return; }
  plan.close();
  if (a.dataset.jump !== undefined) {
    e.preventDefault();
    const top = ascent.getBoundingClientRect().top + scrollY;
    scrollTo({ top: top + (AT[Number(a.dataset.jump)] / ENDE) * (ascent.offsetHeight - root.clientHeight), behavior: still ? 'auto' : 'smooth' });
  }
});

// ── «Sechs Stunden»: сцена стоит на месте, палец ведёт точку по кривой высоты, этапы сменяют друг друга ──
const lauf = $('.fahrt__lauf'), etappen = [...document.querySelectorAll<HTMLElement>('.fahrt__etappen li')], fBilder = [...document.querySelectorAll<HTMLImageElement>('.fahrt__bilder img')];
const kurve = $('.fahrt__kurve') as unknown as SVGSVGElement, PUNKTE = JSON.parse(kurve.dataset.punkte!) as { t: number; alt: number }[];
const fPunkt = document.getElementById('fPunkt')!, fWeg = document.getElementById('fWeg')!, fZeit = $('#fZeit'), fHoehe = $('#fHoehe');
const px = PUNKTE.map((q) => [6 + q.t / 338 * 328, 66 - q.alt / APEX * 58]), weg = [0]; for (let i = 1; i < px.length; i++) weg[i] = weg[i - 1] + Math.hypot(px[i][0] - px[i - 1][0], px[i][1] - px[i - 1][1]);
const zahl = new Intl.NumberFormat(document.documentElement.lang === 'en' ? 'en-GB' : 'de-DE');
let fq = -1;
function fahrt() {
  const r = lauf.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
  const q = Math.min(1, Math.max(0, -r.top / (r.height - root.clientHeight))) * (etappen.length - 1);
  if (Math.abs(q - fq) < 0.001) return; fq = q;
  const i = Math.min(PUNKTE.length - 2, Math.floor(q)), f = Math.min(1, Math.max(0, (q - i - 0.12) / 0.76)), A = PUNKTE[i], B = PUNKTE[i + 1], zeit = A.t + (B.t - A.t) * f, h = A.alt + (B.alt - A.alt) * f;
  fPunkt.setAttribute('cx', (px[i][0] + (px[i + 1][0] - px[i][0]) * f).toFixed(1)); fPunkt.setAttribute('cy', (px[i][1] + (px[i + 1][1] - px[i][1]) * f).toFixed(1));
  fWeg.style.strokeDashoffset = (1 - (weg[i] + (weg[i + 1] - weg[i]) * f) / weg[weg.length - 1]).toFixed(4);
  setText(fZeit, `T+${Math.floor(zeit / 60)}:${String(Math.floor(zeit % 60)).padStart(2, '0')}`); setText(fHoehe, `${zahl.format(Math.round(h / 50) * 50)} m`);
  const an = Math.min(etappen.length - 1, Math.floor(q + 0.3)); // картинка этапа приходит чуть раньше его точки на кривой
  fBilder.forEach((b, k) => { b.classList.toggle('an', k === an); if (Math.abs(k - an) <= 1) b.loading = 'eager'; }); etappen.forEach((e, k) => e.classList.toggle('an', k === an));
}
addEventListener('scroll', fahrt, { passive: true }); addEventListener('resize', () => { fq = -1; fahrt(); }); fahrt();

// ── бронирование ─────────────────────────────────────────────────────────────
const form = $('#book') as unknown as HTMLFormElement;
const SEAT = Number(form.dataset.seat), CAPSULE = Number(form.dataset.capsule);
const KEY = `form:${location.pathname}:book`;
const windows = [...form.querySelectorAll<HTMLInputElement>('input[name=window]')];
const seats = [...form.querySelectorAll<HTMLInputElement>('input[name=seat]')];
const T = JSON.parse(form.dataset.t!) as Record<string, string>;
const eur = (n: number) => (T.lang === 'en' ? `€${n.toLocaleString(T.locale)}` : `${n.toLocaleString(T.locale)}\u00a0€`);
const seatsText = (n: number) => (n === seats.length ? T.whole : n === 1 ? T.seat1 : T.seatN.replace('{n}', String(n)));
const picked = () => windows.find((w) => w.checked);
const chosen = () => seats.filter((s) => s.checked).map((s) => s.value);
const total = (n: number) => (n === seats.length ? CAPSULE : n * SEAT);

// Startfenster vom heutigen Tag aus neu berechnen (die Seite kann Monate alt sein): Datum, Sonnenaufgang, Startzeit
(() => {
  const fmt = new Intl.DateTimeFormat(T.locale, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
  const ds = windowDates(new Date(), windows.length);
  windows.forEach((w, i) => {
    const d = ds[i]; if (!d) return;
    const [h, m] = d.sunrise.split(':').map(Number); const x = h * 60 + m - 25;
    const lift = `${String(Math.floor(x / 60)).padStart(2, '0')}:${String(x % 60).padStart(2, '0')}`;
    const label = fmt.format(new Date(`${d.date}T00:00:00Z`));
    w.dataset.label = label; w.dataset.liftoff = lift;
    const box = w.closest('label');
    const dateEl = box?.querySelector('.dawn__date'), metaEl = box?.querySelector('.dawn__meta');
    if (dateEl) dateEl.textContent = label;
    if (metaEl) metaEl.textContent = T.meta.replace('{liftoff}', lift).replace('{sunrise}', d.sunrise);
  });
  const frei = windows.find((w) => !w.disabled); if (frei) $('#heimDatum').textContent = frei.dataset.label!;
})();

function applyWindow() {
  const w = picked();
  const taken = w ? w.dataset.taken!.split(',').filter(Boolean) : null;
  seats.forEach((s) => {
    const off = !taken || taken.includes(s.value);
    s.disabled = off; if (off) s.checked = false;
    s.parentElement!.classList.toggle('seat--taken', !!taken && taken.includes(s.value));
  });
  setText($('#cabinHelp'), w ? T.help1.replace('{label}', w.dataset.label!) : T.help0);
}

function summary() {
  const w = picked(), n = chosen().length;
  setText($('#sumWhat'), n && w ? `${seatsText(n)} · ${w.dataset.label}` : w ? T.noSeats : T.noWindow);
  setText($('#sumTotal'), eur(total(n)));
}

function save() {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ w: picked()?.value, s: chosen(), name: (form.elements.namedItem('name') as HTMLInputElement).value, email: (form.elements.namedItem('email') as HTMLInputElement).value, tel: (form.elements.namedItem('tel') as HTMLInputElement).value }));
  } catch { /* хранилище недоступно: форма работает без автосохранения */ }
}
function restore() {
  try {
    const d = JSON.parse(sessionStorage.getItem(KEY) || 'null'); if (!d) return;
    const w = windows.find((x) => x.value === d.w && !x.disabled); if (w) w.checked = true;
    applyWindow();
    seats.forEach((s) => { if (!s.disabled && d.s?.includes(s.value)) s.checked = true; });
    (form.elements.namedItem('name') as HTMLInputElement).value = d.name || '';
    (form.elements.namedItem('email') as HTMLInputElement).value = d.email || '';
    (form.elements.namedItem('tel') as HTMLInputElement).value = d.tel || '';
  } catch { /* повреждённая запись: начинаем с пустой формы */ }
}

const fail = (id: string, bad: boolean, field?: HTMLElement) => { $(id).hidden = !bad; field?.setAttribute('aria-invalid', String(bad)); return bad; };

form.addEventListener('change', (e) => {
  if ((e.target as HTMLInputElement).name === 'window') { applyWindow(); fail('#errWindow', false); }
  if ((e.target as HTMLInputElement).name === 'seat') fail('#errSeat', false);
  summary(); save();
});
form.addEventListener('input', save);
form.addEventListener('submit', (e) => {
  e.preventDefault();
  const name = form.elements.namedItem('name') as HTMLInputElement, mail = form.elements.namedItem('email') as HTMLInputElement, ok = form.elements.namedItem('consent') as HTMLInputElement;
  const w = picked(), s = chosen();
  const bad = [
    fail('#errWindow', !w) && windows.find((x) => !x.disabled),
    fail('#errSeat', !!w && !s.length) && seats.find((x) => !x.disabled),
    fail('#errName', name.value.trim().length < 3, name) && name,
    fail('#errMail', !/^\S+@\S+\.\S+$/.test(mail.value.trim()), mail) && mail,
    fail('#errOk', !ok.checked, ok) && ok,
  ].find(Boolean);
  if (bad) { (bad as HTMLElement).focus(); (bad as HTMLElement).scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' }); return; }
  setText($('#pName'), name.value.trim());
  setText($('#pDate'), w!.dataset.label!); setText($('#pLift'), w!.dataset.liftoff!);
  setText($('#pSeats'), s.length === seats.length ? T.whole : s.join(', '));
  setText($('#pTotal'), eur(total(s.length)));
  try { sessionStorage.removeItem(KEY); } catch { /* нечего очищать */ }
  form.hidden = true; const pass = $('#pass'); pass.hidden = false; pass.focus(); pass.scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' });
});
$('#again').addEventListener('click', () => { form.reset(); applyWindow(); summary(); $('#pass').hidden = true; form.hidden = false; form.scrollIntoView({ block: 'start' }); });

// вид из окна выбранного кресла, прямо под планом: страница не двигается
const blick = $('#blick'), blickBox = $('.blick__bild'), blickText = $('#blickText'); let blickN = 0;
async function zeigeBlick(n: number) {
  if (n === blickN) return; blickN = n; setText(blickText, blick.dataset.text!.replace('{n}', String(n)));
  const im = new Image(); im.src = `${blick.dataset.base}${n}.webp`; im.alt = blickBox.querySelector('img')!.alt; im.width = 1080; im.height = 720;
  try { await im.decode(); } catch (e) { console.error('[blick]', n, e); return; }
  if (n !== blickN) return;
  im.className = 'neu'; blickBox.append(im); requestAnimationFrame(() => requestAnimationFrame(() => im.classList.remove('neu')));
  setTimeout(() => { while (blickBox.children.length > 1 && blickBox.lastElementChild === im) blickBox.firstElementChild!.remove(); }, 500);
}
document.querySelectorAll<HTMLElement>('.seat').forEach((l) => l.addEventListener('click', () => zeigeBlick(Number(l.dataset.blick))));

restore(); applyWindow(); summary(); { const e = chosen()[0]; if (e) zeigeBlick(Number(e)); }
