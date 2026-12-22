# Фильм «Sturm» (буря) для первого экрана firstlinie

4,7 секунды, 30 к/с: посёлок в грозовом свете → камера снижается к дому → буря срывает старую черепицу и рейки → остаются четыре стропила, мир растворяется в цвет страницы. Последний кадр = первый кадр «Dach im Schnitt» (та же камера и балки, что в `../firstlinie/build.py`; меняешь там камеру или балки, меняй и здесь).
Два формата: `cam=tel` 9:16 и `cam=pc` 16:9 (дом слева, справа место под заголовок).
Решения Степана 22.12.2026: темп быстрый, буря, но не чёрно-серая: небо сине-лиловое с золотыми просветами, дом в луче солнца.

- `fetch_assets.py`: деревья, текстуры, небо с Poly Haven (CC0), в git не лежат.
- `build.py` + `dorf.py`: сцена кодом. `teil=film` мир, `teil=leer` только балки с тенью (прозрачный фон). bpy 5.3.1, Python 3.13.
- `schnitt.py`: дождь (рисуется поверх, правится без рендера), растворение, сборка MP4 + стоп-кадр WebP.
- Чистовой: `gh api -X POST repos/moshrell/demo/actions/workflows/render-dachfilm.yml/dispatches -f ref=main` (для ПК добавить `-f 'inputs[args]=cam=pc w=1600 h=900 spp=32'`), `gh run download <id> -D dl`, сложить `film/` и `leer/`, затем
  `python3 schnitt.py film leer ../../firstlinie/public/film/sturm_tel.mp4 900 27 tel` (ПК: `sturm_pc.mp4 1600 27 pc`).
- Проба: https://moshrell.github.io/demo/firstlinie/film/ (`firstlinie/src/pages/film/`), главная страница демо не изменена.

## Чему научились
- Дымка в материалах через Emission: обязательно `material.cycles.emission_sampling = 'NONE'`, иначе Cycles считает каждый лист лампой, кадр в 5 раз дольше. Дымка через Mist-проход даёт светлые каймы вокруг летящих предметов.
- Размытие движения при позе «от номера кадра»: ключи на f−0,5 и f+0,5 для того, что движется (`pose` в `build.py`).

