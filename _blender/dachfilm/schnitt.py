"""Filmbilder + Sparrenbilder → MP4, dessen letztes Bild dem ersten Bild von «Dach im Schnitt» entspricht.
python3 schnitt.py <film> <leer> <ziel.mp4> [breite] [crf]; dazu entsteht <ziel>.webp (Standbild) und <ziel>_ende.png (Prüfbild, nicht einchecken)"""
import os, subprocess, sys
import cv2, numpy as np
film, leer, ziel = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 900; CRF = sys.argv[5] if len(sys.argv) > 5 else '25'
H = round(W * 16 / 9 / 2) * 2; TOTAL, A0, A1, STEHT = 206, 158, 198, 180
PAPIER = np.array([230, 238, 243], np.float32)          # BGR von --paper
glatt = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
# Schatten wie in ../firstlinie/bilder.py: warm, halb so stark, läuft zu den Rändern des Website-Ausschnitts aus
h = round(W * 1100 / 1300); y0 = (H - h) // 2
r = lambda n, p: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (p * n), 0, 1)
rand = np.zeros((H, W), np.float32); rand[y0:y0 + h] = glatt(np.minimum(r(W, .22)[None], r(h, .14)[:, None]))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
fern = np.clip(np.hypot((xx / W - .5) / .62, (yy / H - .5) / .56), 0, 1.4) / 1.4    # 0 Mitte, 1 Ecken: die Welt löst sich von außen her auf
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
    if f == 0: cv2.imwrite(os.path.splitext(ziel)[0] + '.webp', q, [cv2.IMWRITE_WEBP_QUALITY, 72])
    if f >= A0:
        t = (f - A0) / (A1 - A0); a = glatt((t * 1.75 - (1 - fern) * .75) )[..., None] if f < A1 else 1
        b = balken(f); q = (b if f >= A1 else q * (1 - a) + b * a)
        q = np.clip(q + .5, 0, 255).astype(np.uint8)
    p.stdin.write(q.tobytes())
cv2.imwrite(os.path.splitext(ziel)[0] + '_ende.png', q); p.stdin.close(); assert p.wait() == 0
print(ziel, os.path.getsize(ziel) // 1024, 'KB')
