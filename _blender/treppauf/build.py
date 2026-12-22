# Treppauf — Stopp 1 «Haustür»: Altbau-Fassade (Gründerzeit), blaue Stunde, nasse Straße.
# Blender 5.0.1, alles aus Code. Aufruf (filmkit, Skill blender-film):
#   python build.py out=/tmp/tp/tel w=360 h=640 spp=8 cam=tel frames=0-336:12
# 401 Bilder; zeit.json sagt, welcher Blender-Zeitpunkt (0..336) zu Bild i gehört: gleichmäßige Bildänderung, Stopps exakt.
# Hotspots der Stopps + Bildnummern: <out>/stops.json
import bpy, bmesh, math, sys, os, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filmkit as fk

A = fk.args(out='out', w=360, h=640, spp=8, frames='all', gpu=0, cam='tel')
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ================= Materialien =================
def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')

def P(nt, col, rough=0.5, metal=0.0, **kw):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): p.inputs[k].default_value = v
    return p

def tex_noise(nt, scale, detail=6, coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coord], n.inputs['Vector']); return n

def bump(nt, p, height_out, strength):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    nt.links.new(height_out, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])

def ramp(nt, fac_out, c0, c1):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(fac_out, r.inputs['Fac']); return r

M = {}
def surface(name, c0, c1, rough, bscale, bstr, cscale=2.5):
    m, nt, o = newmat(name); p = P(nt, c0, rough)
    n = tex_noise(nt, cscale, 4); r = ramp(nt, n.outputs['Fac'], c0, c1); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    b = tex_noise(nt, bscale, 10); bump(nt, p, b.outputs['Fac'], bstr)
    nt.links.new(p.outputs[0], o.inputs[0]); M[name] = m

surface('putz',  (0.34, 0.29, 0.23), (0.43, 0.37, 0.29), 0.88, 160, 0.06)
surface('stuck', (0.62, 0.58, 0.51), (0.70, 0.66, 0.58), 0.75, 220, 0.04)
surface('sand',  (0.36, 0.31, 0.25), (0.46, 0.40, 0.32), 0.8, 70, 0.12, 6)
surface('nachbarA', (0.30, 0.33, 0.34), (0.36, 0.39, 0.40), 0.88, 160, 0.06)
surface('nachbarB', (0.40, 0.25, 0.20), (0.47, 0.30, 0.24), 0.88, 160, 0.06)

def simple(name, col, rough=0.5, metal=0.0, **kw):
    m, nt, o = newmat(name); p = P(nt, col, rough, metal, **kw); nt.links.new(p.outputs[0], o.inputs[0]); M[name] = m
simple('lack', (0.025, 0.06, 0.05), 0.28, **{'Coat Weight': 0.8, 'Coat Roughness': 0.15})
simple('fenster', (0.85, 0.84, 0.80), 0.35)
simple('eisen', (0.02, 0.02, 0.022), 0.45, 0.8)
simple('messing', (0.83, 0.58, 0.27), 0.2, 1.0, **{'Anisotropic': 0.5})
simple('label', (0.90, 0.88, 0.82), 0.6); simple('tinte', (0.03, 0.03, 0.035), 0.5)
simple('email', (0.04, 0.10, 0.32), 0.12, **{'Coat Weight': 1.0}); simple('weiss', (0.92, 0.92, 0.9), 0.25)
simple('schiefer', (0.05, 0.055, 0.065), 0.55); simple('asphalt', (0.03, 0.03, 0.032), 0.12)
simple('blatt', (0.035, 0.08, 0.03), 0.6)

def glass(name, tint=(1, 1, 1), rough=0.02):
    m, nt, o = newmat(name)
    g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = rough; g.inputs['Color'].default_value = (*tint, 1)
    nt.links.new(g.outputs[0], o.inputs[0]); M[name] = m
glass('glas'); glass('milch', (1.0, 0.92, 0.8), 0.3)

def emit(name, col, strength, grad=False):
    m, nt, o = newmat(name)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    if grad:
        tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.9, 0.9, 0.9)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.08; mr.inputs['To Max'].default_value = strength
        nt.links.new(gr.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], e.inputs['Strength'])
    nt.links.new(e.outputs[0], o.inputs[0]); M[name] = m
emit('raum_warm', (1.0, 0.64, 0.33), 14, True); emit('raum_kalt', (0.75, 0.82, 1.0), 2.5, True)
emit('raum_tv', (0.5, 0.65, 1.0), 7, True); emit('raum_dunkel', (0.15, 0.17, 0.25), 0.25)
emit('decke_warm', (1.0, 0.62, 0.32), 0.95); emit('decke_kalt', (0.72, 0.8, 1.0), 0.35); emit('decke_tv', (0.35, 0.5, 1.0), 0.45); emit('decke_aus', (0.10, 0.12, 0.2), 0.12)
emit('zlampe', (1.0, 0.74, 0.45), 5)
emit('lampe', (1.0, 0.70, 0.40), 25); emit('led_rot', (1.0, 0.10, 0.06), 8)

