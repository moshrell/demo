"""PNG -> WebP под бюджет веса.  python3 towebp.py <папка png> <папка webp> [mb=6] [w=ширина] [q=78]
Качество само снижается, пока набор не влезет в mb (не ниже 55: дальше резать размер или число кадров)."""
import glob, os, sys
from multiprocessing import Pool
from PIL import Image

src, dst = sys.argv[1:3]
o = dict(a.split('=', 1) for a in sys.argv[3:])
mb, w, q = float(o.get('mb', 6)), int(o.get('w', 0)), int(o.get('q', 78))
fs = sorted(f for f in glob.glob(f'{src}/*.png') if '.part.' not in f)


def save(a):
    f, q = a
    im = Image.open(f)
    if w and w < im.width:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    p = os.path.join(dst, os.path.basename(f)[:-4] + '.webp')
    im.save(p, 'WEBP', quality=q, method=5, alpha_quality=80)
    return os.path.getsize(p)


if __name__ == '__main__':
    if not fs:
        raise SystemExit(f'нет png в {src}')
    os.makedirs(dst, exist_ok=True)
    with Pool() as pool:
        probe = fs[::max(1, len(fs) // 10)]
        while q > 55 and sum(pool.map(save, [(f, q) for f in probe])) / len(probe) * len(fs) > mb * 1e6:
            q -= 4
        tot = sum(pool.map(save, [(f, q) for f in fs]))
    print(f'{len(fs)} кадров, q={q}, {tot / 1e6:.2f} МБ, в среднем {tot / len(fs) / 1000:.0f} КБ', '' if tot <= mb * 1e6 * 1.05 else f'-> НЕ ВЛЕЗЛО в {mb} МБ: уменьшить w или число кадров')
