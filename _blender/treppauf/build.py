# Treppauf — Stopp 1 «Haustür»: Altbau-Fassade (Gründerzeit), blaue Stunde, nasse Straße.
# Blender 4.2, alles aus Code. Aufruf:
#   blender -b -P build.py -- --out /tmp/tp --fmt tel|telclose|pc --samples 40
import bpy, bmesh, math, sys, argparse, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/tmp/tp'); ap.add_argument('--fmt', default='tel')
ap.add_argument('--samples', type=int, default=40); ap.add_argument('--frames', type=int, default=72); ap.add_argument('--res', type=int, default=540); ap.add_argument('--save', default='')
A = ap.parse_args(argv)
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
    box(f'laib{s}', (0.04, REC, DH + DW/2), (s * (DW/2 - 0.02), REC/2, (DH + DW/2)/2), 'putz')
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
box('briefschlitz', (0.28, 0.02, 0.055), (DW/4, REC - 0.04, 1.3), 'messing', 0.004)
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
box('flur_back', (3, 0.1, 4.5), (0, REC + 4, 2), 'putz'); box('flur_l', (0.1, 4, 4.5), (-1.4, REC + 2, 2), 'putz')
box('flur_r', (0.1, 4, 4.5), (1.4, REC + 2, 2), 'putz'); box('flur_d', (3, 4, 0.1), (0, REC + 2, 4.0), 'putz')
bpy.ops.object.light_add(type='POINT', location=(0, REC + 1.6, 3.3)); L = bpy.context.object
L.data.energy = 220; L.data.color = (1.0, 0.66, 0.36); L.data.shadow_soft_size = 0.3
for i, (w, d) in enumerate([(2.7, 1.0), (2.3, 0.68), (2.0, 0.36)]):
    box(f'stufe{i}', (w, d, 0.16), (0, -d/2 + REC - 0.02, -0.08 + i * 0.155 + 0.08), 'sand', 0.012)

def window(name, x, zb, w, h, room, recess=0.24, frame_mat='stuck', hood=None, sill=True, consoles=False):
    cutter((w, 2, h), (x, 0, zb + h/2))
    yb = recess
    box(f'{name}_ro', (w, 0.06, 0.06), (x, yb, zb + h - 0.03), 'fenster', 0.006)
    for side in (-1, 1):
        box(f'{name}_rs{side}', (0.06, 0.06, h), (x + side*(w/2 - 0.03), yb, zb + h/2), 'fenster', 0.006)
    box(f'{name}_ru', (w, 0.07, 0.07), (x, yb, zb + 0.035), 'fenster', 0.006)
    box(f'{name}_mv', (0.05, 0.055, h), (x, yb, zb + h/2), 'fenster')
    box(f'{name}_mh', (w, 0.055, 0.05), (x, yb, zb + h * 0.72), 'fenster')
    box(f'{name}_glas', (w - 0.08, 0.008, h - 0.08), (x, yb + 0.02, zb + h/2), 'glas')
    box(f'{name}_raum', (w + 0.8, 0.05, h + 0.6), (x, yb + 1.6, zb + h/2), room)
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

for ax, rm in {-5.0: 'raum_warm', -2.5: 'raum_dunkel', 2.5: 'raum_warm', 5.0: 'raum_tv'}.items():
    window(f'eg{ax}', ax, WZ, WW, WH, rm, hood='gerade', frame_mat='sand')

plan = {
    Z1: dict(h=2.25, hood='giebel', rooms=['raum_warm', 'raum_dunkel', 'raum_warm', 'raum_warm', 'raum_dunkel']),
    Z2: dict(h=2.1, hood='gerade', rooms=['raum_dunkel', 'raum_warm', 'raum_kalt', 'raum_dunkel', 'raum_warm']),
    Z3: dict(h=1.95, hood=None, rooms=['raum_warm', 'raum_dunkel', 'raum_dunkel', 'raum_tv', 'raum_dunkel']),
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
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.6, zz + 1.1), rotation=(math.radians(-55), 0, 0))
roof = bpy.context.object; roof.scale = (W, 4.0, 1); roof.data.materials.append(M['schiefer'])
box('gaube', (1.5, 1.2, 1.4), (2.5, 0.75, zz + 0.75), 'putz', 0.01)
box('gaube_dach', (1.75, 1.4, 0.12), (2.5, 0.7, zz + 1.5), 'schiefer', 0.01)
box('gaube_fen', (0.9, 0.05, 0.9), (2.5, 0.14, zz + 0.75), 'raum_warm')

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
box('matte', (1.1, 0.6, 0.012), (0, REC - 0.38, 0.4), 'tinte')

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

