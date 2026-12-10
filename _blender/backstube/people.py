"""Personen als Metaball-Figuren und ihr Tagesablauf (Geister bei Langzeitbelichtung).
Alle Personen sind erfunden. Koordinaten: Raum aus scene.py, y zeigt vom Betrachter zur Tür."""
import bpy, math
from mathutils import Vector
from day import H


def face(dx, dy):
    return math.atan2(-dx, dy)


# ---------- Orte ----------
C1, C2 = (-0.88, 4.25, face(-1, 0.08)), (-0.84, 3.55, face(-1, 0.05))
QA, QB = (-0.2, 5.05, face(-0.8, -0.6)), (0.4, 5.65, face(-0.7, -0.7))
IN, OUT = (0.75, 6.25, face(-0.5, -1)), (0.6, 5.95, face(0.45, 1))
S1, S2, S3 = (-3.45, 4.2, face(1, 0)), (-3.4, 3.3, face(1, 0.1)), (-3.85, 5.3, face(0, 1))
BK1, BK1b, BK2 = (-1.55, 6.5, face(0, -1)), (-1.2, 6.55, face(-0.3, -1)), (-1.76, 6.72, face(0, 1))
CH_A, CH_B = (0.95, 3.85, face(1, 0.15)), (2.16, 4.15, face(-1, -0.1))
CH_C, BENCH = (0.79, 2.92, face(1, 0.1)), (2.45, 3.05, face(-1, 0))
CHILD = (-0.55, 4.7, face(-1, -0.35))
WIPE = (0.92, 3.4, face(1, -0.45))

# ---------- Kleidung ----------
SK = [(0.80, 0.58, 0.45), (0.62, 0.42, 0.30), (0.36, 0.23, 0.15), (0.88, 0.69, 0.57), (0.50, 0.33, 0.22)]
O = {
    'baker':    dict(h=1.80, top=(0.86, 0.85, 0.82), legs=(0.12, 0.12, 0.13), shoes=(0.08, 0.08, 0.08), skin=SK[0], hair=(0.16, 0.10, 0.06), apron=(0.70, 0.62, 0.50)),
    'staff':    dict(h=1.66, top=(0.20, 0.27, 0.22), legs=(0.10, 0.10, 0.11), shoes=(0.75, 0.73, 0.70), skin=SK[3], hair=(0.35, 0.20, 0.10), apron=(0.72, 0.64, 0.52), long_hair=True),
    'commuter': dict(h=1.78, top=(0.33, 0.35, 0.37), legs=(0.13, 0.15, 0.22), shoes=(0.30, 0.20, 0.12), skin=SK[1], hair=(0.05, 0.04, 0.03)),
    'rushA':    dict(h=1.70, top=(0.10, 0.36, 0.20), legs=(0.08, 0.08, 0.09), shoes=(0.07, 0.07, 0.07), skin=SK[0], hair=(0.45, 0.28, 0.12), long=True, long_hair=True, bag=(0.80, 0.74, 0.62)),
    'rushB':    dict(h=1.84, top=(0.09, 0.10, 0.14), legs=(0.09, 0.10, 0.14), shoes=(0.05, 0.04, 0.04), skin=SK[2], hair=(0.03, 0.03, 0.03)),
    'rushC':    dict(h=1.74, top=(0.55, 0.20, 0.12), legs=(0.22, 0.27, 0.38), shoes=(0.85, 0.85, 0.83), skin=SK[4], hair=(0.06, 0.05, 0.04), bag=(0.12, 0.12, 0.12)),
    'reader':   dict(h=1.76, top=(0.20, 0.18, 0.16), legs=(0.30, 0.27, 0.22), shoes=(0.18, 0.11, 0.07), skin=SK[0], hair=(0.62, 0.60, 0.58)),
    'lady':     dict(h=1.60, top=(0.72, 0.64, 0.52), legs=(0.36, 0.33, 0.30), shoes=(0.20, 0.14, 0.10), skin=SK[3], hair=(0.85, 0.84, 0.82), long=True, cane=True),
    'laptop':   dict(h=1.68, top=(0.06, 0.06, 0.07), legs=(0.14, 0.16, 0.24), shoes=(0.80, 0.80, 0.78), skin=SK[1], hair=(0.05, 0.04, 0.04), long_hair=True),
    'courier':  dict(h=1.82, top=(0.12, 0.13, 0.15), legs=(0.12, 0.13, 0.15), shoes=(0.08, 0.08, 0.08), skin=SK[0], hair=(0.30, 0.22, 0.14), vest=(0.85, 0.82, 0.05)),
    'lunch1':   dict(h=1.80, top=(0.12, 0.15, 0.26), legs=(0.12, 0.15, 0.26), shoes=(0.06, 0.05, 0.05), skin=SK[1], hair=(0.10, 0.07, 0.05)),
    'lunch2':   dict(h=1.67, top=(0.55, 0.24, 0.12), legs=(0.10, 0.10, 0.10), shoes=(0.30, 0.18, 0.10), skin=SK[0], hair=(0.75, 0.58, 0.32), long=True, long_hair=True),
    'lunch3':   dict(h=1.79, top=(0.22, 0.32, 0.46), legs=(0.25, 0.22, 0.17), shoes=(0.25, 0.18, 0.10), skin=SK[2], hair=(0.04, 0.04, 0.04)),
    'mother':   dict(h=1.69, top=(0.72, 0.48, 0.48), legs=(0.18, 0.20, 0.26), shoes=(0.85, 0.85, 0.85), skin=SK[4], hair=(0.04, 0.03, 0.03), long=True, long_hair=True, bag=(0.30, 0.18, 0.10)),
    'child':    dict(h=1.16, top=(0.92, 0.72, 0.10), legs=(0.20, 0.25, 0.40), shoes=(0.70, 0.12, 0.10), skin=SK[4], hair=(0.04, 0.03, 0.03)),
    'coffee':   dict(h=1.77, top=(0.40, 0.42, 0.43), legs=(0.13, 0.14, 0.18), shoes=(0.90, 0.90, 0.88), skin=SK[3], hair=(0.40, 0.30, 0.18)),
    'eve1':     dict(h=1.71, top=(0.30, 0.32, 0.16), legs=(0.10, 0.10, 0.11), shoes=(0.12, 0.08, 0.05), skin=SK[0], hair=(0.20, 0.12, 0.07), long=True, long_hair=True),
    'eve2':     dict(h=1.83, top=(0.10, 0.10, 0.11), legs=(0.28, 0.26, 0.22), shoes=(0.10, 0.07, 0.05), skin=SK[1], hair=(0.08, 0.06, 0.05)),
    'eve3':     dict(h=1.65, top=(0.42, 0.08, 0.14), legs=(0.08, 0.08, 0.09), shoes=(0.07, 0.07, 0.07), skin=SK[3], hair=(0.55, 0.36, 0.18), long=True, long_hair=True, bag=(0.10, 0.10, 0.10)),
}


