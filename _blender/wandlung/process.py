"""Renders → Web-Ebenen für den Sanierungs-Planer.
python3 process.py <renders_dir> <ids_dir> <out_dir> [p|l ...]
Erwartet: {p}_base.png, {p}_walls_{c}.png, {p}_ceil.png, {p}_{window,rad,elec}_{old,kalk,salbei,taube}.png,
          {p}_floor_{parkett,vinyl,fliesen}.png, {p}_order_{floor}.png, ids: {p}_ids_{base,window,rad,elec,ceil,parkett,vinyl,fliesen}.png
Schreibt: <out>/{p}/base.webp, Ebenen (zugeschnitten) + Reihenfolge-Karten (PNG, 0 = nicht Teil der Ebene), scene.json
"""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

R, I, O = sys.argv[1], sys.argv[2], sys.argv[3]
PREF = sys.argv[4:] or ['p', 'l']
WALLS = ['old', 'kalk', 'salbei', 'taube']
CATS = dict(walls=1, ceil=2, floor=3, window=4, rad=5, elec=6)
rng = np.random.default_rng(11)

def srgb(x):
    return np.where(x <= 0.0031308, 12.92*x, 1.055*np.power(x, 1/2.4) - 0.055)
ENC = {c: srgb(c*30/255)*255 for c in range(0, 8)}

def ids(p, name):
    a = np.array(Image.open(f'{I}/{p}_ids_{name}.png').convert('L')).astype(np.float32)
    keys = np.array(list(ENC.keys())); vals = np.array(list(ENC.values()))
    return keys[np.abs(a[..., None] - vals[None, None, :]).argmin(-1)]

def load(p, name):
    return Image.open(f'{R}/{p}_{name}.png').convert('RGB')

def equalize(order, mask):
    """Reihenfolge so umrechnen, dass die Fläche auf dem Bildschirm gleichmäßig wächst (Werte 0..1 in der Maske)."""
    v = order[mask]
    if v.size == 0: return order
    ranks = v.argsort(kind='stable').argsort().astype(np.float64) / max(1, v.size - 1)
    lin = (v - v.min()) / max(1e-9, v.max() - v.min())
    out = np.zeros_like(order, dtype=np.float64); out[mask] = 0.7*ranks + 0.3*lin
    return out

def bbox(mask, pad=3):
    ys, xs = np.where(mask)
    y0, y1 = max(0, ys.min()-pad), min(mask.shape[0], ys.max()+pad+1)
    x0, x1 = max(0, xs.min()-pad), min(mask.shape[1], xs.max()+pad+1)
    return int(x0), int(y0), int(x1-x0), int(y1-y0)

def save_order(path, order, mask, bb):
    x, y, w, h = bb
    o = np.zeros(mask.shape, np.uint8); o[mask] = (3 + 252*np.clip(order[mask], 0, 1)).astype(np.uint8)
    Image.fromarray(o[y:y+h, x:x+w]).save(path, optimize=True)

def save_img(path, img, bb, q):
    x, y, w, h = bb
    img.crop((x, y, x+w, y+h)).save(path, quality=q, method=6)

