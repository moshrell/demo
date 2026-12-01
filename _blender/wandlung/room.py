"""Wandlung: Altbau-Zimmer, aus Code gebaut (Blender 5.x).
Aufruf (Blender):  blender -b --factory-startup --python room.py -- key=value ...
Aufruf (pip bpy):  python3 room.py key=value ...
Schlüssel:
  walls=old|kalk|salbei|taube   floor=old|parkett|vinyl|fliesen   window=old|new
  rad=old|new   ceil=old|new   elec=old|new
  cam=portrait|landscape   w=  h=  samples=   out=/pfad.png   assets=/ordner/
  mode=beauty|order   (order: Boden-Verlegereihenfolge als Graustufen, nur floor≠old)
  gpu=1  (OPTIX/CUDA, sonst CPU)
"""
import bpy, math, random, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
P = dict(walls='old', floor='old', window='old', rad='old', ceil='old', elec='old', cam='portrait',
         w='540', h='960', samples='32', out='/tmp/room.png', mode='beauty', gpu='0',
         assets=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets') + os.sep)
for a in argv:
    if '=' in a:
        k, v = a.split('=', 1); P[k] = v
A = P['assets'] if P['assets'].endswith(('/', '\\')) else P['assets'] + os.sep

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
RX, RY, RZ, T = 4.6, 5.0, 2.65, 0.25
WIN = dict(x0=1.6, w=1.5, z0=0.85, h=1.45)
DOOR = dict(y0=0.9, w=0.95, h=2.05)   # Tür in der rechten Wand (x=RX)

# ---------------------------------------------------------------- Materialien
def nodes(m):
    m.use_nodes = True; return m.node_tree, m.node_tree.nodes['Principled BSDF']

def mat_tex(name, tex, scale=1.0, rough_mult=1.0, tint=None, coords='UV', nstr=1.0):
    m = bpy.data.materials.new(name); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs[coords], mp.inputs['Vector'])
    def img(suffix, noncolor=False):
        p = f'{A}{tex}_{suffix}.jpg'
        if not os.path.exists(p): return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p)
        if coords == 'Object': n.projection = 'BOX'; n.projection_blend = 0.2
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('diff')
    if d:
        out = d.outputs['Color']
        if tint:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1; mx.inputs['B'].default_value = (*tint, 1)
            nt.links.new(out, mx.inputs['A']); out = mx.outputs['Result']
        nt.links.new(out, b.inputs['Base Color'])
    r = img('rough', True)
    if r:
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = rough_mult
        nt.links.new(r.outputs['Color'], mt.inputs[0]); nt.links.new(mt.outputs[0], b.inputs['Roughness'])
    n = img('nor', True)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_col(name, col, rough=0.5, metal=0.0, emit=None, trans=0.0, coat=0.0):
    m = bpy.data.materials.new(name); nt, b = nodes(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m

def wallpaper70s():
    """Streifentapete 70er (prozedural) mit Schmutz aus decrepit_wallpaper (Poly Haven, CC0)."""
    m = mat_tex('tapete', 'decrepit_wallpaper', 1.0, 1.0, nstr=0.6); nt, b = nodes(m)
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], cx.inputs['X']); nt.links.new(sep.outputs['Z'], cx.inputs['Y'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 1.0
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 0.0, 1)
    nt.links.new(cx.outputs[0], mp.inputs['Vector']); nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); r = cr.color_ramp
    r.elements[0].position = 0.42; r.elements[0].color = (0.50, 0.33, 0.15, 1)
    r.elements[1].position = 0.58; r.elements[1].color = (0.78, 0.66, 0.44, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 9
    nt.links.new(cx.outputs[0], vo.inputs['Vector'])
    cr2 = nt.nodes.new('ShaderNodeValToRGB'); r2 = cr2.color_ramp
    r2.elements[0].position = 0.16; r2.elements[0].color = (0.40, 0.23, 0.10, 1)
    r2.elements[1].position = 0.20; r2.elements[1].color = (1, 1, 1, 1)
    nt.links.new(vo.outputs['Distance'], cr2.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 0.6
    nt.links.new(cr.outputs['Color'], m1.inputs['A']); nt.links.new(cr2.outputs['Color'], m1.inputs['B'])
    dirt = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name][0]
    br = nt.nodes.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = 0.4
    nt.links.new(dirt.outputs['Color'], br.inputs['Color'])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 0.8
    nt.links.new(m1.outputs['Result'], m2.inputs['A']); nt.links.new(br.outputs['Color'], m2.inputs['B'])
    nt.links.new(m2.outputs['Result'], b.inputs['Base Color'])
    return m

WALLCOL = dict(kalk=(0.86, 0.86, 0.84), salbei=(0.55, 0.62, 0.53), taube=(0.52, 0.57, 0.64))
if P['walls'] == 'old':
    m_wall = wallpaper70s()
else:
    m_wall = mat_tex('farbe', 'painted_plaster_wall', 0.7, 1.1, tint=None, nstr=0.15)
    nt, b = nodes(m_wall)
    for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
    b.inputs['Base Color'].default_value = (*WALLCOL[P['walls']], 1)

m_ceil = (mat_tex('decke_alt', 'white_plaster_02', 0.6, 1.0, tint=None, nstr=0.35) if P['ceil'] == 'old'
          else mat_col('decke_neu', (0.9, 0.9, 0.89), 0.8))
if P['ceil'] == 'old':
    nt_, b_ = nodes(m_ceil)
    src = b_.inputs['Base Color'].links[0].from_socket
    mx_ = nt_.nodes.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.blend_type = 'OVERLAY'
    mx_.inputs['Factor'].default_value = 0.55; mx_.inputs['A'].default_value = (0.86, 0.80, 0.66, 1)
    nt_.links.new(src, mx_.inputs['B']); nt_.links.new(mx_.outputs['Result'], b_.inputs['Base Color'])
m_lino = mat_tex('lino', 'old_linoleum_flooring_01', 0.45, 1.5)
m_oak = mat_tex('eiche', 'oak_wood_planks', 1.0, 0.9, tint=(1.0, 0.93, 0.85))
m_vinyl = mat_tex('vinyl', 'laminate_floor_02', 1.0, 0.9)
m_tile = mat_col('fliese', (0.62, 0.60, 0.57), 0.35, coat=0.2)
m_grout = mat_col('fuge', (0.30, 0.29, 0.28), 0.9)
m_frame_old = mat_tex('rahmen_alt', 'oak_wood_planks', 3.0, 1.0, tint=(0.55, 0.32, 0.17))
m_pvc = mat_col('pvc', (0.88, 0.88, 0.87), 0.3)
m_glass = mat_col('glas', (1, 1, 1), 0.0, trans=1.0)
m_rad_old = mat_col('rippe', (0.80, 0.77, 0.68), 0.45)
m_rad_new = mat_col('flach', (0.92, 0.92, 0.91), 0.25, coat=0.3)
m_base_old = mat_col('leiste_alt', (0.30, 0.18, 0.10), 0.6)
m_base_new = mat_col('leiste_neu', (0.92, 0.92, 0.9), 0.4)
m_bulb = mat_col('birne', (1, 0.9, 0.7), 0.2, emit=((1, 0.82, 0.55), 10))
m_black = mat_col('kabel', (0.02, 0.02, 0.02), 0.6)
m_beige = mat_col('aufputz', (0.78, 0.72, 0.6), 0.5)
m_white = mat_col('schalter', (0.95, 0.95, 0.94), 0.35)
m_spot = mat_col('spot', (0.95, 0.95, 0.95), 0.2, emit=((1, 0.92, 0.8), 3))
m_door = mat_tex('tuer', 'oak_wood_planks', 2.0, 1.0, tint=(0.62, 0.42, 0.25))
# Stil des Altzustands (Vorschau-Varianten): old=70s (Standard) | 80s (vergilbte Raufaser, Teppichboden) | altbau (Kalkputz grau, alte Dielen)
OLD = P.get('old', '70s')
if OLD == '80s':
    if P['walls'] == 'old': m_wall = mat_tex('raufaser', 'beige_wall_001', 1.2, 1.0, tint=(0.95, 0.86, 0.66), nstr=1.2)
    if P['ceil'] == 'old': m_ceil = mat_tex('raufaser_d', 'beige_wall_001', 1.0, 1.0, tint=(0.93, 0.87, 0.72), nstr=1.0)
    m_lino = mat_tex('teppichboden', 'dirty_carpet', 0.8, 1.2, tint=(1.7, 1.45, 1.05))
    m_base_old = mat_col('leiste_pvc', (0.42, 0.33, 0.24), 0.5)
elif OLD == 'altbau':
    if P['walls'] == 'old': m_wall = mat_tex('kalkputz', 'worn_plaster_wall', 0.5, 1.0, tint=(0.88, 0.85, 0.78), nstr=0.8)
    m_lino = mat_tex('dielen_alt', 'old_wood_floor', 0.6, 1.0, tint=(0.75, 0.6, 0.48))

m_steel = mat_col('stahl', (0.7, 0.7, 0.7), 0.3, metal=1.0)

# ---------------------------------------------------------------- Geometrie
def box(name, x0, y0, z0, x1, y1, z1, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    o = bpy.context.object; o.name = name; o.scale = (x1-x0, y1-y0, z1-z0)
    bpy.ops.object.transform_apply(scale=True)
    if mat: o.data.materials.append(mat)
    return o

def uv_cube(o, s=1.0):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=s); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)

