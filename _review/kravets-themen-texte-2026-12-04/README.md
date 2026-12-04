# Вычитка тематических страниц kravets-webdesign.de (04.12.2026)

Задача для агента: исправить тексты по замечаниям ниже в репозитории `moshrell/kravets-site`.
Проверено по коммиту `e977c55` (ветка по умолчанию). Читался немецкий текст; английская (`en`) и украинская (`uk`) версии — зеркала, **каждую правку переносить во все три языка**.

## Где что лежит
- Тексты всех страниц: `src/i18n/themen/<slug>.ts` (`export default defineThema({...})`, блоки `text.de / text.en / text.uk`).
- Интерактивные части: `src/scripts/themen/<slug>.js` (хранение состояния, логика шагов).
- Реестр и хабы: `src/config/themen.ts`, `docs/SEITEN-ANLEITUNG.md`.
- Правила проекта: `CLAUDE.md` в kravets-site (цены/сроки только из `src/config/site.ts`, `node scripts/regress.mjs` перед каждым коммитом, один шаг = один коммит с сообщением на русском, ИИ на сайте не упоминать).

## Всего 19 страниц
- Ratgeber (5): `was-kostet-eine-website`, `baukasten-oder-webdesigner`, `relaunch-checkliste`, `domain-hosting-email`, `google-unternehmensprofil`
- Möglichkeiten (6): `3d-animation`, `konfigurator`, `mehrsprachig`, `online-termine`, `ohne-cookie-banner`, `ohne-wordpress`
- Website-Check (5): `https`, `ladezeit`, `sicherheit`, `externe-dienste`, `impressum-datenschutz`
- Leistungen (3): `google-profil`, `umzug`, `online-shop`

Пометки: **[ошибка]** — грамматика/факт, исправлять обязательно; **[логика]** — противоречие или дыра в смысле; **[понятность]** — жаргон/корявость; **[решение]** — развилка, сначала спросить Степана.

---

## A. Сквозные проблемы (по нескольким страницам)

1. **[ошибка] Замок в браузере.** `https.ts` верно пишет: с Chrome 117 замка нет (нейтральный значок). А `relaunch-checkliste.ts`, пункт `id: 'https'`: «Das Schloss im Browser ist da, …» (замок в браузере на месте). Заменить на: «Die Seite lädt über https, ohne Warnung „Nicht sicher“, und ist nur unter einer Adresse erreichbar, egal ob mit oder ohne www getippt.» (страница грузится по https без предупреждения «Небезопасно»…). Нигде не использовать «Schloss» как признак https.
2. **[ошибка] Patchstack: Median vs Mittel.** `ohne-wordpress.ts`: «im gewichteten Median 5 Stunden»; `sicherheit.ts` (folgen, «Ausgenutzt wird schnell»): «im gewichteten Mittel 5 Stunden». Привести к «gewichteten Median» (как в источнике Patchstack; перед правкой сверить с отчётом по ссылке в `quellen`).
3. **[ошибка] «Мы» вместо «я».** Сайт везде говорит от первого лица «ich». Исправить:
   - `externe-dienste.ts`, beheben «youtube-nocookie hilft nur teilweise»: «In unserer Messung setzte er …» → «In meiner Messung setzte er …».
   - `umzug.ts`, FAQ «Bleibt meine E-Mail-Adresse gleich?»: «alte Mails sichern wir vorher» → «alte Mails sichere ich vorher».
   - (В `online-shop.ts` «Rechtstexte bauen wir zusammen ein» — это «вместе с клиентом», можно оставить.)
4. **[решение] Три пары страниц-дублей** (каннибализация в Google, читатель видит одно и то же):
   - `ohne-cookie-banner` ↔ `externe-dienste`: тот же суд LG München (Google Fonts), § 25 TDDDG, те же способы исправления. Предложение: `ohne-cookie-banner` — про баннер и согласие (что требует баннера), `externe-dienste` — про передачу IP при открытии; убрать повторяющиеся пункты из одной из них и поставить перекрёстные ссылки.
   - `relaunch-checkliste` ↔ `umzug`: оба — переезд сайта, редиректы, почта, «не отменять старый тариф рано». Предложение: Ratgeber = нейтральный чек-лист «кто что делает», `umzug` = продающая страница услуги со ссылкой на чек-лист вместо собственного полного списка.
   - `google-unternehmensprofil` (Ratgeber, «как сделать самому») ↔ `google-profil` (Leistungen, «сделаю за вас»): разделение по смыслу уже есть, но в обеих повторяются правила имени, ранжирование, «бесплатно». Сократить повторы, усилить взаимные ссылки.
