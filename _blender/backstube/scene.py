"""Backstube Morgenrot in Blender, matched to src/photos/f05 (1376x768).
Static camera, so the day is composed afterwards from separate light passes (see compose.py).
usage: python3 scene.py OUTDIR [--test] [--only base,s0,...]"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

random.seed(7)
OUT = sys.argv[1]; TEST = '--test' in sys.argv
ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
os.makedirs(OUT, exist_ok=True)
F, CX, Y0, H = 983.0, 688.0, 340.0, 1.7

def X(u, z): return (u - CX) * z / F
def Z(v, z): return H - (v - Y0) * z / F

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection

def mat(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0, noise=0.0, scale=8.0, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8
        n.inputs['Roughness'].default_value = 0.65
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        if noise:
            r = nt.nodes.new('ShaderNodeMapRange')
            r.inputs[1].default_value = 0.3; r.inputs[2].default_value = 0.7
            r.inputs[3].default_value = 1 - noise; r.inputs[4].default_value = 1 + noise * 0.4
            mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'
            mx.inputs[0].default_value = color
            nt.links.new(n.outputs['Fac'], r.inputs[0])
            nt.links.new(r.outputs[0], mx.inputs['Scale'])
            nt.links.new(mx.outputs[0], b.inputs['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
            bp.inputs['Distance'].default_value = 0.03
            nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
            nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

plaster = mat('plaster', (0.66, 0.58, 0.47), 0.85, noise=0.12, scale=3.5, bump=0.35)
ceilm   = mat('ceil', (0.7, 0.65, 0.56), 0.9)
oak     = mat('oak', (0.42, 0.25, 0.12), 0.38, noise=0.3, scale=14)
oakpale = mat('oakpale', (0.62, 0.46, 0.30), 0.5, noise=0.18, scale=18)
floors  = [mat(f'floor{i}', (0.36 * k, 0.20 * k, 0.09 * k), 0.30, noise=0.3, scale=22) for i, k in enumerate((0.75, 0.9, 1.0, 1.12, 1.25))]
black   = mat('black', (0.018, 0.018, 0.018), 0.35, 0.6)
brass   = mat('brass', (0.6, 0.38, 0.14), 0.25, 1.0)
copper  = mat('copper', (0.55, 0.27, 0.13), 0.4, 1.0)
steel   = mat('steel', (0.35, 0.35, 0.36), 0.3, 1.0)
sage    = mat('sage', (0.17, 0.24, 0.18), 0.7, noise=0.1, scale=20)
terra   = mat('terra', (0.46, 0.18, 0.09), 0.8, noise=0.2, scale=9, bump=0.2)
bark    = mat('bark', (0.12, 0.09, 0.06), 0.9, noise=0.3, scale=30, bump=0.6)
leaf    = [mat(f'leaf{i}', c, 0.5) for i, c in enumerate(((0.07, 0.12, 0.045), (0.12, 0.18, 0.08), (0.21, 0.27, 0.16)))]
stones  = [mat(f'stone{i}', c, 0.9, noise=0.35, scale=12, bump=0.7) for i, c in enumerate(((0.36, 0.22, 0.11), (0.26, 0.16, 0.08), (0.45, 0.29, 0.15)))]
soot    = mat('soot', (0.012, 0.009, 0.007), 0.95)
crusts  = [mat(f'crust{i}', c, 0.55, noise=0.4, scale=16, bump=0.5) for i, c in enumerate(((0.46, 0.20, 0.045), (0.62, 0.33, 0.08), (0.24, 0.09, 0.025)))]
berry   = mat('berry', (0.35, 0.015, 0.02), 0.2)
globe   = mat('globe', (0.8, 0.75, 0.65), 0.3)           # emission comes from the 'lamps' light group
globe_e = mat('globe_e', (0.8, 0.75, 0.65), 0.3, emit=(1.0, 0.70, 0.38), strength=4.0)
ember   = mat('ember', (0.1, 0.02, 0.0), 0.8, emit=(1.0, 0.26, 0.03), strength=14)
glass = bpy.data.materials.new('glass'); glass.use_nodes = True
nt = glass.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
gl.inputs['Roughness'].default_value = 0.02; mix.inputs[0].default_value = 0.07
tr.inputs[0].default_value = (0.96, 0.99, 0.98, 1)
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])

def link(o, m=None, group=None):
    col.objects.link(o)
    if m: o.data.materials.append(m)
    if group: o.lightgroup = group
    return o

def mesh(name, verts, faces, m, bevel=0.0, smooth=False, group=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o, m, group)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return o

def prism(pts, z0, z1, m, bevel=0.006):
    n = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh('prism', v, f, m, bevel)

def box(x0, x1, y0, y1, z0, z1, m, bevel=0.006):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, m, bevel)

def cyl(x, y, z0, z1, r, m, r2=None, seg=48, bevel=0.005):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new('c', me), m); o.location = (x, y, (z0 + z1) / 2)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    return o

def tube(p, q, r, m, r2=None):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl(0, 0, -d.length / 2, d.length / 2, r, m, r2, 12, 0)
    o.location = (p + q) / 2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o

def sphere_mesh(sub=3):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me
BALL = sphere_mesh(4)

def ball(loc, scale, m, rot=0.0, lumpy=0.0, group=None):
    me = BALL.copy()
    if lumpy:
        ph = [random.uniform(0, 6.28) for _ in range(3)]
        for v in me.vertices:
            c = v.co
            k = 1 + lumpy * (math.sin(c.x * 5 + ph[0]) * math.sin(c.y * 6 + ph[1]) + math.sin(c.z * 7 + ph[2])) * 0.5
            v.co = c * k
            if v.co.z < -0.45: v.co.z = -0.45
    o = link(bpy.data.objects.new('b', me), m, group)
    o.location = loc; o.scale = scale; o.rotation_euler.z = rot
    return o

# ---------- floor: herringbone ----------
box(-4.6, 3.2, -1.5, 7.9, -0.1, -0.012, floors[0], 0)
L, W = 0.54, 0.09
rot = Matrix.Rotation(math.radians(45), 2)
for i in range(-22, 23):
    for j in range(-45, 46):
        # herringbone lattice: pairs of planks stepping along the diagonal
        ox, oy = i * 2 * L + j * W, j * W
        for (a0, a1, b0, b1) in ((0, L, 0, W), (L, L + W, W - L, W)):
            pts = [Vector((ox + a, oy + b)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
            pts = [rot @ p + Vector((0, 3.5)) for p in pts]
            c = (pts[0] + pts[2]) / 2
            if -2.2 < c.x < 2.9 and 0.9 < c.y < 7.4:
                prism([(p.x, p.y) for p in pts], -0.02, 0.0, random.choice(floors), 0.0015)

# ---------- walls with openings ----------
def wall(p0, p1, openings, zmax, m, thick=0.22, name='wall'):
    """wall from p0 to p1 (xy). openings: (s0, s1, z0, z_spring, arched). Room is on the right-hand side."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0)); d = p1 - p0; ln = d.length; d.normalize()
    n = Vector((-d.y, d.x, 0))                       # points away from the room
    def P(s, z, t): q = p0 + d * s + n * t; return (q.x, q.y, z)
    bm_v, bm_f = [], []
    def quad(a, b, c, e):
        i = len(bm_v); bm_v.extend([a, b, c, e]); bm_f.append((i, i + 1, i + 2, i + 3))
    cuts = {0.0, ln}
    for s0, s1, *_ in openings:
        for k in range(33): cuts.add(s0 + (s1 - s0) * k / 32)
    cuts = sorted(cuts)
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        op = next((o for o in openings if o[0] <= mid <= o[1]), None)
        spans = []
        if not op: spans = [((0, 0), (zmax, zmax))]
        else:
            s0, s1, z0, zs, arched = op; r = (s1 - s0) / 2; cm = (s0 + s1) / 2
            top = lambda s: zs + (math.sqrt(max(r * r - (s - cm) ** 2, 0)) if arched else 0)
            if z0 > 0: spans.append(((0, 0), (z0, z0)))
            spans.append(((top(a), top(b)), (zmax, zmax)))
            for t in (a, b):
                pass
            quad(P(a, top(a), 0), P(b, top(b), 0), P(b, top(b), thick), P(a, top(a), thick))
            if z0 > 0: quad(P(a, z0, 0), P(b, z0, 0), P(b, z0, thick), P(a, z0, thick))
        for (la, lb), (ha, hb) in spans:
            for t in (0, thick):
                quad(P(a, la, t), P(b, lb, t), P(b, hb, t), P(a, ha, t))
    for s0, s1, z0, zs, arched in openings:
        for s in (s0, s1): quad(P(s, z0, 0), P(s, zs, 0), P(s, zs, thick), P(s, z0, thick))
    mesh(name, bm_v, bm_f, m)
    return P

