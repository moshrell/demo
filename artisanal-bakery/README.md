# Artisanal (Café / Bäckerei), демо по брифу

Astro-проект. Адрес на портфолио: `/vorschau/cafe/artisanal-bakery/`

    START.bat           # первый запуск ставит пакеты, дальше dev-сервер
    npm run build       # сборка + dist/.htaccess (CSP с хэшами, noindex)
    npm run publish     # сборка + копия в ..\kravets-site\public\vorschau\cafe\artisanal-bakery

- Тексты, цены, адрес, Impressum-данные: `src/data/bakery.json`
- Hero «выпекание»: `src/scripts/bake.js` (шейдер) + два фото в `public/img/`
- Остальная логика (подсветка слов, Click & Collect): `src/scripts/page.js`
- Все реквизиты, часы и телефон вымышленные (27.11.2026: `*.example`, Beispielstraße, USt-IdNr. «Demo», телефон из демо-диапазона 030 23125). Для реального клиента: часы, телефон, реестр (HRB) в Impressum, при желании PDF с аллергенами.
- Зоны получения заказа (`slots`) — примеры, уточнить у клиента

## Performance (17.11.2026)
- Ohne Grafikchip (Software-WebGL wie bei Messrobotern/PageSpeed, erkannt per WEBGL_debug_renderer_info) schlanker Ersatz statt 3D/Dauer-Animation; mit Grafikchip unverändert.
- Bei neuen Änderungen: Lighthouse mobil prüfen (Ziel: TBT unter 200 ms, CLS unter 0,1). Nicht die GPU-Erkennung entfernen.

## Правки 27.11.2026
- Контакт: блок «Öffnungszeiten» (Mi–Fr 7:30–14, Sa/So 8–13, Mo/Di Backtag) и телефон; дни забора считаются по берлинскому времени.
- Запасной hero без WebGL: края фото мягко растворяются в фоне (раньше была видна граница прямоугольника).
- Фото в `public/photos`, `public/products` отдаются одним файлом 1376–1408 px без srcset (на телефоне лишний вес, на ретина-ПК чуть мягко) — не переделывалось.
