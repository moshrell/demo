// Preise und Dauer. Reine Rechnung ohne Oberfläche, geprüft von tools/invarianten.mjs. Alle Sätze sind Beispiele der Demo.
export type Leitung = 'wasser' | 'strom' | 'glasfaser' | 'abwasser';
export type Zugang = 'schmal' | 'mittel' | 'breit' | 'offen';
export type Plan = {
  arbeit: 'hausanschluss' | 'einfahrt' | 'keller' | 'baugrube';
  zugang: Zugang;
  h: { laenge: number; unklar: boolean; leitungen: Leitung[]; flaeche: ('rasen' | 'pflaster')[] };
  e: { breite: number; laenge: number; stein: 'grau' | 'anthrazit' | 'natur' };
  k: { laenge: number; unklar: boolean; daemmung: boolean };
  b: { flaeche: number; keller: 'ja' | 'nein' | 'offen'; platte: boolean };
};
export type Posten = { name: string; euro: number };
export type Ergebnis = { posten: Posten[]; summe: number; tage: [number, number]; annahme: string | null; /** ohne Besichtigung kein seriöser Preis */ offen: boolean };

export const START: Plan = {
  arbeit: 'hausanschluss', zugang: 'offen',
  h: { laenge: 12, unklar: false, leitungen: ['wasser', 'strom', 'glasfaser'], flaeche: ['rasen'] },
  e: { breite: 3, laenge: 8, stein: 'grau' },
  k: { laenge: 10, unklar: false, daemmung: true },
  b: { flaeche: 90, keller: 'nein', platte: true },
};
export const TYPISCH = { h: 15, k: 11 };
/** Handarbeit oder Saugbagger statt Bagger */
const HAND = 1.9;
const zehn = (n: number) => Math.round(n / 10) * 10;
export const tiefe = (l: Leitung[]) => (l.includes('abwasser') ? 1.5 : l.includes('wasser') ? 1.2 : 0.8);

export function rechne(p: Plan): Ergebnis {
  const posten: Posten[] = []; const add = (name: string, euro: number) => { if (euro > 0) posten.push({ name, euro: zehn(euro) }); };
  let tage = 1, annahme: string | null = null; const eng = p.zugang === 'schmal';
  if (p.arbeit === 'hausanschluss') {
    const m = p.h.unklar ? TYPISCH.h : p.h.laenge, l = p.h.leitungen.length ? p.h.leitungen : (['wasser'] as Leitung[]), t = tiefe(l), satz = t > 1.25 ? 112 : t > 1 ? 76 : 58;
    if (p.h.unklar) annahme = `Gerechnet mit ${TYPISCH.h} m, das messen wir vor Ort.`;
    add('Einrichten, Leitungen orten', 480); add(`Graben ${t.toLocaleString('de-DE')} m tief, auf und zu`, m * satz * (eng ? HAND : 1)); add(`${l.length} ${l.length === 1 ? 'Leitung' : 'Leitungen'} im Sandbett`, m * l.length * 14);
    const r = p.h.flaeche.includes('rasen'), f = p.h.flaeche.includes('pflaster'); add(r && f ? 'Rasen und Pflaster schließen' : f ? 'Pflaster wieder schließen' : 'Rasen wieder schließen', m * (r && f ? 28 : f ? 47 : 9));
    tage = 0.9 + m / 14 + l.length * 0.15 + (f ? m / 25 : 0) + (eng ? m / 7 : 0);
  } else if (p.arbeit === 'einfahrt') {
    const f = p.e.breite * p.e.laenge, s = { grau: 46, anthrazit: 52, natur: 108 }[p.e.stein];
    add('Einrichten, Höhen abstecken', 450); add('Aushub 45 cm und Abfuhr', f * 34 * (eng ? HAND : 1)); add('Tragschicht, gewalzt', f * 29); add('Randsteine in Beton', (p.e.laenge * 2 + p.e.breite) * 24); add({ grau: 'Betonpflaster grau', anthrazit: 'Betonpflaster anthrazit', natur: 'Naturstein' }[p.e.stein] + ', verlegt', f * s);
    tage = 2 + f / (p.e.stein === 'natur' ? 11 : 18) + (eng ? f / 14 : 0);
  } else if (p.arbeit === 'keller') {
    const m = p.k.unklar ? TYPISCH.k : p.k.laenge; if (p.k.unklar) annahme = `Gerechnet mit ${TYPISCH.k} m, das ist eine typische Hausseite.`;
    add('Einrichten, Wand prüfen', 950); add('Freilegen und verfüllen', m * 210 * (eng ? HAND : 1)); add('Reinigen, Bitumen, Noppenbahn', m * 240); add('Drainagerohr und Kies', m * 95); if (p.k.daemmung) add('Dämmplatten', m * 110);
    tage = 2.5 + m * (p.k.daemmung ? 0.55 : 0.45) + (eng ? m * 0.4 : 0);
  } else {
    const a = Math.sqrt(p.b.flaeche), kel = p.b.keller === 'ja', aus = kel ? (((a + 1.2) ** 2 + (a + 4) ** 2) / 2) * 2.1 : (a + 1.5) ** 2 * 0.5, sohle = (a + 1.2) ** 2;
    if (p.b.keller === 'offen') annahme = 'Gerechnet ohne Keller. Mit Keller schalten Sie oben um.';
    add('Einrichten, Schnurgerüst', 1150); add('Mutterboden sichern', p.b.flaeche * 1.5 * 9); add('Aushub und Abfuhr', aus * 36); add('Tragschicht, verdichtet', sohle * 24); if (p.b.platte) add(kel ? 'Kellersohle aus Stahlbeton' : 'Bodenplatte aus Stahlbeton', p.b.flaeche * 118);
    tage = 2 + aus / 130 + sohle / 90 + (p.b.platte ? 3 : 0);
  }
  return { posten, summe: posten.reduce((s, x) => s + x.euro, 0), tage: [Math.max(1, Math.floor(tage)), Math.max(2, Math.ceil(tage * 1.25))], annahme, offen: eng && p.arbeit === 'baugrube' };
}
export const preisText = (e: Ergebnis) => (e.offen ? 'nach Besichtigung' : `ab ${euro(e.summe)}`);
export const dauerText = (e: Ergebnis) => (e.offen ? 'Dauer nach Besichtigung' : `etwa ${e.tage[0]} bis ${e.tage[1]} Arbeitstage`);
export const euro = (n: number) => `${n.toLocaleString('de-DE')} €`;