m, nt, o = newmat('pflaster'); p = P(nt, (0.12, 0.115, 0.11), 0.2)
tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
br.inputs['Scale'].default_value = 2.6; br.inputs['Mortar Size'].default_value = 0.012; br.offset = 0.5
br.inputs['Color1'].default_value = (0.13, 0.125, 0.12, 1); br.inputs['Color2'].default_value = (0.09, 0.088, 0.085, 1)
br.inputs['Mortar'].default_value = (0.03, 0.03, 0.03, 1)
nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], p.inputs['Base Color'])
n = tex_noise(nt, 0.9, 3); mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.6
mr.inputs['To Min'].default_value = 0.01; mr.inputs['To Max'].default_value = 0.35
nt.links.new(n.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
bump(nt, p, br.outputs['Fac'], 0.25); nt.links.new(p.outputs[0], o.inputs[0]); M['pflaster'] = m

# ================= Geometrie-Helfer =================
def box(name, size, loc, mat, bevel=0.0, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    o.data.materials.append(M[mat]); return o

def cyl(name, r, d, loc, mat, rot=(math.pi/2, 0, 0), verts=40):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(M[mat]); return o

def txt(s, loc, size, mat, align='CENTER', rot=(math.pi/2, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object; o.data.body = s; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'
    o.data.extrude = 0.0003; o.data.materials.append(M[mat]); return o

CUTTERS = []
def cutter(size, loc):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True); CUTTERS.append(o); return o
def cutter_cyl(r, d, loc):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=(math.pi/2, 0, 0), vertices=48)
    CUTTERS.append(bpy.context.object)

def apply_cuts(target):
    if not CUTTERS: return
    bpy.ops.object.select_all(action='DESELECT')
    for c in CUTTERS: c.select_set(True)
    bpy.context.view_layer.objects.active = CUTTERS[0]; bpy.ops.object.join()
    cj = bpy.context.object
    md = target.modifiers.new('cut', 'BOOLEAN'); md.object = cj; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True
    cj.hide_render = True; cj.hide_viewport = True
    CUTTERS.clear()

def profile(name, x, w, z, mat, depth=0.0, steps=((0.10, 0.06), (0.16, 0.05), (0.22, 0.08), (0.14, 0.04))):
    zz = z
    for i, (proj, h) in enumerate(steps):
        box(f'{name}{i}', (w, proj, h), (x, -proj/2 + 0.001 - depth, zz + h/2), mat, 0.008); zz += h
    return zz

# ================= Haupthaus =================
W = 13.0
EG, OG = 3.9, 3.35
Z1 = EG; Z2 = EG + OG; Z3 = EG + 2*OG; ZT = EG + 3*OG
AX = [-5.0, -2.5, 0.0, 2.5, 5.0]
ROOF = ZT + 0.9

wall = box('wand', (W, 0.7, ROOF + 0.3), (0, 0.35, (ROOF + 0.3)/2 - 0.3), 'putz')

DW, DH = 1.6, 2.7
WW, WH = 1.25, 2.2
WZ = 1.05
rows = 9; rh = (EG - 0.45) / rows
def forbidden(z0, z1):
    iv = []
    for ax in AX:
        if ax == 0: ow, bot, top = DW + 0.62, -1, DH + DW/2 + 0.3
        else: ow, bot, top = WW + 0.34, WZ - 0.12, WZ + WH + 0.24
        if z1 > bot and z0 < top: iv.append((ax - ow/2, ax + ow/2))
    return sorted(iv)
for r in range(rows):
    z0 = 0.45 + r * rh
    bad = forbidden(z0, z0 + rh)
    off = 0.0 if r % 2 == 0 else 0.45
    x = -W/2 - off; k = 0
    while x < W/2:
        bw = 0.9 + random.uniform(-0.05, 0.05)
        segs = [(max(x, -W/2), min(x + bw, W/2))]
        for a, b in bad:
            ns = []
            for (u, v) in segs:
                if v <= a or u >= b: ns.append((u, v))
                else:
                    if u < a: ns.append((u, a))
                    if v > b: ns.append((b, v))
            segs = ns
        for (u, v) in segs:
            if v - u > 0.12:
                box(f'q{r}_{k}', (v - u - 0.025, 0.05 + random.uniform(0, 0.012), rh - 0.025), ((u + v)/2, -0.025, z0 + rh/2), 'sand', 0.012); k += 1
        x += bw
box('sockel', (W, 0.12, 0.5), (0, -0.06, -0.03), 'sand', 0.01)
profile('gesims_eg', 0, W, EG - 0.05, 'stuck')

cutter((DW, 2, DH), (0, 0, DH/2)); cutter_cyl(DW/2, 2, (0, 0, DH))
REC = 0.5
for s in (-1, 1):
    box(f'pil{s}', (0.28, 0.12, DH), (s * (DW/2 + 0.14), -0.06, DH/2), 'stuck', 0.01)
    box(f'pilkap{s}', (0.36, 0.16, 0.1), (s * (DW/2 + 0.14), -0.08, DH + 0.02), 'stuck', 0.01)
bpy.ops.mesh.primitive_torus_add(major_radius=DW/2 + 0.14, minor_radius=0.1, major_segments=64, minor_segments=8,
                                 location=(0, -0.05, DH), rotation=(math.pi/2, 0, 0))
arc = bpy.context.object; arc.name = 'bogen'; arc.data.materials.append(M['stuck']); arc.scale = (1, 1, 0.7)
ac = box('arc_cut', (3, 1, 1.5), (0, -0.05, DH - 0.75), 'stuck')
md = arc.modifiers.new('c', 'BOOLEAN'); md.object = ac; md.operation = 'DIFFERENCE'; ac.hide_render = True; ac.hide_viewport = True
box('schluss', (0.24, 0.2, 0.36), (0, -0.1, DH + DW/2 + 0.1), 'stuck', 0.015)
for s in (-1, 1):
    box(f'laib{s}', (0.04, REC - 0.03, DH), (s * (DW/2 - 0.02), REC/2 + 0.015, DH/2), 'putz')   # nur bis zum Bogenansatz, sonst schwarze Zacken neben dem Bogen
_pre_door = set(bpy.data.objects.keys())
for s in (-1, 1):
    x0 = s * DW/4
    box(f'fl{s}', (DW/2 - 0.012, 0.07, DH), (x0, REC, DH/2), 'lack', 0.006)
    lf = bpy.context.object
    gcut = box(f'flgc{s}', (DW/2 - 0.26, 0.4, 1.05), (x0, REC, 1.85), 'milch')
    md = lf.modifiers.new('g', 'BOOLEAN'); md.object = gcut; md.operation = 'DIFFERENCE'; gcut.hide_render = True; gcut.hide_viewport = True
    box(f'flg{s}', (DW/2 - 0.26, 0.012, 1.05), (x0, REC - 0.03, 1.85), 'milch')
    for dz in (-0.55, 0.55):
        box(f'flr{s}{dz}', (DW/2 - 0.2, 0.04, 0.035), (x0, REC - 0.045, 1.85 + dz), 'lack', 0.005)
    for dx in (-(DW/4 - 0.115), (DW/4 - 0.115)):
        box(f'flrv{s}{dx}', (0.035, 0.04, 1.14), (x0 + dx, REC - 0.045, 1.85), 'lack', 0.005)
    box(f'flsp{s}', (0.025, 0.035, 1.05), (x0, REC - 0.045, 1.85), 'lack')
    for zc in (0.45, 0.95):
        box(f'kas{s}{zc}', (DW/2 - 0.3, 0.03, 0.36), (x0, REC - 0.045, zc), 'lack', 0.015, 3)
    cyl(f'knauf{s}', 0.024, 0.07, (s * 0.1, REC - 0.07, 1.12), 'messing', verts=32)
box('schlagleiste', (0.055, 0.03, DH - 0.06), (0.006, REC - 0.05, DH/2), 'lack', 0.006)   # deckt den Spalt zwischen den Flügeln
box('briefschlitz', (0.28, 0.02, 0.055), (DW/4, REC - 0.04, 1.3), 'messing', 0.004)
HINGE = {}
for s_ in (-1, 1):
    bpy.ops.object.empty_add(location=(s_ * DW/2, REC, 0)); HINGE[s_] = bpy.context.object; HINGE[s_].name = f'hinge{s_}'
bpy.context.view_layer.update()
for nm in set(bpy.data.objects.keys()) - _pre_door:
    ob = bpy.data.objects[nm]
    if ob.name.startswith('hinge'): continue
    cx = ob.location.x if ob.type != 'MESH' else sum((ob.matrix_world @ Vector(v)).x for v in ob.bound_box) / 8
    h = HINGE[-1] if cx < 0 else HINGE[1]
    ob.parent = h; ob.matrix_parent_inverse = h.matrix_world.inverted()
box('kaempfer', (DW, 0.1, 0.09), (0, REC - 0.01, DH), 'lack', 0.008)
og = cyl('oberlicht', DW/2 - 0.02, 0.012, (0, REC, DH), 'milch', verts=64)
oc = box('olc', (DW, 0.3, DW), (0, REC, DH - DW/2), 'milch')
md = og.modifiers.new('c', 'BOOLEAN'); md.object = oc; md.operation = 'DIFFERENCE'; oc.hide_render = True; oc.hide_viewport = True
for i in range(7):
    a = math.pi * (i + 1) / 8
    bpy.ops.mesh.primitive_cube_add(size=1, location=(math.cos(a) * DW/4, REC - 0.02, DH + math.sin(a) * DW/4),
                                    rotation=(0, -a + math.pi/2, 0))
    o = bpy.context.object; o.scale = (0.022, 0.03, DW/2 - 0.04); o.data.materials.append(M['lack'])
cyl('nabe', 0.12, 0.04, (0, REC - 0.02, DH + 0.02), 'lack', verts=32)
for i, (w, d) in enumerate([(2.7, 1.0), (2.3, 0.68), (2.0, 0.36)]):
    box(f'stufe{i}', (w, d, 0.16), (0, -d/2 + REC - 0.02, -0.08 + i * 0.155 + 0.08), 'sand', 0.012)

def window(name, x, zb, w, h, room, recess=0.24, frame_mat='stuck', hood=None, sill=True, consoles=False):
    cutter((w, 2, h), (x, 0, zb + h/2))
    yb = recess
    box(f'{name}_ro', (w, 0.06, 0.06), (x, yb, zb + h - 0.03), 'fenster', 0.006)
    for side in (-1, 1):
        box(f'{name}_rs{side}', (0.06, 0.058, h), (x + side*(w/2 - 0.03), yb, zb + h/2), 'fenster', 0.006)
    box(f'{name}_ru', (w, 0.07, 0.07), (x, yb, zb + 0.035), 'fenster', 0.006)
    box(f'{name}_mv', (0.05, 0.055, h), (x, yb, zb + h/2), 'fenster')
    box(f'{name}_mh', (w - 0.06, 0.049, 0.05), (x, yb, zb + h * 0.72), 'fenster')
    box(f'{name}_glas', (w - 0.08, 0.008, h - 0.08), (x, yb + 0.02, zb + h/2), 'glas')
    box(f'{name}_raum', (w + 0.4, 0.05, h + 0.6), (x, yb + 1.6, zb + h/2), room)
    # Decke und Seiten: von der Straße schaut man steil nach oben, ohne sie ist das Zimmer ein schwarzes Loch
    dk = {'raum_warm': 'decke_warm', 'raum_kalt': 'decke_kalt', 'raum_tv': 'decke_tv'}.get(room, 'decke_aus')
    box(f'{name}_zd', (w + 0.4, 1.62, 0.03), (x, yb + 0.86, zb + h + 0.12), dk)
    for side in (-1, 1): box(f'{name}_zs{side}', (0.03, 1.62, h + 0.6), (x + side * (w/2 + 0.19), yb + 0.86, zb + h/2), dk)
    if room == 'raum_warm':
        cyl(f'{name}_zk', 0.006, 0.34, (x + 0.12, yb + 0.95, zb + h - 0.05), 'eisen', rot=(0, 0, 0), verts=6)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.17, radius2=0.07, depth=0.16, location=(x + 0.12, yb + 0.95, zb + h - 0.28)); bpy.context.object.data.materials.append(M['zlampe'])
    if room != 'raum_dunkel':
        for side in (-1, 1):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(x + side * (w/2 - 0.12), yb + 0.25, zb + h/2), rotation=(math.pi/2, 0, 0))
            cu = bpy.context.object; cu.scale = (0.3, h, 1)
            cu.modifiers.new('s', 'SUBSURF').levels = 2
            wv = cu.modifiers.new('w', 'WAVE'); wv.height = 0.03; wv.width = 0.08; wv.use_normal = True; wv.use_x = True; wv.use_y = False
            cu.data.materials.append(M['milch'])
    for side in (-1, 1):
        box(f'{name}_l{side}', (0.03, recess, h), (x + side * w/2, recess/2, zb + h/2), 'putz')
    box(f'{name}_lo', (w, recess, 0.03), (x, recess/2, zb + h), 'putz')
    box(f'{name}_ft', (w + 0.36, 0.07, 0.16), (x, -0.035, zb + h + 0.08), frame_mat, 0.01)
    for side in (-1, 1):
        box(f'{name}_fs{side}', (0.16, 0.07, h + 0.05), (x + side*(w/2 + 0.08), -0.035, zb + h/2), frame_mat, 0.01)
    if sill:
        box(f'{name}_bank', (w + 0.5, 0.2, 0.08), (x, -0.08, zb - 0.04), 'stuck', 0.012)
        if consoles:
            for side in (-1, 1):
                box(f'{name}_kons{side}', (0.12, 0.14, 0.22), (x + side*(w/2 + 0.12), -0.07, zb - 0.19), 'stuck', 0.02, 3)
    if hood == 'gerade':
        profile(f'{name}_verd', x, w + 0.7, zb + h + 0.16, 'stuck', steps=((0.08, 0.05), (0.16, 0.06), (0.22, 0.07)))
    elif hood == 'giebel':
        top = profile(f'{name}_verd', x, w + 0.7, zb + h + 0.16, 'stuck', steps=((0.08, 0.05), (0.16, 0.06)))
        bm = bmesh.new(); hw = (w + 0.7)/2; ph = 0.38
        vs = [bm.verts.new(v) for v in [(-hw, 0, 0), (hw, 0, 0), (0, 0, ph), (-hw, -0.2, 0), (hw, -0.2, 0), (0, -0.2, ph)]]
        for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]: bm.faces.new([vs[i] for i in f])
        me = bpy.data.meshes.new(f'{name}_giebel'); bm.to_mesh(me); ob = bpy.data.objects.new(f'{name}_giebel', me)
        bpy.context.collection.objects.link(ob); ob.location = (x, 0.0, top); me.materials.append(M['stuck'])
        ob.modifiers.new('b', 'BEVEL').width = 0.01

