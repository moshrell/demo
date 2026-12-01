# wandlung · Hollenbeck Ausbau & Sanierung (Demo, Bau)

Vorschau: https://moshrell.github.io/demo/wandlung/ · Portfolio-Pfad: `/vorschau/bau/wandlung/`
Brief: `_briefs/bau/02_sanierung_wandlung.txt` · TZ: `TZ.txt` · 3D-Quelle: `_blender/wandlung/`

## Was es ist
Sanierungs-Planer: eine Altbau-Stube (70er), in Blender aus Code gebaut. Besucher tippt Gewerke an (Boden, Wände, Fenster, Heizkörper, Decke & Licht, Elektrik),
jede Arbeit „passiert“ im Bild: Dielen werden Brett für Brett verlegt, Farbe in Bahnen von oben gerollt, Fenster von unten eingesetzt. Dazu laufender Richtpreis
(von–bis, brutto) und Dauer in Arbeitstagen, Übergabe der Auswahl in die Anfrage.

## Wie die Bilder entstehen
1. `_blender/wandlung/room.py`: Raum mit Schlüsseln `walls= floor= window= rad= ceil= elec= cam=`. Texturen/HDRI Poly Haven (CC0), `fetch_assets.sh`.
2. Beauty-Renders auf der GPU des Laptops (GTX 1650, ~65 s Hochformat 900×1600, ~90 s Querformat 1920×1080, 160 Samples), 46 Bilder: Basis, je Wandfarbe Wände/Decke/Fenster/Heizkörper/Elektrik, 3 Böden.
   Ablauf: `D:\Webdesign\_render\RENDER-WATCH.bat` läuft, Jobs (`*.job.cmd`) landen in `D:\Webdesign\_render\queue`, Ergebnis in `D:\Webdesign\_render\wandlung\out`.
3. In der Cloud: `mode=order` (Verlegereihenfolge der Bretter/Fliesen) und `mode=ids` (Kategorien je Pixel) bei 1 Sample.
4. `_blender/wandlung/process.py` schneidet Ebenen zu (nur Bereich der jeweiligen Arbeit), baut Reihenfolge-Karten (0 = nicht Teil der Ebene) und `scene.json`
   → `public/scene/p` (Hochformat) und `public/scene/l` (Querformat/Tablet/Desktop).
5. `src/components/Planer.astro`: WebGL1, Basisbild + Ebenen, Schwelle über die Reihenfolge-Karte. Decke/Fenster/Heizkörper/Elektrik hängen von der Wandfarbe ab
   (dahinter frei werdende Wand), deshalb je Wandfarbe ein Render und Überblendung im Takt der Wand-Animation.

## Bekannte Grenzen
- Kombinationen werden aus Ebenen zusammengesetzt: Reflexe im neuen Boden zeigen die alte Tapete, Lichtbounce der neuen Wandfarbe auf Decke/Boden fehlt. Beim Durchklicken nicht auffällig.
- Fenster neu: Raum wird per CSS-Filter minimal heller (kein eigenes Licht-Render).
- Spiegelung der alten Glühbirne im neuen Fenster wird in process.py herausretuschiert (Kabel-Spiegelung bleibt schwach sichtbar).
- Desktop: Querformat-Render wird auf das Bühnenformat (~1,2:1) beschnitten, die Tür rechts ist dann außerhalb.
- Kein echtes Telefon getestet, nur Headless-Chrome (SwiftShader). Ohne WebGL: Basisbild + Preisrechner funktionieren, Bild ändert sich nicht.
- Preise: Richtwerte, recherchiert 01.12.2026 (baufivergleich.de, clean-invoice.com, sparkasse.de, reduco.ai), siehe TZ.txt. Beim echten Kunden durch seine Preise ersetzen.
- Impressum: Handelsregister, USt-ID, Handwerksrolle als TODO (Demo).
- Anfrage: Demo, nichts wird gesendet. Echter Kunde: `server/form.php` (siehe `_template`).
