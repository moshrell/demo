# Demo: Elektro Brakhage («Stromkreis»)

Статус: **главная пересобрана вокруг 3D-дома (ночь → день); ждёт ревью Степана на телефоне.**
Живая версия после push: https://moshrell.github.io/demo/stromkreis/ · Разведка: `RECON.txt` · ТЗ владельца: `TZ.txt` · Промпты: `PROMPTS.txt`.
Фирма вымышленная: Elektro Brakhage, Gehrden (имя «Hellwig» из брифа заменено: в Nordhorn есть реальная «Hellwig Elektrotechnik»). Адрес, телефоны (Drama Numbers 030 23125), HWK-номер и USt-ID — выдуманы.

## Механика
Главная = один длинный скролл. Ночь: sticky-hero с живым 3D-домом в разрезе (Three.js), скролл зажигает 9 комнат в «случайном» порядке (противоположные подряд не идут), тап по горящей комнате = камера летит к якорной точке, карточка с текстом и ссылкой на услугу, «Zurück» (назад). Дальше «рассвет» и светлый день: Leistungen (карусель на телефоне, сетка ≥48rem) → Wir (мы, команда, werkstatt) → Vorher/Nachher (до/после, два слайдера) → Preise (цены во вкладках) → PLZ-проверка + Ablauf (порядок работы) → Azubi → FAQ. Шапка, нижняя панель, меню и футер всегда тёмные. Меню «Stromkreisverzeichnis» (перечень цепей, как листок в щитке): F1–F7, цены, ссылки, счётчик посетителей.
Голос сайта «Wir» (мы), фирма: Meister Tobias Brakhage + 4 Monteure + Azubi. Notdienst (аварийная служба) без слайдера, отдельная страница.
Состояние инструментов и PLZ в sessionStorage. Без WebGL/JS: hero сворачивается до заголовка и ссылки «Direkt zu den Leistungen», вся остальная страница работает.

Инструменты: Wallbox-Check (`/wallbox/`) · E-Check-Rechner (`/e-check/`) · «Ist meine Elektrik alt?» (`/altbau/`) · PLZ-проверка. Все ведут в `AnfrageForm.astro` и переносят сводку и сумму.

## Нумерация F
F = номер услуги (F1–F7 как в меню и карточках; F7 = Notdienst). У комнат героя своих F нет: карточка комнаты показывает «F{услуга} · {название услуги}».

## 3D-hero
`src/components/Hero3D.astro` + `src/scripts/haus3d.ts` (API в `window.__hero`: `setProgress, flyTo, light, onPick, litIds, skip…`). Без реальных источников света и теней (дёшево для телефонов): цвет/emissive материалов по уровню «lit», светящиеся плоскости, блоб-тени. Модели: Kenney Furniture Kit и Car Kit (CC0, лицензии в `public/3d/`), оболочка дома из боксов. Искры под пальцем (только тач). Высота hero 420svh резервируется сразу (иначе восстановление скролла при перезагрузке попадало на «Wir»); при ошибке WebGL ставится `data-fail`. В портрете дом сдвинут вниз, пока виден заголовок; при скролле заголовок уходит, сверху появляется подсказка «Leuchtenden Raum antippen», внизу счётчик и ссылка «Zu den Leistungen».
UI-каноны: 8-pt шкала отступов (`--space-*`), тап-зоны ≥ 44 px, шрифт ≥ 12 px, поля страницы 20 px на телефоне (`--gutter`), внутренний отступ ≤ внешнего. Проверка (headless, 320/390/768/1280): нет горизонтального скролла на всех страницах.

## Файлы
- Данные: `src/data/*.json` (`site`, `leistungen`, `rooms`, `plz`, `wallbox`, `echeck`, `altbau`). Цены только там.
- Токены: `src/styles/tokens.css` (день по умолчанию, `.night/.head/.bar/.foot/.vz` тёмные; Sofia Sans Condensed / Sofia Sans / Martian Mono, локально).
- Блоки главной: `Hero3D`, `Leistungen`, `Compare`, `Preise`, `PlzCheck`. Форма: `AnfrageForm.astro` (по стандарту `_template/OrderForm`). Фото: `Foto.astro` + `src/scripts/img.ts`.

