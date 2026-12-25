// Gemeinsame Daten für die 3D-Bilder (public/schnitt): ab welchem Bild jede Schicht sichtbar wird (dieselben Zahlen wie S in _blender/firstlinie/build.py)
export const N = 168;
// Version der Bilder: nach jedem neuen Rendern erhöhen, sonst mischt der Browser alte Bilder aus dem Cache mit neuen
export const V = '?v=20261225';
export const ranges: Record<string, number> = { abriss: 0, sparren: 3, schalung: 16, bremse: 32, daemm: 46, folie: 62, latt: 80, ziegel: 109, anschluss: 150 };
// Zwei Größen derselben Bilder (gleicher Ausschnitt 13:11, zugeschnitten in _blender/firstlinie/bilder.py): m_ Telefon, d_ ab Tablet
export type Satz = { p: string; b: string; w: number; h: number };
export const M: Satz = { p: 'm_', b: 'm', w: 845, h: 715 };
export const D: Satz = { p: 'd_', b: 'd', w: 1300, h: 1100 };
export const satz = (breite: number): Satz => (breite > 480 ? D : M);
