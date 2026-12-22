# Backstube Morgenrot

Astro-Projekt (Demo). Адрес на портфолио: `/vorschau/cafe/backstube-morgenrot/`

    START-PHONE.bat     # то же, но сайт доступен с телефона по Wi-Fi (адрес печатается в окне)
    START.bat           # первый запуск ставит пакеты, дальше dev-сервер
    npm run build       # сборка + удаление неиспользуемых оригиналов фото + dist/.htaccess (CSP с хэшами, noindex)
    npm run publish     # сборка + копия в ..\kravets-site\public\vorschau\cafe\backstube-morgenrot

## Идея
«Standbild-Tag» (Standbild = неподвижный кадр): одна камера внутри пекарни, 10 кадров дня (4:30 … 18:30), поверх них 6 карточек (4:30, 6:00, 8:00, 11:00, 15:00, 18:30).
Скролл крутит часы в шапке и плавно перетекает от кадра к кадру по времени. В конце дня форма «Die Tüte für morgen» (пакет на завтра).
Живое: статус «Jetzt geöffnet» (сейчас открыто) по берлинскому времени и ссылка «Zu … Uhr springen» на подходящий час.

## Где что
- Тексты, цены, часы, отзывы: `src/data/bakery.json` (все данные вымышленные, демо).
- Фото: `src/photos/` (f01…f10 + bag), имена и промпты в `PHOTOS.md`. Кадры и их минуты: `frames` в `bakery.json`.
- Цвета, шрифты, шесть «световых фаз»: `src/styles/tokens.css`. Вёрстка: `src/styles/global.css`.
- Скролл-логика, часы, форма: `src/scripts/page.js`.
- Форма заказа демонстрационная, ничего не отправляет. Для клиента подключать отправку на его почту.

## Для реального клиента
Фото, адрес, отзывы и подвал «Demo-Website» заменить настоящими (отзывы только настоящие), юридические страницы заполнить его данными.

## Форма и известные ограничения (27.11.2026)
- Время забора: чипсы вне завтрашних часов работы (берлинская дата) неактивны, над ними строка «Abholung am …, 7:00 bis 12:00 Uhr geöffnet». После подтверждения кнопка «Neue Tüte packen».
- Кадры дня `f01…f10` всего 1376×768 (выход Gemini 16:9); решение Степана 30.11: новые кадры не генерируются. `Pic` отдаёт их в полную ширину, но на планшете и ПК с ретиной (2×) сцена всё равно чуть мягкая: резче только при перегенерации кадров в большем размере (решение за Степаном).

## Проба «день как фильм» 3: живые люди (22.12.2026)
- `/film/`: настоящие съёмки вместо фото Gemini. 7 сцен (начало + 6 времён дня), при прокрутке жёсткая склейка, без наплывов. Рендер из Blender без людей Степан отклонил («ушла душа»), его кадры удалены; сцена осталась в `../_blender/backstube2/`.
- Плеер `src/scripts/film.js`: первый кадр каждой сцены лежит картинкой, поэтому склейка мгновенная; следующая сцена грузится, когда текущая уже идёт. Кнопка паузы слева вверху (движение дольше 5 секунд должно останавливаться). При `prefers-reduced-motion` и экономии трафика стоят кадры, пуск кнопкой.
- Монтаж `film-src/build.py <оригиналы 1080p> public/film [сцена]`: отрезки, кадрирование под телефон (`-v` 3:4) и широкий экран (`-h` 16:9), общий тёплый цвет. Весь день: телефон 5,9 МБ, широкий 11 МБ, частями.
- Тексты под съёмки: `src/data/film.json` поверх `bakery.json`. `src/photos/laib.jpg` = кадр из съёмки.
- Источник: coverr.co, бесплатные ролики (не Coverr+), коммерческое использование без указания автора, `isAiGenerated: false`. Имя файла в скрипте = начало адреса `coverr.co/videos/…`:
  chef-making-bread-o5vc5yeezu, cutting-bread-dough-fj0yie5qnz, preparing-homemade-bread-itpqcx95n6, taking-bread-out-of-the-oven-5wqvt1ulxt, cutting-homemade-bread-ow29h2oakv, barista-gives-coffee-to-a-customer-o0v2li1o0w, over-the-shoulder-shot-of-barista-putting-pastry-on-the-display-ggawedhu6c, close-up-of-barista-taking-money-from-a-customer-piv7apzwor, barista-adds-steamed-milk-and-foam-to-espresso-eczocyhka6, decorating-pie-with-whipped-cream-gn7qh6ygpf, serving-pumpkin-pie-2hkemhfied, barista-sprays-cleaning-liquid-on-a-big-wooden-table-tloeqskayr
- Пока Степан не принял: перед `npm run publish` удалить `film.astro`, `film.js`, `public/film/`. Принял: `film.astro` становится `index.astro`, фото `f01…f10`, `bag.jpg` и смену слоёв в `page.js` удалить, `film.json` влить в `bakery.json`, обновить og-картинку и видео в портфолио.
- Не проверено: живой телефон (самостоятельный запуск видео на iPhone, режим экономии заряда).
