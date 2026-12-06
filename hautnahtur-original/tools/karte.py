# Рисует свою карту района вокруг студии из данных OpenStreetMap (ODbL, подпись «© OpenStreetMap-Mitwirkende» обязательна).
# Данные: https://api.openstreetmap.org/api/0.6/map?bbox=9.5960,52.3015,9.6110,52.3090 → osm.xml
# Запуск: python3 tools/karte.py /tmp/osm.xml public/img/karte.svg  (вариант tel: третий аргумент «tel», сейчас не используется)
import sys, math, xml.etree.ElementTree as ET
src, out = sys.argv[1], sys.argv[2]
TEL = len(sys.argv) > 3 and sys.argv[3] == 'tel'   # Handy: kleinerer Ausschnitt, größere Schrift
LAT0, LON0 = 52.305149, 9.6034781           # Parkstraße 6
W, H = (480, 420) if TEL else (960, 600)
M_PER_PX = 1.5 if TEL else 1.15
FS = 17 if TEL else 16
kx = 111320 * math.cos(math.radians(LAT0)) / M_PER_PX
ky = 110540 / M_PER_PX
P = lambda lat, lon: ((lon - LON0) * kx + W / 2, -(lat - LAT0) * ky + H / 2)
root = ET.parse(src).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in root.iter('node')}
ways = []
for w in root.iter('way'):
    tags = {t.get('k'): t.get('v') for t in w.iter('tag')}
    pts = [P(*nodes[r.get('ref')]) for r in w.iter('nd') if r.get('ref') in nodes]
    if len(pts) > 1 and any(-60 < x < W + 60 and -60 < y < H + 60 for x, y in pts): ways.append((tags, pts))
def d(pts, close=False):
    s = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return s + ('Z' if close else '')
GRUEN = {'park', 'grass', 'meadow', 'forest', 'wood', 'garden', 'recreation_ground', 'allotments', 'cemetery', 'village_green', 'orchard', 'farmland', 'scrub'}
flaechen, gebaeude, wasser, strassen, wege, labels = [], [], [], [], [], {}
BREITE = {'primary': 15, 'secondary': 13, 'tertiary': 12, 'residential': 9, 'unclassified': 9, 'living_street': 8, 'service': 5, 'pedestrian': 7}
for tags, pts in ways:
    closed = pts[0] == pts[-1]
    if 'building' in tags and closed: gebaeude.append(d(pts, True))
    elif closed and (tags.get('leisure') in GRUEN or tags.get('landuse') in GRUEN or tags.get('natural') in GRUEN): flaechen.append(d(pts, True))
    elif tags.get('natural') == 'water' or tags.get('waterway') or tags.get('landuse') == 'reservoir': wasser.append((d(pts, closed), closed))
    elif tags.get('highway') in BREITE: strassen.append((BREITE[tags['highway']], d(pts)))
    elif tags.get('highway') in ('footway', 'path', 'cycleway', 'track', 'steps'): wege.append(d(pts))
    n = tags.get('name')
    if n and tags.get('highway') in ('primary', 'secondary', 'tertiary', 'residential', 'living_street', 'unclassified', 'pedestrian'):
        # längstes sichtbares Stück für die Beschriftung merken
        vis = [p for p in pts if 30 < p[0] < W - 30 and 30 < p[1] < H - 30]
        if len(vis) > 1:
            L = sum(math.dist(vis[i], vis[i + 1]) for i in range(len(vis) - 1))
            if L > labels.get(n, (0,))[0]: labels[n] = (L, vis)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Karte: Parkstraße 6 in Gehrden">',
     '<rect width="100%" height="100%" fill="#F7EFE3"/>',
     f'<path fill="#DCE8C8" d="{" ".join(flaechen)}"/>']
for p, closed in wasser: o.append(f'<path d="{p}" fill="{"#BFD9E6" if closed else "none"}" stroke="#BFD9E6" stroke-width="{0 if closed else 4}"/>')
o.append(f'<path fill="#E9DCCB" stroke="#DCCBB6" stroke-width="0.6" d="{" ".join(gebaeude)}"/>')
o.append(f'<path fill="none" stroke="#E3D3BF" stroke-width="1.6" stroke-dasharray="3 3" d="{" ".join(wege)}"/>')
for w_, p in sorted(strassen): o.append(f'<path d="{p}" fill="none" stroke="#D8C6B0" stroke-width="{w_ + 2.5}" stroke-linecap="round" stroke-linejoin="round"/>')
for w_, p in sorted(strassen): o.append(f'<path d="{p}" fill="none" stroke="#FFFFFF" stroke-width="{w_}" stroke-linecap="round" stroke-linejoin="round"/>')
# Straßennamen entlang der Straße (nur lange Stücke)
o.append(f'<g font-family="Arial, Helvetica, sans-serif" font-size="{FS}" fill="#7A6656">')
for i, (n, (L, vis)) in enumerate(sorted(labels.items(), key=lambda x: -x[1][0])[:(7 if TEL else 12)]):
    if L < (110 if TEL else 140): continue
    mx, my = vis[len(vis) // 2]
    if math.dist((mx, my), (W / 2, H / 2)) < 90: continue
    # Text, der unter dem Namensschild der Adresse liegen würde, weglassen
    if any(W / 2 - 10 < x < W / 2 + 220 and H / 2 - 95 < y < H / 2 - 5 for x, y in vis[len(vis) // 4: 3 * len(vis) // 4 + 1]): continue
    if vis[0][0] > vis[-1][0]: vis = vis[::-1]
    o.append(f'<path id="s{i}" d="{d(vis)}" fill="none"/><text dy="4" text-anchor="middle"><textPath href="#s{i}" startOffset="50%">{n}</textPath></text>')
o.append('</g>')
cx, cy = W / 2, H / 2
o.append(f'<g transform="translate({cx},{cy})"><circle r="26" fill="#E9A62E" opacity=".22"/>'
         '<path d="M0,0 C-4,-10 -16,-16 -16,-28 A16,16 0 1 1 16,-28 C16,-16 4,-10 0,0Z" fill="#A8420A" stroke="#fff" stroke-width="2.5"/>'
         '<circle cy="-28" r="6" fill="#fff"/></g>')
s = 1.25 if TEL else 1.15
o.append(f'<g font-family="Arial, Helvetica, sans-serif" transform="translate({cx + 22},{cy - 60 * s}) scale({s})"><rect width="140" height="46" rx="8" fill="#fff" stroke="#E8D7C0"/>'
         '<text x="12" y="20" font-size="15" font-weight="700" fill="#4A2F1A">Hautnahtur</text>'
         '<text x="12" y="37" font-size="13" fill="#6B5E55">Parkstraße 6</text></g>')
o.append('</svg>')
open(out, 'w', encoding='utf-8').write('\n'.join(o))
print(out, sum(len(x) for x in o) // 1024, 'KB', len(gebaeude), 'Gebäude', len(strassen), 'Straßen', list(labels)[:12])
