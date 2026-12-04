# Treppauf — Stopp 1 «Haustür» (Preview). Blender 4.2, Szene komplett aus Code.
# Aufruf: blender -b -P build.py -- --out /tmp/x --fmt tel|pc --samples 64
import bpy, bmesh, math, sys, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/tmp/treppauf')
ap.add_argument('--fmt', default='tel')
ap.add_argument('--samples', type=int, default=64)
A = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ---------- helpers ----------
def mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    sh = build(nt)
    nt.links.new(sh.outputs[0], out.inputs[0])
    return m

def principled(nt, color, rough=0.5, metal=0.0, **kw):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): p.inputs[k].default_value = v
    return p

def noise_bump(nt, p, scale, strength, detail=8):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return n

def plaster(nt):
    p = principled(nt, (0.36, 0.33, 0.29), 0.85)
    n = noise_bump(nt, p, 140, 0.08)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.26, 0.25, 0.23, 1); ramp.color_ramp.elements[1].color = (0.36, 0.34, 0.30, 1)
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 3
    nt.links.new(n2.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    return p

def stone(nt):
    p = principled(nt, (0.30, 0.27, 0.23), 0.7)
    noise_bump(nt, p, 90, 0.12)
    return p

def wood(nt):
    p = principled(nt, (0.12, 0.05, 0.025), 0.35, **{'Coat Weight': 0.6})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 9; w.inputs['Distortion'].default_value = 2.5; w.inputs['Detail Scale'].default_value = 0.6
    w.bands_direction = 'Z'
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (0.035, 0.05, 0.045, 1); r.color_ramp.elements[1].color = (0.055, 0.075, 0.068, 1)
    nt.links.new(w.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    return p

def brass(nt):
    p = principled(nt, (0.80, 0.56, 0.26), 0.22, 1.0, **{'Anisotropic': 0.6})
    noise_bump(nt, p, 900, 0.008, 2)
    return p

def steel(nt): return principled(nt, (0.6, 0.6, 0.62), 0.35, 1.0)
def darkmetal(nt): return principled(nt, (0.03, 0.03, 0.035), 0.4, 1.0)

def emissive(color, strength):
    def b(nt):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
        return e
    return b

def frosted(nt):
    g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = 0.35; g.inputs['IOR'].default_value = 1.45
    g.inputs['Color'].default_value = (1.0, 0.9, 0.75, 1)
    return g

def paving(nt):
    p = principled(nt, (0.18, 0.17, 0.17), 0.18)  # nass
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 3.2; br.inputs['Mortar Size'].default_value = 0.015
    br.inputs['Color1'].default_value = (0.20, 0.19, 0.19, 1); br.inputs['Color2'].default_value = (0.15, 0.145, 0.145, 1)
    br.inputs['Mortar'].default_value = (0.05, 0.05, 0.05, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], p.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.5
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.015; rr.inputs['To Max'].default_value = 0.25
    nt.links.new(n.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], p.inputs['Roughness'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.3
    nt.links.new(br.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return p

M = {k: mat(k, f) for k, f in dict(plaster=plaster, stone=stone, wood=wood, brass=brass, steel=steel,
     dark=darkmetal, frost=frosted, paving=paving,
     lamp=emissive((1.0, 0.72, 0.42), 18), warm=emissive((1.0, 0.75, 0.5), 3.5),
     label=lambda nt: principled(nt, (0.9, 0.87, 0.8), 0.6),
     ink=lambda nt: principled(nt, (0.04, 0.04, 0.05), 0.5),
     enamel=lambda nt: principled(nt, (0.05, 0.12, 0.35), 0.15, **{'Coat Weight': 1.0}),
     white=lambda nt: principled(nt, (0.92, 0.92, 0.9), 0.2),
     ledred=emissive((1.0, 0.12, 0.08), 6),
     leaf=lambda nt: principled(nt, (0.04, 0.09, 0.03), 0.6)).items()}

def box(name, size, loc, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    o.data.materials.append(M[m]); return o

def cyl(name, r, d, loc, m, rot=(math.pi/2, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(M[m]); return o

def text(s, loc, size, m, rot=(math.pi/2, 0, 0), align='CENTER', extrude=0.0005, font=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object; o.data.body = s; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'
    o.data.extrude = extrude
    o.data.materials.append(M[m]); return o

def boolean_cut(target, cutter):
    md = target.modifiers.new('cut', 'BOOLEAN'); md.object = cutter; md.operation = 'DIFFERENCE'
    cutter.hide_render = True; cutter.display_type = 'WIRE'

# ---------- Fassade (y=0 Wandfläche, Straße bei -y) ----------
W, H = 14, 9
wall = box('wall', (W, 0.6, H), (0, 0.3, H/2 - 0.3), 'plaster')
# Sockel-Rustika: horizontale Fugen im Erdgeschoss
GAPS = [(-1.05, 1.05), (-4.35, -2.85), (2.85, 4.35)]  # Tür, Fenster
def segs(z):
    xs = [-W/2]
    for a, b in GAPS:
        if z > 0.9 or (a, b) == (-1.05, 1.05): xs += [a, b]
    xs.append(W/2); xs = sorted(xs)
    return [(xs[i], xs[i+1]) for i in range(0, len(xs), 2)]
for i in range(9):
    z = 0.25 + i * 0.36
    for j, (a, b) in enumerate(segs(z)):
        box(f'fuge{i}_{j}', (b - a, 0.012, 0.018), ((a + b)/2, -0.002, z), 'ink')
box('sockel', (W, 0.08, 0.5), (0, -0.04, -0.05), 'stone')
# Gesims über EG
box('gesims', (W, 0.22, 0.18), (0, -0.11, 3.55), 'stone', 0.02)
box('gesims2', (W, 0.12, 0.08), (0, -0.06, 3.42), 'stone', 0.01)

# Türöffnung (Rundbogen) — Cutter
DW, DH = 1.5, 2.55
cut = box('cut_door', (DW, 1.2, DH), (0, 0, DH/2 - 0.0), 'stone')
cutA = cyl('cut_arch', DW/2, 1.2, (0, 0, DH), 'stone', rot=(math.pi/2, 0, 0))
boolean_cut(wall, cut); boolean_cut(wall, cutA)
for i in range(9): pass
# Türgewände aus Stein (Rahmen)
fr = box('frame', (DW + 0.36, 0.14, DH + 0.95), (0, -0.07, (DH + 0.95)/2 - 0.0), 'stone', 0.015)
c1 = box('fcut', (DW, 0.5, DH), (0, -0.07, DH/2), 'stone'); c2 = cyl('fcutA', DW/2, 0.5, (0, -0.07, DH), 'stone')
boolean_cut(fr, c1); boolean_cut(fr, c2)
# Schlussstein
ks = box('keystone', (0.22, 0.18, 0.32), (0, -0.12, DH + DW/2 + 0.08), 'stone', 0.01)

# Laibung (Tiefe) + Hausflur dahinter
REC = 0.45
box('reveal_l', (0.06, REC, DH + 0.8), (-DW/2 - 0.03, REC/2, (DH + 0.8)/2), 'plaster')
box('reveal_r', (0.06, REC, DH + 0.8), ( DW/2 + 0.03, REC/2, (DH + 0.8)/2), 'plaster')
# Tür (zweiflügelig) bei y=REC
DY = REC
for side in (-1, 1):
    x0 = side * DW/4
    leaf = box(f'leaf{side}', (DW/2 - 0.01, 0.06, DH - 0.02), (x0, DY, DH/2), 'wood', 0.008)
    # Glasfeld oben (Cutter + Glas)
    gc = box(f'gc{side}', (DW/2 - 0.22, 0.3, 1.15), (x0, DY, 1.75), 'wood'); boolean_cut(leaf, gc)
    box(f'glass{side}', (DW/2 - 0.22, 0.012, 1.15), (x0, DY, 1.75), 'frost')
    # Sprossen
    box(f'spr{side}', (0.03, 0.05, 1.15), (x0, DY - 0.005, 1.75), 'wood')
    # Kassette unten
    box(f'kas{side}', (DW/2 - 0.26, 0.02, 0.75), (x0, DY - 0.035, 0.6), 'wood', 0.01)
    # Griff
    cyl(f'knob{side}', 0.022, 0.06, (side * 0.09, DY - 0.06, 1.08), 'brass')
# Oberlicht im Bogen (Glas)
arch_glass = cyl('archglass', DW/2 - 0.02, 0.012, (0, DY, DH), 'frost')
ag_cut = box('agcut', (DW, 0.3, DW), (0, DY, DH - DW/2), 'wood'); boolean_cut(arch_glass, ag_cut)
box('kaempfer', (DW, 0.08, 0.08), (0, DY - 0.01, DH + 0.0), 'wood')
# Hausflur (warm beleuchtet) hinter der Tür
box('flur_back', (3, 0.1, 4), (0, DY + 3.0, 2), 'plaster')
box('flur_l', (0.1, 3, 4), (-1.2, DY + 1.5, 2), 'plaster'); box('flur_r', (0.1, 3, 4), (1.2, DY + 1.5, 2), 'plaster')
box('flur_ceil', (3, 3, 0.1), (0, DY + 1.5, 3.8), 'plaster')
bpy.ops.object.light_add(type='POINT', location=(0, DY + 1.2, 3.2)); L = bpy.context.object; L.data.energy = 200
L.data.color = (1.0, 0.68, 0.38); L.data.shadow_soft_size = 0.4

# Stufen
for i, (w, d, h) in enumerate([(2.6, 0.95, 0.16), (2.2, 0.62, 0.16)]):
    box(f'step{i}', (w, d, h), (0, -d/2 + REC - 0.02, -0.08 + h/2 + i * h), 'stone', 0.01)

# Kübel mit Buchskugel rechts/links auf dem Gehweg
for side in (-1, 1):
    x = side * 1.75
    cyl(f'pot{side}', 0.22, 0.42, (x, -0.45, 0.13), 'dark', rot=(0, 0, 0))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=0.3, location=(x, -0.45, 0.62))
    bx = bpy.context.object; bx.name = f'buchs{side}'
    dm = bx.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f't{side}', 'CLOUDS'); tx.noise_scale = 0.03; dm.texture = tx; dm.strength = 0.07
    bpy.ops.object.shade_smooth()
    bx.data.materials.append(M['leaf'])
box('mat', (1.0, 0.6, 0.015), (0, REC - 0.4, 0.25), 'ink')
# Wandleuchte links
LX = 1.32
box('lamp_plate', (0.12, 0.03, 0.18), (LX, -0.015, 2.25), 'dark', 0.005)
box('lamp_arm', (0.02, 0.18, 0.02), (LX, -0.11, 2.32), 'dark')
lb = box('lamp_body', (0.16, 0.16, 0.24), (LX, -0.22, 2.20), 'dark', 0.005)
box('lamp_glass', (0.13, 0.13, 0.2), (LX, -0.22, 2.20), 'lamp')
bpy.ops.object.light_add(type='POINT', location=(LX, -0.3, 2.16)); LL = bpy.context.object
LL.data.energy = 220; LL.data.color = (1.0, 0.7, 0.42); LL.data.shadow_soft_size = 0.08

# Hausnummer (Emailschild) links oben
box('nr_plate', (0.26, 0.015, 0.2), (-1.32, -0.01, 2.25), 'enamel', 0.01)
text('17', (-1.32, -0.02, 2.25), 0.14, 'white', extrude=0.001)

# ---------- KLINGELBRETT rechts neben der Tür ----------
KX, KZ = 1.32, 1.42
PW, PH = 0.17, 0.52
box('kb_plate', (PW, 0.015, PH), (KX, -0.008, KZ), 'brass', 0.006)
# Lautsprechergitter
for r in range(4):
    for c in range(5):
        cyl(f'grill{r}{c}', 0.0035, 0.004, (KX - 0.04 + c * 0.02, -0.0165, KZ + PH/2 - 0.05 - r * 0.018), 'dark', verts=12)
# Kameralinse
cyl('cam_ring', 0.013, 0.006, (KX + 0.045, -0.017, KZ + PH/2 - 0.075), 'dark', verts=32)
cyl('cam_lens', 0.007, 0.007, (KX + 0.045, -0.019, KZ + PH/2 - 0.075), 'ink', verts=24)
names = ['Notfall', 'Schaden melden', 'Ich wohne hier', 'Eigentümer', 'Verwaltung wechseln', 'Kontakt', 'Hausverwaltung']
for i, n in enumerate(names):
    z = KZ + PH/2 - 0.135 - i * 0.052
    box(f'lab{i}', (0.105, 0.003, 0.03), (KX - 0.022, -0.0165, z), 'label')
    text(n, (KX - 0.072, -0.0185, z), 0.0115, 'ink', align='LEFT', extrude=0.0001)
    cyl(f'btn_ring{i}', 0.0135, 0.004, (KX + 0.055, -0.017, z), 'steel', verts=32)
    cyl(f'btn{i}', 0.0105, 0.006, (KX + 0.055, -0.019, z), 'ledred' if i == 0 else 'brass', verts=32)

# Briefschlitz in der Tür (rechter Flügel)
box('slot', (0.26, 0.02, 0.05), (DW/4, DY - 0.035, 1.0), 'brass', 0.004)

# EG-Fenster links und rechts (warm beleuchtet)
for side in (-1, 1):
    x = side * 3.6
    wc = box(f'wc{side}', (1.25, 1.2, 2.1), (x, 0, 2.0), 'stone'); boolean_cut(wall, wc)
    box(f'wroom{side}', (1.6, 0.1, 2.6), (x, 1.2, 2.0), 'warm')
    box(f'wglass{side}', (1.2, 0.01, 2.05), (x, 0.25, 2.0), 'frost')
    box(f'wkreuz_v{side}', (0.05, 0.06, 2.05), (x, 0.24, 2.0), 'white'); box(f'wkreuz_h{side}', (1.2, 0.06, 0.05), (x, 0.24, 2.55), 'white')
    box(f'wsill{side}', (1.45, 0.16, 0.06), (x, -0.06, 0.92), 'stone', 0.01)
    box(f'wframe{side}', (1.45, 0.08, 2.3), (x, -0.03, 2.0), 'stone')
    fc = box(f'wfc{side}', (1.25, 0.3, 2.1), (x, -0.03, 2.0), 'stone'); boolean_cut(bpy.data.objects[f'wframe{side}'], fc)
# OG-Fenster
for side in (-1, 0, 1):
    x = side * 3.6 if side else 0
    for zz in (5.0, 7.6):
        wc = box(f'oc{side}{zz}', (1.15, 1.2, 1.9), (x, 0, zz), 'stone'); boolean_cut(wall, wc)
        lit = (side, zz) in [(-1, 5.0), (0, 7.6), (1, 5.0)]
        box(f'oroom{side}{zz}', (1.5, 0.1, 2.4), (x, 1.1, zz), 'warm' if lit else 'ink')
        box(f'oglass{side}{zz}', (1.1, 0.01, 1.85), (x, 0.22, zz), 'frost')
        box(f'osill{side}{zz}', (1.35, 0.14, 0.06), (x, -0.05, zz - 1.0), 'stone', 0.01)

# Gehweg (nass, spiegelnd) + Bordstein + Straße
box('sidewalk', (W, 4.2, 0.1), (0, -2.1, -0.13), 'paving')
box('curb', (W, 0.2, 0.16), (0, -4.25, -0.1), 'stone')
box('street', (W, 6, 0.05), (0, -7.3, -0.2), 'dark')
# Laterne (Gegenlicht) und Straßenlicht
bpy.ops.object.light_add(type='SPOT', location=(4.5, -5.5, 5.5)); SP = bpy.context.object
SP.data.energy = 250; SP.data.color = (1.0, 0.78, 0.55); SP.data.spot_size = 1.2; SP.data.shadow_soft_size = 0.3
SP.rotation_euler = (math.radians(50), 0, math.radians(35))

# Himmel: Blaue Stunde
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes['Background']
sky = wn.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(-4); sky.sun_rotation = math.radians(200)
sky.air_density = 1.4; sky.dust_density = 2.0
wn.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.18
# kühle Fülllicht-Fläche von der Straße (Himmelsreflex)
bpy.ops.object.light_add(type='AREA', location=(0, -9, 4)); AR = bpy.context.object
AR.data.energy = 90; AR.data.size = 12; AR.data.color = (0.45, 0.58, 1.0); AR.rotation_euler = (math.radians(75), 0, 0)

# ---------- Kamera ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; S.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
if A.fmt == 'tel':
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    cam.location = (0.75, -3.9, 1.05); target = Vector((0.4, 0.2, 1.85)); cam.data.lens = 24
    cam.data.dof.focus_distance = 3.9
elif A.fmt == 'telclose':
    S.render.resolution_x, S.render.resolution_y = 720, 1280
    cam.location = (1.12, -0.55, 1.5); target = Vector((1.32, 0.0, 1.45)); cam.data.lens = 30
    cam.data.dof.focus_distance = 0.6; cam.data.dof.aperture_fstop = 2.0
else:
    S.render.resolution_x, S.render.resolution_y = 1600, 900
    cam.location = (1.2, -5.2, 1.25); target = Vector((0.2, 0.2, 2.1)); cam.data.lens = 26
    cam.data.dof.focus_distance = 5.2
d = target - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------- Render ----------
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = A.samples
S.cycles.use_denoising = True; S.cycles.max_bounces = 6
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = 0.0
S.render.image_settings.file_format = 'PNG'
S.use_nodes = True; ct = S.node_tree; ct.nodes.clear()
rl = ct.nodes.new('CompositorNodeRLayers'); gl = ct.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'
gl.quality = 'HIGH'; gl.threshold = 0.9; gl.size = 7; gl.mix = -0.75
lens = ct.nodes.new('CompositorNodeLensdist'); lens.inputs[2].default_value = 0.012
co = ct.nodes.new('CompositorNodeComposite')
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], lens.inputs['Image']); ct.links.new(lens.outputs['Image'], co.inputs['Image'])
S.render.filepath = f'{A.out}_{A.fmt}.png'
bpy.ops.render.render(write_still=True)
print('DONE', S.render.filepath)
