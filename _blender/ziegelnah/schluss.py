"""python schluss.py PNG_ORDNER LEER.png ZIEL.mp4 [breite] [crf]: Film, dann löst sich die Welt von außen her in die Seitenfarbe auf, übrig bleiben die vier Sparren
von «Dach im Schnitt» (LEER = _blender/dachfilm teil=leer, Bild 118, gleiche Kamera). Letztes Bild = Bild 1 der Schichten. Dazu ZIEL.webp (Standbild) und ZIEL_ende.png."""
import os, subprocess, sys, cv2, numpy as np
film, leer, ziel = sys.argv[1:4]; q0 = cv2.imread(f'{film}/0000.png'); H0, W0 = q0.shape[:2]; W = (int(sys.argv[4]) if len(sys.argv) > 4 else 0) or W0; H = round(W * H0 / W0 / 2) * 2; CRF = sys.argv[5] if len(sys.argv) > 5 else '22'
PC = W > H; BR, MX = (2400, .29) if PC else (1300, .5); N, A0, A1 = 196, 160, 189; PAPIER = np.array([230, 238, 243], np.float32)
glatt = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); w, h = round(W * 1300 / BR), round(W * 1100 / BR); x0, y0 = round(W * MX - w / 2), (H - h) // 2; r = lambda n, p: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (p * n), 0, 1)
rand = np.zeros((H, W), np.float32); feld = glatt(np.minimum(r(w, .22)[None], r(h, .14)[:, None])).astype(np.float32); xa, ya, yb = max(0, x0), max(0, y0), min(H, y0 + h); rand[ya:yb, xa:x0 + w] = feld[ya - y0:yb - y0, xa - x0:]
a = cv2.imread(leer, cv2.IMREAD_UNCHANGED); a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA) if a.shape[1] != W else a; a = a.astype(np.float32); c, al = a[..., :3], a[..., 3]; sh = (al < 250) & (c.max(-1) < 40); holz = np.where(sh, 0, al) / 255; c[sh] = (52, 70, 92); al[sh] *= .42 * rand[sh]; al = al[..., None] / 255; ENDE = c * al + PAPIER * (1 - al)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); fern = np.clip(np.hypot((xx / W - MX) / (.75 if PC else .62), (yy / H - .5) / (.7 if PC else .56)), 0, 1.4) / 1.4
# unregelmäßige Front wie Nebel, damit kein Kreis zu sehen ist
g = np.random.default_rng(2); nb = sum(cv2.resize(g.normal(size=(int(5 * k * H / W) + 2, 5 * k)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) / k for k in (1, 2, 4)); fern = np.clip(fern + .10 * nb / nb.std(), 0, 1); nah = cv2.GaussianBlur(holz.astype(np.float32), (0, 0), W / 700)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', CRF, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', ziel], stdin=subprocess.PIPE)
for f in range(N):
    q = None
    if f < A1: q = cv2.imread(f'{film}/{f:04d}.png'); q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA) if q.shape[1] != W else q
    if f == 0: cv2.imwrite(os.path.splitext(ziel)[0] + '.webp', q, [cv2.IMWRITE_WEBP_QUALITY, 78])
    if f >= A0:
        t = (f - A0) / (A1 - A0); m = glatt(t * 1.9 - (1 - fern) * .9); hz = glatt((t - .35) / .6); m = m * (1 - nah) + hz * nah; q = ENDE if q is None else q * (1 - m[..., None]) + ENDE * m[..., None]
    p.stdin.write(np.clip(q.astype(np.float32) + .5, 0, 255).astype(np.uint8).tobytes())
cv2.imwrite(os.path.splitext(ziel)[0] + '_ende.png', ENDE); p.stdin.close(); assert p.wait() == 0; print(ziel, os.path.getsize(ziel) // 1024, 'KB')
