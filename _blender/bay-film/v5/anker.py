# anker.py: je Station derselbe 3D-Punkt in der Box-Kamera und in der Nahaufnahme (Pixel + Pixel je Meter), fuer eine Kamerafahrt ohne Versatz.
#   ~/bpy/bin/python anker.py /pfad/anker.json     (rendert nichts)
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); Z = sys.argv[1]; sys.argv = ['garage.py', 'muede=1', 'dach=auf', 'schluessel=6']
import bpy, garage as G
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
s, c = G.szene(); aus = {}
P = dict(lack=(-.72, 4.25, .82), felge=(-.08, 4.30, .37), innen=(-.42, 2.62, .70), himmel=G.wo(-.62, 0, 1.18), zeiten=(-2.62, G.Y0, 1.98), anfahrt=(G.X0, -.47, 1.445), schluessel=(-3.5325, G.Y0 + .06, 1.99), auftrag=(G.X0 + .41, .86, 1.17))
def px(cam, p, w, h):
    s.render.resolution_x, s.render.resolution_y = w, h; G.stell_kamera(c, cam); bpy.context.view_layer.update(); q = w2c(s, c, Vector(p)); f = c.data.lens / 24 * h   # Sensorhoehe 24
    return [round(q.x * w, 1), round((1 - q.y) * h, 1), round(f / q.z, 2)]
for d, fo, b, n in (('m', 'tel', (1440, 2560), (1080, 1920)), ('d', 'pc', (2560, 1440), (1920, 1080))): aus[d] = {k: dict(box=px(fo, p, *b), shot=px(f'{k}_{fo}', p, *({'m': (2412, 2772), 'd': (3040, 2560)}[d] if k == 'schluessel' else n))) for k, p in P.items()}
json.dump(aus, open(Z, 'w'), indent=1); print(json.dumps(aus))
