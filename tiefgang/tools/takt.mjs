// Unregelmäßiger Takt wie auf echten Handys: Nullschritte, 120 Hz, Ruckler. Danach darf nirgends NaN stehen und jeder Oberwagen muss da sein.
// Aufruf: node tools/takt.mjs [adresse]
import { chromium } from 'playwright-core';
const url = process.argv[2] ?? 'http://localhost:4400/demo/tiefgang/?halt';
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 390, height: 700 } }); await p.goto(url); await p.waitForFunction(() => window.__grube, null, { timeout: 60000 });
const r = await p.evaluate(() => { const g = window.__grube, T = g.test, takt = [0, 1 / 120, 0.004, 0, 1 / 60, 0.05, 0.0001, 1 / 90, 0.033, 0], aus = [];
  for (const a of ['ruhe', 'hausanschluss', 'einfahrt', 'keller', 'baugrube']) { g.zeige(a, {}, 0); const f = new Set(); let t = 0, n = 0;
    while (t < 100 && n++ < 9000) { const dt = takt[n % takt.length]; T.nur(dt); t += dt; if (n % 40 && n > 40) continue; T.szene.updateMatrixWorld(true); T.szene.traverseVisible((m) => { if (m.matrixWorld.elements.some((e) => !Number.isFinite(e))) { let q = m; while (q && !q.name) q = q.parent; f.add((q?.name || m.type) + ' ab ' + t.toFixed(1) + ' s'); } }); if (f.size) break; }
    aus.push([a, [...f]]); } return aus; });
let schlecht = 0; for (const [a, f] of r) { console.log(f.length ? 'NEIN' : 'ok  ', a, f.slice(0, 4).join(', ')); schlecht += f.length ? 1 : 0; } await b.close(); process.exit(schlecht ? 1 : 0);
