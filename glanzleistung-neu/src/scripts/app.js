// Glanzleistung: Box (Demo). Ein Bildschirm, der eine Werkstatt ist:
// Film → Box (Auto, müde) → Kamera fährt zu Leistung oder Station → Auftrag. Was man wählt, bleibt am Auto sichtbar.
// Alle Bilder sind Renders aus _blender/bay-film/v5. Zwei Bühnen: Handy hochkant (m/) und Desktop/Tablet quer (d/). Kein Framework.
import site from '../data/site.json';
import data from '../data/services.json';
import content from '../data/content.json';
import media from '../data/media.json';
import anker from '../data/anker.json'; // aus _blender/bay-film/v5/anker.py: derselbe 3D-Punkt in Box und Nahaufnahme
import { parseCode } from './quersteher/code.js';

const DESK_Q = '(min-width: 640px) and (min-aspect-ratio: 5/4)'; // Querformat (auch Handy quer) = Desktop-Bühne
const G = { desk: false };
let M = media.m, W = M.W, H = M.H;
const MEDIA = import.meta.env.BASE_URL + 'media/';
const mdir = () => MEDIA + (G.desk ? 'd/' : 'm/');
function setMode(desk) {
  G.desk = desk; M = desk ? media.d : media.m; W = M.W; H = M.H;
  document.documentElement.classList.toggle('desk', desk);
}
setMode(matchMedia(DESK_Q).matches);
const STATE_KEY = 'gl:state:v5';
const FORM_KEY = 'form:gl-auftrag';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const fmt = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const euro = (n) => fmt.format(n);
const priceFor = (base, mult) => Math.ceil((base * mult) / 10) * 10 - 1;
const svcById = Object.fromEntries(data.services.map((s) => [s.id, s]));
const clsById = Object.fromEntries(data.classes.map((c) => [c.id, c]));
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const store = {
  get(k) { try { return JSON.parse(sessionStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) { console.error('[glanzleistung]', e); } },
  del(k) { try { sessionStorage.removeItem(k); } catch (e) { console.error('[glanzleistung]', e); } },
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const loadImg = (img) => (img.complete && img.naturalWidth ? Promise.resolve() : img.decode().catch(() => new Promise((r) => { img.onload = r; img.onerror = r; })));

/* ================= Zustand ================= */
const fresh = () => ({ v: 2, vehicles: [{ id: 1, cls: null, items: {} }], active: 0, code: null });
let state = store.get(STATE_KEY);
if (!state || state.v !== 2 || !Array.isArray(state.vehicles) || !state.vehicles.length) state = fresh();
const save = () => store.set(STATE_KEY, state);
const veh = () => state.vehicles[state.active];
const folieSvc = svcById.folie;
const colorById = (id) => folieSvc.colors.find((c) => c.id === id);

function lineItems(v) {
  const mult = clsById[v.cls]?.mult ?? 1;
  const out = [];
  for (const [sid, sel] of Object.entries(v.items)) {
    const s = svcById[sid]; if (!s) continue;
    const lvl = s.levels.find((l) => l.id === sel.level) ?? s.levels[0];
    let price = priceFor(lvl.base, mult);
    const label = s.levels.length > 1 ? `${s.name}: ${lvl.name}` : s.name;
    const extra = [];
    if (sid === 'folie' && sel.color) {
      const c = colorById(sel.color);
      if (c) { extra.push(`${c.name}${sel.finish ? `, ${sel.finish}` : ''}`); if (c.special) price = Math.ceil((price * (1 + s.specialSurcharge)) / 10) * 10 - 1; }
    }
    if (s.options && sel.opt) extra.push(`${s.options.label}: ${sel.opt}`);
    out.push({ sid, label, extra: extra.join(' · '), price, dur: lvl.dur, points: lvl.points });
    for (const aid of sel.addons ?? []) {
      const a = (s.addons ?? []).find((x) => x.id === aid);
      if (a) out.push({ sid, label: `+ ${a.name}`, extra: '', price: priceFor(a.base, mult), dur: a.dur, points: 0 });
    }
  }
  return out;
}
// Aktionscode: fester Code (site.discount.code) oder Spiel-Code „QS-…“ aus der Quersteher-Challenge
const normCode = (t) => String(t ?? '').trim().toUpperCase().replace(/\s+/g, '');
function resolveCode(raw) {
  const n = normCode(raw); if (!n) return null;
  if (n === site.discount.code) return { code: n, kind: 'aktion' };
  const g = parseCode(n);
  return g ? { code: g.code, kind: 'spiel', seconds: g.seconds } : null;
}
function totals() {
  let sum = 0, discount = 0;
  const d = site.discount;
  const codeOk = !!resolveCode(state.code);
  for (const v of state.vehicles) for (const li of lineItems(v)) {
    sum += li.price;
    if (codeOk && !d.exclude.includes(li.sid)) discount += li.price * d.percent / 100;
  }
  discount = Math.round(discount);
  return { sum, discount, total: sum - discount, count: state.vehicles.reduce((n, v) => n + Object.keys(v.items).length, 0) };
}

/* ================= HUD ================= */
let shownSum = 0, sumAnim = 0;
function renderHud(animate = true) {
  const t = totals();
  if (t.count && !$('[data-done]').hidden) { neuerAuftrag(); $('[data-last]').hidden = false; }
  const target = t.total;
  cancelAnimationFrame(sumAnim);
  const el = $('[data-sum]');
  if (!animate || reduced()) { shownSum = target; el.textContent = euro(target); }
  else {
    const from = shownSum, t0 = performance.now();
    const step = (now) => {
      const p = Math.min(1, (now - t0) / 500); const e = 1 - Math.pow(1 - p, 3);
      shownSum = Math.round(from + (target - from) * e); el.textContent = euro(shownSum);
      if (p < 1) sumAnim = requestAnimationFrame(step);
    };
    sumAnim = requestAnimationFrame(step);
  }
  for (const m of $$('[data-sum-mirror]')) m.textContent = euro(target);
  for (const b of $$('[data-set-cls]')) { const on = b.dataset.setCls === veh().cls; b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', String(on)); }
  const gt = $('[data-glanz-text]');
  gt.textContent = 'Termin anfragen ›';
  for (const b of $$('[data-count]')) { b.textContent = t.count || ''; b.hidden = !t.count; }
  const v = veh();
  const c = clsById[v.cls];
  const multi = state.vehicles.length > 1 ? `${state.active + 1}/${state.vehicles.length} · ` : '';
  $('[data-car-label]').textContent = multi + (c ? c.short : 'Klasse?');
  for (const b of $$('[data-rail]')) b.classList.toggle('is-done', !!v.items[b.dataset.rail]);
  for (const b of $$('[data-hs]')) b.classList.toggle('is-done', !!v.items[b.dataset.hs]);
  const mult = c?.mult ?? 1;
  for (const s of data.services) {
    const from = Math.min(...s.levels.filter((l) => !l.onRequest).map((l) => priceFor(l.base, mult)));
    for (const pe of $$(`[data-from="${s.id}"]`)) pe.textContent = `ab ${euro(from)}`;
    const st = $(`[data-state="${s.id}"]`); if (st) st.textContent = v.items[s.id] ? 'Eingebaut' : '';
  }
  renderBon();
  // Was der Besucher gerade wissen muss: am Anfang die Idee, am Ende der nächste Schritt
  const it = v.items; const glanz = (it.lack || it.folie) && it.felgen && it.innenraum;
  $('[data-tipp]').textContent = glanz ? 'Dein Auto glänzt wieder. Fehlt nur noch der Termin.' : Object.keys(it).length ? '' : 'Dein Auto kommt müde an. Such aus, was wir machen, du siehst es sofort.';
}

/* ================= Toast / Tipp ================= */
let toastT = 0;
function toast(text, action) {
  const el = $('[data-toast]');
  el.innerHTML = '';
  el.append(document.createTextNode(text));
  if (action) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'toast__btn'; b.textContent = action.label;
    b.addEventListener('click', () => { hideToast(); action.run(); });
    el.append(b);
  }
  el.classList.add('is-on');
  clearTimeout(toastT); toastT = setTimeout(hideToast, action ? 7000 : 3200);
}
function hideToast() { $('[data-toast]').classList.remove('is-on'); }

/* ================= Perspektive: Inhalte auf Requisiten ================= */
// Homographie: Rechteck (0,0,w,h) → vier Ecken (TL, TR, BR, BL) als CSS matrix3d
function quadMatrix(w, h, q) {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q;
  const dx1 = x1 - x2, dx2 = x3 - x2, dy1 = y1 - y2, dy2 = y3 - y2;
  const sx = x0 - x1 + x2 - x3, sy = y0 - y1 + y2 - y3;
  const den = dx1 * dy2 - dx2 * dy1;
  const g = (sx * dy2 - dx2 * sy) / den, hh = (dx1 * sy - sx * dy1) / den;
  const a = x1 - x0 + g * x1, b = x3 - x0 + hh * x3, c = x0;
  const d = y1 - y0 + g * y1, e = y3 - y0 + hh * y3, f = y0;
  // Einheitsquadrat → Quad; davor Skalierung 1/w, 1/h
  const m = [a / w, d / w, 0, g / w, b / h, e / h, 0, hh / h, 0, 0, 1, 0, c, f, 0, 1];
  return `matrix3d(${m.map((n) => +n.toFixed(9)).join(',')})`;
}
function placeSurfaces() {
  const put = (el, w, h, q) => { el.hidden = !q; if (!q) return; el.style.width = `${w}px`; el.style.height = `${h}px`; el.style.transform = quadMatrix(w, h, q); };
  for (const el of $$('[data-surf]')) put(el, +el.dataset.cw, +el.dataset.ch, M.tafel);
  for (const el of $$('[data-ov]')) put(el, +el.dataset.cw, +el.dataset.ch, el.dataset.i ? M.marken?.[+el.dataset.i] : M.quad[INFO[el.dataset.ov]]);
}
// Punkte am Auto
const pinPos = (el) => M.pins[el.dataset.pin] ?? null;
function placeHotspots() {
  for (const el of $$('[data-pin]')) {
    const p = pinPos(el); el.hidden = !p; if (!p) continue;
    el.style.left = `${p[0]}px`; el.style.top = `${p[1]}px`; el.dataset.side = p[2] || 'r';
  }
}

/* ================= Zustand des Autos =================
   Das Auto kommt müde herein. Jede gewählte Leistung bleibt an ihm sichtbar: Lack und Folie wechseln das ganze Box-Bild,
   saubere Räder und sauberer Innenraum liegen als kleine freigestellte Bilder darüber (Ausschnitt in media.json: ov). */
const wrapOf = (sel) => (sel && sel.color && sel.color !== 'original' ? { color: sel.color, finish: sel.finish || colorById(sel.color)?.finish || 'glanz' } : null);
const wrapName = (w) => `${w.color}-${w.finish}`;
function carState() {
  const it = veh().items;
  const w = wrapOf(view.kind === 'zoom' && view.id === 'folie' && draft ? draft : it.folie);
  // Vor dem Folieren wird das ganze Auto gewaschen: mit Folie sind Räder und Scheiben immer sauber
  return { base: w ? wrapName(w) : !it.lack ? 'muede' : it.lack.level === 'I' ? 'I' : 'fertig', rad: !!it.felgen || !!w, // Pflege: sauber, die Kratzer bleiben
    innen: !!it.innenraum || !!w };
}
const boxUrl = (base) => `${mdir()}box-${base}.webp`;
function layersOf(c) {
  const l = [{ url: boxUrl(c.base), r: [0, 0, W, H] }];
  if (c.rad && M.ov.rad) l.push({ url: `${mdir()}ov-rad.webp`, r: M.ov.rad });
  if (c.innen && M.ov.innen) l.push({ url: `${mdir()}ov-innen.webp`, r: M.ov.innen });
  return l;
}
// Bild laden UND dekodieren, bevor es gezeichnet wird (sonst ruckelt die Fahrt); die letzten bleiben im Speicher
const bilder = new Map();
function bild(url) {
  let e = bilder.get(url);
  if (!e) { e = (async () => { const i = new Image(); i.decoding = 'async'; i.src = url; try { await i.decode(); } catch { bilder.delete(url); return null; } return i; })(); }
  bilder.delete(url); bilder.set(url, e); if (bilder.size > 10) bilder.delete(bilder.keys().next().value);
  return e;
}
const boxes = { cur: null, key: '', shown: '', from: null, mix: 1, raf: 0, token: 0 }; // key = gewünscht, shown = wirklich zu sehen
let boxReadyRes; const boxReady = new Promise((r) => { boxReadyRes = r; });
// Neues Bild erst zeigen, wenn alle Ebenen geladen sind. how: 'blend' (Farbe ansehen), 'sanft' (langsamer), 'now'
function setBox(how = 'blend') {
  const list = layersOf(carState()); const key = list.map((l) => l.url).join('|');
  if (key === boxes.key && boxes.cur) return Promise.resolve(false);
  const tk = ++boxes.token; boxes.key = key;
  return Promise.all(list.map(async (l) => ({ img: await bild(l.url), r: l.r }))).then((next) => {
    if (tk !== boxes.token) return false; // inzwischen wurde etwas anderes gewählt
    if (!next[0].img) { boxes.key = boxes.shown; boxReadyRes(); console.error('[glanzleistung] Bild fehlt', list[0].url); return false; }
    boxes.from = boxes.cur; boxes.cur = next.filter((l) => l.img); boxes.shown = key;
    cancelAnimationFrame(boxes.raf);
    if (!boxes.from || how === 'now' || reduced()) { boxes.from = null; boxes.mix = 1; drawBg(); boxReadyRes(); return true; }
    boxes.mix = 0; const t0 = performance.now(); const ms = how === 'sanft' ? 700 : 280;
    boxReadyRes();
    return new Promise((res) => {
      const step = (now) => {
        if (tk !== boxes.token) return res(false);
        boxes.mix = Math.min(1, (now - t0) / ms); drawBg();
        if (boxes.mix < 1) boxes.raf = requestAnimationFrame(step); else { boxes.from = null; res(true); }
      };
      boxes.raf = requestAnimationFrame(step);
    });
  });
}
const syncPaint = (how) => setBox(how);
// Bilder im Hintergrund in den HTTP-Cache holen (nur bei gutem Netz, ohne Datensparmodus). Entpackt wird erst bei Bedarf.
let warmMode = '';
function warm() {
  if (warmMode === mdir()) return; warmMode = mdir();
  const c = navigator.connection;
  if (c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || ''))) return;
  const d = mdir();
  const urls = ['lack-muede', 'lack-II', 'vorn-muede', 'ov-reifen-seidig', 'innen-muede', 'innen-II', 'himmel-muede', 'himmel-fertig', 'lack-I', 'lack-III', 'ov-reifen-matt', 'ov-reifen-glanz', 'innen-I', 'innen-fertig', 'vorn-fertig', 'zeiten', 'anfahrt', 'schluessel', 'auftrag', 'box-fertig', 'ov-rad', 'ov-innen', 'ov-innen-lack',
    ...folieSvc.colors.filter((x) => x.id !== 'original').map((x) => `box-${wrapName(wrapOf({ color: x.id, finish: x.finish }))}`)].map((n) => `${d}${n}.webp`);
  const next = () => { const u = urls.shift(); if (u) fetch(u, { priority: 'low' }).then((r) => r.blob()).catch((e) => console.error('[glanzleistung] prefetch', e)).finally(() => setTimeout(next, 100)); };
  (window.requestIdleCallback || setTimeout)(next);
}

