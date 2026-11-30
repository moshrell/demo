# Kehlenbrink Bad & Wärme

Astro-Projekt (Demo). Адрес на портфолио: `/vorschau/handwerk/kupferlauf/`

    START.bat           # первый запуск ставит пакеты, дальше dev-сервер
    npm run build       # сборка + dist/.htaccess (CSP с хэшами, noindex)
    npm run publish     # сборка + копия в ..\kravets-site\public\vorschau\handwerk\kupferlauf

Данные клиента (тексты, цены, часы) — `src/data/site.json`. Цены Bad-Baukasten — `src/data/bad.json`.

## Механика: 3D-ванная (вместо трубы с водой)
- Главная (первый экран) и `/bad/`: `Baukasten.astro` + `src/scripts/bad3d.ts` (three.js, изометрия, модели Kenney Furniture Kit CC0 в `public/models`, грузится лениво) + `baukasten.ts` (состояние в sessionStorage `kl:bad`, цена, сводка → форма) + `bad-layout.ts` (раскладка, проверена на 34 комбинациях: нет пересечений).
- Заставка до загрузки 3D и запасной вариант без WebGL / при saveData / 2g: скрины настоящей комнаты `public/img/bad-poster-wide.webp` (телефон/планшет) и `bad-poster-tall.webp` (ПК ≥64rem). Если меняется вид комнаты по умолчанию — переснять оба. Выбор работает и без 3D.
- Появление блоков при прокрутке — CSS `animation-timeline: view()` (Chrome/Edge/Safari 26+; Firefox пока без анимации, контент виден сразу).
- Фото: `public/img/*.jpg` (Gemini), webp делает `scripts/images.mjs`.

## 3D-Heizung (`/heizung/anlage/`)
- `Heizraum.astro` + `src/scripts/heiz3d.ts` (three.js, всё из простых тел кодом: котёл, тепловой насос с вращающимся наружным блоком, бак, радиатор, медные трубы с бегущей водой) + `heiz.ts` (состояние `kl:heiz`, цена, сводка → форма). Данные и цены: `src/data/anlage.json`. Готовых CC0-моделей отопления не нашлось (poly.pizza недоступен из облака, у Kenney их нет), поэтому формы условные, не копия реальной модели.
- Заставка до 3D и без WebGL: `public/img/heiz-poster-wide.webp` / `heiz-poster-tall.webp` (скрины сцены по умолчанию; переснять при смене вида).
- Не проверено: FPS на реальном телефоне; цены — примерные значения.

## Vorher/Nachher
- `Vergleich.astro`: слайдер «до/после» с ручкой-вентилем у референсов Bad. Фото «до» = `<имя>-vorher.jpg` (`referenz-bad-hell-vorher.jpg`, `-stein-`, `-klein-`) в `public/img/`; промпты — `PROMPTS-vorher.txt`. Пока файла нет, показывается обычное фото «после».

## Известные недочёты (не проверено / решить)
- Соответствие фото ↔ имена файлов подобрано по времени и пропорциям, глазами не сверено.
- 3D проверен только в headless (swiftshader) и по стилям кадров; FPS на настоящем телефоне не измерен.
- Цены — примерные значения (`bad.json`, `stations.json`), хозяин подставит свои; Förderung-ссылки KfW 159 / Förderdatenbank — проверить перед показом клиенту.
- Фото людей (`paar-bad`) — ИИ-генерация: только демо, для клиента по согласованию.
- `Impressum`/`Datenschutz`: `TODO` — данные клиента.
Что ещё нужно от клиента — искать `TODO` в проекте.

