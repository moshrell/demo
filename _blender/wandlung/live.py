"""Abendbilder «Einziehen» ins Web bringen.
python3 live.py <renders_dir> <scene_dir> [p l]
Erwartet: {p}_live_{floor}_{walls}.png  (floor: parkett|vinyl|fliesen, walls: kalk|salbei|taube; Größe wie base)
Schreibt: <scene_dir>/{p}/live-{floor}-{walls}.webp und scene.json["live"] = {"floor-walls": datei}
Fehlt eine Kombination, bleibt sie weg (Knopf «Einziehen» erscheint dann nur für vorhandene).
"""
import sys, json, os
from PIL import Image

R, S = sys.argv[1], sys.argv[2]
for p in (sys.argv[3:] or ['p', 'l']):
    d = f'{S}/{p}'; man = json.load(open(f'{d}/scene.json')); live = {}
    for fl in ('parkett', 'vinyl', 'fliesen'):
        for w in ('kalk', 'salbei', 'taube'):
            src = f'{R}/{p}_live_{fl}_{w}.png'
            if not os.path.exists(src): continue
            im = Image.open(src).convert('RGB')
            if im.size != (man['w'], man['h']): im = im.resize((man['w'], man['h']), Image.LANCZOS)
            name = f'live-{fl}-{w}.webp'; im.save(f'{d}/{name}', quality=80, method=6); live[f'{fl}-{w}'] = name
    if live:
        man['live'] = live
        if 'parkett-kalk' in live: man['intro'] = 'parkett-kalk'   # Einstieg: fertiges Zimmer (B3)
    else: man.pop('live', None); man.pop('intro', None)
    json.dump(man, open(f'{d}/scene.json', 'w'), indent=1)
    print(p, len(live), 'Abendbilder')