def cut(obj, cutter):
    m = obj.modifiers.new('c', 'BOOLEAN'); m.object = cutter; m.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier='c')

# Rohbau: Boden-Unterlage, Decke, Wände mit Fenster- und Türöffnung
sub = box('estrich', 0, 0, -0.06, RX, RY, -0.001, mat_col('estrich', (0.4, 0.4, 0.4), 0.9))
ceil = box('decke', -T, -T, RZ, RX+T, RY+T, RZ+0.1, m_ceil); uv_cube(ceil)
walls = [box('wL', -T, -T, 0, 0, RY+T, RZ), box('wR', RX, -T, 0, RX+T, RY+T, RZ),
         box('wF', -T, -T, 0, RX+T, 0, RZ), box('wB', -T, RY, 0, RX+T, RY+T, RZ)]
c1 = box('c1', WIN['x0'], RY-0.1, WIN['z0'], WIN['x0']+WIN['w'], RY+T+0.1, WIN['z0']+WIN['h']); cut(walls[3], c1); bpy.data.objects.remove(c1)
c2 = box('c2', RX-0.1, DOOR['y0'], 0, RX+T+0.1, DOOR['y0']+DOOR['w'], DOOR['h']); cut(walls[1], c2); bpy.data.objects.remove(c2)
for w in walls:
    w.data.materials.clear(); w.data.materials.append(m_wall)
    for p in w.data.polygons: p.material_index = 0
    uv_cube(w, 1.0)