/* ================= Bühne + Kamera =================
   Zwei Bilder in einem Canvas: die Box (Kamera zoomt) und die Nahaufnahme einer Station (eigenes Render).
   Eine Fahrt = Box zoomt auf den Gegenstand, die Nahaufnahme blendet dabei ein und läuft das letzte Stück weiter. */
let flying = 0;
const stage = { frame: null, world: null, stWorld: null, base: null, cam: null, shot: null, nah: null, mode: 'off' };
const view = { kind: 'box', id: null, nachher: false }; // box | shot (eigene Nahaufnahme) | zoom (Ausschnitt der Box)
let camToken = 0;
const frameRect = () => stage.frame.getBoundingClientRect();
// Handy: Bild mittig. Desktop: links bündig (rechts liegt das Panel)
function cover(w, h, r) { const s = Math.max(r.width / w, r.height / h); return { s, tx: G.desk ? 0 : (r.width - w * s) / 2, ty: (r.height - h * s) / 2 }; }
// Grundkamera der Box: das ganze Auto steht mittig im freien Teil (Desktop: links der Seitenleiste). Nie über den Bildrand hinaus.
function baseCam(r) {
  const c = cover(W, H, r);
  const wall = G.desk ? $('[data-wall]') : null; const side = wall ? wall.getBoundingClientRect().width : 0;
  const [x, , w] = M.zooms.car; const want = (r.width - side) / 2 - (x + w / 2) * c.s;
  return { ...c, tx: Math.min(0, Math.max(r.width - W * c.s, want)) };
}
// Das Bild muss immer die ganze Bühne decken, sonst blitzt unten ein grauer Streifen auf
function clampCam(c, w, h, r) {
  const s = Math.max(c.s, r.width / w, r.height / h);
  return { s, tx: Math.min(0, Math.max(r.width - w * s, c.tx)), ty: Math.min(0, Math.max(r.height - h * s, c.ty)) };
}
// Sichtbarer Bereich der Bühne: unter dem HUD, über einem offenen Bottom-Sheet
function visible() {
  const r = frameRect();
  const top = 64 + (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--safe-t')) || 0);
  let bottom = r.height, left = 0, right = r.width;
  const d = current ? sheet(current) : null;
  if (G.desk) {
    bottom = r.height - 20;
    if (d && d.open && d.classList.contains('sheet--cam')) right = Math.max(left + 360, d.getBoundingClientRect().left - r.left - 24);
  } else if (d && d.open && d.classList.contains('sheet--cam')) {
    const dr = d.getBoundingClientRect();
    const overlaps = dr.left < r.right - 1 && dr.right > r.left + 1;
    if (overlaps) bottom = Math.min(bottom, window.innerHeight - d.offsetHeight - r.top);
  }
  return { top, bottom: Math.max(top + 120, bottom), left, right };
}
// Kamera so stellen, dass ein Bildbereich gut im sichtbaren Teil steht
function fitRect(rect, w, h, maxMul) {
  const r = frameRect(); const v = visible(); const c0 = cover(w, h, r);
  let s = Math.min(((v.right - v.left) * 0.96) / rect.w, ((v.bottom - v.top) * 0.96) / rect.h);
  s = Math.min(c0.s * maxMul, Math.max(c0.s, s));
  return clampCam({ s, tx: (v.left + v.right) / 2 - (rect.x + rect.w / 2) * s, ty: (v.top + v.bottom) / 2 - (rect.y + rect.h / 2) * s }, w, h, r);
}
const nahTarget = (name) => { const [x, y, w, h] = M.nah[name]; return fitRect({ x, y, w, h }, W, H, 7); };
const zoomTarget = (name) => { const [x, y, w, h] = M.zooms[name]; return fitRect({ x, y, w, h }, W, H, 2.6); };
const shotSize = (name) => M.size?.[name] ?? M.shot;
// Innenraum und Dachhimmel sieht man nur von innen: Heranfahren, kurz dunkel (das Verdeck schließt), innen läuft die Bewegung weiter
const SCHNITT = new Set(['innen', 'himmel']);
function umMitte(c, f) { const r = frameRect(); const v = visible(); const mx = (v.left + v.right) / 2, my = (v.top + v.bottom) / 2; return clampCam({ s: c.s * f, tx: mx - (mx - c.tx) * f, ty: my - (my - c.ty) * f }, ...M.shot, r); }
let page = 0; // welcher Schlüssel (Kundenstimme) gerade vorn ist
function shotTarget(name) {
  if (name === 'schluessel' && M.marken) { // Tafel mit sechs Schlüsseln: der gewählte Anhänger füllt den freien Bereich, samt Ring
    const q = M.marken[page]; const xs = q.map((p) => p[0]), ys = q.map((p) => p[1]); const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x, h = Math.max(...ys) - y;
    return fitRect({ x: x - w * 0.16, y: y - h * 0.42, w: w * 1.32, h: h * 1.5 }, ...shotSize(name), 12);
  }
  const [w, h] = M.shot; const f = M.fokus[name]; const c = fitRect({ x: f[0] * w, y: f[1] * h, w: f[2] * w, h: f[3] * h }, w, h, 1.7);
  return SCHNITT.has(name) ? umMitte(c, 1.1) : c;
}
/* Eine Fahrt, zwei Bilder: Box-Kamera und Nahaufnahme hängen am selben Punkt des Gegenstands und wachsen im selben Maß.
   Darum versetzt sich beim Überblenden nichts. K = Kamera der Box (von der Grundstellung bis zum Ziel). */
function fahrt(name, ziel) {
  if (SCHNITT.has(name)) {
    const r = frameRect(); const v = visible(); const [x, y] = M.ziel[name]; const s = stage.base.s * 3.4;
    const ende = clampCam({ s, tx: (v.left + v.right) / 2 - x * s, ty: (v.top + v.bottom) / 2 - y * s }, W, H, r); const an = umMitte(ziel, 1 / 1.1);
    return (start, e) => ({ box: lerpCam(start, ende, e), shot: lerpCam(an, ziel, Math.max(0, e * 2 - 1)), op: e < 0.5 ? 0 : 1, voll: e < 0.5 ? 0 : 1, dunkel: e < 0.5 ? smooth(0.3, 0.49, e) : 1 - smooth(0.51, 0.74, e) });
  }
  const a = anker[G.desk ? 'd' : 'm'][name]; let [bx, by, bk] = a.box, [sx, sy, sk] = a.shot;
  const tafel = name === 'schluessel' && M.marken;
  if (tafel) { const q = M.marken[page]; const x = (q[0][0] + q[2][0]) / 2, y = (q[0][1] + q[2][1]) / 2; bx += ((x - sx) * bk) / sk; by += ((y - sy) * bk) / sk; sx = x; sy = y; }
  const s = tafel ? (sk * ziel.s) / bk : Math.min((sk * ziel.s) / bk, stage.base.s * 6); // Bon: Zoom begrenzen
  const ende = { s, tx: ziel.tx + sx * ziel.s - bx * s, ty: ziel.ty + sy * ziel.s - by * s };
  const r0 = s >= stage.base.s * 5.9 ? 0.5 : 0.76;
  return (start, e) => {
    const K = lerpCam(start, ende, e); const v = K.s / s; const k = ziel.s * v;
    return { box: K, shot: { s: k, tx: K.tx + bx * K.s - sx * k, ty: K.ty + by * K.s - sy * k }, ...(tafel ? { op: smooth(3.5, 7, K.s / stage.base.s), voll: smooth(0.8, 0.97, v) } : { op: smooth(r0, 0.93, v), voll: smooth(0.9, 0.995, v) }) };
  };
}
// Fassung mit weichem Rand: solange die Nahaufnahme noch kleiner als der Bildschirm ist, sieht man keine Kante
function weich(img, name) {
  const [w, h] = shotSize(name); const c = document.createElement('canvas'); c.width = w / 2; c.height = h / 2; const x = c.getContext('2d'); x.drawImage(img, 0, 0, c.width, c.height);
  x.globalCompositeOperation = 'destination-in';
  for (const [dx, dy] of [[c.width, 0], [0, c.height]]) { const g = x.createLinearGradient(0, 0, dx, dy); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.2, '#000'); g.addColorStop(0.8, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, c.width, c.height); }
  return c;
}

