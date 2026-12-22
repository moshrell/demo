// Beschriftung der Anfahrtskarte: legt Straßennamen und Schilder über das Rendering (scripts/blender/karte.py).
// Aufruf: node scripts/karte-text.mjs karte-roh.png   → public/media/karte.webp (1240 x 1960). Braucht playwright (NODE_PATH) und sharp.
import { createRequire } from 'node:module'; import { readFileSync, writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
const req = createRequire(import.meta.url); const g = (n) => { try { return req(n); } catch { return req(`${process.env.NODE_PATH}/${n}`); } };
const { chromium } = g('playwright'), sharp = g('sharp');
const b64 = (f) => readFileSync(f).toString('base64');
const bild = b64(resolve(process.argv[2])), font = b64('node_modules/@fontsource-variable/onest/files/onest-latin-wght-normal.woff2');
const str = (t, x, y, a = 0, s = 23, c = '#eaf6f8') => `<text x="${x}" y="${y}" transform="rotate(${a} ${x} ${y})" font-size="${s}" fill="${c}" class="str">${t}</text>`;
const html = `<!doctype html><style>@font-face{font-family:O;src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900}body{margin:0;background:#000}svg,img{position:absolute;left:0;top:0;width:620px;height:980px}
text{font-family:O;text-anchor:middle}.str{font-weight:600;paint-order:stroke;stroke:#0a1519;stroke-width:6px;stroke-linejoin:round;letter-spacing:.2px}</style>
<img src="data:image/png;base64,${bild}"><svg viewBox="0 0 620 980"><defs><filter id="n" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="v" cx=".5" cy=".38" r=".75"><stop offset=".55" stop-color="#050c10" stop-opacity="0"/><stop offset="1" stop-color="#050c10" stop-opacity=".62"/></radialGradient></defs>
<rect width="620" height="980" fill="url(#v)"/>
${str('Bahnhofstraße', 124, 440, -88)}${str('Musterweg', 208, 333, 1)}${str('Am Deisterhang', 250, 100, -3, 21)}${str('Parkstraße', 582, 440, 88, 21)}${str('Stadtpark', 482, 226, 0, 21, '#a9f3c9')}${str('Hannoversche Straße', 262, 815, -28)}
<g transform="translate(338 176)"><rect x="-122" y="-29" width="244" height="50" rx="10" fill="#07161b" stroke="#35f2ff" stroke-width="2.5"/><text y="9" font-size="35" font-weight="800" fill="#e2fdff" filter="url(#n)">Glanzleistung</text></g>
<g transform="translate(503 688) rotate(-28)"><rect x="-101" y="-18" width="202" height="37" rx="8" fill="#0c3f8f" stroke="#e9f2ff" stroke-width="2"/><text x="-14" y="8" font-size="21" font-weight="700" fill="#fff">B65 Hannover</text><path d="M72 0h16m-6-6 6 6-6 6" fill="none" stroke="#fff" stroke-width="2.600"/></g>
<g transform="translate(190 377)"><rect x="-15" y="-15" width="30" height="30" rx="6" fill="#0c4fb8" stroke="#e9f2ff" stroke-width="2"/><text y="8.500" font-size="23" font-weight="800" fill="#fff">P</text></g>
<g transform="translate(580 40)"><circle r="21" fill="#081318" fill-opacity=".85" stroke="#cfe9ee" stroke-width="2"/><path d="M0 -14 6 4 0 0-6 4Z" fill="#ff4fb8"/><text y="16" font-size="12" font-weight="700" fill="#eaf6f8">N</text></g></svg>`;
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 620, height: 980 }, deviceScaleFactor: 2 }); await p.setContent(html); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
const png = await p.screenshot(); await b.close(); await sharp(png).webp({ quality: 84 }).toFile('public/media/karte.webp'); await sharp(png).resize(310, 490, { kernel: 'lanczos3' }).blur(0.8).modulate({ brightness: 1.35, saturation: 1.25 }).webp({ quality: 80 }).toFile('public/media/karte-klein.webp'); console.log('karte.webp, karte-klein.webp fertig');
