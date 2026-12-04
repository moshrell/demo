# Treppauf — Blender-Szene (Hausverwaltung-Demo)
Szene komplett aus Code (`build.py`), Blender 4.2. ТЗ: `_briefs/hausverwaltung/01_TZ_treppauf.txt`.

Запуск: `blender -b -P build.py -- --out /tmp/tp --fmt tel|telclose|pc --samples 40`
(в облаке: Blender 4.2 tar.xz с download.blender.org, CPU, ~1–2 мин на кадр при 40 сэмплах).

## Статус 04.12.2026
Первый черновик стопа 1 «Haustür» (вход): дверь, табло звонков (Klingelbrett), фонарь, ступени, кадки, мокрая плитка.
Кадры: `preview/stopp1_tel.jpg`, `stopp1_telclose.jpg`, `stopp1_pc.jpg`.

Известное, что править до финала:
- Фасад плоский: нужен лепной декор Altbau (карнизы, наличники, рустика с объёмом), цокольный камень.
- Фонарь — коробка; тень над ним (от уличного прожектора) выглядит пятном.
- Свет в арке пересвечен; окна-«лайтбоксы» без интерьера.
- Нет неба/улицы в кадре ПК; нет пролёта камеры (пока только стоп-кадры).
- Финальный рендер — Cycles на GPU Степана, больше сэмплов.
