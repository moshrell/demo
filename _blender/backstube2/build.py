"""Backstube Morgenrot, Tagesfilm 2 (ohne Menschen): Ofen -> Theke, ein Tag als Stillleben mit echten Brot-Scans.
~/bpy/bin/python build.py out=/tmp/x w=360 h=450 spp=16 frames=0-159:20 cam=tel | cam=pc
Ablauf und Zeiten: zeit.py (Bild -> Minute), Gegenstände: TIMELINE unten. Assets: python3 fetch_assets.py"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import filmkit as fk
from zeit import N, minute, curve, ease

A = fk.args(out='out', w=360, h=450, spp=16, frames='all', gpu=0, cam='tel')
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(HERE, 'assets')
sc = fk.reset(5)
R = random.Random(11)
TEL = A.cam == 'tel'


# ---------- Material ----------
def tex(name, tint=(1, 1, 1), scale=1.0, bump=0.6, rough=1.0, metal=0, sat=1.0, val=1.0, kind='box', nor=True):
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new; p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    L(tc.outputs['Object'], mp.inputs[0])
    def im(s, col):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{AS}/tex/{name}_{s}.jpg', check_existing=True)
        if not col: t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = 0.15; L(mp.outputs[0], t.inputs[0]); return t
    d = im('diff', True); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    L(d.outputs[0], hs.inputs['Color']); L(hs.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L(mx.outputs[2], p.inputs['Base Color'])
    r = im('rough', False); ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = rough; L(r.outputs[0], ml.inputs[0]); L(ml.outputs[0], p.inputs['Roughness'])
    if nor:
        n = im('nor', False); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = bump; L(n.outputs[0], nm.inputs[1]); L(nm.outputs[0], p.inputs['Normal'])
    m['mix'] = mx.name
    return m


plaster = tex('white_plaster_rough_01', (1.0, 0.90, 0.78), 0.9, 0.7, sat=.6)
brick = tex('red_brick_03', (1.0, 0.80, 0.62), 1.15, 1.0, sat=0.75, val=1.15)
oak = tex('oak_veneer_01', (1.0, 0.86, 0.68), 0.9, 0.35, 0.75)
wood = tex('wood_table_worn', (0.95, 0.80, 0.62), 1.1, 0.8, 0.9)
linen = tex('rough_linen', (0.98, 0.94, 0.86), 5.0, 0.9, sat=0.4, val=1.5)
kraft = fk.material('kraft', (0.47, 0.29, 0.15), 0.8)
black = fk.material('black', (0.012, 0.012, 0.013), 0.4, 0.5)
brass = fk.material('brass', (0.65, 0.42, 0.17), 0.25, 1.0)
soot = fk.material('soot', (0.03, 0.018, 0.012), 0.95)
white = fk.material('porz', (0.82, 0.78, 0.71), 0.16)
gurke = fk.material('gurke', (0.42, 0.55, 0.17), 0.3, Subsurface_Weight=0.3)
gschale = fk.material('gschale', (0.035, 0.12, 0.02), 0.35)
kresse = fk.material('kresse', (0.10, 0.27, 0.03), 0.5)
suppe = fk.material('suppe', (0.72, 0.23, 0.025), 0.18, Subsurface_Weight=0.2)
sahne = fk.material('sahne', (0.9, 0.84, 0.7), 0.25)
kaffee = fk.material('kaffee', (0.045, 0.016, 0.006), 0.05)
butter = fk.material('butter', (0.88, 0.67, 0.24), 0.35, Subsurface_Weight=0.4)
konfi = fk.material('konfi', (0.32, 0.008, 0.012), 0.08, Transmission_Weight=0.25)


def emis(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s; m['e'] = e.name; return m


def eset(m, col=None, s=None):
    e = m.node_tree.nodes[m['e']]
    if col is not None: e.inputs[0].default_value = (*col, 1)
    if s is not None: e.inputs[1].default_value = s


# ---------- Brot-Scans: Teig -> Kruste über Objekt-Eigenschaft „back“ (0 roh, 1 gebacken) ----------
BREAD = {}


def scan(i):
    k = f'3DBread{i:03d}'
    if k in BREAD: return BREAD[k]
    q = 'LQ-2K' if i == 13 else 'SQ-1K'; b = f'{AS}/bread/{k}/{k}_{q}-JPG'
    bpy.ops.wm.obj_import(filepath=b + '.obj'); o = bpy.context.selected_objects[0]
    me = o.data; me.transform(o.matrix_world); bpy.data.objects.remove(o)
    lo = [min(v.co[a] for v in me.vertices) for a in range(3)]; hi = [max(v.co[a] for v in me.vertices) for a in range(3)]
    me.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; p = nt.nodes['Principled BSDF']
    c = nt.nodes.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(b + '_Color.jpg')
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(b + '_NormalGL.jpg'); n.image.colorspace_settings.name = 'Non-Color'
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'back'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.18; hs.inputs['Value'].default_value = 0.92; L(c.outputs[0], hs.inputs['Color'])
    # Teig: heller, glatter; die Kruste kommt zuerst auf den Kanten (hell/dunkel des Scans steuert die Reihenfolge)
    bw = nt.nodes.new('ShaderNodeRGBToBW'); L(c.outputs[0], bw.inputs[0])
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; L(at.outputs['Fac'], mr.inputs[0]); mr.inputs[1].default_value = 1.7
    sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'MULTIPLY'; L(bw.outputs[0], sb.inputs[0]); sb.inputs[1].default_value = -0.7; L(sb.outputs[0], mr.inputs[2])
    cl = nt.nodes.new('ShaderNodeClamp'); L(mr.outputs[0], cl.inputs[0])
    te = nt.nodes.new('ShaderNodeMix'); te.data_type = 'RGBA'; te.inputs[0].default_value = 0.22; te.inputs[6].default_value = (0.80, 0.66, 0.44, 1); L(c.outputs[0], te.inputs[7])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(cl.outputs[0], mx.inputs[0]); L(te.outputs[2], mx.inputs[6]); L(hs.outputs[0], mx.inputs[7]); L(mx.outputs[2], p.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); L(n.outputs[0], nm.inputs[1])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY_ADD'; L(at.outputs['Fac'], st.inputs[0]); st.inputs[1].default_value = 0.8; st.inputs[2].default_value = 0.3; L(st.outputs[0], nm.inputs[0]); L(nm.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.62; p.inputs['Subsurface Weight'].default_value = 0.08; p.inputs['Subsurface Scale'].default_value = 0.01
    me.materials.clear(); me.materials.append(m); BREAD[k] = me
    return me


def link(o): sc.collection.objects.link(o); return o


def brot(i, loc, s=1.0, rot=0.0, tilt=0.0, roll=0.0, back=1.0):
    o = link(bpy.data.objects.new('brot', scan(i))); o.location = loc; o.scale = (s,) * 3; o.rotation_euler = (tilt, roll, rot); o['back'] = float(back); return o


PH = {}


def ph(n, part=None):
    """Poly-Haven-Modell: Teile als Netze (Fuß auf 0)"""
    if n not in PH:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/ph/{n}/{n}.gltf'); PH[n] = {}
        for o in set(bpy.data.objects) - old:
            if o.type == 'MESH':
                me = o.data; mw = o.matrix_world.copy(); mw.translation = (0, 0, 0); me.transform(mw)
                z = min(v.co.z for v in me.vertices); me.transform(Matrix.Translation((0, 0, -z))); PH[n][o.name] = me
            bpy.data.objects.remove(o)
    return PH[n][part] if part else next(iter(PH[n].values()))


def put(me, loc, rot=0.0, s=1.0, mat=None):
    if mat: me = me.copy(); me.materials.clear(); me.materials.append(mat)
    o = link(bpy.data.objects.new('ph', me)); o.location = loc; o.rotation_euler.z = rot; o.scale = (s,) * 3; return o


def mesh(name, v, f, mat, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))


def lathe(prof, loc, mat, seg=64):
    v, f = [], []; n = len(prof)
    for k in range(seg):
        a = 2 * math.pi * k / seg; v += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for k in range(seg):
        for j in range(n - 1): a, b = k * n + j, ((k + 1) % seg) * n + j; f.append((a, b, b + 1, a + 1))
    o = mesh('lathe', v, f, mat, True); o.location = loc; return o


def tube(p, q, r, mat):
    p, q = Vector(p), Vector(q); d = q - p; o = lathe([(0, 0), (r, 0), (r, d.length), (0, d.length)], p, mat, 12); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o


# ---------- Raum: Theke z=0, Wand bei y=WY ----------
WY = 1.12
OX, OW, OZ, OH = (-0.22, 0.40, 0.03, 0.44)          # Ofenmaul: Mitte, halbe Breite, Boden, Höhe
WIN = [(0.50, 1.10), (1.32, 1.92)]                  # Fenster x0..x1
WZ0, WZ1 = 0.02, 0.92


def cutwall(x0, x1, z0, z1, y0, y1, mat, holes):
    w = fk.box('wand', (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat)
    for (a, b, za, zb) in holes:
        cm, r = (a + b) / 2, (b - a) / 2
        pts = [(a, za), (b, za)] + [(cm + r * math.cos(math.pi * k / 40), zb + (r * math.sin(math.pi * k / 40))) for k in range(41)]
        n = len(pts); v = [(x, y0 - 0.1, z) for x, z in pts] + [(x, y1 + 0.1, z) for x, z in pts]
        f = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        c = mesh('cut', v, f, mat); bpy.context.view_layer.update()
        md = w.modifiers.new('b', 'BOOLEAN'); md.object = c; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; c.hide_render = True
    return w


cutwall(-0.86, 0.40, -1.2, 0.98, WY - 0.05, WY + 0.32, brick, [(OX - OW, OX + OW, OZ, OZ + OH - OW * 0.55)] if False else [])
bpy.data.objects.remove(bpy.data.objects['wand'])


def flat_arch(cx, w, z0, h, k=48):
    """Ofenbogen: gerade Seiten bis 45 % Höhe, darüber Ellipse"""
    zs = z0 + h * 0.42
    return [(cx - w, z0), (cx + w, z0)] + [(cx + w * math.cos(math.pi * i / k), zs + (z0 + h - zs) * math.sin(math.pi * i / k)) for i in range(k + 1)]


def boolean(w, pts, y0, y1):
    n = len(pts); v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    c = mesh('cut', v, f, soot); md = w.modifiers.new('b', 'BOOLEAN'); md.object = c; md.solver = 'EXACT'; c.hide_render = True; return c


CUTS = []
ofen = fk.box('ofen', (1.24, 0.55, 2.3), (OX, WY + 0.215, 0.0), brick)
CUTS.append(boolean(ofen, flat_arch(OX, OW, OZ, OH), WY - 0.2, WY + 0.8))
wand = fk.box('wandP', (6.4, 0.16, 3.4), (0.3, WY + 0.13, 0.5), plaster)
CUTS.append(boolean(wand, [(OX - 0.6, -1.5), (OX + 0.6, -1.5), (OX + 0.6, 1.1), (OX - 0.6, 1.1)], WY - 0.2, WY + 0.6))
for a, b in WIN:
    r = (b - a) / 2; CUTS.append(boolean(wand, [(a, WZ0), (b, WZ0)] + [((a + b) / 2 + r * math.cos(math.pi * k / 40), WZ1 + r * math.sin(math.pi * k / 40)) for k in range(41)], WY - 0.3, WY + 0.6))
# Gewölbe innen, Bogensteine, Ofenbrett
gew = flat_arch(OX, OW + 0.10, OZ, OH + 0.07); n = len(gew)
mesh('gewoelbe', [(x, WY + 0.30, z) for x, z in gew] + [(x, WY + 1.15, z) for x, z in gew], [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(1, n)] + [tuple(range(n, 2 * n))], brick)
fk.box('boden', (1.1, 1.4, 0.05), (OX, WY + 0.55, OZ - 0.026), tex('white_plaster_rough_01', (0.42, 0.30, 0.22), 1.6, 1.0))
zs = OZ + OH * 0.42; hh = OH * 0.58
for k in range(17):
    a = math.pi * (k + 0.5) / 17; b = fk.box('stein', (0.105, 0.09, 0.062), (OX + (OW + 0.055) * math.cos(a), WY - 0.075, zs + (hh + 0.055) * math.sin(a)), brick, 0.007)
    b.rotation_euler.y = -math.atan2(math.sin(a) / (hh + .05), math.cos(a) / (OW + .05)); b.rotation_euler.x = R.uniform(-.02, .02)
for s in (-1, 1):
    for k in range(3): fk.box('stein', (0.105, 0.09, 0.056), (OX + s * (OW + 0.055), WY - 0.075, OZ + 0.03 + k * 0.061), brick, 0.007)
fk.box('sims', (1.06, 0.2, 0.05), (OX, WY - 0.09, OZ - 0.03), tex('wood_table_worn', (0.55, 0.42, 0.32), 1.0), 0.006)
glut = emis('glut', (1.0, 0.13, 0.008), 5)
for k in range(130):
    x = R.uniform(-1, 1) * OW * 0.95; y = WY + R.uniform(0.86, 1.08); o = lathe([(0, -.5), (.4, -.38), (.52, 0), (.36, .4), (0, .5)], (OX + x, y, OZ + 0.012 + R.random() * 0.045), glut if R.random() < 0.55 else soot, 7)
    s = R.uniform(.025, .06); o.scale = (s, s * .8, s * .6); o.rotation_euler = (R.random() * 3, R.random() * 3, R.random() * 3)
# Fenster: Rahmen, Sprossen
for a, b in WIN:
    cm, r = (a + b) / 2, (b - a) / 2; y = WY + 0.12
    pts = [(a, WZ0), (a, WZ1)] + [(cm - r * math.cos(math.pi * k / 28), WZ1 + r * math.sin(math.pi * k / 28)) for k in range(29)] + [(b, WZ1), (b, WZ0), (a, WZ0)]
    for p, q in zip(pts, pts[1:]):
        if p != q: tube((p[0], y, p[1]), (q[0], y, q[1]), 0.017, black)
    for z in (0.32, 0.62, WZ1): tube((a, y, z), (b, y, z), 0.009, black)
    tube((cm, y, WZ0), (cm, y, WZ1 + r), 0.011, black)
    fk.box('fbank', (b - a + 0.1, 0.24, 0.035), (cm, WY + 0.02, WZ0 - 0.018), oak, 0.006)
# draußen: Himmel, Häuser, Lichter (unscharf)
himmel = bpy.data.materials.new('himmel'); himmel.use_nodes = True; nt = himmel.node_tree; nt.nodes.clear()
hc = nt.nodes.new('ShaderNodeTexCoord'); hs_ = nt.nodes.new('ShaderNodeSeparateXYZ'); hr = nt.nodes.new('ShaderNodeValToRGB'); he = nt.nodes.new('ShaderNodeEmission'); ho = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(hc.outputs['Generated'], hs_.inputs[0]); nt.links.new(hs_.outputs['Z'], hr.inputs[0]); nt.links.new(hr.outputs[0], he.inputs[0]); nt.links.new(he.outputs[0], ho.inputs[0])
hr.color_ramp.elements[0].position = 0.42; hr.color_ramp.elements[1].position = 0.75
hi = fk.box('himmel', (44, 0.1, 24), (4, 19, 2), himmel); hi.visible_shadow = False; hi.visible_diffuse = False
baum = [emis(f'baum{i}', c, .5) for i, c in enumerate(((.16, .20, .07), (.24, .25, .09), (.34, .27, .10), (.12, .15, .07)))]
flicht = emis('flicht', (1.0, 0.58, 0.22), 3)
import bmesh
def kugelnetz(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); me = bpy.data.meshes.new('k'); bm.to_mesh(me); bm.free(); return me
KN = kugelnetz(3); KNM = []
for m in baum: q = KN.copy(); q.materials.append(m); KNM.append(q)
KL = kugelnetz(2); KL.materials.append(flicht)
for k in range(460):   # Allee hinter der Scheibe, liegt in der Unschärfe
    o = link(bpy.data.objects.new('baum', R.choice(KNM))); s = R.uniform(.16, .52); o.location = (R.uniform(-4, 16), R.uniform(12, 15), -3.2 + 3.6 * R.random() ** .75); o.scale = (s, s, s * .8); o.visible_shadow = False; o.visible_diffuse = False
for k in range(46):
    o = link(bpy.data.objects.new('baum', KNM[k % 2 * 3])); s = R.uniform(1.2, 2.0); o.location = (-6 + k * .5, 17.2, -3.2 + R.uniform(-.3, .4)); o.scale = (s, .4, s * 1.15); o.visible_shadow = False; o.visible_diffuse = False
LICHTER = []
for k in range(34):
    o = link(bpy.data.objects.new('licht', KL)); o.location = (R.uniform(-3, 13), R.uniform(9, 11), R.uniform(-1.9, .5)); o.scale = (R.uniform(.035, .07),) * 3; o.visible_shadow = False; o.visible_diffuse = False; LICHTER.append(o)
# Theke
fk.box('theke', (4.6, 1.42, 0.06), (0.2, 0.30, -0.03), oak, 0.008); fk.box('front', (4.5, 0.04, 1.2), (0.2, -0.36, -0.67), wood)
# Mehl auf der Theke: Schleier, verschwindet nach dem Öffnen
mehl = bpy.data.materials.new('mehl'); mehl.use_nodes = True; nt = mehl.node_tree; L = nt.links.new; p = nt.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (0.86, 0.8, 0.7, 1); p.inputs['Roughness'].default_value = 1
no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 4.2; no.inputs['Distortion'].default_value = .6; no.inputs['Detail'].default_value = 14; no.inputs['Roughness'].default_value = 0.82; tc = nt.nodes.new('ShaderNodeTexCoord'); L(tc.outputs['Object'], no.inputs[0])
gr = nt.nodes.new('ShaderNodeVectorMath'); gr.operation = 'LENGTH'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.55, 1.0, 1); L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], gr.inputs[0])
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'menge'
m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'SUBTRACT'; L(no.outputs[0], m1.inputs[0]); L(gr.outputs['Value'], m1.inputs[1])
m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'ADD'; L(m1.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = -0.27
m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L(m2.outputs[0], m3.inputs[0]); m3.inputs[1].default_value = 5.0; m3.use_clamp = True
m4 = nt.nodes.new('ShaderNodeMath'); m4.operation = 'MULTIPLY'; L(m3.outputs[0], m4.inputs[0]); L(at.outputs['Fac'], m4.inputs[1]); L(m4.outputs[0], p.inputs['Alpha'])
MEHL = mesh('mehl', [(-1.1, -0.36, 0), (1.1, -0.36, 0), (1.1, 0.6, 0), (-1.1, 0.6, 0)], [(0, 1, 2, 3)], mehl); MEHL.location = (0, 0, 0.0008); MEHL['menge'] = 1.0

# ---------- Lampen ----------
kugel = emis('kugel', (1.0, 0.66, 0.34), 3)
LAMP = []
for x, y, z in ((-0.70, 0.62, 0.80), (0.40, 0.70, 0.80), (1.22, 0.62, 0.80)):
    o = lathe([(0.075 * math.sin(math.pi * k / 24), -0.075 * math.cos(math.pi * k / 24)) for k in range(25)], (x, y, z), kugel); o.visible_shadow = False
    tube((x, y, z + 0.075), (x, y, 2.4), 0.003, black); lathe([(0, .07), (.018, .07), (.018, .1), (0, .1)], (x, y, z), brass, 20)
    l = bpy.data.lights.new('l', 'POINT'); l.shadow_soft_size = 0.075; l.color = (1.0, 0.70, 0.40); lo = link(bpy.data.objects.new('l', l)); lo.location = (x, y, z); LAMP.append(l)


def area(name, loc, target, size, col):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.color = col; o = link(bpy.data.objects.new(name, l)); fk.aim(o, loc, target); o.visible_camera = False; return l, o


OFENL, oo = area('ofenlicht', (OX, WY + 0.92, OZ + 0.20), (OX, 0, 0.12), (0.6, 0.22), (1.0, 0.40, 0.11)); oo.visible_glossy = False
OFENG, og = area('ofengew', (OX, WY + 0.55, OZ + OH + 0.03), (OX, WY + 0.45, 0), (0.5, 0.5), (1.0, 0.46, 0.16)); og.visible_glossy = False
FUELL, of = area('fuell', (-0.7, -1.9, 1.7), (0, 0.4, 0.1), (2.4, 1.6), (1, 1, 1)); of.visible_glossy = False
OBEN, ob = area('oben', (0.2, 0.1, 2.4), (0.1, 0.35, 0), (2.6, 1.6), (1, 1, 1))
ABEND, oa = area('abend', (-0.55, -0.75, 0.95), (0.02, 0.02, 0.12), (0.5, 0.4), (1.0, 0.72, 0.44)); oa.visible_glossy = False
FENL = []
for a, b in WIN: l, o = area('fen', ((a + b) / 2, WY + 0.3, 0.75), ((a + b) / 2 - 0.35, 0.1, 0.0), (0.6, 1.1), (1, 1, 1)); o.visible_glossy = False; FENL.append(l)
SUN = bpy.data.lights.new('sun', 'SUN'); SUN.angle = math.radians(1.1); SO = link(bpy.data.objects.new('sun', SUN))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; WBG = w.node_tree.nodes['Background']

# ---------- Gegenstände mit Auftritt: (Objekte, von, bis). Jeder poppt einzeln auf, nichts wird überblendet ----------
TL = []


def on(objs, a, b, d=5):
    """Objekte ab Minute a sichtbar, ab b weg; d = Dauer des Auftritts in Minuten"""
    for o in objs if isinstance(objs, (list, tuple)) else [objs]: TL.append((o, a, b, d, o.location.copy(), o.scale.copy()))


H = lambda h, m=0: h * 60 + m
NIE = H(24)
# 1) im Ofen: drei Laibe gehen auf und bräunen
LAIBE = [brot(6, (OX - 0.175, WY + 0.17, OZ), 2.45, 0.4), brot(3, (OX + 0.165, WY + 0.22, OZ), 1.10, 1.9), brot(6, (OX + 0.0, WY + 0.55, OZ), 2.4, 2.6)]
for k, o in enumerate(LAIBE): o['ofen'] = 1; on(o, 0, H(5, 58) + k * 5, 4)
# zweiter Schub am Nachmittag
for k, o in enumerate([brot(3, (OX - 0.16, WY + 0.26, OZ), 0.95, 1.4), brot(3, (OX + 0.19, WY + 0.3, OZ), 0.95, 1.8)]): on(o, H(13, 20) + k * 4, H(15, 50) + k * 4)
# 2) Teiglinge auf Leinen, vorne
tuch = []
gx, gy = 44, 26; v = []; f = []
for j in range(gy):
    for i in range(gx):
        x, y = (i / (gx - 1) - .5) * .56, (j / (gy - 1) - .5) * .30
        v.append((x + .006 * math.sin(y * 31), y + .005 * math.sin(x * 23), .004 + .010 * max(0, math.sin(x * 34 + 1.2)) ** 3 + .003 * math.sin(y * 40 + x * 9)))
for j in range(gy - 1):
    for i in range(gx - 1): a = j * gx + i; f.append((a, a + 1, a + gx + 1, a + gx))
TUCH = mesh('tuch', v, f, linen, True); TUCH.location = (0.06, -0.06, 0.0); TUCH.rotation_euler.z = 0.12; on(TUCH, 0, H(6, 26))
for k, (i, x, y, r) in enumerate(((7, -0.10, -0.05, 1.5), (7, 0.055, -0.02, 1.6), (7, 0.21, 0.0, 1.45))):
    on(brot(i, (x, y, 0.012), 1.18, r, back=0.0), 0, H(6, 4) + k * 6)
# 3) Holzkiste mit Brötchen (links), leert sich über den Tag
KX, KY = -0.355, 0.43


kholz = tex('wood_table_worn', (1.25, 1.02, 0.78), 1.4, 0.8, 0.9, val=1.35)


def kiste(x, y, bx, by, hz, rot=0):
    ps = [((bx, by, .012), (0, 0, .006)), ((bx, .012, hz), (0, -by / 2, hz / 2)), ((bx, .012, hz), (0, by / 2, hz / 2)), ((.012, by, hz), (-bx / 2, 0, hz / 2)), ((.012, by, hz), (bx / 2, 0, hz / 2))]
    for s, l in ps: on(fk.box('k', s, (x + l[0], y + l[1], l[2] + .001), kholz, .002), H(5, 24), NIE, 6)


kiste(KX, KY, 0.52, 0.34, 0.075)
art = [2, 13, 10, 7, 1, 4, 2, 13, 9, 7, 10, 2, 5, 1, 13, 7, 2, 10, 4]
pos = [(-.19 + .125 * (k % 4), -.105 + .105 * (k // 4), .012) for k in range(12)] + [(-.13 + .125 * (k % 3), -.05 + .105 * (k // 3), .058) for k in range(6)] + [(-.02, 0, .10)]
S = {10: 1.55, 9: .86, 5: .92}
for k, (dx, dy, dz) in enumerate(pos):
    o = brot(art[k], (KX + dx + R.uniform(-.008, .008), KY + dy + R.uniform(-.008, .008), dz), S.get(art[k], 1.0), R.uniform(0, 6.28), R.uniform(-.12, .12), R.uniform(-.12, .12))
    weg = [H(17, 50), H(17, 20), H(16, 30), H(17, 35), H(15, 40), H(14, 50), H(16, 50), H(13, 30), H(12, 40), H(15, 0), H(12, 10), H(13, 0), H(10, 30), H(9, 40), H(11, 20), H(9, 10), H(8, 40), H(11, 40), H(8, 10)][k]
    on(o, H(5, 52) + k * 2.6, weg)
# 4) rechts hinten: Brett mit Laiben, Stangen
BX, BY = 0.35, 0.50
on(put(ph('wooden_cutting_board'), (BX, BY, 0), 0.1, 1.12), H(5, 32), NIE, 6)
on(brot(6, (BX - .10, BY + .0, .046), 2.05, .4), H(6, 2), H(12, 20)); on(brot(3, (BX + .12, BY - .02, .046), .98, 1.9), H(6, 8), H(16, 20)); on(brot(6, (BX + .02, BY + .02, .150), 1.9, 2.2, .05), H(6, 14), H(10, 0))
on(brot(3, (BX - .10, BY + .0, .046), .98, 1.3), H(16, 10), H(17, 40))
for k in range(4): on(brot(11, (0.80 + k * .075, 0.52 + .02 * (k % 2), .0), 1.9, 1.5 + .06 * k), H(6, 16) + 3 * k, (H(17, 10), H(15, 20), H(12, 50), H(10, 20))[k])


# 5) Frühstück 8:00
def teller(x, y, r=.105, mat=white): return lathe([(0, .004), (r * .62, .004), (r * .72, .008), (r, .018), (r * 1.005, .0195), (r * .99, .0205), (r * .70, .0115), (r * .6, .008), (0, .008)], (x, y, 0), mat)


t0, t1 = H(7, 16), H(10, 6)
fr = [teller(-.09, -.03, .125), put(ph('croissant'), (-.10, -.035, .011), .5, .96), put(ph('tea_set_01', 'tea_set_01_saucer_circular_03'), (.165, -.03, 0), 0, 1.0), put(ph('tea_set_01', 'tea_set_01_cup_small_01'), (.165, -.03, .008), -.5, 1.0)]
kf = lathe([(0, 0), (.040, 0)], (.165, -.03, .062), kaffee); fr.append(kf)
fr += [lathe([(0, 0), (.026, 0), (.034, .006), (.036, .03), (.033, .03), (.031, .008), (0, .006)], (.035, -.135, 0), white), lathe([(0, .0), (.030, .0), (.022, .006), (0, .008)], (.035, -.135, .021), konfi), fk.box('butter', (.036, .026, .018), (-.035, .055, .021), butter, .003), brot(7, (-.29, -.02, 0), 1.0, .9), brot(13, (.31, .07, 0), 1.0, 2.2)]
for k, o in enumerate(fr): on(o, t0 + k * 3.2, t1 + (len(fr) - k) * 2.4)
# 6) Mittag 11:00: belegtes Brot (Scan-Scheiben), Suppe
SCH = json.load(open(os.path.join(HERE, 'scheiben.json')))


def scheibe(kind, i, w, th, loc, rot, rand):
    k = {'brot': '005', 'kaese': '004'}[kind]; pts = SCH[kind][i]; xs, ys = [q[0] for q in pts], [q[1] for q in pts]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; s = w / (max(xs) - min(xs)); n = len(pts)
    v = [((q[0] - cx) * s, (q[1] - cy) * s, th) for q in pts] + [((q[0] - cx) * s, (q[1] - cy) * s, 0) for q in pts]
    a = sum(v[j][0] * v[(j + 1) % n][1] - v[(j + 1) % n][0] * v[j][1] for j in range(n)); top = tuple(range(n)) if a > 0 else tuple(range(n))[::-1]
    f = [top] + [(j, j + n, (j + 1) % n + n, (j + 1) % n) for j in range(n)]
    b = f'{AS}/bread/FoodCrossSectionSet{k}/FoodCrossSectionSet{k}_1K-JPG'
    m = bpy.data.materials.get('sch' + kind)
    if not m:
        m = bpy.data.materials.new('sch' + kind); m.use_nodes = True; nt = m.node_tree; c = nt.nodes.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(b + '_Color.jpg'); nt.links.new(c.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
        nn = nt.nodes.new('ShaderNodeTexImage'); nn.image = bpy.data.images.load(b + '_NormalGL.jpg'); nn.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nn.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = .75 if kind == 'brot' else .4; nt.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .15; nt.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .01
    o = mesh('sch', v, f, m); o.data.materials.append(rand); uv = o.data.uv_layers.new()
    for p in o.data.polygons:
        p.material_index = 0 if p.index == 0 else 1
        for li, vi in zip(p.loop_indices, p.vertices): uv.data[li].uv = pts[vi % n]
    o.location = loc; o.rotation_euler = rot; return o


rinde = fk.material('rinde', (0.36, 0.17, 0.055), .8); krand = fk.material('krand', (0.80, 0.56, 0.18), .4, Subsurface_Weight=.3)
t0, t1 = H(10, 22), H(13, 36); sx, sy = -.13, -.045
mi = [teller(sx, sy, .135), scheibe('brot', 0, .150, .014, (sx - .01, sy, .012), (0, 0, .25), rinde), scheibe('kaese', 0, .066, .004, (sx - .045, sy - .004, .027), (.03, 0, .42), krand), scheibe('kaese', 1, .066, .004, (sx + .022, sy + .012, .0285), (0, .05, .12), krand)]
for k in range(6):
    x, y = sx - .055 + .023 * k, sy + .004 + .012 * math.sin(k * 2.1); g = lathe([(0, 0), (.0165, 0), (.0165, .003), (0, .003)], (x, y, .034 + .0012 * k), gurke, 28); g.rotation_euler = (R.uniform(-.1, .1), -.16, 0)
    g2 = lathe([(.0165, -.0002), (.0178, .0003), (.0178, .0028), (.0165, .0032)], (x, y, .034 + .0012 * k), gschale, 28); g2.rotation_euler = g.rotation_euler; mi += [g, g2]
kv, kf_ = [], []
for k in range(90):
    x, y = R.gauss(0, .022), R.gauss(0, .012); z = R.uniform(.004, .016); a = R.uniform(0, 6.28); s = R.uniform(.0028, .0045); i = len(kv); c, d = math.cos(a) * s, math.sin(a) * s
    kv += [(x, y, z), (x + c - d * .5, y + d + c * .5, z + .001), (x + 2 * c, y + 2 * d, z), (x + c + d * .5, y + d - c * .5, z + .001)]; kf_.append((i, i + 1, i + 2, i + 3))
KR = mesh('kresse', kv, kf_, kresse); KR.location = (sx + .002, sy, .036); mi.append(KR)
bx, by = .18, .0
mi += [put(ph('wooden_bowl_01'), (bx, by, 0), .3, .62), lathe([(0, .0), (.078, .0)], (bx, by, .040), suppe)]
sv = [(math.cos(a) * r, math.sin(a) * r, 0) for a, r in ((k * .5, .006 + .0019 * k) for k in range(26))]
for p, q in zip(sv, sv[1:]): mi.append(tube((bx + p[0], by + p[1], .0405), (bx + q[0], by + q[1], .0405), .0019, sahne))
K2_ = put(KR.data, (bx + .01, by + .005, .036), 1.0, .8); mi += [K2_, brot(4, (.335, -.06, 0), .95, 2.0)]
dt = 24 / len(mi)
for k, o in enumerate(mi): on(o, t0 + k * dt, t1 + (len(mi) - k) * dt)
# 7) Kuchen 15:00
t0, t1 = H(14, 2), H(17, 0); cx_, cy_ = -.115, .02
ku = [lathe([(0, 0), (.062, 0), (.060, .006), (.016, .016), (.012, .05), (.018, .076), (.12, .084), (.135, .090), (.136, .095), (.128, .096), (0, .094)], (cx_, cy_, 0), white, 96), put(ph('carrot_cake'), (cx_, cy_, .095), .4, .98), teller(.175, -.03, .145), put(ph('strawberry_chocolate_cake'), (.175, -.03, .011), 1.1, .92), put(ph('tea_set_01', 'tea_set_01_saucer_circular_04'), (.02, -.19, 0), 0, .8), put(ph('tea_set_01', 'tea_set_01_cup_small_02'), (.02, -.19, .006), .7, .8), lathe([(0, 0), (.032, 0)], (.02, -.19, .050), kaffee)]
for k, o in enumerate(ku): on(o, t0 + k * 5, t1 + (len(ku) - k) * 3)
# 8) Tüte für morgen 18:30


def tuete(x, y, bx, by, h, rot):
    v, f = [], []; nx, nz = 60, 40; per = 2 * (bx + by); rr = random.Random(3); ph_ = [rr.uniform(0, 6.28) for _ in range(12)]
    for j in range(nz + 1):
        z = j / nz
        for i in range(nx):
            s = i / nx * per
            if s < bx: p = (-bx / 2 + s, -by / 2); nrm = (0, -1); u = s / bx
            elif s < bx + by: p = (bx / 2, -by / 2 + s - bx); nrm = (1, 0); u = (s - bx) / by
            elif s < 2 * bx + by: p = (bx / 2 - (s - bx - by), by / 2); nrm = (0, 1); u = (s - bx - by) / bx
            else: p = (-bx / 2, by / 2 - (s - 2 * bx - by)); nrm = (-1, 0); u = (s - 2 * bx - by) / by
            e = math.sin(math.pi * u); q = .0022 * e * (math.sin(z * 9 + ph_[0] + u * 7) + math.sin(z * 15 - u * 11 + ph_[1]) * .6) + .0035 * e * abs(math.sin(z * 4 + u * 9 + ph_[2])) + .012 * e * math.sin(z * 2.6)
            if nrm[0]: q -= .018 * e * z            # Seitenfalte
            zz = h * z + (.0035 * (1 if i % 2 else -1) if j == nz else 0) + .006 * z * math.sin(s * 25 + 1)
            v.append((p[0] + nrm[0] * q, p[1] + nrm[1] * q, zz))
    for j in range(nz):
        for i in range(nx): a = j * nx + i; b = j * nx + (i + 1) % nx; f.append((a, b, b + nx, a + nx))
    o = mesh('tuete', v, f, kraft, True); o.location = (x, y, 0); o.rotation_euler.z = rot; so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0008; return o


TX, TY = .02, .02; t0 = H(17, 22)
TU = tuete(TX, TY, .20, .125, .235, .18)
tu = [TU, brot(11, (TX - .036, TY - .012, .200), 1.5, .18, 0, -1.575), brot(11, (TX + .006, TY + .026, .182), 1.5, .18, .04, -1.60), brot(6, (TX + .056, TY + .022, .190), .78, 1.2, .1, .2), brot(2, (TX + .044, TY - .016, .222), .64, .3, .35), brot(13, (TX - .19, TY - .06, 0), 1.0, .8), brot(2, (TX + .19, TY - .05, 0), 1.0, .2)]
for k, o in enumerate(tu): on(o, t0 + (0 if k == 0 else 6 + k * 5), NIE)

# Papier: Knitter-Relief
nt = kraft.node_tree; no = nt.nodes.new('ShaderNodeTexVoronoi'); no.feature = 'SMOOTH_F1'; no.inputs['Scale'].default_value = 34; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .003; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], no.inputs[0]); nt.links.new(no.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])

# ---------- Kamera ----------
cam = fk.camera(sc, (0, -2, 1), (0, 0, 0), 50); cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 3.2 if TEL else 3.6
if TEL: K0, K1, K2, LENS = ((-0.21, 0.02, 0.335), (OX, 1.35, 0.13)), ((-0.02, -1.18, 0.665), (0.0, 0.34, 0.115)), ((0.03, -1.08, 0.60), (0.01, 0.34, 0.110)), (37, 49)
else: K0, K1, K2, LENS = ((-0.40, -0.12, 0.36), (-0.56, 1.35, 0.20)), ((-0.02, -1.40, 0.64), (-0.02, 0.36, 0.125)), ((0.05, -1.29, 0.585), (0.0, 0.36, 0.12)), (32, 40)

if A.cam == 'tuete':   # Standbild für den Bestellblock: Tüte nah, 1:1
    K0, K1, K2, LENS = ((.0, -.95, .36), (.02, .3, .10)), ((.0, -.95, .36), (.02, .3, .10)), ((.0, -.95, .36), (.02, .3, .10)), (55, 55)


def mixv(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


SKYLO = [(H(4, 30), (.02, .05, .16)), (H(5, 40), (.07, .10, .24)), (H(6, 30), (1.0, .45, .24)), (H(7, 30), (1.5, 1.05, .72)), (H(11), (1.7, 1.75, 1.8)), (H(15), (1.7, 1.55, 1.3)), (H(17), (1.35, .62, .30)), (H(18), (.30, .20, .34)), (H(18, 30), (.05, .10, .28))]
SKYHI = [(H(4, 30), (.004, .010, .045)), (H(5, 40), (.015, .035, .13)), (H(6, 30), (.16, .20, .42)), (H(7, 30), (.60, .72, 1.0)), (H(11), (.75, 1.05, 1.6)), (H(15), (.8, .95, 1.25)), (H(17), (.40, .36, .55)), (H(18), (.05, .08, .24)), (H(18, 30), (.010, .028, .12))]
TAG = [(H(4, 30), .0), (H(5, 45), .02), (H(6, 30), .16), (H(8), .62), (H(11), 1.0), (H(15), .85), (H(17), .30), (H(18), .06), (H(18, 30), .02)]
LAMPE = [(H(4, 30), .10), (H(5, 30), .16), (H(5, 50), 1.0), (H(7), .7), (H(8, 30), .12), (H(15, 30), .10), (H(17), .8), (H(18, 30), 1.05)]
OFEN = [(H(4, 30), 1.0), (H(6), .8), (H(7), .42), (H(9), .22), (H(13), .22), (H(14), .6), (H(15, 30), .5), (H(17), .3), (H(18, 30), .38)]
SONNE = [(H(6, 30), .0), (H(7, 10), .55), (H(8), 1.0), (H(11), 1.15), (H(15), 1.1), (H(16, 45), .8), (H(17, 25), .0)]
SONNEF = [(H(6, 30), (1, .42, .18)), (H(8), (1, .70, .42)), (H(11), (1, .92, .78)), (H(15), (1, .80, .55)), (H(17, 20), (1, .42, .17))]
AZ = [(H(6, 30), 20), (H(8), 29), (H(11), 41), (H(15), 52), (H(17, 30), 63)]
EL = [(H(6, 30), 13), (H(8), 22), (H(11), 34), (H(15), 27), (H(17, 30), 12)]


def pose(fr):
    t = minute(fr)
    # Kamera: aus dem Ofen zur Theke, dann kaum merklich näher
    tag = curve(t, TAG); z = ease((t - H(5, 12)) / (H(6, 12) - H(5, 12))); q = ease((t - H(6, 12)) / (H(18, 30) - H(6, 12)))
    nah = max(0, 1 - (t - H(4, 30)) / 42) * 0.0
    loc = mixv(mixv(K0[0], K1[0], z), K2[0], q); tar = mixv(mixv(K0[1], K1[1], z), K2[1], q)
    anf = ease((t - H(4, 30)) / 45); loc = mixv((loc[0], loc[1] + .16 * (1 - anf), loc[2] - .03 * (1 - anf)), loc, min(1, anf + z))
    fk.aim(cam, loc, tar); cam.data.lens = LENS[0] + (LENS[1] - LENS[0]) * z
    if A.cam == 'pc': cam.data.shift_x = .115 * z
    sc.view_settings.exposure = .35 + .30 * tag
    foc = mixv((OX, WY + .22, .1), (0, .06, .05), z); cam.data.dof.focus_distance = (Vector(foc) - Vector(loc)).length
    # Licht
    la, of_, so = curve(t, LAMPE), curve(t, OFEN), curve(t, SONNE)  #, curve(t, LAMPE), curve(t, OFEN), curve(t, SONNE)
    hr.color_ramp.elements[0].color = (*curve(t, SKYLO), 1); hr.color_ramp.elements[1].color = (*curve(t, SKYHI), 1)
    lo_, hi_ = curve(t, SKYLO), curve(t, SKYHI); mid = tuple((a + b) / 2 for a, b in zip(lo_, hi_)); mm = max(mid) + 1e-6; tone = tuple(c / mm for c in mid)
    for l in FENL: l.color = tone; l.energy = 30 * mm
    warm = mixv((.75, .82, 1.0), (1, .93, .82), min(1, tag * 2))
    FUELL.color = warm; FUELL.energy = 1.6 + 36 * tag; OBEN.color = warm; OBEN.energy = .6 + 17 * tag
    WBG.inputs[0].default_value = (*mixv((.35, .5, 1), (1, .95, .88), min(1, tag * 3)), 1); WBG.inputs[1].default_value = .012 + .10 * tag
    for l in LAMP: l.energy = 6.0 * la
    ABEND.energy = 5.5 * curve(t, [(H(5, 0), 0), (H(5, 50), 1), (H(8), .25), (H(9), 0), (H(16), 0), (H(17, 30), 1), (H(18, 30), 1.25)])
    eset(kugel, s=.25 + 5.5 * la)
    fl = 1 + .05 * math.sin(fr * 1.7) + .04 * math.sin(fr * 2.9 + 1)
    OFENL.energy = 16 * of_ * fl; OFENG.energy = 4.2 * of_ * fl; eset(glut, s=.5 + 3.0 * of_ * fl)
    for hm in baum: eset(hm, s=.02 + 1.5 * tag)
    for o in LICHTER: o.hide_render = tag > .19
    eset(flicht, s=max(0, 26 * (1 - tag * 5)))
    SUN.energy = 5.2 * so; SUN.color = curve(t, SONNEF); a, e = math.radians(curve(t, AZ)), math.radians(curve(t, EL))
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); SO.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    MEHL['menge'] = float(curve(t, [(H(4, 30), 1), (H(6), 1), (H(7, 5), .0), (H(18, 30), 0)])); MEHL.hide_render = MEHL['menge'] < .01
    # Backen: aufgehen, aufreißen, bräunen
    for k, o in enumerate(LAIBE): o['back'] = ease((t - H(4, 38) - k * 5) / 55)
    for o, a, b, dd, l0, s0 in TL:
        u = 1.0 if a <= 0 else (t - a) / dd; w_ = (b - t) / dd
        k = min(u, w_)
        if k <= 0.02: o.hide_render = True; continue
        o.hide_render = False; k = min(1, k); s = 1 + 1.9 * (k - 1) ** 3 + .9 * (k - 1) ** 2 if k < 1 else 1   # kleiner Überschwung
        bk = o.get('back', 1.0) if o.get('ofen') else 1.0; g = .80 + .20 * bk
        o.scale = (s0.x * s * g, s0.y * s * g, s0.z * s * (.55 + .45 * bk if o.get('ofen') else 1)); o.location = l0 + Vector((0, 0, .035 * (1 - k) if u < w_ else 0))
        o.update_tag()


fk.setup(sc, A, look='AgX - Medium High Contrast', exposure=0.35, bounces=6)
fk.glow(sc, .25, 1.2, .35)
bpy.context.view_layer.update(); fk.bake_modifiers()
for c in CUTS + [o for o in bpy.data.objects if o.name.startswith('cut')]:
    try: bpy.data.objects.remove(c)
    except ReferenceError: pass
fk.check_images()
fk.render(sc, A, N, pose)