const bgcv = { el: null, ctx: null, dpr: 1 };
function sizeBg() {
  const el = bgcv.el; if (!el) return;
  const r = frameRect(); let dpr = Math.min(window.devicePixelRatio || 1, G.desk ? 2 : 2.5);
  dpr = Math.min(dpr, Math.sqrt(8.4e6 / Math.max(1, r.width * r.height))); // höchstens ~4K Pixel im Canvas
  const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
  if (el.width !== w || el.height !== h) { el.width = w; el.height = h; }
  bgcv.dpr = dpr;
}
// Übergang mit Lichtstreifen: links davon ist schon das neue Bild, der Streifen ist die Prüfleuchte. Nur beim Polieren in der Nahaufnahme,
// alle anderen Leistungen blenden weich über (Stepan, 29.12.2026: der Streifen kam zu oft)
function wipeDraw(ctx, p, w, h, neu) {
  const e = p < 0.5 ? 2 * p * p : 1 - 2 * (1 - p) * (1 - p); const slant = h * 0.16; const x = -slant - w * 0.12 + e * (w * 1.24 + slant * 2);
  ctx.save(); ctx.beginPath(); ctx.moveTo(-w, 0); ctx.lineTo(x + slant, 0); ctx.lineTo(x - slant, h); ctx.lineTo(-w, h); ctx.closePath(); ctx.clip(); neu(); ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.transform(1, 0, -2 * slant / h, 1, slant, 0);
  const b = w * 0.11; const g = ctx.createLinearGradient(x - b, 0, x + b, 0);
  g.addColorStop(0, 'rgba(190,235,255,0)'); g.addColorStop(0.44, 'rgba(190,235,255,.16)'); g.addColorStop(0.5, 'rgba(255,255,255,.62)'); g.addColorStop(0.56, 'rgba(190,235,255,.16)'); g.addColorStop(1, 'rgba(190,235,255,0)');
  ctx.fillStyle = g; ctx.globalAlpha *= Math.sin(Math.PI * Math.min(1, Math.max(0, p))) ** 0.5; ctx.fillRect(x - b, 0, 2 * b, h); ctx.restore();
}
function drawBg() {
  const { ctx, dpr, el } = bgcv; if (!ctx || !stage.cam) return;
  const c = stage.cam; const sh = stage.shot;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = flying ? 'low' : 'high'; // in der Fahrt zählt die Bildrate
  if (!sh || sh.op < 0.999 || sh.voll < 0.999) {
    ctx.fillStyle = '#0b0b0e'; ctx.fillRect(0, 0, el.width, el.height);
    if (boxes.cur) {
      ctx.setTransform(dpr * c.s, 0, 0, dpr * c.s, dpr * c.tx, dpr * c.ty);
      const lay = (l) => { for (const x of l) ctx.drawImage(x.img, ...x.r); };
      if (boxes.from && boxes.mix < 1) {
        lay(boxes.from);
        ctx.globalAlpha = boxes.mix; lay(boxes.cur); ctx.globalAlpha = 1;
      } else lay(boxes.cur);
    }
  }
  const n = stage.nah;
  if (n && n.op > 0.002) { // scharfer Ausschnitt genau über der Box: gleiche Kamera, darum ohne Versatz
    const [x, y, w, h] = M.nah.bild; const lay = (i) => ctx.drawImage(i, 0, 0, w, h);
    ctx.setTransform(dpr * c.s, 0, 0, dpr * c.s, dpr * (c.tx + x * c.s), dpr * (c.ty + y * c.s)); ctx.globalAlpha = n.op;
    if (n.b && n.mix >= 1) lay(n.b);
    else { lay(n.a); if (n.b && n.mix > 0) { if (n.streif) wipeDraw(ctx, n.mix, w, h, () => lay(n.b)); else { ctx.globalAlpha = n.op * n.mix * n.mix * (3 - 2 * n.mix); lay(n.b); } } }
    ctx.globalAlpha = 1;
  }
  if (sh && sh.op > 0.002 && sh.voll < 0.999 && sh.w) { // unterwegs: weicher Rand
    const k = sh.cam; const [w, h] = shotSize(sh.name); ctx.setTransform(dpr * k.s, 0, 0, dpr * k.s, dpr * k.tx, dpr * k.ty);
    ctx.globalAlpha = sh.op; ctx.drawImage(sh.w, 0, 0, w, h); ctx.globalAlpha = 1;
  }
  if (sh && sh.voll > 0.002 && sh.a) {
    const k = sh.cam; const [w, h] = shotSize(sh.name);
    ctx.setTransform(dpr * k.s, 0, 0, dpr * k.s, dpr * k.tx, dpr * k.ty); ctx.globalAlpha = sh.voll;
    if (sh.b && sh.mix >= 1) ctx.drawImage(sh.b, 0, 0, w, h);
    else { ctx.drawImage(sh.a, 0, 0, w, h); if (sh.b && sh.mix > 0) { { ctx.globalAlpha *= sh.mix * sh.mix * (3 - 2 * sh.mix); ctx.drawImage(sh.b, 0, 0, w, h); ctx.globalAlpha = sh.voll; } } }
    if (sh.nebel) { // Ozon: ein Hauch Türkis zieht durch den geschlossenen Innenraum
      ctx.globalCompositeOperation = 'screen';
      for (let i = 0; i < 6; i++) {
        const t = sh.nebel * 0.00012 * (1 + i * 0.13) + i * 1.7; const x = w * (0.5 + 0.46 * Math.sin(t * 1.3 + i)), y = h * (0.3 + 0.2 * Math.sin(t + i * 2.1)), r = Math.max(w, h) * (0.2 + 0.05 * Math.sin(t * 2 + i));
        const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, 'rgba(70,225,235,.20)'); g.addColorStop(1, 'rgba(70,225,235,0)'); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
      }
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.globalAlpha = 1;
  }
  if (sh?.dunkel) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = sh.dunkel; ctx.fillStyle = '#060608'; ctx.fillRect(0, 0, el.width, el.height); ctx.globalAlpha = 1; }
}
function applyCam() {
  const c = stage.cam; const sh = stage.shot;
  stage.world.style.transform = `translate(${c.tx}px, ${c.ty}px) scale(${c.s})`;
  if (!flying) stage.world.style.setProperty('--ws', String(c.s));
  stage.world.style.opacity = sh ? String(1 - Math.min(1, sh.op * 2)) : '1';
  if (sh) { const k = sh.cam; stage.stWorld.style.transform = `translate(${k.tx}px, ${k.ty}px) scale(${k.s})`; stage.stWorld.style.opacity = String(sh.voll); }
  else stage.stWorld.style.opacity = '0';
  drawBg();
}
const lerpCam = (a, b, e) => {
  const s = a.s * Math.pow(b.s / a.s, e); const k = Math.abs(b.s - a.s) < 1e-6 ? e : (s - a.s) / (b.s - a.s); // Zoom logarithmisch: die Fahrt wirkt gleichmäßig
  return { s, tx: a.tx + (b.tx - a.tx) * k, ty: a.ty + (b.ty - a.ty) * k };
};
// Läuft p von 0 bis 1; währenddessen sind die Punkte am Auto aus und --ws bleibt fest (sonst rastert Chrome die Ebene in jedem Bild neu)
function run(ms, token, fn) {
  if (reduced() || ms <= 0) { fn(1); return Promise.resolve(true); }
  flying++; document.body.classList.add('is-flying');
  return new Promise((res) => {
    const t0 = performance.now();
    const step = (now) => { if (token !== camToken) return res(false); const p = Math.min(1, Math.max(0, (now - t0) / ms)); fn(p); if (p < 1) requestAnimationFrame(step); else res(true); };
    requestAnimationFrame(step);
  }).finally(() => { flying = Math.max(0, flying - 1); if (!flying) { document.body.classList.remove('is-flying'); if (stage.cam) stage.world.style.setProperty('--ws', String(stage.cam.s)); } });
}
const camTo = (to, ms, token) => { const from = { ...stage.cam }; return run(ms, token, (p) => { stage.cam = lerpCam(from, to, ease(p)); applyCam(); }); };

// Alles, was von der Bühne (Handy / Desktop) abhängt: Größen und Positionen
function applyStageMode() {
  stage.world.style.width = `${W}px`; stage.world.style.height = `${H}px`;
  stage.stWorld.style.width = `${M.shot[0]}px`; stage.stWorld.style.height = `${M.shot[1]}px`;
  placeSurfaces(); placeHotspots();
}
async function initStage() {
  stage.frame = $('[data-frame]'); stage.world = $('[data-world]'); stage.stWorld = $('[data-stworld]');
  bgcv.el = $('[data-bgcv]'); bgcv.ctx = bgcv.el.getContext('2d', { alpha: false });
  bgcv.el.addEventListener('contextrestored', drawBg);
  applyStageMode();
  layout(true);
  new ResizeObserver(() => layout(true)).observe(stage.frame);
  await setBox('now');
}
// Wechsel zwischen Handy- und Desktop-Bühne (Fenster ziehen, Tablet drehen): alles zurück in die Box, andere Bilder laden
async function switchMode(desk) {
  camToken++;
  const war = current && { id: current, st: current === 'station' ? stationId : null, draft }; // nach dem Drehen geht es an derselben Stelle weiter
  if (current) closeSheet({ silent: true, keepView: true });
  under = null; stationId = null; draft = null; pending = null;
  leaveShot(); document.body.classList.remove('at-station');
  view.kind = 'box'; view.id = null;
  setMode(desk); applyStageMode(); sizeBg();
  stage.base = baseCam(frameRect()); stage.cam = { ...stage.base };
  boxes.key = boxes.shown = ''; boxes.cur = null; boxes.from = null;
  await setBox('now'); layout(true); syncHud(); warm();
  if (war?.st) { openStation(war.st); if (war.draft) { draft = war.draft; renderStation(); if (war.st === 'folie') setBox('now'); else zeigeWahl(); } }
  else if (war && !['klasse'].includes(war.id)) openSheet(war.id);
}
function layout() {
  if (stage.frame && matchMedia(DESK_Q).matches !== G.desk) { switchMode(!G.desk); return; }
  sizeBg();
  stage.base = baseCam(frameRect());
  if (view.kind === 'box') { stage.cam = { ...stage.base }; applyCam(); } else refit();
}
// Bei Größenänderung an einer Station neu ausrichten (ohne Animation)
function refit() {
  if (view.kind === 'shot' && stage.shot) { stage.shot.cam = shotTarget(stage.shot.name); applyCam(); }
  else if (view.kind === 'zoom') { stage.cam = zoomTarget(view.zoom); applyCam(); }
  else if (view.kind === 'nah') { stage.cam = nahTarget(view.id); applyCam(); }
}