for ax, rm in {-5.0: 'raum_warm', -2.5: 'raum_warm', 2.5: 'raum_warm', 5.0: 'raum_tv'}.items():
    window(f'eg{ax}', ax, WZ, WW, WH, rm, hood='gerade', frame_mat='sand')

plan = {
    Z1: dict(h=2.25, hood='giebel', rooms=['raum_warm', 'raum_warm', 'raum_tv', 'raum_warm', 'raum_dunkel']),
    Z2: dict(h=2.1, hood='gerade', rooms=['raum_dunkel', 'raum_warm', 'raum_warm', 'raum_dunkel', 'raum_warm']),
    Z3: dict(h=1.95, hood=None, rooms=['raum_warm', 'raum_dunkel', 'raum_warm', 'raum_tv', 'raum_warm']),
}
for zf, cfg in plan.items():
    zb = zf + 0.85
    for ax, rm in zip(AX, cfg['rooms']):
        window(f'og{zf:.1f}_{ax}', ax, zb, 1.15, cfg['h'], rm, hood=cfg['hood'], consoles=(zf == Z1))
    profile(f'gurt{zf:.1f}', 0, W, zf + 0.6, 'stuck', steps=((0.05, 0.05), (0.09, 0.05)))

BZ = Z1 + 0.85
box('balk_platte', (2.6, 1.0, 0.16), (0, -0.5, BZ - 0.08), 'stuck', 0.02)
box('balk_platte2', (2.7, 1.05, 0.06), (0, -0.52, BZ - 0.19), 'stuck', 0.015)
for s in (-1, 0, 1):
    box(f'balk_kons{s}', (0.16, 0.8, 0.42), (s * 1.0, -0.42, BZ - 0.42), 'stuck', 0.04, 3)
