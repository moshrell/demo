"""Zusatzbilder für firstlinie (nach dem Rendern der Bildfolgen):
- bp_<s>.webp  Strichzeichnung des fertigen Daches (erster Bildschirm: «Plan», der sich mit Material füllt)
- oz_<s>.webp  fertiges Dach ohne Ziegel (Regentest: Ziegel werden kurz durchsichtig)
- regen_<s>.png  Maske der Ziegelfläche (1/4 Größe) + Gefällerichtung in regen.json
Aufruf: python3 extras.py out ../../firstlinie/public/schnitt"""
import sys, os, json
import numpy as np, cv2
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
info = {}
def schatten(a):
    al = a[..., 3].astype(np.float32); h, w = al.shape
    sh = (al < 250) & (a[..., :3].max(-1) < 40)
    fx = np.minimum(np.arange(w) / (0.12 * w), (w - 1 - np.arange(w)) / (0.12 * w)).clip(0, 1)
    fy = np.minimum(np.arange(h) / (0.12 * h), (h - 1 - np.arange(h)) / (0.12 * h)).clip(0, 1)
    fade = np.minimum(fx[None, :], fy[:, None])
    a[sh, 0], a[sh, 1], a[sh, 2] = 92, 70, 52
    a[sh, 3] = (al[sh] * 0.42 * fade[sh]).astype(np.uint8)
    return a, sh
for s in ('m', 'd'):
    full = np.asarray(Image.open(f'{src}/{s}_0150.png').convert('RGBA')).copy()
    oz = np.asarray(Image.open(f'{src}/oz_{s}.png').convert('RGBA')).copy()
    h, w = full.shape[:2]
    # 1) Strichzeichnung: Kanten der Farben + Umriss, ohne Schatten
    _, sh = schatten(full.copy())
    solid = (full[..., 3] > 200) & ~sh
    g = cv2.cvtColor(full[..., :3], cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(g, (3, 3), 0), 30, 90) & (solid.astype(np.uint8) * 255)
    rand = cv2.morphologyEx(solid.astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    linie = cv2.max(e, rand)
    if s == 'd': linie = cv2.dilate(linie, np.ones((2, 2), np.uint8))
    bp = np.zeros((h, w, 4), np.uint8); bp[..., 0], bp[..., 1], bp[..., 2] = 31, 26, 23
    bp[..., 3] = (linie > 0) * 215
    Image.fromarray(bp).save(f'{dst}/bp_{s}.webp', 'WEBP', quality=80, alpha_quality=80, method=4)
    # 2) ohne Ziegel, Schatten wie bei den Bildfolgen
    oz2, _ = schatten(oz)
    Image.fromarray(oz2).save(f'{dst}/oz_{s}.webp', 'WEBP', quality=78, alpha_quality=70, method=4)
    # 3) Ziegelfläche = Unterschied fertig ↔ ohne Ziegel, nur deckende Pixel
    diff = np.abs(full[..., :3].astype(int) - oz[..., :3].astype(int)).sum(-1)
    ziegel = ((diff > 60) & (full[..., 3] > 220)).astype(np.uint8)
    ziegel = cv2.morphologyEx(ziegel, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    klein = cv2.resize(ziegel * 255, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    Image.fromarray((klein > 127).astype(np.uint8) * 255).save(f'{dst}/regen_{s}.png', optimize=True)
    # Gefälle: Hauptachse der Ziegelpixel ist schwer, daher First (oberste 6 %) → Traufe (unterste 6 %) entlang der Höhe
    ys, xs = np.nonzero(ziegel)
    lo, hi = np.percentile(ys, 6), np.percentile(ys, 94)
    top = np.array([xs[ys <= lo].mean(), ys[ys <= lo].mean()]); bot = np.array([xs[ys >= hi].mean(), ys[ys >= hi].mean()])
    d = bot - top; d = d / np.linalg.norm(d)
    info[s] = {'w': w, 'h': h, 'dir': [round(float(d[0]), 3), round(float(d[1]), 3)], 'first': [round(float(top[0])), round(float(top[1]))], 'traufe': [round(float(bot[0])), round(float(bot[1]))]}
json.dump(info, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../firstlinie/src/data/regen.json'), 'w'))
print(info)