KX, KZ = 1.35, 1.42; PW, PH = 0.17, 0.54
box('kb', (PW, 0.016, PH), (KX, -0.009, KZ), 'messing', 0.006)
for r in range(4):
    for c in range(5):
        cyl(f'gr{r}{c}', 0.0034, 0.004, (KX - 0.04 + c * 0.02, -0.0175, KZ + PH/2 - 0.05 - r * 0.018), 'tinte', verts=12)
cyl('kam1', 0.013, 0.006, (KX + 0.045, -0.018, KZ + PH/2 - 0.075), 'eisen', verts=32)
cyl('kam2', 0.007, 0.007, (KX + 0.045, -0.02, KZ + PH/2 - 0.075), 'tinte', verts=24)
NAMES = ['Notfall', 'Schaden melden', 'Ich wohne hier', 'Eigentümer', 'Verwaltung wechseln', 'Kontakt', 'Ahlborn Hausverwaltung']
for i, n in enumerate(NAMES):
    z = KZ + PH/2 - 0.135 - i * 0.054
    box(f'lab{i}', (0.105, 0.003, 0.031), (KX - 0.022, -0.0175, z), 'label')
    txt(n, (KX - 0.072, -0.0195, z), 0.0112 if len(n) < 20 else 0.0085, 'tinte', align='LEFT')
    cyl(f'bring{i}', 0.0135, 0.004, (KX + 0.055, -0.018, z), 'eisen', verts=32)
    cyl(f'b{i}', 0.0105, 0.006, (KX + 0.055, -0.0205, z), 'led_rot' if i == 0 else 'messing', verts=32)

