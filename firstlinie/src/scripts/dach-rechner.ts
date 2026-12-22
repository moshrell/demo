// Rechenkern «Ihr Dach per Adresse»: reine Funktionen, geprüft in tools/invarianten.mjs.
// Facette aus dem amtlichen 3D-Modell LoD2: [Neigung°, Himmelsrichtung°, x,y,x,y,… (dm, relativ zur km-Kachel)].
export type Facette = { neig: number; richt: number; ring: [number, number][]; grund: number; flaeche: number };
export type Form = 'sattel' | 'walm' | 'pult' | 'flach' | 'mehr';
export type Steil = 'unklar' | 'flach' | 'mittel' | 'steil';

export const FORM: Record<Form, { n: string; neig: number }> = {
  sattel: { n: 'Satteldach', neig: 40 }, walm: { n: 'Walmdach', neig: 35 }, pult: { n: 'Pultdach', neig: 15 },
  flach: { n: 'Flachdach', neig: 3 }, mehr: { n: 'Verwinkeltes Dach', neig: 40 },
};
export const STEIL: Record<Exclude<Steil, 'unklar'>, number> = { flach: 25, mittel: 40, steil: 52 };
export const GROSS = 500; // m²: darüber kein Richtpreis, Gerüst und Dauer lassen sich nicht pauschal nennen
export const GRATE = 0.08; // Mehraufwand für Grate und Kehlen ab drei Dachseiten
const UE = 0.5, UE_FLACH = 0.2; // Dachüberstand in m, im Kataster nicht enthalten

export const flaeche2d = (r: [number, number][]) => Math.abs(r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0)) / 2;
const umfang = (r: [number, number][]) => r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + Math.hypot(q[0] - p[0], q[1] - p[1]); }, 0);
const cos = (g: number) => Math.cos((g * Math.PI) / 180);

/** Rohwerte der Kachel → Facetten in Metern, lokal wie die Umrisse (x Ost, y Süd, Ursprung = Adresse). */
export function facetten(roh: number[][], kx: number, ky: number, ox: number, oy: number): Facette[] {
  return roh.map(([neig, richt, ...xy]) => {
    const ring: [number, number][] = [];
    for (let i = 0; i + 1 < xy.length; i += 2) ring.push([kx * 1000 + xy[i] / 10 - ox, oy - (ky * 1000 + xy[i + 1] / 10)]);
    const grund = flaeche2d(ring);
    return { neig, richt, ring, grund, flaeche: grund / cos(neig) };
  }).filter((f) => f.grund > 0.5);
}

/** Was das 3D-Modell über das Dach sagt: Form, Zahl der Dachseiten, mittlere Neigung, geneigter Anteil. */
export function lies(fs: Facette[]) {
  const steil = fs.filter((f) => f.neig >= 7);
  const gS = steil.reduce((s, f) => s + f.grund, 0), gA = fs.reduce((s, f) => s + f.grund, 0);
  if (!fs.length || gS < gA * 0.2) return { form: 'flach' as Form, seiten: 0, teile: 0, neig: 3, geneigt: 0, flachM2: Math.round(gA) };
  // gleiche Richtung = eine Dachseite; Splitter unter 3 % zählen nicht mit
  const seiten: { richt: number; g: number }[] = [];
  for (const f of [...steil].sort((a, b) => b.grund - a.grund)) {
    const s = seiten.find((x) => { const d = Math.abs(x.richt - f.richt) % 360; return Math.min(d, 360 - d) < 25; });
    if (s) s.g += f.grund; else seiten.push({ richt: f.richt, g: f.grund });
  }
  const gross = seiten.filter((s) => s.g > gS * 0.03);
  const n = gross.length;
  const gegen = n === 2 && Math.abs(Math.abs(gross[0].richt - gross[1].richt) - 180) < 30;
  const teile = steil.filter((f) => f.grund > gS * 0.02).length; // Zahl der Einzelflächen: viele = verwinkelt, auch bei vier Richtungen
  const form: Form = teile > 6 ? 'mehr' : n === 1 ? 'pult' : gegen ? 'sattel' : n === 4 ? 'walm' : 'mehr';
  const A = steil.reduce((s, f) => s + f.flaeche, 0);
  return { form, seiten: n, teile, neig: Math.round((Math.acos(Math.min(1, gS / A)) * 180) / Math.PI), geneigt: gS / gA, flachM2: Math.round(gA - gS) };
}

/** Dachfläche in m². Mit 3D-Modell: gemessene Flächen + Überstand. Ohne: Umriss / cos(Neigung). */
export function dachflaeche(ring: [number, number][], form: Form, neig: number, fs?: Facette[] | null) {
  const u = umfang(ring);
  if (form === 'flach') return Math.round((flaeche2d(ring) + u * UE_FLACH + 4 * UE_FLACH ** 2) / cos(3));
  if (fs?.length) {
    const st = fs.filter((f) => f.neig >= 7);
    const g = st.reduce((s, f) => s + f.grund, 0), alle = fs.reduce((s, f) => s + f.grund, 0);
    return Math.round(st.reduce((s, f) => s + f.flaeche, 0) + ((u * UE + 4 * UE ** 2) * (g / alle)) / cos(neig));
  }
  return Math.round((flaeche2d(ring) + u * UE + 4 * UE ** 2) / cos(neig));
}

/** Richtpreis «ab», auf 100 € aufgerundet. */
export function preis(o: { flaeche: number; m2: number; beton: boolean; betonMinus: number; geruest: number; grate: boolean; steil: boolean; extras: { n: number; ab: number }[] }) {
  const m2 = o.m2 - (o.steil && o.beton ? o.betonMinus : 0);
  const ex = o.steil ? o.extras.reduce((s, e) => s + e.n * e.ab, 0) : 0;
  return Math.ceil((o.flaeche * m2 * (o.steil && o.grate ? 1 + GRATE : 1) + (o.steil ? o.geruest : 0) + ex) / 100) * 100;
}
