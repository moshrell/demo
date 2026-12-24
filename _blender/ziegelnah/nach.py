"""python nach.py bild.exr bild.png [Belichtung]: Hof um Lichter, AgX, Vignette, Farbsaum, Korn. Alles vor der Tonkurve, wo es ins Objektiv gehört."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import bpy, sys, cv2, numpy as np
q, z = sys.argv[1:3]; ev = float(sys.argv[3]) if len(sys.argv) > 3 else 0.; x = cv2.imread(q, cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32); H, W = x.shape[:2]; k = W / 1600
hell = np.minimum(x, 40); x = x * .93 + sum(a * cv2.GaussianBlur(hell, (0, 0), s * k) for s, a in ((3, .035), (14, .022), (70, .018)))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot(xx - W / 2, yy - H / 2) / np.hypot(W / 2, H / 2); x *= (1 - .34 * np.clip((r - .3) / .8, 0, 1) ** 1.6)[..., None]
for c, s in ((0, 1.0007), (2, .9993)): x[..., c] = cv2.warpAffine(x[..., c], np.float32([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
t = z + '.tmp.exr'; cv2.imwrite(t, x); sc = bpy.context.scene; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = ev; sc.render.image_settings.file_format = 'PNG'; im = bpy.data.images.load(os.path.abspath(t)); im.save_render(os.path.abspath(z), scene=sc); os.remove(t)
p = cv2.imread(z).astype(np.float32) / 255; g = np.random.default_rng(3); n = cv2.GaussianBlur(g.normal(size=p.shape).astype(np.float32), (0, 0), .6); n = .75 * n.mean(-1, keepdims=True) * 1.7 + .25 * n; n /= n.std(); n *= min(1, k ** .5) * .62; l = p.mean(-1, keepdims=True); p += n * (.004 + .016 * np.sqrt(l) * (1 - .7 * l)); cv2.imwrite(z, np.clip(p * 255 + .5, 0, 255).astype(np.uint8))
