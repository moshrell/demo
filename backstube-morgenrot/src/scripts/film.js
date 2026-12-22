// Der Tag als Blender-Film (_blender/backstube2): ganze Bilder nach Scroll-Position, nie zwei ineinander geblendet.
// v = Telefon und Hochformat (4:5), h = Querformat (16:9, rechts Platz für die Karten).
const canvas = document.querySelector('[data-film]');
const stage = document.querySelector('.stage');
const SETS = { h: { w: 1280, h: 720 }, v: { w: 720, h: 900 } };
// Bild, das in der Mitte jedes Abschnitts steht: Ofen, Brot, Frühstück, Mittag, Kuchen, Tüte
const STOPS = [26, 62, 90, 117, 145, 179];
const INTRO = 13;            // so weit läuft der Film beim Öffnen von selbst: der Teig geht auf
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

if (canvas && stage) {
  const ctx = canvas.getContext('2d');
  const N = Number(canvas.dataset.n);
  const base = canvas.dataset.base;
  const net = navigator.connection;
  const save = !!net && (net.saveData || /2g/.test(net.effectiveType || ''));
  const slots = [...document.querySelectorAll('.slot')];
  const poster = stage.querySelector('.film__poster');
  let key = '', S = null, img = [], busy = new Set(), gen = 0;
  let target = 0, cur = 0, shown = -1, last = 0, raf = 0, on = true, ys = [], t0 = 0, box = null;

  function use(k) {
    if (k === key) return;
    key = k; S = SETS[k]; img = new Array(N); busy = new Set(); gen++; shown = -1;
    for (let j = 0; j < 5; j++) loader(gen);
  }
  // Zuerst der Anfang (läuft von selbst), dann ein grobes Raster, dann die Lücken nahe der Leseposition
  function next() {
    if (!save) for (let i = 0; i <= INTRO; i++) if (!img[i] && !busy.has(i)) return i;
    for (const st of save ? [16, 8, 4] : [16, 8, 4, 2, 1]) {
      let b = -1, bd = 1e9;
      for (let i = 0; i < N; i += st) if (!img[i] && !busy.has(i) && Math.abs(i - target) < bd) { bd = Math.abs(i - target); b = i; }
      if (b >= 0) return b;
    }
    return -1;
  }
  async function loader(g) {
    for (let i = next(); i >= 0 && g === gen; i = next()) {
      busy.add(i);
      const im = new Image();
      try {
        // __filmSrc: Vorschau-Artefakt liefert die Bilder in Paketen statt einzeln
        im.src = window.__filmSrc ? await window.__filmSrc(key, i) : `${base}${key}/${String(i).padStart(3, '0')}.webp`;
        await im.decode();
      } catch (e) { console.error('[film] Bild', i, e); continue; }
      if (g !== gen) return;
      img[i] = im; busy.delete(i); kick();
    }
  }
  function nearest(i) {
    for (let d = 0; d < N; d++) { if (img[i - d]) return i - d; if (img[i + d]) return i + d; }
    return -1;
  }

  function measure() {
    const r = canvas.getBoundingClientRect();
    if (!r.width || !r.height) return;
    use(r.width / r.height < 1.15 ? 'v' : 'h');
    const d = Math.min(devicePixelRatio || 1, 2), k = Math.max(r.width / S.w, r.height / S.h);
    const W = Math.round(r.width * d), H = Math.round(r.height * d);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    ctx.setTransform(d, 0, 0, d, 0, 0);
    // oben deckt die Kopfleiste ohnehin ab: Überschuss oben wegschneiden, die Theke bleibt ganz
    box = { w: S.w * k, h: S.h * k, x: (r.width - S.w * k) / 2, y: (r.height - S.h * k) * (key === 'v' ? 0.35 : 0.5), cw: r.width, ch: r.height };
    ys = slots.map((s) => { const q = s.getBoundingClientRect(); return q.top + scrollY + q.height / 2; });
    shown = -1; scroll();
  }
  function scroll() {
    const vh = stage.offsetHeight, y = scrollY + vh / 2;
    const P = [[vh / 2, 0], ...ys.map((v, i) => [v, STOPS[i]])];
    let f = N - 1;
    for (let i = 0; i < P.length - 1; i++) {
      if (y <= P[i + 1][0]) { const u = Math.max(0, (y - P[i][0]) / (P[i + 1][0] - P[i][0])); f = P[i][1] + (P[i + 1][1] - P[i][1]) * u; break; }
    }
    target = f; kick();
  }
  function draw() {
    const i = nearest(Math.round(cur));
    if (i < 0 || i === shown || !box) return;
    ctx.clearRect(0, 0, box.cw, box.ch);
    ctx.drawImage(img[i], box.x, box.y, box.w, box.h);
    shown = i;
    if (poster) poster.style.visibility = 'hidden';
  }
  function tick(t) {
    raf = 0;
    const dt = Math.min(0.1, (t - last) / 1000 || 0.016);
    last = t;
    let goal = target, more = false;
    if (!calm && goal < INTRO) {
      if (!t0 && img[INTRO]) t0 = t + 500;
      const u = t0 ? Math.min(1, Math.max(0, (t - t0) / 3200)) : 0;
      goal = Math.max(goal, INTRO * (1 - (1 - u) * (1 - u)));
      more = u < 1;
    }
    cur += (goal - cur) * (calm ? 1 : 1 - Math.exp(-dt * 13));
    if (Math.abs(goal - cur) < 0.05) cur = goal;
    draw();
    if (cur !== goal || more) kick();
  }
  function kick() {
    if (raf || !on) return;
    if (performance.now() - last > 200) last = performance.now() - 16;
    raf = requestAnimationFrame(tick);
  }
  new IntersectionObserver(([e]) => { on = e.isIntersecting; kick(); }, { rootMargin: '20% 0px' }).observe(stage);
  new ResizeObserver(measure).observe(canvas);
  new ResizeObserver(measure).observe(document.querySelector('.track'));
  addEventListener('scroll', scroll, { passive: true });
  measure();
  window.__film = () => ({ key, target, cur, shown, loaded: img.filter(Boolean).length });
}
