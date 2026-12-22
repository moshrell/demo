# Backstube Halbfünf

Astro-Projekt (Demo). Адрес на портфолио: `/vorschau/cafe/halbfuenf/`

    npm run build       # сборка + удаление неиспользуемых оригиналов фото + dist/.htaccess (CSP с хэшами, noindex)
    npm run publish     # сборка + копия в ..\kravets-site\public\vorschau\cafe\halbfuenf

**Статус 22.12.2026:** новый сайт, на kravets-webdesign.de его ещё нет. Ставить после выбора цветов и «да» Степана: тогда добавить карточку в «Работы», og-картинку и видео.

## Идея
Живая витрина. Вопрос «Worauf haben Sie Lust?» (чего вам хочется?), ниже девять товаров, у каждого свой ролик с тем, как его делают. Видео закреплено (телефон: сверху, ПК и телефон боком: слева), список идёт обычной прокруткой, на каждом товаре жёсткая склейка, в углу кадра цена. «+» кладёт в пакет, сумма всегда в шапке, внизу заказ «Die Tüte für morgen» (пакет на завтра). Кофе в пакет не кладётся: «Frisch an der Theke» (свежий у стойки).
«День в пекарне» здесь был и заменён 22.12.2026: повторял `../backstube-morgenrot/`.
Цвета: один ровный фон, тёмный текст, один сильный цвет для действий и подвала, всё девятью переменными в начале `tag.css`. Сейчас «Сливочное масло + красный»; Степан выбирает сочетание переключателем в артефакте, выбранное вписать туда. Без градиентов и без движения карточек вбок: это ему показалось странным.
Имя Halbfünf (половина пятого, во сколько пекарня начинает) проверено поиском 22.12.2026, пекарни с таким именем не нашлось. Старая пекарня с фото остаётся отдельным сайтом `../backstube-morgenrot/`.

## Где что
- Тексты, цены, часы, отзывы: `src/data/bakery.json` (всё вымышлено). `regal` = группы товаров, порядок и цены; `theke: true` = в пакет нельзя. `id` товара = имя ролика в `public/film/`.
- Вид: `src/styles/tag.css`. Страница: `src/pages/index.astro`.
- Видео, ценник, счётчики в списке: `src/scripts/film.js`. Заказ: `src/scripts/tuete.js` (демо, ничего не отправляет; для клиента подключить отправку).
- Первый кадр ролика лежит картинкой, поэтому склейка мгновенная; следующая сцена грузится, когда текущая уже идёт (все десять 11 МБ, грузятся по одному). Кнопка паузы обязательна (движение дольше 5 секунд). При `prefers-reduced-motion` и экономии трафика стоят кадры, пуск кнопкой.
- Монтаж: `python3 film-src/build.py <папка с оригиналами 1080p> public/film [сцена]`.
- Источник съёмок: coverr.co, бесплатные ролики (не Coverr+), коммерческое использование без указания автора, `isAiGenerated: false`. Имя файла в скрипте = начало адреса `coverr.co/videos/…`:
  chef-making-bread-o5vc5yeezu, cutting-bread-dough-fj0yie5qnz, preparing-homemade-bread-itpqcx95n6, taking-bread-out-of-the-oven-5wqvt1ulxt, cutting-homemade-bread-ow29h2oakv, barista-gives-coffee-to-a-customer-o0v2li1o0w, over-the-shoulder-shot-of-barista-putting-pastry-on-the-display-ggawedhu6c, close-up-of-barista-taking-money-from-a-customer-piv7apzwor, barista-adds-steamed-milk-and-foam-to-espresso-eczocyhka6, decorating-pie-with-whipped-cream-gn7qh6ygpf, serving-pumpkin-pie-2hkemhfied, making-apple-pie-sso1vpvo0e, making-a-plum-pie-ewfobyrw4c, barista-sprays-cleaning-liquid-on-a-big-wooden-table-tloeqskayr

## Известное
- Не проверено на живом телефоне: самостоятельный запуск видео на iPhone, режим экономии заряда (тогда видео стартует с первого касания).
- Для настоящего клиента: снять его пекарню (7 коротких роликов по 5–10 секунд хватает), адрес, отзывы и юридические страницы заменить настоящими.
