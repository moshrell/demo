// npm run publish: собирает демо и кладёт его в портфолио основного сайта
// (..\kravets-site\public\vorschau\cafe\artisanal-bakery). Дальше — коммит и push в kravets-site.
import { cpSync, existsSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const site = [process.env.KRAVETS_SITE, resolve('..', 'kravets-site'), resolve('..', '..', 'kravets-site')].find((d) => d && existsSync(resolve(d, 'public')));
if (!site) {
  console.error('[publish] не найдена папка kravets-site рядом с проектом');
  process.exit(1);
}
const target = resolve(site, 'public', 'vorschau', 'cafe', 'artisanal-bakery');
rmSync(target, { recursive: true, force: true });
cpSync('dist', target, { recursive: true });
console.log('[publish] готово →', target);