/* ---------- Ansicht wechseln ---------- */
function leaveShot() {
  stage.shot = null; stage.nah = null; vnShow(false);
  $$('[data-st]').forEach((x) => { x.hidden = true; });
  if (stage.stWorld) stage.stWorld.style.opacity = '0';
}
// Anfahrt an eine Nahaufnahme. a = Bild beim Ankommen, b = Bild „nachher“ (oder null)
// Nahaufnahme passend zum Auto: Räder im Lackbild sauber, wenn sie gemacht sind; Tür im Innenraumbild in der Farbe der Folie
const nahe = new Map();
function shotBild(name, datei) {
  const it = veh().items; const w = wrapOf(it.folie); let ov = null, r = null;
  if (name === 'innen' && (w || it.lack)) { ov = `ov-innen-${w ? w.color : 'lack'}`; r = M.ov['innen-lack']; }
  const url = `${mdir()}${datei}.webp`; if (!ov || !r) return bild(url);
  const key = `${url}|${ov}`; let e = nahe.get(key);
  if (!e) {
    e = Promise.all([bild(url), bild(`${mdir()}${ov}.webp`)]).then(([i, o]) => { if (!i || !o) { nahe.delete(key); return i; } const c = document.createElement('canvas'); [c.width, c.height] = M.shot; const x = c.getContext('2d'); x.drawImage(i, 0, 0, c.width, c.height); x.drawImage(o, ...r); return c; });
    nahe.set(key, e); if (nahe.size > 3) nahe.delete(nahe.keys().next().value);
  }
  return e;
}
/* Lack und Felgen: scharfer Ausschnitt aus derselben Kamera wie die Box. Räder liegen als eigene Ebene darüber, je Reifenglanz. */
const GLANZ = { matt: 'matt', seidig: 'seidig', glänzend: 'glanz' };
function nahBild(datei, reifen) {
  const key = `${mdir()}${datei}|${reifen ?? ''}`; let e = nahe.get(key); if (e) { nahe.delete(key); nahe.set(key, e); return e; }
  e = Promise.all([bild(`${mdir()}${datei}.webp`), reifen ? bild(`${mdir()}ov-reifen-${reifen}.webp`) : null]).then(([i, o]) => {
    if (!i || (reifen && !o)) { nahe.delete(key); if (!i) return null; }
    const [x, y, w, h] = M.nah.bild; const f = i.naturalWidth / w; const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; const k = c.getContext('2d'); k.drawImage(i, 0, 0);
    if (o) k.drawImage(o, ...M.nah.reifen);
    k.globalCompositeOperation = 'destination-in'; // weicher Rand, außer wo der Ausschnitt am Bildrand endet
    for (const [len, von, bis, dx] of [[c.width, x > 0, x + w < W, 1], [c.height, y > 0, y + h < H, 0]]) { const g = k.createLinearGradient(0, 0, dx * len, (1 - dx) * len); const q = Math.min(0.12, (60 * f) / len); g.addColorStop(0, von ? 'rgba(0,0,0,0)' : '#000'); g.addColorStop(q, '#000'); g.addColorStop(1 - q, '#000'); g.addColorStop(1, bis ? 'rgba(0,0,0,0)' : '#000'); k.fillStyle = g; k.fillRect(0, 0, c.width, c.height); }
    return c;
  });
  nahe.set(key, e); if (nahe.size > 4) nahe.delete(nahe.keys().next().value);
  return e;
}
const innenDatei = () => { const l = (draft ?? veh().items.innenraum)?.level ?? 'II'; return l === 'III' ? 'innen-fertig' : `innen-${l}`; };
const radJetzt = () => { const it = veh().items; return it.felgen ? GLANZ[it.felgen.opt] ?? 'seidig' : wrapOf(it.folie) ? 'seidig' : null; };
function vorherBild(id) {
  const w = wrapOf(veh().items.folie);
  if (id === 'lack') return nahBild(w ? `vorn-${wrapName(w)}` : 'lack-muede', radJetzt());
  if (id === 'felgen') return nahBild(`vorn-${carState().base}`, null);
  return shotBild('innen', 'innen-muede');
}
function nachherBild(id) {
  const d = draft ?? veh().items[id];
  if (id === 'lack') return nahBild(`lack-${d?.level ?? 'II'}`, radJetzt());
  if (id === 'felgen') return nahBild(`vorn-${carState().base}`, GLANZ[d?.opt] ?? 'seidig');
  if (id === 'innenraum') return shotBild('innen', innenDatei());
  return Promise.resolve(null);
}
// Ein einziger Zoom: die Kamera der Box fährt heran, der scharfe Ausschnitt wird unterwegs deckungsgleich eingeblendet
async function goNah(id) {
  if (view.kind !== 'box') await goBox('now');
  const token = ++camToken; const it = veh().items; const done = !!it[id]; const nurEins = id === 'lack' && !!wrapOf(it.folie);
  view.kind = 'nah'; view.id = id; view.nachher = done; document.body.classList.add('at-station');
  const pb = nurEins ? null : nachherBild(id); const erst = await (done && pb ? pb : vorherBild(id)); if (token !== camToken) return false;
  const n = { a: erst, b: null, op: 0, mix: 0 }; if (erst) stage.nah = n;
  const start = { ...stage.cam }; const ziel = nahTarget(id);
  if (!(await run(1150, token, (p) => { const e = ease(p); stage.cam = lerpCam(start, ziel, e); n.op = smooth(0.3, 0.85, e); applyCam(); }))) return false;
  n.op = 1; stage.cam = nahTarget(id); applyCam();
  if (pb && erst) { const [x, y] = await Promise.all([vorherBild(id), pb]); if (token !== camToken) return false; if (x && y) { n.a = x; n.b = y; n.mix = done ? 1 : 0; drawBg(); polieren(token, done); } }
  return true;
}
async function goShot(id, name, a, b, done) {
  if (view.kind !== 'box') await goBox('now');
  const token = ++camToken;
  view.kind = 'shot'; view.id = id; view.nachher = done;
  document.body.classList.add('at-station');
  $$('[data-st]').forEach((x) => { x.hidden = x.dataset.st !== id; });
  const pb = b ? shotBild(name, b) : null; const ia = await shotBild(name, done && b ? b : a); // losfahren, wenn das erste Bild da ist
  if (token !== camToken) return false;
  if (!ia) { console.error('[glanzleistung] Bild fehlt', a); return true; }
  const sh = { name, a: ia, b: null, w: weich(ia, name), op: 0, voll: 0, mix: 0, cam: shotTarget(name), nebel: 0 };
  const start = { ...stage.cam }; const f = fahrt(name, shotTarget(name)); stage.shot = sh;
  if (!(await run(name === 'schluessel' ? 1600 : 1150, token, (p) => { const q = f(start, ease(p)); stage.cam = q.box; sh.cam = q.shot; sh.op = q.op; sh.voll = q.voll; sh.dunkel = q.dunkel ?? 0; applyCam(); }))) return false;
  sh.op = sh.voll = 1; sh.dunkel = 0; sh.cam = shotTarget(name); applyCam();
  if (b) { const [x, y] = await Promise.all([shotBild(name, a), pb]); if (token !== camToken) return false; sh.a = x || ia; sh.b = y; sh.mix = done ? 1 : 0; drawBg(); }
  return true;
}
// Vorher / Nachher: der Lichtstreifen fährt übers Bild (zurück blendet es nur)
// Überblendung a → b in der Nahaufnahme; mit Lichtstreifen nur bei der Politur
function blende(o, ziel, ms) {
  const tk = o.tk = (o.tk || 0) + 1;
  if (reduced() || !ziel) { o.mix = ziel; drawBg(); return Promise.resolve(true); }
  o.mix = 0; const t0 = performance.now();
  return new Promise((res) => {
    const step = (now) => { if (o.tk !== tk || (stage.shot !== o && stage.nah !== o)) return res(false); o.mix = Math.min(1, Math.max(0, (now - t0) / ms)); drawBg(); if (o.mix < 1) requestAnimationFrame(step); else res(true); };
    requestAnimationFrame(step);
  });
}
async function setNachher(on) {
  view.nachher = on; vnShow(true);
  const o = stage.nah ?? stage.shot; if (!o?.b) return;
  if (o.vor) o.a = o.vor; // nach einem Stufenwechsel wieder mit „vorher“ vergleichen
  o.streif = view.id === 'lack'; await blende(o, on ? 1 : 0, o.streif ? 1250 : 800);
}
// Stufe oder Reifenglanz gewechselt: das bisherige Ergebnis geht sichtbar in das neue über
async function zeigeWahl() {
  const o = stage.nah ?? stage.shot; if (!o?.b) return;
  const wahl = o.wahl = (o.wahl || 0) + 1; const neu = await nachherBild(view.id); if (!neu || o.wahl !== wahl || neu === o.b) return;
  camToken++; o.vor ??= o.a; o.a = o.mix >= 0.5 ? o.b : o.vor; o.b = neu; view.nachher = true; vnShow(true);
  o.streif = view.id === 'lack'; await blende(o, 1, o.streif ? 1250 : 700);
}
function vnShow(on) {
  const el = $('[data-vn]'); if (!el) return; el.hidden = !on;
  for (const b of $$('[data-vn-set]', el)) b.setAttribute('aria-pressed', String((b.dataset.vnSet === '1') === view.nachher));
}
function nebel(sh) {
  if (reduced()) { sh.nebel = 9000; drawBg(); return; }
  let last = 0; const step = (now) => { if (stage.shot !== sh) return; if (now - last > 40 && document.visibilityState === 'visible') { last = now; sh.nebel = now + 1; drawBg(); } requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
async function goBox(how = 'blend') {
  const token = ++camToken; const was = view.kind; const war = view.id;
  document.body.classList.remove('at-station'); vnShow(false);
  const sh = stage.shot;
  view.kind = 'box'; view.id = null; syncHud();
  if (was === 'shot' && sh) {
    sh.nebel = 0; sh.tk = (sh.tk || 0) + 1; 
    // Das ganze Auto bekommt seinen neuen Zustand, solange die Nahaufnahme es noch verdeckt: beim Zurückfahren glänzt es schon.
    // Hinzugefügt = nachher, nur angesehen = vorher; die Nahaufnahme blendet beim Abheben passend über
    const ende = sh.b && veh().items[war] ? sh.b : sh.a; if (sh.b && sh.mix > 0.5) sh.a = sh.b; if (sh.b) sh.w = weich(ende, sh.name); sh.b = null; sh.mix = 0;
    await Promise.race([setBox('now'), sleep(500)]); if (token !== camToken) return false;
    if (sh.voll > 0.99) {
      const f = fahrt(sh.name, { ...sh.cam }); const ziel = { ...stage.base };
      if (!(await run(sh.name === 'schluessel' ? 1300 : 950, token, (p) => { const q = f(ziel, 1 - ease(p)); stage.cam = q.box; sh.cam = q.shot; sh.op = q.op; sh.voll = q.voll; sh.dunkel = q.dunkel ?? 0; applyCam(); }))) return false;
    } else if (!(await run(500, token, ((v, c) => (p) => { sh.op = v.op * (1 - p); sh.voll = v.voll * (1 - p); stage.cam = lerpCam(c, stage.base, ease(p)); applyCam(); })({ op: sh.op, voll: sh.voll }, { ...stage.cam })))) return false;
    leaveShot(); stage.cam = { ...stage.base }; applyCam();
  } else if (was === 'nah' && stage.nah) {
    // Auto umstellen, solange der Ausschnitt es verdeckt. Hinzugefügt: Ergebnis bleibt. Nur angesehen: blendet beim Abheben zurück
    const n = stage.nah; n.tk = (n.tk || 0) + 1; n.streif = false; const m0 = n.mix, m1 = n.b ? (veh().items[war] ? 1 : 0) : m0; if (!m1 && n.vor) n.a = n.vor; const o0 = n.op, c0 = { ...stage.cam };
    await Promise.race([setBox('now'), sleep(500)]); if (token !== camToken) return false;
    if (!(await run(950, token, (p) => { const e = ease(p); stage.cam = lerpCam(c0, stage.base, e); n.mix = m0 + (m1 - m0) * Math.min(1, p * 2.5); n.op = o0 * (1 - smooth(0.25, 0.8, e)); applyCam(); }))) return false;
    leaveShot(); stage.cam = { ...stage.base }; applyCam();
  } else if (!(await camTo(stage.base, was === 'box' ? 500 : 700, token))) return false;
  setBox(how);
  softRecover();
  return true;
}
const goInfo = (id) => goShot(id, INFO[id], INFO[id], null, false);
async function goSvc(id) {
  const s = svcById[id]; const v = s.view; const it = veh().items;
  if (v.nah) return goNah(id);
  if (v.zoom) {
    if (view.kind !== 'box') await goBox('now');
    const token = ++camToken;
    view.kind = 'zoom'; view.id = id; view.zoom = v.zoom;
    document.body.classList.add('at-station'); setBox('blend');
    if (!(await camTo(zoomTarget(view.zoom), 900, token))) return false;
    return true;
  }
  const done = !!it[id];
  const a = `${v.shot}-${v.fix ? (it.dachhimmel ? 'fertig' : 'muede') : 'muede'}`;
  if (!(await goShot(id, v.shot, a, v.fix ? null : id === 'innenraum' ? innenDatei() : `${v.shot}-fertig`, done))) return false;
  if (v.nebel) nebel(stage.shot);
  if (stage.shot?.b) polieren(camToken, done);
  return true;
}
// Ankommen: kurz der alte Zustand, dann poliert sich die Stelle selbst. Danach frei umschaltbar.
function polieren(token, done) { vnShow(true); if (!done) setTimeout(() => { if (token === camToken) setNachher(true); }, reduced() ? 0 : 1100); }

/* ================= Sheets ================= */
let current = null, under = null, skipPop = false;
const sheet = (id) => document.getElementById(`sheet-${id}`);
const INFO = { zeiten: 'zeiten', anfahrt: 'anfahrt', stimmen: 'schluessel', auftrag: 'auftrag' }; // Station → Nahaufnahme
function openSheet(id) {
  if (INFO[id]) { openInfo(id); return; }
  const d = sheet(id); if (!d) return;
  let stack = false;
  if (current && current !== id) {
    // Liegt eine Station darunter (Lack, Felgen …), bleibt sie bestehen: nach dem Schließen sind wir wieder dort
    if (sheet(current).classList.contains('sheet--cam') && !d.classList.contains('sheet--cam')) { under = current; stack = true; }
    else closeSheet({ silent: true, keepView: true });
  }
  renderSheet(id);
  if (!d.open) d.showModal();
  d.scrollTop = 0;
  current = id;
  if (history.state?.gl && !stack) history.replaceState({ gl: id }, ''); else history.pushState({ gl: id }, '');
}
function syncHud() {
  const cam = !!(current && sheet(current)?.classList.contains('sheet--cam')) || !!under || view.kind !== 'box';
  $('[data-back]').hidden = !cam; $('[data-menu-btn]').hidden = cam;
  document.body.classList.toggle('has-cam-sheet', cam);
}
function showCamSheet(id, pre = false) {
  hideToast();
  const d = sheet(id);
  under = null;
  clearSize(d);
  d.classList.remove('is-closing');
  d.classList.toggle('is-pre', pre);
  qsHint(true, id);
  if (pre) setTimeout(() => reveal(id), 5000); // Sicherung: Panel nie dauerhaft unsichtbar
  if (current && current !== id) closeSheet({ silent: true, keepView: true });
  if (id !== 'station') renderSheet(id);
  if (!d.open) d.show();
  d.scrollTop = 0;
  current = id;
  if (history.state?.gl) history.replaceState({ gl: id }, ''); else history.pushState({ gl: id }, '');
  syncHud();
  setTimeout(() => $('.sheet__x', d)?.focus({ preventScroll: true }), 50);
}
// Panel erst zeigen, wenn die Kamera angekommen ist
function reveal(id) { if (current === id) sheet(id)?.classList.remove('is-pre'); }
function openInfo(id) {
  showCamSheet(id, true);
  goInfo(id).then((ok) => ok && reveal(id));
}
function closeSheet({ fromPop = false, silent = false, keepView = false } = {}) {
  if (!current) return;
  const id = current;
  qsHint(false, id); const d = sheet(id);
  if (id === 'klasse') pending = null;
  setTimeout(() => { if (current !== id) clearSize(d); }, 200);
  d.classList.add('is-closing');
  const finish = () => { d.classList.remove('is-closing'); if (d.open && current !== id) d.close(); }; // inzwischen wieder geöffnet: offen lassen
  if (reduced()) finish(); else setTimeout(finish, 180);
  current = null;
  const restore = !silent && under && !d.classList.contains('sheet--cam') ? under : null;
  if (restore) {
    under = null; current = restore;
    if (restore === 'station' && stationId) renderStation();
    syncHud();
    if (!fromPop && history.state?.gl) { skipPop = true; history.back(); }
    return;
  }
  if (d.classList.contains('sheet--cam')) {
    syncHud();
    if (id === 'station') { stationId = null; draft = null; }
    if (!keepView) goBox();
  }
  if (!fromPop && !silent && history.state?.gl) { skipPop = true; history.back(); }
}
// Rückkehr zum Tab / aus dem Verlauf: Bild sicherstellen und neu zeichnen
function softRecover() {
  const bg = boxes.cur?.[0]?.img;
  if (boxes.cur && (!bg.complete || !bg.naturalWidth)) { bilder.clear(); boxes.key = boxes.shown = ''; boxes.cur = null; setBox('now'); } else if (boxes.mix >= 1) drawBg();
}
function recoverTextures() { if (!stage.world) return; softRecover(); }
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') recoverTextures(); });
window.addEventListener('pageshow', recoverTextures);
window.addEventListener('popstate', () => { if (window.__qsOpen) return; if (skipPop) { skipPop = false; if (current && !history.state?.gl) history.pushState({ gl: current }, ''); return; } if (current) closeSheet({ fromPop: true }); else if (view.kind !== 'box') goBox(); });

/* ---------- Panel ziehen: voll / normal / eingeklappt ---------- */
const wideLayout = () => G.desk; // Desktop: Panel steht fest an der Wand, kein Ziehen
function clearSize(d) {
  d.style.transition = ''; d.style.height = ''; d.style.maxHeight = ''; d.style.overflow = ''; delete d.dataset.pos;
}
function refitAnimated(ms = 420) {
  if (current == null) return;
  const token = ++camToken;
  if (view.kind === 'zoom') { camTo(zoomTarget(view.zoom), ms, token); return; }
  if (view.kind === 'nah') { camTo(nahTarget(view.id), ms, token); return; }
  const sh = stage.shot; if (view.kind !== 'shot' || !sh) return;
  const from = { ...sh.cam }, to = shotTarget(sh.name); run(ms, token, (p) => { sh.cam = lerpCam(from, to, ease(p)); applyCam(); });
}
function bindSheetDrag() {
  for (const d of $$('dialog.sheet--cam')) {
    const head = $('.sheet__head', d); if (!head) continue;
    let st = null;
    head.addEventListener('pointerdown', (e) => {
      if (wideLayout() || d.classList.contains('is-pre') || e.target.closest('.sheet__x')) return;
      const pos = d.dataset.pos || 'def';
      const cur = d.offsetHeight;
      // Normalhöhe messen
      let defH = cur;
      if (pos !== 'def') {
        const keep = [d.style.height, d.style.maxHeight, d.style.overflow];
        d.style.transition = 'none'; d.style.height = ''; d.style.maxHeight = ''; d.style.overflow = '';
        defH = d.offsetHeight;
        [d.style.height, d.style.maxHeight, d.style.overflow] = keep;
      }
      st = { y0: e.clientY, cur, defH, pos, moved: false, id: e.pointerId };
      head.setPointerCapture(e.pointerId);
    });
    head.addEventListener('pointermove', (e) => {
      if (!st || e.pointerId !== st.id) return;
      const dy = e.clientY - st.y0;
      if (!st.moved && Math.abs(dy) < 6) return;
      st.moved = true;
      const fullH = Math.round(window.innerHeight * 0.92); const minH = head.offsetHeight + 8;
      const h = Math.max(minH, Math.min(fullH, st.cur - dy));
      d.style.transition = 'none'; d.style.maxHeight = 'none'; d.style.overflow = 'hidden'; d.style.height = `${h}px`;
      st.last = h;
    });
    const end = (e) => {
      if (!st || e.pointerId !== st.id) return;
      const s0 = st; st = null;
      const fullH = Math.round(window.innerHeight * 0.92); const minH = head.offsetHeight + 8;
      let to;
      if (!s0.moved) { if (s0.pos === 'def') return; to = 'def'; }
      else {
        const h = s0.last ?? s0.cur; const dy = e.clientY - s0.y0;
        if (s0.pos === 'def') to = dy < -24 ? 'full' : dy > 24 ? 'min' : 'def';
        else if (s0.pos === 'full') to = dy > 24 ? 'def' : 'full';
        else to = dy < -24 ? 'def' : 'min';
        if (to !== 'def' && Math.abs(h - s0.cur) < 6) to = s0.pos;
      }
      const T = to === 'full' ? fullH : to === 'min' ? minH : s0.defH;
      d.style.transition = 'height 320ms var(--ease)'; d.style.maxHeight = 'none'; d.style.overflow = 'hidden'; d.style.height = `${T}px`;
      d.dataset.pos = to;
      setTimeout(() => {
        if (d.dataset.pos !== to) return;
        if (to === 'def') clearSize(d); else { d.style.transition = ''; d.style.overflow = to === 'full' ? 'auto' : 'hidden'; }
        if (to !== 'full') refitAnimated();
      }, reduced() ? 0 : 340);
    };
    head.addEventListener('pointerup', end); head.addEventListener('pointercancel', end);
  }
}
function bindSheets() {
  bindSheetDrag();
  for (const d of $$('dialog.sheet')) {
    d.addEventListener('cancel', (e) => { e.preventDefault(); closeSheet(); });
    d.addEventListener('click', (e) => {
      if (e.target !== d || d.classList.contains('sheet--cam')) return;
      const r = d.getBoundingClientRect();
      if (e.clientY < r.top || e.clientY > r.bottom || e.clientX < r.left || e.clientX > r.right) closeSheet();
    });
  }
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !window.__qsOpen && current && sheet(current).classList.contains('sheet--cam')) closeSheet(); });
  document.addEventListener('click', (e) => {
    const o = e.target.closest('[data-open],[data-pin-open]'); if (o) { openSheet(o.dataset.open || o.dataset.pinOpen); return; }
    if (e.target.closest('[data-close]')) { closeSheet(); return; }
    const sc = e.target.closest('[data-set-cls]'); if (sc) { veh().cls = sc.dataset.setCls; save(); renderHud(); if (current === 'station' && stationId) renderStation(); return; }
    const vn = e.target.closest('[data-vn-set]'); if (vn) { camToken++; setNachher(vn.dataset.vnSet === '1'); return; }
    if (e.target.closest('[data-back]')) { if (current) closeSheet(); else goBox(); return; }
    const st = e.target.closest('[data-station],[data-hs]'); if (st) { openStation(st.dataset.station || st.dataset.hs); return; }
  });
}
function renderSheet(id) {
  if (id === 'fahrzeug') renderFahrzeug();
  if (id === 'auftrag') renderTicket(true);
  if (id === 'zeiten') renderStatus();
  if (id === 'klasse') renderKlasse();
}