def visit(who, t_in, stays, walk=6):
    """Eintreten, Stationen [(t0, t1, ort, pose)], Hinausgehen"""
    st = [(t_in, t_in + walk, IN, 'walk')] + stays
    end = stays[-1][1]
    return dict(id=who, o=who, states=st + [(end, end + walk, OUT, 'walk2')])


EVENTS = [
    dict(id='baker', o='baker', states=[(H(4, 30), H(5, 25), BK1, 'bake'), (H(5, 25), H(6, 5), BK2, 'oven'), (H(6, 5), H(6, 55), BK1b, 'bake'),
                                        (H(6, 55), H(7, 25), BK2, 'oven'), (H(13, 35), H(14, 25), BK2, 'oven')]),
    dict(id='staff', o='staff', states=[(H(5, 35), H(6, 25), S3, 'shelf'), (H(6, 25), H(7, 30), S1, 'counter'), (H(7, 30), H(8, 40), S2, 'counter'),
                                        (H(8, 40), H(10), S1, 'counter'), (H(10), H(11, 20), S3, 'shelf'), (H(11, 20), H(13), S2, 'counter'),
                                        (H(13), H(15), S1, 'counter'), (H(15), H(16), S2, 'counter'), (H(16), H(17, 30), S1, 'counter'),
                                        (H(17, 30), H(18, 2), S3, 'shelf'), (H(18, 2), H(18, 40), WIPE, 'wipe')]),
    visit('commuter', H(6, 10), [(H(6, 16), H(6, 32), C1, 'phone')]),
    visit('rushA', H(7, 28), [(H(7, 34), H(7, 56), C1, 'counter')]),
    visit('rushB', H(7, 36), [(H(7, 42), H(7, 52), QA, 'phone'), (H(7, 52), H(8, 10), C2, 'counter')]),
    visit('rushC', H(7, 46), [(H(7, 52), H(8, 2), QB, 'stand'), (H(8, 2), H(8, 18), C1, 'counter')]),
    visit('reader', H(8, 24), [(H(8, 30), H(9, 45), CH_B, 'sit_read')]),
    visit('laptop', H(9, 2), [(H(9, 8), H(11, 15), BENCH, 'sit_laptop')]),
    visit('lady', H(9, 14), [(H(9, 20), H(9, 44), C1, 'cane')]),
    visit('courier', H(10, 48), [(H(10, 53), H(11, 8), C2, 'box')], walk=5),
    visit('lunch1', H(12, 18), [(H(12, 24), H(13, 15), CH_A, 'sit')]),
    visit('lunch2', H(12, 20), [(H(12, 26), H(13, 12), CH_B, 'sit_cup')]),
    visit('lunch3', H(12, 36), [(H(12, 42), H(12, 58), C1, 'counter')]),
    visit('mother', H(14, 58), [(H(15, 4), H(15, 26), C1, 'counter')]),
    visit('child', H(15, 0), [(H(15, 6), H(15, 26), CHILD, 'stand')]),
    visit('coffee', H(15, 30), [(H(15, 36), H(16, 30), CH_C, 'sit_cup')]),
    visit('eve1', H(16, 44), [(H(16, 50), H(17, 10), C1, 'counter')]),
    visit('eve2', H(16, 52), [(H(16, 58), H(17, 8), QA, 'phone'), (H(17, 8), H(17, 24), C2, 'counter')]),
    visit('eve3', H(17, 2), [(H(17, 8), H(17, 18), QB, 'stand'), (H(17, 18), H(17, 36), C1, 'counter')]),
]
TRAMS = [(H(7, 38), H(7, 50)), (H(12, 30), H(12, 42)), (H(16, 12), H(16, 24)), (H(17, 52), H(18, 4))]

