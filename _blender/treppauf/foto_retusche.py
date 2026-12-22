"""Nachretusche der fertigen Nachtfotos (nach nacht_foto.py), einmalig: linke Turmspitze war ausgestanzt, schwebende Blattreste,
graue Tageslicht-Löcher im Laub, Kante in der Wolke; dazu brennt Licht in den Fenstern.   python3 foto_retusche.py <img-Ordner>"""
import sys, cv2, numpy as np
d = sys.argv[1]
def laplace(im, x0, y0, x1, y1):              # Fläche aus dem Rand heraus glatt füllen
    r = im[y0:y1, x0:x1].astype(np.float32); s = cv2.resize(r, (40, 40), interpolation=cv2.INTER_AREA); k = s.copy()
    k[1:-1, 1:-1] = np.concatenate([s[0], s[-1], s[:, 0], s[:, -1]]).mean(0)
    for _ in range(3000): k[1:-1, 1:-1] = (k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]) / 4
    f = cv2.resize(k, (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC); f += np.random.default_rng(1).normal(0, 1.2, f.shape[:2])[..., None]
    m = np.zeros(f.shape[:2], np.float32); m[4:-4, 4:-4] = 1; m = cv2.GaussianBlur(m, (0, 0), 2)[..., None]
    im[y0:y1, x0:x1] = np.clip(r * (1 - m) + f * m, 0, 255).astype(np.uint8)
for fmt in ('pc', 'tel'):
    p = f'{d}/hannover-nacht-{fmt}.jpg'; im = cv2.imread(p); k = 1.0 if fmt == 'pc' else 0.868
    T = (lambda x, y: (int(round(x)), int(round(y)))) if fmt == 'pc' else (lambda x, y: (int(round(174 + (x - 565.4) * k)), int(round(900 + (y - 526.7) * k))))
    R = lambda a, b, c, e: (*T(a, b), *T(c, e))
    for q in [(1150, 194, 1345, 264), (1186, 308, 1246, 366), (1246, 406, 1272, 426), (1316, 398, 1444, 474), (1416, 328, 1446, 352)]: laplace(im, *R(*q))
    # linke Turmlaterne aus der rechten
    x0, y0, x1, y1 = R(1300, 503, 1334, 562); q = im[y0:y1, x0:x1].copy(); s = 1.12; q = cv2.resize(q, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    laplace(im, *R(535, 455, 600, 527))
    ms = ((q[..., 2].astype(int) > q[..., 0].astype(int) - 12)).astype(np.uint8); ms = cv2.morphologyEx(ms, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ms = cv2.GaussianBlur(ms.astype(np.float32), (0, 0), 0.8)[..., None]
    cx, by = T(565.4, 530); h, w = q.shape[:2]; X, Y = cx - w // 2, by - h
    im[Y:Y + h, X:X + w] = (im[Y:Y + h, X:X + w] * (1 - ms) + q * ms).astype(np.uint8)
    # graue Löcher im Laub -> Nachthimmel der Zeile
    H, W = im.shape[:2]; f = im.astype(np.float32); xa, _ = T(420, 0); xb, _ = T(500, 0)
    yh = T(0, 800)[1]; zeile = np.median(f[:yh, max(0, xa):max(12, xb)], axis=1, keepdims=True)
    mx, mn = f.max(2), f.min(2); loch = ((mx > 62) & ((mx - mn) < 0.34 * mx)).astype(np.float32)
    zone = np.zeros((H, W), np.float32); zone[:yh, :max(0, T(345, 0)[0])] = 1; zone[T(0, 670)[1]:yh, :max(0, T(385, 0)[0])] = 1; zone[:yh, min(W, T(1470, 0)[0]):] = 1; zone[:T(0, 270)[1], min(W, T(1345, 0)[0]):] = 1
    m = cv2.GaussianBlur(cv2.dilate(loch * zone, np.ones((3, 3))), (0, 0), 1.0)[..., None]
    f[:yh] = f[:yh] * (1 - m[:yh]) + zeile * 0.8 * m[:yh]
    # Licht in den Fenstern
    g = f.max(2)
    li = np.zeros((H, W), np.float32)
    for q in [(836, 832, 888, 902), (940, 832, 992, 902), (1042, 832, 1094, 902), (1142, 846, 1172, 906), (1196, 846, 1230, 906), (1252, 846, 1286, 906), (1316, 878, 1342, 906),
              (832, 778, 900, 802), (934, 778, 1002, 802), (1036, 778, 1102, 802), (1142, 926, 1172, 952), (1200, 926, 1230, 952), (1256, 926, 1284, 952), (890, 590, 942, 638)]:
        a, b, c, e = R(*q); li[b:e, a:c] = np.clip((78 - g[b:e, a:c]) / 26, 0, 1)
    li = cv2.GaussianBlur(li, (0, 0), 0.7); vl = np.linspace(0, 1, W)[None]; li *= 0.82
    f = f * (1 - li[..., None]) + np.array([92, 178, 250], np.float32) * li[..., None]
    f += cv2.GaussianBlur(li, (0, 0), 9 * k)[..., None] * np.array([20, 60, 100], np.float32) * 0.8
    # harte Wolkenkante
    a, b, c, e = R(1010, 14, 1150, 48); a = max(a, 0); b = max(b, 0); r = f[b:e, a:c]; bl = cv2.GaussianBlur(f[max(0, b - 40):e + 40, a:c], (0, 0), 12)[b - max(0, b - 40):][:e - b]
    mm = np.zeros(r.shape[:2], np.float32); mm[6:-6, 8:-8] = 1; mm = cv2.GaussianBlur(mm, (0, 0), 4)[..., None]; f[b:e, a:c] = r * (1 - mm) + bl * mm
    cv2.imwrite(p, np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 84])