/** Was in Anfrage und Bestätigung steht */
export function zeilen(p: Plan): [string, string][] {
  const L = { wasser: 'Wasser', strom: 'Strom', glasfaser: 'Glasfaser', abwasser: 'Abwasser' }, z = { schmal: 'unter 1,40 m', mittel: '1,40 bis 2,60 m', breit: 'über 2,60 m', offen: 'noch offen' }[p.zugang], r = rechne(p), out: [string, string][] = [];
  if (p.arbeit === 'hausanschluss') out.push(['Arbeit', 'Hausanschluss'], ['Leitungen', p.h.leitungen.map((l) => L[l]).join(', ')], ['Länge', p.h.unklar ? 'noch offen' : `${p.h.laenge} m`], ['Oberfläche', p.h.flaeche.map((f) => (f === 'rasen' ? 'Rasen' : 'Pflaster')).join(' und ')]);
  if (p.arbeit === 'einfahrt') out.push(['Arbeit', 'Einfahrt'], ['Größe', `${p.e.breite.toLocaleString('de-DE')} × ${p.e.laenge} m`], ['Stein', { grau: 'Beton, grau', anthrazit: 'Beton, anthrazit', natur: 'Naturstein' }[p.e.stein]]);
  if (p.arbeit === 'keller') out.push(['Arbeit', 'Keller abdichten'], ['Wandlänge', p.k.unklar ? 'noch offen' : `${p.k.laenge} m`], ['Dämmung', p.k.daemmung ? 'ja' : 'nein']);
  if (p.arbeit === 'baugrube') out.push(['Arbeit', 'Baugrube'], ['Grundfläche', `${p.b.flaeche} m²`], ['Keller', { ja: 'ja', nein: 'nein', offen: 'noch offen' }[p.b.keller]], ['Bodenplatte', p.b.platte ? 'ja' : 'nein']);
  out.push(['Engste Stelle', z], ['Dauer', r.offen ? 'nach Besichtigung' : dauerText(r)], ['Preis', preisText(r)]);
  return out;
}
