"""Backstube Morgenrot: Blender-Szene für den Tagesfilm. Zwei Kameras: h (Desktop, wie src/photos/f05)
und v (Telefon, 4:5, ganze Backstube von oben hinten).
python3 scene.py MODE CAM OUT [--test] [--t MIN]
  passes  Lichtpässe: Himmel, Lampen, Ofen, Straße, 7 Sonnenstände (+ anchors.json)
  empty   dieselben Pässe ohne Brot, nur im Ausschnitt um Regale und Vitrine
  masks   Masken der Brotgruppen (m1: Regal oben/unten/Ofenwagen, m2: Vitrine 1-3)
  trails  Lichtspuren der Straße (Nacht)
  layers  Personen und Straßenbahn als Geister-Ebenen, jeweils im Licht ihrer Uhrzeit
  look    Direkt-Render um --t MIN mit allen Personen dieser Zeit (Kontrolle)"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day, people

MODE, CAM, OUT = sys.argv[1:4]
TEST = '--test' in sys.argv
TLOOK = float(sys.argv[sys.argv.index('--t') + 1]) if '--t' in sys.argv else 600
os.makedirs(OUT, exist_ok=True)
random.seed(7)
F, CX, Y0, H = 983.0, 688.0, 340.0, 1.7


def X(u, z): return (u - CX) * z / F
def Z(v, z): return H - (v - Y0) * z / F


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COLL = {}
for n in ('room', 'floor', 'bread', 'people', 'trails'):
    COLL[n] = bpy.data.collections.new(n)
    sc.collection.children.link(COLL[n])
CUR = [COLL['room']]
BREAD = {g: [] for g in day.GROUPS}
BG = [None]
GLASS = []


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
ceilm = mat('ceil', (0.7, 0.65, 0.56), 0.9)
oak = mat('oak', (0.42, 0.25, 0.12), 0.38, noise=0.3, scale=14)
oakpale = mat('oakpale', (0.62, 0.46, 0.30), 0.5, noise=0.18, scale=18)
floors = [mat(f'floor{i}', (0.36 * k, 0.20 * k, 0.09 * k), 0.30, noise=0.3, scale=22) for i, k in enumerate((0.75, 0.9, 1.0, 1.12, 1.25))]
black = mat('black', (0.018, 0.018, 0.018), 0.35, 0.6)
brass = mat('brass', (0.6, 0.38, 0.14), 0.25, 1.0)
copper = mat('copper', (0.55, 0.27, 0.13), 0.4, 1.0)
steel = mat('steel', (0.35, 0.35, 0.36), 0.3, 1.0)
sage = mat('sage', (0.17, 0.24, 0.18), 0.7, noise=0.1, scale=20)
terra = mat('terra', (0.46, 0.18, 0.09), 0.8, noise=0.2, scale=9, bump=0.2)
bark = mat('bark', (0.12, 0.09, 0.06), 0.9, noise=0.3, scale=30, bump=0.6)
leaf = [mat(f'leaf{i}', c, 0.5) for i, c in enumerate(((0.07, 0.12, 0.045), (0.12, 0.18, 0.08), (0.21, 0.27, 0.16)))]
stones = [mat(f'stone{i}', c, 0.9, noise=0.35, scale=12, bump=0.7) for i, c in enumerate(((0.36, 0.22, 0.11), (0.26, 0.16, 0.08), (0.45, 0.29, 0.15)))]
soot = mat('soot', (0.012, 0.009, 0.007), 0.95)
crusts = [mat(f'crust{i}', c, 0.55, noise=0.4, scale=16, bump=0.5) for i, c in enumerate(((0.46, 0.20, 0.045), (0.62, 0.33, 0.08), (0.24, 0.09, 0.025)))]
berry = mat('berry', (0.35, 0.015, 0.02), 0.2)
globe = mat('globe', (0.8, 0.75, 0.65), 0.3)
globe_e = mat('globe_e', (0.8, 0.75, 0.65), 0.3, emit=(1.0, 0.70, 0.38), strength=4.0)
ember = mat('ember', (0.1, 0.02, 0.0), 0.8, emit=(1.0, 0.26, 0.03), strength=14)
glass = bpy.data.materials.new('glass'); glass.use_nodes = True
nt = glass.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy')
gl.inputs['Roughness'].default_value = 0.02; mix.inputs[0].default_value = 0.07
tr.inputs[0].default_value = (0.96, 0.99, 0.98, 1)
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])


def link(o, m=None):
    CUR[0].objects.link(o)
    if m: o.data.materials.append(m)
    if BG[0]: BREAD[BG[0]].append(o)
    return o


def mesh(name, verts, faces, m, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me), m)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return o


def prism_vf(pts, z0, z1):
    n = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return v, f


def prism(pts, z0, z1, m, bevel=0.006):
    v, f = prism_vf(pts, z0, z1)
    return mesh('prism', v, f, m, bevel)


def box(x0, x1, y0, y1, z0, z1, m, bevel=0.006):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, m, bevel)


class Acc:
    """viele kleine Teile in ein Objekt (schneller beim Rendern)"""
    def __init__(s): s.v, s.f, s.mi, s.mats = [], [], [], []

    def add(s, verts, faces, m):
        if m not in s.mats: s.mats.append(m)
        k = s.mats.index(m); n = len(s.v)
        s.v.extend(verts); s.f.extend(tuple(i + n for i in f) for f in faces); s.mi.extend([k] * len(faces))

    def build(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.mi); me.update()
        return link(bpy.data.objects.new(name, me))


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


def sphere_mesh(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


BALLS = {k: sphere_mesh(k) for k in (2, 3, 4)}


def ball(loc, scale, m, rot=0.0, lumpy=0.0, sub=3):
    me = BALLS[sub].copy()
    if lumpy:
        ph = [random.uniform(0, 6.28) for _ in range(3)]
        for v in me.vertices:
            c = v.co
            k = 1 + lumpy * (math.sin(c.x * 5 + ph[0]) * math.sin(c.y * 6 + ph[1]) + math.sin(c.z * 7 + ph[2])) * 0.5
            v.co = c * k
            if v.co.z < -0.45: v.co.z = -0.45
    o = link(bpy.data.objects.new('b', me), m)
    o.location = loc; o.scale = scale; o.rotation_euler.z = rot
    return o


# ---------- floor: herringbone ----------
CUR[0] = COLL['floor']
box(-4.6, 3.2, -1.5, 7.9, -0.1, -0.012, floors[0], 0)
PL = Acc()
L, W = 0.54, 0.09
rot = Matrix.Rotation(math.radians(45), 2)
for i in range(-22, 23):
    for j in range(-45, 46):
        ox, oy = i * 2 * L + j * W, j * W
        for (a0, a1, b0, b1) in ((0, L, 0, W), (L, L + W, W - L, W)):
            pts = [Vector((ox + a, oy + b)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
            pts = [rot @ p + Vector((0, 3.5)) for p in pts]
            c = (pts[0] + pts[2]) / 2
            if -4.4 < c.x < 2.9 and -0.6 < c.y < 7.4:
                PL.add(*prism_vf([(p.x, p.y) for p in pts], -0.02, 0.0), random.choice(floors))
pl = PL.build('planks'); md = pl.modifiers.new('b', 'BEVEL'); md.width = 0.0015; md.segments = 1
CUR[0] = COLL['room']


# ---------- walls with openings ----------
def wall(p0, p1, openings, zmax, m, thick=0.22, name='wall'):
    """wall from p0 to p1 (xy). openings: (s0, s1, z0, z_spring, arched). Room is on the right-hand side."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0)); d = p1 - p0; ln = d.length; d.normalize()
    n = Vector((-d.y, d.x, 0))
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
    g.visible_shadow = False; GLASS.append(g)


