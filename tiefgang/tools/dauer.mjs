// Misst jeden Schritt jeder Arbeit und vergleicht mit dauern() (Füllung der Balken). Auf der Seite läuft alles TEMPO-mal so schnell.
// Aufruf: node tools/dauer.mjs [adresse]
import { chromium } from 'playwright-core';
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 390, height: 700 } }); await p.goto(process.argv[2] ?? 'http://localhost:4400/demo/tiefgang/?halt'); await p.waitForFunction(() => window.__grube, null, { timeout: 60000 });
const L = ['wasser', 'strom', 'glasfaser'];
const r = await p.evaluate((L) => { const g = window.__grube, T = g.test, o = []; for (const [n, a, w] of [['1 Leitung', 'hausanschluss', { leitungen: ['wasser'] }], ['3 Leitungen', 'hausanschluss', { leitungen: L }], ['4 Leitungen', 'hausanschluss', { leitungen: [...L, 'abwasser'] }], ['', 'einfahrt', {}], ['mit Dämmung', 'keller', { daemmung: true }], ['ohne Dämmung', 'keller', { daemmung: false }], ['ohne Keller', 'baugrube', { keller: false, platte: true }], ['mit Keller', 'baugrube', { keller: true, platte: true }], ['nur Grube', 'baugrube', { keller: false, platte: false }]]) { g.zeige('ruhe', {}, 0); T.lauf(9); g.zeige(a, w, 0); const ist = []; for (;;) { const x = T.dauerSchritt(); if (x === null) break; ist.push(x); } o.push([a + ' ' + n, ist, T.dauern()]); } return [o, T.tempo]; }, L);
await b.close(); let schlecht = 0;
for (const [n, ist, soll] of r[0]) { const s = ist.reduce((a, x) => a + x, 0) / r[1], x = ist.map((v, i) => Math.abs(v - soll[i]) > Math.max(0.8, v * 0.15)); if (ist.length !== soll.length || x.some(Boolean) || s > 45) schlecht++; console.log(n.padEnd(28), ist.map((v, i) => v.toFixed(1) + (x[i] ? `≠${soll[i]}` : '')).join(' | '), ` auf der Seite ${s.toFixed(0)} s`); }
console.log(schlecht ? `NEIN: ${schlecht}` : 'ok'); process.exit(schlecht ? 1 : 0);
