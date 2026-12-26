// npm run publish: kopiert die Live-Version (Ordner live/) ins Portfolio des Hauptsites
// (kravets-site/public/vorschau/friseur/studio-kamm). Danach: python3 scripts/demo-og.py studio-kamm in kravets-site, Commit, Push.
// Seit 30.11.2026 ist live/ die Quelle: Studio Kamm wurde 23.–25.11 direkt im gebauten HTML weiterentwickelt (EN-Seite, Gutschein, Termin zu zweit).
import { cpSync, existsSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const site = [process.env.KRAVETS_SITE, resolve('..', 'kravets-site'), resolve('..', '..', 'kravets-site')].find((d) => d && existsSync(resolve(d, 'public'))) ?? resolve('..', 'kravets-site');
const target = resolve(site, 'public', 'vorschau', 'friseur', 'studio-kamm');
if (!existsSync(resolve(target, '..'))) {
  console.error('[publish] не найдена папка', resolve(target, '..'));
  process.exit(1);
}
rmSync(target, { recursive: true, force: true });
cpSync('live', target, { recursive: true });
console.log('[publish] готово →', target);
