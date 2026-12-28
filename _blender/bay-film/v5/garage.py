# garage.py: Glanzleistung v5, Hauptbild der Werkstatt. Alles aus Code ausser dem Auto (../v4/assets/m6.glb).
#   ~/bpy/bin/python garage.py out=/tmp/x w=540 h=960 spp=32 cam=tel|pc|<nah> muede=1|0 dach=auf|zu|0..1
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'v4', 'scripts')]
A = dict(out='/tmp/x', w='540', h='960', spp='32', cam='tel', muede='1', muede_lack='', muede_felgen='', dach='auf', name='')
A.update(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
X0, X1, Y0, Y1, GH = -5.0, 3.3, -1.0, 9.8, 3.2
DW, DH = 3.4, 2.6
CY, MG = (0.0, 0.78, 1.0), (1.0, 0.03, 0.62)
rnd = random.Random(4)

# ---------- Helfer ----------
def mat(n, col=(.03, .03, .035), ro=.4, me=0., em=None, es=0., **k):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = me
    if em: b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = es
    for q, v in k.items(): b.inputs[q.replace('_', ' ')].default_value = v
    return m

def add(n, bm, m, M=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(38))
    if M is not None: o.matrix_world = M
    if parent: o.parent = parent
    return o

def box(n, s, loc, m, bev=.004, M=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(s) * .45), segments=2, profile=.5, affect='EDGES')
    T = Matrix.Translation(loc)
    return add(n, bm, m, (M or Matrix()) @ T, smooth=bool(bev))