ZC = 3.7
dz = 7.3; xl = -0.55; xr = X(962, dz)
P = wall((xl, dz), (xr, dz), [(X(722, dz) - xl, X(928, dz) - xl, 0.0, Z(208, dz), True)], ZC, plaster)
frame(P, X(722, dz) - xl, X(928, dz) - xl, 0.0, Z(208, dz), door=True)
a = (xr, dz); b = (2.68, 5.05)
ln = math.dist(a, b)
P = wall(a, b, [(0.22, ln - 0.12, 0.22, 2.62, True)], ZC, plaster)
frame(P, 0.22, ln - 0.12, 0.22, 2.62)
P = wall(b, (2.68, -1.5), [(2.9, 4.4, 0.3, 2.5, True)], ZC, plaster)
frame(P, 2.9, 4.4, 0.3, 2.5)
fz = 6.0; x0 = -4.5; x1 = X(628, fz)
wall((x0, fz), (x1, fz), [(X(250, fz) - x0, X(612, fz) - x0, Z(486, fz), Z(248, fz), False)], ZC, plaster)
wall((x1, fz), (xl, dz), [], ZC, plaster, 0.05)
wall((-4.5, -1.5), (-4.5, fz), [], ZC, plaster)
wall((2.68, -1.5), (-4.5, -1.5), [], ZC, plaster)
box(-4.7, 3.0, -1.7, 7.55, ZC, ZC + 0.15, ceilm)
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
    ball((ocx + random.uniform(-ow, ow) * 0.85, 7.4 + random.uniform(-0.05, 0.05), obase + 0.02), (0.045, 0.045, 0.025), ember, lumpy=0.4, sub=2)
