// npm run publish: собирает демо и кладёт его в портфолио основного сайта
// (<kravets-site>/public/vorschau/<категория>/<slug>). Дальше — коммит и push в kravets-site.
// В облаке: KRAVETS_SITE=/путь/к/kravets-site npm run publish (по умолчанию ../kravets-site и ../../kravets-site).
import { cpSync, existsSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const site = [process.env.KRAVETS_SITE, resolve('..', 'kravets-site'), resolve('..', '..', 'kravets-site')].find((d) => d && existsSync(resolve(d, 'public')));
if (!site) {
  console.error('[publish] не найдена kravets-site: задай KRAVETS_SITE=/путь/к/kravets-site');
  process.exit(1);
}
const target = resolve(site, 'public', 'vorschau', 'dienstleistung', 'lerche');
rmSync(target, { recursive: true, force: true });
cpSync('dist', target, { recursive: true });
console.log('[publish] готово →', target);
