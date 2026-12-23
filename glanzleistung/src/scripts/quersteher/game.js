// Quersteher-Challenge: 3D-Rennen gegen den Geist. Wird nur beim Start der Pasterei geladen (three.js in eigenem Paket).
// Steuerung: linke/rechte Bildschirmhälfte halten = lenken, beide = bremsen (danach rückwärts). Gas ist automatisch.
// Wer quer fährt, lädt Schub auf (Stufe 1 bis 3), beim Geradeziehen geht er los.
import { WebGLRenderer, PerspectiveCamera, Vector3, Color, InstancedMesh, MeshStandardMaterial, Object3D, SRGBColorSpace, ACESFilmicToneMapping } from 'three';
import { buildTrack, makeCones, W, TUNNEL } from './track.js';
import { makeCar, step, DT, P } from './sim.js';
import { GHOST } from './ghost.js';
import { makeCode } from './code.js';
import { baueWelt, planeDeko, U } from './welt.js';
import { ladeAuto, baueAuto, baueGeist, STUFE } from './auto.js';
import { baueTon } from './ton.js';

const GHOST_BASE = 1.22;    // Geist-Zeit = Ideal-Runde × Faktor (≈ 29,5 s); durch Messung mit Bots festgelegt
const EASY_STEP = 0.10;     // jede „Leichter“-Stufe macht den Geist 10 % langsamer
const BEST_KEY = 'gl:qs:best';
const SILVER = '#aeb3c2';
const CAR_COLORS = ['#34416b', '#8b3445', '#3f6f60', '#9da2b0', '#8b7a47', '#2a4a6c', '#6a4f86', '#d0d4d8'];

const fmt = (t) => t.toFixed(2).replace('.', ',');
const lsGet = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const lsSet = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { console.error('[quersteher]', e); } };
const wieg = (a) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };
const ruhig = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- Geist (Aufzeichnung: x, y, Richtung, Strecke) ---------- */
function ghostAt(G, t, scale) {
  const d = G.d, n = d.length / 4, f = Math.min(n - 1, Math.max(0, t / scale / G.dt)), i = Math.floor(f), j = Math.min(n - 1, i + 1), u = f - i;
  return { x: d[i * 4] + (d[j * 4] - d[i * 4]) * u, y: d[i * 4 + 1] + (d[j * 4 + 1] - d[i * 4 + 1]) * u, th: d[i * 4 + 2] + wieg(d[j * 4 + 2] - d[i * 4 + 2]) * u, prog: d[i * 4 + 3] + (d[j * 4 + 3] - d[i * 4 + 3]) * u };
}
function ghostTimeAt(G, prog, scale) {
  const d = G.d, n = d.length / 4; let lo = 0, hi = n - 1;
  while (lo < hi) { const m = (lo + hi) >> 1; if (d[m * 4 + 3] < prog) lo = m + 1; else hi = m; }
  const i = Math.max(1, lo), p0 = d[(i - 1) * 4 + 3], p1 = d[i * 4 + 3], u = p1 > p0 ? Math.min(1, Math.max(0, (prog - p0) / (p1 - p0))) : 0;
  return (i - 1 + u) * G.dt * scale;
}

/* ---------- Spiel ---------- */
// Dateien schon laden, sobald die Station „Anfahrt“ offen ist
let autoP = null;
export function vorladen(assetBase) { autoP ??= ladeAuto(`${assetBase}auto.glb`).catch((e) => { autoP = null; throw e; }); return autoP; }

