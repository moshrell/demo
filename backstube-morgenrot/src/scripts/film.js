// Testseite film/: der Tag als Blender-Film (_blender/backstube). Zwei Bildsätze:
// h (Querformat, Desktop) und v (Hochformat 4:5, Telefon). Die ganze Backstube bleibt immer im Bild:
// Zuschnitt nur bis an den Rand des „sicheren“ Bereichs, sonst lieber etwas Rand.
const canvas = document.querySelector('[data-film]');
const stage = document.querySelector('.stage');
const SETS = {
  h: { w: 1120, h: 625, safe: [0.05, 0.12, 0.95, 0.92] },
  v: { w: 720, h: 900, safe: [0.015, 0.13, 0.985, 0.93] },
};
const T0 = 270;
const T1 = 1110;

if (canvas && stage) {
  const ctx = canvas.getContext('2d');
  const N = Number(canvas.dataset.n);
  const base = canvas.dataset.base;
  let set = null;
  let imgs = [];
  let minute = T0;
  let drawn = '';
  let timers = [];

  const ready = (im) => im && im.complete && im.naturalWidth > 0;

  function useSet(key) {
    if (set && set.key === key) return;
    timers.forEach(clearTimeout);
    set = { key, ...SETS[key] };
    imgs = new Array(N);
    // erst jedes 8. Bild (Scrollen geht sofort), dann die Lücken; nahe der aktuellen Zeit zuerst
    const order = [];
    for (const step of [8, 4, 2, 1]) for (let i = 0; i < N; i += step) if (!order.includes(i)) order.push(i);
    timers = order.map((i, k) => setTimeout(() => {
      const im = new Image();
      im.decoding = 'async';
      im.onload = () => { drawn = ''; draw(); };
      im.src = `${base}${key}/${String(i).padStart(3, '0')}.webp`;
      imgs[i] = im;
    }, k < 18 ? 0 : (k - 18) * 25));
    drawn = '';
  }

  function nearest(i) {
    for (let d = 0; d < N; d++) {
      if (ready(imgs[i - d])) return imgs[i - d];
      if (ready(imgs[i + d])) return imgs[i + d];
    }
    return null;
  }

  function layout() {
    const cw = canvas.width;
    const ch = canvas.height;
    const [sx0, sy0, sx1, sy1] = set.safe;
    const cover = Math.max(cw / set.w, ch / set.h);
    const contain = Math.min(cw / set.w, ch / set.h);
    const fit = Math.min(cw / ((sx1 - sx0) * set.w), ch / ((sy1 - sy0) * set.h));
    const s = Math.max(contain, Math.min(cover, fit));
    const W = set.w * s;
    const H = set.h * s;
    const place = (c, size, a, b, full) => {
      const want = c / 2 - ((a + b) / 2) * full * s;
      return size >= c ? Math.min(0, Math.max(c - size, want)) : (c - size) / 2;
    };
    return { x: place(cw, W, sx0, sx1, set.w), y: place(ch, H, sy0, sy1, set.h), W, H };
  }

  function draw() {
    if (!set || !canvas.width) return;
    const f = ((Math.min(T1, Math.max(T0, minute)) - T0) / (T1 - T0)) * (N - 1);
    const i = Math.floor(f);
    const j = Math.min(N - 1, i + 1);
    const key = `${canvas.width}x${canvas.height}:${f.toFixed(3)}`;
    if (key === drawn) return;
    const a = nearest(i);
    if (!a) return;
    const L = layout();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.globalAlpha = 1;
    ctx.drawImage(a, L.x, L.y, L.W, L.H);
    if (ready(imgs[i]) && ready(imgs[j]) && j !== i && f > i) {
      ctx.globalAlpha = f - i;
      ctx.drawImage(imgs[j], L.x, L.y, L.W, L.H);
      ctx.globalAlpha = 1;
    }
    drawn = key;
  }

  function size() {
    const r = canvas.getBoundingClientRect();
    const d = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(r.width * d);
    const h = Math.round(r.height * d);
    if (w && h && (w !== canvas.width || h !== canvas.height)) {
      canvas.width = w;
      canvas.height = h;
      drawn = '';
    }
    if (w && h) useSet(r.width / r.height < 1.05 ? 'v' : 'h');
    draw();
  }

  stage.addEventListener('daymin', (e) => {
    minute = e.detail;
    draw();
  });
  if ('ResizeObserver' in window) new ResizeObserver(size).observe(canvas);
  window.addEventListener('resize', size);
  size();
}
