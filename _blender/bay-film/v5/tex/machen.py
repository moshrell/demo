# tex/machen.py: Etiketten-Atlas (4x3) und Tablet-Oberflaeche. Erfundene Hausmarke, keine fremden Logos.
from PIL import Image, ImageDraw, ImageFont
import os
H = os.path.dirname(os.path.abspath(__file__)); I = '/usr/share/fonts/opentype/inter/'
def F(n, s): return ImageFont.truetype(I + n, s)
W, HH = 680, 380
E = [('01', 'VORWÄSCHE', (12, 96, 128), 0), ('02', 'SHAMPOO', (12, 96, 128), 1), ('03', 'FELGEN', (176, 20, 84), 0), ('04', 'FLUGROST', (176, 20, 84), 1), ('05', 'POLITUR GROB', (205, 88, 8), 2), ('06', 'POLITUR FEIN', (222, 160, 20), 2),
     ('07', 'GLAS', (40, 140, 160), 1), ('08', 'LEDER', (120, 78, 44), 0), ('09', 'INNEN', (28, 122, 72), 0), ('10', 'WACHS', (160, 150, 130), 2), ('11', 'DETAILER', (90, 60, 150), 1), ('12', 'KERAMIK', (170, 176, 186), 2)]
A = Image.new('RGB', (W * 4, HH * 3))
for i, (nr, wort, c, art) in enumerate(E):
    bg, fg = ((236, 235, 230), (18, 19, 22)) if art == 0 else ((c, (250, 250, 248)) if art == 1 else ((20, 21, 24), (238, 238, 234)))
    if art == 1 and sum(c) > 480: fg = (18, 19, 22)
    im = Image.new('RGB', (W, HH), bg); d = ImageDraw.Draw(im); ak = c if art != 1 else fg
    d.rectangle((0, 0, W, 16), fill=ak); d.rectangle((0, HH - 40, W, HH), fill=ak if art != 1 else tuple(int(v * .6) for v in c))
    f = F('InterDisplay-Black.otf', 150); w = d.textlength(nr, font=f); d.text((W / 2 - w / 2, 30), nr, font=f, fill=ak if art else fg)
    s = 58
    while d.textlength(wort, font=F('InterDisplay-Bold.otf', s)) > 300: s -= 2
    f = F('InterDisplay-Bold.otf', s); w = d.textlength(wort, font=f); d.text((W / 2 - w / 2, 208 + (58 - s) / 2), wort, font=f, fill=fg)
    f = F('Inter-Medium.otf', 24); t = 'WERKSTATT · 500 ML'; w = d.textlength(t, font=f); d.text((W / 2 - w / 2, 284), t, font=f, fill=fg)
    for k in range(9):   # Kleingedrucktes an den Seiten als Zeilen
        for x0, l in ((34, 100 - (k * 37) % 34), (W - 134, 100 - (k * 53) % 40)): d.rectangle((x0, 60 + k * 17, x0 + l, 65 + k * 17), fill=tuple((a + 2 * b) // 3 for a, b in zip(fg, bg)))
    d.rectangle((34, 236, 98, 300), outline=fg, width=4); d.line((44, 290, 66, 248, 88, 290, 44, 290), fill=fg, width=5)
    for k in range(22): d.rectangle((W - 134 + k * 5, 240, W - 134 + k * 5 + (1 + (k * 7) % 3), 300), fill=fg)
    A.paste(im, ((i % 4) * W, (i // 4) * HH))
A.save(H + '/etiketten.jpg', quality=88)
T = Image.new('RGB', (900, 620), (9, 13, 17)); d = ImageDraw.Draw(T); d.rectangle((0, 0, 900, 70), fill=(14, 22, 28)); d.ellipse((28, 22, 54, 48), fill=(0, 190, 220)); d.rounded_rectangle((74, 28, 250, 42), 7, fill=(120, 140, 150))
for k in range(5):
    y = 98 + k * 100; d.rounded_rectangle((28, y, 560, y + 82), 14, fill=(18, 27, 34) if k != 1 else (0, 92, 110)); d.rounded_rectangle((48, y + 20, 108, y + 62), 8, fill=((0, 160, 190), (230, 240, 244), (190, 30, 100), (210, 110, 20), (60, 80, 90))[k]); d.rounded_rectangle((132, y + 22, 132 + (260, 330, 210, 290, 240)[k], y + 36), 7, fill=(170, 186, 194)); d.rounded_rectangle((132, y + 50, 132 + (180, 220, 250, 160, 200)[k], y + 60), 5, fill=(80, 98, 108))
d.rounded_rectangle((590, 98, 872, 370), 16, fill=(18, 27, 34)); d.arc((640, 140, 822, 322), -90, 160, fill=(0, 200, 230), width=22); d.arc((640, 140, 822, 322), 160, 270, fill=(38, 54, 64), width=22)
d.rounded_rectangle((590, 398, 872, 480), 16, fill=(190, 24, 96)); d.rounded_rectangle((650, 432, 812, 446), 7, fill=(255, 235, 242)); d.rounded_rectangle((590, 500, 872, 580), 16, fill=(18, 27, 34))
T.save(H + '/tablet.jpg', quality=88)