5. **[понятность] Повтор фразы про Wix.** «Eine Wix-Seite läuft nur auf den Servern von Wix» стоит в 5 статьях (`was-kostet-eine-website`, `baukasten-oder-webdesigner` ×3, `domain-hosting-email`, `umzug` ×2). В `baukasten-oder-webdesigner` оставить один раз, в остальных статьях сократить до ссылки/короткого упоминания.
6. **[понятность] Написание.** «Plugin» везде, кроме `umzug.ts` («nicht ein weiteres Plug-in») → «Plugin».
7. **[понятность] Хранение состояния — формулировки разные.** Большинство: «bleibt nur in diesem Browser-Tab» (sessionStorage), `relaunch-checkliste`: «in Ihrem Browser (localStorage)». Слово «localStorage» убрать из текста: «Gespeichert wird nur in Ihrem Browser, es wird nichts gesendet.»
8. **[логика] Устаревающие данные:** `ladezeit.ts` — исследование Google 2016 (53 % уходят после 3 с), `mehrsprachig.ts` — опрос CSA 2020. Либо найти свежие источники, либо явно писать год в тексте («Eine ältere Google-Studie (2016) …»).
9. **[понятность] Технические разделы «beheben»** в `https`, `ladezeit`, `sicherheit`, `umzug`, `3d-animation` написаны для разработчика (.htaccess, HSTS, CDN, Caching, TBT, MX-Einträge, EPP-Code, transform/opacity, WCAG-Kriterium). [решение] Варианты: подзаголовок/пометка «Für Ihren Webdesigner» над такими списками или упрощение формулировок. Сам контент верный.

---

## B. Ratgeber

### was-kostet-eine-website.ts — 8/10
- **[логика]** `antwort`: «…und der Baukasten ist nur dann am günstigsten, wenn Ihre eigene Zeit nichts kostet.» противоречит FAQ («mit Ihrer Zeit gerechnet oft schon [teurer], ab etwa fünf Seiten…» — то есть при маленьком сайте конструктор дешевле и со временем). → «…und der Baukasten ist oft nur dann am günstigsten, wenn Sie Ihre eigene Zeit nicht mitrechnen.»
- **[ошибка]** FAQ 1: «bei Wix im Paket Light 16,66 € bei jährlicher Zahlung» → «16,66 € im Monat bei jährlicher Zahlung».
- **[понятность]** `live.stunde`: «Ihre Stunde ist wert» (незаконченная фраза) → «Was ist Ihnen eine Stunde wert?».
- **[понятность]** `live.text`: «das Geld (voll)» → «das Geld (ausgefüllt)».
- **[логика]** `title`: «Was kostet eine Website 2026?» — с 01.01.2027 обновить год (и `description`, если там год).
- **[решение]** Цены фрилансеров/агентств (500–5.000 € / 3.000–20.000 €) взяты только из блога Wix — конкурента, заинтересованного их завысить. Добавить второй независимый источник (напр. IONOS Digital Guide уже в `quellen`, проверить, даёт ли он диапазоны).

### baukasten-oder-webdesigner.ts — 8/10
- **[понятность]** `antwort` — одно длинное предложение из двух главных. Разделить точкой перед «Ein Webdesigner lohnt sich…».
- **[логика]** Вопрос `id: 'aendern'` смешивает «как часто» и «кто меняет». Нет варианта «часто, но пусть делает кто-то другой». Добавить вариант, напр. `{ t: 'Oft, aber lieber machen lassen', w: 1, k: 'oft, machen lassen', r: 'Klären Sie, was eine einzelne Änderung oder die Pflege kostet und wie schnell sie umgesetzt wird.' }` (вес согласовать с логикой весов в `src/scripts/themen/baukasten-oder-webdesigner.js`).
- **[понятность]** «Jimdo nennt Cookie-Banner, Impressum und Datenschutzerklärung schon im kostenlosen Paket.» → «Bei Jimdo sind Cookie-Banner, Impressum und Datenschutzerklärung laut Preisseite schon im kostenlosen Paket enthalten.»
- **[понятность]** «Hosting und Zertifikat» → «Hosting und Zertifikat (für https)». НЕ писать «Schloss» (см. A1).
- **[понятность]** «Squarespace exportiert Inhalte als WordPress-Datei» → «Squarespace kann Inhalte in ein Format exportieren, das WordPress einlesen kann, aber nicht alle Seitentypen.»

