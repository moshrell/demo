# B · salon-mittwoch (аудит, фаза 1)

Источник: `/home/claude/demo/salon-mittwoch`, публикация: `kravets-site/public/vorschau/friseur/salon-mittwoch/`.
Проверено: один прогон `regress.mjs --audit` (23 пункта), сравнение текста сборки с публикацией, код `Booking.astro` (выборочно), README. Скриншоты не снимались (экономный режим); 3D-интро (кресло, `intro.js`/`intro-sit.js`) глазами не проверено.

## 0. ГЛАВНОЕ: опубликованная версия отличается от исходника (почти наверняка новее)
Отличия главной (~140 строк):
- публикация: модель «запрос» («Termin anfragen», «Mit Auswahl anfragen», «Wir rufen Sie zurück und machen den Termin mit Ihnen fest, meist noch am selben Tag», «Neue Anfrage», шаг «Kontakt», «Wann passt es Ihnen? optional»); исходник: прямая бронь (шаги Tag / Uhrzeit / Daten, «Freie Zeiten für ca. …», «Neue Buchung»);
- цены: публикация «Schnitt & Föhnen ab 39 €, Komplettfarbe ab 65 €, Balayage ab 120 €, Glossing ab 35 €, Waschen & Föhnen ab 25 €»; исходник 49/79/150/42/32 €;
- публикация: подсказка «Wischen für mehr →» у галереи, кнопка «Anrufen», строка «4,9 ★ bei Google · 186 Bewertungen» (помечено «Beispielwert»), другой текст согласия («Ich habe die Hinweise zum Datenschutz gelesen…»), Datenschutz: «lädt ohne Ihr Zutun keine Inhalte von Drittanbietern» (значит, есть что-то по клику, вероятно карта).
Тот же переход «buchen → anfragen» и те же цены, что в studio-kamm и salon-nelke, где публикация явно новее. Git-историю не смотрел (запрет), **координатору сверить по `git log`**.
**Решение (фаза 3, первым шагом):** вернуть исходник версии публикации (коммит/ветка), без этого `npm run publish` откатит сайт к модели «бронь» и старым ценам. Находки ниже сняты со старого исходника: после догонки повторить `--audit`.

## 1. Находки аудита (по исходнику; перепроверить после догонки)
- **Кнопка «Intro überspringen»** 173×35 и шрифт 10,9 px (на всех экранах), подсказка «Scrollen» 11,2 px: для людей, которым интро мешает, это единственный выход, он должен быть заметным. **Решение:** 44 px высоты, 13 px шрифт.
- Подписи длины волос «bis 15 cm / 15–35 cm / ab 35 cm» 9,9 px (на всех экранах), `span.lbl «Haarlänge»` 11,5 px: от них зависит цена. **Решение:** ≥ 12,5 px.
- Шаги записи «Leistung / Tag…» 10,9 px на планшете/ПК, `p.eyebrow` 11,8 px, «· Demo-Website · fiktiver Salon» 9,9 px: **решение** ≥ 12 px.
- Контраст «· unverbindlich» 3,3:1 на ПК: **решение** цвет `--ink-soft` темнее.
- Зоны нажатия: «Impressum» 87×27, «Datenschutz» 101×27, «Konzept & Umsetzung…» 250×20 (подвал), `a.back` 174×20, `a.demo-pill` 98×33. **Решение:** `min-height: 44px`.

## 2. Телефон для звонка похож на настоящий
`site.json` → `0511 123 45 67`. **Решение:** `030 23125 4xx`.

## 3. Отзывы с рейтингом Google (только в публикации)
«4,9 ★ bei Google · 186 Bewertungen» с пометкой «Beispielwert»: вымышленный рейтинг чужой платформы. В демо помечено, но если шаблон уйдёт клиенту, цифру легко забыть заменить, а фальшивый рейтинг Google в рекламе = UWG-риск. **Решение:** оставить, но в коде `TODO vom Kunden` + в README; см. развилку.

## 4. Ложные срабатывания
- «обрезан текст: div.pin Scrollen / Ihr Platz ist bereit…» (390): это «пин» скролл-интро, текст появляется по ходу прокрутки, **не ошибка** (проверить глазами после догонки, вместе с интро на телефоне).

## Что в порядке (по коду исходника)
Форма: label, placeholder, autocomplete, согласие + Datenschutz в новой вкладке, ошибка, sessionStorage (согласие не сохраняется), Summe в шаге и в подтверждении. Длинных тире в текстах нет (только в комментариях кода), подсветки автозаполнения нет. Без GPU интро заменяется облегчённым вариантом (README).

## Развилки для Степана
- Рейтинг «4,9 ★ bei Google · 186 Bewertungen» в демо: оставить как приманку (помечено «Beispielwert») или убрать, чтобы демо не показывало выдуманную оценку Google? По умолчанию оставляем, с `TODO vom Kunden`.