def frame(P, s0, s1, z0, zs, door=False, t=0.13, r=0.028):
    """black steel window frame with arched head, mullions and glass"""
    cm, R = (s0 + s1) / 2, (s1 - s0) / 2
    top = lambda s: zs + math.sqrt(max(R * R - (s - cm) ** 2, 0))
    pts = [P(s0 + r, z0, t), P(s0 + r, zs, t)]
    pts += [P(cm - (R - r) * math.cos(math.pi * k / 40), zs + (R - r) * math.sin(math.pi * k / 40), t) for k in range(41)]
    pts += [P(s1 - r, zs, t), P(s1 - r, z0, t)]
    for a, b in zip(pts, pts[1:]): tube(a, b, r, black)
    tube(P(s0, zs, t), P(s1, zs, t), r, black)
    for k in (1, 2):
        s = s0 + (s1 - s0) * k / 3
        tube(P(s, zs, t), P(s, top(s) - r, t), r * 0.6, black)
    tube(P(s0, z0 + r, t), P(s1, z0 + r, t), r * 1.4, black)
    if door:
        for s in (s0 + (s1 - s0) * 0.34, s1 - 0.09): tube(P(s, z0, t), P(s, zs, t), r, black)
        s = s0 + (s1 - s0) * 0.41
        tube(P(s, 0.85, t - 0.06), P(s, 1.35, t - 0.06), 0.014, brass)
        for z in (0.88, 1.32): tube(P(s, z, t - 0.06), P(s, z, t), 0.01, brass)
    else:
        tube(P(cm, z0, t), P(cm, zs, t), r * 0.7, black)
    v = [P(s0, z0, t + 0.01), P(s1, z0, t + 0.01)] + [P(cm + R * math.cos(math.pi * k / 40), zs + R * math.sin(math.pi * k / 40), t + 0.01) for k in range(41)]
    g = mesh('glass', v, [tuple(range(len(v)))], glass)
    g.visible_shadow = False

