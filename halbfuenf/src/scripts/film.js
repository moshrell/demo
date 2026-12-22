// Lebende Auslage: zu jeder Ware läuft ihre eigene kurze Aufnahme. Beim Scrollen harte Schnitte, nie Überblendung.
// Das Standbild jeder Szene ist ihr erstes Bild, deshalb ist der Schnitt sofort da, auch wenn das Video noch lädt.
const film = document.querySelector('.film');
const vids = [...document.querySelectorAll('[data-scene]')];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

if (film && vids.length) {
  const base = film.dataset.base;
  const ware = [...document.querySelectorAll('.stueck')];
  const schild = document.querySelector('[data-schild]');
  const gruppen = [...document.querySelectorAll('.kopf__regal a')];
  const btn = document.querySelector('[data-film-pause]');
  const net = navigator.connection;
  const save = !!net && (net.saveData || /2g/.test(net.effectiveType || ''));
  let cur = -1, want = 0, lastCut = -1000, timer = 0, on = true, held = calm || save, tops = [], line = 0, raf = 0;

  vids.forEach((v) => { v.poster = `${base}${v.dataset.scene}.webp`; });
  function load(v) {
    if (!v || v.hasAttribute('src')) return;
    v.src = `${base}${v.dataset.scene}.mp4`;
    v.preload = 'auto';
    v.load();
  }
  function play(i) {
    const v = vids[i];
    if (!v || held || !on) return;
    load(v);
    const p = v.play();
    if (p) p.catch((e) => { if (e.name !== 'AbortError' && e.name !== 'NotAllowedError') console.error('[film] Szene', v.dataset.scene, e); });
  }
  function cut(i) {
    if (i === cur) return;
    const old = vids[cur], v = vids[i];
    cur = i; lastCut = performance.now();
    if (v.readyState && v.currentTime) v.currentTime = 0;
    v.classList.add('is-cut');
    const w = ware[i - 1]; // das Preisschild wechselt genau mit dem Schnitt
    schild.hidden = !w;
    if (w) schild.textContent = w.dataset.preis;
    ware.forEach((x) => x.classList.toggle('ist-dran', x === w));
    if (old) { old.classList.remove('is-cut'); old.pause(); }
    play(i);
  }
  // Beim schnellen Durchscrollen nicht flackern: höchstens ein Schnitt alle 180 ms
  function request(i) {
    want = i;
    if (i === cur) { clearTimeout(timer); timer = 0; return; }
    const rest = 180 - (performance.now() - lastCut);
    if (rest <= 0) cut(i);
    else if (!timer) timer = setTimeout(() => { timer = 0; cut(want); }, rest);
  }
  // Leselinie: unter dem Bild (Telefon) oder in der Bildschirmmitte (Bild links). Dort wechselt die Szene.
  function measure() {
    const f = film.getBoundingClientRect(), vh = innerHeight;
    const below = f.width > innerWidth * 0.9;
    const top = parseFloat(getComputedStyle(film).top) || 0;
    line = below ? top + f.height + Math.min(90, (vh - top - f.height) * 0.4) : vh * 0.5;
    tops = ware.map((s) => s.getBoundingClientRect().top + scrollY);
    tops.push(document.querySelector('.tag').getBoundingClientRect().bottom + scrollY);
    scroll();
  }
  function scroll() {
    raf = 0;
    const y = scrollY + line, n = ware.length;
    let i = tops.slice(0, n).filter((t) => y >= t).length;   // 0 = Auftakt
    if (cur >= 0 && Math.abs(i - cur) === 1 && Math.abs(y - tops[Math.max(i, cur) - 1]) < 14) i = cur; // an der Grenze nicht flackern
    request(i);
    const im = y < tops[n];
    gruppen.forEach((a) => (im && ware[i - 1]?.dataset.gruppe === a.dataset.gruppe ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
  }
  // Nächste Szene laden, sobald die laufende sicher spielt
  vids.forEach((v, i) => v.addEventListener('canplaythrough', () => {
    if (i === cur && !save && !held) { load(vids[i + 1]); }
  }));
  function label() {
    if (!btn) return;
    btn.setAttribute('aria-label', held ? 'Film abspielen' : 'Film anhalten');
    btn.classList.toggle('is-held', held);
  }
  btn?.addEventListener('click', () => { held = !held; label(); if (held) vids[cur]?.pause(); else play(cur); });
  // Stromsparmodus am iPhone verbietet den Selbststart: bei der ersten Berührung nachholen
  addEventListener('touchend', () => { if (!held && vids[cur]?.paused) play(cur); }, { passive: true });

  new IntersectionObserver(([e]) => { on = e.isIntersecting; if (on) play(cur); else vids[cur]?.pause(); }).observe(film);
  new ResizeObserver(measure).observe(document.querySelector('.tag'));
  addEventListener('resize', measure);
  addEventListener('scroll', () => { raf ||= requestAnimationFrame(scroll); }, { passive: true });
  label(); measure();
  window.__film = () => ({ scene: vids[cur]?.dataset.scene, t: vids[cur]?.currentTime, paused: vids[cur]?.paused, held, schild: schild.hidden ? '' : schild.textContent });
}

/* Zähler im Film: dieselbe Tüte wie im Formular */
const form = document.querySelector('#tuete-form');
document.addEventListener('click', (e) => {
  const b = e.target.closest('.qty--film [data-d]');
  if (!b || !form) return;
  const input = form.elements[b.closest('.qty--film').dataset.for];
  input.value = String(Math.max(0, Math.min(20, (parseInt(input.value, 10) || 0) + Number(b.dataset.d))));
  input.dispatchEvent(new Event('input', { bubbles: true }));
});
document.addEventListener('tuete', ({ detail }) => {
  document.querySelector('[data-kopf-summe]').textContent = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(detail.cents / 100);
  document.querySelectorAll('.qty--film').forEach((q) => {
    const n = detail.items[q.dataset.for] || 0;
    q.querySelector('output').textContent = n;
    q.classList.toggle('ist-leer', n === 0);
    q.closest('.stueck').classList.toggle('is-picked', n > 0);
  });
});

/* Öffnungsstatus nach Berliner Zeit */
const fmt = (m) => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(Math.floor(m) % 60).padStart(2, '0')}`;
const status = document.querySelector('[data-status]');
if (status) {
  const hours = JSON.parse(status.dataset.hours);
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'Europe/Berlin', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date()).map((x) => [x.type, x.value]));
  const day = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), now = Number(p.hour) * 60 + Number(p.minute);
  const heute = hours.find((h) => h.days.includes(day)), morgen = hours.find((h) => h.days.includes((day + 1) % 7));
  status.textContent = now >= heute.open && now < heute.close ? `Jetzt geöffnet, bis ${fmt(heute.close)} Uhr`
    : now < heute.open ? `Noch zu, wir öffnen um ${fmt(heute.open)} Uhr` : `Für heute zu, morgen ab ${fmt(morgen.open)} Uhr`;
}
