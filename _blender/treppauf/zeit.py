"""zeit.json neu rechnen, nachdem KEYS geändert wurden:
  MESSEN=1 python build.py out=/tmp/w/tel cam=tel w=360 h=640;  MESSEN=1 python build.py out=/tmp/w/pc cam=pc w=640 h=360
  python3 zeit.py /tmp/w/tel/weg.json /tmp/w/pc/weg.json [ab]     (ab = Stopp, bis zu dem die alte Verteilung bleibt)
Die Bildnummern der Stopps bleiben fest, dazwischen wird nach Drehung und Weg der Kamera verteilt."""
import json, os, sys
import numpy as np
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zeit.json')
Z = json.load(open(P)); ab = sys.argv[3] if len(sys.argv) > 3 else ''
W = [np.array(json.load(open(f))) for f in sys.argv[1:3]]
t = W[0][:, 0]; d = np.max([w[:, 1] + 12 * w[:, 2] for w in W], 0)      # 1 Grad Drehung ~ 8 cm Weg
FILM = {'klingel': 72, 'aushang': 134, 'treppe': 194, 'dachboden': 282, 'dach': 336}
pts = [(0, 0.0)] + [(Z['stops'][k], float(FILM[k])) for k in FILM]; T = list(Z['t'])
for (i, a), (j, b) in zip(pts, pts[1:]):
    if ab and j <= Z['stops'][ab]: continue
    s = (t >= a) & (t <= b); ts = t[s]; ds = d[s].copy(); ds[0] = 0
    ds = ds / ds.mean() * 0.75 + 0.25; acc = np.cumsum(ds) - ds[0]
    y = np.interp(np.linspace(0, acc[-1], j - i + 1), acc, ts); y[0], y[-1] = a, b
    T[i:j + 1] = [round(float(v), 3) for v in y]
Z['t'] = T; json.dump(Z, open(P, 'w'))
for n, w in zip(('tel', 'pc'), W):
    g = np.interp(T, t, np.cumsum(w[:, 1])); x = np.diff(g); print(n, 'Grad je Bild: max', x.max().round(1), 'bei', int(x.argmax()), '| über 6:', [int(k) for k in np.where(x > 6)[0]][:30])
