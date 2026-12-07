# Macht aus einem Tagesfoto (CC0, hannover.de) ein Nacht-/Blaue-Stunde-Bild.
# usage: python3 -I nacht.py quelle.jpg ausgabe_dir
import sys, numpy as np, cv2
src, out = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(7)
im = cv2.imread(src)[:, :, ::-1].astype(np.float32) / 255
W0 = 3000
im = cv2.resize(im, (W0, int(im.shape[0] * W0 / im.shape[1])), interpolation=cv2.INTER_AREA)
H, W = im.shape[:2]
PAD = int(H * 0.55)                      # Platz fuer mehr Himmel oben
r, g, b = im[..., 0], im[..., 1], im[..., 2]
mx, mn = im.max(2), im.min(2)
sat = (mx - mn) / (mx + 1e-4)
yy = np.arange(H)[:, None] / H
skyb = (b >= g - 0.01) & (b >= r - 0.02) & (mx > 0.40)
skyw = (mx > 0.55) & (sat < 0.16) & ~((g > b + 0.03) & (g > r + 0.02))
skyc = (skyb | skyw) & (yy < 0.60)
sky = skyc.astype(np.uint8)
sky = cv2.morphologyEx(sky, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
sky = cv2.morphologyEx(sky, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(sky, connectivity=8)
keep = np.zeros_like(sky)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] > 3000:
        keep[lab == i] = 1
sky = cv2.dilate(keep, np.ones((9, 9), np.uint8)).astype(np.float32)
sky = cv2.GaussianBlur(sky, (0, 0), 2.0)[..., None]
# --- Nachtbild Gebaeude/Wasser
lin = im ** 2.2
warm = np.array([1.00, 0.80, 0.55], np.float32)
amb = np.array([0.0006, 0.0016, 0.0080], np.float32)
lum = (0.3 * lin[..., 0] + 0.59 * lin[..., 1] + 0.11 * lin[..., 2])[..., None]
night = lin * warm * (0.07 + 0.7 * lum) + amb
night = np.clip(night, 0, 1) ** (1 / 2.2)
gray = night.mean(2, keepdims=True)
night = gray + (night - gray) * 0.72
fol = ((g > r + 0.02) & (g > b + 0.02))[..., None].astype(np.float32)
fol = cv2.GaussianBlur(fol[..., 0], (0, 0), 3)[..., None]
night = night * (1 - fol * 0.55)
wz = np.clip((np.arange(H)[:, None] / H - 0.565) / 0.03, 0, 1)[..., None]
night = night * (1 - wz * 0.45) + wz * 0.45 * night * np.array([0.55, 0.75, 1.3], np.float32)
night = night * 1.0
# Laub nach oben ins Schwarz ausblenden (kein sichtbarer Schnitt zum Zusatzhimmel)
fade = np.clip(1 - (np.arange(H)[:, None] / (H * 0.30)), 0, 1) ** 1.3
# Blaustich in dunklen Zonen (Laub wird blaue Silhouette)
dark = np.clip(1 - night.max(2, keepdims=True) * 3.2, 0, 1)
night = night * (1 - dark * 0.35) + dark * 0.35 * night.max(2, keepdims=True) * np.array([0.5, 0.75, 1.5], np.float32)
# --- Himmel: Verlauf (blaue Stunde unten, tiefes Blau oben), Sterne, Mond
HT = H + PAD
Y = (np.arange(HT)[:, None] - PAD) / (H * 0.42)   # 0 oben(am Foto-Anfang), ~1 am Horizont
t = np.clip((np.arange(HT)[:, None]) / (PAD + H * 0.42), 0, 1) ** 1.7
top = np.array([0.012, 0.025, 0.085], np.float32)
mid = np.array([0.045, 0.085, 0.22], np.float32)
hor = np.array([0.30, 0.20, 0.30], np.float32)
t3 = t[..., None]
grad = np.where(t3 < 0.7, top + (mid - top) * (t3 / 0.7), mid + (hor - mid) * ((t3 - 0.7) / 0.3))
skyimg = np.broadcast_to(grad, (HT, W, 3)).copy()
# Sterne
for _ in range(900):
    x = rng.integers(0, W); y = rng.integers(0, int(HT * 0.5)); a = rng.random() ** 3 * 0.9 + 0.1
    cv2.circle(skyimg, (x, y), int(rng.integers(0, 2)), tuple([a * 0.9] * 3), -1, cv2.LINE_AA)
# Mond mit Halo
mx0, my0 = int(W * 0.60), int(PAD * 1.10)
yg, xg = np.mgrid[0:HT, 0:W]
d = np.hypot(xg - mx0, yg - my0).astype(np.float32)
halo = (np.exp(-(d / 260) ** 1.4) * 0.34 + np.exp(-(d / 70) ** 1.2) * 0.25)[..., None]
skyimg += halo * np.array([0.55, 0.65, 0.95], np.float32)
disc = np.clip((46 - d) / 2.5, 0, 1)[..., None]
skyimg = skyimg * (1 - disc) + disc * np.array([0.96, 0.95, 0.88], np.float32)
# Wolken (wenige, duenn), aus dem Foto-Wolkenmuster
cl = cv2.GaussianBlur(np.clip((mn - 0.55) * 3, 0, 1), (0, 0), 6)
skyimg[PAD:] += (cl * 0.10)[..., None] * np.array([0.5, 0.55, 0.75], np.float32) * sky
skyimg = np.clip(skyimg, 0, 1)
# --- zusammensetzen
canvas = np.zeros((HT, W, 3), np.float32)
canvas[:PAD] = skyimg[:PAD]
f2 = np.clip(1 - (np.arange(H)[:, None] / (H * 0.22)), 0, 1)[..., None] ** 1.0
night = night * (1 - fade[..., None] * 0.6)
night = night * (1 - f2) + skyimg[PAD:] * f2
body = night * (1 - sky) + skyimg[PAD:] * sky
canvas[PAD:] = body
# Wasserspiegelung des Himmels: Wasserzone unten, Himmelsfarbe leicht eingemischt
wl = int(PAD + H * 0.575)
wm = np.zeros((HT, 1, 1), np.float32); wm[wl:] = 1
wm = cv2.GaussianBlur(wm[:, :, 0], (0, 0), 6)[..., None]
canvas = canvas * (1 - wm * 0.0) 
# Bloom
br = np.clip(canvas - 0.45, 0, 1)
canvas += cv2.GaussianBlur(br, (0, 0), 24) * 0.9 + cv2.GaussianBlur(br, (0, 0), 6) * 0.25
# Vignette, Korn
Yv, Xv = np.mgrid[0:HT, 0:W].astype(np.float32)
v = 1 - 0.38 * (((Xv / W - 0.5) * 1.5) ** 2 + ((Yv / HT - 0.55) * 1.1) ** 2)
canvas *= np.clip(v, 0.4, 1)[..., None]
canvas += rng.normal(0, 0.006, canvas.shape).astype(np.float32)
canvas = np.clip(canvas, 0, 1)
master = (canvas * 255).astype(np.uint8)[:, :, ::-1]
cv2.imwrite(out + '/master.jpg', master, [cv2.IMWRITE_JPEG_QUALITY, 90])
# --- Ausschnitte
dome = (int(W * 0.48), int(PAD + H * 0.24))   # Kuppel
def crop(aspect, cx_frac, top_y, w_px, name, size):
    h_px = int(w_px / aspect)
    x0 = int(np.clip(cx_frac * W - w_px / 2, 0, W - w_px)); y0 = int(np.clip(top_y, 0, HT - h_px))
    c = master[y0:y0 + h_px, x0:x0 + w_px]
    c = cv2.resize(c, size, interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{out}/{name}', c, [cv2.IMWRITE_JPEG_QUALITY, 82])
    return (dome[0] - x0) / w_px, (dome[1] - y0) / h_px
print('tel dome', crop(9 / 16, 0.51, PAD * 0.45, int(HT * 0.80 * 9 / 16), 'tel.jpg', (1080, 1920)))
print('pc dome', crop(16 / 9, 0.50, PAD * 0.97, int(W * 0.72), 'pc.jpg', (1920, 1080)))
print('sizes', W, H, PAD)