RH = 1.0
for (x0, y0, x1, y1) in [(-1.25, -0.97, 1.25, -0.97), (-1.25, -0.97, -1.25, -0.05), (1.25, -0.97, 1.25, -0.05)]:
    L_ = math.hypot(x1 - x0, y1 - y0); n = int(L_ / 0.11)
    for i in range(n + 1):
        t = i / max(n, 1)
        cyl(f'stab{i}{x0}{y1}', 0.009, RH, (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, BZ + RH/2), 'eisen', rot=(0, 0, 0), verts=8)
    ang = math.atan2(y1 - y0, x1 - x0)
    for zz in (BZ + 0.08, BZ + RH):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1)/2, (y0 + y1)/2, zz), rotation=(0, 0, ang))
        o = bpy.context.object; o.scale = (L_, 0.035, 0.03); o.data.materials.append(M['eisen'])
for x in (-0.75, 0, 0.75):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.009, location=(x, -0.97, BZ + 0.55), rotation=(math.pi/2, 0, 0))
    bpy.context.object.data.materials.append(M['eisen'])

zz = ZT + 0.05
for i, (proj, h) in enumerate([(0.08, 0.06), (0.14, 0.12), (0.18, 0.05)]):
    box(f'hg{i}', (W, proj, h), (0, -proj/2, zz + h/2), 'stuck', 0.01); zz += h
for i in range(int(W / 0.16)):
    box(f'zahn{i}', (0.08, 0.12, 0.1), (-W/2 + 0.08 + i * 0.16, -0.25, zz + 0.05), 'stuck')
zz += 0.1
for i, (proj, h) in enumerate([(0.36, 0.06), (0.5, 0.14), (0.56, 0.05)]):
    box(f'hgo{i}', (W, proj, h), (0, -proj/2 + 0.05, zz + h/2), 'stuck', 0.012); zz += h
EAVE_Z = zz
apply_cuts(wall)

