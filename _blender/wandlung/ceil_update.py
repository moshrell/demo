"""Nur die Decken-Ebene aus neuen Renders erneuern (Einbauspots), ohne process.py komplett laufen zu lassen.
python3 ceil_update.py <renders_dir> <scene_dir> [p l]
Erwartet: {p}_ceil.png, {p}_ceil_{kalk,salbei,taube}.png; schneidet auf die bbox der Decken-Ebene aus scene.json zu.
"""
import sys, json
from PIL import Image

R, S = sys.argv[1], sys.argv[2]
for p in (sys.argv[3:] or ['p', 'l']):
    d = f'{S}/{p}'; man = json.load(open(f'{d}/scene.json'))
    x, y, w, h = man['layers']['ceil']['bbox']
    for c in ('old', 'kalk', 'salbei', 'taube'):
        im = Image.open(f"{R}/{p}_ceil{'' if c == 'old' else '_' + c}.png").convert('RGB')
        im.crop((x, y, x + w, y + h)).save(f'{d}/ceil-{c}.webp', quality=80, method=6)
    print(p, 'Decke erneuert')