ZC = 3.7
# door wall (z = 7.3)
dz = 7.3; xl = -0.55; xr = X(962, dz)
P = wall((xl, dz), (xr, dz), [(X(722, dz) - xl, X(928, dz) - xl, 0.0, Z(208, dz), True)], ZC, plaster)
frame(P, X(722, dz) - xl, X(928, dz) - xl, 0.0, Z(208, dz), door=True)
# angled bay with the big window
a = (xr, dz); b = (2.68, 5.05)
ln = math.dist(a, b)
P = wall(a, b, [(0.22, ln - 0.12, 0.22, 2.62, True)], ZC, plaster)
frame(P, 0.22, ln - 0.12, 0.22, 2.62)
# right wall; a second tall window just outside the picture lets the sun in
P = wall(b, (2.68, -1.5), [(2.9, 4.4, 0.3, 2.5, True)], ZC, plaster)
frame(P, 2.9, 4.4, 0.3, 2.5)
# front wall with the oven niche (z = 6.0)
fz = 6.0; x0 = -4.5; x1 = X(628, fz)
wall((x0, fz), (x1, fz), [(X(250, fz) - x0, X(612, fz) - x0, Z(486, fz), Z(248, fz), False)], ZC, plaster)
wall((x1, fz), (xl, dz), [], ZC, plaster, 0.05)
wall((-4.5, -1.5), (-4.5, fz), [], ZC, plaster)
wall((2.68, -1.5), (-4.5, -1.5), [], ZC, plaster)
box(-4.7, 3.0, -1.7, 7.55, ZC, ZC + 0.15, ceilm)
# niche reveal + service ledge
nx0, nx1, nz0, nz1 = X(250, fz), X(612, fz), Z(486, fz), Z(248, fz)
box(nx0 - 0.04, nx1 + 0.04, fz - 0.07, fz + 0.2, nz0 - 0.06, nz0, oakpale)
box(nx1 - 0.34, nx1 - 0.02, fz - 0.03, fz + 0.01, nz0, nz1, mat('amberglass', (0.55, 0.3, 0.14), 0.12, 0.85))