# Tür (bleibt in allen Zuständen gleich): Zarge + Blatt, angelehnt
y0d, wd, hd = DOOR['y0'], DOOR['w'], DOOR['h']
for a, b2 in [((RX-0.02, y0d-0.07, 0), (RX+0.03, y0d, hd+0.07)), ((RX-0.02, y0d+wd, 0), (RX+0.03, y0d+wd+0.07, hd+0.07)),
              ((RX-0.02, y0d-0.07, hd), (RX+0.03, y0d+wd+0.07, hd+0.07))]:
    box('zarge', *a, *b2, m_door)
blatt = box('blatt', RX+0.02, y0d+0.01, 0.01, RX+0.06, y0d+wd-0.01, hd-0.01, m_door); uv_cube(blatt, 0.5)
box('griff', RX-0.0, y0d+wd-0.12, 1.02, RX+0.02, y0d+wd-0.06, 1.04, m_steel)

# Sockelleisten (gehören zum Boden)
bm = m_base_old if P['floor'] == 'old' else m_base_new
bh = 0.06 if P['floor'] == 'old' else 0.08
for a, b2 in [((0, 0, 0), (0.015, RY, bh)), ((0, RY-0.015, 0), (RX, RY, bh)),
              ((RX-0.015, 0, 0), (RX, y0d-0.07, bh)), ((RX-0.015, y0d+wd+0.07, 0), (RX, RY, bh))]:
    box('leiste', *a, *b2, bm)

# Fenster
x0, w, z0, h = WIN['x0'], WIN['w'], WIN['z0'], WIN['h']
if P['window'] == 'old':
    fy0, fy1, f = RY+0.07, RY+0.14, 0.075
    for a, b2 in [((x0, fy0, z0), (x0+w, fy1, z0+f)), ((x0, fy0, z0+h-f), (x0+w, fy1, z0+h)),
                  ((x0, fy0, z0+f), (x0+f, fy1, z0+h-f)), ((x0+w-f, fy0, z0+f), (x0+w, fy1, z0+h-f)),
                  ((x0+w/2-f/2, fy0, z0+f), (x0+w/2+f/2, fy1, z0+h-f)), ((x0+f, fy0, z0+h*0.7), (x0+w/2-f/2, fy1, z0+h*0.7+f*0.8)), ((x0+w/2+f/2, fy0, z0+h*0.7), (x0+w-f, fy1, z0+h*0.7+f*0.8)),
                  ((x0+w/4-0.012, fy0+0.02, z0+h*0.7), (x0+w/4+0.012, fy1-0.02, z0+h)), ((x0+3*w/4-0.012, fy0+0.02, z0+h*0.7), (x0+3*w/4+0.012, fy1-0.02, z0+h))]:
        o = box('rahmen', *a, *b2, m_frame_old); uv_cube(o, 0.3)
    box('glas', x0, RY+0.105, z0, x0+w, RY+0.11, z0+h, m_glass).visible_shadow = False   # Sonne fällt durchs Glas
    box('bank', x0-0.07, RY-0.05, z0-0.035, x0+w+0.07, RY+0.07, z0, m_frame_old)
else:
    fy0, fy1, f = RY+0.04, RY+0.14, 0.085
    for a, b2 in [((x0, fy0, z0), (x0+w, fy1, z0+f)), ((x0, fy0, z0+h-f), (x0+w, fy1, z0+h)),
                  ((x0, fy0, z0+f), (x0+f, fy1, z0+h-f)), ((x0+w-f, fy0, z0+f), (x0+w, fy1, z0+h-f)),
                  ((x0+w/2-0.05, fy0, z0+f), (x0+w/2+0.05, fy1, z0+h-f))]:
        box('pvc', *a, *b2, m_pvc)
    for xx in (x0+w/2-0.13, x0+w/2+0.09):
        box('olive', xx, fy0-0.03, z0+h*0.48, xx+0.04, fy0, z0+h*0.48+0.13, m_white)
    box('glas', x0, RY+0.09, z0, x0+w, RY+0.095, z0+h, m_glass).visible_shadow = False
    box('bank', x0-0.04, RY-0.06, z0-0.025, x0+w+0.04, RY+0.06, z0, m_white)

