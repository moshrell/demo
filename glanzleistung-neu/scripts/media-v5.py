# media-v5.py: Bilder und Filme aus _blender/bay-film/v5 fuer die Website.
#   python3 scripts/media-v5.py <ordner mit PNG+JSON von stills.py> [<ordner mit tel/ und pc/ Filmbildern>]
# Fehlende Bilder werden gemeldet und uebersprungen (alte Dateien bleiben).
import sys, os, json, glob, subprocess
from PIL import Image, ImageFilter
Q = sys.argv[1]; FILM = sys.argv[2] if len(sys.argv) > 2 else None; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); Z = R + '/public/media'; J = R + '/src/data/media.json'
FARBEN = ['nordlicht', 'chromrose', 'perlmutt', 'pistazie', 'kirsch', 'tiefsee', 'giftgruen', 'graphit']; W = ['muede', 'fertig'] + [f'{c}-{f}' for c in FARBEN for f in ('matt', 'satin', 'glanz')]
GR = {'tel': ((1440, 2560), (1080, 1920)), 'pc': ((2560, 1440), (1920, 1080))}
# Ziele der Kamera im Boxbild (Punkt), Ausschnitte (x, y, w, h); Fokus im Stationsbild als Anteil
FEST = {
 'tel': dict(ziel=dict(lack=[800, 1330], felge=[625, 1470], innen=[430, 1250], himmel=[500, 1225], zeiten=[598, 1086], anfahrt=[912, 1165], schluessel=[738, 1120], auftrag=[985, 1206]),
   zooms=dict(car=[60, 1180, 960, 400], wheel=[470, 1320, 320, 270]),
   fokus=dict(lack=[0, .1, 1, .5], felge=[.04, 0, .96, .57], innen=[0, .04, 1, .6], himmel=[0, 0, 1, .62], zeiten=[.05, .07, .9, .39], anfahrt=[.17, 0, .65, .39], schluessel=[.2, 0, .6, .56], auftrag=[.28, .07, .46, .5])),
 'pc': dict(ziel=dict(lack=[1190, 800], felge=[1070, 965], innen=[850, 745], himmel=[930, 725], zeiten=[1005, 570], anfahrt=[1317, 660], schluessel=[1147, 600], auftrag=[1398, 695]),
   zooms=dict(car=[480, 660, 1010, 420], wheel=[910, 820, 340, 290]),
   fokus=dict(lack=[0, .2, .68, .8], felge=[.12, .15, .56, .66], innen=[.03, .02, .8, .98], himmel=[0, 0, .75, 1], zeiten=[.05, .2, .5, .6], anfahrt=[.12, .04, .38, .92], schluessel=[.15, 0, .3, .82], auftrag=[.16, .2, .3, .78]))}
alt = json.load(open(J)) if os.path.exists(J) else {}; aus = {}; fehlt = []
def lade(n):
    p = f'{Q}/{n}.png'
    if not os.path.exists(p): fehlt.append(n); return None
    return Image.open(p).convert('RGB')
def sichere(im, p, g, q=82):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if im.size != g: im = im.resize(g, Image.LANCZOS)
    im.save(p, quality=q, method=4)
