"""LoD2 (LGLN, CC BY 4.0) → kompakte Dachflächen je km²-Kachel: {id: [[neigung, richtung, x,y,x,y,…(dm)], …]}; Flachdach = [].
python3 lod2dach.py <ausgabe> <xmin> <xmax> <ymin> <ymax> [gemeindeschlüssel,…]"""
import re, sys, json, math, os, urllib.request
from concurrent.futures import ProcessPoolExecutor
OUT, X0, X1, Y0, Y1 = sys.argv[1], *map(int, sys.argv[2:6])
GEM = set(sys.argv[6].split(',')) if len(sys.argv) > 6 else None
URL = 'https://lod2.s3.eu-de.cloud-object-storage.appdomain.cloud/LoD2_32_%d_%d_1_ni.gml'
R_ID = re.compile(rb'<core:name>DENIAL43([^<]+)<')
R_GEM = re.compile(rb'Gemeindeschluessel">\s*<gen:value>(\d+)')
R_ROOF = re.compile(rb'<bldg:RoofSurface.*?</bldg:RoofSurface>', re.S)
R_POLY = re.compile(rb'<gml:exterior>.*?<gml:posList[^>]*>([^<]+)<', re.S)
def facette(raw, ox, oy):
    v = list(map(float, raw.split())); p = [(v[i] - ox, v[i + 1] - oy, v[i + 2]) for i in range(0, len(v) - 3, 3)]
    if len(p) < 3: return None
    n = [0, 0, 0]
    for a, b in zip(p, p[1:] + p[:1]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    l = math.hypot(*n)
    if l < .2: return None
    n = [c / l * (1 if n[2] >= 0 else -1) for c in n]
    neig = math.degrees(math.acos(min(1, n[2])))
    if neig > 80 or l / 2 * n[2] < 1: return None
    return [round(neig), round(math.degrees(math.atan2(n[0], n[1]))) % 360] + [round(c * 10) for q in p for c in q[:2]]
def kachel(xy):
    x, y = xy; f = f'{OUT}/{x}_{y}.json'
    for _ in range(3):
        try: t = urllib.request.urlopen(URL % xy, timeout=90).read(); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return xy, 0, 0
        except Exception as e: err = e
    else: return xy, -1, 0
    d = {}
    for b in t.split(b'<bldg:Building ')[1:]:
        i = R_ID.search(b); g = R_GEM.search(b)
        if not i or (GEM and g and g[1].decode() not in GEM): continue
        fs = [q for r in R_ROOF.findall(b) for m in R_POLY.findall(r) if (q := facette(m, x * 1000, y * 1000))]
        flach = all(q[0] < 7 for q in fs)
        # roofType 9999 = Dachform unbekannt: als flacher Klotz gespeichert, obwohl oft Ziegel darauf liegen → weglassen, die Seite fragt dann
        if flach and b'<bldg:roofType>9999<' in b: continue
        d[i[1].decode()] = [] if flach else fs
    if not d: return xy, 0, 0
    s = json.dumps(d, separators=(',', ':')); open(f, 'w').write(s)
    return xy, len(d), len(s)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); n = s = k = 0
    with ProcessPoolExecutor(4) as ex:
        for xy, a, b in ex.map(kachel, [(x, y) for x in range(X0, X1 + 1) for y in range(Y0, Y1 + 1)]):
            if a < 0: print('Fehler', xy)
            elif a: n += a; s += b; k += 1
    print(k, 'Kacheln', n, 'Gebäude', round(s / 1e6, 1), 'MB')
