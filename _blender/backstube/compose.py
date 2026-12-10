"""Tagesfilm aus den Renderpässen mischen: Licht, Brot, Lichtspuren, Dampf, Personen-Geister.
python3 compose.py SRC OUTDIR [N] [--stills 270,570,...]
SRC = Ordner einer Kamera aus run.sh (z. B. /tmp/bs/v). Ergebnis: OUTDIR/000.webp ... (N Bilder, 4:30 -> 18:30)"""
import bpy, sys, os, json, math
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day

SRC, OUT = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 141
os.makedirs(OUT, exist_ok=True)


def load(name, alpha=False):
    p = f'{SRC}/{name}.exr'
    if not os.path.exists(p): return None
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[::-1]
    return a.copy() if alpha else a[:, :, :3].copy()


PASS = ['sky', 'lamps', 'oven', 'street'] + [f's{i}' for i in range(len(day.SUNS))]
P = {n: load(n) for n in PASS}
h, w = P['sky'].shape[:2]
E = {n: load('e_' + n, True) for n in PASS}
HAS_E = all(v is not None for v in E.values()) and os.path.exists(f'{SRC}/m2.exr')


def blur(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


if HAS_E:
    al = E['sky'][:, :, 3]
    ys, xs = np.nonzero(al > 0)
    R = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
    E = {n: v[R[0]:R[1], R[2]:R[3], :3] for n, v in E.items()}
    m1, m2 = load('m1'), load('m2')
    cov = np.stack([m1[..., 0], m1[..., 1], m1[..., 2], m2[..., 0], m2[..., 1], m2[..., 2]], -1)[R[0]:R[1], R[2]:R[3]]
    gnames = ['shelf_hi', 'shelf_lo', 'rack', 'case0', 'case1', 'case2']
    rad = max(1.5, w / 360)
    cb = np.stack([blur(np.clip(cov[..., k], 0, 1), rad) for k in range(6)], -1)
    S = cb.sum(-1, keepdims=True)
    C = np.clip(S * 2.5, 0, 1)
    MN = cb / np.maximum(S, 1e-4) * C

T = {n: load('t_' + n) for n in ('cars_w', 'cars_r', 'tram')}
AN = json.load(open(f'{SRC}/anchors.json'))
LAY = []
if os.path.exists(f'{SRC}/layers.json'):
    for m in json.load(open(f'{SRC}/layers.json')):
        a = load(m['file'][:-4], True)
        if a is None: continue
        ys, xs = np.nonzero(a[..., 3] > 0.002)
        if not len(ys): continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        m['box'] = (y0, y1, x0, x1); m['img'] = a[y0:y1, x0:x1]
        LAY.append(m)
LAY.sort(key=lambda m: m['foot'][1] if m.get('foot') else -1)  # hinten zuerst

# Dampf: Rauschfeld, das mit der Uhrzeit nach oben zieht
rng = np.random.default_rng(3)
NZ = sum(np.asarray(Image.fromarray((rng.random((s, s)) * 255).astype(np.uint8)).resize((w, h * 3), Image.BICUBIC), np.float32) / 255 * k
         for s, k in ((6, 0.5), (14, 0.3), (32, 0.2)))
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
ox, oy = AN['oven'][0] * w, AN['oven'][1] * h
ntop = AN['niche_tl'][1] * h
nw = (AN['niche_br'][0] - AN['niche_tl'][0]) * w
rise = np.clip((oy - yy) / max(oy - ntop + nw * 0.4, 1), 0, 1)
spread = nw * (0.14 + 0.32 * rise)
PLUME = np.exp(-((xx - ox - rise * nw * 0.08) / spread) ** 2) * np.where(yy < oy, 1, np.exp(-((yy - oy) / (nw * 0.05)) ** 2)) * (1 - rise) ** 0.6


def overlap(t, t0, t1):
    a, b = t - day.WINDOW / 2, t + day.WINDOW / 2
    return max(0.0, min(b, t1) - max(a, t0)) / day.WINDOW


def tonemap(x):
    x = x * 0.85
    y = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(y, 1 / 2.4) - 0.055)