### relaunch-checkliste.ts — 7/10
- **[ошибка]** abschnitte «Jede Seite einzeln»: «Alles auf die Startseite zu leiten, rät Google ab.» (abraten требует «davon») → «Google rät davon ab, alles auf die Startseite umzuleiten.»
- **[ошибка]** «Nach Google kann es einige Wochen…» (читается как «после Google») → «Laut Google kann es einige Wochen…».
- **[понятность]** пункт `postfach`: «Ihr Webdesigner übernimmt sie, bevor irgendetwas umgestellt wird.» (неясно, что значит «übernimmt sie») → «Ihr Webdesigner notiert diese Einstellung und überträgt sie zum neuen Anbieter, bevor irgendetwas umgestellt wird.»
- **[понятность]** `live.text`: «also wer Ihre neue Website baut, ob ich oder jemand anderes» → «also derjenige, der Ihre neue Website baut, egal ob ich oder jemand anderes».
- **[ошибка]** пункт `https`: «Das Schloss im Browser ist da…» — см. A1.
- **[понятность]** `live.note`: убрать «(localStorage)» — см. A7.
- **[понятность]** FAQ «Verliere ich…»: «behandelt Google den Wechsel wie einen Umzug» (тавтология) → «überträgt Google die bisherigen Plätze nach und nach auf die neuen Seiten».

### domain-hosting-email.ts — 8/10
- **[ошибка]** punkt «Domain auf Ihren Namen»: «…AuthInfo-Code, der 30 Tage gilt. Ist er nicht mehr aktiv, fordert der neue Anbieter…» — «er» читается как «код». → «…der 30 Tage gilt. Reagiert der bisherige Anbieter nicht mehr, fordert der neue Anbieter den Code bei DENIC an…»
- **[логика]** «Wer bekommt die Rechnung? … ist der Vertrag sehr wahrscheinlich Ihrer.» — кто платит ≠ кто владелец домена. Дописать: «Sicher ist es erst, wenn im Login beim Anbieter Sie als Inhaber eingetragen sind.»
- **[логика]** Hosting: «Ein Mietvertrag, meist zusammen mit der Domain.» vs FAQ «es sind zwei Verträge, oft beim selben Anbieter». Привести к одному: «Ein eigener Mietvertrag, oft beim selben Anbieter wie die Domain.»
- **[понятность]** `live.haengt`: «Aber die Domain läuft auf ihn: Ohne sie ist das unter Ihrer Adresse nicht erreichbar.» (неясное «das», два двоеточия) → «Aber die Domain läuft auf ihn. Ohne sie ist dieser Baustein unter Ihrer Adresse nicht erreichbar.»
- **[понятность]** FAQ: сравнение «wie Hausnummer und Grundstück» → «wie Adresse und Mietwohnung» (сходится с «Mietvertrag»).

### google-unternehmensprofil.ts — 7/10
- **[ошибка]** Заголовок пункта «Während der Postkarte Daten ändern» → «Daten ändern, während die Postkarte unterwegs ist».
- **[логика]** Противоречие: «Code weitergeben: Den Bestätigungscode niemandem nennen, auch nicht Dienstleistern…» vs `angebot.punkte`: «Begleitung bei der Bestätigung». → «Begleitung bei der Bestätigung (den Code geben Sie selbst ein)». (В `google-profil.ts` уже так: «der Code kommt an Sie».)
- **[логика]** Мастер хранит прогресс в `sessionStorage` (`src/scripts/themen/google-unternehmensprofil.js`), а ожидание открытки до 14 дней — вкладку закроют, прогресс пропадёт. Перевести на `localStorage` (как `relaunch-checkliste`), обновить `live.text` и `live.note` («bleibt in diesem Browser gespeichert»). Ошибки хранения — в `console.error` с именем модуля (правило CLAUDE.md).
- **[логика]** Шаг «Einzugsgebiet festlegen» показывается всегда, в т. ч. при ответе «Ja» (клиенты приходят в магазин). Либо пропускать/помечать как необязательный при «Ja», либо в тексте: «Nur nötig, wenn Sie zu Kunden fahren. Mit Ladengeschäft optional.»
- **[понятность]** «Eine gemietete Postanschrift ohne echtes Büro darf kein Profil haben.» → «Eine gemietete Postanschrift ohne echtes Büro ist als Adresse nicht erlaubt.»

---

## C. Möglichkeiten

### 3d-animation.ts — 7/10
- **[ошибка]** «für jedes bleiben 16,66 ms» → «16,67 ms» (1000/60 = 16,666…).
- **[понятность]** Для владельца бизнеса тяжело: transform/opacity, INP, LCP, WebGL, «WCAG 2.2, Kriterium 2.2.2, Stufe A». См. A9.

