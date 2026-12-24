"""Himmel, Wiese (echte Fotopanoramen) und Klinkertextur von Poly Haven (CC0) nach ./assets; daraus welt.hdr: Gewitterhimmel über Wiese und Obstbäumen"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import json, subprocess, cv2, numpy as np
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'); os.makedirs(H, exist_ok=True); C = ['curl', '-sSfL', '--retry', '4', '-A', 'Mozilla/5.0']
def hol(n, pfad, ziel):
    if os.path.exists(ziel): return
    j = json.loads(subprocess.run(C + [f'https://api.polyhaven.com/files/{n}'], check=True, capture_output=True).stdout)
    for k in pfad: j = j[k]
    subprocess.run(C + ['-o', ziel, j['url']], check=True)
hol('farm_field_puresky', ('hdri', '4k', 'hdr'), f'{H}/farm_field_puresky.hdr'); hol('evening_meadow', ('hdri', '4k', 'hdr'), f'{H}/wiese.hdr')
for k, n in (('Diffuse', 'diff'), ('Displacement', 'disp'), ('Rough', 'rough')): hol('red_brick', (k, '2k', 'jpg'), f'{H}/klinker_{n}.jpg')
if not os.path.exists(f'{H}/welt.hdr'):
    a = cv2.imread(f'{H}/farm_field_puresky.hdr', -1); b = cv2.imread(f'{H}/wiese.hdr', -1); h, w = a.shape[:2]; ss = lambda p, q, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - p) / (q - p), 0, 1))
    b = np.roll(b, int(.255 * w), 1); l = b.mean(-1); el = 90 - 180 * (np.arange(h) + .5) / h; himmel = np.median(l[(el > 2) & (el < 25)]); gras = np.median(l[(el < -8) & (el > -50)])
    land = 1 - ss(.13, .30, l / himmel); land[el < -.6] = 1; land[el > 24] = 0; land = cv2.erode(land.astype(np.float32), np.ones((3, 3))); land = cv2.GaussianBlur(land, (0, 0), .8)[..., None]
    b = b / gras; m = b.mean(-1, keepdims=True); b = b * (np.minimum(m, 1.6 + .25 * np.log1p(np.maximum(m - 1.6, 0))) / np.maximum(m, 1e-6)); m = b.mean(-1, keepdims=True); b = (m + (b - m) * .85) * .052 * 4 * np.array([.70, .93, 1.05], np.float32)     # BGR; 4 x Albedo, helles Stroh gedämpft
    cv2.imwrite(f'{H}/welt.hdr', (a * (1 - land) + b * land).astype(np.float32)); print('welt.hdr', himmel, gras)
def modell(n):
    p = f'{H}/{n}/{n}.gltf'
    if os.path.exists(p): return
    j = json.loads(subprocess.run(C + [f'https://api.polyhaven.com/files/{n}'], check=True, capture_output=True).stdout)['gltf']['1k']['gltf']; os.makedirs(f'{H}/{n}/textures', exist_ok=True)
    for k, v in j['include'].items(): os.makedirs(os.path.dirname(f'{H}/{n}/{k}'), exist_ok=True); subprocess.run(C + ['-o', f'{H}/{n}/{k}', v['url']], check=True)
    subprocess.run(C + ['-o', p, j['url']], check=True)
for n in ('grass_medium_02', 'shrub_03', 'shrub_04', 'nettle_plant'): modell(n)
