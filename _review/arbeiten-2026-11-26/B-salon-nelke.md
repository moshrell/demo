# B · salon-nelke (аудит, фаза 1)

Источник: `/home/claude/demo/salon-nelke`, публикация: `kravets-site/public/vorschau/friseur/salon-nelke/`.
Проверено: один прогон `regress.mjs --audit` (30 пунктов), сравнение текста сборки с публикацией, код `Services.astro`, `Looks.astro`, `Booking.astro` (выборочно). Скриншоты не снимались (экономный режим).

## 0. ГЛАВНОЕ: опубликованная версия заметно новее исходника
Текст главной отличается в ~160 строках. На сайте есть то, чего нет в `src/`:
- модель «запрос, а не бронь»: «Termin anfragen», «Diesen Look anfragen», «Mit Auswahl anfragen», «Anfragen →», «Neue Anfrage», «Das ist eine Anfrage, noch kein fester Termin. Wir melden uns innerhalb von 24 Stunden…»; поле «Genaue Wunschzeit (optional)» 09:00–19:00; «bis zu drei Wunschtage»;
- блок «Arbeiten · Aus dem Salon» (Balayage, Kupferlocken, Kurz & Bart, Weicher Bob, Hochsteckfrisur) и адрес «Der Salon · Nelkenweg 9»;
- блок «Gut zu wissen · Bevor Sie kommen» (Gutscheine, Erstbesuch, Hochzeit & Abiball, Termin absagen, Bezahlen, Anfahrt);
- цены диапазонами («Schnitt & Föhnen · 39–59 €», «Komplettfarbe · ab 65 €», «Balayage · ab 120 €»…), в исходнике везде «ab …» и выше (49/79/150 €);
- «An Feiertagen geschlossen. 24.12. und 31.12.: 9 – 13 Uhr», кнопки «Anrufen», «← Zurück zum Salon» (в исходнике «zum Studio»).
Направление (публикация новее) видно по тому же переходу «buchen → anfragen» во всех трёх салонах (studio-kamm, salon-mittwoch, salon-nelke) и по добавленным блокам; git-историю я не смотрел (запрет на git), **координатору сверить по `git log` kravets-site/demo**.
**Решение (фаза 3, первым шагом):** найти коммит/ветку исходника, из которой собрана публикация, и вернуть его в `salon-nelke/`; если его нет, восстановить по опубликованной сборке. Потом повторить `--audit`: находки ниже сняты со старого исходника, часть может уже не относиться к сайту.

## 1. Находки аудита (по исходнику; перепроверить после догонки)
- **Карточки «Looks» на 390 px обрезают цену** (`div.card` «Kupferlocken / Ausprobieren → / ab …», 4 карточки): нижняя строка с ценой не помещается в карточку. **Решение:** `grid-template-rows: 1fr auto` уже есть, убрать фиксированную высоту/`aspect-ratio` у карточки на узких экранах или уменьшить картинку-лицо, чтобы цена была видна целиком.
- **Кнопки цвета волос 38×38** (Schwarz, Kupfer, Blond, Silber, Rosé, Blau) в конструкторе: главный игровой элемент, пальцем мелко. **Решение:** 44×44 (кружок оставить 38, увеличить зону нажатия `padding`/`::after`).
- `button.book «Buchen →»` 84×36, `a.back` 168×22, `a.demo-pill` 98×38: **решение** `min-height: 44px`.
- Мелкий шрифт: «bis 19:00 Uhr» 10,9 px (статус «открыто» в шапке, на всех экранах), подписи длины «bis 15 cm / 15–35 cm / ab 35 cm» 9,9 px на планшете/ПК (влияют на цену), `span.lbl` 11,5 px, `look-parts` 11,8 px, «· Demo-Website · fiktiver Salon» 10,2 px. **Решение:** минимум 12 px, подписи длины 12,5 px.
- Контраст «Salon Nelke» в подвале 2,6:1 (крупный текст, нужно 3:1): **решение** темнее/светлее на один шаг палитры.

## 2. Телефон для звонка похож на настоящий
`site.json` → `0511 765 43 21` (ссылка `tel:` в контактах). **Решение:** `030 23125 4xx` (демо-диапазон).

## 3. Ложные срабатывания
- Контраст 2,4:1 у «Mit Auswahl buchen →»: кнопка в состоянии `aria-disabled` (`opacity: .35`), пока ничего не выбрано; WCAG к неактивным элементам требование не применяет, **не ошибка**. Но надпись почти не читается: **по желанию** `opacity: .55` + подсказка «Erst Leistung wählen».

## Что в порядке (по коду)
Форма: label, placeholder, autocomplete, согласие + Datenschutz в новой вкладке, ошибка, sessionStorage (согласие не сохраняется), Summe в шаге и в подтверждении. Длинных тире нет, подсветки автозаполнения нет.

## Развилки для Степана
- Нет (какая версия правильная, решает история git, а не вкус; если окажется, что модель «buchen» новее, это уже вопрос к Степану: «бронь» или «запрос»).

## Ревью (A)
- Согласен: п. 0 блокирующий (как salon-mittwoch и studio-kamm), находки п. 1 перепроверить после догонки.
- П. 1, карточки Looks: сначала проверить на догнанной версии (в публикации карточки могли измениться: «Diesen Look anfragen»), не чинить по старому исходнику.
- Ложное срабатывание «Mit Auswahl buchen» (неактивная кнопка): согласен, что не нарушение WCAG; предложение `opacity: .55` + подсказка поддерживаю — это видимая главная кнопка.
- Пропущено: placeholder `z. B. 0511 1234567` (`Booking.astro:73`) → стандарт `z. B. 030 23125 123`.
