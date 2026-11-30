# Ревизия демо из /arbeiten (26.11.2026)

Цель: каждое демо, которое видно на kravets-webdesign.de/arbeiten, работает и выглядит безупречно на любом экране (телефон главный), посетитель понимает услуги/цены и путь к записи; ничего не сломано правками.

Правила проекта: `/home/claude/demo/CLAUDE.md` (обязательно прочитать) и `/home/claude/kravets-site/CLAUDE.md`. Вы отвечаете за результат, а не за чек-лист.

## Группы
- A: stromkreis, kupferlauf, zinke, richtfest, zuendfolge, glanzleistung, gegenlauf
- B: sechsgang, schulterblick, architekt, fernpunkt, studio-kamm, salon-mittwoch, salon-nelke
- C: nuance, backstube-morgenrot, artisanal-bakery, altin-tepsi, cafe-ferreira, calenberg, lerche

Перекрёстная проверка: A проверяет B, B проверяет C, C проверяет A.

## Фазы
1. Аудит (своя группа). Для каждого демо: `npm ci` (если нет node_modules), скопировать `_template/tools/regress.mjs` и `pagecheck.mjs` в `<slug>/tools/`, если нет; `node tools/regress.mjs --audit /tmp/regress-<slug>`; плюс пройти путь посетителя по коду и, где вид важен (3D, анимация, вёрстка), по скриншотам. Сравнить сборку исходника с опубликованной версией `/home/claude/kravets-site/public/vorschau/<кат>/<slug>/` (если опубликованная новее исходника, исходник сначала догнать, иначе публикация откатит правки). Результат: `_review/arbeiten-2026-11-26/<группа>-<slug>.md` — находки (что, где, на каком экране, почему это проблема для посетителя) и предложенное решение. Ложные срабатывания аудита отметить как «не ошибка, потому что…».
2. Перекрёстная проверка: читаете файлы чужой группы, дописываете в каждый раздел `## Ревью (<группа>)`: согласен / возражение / лучшее решение / что пропущено (можно самим открыть код и прогнать). Код не трогаете.
3. Внедрение (своя группа): учесть ревью, внести правки, `node tools/regress.mjs` (сравнение с HEAD): каждое изменение задумано, аудит 0 ошибок или объяснено в README демо. Затем `npm run publish` (кладёт в kravets-site через симлинк `/home/claude/demo/kravets-site`) и `python3 scripts/demo-og.py <slug>` в kravets-site. В файл ревью — раздел `## Сделано`.

## Ограничения
- Никаких git-команд (add/commit/push/checkout/stash): коммитит координатор. Править только папки своей группы (+ свои файлы в `_review/...`), в kravets-site — только `public/vorschau/<кат>/<slug>/` своих демо.
- Машина: 2 ядра, 7 ГБ, параллельно работают 3 агента. Тяжёлые команды (сборка, regress, pagecheck, скриншоты) запускать через `flock /tmp/heavy.lock <команда>` и с `REGRESS_PAR=1`. Долгие команды — с большим timeout (до 10 мин), не убивать.
- Не менять концепт, тексты-смысл, палитру, механику демо: только исправлять дефекты и неудобства. Решения, где нужен Степан (вкус, смысл, цены), не внедрять, а вынести в раздел `## Развилки для Степана`.
- Без длинных тире (—) в текстах сайтов; автозаполнение в полях не подсвечивать; формы: placeholder, согласие Datenschutz, данные не теряются, Summe видна.

## Итог (30.11.2026)
Все 21 демо из /arbeiten исправлены и опубликованы на kravets-webdesign.de.
- По исходнику (правка → `regress` → `npm run publish` → `demo-og.py`): stromkreis, kupferlauf, zinke, richtfest, zuendfolge, glanzleistung, gegenlauf, schulterblick, architekt, fernpunkt, artisanal-bakery, backstube-morgenrot, altin-tepsi, calenberg, lerche.
- Прямо в опубликованной версии (исходник в demo отстаёт, `npm run publish` откатит сайт, см. README проекта): sechsgang, studio-kamm, salon-nelke, salon-mittwoch, cafe-ferreira, nuance.
- Общее: демо-телефоны из диапазона 030 23125 4xx (Bundesnetzagentur для фильмов/демо), примеры `z. B. 030 23125 123` / `name@example.com`; бесконечные декоративные анимации ограничены ~5 с или получили паузу (WCAG 2.2.2); `_template` OrderForm: текст кнопки `var(--accent-ink, var(--ink))`.
- calenberg: `scripts/publish.mjs` публиковал в старую папку `vorschau/uhren/`, исправлено на `handwerk/`.
- Исходники догнаны 30.11: sechsgang, cafe-ferreira, nuance, salon-mittwoch, salon-nelke перенесены в Astro (сборка совпадает с сайтом по скриншотам; у nelke скрипты записи/статуса лежат в собранном виде в `src/scripts/live/`); studio-kamm: исходник = снимок живой версии в `studio-kamm/live/` (решение Степана). Все 21 демо снова публикуются из demo.
