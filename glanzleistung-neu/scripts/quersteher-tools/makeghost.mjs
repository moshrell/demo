// Geister: echte Runden verschieden guter Fahrer (Bots mit Reaktionszeit), nichts wird gedehnt. So startet der Geist genau wie der Spieler
// und verliert seine Zeit dort, wo Menschen sie verlieren: in den Kurven.
import { writeFileSync } from 'node:fs';
import { buildTrack } from '../../src/scripts/quersteher/track.js';
import { REIHE } from '../../src/scripts/quersteher/sim.js';
import { racingLine } from './ai.mjs';
import { lap } from './run.mjs';
const tr = buildTrack(), rl = racingLine(tr);
const rng = (s) => () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
const ZIEL = process.argv.slice(2).map(Number); if (!ZIEL.length) ZIEL.push(27, 29.5, 32.5, 36);
const alle = [];
for (let g = 0; g <= 10; g++) for (let i = 0; i < 60; i++) {
  const u = g / 10, m = (a, b) => a + (b - a) * u;
  const r = lap(tr, rl, { delay: m(0.05, 0.28), period: m(0.08, 0.24), noise: m(0.05, 0.18), dead: m(0.05, 0.13), look0: m(40, 58), lookK: m(0.3, 0.37), brakeMargin: m(10, 38), brakeLook: m(0.52, 0.68), missBrake: m(0, 0.2), rng: rng(g * 1000 + i * 7919 + 13) }, 120, REIHE);
  if (isFinite(r.t) && !r.resp) alle.push(r);
}
const G = ZIEL.map((z) => { const r = alle.filter((a) => Math.abs(a.t - z) < 0.35).sort((a, b) => a.hits - b.hits)[0]; if (!r) throw new Error('keine Runde nahe ' + z); r.rec.push(+r.car.x.toFixed(1), +r.car.y.toFixed(1), +r.car.th.toFixed(3), Math.round(tr.len)); console.log('Geist', r.t.toFixed(2), 'Hütchen', r.hits, 'Schübe', r.car.boosts); return r; });
writeFileSync('src/scripts/quersteher/ghost.js', `// Geister, schnell bis langsam: aufgezeichnete Runden, 20 Hz, je Eintrag x, y, Richtung, Strecke. Erzeugt von scripts/quersteher-tools/makeghost.mjs.\nexport const GEISTER = [\n${G.map((r) => `  { dt: 0.05, time: ${r.t.toFixed(3)}, d: [${r.rec.join(',')}] },`).join('\n')}\n];\n`);