rx0, rx1 = X(305, 6.9), X(358, 6.9)
for x in (rx0, rx1):
    for y in (6.75, 7.1): tube((x, y, 0), (x, y, 1.85), 0.014, steel)
for k in range(11):
    z = 0.35 + k * 0.14
    box(rx0, rx1, 6.73, 7.12, z, z + 0.012, steel, 0.002)
    if z > 0.9:
        CUR[0] = COLL['bread']; BG[0] = 'rack'
        for i in range(3): ball((rx0 + 0.07 + i * 0.12, 6.85, z + 0.04), (0.05, 0.07, 0.035), crusts[i % 3], lumpy=0.1)
        CUR[0] = COLL['room']; BG[0] = None
box(X(256, 6.7), X(300, 6.7), 6.5, 7.1, 0, Z(265, 6.7), steel, 0.02)


# ---------- bread ----------
def loaf(x, y, z, s=1.0, rot=0.0):
    ball((x, y, z + 0.038 * s), (0.125 * s, 0.085 * s, 0.075 * s), random.choice(crusts), rot, lumpy=0.09, sub=4)


def bun(x, y, z, s=1.0):
    ball((x, y, z + 0.022 * s), (0.062 * s, 0.052 * s, 0.045 * s), random.choice(crusts[:2]), random.uniform(0, 3), lumpy=0.13)


for v, g in ((300, 'shelf_hi'), (378, 'shelf_lo')):
    z = Z(v, 5.85); box(-4.45, X(150, 5.85), 5.72, 6.0, z - 0.04, z, oakpale)
    x = X(150, 5.85) - 0.12
    CUR[0] = COLL['bread']; BG[0] = g
    while x > -4.35:
        loaf(x, 5.85, z, random.uniform(0.95, 1.2), random.uniform(-0.5, 0.5) + 1.2); x -= random.uniform(0.17, 0.22)
    CUR[0] = COLL['room']; BG[0] = None


# ---------- counter + display case ----------
def cx_at(y): return -1.38 + (y - 3.35) * (0.22 / 1.55)