for p in PREF:
    od = f'{O}/{p}'; os.makedirs(od, exist_ok=True)
    q = 80
    base = load(p, 'base'); W, H = base.size
    base.save(f'{od}/base.webp', quality=q, method=6)
    idb = ids(p, 'base')
    man = dict(w=W, h=H, base='base.webp', layers={})
    if os.path.exists(f'{R}/{p}_props.png'):   # Altzustand mit Möbeln (verschwindet beim ersten Tippen)
        load(p, 'props').save(f'{od}/props.webp', quality=q, method=6); man['props'] = 'props.webp'
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    grow = lambda m, n=2: ndi.binary_dilation(m, iterations=n)

    # Wände: hier nur Maske (walls.png); die eigentliche Reihenfolge schreibt walls_order.py (walls16.png)
    m = idb == CATS['walls']; bb = bbox(m)
    sw = max(8, W // 18); strip = (xx // sw).astype(int); d = rng.uniform(0, 0.5, strip.max()+2)[strip]
    yn = (yy - bb[1]) / bb[3]
    o = equalize(d + 0.6*yn + 0.03*np.sin(xx/7.0), m)
    m = grow(m, 1); save_order(f'{od}/walls.png', o, m, bb)
    man['layers']['walls'] = dict(bbox=bb, order='walls.png',
                                  variants={c: f'walls-{c}.webp' for c in WALLS[1:]})
    for c in WALLS[1:]: save_img(f'{od}/walls-{c}.webp', load(p, f'walls_{c}'), bb, q)

    # Decke: vom Lampenpunkt nach außen; hängt von der Wandfarbe ab (Lichtreflex, Kabel/Birne vor der Wand)
    m = (idb == CATS['ceil']) | (ids(p, 'ceil') == CATS['ceil']); m = grow(m, 1); bb = bbox(m)
    cy, cx = np.median(np.where(idb == CATS['ceil'])[0]), W*0.62
    o = equalize(np.hypot(xx-cx, (yy-cy)*1.6), m)
    save_order(f'{od}/ceil.png', o, m, bb)
    man['layers']['ceil'] = dict(bbox=bb, order='ceil.png', dep='walls', variants={c: f'ceil-{c}.webp' for c in WALLS})
    for c in WALLS: save_img(f'{od}/ceil-{c}.webp', load(p, 'ceil' if c == 'old' else f'ceil_{c}'), bb, q)

    # Fenster, Heizkörper, Elektrik: hängen von der Wandfarbe ab (freigelegte Wand hinter dem alten Teil)
    for g in ('window', 'rad', 'elec'):
        m = (idb == CATS[g]) | (ids(p, g) == CATS[g]); m = grow(m, 3 if g == 'elec' else 2)
        m &= ~grow(idb == CATS['ceil'], 1) | (idb == CATS[g])   # Birne/Kabel vor dem Fenster gehören zur Decken-Ebene
        bb = bbox(m, 4)
        if g == 'window': o = equalize(-(yy) + 0.15*xx, m)
        elif g == 'rad': o = equalize(xx - 0.4*yy, m)
        else:
            lab, n = ndi.label(m); r = rng.permutation(n) + 1
            o = np.zeros_like(xx); o[m] = r[lab[m]-1] / n + 0.0005*yy[m]
            o = equalize(o, m)
        save_order(f'{od}/{g}.png', o, m, bb)
        man['layers'][g] = dict(bbox=bb, order=f'{g}.png', dep='walls',
                                variants={c: f'{g}-{c}.webp' for c in WALLS})
        for c in WALLS:
            im = load(p, f'{g}_{c}')
            if g == 'window':   # Spiegelung der alten Birne im neuen Glas entfernen (Decke kann schon neu sein)
                a = np.array(im).astype(np.float32); med = ndi.median_filter(a, size=(15, 15, 1))
                b0 = np.array(base).astype(np.float32); mb = ndi.median_filter(b0, size=(15, 15, 1))
                spot = ((a.mean(-1) - med.mean(-1)) > 28) & ((b0.mean(-1) - mb.mean(-1)) > 28)   # auch im alten Glas: also Spiegelung, kein Griff
                spot = ndi.binary_dilation(spot, iterations=2); a[spot] = med[spot]; im = Image.fromarray(a.astype(np.uint8))
            save_img(f'{od}/{g}-{c}.webp', im, bb, q)

    # Boden: echte Verlegereihenfolge aus dem order-Render
    fl = {}
    mu = idb == CATS['floor']
    for f in ('parkett', 'vinyl', 'fliesen'): mu |= ids(p, f) == CATS['floor']
    mu = grow(mu, 1); bb = bbox(mu)
    for f in ('parkett', 'vinyl', 'fliesen'):
        a = np.array(Image.open(f'{R}/{p}_order_{f}.png')).astype(np.float64)
        a = a / a.max()
        boards = a > 0.004
        o = equalize(a, boards)
        # Leisten und Fugen (kein Brett): Wert des nächsten Bretts übernehmen
        idx = ndi.distance_transform_edt(~boards, return_distances=False, return_indices=True)
        o = o[idx[0], idx[1]]
        if p == 'p':   # Hochformat: auf dem Telefon ist nur die Bildmitte zu sehen (quadratische Bühne) → Zeitachse auf den sichtbaren Teil des Bodens verteilen
            vis = boards & (yy < H * 0.52 + W * 0.5)
            if vis.any():
                ref = np.sort(o[vis]); o = np.where(mu, np.searchsorted(ref, o) / len(ref), 0); o = np.clip(o, 0.004, 1)
        save_order(f'{od}/floor-{f}.png', o, mu, bb)
        save_img(f'{od}/floor-{f}.webp', load(p, f'floor_{f}'), bb, q)
        fl[f] = dict(img=f'floor-{f}.webp', order=f'floor-{f}.png')
    man['layers']['floor'] = dict(bbox=bb, variants=fl)
    json.dump(man, open(f'{od}/scene.json', 'w'), indent=1)
    os.system(f'python3 {os.path.dirname(os.path.abspath(__file__))}/walls_order.py {O} {p}')   # Wände: Bahnen der Farbrolle, 16 Bit
    tot = sum(os.path.getsize(f'{od}/{f}') for f in os.listdir(od))
    print(p, W, H, 'KB', tot // 1024)