for fo, d in (('tel', 'm'), ('pc', 'd')):
    gb, gs = GR[fo]; f = FEST[fo]; e = dict(W=gb[0], H=gb[1], shot=list(gs), ziel=f['ziel'], zooms=f['zooms'], fokus=f['fokus'], ov=alt.get(d, {}).get('ov', {}), tafel=alt.get(d, {}).get('tafel'), quad=alt.get(d, {}).get('quad', {}))
    # Nahaufnahmen aus der Box-Kamera (NAH in stills.py): Ausschnitt im Boxbild, Faktor; dazu wohin die Kamera bei Lack und Felgen faehrt
    x, y, b, h, k = {'tel': (400, 1040, 800, 700, 2.4), 'pc': (700, 520, 960, 700, 2.)}[fo]; gn = (round(b * k), round(h * k))
    e['nah'] = dict(bild=[x, y, b, h], **{'tel': dict(lack=[600, 1225, 480, 330], felgen=[485, 1350, 260, 265]), 'pc': dict(lack=[960, 740, 560, 400], felgen=[905, 825, 290, 300])}[fo])
    rand = Image.new('L', (b, h), 0); rand.paste(255, (14, 14, b - 14, h - 14)); rand = rand.filter(ImageFilter.GaussianBlur(6))
    for w in W + ['I']:
        im, v = lade(f'box_{fo}_{w}'), lade(f'vorn_{fo}_{w}')
        if v: sichere(v, f'{Z}/{d}/vorn-{w}.webp', gn, 80)
        if im:   # die Front im Boxbild kommt aus dem scharfen Ausschnitt: so liegt beim Heranfahren beides genau uebereinander
            im = im.resize(gb, Image.LANCZOS); v and im.paste(v.resize((b, h), Image.LANCZOS), (x, y), rand); sichere(im, f'{Z}/{d}/box-{w}.webp', gb)
    for w in ('muede', 'I', 'II', 'III'): im = lade(f'lack_{fo}_{w}'); im and sichere(im, f'{Z}/{d}/lack-{w}.webp', gn, 80)
    ma = lade(f'maske_{fo}_vornrad')
    for w in ('matt', 'seidig', 'glanz'):
        im = lade(f'felge_{fo}_{w}')
        if im and ma:
            im = im.resize(gn, Image.LANCZOS); a = ma.convert('L').resize(gn, Image.LANCZOS).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.6)); a = a.point(lambda v: 0 if v < 10 else v); q = a.getbbox(); im.putalpha(a); im.crop(q).save(f'{Z}/{d}/ov-reifen-{w}.webp', quality=86, method=4); e['nah']['reifen'] = [q[0], q[1], q[2] - q[0], q[3] - q[1]]
    vm = lade(f'vorn_{fo}_muede')   # müdes Vorderrad: „vorher“ der Räder auf einem folierten Auto
    if vm and ma: vm = vm.resize(gn, Image.LANCZOS); vm.putalpha(a); vm.crop(q).save(f'{Z}/{d}/ov-reifen-muede.webp', quality=86, method=4)
    for t in ('rad', 'innen'):
        im, ma = lade(f'box_{fo}_{t}'), lade(f'maske_{fo}_{t}')
        if t == 'rad' and im and ma:   # Vorderrad aus dem scharfen Ausschnitt: dort steht es auf dem Boden, und Box und Nahaufnahme sind deckungsgleich
            im, ma = im.resize(gb, Image.LANCZOS), ma.convert('L').resize(gb, Image.LANCZOS); fe, mv = lade(f'felge_{fo}_seidig'), lade(f'maske_{fo}_vornrad')
            if fe and mv:
                vr = [470, 1300, 710, 1720] if fo == 'tel' else [900, 780, 1200, 1200]; o = (vr[0] - x, vr[1] - y, vr[2] - x, min(vr[3], y + h) - y)
                im.paste(fe.resize((b, h), Image.LANCZOS).crop(o), vr[:2]); ma.paste(mv.convert('L').resize((b, h), Image.LANCZOS).crop(o), vr[:2])
        if im and ma:
            im = im.resize(gb, Image.LANCZOS); a = ma.convert('L').resize(gb, Image.LANCZOS).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2)); a = a.point(lambda v: 0 if v < 10 else v); x0, y0, x1, y1 = a.getbbox(); r = (max(0, x0 - 2), max(0, y0 - 2), min(gb[0], x1 + 2), min(gb[1], y1 + 2)); im.putalpha(a); im.crop(r).save(f'{Z}/{d}/ov-{t}.webp', quality=86, method=4); e['ov'][t] = [r[0], r[1], r[2] - r[0], r[3] - r[1]]
    def ebene(bild, maske, ziel, g):   # Ausschnitt mit weicher Maske; gibt [x, y, w, h] zurueck
        im, ma = lade(bild), lade(maske)
        if not im or not ma: return None
        im = im.resize(g, Image.LANCZOS); a = ma.convert('L').resize(g, Image.LANCZOS).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.)); a = a.point(lambda v: 0 if v < 10 else v); x0, y0, x1, y1 = a.getbbox(); im.putalpha(a); im.crop((x0, y0, x1, y1)).save(f'{Z}/{d}/{ziel}.webp', quality=86, method=4); return [x0, y0, x1 - x0, y1 - y0]
    for w in ['lack'] + FARBEN:   # Karosserie im Innenraumbild: aufbereitet oder foliert
        r = ebene(f"innen_{fo}_{w}{'' if w == 'lack' else '-glanz'}", f'maske_{fo}_innenlack', f'ov-innen-{w}', gs)
        if r: e['ov']['innen-lack'] = r
    for w in ('muede', 'fertig'):   # nur der Himmelstoff: Sitze und Himmel lassen sich so getrennt zeigen
        r = ebene(f'himmel_{fo}_{w}', f'maske_{fo}_stoff', f'ov-himmel-{w}', gs)
        if r: e['ov']['himmel'] = r
    for s, l in (('innen', ('muede', 'I', 'II', 'fertig')), ('himmel', ('muede', 'fertig'))):
        for w in l: im = lade(f'{s}_{fo}_{w}'); im and sichere(im, f'{Z}/{d}/{s}-{w}.webp', gs)
    n = f'schluessel_{fo}'; im = lade(n)   # Tafel mit sechs Anhaengern: groesser als die anderen, die Seite faehrt darin von Stimme zu Stimme
    g = {'tel': (2412, 2772), 'pc': (3040, 2560)}[fo]; e['size'] = {'schluessel': list(g)}
    if im:
        sichere(im, f'{Z}/{d}/schluessel.webp', g, 80); k = json.load(open(f'{Q}/{n}.json'))
        e['marken'] = [[[round(x * g[0], 1), round(y * g[1], 1)] for x, y in k[f'marke_{a}_{b}']] for a, b in ((0, 3), (0, 2), (0, 1), (1, 1), (1, 2), (1, 3))]
    for s in ('zeiten', 'anfahrt', 'auftrag'):
        im = lade(f'{s}_{fo}'); im and sichere(im, f'{Z}/{d}/{s}.webp', gs); p = f'{Q}/{s}_{fo}.json'
        if os.path.exists(p):
            k = json.load(open(p)); 
            c = k['tafel'] if s == 'zeiten' else k['karte'] if s == 'anfahrt' else k['bon']
            e['quad'][s] = [[round(x * gs[0], 1), round(y * gs[1], 1)] for x, y in c]
    for p in sorted(glob.glob(f'{Q}/box_{fo}_*.json'))[:1]: e['tafel'] = [[round(x * gb[0], 1), round(y * gb[1], 1)] for x, y in json.load(open(p))['tafel']]
    aus[d] = e
    if FILM and os.path.isdir(f'{FILM}/{fo}'):
        # Tempo: bis Bild 116 echt (24 B/s), danach sanft auf 1,42-fach; ab Bild 206 steht die Kamera, der Rest entfaellt (Wunsch 29.12.2026: Schluss zu lang)
        with open('/tmp/film.txt', 'w') as l:
            for n in range(207): u = min(1, max(0, (n - 116) / 26)); l.write(f"file '{FILM}/{fo}/f_{n:04d}.png'\nduration {1 / 24 / (1 + .42 * u * u * (3 - 2 * u)):.6f}\n")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', '/tmp/film.txt', '-vf', 'format=rgb24,format=yuv420p', '-fps_mode', 'vfr', '-video_track_timescale', '24000', '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-g', '48', '-movflags', '+faststart', '-an', f'{Z}/intro-{d}.mp4'], check=True)
        Image.open(f'{FILM}/{fo}/f_0000.png').convert('RGB').save(f'{Z}/poster-{d}.webp', quality=80)
json.dump(aus, open(J, 'w'), indent=1); print('fehlt:', len(fehlt), fehlt[:12]); subprocess.run(['du', '-sh', Z])
