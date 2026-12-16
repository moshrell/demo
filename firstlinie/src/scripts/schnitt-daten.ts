// Gemeinsame Daten für die 3D-Bilder (public/schnitt): ab welchem Bild jede Schicht sichtbar wird (passt zu _blender/firstlinie/build.py)
export const N = 150;
export const ranges: Record<string, number> = { abriss: 0, sparren: 12, daemm: 24, folie: 46, latt: 64, ziegel: 92, anschluss: 132 };
// Bildsatz nach Seitenverhältnis des Bildfeldes: schmal → m_ (600×750), breit → d_ (900×900)
export const satz = (w: number, h: number) => (h && w / h < 0.92 ? { p: 'm_', w: 600, h: 750 } : { p: 'd_', w: 900, h: 900 });
// Bild vollständig ins Feld einpassen (transparent, kein Beschnitt)
export function zeichne(cv: HTMLCanvasElement, im: HTMLImageElement) {
  const ctx = cv.getContext('2d');
  if (!ctx) return;
  ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.drawImage(im, 0, 0, cv.width, cv.height);
}