## Правило форм (всегда, для каждого демо)
Готовый блок: `src/components/OrderForm.astro` (форма) + `src/components/DatenschutzForm.astro` (раздел для `datenschutz.astro`). Если на сайте есть любая форма — брать их, а не писать с нуля:
1. Каждое поле: `label`, понятный placeholder-пример (`Vor- und Nachname`, `z. B. 030 23125 123`, `name@example.com`), `autocomplete`, `type`/`inputmode`.
2. Если собираются имя/телефон/e-mail: обязательный чекбокс согласия (`required`) с целью + ссылка на `${base}datenschutz/`, сообщение об ошибке, если не отмечен. В `datenschutz.astro` раздел про эту форму (Verantwortlicher, Daten, Zweck, Art. 6 Abs. 1 lit. b DSGVO, Speicherdauer, Weitergabe, Rechte Art. 15–21, Beschwerderecht, Freiwilligkeit, Demo-Hinweis).
3. Цены/выбор: итог «Summe» виден по ходу выбора (на мобильном липкая плашка внизу формы) и повторяется в подтверждении. Нет цен: итог не выдумывать, в подтверждении показать сводку выбора (услуга, дата/время).
4. Стили только через токены (`--muted`, `--alert`, `--focus`, `--space-*` в `global.css`: подогнать под дизайн проекта), доступность (focus-visible, aria-invalid, aria-describedby), проверка на 390px.
5. Введённые данные не должны пропадать никогда: sessionStorage-автосохранение (уже встроено в `OrderForm.astro`; ключ `form:<pathname>:<id>`, всё в try/catch), ссылки на Datenschutz/Impressum открываются в новой вкладке (`target="_blank" rel="noopener"`), чекбокс согласия не сохраняется и не восстанавливается, после успешной отправки хранилище очищается. В Datenschutz есть предложение про Zwischenspeicher (уже в `DatenschutzForm.astro`).

## SEO & KI-Sichtbarkeit (AIO) — Standard in jedem Projekt
`Base.astro` liefert: title, description, canonical, Open Graph, Schema.org-JSON-LD (`type`, Adresse, Öffnungszeiten, Preise als `prices`), FAQPage-Markup (`faq`). Checkliste pro Projekt:
1. Ein `<h1>`, logische `<h2>`/`<h3>`, `alt` bei jedem Bild.
2. `type` auf passenden Schema.org-Typ setzen; `site.json`: `openingHours`, `areaServed` füllen (Platzhalter `TODO` nie live).
3. FAQ: dieselben Fragen/Antworten sichtbar auf der Seite UND als `faq`-Prop übergeben.
4. Kundenseite live: `index` setzen (Demos bleiben noindex), sitemap.xml + robots.txt ergänzen, Google Business Profile mit identischen Name/Adresse/Telefon (NAP).

## Demo-Kontaktdaten (fiktiv)
Telefon nur aus den offiziellen «Drama Numbers» der Bundesnetzagentur (z. B. Berlin `030 23125 000–999`, Hamburg `040 66969 000–999`, Köln `0221 4710 000–999`, München `089 99998 000–999`, Frankfurt `069 90009 000–999`), E-Mail nur `@example.com`. Keine Geschäftsdaten-Markup (LocalBusiness) in Demos: `index = false` unterdrückt sie, FAQPage bleibt. Demos bleiben `noindex`.

## Performance (17.11.2026)
- Ohne Grafikchip (Software-WebGL wie bei Messrobotern/PageSpeed, erkannt per WEBGL_debug_renderer_info) schlanker Ersatz statt 3D/Dauer-Animation; mit Grafikchip unverändert.
- Bei neuen Änderungen: Lighthouse mobil prüfen (Ziel: TBT unter 200 ms, CLS unter 0,1). Nicht die GPU-Erkennung entfernen.

## Ревизия 30.11.2026
- Зоны нажатия в шапке/подвале ≥ 44 px (в т. ч. телефон Notdienst), skip-ссылка на Impressum/Datenschutz, CLS на /heizung/ (первый вопрос виден до скрипта), `images.mjs` делает вариант в полную ширину исходника (1376), демо-телефоны 030 23125 44x, пульс-подсказка 3D-сцен 3 раза (~5 с) вместо бесконечного (WCAG 2.2.2).
- Оставшиеся находки аудита объяснены в `regress.config.json`.