# ---------- Posen (Einheitsperson 1,75 m, schaut nach +y) ----------
BASE = dict(pelvis=(0, 0, 0.97), belly=(0, 0.005, 1.13), chest=(0, 0, 1.31), neck=(0, 0, 1.49), head=(0, 0.015, 1.62),
            shL=(-0.18, 0, 1.42), shR=(0.18, 0, 1.42), elL=(-0.21, -0.02, 1.15), elR=(0.21, -0.02, 1.15),
            wrL=(-0.21, 0.03, 0.90), wrR=(0.21, 0.03, 0.90), hipL=(-0.09, 0, 0.93), hipR=(0.09, 0, 0.93),
            knL=(-0.095, 0.02, 0.51), knR=(0.095, 0.02, 0.51), anL=(-0.10, -0.02, 0.08), anR=(0.10, -0.02, 0.08),
            toL=(-0.11, 0.13, 0.035), toR=(0.11, 0.13, 0.035))


def sit(hs=0.47):
    return dict(pelvis=(0, -0.06, hs + 0.11), belly=(0, -0.05, hs + 0.27), chest=(0, -0.03, hs + 0.45), neck=(0, -0.01, hs + 0.63),
                head=(0, 0.02, hs + 0.76), shL=(-0.18, -0.03, hs + 0.56), shR=(0.18, -0.03, hs + 0.56),
                elL=(-0.22, 0.12, 0.80), elR=(0.22, 0.12, 0.80), wrL=(-0.13, 0.38, 0.79), wrR=(0.13, 0.38, 0.79),
                hipL=(-0.09, -0.02, hs + 0.09), hipR=(0.09, -0.02, hs + 0.09), knL=(-0.10, 0.40, hs + 0.08), knR=(0.10, 0.40, hs + 0.08),
                anL=(-0.10, 0.44, 0.08), anR=(0.10, 0.44, 0.08), toL=(-0.10, 0.56, 0.035), toR=(0.10, 0.56, 0.035))


