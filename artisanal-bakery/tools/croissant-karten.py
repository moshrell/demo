# Aus den beiden Fotos (img-original/img) werden die Ebenen fuer den Hero gerechnet:
#   croissant-raw/baked.webp    freigestellt auf Schwarz (Dampf und Kruemel entfernt)
#   croissant-kruemel.webp      nur die Kruemel, schweben im Shader eigenstaendig
#   croissant-raw/baked-relief.webp   R,G = Normale (Form + Oberflaeche), B = Maske
# Aufruf: python3 tools/croissant-karten.py   (opencv-python-headless, scipy, numpy)
import cv2, numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
W, H = 1376, 768

def load(n): return cv2.imread(f'img-original/img/croissant-{n}.jpg').astype(np.float32) / 255
def mask(img, name):
    m = np.full((H, W), cv2.GC_BGD, np.uint8)
    lum = img.max(2)
    if name == 'baked':  # dunkle Kruste: Farbe trennt besser als Helligkeit (Hintergrund und Dampf sind grau)
        b = cv2.GaussianBlur(img, (0, 0), 1.5)
        r = nd.binary_opening((b[..., 2] - b[..., 0]) > .055, iterations=2)
        lab, n = nd.label(r); r = lab == np.argmax(nd.sum(r, lab, range(1, n + 1))) + 1
        r = nd.binary_opening(nd.binary_fill_holes(nd.binary_closing(r, iterations=4)), iterations=5)
        lab, n = nd.label(r); r = lab == np.argmax(nd.sum(r, lab, range(1, n + 1))) + 1
        return cv2.GaussianBlur(r.astype(np.float32), (0, 0), 1.4)
    m[150:660, 225:1155] = cv2.GC_PR_BGD
    fg = nd.binary_fill_holes(nd.binary_opening(lum > .30, iterations=2))
    lab, n = nd.label(fg); big = np.argmax(nd.sum(fg, lab, range(1, n + 1))) + 1
    fg = lab == big
    m[fg] = cv2.GC_PR_FGD
    m[nd.binary_erosion(fg, iterations=14)] = cv2.GC_FGD
    m[~nd.binary_dilation(fg, iterations=16)] = cv2.GC_BGD
    b, f = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut((img * 255).astype(np.uint8), m, None, b, f, 6, cv2.GC_INIT_WITH_MASK)
    r = nd.binary_fill_holes((m == 1) | (m == 3))
    lab, n = nd.label(r); r = lab == np.argmax(nd.sum(r, lab, range(1, n + 1))) + 1
    r = nd.binary_opening(r, iterations=2)
    return cv2.GaussianBlur(r.astype(np.float32), (0, 0), 1.3)

def inflate(m):  # Poisson: aufgeblasene Silhouette
    k = 8; s = cv2.resize(m, (W // k, H // k), interpolation=cv2.INTER_AREA) > .5
    idx = -np.ones(s.shape, int); idx[s] = np.arange(s.sum()); ys, xs = np.nonzero(s)
    I, J, V = [idx[ys, xs]], [idx[ys, xs]], [np.full(len(ys), 4.)]
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j = idx[ys + dy, xs + dx]; ok = j >= 0
        I.append(idx[ys, xs][ok]); J.append(j[ok]); V.append(np.full(ok.sum(), -1.))
    A = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J)))).tocsr()
    h = np.zeros(s.shape, np.float32); h[s] = np.sqrt(np.maximum(spsolve(A, np.ones(len(ys))), 0))
    return cv2.GaussianBlur(cv2.resize(h / h.max(), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 6)

for n in ('raw', 'baked'):
    img = load(n); m = mask(img, n)
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    base = inflate(m) * 200
    fill = lum * m + (1 - m) * float((lum * m).sum() / m.sum())
    g = lambda s: cv2.GaussianBlur(fill, (0, 0), s)
    # Segmente (breit) und Bloetterteig/Poren (fein)
    detail = (g(9) - g(44)) * (70 if n == 'raw' else 46) + (g(1.6) - g(9)) * (16 if n == 'raw' else 15)
    hgt = base + detail
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) / 8
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, gy * nz   # y zeigt nach oben
    out = np.dstack([m, ny * .5 + .5, nx * .5 + .5])  # BGR
    out = cv2.GaussianBlur(out, (0, 0), .8)
    cv2.imwrite(f'public/img/croissant-{n}-relief.webp', (cv2.resize(out, (W * 3 // 4, H * 3 // 4), interpolation=cv2.INTER_AREA) * 255).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
    cut = img * m[..., None]
    cv2.imwrite(f'public/img/croissant-{n}.webp', (cut * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
    if n == 'baked':
        out = nd.binary_dilation(m > .02, iterations=7)
        lum = img.max(2); warm = img[..., 2] - img[..., 0]
        c = ((lum > .16) & (warm > .035)) | (lum > .30)
        c &= ~out; c[:215] = False; c[:, :235] = False; c[:, 1150:] = False
        cm = cv2.GaussianBlur(nd.binary_dilation(c, iterations=1).astype(np.float32), (0, 0), .9)
        cv2.imwrite('public/img/croissant-kruemel.webp', (cv2.resize(img * cm[..., None], (W, H)) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 82])