/* ================= Leistungs-Stationen ================= */
let draft = null, stationId = null, pending = null;
function openStation(id) {
  const s = svcById[id]; if (!s) return;
  // Erst die Klasse, dann die Leistung: so stehen überall echte Preise
  if (!veh().cls) { pending = () => openStation(id); openSheet('klasse'); return; }
  if (current && !sheet(current).classList.contains('sheet--cam')) closeSheet({ silent: true, keepView: true });
  stationId = id;
  const have = veh().items[id];
  draft = have ? JSON.parse(JSON.stringify(have)) : {
    level: s.levels[Math.min(1, s.levels.length - 1)].id, addons: [],
    ...(s.options ? { opt: s.options.default } : {}),
    ...(id === 'folie' ? { color: 'kirsch', finish: 'glanz', level: 'voll' } : {}), // Standard ohne Sonderfolien-Aufpreis: Preis = „ab“-Preis der Kachel
  };
  $('[data-st-title]').textContent = s.name;
  sheet('station').dataset.size = id === 'folie' ? 'f' : 'm';
  renderStation();
  showCamSheet('station', true);
  goSvc(id).then((ok) => ok && reveal('station'));
}
function draftPrice(s, cls) {
  const tmp = { cls, items: { [s.id]: draft } };
  return lineItems(tmp).reduce((n, li) => n + li.price, 0);
}
function renderStation() {
  const s = svcById[stationId]; const v = veh(); const body = $('[data-st-body]');
  const c = clsById[v.cls]; const mult = c?.mult ?? 1;
  const inOrder = !!v.items[s.id];
  const lvl = s.levels.find((l) => l.id === draft.level) ?? s.levels[0];
  let h = '';
  if (s.hint && !inOrder) h += `<p class="st__hint">${esc(s.hint)}</p>`;
  if (s.id === 'lack' && wrapOf(v.items.folie)) h += `<p class="st__hint">Wir polieren zuerst, dann kommt die Folie drauf. Hier siehst du dein Auto mit Folie.</p>`;
  const wrap = s.id === 'folie'; // Folie: immer Vollfolierung; Teil-Folierung steht unter den Preisen
  if (s.colors) {
    const cur = colorById(draft.color) ?? s.colors[0];
    h += `<div class="swrow" role="radiogroup" aria-label="Farbe">` +
      s.colors.map((col) => `<label class="swc"><input type="radio" name="st-color" value="${col.id}" ${draft.color === col.id ? 'checked' : ''}><i data-bg="${col.id}" aria-hidden="true"></i><span class="sr-only">${esc(col.name)}</span></label>`).join('') + `</div>` +
      `<p class="sw__cap">${wrap ? 'Vollfolierung · ' : ''}<b>${esc(cur.name)}</b>${cur.special ? ' <em>+30 %</em>' : ''}</p>` +
      `<div class="seg seg--tight">` + s.finishes.map((f) => `<label class="seg__opt"><input type="radio" name="st-finish" value="${f}" ${draft.finish === f ? 'checked' : ''}><span>${f}</span></label>`).join('') + `</div>`;
  }
  if (s.levels.length > 1 && !wrap) {
    h += `<div class="seg3" role="radiogroup" aria-label="${s.id === 'folie' ? 'Umfang' : 'Stufe'}">` +
      s.levels.map((l) => `<label class="seg3__o"><input type="radio" name="st-level" value="${l.id}" ${draft.level === l.id ? 'checked' : ''}><span class="seg3__n">${esc(l.name)}</span><span class="seg3__p">${euro(priceFor(l.base, mult))}</span></label>`).join('') + `</div>`;
  }
  h += `<p class="st__desc">${esc(lvl.desc)} · ${esc(lvl.dur)}</p>`;
  if (s.addons) h += s.addons.map((a) => `<label class="check"><input type="checkbox" name="st-addon" value="${a.id}" ${draft.addons?.includes(a.id) ? 'checked' : ''}><span>${esc(a.name)} <span class="opt">${esc(a.dur)} · ${euro(priceFor(a.base, mult))}</span></span></label>`).join('');
  if (s.options) h += `<div class="seg seg--tight" aria-label="${esc(s.options.label)}"><span class="seg__l">${esc(s.options.label)} <small>ohne Aufpreis</small></span>` +
    s.options.values.map((o) => `<label class="seg__opt"><input type="radio" name="st-opt" value="${o}" ${draft.opt === o ? 'checked' : ''}><span>${esc(o)}</span></label>`).join('') + `</div>`;
  h += `<details class="allcls"${G.desk ? ' open' : ''}><summary>Preise und Wissenswertes</summary><p class="muted small">${esc(s.tip)}</p>${(s.faq ?? []).map((i) => `<p class="st__faq"><b>${esc(content.faq[i].q)}</b> ${esc(content.faq[i].a)}</p>`).join('')}<table><tbody>` +
    data.classes.map((k) => `<tr${k.id === v.cls ? ' class="is-cur"' : ''}><th scope="row">${esc(k.name)}</th><td>${euro(draftPrice(s, k.id))}</td></tr>`).join('') + `</tbody></table>` +
    (wrap ? `<p class="muted small">Auch möglich: ${s.levels.filter((l) => l.id !== 'voll').map((l) => `${esc(l.name)} ab ${euro(priceFor(l.base, mult))}`).join(', ')}. Sag uns das bei der Terminanfrage in der Nachricht.</p>` : '') + `</details>`;
  h += `<div class="st__bar"><p class="st__price"><span>${esc(c.name)}</span><strong data-st-price>${euro(draftPrice(s, v.cls))}</strong></p>
    <div class="st__btns">${inOrder ? `<button type="button" class="btn btn--ghost" data-st-remove>Entfernen</button>` : ''}
    <button type="button" class="btn" data-st-add>${inOrder ? 'Übernehmen' : 'Hinzufügen'}</button></div></div>`;
  body.innerHTML = h;
  // Farben per CSSOM setzen (Inline-Styles aus innerHTML blockiert die CSP)
  for (const i of $$('[data-bg]', body)) i.style.background = colorById(i.dataset.bg)?.css ?? '';
}
function bindStation() {
  const body = $('[data-st-body]');
  body.addEventListener('change', (e) => {
    const t = e.target; const s = svcById[stationId]; if (!s) return;
    if (t.name === 'st-level') draft.level = t.value;
    if (t.name === 'st-opt') draft.opt = t.value;
    if (t.name === 'st-level' || t.name === 'st-opt') zeigeWahl();
    if (t.name === 'st-color') { draft.color = t.value; const c = colorById(t.value); if (c?.finish) draft.finish = c.finish; }
    if (t.name === 'st-finish') draft.finish = t.value;
    if (t.name === 'st-addon') draft.addons = $$('input[name="st-addon"]:checked', body).map((x) => x.value);
    const open = $('details.allcls', body)?.open; const y = sheet('station').scrollTop; const sx = $('.swrow', body)?.scrollLeft ?? 0;
    renderStation();
    if (open) $('details.allcls', body).open = true;
    sheet('station').scrollTop = y;
    const row = $('.swrow', body); if (row) row.scrollLeft = sx;
    $(`input[name="${t.name}"][value="${t.value}"]`, body)?.focus({ preventScroll: true });
    if (t.name === 'st-color' && row) row.scrollTo({ left: Math.max(0, $('.swc:has(input:checked)', row).offsetLeft - row.clientWidth / 2 + 24), behavior: 'auto' });
    if (s.id === 'folie') syncPaint('blend');
  });
  body.addEventListener('click', (e) => {
    if (e.target.closest('[data-st-add]')) {
      const s = svcById[stationId];
      veh().items[s.id] = draft; save(); renderHud();
      const li = lineItems({ cls: veh().cls, items: { [s.id]: draft } })[0];
      closeSheet();
      toast(`${li.label} · ${euro(li.price)} hinzugefügt`, { label: 'Termin anfragen', run: () => openSheet('auftrag') });
    }
    if (e.target.closest('[data-st-remove]')) {
      const s = svcById[stationId]; delete veh().items[s.id]; save(); renderHud();
      closeSheet(); toast(`${s.name} entfernt.`);
    }
  });
}

