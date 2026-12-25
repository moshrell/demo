# Сцена «Dach im Schnitt» (демо firstlinie)

- `build.py`: вся сцена кодом (Blender как модуль Python, Cycles), черепица из `../ziegelnah/geo.py` (`neu=True`: та же форма, что в фильме, но новая), 168 кадров. Каждый слой ложится полностью, прежде чем начнётся следующий: начала слоёв в `S` = `firstlinie/src/scripts/schnitt-daten.ts`, менять вместе.
- Пробный кадр: `python build.py still 540 450 12 168` → `out/still_168.png`. Камера для проб: `CAM=x,y,z TGT=x,y,z LENS=мм`. Без черепицы: `OHNE_ZIEGEL=1`. Кусок анимации: `START=11 ENDE=20 python build.py frames 1440 1200 64`.
- **Финальный рендер без ПК, на серверах GitHub** (репозиторий публичный, бесплатно): `gh api -X POST repos/moshrell/demo/actions/workflows/render-firstlinie.yml/dispatches -f ref=main`; ~25 минут. Потом `gh run download <id> -R moshrell/demo -D dl && mv dl/*/*.png out/` и `python3 bilder.py`, поднять `V` в `schnitt-daten.ts` (WebP двух размеров, чертёж, маска дождя, `regen.json`).
- Этот способ годится для любой сцены Cycles: скопировать workflow, поменять папку и число кадров.

- **Кадр 1 = последний кадр фильма.** Поменялись стропила, свет или камера: `LEER=tel python build.py still 1080 1920 128 1`, `LEER=pc … 1920 1080 …`, положить в `../ziegelnah/leer_tel.png` и `leer_pc.png` и пересобрать концовку `schluss.py`.

## Чему научились
- Смотреть пробные кадры 540 px, а не полные наборы: дешевле по токенам и времени.
- Проверять конструкцию глазами мастера: в черновике нижний ряд не доходил до водостока, а нахлёст был обратным.
- Прозрачный WebP вдвое тяжелее: если фон страницы ровный, класть кадр сразу на его цвет.
