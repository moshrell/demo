"""Echter Boden für den Film: Südwesten von Hannover. Einmal laufen lassen, Ergebnis liegt in boden/ im Repo (die Render-Maschinen laden nichts nach).
Quellen: LGLN, DOP20 / DOM1 / DGM1 / ALKIS vereinfacht, CC BY 4.0 (Nachweis im Impressum der Seite).
Szene: x rechts, z voraus in Metern vom Startfeld, Blick +z = Kompass KURS."""
import math, os, re, subprocess, sys, json
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, tifffile
E0, N0, KURS = 548505., 5797004., 66.
H_ = os.path.dirname(os.path.abspath(__file__)); Z = H_ + '/boden'; C = '/tmp/bo/c'; os.makedirs(C, exist_ok=True); os.makedirs(Z, exist_ok=True)
S, K = math.sin(math.radians(KURS)), math.cos(math.radians(KURS))
en = lambda x, z: (E0 + z * S + x * K, N0 + z * K - x * S)
xz = lambda e, n: ((e - E0) * K - (n - N0) * S, (e - E0) * S + (n - N0) * K)
#         Name x0      x1     z0     z1     m/Pixel
LAGEN = [('b0', -1500, 900, -300, 3700, .5), ('b1', -6000, 3500, -1000, 12000, 2.5), ('b2', -24000, 16000, -4000, 40000, 10)]
def lade(u, p):
    if not (os.path.exists(p) and os.path.getsize(p) > 200): subprocess.run(['curl', '-sSf', '--retry', '5', '--retry-all-errors', '-m', '240', '-o', p + '.t', u], check=True); os.replace(p + '.t', p)
    return p