for side, mat, h, off in [(-1, 'nachbarA', ZT + 0.6, 0.1), (1, 'nachbarB', ZT - 0.6, -0.05)]:
    cx = side * (W/2 + 6.5)
    nb = box(f'nb{side}', (13, 0.7, h + 0.3), (cx, 0.35 + off, (h + 0.3)/2 - 0.3), mat)
    for fz in [1.1, 4.6, 7.9, 11.2]:
        if fz + 2 > h: continue
        for i in range(5):
            x = cx + (i - 2) * 2.5
            cutter((1.1, 2, 2.0), (x, 0, fz + 1.0))
            box(f'nbr{side}{fz}{i}', (1.6, 0.05, 2.5), (x, 1.5, fz + 1.0), random.choice(['raum_warm', 'raum_dunkel', 'raum_dunkel', 'raum_kalt']))
            box(f'nbg{side}{fz}{i}', (1.05, 0.008, 1.95), (x, 0.2 + off, fz + 1.0), 'glas')
            box(f'nbb{side}{fz}{i}', (1.35, 0.16, 0.07), (x, -0.06 + off, fz - 0.03), 'stuck', 0.01)
    apply_cuts(nb)
    profile(f'nbgs{side}', cx, 13, h - 0.4, 'stuck', depth=-off)

box('gehweg', (40, 4.6, 0.12), (0, -2.3, -0.14), 'pflaster')
box('bord', (40, 0.22, 0.2), (0, -4.7, -0.12), 'sand', 0.02)
box('strasse', (40, 9, 0.05), (0, -9.3, -0.24), 'asphalt')
for s in (-1, 1):
    x = s * 1.85
    cyl(f'kuebel{s}', 0.24, 0.48, (x, -0.5, 0.16), 'eisen', rot=(0, 0, 0))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=0.32, location=(x, -0.5, 0.72))
    bx = bpy.context.object; bpy.ops.object.shade_smooth()
    dm = bx.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new(f't{s}', 'CLOUDS'); tx.noise_scale = 0.025; dm.texture = tx; dm.strength = 0.06
    bx.data.materials.append(M['blatt'])
box('matte', (1.0, 0.27, 0.014), (0, REC - 0.21, 0.397), 'tinte')   # liegt ganz auf der obersten Stufe

_before = set(bpy.data.objects.keys())
def laterne(x):
    z = 2.55
    box(f'lat_pl{x}', (0.1, 0.03, 0.16), (x, -0.015, z + 0.15), 'eisen', 0.005)
    box(f'lat_arm{x}', (0.02, 0.22, 0.02), (x, -0.12, z + 0.2), 'eisen')
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.12, radius2=0.03, depth=0.1, location=(x, -0.26, z + 0.22))
    bpy.context.object.data.materials.append(M['eisen'])
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.075, radius2=0.105, depth=0.26, location=(x, -0.26, z + 0.04))
    bpy.context.object.data.materials.append(M['lampe'])
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.05, radius2=0.08, depth=0.05, location=(x, -0.26, z - 0.12))
    bpy.context.object.data.materials.append(M['eisen'])
    bpy.ops.object.light_add(type='POINT', location=(x, -0.3, z + 0.03)); l = bpy.context.object
    l.data.energy = 110; l.data.color = (1.0, 0.68, 0.38); l.data.shadow_soft_size = 0.06
laterne(-1.35); laterne(1.35)

box('nr', (0.28, 0.015, 0.21), (-1.35, -0.012, 1.95), 'email', 0.012)
txt('17', (-1.35, -0.021, 1.95), 0.15, 'weiss')

KX, KZ = 1.35, 1.42; PW, PH = 0.23, 0.54
box('kb', (PW, 0.016, PH), (KX, -0.009, KZ), 'messing', 0.006)
for r in range(4):
    for c in range(5):
        cyl(f'gr{r}{c}', 0.0034, 0.004, (KX - 0.06 + c * 0.02, -0.0175, KZ + PH/2 - 0.05 - r * 0.018), 'tinte', verts=12)
cyl('kam1', 0.013, 0.006, (KX + 0.07, -0.018, KZ + PH/2 - 0.075), 'eisen', verts=32)
cyl('kam2', 0.007, 0.007, (KX + 0.07, -0.02, KZ + PH/2 - 0.075), 'tinte', verts=24)
NAMES = ['Notfall', 'Schaden melden', 'Ich wohne hier', 'Eigentümer', 'Verwaltung wechseln', 'Kontakt', 'Ahlborn Hausverwaltung']
for i, n in enumerate(NAMES):
    z = KZ + PH/2 - 0.135 - i * 0.054
    box(f'lab{i}', (0.155, 0.003, 0.033), (KX - 0.022, -0.0175, z), 'label')
    txt(n, (KX - 0.094, -0.0195, z), 0.0135 if len(n) < 20 else 0.0105, 'tinte', align='LEFT')
    cyl(f'bring{i}', 0.0135, 0.004, (KX + 0.08, -0.018, z), 'eisen', verts=32)
    cyl(f'b{i}', 0.0105, 0.006, (KX + 0.08, -0.0205, z), 'led_rot' if i == 0 else 'messing', verts=32)

# Anbauteile sitzen auf der Rustika-Oberfläche (Quader stehen ~6 cm vor)
for nm in set(bpy.data.objects.keys()) - _before:
    bpy.data.objects[nm].location.y -= 0.062
_d = os.path.dirname(os.path.abspath(__file__))
import time
_t0 = time.time(); print('T build-start', len(bpy.data.objects), flush=True)
for _f in ('inside.py', 'deko.py'):
    exec(open(os.path.join(_d, _f)).read()); print('T', _f, round(time.time() - _t0), 's', len(bpy.data.objects), 'obj', flush=True)
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes['Background']
tcw = wn.nodes.new('ShaderNodeTexCoord'); sep = wn.nodes.new('ShaderNodeSeparateXYZ')
wn.links.new(tcw.outputs['Generated'], sep.inputs[0])
def himmel(pos_cols):
    r_ = wn.nodes.new('ShaderNodeValToRGB'); e_ = r_.color_ramp.elements
    e_[0].position, e_[0].color = pos_cols[0][0], pos_cols[0][1]; e_[1].position, e_[1].color = pos_cols[-1][0], pos_cols[-1][1]
    for p_, c_ in pos_cols[1:-1]: r_.color_ramp.elements.new(p_).color = c_
    wn.links.new(sep.outputs['Z'], r_.inputs['Fac']); return r_