def pose(kind):
    J = dict(BASE)
    if kind.startswith('sit'):
        J = sit()
        if kind == 'sit_read':
            J.update(elL=(-0.24, 0.10, 0.88), elR=(0.24, 0.10, 0.88), wrL=(-0.22, 0.30, 1.02), wrR=(0.22, 0.30, 1.02))
        if kind == 'sit_cup':
            J.update(elR=(0.22, 0.10, 0.84), wrR=(0.10, 0.22, 1.02), head=(0, 0.03, 1.22))
    elif kind in ('counter', 'box'):
        J.update(chest=(0, 0.03, 1.31), neck=(0, 0.04, 1.49), head=(0, 0.07, 1.61),
                 elL=(-0.20, 0.15, 1.08), wrL=(-0.13, 0.36, 0.96), elR=(0.20, 0.15, 1.08), wrR=(0.13, 0.36, 0.96))
    elif kind == 'phone':
        J.update(elR=(0.18, 0.12, 1.10), wrR=(0.07, 0.28, 1.22), elL=(-0.16, 0.10, 1.10), wrL=(-0.04, 0.27, 1.20), head=(0, 0.05, 1.60))
    elif kind == 'cane':
        J.update(chest=(0, 0.04, 1.29), neck=(0, 0.07, 1.46), head=(0, 0.10, 1.57), elR=(0.24, 0.08, 1.10), wrR=(0.27, 0.20, 0.88),
                 elL=(-0.20, 0.15, 1.06), wrL=(-0.13, 0.34, 0.96))
    elif kind == 'bake':
        J.update(chest=(0, 0.06, 1.30), neck=(0, 0.10, 1.47), head=(0, 0.13, 1.58),
                 elL=(-0.20, 0.18, 1.02), wrL=(-0.12, 0.40, 0.88), elR=(0.20, 0.18, 1.02), wrR=(0.12, 0.40, 0.88))
    elif kind == 'oven':
        J.update(elL=(-0.20, 0.30, 1.22), wrL=(-0.10, 0.55, 1.22), elR=(0.20, 0.30, 1.22), wrR=(0.10, 0.55, 1.24))
    elif kind == 'shelf':
        J.update(elR=(0.22, 0.15, 1.42), wrR=(0.15, 0.36, 1.58), elL=(-0.20, 0.15, 1.08), wrL=(-0.13, 0.34, 1.04), head=(0, 0.03, 1.63))
    elif kind == 'wipe':
        J.update(chest=(0, 0.12, 1.26), neck=(0, 0.20, 1.41), head=(0, 0.25, 1.50), shL=(-0.18, 0.08, 1.37), shR=(0.18, 0.08, 1.37),
                 elR=(0.20, 0.30, 0.98), wrR=(0.10, 0.52, 0.79), elL=(-0.22, 0.25, 1.02), wrL=(-0.18, 0.30, 0.80))
    elif kind in ('walk', 'walk2'):
        a = 1 if kind == 'walk' else -1
        J.update(knL=(-0.095, 0.02 + 0.12 * a, 0.52), anL=(-0.10, 0.20 * a, 0.10 if a > 0 else 0.16), toL=(-0.11, 0.20 * a + 0.13, 0.04),
                 knR=(0.095, 0.02 - 0.10 * a, 0.53), anR=(0.10, -0.20 * a, 0.16 if a > 0 else 0.10), toR=(0.11, -0.20 * a + 0.13, 0.05),
                 wrL=(-0.21, -0.12 * a, 0.92), elL=(-0.21, -0.07 * a, 1.16), wrR=(0.21, 0.14 * a, 0.92), elR=(0.21, 0.05 * a, 1.16),
                 pelvis=(0, 0, 0.95))
    return {k: Vector(v) for k, v in J.items()}


# ---------- Bau ----------
_M = {}
K = 1.75  # Feldradius -> sichtbarer Radius (Steifigkeit 2, Schwelle 0,6)


def cloth(rgb, rough=0.8):
    key = (tuple(round(c, 3) for c in rgb), rough)
    if key not in _M:
        m = bpy.data.materials.new('cloth')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Roughness'].default_value = rough
        _M[key] = m
    return _M[key]


def ball_family(name, coll, m, elems, loc, yaw):
    mb = bpy.data.metaballs.new(name)
    mb.render_resolution = 0.011
    mb.resolution = 0.04
    mb.threshold = 0.6
    o = bpy.data.objects.new(name, mb)
    coll.objects.link(o)
    mb.materials.append(m)
    for kind, a, b, r, size in elems:
        if kind == 'C':
            d = b - a
            e = mb.elements.new(type='CAPSULE')
            e.co = (a + b) / 2
            e.size_x = max(d.length / 2, 0.001)
            e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized() if d.length else Vector((1, 0, 0)))
        else:
            e = mb.elements.new(type='ELLIPSOID')
            e.co = a
            e.size_x, e.size_y, e.size_z = size
        e.radius = r * K
        e.stiffness = 2.0
    o.location = loc
    o.rotation_euler = (0, 0, yaw)
    return o


