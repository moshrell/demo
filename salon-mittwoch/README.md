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

## Ревизия 30.11.2026
- Исходник догнан до живой версии (30.11, сборка совпадает с сайтом до пикселя на 390 и 1280): запись как запрос без календаря (`src/scripts/anfrage.js`, разметка `Booking.astro`), новые цены, «Gut zu wissen», карта по кнопке, Gutscheine и новый подвал (`Contact.astro`, `Footer.astro`), плавающие кнопки и интро (`src/scripts/fix.js`), стили `public/fix/` (подключаются в `Base.astro` после стилей сборки), новое фото Jonas, Datenschutz про карту и интро. Сайт снова публикуется отсюда (`npm run publish`).
- Правки ревизии: демо-телефон 030 23125 411 и пример `z. B. 030 23125 123`; точка «geöffnet» и пульс на карте повторяются несколько раз (WCAG 2.2.2); «Karte laden» ≥ 12 px; выдуманный рейтинг «4,9 ★ bei Google» убран.
- Разметка `Booking/Contact/Footer` перенесена из собранной версии одной строкой: при следующей большой правке её стоит разложить по-человечески и перенести стили из `public/fix/` в компоненты.

## 22.12.2026: свои услуги, цены, люди и отзывы
- Раньше Kamm, Mittwoch и Nelke делили одни цены (49/24/10/22 €), отзывы и команду: рядом в портфолио выглядело шаблоном. Старый набор остался только у Studio Kamm. Здесь теперь Friederike Ostermann, Henning Rautmann, Samira Belkadi. Новое демо парикмахерской: ничего из этих трёх не копировать.
- Список услуг в записи строится из `site.json` (раньше был вписан в `Booking.astro` руками).