# Beleuchtung (wie bisher abgestimmt): Z der Weltkoordinate ist -1..1 (0 = Horizont)
rw2 = himmel([(0.5, (0.10, 0.065, 0.07, 1)), (0.515, (0.05, 0.06, 0.15, 1)), (0.58, (0.022, 0.038, 0.115, 1)), (0.85, (0.008, 0.02, 0.07, 1))])
# Sichtbarer Nachthimmel: warmer Stadtschein am Horizont, nach oben tiefes Blau
rw = himmel([(0.0, (0.20, 0.085, 0.06, 1)), (0.035, (0.10, 0.06, 0.12, 1)), (0.12, (0.03, 0.045, 0.13, 1)), (0.35, (0.012, 0.022, 0.075, 1)), (0.8, (0.004, 0.01, 0.04, 1))])
wn.links.new(rw.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.0
lp = wn.nodes.new('ShaderNodeLightPath'); mx = wn.nodes.new('ShaderNodeMixShader'); bg2 = wn.nodes.new('ShaderNodeBackground')
wn.links.new(rw2.outputs['Color'], bg2.inputs['Color']); bg2.inputs['Strength'].default_value = 0.35
wo = wn.nodes['World Output']
wn.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wn.links.new(bg2.outputs[0], mx.inputs[1]); wn.links.new(bg.outputs[0], mx.inputs[2])
wn.links.new(mx.outputs[0], wo.inputs['Surface'])
st_v = wn.nodes.new('ShaderNodeTexVoronoi'); st_v.inputs['Scale'].default_value = 420; st_v.feature = 'DISTANCE_TO_EDGE'
st_v2 = wn.nodes.new('ShaderNodeTexVoronoi'); st_v2.inputs['Scale'].default_value = 420
st_c = wn.nodes.new('ShaderNodeMath'); st_c.operation = 'LESS_THAN'; st_c.inputs[1].default_value = 0.035
nt_dir = wn.nodes.new('ShaderNodeTexCoord'); wn.links.new(nt_dir.outputs['Generated'], st_v2.inputs['Vector'])
wn.links.new(st_v2.outputs['Distance'], st_c.inputs[0])
st_up = wn.nodes.new('ShaderNodeMath'); st_up.operation = 'GREATER_THAN'; st_up.inputs[1].default_value = 0.6
wn.links.new(sep.outputs['Z'], st_up.inputs[0])
st_m = wn.nodes.new('ShaderNodeMath'); st_m.operation = 'MULTIPLY'; wn.links.new(st_c.outputs[0], st_m.inputs[0]); wn.links.new(st_up.outputs[0], st_m.inputs[1])
st_e = wn.nodes.new('ShaderNodeBackground'); st_e.inputs['Color'].default_value = (0.9, 0.92, 1.0, 1); st_e.inputs['Strength'].default_value = 1.6
st_add = wn.nodes.new('ShaderNodeAddShader'); st_mix = wn.nodes.new('ShaderNodeMixShader')
wn.links.new(st_m.outputs[0], st_mix.inputs[0]); wn.links.new(mx.outputs[0], st_mix.inputs[1])
wn.links.new(st_add.outputs[0], st_mix.inputs[2]); wn.links.new(mx.outputs[0], st_add.inputs[0]); wn.links.new(st_e.outputs[0], st_add.inputs[1])
wn.links.new(st_mix.outputs[0], wo.inputs['Surface'])
bpy.ops.object.light_add(type='SPOT', location=(-7.5, -3.2, 6.2)); sp = bpy.context.object
sp.data.energy = 2600; sp.data.color = (1.0, 0.72, 0.45); sp.data.spot_size = math.radians(120); sp.data.spot_blend = 1.0; sp.data.shadow_soft_size = 0.25
sp.rotation_euler = (math.radians(40), 0, math.radians(-72))
bpy.ops.object.light_add(type='AREA', location=(0, -14, 9)); ar = bpy.context.object
ar.data.energy = 140; ar.data.size = 20; ar.data.color = (0.42, 0.55, 1.0); ar.rotation_euler = (math.radians(60), 0, 0)

bpy.ops.object.camera_add(); cam = bpy.context.object; S.camera = cam; cam.data.dof.use_dof = True; cam.data.clip_start = 0.03; cam.data.clip_end = 6000
def aim(loc, tgt, lens, focus, f=4.0):
    cam.location = loc; cam.data.lens = lens; cam.data.dof.focus_distance = focus; cam.data.dof.aperture_fstop = f
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
# ---- Modifikatoren/Texte einbacken: sonst rechnet Blender Booleans in jedem Frame neu ----
bpy.ops.object.select_all(action='DESELECT')
_conv = [o for o in S.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_viewport and (o.modifiers or o.type != 'MESH')]
for o in _conv: o.select_set(True)
if _conv:
    bpy.context.view_layer.objects.active = _conv[0]; bpy.ops.object.convert(target='MESH')
print('T convert', round(time.time() - _t0), 's', len(_conv), flush=True)
for o in [o for o in S.objects if o.type == 'MESH' and o.hide_viewport]: bpy.data.objects.remove(o)
# ================= Kamerafahrt (ganzer Weg) =================
# Keyframes: (Frame, Ort, Ziel, Brennweite, Fokus, Blende[, {fmt: (Ort, Ziel, Brennweite)}])
KB = (1.35, -0.06 - 0.062 + 0.0, 1.42)   # Klingelbrett-Mitte (inkl. Rustika-Versatz)
# Beim Blick nach oben muss das Ziel immer etwas VOR der Kamera (kleineres y) liegen: genau senkrecht kippt TRACK_TO das Bild um 180°
KEYS = [
    (1,   (0.9, -8.8, 1.0),   (0.2, 0, 6.6),     18, 8.8, 8),
    (40,  (0.7, -3.6, 1.35),  (0.6, 0, 2.2),     24, 3.6, 5),
    (72,  (KB[0], KB[1] - 0.53, KB[2]), KB,        30, 0.53, 2.8, {'pc': ((KB[0] - 0.2, KB[1] - 1.05, KB[2]), (KB[0] - 0.2, KB[1], KB[2]), 30)}),
    (81,  (0.95, -1.55, 1.55), (0.62, 0.3, 1.58), 24, 1.9, 5),   # erst zurück, dann zur Tür: sonst füllt der leere Pilaster das Telefonbild
    (91,  (0.35, -1.95, 1.65), (0.0, 1.0, 1.6),   24, 2.4, 5),
    (106, (0.0, 0.25, 1.75),  (0.0, 4.0, 1.6),   22, 3.0, 6),
    (122, (-0.4, 2.2, 1.7),   (1.6, 3.2, 1.55),  22, 2.2, 5),
    (134, (-0.95, 2.95, 1.62), (HX, 2.95, 1.6),  22, 2.5, 5, {'pc': ((-1.0, 2.75, 1.62), (HX, 2.75, 1.6), 20)}),
    (152, (0.0, 4.8, 1.75),   (0.0, 9.0, 2.0),   22, 4.0, 6),
    (170, (0.0, 8.7, 1.9),    (-1.3, 8.9, 5.0),   18, 4.0, 8),
    (194, (0.2, 9.6, LV[1] + 1.65), (-1.0, 7.1, LV[1] + 1.25), 20, 3.0, 6, {'pc': ((0.55, 10.3, LV[1] + 2.0), (-0.9, 7.2, LV[1] + 1.1), 15)}),
    (214, (0.0, 9.3, LV[1] + 3.2), (0.0, 8.8, 14.0), 16, 5.0, 8),
    (246, (0.0, 9.3, LA - 1.4), (0.0, 9.0, LA + 3.0), 16, 4.0, 8),
    (264, (0.0, 9.3, LA + 1.5), (0.0, 5.0, LA + 1.8), 18, 4.0, 8),
    (282, (0.4, 7.6, LA + 1.55), (0.0, 2.6, LA + 1.6), 18, 4.5, 6),
    (300, (0.0, 2.15, LA + 1.85), (0.0, -2.0, SKY_Z + 2.0), 20, 4.0, 6),
    (304, (0.0, 2.0, SKY_Z + 0.16), (0.0, -8.0, SKY_Z + 5.4), 20.5, 5.0, 6),   # senkrecht durch die Öffnung, Blick hoch: sonst füllt das Fensterbrett das halbe Bild
    (309, (0.0, 1.8, SKY_Z + 0.55), (0.0, -20.0, SKY_Z + 4.6), 21, 6.0, 8),   # mitten durch den Rahmen, Blick noch leicht nach oben
    (318, (0.0, 0.7, SKY_Z + 1.45), (0.0, -40.0, SKY_Z + 0.5), 22, 40.0, 8),
    (336, (0.0, -1.3, SKY_Z + 3.2), (0.0, -60.0, 14.4), 22, 300.0, 8),
]
STOPS = {'klingel': 72, 'aushang': 134, 'treppe': 194, 'dachboden': 282, 'dach': 336}
fmt_key = A.cam
bpy.ops.object.empty_add(location=KEYS[0][2]); tgt = bpy.context.object; tgt.name = 'cam_ziel'
tc_ = cam.constraints.new('TRACK_TO'); tc_.target = tgt; tc_.track_axis = 'TRACK_NEGATIVE_Z'; tc_.up_axis = 'UP_Y'
for key in KEYS:
    f, loc, t, lens, foc, fs = key[:6]
    if len(key) > 6 and fmt_key in key[6]:
        loc, t, lens = key[6][fmt_key]; foc = math.dist(loc, t)   # eigene Kamera braucht eigenen Fokus, sonst ist das Klingelbrett unscharf
    cam.location = loc; tgt.location = t; cam.data.lens = lens; cam.data.dof.focus_distance = foc; cam.data.dof.aperture_fstop = fs
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
    cam.data.keyframe_insert('lens', frame=f); cam.data.dof.keyframe_insert('focus_distance', frame=f); cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
# Haustür öffnet sich (nach innen), Dachfenster klappt nach außen auf (nach innen ginge der Flügel durch die Kamera)
for f, a_ in [(80, 0), (100, 100)]:
    HINGE[-1].rotation_euler = (0, 0, math.radians(a_)); HINGE[1].rotation_euler = (0, 0, math.radians(-a_))
    HINGE[-1].keyframe_insert('rotation_euler', frame=f); HINGE[1].keyframe_insert('rotation_euler', frame=f)
for f, a_ in [(284, 0), (300, 115)]:
    SKYH.rotation_euler = (ang_v - math.radians(a_), 0, 0); SKYH.keyframe_insert('rotation_euler', frame=f)
for ob in (cam, tgt, cam.data, HINGE[-1], HINGE[1], SKYH):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in fk.fcurves(ob):
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
for ob in (HINGE[-1], HINGE[1], SKYH):
    for fc in fk.fcurves(ob):
        for kp in fc.keyframe_points: kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
# Kamera-Kurven: an den Stopps Geschwindigkeit 0 (Halt), dazwischen weich
for ob in (cam, tgt):
    for fc in fk.fcurves(ob):
        for kp in fc.keyframe_points:
            if int(kp.co.x) in STOPS.values() or int(kp.co.x) == 1: kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
NF = KEYS[-1][0]
S.frame_start, S.frame_end = 0, NF
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = A.w, A.h, 100

# ---- Hotspots der Stopps in Bildkoordinaten exportieren ----
import json
from bpy_extras.object_utils import world_to_camera_view
def proj(co):
    v = world_to_camera_view(S, cam, Vector(co)); return (round(v.x, 4), round(1 - v.y, 4))
def rect(ob):
    pts = [proj(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    xs = [p_[0] for p_ in pts]; ys = [p_[1] for p_ in pts]; return [min(xs), min(ys), max(xs), max(ys)]
ZEIT = json.load(open(os.path.join(_d, 'zeit.json')))
out = {'frames': ZEIT['n'] - 1, 'stops': ZEIT['stops'], 'hot': {}}
S.frame_set(STOPS['klingel']); bpy.context.view_layer.update()
out['hot']['klingel'] = []
for i in range(6):
    r1 = rect(bpy.data.objects[f'lab{i}']); r2 = rect(bpy.data.objects[f'bring{i}'])
    out['hot']['klingel'].append({'u': [min(r1[0], r2[0]), min(r1[1], r2[1]), max(r1[2], r2[2]), max(r1[3], r2[3])], 'l': r1})
S.frame_set(STOPS['aushang']); bpy.context.view_layer.update()
out['hot']['aushang'] = {z[0]: rect(bpy.data.objects[f'zettel_{z[0]}']) for z in ZETTEL}
out['hot']['aushang']['briefkasten'] = rect(bpy.data.objects['bk_rahmen'])
S.frame_set(STOPS['treppe']); bpy.context.view_layer.update()
out['hot']['treppe'] = {n: proj(bpy.data.objects[f'hs_{n}'].matrix_world.translation) for n in ('lampe', 'gelaender', 'tuer', 'treppe')}
S.frame_set(STOPS['dach']); bpy.context.view_layer.update()
os.makedirs(A.out, exist_ok=True)
json.dump(out, open(os.path.join(A.out, 'stops.json'), 'w'), indent=1)

fk.setup(S, A, transparent=True, exposure=0.2)
# Schein um Lampen + leichter Linsenfehler
ct = bpy.data.node_groups.new('post', 'CompositorNodeTree'); S.compositing_node_group = ct
ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl = ct.nodes.new('CompositorNodeRLayers'); gl = ct.nodes.new('CompositorNodeGlare'); ld = ct.nodes.new('CompositorNodeLensdist'); co = ct.nodes.new('NodeGroupOutput')
for k_, v_ in {'Type': 'Fog Glow', 'Quality': 'Medium', 'Threshold': 0.8, 'Strength': 0.3, 'Size': 0.5}.items(): gl.inputs[k_].default_value = v_
ld.inputs['Dispersion'].default_value = 0.004
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], ld.inputs['Image']); ct.links.new(ld.outputs['Image'], co.inputs[0])
fk.check_images()
for q_ in filter(None, os.environ.get('PROBE', '').split(';')):     # PROBE="226:0.2:0.95;..." -> welches Objekt liegt an dieser Bildstelle
    i_, px, py = (float(v) for v in q_.split(':')); z_ = ZEIT['t'][int(i_)]; S.frame_set(int(z_), subframe=z_ - int(z_)); bpy.context.view_layer.update()
    tr, br_, bl, tl = cam.data.view_frame(scene=S); d_ = cam.matrix_world.to_3x3() @ (tl + (tr - tl) * px + (bl - tl) * py)
    r_ = S.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.matrix_world.translation, d_.normalized()); print('PROBE', q_, r_[4].name if r_[0] else None, [round(v, 3) for v in r_[1]], flush=True)
