// Der Tag als echter Film: je Uhrzeit eine kurze Szene, beim Scrollen harte Schnitte, nie Überblendung.
// Das Standbild jeder Szene ist ihr erstes Bild, deshalb ist der Schnitt sofort da, auch wenn das Video noch lädt.
const film = document.querySelector('.film');
const vids = [...document.querySelectorAll('[data-scene]')];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fmt = (m) => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(Math.floor(m) % 60).padStart(2, '0')}`;

if (film && vids.length) {
  const base = film.dataset.base;
  const stunden = [...document.querySelectorAll('.stunde[data-min]')];
  const min = stunden.map((s) => Number(s.dataset.min));
  const uhr = document.querySelector('[data-uhr]');
  const zeiten = [...document.querySelectorAll('.kopf__zeiten a')];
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
    line = below ? top + f.height + (vh - top - f.height) * 0.4 : vh * 0.5;
    tops = stunden.map((s) => s.getBoundingClientRect().top + scrollY);
    tops.push(document.querySelector('.tag').getBoundingClientRect().bottom + scrollY);
    scroll();
  }
  function scroll() {
    raf = 0;
    const y = scrollY + line, n = stunden.length;
    let i = tops.slice(0, n).filter((t) => y >= t).length;   // 0 = Auftakt
    if (cur >= 0 && Math.abs(i - cur) === 1 && Math.abs(y - tops[Math.max(i, cur) - 1]) < 14) i = cur; // an der Grenze nicht flackern
    request(i);
    // Die Uhr steht, solange man liest, und läuft dann bis zur nächsten Szene vor
    let m = min[0];
    if (i > 0) {
      const u = Math.max(0, Math.min(1, (y - tops[i - 1]) / (tops[i] - tops[i - 1])));
      m = min[i - 1] + ((min[i] ?? min[i - 1]) - min[i - 1]) * Math.max(0, (u - 0.55) / 0.45);
      if (i < n) m = Math.min(m, min[i] - 1);
    }
    const t = fmt(m);
    if (uhr.textContent !== t) uhr.textContent = t;
    zeiten.forEach((a, k) => (k === i - 1 && y < tops[n] ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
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
  window.__film = () => ({ scene: vids[cur]?.dataset.scene, t: vids[cur]?.currentTime, paused: vids[cur]?.paused, held, uhr: uhr.textContent });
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
    q.closest('li').classList.toggle('is-picked', n > 0);
  });
});

/* Öffnungsstatus nach Berliner Zeit */
const status = document.querySelector('[data-status]');
if (status) {
  const hours = JSON.parse(status.dataset.hours);
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'Europe/Berlin', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date()).map((x) => [x.type, x.value]));
  const day = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), now = Number(p.hour) * 60 + Number(p.minute);
  const heute = hours.find((h) => h.days.includes(day)), morgen = hours.find((h) => h.days.includes((day + 1) % 7));
  status.textContent = now >= heute.open && now < heute.close ? `Jetzt geöffnet, bis ${fmt(heute.close)} Uhr`
    : now < heute.open ? `Noch zu, wir öffnen um ${fmt(heute.open)} Uhr` : `Für heute zu, morgen ab ${fmt(morgen.open)} Uhr`;
}