# ---------- oven room ----------
oz = 7.55
box(nx0 - 0.3, nx1 + 0.05, oz, oz + 0.2, 0, 2.9, plaster)
box(nx0 - 0.4, nx0 - 0.3, fz + 0.2, oz, 0, 2.9, plaster)
box(nx1 + 0.02, nx1 + 0.08, fz + 0.2, oz, 0, 2.9, copper)
box(nx0 - 0.4, nx1 + 0.08, fz + 0.2, oz, nz1 + 0.1, nz1 + 0.2, plaster)
ocx = X(448, 7.2); ow, oh = 0.32, 0.30; obase = Z(425, 7.2)
zz = nz0 - 0.1; row = 0
while zz < nz1 - 0.22:
    xx = X(362, 7.2) - (row % 2) * 0.07
    hh = random.uniform(0.10, 0.14)
    while xx < X(540, 7.2):
        ww = random.uniform(0.15, 0.27)
        mx, mz = xx + ww / 2 - ocx, zz + hh / 2 - obase
        if not (abs(mx) < ow + 0.05 and -0.05 < mz < oh * math.sqrt(max(1 - (mx / (ow + 0.05)) ** 2, 0)) + 0.05):
            box(xx + 0.006, xx + ww - 0.006, 7.18 + random.uniform(-0.03, 0.02), oz, zz + 0.006, zz + hh - 0.006, random.choice(stones), 0.018)
        xx += ww
    zz += hh; row += 1
for k in range(15):
    an = math.pi * k / 14
    o = box(-0.04, 0.04, -0.05, 0.05, -0.065, 0.065, random.choice(stones), 0.012)
    o.location = (ocx + math.cos(an) * (ow + 0.04), 7.15, obase + math.sin(an) * (oh + 0.04)); o.rotation_euler.y = math.pi / 2 - an
box(ocx - ow - 0.1, ocx + ow + 0.1, 7.5, 7.54, obase - 0.1, obase + oh + 0.1, soot)
box(ocx - ow - 0.12, ocx + ow + 0.12, 7.08, 7.3, obase - 0.07, obase, steel)
for k in range(26):
    ball((ocx + random.uniform(-ow, ow) * 0.85, 7.4 + random.uniform(-0.05, 0.05), obase + 0.02), (0.045, 0.045, 0.025), ember, lumpy=0.4, group='oven')
# rack with trays, tall fridge
rx0, rx1 = X(305, 6.9), X(358, 6.9)
for x in (rx0, rx1):
    for y in (6.75, 7.1): tube((x, y, 0), (x, y, 1.85), 0.014, steel)
for k in range(11):
    z = 0.35 + k * 0.14
    box(rx0, rx1, 6.73, 7.12, z, z + 0.012, steel, 0.002)
    if z > 0.9:
        for i in range(3): ball((rx0 + 0.07 + i * 0.12, 6.85, z + 0.04), (0.05, 0.07, 0.035), crusts[i % 3], lumpy=0.1)
box(X(256, 6.7), X(300, 6.7), 6.5, 7.1, 0, Z(265, 6.7), steel, 0.02)

# ---------- bread ----------
def loaf(x, y, z, s=1.0, rot=0.0):
    m = random.choice(crusts)
    ball((x, y, z + 0.038 * s), (0.125 * s, 0.085 * s, 0.075 * s), m, rot, lumpy=0.09)

