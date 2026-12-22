// Film «Aufstieg»: Vorspann läuft beim Öffnen einmal, danach zeigt jedes T sein gerechnetes Einzelbild. Keine Mischung zweier Bilder (doppelte Konturen).
import film from '../data/film.json';

export function initKino(box: HTMLElement, state: () => { T: number; post: number }, still: boolean) {
  const base = box.dataset.base!, cv = box.querySelector('canvas')!, ctx = cv.getContext('2d')!;
  const vid = box.querySelector('video')!, poster = box.querySelector('img')!;
  const N = film.n + film.post;
  const img: (HTMLImageElement | undefined)[] = new Array(N);
  const busy = new Set<number>();
  const con = (navigator as unknown as { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
  const spar = !!con && (!!con.saveData || /2g/.test(con.effectiveType || ''));
  let want = 0, shown = -1;
  cv.style.visibility = 'hidden';

  // erst ein grobes Raster über den ganzen Film, darin das Nächste zuerst: sofort blätterbar
  const next = () => {
    for (const st of spar ? [16, 8, 4] : [32, 16, 8, 4, 2, 1]) {
      let b = -1, bd = 1e9;
      for (let i = 0; i < N; i += st) if (!img[i] && !busy.has(i) && Math.abs(i - want) < bd) { bd = Math.abs(i - want); b = i; }
      if (b >= 0) return b;
    }
    return -1;
  };
  async function loader() {
    for (let i = next(); i >= 0; i = next()) {
      busy.add(i);
      const im = new Image(); im.src = `${base}t/${String(i).padStart(4, '0')}.webp`;
      try { await im.decode(); } catch { continue; } // defektes Bild bleibt in busy: nicht endlos versuchen
      img[i] = im; busy.delete(i);
    }
  }
  const nearest = (i: number) => { for (let d = 0; d < N; d++) { if (img[i - d]) return i - d; if (img[i + d]) return i + d; } return -1; };

  function size() {
    const d = Math.min(devicePixelRatio || 1, 2), w = Math.round(box.clientWidth * d), h = Math.round(box.clientHeight * d);
    if (w && h && (cv.width !== w || cv.height !== h)) { cv.width = w; cv.height = h; shown = -1; }
  }
  new ResizeObserver(size).observe(box); size();

  // Vorspann: endet genau auf Bild 0. Scrollen, reduzierte Bewegung, kein Autoplay oder lahmes Netz → sofort Bild 0
  let vor = true;
  const ende = () => { if (!vor) return; vor = false; vid.classList.add('weg'); setTimeout(() => vid.remove(), 400); };
  if (still) ende();
  else {
    vid.addEventListener('ended', ende); vid.addEventListener('error', ende, true);
    vid.play().catch(ende);
    setTimeout(() => { if (vid.currentTime < 0.05) ende(); }, 6000);
  }

  function frame() {
    requestAnimationFrame(frame);
    const { T, post } = state();
    if (vor && T > 0.03) ende();
    if (cv.style.visibility && (!vor || vid.currentTime > 0.1)) { cv.style.visibility = ''; poster.style.visibility = 'hidden'; } // vorher bliebe kurz Bild 0 statt des Vorspanns stehen
    want = Math.min(N - 1, Math.round(post > 0.002 ? film.n - 1 + post * film.post : T * film.fps));
    const i = nearest(want);
    if (i < 0 || i === shown || !box.clientWidth) return;
    const im = img[i]!, k = Math.max(cv.width / im.naturalWidth, cv.height / im.naturalHeight), w = im.naturalWidth * k, h = im.naturalHeight * k;
    ctx.drawImage(im, (cv.width - w) / 2, (cv.height - h) / 2, w, h); shown = i;
  }
  for (let k = 0; k < 4; k++) loader();
  requestAnimationFrame(frame);
}
