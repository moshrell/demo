# Фильм «Abriss» (снятие старой кровли) для первого экрана firstlinie

7 секунд, 9:16, 30 к/с: посёлок с высоты → камера снижается к дому → старая черепица и рейки улетают → остаются четыре стропила, мир растворяется в цвет страницы. Последний кадр = первый кадр «Dach im Schnitt» (та же камера и балки, что в `../firstlinie/build.py`; меняешь там камеру или балки, меняй и здесь).

- `fetch_assets.py`: деревья, текстуры, небо с Poly Haven (CC0), в git не лежат.
- `build.py` + `dorf.py`: сцена кодом. `teil=film` мир, `teil=leer` только балки с тенью (прозрачный фон). bpy 5.3.1, Python 3.13.
- `schnitt.py`: растворение и сборка MP4 + стоп-кадр WebP.
- Чистовой: `gh api -X POST repos/moshrell/demo/actions/workflows/render-dachfilm.yml/dispatches -f ref=main` (18 серверов), `gh run download <id> -D dl`, сложить `film/` и `leer/`, затем
  `python3 schnitt.py film leer ../../firstlinie/public/film/abriss.mp4 900 25`.
- Проба: https://moshrell.github.io/demo/firstlinie/film/ (`firstlinie/src/pages/film/`), главная страница демо не изменена.

## Чему научились
- Дымка в материалах через Emission: обязательно `material.cycles.emission_sampling = 'NONE'`, иначе Cycles считает каждый лист лампой, кадр в 5 раз дольше. Дымка через Mist-проход даёт светлые каймы вокруг летящих предметов.
- Размытие движения при позе «от номера кадра»: ключи на f−0,5 и f+0,5 для того, что движется (`pose` в `build.py`).

## Известное
- Только вертикальный формат (телефон). Для ПК и планшета нужна своя камера 16:9 и второй рендер.
