# wandlung · Hollenbeck Ausbau & Sanierung (Demo, Bau)

Vorschau: https://moshrell.github.io/demo/wandlung/ · Portfolio-Pfad: `/vorschau/bau/wandlung/`
Brief: `_briefs/bau/02_sanierung_wandlung.txt` · TZ: `TZ.txt` · 3D-Quelle: `_blender/wandlung/`

## Was es ist
Sanierungs-Planer: eine Altbau-Stube (70er), in Blender aus Code gebaut. Besucher tippt Gewerke an (Boden, Wände, Fenster, Heizkörper, Decke & Licht, Elektrik),
jede Arbeit „passiert“ im Bild: Dielen werden Brett für Brett verlegt, Wände in senkrechten Bahnen wie mit der Farbrolle gestrichen (scharfe Kante, Bahn für Bahn von links nach rechts), Fenster von unten eingesetzt. Dazu laufender Richtpreis
(von–bis, brutto), Dauer in Arbeitstagen und ein Bauzeitenplan (wer kommt wann), Übergabe der Auswahl in die Anfrage.
- **Vorher / Nachher** (Knopf auf dem Bild, sobald etwas gewählt ist): Trennlinie wischt einmal durchs Bild, danach mit Finger/Maus ziehen; waagerecht verschiebt die Linie, senkrecht scrollt die Seite.
- **Einziehen** (Knopf erscheint, wenn alle 6 Gewerke gewählt sind und Abendbilder in `scene.json → live` stehen): Überblendung auf denselben Raum mit Möbeln und Abendlicht, passend zu Boden × Wandfarbe (9 Bilder je Format). Ohne `live` bleibt der Knopf weg.
- Telefon: Überschrift unter dem Bild (Decke frei), beim Antippen weiter unten scrollt die Seite so, dass das Bild wieder sichtbar ist.
- „Wer zu Ihnen kommt“: Fakten + 3 Fotos (Unsplash-Lizenz, Symbolbilder, keine erkennbaren Gesichter), Nachweis im Impressum.

## Wie die Bilder entstehen
1. `_blender/wandlung/room.py`: Raum mit Schlüsseln `walls= floor= window= rad= ceil= elec= cam=`. Texturen/HDRI Poly Haven (CC0), `fetch_assets.sh`.
2. Beauty-Renders auf der GPU des Laptops (GTX 1650, ~65 s Hochformat 900×1600, ~90 s Querformat 1920×1080, 160 Samples), 46 Bilder: Basis, je Wandfarbe Wände/Decke/Fenster/Heizkörper/Elektrik, 3 Böden.
   Ablauf: `D:\Webdesign\_render\RENDER-WATCH.bat` läuft, Jobs (`*.job.cmd`) landen in `D:\Webdesign\_render\queue`, Ergebnis in `D:\Webdesign\_render\wandlung\out`.
3. In der Cloud: `mode=order` (Verlegereihenfolge der Bretter/Fliesen) und `mode=ids` (Kategorien je Pixel) bei 1 Sample.
4. `_blender/wandlung/process.py` schneidet Ebenen zu (nur Bereich der jeweiligen Arbeit), baut Reihenfolge-Karten (0 = nicht Teil der Ebene) und `scene.json`
   → `public/scene/p` (Hochformat) und `public/scene/l` (Querformat/Tablet/Desktop).
5. `src/components/Planer.astro`: WebGL1, Basisbild + Ebenen, Schwelle über die Reihenfolge-Karte. Decke/Fenster/Heizkörper/Elektrik hängen von der Wandfarbe ab
   (dahinter frei werdende Wand), deshalb je Wandfarbe ein Render und Überblendung im Takt der Wand-Animation.
6. Wände: `_blender/wandlung/walls_order.py` baut aus der Masken-Karte `walls.png` die Bahnen der Farbrolle als 16-Bit-Karte `walls16.png` (R grob, G fein; 8 Bit gab Stufen). process.py ruft es am Ende selbst auf.
7. Einziehen: `room.py live=1` (Möbel von Poly Haven, CC0: `fetch_models.sh`; Stehleuchte, Teppich, Topf aus Code; Abendhimmel, Spots und Stehleuchte an). Renders → `live.py` → `live-<boden>-<wand>.webp` + `scene.json → live`.
8. Decke: Einbauspots jetzt als Ring mit Reflektor (tagsüber aus), im Abendbild leuchtend. Neue Decken-Renders → `ceil_update.py`.
   Liste der GPU-Aufträge: `_blender/wandlung/jobs_01-12.txt`.

