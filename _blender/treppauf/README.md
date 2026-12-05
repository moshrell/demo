# Treppauf — Blender-Szene (Hausverwaltung-Demo)
Szene komplett aus Code (`build.py`), Blender 4.2. ТЗ: `_briefs/hausverwaltung/01_TZ_treppauf.txt`.

Запуск: `blender -b -P build.py -- --out /tmp/tp --fmt tel|telclose|pc --samples 40`
(в облаке: Blender 4.2 tar.xz с download.blender.org, CPU, ~1–2 мин на кадр при 40 сэмплах).

## Статус 05.12.2026
Стоп 1 «Haustür»: фасад Gründerzeit (рустика EG, наличники с фронтонами, балкон с ковкой, карниз с зубчиками, мансарда),
дверь с веерным окном, фонари, табло звонков (Klingelbrett), мокрая мостовая, соседние дома, синий час.
Пролёт: `--fmt telfly|pcfly --frames 72 --res 540` (улица → дверь → табло); кадры идут в `treppauf/public/fly/tel|pc/`.
Превью-кадры: `preview/stopp1_*.jpg`.

Что улучшить к финалу:
- Интерьеры окон: сейчас светящиеся стенки + «шторы» из матового стекла; нужны силуэты мебели/ламп.
- Больше кадров (120–150) и сэмплов на GPU Степана, чтобы не было ступенек при медленном скролле.
- Стопы 2–5 (Hausflur, Treppenhaus, Dachboden, Dach) не построены.
