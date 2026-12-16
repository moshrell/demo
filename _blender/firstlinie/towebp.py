"""PNG (transparent, Schattenfänger) → WebP für firstlinie/public/schnitt.
Schatten: schwarz-transparent wird warm und halb so stark, damit er auf dem Papierton der Seite weich wirkt.
Aufruf: python3 towebp.py out ../../firstlinie/public/schnitt m|d"""
import sys, glob, os
import numpy as np
from PIL import Image
src, dst, pre = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dst, exist_ok=True)
n = 0
for f in sorted(glob.glob(f'{src}/{pre}_*.png')):
    o = os.path.join(dst, os.path.basename(f)[:-4] + '.webp')
    if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f) and not os.environ.get('NEU'): continue
    a = np.asarray(Image.open(f).convert('RGBA')).copy()
    al = a[..., 3].astype(np.float32)
    sh = (al < 250) & (a[..., :3].max(-1) < 40)  # reiner Schatten
    a[sh, 0], a[sh, 1], a[sh, 2] = 92, 70, 52
    # Schatten zu allen Rändern weich ausblenden (12 % der Breite/Höhe), sonst harte Kante am Bildrand
    h, w = al.shape
    fx = np.minimum(np.arange(w) / (0.12 * w), (w - 1 - np.arange(w)) / (0.12 * w)).clip(0, 1)
    fy = np.minimum(np.arange(h) / (0.12 * h), (h - 1 - np.arange(h)) / (0.12 * h)).clip(0, 1)
    fade = np.minimum(fx[None, :], fy[:, None])
    a[sh, 3] = (al[sh] * 0.42 * fade[sh]).astype(np.uint8)
    Image.fromarray(a).save(o, 'WEBP', quality=78, method=4, alpha_quality=70)
    n += 1
print(pre, 'neu', n)
