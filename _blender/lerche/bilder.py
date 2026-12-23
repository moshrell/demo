"""Einzelbilder aus stills.py → lerche/public/bilder/*.webp.  python3 bilder.py <ordner mit png> <frühstücksbild.png aus dem Film>"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter
Q, F = sys.argv[1], sys.argv[2]; O = os.path.dirname(os.path.abspath(__file__)) + '/../../lerche/public/bilder'; os.makedirs(O, exist_ok=True)
def auf(n): return Image.open(f'{Q}/{n}.png').convert('RGB')
def schnitt(im, w, h, oben=.5):
    k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - w) // 2, round((im.height - h) * oben); return im.crop((x, y, x + w, y + h))
def weg(im, n, q=76): im.save(f'{O}/{n}.webp', quality=q, method=6)
for i, n in enumerate(('abheben', 'schweben', 'abstieg', 'fallschirm', 'landung'), 1): weg(schnitt(auf(n), 1200, 900, .4), f'fahrt-{i}')
for i in range(1, 7): weg(schnitt(auf(f'platz{i}'), 1080, 720), f'platz-{i}')
for i in range(1, 6): weg(schnitt(auf(f'morgen{i}'), 288, 192), f'morgen-{i}', 80)
l = auf('landung'); weg(l.resize((1440, 1200), Image.LANCZOS), 'landung', 74)
if l.width > 1440: weg(l, 'landung-gross', 72)                        # stills.py wahl=landung q=2: für breite Bildschirme
k = auf('kabine').resize((1080, 1080), Image.LANCZOS); m = Image.new('L', (2160, 2160)); r = 2160 * .487; ImageDraw.Draw(m).ellipse((1080 - r, 1080 - r, 1080 + r, 1080 + r), fill=255); k.putalpha(m.resize((1080, 1080), Image.LANCZOS)); weg(k, 'kabine', 80)
weg(schnitt(Image.open(F).convert('RGB'), 1080, 810, .72), 'fruehstueck')
print(sum(os.path.getsize(f'{O}/{f}') for f in os.listdir(O)) // 1000, 'kB', len(os.listdir(O)), 'Bilder')