def bun(x, y, z, s=1.0):
    ball((x, y, z + 0.022 * s), (0.062 * s, 0.052 * s, 0.045 * s), random.choice(crusts[:2]), random.uniform(0, 3), lumpy=0.13)

for v in (300, 378):
    z = Z(v, 5.85); box(-4.45, X(150, 5.85), 5.72, 6.0, z - 0.04, z, oakpale)
    x = X(150, 5.85) - 0.12
    while x > -4.35:
        loaf(x, 5.85, z, random.uniform(0.95, 1.2), random.uniform(-0.5, 0.5) + 1.2); x -= random.uniform(0.17, 0.22)

# ---------- counter + display case ----------
def cx_at(y): return -1.38 + (y - 3.35) * (0.22 / 1.55)
prism([(-3.3, 3.35), (cx_at(3.35), 3.35), (cx_at(4.9), 4.9), (-3.3, 4.9)], 0, 0.86, oakpale)
prism([(-3.3, 3.31), (cx_at(3.31) + 0.03, 3.31), (cx_at(4.95) + 0.03, 4.95), (-3.3, 4.95)], 0.86, 0.9, oakpale, 0.01)
prism([(-1.7, 4.9), (cx_at(4.9), 4.9), (-0.88, 5.93), (-1.5, 5.93)], 0, 0.95, oakpale)
prism([(-3.3, 2.3), (-1.07, 2.3), (-1.1, 3.28), (-3.3, 3.28)], 0, 0.84, oakpale)
prism([(-3.3, 2.26), (-1.04, 2.26), (-1.07, 3.3), (-3.3, 3.3)], 0.84, 0.89, oakpale, 0.012)
gx0 = X(48, 3.45)
case = [(gx0, 3.4), (cx_at(3.4), 3.4), (cx_at(4.7), 4.7), (gx0, 4.7)]
top = 1.43
for p in case: tube((p[0], p[1], 0.9), (p[0], p[1], top), 0.012, steel)
for i in range(4): tube((*case[i], top), (*case[(i + 1) % 4], top), 0.014, steel)
for i in range(4):
    p, q = case[i], case[(i + 1) % 4]
    g = mesh('cg', [(*p, 0.9), (*q, 0.9), (*q, top), (*p, top)], [(0, 1, 2, 3)], glass); g.visible_shadow = False
for zi, z in enumerate((0.91, 1.09, 1.26)):
    prism([(gx0 + 0.02, 3.46), (cx_at(3.46) - 0.04, 3.46), (cx_at(4.65) - 0.04, 4.65), (gx0 + 0.02, 4.65)], z - 0.012, z, steel, 0.002)
    y = 3.54
    while y < 4.6:
        x = cx_at(y) - 0.1
        while x > gx0 + 0.08:
            if zi == 1 and y < 3.9:
                cyl(x, y, z, z + 0.028, 0.05, crusts[1], 0.058, 20)
                for _ in range(5): ball((x + random.uniform(-.028, .028), y + random.uniform(-.028, .028), z + 0.038), (0.014,) * 3, berry)
            else:
                bun(x + random.uniform(-.01, .01), y + random.uniform(-.01, .01), z, random.uniform(0.85, 1.1))
                if zi == 0 and random.random() < 0.6: bun(x, y, z + 0.05, 0.85)
            x -= 0.122
        y += 0.118

# ---------- pendant lamps ----------
lampdefs = [(166, 92, 49, 3.5), (362, 174, 32, 4.8), (467, 214, 25, 5.7)]
for u, v, r, z in lampdefs:
    c = (X(u, z), z, Z(v, z)); rr = r * z / F
    o = ball(c, (rr,) * 3, globe_e, group='lamps')
    o.visible_shadow = False
    tube((c[0], z, c[2] + rr), (c[0], z, ZC), 0.006, black)
    cyl(c[0], z, c[2] + rr - 0.01, c[2] + rr + 0.035, 0.025, brass)