### konfigurator.ts — 8/10
- **[логика / решение]** Раздел «Auch in Ihre bestehende Website»: «…wird mit einer Codezeile in Ihre vorhandene Seite eingesetzt» + «lädt nichts von fremden Servern, ein Cookie-Banner wird dadurch nicht nötig». Если строка кода грузит калькулятор с сервера Kravets, для сайта клиента это и есть чужой сервер (IP посетителя уходит туда — ровно то, что критикуют `externe-dienste`/`ohne-cookie-banner`). Уточнить у Степана, как встраивается (файлы кладутся на сервер клиента или грузятся с нашего), и написать честно: напр. «Die Dateien des Rechners liegen auf Ihrem eigenen Server, dadurch lädt er nichts von fremden Servern.»
- **[логика]** FAQ «Was passiert mit den Daten der Kunden?»: «In der Datenschutzerklärung steht das bereits.» — неверно для чужого существующего сайта. → «Bei einer neuen Website von mir steht das bereits in der Datenschutzerklärung. Auf einer bestehenden Seite prüfen wir, ob sie ergänzt werden muss.»

### mehrsprachig.ts — 7/10
- **[логика]** «Zehn Minuten reichen für eine kleine Website.» (вычитка носителем) — нереалистично. → «Für eine kleine Website reicht meist eine Stunde.» или убрать срок.
- **[понятность]** Пункт про спам: «Werden viele Seiten ungeprüft maschinell erzeugt, nennt Google … ausdrücklich als Beispiel…» (условие не связано с главной частью) → «Google nennt in seinen Spam-Richtlinien automatisches Übersetzen ohne Prüfung ausdrücklich als Beispiel für massenhaft erzeugte Inhalte ohne Mehrwert.»
- **[понятность]** «Was es kostet»: «…mit eigenen Adressen und hreflang» — выше это удачно названо «unsichtbarer Hinweis». → «…mit eigenen Adressen und dem unsichtbaren Hinweis für Google (hreflang)».
- **[понятность]** FAQ: «in welcher Sprache Sie am häufigsten Anrufe bekommen, die mühsam sind» → «bei welchen Anrufen Sie sich am häufigsten mühsam verständigen».
- **[логика]** Опрос CSA 2020 — см. A8.

### online-termine.ts — 9/10
- **[ошибка]** Заголовок «Button statt eingebettetes Fenster» → «Button statt eingebettetem Fenster» (разговорная норма) или «Button statt eines eingebetteten Fensters».
- **[понятность]** Вариант ответа «Mehrere Leute, feste Zeiten» размыт → «Mehrere Mitarbeiter mit eigenen Terminen».

### ohne-cookie-banner.ts — 8/10
- **[решение]** Дубль с `externe-dienste` — см. A4.
- **[понятность]** `erkennen.intro`: «…sehen Sie in zwei Minuten» при инструкции через «Untersuchen» → «Netzwerk» — для неспециалиста оптимистично. → «…in ein paar Minuten» и первым пунктом поставить Website-Check (он автоматический).

### ohne-wordpress.ts — 8/10
- **[понятность]** «Für Preise, Öffnungszeiten oder ein neues Foto ist das meist schneller, als sich selbst einzuloggen.» звучит как продажа. → «Für Preise, Öffnungszeiten oder ein neues Foto genügt eine kurze Nachricht.»
- Числа Patchstack — см. A2 (здесь уже «Median», правильно).

---

## D. Website-Check

### https.ts — 9/10
- Текст сильный. Только A9 (раздел beheben: .htaccess, HSTS, Mixed Content — для разработчика).

### ladezeit.ts — 7/10
- **[понятность]** Заголовок обещает «einfach erklärt», а в тексте Latenz, TBT, CDN, Caching, «Synchrone Skripte im Kopf», «Zeit bis zum ersten Byte». См. A9; как минимум пояснить в скобках простыми словами.
- **[логика]** Исследование 2016 — см. A8.
- `antwort`: «…Google misst das mit drei Werten (LCP, INP, CLS), und im Mobilfunknetz zählt jedes Megabyte.» — два разных тезиса в одном предложении; разделить.