export async function start(opts = {}) {
  const tr = buildTrack();

  // Oberfläche
  const dlg = document.createElement('dialog');
  dlg.className = 'qs'; dlg.setAttribute('aria-label', 'Quersteher-Challenge');
  dlg.innerHTML = `
    <canvas class="qs__cv" aria-hidden="true"></canvas>
    <div class="qs__speed" data-speed aria-hidden="true"></div>
    <div class="qs__pad" data-pad></div>
    <div class="qs__hud" data-hud hidden>
      <p class="qs__time" data-time>0,00</p>
      <p class="qs__delta" data-delta></p>
    </div>
    <canvas class="qs__map" data-map width="184" height="92" hidden aria-hidden="true"></canvas>
    <div class="qs__drift" data-drift hidden aria-hidden="true"><b data-kmh>0</b><i>km/h</i><span class="qs__bar"><u data-bar></u><s></s><s></s></span></div>
    <div class="qs__zones" data-zones hidden aria-hidden="true">
      <span class="qs__zone" data-zl><b>◀</b><i>links</i></span>
      <span class="qs__zone" data-zr><b>▶</b><i>rechts</i></span>
      <span class="qs__brake" data-zb>BREMSE</span>
    </div>
    <button class="qs__x qs__ton" type="button" data-ton aria-pressed="false" aria-label="Ton einschalten"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5v5h3.5L12 18.5v-13L7.500 9.500Z"/><path class="an" d="M15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a7.800 7.800 0 0 1 0 11"/><path class="aus" d="m16 9.500 5 5m0-5-5 5"/></svg></button>
    <button class="qs__x" type="button" data-x aria-label="Spiel schließen">✕</button>
    <p class="qs__count" data-count aria-live="assertive"></p>
    <p class="qs__flash" data-flash aria-live="polite"></p>
    <section class="qs__panel" data-panel aria-live="polite"><p class="qs__load">Auto wird vorgefahren …</p></section>`;
  document.body.appendChild(dlg);
  const $ = (s) => dlg.querySelector(s);
  const cv = $('.qs__cv'), pad = $('[data-pad]'), elHud = $('[data-hud]'), elTime = $('[data-time]'), elDelta = $('[data-delta]');
  const elZones = $('[data-zones]'), zl = $('[data-zl]'), zr = $('[data-zr]'), zb = $('[data-zb]'), elSpeed = $('[data-speed]');
  const elCount = $('[data-count]'), elFlash = $('[data-flash]'), panel = $('[data-panel]'), elMap = $('[data-map]'), elDrift = $('[data-drift]'), elKmh = $('[data-kmh]'), elBar = $('[data-bar]');
  try { dlg.showModal(); } catch { dlg.setAttribute('open', ''); }
  window.__qsOpen = true;
  try { history.pushState({ gl: 'qs' }, ''); } catch (e) { console.error('[quersteher]', e); }

  // Zustand
  const ton = baueTon();
  let geistDaten = GHOST, geistFaktor = GHOST_BASE, gegenDich = false, eigene = null, aufnahme = [], aufN = 0;
  let easy = 0, losses = 0, cones, car, state = 'intro', countT = 0, raf = 0, last = 0, acc = 0, camTh = 0, closing = false;
  let lastHits = 0, lastWall = false, lastResp = 0, lastBoosts = 0, w = 0, h = 0, dpr = 1, flashT = 0, tAll = 0, doneT = 0, gewaschen = false, letzteStufe = 0;
  let renderer = null, welt = null, wagen = null, geist = null, cam = null;
  const input = { l: false, r: false }, keys = new Set(), ptrs = new Map();
  const gScale = () => geistFaktor * (gegenDich ? 1 : 1 + EASY_STEP * easy), ghostTime = () => geistDaten.time * gScale();

  function reset() {
    cones = makeCones(tr); car = makeCar(tr, cones); lastHits = 0; lastWall = false; lastResp = 0; lastBoosts = 0; acc = 0; camTh = car.th; gewaschen = false; letzteStufe = 0; aufnahme = []; aufN = 0; doneT = 0;
    if (welt) { welt.huetchen(cones, true); welt.spurClear(); welt.rauch.clear(); welt.funken.clear(); wagen.setGlanz(0); camPos.set(0, 0, 0); }
  }

  /* ----- Eingabe ----- */
  function readInput() {
    let l = false, r = false;
    for (const x of ptrs.values()) { if (x < w / 2) l = true; else r = true; }
    if (keys.has('ArrowLeft') || keys.has('a')) l = true;
    if (keys.has('ArrowRight') || keys.has('d')) r = true;
    if (keys.has('ArrowDown') || keys.has('s') || keys.has(' ')) { l = true; r = true; }
    input.l = l; input.r = r;
    zl.classList.toggle('is-on', l && !r); zr.classList.toggle('is-on', r && !l); zb.classList.toggle('is-on', l && r);
  }
  pad.addEventListener('pointerdown', (e) => { if (state === 'intro' || state === 'done') return; try { pad.setPointerCapture(e.pointerId); } catch (e) { console.error('[quersteher]', e); } ptrs.set(e.pointerId, e.clientX - pad.getBoundingClientRect().left); readInput(); e.preventDefault(); });
  pad.addEventListener('pointermove', (e) => { if (ptrs.has(e.pointerId)) { ptrs.set(e.pointerId, e.clientX - pad.getBoundingClientRect().left); readInput(); } });
  const up = (e) => { ptrs.delete(e.pointerId); readInput(); };
  pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', up); pad.addEventListener('lostpointercapture', up);
  const onKey = (e, down) => {
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    if (['ArrowLeft', 'ArrowRight', 'ArrowDown', ' ', 'a', 'd', 's'].includes(k)) { if (down) keys.add(k); else keys.delete(k); readInput(); if (state === 'race' || state === 'count') e.preventDefault(); }
  };
  const kd = (e) => onKey(e, true), ku = (e) => onKey(e, false);
  window.addEventListener('keydown', kd); window.addEventListener('keyup', ku);
  const blur = () => { ptrs.clear(); keys.clear(); readInput(); if (state === 'race') pause(); };
  window.addEventListener('blur', blur);
  const vis = () => { if (document.visibilityState === 'hidden' && state === 'race') pause(); };
  document.addEventListener('visibilitychange', vis);

  /* ----- Schließen ----- */
  function teardown() {
    cancelAnimationFrame(raf); ro?.disconnect(); ton.ende();
    window.removeEventListener('keydown', kd); window.removeEventListener('keyup', ku); window.removeEventListener('blur', blur);
    document.removeEventListener('visibilitychange', vis);
    try { dlg.close(); } catch (e) { console.error('[quersteher]', e); }
    dlg.remove();
    if (renderer) { welt.scene.traverse((o) => { if (o.isInstancedMesh) o.dispose(); for (const m of [o.material].flat()) { if (!m) continue; for (const k of ['map', 'alphaMap']) m[k]?.dispose(); m.dispose(); } }); renderer.dispose(); renderer.forceContextLoss(); renderer = null; }
  }
  let closeP = null;
  function close(viaPop = false) {
    if (closeP) return closeP;
    closing = true; teardown();
    closeP = new Promise((res) => {
      const done = () => { window.__qsOpen = false; opts.onClose?.(); res(); };
      if (viaPop) { done(); return; }
      // eigenen Verlaufseintrag zurücknehmen; __qsOpen bleibt bis zum popstate gesetzt, damit die App nicht mitschließt
      const onPop = () => { window.removeEventListener('popstate', onPop); done(); };
      window.addEventListener('popstate', onPop);
      try { history.back(); } catch { window.removeEventListener('popstate', onPop); done(); return; }
      setTimeout(() => { if (window.__qsOpen) { window.removeEventListener('popstate', onPop); done(); } }, 600);
    });
    return closeP;
  }
  $('[data-x]').addEventListener('click', () => close());
  dlg.addEventListener('cancel', (e) => { e.preventDefault(); close(); });
  const onPopGame = () => { if (!closing) close(true); window.removeEventListener('popstate', onPopGame); };
  window.addEventListener('popstate', onPopGame);

  /* ----- 3D aufbauen ----- */
  let ro = null;
  try {
    const [G] = await Promise.all([vorladen(opts.assetBase || ''), document.fonts?.load('800 100px "Onest Variable"').catch(() => {}), new Promise((r) => setTimeout(r, 60))]);
    if (closing) return { close };
    renderer = new WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' });
    renderer.outputColorSpace = SRGBColorSpace; renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = 1.4;
    const deko = planeDeko(tr); welt = baueWelt(tr, renderer, deko);
    wagen = baueAuto(G, new Color(opts.color || SILVER), welt.tex.schein); welt.scene.add(wagen.auto); welt.spiegel.add(wagen.spiegel);
    geist = baueGeist(G); welt.scene.add(geist.auto);
    const O = new Object3D(), pm = new InstancedMesh(G.lod, new MeshStandardMaterial({ vertexColors: true, metalness: 0.4, roughness: 0.35 }), deko.cars.length);
    deko.cars.forEach((c, i) => { O.position.set(c.x * U, 0, c.y * U); O.rotation.set(0, -c.a, 0); O.updateMatrix(); pm.setMatrixAt(i, O.matrix); pm.setColorAt(i, new Color(CAR_COLORS[c.c])); }); pm.frustumCulled = false; welt.scene.add(pm);
    cam = new PerspectiveCamera(60, 1, 0.3, 900);
  } catch (e) { console.error('[quersteher]', e); if (!closing) await close(); throw e; }

  function resize() {
    if (!renderer) return;
    w = Math.max(1, pad.clientWidth || window.innerWidth); h = Math.max(1, pad.clientHeight || window.innerHeight);
    renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); welt.setHoehe(h * dpr, cam.fov);
  }
  dpr = Math.min(window.devicePixelRatio || 1, 1.75);
  const camPos = new Vector3(), camZiel = new Vector3(), zv = new Vector3();
  if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(resize); ro.observe(pad); }
  resize(); reset();

  /* ----- Übersichtskarte ----- */
  const mc = elMap.getContext('2d'); let bx0 = 1e9, bx1 = -1e9, by0 = 1e9, by1 = -1e9; for (const p of tr.pts) { bx0 = Math.min(bx0, p.x); bx1 = Math.max(bx1, p.x); by0 = Math.min(by0, p.y); by1 = Math.max(by1, p.y); }
  const ms = Math.min(164 / (bx1 - bx0), 72 / (by1 - by0)), mx = (x) => 10 + (x - bx0) * ms, my = (y) => 10 + (y - by0) * ms;
  function zeichneKarte(g) {
    mc.clearRect(0, 0, 184, 92); mc.lineJoin = 'round'; mc.beginPath(); tr.pts.forEach((p, i) => { if (i % 6 === 0) mc[i ? 'lineTo' : 'moveTo'](mx(p.x), my(p.y)); }); mc.closePath();
    mc.lineWidth = 8; mc.strokeStyle = 'rgba(8,12,18,.7)'; mc.stroke(); mc.lineWidth = 3.5; mc.strokeStyle = 'rgba(243,241,236,.75)'; mc.stroke();
    const dot = (x, y, c, r) => { mc.beginPath(); mc.arc(mx(x), my(y), r, 0, 7); mc.fillStyle = c; mc.fill(); mc.lineWidth = 2; mc.strokeStyle = '#070b12'; mc.stroke(); };
    if (g) dot(g.x, g.y, '#ff4fb8', 6); dot(car.x, car.y, '#35f2ff', 7.5);
  }

  /* ----- Ablauf ----- */
  function flash(t, ms = 1400, gut = false) { elFlash.textContent = t; elFlash.classList.toggle('is-gut', gut); elFlash.classList.add('is-on'); flashT = ms / 1000; }
  function zeig(an) { elHud.hidden = !an; elZones.hidden = !an; elMap.hidden = !an; elDrift.hidden = !an; }
  $('[data-ton]').addEventListener('click', (e) => { ton.schalte(!ton.an); const b = e.currentTarget; b.setAttribute('aria-pressed', String(ton.an)); b.setAttribute('aria-label', ton.an ? 'Ton ausschalten' : 'Ton einschalten'); });
  function showIntro() {
    state = 'intro'; zeig(false);
    const b = lsGet(BEST_KEY), tasten = matchMedia('(hover: hover) and (pointer: fine)').matches;
    panel.hidden = false; panel.classList.add('is-unten');
    panel.innerHTML = `
      <h2 class="qs__h">Quersteher-Challenge</h2>
      <p class="qs__lead">Eine Runde über den nassen Parkplatz gegen den Geist. Bist du schneller, gibt es −10 % auf deinen Auftrag.</p>
      <ul class="qs__how">
        <li><b class="qs__k">◀ ▶</b><span>${tasten ? 'Pfeiltasten links und rechts: lenken' : 'Linke oder rechte Hälfte halten: lenken'}</span></li>
        <li><b class="qs__k">${tasten ? '▼' : '◀+▶'}</b><span>${tasten ? 'Pfeiltaste unten: bremsen' : 'Beide halten: bremsen'}</span></li>
        <li><b class="qs__k qs__k--quer">quer</b><span>Länger einlenken: Das Heck kommt und lädt <em>Schub</em></span></li>
      </ul>
      <div class="qs__btns"><button class="btn" type="button" data-go>Los geht’s</button><button class="btn btn--ghost" type="button" data-cancel>Abbrechen</button></div>
      ${b ? `<p class="qs__small">Deine Bestzeit: <b>${fmt(b.time)} s</b></p>` : ''}`;
    $('[data-go]').addEventListener('click', startCountdown);
    $('[data-cancel]').addEventListener('click', () => close());
    $('[data-go]').focus({ preventScroll: true });
  }
  function startCountdown() {
    reset(); state = 'count'; countT = 0; panel.hidden = true; panel.innerHTML = ''; panel.classList.remove('is-unten');
    zeig(true); elTime.textContent = '0,00'; elDelta.textContent = ''; elDelta.className = 'qs__delta';
    elZones.classList.add('is-hint'); setTimeout(() => elZones.classList.remove('is-hint'), 6000);
    elCount.textContent = '3'; elCount.classList.remove('is-go'); elCount.classList.add('is-on'); ton.piep(520);
  }
  function pause() {
    if (state !== 'race') return;
    state = 'pause'; panel.hidden = false;
    panel.innerHTML = `<h2 class="qs__h">Pause</h2><div class="qs__btns"><button class="btn" type="button" data-resume>Weiter</button><button class="btn btn--ghost" type="button" data-cancel>Beenden</button></div>`;
    $('[data-resume]').addEventListener('click', () => { panel.hidden = true; panel.innerHTML = ''; state = 'count'; countT = 1.6; elCount.textContent = '1'; elCount.classList.add('is-on'); });
    $('[data-cancel]').addEventListener('click', () => close());
    $('[data-resume]').focus({ preventScroll: true });
  }
  function finish() {
    state = 'done'; doneT = 0; ptrs.clear(); keys.clear(); readInput();
    const t = car.finishT, g = ghostTime(), won = t < g, wir = gegenDich ? 'Deine letzte Runde' : 'Der Geist';
    zeig(false);
    const b = lsGet(BEST_KEY), neu = !b || t < b.time;
    if (neu) lsSet(BEST_KEY, { time: +t.toFixed(2) });
    if (aufnahme.length > 80 && (!eigene || t < eigene.time)) { aufnahme.push(car.x, car.y, car.th, tr.len); eigene = { dt: 0.05, time: car.t, d: aufnahme }; }
    panel.hidden = false; panel.classList.add('is-unten');
    const pen = car.penalty ? ` (mit ${fmt(car.penalty)} s Strafe fürs Zurücksetzen)` : '';
    const werte = `<dl class="qs__werte"><div><dt>Deine Zeit</dt><dd>${fmt(t)} s</dd></div><div><dt>Längster Drift</dt><dd>${fmt(car.bestDrift)} s</dd></div><div><dt>Hütchen</dt><dd>${car.hits}</dd></div></dl>`;
    const codeOk = t < GHOST.time * GHOST_BASE * (1 + EASY_STEP * easy);
    if (won || codeOk) {
      const code = makeCode(t);
      panel.innerHTML = `
        <h2 class="qs__h">${won ? 'Geschafft!' : 'Fast dein Rekord'}</h2>
        <p class="qs__lead">${won ? `${fmt(g - t)} s schneller als ${gegenDich ? 'deine beste Runde' : 'der Geist'}${pen}.` : `Den Geist hast du geschlagen, dich selbst noch nicht: ${fmt(t - g)} s fehlen${pen}.`}</p>
        ${werte}
        <p class="qs__codeLabel">Dein Rabattcode</p>
        <p class="qs__code" data-code>${code}</p>
        <p class="qs__small">−10 % auf Pflegeleistungen im Auftrag (nicht auf Folie). In der Demo nur ein Beispiel.</p>
        <div class="qs__btns"><button class="btn" type="button" data-claim>In den Auftrag übernehmen</button>${eigene ? '<button class="btn btn--ghost" type="button" data-selbst>Gegen dich selbst</button>' : '<button class="btn btn--ghost" type="button" data-again>Nochmal fahren</button>'}</div>`;
      $('[data-claim]').addEventListener('click', () => { close().then(() => opts.onClaim?.(code)); });
      $('[data-selbst]')?.addEventListener('click', () => { geistDaten = eigene; geistFaktor = 1; gegenDich = true; startCountdown(); });
      $('[data-claim]').focus({ preventScroll: true });
    } else {
      losses++;
      const tipp = car.hits > 6 ? 'Hütchen kosten Tempo: lieber früher einlenken.' : car.bestDrift < 1 ? 'Halte in der langen Kurve die Seite gedrückt, bis der Schub-Balken voll ist, dann geradeziehen.' : 'Vor der Haarnadel kurz bremsen (beide Hälften), dann quer hinein.';
      panel.innerHTML = `
        <h2 class="qs__h">${t - g < 3 ? 'Knapp daneben' : 'Noch nicht schnell genug'}</h2>
        <p class="qs__lead">${wir}: ${fmt(g)} s. Dir fehlen ${fmt(t - g)} s${pen}.</p>
        ${werte}
        <p class="qs__small">Tipp: ${tipp}</p>
        <div class="qs__btns"><button class="btn" type="button" data-again>Nochmal</button>${losses >= 2 && easy < 3 ? '<button class="btn btn--ghost" type="button" data-easy>Geist langsamer</button>' : ''}<button class="btn btn--ghost" type="button" data-cancel>Aufhören</button></div>`;
      $('[data-easy]')?.addEventListener('click', () => { easy++; losses = 0; startCountdown(); });
      $('[data-cancel]').addEventListener('click', () => close());
      $('[data-again]').focus({ preventScroll: true });
    }
    $('[data-again]')?.addEventListener('click', startCountdown);
  }

  /* ----- Kamera ----- */
  function kamera(dt) {
    const hoch = h > w, X = car.x * U, Z = car.y * U; let fov = hoch ? 66 : 52;
    if (state === 'intro' || state === 'done') {            // langsam um das Auto
      const a = (state === 'intro' ? 2.45 : 0.4) + (ruhig() ? 0 : tAll * 0.16), R = hoch ? (state === 'done' ? 11 : 9.6) : 9.6; zv.set(X + Math.cos(a) * R, 2.3, Z + Math.sin(a) * R); camZiel.set(X, hoch ? (state === 'done' ? -3.1 : -2) : 0.5, Z);
      if (!hoch) { const s = w < 900 ? 1.4 : 0; camZiel.x += Math.sin(a) * s; camZiel.z -= Math.cos(a) * s; }
      camPos.lerp(zv, camPos.lengthSq() === 0 ? 1 : 1 - Math.exp(-3 * dt));
    } else {
      const sp = car.speed, fahrt = sp > 40 && car.fwd > 0 ? Math.atan2(car.vy, car.vx) : car.th, ziel = car.th + wieg(fahrt - car.th) * 0.62;
      camTh += wieg(ziel - camTh) * (1 - Math.exp(-6.5 * dt)); const k = Math.min(1, sp / P.vmax), b = car.boost > 0 ? 1 : 0; schub += (b - schub) * (1 - Math.exp(-6 * dt));
      const D = (hoch ? 8.6 : 7.4) + k * 1.1 - schub * 0.7, H = (hoch ? 3.9 : 2.8) + k * 0.3, c = Math.cos(camTh), s = Math.sin(camTh), wackel = ruhig() ? 0 : (schub * 0.035 + (car.off ? 0.05 * k : 0));
      camPos.set(X - c * D + Math.sin(tAll * 53) * wackel, H + Math.sin(tAll * 61) * wackel, Z - s * D); camZiel.set(X + c * (hoch ? 6.5 : 8), hoch ? 1.15 : -0.1, Z + s * (hoch ? 6.5 : 8)); fov += k * 5 + schub * (ruhig() ? 0 : 11);
    }
    cam.position.copy(camPos); cam.lookAt(camZiel); if (Math.abs(cam.fov - fov) > 0.05) { cam.fov = fov; cam.updateProjectionMatrix(); welt.setHoehe(h * dpr, fov); }
  }
  let schub = 0; const cRauch = new Color('#9fb4c2'), cWeiss = new Color('#ffffff'), cStufe = STUFE.map((c) => new Color(c));

  /* ----- Effekte pro Physik-Bild ----- */
  function effekte(dt, x0, y0) {
    const c = Math.cos(car.th), s = Math.sin(car.th), quer = Math.abs(car.ang) > 0.12 && car.speed > 90, X = car.x * U, Z = car.y * U;
    if (quer || (input.l && input.r && car.fwd > 60)) for (const e of [0.72, -0.72]) {
      const hx = -c * 1.4 - s * e, hz = -s * 1.4 + c * e; welt.spurAdd(x0 * U + hx, y0 * U + hz, X + hx, Z + hz);
      if (Math.random() < 0.75) welt.rauch.add(X + hx, 0.25, Z + hz, car.vx * U * 0.25 + (Math.random() - 0.5) * 2, 0.5 + Math.random() * 0.8, car.vy * U * 0.25 + (Math.random() - 0.5) * 2, 0.75 + Math.random() * 0.5, 0.8, 3.6, cRauch, 0.2);
      if (car.level) for (let k = 0; k < car.level; k++) welt.funken.add(X + hx, 0.12, Z + hz, -c * 5 + (Math.random() - 0.5) * 6 + car.vx * U * 0.55, 1.5 + Math.random() * 3.5, -s * 5 + (Math.random() - 0.5) * 6 + car.vy * U * 0.55, 0.3 + Math.random() * 0.3, 0.3, 0.05, cStufe[car.level], 1, 9);
    }
    if (car.boost > 0) for (const e of [0.5, -0.5]) welt.funken.add(X - c * 2.6 - s * e, 0.34, Z - s * 2.6 + c * e, car.vx * U * 0.5, 0.2, car.vy * U * 0.5, 0.22, 0.75, 0.1, cStufe[car.lastLevel || 1], 0.8);
    if (!gewaschen && car.prog > TUNNEL[1] - 20) { gewaschen = true; flash('Frisch gewaschen: glänzt!', 1500, true); ton.piep(1040, 0.3); for (let i = 0; i < 40; i++) welt.funken.add(X + (Math.random() - 0.5) * 5, 0.5 + Math.random() * 1.5, Z + (Math.random() - 0.5) * 3, car.vx * U * 0.8 + (Math.random() - 0.5) * 4, Math.random() * 3, car.vy * U * 0.8 + (Math.random() - 0.5) * 4, 0.6 + Math.random() * 0.5, 0.4, 0.05, cWeiss, 1, 3); }
    if (gewaschen && wagen.glanz < 1) wagen.setGlanz(Math.min(1, wagen.glanz + dt * 1.6));
    if (car.level !== letzteStufe) { if (car.level > letzteStufe) ton.piep(560 + car.level * 160, 0.08); letzteStufe = car.level; }
    if (car.boosts !== lastBoosts) { lastBoosts = car.boosts; try { navigator.vibrate?.(18); } catch (e) { console.error('[quersteher]', e); } if (car.lastLevel === 3) { flash('Meisterhaft quer!', 1100, true); car.lastLevel = 0; } }
  }

  /* ----- Schleife ----- */
  let msAvg = 16, prueft = 0;
  function malen(dt) {
    const g = state === 'intro' ? { x: car.x - 6, y: car.y + 34, th: car.th } : ghostAt(geistDaten, state === 'done' ? 1e6 : car.t, gScale());
    if (state === 'count' && car.t === 0) { g.y += 30; }
    else if (state === 'race' && car.t < 1.2) g.y += 30 * (1 - car.t / 1.2);
    geist.setz(g); geist.blende(state === 'done' ? 0 : Math.min(1, Math.max(0.15, (Math.hypot(g.x - car.x, g.y - car.y) - 8) / 40)));
    wagen.update(state === 'race' ? car : { ...car, fwd: state === 'done' ? 0 : car.fwd, boost: 0, slip: 0, ang: 0, steer: state === 'race' ? car.steer : 0 }, dt, tAll, state === 'race' && input.l && input.r, state === 'race' ? car.level : 0);
    welt.huetchen(cones, false); kamera(dt); welt.tick(tAll, dt, camPos, car.prog); renderer.render(welt.scene, cam);
    if (!elMap.hidden) zeichneKarte(g);
  }
  function frame(now) {
    raf = requestAnimationFrame(frame);
    const roh = now - last, dt = Math.min(0.05, Math.max(0, roh / 1000)); last = now; tAll += dt;
    // Langsames Gerät: Auflösung schrittweise senken, das Spiel bleibt flüssig
    if (roh < 200) { msAvg += (roh - msAvg) * 0.05; if ((prueft += dt) > 1.2 && msAvg > 21 && dpr > 0.85) { dpr = Math.max(0.8, dpr * 0.8); prueft = 0; msAvg = 16; resize(); } }
    if (flashT > 0) { flashT -= dt; if (flashT <= 0) elFlash.classList.remove('is-on'); }
    if (state === 'count') {
      countT += dt; const n = 3 - Math.floor(countT / 0.8);
      if (countT >= 2.4) { state = 'race'; elCount.textContent = 'LOS!'; elCount.classList.add('is-go'); ton.piep(1040, 0.3); setTimeout(() => { elCount.classList.remove('is-on', 'is-go'); }, 650); acc = 0; }
      else if (elCount.textContent !== String(n)) { elCount.textContent = String(n); ton.piep(520); }
    }
    if (state === 'done') { doneT += dt; }
    if (state === 'race') fahre(dt);
    ton.update(car, state === 'race'); elSpeed.classList.toggle('is-on', state === 'race' && car.boost > 0);
    malen(dt);
  }
  function fahre(dt) {
    acc += dt; let guard = 0; const x0 = car.x, y0 = car.y, resp = car.respawned || 0;
    while (acc >= DT && guard++ < 12 && !car.finished) { if (opts.debug && window.__qs?.bot) Object.assign(input, window.__qs.bot(car, tr)); if (aufN++ % 6 === 0) aufnahme.push(car.x, car.y, car.th, car.prog); step(car, tr, input, DT); acc -= DT; }
    if (resp === (car.respawned || 0)) effekte(dt, x0, y0);
    if (car.hits !== lastHits) { lastHits = car.hits; try { navigator.vibrate?.(14); } catch (e) { console.error('[quersteher]', e); } }
    if (car.wall && !lastWall) { try { navigator.vibrate?.(30); } catch (e) { console.error('[quersteher]', e); } } lastWall = car.wall;
    if ((car.respawned || 0) !== lastResp) { lastResp = car.respawned || 0; flash('Zurückgesetzt, +3 s', 1600); }
    const tn = car.t + car.penalty; elTime.textContent = fmt(tn); elKmh.textContent = String(Math.round(Math.abs(car.fwd) * U * 3.6));
    const L = P.levels, ch = car.charge, bar = ch < L[0] ? ch / L[0] / 3 : ch < L[1] ? (1 + (ch - L[0]) / (L[1] - L[0])) / 3 : ch < L[2] ? (2 + (ch - L[1]) / (L[2] - L[1])) / 3 : 1;
    elBar.style.transform = `scaleX(${(car.boost > 0 && !ch ? Math.min(1, car.boost / 1.25) : bar).toFixed(3)})`; elDrift.dataset.stufe = car.boost > 0 && !ch ? 'schub' : car.level;
    if (car.prog > 140) { const d = tn - ghostTimeAt(geistDaten, car.prog, gScale()); elDelta.textContent = `${d <= 0 ? '−' : '+'}${fmt(Math.abs(d))} s`; elDelta.className = 'qs__delta ' + (d <= 0 ? 'is-ahead' : 'is-behind'); }
    if (car.finished) finish();
  }

  // Start
  last = performance.now(); raf = requestAnimationFrame(frame);
  showIntro();
  if (opts.debug) window.__qs = { bot: null, bild(p, z, f = 40) { cam.position.set(...p); cam.fov = f; cam.updateProjectionMatrix(); cam.lookAt(new Vector3(...z)); renderer.render(welt.scene, cam); }, get wagen() { return wagen; }, get geist() { return geist; }, fakeFinish(t) { car.finished = true; car.finishT = t; }, get car() { return car; }, get state() { return state; }, get info() { return renderer.info.render; }, tr, input, ghostTime, startCountdown, setEasy: (n) => { easy = n; }, close,
    // für Tests: Bildschleife anhalten und die Runde in festen Schritten rechnen
    halt() { cancelAnimationFrame(raf); }, vor(sek, bild = 1 / 30) { for (let t = 0; t < sek && state === 'race'; t += bild) { tAll += bild; fahre(bild); if (state === 'race') { wagen.update(car, bild, tAll, false, car.level); welt.huetchen(cones, false); kamera(bild); welt.tick(tAll, bild, camPos, car.prog); } } malen(0.001); }, rennen() { state = 'race'; elCount.classList.remove('is-on'); } };
  return { close };
}