# Heizkörper
if P['rad'] == 'old':
    n = 15
    for i in range(n):
        xx = x0+0.12+i*0.084
        box('rippe', xx, RY-0.18, 0.13, xx+0.058, RY-0.06, 0.73, m_rad_old)
    box('rohr', x0+0.05, RY-0.12, 0.10, x0+0.12+n*0.084, RY-0.10, 0.12, m_rad_old)
else:
    box('flach', x0+0.1, RY-0.11, 0.15, x0+w-0.1, RY-0.03, 0.75, m_rad_new)
    for i in range(12):
        zz = 0.18 + i*0.048
        box('profil', x0+0.1, RY-0.115, zz, x0+w-0.1, RY-0.108, zz+0.02, m_rad_new)

# Decke & Licht
SPOTS = []
if P['ceil'] == 'old':
    box('kabel', RX/2-0.004, RY/2-0.004, RZ-0.55, RX/2+0.004, RY/2+0.004, RZ, m_black)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(RX/2, RY/2, RZ-0.6)); bpy.context.object.data.materials.append(m_bulb)
    if P['window'] == 'new': bpy.context.object.visible_glossy = False   # kein Birnen-Reflex im neuen Glas (Decke kann schon neu sein)
else:
    # Einbauspot: weißer Ring, darin Reflektor; leuchtet nur im Abendzustand (live=1), tagsüber kein „weißer Fleck“
    m_ring = mat_col('spotring', (0.93, 0.93, 0.92), 0.3)
    m_refl = mat_col('reflektor', (0.55, 0.55, 0.56), 0.18, metal=0.8)
    m_led = mat_col('led', (1, 0.95, 0.85), 0.2, emit=((1, 0.78, 0.52), 25))
    SPOTS = [(sx, sy) for sx in (RX*0.3, RX*0.7) for sy in (RY*0.28, RY*0.55, RY*0.82)]
    for sx, sy in SPOTS:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.04, depth=0.006, location=(sx, sy, RZ-0.003))
        bpy.context.object.data.materials.append(m_ring)
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.028, depth=0.004, location=(sx, sy, RZ-0.0055))
        bpy.context.object.data.materials.append(m_led if (P.get('live') == '1' and P.get('light', 'tag') == 'abend') else m_refl)

# Elektrik: Steckdosen links an der Wand und neben der Tür, Schalter neben der Tür
plugs = [(0.0, 1.4, 0.30, 'L'), (0.0, 3.6, 0.30, 'L'), (RX, y0d+wd+0.25, 1.05, 'R'), (RX, 3.4, 0.30, 'R')]
for (px, py, pz, side) in plugs:
    s = 1 if side == 'L' else -1
    if P['elec'] == 'old':
        box('dose', px, py-0.045, pz-0.045, px+s*0.045, py+0.045, pz+0.045, m_beige)
        box('kanal', px, py-0.012, pz+0.045, px+s*0.018, py+0.012, RZ if pz > 1 else pz+0.9, m_beige)
    else:
        box('dose', px, py-0.042, pz-0.042, px+s*0.006, py+0.042, pz+0.042, m_white)

# Boden
boards = []
fl = P['floor']
if fl == 'old':
    o = box('lino', 0, 0, -0.001, RX, RY, 0.002, m_lino); uv_cube(o)
elif fl == 'fischgraet':
    pass
