"""PNG -> WebP под бюджет веса.  python3 towebp.py <папка png> <папка webp> [mb=6] [w=ширина] [q=78] [stops=0,85,167]
stops: кадры, на которых посетитель стоит. Они (и соседние) остаются в полном размере с q=82, остальные в движении: w и q меньше,
глаз этого не видит. Качество само снижается, пока набор не влезет в mb (не ниже 48: дальше резать размер или число кадров)."""
import glob, os, sys
from multiprocessing import Pool
from PIL import Image

src, dst = sys.argv[1:3]
o = dict(a.split('=', 1) for a in sys.argv[3:])
mb, w, q = float(o.get('mb', 6)), int(o.get('w', 0)), int(o.get('q', 78))
fest = {int(s) + d for s in o.get('stops', '').split(',') if s for d in (-1, 0, 1)}
fs = sorted(f for f in glob.glob(f'{src}/*.png') if '.part.' not in f)


def save(a):
    f, q = a
    im = Image.open(f)
    n = os.path.basename(f)[:-4]
    if n.isdigit() and int(n) in fest:
        q = 82
    elif w and w < im.width:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    p = os.path.join(dst, n + '.webp')
    im.save(p, 'WEBP', quality=q, method=5, alpha_quality=80)
    return os.path.getsize(p)


if __name__ == '__main__':
    if not fs:
        raise SystemExit(f'нет png в {src}')
    os.makedirs(dst, exist_ok=True)
    with Pool() as pool:
        while True:
            tot = sum(pool.map(save, [(f, q) for f in fs]))
            if tot <= mb * 1e6 or q <= 48:
                break
            q = max(48, q - 6)
    print(f'{len(fs)} кадров, q={q}, {tot / 1e6:.2f} МБ, в среднем {tot / len(fs) / 1000:.0f} КБ', '' if tot <= mb * 1e6 else f'-> НЕ ВЛЕЗЛО в {mb} МБ: уменьшить w или число кадров')