def rahmen(x0, x1, z0, z1): P = [en(x, z) for x in (x0, x1) for z in (z0, z1)]; return min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
def gitter(x0, x1, z0, z1, px): X, Y = np.meshgrid(np.arange(x0 + px / 2, x1, px), np.arange(z1 - px / 2, z0, -px)); return en(X, Y)      # Zeile 0 = weit weg
WMS = 'https://opendata.lgln.niedersachsen.de/doorman/noauth/dop_wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ni_dop20&STYLES=&CRS=EPSG:25832&FORMAT=image/jpeg'
def luftbild(name, x0, x1, z0, z1, px):
    a, b, c, d = rahmen(x0, x1, z0, z1); q = 4000 * px; a, c = math.floor(a / q) * q, math.floor(c / q) * q; nx, ny = math.ceil((b - a) / q), math.ceil((d - c) / q); im = np.zeros((ny * 4000, nx * 4000, 3), 'u1')
    def t(ij):
        i, j = ij; e, n = a + i * q, c + j * q; p = lade(f'{WMS}&BBOX={e},{n},{e + q},{n + q}&WIDTH=4000&HEIGHT=4000', f'{C}/{name}_{int(e)}_{int(n)}.jpg'); im[(ny - 1 - j) * 4000:(ny - j) * 4000, i * 4000:(i + 1) * 4000] = cv2.imread(p)
    with ThreadPoolExecutor(3) as ex: list(ex.map(t, [(i, j) for i in range(nx) for j in range(ny)]))
    E, N = gitter(x0, x1, z0, z1, px); o = cv2.remap(im, ((E - a) / px - .5).astype('f4'), ((c + ny * q - N) / px - .5).astype('f4'), cv2.INTER_CUBIC); cv2.imwrite(f'{Z}/{name}.jpg', o, [1, 84]); print(name, o.shape, os.path.getsize(f'{Z}/{name}.jpg') // 1000, 'kB', flush=True)
def hoehe():
    x0, x1, z0, z1 = LAGEN[0][1:5]; a, b, c, d = rahmen(x0, x1, z0, z1); a, c = int(a // 1000), int(c // 1000); nx, ny = int(b // 1000) - a + 1, int(d // 1000) - c + 1; F = {}
    def t(q):
        art, i, j = q; p = f'{C}/{art}_{i}_{j}.tif'
        if not os.path.exists(p):
            f = json.loads(subprocess.run(['curl', '-sSf', '--retry', '4', f'https://{art[:3]}.stac.lgln.niedersachsen.de/search?ids={art}_32_{i}_{j}_1_ni_2016&limit=5'], check=True, capture_output=True).stdout)['features']
            u = f[0]['assets'][art + '-tif']['href'] if f else f'https://{art}.s3.eu-de.cloud-object-storage.appdomain.cloud/L1603/Vollkacheln/{art}_32_{i}_{j}_1_ni_2016.tif'; lade(u, p)
        F[q] = tifffile.imread(p).astype('f4')
    J = [(art, a + i, c + j) for art in ('dom1', 'dgm1') for i in range(nx) for j in range(ny)]
    with ThreadPoolExecutor(4) as ex: list(ex.map(t, J))
    m = {art: np.vstack([np.hstack([F[art, a + i, c + j][:1000, :1000] for i in range(nx)]) for j in range(ny - 1, -1, -1)]) for art in ('dom1', 'dgm1')}; E, N = gitter(x0, x1, z0, z1, 1.); u, v = (E - a * 1000 - .5).astype('f4'), ((c + ny) * 1000 - N - .5).astype('f4')
    h = cv2.remap(m['dom1'], u, v, cv2.INTER_LINEAR) - cv2.remap(m['dgm1'], u, v, cv2.INTER_LINEAR); print('Höhe', h.shape, np.nanpercentile(h, [1, 50, 90, 99, 99.9]).round(1), flush=True); cv2.imwrite(f'{Z}/h0.png', (np.clip(np.nan_to_num(h), 0, 50.8) * 5 + .5).astype('u1'))
WFS = 'https://opendata.lgln.niedersachsen.de/doorman/noauth/alkis_wfs_einfach?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature'
def alkis(typ, box):
    a, b, c, d = rahmen(*box); q = 1000; J = [(e, n) for e in range(int(a // q) * q, int(b) + 1, q) for n in range(int(c // q) * q, int(d) + 1, q)]; aus = {}
    def t(en_):
        e, n = en_; x, z = xz(e + q / 2, n + q / 2)
        if not (box[0] - 750 < x < box[1] + 750 and box[2] - 750 < z < box[3] + 750): return
        g = open(lade(f'{WFS}&TYPENAMES=ave:{typ}&COUNT=5000&BBOX={e},{n},{e + q},{n + q},urn:ogc:def:crs:EPSG::25832', f'{C}/{typ}_{e}_{n}.gml'), encoding='utf-8').read()
        for f in g.split('<wfs:member>')[1:]:
            i = re.search(r'gml:id="([^"]+)"', f).group(1); nu = re.search(r'<nutzart>([^<]*)', f)
            aus[i] = (nu.group(1) if nu else '', [(k == 'interior', np.array(p.split(), 'f8').reshape(-1, 2)) for k, p in re.findall(r'<gml:(exterior|interior)>.*?<gml:posList[^>]*>([^<]+)<', f, re.S)])
    with ThreadPoolExecutor(4) as ex: list(ex.map(t, J))
    return list(aus.values())
def malen(polys, x0, x1, z0, z1, px):
    m = np.zeros((round((z1 - z0) / px), round((x1 - x0) / px)), 'u1')
    for innen in (0, 1):
        for _, R in polys:
            for i, p in R:
                if i == innen: x, z = xz(p[:, 0], p[:, 1]); cv2.fillPoly(m, [np.round(np.stack([(x - x0) / px, (z1 - z) / px], 1) * 16).astype('i4')], 0 if innen else 255, cv2.LINE_8, 4)
    return m
def karte():
    from collections import Counter
    nu = alkis('Nutzung', LAGEN[1][1:5]); print(Counter(n for n, _ in nu).most_common(40), flush=True)
    b = lambda *w: [p for p in nu if any(k in p[0].lower() for k in w)]
    ge = alkis('GebaeudeBauwerk', LAGEN[0][1:5]); print('Gebäude', len(ge), flush=True)
    l0 = LAGEN[0][1:5]; l1 = LAGEN[1][1:5]; cv2.imwrite(f'{Z}/m0.png', np.maximum(malen(ge, *l0, 1.), malen(b('gewässer', 'hafen', 'see'), *l0, 1.) // 2)); cv2.imwrite(f'{Z}/w1.png', malen(b('gewässer', 'hafen', 'see'), *l1, 2.5))
    st = malen(b('straßenverkehr', 'platz'), *l1, 2.); bau = cv2.dilate(malen(b('wohnbau', 'industrie', 'gemischt', 'besonderer', 'handel'), *l1, 2.), np.ones((23, 23))); dt = cv2.distanceTransform(st, cv2.DIST_L2, 5); gr = (dt >= cv2.dilate(dt, np.ones((3, 3))) - .01) & (dt > .9) & (dt < 14) & (bau > 0)
    ys, xs = np.nonzero(gr); rng = np.random.default_rng(3); o = rng.permutation(len(ys)); frei = np.ones(st.shape, bool); L = []; r = 17; yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; ks = yy ** 2 + xx ** 2 <= r * r
    for k in o:
        y, x = ys[k], xs[k]
        if not frei[y, x]: continue
        y0, x0_ = max(0, y - r), max(0, x - r); y1, x1_ = min(st.shape[0], y + r + 1), min(st.shape[1], x + r + 1); frei[y0:y1, x0_:x1_] &= ~ks[y0 - y + r:y1 - y + r, x0_ - x + r:x1_ - x + r]; L.append((l1[0] + (x + .5) * 2, l1[3] - (y + .5) * 2, min(dt[y, x] * 2, 12)))
    wo = malen(b('wohnbau', 'gemischt'), *l1, 2.5); ys, xs = np.nonzero(wo); k = rng.choice(len(ys), min(len(ys), int(len(ys) * 6.25 / 10000 * 3.0)), replace=False); HA = np.stack([l1[0] + (xs[k] + .5) * 2.5, l1[3] - (ys[k] + .5) * 2.5], 1)
    np.savez_compressed(f'{Z}/lichter.npz', lampen=np.array(L, 'f4'), haus=HA.astype('f4')); print('Lampen', len(L), 'Hauslichter', len(HA), flush=True)
if __name__ == '__main__':
    w = sys.argv[1:] or ['bild', 'hoehe', 'karte']
    if 'hoehe' in w: hoehe()
    if 'karte' in w: karte()
    if 'bild' in w: [luftbild(*l) for l in LAGEN]
