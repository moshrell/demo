# Treppauf — Blender-Szene (Hausverwaltung-Demo)
Szene komplett aus Code (`build.py`), Blender 5.0.1, `filmkit.py` (скилл `blender-film`). ТЗ: `_briefs/hausverwaltung/01_TZ_treppauf.txt`.

- Черновик: `~/bpy/bin/python build.py out=/tmp/tp/tel w=180 h=320 spp=3 cam=tel frames=0-400:4` (ПК: `w=320 h=180 cam=pc`).
- Чистовой: `render.yml` на GitHub, `w=720 h=1280 spp=32 cam=tel` и `w=1920 h=1080 spp=32 cam=pc`, total 401. ПК на 14 машинах около 3 ч.
- Менялась камера (`KEYS`): заново посчитать `zeit.json` (команды в `zeit.py`) и прогнать черновик целиком.

## Как устроено (22.12.2026)
Улица → табло звонков → дверь → Hausflur (подъезд) → Treppenhaus (лестница вокруг пролёта) → чердак → мансардное окно → ночная ратуша.
- `build.py` фасад, камера, экспорт зон. `PROBE="226:0.2:0.95;..."` печатает, какой объект виден в этой точке кадра (0..1 от левого верхнего угла).
- `inside.py` интерьер, лестница (`treppenlauf`: ступени, гладкий низ, боковая доска, ковёр), чердак, рама мансардного окна.
- `deko.py` украшения. Детали делать через `fbox/fcyl/fcone/blob/plight`: `bpy.ops.*` в большой сцене стоит ~0,1 с на вызов.
- `himmel.py`: 3D-города больше нет. С 250-го момента фильм рендерится с прозрачным небом, а этот скрипт подставляет ночное фото; последний кадр совпадает с фото на странице. Запускать на готовых PNG ДО `towebp.py`: `python3 himmel.py <png> hannover-nacht-<tel|pc>.jpg <папка рендера>/himmel.json <куда>`.
- `nacht_foto.py`: из CC0-фото (hannover.de, Neues Rathaus) делает ночные `hannover-nacht-tel/pc.jpg`: `python3 -I nacht_foto.py quelle.jpg ausgabe_dir`. Сразу после него один раз `foto_retusche.py <папка>`: башня, обрывки листвы, свет в окнах (координаты под эти два файла).

Модификаторы перед рендером запекаются (иначе 50 с вместо 9 с на кадр).

Известное: в комнатах за окнами фасада только свет, лампа и потолок, мебели нет.
