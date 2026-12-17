"""Dach im Schnitt (Hollweg Bedachungen, Demo firstlinie): Testszene «Ziegel Reihe für Reihe».

Lauf (Cloud, bpy aus pip):  /home/claude/bpyenv/bin/python build.py [still|frames] [breite höhe samples]
Ziegel-Geometrie kommt aus Sculta (ziegel.sc → ziegel.glb), alles andere wird hier gebaut.
Schichten treppenförmig abgeschnitten, damit man jede sieht (klassischer Schichtaufbau).
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
mode = sys.argv[1] if len(sys.argv) > 1 else 'still'
W, H, SPP = (int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (540, 960, 32)

PITCH = math.radians(40)
BATTEN = 0.34          # Lattabstand
ROWS = 9
TILE_W = 0.26          # Deckbreite
COLS = 8
FRAMES = 150
APPEAR = []  # (objekt, startframe)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, rough=0.6, metal=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


M = {
    'sparren': mat('Sparren', (0.55, 0.36, 0.20), 0.75),
    'daemm': mat('Daemmung', (0.86, 0.78, 0.45), 0.9),
    'alu': mat('Kaschierung', (0.75, 0.76, 0.78), 0.35, 0.8),
    'folie': mat('Unterdeckbahn', (0.18, 0.30, 0.40), 0.5),
    'latte': mat('Latte', (0.66, 0.46, 0.28), 0.8),
    'ziegel': mat('Ton', (0.42, 0.11, 0.05), 0.55),
    'boden': mat('Boden', (0.90, 0.86, 0.80), 0.9),
}

roof = bpy.data.objects.new('Dach', None)
sc.collection.objects.link(roof)
roof.rotation_euler = Euler((PITCH, 0, 0))  # lokale y = hangaufwärts, z = Normale


def box(name, x0, x1, y0, y1, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type='BEVEL')
    o.modifiers[-1].width = min(0.004, (z1 - z0) / 4)
    o.modifiers[-1].segments = 2
    o.parent = roof
    return o


L = ROWS * BATTEN + 0.4
# Treppe: jede Schicht endet weiter links (x_max), damit alle sichtbar sind
XMAX = {'sparren': 1.45, 'daemm': 1.15, 'folie': 0.9, 'konter': 0.9, 'latte': 0.65, 'ziegel': 0.4}
X0 = -1.15
for i, x in enumerate([-0.95, -0.2, 0.55, 1.3]):
    box(f'Sparren{i}', x - 0.04, x + 0.04, -0.1, L, 0, 0.18, M['sparren'])  # Dachstuhl steht ab Bild 1 (nach dem Abriss)
# Dämmplatten (Aufsparren), Platte für Platte von unten
PL = 1.2
for j in range(int(math.ceil((L + 0.1) / PL))):
    y0 = -0.1 + j * PL
    y1 = min(L, y0 + PL)
    for k, (xa, xb) in enumerate([(X0, -0.0), (0.0, XMAX['daemm'])]):
        APPEAR.append((box(f'Daemm{j}{k}', xa + 0.003, xb - 0.003, y0 + 0.003, y1 - 0.003, 0.18, 0.34, M['daemm']), 24 + j * 6 + k * 3))
        APPEAR.append((box(f'Kasch{j}{k}', xa + 0.003, xb - 0.003, y0 + 0.003, y1 - 0.003, 0.34, 0.342, M['alu']), 24 + j * 6 + k * 3))
# Unterdeckbahn in Bahnen von der Traufe nach oben
for j in range(5):
    y0 = -0.1 + j * (L + 0.1) / 5
    APPEAR.append((box(f'Bahn{j}', X0, XMAX['folie'], y0, y0 + (L + 0.1) / 5 + 0.08, 0.342 + j * 0.0004, 0.346 + j * 0.0004, M['folie']), 46 + j * 3))
for i, x in enumerate([-0.95, -0.2, 0.55]):
    APPEAR.append((box(f'Konter{i}', x - 0.025, x + 0.025, -0.1, L, 0.348, 0.378, M['latte']), 64 + i * 2))
for r in range(ROWS + 1):
    y = 0.05 + r * BATTEN
    APPEAR.append((box(f'Latte{r}', X0, XMAX['latte'], y, y + 0.05, 0.378, 0.408, M['latte']), 72 + r * 1.8))

# Ziegel aus Sculta
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'ziegel.glb'))
src = bpy.context.selected_objects[0]
src.data.materials.clear()
src.data.materials.append(M['ziegel'])
src.hide_render = True
src.hide_viewport = True
# glb: Länge entlang +z (nach Import Y-up→Z-up wird z→ -y), Höhe entlang y→z
tiles = []
for r in range(ROWS):
    for c in range(COLS):
        x = X0 + 0.15 + c * TILE_W
        if x - TILE_W / 2 > XMAX['ziegel']:
            continue
        t = bpy.data.objects.new(f'Z{r}_{c}', src.data)
        sc.collection.objects.link(t)
        t.parent = roof
        # Ziegel liegt auf der Latte, Unterkante (Nase) zeigt hangabwärts, leichte Neigung durch Überdeckung
        y_top = 0.05 + (r + 1) * BATTEN + 0.03
        t.rotation_euler = Euler((math.radians(-90 + 4), 0, 0))
        t.location = Vector((x, y_top, 0.412))
        tiles.append((r, c, t))
        APPEAR.append((t, 92 + r * 4 + c * 0.45))

# Anschlüsse (Bild 132 bis 144): Rinne an der Traufe, Traufblech, Firstziegel oben
zink = mat('Zink', (0.62, 0.64, 0.66), 0.35, 0.7)
XZ = XMAX['ziegel']
# halbrunde Rinne: Zylinder entlang x, oben offen (Boolean mit Quader), hängt unter der Traufe
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.085, depth=XZ + 0.05 - X0, location=((X0 + XZ + 0.05) / 2, -0.27, 0.33), rotation=(0, math.pi / 2, 0))
rinne = bpy.context.active_object; rinne.name = 'Rinne'
bpy.ops.object.modifier_add(type='SOLIDIFY'); rinne.modifiers[-1].thickness = 0.008
schnitt = bpy.data.objects.new('RinneSchnitt', bpy.data.meshes.new('rs'))
bpy.ops.mesh.primitive_cube_add(size=1, location=((X0 + XZ + 0.05) / 2, -0.27, 0.33 + 0.1))
cut = bpy.context.active_object; cut.scale = (XZ + 0.2 - X0, 0.4, 0.2); cut.hide_render = True; cut.hide_viewport = True
bpy.context.view_layer.objects.active = rinne
bpy.ops.object.modifier_add(type='BOOLEAN'); rinne.modifiers[-1].object = cut; rinne.modifiers[-1].operation = 'DIFFERENCE'
rinne.data.materials.append(zink); rinne.parent = roof
cut.parent = roof
APPEAR.append((rinne, 132))
APPEAR.append((box('Traufblech', X0, XZ + 0.05, -0.19, 0.02, 0.408, 0.413, zink), 136))
for i, xf in enumerate([X0 + 0.15 + k * 0.33 for k in range(int((XZ - X0) / 0.33) + 1)]):
    APPEAR.append((box(f'First{i}', xf - 0.16, xf + 0.16, L - 0.12, L + 0.08, 0.44, 0.52, M['ziegel']), 140 + i * 1.2))

# Animation: jedes Teil fällt kurz auf seinen Platz (entlang der Dachnormale), vorher unsichtbar
def fcurves(o):
    a = o.animation_data.action
    if hasattr(a, 'layers') and a.layers:
        return [fc for st in a.layers[0].strips for cb in st.channelbags for fc in cb.fcurves]
    return a.fcurves

for o, f0 in APPEAR:
    home = o.location.copy()
    o.location = home + Vector((0, 0.04, 0.32))
    o.hide_render = True
    o.keyframe_insert('hide_render', frame=f0 - 1)
    o.keyframe_insert('location', frame=f0)
    o.hide_render = False
    o.keyframe_insert('hide_render', frame=f0)
    o.location = home
    o.keyframe_insert('location', frame=f0 + 6)
    for fc in fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'BEZIER'
            k.easing = 'EASE_OUT'

# Boden, Licht, Kamera
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.6))
bpy.context.active_object.data.materials.append(M['boden'])
bpy.context.active_object.is_shadow_catcher = True  # transparenter Hintergrund, nur der Schatten bleibt
sun = bpy.data.lights.new('Sonne', 'SUN')
sun.energy = 4.5
sun.angle = math.radians(4)
so = bpy.data.objects.new('Sonne', sun)
so.rotation_euler = Euler((math.radians(62), math.radians(0), math.radians(-35)))
sc.collection.objects.link(so)
w = bpy.data.worlds.new('Welt')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.95, 0.92, 0.87, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
sc.world = w

cam = bpy.data.cameras.new('Kamera')
cam.lens = float(os.environ.get('LENS', 30))
co = bpy.data.objects.new('Kamera', cam)
sc.collection.objects.link(co)
co.location = tuple(map(float, os.environ['CAM'].split(','))) if os.environ.get('CAM') else ((3.2, -2.4, 1.1) if H > W else (3.0, -2.2, 0.9))
target = bpy.data.objects.new('Ziel', None)
sc.collection.objects.link(target)
target.location = tuple(map(float, os.environ['TGT'].split(','))) if os.environ.get('TGT') else ((0.4, 1.15, 0.85) if H > W else (0.5, 1.1, 0.9))
tr = co.constraints.new('TRACK_TO')
tr.target = target
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'
sc.camera = co

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 15
sc.frame_start, sc.frame_end = int(os.environ.get('START', 1)), FRAMES  # START=92: nur ab der Ziegel-Phase neu rendern
os.makedirs(OUT, exist_ok=True)
# Für den Regentest: fertiges Dach ohne Ziegel und Firstziegel (Lattung und Unterdeckbahn sichtbar)
if os.environ.get('OHNE_ZIEGEL'):
    for o in sc.objects:
        if o.name.startswith('Z') or o.name.startswith('First'):
            o.animation_data_clear()  # sonst schaltet die Animation sie wieder ein
            o.hide_render = True
if mode == 'still':
    for f in (int(sys.argv[5]) if len(sys.argv) > 5 else FRAMES,):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f'still_{f:03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, ('m_' if H > W else 'd_'))
    bpy.ops.render.render(animation=True)