# ---------- olive tree ----------
tx, ty = X(674, 6.7), 6.7
cyl(tx, ty, 0.04, 0.47, 0.17, terra, 0.23); cyl(tx, ty, 0.44, 0.49, 0.245, terra); cyl(tx, ty, 0, 0.04, 0.2, terra)
cyl(tx, ty, 0.47, 0.485, 0.215, soot)
p = Vector((tx, ty, 0.48))
for k in range(5):
    q = Vector((tx + random.uniform(-.035, .035), ty, 0.48 + (k + 1) * 0.22))
    tube(p, q, 0.028 - k * 0.002, bark, 0.026 - k * 0.002); p = q
crown = Vector((tx + 0.03, ty, 1.76))
leafme = []
for m in leaf:
    me = bpy.data.meshes.new('leaf'); me.from_pydata([(0, 0, 0), (0.35, 0.16, 0.03), (1, 0, 0), (0.35, -0.16, 0.03)], [], [(0, 1, 2, 3)]); me.materials.append(m); leafme.append(me)
def foliage(c, rx, rz, n, size):
    for _ in range(n):
        while True:
            d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
            if d.length < 1: break
        o = bpy.data.objects.new('l', random.choice(leafme)); col.objects.link(o)
        o.location = c + Vector((d.x * rx, d.y * rx, d.z * rz))
        o.rotation_euler = (random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(0, 6.28))
        o.scale = (size,) * 3
for k in range(38):
    e = crown + Vector((random.uniform(-.4, .4), random.uniform(-.3, .3), random.uniform(-.42, .46)))
    tube(p, p.lerp(e, 0.55) + Vector((0, 0, 0.05)), 0.008, bark, 0.005); tube(p.lerp(e, 0.55) + Vector((0, 0, 0.05)), e, 0.005, bark, 0.002)
    foliage(e, 0.18, 0.15, 125, 0.085)

# ---------- tables, chairs, bench ----------
def table(x, y, r):
    cyl(x, y, 0.72, 0.752, r, oak, seg=72, bevel=0.01)
    cyl(x, y, 0.02, 0.72, 0.03, black); cyl(x, y, 0, 0.025, r * 0.55, black)
for x, y, r in ((1.46, 3.0, 0.45), (1.62, 4.06, 0.40), (1.72, 5.0, 0.36), (1.12, 2.2, 0.40)):
    table(x, y, r)

def chair(x, y, ang):
    objs = []
    objs.append(box(-0.21, 0.21, -0.21, 0.21, 0.44, 0.475, oak, 0.014))
    for sx in (-0.17, 0.17):
        objs.append(tube((sx, 0.17, 0.45), (sx * 1.06, 0.19, 0), 0.019, oak, 0.015))
        objs.append(tube((sx, -0.17, 0), (sx, -0.17, 0.45), 0.017, oak))
        objs.append(tube((sx, -0.17, 0.45), (sx, -0.23, 0.83), 0.018, oak))
    for k in range(10):
        s0, s1 = -0.19 + k * 0.038, -0.19 + (k + 1) * 0.038
        bend = lambda s: -0.245 + 0.055 * (s / 0.19) ** 2
        objs.append(prism([(s0, bend(s0)), (s1, bend(s1)), (s1, bend(s1) + 0.022), (s0, bend(s0) + 0.022)], 0.72, 0.85, oak, 0.002))
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(ang, 4, 'Z')
    bpy.context.view_layer.update()
    for o in objs: o.matrix_world = M @ o.matrix_world
# the chair back is at local -y; turn it away from the table
for x, y, ang in ((1.12, 4.75, -1.45), (0.98, 3.85, -1.62), (0.82, 2.92, -1.5), (0.66, 2.25, -1.75), (2.12, 4.15, 1.6)):
    chair(x, y, ang)
box(2.26, 2.68, 1.2, 4.9, 0.36, 0.47, sage, 0.04); box(2.56, 2.68, 1.2, 4.9, 0.66, 0.88, sage, 0.04)
box(2.32, 2.68, 1.2, 4.9, 0.0, 0.36, oakpale)

# ---------- small things ----------
def cup(x, y, z):
    cyl(x, y, z, z + 0.006, 0.07, globe); cyl(x, y, z + 0.006, z + 0.075, 0.032, globe, 0.045)
    cyl(x, y, z + 0.066, z + 0.0752, 0.039, soot)