def lathe(n, prof, m, M, seg=40):
    """prof: [(r, z)] von unten nach oben, um Z gedreht"""
    bm = bmesh.new(); R = []
    for r, z in prof: R.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * i / seg), max(r, 1e-4) * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(R, R[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    return add(n, bm, m, M, smooth=True)

def tube(n, P, r, m, M=None, cyc=False):
    c = bpy.data.curves.new(n, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 5; s = c.splines.new('NURBS'); s.points.add(len(P) - 1)
    for q, p in zip(s.points, P): q.co = (*p, 1)
    s.use_endpoint_u = True; s.order_u = 3; s.use_cyclic_u = cyc
    o = bpy.data.objects.new(n, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
    if M is not None: o.matrix_world = M
    return o

def tr(x, y, z): return Matrix.Translation((x, y, z))
def ro(a, ax): return Matrix.Rotation(math.radians(a), 4, ax)

def lamp(kind, loc, tgt, e, size=.1, sy=None, col=(1, .97, .94), deg=45, glossy=True):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col
    if kind == 'SPOT': l.spot_size = math.radians(deg); l.spot_blend = .6; l.shadow_soft_size = size
    else: l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy or size
    o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy
    return o

# ---------- Raum ----------
def boden():
    m = bpy.data.materials.new('boden'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 150; L.new(tc.outputs['Object'], v.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
    e[0].color = (.026, .028, .032, 1); e[1].position = .9; e[1].color = (.12, .13, .14, 1); L.new(v.outputs['Color'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .9; n.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], n.inputs['Vector'])
    g = N.new('ShaderNodeMapRange'); g.inputs['From Min'].default_value = .35; g.inputs['From Max'].default_value = .7; g.inputs['To Min'].default_value = .035; g.inputs['To Max'].default_value = .06
    L.new(n.outputs['Fac'], g.inputs['Value']); L.new(g.outputs['Result'], b.inputs['Coat Roughness']); b.inputs['Roughness'].default_value = .4; b.inputs['Coat Weight'].default_value = 1
    return m

def raum():
    W = mat('wand', (.034, .038, .043), .42, Coat_Weight=.25, Coat_Roughness=.25); F = mat('fuge', (.006, .006, .007), .8); dk = mat('decke', (.012, .013, .015), .8)
    cx, cy, gw, gd = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
    box('boden', (gw + .4, gd + .4, .1), (cx, cy, -.05), boden(), 0); box('decke', (gw + .4, gd + .4, .2), (cx, cy, GH + .1), dk, 0)
    for n, s, l in (('l', (.2, gd, GH), (X0 - .12, cy, GH / 2)), ('r', (.2, gd, GH), (X1 + .12, cy, GH / 2)), ('h', (gw, .2, GH), (cx, Y1 + .12, GH / 2)), ('v', (gw, .2, GH), (cx, Y0 - .12, GH / 2))): box('kern_' + n, s, l, F, 0)
    # glatte Paneele mit Schattenfugen
    pw = 1.2; zs = ((.12, 1.02), (1.03, GH))
    y = Y0
    while y < Y1 - .01:
        d = min(pw, Y1 - y)
        for z0, z1 in zs:
            for x in (X0 - .01, X1 + .01): box('paneel', (.02, d - .008, z1 - z0 - .004), (x, y + d / 2, (z0 + z1) / 2), W, .003)
        y += pw
    lw = -DW / 2 - X0
    for x0, x1 in ((X0, X0 + lw / 3), (X0 + lw / 3, X0 + 2 * lw / 3), (X0 + 2 * lw / 3, -DW / 2 - .06), (DW / 2 + .06, X1)):
        for z0, z1 in zs: box('paneel', (x1 - x0 - .008, .02, z1 - z0 - .004), ((x0 + x1) / 2, Y0 - .01, (z0 + z1) / 2), W, .003)
    box('sturz', (DW + .1, .02, GH - DH - .06), (0, Y0 - .01, (GH + DH + .06) / 2), W, .003)
    for x in range(7): box('paneel', (gw / 7 - .008, .02, GH), (X0 + (x + .5) * gw / 7, Y1 + .01, GH / 2), W, .003)
    al = mat('alu', (.42, .43, .45), .32, 1.); so = mat('sockel', (.012, .012, .014), .3)
    for s, l in (((.03, gd, .1), (X0 + .005, cy, .05)), ((.03, gd, .1), (X1 - .005, cy, .05)), ((lw - .06, .03, .1), (X0 + lw / 2, Y0 + .005, .05))): box('sockel', s, l, so, .003)
    # LED-Linien
    nc = mat('led_c', (.02,) * 3, .5, em=CY, es=7.); nm = mat('led_m', (.02,) * 3, .5, em=MG, es=7.)
    for s, l in (((.012, gd - .1, .014), (X0 + .026, cy, .112)), ((.012, gd - .1, .014), (X1 - .026, cy, .112)), ((lw - .1, .012, .014), (X0 + lw / 2, Y0 + .026, .112))): box('led', s, l, nc, 0)
    box('led', (DW + .1, .015, .015), (0, Y0 + .03, DH + .045), nm, 0)
    # Rolltor mit gewoelbten Lamellen und Fuehrung
    tor = mat('tor', (.055, .058, .063), .36, .6); bm = bmesh.new(); n = 26; h = DH / n; pr = []
    for i in range(n):
        for t in (0, .12, .3, .5, .7, .88): pr.append((Y0 + .02 + .014 * math.sin(math.pi * min(1, t / .88)), (i + t) * h))
    a = [bm.verts.new((-DW / 2, y, z)) for y, z in pr]; b = [bm.verts.new((DW / 2, y, z)) for y, z in pr]
    for i in range(len(pr) - 1): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add('tor', bm, tor, smooth=True)
    for s in (-1, 1): box('fuehrung', (.09, .07, DH + .03), (s * (DW / 2 + .02), Y0 + .035, DH / 2), al, .006)
    box('torleiste', (DW, .05, .07), (0, Y0 + .035, .035), al, .006)

def waben():
    m = mat('wabe', (.9, .9, .9), .5, em=(.93, .96, 1), es=4.2); halt = mat('wabenkopf', (.03, .03, .03), .4); a = .42; w = math.sqrt(3) * a; z = GH - .09; bm = bmesh.new(); hb = bmesh.new(); seen = set(); r = 0; y = .6
    while y < 5.9:
        x = -2.6 + (w / 2 if r % 2 else 0)
        while x < 2.7:
            for k in range(6):
                p = [Vector((x + a * math.cos(math.radians(60 * q + 30)), y + a * math.sin(math.radians(60 * q + 30)), z)) for q in (k, k + 1)]; mid = (p[0] + p[1]) / 2; key = (round(mid.x, 2), round(mid.y, 2))
                if key in seen: continue
                seen.add(key); d = p[1] - p[0]; R = Matrix.Translation(mid) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
                v = bmesh.ops.create_cube(bm, size=1)['verts']; bmesh.ops.transform(bm, matrix=R @ Matrix.Diagonal((a * .84, .034, .03, 1)), verts=v)
                for q in p:
                    k2 = ('n', round(q.x, 2), round(q.y, 2))
                    if k2 in seen: continue
                    seen.add(k2); v = bmesh.ops.create_cone(hb, cap_ends=True, segments=12, radius1=.036, radius2=.036, depth=.034)['verts']; bmesh.ops.translate(hb, vec=q, verts=v)
            x += w
        y += 1.5 * a; r += 1
    add('waben', bm, m); add('wabenkopf', hb, halt)
    for x in (-1.9, 0, 1.9): lamp('AREA', (x, 3.4, GH - .14), (x, 3.4, 0), 120, .14, 5.6, (.94, .97, 1), glossy=False)

# ---------- Detailer-Sachen ----------
def flasche(M, farbe, h=.2, r=.036, kopf='spray'):
    n = 'fl_%d' % (int(farbe[0] * 99) * 10000 + int(farbe[1] * 99) * 100 + int(farbe[2] * 99))
    liq = mat(n, farbe, .16, Coat_Weight=.6, Coat_Roughness=.05); et = mat('etikett', (.62, .62, .6), .55); sw = mat('kappe', (.012, .012, .014), .4)
    lathe('flasche', [(r * .9, 0), (r, .006), (r, h * .66), (r * .93, h * .74), (r * .62, h * .87), (r * .4, h * .94), (r * .4, h)], liq, M)
    lathe('etikett', [(r * 1.012, h * .16), (r * 1.012, h * .56)], et, M); lathe('streifen', [(r * 1.02, h * .16), (r * 1.02, h * .24)], liq, M)
    if kopf == 'spray':
        lathe('ring', [(r * .5, h * .95), (r * .5, h * 1.06)], sw, M); box('kopf', (.085, .024, .03), (.014, 0, h * 1.06 + .02), sw, .007, M)
        box('duese', (.018, .017, .017), (.064, 0, h * 1.06 + .022), mat('duese', (.55, .03, .06), .4), .003, M); tube('abzug', [(.036, 0, h * 1.06 + .008), (.046, 0, h * 1.06 - .015), (.036, 0, h * 1.06 - .045)], .0045, sw, M)
    else: lathe('deckel', [(r * .52, h * .95), (r * .55, h * .97), (r * .5, h * 1.12), (r * .2, h * 1.14)], sw, M)

def pad(M, farbe, r=.075):
    m = mat('pad_%d' % (int(farbe[0] * 99) * 10000 + int(farbe[1] * 99) * 100 + int(farbe[2] * 99)), farbe, .95)
    lathe('pad', [(r * .82, 0), (r * .95, .004), (r, .014), (r * .98, .026), (r * .9, .032), (r * .3, .031), (r * .26, .026), (.001, .026)], m, M)

def maschine(M, akzent):
    """Poliermaschine: Koerper laengs -Z, Teller nach +X"""
    s = mat('gehaeuse', (.018, .019, .021), .42); a = mat('akz_%d' % int(akzent[0] * 99), akzent, .35, Coat_Weight=.5); g = mat('gummi', (.008, .008, .009), .75); al = mat('alu')
    lathe('koerper', [(.022, -.36), (.031, -.352), (.034, -.33), (.034, -.27), (.026, -.25), (.024, -.2), (.027, -.14), (.034, -.1), (.036, -.05), (.03, -.02)], s, M)
    lathe('band', [(.0345, -.325), (.0355, -.32), (.0355, -.282), (.0345, -.277)], a, M); lathe('griffgummi', [(.0262, -.245), (.0272, -.235), (.0262, -.17), (.0285, -.145)], g, M)
    K = M @ tr(0, 0, 0) @ ro(90, 'Y'); lathe('getriebe', [(.022, -.042), (.036, -.036), (.041, -.015), (.041, .02), (.034, .038), (.018, .042)], al, K)
    lathe('teller', [(.012, .04), (.03, .05), (.062, .056), (.064, .064)], g, K); pad(K @ tr(0, 0, .064), akzent)
    tube('buegel', [(0, -.045, -.02), (.0, -.075, .0), (.0, -.078, .05), (.0, 0, .088), (.0, .078, .05), (.0, .075, .0), (0, .045, -.02)], .011, g, M)
    tube('kabel', [(0, 0, -.355), (0, .0, -.42), (.012, .02, -.5), (.02, .08, -.55), (.02, .16, -.5), (.012, .17, -.4), (0, .14, -.33)], .0045, g, M)

def tuch(M, farbe, n=1):
    m = mat('tuch_%d' % (int(farbe[0] * 99) * 100 + int(farbe[2] * 99)), farbe, .98, Sheen_Weight=.4)
    for i in range(n):
        for k in range(2): box('tuch', (.24 - .006 * k, .3, .014), (rnd.uniform(-.004, .004), rnd.uniform(-.006, .006), .008 + (i * 2 + k) * .0145), m, .0068, M @ ro(rnd.uniform(-2, 2), 'Z'))

def arbeitsplatz():
    st = mat('stahl', (.045, .047, .052), .34, .75); ko = mat('korpus', (.022, .024, .027), .38, .2, Coat_Weight=.3); al = mat('alu'); hz = mat('platte', (.05, .052, .056), .28, .8)
    x = X0 + .34; y0, y1 = .0, 2.05
    box('platte', (.66, y1 - y0, .04), (x, (y0 + y1) / 2, .93), hz, .005); box('sockelb', (.5, y1 - y0 - .06, .08), (x - .04, (y0 + y1) / 2, .04), mat('sockel'), .003)
    k = (y1 - y0) / 3
    for i in range(3):
        yy = y0 + (i + .5) * k; box('korpus', (.58, k - .004, .82), (x - .02, yy, .495), ko, .004); zz = .1
        for hh in ((.19, .19, .19, .21) if i != 1 else (.4, .38)):
            box('front', (.016, k - .02, hh - .008), (x + .278, yy, zz + hh / 2), ko, .004); box('griff', (.014, k - .14, .012), (x + .292, yy, zz + hh - .035), al, .004); zz += hh + .005
    # Lochwand mit Maschinen und Pads
    pm = bpy.data.materials.new('lochwand'); pm.use_nodes = True; N = pm.node_tree.nodes; L = pm.node_tree.links; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = .5; b.inputs['Roughness'].default_value = .42
    tc = N.new('ShaderNodeTexCoord'); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 1 / .038; fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; sb = N.new('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = (.5, .5, .5); mu = N.new('ShaderNodeVectorMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = (0, 1, 1); ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .13; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (.002, .002, .002, 1); mx.inputs['B'].default_value = (.06, .064, .07, 1)
    L.new(tc.outputs['Object'], sc.inputs[0]); L.new(sc.outputs[0], fr.inputs[0]); L.new(fr.outputs[0], sb.inputs[0]); L.new(sb.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], ln.inputs[0]); L.new(ln.outputs['Value'], gt.inputs[0]); L.new(gt.outputs[0], mx.inputs['Factor']); L.new(mx.outputs['Result'], b.inputs['Base Color'])
    box('lochwand', (.018, y1 - y0, .86), (X0 + .03, (y0 + y1) / 2, 1.47), pm, .004)
    wx = X0 + .085
    maschine(tr(wx, .62, 1.7), (.8, .16, .02)); maschine(tr(wx, 1.02, 1.7), (.02, .45, .6))
    for i, c in enumerate(((.8, .16, .02), (.75, .55, .03), (.02, .4, .55), (.7, .7, .7), (.02, .02, .022), (.5, .02, .2))): pad(tr(X0 + .045, 1.36 + (i % 3) * .2, 1.72 - (i // 3) * .21) @ ro(90, 'Y'), c, .08)
    # Regal mit Flaschen und LED
    box('bord', (.24, y1 - y0, .026), (X0 + .14, (y0 + y1) / 2, 1.99), st, .004); box('led', (.012, y1 - y0 - .06, .01), (X0 + .245, (y0 + y1) / 2, 1.973), mat('led_w', (.02,) * 3, .5, em=(1, .9, .8), es=9), 0)
    lamp('AREA', (X0 + .22, 1.02, 1.965), (X0 + .1, 1.02, 1.0), 9, .03, 1.9, (1, .92, .84), glossy=False)
    F = ((.02, .32, .5), (.6, .03, .28), (.75, .33, .02), (.6, .62, .62), (.05, .4, .22), (.03, .03, .035)); y = .1; i = 0
    while y < 1.98:
        flasche(tr(X0 + .15 + rnd.uniform(-.012, .012), y, 2.003) @ ro(rnd.uniform(-14, 14), 'Z'), F[(i // 3) % 6], *((.2, .036) if (i // 3) % 2 == 0 else (.23, .042)), kopf='spray' if (i // 3) % 2 == 0 else 'deckel'); y += .1 if i % 3 < 2 else .135; i += 1
    # Tisch: Tablet, Bondrucker mit Auftrag, Tuecher
    T = tr(x + .06, .56, .95) @ ro(8, 'Z'); box('fuss', (.12, .14, .012), (0, 0, .006), al, .004, T); box('arm', (.018, .03, .15), (-.03, 0, .08), al, .004, T @ ro(-14, 'Y'))
    S = T @ tr(.0, 0, .165) @ ro(-18, 'Y'); box('tablet', (.011, .27, .19), (0, 0, 0), mat('tabletrand', (.01, .01, .011), .25, .4), .005, S); box('schirm', (.002, .252, .172), (.0062, 0, 0), mat('schirm', (.01, .012, .014), .12, em=(.05, .3, .36), es=.55), 0, S)
    P = tr(x + .06, 1.02, .95) @ ro(-6, 'Z'); box('drucker', (.2, .14, .12), (0, 0, .06), mat('drucker', (.028, .029, .032), .35), .014, P); box('schlitz', (.01, .09, .006), (.03, 0, .1205), mat('fuge'), 0, P)
    bm = bmesh.new(); pr = [(.03 + .06 * (t / 14) ** 2.2, .118 + .2 * t / 14 * (1 - .12 * (t / 14) ** 2)) for t in range(15)]; a = [bm.verts.new((u, -.04, v)) for u, v in pr]; c = [bm.verts.new((u, .04, v)) for u, v in pr]
    for i in range(14): bm.faces.new((a[i], c[i], c[i + 1], a[i + 1]))
    add('bon', bm, mat('papier', (.75, .74, .7), .7), P, smooth=True)
    tuch(tr(x + .03, 1.5, .95) @ ro(90, 'Z'), (.02, .3, .42), 3); tuch(tr(x + .03, 1.83, .95) @ ro(88, 'Z'), (.3, .31, .33), 4); tuch(tr(x + .03, 1.5, 1.04) @ ro(93, 'Z'), (.55, .04, .26), 1)
    lamp('SPOT', (X0 + 1.7, 1.1, 3.05), (X0 + .1, 1.1, 1.2), 230, .06, deg=62, glossy=False)

def schluessel():
    """Schluesselbrett an der Torwand: jeder Anhaenger eine Kundenstimme"""
    cx, cz, w, h = -3.78, 1.72, .74, .98; Y = Y0
    box('brett', (w, .024, h), (cx, Y + .014, cz), mat('brett', (.03, .032, .036), .3, .3), .006); box('kante', (w + .012, .012, h + .012), (cx, Y + .007, cz), mat('alu'), .004)
    al = mat('alu'); cr = mat('chrom', (.75, .76, .78), .12, 1.); sw = mat('kappe'); C = ((.7, .68, .62), (.0, .42, .55), (.7, .68, .62), (.75, .06, .36), (.7, .68, .62), (.75, .36, .03)); k = 0
    for r in range(3):
        box('leiste', (w - .08, .014, .022), (cx, Y + .032, cz + .4 - r * .31), al, .004)
        for c in range(4):
            x = cx + (c - 1.5) * .165; z = cz + .392 - r * .31; k += 1
            tube('haken', [(x, Y + .036, z), (x, Y + .058, z - .008), (x, Y + .062, z + .008)], .0032, cr)
            if (r, c) in ((1, 2), (2, 0)): continue
            tube('ring', [(x + .014 * math.cos(t * math.pi / 5), Y + .056, z - .018 + .014 * math.sin(t * math.pi / 5)) for t in range(10)], .0014, cr, cyc=True)
            M = tr(x, Y + .058, z - .034) @ ro(rnd.uniform(-7, 7), 'Y'); box('schluessel', (.036, .014, .066), (.02, .004, -.03), sw, .006, M @ ro(-10, 'Y')); box('bart', (.009, .004, .05), (.02, .004, -.086), cr, .001, M @ ro(-10, 'Y'))
            box('anhaenger', (.062, .004, .115), (-.016, -.004, -.064), mat('tag_%d' % ((k * 5) % 6), C[(k * 5) % 6], .5), .0019, M @ ro(5, 'Y'))
    lamp('SPOT', (cx, Y + 1.5, 3.05), (cx, Y, cz), 120, .05, deg=44, glossy=False)

def torwand():
    # Zeiten-Tafel (Text kommt per HTML), Karte
    nc = mat('led_c'); cx, cz, w, h = -2.62, 1.98, 1.16, .8
    box('tafel', (w, .03, h), (cx, Y0 + .02, cz), mat('tafel', (.008, .009, .011), .18), .004)
    for s, l in (((w + .05, .022, .022), (cx, Y0 + .034, cz + h / 2 + .02)), ((w + .05, .022, .022), (cx, Y0 + .034, cz - h / 2 - .02)), ((.022, .022, h + .05), (cx - w / 2 - .02, Y0 + .034, cz)), ((.022, .022, h + .05), (cx + w / 2 + .02, Y0 + .034, cz))): box('neon', s, l, nc, .008)
    m = bpy.data.materials.new('karte'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(H + '/tex/karte.jpg'); b = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .35; b.inputs['Roughness'].default_value = .25
    # Karte haengt an der linken Wand, naeher am Tor
    y, z, w, h = -.5, 1.72, .66, 1.056; box('rahmen', (.03, w + .06, h + .06), (X0 + .018, y, z), mat('alu'), .006)
    bm = bmesh.new(); v = [bm.verts.new((X0 + .035, y + a * w / 2, z + c * h / 2)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = bm.faces.new(v); uv = bm.loops.layers.uv.new()
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    add('karte', bm, m)

def folien():
    st = mat('stahl'); al = mat('alu'); x, y = X0 + .42, 3.12
    for s in (-1, 1):
        box('pfosten', (.05, .05, 1.95), (x, y + s * .84, .975), st, .006); box('fuss', (.56, .07, .04), (x + .02, y + s * .84, .02), st, .008)
    box('quer', (.03, 1.68, .04), (x - .03, y, 1.93), st, .005); box('quer', (.03, 1.68, .04), (x - .03, y, .1), st, .005)
    R = (('f_tuerkis', (0, .5, .56), .2, .3, .28), ('f_magenta', (.7, .01, .33), .16, .35, .6), ('f_pistazie', (.42, .56, .32), .5, 0, .92), ('f_chrom', (.8, .78, .8), .1, 1, 1.24), ('f_orange', (.85, .2, .01), .22, .2, 1.56), ('f_schwarz', (.012, .012, .014), .42, 0, 1.84))
    for n, c, r, me, z in R:
        rr = rnd.uniform(.058, .078); K = tr(x + .03, y, z) @ ro(90, 'X'); lathe('rolle', [(rr - .006, -.75), (rr, -.746), (rr, .746), (rr - .006, .75)], mat(n, c, r, me, Coat_Weight=.6, Coat_Roughness=.08), K, 56)
        lathe('kern', [(.03, -.83), (.03, .83)], mat('karton', (.2, .14, .09), .8), K); lathe('achse', [(.012, -.88), (.012, .88)], al, K)
    lamp('SPOT', (X0 + 2.0, y, 3.05), (x, y, .95), 260, .06, deg=62, glossy=False)

def wagen(M):
    """Rollwagen des Detailers mit Maschine, Flaschen, Tuechern"""
    st = mat('wagen', (.05, .052, .057), .36, .55, Coat_Weight=.3); al = mat('alu'); g = mat('gummi')
    for z in (.2, .52, .86): box('boden', (.66, .42, .02), (0, 0, z), st, .005, M); [box('rand', s, l, st, .004, M) for s, l in (((.66, .012, .05), (0, .204, z + .025)), ((.66, .012, .05), (0, -.204, z + .025)), ((.012, .42, .05), (.324, 0, z + .025)), ((.012, .42, .05), (-.324, 0, z + .025)))]
    for a in (-1, 1):
        for b in (-1, 1):
            box('saeule', (.024, .024, .8), (a * .318, b * .198, .5), al, .006, M); lathe('rad', [(.02, -.014), (.045, -.013), (.05, -.008), (.05, .008), (.045, .013), (.02, .014)], g, M @ tr(a * .3, b * .18, .05) @ ro(90, 'X')); box('gabel', (.03, .04, .06), (a * .3, b * .18, .09), al, .006, M)
    tube('griff', [(-.33, -.17, .86), (-.42, -.17, .96), (-.42, .17, .96), (-.33, .17, .86)], .011, al, M)
    maschine(M @ tr(.2, -.1, .945) @ ro(90, 'Y') @ ro(180, 'Z') @ ro(0, 'X'), (.8, .16, .02))
    for i, c in enumerate(((.02, .32, .5), (.75, .33, .02), (.6, .62, .62))): flasche(M @ tr(-.26 + i * .1, .13, .87) @ ro(-90 + i * 17, 'Z'), c, .21, .037)
    tuch(M @ tr(.17, .04, .53), (.02, .3, .42), 5); tuch(M @ tr(-.16, .0, .53), (.3, .31, .33), 6)
    for i, c in enumerate(((.8, .16, .02), (.75, .55, .03), (.02, .4, .55))): pad(M @ tr(.2, .11, .872 + i * .034), c, .078)
    for i, c in enumerate(((.05, .4, .22), (.03, .03, .035), (.6, .03, .28))): lathe('kanister', [(.07, 0), (.075, .01), (.075, .2), (.03, .24), (.03, .27)], mat('kan%d' % i, c, .3), M @ tr(-.2 + i * .19, 0, .21))

def pruefleuchte(M):
    """Stativ mit LED-Leiste: macht Kratzer sichtbar"""
    st = mat('stahl'); al = mat('alu')
    for k in range(3):
        a = k * 2 * math.pi / 3 + .4; tube('bein', [(0, 0, .55), (.2 * math.cos(a), .2 * math.sin(a), .28), (.38 * math.cos(a), .38 * math.sin(a), .015)], .012, st, M)
    lathe('saeule', [(.016, .4), (.016, 1.55)], al, M); lathe('klemme', [(.026, 1.1), (.026, 1.16)], st, M)
    Q = M @ tr(0, 0, 1.58) @ ro(12, 'X'); box('kopf', (.62, .05, .16), (0, 0, 0), st, .01, Q); box('licht', (.57, .004, .11), (0, .027, 0), mat('led_p', (.02,) * 3, .5, em=(1, .97, .92), es=5), 0, Q)

def reflektor(loc, br, ho, st, col=(.9, .96, 1), tgt=None):
    """Unsichtbare Lichtwand mit weichem Rand: nur in Spiegelungen zu sehen, zeichnet die Form der schwarzen Flaechen"""
    m = bpy.data.materials.new('reflektor'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    op, va, mr, noise, mix = netz(nt); s = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeTexCoord').outputs['Generated'], s.inputs[0])
    def rand(o, w): return op('MULTIPLY', mr(o, 0, w), mr(o, 1, 1 - w))
    f = op('POWER', op('MULTIPLY', rand(s.outputs['X'], .3), rand(s.outputs['Y'], .5)), 1.4)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); L.new(op('MULTIPLY', f, st), e.inputs[1]); L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x * br / 2, y * ho / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    o = add('reflektor', bm, m, Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4())
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False; return o

# ---------- Auto ----------
def netz(nt):
    """Kurzschreibweise fuer Knoten: op(Rechnung), mr(Bereich), va(Vektorrechnung), noise"""
    N, L = nt.nodes, nt.links
    def put(n, xs):
        for i, v in enumerate(xs):
            if hasattr(v, 'links'): L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
    def op(o, *x, cl=False):
        n = N.new('ShaderNodeMath'); n.operation = o; n.use_clamp = cl; put(n, x); return n.outputs[0]
    def va(o, *x, wert=False):
        n = N.new('ShaderNodeVectorMath'); n.operation = o
        if o == 'SCALE': put(n, x[:1]); L.new(x[1], n.inputs['Scale']) if hasattr(x[1], 'links') else n.inputs['Scale'].__setattr__('default_value', x[1])
        else: put(n, x)
        return n.outputs['Value' if wert else 'Vector']
    def mr(s, a, c, d=0., e=1.):
        r = N.new('ShaderNodeMapRange'); [r.inputs[k].__setattr__('default_value', v) for k, v in (('From Min', a), ('From Max', c), ('To Min', d), ('To Max', e))]; L.new(s, r.inputs['Value']); return r.outputs['Result']
    def noise(vec, sc, de=3, farbe=False):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = de; L.new(vec, n.inputs['Vector']); return n.outputs['Color' if farbe else 'Fac']
    def mix(f, a, b):
        c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; L.new(f, c.inputs['Factor'])
        for k, v in (('A', a), ('B', b)):
            if hasattr(v, 'links'): L.new(v, c.inputs[k])
            else: c.inputs[k].default_value = (*v[:3], 1)
        return c.outputs['Result']
    return op, va, mr, noise, mix

def lack(m):
    """Schwarz metallic. DIRT 1: Schleier, Waschkratzer (Swirls) im Klarlack, Staub an Schweller und Tueren. 0: poliert.
    Jeder Kratzer ist eine V-Rille: er kippt die Normale quer zu sich selbst. Darum blitzen nur die Kratzer auf, die quer zum
    Licht liegen, und um jede Lampenspiegelung entsteht von selbst das Spinnennetz. Koordinaten am Auto, nichts schwimmt beim Fahren."""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'): N.remove(n)
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(L):
        if l.to_node == b: L.remove(l)
    b.inputs['Metallic'].default_value = .5; b.inputs['Roughness'].default_value = .3; b.inputs['Coat Weight'].default_value = 1; b.inputs['Alpha'].default_value = 1; b.inputs['Coat IOR'].default_value = 1.55
    op, va, mr, noise, mix = netz(nt); car = bpy.data.objects['Car']
    D = N.new('ShaderNodeValue'); D.name = 'DIRT'; D = D.outputs[0]
    tc = N.new('ShaderNodeTexCoord'); tc.object = car; P = tc.outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(P, sp.inputs[0])
    g = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sn.inputs[0])
    # Rillen: Boegen, deren Mittelpunkt neben dem Feld liegt (sonst Wasserringe), vier Groessen. Ausgabe: Kippvektor im Autoraum
    wob = va('SCALE', va('SUBTRACT', noise(P, 2.1, 1, True), (.5, .5, .5)), .16); Q = va('ADD', P, wob); summe = None
    for i, (sc, br, dichte, tiefe, rad) in enumerate(((3.1, .0030, .17, .30, .30), (4.7, .0017, .20, .34, .20), (6.3, .0012, .22, .36, .13), (9.1, .0008, .24, .38, .08))):
        v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = sc; L.new(va('ADD', Q, (i * 3.7, i * 1.9, i * 5.3)), v.inputs['Vector'])
        wr = N.new('ShaderNodeTexWhiteNoise'); L.new(v.outputs['Position'], wr.inputs['Vector']); neb = va('SCALE', va('NORMALIZE', va('SUBTRACT', wr.outputs['Color'], (.5, .5, .5))), rad)
        r = va('SUBTRACT', va('ADD', Q, (i * 3.7, i * 1.9, i * 5.3)), va('ADD', v.outputs['Position'], neb)); t = op('DIVIDE', va('LENGTH', r, wert=True), br)
        w = N.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '4D'; L.new(op('FLOOR', t), w.inputs['W']); L.new(v.outputs['Position'], w.inputs['Vector'])
        da = op('LESS_THAN', w.outputs['Value'], dichte); hang = op('MULTIPLY', op('SUBTRACT', op('FRACT', t), .5), 2 * tiefe)
        luecke = mr(noise(va('ADD', P, (i * 9., 0, 0)), 5 + 4 * i, 1), .42, .54)  # Boegen setzen ab
        k = va('SCALE', va('NORMALIZE', r), op('MULTIPLY', op('MULTIPLY', da, hang), luecke)); summe = k if summe is None else va('ADD', summe, k)
    dr = N.new('ShaderNodeVectorRotate'); dr.rotation_type = 'Z_AXIS'; L.new(va('SCALE', summe, D), dr.inputs['Vector'])
    f = dr.inputs['Angle'].driver_add('default_value').driver; f.type = 'SUM'; q = f.variables.new(); q.type = 'TRANSFORMS'; q.targets[0].id = car; q.targets[0].transform_type = 'ROT_Z'; q.targets[0].transform_space = 'WORLD_SPACE'
    L.new(va('NORMALIZE', va('ADD', g.outputs['Normal'], dr.outputs['Vector'])), b.inputs['Coat Normal'])
    # Staub: unten an Schweller und Tueren, hinter den Raedern, ein Hauch oben
    fein = mr(noise(P, 420, 2), .3, .7, .55, 1.); lauf = mr(noise(va('MULTIPLY', P, (9., 9., 1.6)), 1., 4), .3, .7, .6, 1.)
    unten = op('POWER', mr(sp.outputs['Z'], .60, .16), 1.5); oben = mr(sn.outputs['Z'], .5, 1.)
    staub = op('MULTIPLY', op('MULTIPLY', op('ADD', op('MULTIPLY', unten, .5), op('MULTIPLY', oben, .035)), lauf), op('MULTIPLY', fein, D), cl=True)
    L.new(mix(staub, (.006, .006, .0075), (.21, .185, .155)), b.inputs['Base Color'])
    L.new(op('SUBTRACT', .5, op('MULTIPLY', staub, .5)), b.inputs['Metallic'])
    L.new(op('ADD', .012, op('ADD', op('MULTIPLY', D, .022), op('MULTIPLY', staub, .5)), cl=True), b.inputs['Coat Roughness'])
    L.new(op('SUBTRACT', 1., op('MULTIPLY', staub, .75)), b.inputs['Coat Weight'])

def felge(m):
    """Felge: 0 dunkler Graphit mit Glanz, 1 grauer Bremsstaub, in den Ecken dichter"""
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(L):
        if l.to_node == b: L.remove(l)
    op, va, mr, noise, mix = netz(nt); D = N.new('ShaderNodeValue'); D.name = 'DIRT'; D = D.outputs[0]
    tc = N.new('ShaderNodeTexCoord'); P = tc.outputs['Object']; ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 4; ao.inputs['Distance'].default_value = .05
    ecke = mr(ao.outputs['AO'], .25, .9, 1., .0); wolke = mr(noise(P, 5, 3), .3, .7, .55, 1.); korn = mr(noise(P, 160, 2), .3, .7, .8, 1.)
    st = op('MULTIPLY', op('MULTIPLY', op('ADD', .50, op('MULTIPLY', ecke, .40)), op('MULTIPLY', wolke, korn)), D, cl=True)
    L.new(mix(st, (.2, .205, .215), (.2, .172, .145)), b.inputs['Base Color']); L.new(mr(st, 0, .6, .9, .05), b.inputs['Metallic']); L.new(mr(st, 0, .5, .2, .8), b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 1; L.new(mr(st, 0, .35, 1., 0.), b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .04

def reifen():
    """Reifen: 0 satt schwarz gepflegt, 1 ausgeblichen grau"""
    m = bpy.data.materials['tire_rubber']; nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    D = N['DIRT'].outputs[0]; op, va, mr, noise, mix = netz(nt); P = N.new('ShaderNodeTexCoord').outputs['Object']
    st = op('MULTIPLY', mr(noise(P, 14, 5), .3, .7, .75, 1.), D)
    L.new(mix(st, (.009, .009, .01), (.075, .07, .063)), b.inputs['Base Color']); L.new(mr(st, 0, .7, .42, .95), b.inputs['Roughness'])

def stell_muede(lack=1., felgen=None):
    """Zustand je Dienstleistung: Lack und Raeder getrennt, 1 muede, 0 fertig"""
    felgen = lack if felgen is None else felgen
    for m in bpy.data.materials:
        if m.use_nodes and 'DIRT' in m.node_tree.nodes: m.node_tree.nodes['DIRT'].outputs[0].default_value = lack if m.get('is_paint') else felgen

def auto():
    import car_m6
    car_m6.GLB = os.path.join(H, '..', 'v4', 'assets', 'm6.glb'); car_m6.paint_nodes = lack; car_m6.rim_nodes = felge; car_m6.DROP_MAT += ('red.001',)
    car, spins, meshes, wr = car_m6.import_car(); model = bpy.data.objects['CarModel']
    import verdeck
    R = verdeck.bauen(model)
    for o in R: o.hide_render = o.hide_viewport = False
    verdeck.stellen({'auf': 0., 'zu': 1.}.get(A['dach']) if A['dach'] in ('auf', 'zu') else float(A['dach']))
    car.location = (-.35, 2.7, 0); car.rotation_euler = (0, 0, math.pi / 2 + .38); reifen(); stell_muede(float(A['muede_lack'] or A['muede']), float(A['muede_felgen'] or A['muede'])); return car

# ---------- Szene ----------
CAMS = dict(tel=((2.45, 9.25, 1.5), (-1.25, 3.0, .95), 15., 0, 0), pc=((2.55, 8.7, 1.4), (-1.05, 2.7, .95), 26., .135, .03),
            bank=((-2.1, 2.3, 1.75), (-5, 1.0, 1.5), 30., 0, 0), brett=((-3.4, 1.0, 1.75), (-3.78, -1, 1.72), 30., 0, 0), wagen=((.7, 3.9, 1.5), (2.45, 1.6, .7), 34., 0, 0), haube=((-.6, 6.6, 1.55), (-.9, 4.2, .8), 34., 0, 0))
def szene():
    """baut alles ohne zu rendern (film.py benutzt das); gibt (scene, kamera) zurueck"""
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = int(A['spp']); s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03; s.cycles.sample_clamp_indirect = 6; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = int(A['w']), int(A['h']); s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.004, .005, .008, 1)
    auto(); raum(); waben(); arbeitsplatz(); schluessel(); torwand(); folien(); wagen(tr(2.35, 1.35, 0) @ ro(28, 'Z')); pruefleuchte(tr(2.3, -.25, 0) @ ro(28, 'Z'))
    reflektor((X1 - .08, 1.9, 1.3), 5.2, .5, 9., tgt=(X1 - 1, 1.9, 1.3))
    for l in ((2.75, 5.9, 2.35), (2.75, 3.4, 2.35), (1.2, -.4, 2.9)): lamp('SPOT', l, (-.3, 2.8, .7), 34, .035, deg=60)  # kleine harte Lampen: um ihren Reflex steht das Netz der Kratzer
    # Lichtband rechts (zeichnet die Flanke), Streiflicht ueber den Waenden, kuehle Kante von hinten
    lamp('AREA', (X1 - .15, 4.6, 1.75), (-.6, 3.2, .6), 95, 5.2, .1, (.82, .93, 1))
    lamp('AREA', (X0 + .55, 5.0, GH - .06), (X0 + .1, 5.0, 1.0), 120, .06, 8.5, (.75, .9, 1), glossy=False)
    lamp('AREA', (-3.3, Y0 + .5, GH - .06), (-3.3, Y0, 1.2), 34, 3.0, .06, (.8, .92, 1), glossy=False)
    lamp('AREA', (-3.6, 4.6, 2.7), (-.6, 3.0, .5), 70, .3, 2.4, (.35, .85, 1), glossy=False)
    s.view_settings.exposure = .3
    cd = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cd); s.collection.objects.link(c); s.camera = c
    return s, c

def stell_kamera(c, n):
    cd = c.data; p, t, f, sx, sy = CAMS[n]; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = f; cd.shift_x = sx; cd.shift_y = sy; c.location = p; c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = .02

def main():
    s, c = szene()
    for n in A['cam'].split(','):
        stell_kamera(c, n)
        s.render.filepath = f"{A['out']}/{n}{A['name']}.png"; bpy.ops.render.render(write_still=True)
if __name__ == '__main__': main()
