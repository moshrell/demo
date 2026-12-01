"""Spike: Altbau room, old vs new floor + plank order map. Run: python3 scene.py <state> <out> [w h samples]"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

A = '/home/claude/spike/assets/'
state = sys.argv[1] if len(sys.argv) > 1 else 'old'   # old | newfloor
out = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/spike/out_old.png'
W, H, S = (int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (540, 960, 32)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
RX, RY, RZ = 4.6, 5.0, 2.65   # room size (m)
T = 0.25                      # wall thickness
WIN = dict(x0=1.7, w=1.4, z0=0.85, h=1.45)

def mat_tex(name, tex, scale=1.0, rough_mult=1.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    def img(suffix, noncolor=False):
        p = f'{A}{tex}_{suffix}.jpg'
        if not os.path.exists(p): return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p)
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('diff')
    if d:
        if tint:
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*tint, 1)
            nt.links.new(d.outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
        else:
            nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', True)
    if r:
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = rough_mult
        nt.links.new(r.outputs['Color'], mt.inputs[0]); nt.links.new(mt.outputs[0], b.inputs['Roughness'])
    n = img('nor', True)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_col(name, col, rough=0.5, metal=0.0, emit=None, alpha=None, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m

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

# --- materials
m_wall_old = mat_tex('wallpaper', 'decrepit_wallpaper', 1.0, 1.0)
def seventies(m):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
    # stripes along wall + small motif along height
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 1.0
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], cx.inputs['X']); nt.links.new(sep.outputs['Z'], cx.inputs['Y'])
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.2, 0.0, 1)
    nt.links.new(cx.outputs[0], mp.inputs['Vector']); nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    wv.inputs['Distortion'].default_value = 0.0
    mo = nt.nodes.new('ShaderNodeTexVoronoi'); mo.inputs['Scale'].default_value = 9
    nt.links.new(cx.outputs[0], mo.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); r = cr.color_ramp
    r.elements[0].position = 0.45; r.elements[0].color = (0.55, 0.36, 0.16, 1)
    r.elements[1].position = 0.55; r.elements[1].color = (0.80, 0.68, 0.45, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    cr2 = nt.nodes.new('ShaderNodeValToRGB'); r2 = cr2.color_ramp
    r2.elements[0].position = 0.18; r2.elements[0].color = (0.35, 0.20, 0.08, 1)
    r2.elements[1].position = 0.22; r2.elements[1].color = (1, 1, 1, 1)
    nt.links.new(mo.outputs['Distance'], cr2.inputs['Fac'])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 0.7
    nt.links.new(cr.outputs['Color'], m1.inputs['A']); nt.links.new(cr2.outputs['Color'], m1.inputs['B'])
    dirt = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name][0]
    br = nt.nodes.new('ShaderNodeBrightContrast'); br.inputs['Bright'].default_value = 0.35
    nt.links.new(dirt.outputs['Color'], br.inputs['Color'])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 0.85
    nt.links.new(m1.outputs['Result'], m2.inputs['A']); nt.links.new(br.outputs['Color'], m2.inputs['B'])
    nt.links.new(m2.outputs['Result'], b.inputs['Base Color'])
seventies(m_wall_old)
m_ceiling = mat_tex('ceiling', 'white_plaster_02', 0.6, 1.0, tint=(1.0, 0.97, 0.9))
m_lino = mat_tex('lino', 'old_linoleum_flooring_01', 0.45, 1.4)
m_oak = mat_tex('oak', 'oak_wood_planks', 1.0, 0.8)
m_frame = mat_col('oldframe', (0.42, 0.25, 0.13), 0.55)
m_glass = mat_col('glass', (1, 1, 1), 0.0, trans=1.0)
m_rad = mat_col('radiator', (0.86, 0.84, 0.78), 0.35)
m_base = mat_col('baseboard', (0.33, 0.2, 0.11), 0.6)
m_bulb = mat_col('bulb', (1, 0.9, 0.7), 0.2, emit=((1, 0.85, 0.6), 12))
m_cable = mat_col('cable', (0.02, 0.02, 0.02), 0.6)

# --- shell: floor, ceiling, walls (window cut in back wall y=RY)
floor = box('floor', 0, 0, -0.05, RX, RY, 0, m_lino); uv_cube(floor)
ceil = box('ceiling', -T, -T, RZ, RX+T, RY+T, RZ+0.1, m_ceiling); uv_cube(ceil)
walls = [box('wL', -T, -T, 0, 0, RY+T, RZ), box('wR', RX, -T, 0, RX+T, RY+T, RZ),
         box('wF', -T, -T, 0, RX+T, 0, RZ), box('wB', -T, RY, 0, RX+T, RY+T, RZ)]
cut = box('cut', WIN['x0'], RY-0.1, WIN['z0'], WIN['x0']+WIN['w'], RY+T+0.1, WIN['z0']+WIN['h'])
bm = walls[3].modifiers.new('win', 'BOOLEAN'); bm.object = cut; bm.operation = 'DIFFERENCE'
bpy.context.view_layer.objects.active = walls[3]; bpy.ops.object.modifier_apply(modifier='win')
bpy.data.objects.remove(cut)
for w in walls:
    w.data.materials.clear(); w.data.materials.append(m_wall_old)
    for p in w.data.polygons: p.material_index = 0
    uv_cube(w, 1.0)

# baseboards
for (a, b2) in [((0, 0, 0), (0.02, RY, 0.07)), ((RX-0.02, 0, 0), (RX, RY, 0.07)), ((0, RY-0.02, 0), (RX, RY, 0.07))]:
    box('base', *a, *b2, m_base)

# old window: frame + mullion + glass
x0, w, z0, h = WIN['x0'], WIN['w'], WIN['z0'], WIN['h']; fy0, fy1 = RY+0.06, RY+0.13; f = 0.07
for (a, b2) in [((x0, fy0, z0), (x0+w, fy1, z0+f)), ((x0, fy0, z0+h-f), (x0+w, fy1, z0+h)),
                ((x0, fy0, z0), (x0+f, fy1, z0+h)), ((x0+w-f, fy0, z0), (x0+w, fy1, z0+h)),
                ((x0+w/2-f/2, fy0, z0), (x0+w/2+f/2, fy1, z0+h)), ((x0, fy0, z0+h*0.68), (x0+w, fy1, z0+h*0.68+f*0.8))]:
    box('frame', *a, *b2, m_frame)
box('glass', x0, RY+0.095, z0, x0+w, RY+0.1, z0+h, m_glass)
box('sill', x0-0.08, RY-0.06, z0-0.03, x0+w+0.08, RY+0.06, z0, m_frame)

# old rib radiator under window
for i in range(14):
    xx = x0+0.15+i*0.08
    box('rib', xx, RY-0.17, 0.14, xx+0.055, RY-0.06, 0.72, m_rad)
box('radtop', x0+0.15, RY-0.16, 0.69, x0+0.15+14*0.08-0.025, RY-0.07, 0.72, m_rad)

# bare bulb on cable
box('cable', RX/2-0.005, RY/2-0.005, RZ-0.55, RX/2+0.005, RY/2+0.005, RZ, m_cable)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(RX/2, RY/2, RZ-0.6)); bpy.context.object.data.materials.append(m_bulb)

# --- new floor: individual oak boards, order = laying sequence (rows from back wall, wave from left)
boards = []
if state != 'old':
    bw, gap = 0.19, 0.002
    random.seed(7)
    rows = int(math.ceil(RY / bw))
    for r in range(rows):
        y0 = RY - (r+1)*bw; y1 = min(RY, y0+bw-gap); y0 = max(0, y0)
        x = -random.uniform(0, 1.4)
        while x < RX:
            L = random.uniform(1.2, 2.2); xa, xb = max(0, x), min(RX, x+L-gap)
            if xb - xa > 0.05:
                o = box('board', xa, y0, 0.0, xb, y1, 0.012, m_oak)
                # random UV slice of the texture per board
                me = o.data; uvl = me.uv_layers.new()
                ox, oy = random.uniform(0, 3), random.uniform(0, 3)
                for poly in me.polygons:
                    for li in poly.loop_indices:
                        v = me.vertices[me.loops[li].vertex_index].co
                        uvl.data[li].uv = ((v.x - xa)*0.5 + ox, (v.y - y0)*0.5 + oy) if abs(poly.normal.z) > 0.5 else (ox, oy)
                o['order'] = r + (xa / RX) * 0.9 + random.uniform(0, 0.15)
                boards.append(o)
            x += L
    mx = max(o['order'] for o in boards)
    for o in boards: o['order'] = 0.02 + 0.98 * o['order'] / mx
    floor.hide_render = True

# AOV: plank order (0 = not a board)
vl = sc.view_layers[0]
aov = vl.aovs.add(); aov.name = 'order'; aov.type = 'VALUE'
nt = m_oak.node_tree
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'order'
ao = nt.nodes.new('ShaderNodeOutputAOV'); ao.aov_name = 'order'
nt.links.new(at.outputs['Fac'], ao.inputs['Value'])

# --- light: HDRI (Hannover Eilenriede) + sun through window + portal
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(A+'sky.hdr')
mp = wn.nodes.new('ShaderNodeMapping'); tc = wn.nodes.new('ShaderNodeTexCoord')
mp.inputs['Rotation'].default_value[2] = math.radians(200)
wn.links.new(tc.outputs['Generated'], mp.inputs['Vector']); wn.links.new(mp.outputs['Vector'], env.inputs['Vector'])
wn.links.new(env.outputs['Color'], wn.nodes['Background'].inputs['Color']); wn.nodes['Background'].inputs['Strength'].default_value = 1.6
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(58), 0, math.radians(165)))
sun = bpy.context.object.data; sun.energy = 4.0; sun.angle = math.radians(1.5); sun.color = (1, 0.95, 0.86)
bpy.ops.object.light_add(type='AREA', location=(x0+w/2, RY+0.2, z0+h/2), rotation=(math.radians(-90), 0, 0))
pl = bpy.context.object.data; pl.shape = 'RECTANGLE'; pl.size = w; pl.size_y = h; pl.cycles.is_portal = True
# soft fill from camera side (hidden)
bpy.ops.object.light_add(type='AREA', location=(RX*0.5, 0.4, 2.2), rotation=(math.radians(70), 0, 0))
fl = bpy.context.object; fl.data.energy = 60; fl.data.size = 2.5; fl.visible_camera = False; fl.data.color = (1, 0.97, 0.92)

# --- camera: front-left corner looking at window wall
bpy.ops.object.camera_add(location=(0.55, 0.45, 1.45))
cam = bpy.context.object; sc.camera = cam; cam.data.lens = 17; cam.data.sensor_width = 36
tgt = Vector((RX*0.62, RY, 0.9)); d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# --- render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = S
sc.cycles.use_adaptive_sampling = True; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.9

if state == 'order':
    blk = bpy.data.materials.new('blk'); blk.use_nodes = True; nb = blk.node_tree
    nb.nodes.remove(nb.nodes['Principled BSDF']); eb = nb.nodes.new('ShaderNodeEmission'); eb.inputs['Strength'].default_value = 0
    nb.links.new(eb.outputs[0], nb.nodes['Material Output'].inputs['Surface'])
    sc.cycles.max_bounces = 0
    em = bpy.data.materials.new('ordem'); em.use_nodes = True; n2 = em.node_tree
    n2.nodes.remove(n2.nodes['Principled BSDF'])
    at2 = n2.nodes.new('ShaderNodeAttribute'); at2.attribute_type = 'OBJECT'; at2.attribute_name = 'order'
    es = n2.nodes.new('ShaderNodeEmission'); n2.links.new(at2.outputs['Fac'], es.inputs['Color'])
    n2.links.new(es.outputs[0], n2.nodes['Material Output'].inputs['Surface'])
    for o in sc.objects:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(em if o.name.startswith('board') else blk)
    sc.world = None
    for o in list(sc.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
    sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    sc.render.image_settings.color_depth = '16'; sc.render.image_settings.color_mode = 'BW'
sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('DONE', out)
