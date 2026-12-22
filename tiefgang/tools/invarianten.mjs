// Regeln des Rechners, die nie brechen dürfen: tausende zufällige Eingaben. Lauf: node tools/invarianten.mjs
import { rechne, zeilen, START } from '../src/scripts/rechner.ts';
let n = 0, f = 0; const r = (a) => a[Math.floor(Math.random() * a.length)], z = (a, b) => Math.round(a + Math.random() * (b - a)), teil = (a) => a.filter(() => Math.random() < 0.5);
const pruefe = (ok, was, p) => { n++; if (!ok) { f++; if (f < 6) console.log('FEHLER', was, JSON.stringify(p)); } };
for (let i = 0; i < 20000; i++) {
  const p = structuredClone(START); p.arbeit = r(['hausanschluss', 'einfahrt', 'keller', 'baugrube']); p.zugang = r(['schmal', 'mittel', 'breit', 'offen']);
  p.h = { laenge: z(3, 60), unklar: Math.random() < 0.2, leitungen: teil(['wasser', 'strom', 'glasfaser', 'abwasser']), flaeche: teil(['rasen', 'pflaster']) };
  p.e = { breite: z(5, 12) / 2, laenge: z(3, 30), stein: r(['grau', 'anthrazit', 'natur']) }; p.k = { laenge: z(3, 45), unklar: Math.random() < 0.2, daemmung: Math.random() < 0.5 }; p.b = { flaeche: z(40, 220), keller: r(['ja', 'nein', 'offen']), platte: Math.random() < 0.5 };
  const e = rechne(p); pruefe(Number.isFinite(e.summe) && e.summe > 400, 'Summe', p); pruefe(e.summe === e.posten.reduce((s, x) => s + x.euro, 0), 'Summe = Posten', p); pruefe(e.posten.every((x) => x.euro > 0 && x.euro % 10 === 0 && !/undefined|NaN/.test(x.name)), 'Posten', p);
  pruefe(e.tage[0] >= 1 && e.tage[1] > e.tage[0] && Number.isInteger(e.tage[1]), 'Tage', p); pruefe(zeilen(p).every(([a, b]) => a && b !== undefined && !/undefined|NaN/.test(b)) && (e.offen ? zeilen(p).at(-1)[1] === 'nach Besichtigung' : zeilen(p).at(-1)[1].startsWith('ab ')), 'Zeilen', p);
  const g = structuredClone(p); g.h.laenge++; g.e.laenge++; g.k.laenge++; g.b.flaeche++; pruefe(rechne(g).summe >= e.summe, 'größer darf nicht billiger sein', p);
  const s = structuredClone(p); s.zugang = 'schmal'; pruefe(rechne(s).summe >= rechne({ ...s, zugang: 'breit' }).summe, 'eng nicht billiger', p); pruefe(rechne(s).tage[0] >= rechne({ ...s, zugang: 'breit' }).tage[0], 'eng nicht schneller', p); pruefe(rechne(s).offen === (p.arbeit === 'baugrube'), 'Grube ohne Zufahrt hat keinen Preis', p);
}
console.log(`${n} Prüfungen, ${f} Fehler`); process.exit(f ? 1 : 0);