/* ================= Fahrzeuge ================= */
const silSvg = (id) => `<img src="${import.meta.env.BASE_URL}media/klassen/${id}.webp" width="520" height="256" alt="" loading="lazy" decoding="async">`;
function renderFahrzeug() {
  const body = $('[data-fz-body]'); const v = veh();
  let h = `<fieldset class="st__group"><legend>Klasse von Fahrzeug ${state.active + 1}</legend><div class="cls">` +
    data.classes.map((k) => `<label class="cls__opt"><input type="radio" name="fz-cls" value="${k.id}" ${v.cls === k.id ? 'checked' : ''}>
      ${silSvg(k.id)}
      <span>${esc(k.name)} <small>×${String(k.mult).replace('.', ',')}</small></span></label>`).join('') + `</div></fieldset>`;
  h += `<h3 class="fz__h">Deine Fahrzeuge</h3><ul class="fz">` + state.vehicles.map((x, i) => {
    const li = lineItems(x); const sum = li.reduce((n, l) => n + l.price, 0);
    return `<li class="fz__item${i === state.active ? ' is-cur' : ''}">
      <button type="button" class="fz__pick" data-fz-pick="${i}" aria-pressed="${i === state.active}">
        <strong>Fahrzeug ${i + 1}</strong><span>${esc(clsById[x.cls]?.name ?? 'Klasse offen')}</span><span class="fz__sum">${Object.keys(x.items).length ? `${esc(Object.keys(x.items).map((k) => svcById[k]?.name).filter(Boolean).join(', '))} · zusammen ${euro(sum)}` : 'noch nichts gewählt'}</span></button>
      ${state.vehicles.length > 1 ? `<button type="button" class="fz__del" data-fz-del="${i}" aria-label="Fahrzeug ${i + 1} entfernen">✕</button>` : ''}</li>`;
  }).join('') + `</ul>`;
  if (state.vehicles.length < 4) h += `<button type="button" class="btn btn--ghost" data-fz-add>Weiteres Fahrzeug</button>`;
  body.innerHTML = h;
}
function renderKlasse() {
  $('[data-kl-body]').innerHTML = `<div class="cls">` + data.classes.map((k) => `<button type="button" class="cls__opt cls__btn" data-kl="${k.id}">
      ${silSvg(k.id)}
      <span>${esc(k.name)}</span><small>${esc(k.ex)}</small></button>`).join('') + `</div>`;
}
function bindKlasse() {
  $('[data-kl-body]').addEventListener('click', (e) => {
    const b = e.target.closest('[data-kl]'); if (!b) return;
    veh().cls = b.dataset.kl; save(); renderHud();
    const go = pending; pending = null;
    closeSheet();
    setTimeout(() => go?.(), 240);
  });
}
function vehicleChanged() { save(); renderHud(false); syncPaint('sanft'); renderFahrzeug(); }
function bindFahrzeug() {
  const body = $('[data-fz-body]');
  body.addEventListener('change', (e) => {
    if (e.target.name === 'fz-cls') { veh().cls = e.target.value; save(); renderHud(); renderFahrzeug(); setTimeout(() => { if (current === 'fahrzeug') closeSheet(); }, 320); }
  });
  body.addEventListener('click', (e) => {
    const p = e.target.closest('[data-fz-pick]');
    if (p) { state.active = +p.dataset.fzPick; vehicleChanged(); return; }
    const d = e.target.closest('[data-fz-del]');
    if (d) { const i = +d.dataset.fzDel; state.vehicles.splice(i, 1); state.active = Math.min(state.active, state.vehicles.length - 1); vehicleChanged(); return; }
    if (e.target.closest('[data-fz-add]')) {
      const id = Math.max(...state.vehicles.map((x) => x.id)) + 1;
      state.vehicles.push({ id, cls: veh().cls, items: {} }); state.active = state.vehicles.length - 1;
      vehicleChanged();
      toast(`Fahrzeug ${state.active + 1} steht jetzt in der Box.`);
    }
  });
}

