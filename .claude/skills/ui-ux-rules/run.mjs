// Запуск UI-аудита: node .claude/skills/ui-ux-rules/run.mjs <url> [ширина×высота]
// По умолчанию телефон 390×844 с сенсорной эмуляцией. Пример ПК: node run.mjs http://localhost:4321/ 1280x800
import { chromium } from 'playwright-core';
import fs from 'fs';
import path from 'path';
const audit = fs.readFileSync(path.join(path.dirname(new URL(import.meta.url).pathname), 'audit.js'), 'utf8');
const [w, h] = (process.argv[3] || '390x844').split('x').map(Number);
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome' });
const p = await b.newPage({ viewport: { width: w, height: h }, hasTouch: w < 600, deviceScaleFactor: 2 });
await p.goto(process.argv[2], { waitUntil: 'networkidle' });
await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 60)); } scrollTo(0, 0); });
console.log((await p.evaluate(`(${audit})()`)).join('\n') || 'находок нет');
await b.close();
