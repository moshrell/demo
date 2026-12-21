"""Рабочий образец сцены (кадры на скролл): слои плиты ложатся на место, камера подъезжает. Копировать как build.py и менять.
Облако:  python build.py out=/tmp/x/tel w=360 h=640 spp=12 frames=0-89:8 cam=tel
ПК:      blender.exe -b --factory-startup -P build.py -- out=D:\\...\\tel w=720 h=1280 spp=64 gpu=1 cam=tel"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import filmkit as fk

A = fk.args(out='out', w=360, h=640, spp=12, frames='all', gpu=0, cam='tel')
N = 90
STOPS = {'plate': 45, 'fertig': 89}                                     # кадры остановок
sc = fk.reset(seed=7)

M = {'stein': fk.material('stein', (0.30, 0.29, 0.27), 0.7), 'daemm': fk.material('daemm', (0.80, 0.66, 0.30), 0.9),
     'holz': fk.material('holz', (0.42, 0.22, 0.10), 0.45), 'boden': fk.material('boden', (0.20, 0.17, 0.14), 0.8)}
fk.box('grund', (200, 200, 0.1), (0, 0, -0.05), M['boden'])
teile = []                                                              # (объект, место, кадр посадки)
for i, (m, d) in enumerate([('stein', 0.22), ('daemm', 0.16), ('holz', 0.07)]):
    z = [0.11, 0.30, 0.415][i]
    for j in range(6):
        o = fk.box(f'{m}_{j}', (2.0 - i * 0.35, 0.31, d), (-i * 0.17, (j - 2.5) * 0.32, z), M[m], bevel=0.012)
        teile.append((o, o.location.copy(), -1 if i == 0 else i * 28 - 18 + j * 4))   # нижний слой лежит с кадра 0: первый экран не пустой

def lampe(name, loc, size, watt, farbe):
    l = bpy.data.lights.new(name, 'AREA'); l.size, l.energy, l.color = size, watt, farbe
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); fk.aim(o, loc, (0, 0, 0.3))
lampe('key', (-2.6, -1.8, 3.4), 1.2, 150, (1.0, 0.86, 0.70))            # тёплый боковой: лепит форму
lampe('rim', (2.4, 2.8, 2.2), 1.6, 110, (0.65, 0.78, 1.0))              # холодный сзади: отрывает от фона
w = bpy.data.worlds.new('w'); sc.world = w
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.12
tel = A.h > A.w
cam = fk.camera(sc, (3, -3, 2), (0, 0, 0.2), lens=38, portrait=tel)

def pose(f):                                                            # всё зависит только от номера кадра
    t = fk.ease(f / (N - 1)); a = math.radians(-62 + 24 * t); r = (8.6 if tel else 5.4) - 1.0 * t
    fk.aim(cam, (r * math.cos(a), r * math.sin(a), (4.4 if tel else 2.9) - 0.5 * t), (0, 0, 0.22))
    for o, home, land in teile:
        k = fk.ease((f - land + 8) / 8)
        o.location = home; o.location.z += (1 - k) * 0.5; o.hide_render = k <= 0

fk.setup(sc, A)
fk.bake_modifiers()
fk.check_images()
hot = {}
for name, f in STOPS.items():                                           # координаты для кнопок поверх кадра
    pose(f); bpy.context.view_layer.update()
    hot[name] = {'f': f / (N - 1), 'punkt': fk.project(sc, (0, 0, 0.45))}
os.makedirs(A.out, exist_ok=True)
fk.dump(os.path.join(A.out, 'stops.json'), hot)
fk.render(sc, A, N, pose)