cup(1.34, 2.95, 0.752); cup(1.55, 4.0, 0.752)
box(X(442, 5.2), X(470, 5.2), 5.15, 5.2, 1.1, 1.28, black, 0.01)

# ---------- outside ----------
asphalt = mat('asphalt', (0.07, 0.07, 0.075), 0.7, noise=0.25, scale=30)
paving  = mat('paving', (0.30, 0.28, 0.25), 0.85, noise=0.3, scale=6)
box(-12, 30, 7.55, 10.5, -0.12, -0.03, paving, 0); box(2.75, 30, -8, 7.6, -0.12, -0.04, paving, 0)
box(-30, 45, 10.5, 40, -0.14, -0.05, asphalt, 0)
for x in range(-20, 30, 3): box(x, x + 1.4, 15.0, 15.12, -0.05, -0.045, paving, 0)
for y in (17.0, 18.4): box(-30, 40, y, y + 0.08, -0.05, -0.03, steel, 0)
houses = [mat(f'h{i}', c, 0.85, noise=0.2, scale=2) for i, c in enumerate(((0.35, 0.16, 0.10), (0.55, 0.46, 0.34), (0.30, 0.30, 0.32), (0.48, 0.28, 0.14)))]
winlit = mat('winlit', (0.05, 0.06, 0.08), 0.1, emit=(1.0, 0.62, 0.25), strength=2.2)
windark = mat('windark', (0.04, 0.05, 0.07), 0.05, 0.4)
x = -6.0
while x < 34:
    w = random.uniform(4, 7); h = random.uniform(2.6, 4.4); y = random.uniform(34, 38)
    box(x, x + w - 0.2, y, y + 3, 0, h, random.choice(houses))
    prism([(x - 0.1, y - 0.2), (x + w - 0.1, y - 0.2), (x + w - 0.1, y + 0.5), (x - 0.1, y + 0.5)], h, h + 0.45, soot)
    xx = x + 0.5
    while xx < x + w - 1:
        zz = 0.6
        while zz < h - 0.9:
            lit = random.random() < 0.28
            o = box(xx, xx + 0.55, y - 0.03, y + 0.02, zz, zz + 0.8, winlit if lit else windark, 0)
            if lit: o.lightgroup = 'street'
            zz += 1.25
        xx += 1.15
    x += w
for tx_, ty_, s in ((1.2, 24, 1.0), (5.5, 27, 1.3), (11, 22, 1.1), (17, 25, 1.4), (9.5, 31, 1.5), (23, 28, 1.3), (-3, 30, 1.2)):
    cyl(tx_, ty_, 0, 2.0 * s, 0.11, bark)
    for _ in range(7):
        foliage(Vector((tx_ + random.uniform(-1, 1) * s, ty_ + random.uniform(-.8, .8), (2.4 + random.uniform(-.5, .9)) * s)), 0.9 * s, 0.7 * s, 420, 0.28)
def streetlamp(x, y, h=4.2):
    cyl(x, y, 0, h, 0.05, black); tube((x, y, h), (x - 0.6, y, h + 0.08), 0.03, black)
    o = ball((x - 0.65, y, h + 0.05), (0.2, 0.14, 0.08), mat('sl', (0.3, 0.3, 0.3), 0.4, emit=(1.0, 0.72, 0.42), strength=40), group='street')
for x, y in ((7.6, 13.0), (2.9, 20.0), (15, 20)): streetlamp(x, y)

# ---------- camera ----------
cam = bpy.data.cameras.new('cam'); cam.lens = 36 * F / 1376; cam.sensor_width = 36
cam.shift_y = -(384 - Y0) / 1376
co = bpy.data.objects.new('cam', cam); col.objects.link(co)
co.location = (0, 0, H); co.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co

