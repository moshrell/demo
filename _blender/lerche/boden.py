"""boden/ (Bilder, Höhen, Lampen) → /tmp/lerche_boden.bin für himmel.c: Farbe, Höhe/Maske und Licht je Lage samt Verkleinerungsstufen, damit himmel.c die Datei nur einblendet (mmap)."""
import os, struct, sys
import cv2, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)) + '/boden'; ZIEL = '/tmp/lerche_boden.bin'
LAGEN = [('b0', -1500, 900, -300, 3700, .5), ('b1', -6000, 3500, -1000, 12000, 2.5), ('b2', -24000, 16000, -4000, 40000, 10)]
LS = 4.                                                      # Licht: gespeichert als sqrt(L / LS)
def stufen(x):
    a = [x]
    while min(a[-1].shape[:2]) >= 16: a.append(cv2.resize(a[-1], (a[-1].shape[1] // 2, a[-1].shape[0] // 2), interpolation=cv2.INTER_AREA))
    return a
def lichtkarte(x0, x1, z0, z1, px, L, HA, bild):
    """Lampen als Lichtkreise auf der Straße (Masthöhe ~6 m) plus heller Kopf; Hauslichter kleiner"""
    W, H = round((x1 - x0) / px), round((z1 - z0) / px); E = np.zeros((H, W, 3), 'f4'); rng = np.random.default_rng(9)
    def setz(P, r0, kern, farben, st):
        R = max(2, int(r0 * 4 / px)); yy, xx = np.mgrid[-R:R + 1, -R:R + 1] * px
        for (x, z), f, s in zip(P, farben, st):
            c, r = (x - x0) / px, (z1 - z) / px; i, j = int(round(c)), int(round(r))
            if i - R < 0 or j - R < 0 or i + R >= W or j + R >= H: continue
            d2 = (xx - (c - i) * px) ** 2 + (yy - (r - j) * px) ** 2; g = 1 / (1 + d2 / r0 ** 2) ** 2; g *= np.clip(1.15 - np.sqrt(d2) / (r0 * 4) * 1.15, 0, 1)
            k = np.exp(-d2 / (2 * max(px * .55, .55) ** 2)); k *= kern / (k.sum() * px * px); E[j - R:j + R + 1, i - R:i + R + 1] += ((g * .30 + k)[..., None] * f * s).astype('f4')
    warm = np.array([[1, .50, .17], [1, .62, .30], [1, .84, .60]]); f = warm[rng.choice(3, len(L), p=[.5, .3, .2])]; setz(L[:, :2], 7.5, 7., f, rng.uniform(.75, 1.25, len(L)))
    f = np.array([[1, .60, .26], [1, .74, .44]])[rng.integers(0, 2, len(HA))]; setz(HA, 2.2, 1.6, f, rng.uniform(.3, 1.2, len(HA))); return E
def main():
    li = np.load(Z + '/lichter.npz'); L, HA = li['lampen'], li['haus']; o = open(ZIEL + '.t', 'wb'); kopf = []; pos = 4096; o.write(b'\0' * 4096)
    def weg(a): nonlocal pos; a = np.ascontiguousarray(a); o.write(a.tobytes()); p = pos; pos += a.nbytes; pad = -pos % 64; o.write(b'\0' * pad); pos += pad; return p
    for n, x0, x1, z0, z1, px in LAGEN:
        im = cv2.imread(f'{Z}/{n}.jpg')[..., ::-1].astype('f4') / 255; lin = im ** 2.2; g = lin.mean(-1, keepdims=True); lin = np.clip(g + (lin - g) * 1.35, 0, 1) * .8   # Luftbild flau → etwas satter; Rückstrahlung statt Bildhelligkeit
        F = stufen(lin); fp = [weg((np.sqrt(np.clip(x, 0, 1)) * 255 + .5).astype('u1')) for x in F]
        q = 1. if n == 'b0' else px
        if n == 'b2':                                        # weit weg: Lichter dort, wo das Bild nach Stadt aussieht (feines, helles Muster)
            gr = lin.mean(-1); s = cv2.GaussianBlur(np.abs(gr - cv2.GaussianBlur(gr, (0, 0), 3)), (0, 0), 12); d = np.clip((s - np.percentile(s, 62)) / (np.percentile(s, 97) - np.percentile(s, 62)), 0, 1); rng = np.random.default_rng(2); E = np.zeros((*gr.shape, 3), 'f4'); m = rng.random(gr.shape) < d * .16; E[m] = np.array([1, .58, .25]) * rng.uniform(.004, .02, (m.sum(), 1))
        else: E = lichtkarte(x0, x1, z0, z1, q, L, HA, im)
        EL = stufen(E); ep = [weg((np.sqrt(np.clip(x / LS, 0, 1)) * 255 + .5).astype('u1')) for x in EL]
        hp = 0; hw = hh = 0
        if n == 'b0':
            h = cv2.imread(Z + '/h0.png', -1).astype('f4') / 5; m = cv2.imread(Z + '/m0.png', -1); h = np.where(h < .8, 0, h); b = m == 255; hm = cv2.medianBlur(h, 3); h = np.where(b, hm, h); w = (m > 100) & (m < 140); h[w] = 0
            hh, hw = h.shape; hp = weg(np.stack([np.clip(h * 5, 0, 255), np.where(w, 128, np.where(b, 255, 0))], -1).astype('u1'))
        elif n == 'b1': w = cv2.imread(Z + '/w1.png', -1); hh, hw = w.shape; hp = weg(np.stack([w * 0, np.where(w > 0, 128, 0)], -1).astype('u1'))
        kopf.append(struct.pack('<6f8i', x0, x1, z0, z1, px, q, F[0].shape[1], F[0].shape[0], len(F), E.shape[1], E.shape[0], len(EL), hw, hh) + struct.pack('<q', hp) + b''.join(struct.pack('<q', p) for p in (fp + [0] * 14)[:14] + (ep + [0] * 14)[:14])); print(n, F[0].shape, 'Licht max', E.max().round(2), flush=True)
    o.seek(0); o.write(struct.pack('<i', len(kopf)) + b'\0' * 60 + b''.join(kopf)); o.close(); os.replace(ZIEL + '.t', ZIEL); print(ZIEL, os.path.getsize(ZIEL) // 10 ** 6, 'MB', flush=True)
if __name__ == '__main__': main()