/* ================= Auftrag ================= */
function ticketHtml() {
  const t = totals(); let h = '';
  state.vehicles.forEach((v, i) => {
    const li = lineItems(v); if (!li.length) return;
    h += `<div class="tk__veh"><p class="tk__vh">Fahrzeug ${i + 1} · ${esc(clsById[v.cls]?.name ?? 'Klasse offen')}</p><ul>` +
      li.map((l) => `<li><span>${esc(l.label)}${l.extra ? `<small>${esc(l.extra)}</small>` : ''}</span><b>${euro(l.price)}</b></li>`).join('') + `</ul></div>`;
  });
  if (!h) return `<p class="tk__empty">Noch keine Leistung gewählt. Du kannst trotzdem einen Termin anfragen, etwa für eine Beratung, oder vorher in der Box Leistungen und Preise ansehen.</p>`;
  if (t.discount) h += `<p class="tk__line"><span>Rabatt ${esc(resolveCode(state.code)?.code ?? '')}</span><b>−${euro(t.discount)}</b></p>`;
  h += `<p class="tk__line tk__sum"><span>Summe (ab)</span><b>${euro(t.total)}</b></p>`;
  return h;
}
// Nach dem Absenden bleibt der Bon stehen, bis etwas Neues im Auftrag ist (oder „Neuer Auftrag“)
function neuerAuftrag() {
  $('[data-done]').hidden = true; $('[data-order]').hidden = false; $('[data-ticket]').closest('.slot').hidden = false; renderTicket(true);
}
// Kassenbon an der Kasse in der Box
function renderBon() {
  const list = $('[data-bon-list]'); if (!list) return;
  const items = state.vehicles.flatMap((v) => lineItems(v));
  list.innerHTML = items.length
    ? items.slice(0, 5).map((l) => `<li><span>${esc(l.label.replace(/^\+ /, '+'))}</span><b>${euro(l.price)}</b></li>`).join('') + (items.length > 5 ? `<li><span>… und ${items.length - 5} mehr</span></li>` : '')
    : '<li><span>noch leer</span></li>';
  const t = totals();
  if (t.discount) list.insertAdjacentHTML('beforeend', `<li class="bon__disc"><span>Rabatt</span><b>−${euro(t.discount)}</b></li>`);
  $('[data-bon-sum]').textContent = euro(t.total);
}
function printBon(el) {
  el.classList.remove('is-print'); void el.offsetWidth; if (!reduced()) el.classList.add('is-print');
}
function renderTicket(print = false) {
  const tk = $('[data-ticket]'); tk.innerHTML = ticketHtml();
  if (print) printBon(tk);
  const t = totals();
  $('[data-o-sum]').textContent = euro(t.total);
  $('[data-o-count]').textContent = t.count ? `${t.count} Leistung${t.count === 1 ? '' : 'en'}` : 'Noch nichts gewählt';
  paintCodeMsg();
}
// Aktionscode-Feld: prüft live, setzt state.code nur bei gültigem Code und zeigt das Ergebnis neben dem Feld
const CODE_HINT = 'Hast du einen Code, etwa von einer Aktion oder aus dem Spiel? Hier eintragen, der Rabatt erscheint in der Summe.';
function paintCodeMsg(final = false, submit = false) {
  const el = $('#o-code'), msg = $('[data-code-msg]'); if (!el) return false;
  const raw = el.value, rc = resolveCode(raw);
  let bad = false, txt = CODE_HINT, cls = '';
  if (!raw.trim()) { /* leer: Hinweis */ }
  else if (rc) {
    const t = totals();
    txt = t.discount
      ? `✓ Code gültig: −${site.discount.percent} % auf Pflegeleistungen (nicht auf Folie), Ersparnis ${euro(t.discount)}.`
      : `✓ Code gültig: −${site.discount.percent} % auf Pflegeleistungen (nicht auf Folie). Der Rabatt erscheint, sobald eine Pflegeleistung im Auftrag ist.`;
    cls = 'is-ok';
  } else if (final || submit || raw.trim().length >= 9) { txt = 'Dieser Code wird nicht erkannt. Bitte prüfe die Schreibweise oder leere das Feld.'; cls = 'is-bad'; bad = final || submit; }
  if (final || submit) el.setAttribute('aria-invalid', cls === 'is-bad' ? 'true' : 'false'); else if (cls !== 'is-bad') el.setAttribute('aria-invalid', 'false');
  msg.textContent = txt; msg.className = `hint ${cls}`.trim();
  return bad;
}
function applyCodeField(final = false, submit = false) {
  const el = $('#o-code'); if (!el) return false;
  const rc = resolveCode(el.value), prev = state.code;
  state.code = rc ? rc.code : null;
  if (rc && final && el.value !== rc.code) el.value = rc.code;
  if (state.code !== prev) { save(); renderHud(); }
  const bad = paintCodeMsg(final, submit);
  renderTicket();
  return submit && bad;
}
function bindOrder() {
  const f = $('[data-order]');
  const date = $('#o-date');
  const tomorrow = new Date(); tomorrow.setDate(tomorrow.getDate() + 1);
  // lokales Datum (toISOString wäre UTC: zwischen 0 und 1 Uhr stünde sonst „heute“ als frühester Tag)
  date.min = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, '0')}-${String(tomorrow.getDate()).padStart(2, '0')}`;
  const saved = store.get(FORM_KEY) || {};
  for (const [k, val] of Object.entries(saved)) {
    const el = f.elements[k]; if (!el || k === 'privacy') continue;
    if (el.type === 'checkbox') el.checked = !!val; else el.value = val;
  }
  f.addEventListener('input', () => {
    const o = {};
    for (const el of f.elements) if (el.name && el.name !== 'privacy') o[el.name] = el.type === 'checkbox' ? el.checked : el.value;
    store.set(FORM_KEY, o);
  });
  const codeEl = f.elements.code;
  codeEl.addEventListener('input', () => applyCodeField());
  codeEl.addEventListener('blur', () => applyCodeField(true));
  applyCodeField();
  const setErr = (el, errId, bad) => { el?.setAttribute('aria-invalid', bad ? 'true' : 'false'); $(`#${errId}`).hidden = !bad; return bad; };
  f.addEventListener('submit', (e) => {
    e.preventDefault();
    const els = f.elements; let bad = false;
    bad = setErr(els.name, 'e-name', !els.name.value.trim()) || bad;
    bad = setErr(els.tel, 'e-tel', els.tel.value.replace(/\D/g, '').length < 6) || bad;
    bad = setErr(els.email, 'e-mail', !!els.email.value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(els.email.value)) || bad;
    const d = els.date.value ? new Date(`${els.date.value}T12:00:00`) : null;
    bad = setErr(els.date, 'e-date', !d || d.getDay() === 0 || els.date.value < date.min) || bad;
    bad = setErr(els.privacy, 'e-privacy', !els.privacy.checked) || bad;
    bad = applyCodeField(true, true) || bad;
    if (bad) { f.querySelector('[aria-invalid="true"]')?.focus(); return; }
    const when = d.toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long' });
    const nr = `GL-${String(Math.floor(1000 + Math.random() * 9000))}`;
    const today = new Date().toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });
    $('[data-done-list]').innerHTML = `<div class="slot"><div class="slot__win"><div class="ticket" data-bon>` +
      `<p class="tk__brand">${esc(site.name)}</p><p class="tk__sub">Anfrage ${nr} · ${today}</p>` +
      (totals().count ? ticketHtml() : `<p class="tk__line"><span>Anfrage</span><b>Beratung vor Ort</b></p>`) +
      `<p class="tk__thanks">Danke für deine Anfrage! Wir melden uns innerhalb eines Werktags und bestätigen den Termin. Alle Preise sind Richtpreise („ab“), den genauen Preis nennen wir nach Sichtung des Fahrzeugs.</p></div></div></div>` +
      `<p class="tk__line"><span>Wunschtermin</span><b>${esc(when)}</b></p>` +
      (els.holbring.checked ? `<p class="tk__line"><span>Hol- und Bringservice</span><b>ja</b></p>` : '');
    const last = $('[data-last]'); last.textContent = `Deine Anfrage ${nr} ist bei uns. Dieser Auftrag wird eine neue Anfrage.`;
    f.hidden = true; last.hidden = true; $('[data-ticket]').closest('.slot').hidden = true;
    const done = $('[data-done]'); done.hidden = false; done.focus({ preventScroll: true }); $('#sheet-auftrag').scrollTop = 0; printBon($('[data-bon]'));
    store.del(FORM_KEY); f.reset();
    state = fresh(); save(); renderHud(); applyCodeField(); // das Auto fährt sauber vom Hof, das nächste kommt müde: beim Zurück in die Box
  });
  $('[data-new-order]').addEventListener('click', neuerAuftrag);
}