def mesh_obj(name, coll, m, verts, faces, loc, yaw):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.location = loc
    o.rotation_euler = (0, 0, yaw)
    return o


def boxv(c, sx, sy, sz):
    x, y, z = c
    v = [(x + i * sx, y + j * sy, z + k * sz) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f


def build(pid, o, kind, x, y, yaw, coll):
    """Figur bauen; liefert Objekte und die Höhe"""
    s = o['h'] / 1.75
    J = {k: v * s for k, v in pose(kind).items()}
    if o['h'] < 1.3:  # Kind: größerer Kopf
        J['head'] = J['head'] + Vector((0, 0, 0.02))
    loc = (x, y, 0)
    C = lambda a, b, r: ('C', J[a] if isinstance(a, str) else a, J[b] if isinstance(b, str) else b, r * s, None)
    E = lambda c, r, size: ('E', J[c] if isinstance(c, str) else c, None, r * s, size)
    hk = 1.18 if o['h'] < 1.3 else 1.0
    objs = []
    top = [E('pelvis', 0.098, (1.55, 1.05, 1.0)), E('belly', 0.098, (1.45, 1.0, 1.1)), E('chest', 0.104, (1.6, 1.05, 1.15)),
           C('shL', 'shR', 0.058), C('shL', 'elL', 0.049), C('elL', 'wrL', 0.041), C('shR', 'elR', 0.049), C('elR', 'wrR', 0.041)]
    if o.get('long'):
        kmid = (J['knL'] + J['knR']) / 2
        top += [C('hipL', J['hipL'].lerp(J['knL'], 0.8), 0.084), C('hipR', J['hipR'].lerp(J['knR'], 0.8), 0.084),
                E(J['pelvis'].lerp(kmid, 0.5), 0.1, (1.75, 1.15, 1.4))]
    objs.append(ball_family(f'{pid}top', coll, cloth(o['top']), top, loc, yaw))
    legs = [C('hipL', 'hipR', 0.07), C('hipL', 'knL', 0.066), C('knL', 'anL', 0.05), C('hipR', 'knR', 0.066), C('knR', 'anR', 0.05)]
    objs.append(ball_family(f'{pid}legs', coll, cloth(o['legs']), legs, loc, yaw))
    objs.append(ball_family(f'{pid}shoe', coll, cloth(o['shoes'], 0.5), [C('anL', 'toL', 0.042), C('anR', 'toR', 0.042)], loc, yaw))
    hand = lambda e, w: J[w] + (J[w] - J[e]).normalized() * 0.06 * s
    skin = [E('head', 0.104 * hk, (0.84, 0.95, 1.1)), C(J['neck'] - Vector((0, 0, 0.05 * s)), J['head'] - Vector((0, 0.01, 0.06 * s)), 0.044),
            E(hand('elL', 'wrL'), 0.04, (0.8, 0.8, 1.0)), E(hand('elR', 'wrR'), 0.04, (0.8, 0.8, 1.0))]
    objs.append(ball_family(f'{pid}skin', coll, cloth(o['skin'], 0.45), skin, loc, yaw))
    hair = [E(J['head'] + Vector((0, -0.018, 0.03)) * s, 0.108 * hk, (0.88, 0.98, 0.9))]
    if o.get('long_hair'):
        hair.append(E(J['head'] + Vector((0, -0.05, -0.09)) * s, 0.09, (1.0, 0.7, 1.5)))
    objs.append(ball_family(f'{pid}hair', coll, cloth(o['hair'], 0.55), hair, loc, yaw))
    if o.get('apron') and not kind.startswith('sit'):
        ap = J['belly'].lerp(J['pelvis'], 0.6) + Vector((0, 0.085, -0.12)) * s
        objs.append(ball_family(f'{pid}apron', coll, cloth(o['apron']), [E(ap, 0.1, (1.45, 0.38, 2.5))], loc, yaw))
    if o.get('vest'):
        objs.append(ball_family(f'{pid}vest', coll, cloth(o['vest'], 0.6), [E(J['chest'] - Vector((0, 0, 0.07 * s)), 0.112, (1.62, 1.12, 1.55))], loc, yaw))
    if o.get('bag') and not kind.startswith('sit'):
        v, f = boxv(J['wrL'] + Vector((-0.04, 0, -0.17)) * s, 0.05, 0.17, 0.16)
        objs.append(mesh_obj(f'{pid}bag', coll, cloth(o['bag'], 0.6), v, f, loc, yaw))
    if o.get('cane') and kind == 'cane':
        a, b = hand('elR', 'wrR'), Vector((0.30, 0.26, 0.0))
        v, f = [], []
        for i in range(8):
            an = i / 8 * math.tau
            for p in (a, b):
                v.append((p.x + 0.012 * math.cos(an), p.y + 0.012 * math.sin(an), p.z))
        f = [(2 * i, 2 * i + 1, (2 * i + 3) % 16, (2 * i + 2) % 16) for i in range(8)]
        objs.append(mesh_obj(f'{pid}cane', coll, cloth((0.12, 0.07, 0.04), 0.4), v, f, loc, yaw))
    if kind == 'box':
        v, f = boxv((0, 0.40 * s, 1.02 * s), 0.2, 0.15, 0.12)
        objs.append(mesh_obj(f'{pid}box', coll, cloth((0.55, 0.40, 0.25), 0.85), v, f, loc, yaw))
    if kind == 'sit_read':
        a, b = J['wrL'] + Vector((-0.06, 0.03, 0.12)), J['wrR'] + Vector((0.06, 0.03, 0.12))
        v = [a + Vector((0, 0, -0.24)), b + Vector((0, 0, -0.24)), b, a]
        objs.append(mesh_obj(f'{pid}paper', coll, cloth((0.78, 0.76, 0.70), 0.9), v, [(0, 1, 2, 3)], loc, yaw))
    if kind == 'sit_laptop':
        p = Vector((0, 0.42, 0.755))
        v, f = boxv(p, 0.16, 0.12, 0.006)
        v2 = [(p.x + i * 0.16, p.y + 0.12 + j * 0.01, p.z + 0.006 + k * 0.22) for i in (-1, 1) for j in (-1, 1) for k in (0, 1)]
        f2 = [tuple(i + 8 for i in q) for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]
        objs.append(mesh_obj(f'{pid}laptop', coll, cloth((0.55, 0.56, 0.58), 0.3), v + v2, f + f2, loc, yaw))
    return objs, o['h']


def tram(coll, interior):
    """Straßenbahn an der Haltestelle (y = 17,7)"""
    body = cloth((0.72, 0.74, 0.72), 0.35)
    band = cloth((0.10, 0.36, 0.20), 0.4)
    dark = cloth((0.03, 0.03, 0.035), 0.5)
    glass = bpy.data.materials.new('tramglass')
    glass.use_nodes = True
    b = glass.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.05, 0.06, 0.07, 1)
    b.inputs['Roughness'].default_value = 0.08
    b.inputs['Emission Color'].default_value = (1.0, 0.92, 0.78, 1)
    b.inputs['Emission Strength'].default_value = interior
    objs = []
    for x0, x1 in ((-9, 1.2), (1.6, 12.8), (13.2, 23)):
        cx = (x0 + x1) / 2
        hx = (x1 - x0) / 2
        for (z, sz, m, dy, dx) in ((0.75, 0.42, body, 0, 0), (1.27, 0.12, band, 0.01, 0), (1.95, 0.55, glass, 0.015, -0.25),
                                   (2.95, 0.45, body, 0, 0), (0.25, 0.18, dark, -0.1, -0.3)):
            v, f = boxv((cx, 17.7, z), hx + dx, 1.2 + dy, sz)
            objs.append(mesh_obj('tram', coll, m, v, f, (0, 0, 0), 0))
        v, f = boxv((cx, 17.7, 1.95), hx, 1.19, 0.55)  # Wagenkasten hinter den Fenstern
        objs.append(mesh_obj('tram', coll, body, v, f, (0, 0, 0), 0))
    for x in (1.4, 13.0):
        v, f = boxv((x, 17.7, 1.8), 0.2, 1.1, 1.5)
        objs.append(mesh_obj('tram', coll, dark, v, f, (0, 0, 0), 0))
    v, f = boxv((6.5, 17.7, 3.5), 0.8, 0.5, 0.05)
    objs.append(mesh_obj('tram', coll, dark, v, f, (0, 0, 0), 0))
    return objs
