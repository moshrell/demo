"""Filmbilder + Regen + Sparrenbilder → MP4, dessen letztes Bild dem ersten Bild von «Dach im Schnitt» entspricht.
python3 schnitt.py <film> <leer> <ziel.mp4> [breite] [crf] [tel|pc]; dazu entsteht <ziel>.webp (Standbild) und <ziel>_ende.png (Prüfbild, nicht einchecken)"""
import os, subprocess, sys
import cv2, numpy as np
film, leer, ziel = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 900; CRF = sys.argv[5] if len(sys.argv) > 5 else '25'
PC = len(sys.argv) > 6 and sys.argv[6] == 'pc'
BR, MX = (2400, .29) if PC else (1300, .5)              # wie in build.py: Bildbreite in Website-Punkten, Mitte des Dachs
H = round(W * (9 / 16 if PC else 16 / 9) / 2) * 2; TOTAL, A0, A1, STEHT = 140, 98, 133, 118
PAPIER = np.array([230, 238, 243], np.float32)          # BGR von --paper
glatt = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
# Schatten wie in ../firstlinie/bilder.py: warm, halb so stark, läuft zu den Rändern des Website-Ausschnitts aus
w, h = round(W * 1300 / BR), round(W * 1100 / BR); x0, y0 = round(W * MX - w / 2), (H - h) // 2
r = lambda n, p: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (p * n), 0, 1)
rand = np.zeros((H, W), np.float32); feld = glatt(np.minimum(r(w, .22)[None], r(h, .14)[:, None])).astype(np.float32)
xa, ya, yb = max(0, x0), max(0, y0), min(H, y0 + h); rand[ya:yb, xa:x0 + w] = feld[ya - y0:yb - y0, xa - x0:]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
fern = np.clip(np.hypot((xx / W - MX) / (.75 if PC else .62), (yy / H - .5) / (.7 if PC else .56)), 0, 1.4) / 1.4    # 0 am Dach, 1 außen: die Welt löst sich von außen her auf
# Regen: drei Tiefen, schräg im Wind, hell gegen die dunklen Wolken; endet, bevor die Seite hell wird
Z = np.random.default_rng(4); K_ = (W * H / (900 * 1600)) ** .5
REGEN = [(Z.random((n, 3)), l * K_, v * K_, d, a_) for n, l, v, d, a_ in ((420, 34, 62, 1, .20), (170, 70, 105, 2, .24), (34, 150, 190, 3, .20))]
def regen(q, f):
    st = float(glatt(min(1, .35 + f / 25)) * glatt((A1 - 8 - f) / 22))
    if st <= 0: return q
    m = np.zeros((H, W), np.float32)
    for P, l, v, d, a_ in REGEN:
        s = np.zeros((H, W), np.uint8)
        for px, py, z in P:
            tempo = v * (.8 + .4 * z); y = (py * (H + 2 * l) + tempo * f) % (H + 2 * l) - l; x = (px * W * 1.3 + tempo * .30 * f) % (W * 1.3) - W * .15
            cv2.line(s, (int(x * 8), int(y * 8)), (int((x + l * .30) * 8), int((y + l) * 8)), int(120 + 135 * z), max(1, round(d * K_)), cv2.LINE_AA, 3)
        m += cv2.GaussianBlur(s, (0, 0), .6 * d * K_ + .2).astype(np.float32) / 255 * a_
    m = np.clip(m * st, 0, .6)[..., None]; return q * (1 - m) + np.array([248, 236, 228], np.float32) * m
def balken(f):
    a = cv2.imread(f'{leer}/{min(f, STEHT):04d}.png', cv2.IMREAD_UNCHANGED)
    if a.shape[1] != W: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    a = a.astype(np.float32); c, al = a[..., :3], a[..., 3]
    sh = (al < 250) & (c.max(-1) < 40); c[sh] = (52, 70, 92); al[sh] *= .42 * rand[sh]
    al = al[..., None] / 255; return c * al + PAPIER * (1 - al)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', CRF, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', ziel], stdin=subprocess.PIPE)
for f in range(TOTAL):
    if f < A1:
        q = cv2.imread(f'{film}/{f:04d}.png'); q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA) if q.shape[1] != W else q
    if f < A1: q = regen(q.astype(np.float32), f)
    if f == 0: cv2.imwrite(os.path.splitext(ziel)[0] + '.webp', q.astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 72])
    if f >= A0:
        t = (f - A0) / (A1 - A0); a = glatt((t * 1.75 - (1 - fern) * .75) )[..., None] if f < A1 else 1
        b = balken(f); q = (b if f >= A1 else q * (1 - a) + b * a)
    q = np.clip(q + .5, 0, 255).astype(np.uint8)
    p.stdin.write(q.tobytes())
cv2.imwrite(os.path.splitext(ziel)[0] + '_ende.png', q); p.stdin.close(); assert p.wait() == 0
print(ziel, os.path.getsize(ziel) // 1024, 'KB')