elif fl == 'parkett':   # Eiche Fischgrät, Stab für Stab (50 × 8,3 cm), am Raumrand beschnitten; verlegt vom Fenster zur Tür
    import bmesh
    Ls, Ws, gp = 0.5, 0.083, 0.0015
    def clip(poly):
        for ax, lim, keep_lt in ((0, 0, False), (0, RX, True), (1, 0, False), (1, RY, True)):
            out = []
            for i in range(len(poly)):
                A_, B_ = poly[i-1], poly[i]
                ina = (A_[ax] <= lim) if keep_lt else (A_[ax] >= lim); inb = (B_[ax] <= lim) if keep_lt else (B_[ax] >= lim)
                if inb:
                    if not ina: t = (lim-A_[ax])/(B_[ax]-A_[ax]); out.append((A_[0]+t*(B_[0]-A_[0]), A_[1]+t*(B_[1]-A_[1])))
                    out.append(B_)
                elif ina: t = (lim-A_[ax])/(B_[ax]-A_[ax]); out.append((A_[0]+t*(B_[0]-A_[0]), A_[1]+t*(B_[1]-A_[1])))
            poly = out
            if not poly: break
        return poly
    c45 = math.sqrt(0.5)
    rot = lambda x, y: (RX*0.5 + (x - y)*c45, (x + y)*c45 - 1.0)   # Rautenraster um 45° gedreht, Fischgrät-Achse entlang y
    random.seed(7)
    for k in range(-14, 15):            # Ketten (Streifen nebeneinander)
        for t in range(-10, 90):        # Stäbe entlang der Kette
            for kind in (0, 1):
                ox_, oy_ = t*Ws + k*Ls, t*Ws - k*Ls
                if kind == 0: x0_, y0_, x1_, y1_ = ox_, oy_, ox_+Ls-gp, oy_+Ws-gp
                else: x0_, y0_, x1_, y1_ = ox_, oy_+Ws, ox_+Ws-gp, oy_+Ws+Ls-gp
                pts = [rot(x0_, y0_), rot(x1_, y0_), rot(x1_, y1_), rot(x0_, y1_)]
                if max(q[0] for q in pts) < 0 or min(q[0] for q in pts) > RX or max(q[1] for q in pts) < 0 or min(q[1] for q in pts) > RY: continue
                pc = clip(pts)
                if len(pc) < 3: continue
                ar = 0.5*abs(sum(pc[i-1][0]*pc[i][1]-pc[i][0]*pc[i-1][1] for i in range(len(pc))))
                if ar < 0.0015: continue
                me = bpy.data.meshes.new('brett'); bm = bmesh.new()
                vb = [bm.verts.new((q[0], q[1], 0.0)) for q in pc]; vt = [bm.verts.new((q[0], q[1], 0.012)) for q in pc]
                bm.faces.new(vt); bm.faces.new(list(reversed(vb)))
                for i in range(len(pc)): bm.faces.new((vb[i-1], vb[i], vt[i], vt[i-1]))
                uvl = bm.loops.layers.uv.new()
                d = (pts[1][0]-pts[0][0], pts[1][1]-pts[0][1]) if kind == 0 else (pts[3][0]-pts[0][0], pts[3][1]-pts[0][1])
                dl = math.hypot(*d); d = (d[0]/dl, d[1]/dl); n_ = (-d[1], d[0]); uo, vo = random.uniform(0, 3), random.uniform(0, 3)
                for f in bm.faces:
                    for lp in f.loops:
                        x, y = lp.vert.co.x - pts[0][0], lp.vert.co.y - pts[0][1]
                        lp[uvl].uv = ((x*d[0]+y*d[1])*0.5 + uo, (x*n_[0]+y*n_[1])*0.5 + vo)
                bm.to_mesh(me); bm.free()
                o = bpy.data.objects.new('brett', me); sc.collection.objects.link(o); me.materials.append(m_oak)
                cx = sum(q[0] for q in pc)/len(pc); cy = sum(q[1] for q in pc)/len(pc)
                o['order'] = (RY - cy)*1.0 + abs(cx - RX*0.5)*0.25 + random.uniform(0, 0.08)
                boards.append(o)
elif fl == 'vinyl':
    mat = m_vinyl
    bw, gap = (0.22, 0.0015)
    random.seed(7)
    rows = int(math.ceil(RY / bw))
    for r in range(rows):
        y0 = max(0, RY - (r+1)*bw); y1 = min(RY, RY - r*bw - gap)
        x = -random.uniform(0, 1.4)
        while x < RX:
            L = random.uniform(1.2, 2.2); xa, xb = max(0, x), min(RX, x+L-gap)
            if xb - xa > 0.05:
                o = box('brett', xa, y0, 0.0, xb, y1, 0.012, mat)
                me = o.data; uvl = me.uv_layers.new()
                ox, oy = random.uniform(0, 3), random.uniform(0, 3)
                for poly in me.polygons:
                    for li in poly.loop_indices:
                        v = me.vertices[me.loops[li].vertex_index].co
                        uvl.data[li].uv = ((v.x-xa)*0.5+ox, (v.y-y0)*0.5+oy) if abs(poly.normal.z) > 0.5 else (ox, oy)
                o['order'] = r + (xa/RX)*0.9 + random.uniform(0, 0.15)
                boards.append(o)
            x += L
else:  # Fliesen 60x60, Fugen 3 mm
    box('fugenbett', 0, 0, -0.001, RX, RY, 0.004, m_grout)
    t, g = 0.6, 0.003; random.seed(3)
    ny, nx = int(math.ceil(RY/t)), int(math.ceil(RX/t))
    for j in range(ny):
        for i in range(nx):
            xa, xb = i*t+g, min(RX, (i+1)*t-g); ya, yb = max(0, RY-(j+1)*t+g), RY-j*t-g
            if xb-xa < 0.02 or yb-ya < 0.02: continue
            o = box('fliese', xa, ya, 0.0, xb, yb, 0.011, m_tile)
            o['order'] = j + i*0.35 + random.uniform(0, 0.1)
            boards.append(o)