VIG = 1 - 0.26 * (((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2)


def mix(src, Lt, t):
    img = src['sky'] * Lt['sky'] + src['lamps'] * Lt['lamps'] + src['oven'] * Lt['oven'] + src['street'] * Lt['street']
    k = Lt['sun_w']
    if k > 0:
        _, x = day.sun_dir(t)
        i = min(int(x), len(day.SUNS) - 2); f = x - i
        img = img + (src[f's{i}'] * (1 - f) + src[f's{i + 1}'] * f) * Lt['sun_c'] * k
    return img


def frame(t, idx=0):
    Lt = day.lights(t)
    img = mix(P, Lt, t)
    if HAS_E:
        e = mix(E, Lt, t)
        full = img[R[0]:R[1], R[2]:R[3]]
        fill = np.array([day.curve(t, day.FILL[g]) for g in gnames], np.float32)
        G = (MN * fill).sum(-1, keepdims=True) + (1 - C) * fill.mean()
        img[R[0]:R[1], R[2]:R[3]] = e + G * (full - e)
    tr = day.curve(t, day.TRAILS)
    if tr > 0:
        r = np.random.default_rng(idx * 7 + 1)
        for n, v in T.items():
            if v is not None: img = img + v * tr * (0.25 + 0.75 * r.random()) * (0.6 if n == 'tram' else 1.0)
    st = day.curve(t, day.STEAM)
    if st > 0:
        off = int((t - day.T0) * 2.2 * h / 900) % (2 * h)
        nz = NZ[off:off + h]
        d = np.clip(PLUME * (nz - 0.32) * 2.2, 0, 1) * st
        glow = np.array((1.0, 0.62, 0.36), np.float32) * (0.10 + 0.25 * Lt['oven']) + np.array((0.9, 0.9, 0.88), np.float32) * 0.12 * float(np.mean(Lt['sky']))
        img = img * (1 - 0.35 * d[..., None]) + glow * d[..., None] * 0.9
    for m in LAY:
        wgt = day.GHOST * overlap(t, m['t0'], m['t1'])
        if wgt <= 0.004: continue
        y0, y1, x0, x1 = m['box']
        if m.get('foot'):  # weicher Kontaktschatten unter den Füßen
            fx, fy, sx, sy = m['foot']
            fx, fy, sx, sy = fx * w, fy * h, max(sx * w, 2), max(sy * h, 1.5)
            bx0, bx1 = int(max(0, fx - 3 * sx)), int(min(w, fx + 3 * sx))
            by0, by1 = int(max(0, fy - 3 * sy)), int(min(h, fy + 3 * sy))
            if bx1 > bx0 and by1 > by0:
                gy, gx = np.mgrid[by0:by1, bx0:bx1]
                blob = np.exp(-(((gx - fx) / sx) ** 2 + ((gy - fy) / sy) ** 2) * 1.2)
                img[by0:by1, bx0:bx1] *= (1 - 0.5 * wgt * blob)[..., None]
        a = m['img']
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - wgt * a[..., 3:]) + wgt * a[..., :3]
    img = img * Lt['expo']
    small = Image.fromarray((np.clip(img - 1.1, 0, 4) / 4 * 255).astype(np.uint8)).resize((w // 4, h // 4))
    bl = small.filter(ImageFilter.GaussianBlur(max(3, w / 180))).resize((w, h), Image.BICUBIC)
    img = img + np.asarray(bl, np.float32) / 255 * 1.1
    out = tonemap(img) * VIG[..., None]
    out += np.random.default_rng(int(t)).normal(0, 0.006, (h, w))[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


if '--stills' in sys.argv:
    for t in map(float, sys.argv[sys.argv.index('--stills') + 1].split(',')):
        frame(t, int(t)).save(f'{OUT}/t{int(t)}.jpg', quality=92)
else:
    for i, t in enumerate(np.linspace(day.T0, day.T1, N)):
        frame(t, i).save(f'{OUT}/{i:03d}.webp', quality=74, method=4)
