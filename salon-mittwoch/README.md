# Salon Mittwoch — Demo-Website

Astro-Projekt. Alle Texte, Preise, Öffnungszeiten: `src/data/site.json`.
Fotos der Arbeiten: `src/assets/gallery/` (Dateiname + Alt-Text in `site.json` → `gallery.items`).
3D-Intro: `src/scripts/intro.js` (Einstellungen oben im Block `CFG`), Modell: `public/models/chair.glb`.

## Befehle
- `npm install` — einmalig
- `npm run dev` — lokale Vorschau: http://localhost:4321
- `npm run build` — fertige Website im Ordner `dist/`

## Performance (17.11.2026)
- Ohne Grafikchip (Software-WebGL wie bei Messrobotern/PageSpeed, erkannt per WEBGL_debug_renderer_info) schlanker Ersatz statt 3D/Dauer-Animation; mit Grafikchip unverändert.
- Bei neuen Änderungen: Lighthouse mobil prüfen (Ziel: TBT unter 200 ms, CLS unter 0,1). Nicht die GPU-Erkennung entfernen.

## Ревизия 30.11.2026 (важно)
- **Живая версия в kravets-site новее этого исходника** (правки 24–25.11 вносились прямо в собранные файлы). `npm run publish` отсюда откатит сайт — не запускать, пока исходник не догнан. Правки 30.11 тоже только на сайте: `_astro/fix30.*.css` + номера телефонов в HTML.
- 30.11 на сайте: демо-телефон из диапазона 030 23125 4xx и пример `z. B. 030 23125 123`; декоративные анимации (точка «geöffnet», пульс на карте и т. п.) повторяются несколько раз, а не бесконечно (WCAG 2.2.2); мелкий текст ≥ 12 px.
- Выдуманный рейтинг «4,9 ★ bei Google · 186 Bewertungen» убран: в демо он выглядел как поддельные отзывы.
