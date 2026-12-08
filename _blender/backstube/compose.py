"""Mix the light passes into the day 4:30 -> 18:30.
usage: python3 compose.py PASSDIR OUTDIR [nframes] [--stills 270,420,...]"""
import bpy, sys, os
import numpy as np
from PIL import Image, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 141
os.makedirs(OUT, exist_ok=True)

def load(n):
    p = f'{SRC}/{n}.exr'
    if not os.path.exists(p): return None
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()

P = {n: load(n) for n in ['sky', 'lamps', 'oven', 'street']}
S = [load(f's{i}') for i in range(10)]
S = [s for s in S if s is not None]

def curve(t, keys):
    xs = [k[0] for k in keys]; v = np.array([k[1] for k in keys], np.float32)
    if v.ndim == 1: return float(np.interp(t, xs, v))
    return np.array([np.interp(t, xs, v[:, i]) for i in range(v.shape[1])], np.float32)

H = lambda h, m=0: h * 60 + m
SKY = [(H(4, 30), (0.04, 0.085, 0.24)), (H(5, 30), (0.07, 0.13, 0.30)), (H(6, 30), (0.62, 0.40, 0.46)),
       (H(8), (1.05, 1.0, 0.95)), (H(11), (1.35, 1.35, 1.38)), (H(15), (1.25, 1.2, 1.12)),
       (H(17), (0.95, 0.60, 0.50)), (H(18, 30), (0.09, 0.15, 0.40))]
LAMPS = [(H(4, 30), 0.0), (H(5, 38), 0.04), (H(5, 55), 1.0), (H(8), 0.85), (H(11), 0.55), (H(15), 0.62), (H(17), 0.9), (H(18, 30), 1.0)]
OVEN = [(H(4, 30), 1.7), (H(7), 1.1), (H(9), 0.55), (H(15), 0.4), (H(18, 30), 0.3)]
STREET = [(H(4, 30), 1.0), (H(6), 0.8), (H(7), 0.0), (H(17, 15), 0.0), (H(18, 30), 1.0)]
SUNW = [(H(6, 10), 0.0), (H(7), 0.35), (H(8), 0.75), (H(11), 1.0), (H(15), 0.9), (H(17), 0.55), (H(17, 50), 0.0)]
SUNC = [(H(6, 30), (1.0, 0.45, 0.22)), (H(9), (1.0, 0.78, 0.52)), (H(12), (1.0, 0.92, 0.80)), (H(15), (1.0, 0.80, 0.55)), (H(17, 30), (1.0, 0.42, 0.20))]
EXPO = [(H(4, 30), 2.1), (H(5, 30), 1.4), (H(8), 0.95), (H(11), 0.82), (H(15), 0.9), (H(18, 30), 1.1)]
SUN_T = np.linspace(H(6, 30), H(17, 40), len(S)) if S else []

def tonemap(x):  # Narkowicz ACES fit + sRGB
    x = x * 0.85
    y = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(y, 1 / 2.4) - 0.055)

def frame(t):
    img = P['sky'] * curve(t, SKY)
    img += P['lamps'] * curve(t, LAMPS) * 0.82
    img += P['oven'] * curve(t, OVEN)
    img += P['street'] * curve(t, STREET)
    k = curve(t, SUNW)
    if S and k > 0:
        x = float(np.clip(np.interp(t, SUN_T, np.arange(len(S))), 0, len(S) - 1))
        i = min(int(x), len(S) - 2); f = x - i
        img += (S[i] * (1 - f) + S[i + 1] * f) * curve(t, SUNC) * k * 1.7
    img = img * curve(t, EXPO)
    # soft glow around bright things
    small = Image.fromarray((np.clip(img - 1.1, 0, 4) / 4 * 255).astype(np.uint8)).resize((344, 192))
    bl = small.filter(ImageFilter.GaussianBlur(7)).resize((img.shape[1], img.shape[0]), Image.BICUBIC)
    img = img + np.asarray(bl, np.float32) / 255 * 1.1
    out = tonemap(img)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    vig = 1 - 0.28 * (((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2)
    out = out * vig[..., None]
    out += np.random.default_rng(int(t)).normal(0, 0.006, out.shape[:2])[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

if '--stills' in sys.argv:
    for t in map(int, sys.argv[sys.argv.index('--stills') + 1].split(',')):
        frame(t).save(f'{OUT}/t{t}.jpg', quality=92)
else:
    for i, t in enumerate(np.linspace(H(4, 30), H(18, 30), N)):
        frame(t).save(f'{OUT}/{i:03d}.webp', quality=74, method=4)
