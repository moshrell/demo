// Regeln des Dachrechners auf Zufallswerten: node tools/invarianten.mjs (läuft in _tools/check.sh mit).
import { readFileSync, readdirSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { stripTypeScriptTypes } from 'node:module';
const R = await import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(readFileSync('src/scripts/dach-rechner.ts', 'utf8'))).toString('base64'));
const P = JSON.parse(readFileSync('src/data/preise.json', 'utf8'));
let bad = 0; const soll = (ok, t) => { if (!ok && bad++ < 20) console.log('verletzt:', t); };
const z = (a, b) => a + Math.random() * (b - a), n = (a, b) => Math.round(z(a, b));
for (let i = 0; i < 20000; i++) {
  const b = { flaeche: n(20, 2000), m2: [255, 135, 85][n(0, 2)], beton: Math.random() < .5, betonMinus: P.betonMinus, geruest: P.geruestAb, grate: Math.random() < .5, steil: Math.random() < .8, extras: P.aufbauten.map((a) => ({ n: n(0, 12), ab: a.ab })) };
  const p = R.preis(b);
  soll(p > 0 && p % 100 === 0, `Preis ${p}`);
  soll(R.preis({ ...b, flaeche: b.flaeche + 10 }) >= p, 'größere Fläche billiger');
  soll(R.preis({ ...b, extras: b.extras.map((e) => ({ ...e, n: e.n + 1 })) }) >= p, 'mehr Aufbauten billiger');
  soll(R.preis({ ...b, beton: true }) <= R.preis({ ...b, beton: false }), 'Beton teurer als Ton');
  const w = z(4, 40), t = z(4, 20), ring = [[0, 0], [w, 0], [w, t], [0, t]];
  const f = ['sattel', 'walm', 'pult'][n(0, 2)];
  soll(R.dachflaeche(ring, f, 52) > R.dachflaeche(ring, f, 25), 'steiler, aber kleiner');
  soll(R.dachflaeche(ring, f, 25) >= w * t, 'Dach kleiner als Grundriss');
}
// echte Dächer: jede 60. Kachel
let haus = 0, formen = {};
readdirSync('public/dach').filter((_, i) => i % 60 === 0).forEach((f) => {
  const [kx, ky] = f.split(/[_.]/).map(Number);
  for (const roh of Object.values(JSON.parse(gunzipSync(readFileSync(`public/dach/${f}`))))) {
    const fs = R.facetten(roh, kx, ky, kx * 1000, ky * 1000), m = R.lies(fs); haus++; formen[m.form] = (formen[m.form] || 0) + 1;
    soll(m.neig >= 0 && m.neig < 81, `Neigung ${m.neig}`);
    soll(m.form === 'flach' || m.seiten >= 1, 'geneigt ohne Dachseite');
    if (m.form !== 'flach') { const ring = [[0, 0], [10, 0], [10, 8], [0, 8]]; const A = R.dachflaeche(ring, m.form, m.neig, fs); soll(A >= fs.filter((x) => x.neig >= 7).reduce((s, x) => s + x.grund, 0) - 1, 'gemessenes Dach kleiner als Grundriss'); }
  }
});
console.log(`${haus} echte Dächer, Formen`, formen, bad ? `${bad} Verstöße` : 'alles in Ordnung');
process.exit(bad ? 1 : 0);