CX0 = -2.55  # Theke 1,1 m tief, dahinter Gang für das Personal
prism([(CX0, 3.35), (cx_at(3.35), 3.35), (cx_at(4.9), 4.9), (CX0, 4.9)], 0, 0.86, oakpale)
prism([(CX0 - 0.03, 3.31), (cx_at(3.31) + 0.03, 3.31), (cx_at(4.95) + 0.03, 4.95), (CX0 - 0.03, 4.95)], 0.86, 0.9, oakpale, 0.01)
prism([(-1.7, 4.9), (cx_at(4.9), 4.9), (-0.88, 5.93), (-1.5, 5.93)], 0, 0.95, oakpale)
prism([(CX0, 2.3), (-1.07, 2.3), (-1.1, 3.28), (CX0, 3.28)], 0, 0.84, oakpale)
prism([(CX0 - 0.03, 2.26), (-1.04, 2.26), (-1.07, 3.3), (CX0 - 0.03, 3.3)], 0.84, 0.89, oakpale, 0.012)
# Rückwand: Arbeitstheke, Kaffeemaschine, Tafel ohne Schrift
box(-4.5, -3.92, 1.0, 5.55, 0, 0.9, oakpale); box(-4.52, -3.88, 0.98, 5.57, 0.9, 0.94, oakpale, 0.01)
box(-4.42, -3.98, 2.55, 3.25, 0.94, 1.4, steel, 0.02); box(-4.40, -4.0, 2.6, 3.2, 1.4, 1.46, black, 0.01)
for yy in (2.75, 3.05): tube((-4.05, yy, 1.12), (-3.93, yy, 1.12), 0.018, black)
for yy in (3.6, 3.8, 4.0): cyl(-4.2, yy, 0.94, 1.12, 0.07, mat('jar', (0.75, 0.72, 0.66), 0.15), seg=24)
box(-4.5, -4.47, 2.2, 3.9, 1.75, 2.55, mat('board', (0.035, 0.04, 0.035), 0.8, noise=0.25, scale=6), 0.004)
box(-4.5, -4.44, 2.17, 3.93, 1.72, 2.58, oak, 0.004)
# auf der Theke: Kasse, Brotbrett, Glasglocke
box(-2.25, -1.85, 2.55, 2.95, 0.89, 0.97, black, 0.01); box(-2.18, -1.92, 2.62, 2.66, 0.97, 1.17, black, 0.006)
box(-1.75, -1.3, 2.45, 2.75, 0.89, 0.92, oak, 0.008)
cyl(-1.55, 2.6, 0.92, 0.94, 0.17, globe, seg=40)
gx0 = X(48, 3.45)
case = [(gx0, 3.4), (cx_at(3.4), 3.4), (cx_at(4.7), 4.7), (gx0, 4.7)]
top = 1.43
for p in case: tube((p[0], p[1], 0.9), (p[0], p[1], top), 0.012, steel)
for i in range(4): tube((*case[i], top), (*case[(i + 1) % 4], top), 0.014, steel)
for i in range(4):
    p, q = case[i], case[(i + 1) % 4]
    g = mesh('cg', [(*p, 0.9), (*q, 0.9), (*q, top), (*p, top)], [(0, 1, 2, 3)], glass); g.visible_shadow = False; GLASS.append(g)
for zi, z in enumerate((0.91, 1.09, 1.26)):
    prism([(gx0 + 0.02, 3.46), (cx_at(3.46) - 0.04, 3.46), (cx_at(4.65) - 0.04, 4.65), (gx0 + 0.02, 4.65)], z - 0.012, z, steel, 0.002)
    CUR[0] = COLL['bread']; BG[0] = f'case{zi}'
    y = 3.54
    while y < 4.6:
        x = cx_at(y) - 0.1
        while x > gx0 + 0.08:
            if zi == 1 and y < 3.9:
                cyl(x, y, z, z + 0.028, 0.05, crusts[1], 0.058, 20)
                for _ in range(5): ball((x + random.uniform(-.028, .028), y + random.uniform(-.028, .028), z + 0.038), (0.014,) * 3, berry, sub=2)
            else:
                bun(x + random.uniform(-.01, .01), y + random.uniform(-.01, .01), z, random.uniform(0.85, 1.1))
                if zi == 0 and random.random() < 0.6: bun(x, y, z + 0.05, 0.85)
            x -= 0.122
        y += 0.118
    CUR[0] = COLL['room']; BG[0] = None

# ---------- pendant lamps ----------
lampdefs = [(166, 92, 49, 3.5), (362, 174, 32, 4.8), (467, 214, 25, 5.7)]
for u, v, r, z in lampdefs:
    c = (X(u, z), z, Z(v, z)); rr = r * z / F
    o = ball(c, (rr,) * 3, globe_e, sub=4)
    o.visible_shadow = False
    tube((c[0], z, c[2] + rr), (c[0], z, ZC), 0.006, black)
    cyl(c[0], z, c[2] + rr - 0.01, c[2] + rr + 0.035, 0.025, brass)

# ---------- olive tree + leaves ----------
LV = Acc()
LEAF = [Vector(p) for p in ((0, 0, 0), (0.35, 0.16, 0.03), (1, 0, 0), (0.35, -0.16, 0.03))]