# ---------- lights ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
rmp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], rmp.inputs[0])
rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (1.25, 1.2, 1.15, 1)
rmp.color_ramp.elements[1].position = 0.5; rmp.color_ramp.elements[1].color = (0.55, 0.68, 0.95, 1)
nt.links.new(rmp.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
w.lightgroup = 'sky'

def area(name, loc, size, power, color, rot, group):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color; l.size = size
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = loc; o.rotation_euler = rot; o.lightgroup = group
    o.visible_camera = False; o.visible_glossy = False
    return o
# window portals: soft daylight into the room
area('pd', (X(825, 7.3), 7.75, 1.5), 1.5, 55, (1, 1, 1), (-math.pi / 2, 0, 0), 'sky')
mid = Vector(((xr + 2.68) / 2, (dz + 5.05) / 2, 1.7)); nrm = Vector((dz - 5.05, 2.68 - xr, 0)).normalized()
o = area('pb', mid + nrm * 0.45, 1.7, 80, (1, 1, 1), (0, 0, 0), 'sky'); o.rotation_euler = (-nrm).to_track_quat('-Z', 'Y').to_euler()
area('ps', (3.0, 1.4, 1.6), 1.4, 45, (1, 1, 1), (0, math.pi / 2, 0), 'sky')
for u, v, r, z in lampdefs:
    l = bpy.data.lights.new('p', 'POINT'); l.energy = 30; l.color = (1.0, 0.66, 0.34); l.shadow_soft_size = r * z / F
    o = bpy.data.objects.new('p', l); col.objects.link(o); o.location = (X(u, z), z, Z(v, z)); o.lightgroup = 'lamps'
area('hid', (0.4, 0.2, 3.5), 1.5, 14, (1.0, 0.72, 0.45), (0, 0, 0), 'lamps')
area('ov', ((nx0 + nx1) / 2, 6.6, nz1 + 0.05), 0.7, 28, (1.0, 0.50, 0.16), (0, 0, 0), 'oven')
l = bpy.data.lights.new('fire', 'POINT'); l.energy = 9; l.color = (1.0, 0.32, 0.05); l.shadow_soft_size = 0.1
o = bpy.data.objects.new('fire', l); col.objects.link(o); o.location = (ocx, 7.38, obase + 0.14); o.lightgroup = 'oven'

# sun positions through the day: (azimuth from +Y towards +X, elevation) in degrees
SUNS = [(22, 14), (31, 20), (40, 26), (50, 31), (60, 35), (71, 36), (82, 32), (92, 26), (101, 19), (109, 13)]
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 7.0; sun.angle = math.radians(1.6); sun.color = (1, 1, 1)
so = bpy.data.objects.new('sun', sun); col.objects.link(so)

vl = bpy.context.view_layer
for g in ('sky', 'lamps', 'oven', 'street'):
    lg = vl.lightgroups.add(); lg.name = g

# ---------- render ----------
sc.render.use_persistent_data = True
sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.use_denoising = True; cy.max_bounces = 6; cy.diffuse_bounces = 4; cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 8; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.caustics_reflective = False; cy.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = (688, 384) if TEST else (1280, 714)
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'

def render(name, samples):
    cy.samples = samples
    sc.render.filepath = f'{OUT}/{name}.exr'
    bpy.ops.render.render(write_still=True)
    print('DONE', name, flush=True)

# base passes: one file per light group via compositor-free approach (one render per group)
def solo(group):
    for o in sc.objects:
        if o.type == 'LIGHT': o.hide_render = o.lightgroup != group
    on = lambda m, s: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].__setattr__('default_value', s)
    on(globe_e, 4.0 if group == 'lamps' else 0.0)
    on(ember, 14 if group == 'oven' else 0.0)
    on(winlit, 2.2 if group == 'street' else 0.0)
    on(bpy.data.materials['sl'], 40 if group == 'street' else 0.0)
    bg.inputs['Strength'].default_value = 1.0 if group == 'sky' else 0.0

for g, smp in (('sky', 96), ('lamps', 72), ('oven', 48), ('street', 32)):
    if ONLY and g not in ONLY: continue
    solo(g); render(g, 24 if TEST else smp)
for i, (az, el) in enumerate(SUNS):
    if ONLY and f's{i}' not in ONLY: continue
    solo('sun'); so.hide_render = False
    az, el = math.radians(az), math.radians(el)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    render(f's{i}', 24 if TEST else 28)
