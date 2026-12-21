"""Gerenderte PNG (out/f_0001…0150.png + out/oz.png, 1440×1200, transparent) → alles, was die Website braucht:
- m_XXXX.webp (845×715, Telefon) und d_XXXX.webp (1300×1100, ab Tablet), gleicher Ausschnitt
- bp_<s>.webp Strichplan (erster Bildschirm), oz_<s>.webp Dach ohne Ziegel (Regentest), regen_<s>.png Ziegelmaske 1/4, src/data/regen.json Gefälle
Schatten: warm, halb so stark, läuft zu den Bildrändern weich aus.
Aufruf: python3 bilder.py"""
import glob, json, os
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
OUT, WEB = os.path.join(HIER, 'out'), os.path.join(HIER, '../../firstlinie/public/schnitt')
X, Y, B, H = 65, 25, 1300, 1100                       # Ausschnitt im Render
GROESSEN = {'d': (1300, 1100, 72), 'm': (845, 715, 74)}  # Breite, Höhe, WebP-Qualität
r = lambda n, p: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (p * n), 0, 1)
RAND = np.minimum(r(B, .22)[None, :], r(H, .14)[:, None]).astype(np.float32)
PAPIER = (243, 238, 230, 255)  # = --paper in global.css; Transparenz hätte die Dateien mehr als verdoppelt
OBEN = np.clip(np.arange(H) / 34, 0, 1).astype(np.float32)[:, None]  # fallende Teile kommen weich ins Bild statt abgeschnitten
RAND = RAND * RAND * (3 - 2 * RAND)


def lade(pfad):
    a = np.asarray(Image.open(pfad).convert('RGBA'))[Y:Y + H, X:X + B].copy()
    sh = (a[..., 3] < 250) & (a[..., :3].max(-1) < 40)
    a[sh, :3] = (92, 70, 52)
    a[sh, 3] = (a[..., 3][sh] * 0.42 * RAND[sh]).astype(np.uint8)
    a[:34, :, 3] = (a[:34, :, 3] * OBEN[:34]).astype(np.uint8)
    return a, sh


def speichere(a, name, q=None):
    for s, (w, h, qual) in GROESSEN.items():
        im = Image.fromarray(a)
        if w != B: im = im.resize((w, h), Image.LANCZOS)
        bg = Image.new('RGBA', im.size, PAPIER); bg.alpha_composite(im)
        bg.convert('RGB').save(f'{WEB}/{name(s)}.webp', 'WEBP', quality=q or qual, method=6)


def bild(f):
    a, _ = lade(f)
    nr = os.path.basename(f)[2:6]
    speichere(a, lambda s: f'{s}_{nr}')


if __name__ == '__main__':
    os.makedirs(WEB, exist_ok=True)
    for f in glob.glob(f'{WEB}/*'): os.remove(f)
    fs = sorted(glob.glob(f'{OUT}/f_*.png'))
    assert len(fs) == 150, f'{len(fs)} von 150 Bildern'
    with ProcessPoolExecutor() as ex: list(ex.map(bild, fs))
    fertig, sh = lade(fs[-1])
    ohne, _ = lade(f'{OUT}/oz.png')
    speichere(ohne, lambda s: f'oz_{s}')
    fest = ((fertig[..., 3] > 200) & ~sh).astype(np.uint8)
    diff = np.abs(fertig[..., :3].astype(int) - ohne[..., :3].astype(int)).sum(-1)
    ziegel = cv2.morphologyEx(((diff > 60) & (fest > 0)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
    info = {}
    for s, (w, h, _) in GROESSEN.items():
        g = cv2.resize(cv2.cvtColor(fertig[..., :3], cv2.COLOR_RGB2GRAY), (w, h), interpolation=cv2.INTER_AREA)
        fe = cv2.resize(fest * 255, (w, h), interpolation=cv2.INTER_AREA)
        fe = (fe > 127).astype(np.uint8) * 255
        kante = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 28, 80) & cv2.erode(fe, np.ones((3, 3), np.uint8))
        umriss = cv2.morphologyEx(fe, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        linie = cv2.max(kante, umriss)
        if s == 'd': linie = cv2.dilate(linie, np.ones((2, 2), np.uint8))
        linie = cv2.GaussianBlur(linie, (3, 3), 0)
        bp = np.zeros((h, w, 4), np.uint8); bp[..., :3] = (31, 26, 23); bp[..., 3] = (linie * 0.9).astype(np.uint8)
        Image.fromarray(bp).save(f'{WEB}/bp_{s}.webp', 'WEBP', quality=80, alpha_quality=85, method=4)
        k = cv2.resize(ziegel * 255, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        Image.fromarray((k > 127).astype(np.uint8) * 255).save(f'{WEB}/regen_{s}.png')
        # Gefälle: linke Kante der Ziegelfläche vom First zur Traufe
        ys, xs = np.nonzero(ziegel); lo, hi = np.percentile(ys, 12), np.percentile(ys, 78)
        p = [np.array([xs[np.abs(ys - y) < 3].min(), y], float) for y in (lo, hi)]
        v = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
        info[s] = {'dir': [round(float(v[0]), 3), round(float(v[1]), 3)]}
    json.dump(info, open(os.path.join(HIER, '../../firstlinie/src/data/regen.json'), 'w'))
    print(info, {s: sum(os.path.getsize(f) for f in glob.glob(f'{WEB}/{s}_*')) // 1024 for s in 'md'}, 'KB')
