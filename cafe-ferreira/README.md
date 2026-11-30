# Tomás Ferreira (Café)

Astro-Projekt (Demo). Адрес на портфолио: `/vorschau/cafe/cafe-ferreira/`

    START.bat           # первый запуск ставит пакеты, дальше dev-сервер
    npm run build       # сборка + dist/.htaccess (CSP с хэшами, noindex)
    npm run publish     # сборка + копия в ..\kravets-site\public\vorschau\cafe\cafe-ferreira

Фото: `src/photos/`, список и промпты для Gemini в `PHOTOS.md`.
Тексты, цены, часы, напитки (слои чашки, сила, молоко): `src/data/cafe.json`.
Идея: имя хозяина собрано из плиток азулежу; меню с «компасом» (сила × молоко); переключатель DE/PT; статус «открыто» по времени Берлина.

## Ревизия 30.11.2026
- Исходник догнан до живой версии (30.11, сборка совпадает с сайтом до пикселя на 390 и 1280): блок «Pastéis fürs Büro» (`public/buero.css`, `public/buero.js`, разметка в `index.astro`, раздел в Datenschutz), кнопки Anrufen/Route, пункт меню «Büro», плитка фоном подвала (`public/img/tiles-foot.webp`), без inline `onsubmit`. Сайт снова публикуется отсюда (`npm run publish`).
- Правки ревизии: строка «открыто сейчас» крупнее, кнопки DE/PT 44 px, preload Hanken Grotesk (CLS на юр. страницах), демо-телефон 030 23125 407. Фото 1100–1200 px на ретина-планшете слегка мягкие: больших оригиналов нет.
- Ролик на карточке в /arbeiten снят до правок 24.11: перезаписать при случае.
