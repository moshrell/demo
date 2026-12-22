"""Nachtfoto hinter die Bilder mit durchsichtigem Himmel setzen (Dachboden und Dach).
  python3 himmel.py <png-Ordner> <foto.jpg> <himmel.json> <ausgabe-Ordner>
himmel.json schreibt build.py neben die Bilder: wo die vier Ecken des Fotos in jedem Bild liegen."""
import glob, json, os, sys
import cv2, numpy as np
src, foto, ecken, dst = sys.argv[1:5]
os.makedirs(dst, exist_ok=True); E = json.load(open(ecken)); F = cv2.imread(foto); fh, fw = F.shape[:2]
R = 3 * fh                                     # Himmel oben verlängern: ruhige Farbe der obersten Zeilen, ohne Sterne
rand = cv2.blur(np.repeat(np.median(F[:40], axis=0, keepdims=True).astype(np.uint8), 8, 0), (401, 1))[:1]
oben = np.repeat(rand, R, 0).astype(np.float32); ruhig = np.percentile(rand, 25, axis=1, keepdims=True); u = np.clip(np.linspace(3 / 0.35, 0, R), 0, 1)[:, None, None]; u = u * u * (3 - 2 * u)
oben = (oben * (1 - u) + ruhig * u) * np.linspace(0.75, 1, R)[:, None, None]      # Mondschein klingt nach oben aus, sonst steht dort eine Lichtsäule
rng = np.random.default_rng(3); oben += rng.normal(0, 1.2, oben.shape[:2])[..., None]
G = np.vstack([np.clip(oben, 0, 255).astype(np.uint8), F]); b = 60
w_ = np.linspace(0, 1, b)[:, None, None]; G[R:R + b] = (G[R - b:R][::-1] * (1 - w_) + F[:b] * w_).astype(np.uint8)
for p in sorted(glob.glob(src + '/[0-9]*.png')):
    n = os.path.basename(p); im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 4:
        a = im[..., 3:].astype(np.float32) / 255; c = im[..., :3]
        if a.min() < 1:
            h, w = im.shape[:2]; e = E.get(str(int(n[:4])))
            if e:
                m = cv2.getPerspectiveTransform(np.float32([[0, R], [fw, R], [0, R + fh], [fw, R + fh]]), np.float32(e) * np.float32([w, h]))
                sc = max(1, fw / max(1, np.linalg.norm(np.float32(e[1]) * [w, h] - np.float32(e[0]) * [w, h])))
                g = cv2.GaussianBlur(G, (0, 0), 0.45 * sc) if sc > 1.3 else G
                hg = cv2.warpPerspective(g, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            else: hg = np.full_like(c, G[0, fw // 2])
            c = np.clip(c * a + hg * (1 - a), 0, 255).astype(np.uint8)
        im = c
    cv2.imwrite(os.path.join(dst, n), im)