# Anbauteile sitzen auf der Rustika-Oberfläche (Quader stehen ~6 cm vor)
for nm in set(bpy.data.objects.keys()) - _before:
    bpy.data.objects[nm].location.y -= 0.062
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes['Background']
tcw = wn.nodes.new('ShaderNodeTexCoord'); sep = wn.nodes.new('ShaderNodeSeparateXYZ')
wn.links.new(tcw.outputs['Generated'], sep.inputs[0])
rw = wn.nodes.new('ShaderNodeValToRGB'); el = rw.color_ramp.elements
el[0].position = 0.5; el[0].color = (0.34, 0.30, 0.40, 1)      # Horizont: Restlicht, leicht violett
el[1].position = 0.85; el[1].color = (0.012, 0.03, 0.10, 1)   # Zenit: tiefes Blau
e2 = rw.color_ramp.elements.new(0.58); e2.color = (0.10, 0.15, 0.34, 1)
wn.links.new(sep.outputs['Z'], rw.inputs['Fac']); wn.links.new(rw.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.0
lp = wn.nodes.new('ShaderNodeLightPath'); mx = wn.nodes.new('ShaderNodeMixShader'); bg2 = wn.nodes.new('ShaderNodeBackground')
wn.links.new(rw.outputs['Color'], bg2.inputs['Color']); bg2.inputs['Strength'].default_value = 0.35
wo = wn.nodes['World Output']
wn.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wn.links.new(bg2.outputs[0], mx.inputs[1]); wn.links.new(bg.outputs[0], mx.inputs[2])
wn.links.new(mx.outputs[0], wo.inputs['Surface'])
bpy.ops.object.light_add(type='SPOT', location=(-7.5, -3.2, 6.2)); sp = bpy.context.object
sp.data.energy = 2600; sp.data.color = (1.0, 0.72, 0.45); sp.data.spot_size = math.radians(120); sp.data.spot_blend = 1.0; sp.data.shadow_soft_size = 0.25
sp.rotation_euler = (math.radians(40), 0, math.radians(-72))
bpy.ops.object.light_add(type='AREA', location=(0, -14, 9)); ar = bpy.context.object
ar.data.energy = 140; ar.data.size = 20; ar.data.color = (0.42, 0.55, 1.0); ar.rotation_euler = (math.radians(60), 0, 0)

bpy.ops.object.camera_add(); cam = bpy.context.object; S.camera = cam; cam.data.dof.use_dof = True
def aim(loc, tgt, lens, focus, f=4.0):
    cam.location = loc; cam.data.lens = lens; cam.data.dof.focus_distance = focus; cam.data.dof.aperture_fstop = f
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
SHOTS = {  # (Kameraort, Ziel, Brennweite, Fokus, Blende)
    'tel':      ((0.9, -8.8, 1.0), (0.2, 0, 6.6), 18, 8.8, 8),
    'telclose': ((1.16, -0.62, 1.5), (1.35, -0.06, 1.44), 30, 0.6, 2.0),
    'pc':       ((-2.2, -10.5, 1.3), (0.6, 0, 5.2), 22, 10.0, 8),
    'pcclose':  ((0.95, -0.96, 1.52), (1.3, -0.06, 1.42), 28, 0.95, 2.4),
}
fly = A.fmt.endswith('fly')
if fly:
    a, b = ('tel', 'telclose') if A.fmt.startswith('tel') else ('pc', 'pcclose')
    vert = A.fmt.startswith('tel')
    S.render.resolution_x, S.render.resolution_y = (A.res, int(A.res * 16/9)) if vert else (int(A.res * 16/9), A.res)
    bpy.ops.object.empty_add(location=SHOTS[a][1]); tgt = bpy.context.object
    tc_ = cam.constraints.new('TRACK_TO'); tc_.target = tgt; tc_.track_axis = 'TRACK_NEGATIVE_Z'; tc_.up_axis = 'UP_Y'
    N = A.frames; S.frame_start, S.frame_end = 1, N
    # Zwischenpunkt: erst auf die Tür zu, dann seitlich zum Klingelbrett
    mid_loc = (0.7, -3.6, 1.35); mid_tgt = (0.6, 0, 2.2)
    keys = [(1, SHOTS[a]), (int(N*0.55), (mid_loc, mid_tgt, (SHOTS[a][2] + SHOTS[b][2]) / 2, 3.6, 4.5)), (N, SHOTS[b])]
    for f, (loc, t, lens, foc, fs) in keys:
        cam.location = loc; tgt.location = t; cam.data.lens = lens; cam.data.dof.focus_distance = foc; cam.data.dof.aperture_fstop = fs
        for obj, path in [(cam, 'location'), (tgt, 'location')]: obj.keyframe_insert(path, frame=f)
        cam.data.keyframe_insert('lens', frame=f); cam.data.dof.keyframe_insert('focus_distance', frame=f); cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
    for fc in (cam.animation_data.action.fcurves[:] + tgt.animation_data.action.fcurves[:] + cam.data.animation_data.action.fcurves[:]):
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
else:
    vert = A.fmt.startswith('tel')
    S.render.resolution_x, S.render.resolution_y = (720, 1280) if vert else (1600, 900)
    aim(*SHOTS[A.fmt])
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = A.samples
S.cycles.use_denoising = True; S.cycles.max_bounces = 6
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = 0.2
S.use_nodes = True; ct = S.node_tree; ct.nodes.clear()
rl = ct.nodes.new('CompositorNodeRLayers'); gl = ct.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'
gl.quality = 'HIGH'; gl.threshold = 0.8; gl.size = 8; gl.mix = -0.7
ld = ct.nodes.new('CompositorNodeLensdist'); ld.inputs[2].default_value = 0.01
co = ct.nodes.new('CompositorNodeComposite')
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], ld.inputs['Image']); ct.links.new(ld.outputs['Image'], co.inputs['Image'])
S.render.image_settings.file_format = 'PNG'
if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
if fly:
    S.render.filepath = f'{A.out}_{A.fmt}/'
    bpy.ops.render.render(animation=True)
else:
    S.render.filepath = f'{A.out}_{A.fmt}.png'
    bpy.ops.render.render(write_still=True)
print('DONE', S.render.filepath)
