# Сцена «Dach im Schnitt» (демо firstlinie)

- `build.py`: вся сцена кодом (Blender как модуль Python, Cycles), черепица из Sculta (`ziegel.sc` → `ziegel.glb`), 150 кадров, слои падают на место.
- Пробный кадр: `python build.py still 540 450 12 150` → `out/still_150.png`. Камера для проб: `CAM=x,y,z TGT=x,y,z LENS=мм`. Без черепицы: `OHNE_ZIEGEL=1`. Кусок анимации: `START=11 ENDE=20 python build.py frames 1440 1200 64`.
- **Финальный рендер без ПК, на серверах GitHub** (репозиторий публичный, бесплатно): `gh api -X POST repos/moshrell/demo/actions/workflows/render-firstlinie.yml/dispatches -f ref=main`; ~25 минут. Потом `gh run download <id> -R moshrell/demo -D dl && mv dl/*/*.png out/` и `python3 bilder.py` (WebP двух размеров, чертёж, маска дождя, `regen.json`).
- Этот способ годится для любой сцены Cycles: скопировать workflow, поменять папку и число кадров.

## Чему научились
- Sculta удобна для одной повторяющейся детали из профиля; всё остальное проще брусками в Blender-Python. Baku и tinythree не пробовали: для этой сцены не нужны.
- Смотреть пробные кадры 540 px, а не полные наборы: дешевле по токенам и времени.
- Проверять конструкцию глазами мастера: в черновике нижний ряд не доходил до водостока, а нахлёст был обратным.
- Прозрачный WebP вдвое тяжелее: если фон страницы ровный, класть кадр сразу на его цвет.
