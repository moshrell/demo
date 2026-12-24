---
name: demo-site-workflow
description: Use when starting, building, checking, or publishing any demo or client website in the moshrell/demo repo (new project folder from _template, Astro setup, CSP/htaccess, GitHub Pages preview, publishing into the kravets-site portfolio, heavy rendering on Степан's PC).
---

# Процесс демо и клиентских сайтов

Всё живёт на GitHub: репозиторий `moshrell/demo` (демо, просмотр на GitHub Pages) и `moshrell/kravets-site` (рабочий сайт с портфолио). Работа идёт в облачной копии; ПК Степана нужен только для тяжёлого рендера на видеокарте (раздел 6). Качество: `site-polish`; проверки: `verify`; границы и общение: `CLAUDE.md`.

## 1. Новый проект = папка из `_template`
1. Имя `<slug>` в kebab-case. Категория по-немецки, как в портфолио (`friseur`, `cafe`, `handwerk`, `auto`, `dienstleistung`).
2. `cp -r _template <slug>`, затем заменить `__SLUG__`, `__CATEGORY__`, `__NAME__` во всех файлах (кроме node_modules):
   `grep -rl "__SLUG__\|__CATEGORY__\|__NAME__" <slug> | xargs sed -i 's/__SLUG__/<slug>/g; s/__CATEGORY__/<cat>/g; s/__NAME__/<Name>/g'`
3. Адрес в портфолио `/vorschau/<категория>/<slug>/`, на GitHub Pages `https://moshrell.github.io/demo/<slug>/` (база задаётся `DEMO_BASE`). Все URL ресурсов через `import.meta.env.BASE_URL`.

## 2. Концепт до кода
- Сначала разведка по `site-polish/references/research.md`: вопрос, который решаем, 4–6 образцов (сайты ниши, решение из другой области, открытый код, стандарт доступности), одинаковый список проверок, одна рекомендация. Итог в README проекта, раздел «Разведка». Так же перед сложным блоком (запись, калькулятор, конфигуратор).
- Перед раскладкой прочитать `_briefs/ПОДХОД_уникальные_демо.txt`, скилл `site-polish` (`references/anti-template.md`) и встроенный `frontend-design`. Настоящий клиент: ещё `client-brief`. Порядок: что посетитель покупает (эмоция и польза) → путь посетителя → структура → визуал → код.
- Демо отличается от остальных структурой страницы и механикой, а не цветом. Прошлые демо не эталон стиля.
- Первый черновик не показывать: сначала сверить с брифом и `REVIEW.md`, исправить.
- Пометка ИИ обязательна и автоматическая: `npm run build` вызывает `scripts/ki-hinweis.mjs` (плашка «Beispielseite von Kravets Webdesign · Betrieb und Personen erfunden · Bilder teils KI-erzeugt»: пример сайта, фирма и люди вымышлены, картинки частично ИИ). Шаг из build не убирать. Реальный клиент: ИИ-картинки и тексты только с его ведома и с пометкой.
- Данные в `src/data/*.json`, не в разметке. Шрифты через `@fontsource*` (локально). Без CDN, трекеров и встроенных Google Maps (только ссылка), это DSGVO.

## 3. CSP и публикация
- `npm run build` запускает `scripts/htaccess.mjs`: хэширует все inline `<script>`, `<style>`, `style=""` и пишет `dist/.htaccess` (CSP + noindex). Нужен WASM: `'wasm-unsafe-eval'`; blob: в `img-src`/`worker-src`. Правится этот скрипт, а не ослаблением через `unsafe-inline`.
- Просмотр: push в `main` → GitHub Pages собирает каждую папку с `astro.config.mjs`.
- В портфолио: клонировать `moshrell/kravets-site` рядом, в папке демо `KRAVETS_SITE=/путь/к/kravets-site npm run publish` (кладёт `dist` в `public/vorschau/<категория>/<slug>`; если старый проект не знает `KRAVETS_SITE`, взять `scripts/publish.mjs` из `_template`). Затем в kravets-site: запись в `src/config/works.ts` и превью `public/works/<slug>.webp` (16:10), `python3 scripts/demo-og.py <slug>`, проверки по скиллу `verify` kravets-site, коммит и push в `master`. Push делаешь сам, но новое демо или большую переделку только после «да» Степана (`site-polish`, раздел 1).

## 4. Фото: сначала найти, потом `PROMPTS.txt`
Сначала настоящие фото и видео со свободной коммерческой лицензией (Unsplash, Coverr), источник в README. Чего не нашлось, идёт в `PROMPTS.txt` в папке проекта. Степан копирует промпты по одному в один и тот же чат Gemini с телефона, поэтому:
- формат `.txt`, каждый промпт полный (не «как в прошлом, но…»), по порядку; в заголовке имя файла (jpg) и формат кадра. Референсы прикреплять не просить;
- кнопки форматов в Gemini: 1:1, 9:16, 16:9, 3:4, 4:3 (4:5 и 3:2 нет);
- список кадров под нишу и единый стиль; без заглушек и повторов одного изображения. Люди одетые и нейтральные; без настоящих людей, брендов, текста и логотипов;
- в коде картинки подключить сразу по заявленным именам (`alt`, `width`, `height`), файлы появятся в `public/img/`.

## 5. Проверки
Скилл `verify`. Дополнительно перед публикацией: не осталось `TODO` и заглушек (кроме данных клиента), есть запасной вид без WebGL и при `prefers-reduced-motion`.

## 6. Рендер на ПК Степана (видеокарта)
Blender целиком по скиллу `blender-film` (чистовой рендер на серверах GitHub, без ПК: `references/final-render.md`). Только для тяжёлого (Blender, запись видео); Степан разрешил заранее, но спроси перед запуском.
- Подключённый корень `D:\`, в `device_bash` это `$HOME/mnt/d/`. Пути Степану давать как `D:\...`.
- Не гонять `du`/`find` по `node_modules` (зависает). npm/node для проектов на ПК не запускать: Linux-бинарники испортят `node_modules`.
- `device_commit_files` в существующий путь молча оставляет старый файл: загружать под новым именем и проверять.
- Удаление требует `device_request_delete_permission`.
- Если шаг требует его действия (закрыть программу, остановить сервер), сказать, спросить и ждать.
- Результат рендера сразу в репозиторий; исходники 3D в `_blender/`.