def foliage(c, rx, rz, n, size):
    for _ in range(n):
        while True:
            d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
            if d.length < 1: break
        loc = c + Vector((d.x * rx, d.y * rx, d.z * rz))
        R = Matrix.Translation(loc) @ Euler((random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), random.uniform(0, 6.28))).to_matrix().to_4x4() @ Matrix.Scale(size, 4)
        LV.add([tuple(R @ p) for p in LEAF], [(0, 1, 2, 3)], random.choice(leaf))


tx, ty = X(674, 6.7), 6.7
cyl(tx, ty, 0.04, 0.47, 0.17, terra, 0.23); cyl(tx, ty, 0.44, 0.49, 0.245, terra); cyl(tx, ty, 0, 0.04, 0.2, terra)
cyl(tx, ty, 0.47, 0.485, 0.215, soot)
p = Vector((tx, ty, 0.48))
for k in range(5):
    q = Vector((tx + random.uniform(-.035, .035), ty, 0.48 + (k + 1) * 0.22))
    tube(p, q, 0.028 - k * 0.002, bark, 0.026 - k * 0.002); p = q
crown = Vector((tx + 0.03, ty, 1.76))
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


for x, y, ang in ((1.12, 4.75, -1.45), (0.98, 3.85, -1.62), (0.82, 2.92, -1.5), (0.66, 2.25, -1.75), (2.12, 4.15, 1.6)):
    chair(x, y, ang)
box(2.26, 2.68, 1.2, 4.9, 0.36, 0.47, sage, 0.04); box(2.56, 2.68, 1.2, 4.9, 0.66, 0.88, sage, 0.04)
box(2.32, 2.68, 1.2, 4.9, 0.0, 0.36, oakpale)


def cup(x, y, z):
    cyl(x, y, z, z + 0.006, 0.07, globe); cyl(x, y, z + 0.006, z + 0.075, 0.032, globe, 0.045)
    cyl(x, y, z + 0.066, z + 0.0752, 0.039, soot)


cup(1.34, 2.95, 0.752); cup(1.55, 4.0, 0.752)
box(X(442, 5.2), X(470, 5.2), 5.15, 5.2, 1.1, 1.28, black, 0.01)

# ---------- outside ----------
asphalt = mat('asphalt', (0.07, 0.07, 0.075), 0.7, noise=0.25, scale=30)
paving = mat('paving', (0.30, 0.28, 0.25), 0.85, noise=0.3, scale=6)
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
            box(xx, xx + 0.55, y - 0.03, y + 0.02, zz, zz + 0.8, winlit if random.random() < 0.28 else windark, 0)
            zz += 1.25
        xx += 1.15
    x += w
for tx_, ty_, s in ((1.2, 24, 1.0), (5.5, 27, 1.3), (11, 22, 1.1), (17, 25, 1.4), (9.5, 31, 1.5), (23, 28, 1.3), (-3, 30, 1.2)):
    cyl(tx_, ty_, 0, 2.0 * s, 0.11, bark)
    for _ in range(7):
        foliage(Vector((tx_ + random.uniform(-1, 1) * s, ty_ + random.uniform(-.8, .8), (2.4 + random.uniform(-.5, .9)) * s)), 0.9 * s, 0.7 * s, 420, 0.28)
streetlamp_m = mat('sl', (0.3, 0.3, 0.3), 0.4, emit=(1.0, 0.72, 0.42), strength=40)
for x, y in ((7.6, 13.0), (2.9, 20.0), (15, 20)):
    hh = 4.2
    cyl(x, y, 0, hh, 0.05, black); tube((x, y, hh), (x - 0.6, y, hh + 0.08), 0.03, black)
    ball((x - 0.65, y, hh + 0.05), (0.2, 0.14, 0.08), streetlamp_m)
LV.build('leaves')

# ---------- cameras ----------
CAMS = {
    'h': dict(loc=(0, 0, H), rot=(90, 0, 0), lens=36 * F / 1376, sx=0, sy=-(384 - Y0) / 1376, res=(1120, 625)),
    'v': dict(loc=(-0.7, -1.25, 3.0), rot=(80, 0, -1.5), lens=27, sx=0, sy=-0.17, res=(720, 900)),
}
cfg = CAMS[CAM]
if os.environ.get('VCAM'):
    x_, y_, z_, pitch, lens, yaw, sy = map(float, os.environ['VCAM'].split(','))
    cfg.update(loc=(x_, y_, z_), rot=(pitch, 0, yaw), lens=lens, sy=sy)
