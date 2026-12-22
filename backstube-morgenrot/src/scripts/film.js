// Der Tag als echter Film: je Uhrzeit eine kurze Szene, beim Scrollen harte Schnitte, nie Überblendung.
// v = Telefon und Hochformat (3:4), h = Querformat (16:9). Das Standbild jeder Szene ist ihr erstes Bild,
// deshalb ist der Schnitt sofort da, auch wenn das Video noch lädt.
const stage = document.querySelector('.stage');
const vids = [...document.querySelectorAll('[data-scene]')];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

if (stage && vids.length) {
  const base = stage.dataset.base;
  const slots = [...document.querySelectorAll('.slot')];
  const btn = document.querySelector('[data-film-pause]');
  const net = navigator.connection;
  const save = !!net && (net.saveData || /2g/.test(net.effectiveType || ''));
  let key = '', cur = -1, want = 0, lastCut = -1000, timer = 0, on = true, held = calm || save, tops = [];

  function format() {
    const r = stage.querySelector('.film').getBoundingClientRect();
    const k = r.width / r.height < 1.15 ? 'v' : 'h';
    if (k === key) return;
    key = k;
    vids.forEach((v) => {
      v.poster = `${base}${v.dataset.scene}-${k}.webp`;
      if (v.hasAttribute('src')) { v.removeAttribute('src'); v.load(); }
    });
    if (cur >= 0) play(cur);
  }
  function load(v) {
    if (!v || v.hasAttribute('src')) return;
    v.src = `${base}${v.dataset.scene}-${key}.mp4`;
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
  function measure() {
    tops = slots.map((s) => s.getBoundingClientRect().top + scrollY);
    format(); scroll();
  }
  function scroll() {
    const vh = stage.offsetHeight, y = scrollY + vh / 2;
    let i = tops.filter((t) => y >= t).length;            // 0 = Auftakt
    if (cur >= 0 && Math.abs(i - cur) === 1) {            // an der Grenze nicht hin und her springen
      const edge = tops[Math.max(i, cur) - 1];
      if (Math.abs(y - edge) < vh * 0.03) i = cur;
    }
    request(i);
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

  new IntersectionObserver(([e]) => { on = e.isIntersecting; if (on) play(cur); else vids[cur]?.pause(); }).observe(stage);
  new ResizeObserver(measure).observe(stage.querySelector('.film'));
  new ResizeObserver(measure).observe(document.querySelector('.track'));
  addEventListener('scroll', scroll, { passive: true });
  label(); measure();
  window.__film = () => ({ key, scene: vids[cur]?.dataset.scene, t: vids[cur]?.currentTime, paused: vids[cur]?.paused, held, loaded: vids.filter((v) => v.readyState > 2).length });
}
