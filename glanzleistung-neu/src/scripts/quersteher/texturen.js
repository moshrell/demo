// Alle Texturen der Challenge werden beim Start gezeichnet (keine Downloads).
import { CanvasTexture, RepeatWrapping, SRGBColorSpace } from 'three';

export function rng(seed) { let s = seed >>> 0; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
function make(w, h, draw, { repeat = false, color = true, aniso = 4 } = {}) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h);
  const t = new CanvasTexture(cv); if (color) t.colorSpace = SRGBColorSpace; t.anisotropy = aniso;
  if (repeat) t.wrapS = t.wrapT = RepeatWrapping;
  return t;
}
// Fleck, der über die Kachelkanten hinaus fortgesetzt wird
function wrap(w, h, x, y, r, f) { for (const dx of [-w, 0, w]) for (const dy of [-h, 0, h]) if (x + dx > -r && x + dx < w + r && y + dy > -r && y + dy < h + r) f(x + dx, y + dy); }

export const asphalt = (hell = 34) => make(512, 512, (c, w, h) => {
  const r = rng(7); c.fillStyle = `rgb(${hell},${hell + 5},${hell + 10})`; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 9000; i++) { const v = hell + (r() - 0.45) * 34; c.fillStyle = `rgba(${v},${v + 4},${v + 8},.55)`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
  for (let i = 0; i < 26; i++) { const R = 20 + r() * 60, x = r() * w, y = r() * h, d = r() < 0.6; wrap(w, h, x, y, R, (X, Y) => { const g = c.createRadialGradient(X, Y, 0, X, Y, R); g.addColorStop(0, d ? 'rgba(8,10,14,.30)' : 'rgba(80,92,104,.14)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(X - R, Y - R, 2 * R, 2 * R); }); }
}, { repeat: true });

// Deckkraft des nassen Bodens: hell = trocken, dunkel = Pfütze, darin spiegelt sich die Szene
export const naesse = () => make(512, 512, (c, w, h) => {
  const r = rng(21); c.fillStyle = '#e2e2e2'; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 34; i++) { const x = r() * w, y = r() * h; for (let k = 0; k < 5; k++) { const R = 18 + r() * 42, X0 = x + (r() - 0.5) * 80, Y0 = y + (r() - 0.5) * 50; wrap(w, h, X0, Y0, R, (X, Y) => { const g = c.createRadialGradient(X, Y, R * 0.45, X, Y, R); g.addColorStop(0, 'rgba(120,120,120,.5)'); g.addColorStop(1, 'rgba(120,120,120,0)'); c.fillStyle = g; c.fillRect(X - R, Y - R, 2 * R, 2 * R); }); } }
}, { repeat: true, color: false });

export const schein = () => make(128, 128, (c) => { const g = c.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.18, 'rgba(255,255,255,.55)'); g.addColorStop(0.5, 'rgba(255,255,255,.14)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 128, 128); });
export const verlauf = () => make(64, 4, (c) => { const g = c.createLinearGradient(0, 0, 64, 0); for (let i = 0; i <= 10; i++) { const x = i / 10 * 2 - 1; g.addColorStop(i / 10, `rgba(255,255,255,${Math.max(0, Math.exp(-x * x * 5) - 0.007)})`); } c.fillStyle = g; c.fillRect(0, 0, 64, 4); });
export const auslauf = () => make(64, 4, (c) => { const g = c.createLinearGradient(0, 0, 64, 0); for (let i = 0; i <= 8; i++) g.addColorStop(i / 8, `rgba(255,255,255,${(1 - i / 8) ** 2.4})`); c.fillStyle = g; c.fillRect(0, 0, 64, 4); });
export const kegel = () => make(256, 256, (c) => {        // Lichtkegel auf dem Boden, Lampe links in der Mitte
  for (const y of [100, 156]) { c.save(); c.translate(0, y); for (let i = 0; i < 40; i++) { const a = 0.015 + i * 0.0085; const g = c.createLinearGradient(0, 0, 250, 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.1, 'rgba(255,255,255,.032)'); g.addColorStop(0.4, 'rgba(255,255,255,.016)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(0, -3); c.lineTo(256, -256 * a); c.lineTo(256, 256 * a); c.lineTo(0, 3); c.fill(); } c.restore(); }
});
export const fenster = () => make(256, 512, (c, w, h) => {
  const r = rng(99); c.fillStyle = '#070b10'; c.fillRect(0, 0, w, h);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 8; x++) { const p = r(); if (p > 0.42) { c.fillStyle = '#0b1119'; } else c.fillStyle = p < 0.24 ? `rgba(255,${180 + r() * 40},${96 + r() * 50},${0.35 + r() * 0.6})` : p < 0.36 ? `rgba(150,215,255,${0.25 + r() * 0.5})` : 'rgba(255,90,190,.5)'; c.fillRect(x * 32 + 7, y * 32 + 7, 18, 16); }
}, { repeat: true });
export const winkel = (farbe = '#35f2ff') => make(128, 128, (c) => { c.strokeStyle = farbe; c.lineWidth = 17; c.lineJoin = 'miter'; for (const x of [22, 78]) { c.beginPath(); c.moveTo(x, 12); c.lineTo(x + 34, 64); c.lineTo(x, 116); c.stroke(); } }, { repeat: true });
export const tafel = () => make(128, 128, (c) => { c.fillStyle = '#1a0609'; c.fillRect(0, 0, 128, 128); c.strokeStyle = '#ff4660'; c.lineWidth = 26; c.beginPath(); c.moveTo(40, 14); c.lineTo(90, 64); c.lineTo(40, 114); c.stroke(); c.strokeStyle = 'rgba(255,255,255,.4)'; c.lineWidth = 4; c.strokeRect(3, 3, 122, 122); });
export const karo = () => make(256, 32, (c) => { for (let y = 0; y < 2; y++) for (let x = 0; x < 16; x++) { c.fillStyle = (x + y) % 2 ? '#f3f1ec' : '#0b0d11'; c.fillRect(x * 16, y * 16, 16, 16); } });
export const buerste = (a, b) => make(64, 64, (c) => { c.fillStyle = a; c.fillRect(0, 0, 64, 64); c.strokeStyle = b; c.lineWidth = 14; for (let i = -64; i < 128; i += 32) { c.beginPath(); c.moveTo(i, 64); c.lineTo(i + 64, 0); c.stroke(); } const r = rng(3); for (let i = 0; i < 300; i++) { c.fillStyle = `rgba(0,0,0,${r() * 0.35})`; c.fillRect(r() * 64, r() * 64, 1, 8); } }, { repeat: true });
export const himmel = () => make(8, 512, (c, w, h) => {   // oben und unten gleich: die untere Hälfte ist die Spiegelung im nassen Boden
  const g = c.createLinearGradient(0, 0, 0, h); const st = [[0, '#04070d'], [0.28, '#07101a'], [0.42, '#0d2230'], [0.485, '#24404e'], [0.5, '#4a4a62']];
  for (const [p, f] of st) { g.addColorStop(p, f); g.addColorStop(1 - p, f); } c.fillStyle = g; c.fillRect(0, 0, w, h);
});
export function schrift(text, { farbe = '#8ff6ff', kante = '#35f2ff', w = 1024, h = 160, size = 104, grund = '#070b12' } = {}) {
  return make(w, h, (c) => {
    c.fillStyle = grund; c.fillRect(0, 0, w, h); c.strokeStyle = kante; c.lineWidth = 6; c.strokeRect(9, 9, w - 18, h - 18);
    let s = size; const f = () => { c.font = `800 ${s}px "Onest Variable", Onest, system-ui, sans-serif`; }; f(); while (c.measureText(text).width > w - 70 && s > 20) { s -= 4; f(); }
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = farbe; c.shadowColor = kante; c.shadowBlur = 26; c.fillText(text, w / 2, h / 2 + s * 0.04); c.shadowBlur = 0; c.fillText(text, w / 2, h / 2 + s * 0.04);
  });
}
export const kennzeichen = () => make(256, 60, (c) => { c.fillStyle = '#eef1f0'; c.fillRect(0, 0, 256, 60); c.strokeStyle = '#11161a'; c.lineWidth = 5; c.strokeRect(3, 3, 250, 54); c.fillStyle = '#11161a'; c.font = '800 40px "Onest Variable", Onest, system-ui, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('GLANZ 65', 128, 32); });
export const autoschatten = () => make(256, 128, (c) => { c.filter = 'blur(9px)'; c.fillStyle = '#fff'; c.beginPath(); c.roundRect(20, 22, 216, 84, 26); c.fill(); c.filter = 'none'; });