if fl == 'fischgraet':   # Vorschau: Fischgrätparkett als Textur (für die Website später Stab für Stab)
    o = box('fischgraet', 0, 0, -0.001, RX, RY, 0.012, mat_tex('fischgraet', 'herringbone_parquet', 0.5, 1.3, tint=(0.95, 0.85, 0.72))); uv_cube(o)
if boards:
    mx = max(o['order'] for o in boards)
    for o in boards: o['order'] = 0.02 + 0.98*o['order']/mx

# ---------------------------------------------------------------- Einziehen (live=1): Möbel, Abendlicht
LIVE = P.get('live') == '1'
EVE = LIVE and P.get('light', 'tag') == 'abend'
def place(name, loc, rot=0.0, keep=None, scale=1.0):
    """glTF von Poly Haven (CC0) laden, auf Boden stellen, drehen (Grad um Z), verschieben."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{A}models/{name}/{name}.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    if keep:
        for o in [o for o in new if o.type == 'MESH' and not any(k in o.name for k in keep)]:
            new.remove(o); bpy.data.objects.remove(o)
    meshes = [o for o in new if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    z0 = min(p.z for p in pts)
    bpy.ops.object.empty_add(location=(0, 0, 0)); pv = bpy.context.object; pv.name = 'pv_' + name
    for o in new:
        if o.parent is None or o.parent not in new:
            o.parent = pv; o.location = (o.location.x - cx, o.location.y - cy, o.location.z - z0)
    pv.scale = (scale,)*3; pv.rotation_euler = (0, 0, math.radians(rot)); pv.location = loc
    for o in meshes: o['live'] = 1
    return pv

if P.get('props') == '1':   # bewohnte Reste vor der Sanierung: Schrankwand, Schaukelstuhl, Kartons, Leiter, Uhr
    place('vintage_cabinet_01', (0.28, 3.55, 0), rot=-90, scale=0.85)
    place('Rockingchair_01', (2.9, 2.6, 0), rot=150)
    place('cardboard_box_01', (3.9, 4.4, 0), rot=20); place('cardboard_box_01', (3.95, 4.35, 0.34), rot=-15, scale=0.9)
    place('cardboard_box_01', (3.45, 4.6, 0), rot=80)
    place('wooden_ladder_02', (4.35, 3.0, 0), rot=90, scale=0.95)
    place('wall_clock', (3.72, RY-0.01, 1.78), rot=0, scale=0.9)

if LIVE:
    m_brass = mat_col('messing', (0.75, 0.58, 0.32), 0.3, metal=1.0)
    # Teppich (Wolle, hell, leichte Struktur) unter Sofa-Ecke und Couchtisch
    m_rug = mat_tex('teppich', 'wool_boucle', 2.5, 1.0, nstr=1.2)   # nur Struktur der Wolle, Farbe ruhig
    nt_, b_ = nodes(m_rug)
    for l in list(b_.inputs['Base Color'].links): nt_.links.remove(l)
    b_.inputs['Base Color'].default_value = (0.55, 0.49, 0.41, 1)
    rug = box('teppich', 0.95, 2.15, 0.0, 2.95, 4.35, 0.018, m_rug)
    # Sofa an der linken Wand, Blick in den Raum; Kissen drauf
    sofa = place('sofa_03', (0.48, 3.2, 0), rot=-90, scale=0.85)
    if P.get('sofa', 'stoff') == 'stoff':   # heller Leinenbezug statt braunem Leder
        m_sofa = mat_tex('leinen', 'rough_linen', 3.0, 1.0, nstr=0.8)
        nt_, b_ = nodes(m_sofa)
        for l in list(b_.inputs['Base Color'].links): nt_.links.remove(l)
        b_.inputs['Base Color'].default_value = (*{'beige': (0.62, 0.56, 0.47), 'blau': (0.30, 0.40, 0.52)}[P.get('bezug', 'beige')], 1)
        for o in sofa.children_recursive:
            if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(m_sofa)
    place('throw_pillows_01', (0.4, 3.85, 0.37), rot=-90, scale=0.8)
    place('modern_coffee_table_01', (1.85, 3.25, 0.018), rot=0)
    place('ceramic_vase_02', (1.85, 3.0, 0.41), scale=0.8)
    # Sessel rechts vorm Fenster, schräg zum Tisch; Beistelltisch daneben
    place('mid_century_lounge_chair', (3.8, 3.35, 0), rot=-70)
    place('side_table_01', (4.25, 4.15, 0), rot=90, scale=0.85)
    place('potted_plant_02', (4.25, 4.15, 0.47), scale=0.45)
    # Glückskastanie im Topf in der Ecke links hinten
    m_pot = mat_col('topf', (0.86, 0.84, 0.80), 0.55)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.2, depth=0.38, location=(1.12, 4.62, 0.19)); pot = bpy.context.object
    pot.data.materials.append(m_pot); bev = pot.modifiers.new('b', 'BEVEL'); bev.width = 0.01; bev.segments = 3
    place('pachira_aquatica_01', (1.12, 4.62, 0.33), keep=('_c',), scale=1.15)
    # Leinenvorhänge links und rechts vom Fenster (Falten aus Code), Stange darüber
    m_cur = mat_col('vorhang', (0.97, 0.95, 0.90), 0.9)
    nt_, b_ = nodes(m_cur); b_.inputs['Transmission Weight'].default_value = 0.12; b_.inputs['Subsurface Weight'].default_value = 0.1
    for side in (-1, 1):
        cw, ch = 0.42, RZ - 0.12 - 0.02
        xc = (WIN['x0'] - 0.08 - cw/2) if side < 0 else (WIN['x0'] + WIN['w'] + 0.08 + cw/2)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=2, size=1)
        cu = bpy.context.object; cu.scale = (cw, ch, 1); bpy.ops.object.transform_apply(scale=True)
        for v in cu.data.vertices:
            v.co.z = 0.035 * math.sin(v.co.x / cw * math.pi * 7) * (0.7 + 0.3*(0.5 - v.co.y/ch))
        cu.rotation_euler = (math.radians(90), 0, 0); cu.location = (xc, RY - 0.09, 0.02 + ch/2)
        cu.data.materials.append(m_cur); cu.modifiers.new('s', 'SOLIDIFY').thickness = 0.003
        bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.012, depth=WIN['w'] + 1.3, location=(WIN['x0'] + WIN['w']/2, RY - 0.09, RZ - 0.12), rotation=(0, math.radians(90), 0))
    bpy.context.object.data.materials.append(m_brass)
    # Bild über dem Sofa
    # Stehleuchte (aus Code): Fuß, Stange, Stoffschirm, warmes Licht im Schirm
    lx, ly = 0.36, 4.62
    m_shade = mat_col('schirm', (0.96, 0.92, 0.84), 0.8, trans=0.0)
    nt_, b_ = nodes(m_shade); b_.inputs['Subsurface Weight'].default_value = 0.0
    b_.inputs['Emission Color'].default_value = (1, 0.72, 0.42, 1); b_.inputs['Emission Strength'].default_value = 1.6 if EVE else 0
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.15, depth=0.02, location=(lx, ly, 0.01)); bpy.context.object.data.materials.append(m_brass)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.012, depth=1.45, location=(lx, ly, 0.74)); bpy.context.object.data.materials.append(m_brass)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.24, radius2=0.17, depth=0.3, end_fill_type='NOTHING', location=(lx, ly, 1.55))
    sh = bpy.context.object; sh.data.materials.append(m_shade); sh.modifiers.new('s', 'SOLIDIFY').thickness = 0.004
    bpy.ops.object.light_add(type='POINT', location=(lx, ly, 1.52)); ll = bpy.context.object.data
    ll.energy = 60 if EVE else 0; ll.color = (1, 0.66, 0.36); ll.shadow_soft_size = 0.08
    # Spots: echtes Licht nach unten
    for sx, sy in SPOTS:
        bpy.ops.object.light_add(type='SPOT', location=(sx, sy, RZ-0.02)); sp = bpy.context.object.data
        sp.energy = 9 if EVE else 0; sp.color = (1, 0.76, 0.5); sp.spot_size = math.radians(85); sp.spot_blend = 0.6; sp.shadow_soft_size = 0.02

# ---------------------------------------------------------------- Licht
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; env = wn.nodes.new('ShaderNodeTexEnvironment')
if os.path.exists(A+'sky.hdr'): env.image = bpy.data.images.load(A+'sky.hdr')
mp = wn.nodes.new('ShaderNodeMapping'); tc = wn.nodes.new('ShaderNodeTexCoord')
mp.inputs['Rotation'].default_value[2] = math.radians(float(P.get('hdrirot', '120')))
wn.links.new(tc.outputs['Generated'], mp.inputs['Vector']); wn.links.new(mp.outputs['Vector'], env.inputs['Vector'])
wn.links.new(env.outputs['Color'], wn.nodes['Background'].inputs['Color']); wn.nodes['Background'].inputs['Strength'].default_value = 1.8
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(60), 0, math.radians(160)))
sun = bpy.context.object.data; sun.energy = float(P.get('sun', '6.5' if LIVE else '4.5')); sun.angle = math.radians(float(P.get('sunsoft', '3'))); sun.color = (1, 0.94, 0.84)
if EVE:   # Abend, blaue Stunde draußen: Himmel dunkel und kühl, keine Sonne, Licht kommt von Lampen
    wn.nodes['Background'].inputs['Strength'].default_value = float(P.get('sky', '0.35'))
    hs = wn.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 0.8
    mxs = wn.nodes.new('ShaderNodeMix'); mxs.data_type = 'RGBA'; mxs.blend_type = 'MULTIPLY'; mxs.inputs['Factor'].default_value = 1
    mxs.inputs['B'].default_value = (0.55, 0.68, 1.0, 1)
    wn.links.new(env.outputs['Color'], mxs.inputs['A']); wn.links.new(mxs.outputs['Result'], wn.nodes['Background'].inputs['Color'])
    sun.energy = 0
bpy.ops.object.light_add(type='AREA', location=(x0+w/2, RY+0.25, z0+h/2), rotation=(math.radians(-90), 0, 0))
pl = bpy.context.object.data; pl.shape = 'RECTANGLE'; pl.size = w; pl.size_y = h; pl.cycles.is_portal = True
bpy.ops.object.light_add(type='AREA', location=(RX*0.5, 0.35, 2.3), rotation=(math.radians(68), 0, 0))
fill = bpy.context.object; fill.data.energy = 90; fill.data.size = 3.0; fill.visible_camera = False; fill.visible_glossy = False; fill.visible_transmission = False; fill.data.color = (1, 0.97, 0.93)
if EVE: fill.data.energy = float(P.get('fill', '18')); fill.data.color = (1, 0.8, 0.6)

# ---------------------------------------------------------------- Kamera
if P['cam'] == 'portrait':
    loc, tgt, lens = (0.55, 0.45, 1.45), (RX*0.62, RY, 0.9), 17
else:
    loc, tgt, lens = (1.1, 0.25, 1.5), (RX*0.62, RY, 1.0), 17
bpy.ops.object.camera_add(location=loc)
cam = bpy.context.object; sc.camera = cam; cam.data.lens = lens; cam.data.sensor_width = 36
cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.sensor_fit = 'AUTO'

# ---------------------------------------------------------------- Render
sc.render.engine = 'CYCLES'
if P['gpu'] == '1':
    pr = bpy.context.preferences.addons['cycles'].preferences
    for be in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = be; pr.get_devices()
            if any(d.type == be for d in pr.devices): break
        except Exception: pass
    for d in pr.devices: d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU'
else:
    sc.cycles.device = 'CPU'
sc.cycles.samples = int(P['samples']); sc.cycles.use_adaptive_sampling = True; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = int(P['w']), int(P['h']); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(P.get('exp', '1.0'))
sc.render.image_settings.file_format = 'PNG'

if P['mode'] == 'order':
    em = bpy.data.materials.new('ordem'); em.use_nodes = True; n2 = em.node_tree
    n2.nodes.remove(n2.nodes['Principled BSDF'])
    at = n2.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'order'
    es = n2.nodes.new('ShaderNodeEmission'); n2.links.new(at.outputs['Fac'], es.inputs['Color'])
    n2.links.new(es.outputs[0], n2.nodes['Material Output'].inputs['Surface'])
    blk = bpy.data.materials.new('blk'); blk.use_nodes = True; nb = blk.node_tree
    nb.nodes.remove(nb.nodes['Principled BSDF']); eb = nb.nodes.new('ShaderNodeEmission'); eb.inputs['Strength'].default_value = 0
    nb.links.new(eb.outputs[0], nb.nodes['Material Output'].inputs['Surface'])
    ids = set(o.name for o in boards)
    for o in sc.objects:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(em if o.name in ids else blk)
    sc.world = None
    for o in list(sc.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 0
    sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    sc.render.image_settings.color_depth = '16'; sc.render.image_settings.color_mode = 'BW'

if P['mode'] == 'ids':
    CAT = [(('wL', 'wR', 'wF', 'wB'), 1), (('decke', 'kabel', 'Sphere', 'Cylinder'), 2),
           (('lino', 'brett', 'fliese', 'fugenbett', 'leiste'), 3), (('rahmen', 'glas', 'bank', 'pvc', 'olive'), 4),
           (('rippe', 'rohr', 'flach', 'profil'), 5), (('dose', 'kanal'), 6), (('zarge', 'blatt', 'griff'), 7)]
    mats = {}
    def emm(v):
        if v in mats: return mats[v]
        m = bpy.data.materials.new(f'id{v}'); m.use_nodes = True; t = m.node_tree
        t.nodes.remove(t.nodes['Principled BSDF']); e = t.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (v/255, v/255, v/255, 1)
        t.links.new(e.outputs[0], t.nodes['Material Output'].inputs['Surface']); mats[v] = m; return m
    for o in sc.objects:
        if o.type != 'MESH': continue
        v = 0
        for names, c in CAT:
            if o.name.split('.')[0] in names: v = c*30
        o.data.materials.clear(); o.data.materials.append(emm(v))
    sc.world = None
    for o in list(sc.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 0
    sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    sc.render.image_settings.color_mode = 'BW'

sc.render.filepath = P['out']
bpy.ops.render.render(write_still=True)
print('DONE', P['out'])
