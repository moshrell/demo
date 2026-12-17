// Gemeinsame Daten für die 3D-Bilder (public/schnitt): ab welchem Bild jede Schicht sichtbar wird (passt zu _blender/firstlinie/build.py)
export const N = 150;
export const ranges: Record<string, number> = { abriss: 0, sparren: 12, daemm: 24, folie: 46, latt: 64, ziegel: 92, anschluss: 132 };
// Bildsätze. Die Bilder haben oben und unten leeren (transparenten) Rand: gezeichnet wird nur der Ausschnitt mit Dach und Schatten,
// damit das Dach so groß wie möglich ist (Hüllrechteck aller Bilder, alpha > 40, ermittelt am 17.12.2026, +~10 px Luft).
export type Satz = { p: string; b: string; fw: number; fh: number; x: number; y: number; w: number; h: number };
const M: Satz = { p: 'm_', b: 'm', fw: 600, fh: 750, x: 0, y: 110, w: 600, h: 562 };
const D: Satz = { p: 'd_', b: 'd', fw: 900, fh: 900, x: 0, y: 140, w: 900, h: 700 };
export const ASPEKT_M = M.w / M.h;
// schmale bis fast quadratische Bildfelder → m_, breite → d_
export const satz = (w: number, h: number): Satz => (!h || w / h < 1.18 ? M : D);
// Ausschnitt des Bildes auf die ganze Leinwand
export function zeichne(ctx: CanvasRenderingContext2D, im: CanvasImageSource, s: Satz) {
  ctx.drawImage(im, s.x, s.y, s.w, s.h, 0, 0, s.w, s.h);
}
