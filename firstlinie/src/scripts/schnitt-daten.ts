// Gemeinsame Daten für die 3D-Bilder (public/schnitt): ab welchem Bild jede Schicht sichtbar wird (passt zu _blender/firstlinie/build.py)
export const N = 150;
export const ranges: Record<string, number> = { abriss: 0, sparren: 12, daemm: 24, folie: 46, latt: 64, ziegel: 92, anschluss: 132 };
// Zwei Größen derselben Bilder (gleicher Ausschnitt 13:11, zugeschnitten in _blender/firstlinie/bilder.py): m_ Telefon, d_ ab Tablet
export type Satz = { p: string; b: string; w: number; h: number };
export const M: Satz = { p: 'm_', b: 'm', w: 845, h: 715 };
export const D: Satz = { p: 'd_', b: 'd', w: 1300, h: 1100 };
export const satz = (breite: number): Satz => (breite > 480 ? D : M);