## Stand 01.12. (GPU-Rendern fertig)
- Einstieg (Hero): erst das fertige Zimmer (B3: Weiß, Fischgrät, Möbel, Tag, Sonne), dann wischt eine Linie den alten Raum herein; einmal pro Sitzung (`sessionStorage wandlung:plan:intro`), Tippen bricht ab, bei „weniger Bewegung“ oder Plan im Link gleich der alte Raum. Erstes Bild wählt ein kleines Inline-Skript vor dem Laden (kein Aufblitzen).
- Altzustand mit Schrankwand, Schaukelstuhl, Kartons, Leiter, Uhr (`props.webp`); beim ersten Gewerk „Erst wird ausgeräumt“ (0,65 s), dann starten die Arbeiten.
- Boden „Eiche Fischgrät“ Stab für Stab, vom Fenster zur Tür. Hochformat: Reihenfolge auf den sichtbaren Bildausschnitt verteilt (sonst wirkt der Boden nach der halben Zeit fertig).
- Einziehen bei Tag, 9 Bilder je Format. Abendvariante bleibt in room.py (`light=abend`), nicht gerendert.
- Renders: D:\Webdesign\_render\wandlung\out2 (66 Stück, Job `wandlung-v3`), ids/order in der Cloud gerechnet. Varianten-Bögen in `_blender/wandlung/varianten/`.

## Variante B (Vorschau, 02.12., Entscheidung offen)
`/variante-b/` (`src/pages/variante-b.astro` + `src/components/PlanerB.astro`, gleiche Logik und Bilder wie A): Raum im Vollbild, Punkte direkt auf Boden, Wänden, Fenster, Heizkörper, Decke, Steckdose; Telefon: Schublade unten (zu: Summe + Anfragen, Varianten der zuletzt angetippten Arbeit; auf: Auswahl, Raumgröße, Bauzeitenplan); Querformat: schwebende Karte rechts.
Punkte-Positionen als Bildanteile (HP/HL) im Kopf von PlanerB, Lage per object-fit-cover-Rechnung. Grenzen: Telefon quer (844×390) Punkte Wände/Fenster liegen eng; Tablet hoch nutzt das Hochformat-Bild (900 px), auf 2×-Displays leicht weich; ohne JavaScript bleibt die Bühne dunkel. Wenn B gewählt wird: A ersetzen, Planer.astro entfernen.

## Bekannte Grenzen
- Bauzeitenplan: vereinfachte Reihenfolge (Fenster/Heizkörper vorweg und teils parallel, dann Elektrik → Decke → Wände → Boden), dieselbe Rechnung wie die Arbeitstage.
- Desktop mit allen 6 Gewerken: Bauzeitenplan passt nicht ganz in die Spalte, die Spalte scrollt (Summenleiste bleibt unten).
- Fotos „Wer zu Ihnen kommt“ sind Symbolbilder von Unsplash; beim echten Kunden durch eigene Baustellenfotos ersetzen. Keine erfundenen Bewertungen: echte Google-Bewertungen des Kunden einsetzen.
- Kombinationen werden aus Ebenen zusammengesetzt: Reflexe im neuen Boden zeigen die alte Tapete, Lichtbounce der neuen Wandfarbe auf Decke/Boden fehlt. Beim Durchklicken nicht auffällig.
- Fenster neu: Raum wird per CSS-Filter minimal heller (kein eigenes Licht-Render).
- Spiegelung der alten Glühbirne im neuen Fenster wird in process.py herausretuschiert (Kabel-Spiegelung bleibt schwach sichtbar).
- Desktop: Querformat-Render wird auf das Bühnenformat (~1,2:1) beschnitten, die Tür rechts ist dann außerhalb.
- Kein echtes Telefon getestet, nur Headless-Chrome (SwiftShader). Ohne WebGL: Basisbild + Preisrechner funktionieren, Bild ändert sich nicht.
- Preise: Richtwerte, recherchiert 01.12.2026 (baufivergleich.de, clean-invoice.com, sparkasse.de, reduco.ai), siehe TZ.txt. Beim echten Kunden durch seine Preise ersetzen.
- Impressum: Handelsregister, USt-ID, Handwerksrolle als TODO (Demo).
- Anfrage: Demo, nichts wird gesendet. Echter Kunde: `server/form.php` (siehe `_template`).