/* ================= Quersteher-Challenge (Pasterei) ================= */
// Auto in der Spiel-Farbe: gewählte Folie des aktiven Fahrzeugs, sonst Silber
function carColor() {
  const sel = state.vehicles[state.active]?.items?.folie ?? state.vehicles.map((v) => v.items.folie).find(Boolean);
  const c = sel?.color && sel.color !== 'original' ? colorById(sel.color) : null;
  if (!c) return null;
  return c.ramp?.[c.ramp.length >> 1] ?? /#[0-9a-f]{6}/i.exec(c.css || '')?.[0] ?? null;
}
function claimCode(code) {
  const inp = $('#o-code'); if (!inp) return;
  inp.value = code; inp.dispatchEvent(new Event('input', { bubbles: true }));
  openSheet('auftrag');
  toast(`Code ${code} übernommen: −${site.discount.percent} % auf Pflegeleistungen.`);
  setTimeout(() => { try { inp.scrollIntoView({ block: 'center', behavior: reduced() ? 'auto' : 'smooth' }); } catch (e) { console.error('[glanzleistung]', e); } }, 1500);
}
let qsLoading = false;
async function launchGame() {
  if (window.__qsOpen || qsLoading) return;
  qsLoading = true;
  try {
    const mod = await import('./quersteher/game.js');
    await mod.start({ color: carColor(), assetBase: `${import.meta.env.BASE_URL}media/quersteher/`, onClaim: claimCode, debug: location.search.includes('qsdebug') });
  } catch (err) { toast('Das Spiel konnte nicht geladen werden. Bitte versuch es noch einmal.'); }
  qsLoading = false;
}
// Einstieg: Auto auf dem Parkplatz der Karte (Station „Anfahrt“). Es dreht Kreise, 1 s halten = Handbremse = Spiel.
// Kurzer Tipp antwortet (Lichthupe und „Festhalten!“). Die Zeile im Panel startet das Spiel direkt.
let qsHintT = 0;
function bindQs() {
  const hook = $('[data-qs-hook]'); if (!hook) return;
  let t = 0, kurzT = 0;
  const cancel = () => { clearTimeout(t); hook.classList.remove('is-press'); };
  const los = () => { cancel(); hook.classList.remove('is-kurz'); try { navigator.vibrate?.([20, 40, 20]); } catch (e) { console.error('[glanzleistung]', e); } launchGame(); };
  hook.addEventListener('pointerdown', (e) => { e.stopPropagation(); cancel(); hook.classList.remove('is-runde', 'is-kurz'); hook.classList.add('is-press'); try { navigator.vibrate?.(10); } catch (e) { console.error('[glanzleistung]', e); } t = setTimeout(los, 1000); });
  hook.addEventListener('pointerup', () => { if (hook.classList.contains('is-press')) { hook.classList.add('is-kurz'); clearTimeout(kurzT); kurzT = setTimeout(() => hook.classList.remove('is-kurz'), 2600); } cancel(); });
  for (const ev of ['pointerleave', 'pointercancel']) hook.addEventListener(ev, cancel);
  hook.addEventListener('contextmenu', (e) => e.preventDefault());
  hook.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); launchGame(); } });
  $('[data-qs-go]')?.addEventListener('click', launchGame);
}
function qsHint(on, id) {
  clearTimeout(qsHintT);
  const hook = $('[data-qs-hook]'); if (!hook) return;
  hook.classList.remove('is-runde', 'is-kurz', 'is-press');
  if (!on || id !== 'anfahrt') return;
  // Beim Ankommen zwei Runden drehen, später noch zweimal (nicht endlos: WCAG 2.2.2)
  let n = 0;
  const runde = () => { hook.classList.remove('is-runde'); void hook.offsetWidth; hook.classList.add('is-runde'); if (++n < 3) qsHintT = setTimeout(runde, 11000); };
  if (!reduced()) runde();
  // Spiel im Hintergrund laden, damit es nach dem Halten sofort da ist
  import('./quersteher/game.js').then((m) => m.vorladen(`${import.meta.env.BASE_URL}media/quersteher/`)).catch((e) => console.error('[glanzleistung]', e));
}

/* ================= Zeiten ================= */
function berlinNow() {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Berlin', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date()).map((x) => [x.type, x.value]));
  const idx = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].indexOf(p.weekday);
  return { day: idx, min: (+p.hour % 24) * 60 + +p.minute };
}
const toMin = (t) => { const [h, m] = t.split(':').map(Number); return h * 60 + m; };
function openState() {
  const { day, min } = berlinNow(); const today = site.hours[day];
  if (today.open && min >= toMin(today.open) && min < toMin(today.close)) return { open: true, text: `Jetzt geöffnet, bis ${today.close} Uhr`, day };
  for (let i = 0; i < 8; i++) {
    const d = (day + i) % 7; const h = site.hours[d];
    if (!h.open) continue;
    if (i === 0 && min >= toMin(h.open)) continue;
    return { open: false, text: `Gerade geschlossen. Wieder offen ${i === 0 ? 'heute' : i === 1 ? 'morgen' : `am ${h.day}`} ab ${h.open} Uhr`, day };
  }
  return { open: false, text: 'Gerade geschlossen', day };
}
function renderStatus() {
  const s = openState();
  const el = $('[data-status]'); el.textContent = s.text; el.classList.toggle('is-open', s.open);
  $$('#sheet-zeiten tr[data-day]').forEach((tr) => tr.classList.toggle('is-today', +tr.dataset.day === s.day));
  for (const n of $$('[data-neon-state]')) { n.textContent = s.open ? 'Offen' : 'Zu'; n.classList.toggle('is-closed', !s.open); }
}

/* ================= Kundenstimmen: Schlüsselanhänger ================= */
function bindBook() {
  const n = content.reviews.length;
  const geh = async (d) => {
    const sh = stage.shot; if (!sh || sh.name !== 'schluessel' || sh.voll < 1) return; // erst ankommen, dann weiter
    page = (page + d + n) % n; $('[data-pager-n]').textContent = `Schlüssel ${page + 1} von ${n}`;
    const token = ++camToken; const from = { ...sh.cam }, to = shotTarget('schluessel');
    await run(620, token, (p) => { sh.cam = lerpCam(from, to, ease(p)); applyCam(); });
  };
  document.addEventListener('click', (e) => { const b = e.target.closest('[data-page]'); if (b) geh(+b.dataset.page); });
  document.addEventListener('keydown', (e) => { if (current === 'stimmen' && /^Arrow(Left|Right)$/.test(e.key)) geh(e.key === 'ArrowRight' ? 1 : -1); });
  let x0 = null; // Wischen über den Anhänger
  document.addEventListener('pointerdown', (e) => { x0 = current === 'stimmen' && !e.target.closest('dialog, button') ? e.clientX : null; });
  document.addEventListener('pointerup', (e) => { if (x0 !== null && Math.abs(e.clientX - x0) > 36) geh(e.clientX < x0 ? 1 : -1); x0 = null; });
}

/* ================= Intro ================= */
function intro() {
  const box = $('[data-intro]'); const v = $('[data-intro-video]');
  const play = $('[data-intro-play]'); const skip = $('[data-intro-skip]');
  let ended = false;
  // Der Film ist mittig gerendert, die Box steht so, dass das ganze Auto neben den Knöpfen Platz hat.
  // Der Versatz läuft in der letzten Kamerafahrt des Films mit: am Ende liegt beides genau übereinander.
  const lage = () => {
    if (box.hidden || !stage.frame) return;
    const r = frameRect(); const a = cover(W, H, r), b = baseCam(r); const e = v.duration ? smooth(v.duration - 1.9, v.duration - 0.15, v.currentTime) : 0;
    v.style.width = `${W * a.s}px`; v.style.height = `${H * a.s}px`; v.style.transform = `translate(${a.tx + (b.tx - a.tx) * e}px, ${a.ty}px)`;
    if (!ended || !box.classList.contains('is-out')) requestAnimationFrame(lage);
  };
  const end = async () => {
    if (ended) return; ended = true;
    v.pause();
    // Nie auf ein leeres Bild überblenden: warten, bis die Box gezeichnet ist (höchstens 1,5 s)
    await Promise.race([boxReady, sleep(1500)]);
    box.classList.add('is-out');
    setTimeout(() => { box.hidden = true; }, reduced() ? 0 : 360);
    document.body.classList.remove('in-intro');
    stage.mode = 'off';
    $('[data-stage]').removeAttribute('inert');
    document.body.classList.add('is-ready');
    // Nahaufnahmen und Kamerafahrten im Hintergrund vorladen
    setTimeout(warm, 1200);
  };
  const begin = () => {
    const src = `${MEDIA}intro-${G.desk ? 'd' : 'm'}.mp4`;
    if (v.dataset.src !== src) { v.dataset.src = src; v.poster = `${MEDIA}poster-${G.desk ? 'd' : 'm'}.webp`; v.src = src; }
    ended = false; box.hidden = false; box.classList.remove('is-out'); play.hidden = true; document.body.classList.remove('is-ready');
    document.body.classList.add('in-intro'); $('[data-stage]').setAttribute('inert', '');
    stage.mode = 'off';
    if (reduced()) { end(); return; }
    try { v.currentTime = 0; } catch (e) { console.error('[glanzleistung]', e); }
    requestAnimationFrame(lage);
    const p = v.play();
    if (p?.catch) p.catch(() => { play.hidden = false; });
  };
  // Letzte 0,3 s: Intro blendet in die Box über (letztes Intro-Bild und Box-Bild sind fast gleich)
  v.addEventListener('timeupdate', () => { if (!ended && v.duration && v.duration - v.currentTime < 0.12) end(); });
  v.addEventListener('ended', end);
  v.addEventListener('error', end);
  skip.addEventListener('click', end);
  play.addEventListener('click', () => { play.hidden = true; v.play().catch(end); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !ended) end(); });
  $('[data-replay]').addEventListener('click', () => { closeSheet(); setTimeout(begin, 200); });
  begin();
}

/* ================= Klassische Ansicht ================= */
function bindClassic() {
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-classic-on]')) { closeSheet(); document.documentElement.classList.add('mode-classic'); document.body.classList.replace('is-game', 'is-doc'); scrollTo(0, 0); }
    if (e.target.closest('[data-classic-order]')) { document.documentElement.classList.remove('mode-classic'); document.body.classList.replace('is-doc', 'is-game'); layout(true); setTimeout(() => openSheet('auftrag'), 60); return; }
    if (e.target.closest('[data-classic-off]')) { document.documentElement.classList.remove('mode-classic'); document.body.classList.replace('is-doc', 'is-game'); layout(true); }
  });
}

/* ================= Start ================= */
export async function start() {
  bindSheets(); bindStation(); bindFahrzeug(); bindKlasse(); bindOrder(); bindQs(); bindBook(); bindClassic();
  renderHud(false); renderStatus(); setInterval(renderStatus, 60000);
  const buehne = initStage(); // zuerst die Bühne: der Film richtet sich nach ihrer Kamera
  intro();
  await buehne;
  // Fürs Spiel später: Rabattcode setzen (z. B. aus der Drift-Challenge)
  if (location.search.includes('gltest')) window.__gl = { stage, boxes, view, G, get M() { return M; }, state: () => state }; // nur für tests/*.cjs
  window.glanzleistung = { setCode(code) { const r = resolveCode(code); if (!r) return false; state.code = r.code; save(); renderHud(); renderTicket(); return true; } };
}