cam = bpy.data.cameras.new('cam'); cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
cam.lens = cfg['lens']   # Brennweite bezogen auf 36 mm Bildbreite
cam.shift_x, cam.shift_y = cfg['sx'], cfg['sy']
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
co.location = cfg['loc']; co.rotation_euler = tuple(math.radians(a) for a in cfg['rot']); sc.camera = co
bpy.context.view_layer.update()

# ---------- lights ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
rmp = nt.nodes.new('ShaderNodeValToRGB'); tint = nt.nodes.new('ShaderNodeVectorMath'); tint.operation = 'MULTIPLY'
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], rmp.inputs[0])
rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (1.25, 1.2, 1.15, 1)
rmp.color_ramp.elements[1].position = 0.5; rmp.color_ramp.elements[1].color = (0.55, 0.68, 0.95, 1)
tint.inputs[1].default_value = (1, 1, 1)
nt.links.new(rmp.outputs[0], tint.inputs[0]); nt.links.new(tint.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
LIGHTS = {'sky': [], 'lamps': [], 'oven': [], 'street': []}
EMIT = {'lamps': [(globe_e, 4.0)], 'oven': [(ember, 14.0)], 'street': [(winlit, 2.2), (streetlamp_m, 40.0)]}


def addlight(group, kind, loc, power, color, size=0.0, rot=(0, 0, 0)):
    l = bpy.data.lights.new(group, kind); l.energy = power; l.color = color
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new(group, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    if kind == 'AREA': o.visible_camera = False; o.visible_glossy = False
    LIGHTS[group].append((o, power, Vector(color)))
    return o


addlight('sky', 'AREA', (X(825, 7.3), 7.75, 1.5), 55, (1, 1, 1), 1.5, (-math.pi / 2, 0, 0))
mid = Vector(((xr + 2.68) / 2, (dz + 5.05) / 2, 1.7)); nrm = Vector((dz - 5.05, 2.68 - xr, 0)).normalized()
addlight('sky', 'AREA', mid + nrm * 0.45, 80, (1, 1, 1), 1.7, (-nrm).to_track_quat('-Z', 'Y').to_euler())
addlight('sky', 'AREA', (3.0, 1.4, 1.6), 45, (1, 1, 1), 1.4, (0, math.pi / 2, 0))
for u, v, r, z in lampdefs:
    addlight('lamps', 'POINT', (X(u, z), z, Z(v, z)), 30, (1.0, 0.66, 0.34), r * z / F)
addlight('lamps', 'AREA', (0.4, 0.2, 3.5), 14, (1.0, 0.72, 0.45), 1.5)
addlight('oven', 'AREA', ((nx0 + nx1) / 2, 6.6, nz1 + 0.05), 28, (1.0, 0.50, 0.16), 0.7)
addlight('oven', 'POINT', (ocx, 7.38, obase + 0.14), 9, (1.0, 0.32, 0.05), 0.1)
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 7.0; sun.angle = math.radians(1.6)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)


def emit(m, s): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = s


def aim_sun(d):
    so.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler()


def solo(group, sun_i=None):
    """nur eine Lichtgruppe mit Grundstärke (für die Pässe)"""
    for g, lst in LIGHTS.items():
        for o, p, c in lst: o.hide_render = g != group
    for g, lst in EMIT.items():
        for m, s in lst: emit(m, s if g == group else 0.0)
    bg.inputs['Strength'].default_value = 1.0 if group == 'sky' else 0.0
    tint.inputs[1].default_value = (1, 1, 1)
    so.hide_render = sun_i is None
    if sun_i is not None:
        az, el = (math.radians(a) for a in day.SUNS[sun_i])
        aim_sun((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        sun.energy = 7.0; sun.color = (1, 1, 1)


def apply_light(t):
    """alle Lichter so, wie compose.py sie um t mischt"""
    Lt = day.lights(t)
    sk = Lt['sky']; m = float(max(sk))
    bg.inputs['Strength'].default_value = 1.0
    tint.inputs[1].default_value = tuple(float(c) for c in sk)
    for o, p, c in LIGHTS['sky']:
        o.hide_render = False; o.data.energy = p * m; o.data.color = tuple(float(x) / m for x in sk)
    for g in ('lamps', 'oven', 'street'):
        for o, p, c in LIGHTS[g]: o.hide_render = False; o.data.energy = p * Lt[g]
        for mm, s in EMIT[g]: emit(mm, s * Lt[g])
    k = Lt['sun_w']
    so.hide_render = k <= 0
    if k > 0:
        d, _ = day.sun_dir(t); aim_sun(d)
        c = Lt['sun_c']; mc = float(max(c))
        sun.energy = 7.0 * k * mc; sun.color = tuple(float(x) / mc for x in c)
    return Lt


# ---------- render ----------
sc.render.engine = 'CYCLES'; cy = sc.cycles
sc.render.use_persistent_data = True
cy.device = 'CPU'; cy.use_denoising = True; cy.max_bounces = 5; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transparent_max_bounces = 12
cy.sample_clamp_indirect = 8; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
cy.caustics_reflective = False; cy.caustics_refractive = False
rx, ry = cfg['res']
sc.render.resolution_x, sc.render.resolution_y = (rx // 2, ry // 2) if TEST else (rx, ry)
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'
SAMPLES = dict(sky=48, lamps=40, oven=24, street=16, sun=16, layer=40)


def render(name, samples):
    cy.samples = max(4, samples // 4) if TEST else samples
    sc.render.filepath = f'{OUT}/{name}.exr'
    bpy.ops.render.render(write_still=True)
    print('DONE', name, flush=True)


def proj(p):
    c = world_to_camera_view(sc, co, Vector(p))
    return c.x, 1 - c.y, c.z


def border(points, margin=0.015):
    xs, ys = [], []
    for p in points:
        x, y, zc = proj(p)
        if zc > 0: xs.append(x); ys.append(y)
    if not xs: return False
    x0, x1 = max(0, min(xs) - margin), min(1, max(xs) + margin)
    y0, y1 = max(0, min(ys) - margin), min(1, max(ys) + margin)
    if x1 - x0 < 0.003 or y1 - y0 < 0.003: return False
    sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x = x0, x1
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0
    return True


def holdout(room=True, floor=True, bread=True):
    lc = bpy.context.view_layer.layer_collection.children
    lc['room'].holdout = room; lc['floor'].holdout = floor; lc['bread'].holdout = bread
    for g in GLASS: g.visible_camera = False
    sc.render.film_transparent = True


def bread_objs(): return [o for g in day.GROUPS for o in BREAD[g]]


if MODE in ('passes', 'anchors'):
    an = dict(oven=proj((ocx, 7.12, obase + oh)), niche_tl=proj((nx0, fz, nz1)), niche_br=proj((nx1, fz, nz0)),
              res=[sc.render.resolution_x, sc.render.resolution_y])
    json.dump(an, open(f'{OUT}/anchors.json', 'w'))
    for g in (('sky', 'lamps', 'oven', 'street') if MODE == 'passes' else ()):
        solo(g); render(g, SAMPLES[g])
    for i in (range(len(day.SUNS)) if MODE == 'passes' else ()):
        solo(None, i); render(f's{i}', SAMPLES['sun'])

elif MODE == 'empty':
    pts = [o.matrix_world @ Vector(c) for o in bread_objs() for c in o.bound_box]
    border(pts, 0.03)
    for o in bread_objs(): o.hide_render = True
    for g in ('sky', 'lamps', 'oven', 'street'):
        solo(g); render('e_' + g, SAMPLES[g])
    for i in range(len(day.SUNS)):
        solo(None, i); render(f'e_s{i}', SAMPLES['sun'])

elif MODE == 'masks':
    holdout(room=True, floor=True, bread=False)
    for lst in LIGHTS.values():
        for o, *_ in lst: o.hide_render = True
    so.hide_render = True; bg.inputs['Strength'].default_value = 0
    for g, lst in EMIT.items():
        for m, s in lst: emit(m, 0)
    cy.use_denoising = False
    for name, groups in (('m1', ('shelf_hi', 'shelf_lo', 'rack')), ('m2', ('case0', 'case1', 'case2'))):
        for o in bread_objs(): o.hide_render = True
        for k, g in enumerate(groups):
            col = [0, 0, 0]; col[k] = 1
            m = mat('mask', (0, 0, 0), 1.0, emit=tuple(col), strength=1.0)
            for o in BREAD[g]:
                o.hide_render = False; o.data.materials.clear(); o.data.materials.append(m)
        render(name, 16)

elif MODE == 'trails':
    holdout()
    for lst in LIGHTS.values():
        for o, *_ in lst: o.hide_render = True
    so.hide_render = True; bg.inputs['Strength'].default_value = 0
    for g, lst in EMIT.items():
        for m, s in lst: emit(m, 0)
    CUR[0] = COLL['trails']
    defs = {'cars_w': [((-40, 12.3, 0.64), (70, 12.3, 0.64), 0.011, (1.0, 0.86, 0.62), 40)],
            'cars_r': [((-40, 14.1, 0.76), (70, 14.1, 0.76), 0.011, (1.0, 0.1, 0.04), 40)],
            'tram': [((-40, 16.5, 1.95), (70, 16.5, 1.95), 0.03, (0.9, 0.94, 1.0), 5)]}
    built = {}
    for name, segs in defs.items():
        built[name] = []
        for p, q, r, c, s in segs:
            o = tube(p, q, r, mat('trail', (0, 0, 0), 1.0, emit=c, strength=s)); o.visible_shadow = False
            built[name].append(o)
    for name in defs:
        for n2, objs in built.items():
            for o in objs: o.hide_render = n2 != name
        render('t_' + name, 16)

elif MODE in ('layers', 'look'):
    if MODE == 'layers':
        holdout(room=True, floor=True, bread=False)
        for o in bread_objs(): o.visible_camera = False
    meta, made, jobs = [], [], []
    if os.environ.get('ONLY') and os.path.exists(f'{OUT}/layers.json'):  # nur einzelne Ebenen neu: Rest behalten
        meta = [m for m in json.load(open(f'{OUT}/layers.json')) if m['id'] not in os.environ['ONLY'].split(',')]
    for ev in people.EVENTS:
        for k, (t0, t1, (x, y, yaw), kind) in enumerate(ev['states']):
            jobs.append(('p', f"{ev['id']}_{k}", t0, t1, (ev, kind, x, y, yaw)))
    for k, (t0, t1) in enumerate(people.TRAMS):
        jobs.append(('t', f'tram_{k}', t0, t1, None))
    if MODE == 'look':
        jobs = [j for j in jobs if j[2] - 3 <= TLOOK <= j[3] + 3]
    if os.environ.get('ONLY'):
        jobs = [j for j in jobs if j[1] in os.environ['ONLY'].split(',')]
    for kind_, jid, t0, t1, arg in jobs:
        tm = (t0 + t1) / 2 if MODE == 'layers' else TLOOK
        Lt = apply_light(tm)
        if kind_ == 'p':
            ev, kind, x, y, yaw = arg
            objs, hgt = people.build(jid, people.O[ev['o']], kind, x, y, yaw, COLL['people'])
            pts = [(x + dx, y + dy, zz) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5) for zz in (0, hgt + 0.1)]
            fx, fy, _ = proj((x, y, 0)); ex, ey, _ = proj((x + 0.32, y, 0)); gx, gy, _ = proj((x, y + 0.22, 0))
            foot = [fx, fy, math.hypot(ex - fx, ey - fy), math.hypot(gx - fx, gy - fy)]
        else:
            objs = people.tram(COLL['people'], 1.5 * Lt['street'] + 0.15)
            pts = [(xx, yy, zz) for xx in (-9, 23) for yy in (16.5, 18.9) for zz in (0, 3.6)]
            foot = None
        if MODE == 'look':
            made += objs
            continue
        ok = border(pts, 0.03); print('JOB', jid, ok, flush=True)
        if ok:
            render('L_' + jid, SAMPLES['layer'])
            meta.append(dict(id=jid, t0=t0, t1=t1, file=f'L_{jid}.exr', foot=foot))
            json.dump(meta, open(f'{OUT}/layers.json', 'w'), indent=0)
        for o in objs:
            d_ = o.data; bpy.data.objects.remove(o)
            if d_ and d_.users == 0:
                (bpy.data.metaballs if d_.__class__.__name__ == 'MetaBall' else bpy.data.meshes).remove(d_)
    if MODE == 'look':
        apply_light(TLOOK)
        render(f'look_{CAM}_{int(TLOOK)}', 64)
