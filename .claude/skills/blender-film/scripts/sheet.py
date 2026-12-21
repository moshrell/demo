"""Смотреть и мерить кадры.  python3 sheet.py <папка> [лист.jpg] [n=12] [ref=эталон.png]
Лист из n кадров по порядку + числа: яркость, доля чёрного, ровность шага между соседними кадрами."""
import glob, os, sys
import numpy as np
from PIL import Image

src = sys.argv[1]
opt = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a)
dst = next((a for a in sys.argv[2:] if '=' not in a), '/tmp/sheet.jpg')
fs = sorted(f for e in ('png', 'webp', 'jpg') for f in glob.glob(f'{src}/*.{e}') if '.part.' not in f)
if not fs:
    raise SystemExit(f'нет кадров в {src}')


def small(f, w=160):
    im = Image.open(f).convert('RGBA')
    bg = Image.new('RGBA', im.size, (200, 200, 200, 255))
    im = Image.alpha_composite(bg, im).convert('RGB')
    return np.asarray(im.resize((w, round(im.height * w / im.width)), Image.BILINEAR), dtype=np.float32)


def light(a):
    return a.mean(), (a.max(-1) < 8).mean() * 100


s = [small(f) for f in fs]
m, k = light(s[len(s) // 2])
print(f'{len(fs)} кадров {Image.open(fs[0]).size}, {sum(map(os.path.getsize, fs)) / 1e6:.1f} МБ; средний кадр: яркость {m:.0f}/255, почти чёрного {k:.0f} %')
if opt.get('ref'):
    r = light(small(opt['ref']))
    print(f'эталон: яркость {r[0]:.0f}, чёрного {r[1]:.0f} %', '-> СИЛЬНО ОТЛИЧАЕТСЯ, проверь текстуры и свет' if abs(r[0] - m) > 12 or abs(r[1] - k) > 8 else '-> совпадает')
if len(s) > 2:
    d = np.array([np.abs(b - a).mean() for a, b in zip(s, s[1:])])
    med = float(np.median(d)) or 1e-6
    bad = [f'{os.path.basename(fs[i + 1])} (x{d[i] / med:.1f})' for i in np.argsort(-d)[:5] if d[i] > 2.5 * med]
    print(f'шаг между соседними: медиана {med:.2f}, максимум {d.max():.2f} из 255', '| рывки: ' + ', '.join(bad) if bad else '| ровно')
    print(f'петля (последний -> первый): {np.abs(s[-1] - s[0]).mean():.2f}')
n = min(int(opt.get('n', 12)), len(fs))
pick = [round(i * (len(fs) - 1) / max(1, n - 1)) for i in range(n)]
ims = [Image.fromarray(small(fs[i], 360).astype(np.uint8)) for i in pick]
c = min(n, 4 if ims[0].width > ims[0].height else 6)
w, h = ims[0].size
S = Image.new('RGB', (c * (w + 6), -(-n // c) * (h + 6)), (128, 0, 128))
for i, im in enumerate(ims):
    S.paste(im, (i % c * (w + 6), i // c * (h + 6)))
S.save(dst, quality=86)
print('лист:', dst, '| кадры', pick)
