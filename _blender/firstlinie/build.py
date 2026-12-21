"""Dach im Schnitt (Hollweg Bedachungen, Demo firstlinie): Testszene «Ziegel Reihe für Reihe».

Lauf (Cloud, bpy aus pip):  python build.py [still|frames] [breite höhe samples] [bild]; START/ENDE = Teilstück
Endgültige Bilder: GitHub Actions «Rendern firstlinie» (.github/workflows/render-firstlinie.yml)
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
ROWS = 10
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



def holz(m, hell, dunkel):
    """Maserung längs des Balkens (Objektkoordinaten: Balken liegen entlang x oder y, daher 'achse')."""
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    co = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = m['achse']
    no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = 1.0
    no.inputs['Detail'].default_value = 5.0
    no.inputs['Distortion'].default_value = 0.6
    ra = nt.nodes.new('ShaderNodeValToRGB')
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = 0.32, 0.68
    ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (*dunkel, 1), (*hell, 1)
    nt.links.new(co.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], no.inputs['Vector'])
    nt.links.new(no.outputs['Fac'], ra.inputs['Fac'])
    nt.links.new(ra.outputs['Color'], b.inputs['Base Color'])


def streuung(m, wert, korn=0.0):
    """Jedes Teil etwas heller oder dunkler (Zufall pro Objekt), dazu feines Korn: gebrannter Ton statt Plastik."""
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    rgb = tuple(b.inputs['Base Color'].default_value)
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - wert, 1 + wert
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    hs.inputs['Color'].default_value = rgb
    nt.links.new(oi.outputs['Random'], mr.inputs['Value'])
    if korn:
        co = nt.nodes.new('ShaderNodeTexCoord')
        no = nt.nodes.new('ShaderNodeTexNoise')
        no.inputs['Scale'].default_value = 22.0
        no.inputs['Detail'].default_value = 6.0
        k = nt.nodes.new('ShaderNodeMapRange')
        k.inputs['To Min'].default_value, k.inputs['To Max'].default_value = 1 - korn, 1 + korn
        mu = nt.nodes.new('ShaderNodeMath')
        mu.operation = 'MULTIPLY'
        nt.links.new(co.outputs['Object'], no.inputs['Vector'])
        nt.links.new(no.outputs['Fac'], k.inputs['Value'])
        nt.links.new(mr.outputs['Result'], mu.inputs[0])
        nt.links.new(k.outputs['Result'], mu.inputs[1])
        nt.links.new(mu.outputs['Value'], hs.inputs['Value'])
    else:
        nt.links.new(mr.outputs['Result'], hs.inputs['Value'])
    nt.links.new(hs.outputs['Color'], b.inputs['Base Color'])


M['bremse'] = mat('Dampfbremse', (0.30, 0.52, 0.34), 0.45)
M['latte_q'] = mat('LatteQuer', (0.66, 0.46, 0.28), 0.8)
M['sparren']['achse'] = (26.0, 1.2, 26.0)
M['latte']['achse'] = (40.0, 1.6, 40.0)
M['latte_q']['achse'] = (1.6, 40.0, 40.0)
holz(M['sparren'], (0.60, 0.40, 0.23), (0.42, 0.25, 0.13))
holz(M['latte'], (0.72, 0.52, 0.32), (0.52, 0.34, 0.19))
holz(M['latte_q'], (0.72, 0.52, 0.32), (0.52, 0.34, 0.19))
streuung(M['ziegel'], 0.16, 0.22)
streuung(M['daemm'], 0.04, 0.14)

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


L = 3.46
UEBERSTAND = 0.10       # Ziegel stehen so weit über die Traufe in die Rinne
# Treppe: jede Schicht endet weiter links (x_max), damit alle sichtbar sind
XMAX = {'sparren': 1.45, 'schalung': 1.22, 'bremse': 1.12, 'daemm': 1.0, 'folie': 0.82, 'konter': 0.82, 'latte': 0.62, 'ziegel': 0.4}
X0 = -1.15
for i, x in enumerate([-0.95, -0.2, 0.55, 1.3]):
    box(f'Sparren{i}', x - 0.04, x + 0.04, -0.1, L, -0.023, 0.157, M['sparren'])  # Dachstuhl steht ab Bild 1 (nach dem Abriss)
# Schalung und Dampfbremse: ohne luftdichte Schicht unter der Dämmung wäre der Aufbau fachlich falsch
SB = 12
for j in range(SB):
    yb = -0.1 + j * (L + 0.1) / SB
    APPEAR.append((box(f'Schalung{j}', X0, XMAX['schalung'], yb + 0.002, yb + (L + 0.1) / SB - 0.002, 0.157, 0.177, M['latte_q']), 24 + j * 0.4))
for j in range(3):
    yb = -0.1 + j * (L + 0.1) / 3
    APPEAR.append((box(f'Bremse{j}', X0, XMAX['bremse'], yb, min(L, yb + (L + 0.1) / 3 + 0.08), 0.177 + j * 0.0004, 0.1785 + j * 0.0004, M['bremse']), 28 + j * 1.5))
# Dämmplatten (Aufsparren), Platte für Platte von unten
PL = 1.2
for j in range(int(math.ceil((L + 0.1) / PL))):
    y0 = -0.1 + j * PL
    y1 = min(L, y0 + PL)
    for k, (xa, xb) in enumerate([(X0, -0.0), (0.0, XMAX['daemm'])]):
        APPEAR.append((box(f'Daemm{j}{k}', xa + 0.003, xb - 0.003, y0 + 0.003, y1 - 0.003, 0.18, 0.34, M['daemm']), 31 + j * 3 + k * 1.5))
        APPEAR.append((box(f'Kasch{j}{k}', xa + 0.003, xb - 0.003, y0 + 0.003, y1 - 0.003, 0.34, 0.342, M['alu']), 31 + j * 3 + k * 1.5))
# Unterdeckbahn in Bahnen von der Traufe nach oben
for j in range(5):
    y0 = -0.1 + j * (L + 0.1) / 5
    APPEAR.append((box(f'Bahn{j}', X0, XMAX['folie'], y0, y0 + (L + 0.1) / 5 + 0.08, 0.342 + j * 0.0004, 0.346 + j * 0.0004, M['folie']), 46 + j * 3))
for i, x in enumerate([-0.95, -0.2, 0.55]):
    APPEAR.append((box(f'Konter{i}', x - 0.025, x + 0.025, -0.1, L, 0.348, 0.378, M['latte']), 64 + i * 2))
for r in range(ROWS + 1):
    # unterste Latte an der Traufe, jede weitere trägt die Nase einer Ziegelreihe
    y = -0.07 if r == 0 else -UEBERSTAND + (r - 1) * BATTEN + 0.35
    APPEAR.append((box(f'Latte{r}', X0, XMAX['latte'], y, y + 0.05, 0.378, 0.408, M['latte_q']), 72 + r * 1.7))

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
        # Kopf hängt auf der Latte, Fuß liegt auf der unteren Reihe (deshalb unten höher): so läuft Wasser ab
        t.rotation_euler = Euler((math.radians(-90 - 4), 0, 0))
        t.location = Vector((x, -UEBERSTAND + r * BATTEN, 0.444))
        tiles.append((r, c, t))
        APPEAR.append((t, 92 + r * 4 + c * 0.45))

# Anschlüsse (Bild 132 bis 144): Rinne an der Traufe, Traufblech, Firstziegel oben
zink = mat('Zink', (0.62, 0.64, 0.66), 0.35, 0.7)
XZ = XMAX['ziegel']
# halbrunde Rinne: Zylinder entlang x, nach oben (Welt, nicht Dachnormale) offen, sitzt unter dem Ziegelüberstand
RY, RZ, RL = -0.195, 0.375, XZ + 0.12 - X0 + 0.04
RX = (X0 - 0.04 + XZ + 0.12) / 2
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.085, depth=RL, location=(RX, RY, RZ), rotation=(0, math.pi / 2, 0))
rinne = bpy.context.active_object; rinne.name = 'Rinne'
bpy.ops.object.modifier_add(type='SOLIDIFY'); rinne.modifiers[-1].thickness = 0.006
hoch = Vector((0, math.sin(PITCH), math.cos(PITCH)))  # Welt-oben in Dachkoordinaten
bpy.ops.mesh.primitive_cube_add(size=1, location=Vector((RX, RY, RZ)) + hoch * 0.1)
cut = bpy.context.active_object; cut.scale = (RL - 0.012, 0.4, 0.2); cut.rotation_euler = Euler((-PITCH, 0, 0)); cut.hide_render = True; cut.hide_viewport = True
bpy.context.view_layer.objects.active = rinne
bpy.ops.object.modifier_add(type='BOOLEAN'); rinne.modifiers[-1].object = cut; rinne.modifiers[-1].operation = 'DIFFERENCE'
rinne.data.materials.append(zink); rinne.parent = roof
cut.parent = roof
APPEAR.append((rinne, 132))
APPEAR.append((box('Traufblech', X0, XZ + 0.1, -0.2, -0.075, 0.396, 0.400, zink), 135))
# Firstziegel: halbrunde Kappen, jede greift etwas über die vorige
for i in range(5):
    xf = X0 + 0.17 + i * 0.32
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.112, radius2=0.098, depth=0.36, location=(xf, L - 0.06, 0.41), rotation=(0, math.pi / 2, 0))
    k = bpy.context.active_object; k.name = f'First{i}'
    bpy.ops.object.shade_smooth()
    bpy.ops.object.modifier_add(type='EDGE_SPLIT')
    k.data.materials.append(M['ziegel']); k.parent = roof
    APPEAR.append((k, 138 + i * 1.4))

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
sun.angle = math.radians(24)  # weiche Schatten: die Treppenkanten der Schichten zeichnen sich nicht als Stufen ab
so = bpy.data.objects.new('Sonne', sun)
so.rotation_euler = Euler((math.radians(62), math.radians(0), math.radians(-35)))
sc.collection.objects.link(so)
w = bpy.data.worlds.new('Welt')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.95, 0.92, 0.87, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
sc.world = w

cam = bpy.data.cameras.new('Kamera')
cam.lens = float(os.environ.get('LENS', 35.5))
co = bpy.data.objects.new('Kamera', cam)
sc.collection.objects.link(co)
co.location = tuple(map(float, os.environ['CAM'].split(','))) if os.environ.get('CAM') else (2.95, -2.6, 1.35)
target = bpy.data.objects.new('Ziel', None)
sc.collection.objects.link(target)
target.location = tuple(map(float, os.environ['TGT'].split(','))) if os.environ.get('TGT') else (-0.06, 1.08, 0.72)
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
sc.frame_start, sc.frame_end = int(os.environ.get('START', 1)), int(os.environ.get('ENDE', FRAMES))  # Teilstücke für parallele Läufe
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
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
