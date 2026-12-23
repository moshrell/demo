// Film «Aufstieg»: der Vorspann läuft beim Öffnen einmal, danach zeigt jedes T sein gerechnetes Einzelbild.
// Die Bilder kommen aus einem H.264-Strom (WebCodecs, 1 Bild je ~9 px Scrollweg). Webp-Raster: bis der Strom da ist und für Browser ohne WebCodecs.
// Zwei Fassungen mit gleichen Zeiten: hoch (Telefon, film/) und quer (Computer, film-pc/). initKino liefert eine Stoppfunktion für das Drehen des Geräts.
export interface Film { w: number; h: number; n: number; post: number; gop: number; seg: number; dicht: number; fps: number; codec: string; gr: number[] }
const VOR = 10;    // so viele Bilder in Laufrichtung vorab dekodieren

export function initKino(box: HTMLElement, film: Film, base: string, state: () => { T: number; post: number }, vorspann: boolean) {
  const N = film.n + film.post, G = film.gop, D = film.dicht, SEG = film.seg, FW = film.w, FH = film.h;
  const PLATZ = FW * FH > 1.2e6 ? 20 : 26; // dekodierte Bilder im Speicher
  let aus = false;
  const cv = box.querySelector('canvas')!, ctx = cv.getContext('2d', { alpha: false })!;
  const vid = box.querySelector('video'), poster = box.querySelector('img')!;
  const con = (navigator as unknown as { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
  const spar = !!con && (!!con.saveData || /2g/.test(con.effectiveType || ''));
  let want = 0, richt = 1, tempo = 0, shown = -1, shownRaster = false;
  cv.style.visibility = 'hidden';

  // ── Raster: grob über den ganzen Film, das Nächste zuerst ──
  const RN = Math.floor((N - 1) / D) + 1, bild: (HTMLImageElement | undefined)[] = new Array(RN), busy = new Set<number>();
  let stufen = [32, 16, 8], rasterLaeuft = 0;
  const naechstesRaster = () => {
    for (const st of stufen) {
      let b = -1, bd = 1e9;
      for (let i = 0; i < RN; i += st) if (!bild[i] && !busy.has(i) && Math.abs(i * D - want) < bd) { bd = Math.abs(i * D - want); b = i; }
      if (b >= 0) return b;
    }
    return -1;
  };
  const bild0 = new Image(); bild0.src = `${base}t/0000.webp`; bild0.decode().then(() => { bild[0] ??= bild0; }).catch((e) => console.error('[kino] Bild 0', e)); // sofort; der Rest wartet, bis der scharfe Strom Vorsprung hat
  async function rasterLader() {
    rasterLaeuft++;
    for (let i = naechstesRaster(); i >= 0 && !aus; i = naechstesRaster()) {
      busy.add(i);
      const im = new Image(); im.src = `${base}t/${String(i).padStart(4, '0')}.webp`;
      try { await im.decode(); } catch { continue; } // defektes Bild bleibt in busy: nicht endlos versuchen
      bild[i] = im; busy.delete(i);
    }
    rasterLaeuft--;
  }
  const nurRaster = () => { stufen = spar ? [16, 8, 4] : [32, 16, 8, 4, 2, 1]; if (!aus) while (rasterLaeuft < 4) rasterLader(); };

  // ── Strom: Teile laden, das Nächste in Laufrichtung zuerst ──
  const ST = Math.ceil(N / SEG), teil: (Uint8Array | undefined)[] = new Array(ST), versuch = new Array(ST).fill(0), laedt = new Set<number>();
  const ab = film.gr.map(() => 0); // Lage des Bildes in seinem Teil
  for (let i = 1; i < N; i++) ab[i] = i % SEG ? ab[i - 1] + film.gr[i - 1] : 0;
  function teileLaden() {
    while (laedt.size < 2 && !aus) {
      let b = -1, bd = spar ? 3 : 1e9; const m = want / SEG - 0.5;
      for (let k = 0; k < ST; k++) if (!teil[k] && !laedt.has(k) && versuch[k] < 3) { const d = (k - m) * richt >= -0.5 ? Math.abs(k - m) : Math.abs(k - m) * 2; if (d < bd) { bd = d; b = k; } }
      if (b < 0) return;
      const k = b; laedt.add(k); versuch[k]++;
      fetch(`${base}s/${String(k).padStart(2, '0')}.h264`).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.arrayBuffer(); })
        .then((d) => { teil[k] = new Uint8Array(d); }).catch((e) => console.error('[kino] Teil', k, e)).finally(() => { laedt.delete(k); teileLaden(); });
    }
  }

  // ── Dekoder: liefert Bilder in einen kleinen Vorrat aus Leinwänden (VideoFrames sofort schließen, sonst bleibt der Hardware-Dekoder stehen) ──
  const cfg = { codec: film.codec, codedWidth: FW, codedHeight: FH, optimizeForLatency: true };
  const vorrat = new Map<number, HTMLCanvasElement>(), frei: HTMLCanvasElement[] = [], offen = new Set<number>();
  let dec: VideoDecoder | null = null, letztes = -1, fehler = 0, bewegt = 0, spuelt = false;
  function platz(i: number): HTMLCanvasElement | null {
    const f = frei.pop(); if (f) return f;
    if (vorrat.size < PLATZ) { const c = document.createElement('canvas'); c.width = FW; c.height = FH; return c; }
    let w = -1, wd = Math.abs(i - want);
    for (const k of vorrat.keys()) { const d = Math.abs(k - want); if (d > wd) { wd = d; w = k; } }
    if (w < 0) return null;
    const c = vorrat.get(w)!; vorrat.delete(w); return c;
  }
  function start() {
    offen.clear(); letztes = -1; spuelt = false;
    dec = new VideoDecoder({
      output(f) {
        const i = f.timestamp; offen.delete(i); bewegt = performance.now();
        if (!vorrat.has(i)) { const c = platz(i); if (c) { c.getContext('2d', { alpha: false })!.drawImage(f, 0, 0, FW, FH); vorrat.set(i, c); } }
        f.close();
      },
      error(e) { console.error('[kino] Dekoder', e); dec = null; if (aus) return; if (++fehler < 3) start(); else nurRaster(); },
    });
    dec.configure(cfg);
  }
  /** Bild i besorgen: innerhalb des Abschnitts weiterfüttern, sonst ab seinem Schlüsselbild */
  function brauche(i: number): boolean {
    if (i < 0 || i >= N || vorrat.has(i) || offen.has(i)) return true;
    const t = teil[Math.floor(i / SEG)]; if (!t) return false;
    const key = i - i % G;
    for (let k = letztes >= key && letztes < i ? letztes + 1 : key; k <= i; k++) {
      dec!.decode(new EncodedVideoChunk({ type: k % G ? 'delta' : 'key', timestamp: k, data: t.subarray(ab[k], ab[k] + film.gr[k]) }));
      offen.add(k); letztes = k;
    }
    bewegt = performance.now(); return true;
  }
  function fuettern(now: number) {
    if (!dec || spuelt) return;
    if (offen.size < 14) {
      if (tempo > 7) { const key = want - want % G; brauche(key); brauche(key + richt * G); }      // schneller Wisch: nur Schlüsselbilder
      else if (richt > 0) { for (let i = want; i <= Math.min(N - 1, want + VOR) && offen.size < 14; i++) if (!brauche(i)) break; }
      else { brauche(want); if (offen.size < 14) brauche(want - want % G - 1); }
    }
    // manche Dekoder halten das letzte Bild zurück, bis Nachschub kommt
    if (offen.size && now - bewegt > 90) { spuelt = true; letztes = -1; const d = dec; d.flush().catch(() => {}).finally(() => { offen.clear(); spuelt = false; }); }
  }

  const ohne = () => nurRaster();
  if ('VideoDecoder' in window) VideoDecoder.isConfigSupported(cfg).then((s) => { if (aus) return; if (!s.supported) return ohne(); start(); teileLaden(); setTimeout(() => { if (!aus) { rasterLader(); rasterLader(); } }, 1500); }).catch(ohne);
  else ohne();

  function size() {
    const d = Math.min(devicePixelRatio || 1, 2, FW * 1.25 / box.clientWidth, FH * 1.25 / box.clientHeight), w = Math.round(box.clientWidth * d), h = Math.round(box.clientHeight * d);
    if (w && h && (cv.width !== w || cv.height !== h)) { cv.width = w; cv.height = h; shown = -1; }
  }
  const ro = new ResizeObserver(size); ro.observe(box); size();

  // Vorspann: endet genau auf Bild 0. Scrollen, reduzierte Bewegung, kein Autoplay oder lahmes Netz → sofort Bild 0
  let vor = true;
  const ende = () => { if (!vor) return; vor = false; if (vid) { vid.classList.add('weg'); setTimeout(() => vid.remove(), 400); } };
  if (!vorspann || !vid) ende();
  else {
    vid.addEventListener('ended', ende); vid.addEventListener('error', ende, true);
    vid.play().catch(ende);
    setTimeout(() => { if (vid.currentTime < 0.05) ende(); }, 6000);
    const passt = () => { if (vid.videoWidth > vid.videoHeight !== FW > FH) ende(); }; // ältere Browser übergehen media an <source>
    if (vid.readyState) passt(); else vid.addEventListener('loadedmetadata', passt, { once: true });
  }

  function zeichne(im: CanvasImageSource, iw: number, ih: number) {
    const k = Math.max(cv.width / iw, cv.height / ih), w = iw * k, h = ih * k;
    ctx.drawImage(im, (cv.width - w) / 2, (cv.height - h) / 2, w, h);
  }
  function frame(now: number) {
    if (aus) return;
    requestAnimationFrame(frame);
    const { T, post } = state();
    if (vor && T > 0.03) ende();
    if (cv.style.visibility && shown >= 0 && (!vor || vid!.currentTime > 0.1)) { cv.style.visibility = ''; poster.style.visibility = 'hidden'; } // vorher bliebe kurz Bild 0 statt des Vorspanns stehen
    const neu = Math.max(0, Math.min(N - 1, Math.round(post > 0.002 ? film.n - 1 + post * film.post : T * film.fps)));
    if (neu !== want) { richt = neu > want ? 1 : -1; } tempo = Math.abs(neu - want); want = neu;
    if (!box.clientWidth) return;
    fuettern(now);
    // das Nächste aus dem Vorrat, und nur, wenn es näher liegt als das, was schon steht: kein Zurückzucken beim Warten
    let b = -1, bd = 1e9;
    for (const i of vorrat.keys()) { const d = Math.abs(i - want); if (d < bd) { bd = d; b = i; } }
    const alt = shown < 0 ? 1e9 : Math.abs(shown - want);
    if (b >= 0 && (bd < alt || (shownRaster && bd <= alt))) { if (bd <= 24 || !raster(bd)) { zeichne(vorrat.get(b)!, FW, FH); shown = b; shownRaster = false; } }
    else if (alt > 24 || (!dec && alt > 0)) raster(alt);
  }
  /** Rasterbild zeigen, falls es deutlich näher liegt als `besser` */
  function raster(besser: number): boolean {
    const r = Math.round(want / D);
    for (let d = 0; d < RN && d * D < besser; d++) {
      const i = bild[r + d] ? r + d : bild[r - d] ? r - d : -1; if (i < 0) continue;
      if (Math.abs(i * D - want) >= besser) return false;
      zeichne(bild[i]!, bild[i]!.naturalWidth, bild[i]!.naturalHeight); shown = i * D; shownRaster = true; return true;
    }
    return false;
  }
  requestAnimationFrame(frame);
  Object.assign(box, { stand: () => ({ want, shown, raster: shownRaster, offen: offen.size, teile: teil.filter(Boolean).length }) }); // für die Messung (tools/film-messen.mjs)
  return () => { aus = true; ro.disconnect(); if (dec && dec.state !== 'closed') dec.close(); dec = null; vorrat.clear(); frei.length = 0; ende(); };
}
