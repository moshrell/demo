"""Reihenfolge-Karte für die Wände neu: Farbrolle in senkrechten Bahnen.
Jede Bahn läuft von der Decke bis zum Boden (oben/unten je Spalte aus der Maske), die Bahnen folgen von links nach rechts,
etwa drei Bahnen gleichzeitig in Arbeit. 16 Bit: R = grob, G = fein (8 Bit gäbe sichtbare Stufen innerhalb einer Bahn).
python3 walls_order.py <scene_dir> [p l]   (liest/überschreibt <scene_dir>/<p>/walls.png → walls16.png, scene.json)
Maske = alte walls.png (0 = nicht Wand).
"""
import sys, json, os
import numpy as np
from PIL import Image

S = sys.argv[1]
for f in (sys.argv[2:] or ['p', 'l']):
    d = f'{S}/{f}'; man = json.load(open(f'{d}/scene.json'))
    L = man['layers']['walls']; src = f"{d}/{L.get('mask', L['order'])}"
    m = np.array(Image.open(src).convert('RGB'))[..., 0] > 0
    h, w = m.shape
    lane = max(10, round(man['w'] / 22))           # Bahnbreite in Pixeln (ca. Rollenbreite im Bild)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    # Bahnkante leicht unregelmäßig (Handarbeit), ±0,12 Bahnbreite
    xw = xx + lane * 0.12 * np.sin(yy / (h / 9.0) + (xx // lane) * 1.7)
    i = np.clip(np.floor(xw / lane), 0, None)
    # Spaltenweise Ober- und Unterkante der Wand
    top = np.full(w, h, float); bot = np.zeros(w)
    cols = m.any(0); top[cols] = m.argmax(0)[cols]; bot[cols] = h - 1 - m[::-1].argmax(0)[cols]
    hgt = np.maximum(1, bot - top)
    yn = np.clip((yy - top[None, :]) / hgt[None, :], 0, 1)
    N = i.max() + 1; K = 2.6
    o = (i + yn * K) / (N + K)
    o = np.clip(o, 0, 1)
    v = np.zeros((h, w), np.uint32); v[m] = (600 + (65535 - 600) * o[m]).astype(np.uint32)
    rgb = np.zeros((h, w, 3), np.uint8); rgb[..., 0] = v >> 8; rgb[..., 1] = v & 255
    Image.fromarray(rgb).save(f'{d}/walls16.png', optimize=True)
    if 'mask' not in L: L['mask'] = L['order']
    L['order'] = 'walls16.png'; L['o16'] = True
    json.dump(man, open(f'{d}/scene.json', 'w'), indent=1)
    print(f, 'lanes', int(N), 'KB', os.path.getsize(f'{d}/walls16.png') // 1024)