## Фото
Диорамы из `PROMPTS_v2.txt` в `public/img/` как WebP (jpg-оригиналы только у Степана, в git не идут). Нет файла: полосатая плашка «Foto folgt».
`zaehler-alt` = кадр 16:9 из Gemini, обрезан под 3:4 по щитку (лучше перегенерировать). `PROMPTS_v3.txt`: 6 кадров 3:4 для карточек Leistungen (сейчас 4:3, из-за этого в карточках пустота под текстом, пока не заменены). Страница `/altbau/` в «обгоревшем» стиле (`Soot.astro`: рваный чёрный край + копоть в углах, без картинок); фото `alt-*` тёмные, светлые предметы в гари (`PROMPTS_v4.txt`). Нет кадра `alt-flackert` (плашка «Foto folgt»).

## Известные недочёты
- 3D: интерьеры блочные (Kenney), ≈270 draw calls, JS ≈600 КБ без сжатия (объединить статичную геометрию, грузить three лениво); реальный fps на телефоне не измерен (только headless с программным рендером).
- Не проверена светлая тема на внутренних страницах (услуги, инструменты, формы, Notdienst, team, impressum) после смены темы.
- Цены демонстрационные: ориентир по открытым данным (ADAC: Wallbox 500–3 000 € монтаж; прайсы DGUV V3 3–8,50 € за прибор + выезд). На живом клиенте заменить своими. Нулевая ставка MwSt. для PV (до 30 kWp) указана по публикации priwatt.de; относится ли к ней Zählerschrank, в тексте оставлено «клиентом уточняется».
- Формы ничего не отправляют (демо). Фото в форме — только превью в браузере. В реальном проекте отправка идёт через PHP на All-Inkl (фото как вложение), Datenschutz подправить.
- Телефон/e-mail/Handwerksrolle/USt-ID/Berufshaftpflicht в Impressum: вымышленные или `TODO vom Kunden`.

## Технически
`npm run build` (astro build + ki-hinweis + htaccess/CSP с хэшами). Все ссылки через `import.meta.env.BASE_URL`. Без внешних запросов.
Проверено до смены темы (headless): нет горизонтального скролла и обрезанного контента на 320/375/390/414/768/1280, нет ошибок консоли и битых запросов, нет двустрочных кликабельных текстов, все внутренние ссылки 200, reduced-motion и отключённый JS (дом сразу светится, ссылки работают), форма не теряет данные (Datenschutz в новой вкладке, перезагрузка), согласие не восстанавливается.

- Нижняя панель: только тонкий счётчик «Zählerstand» (растёт со скроллом). Звонок и Notdienst (экстренная служба) — в меню и в футере.
- Десктоп/планшет/альбомная ориентация (01.11): дом в hero смещён вправо под заголовок, карточка комнаты слева — комната кадрируется справа от неё; счётчик внизу во всю ширину на всех экранах; низкий экран (телефон боком) — компактный hero. Полёт камеры проверен только в headless (software GL), на реальном GPU не мерил.

## Performance (17.11.2026)
- Ohne Grafikchip (Software-WebGL wie bei Messrobotern/PageSpeed, erkannt per WEBGL_debug_renderer_info) schlanker Ersatz statt 3D/Dauer-Animation; mit Grafikchip unverändert.
- Bei neuen Änderungen: Lighthouse mobil prüfen (Ziel: TBT unter 200 ms, CLS unter 0,1). Nicht die GPU-Erkennung entfernen.

## Ревизия 30.11.2026
- Без видеокарты (программный WebGL: PageSpeed/Lighthouse, старые телефоны) или без WebGL: решение принимается inline-скриптом до первой отрисовки (класс `gl-soft` на `<html>`, кэш в sessionStorage) → сразу компактная высота, без прыжка вёрстки; вместо пустого блока постер `img/haus-poster*.webp` — кадр освещённого дома из самой сцены (снят в облаке через SwiftShader 30.11).
- «1/5» в Wallbox-Check читаемым цветом, preload Sofia Sans (Condensed) против CLS на страницах услуг, подсказка «Leuchtenden Raum antippen» светится ~5 с, а не бесконечно (WCAG 2.2.2).
