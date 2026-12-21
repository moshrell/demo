# _blender — исходники 3D-фильмов (перенесены с ПК 25.11.2026)

Как делать и дорабатывать сцены: скилл `.claude/skills/blender-film/` (общие инструменты, правила, обзор всех сцен).

`bay-film/` — Blender-пайплайн для Glanzleistung (интро-заезд, цвета плёнки, десктоп). Раньше: `D:\Webdesign\bay-film`.
- Есть: скрипты (`*.py`, `*.sh`, `*.bat`, `*.js`/`*.mjs`), планы и README по версиям (`v2-blender`, `v3`, `v4`), модели `v4/assets/*.glb`, HDRI/текстуры Poly Haven, CREDITS.
- `v3/scripts/assets/m6.glb` не загружен: это тот же файл, что `v4/assets/m6.glb` (скопировать перед рендером v3).
- Не загружено: готовые рендеры (`out/`, `preview/`, кадры `*.png`, `*.mp4`) — их итог уже лежит в `glanzleistung/public/media`; пересобрать можно скриптами на видеокарте ПК.
- Не загружено: `v4/assets/street_city_7_for_games_free.glb` (лицензия модели неясна, в публичный репозиторий не кладём). Для повторного рендера уличной сцены скачать заново со Sketchfab и проверить лицензию.
- Лицензии: BMW M6 E64 Cabrio от obviously.csmx (CC BY 4.0), Poly Haven (CC0) — см. `bay-film/v4/CREDITS.txt`.