if os.environ.get('MESSEN'):   # Kamerabewegung je Zeitschritt nach <out>/weg.json, daraus rechnet zeit.py die Bildverteilung
    weg = []; p0 = q0 = None
    for k in range(0, NF * 4 + 1):
        S.frame_set(k // 4, subframe=(k % 4) / 4); m_ = cam.matrix_world; q = m_.to_quaternion(); p_ = m_.translation.copy()
        weg.append([k / 4, 0 if q0 is None else round(math.degrees(q0.rotation_difference(q).angle), 4), 0 if p0 is None else round((p_ - p0).length, 5)]); p0, q0 = p_, q
    fk.dump(os.path.join(A.out, 'weg.json'), weg); raise SystemExit
# ---- Hintergrund ab dem Dachboden: Film mit durchsichtigem Himmel, dahinter kommt das Nachtfoto (himmel.py). ----
# Das Foto steht 60 m vor dem Haus und füllt im letzten Bild genau das Format: dadurch geht der Film ohne Sprung in das Foto der Seite über.
AB_FOTO = 250.0
S.frame_set(NF); bpy.context.view_layer.update()
_mw = cam.matrix_world.copy(); WAND = []
for c_ in cam.data.view_frame(scene=S):
    a_ = _mw.translation; r_ = (_mw @ c_) - a_; k_ = (-60.0 - a_.y) / r_.y; WAND.append(a_ + r_ * k_)
WAND.sort(key=lambda v: (-round(v.z, 2), -v.x))      # links oben, rechts oben, links unten, rechts unten (Blick nach -y: links = +x)
hg = {}
for i_, z_ in enumerate(ZEIT['t']):
    if z_ < AB_FOTO: continue
    S.frame_set(int(z_), subframe=z_ - int(z_)); bpy.context.view_layer.update()
    e_ = [world_to_camera_view(S, cam, v) for v in WAND]
    hg[i_] = [[round(v.x, 5), round(1 - v.y, 5)] for v in e_] if min(v.z for v in e_) > 0 else None
json.dump(hg, open(os.path.join(A.out, 'himmel.json'), 'w'))
DRAUSSEN = [o for o in S.objects if o.name.startswith(('geg', 'gw', 'lp', 'nb', 'boden_fern', 'strasse', 'bord', 'stadt', 'str1', 'str2', 'str3', 'str4', 'baum')) or (o.type in ('MESH', 'CURVE') and o.matrix_world.translation.y < -3.0)]
def pose(i):
    z = ZEIT['t'][i]; S.frame_set(int(z), subframe=z - int(z))
    foto = z >= AB_FOTO; S.render.film_transparent = foto; S.cycles.film_transparent_glass = foto
    if foto != DRAUSSEN[0].hide_render:
        for o in DRAUSSEN: o.hide_render = foto
fk.render(S, A, ZEIT['n'], pose)