### sicherheit.ts — 7/10
- **[ошибка]** «im gewichteten Mittel» → «im gewichteten Median» (A2).
- **[понятность]** `antwort` — длинное предложение через «;». Разделить: «Fehlende Header sind kein Gesetzesverstoß, aber offene Türen, die sich mit wenigen Zeilen schließen lassen. Gefährlicher ist veraltete Software: Bekannte Lücken in WordPress-Plugins werden oft binnen Stunden ausgenutzt.»
- **[логика]** Демо «Konto löschen» мало что говорит владельцу сайта-визитки (FAQ это частично снимает). В `live.text` добавить одну фразу, когда это актуально: «Relevant vor allem für Seiten mit Login, Bestellung oder Formular.»

### externe-dienste.ts — 7/10
- **[ошибка]** «In unserer Messung» → «In meiner Messung» (A3).
- **[решение]** Дубль с `ohne-cookie-banner` — A4.

### impressum-datenschutz.ts — 8/10
- **[логика]** `antwort`: «Name, Anschrift, E-Mail und Telefon braucht jeder Betrieb» — абсолютно, а FAQ честно говорит, что закон требует второй быстрый канал, телефон — позиция IHK. → «Name, Anschrift, E-Mail und in der Regel eine Telefonnummer braucht jeder Betrieb, …»
- **[решение]** В выборе Rechtsform только «Einzelunternehmen» и «GmbH / UG». Нет GbR (частая у малого бизнеса: нужны имена всех Gesellschafter). Добавить `gbr` в `forms` и пункт `name_gbr` («Namen aller Gesellschafter») + логику в `src/scripts/themen/impressum-datenschutz.js`. Юридически сверить с источниками IHK из `quellen`.

---

## E. Leistungen

### google-profil.ts — 7/10
- **[логика]** `antwort`: «…bei Google bestätigen, fertig.» — упрощение (открытка до 14 дней + проверка до 5 рабочих дней). → «…bei Google bestätigen (je nach Methode Minuten bis zwei Wochen), dann ist der Eintrag sichtbar.»
- **[логика]** erkennen «In Google Maps nachsehen»: «…wurde das Profil nie bestätigt: Dann kann jeder Änderungen vorschlagen, und Sie verwalten es nicht.» — предлагать правки можно и к подтверждённому профилю. → «…wurde das Profil nie bestätigt: Dann verwaltet es niemand, und Änderungsvorschläge anderer gehen ohne Ihre Prüfung durch.» (Формулировку сверить со справкой Google.)
- **[решение]** Повторы с Ratgeber-статьёй — A4.

### umzug.ts — 7/10
- **[логика]** `title`: «Website-Umzug von Jimdo, Wix oder WordPress», а H1 и карточка: «vom Baukasten». WordPress — не конструктор. → H1: «Wie zieht Ihre Website von Jimdo, Wix oder WordPress <em class="s">um</em>?» или «vom Baukasten oder WordPress».
- **[ошибка]** «alte Mails sichern wir vorher» → «sichere ich» (A3).
- **[ошибка]** «nicht ein weiteres Plug-in» → «Plugin» (A6).
- **[понятность]** MX-Einträge, EPP-Code, 301/308, Sitemap, Search Console — пояснять в скобках при первом упоминании (напр. «MX-Einträge (die Einstellung, wohin Ihre Mails gehen)»). См. A9.
- **[решение]** Дубль с `relaunch-checkliste` — A4.

### online-shop.ts — 8/10
- **[логика]** `live.h`: «Ein echter kleiner Shop, er verkauft meine Leistungen» + `antwort`: «…an einem kleinen echten Shop», а дальше «kein Kauf, keine Zahlung». Читатель не понимает, магазин это или форма запроса. → `live.h`: «Ein Shop zum Ausprobieren, mit meinen Leistungen»; в `antwort` «…an einem kleinen Shop zum Ausprobieren durch»; в `description`/`karte.text` «Ein kleiner echter Shop» → «Ein kleiner Shop zum Durchklicken».
- **[понятность]** «Ich baue beides, auch große Shops» повторяется трижды (абзац Shopify, пункт «Wachsen», FAQ). Оставить в одном месте.

---

## Порядок работы (предложение)
1. Обязательные ошибки: A1, A2, A3, A6 + все пункты **[ошибка]** по страницам (одним-двумя коммитами).
2. **[логика]** без развилок (was-kostet antwort, domain-hosting, google-unternehmensprofil: код + localStorage + Einzugsgebiet, google-profil, umzug H1, online-shop, impressum antwort).
3. **[понятность]**.
4. **[решение]** — собрать вопросы для Степана одним сообщением: дубли (A4), технические разделы (A9), konfigurator (как встраивается), GbR в Impressum-чек-листе, второй источник цен.

После каждой правки: `npm run build`, `node scripts/regress.mjs` (аудит без новых ошибок), проверить EN/UK версии.
