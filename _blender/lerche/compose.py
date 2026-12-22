"""Ein Bild: himmel.c (Hintergrund + Umgebungslicht) + aerostat.py → PNG. python3 compose.py <bild> <ziel.png> [breite] [spp]"""
import os, subprocess, sys, time
import cv2, numpy as np, OpenEXR
H_ = os.path.dirname(os.path.abspath(__file__)); BIN = '/tmp/himmel'
# hoehe km, Sonne °, Kamera, Füllung, Belichtung
S = {
 'feld':   dict(alt=.03, sun=-5.6, saz=7, cov=.12, cir=.55, x=1.2, y=-15.5, z=-.35, yaw=-3, pitch=14, fov=64, q=.30, ev=6.2, dreh=8, lampe=.62),
 'wolken': dict(alt=4.7, sun=1.5, saz=15, cov=.86, x=-14, y=-84, z=20, yaw=4, pitch=9, fov=62, q=.37, ev=.62, dreh=0, lampe=.3),
 'kabine': dict(alt=5.0, sun=2.4, saz=9, cov=.86, x=.06, y=-.99, z=1.50, yaw=0, pitch=-12, fov=82, q=.37, ev=.74, dreh=96, lampe=.8),
 'gipfel': dict(alt=25, sun=14, saz=-46, cov=.60, gross=1.5, x=6, y=-88, z=34, yaw=-4, pitch=-3, fov=66, q=1.0, ev=.27, dreh=0, rp=480, stern=1, lampe=.5),
}
def bild(name, ziel, w=360, spp=32, **mehr):
    s = {**S[name], **mehr}; h = round(w * 16 / 9); T = f'/tmp/lk_{name}'; t0 = time.time()
    hk = [f'{k}={s[k]}' for k in ('sun', 'saz', 'cov', 'rp', 'stern', 'cir', 'gross') if k in s]; alt = s['alt'] + s['z'] / 1000 if name == 'feld' else s['alt']
    son = subprocess.run([BIN, T + '.raw', f'w={w}', f'h={h}', 'ss=2', f'alt={alt}', *(f'{k}={s[k]}' for k in ('yaw', 'pitch', 'fov')), *hk], check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run([BIN, T + 'p.raw', 'w=1024', 'h=512', 'ss=1', 'pano=1', 'scheibe=0', f'alt={alt}', *hk], check=True, capture_output=True)
    p = np.fromfile(T + 'p.raw', 'f4').reshape(512, 1024, 3); cv2.imwrite(T + '.hdr', np.roll(p, -256, 1)[..., ::-1])
    t1 = time.time(); r = subprocess.run([sys.executable, H_ + '/aerostat.py', f'bild={name}', f'pano={T}.hdr', f'sonne={son}', f'out={T}.exr', f'w={w}', f'h={h}', f'spp={spp}', *(f'{k}={float(s[k])}' for k in ('yaw', 'pitch', 'fov', 'x', 'y', 'z', 'sun', 'saz', 'q', 'dreh', 'lampe') if k in s)], capture_output=True, text=True)
    if 'FERTIG' not in r.stdout: print(r.stdout[-1500:], r.stderr[-3000:]); raise SystemExit(1)
    bg = np.fromfile(T + '.raw', 'f4').reshape(h, w, 3); fg, a = exr(T + '.exr')
    print(name, 'Himmel', round(t1 - t0), 's, Blender', round(time.time() - t1), 's, Sonne', son, 'Alpha', a.mean().round(2)); cv2.imwrite(ziel, ton(fg + bg * (1 - a), s['ev'])[..., ::-1])
def exr(p):
    c = OpenEXR.File(p).channels(); k = next(k for k in c if k.endswith('RGBA')); v = np.array(c[k].pixels, 'f4'); return v[..., :3], v[..., 3:4]
def ton(x, ev):
    x = np.maximum(x * ev, 0); h, w = x.shape[:2]; hell = np.minimum(np.maximum(x - 1.0, 0), 12)
    x = x + sum(cv2.GaussianBlur(hell, (0, 0), w * k) * g for k, g in ((.006, .10), (.025, .06), (.09, .035)))   # Schein um Sonne und Lampen
    y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); y = np.clip(y, 0, 1) ** (1 / 2.2); l = y @ np.array([.3, .59, .11], 'f4'); y = l[..., None] + (y - l[..., None]) * 1.04
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx / w - .5), (yy / h - .5)); y = y * (1 - .30 * np.clip(r - .35, 0, 1) ** 1.3)[..., None]
    k = np.random.default_rng(1).normal(0, .006, (h, w, 1)); return (np.clip(y + k, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__': bild(sys.argv[1], sys.argv[2], *(int(v) for v in sys.argv[3:5]))
