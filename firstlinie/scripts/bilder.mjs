// Vor dem Build: Fotos aus public/img/*.jpg|png (von Stepan aus Gemini) → public/img/_opt/<name>-800.webp und -1600.webp.
// Nur neu, wenn das Original neuer ist. _opt ist nicht im Git (wird bei jedem Build erzeugt).
import fs from 'node:fs'; import path from 'node:path'; import sharp from 'sharp';
const dir = 'public/img', out = path.join(dir, '_opt');
if (fs.existsSync(dir)) {
  fs.mkdirSync(out, { recursive: true });
  for (const f of fs.readdirSync(dir).filter((f) => /\.(jpe?g|png)$/i.test(f))) {
    const src = path.join(dir, f), name = f.replace(/\.[^.]+$/, '');
    for (const w of [800, 1600]) {
      const o = path.join(out, `${name}-${w}.webp`);
      if (fs.existsSync(o) && fs.statSync(o).mtimeMs > fs.statSync(src).mtimeMs) continue;
      try { await sharp(src).resize({ width: w, withoutEnlargement: true }).webp({ quality: 74 }).toFile(o); }
      catch (e) { console.error('[bilder]', f, e.message); }
    }
  }
}
