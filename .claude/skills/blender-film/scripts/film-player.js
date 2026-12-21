// Кадры Blender на canvas по скроллу. Собрано из calenberg (плавность, порядок загрузки), treppauf (остановки) и backstube (безопасная зона).
//
//   <section class="film" style="height:420svh"><div class="buehne" style="position:sticky;top:0;height:100svh">
//     <img class="poster" src=".../tel/0000.webp" alt="Что на картинке" width="720" height="1280"><canvas aria-hidden="true"></canvas>
//   </div></section>
//
//   film(section, { sets: { tel: { dir, n, w, h }, pc: { dir, n, w, h } }, pick: (r) => r < 1 ? 'tel' : 'pc',
//                   fit: 'cover' | 'contain', timeline: (p) => 0..1, onFrame: ({ p, i, box }) => {} })
// timeline: доля прокрутки -> доля фильма; здесь делаются остановки. box = где кадр лежит на экране, для кнопок поверх (координаты из filmkit.project).
export function film(section, o) {
  const stage = section.firstElementChild, cv = stage.querySelector('canvas'), ctx = cv.getContext('2d');
  const poster = stage.querySelector('.poster');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const save = !!navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType || ''));
  const pad = o.pad || 4;
  let key = '', S = null, img = [], busy = new Set(), gen = 0;
  let target = 0, cur = 0, shown = -1, last = 0, raf = 0, on = false, box = { x: 0, y: 0, w: 0, h: 0 };

  function use(k) {
    if (k === key) return;
    const at = S ? cur / (S.n - 1) : 0;
    key = k; S = o.sets[k]; img = new Array(S.n); busy = new Set(); gen++; shown = -1; cur = at * (S.n - 1);
    for (let j = 0; j < 4; j++) loader(gen);
  }
  // Сначала редкая сетка (каждый 32-й, 16-й ...), внутри неё ближайшие к месту, где сейчас посетитель: листать можно сразу.
  function next() {
    for (const st of save ? [16, 8, 4] : [32, 16, 8, 4, 2, 1]) {
      let b = -1, bd = 1e9;
      for (let i = 0; i < S.n; i += st) if (!img[i] && !busy.has(i) && Math.abs(i - target) < bd) { bd = Math.abs(i - target); b = i; }
      if (b >= 0) return b;
    }
    return -1;
  }
  async function loader(g) {
    for (let i = next(); i >= 0 && g === gen; i = next()) {
      busy.add(i);
      const im = new Image(); im.src = `${S.dir}/${String(i).padStart(pad, '0')}.webp`;
      try { await im.decode(); } catch { continue; }                 // битый кадр остаётся в busy: не зациклиться на нём
      if (g !== gen) return;
      img[i] = im; busy.delete(i); kick();
    }
  }
  function nearest(i) { for (let d = 0; d < S.n; d++) { if (img[i - d]) return i - d; if (img[i + d]) return i + d; } return -1; }

  function measure() {
    const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    use(o.pick(w / h));
    const d = Math.min(devicePixelRatio || 1, 2), k = (o.fit === 'contain' ? Math.min : Math.max)(w / S.w, h / S.h);
    box = { w: S.w * k, h: S.h * k, x: (w - S.w * k) / 2, y: (h - S.h * k) / 2 };
    const W = Math.round(w * d), H = Math.round(h * d);
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    ctx.setTransform(d, 0, 0, d, 0, 0); shown = -1; scroll();
  }
  function scroll() {
    // высота липкой сцены (svh), а не innerHeight: выезжающая адресная строка телефона не должна двигать фильм
    const span = Math.max(1, section.offsetHeight - stage.offsetHeight);
    const p = Math.min(1, Math.max(0, -section.getBoundingClientRect().top / span));
    target = Math.min(1, Math.max(0, o.timeline ? o.timeline(p) : p)) * (S.n - 1);
    o.onFrame?.({ p, i: Math.round(target), box }); kick();
  }
  function draw() {
    // только целые кадры: смешивание двух соседних даёт двойные контуры и вид дешёвого слайд-шоу
    const i = nearest(Math.round(cur)); if (i < 0 || i === shown) return;
    ctx.clearRect(0, 0, stage.clientWidth, stage.clientHeight);
    ctx.drawImage(img[i], box.x, box.y, box.w, box.h); shown = i;
    if (poster) poster.style.visibility = 'hidden';
  }
  function tick(t) {
    raf = 0; const dt = Math.min(0.1, (t - last) / 1000 || 0.016); last = t;
    cur += (target - cur) * (calm ? 1 : 1 - Math.exp(-dt * 16));      // по времени, одинаково на 60 и 120 Гц
    if (Math.abs(target - cur) < 0.05) cur = target;
    draw(); if (cur !== target) kick();
  }
  function kick() { if (!raf && on) { if (performance.now() - last > 200) last = performance.now() - 16; raf = requestAnimationFrame(tick); } }

  new IntersectionObserver(([e]) => { on = e.isIntersecting; kick(); }, { rootMargin: '20% 0px' }).observe(section);
  new ResizeObserver(measure).observe(stage);
  addEventListener('scroll', scroll, { passive: true });
  measure();
  return { state: () => ({ set: key, target, cur, shown, loaded: img.filter(Boolean).length, n: S.n }) };
}

// Остановки: [{ f: доля фильма, hold: экранов стоим }] -> timeline и высота секции в svh. perFilm = экранов прокрутки на весь фильм.
export function stops(list, perFilm = 5) {
  const seg = []; let y = 0, f = 0;
  for (const s of [...list, { f: 1, hold: 0 }]) {
    const len = (s.f - f) * perFilm; if (len > 0) { seg.push([y, y + len, f, s.f]); y += len; f = s.f; }
    if (s.hold) { seg.push([y, y + s.hold, f, f]); y += s.hold; }
  }
  const total = y;
  return { svh: Math.round((total + 1) * 100), timeline: (p) => { const u = p * total; for (const [a, b, c, d] of seg) if (u <= b) return c + (d - c) * (u - a) / (b - a); return 1; } };
}
