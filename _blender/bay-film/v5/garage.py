# garage.py: Glanzleistung v5, Hauptbild der Werkstatt. Alles aus Code ausser dem Auto (../v4/assets/m6.glb).
#   ~/bpy/bin/python garage.py out=/tmp/x w=540 h=960 spp=32 cam=tel|pc|<nah> muede=1|0 muede_lack= muede_felgen= muede_innen= dach=auf|zu|0..1
#   cam auch: <station>_tel, <station>_pc (STATIONEN); punkte=1 schreibt daneben <cam>.json mit den Ecken von Tafel, Karte, Bon, Anhaengern
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'v4', 'scripts')]
A = dict(out='/tmp/x', w='540', h='960', spp='32', cam='tel', muede='1', muede_lack='', muede_felgen='', muede_innen='', dach='auf', name='', punkte='0', schluessel='')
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
    if kind == 'POINT': l.shadow_soft_size = size
    elif kind == 'SPOT': l.spot_size = math.radians(deg); l.spot_blend = .6; l.shadow_soft_size = size
    else: l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy or size
    o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy
    return o

# ---------- Raum ----------
def boden():
    """Epoxidharz mit Flocken unter Klarlack: Flocken in drei Toenen, leichte Wellen und matte Laufspuren im Lack"""
    m = bpy.data.materials.new('boden'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']; op, va, mr, noise, mix = netz(nt)
    P = N.new('ShaderNodeTexCoord').outputs['Object']; f = None; grund = mix(noise(P, 1.3, 5), (.021, .023, .027), (.033, .036, .041)); farbe = grund
    for sc, sch, c in ((170, .968, (.095, .10, .108)), (120, .986, (.03, .07, .08)), (210, .93, (.010, .011, .012))):
        v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = sc; L.new(P, v.inputs['Vector']); r = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], r.inputs[0]); farbe = mix(op('GREATER_THAN', r.outputs[0], sch), farbe, c)
    L.new(farbe, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .42; b.inputs['Coat Weight'].default_value = 1
    spur = noise(va('MULTIPLY', P, (1.1, 6., 1.)), 1.4, 6); L.new(op('ADD', mr(noise(P, .9, 5), .35, .7, .035, .06), mr(spur, .55, .8, 0, .04)), b.inputs['Coat Roughness'])
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .25; u.inputs['Distance'].default_value = .002; L.new(noise(P, 3.2, 1), u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Coat Normal']); return m

def wand():
    """pulverbeschichtete Paneele: feine Narbung, jede Platte einen Hauch anders"""
    m = mat('wand', (.034, .038, .043), .42, Coat_Weight=.2, Coat_Roughness=.28); nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']; op, va, mr, noise, mix = netz(nt)
    P = N.new('ShaderNodeNewGeometry').outputs['Position']; z = N.new('ShaderNodeObjectInfo').outputs['Random']; w = noise(P, 1.7, 5)
    L.new(mix(op('ADD', op('MULTIPLY', z, .6), op('MULTIPLY', w, .4)), (.030, .034, .039), (.043, .047, .052)), b.inputs['Base Color']); L.new(op('ADD', mr(w, .3, .7, .34, .48), op('MULTIPLY', z, .06)), b.inputs['Roughness'])
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .0004; L.new(noise(P, 420, 2), u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Normal']); return m

def raum():
    W = wand(); F = mat('fuge', (.006, .006, .007), .8); dk = mat('decke', (.012, .013, .015), .8)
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

# ---------- Formhelfer ----------
def flaeche(n, V, Fs, m, M=None, uv=None, smooth=True, dick=0, idx=None, mats=()):
    """Netz aus Punkten und Flaechen; uv je Punkt, idx je Flaeche"""
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], Fs); me.update(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    for q in mats: me.materials.append(q)
    if uv:
        l = me.uv_layers.new(name='uv')
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices): l.data[li].uv = uv[vi]
    for i, p in enumerate(me.polygons):
        p.use_smooth = smooth
        if idx: p.material_index = idx[i]
    if smooth: me.set_sharp_from_angle(angle=math.radians(40))
    if M is not None: o.matrix_world = M
    if dick: d = o.modifiers.new('s', 'SOLIDIFY'); d.thickness = dick; d.offset = 0
    return o

def gitter(a, b, um=False): return [(i * b + j, (i + 1) * b + j, (i + 1) * b + (j + 1) % b, i * b + (j + 1) % b) for i in range(a - 1) for j in range(b if um else b - 1)]

def kurve(xs, t):
    """Catmull-Rom durch Tupel, t in 0..len-1"""
    i = min(int(t), len(xs) - 2); u = t - i; p = [xs[max(0, i - 1)], xs[i], xs[i + 1], xs[min(len(xs) - 1, i + 2)]]
    return [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(*p)]

def loft(n, S, m, M, seg=36, fein=5, mats=(), wahl=None):
    """Koerper laengs Z aus Schnitten (z, Mitte x, Radius x, Radius y, Eckigkeit 2 = rund). wahl(z, winkel) -> Materialindex"""
    V = []; Z = []; k = (len(S) - 1) * fein + 1
    for r in range(k):
        z, cx, rx, ry, e = kurve(S, r / fein); Z.append(z)
        for i in range(seg):
            a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a); V.append((cx + math.copysign(abs(c) ** (2 / e), c) * rx, math.copysign(abs(s) ** (2 / e), s) * ry, z))
    F = gitter(k, seg, True); idx = [wahl((Z[f // seg] + Z[f // seg + 1]) / 2, 2 * math.pi * (f % seg + .5) / seg) for f in range(len(F))] if wahl else None
    F += [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))]
    if idx: idx += [0, 0]
    return flaeche(n, V, F, m, M, idx=idx, mats=mats)

def extr(n, P, th, m, M, bev=.002):
    """Umriss (x, z) mit Dicke th laengs Y, Kanten gerundet"""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, -th / 2, z)) for x, z in P]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, th, 0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    return add(n, bm, m, M, smooth=True)

def weich(P, k=4):
    """geschlossenen Umriss abrunden"""
    n = len(P); return [tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n])) for i in range(n) for u in [q / k for q in range(k)]]

def kabel(n, P, r, m, M=None): return tube(n, P, r, m, M)

def stoff(n, col, ro=.95, korn=900, tiefe=.0006, hell=.62, **k):
    """Material mit feinem Flor oder Schaumporen"""
    neu = n not in bpy.data.materials; m = mat(n, col, ro, **k)
    if neu:
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']; t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = korn; t.inputs['Detail'].default_value = 3; L.new(N.new('ShaderNodeTexCoord').outputs['Object'], t.inputs['Vector'])
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .6; u.inputs['Distance'].default_value = tiefe; L.new(t.outputs['Fac'], u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Normal'])
        op, va, mr, noise, mix = netz(nt); L.new(mix(mr(t.outputs['Fac'], .3, .7), tuple(c * hell for c in col), col), b.inputs['Base Color'])
    return m

def bildmat(n, datei, ro=.4, glut=0., **k):
    m = bpy.data.materials.get(n)
    if m: return m
    m = mat(n, (1, 1, 1), ro, **k); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(H + '/tex/' + datei); b = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    if glut: m.node_tree.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glut
    return m

def bild(n, br, ho, m, M):
    """Rechteck in YZ, Bild nach +X"""
    return flaeche(n, [(0, -br / 2, -ho / 2), (0, br / 2, -ho / 2), (0, br / 2, ho / 2), (0, -br / 2, ho / 2)], [(0, 1, 2, 3)], m, M, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

# ---------- Detailer-Sachen ----------
LIQ = ((.02, .30, .48), (.55, .03, .24), (.75, .30, .02), (.62, .63, .64), (.05, .36, .2), (.018, .018, .021))
def etikett(M, nr, r, z0, z1, bogen=270, ry=None):
    """Etikett nr (0..11) aus dem Atlas, um die Flasche gewickelt, Mitte zeigt nach +X"""
    s = 40; V = []; uv = []; c, w = nr % 4, nr // 4
    for i in range(s + 1):
        a = math.radians(-bogen / 2 + bogen * i / s)
        for q in (0, 1): V.append((r * math.cos(a), (ry or r) * math.sin(a), z0 if q == 0 else z1)); uv.append(((c + .004 + .992 * i / s) / 4, 1 - (w + (.996 if q == 0 else .004)) / 3))
    flaeche('etikett', V, gitter(s + 1, 2), bildmat('etiketten', 'etiketten.jpg', .38, Coat_Weight=.3, Coat_Roughness=.2), M, uv=uv)

def spruehkopf(M, akz=(.55, .03, .06)):
    """Spruehkopf nach echtem Vorbild: Ueberwurf mit Rippen, Kopf im Seitenprofil, gebogener Abzug. z = 0 am Flaschenhals, Duese nach +X"""
    sw = mat('kappe', (.014, .014, .016), .42); ak = mat('akz_%d' % int(akz[0] * 99), akz, .4)
    bm = bmesh.new(); R = []
    for r, z in ((.0145, 0), (.0155, .001), (.0155, .015), (.0135, .0175)): R.append([bm.verts.new(((r + (.0006 if i % 2 else 0)) * math.cos(math.pi * i / 32), (r + (.0006 if i % 2 else 0)) * math.sin(math.pi * i / 32), z)) for i in range(64)])
    for a, b in zip(R, R[1:]):
        for i in range(64): bm.faces.new((a[i], a[(i + 1) % 64], b[(i + 1) % 64], b[i]))
    bm.faces.new(R[-1]); add('ring', bm, sw, M)
    extr('kopf', weich([(-.012, .016), (-.017, .03), (-.034, .043), (-.036, .052), (-.02, .058), (.012, .059), (.036, .057), (.042, .05), (.04, .041), (.022, .036), (.012, .03), (.011, .016)], 3), .021, sw, M, .0035)
    extr('abzug', weich([(.02, .037), (.026, .02), (.036, .004), (.037, -.018), (.033, -.03), (.0365, -.031), (.042, -.018), (.0415, .004), (.034, .022), (.03, .038)], 3), .0125, sw, M, .0016)
    D = M @ tr(.041, 0, .0495) @ ro(90, 'Y'); lathe('duese', [(.0078, 0), (.0092, .002), (.0092, .011), (.007, .0125), (.0022, .0125), (.002, .011)], ak, D, 8)

def flasche(M, farbe, h=.2, r=.036, kopf='spray', nr=0, akz=(.55, .03, .06)):
    """kopf: spray (Spruehflasche), kanne (Literflasche mit Klappdeckel), flach (ovale Politurflasche), tropf (Keramikflaeschchen)"""
    n = 'fl_%d' % (int(farbe[0] * 99) * 10000 + int(farbe[1] * 99) * 100 + int(farbe[2] * 99)); sw = mat('kappe', (.014, .014, .016), .42)
    liq = mat(n, farbe, .3, Coat_Weight=.35, Coat_Roughness=.12, Subsurface_Weight=.15, Subsurface_Scale=.01)
    if kopf == 'spray':
        lathe('flasche', [(r * .82, .0025), (r * .9, 0), (r * .985, .003), (r, .008), (r, h * .60), (r * .985, h * .655), (r * .93, h * .71), (r * .83, h * .765), (r * .68, h * .815), (r * .5, h * .855), (r * .40, h * .885), (r * .385, h * .93)], liq, M, 48)
        etikett(M, nr, r * 1.008, h * .10, h * .57); spruehkopf(M @ tr(0, 0, h * .90), akz)
    elif kopf == 'kanne':
        lathe('flasche', [(r * .84, .003), (r * .92, 0), (r, .005), (r, h * .72), (r * .97, h * .775), (r * .86, h * .82), (r * .62, h * .85), (r * .42, h * .862), (r * .40, h * .9)], liq, M, 48); etikett(M, nr, r * 1.008, h * .12, h * .64)
        lathe('deckel', [(r * .50, h * .872), (r * .52, h * .878), (r * .52, h * .94), (r * .515, h * .943), (r * .52, h * .946), (r * .50, h * .985), (r * .46, h * .995), (.001, h * .998)], sw, M, 40)
        box('lasche', (.007, .012, .004), (r * .53, 0, h * .953), sw, .0015, M)
    elif kopf == 'flach':
        loft('flasche', [(0, 0, r * .56, r * .98, 2.6), (.004, 0, r * .62, r * 1.08, 2.6), (h * .3, 0, r * .62, r * 1.1, 2.6), (h * .62, 0, r * .62, r * 1.08, 2.6), (h * .76, 0, r * .56, r * .86, 2.4), (h * .83, 0, r * .42, r * .5, 2.1), (h * .85, 0, r * .36, r * .36, 2)], liq, M, 48)
        bildflach(M, nr, r * .632, r * .72, h); lathe('deckel', [(r * .44, h * .845), (r * .46, h * .85), (r * .46, h * .93), (r * .42, h * .945), (r * .2, h * .95), (r * .12, h * 1.0), (.001, h * 1.0)], sw, M, 32)
    else:
        lathe('flasche', [(r * .9, 0), (r, .002), (r, h * .55), (r * .9, h * .63), (r * .55, h * .68)], liq, M, 32); etikett(M, nr, r * 1.012, h * .08, h * .5, 300); lathe('deckel', [(r * .7, h * .66), (r * .72, h * .67), (r * .66, h * .95), (r * .6, h)], sw, M, 24)

def bildflach(M, nr, x, y, h):
    c, w = nr % 4, nr // 4; u0, u1 = (c + .2) / 4, (c + .8) / 4; v0, v1 = 1 - (w + .996) / 3, 1 - (w + .004) / 3; V = []; uv = []; s = 12
    for i in range(s + 1):
        t = -1 + 2 * i / s
        for q in (0, 1): V.append((x * max(0, 1 - abs(t * .66) ** 2.6) ** (1 / 2.6) + .0004, y * t, h * (.1 + .5 * q))); uv.append((u0 + (u1 - u0) * i / s, v1 if q else v0))
    flaeche('etikett', V, gitter(s + 1, 2), bildmat('etiketten', 'etiketten.jpg', .38), M, uv=uv)

def pad(M, farbe, r=.075, art='glatt'):
    """Polierschwamm, Arbeitsseite nach +Z: glatt, waffel (Rillen) oder wolle; Klett hinten"""
    c = int(farbe[0] * 99) * 10000 + int(farbe[1] * 99) * 100 + int(farbe[2] * 99); kl = mat('klett', (.02, .02, .022), .9)
    lathe('klett', [(r * .8, -.002), (r * .82, 0), (r * .82, .002)], kl, M, 48)
    if art == 'wolle':
        m = stoff('wolle', (.66, .60, .48), 1., 900, .001, Sheen_Weight=.5); z = random.Random(c); V = []; F = []   # Lammfell: tausende kurze Locken
        lathe('pad', [(r * .86, .001), (r * .95, .008), (r * .96, .014), (r * .86, .02), (r * .5, .022), (.001, .021)], m, M, 48)
        for i in range(5200):
            w = z.uniform(0, 2 * math.pi); q = math.sqrt(z.random()) * 1.12; rr = min(q, .94) * r; h = .020 if q < .94 else z.uniform(.002, .018); nach = max(0, q - .8) * 3.
            d = Vector((math.cos(w) * nach + z.uniform(-.75, .75), math.sin(w) * nach + z.uniform(-.75, .75), 1 if q < .94 else z.uniform(-.1, .7))).normalized(); quer = d.cross(Vector((z.uniform(-1, 1), z.uniform(-1, 1), z.uniform(-1, 1)))).normalized(); l = z.uniform(.007, .0125); P0 = Vector((rr * math.cos(w), rr * math.sin(w), h)); krumm = d.cross(quer) * z.uniform(-.004, .004); n0 = len(V)
            for t, br in ((0, .0011), (.4, .0013), (.75, .0009), (1, .0003)): c0 = P0 + d * l * t + krumm * t * t * 2 - Vector((0, 0, .002 * t * t)); V += [c0 - quer * br, c0 + quer * br]
            F += [(n0 + 2 * k, n0 + 2 * k + 1, n0 + 2 * k + 3, n0 + 2 * k + 2) for k in range(3)]
        flaeche('fell', V, F, m, M); return
    m = stoff('pad_%d_%s' % (c, art), farbe, .95, 1100, .0007)
    if art == 'glatt': P = [(r * .84, .002), (r * .93, .008), (r, .02), (r * .995, .027), (r * .96, .031), (r * .90, .0325), (r * .16, .0325), (r * .14, .031), (r * .135, .012), (.001, .012)]
    else:
        P = [(r * .84, .002), (r * .93, .008), (r, .02), (r * .99, .027), (r * .95, .031)]
        for k in range(6, 0, -1): q = r * .15 * k; P += [(q + .0036, .032), (q + .0022, .0315), (q + .0012, .0275), (q - .0012, .0275), (q - .0022, .0315), (q - .0036, .032)]
        P += [(.001, .032)]
    lathe('pad', P, m, M, 56)

def schrauben(P, M, r=.0032):
    m = mat('schraube', (.25, .25, .26), .3, 1.); f = mat('fuge')
    for x, y, z, ax in P:
        K = M @ tr(x, y, z) @ (ro(90, 'Y') if ax == 'X' else ro(-90, 'X') if ax == 'Y' else ro(90, 'X') if ax == '-Y' else Matrix()); lathe('schraube', [(r, -.001), (r, .0012), (r * .8, .0019), (.0001, .002)], m, K, 14); lathe('schraube', [(r * .42, .0019), (r * .42, .0023)], f, K, 6)

def stecker(M):
    g = mat('gummi'); lathe('stecker', [(.0045, -.03), (.007, -.024), (.0085, -.004), (.018, .004), (.019, .012), (.019, .03), (.0175, .032)], g, M, 28)
    for s in (-1, 1): lathe('stift', [(.0022, .03), (.0022, .048), (.001, .05)], mat('chrom'), M @ tr(s * .0095, 0, 0), 10)

def maschine(M, akzent, art='rota', r=.075, padart='glatt', kab=True):
    """Poliermaschine: Koerper laengs -Z, Teller nach +X. rota: Rotation mit Alu-Getriebekopf und Buegel, exz: Exzenter mit Nase, mini: kleine schlanke"""
    s = mat('gehaeuse', (.02, .021, .024), .40, Coat_Weight=.15, Coat_Roughness=.3); a = mat('akz_%d' % int(akzent[0] * 99), akzent, .38, Coat_Weight=.4); g = stoff('griffgummi', (.012, .012, .013), .7, 1500, .0003); al = mat('guss', (.36, .37, .39), .36, 1.); fu = mat('fuge'); K = M @ ro(90, 'Y')
    unten = lambda w: math.cos(w) > .35   # Seite zum Teller
    if art == 'rota':
        lathe('getriebe', [(.012, -.052), (.026, -.050), (.033, -.044), (.036, -.034), (.037, -.012), (.039, -.008), (.039, .012), (.036, .016), (.034, .03), (.026, .037), (.014, .039), (.012, .046)], al, K, 48)
        loft('hals', [(-.018, -.008, .026, .030, 2.6), (-.035, -.007, .030, .033, 2.6), (-.052, -.006, .0345, .0355, 2.3), (-.060, -.006, .036, .036, 2.1)], al, M)
        loft('koerper', [(-.060, -.006, .0375, .0375, 2.1), (-.064, -.006, .0385, .0385, 2.1), (-.10, -.006, .0392, .0392, 2.1), (-.148, -.006, .0385, .0385, 2.1), (-.176, -.005, .0345, .035, 2.2), (-.20, -.004, .0285, .0285, 2.4), (-.25, -.003, .0265, .0262, 2.5), (-.305, -.003, .0275, .0268, 2.5), (-.335, -.004, .0325, .0305, 2.5), (-.362, -.004, .0335, .031, 2.5), (-.378, -.004, .030, .028, 2.4), (-.385, -.004, .022, .020, 2.2)], s, M, 40, 5, (a, g),
             lambda z, w: 1 if -.075 < z < -.063 else 2 if (-.33 < z < -.19 and not unten(w)) else 0)
        for z in (-.0615, -.150, -.342): loft('naht', [(z - .0006, -.005, *q, 2.3) for q in ((.0392, .0392),)] + [(z + .0006, -.005, *q, 2.3) for q in ((.0392, .0392),)], fu, M, 40, 1) if z == -.0615 else None
        for sy in (-1, 1):   # Luftschlitze am Motor und hinten
            for i in range(5): box('schlitz', (.026 - .003 * abs(i - 2), .0016, .0028), (-.006, sy * .0386, -.095 - i * .0085), fu, .0006, M)
            for i in range(3): box('schlitz', (.018, .0016, .0024), (-.004, sy * .0309, -.346 - i * .0062), fu, .0006, M)
        extr('schalter', weich([(.021, -.198), (.0285, -.206), (.0335, -.24), (.034, -.285), (.028, -.312), (.02, -.316), (.018, -.26)], 4), .024, a, M, .003)
        lathe('regler', [(.0135, -.008), (.0135, .006), (.012, .0075)], g, M @ tr(-.034, 0, -.352) @ ro(-90, 'Y'), 18)
        schrauben([(-.03, y, z, 'X') for y, z in ()] + [(.0, y, .0, '-Y' if y < 0 else 'Y') for y in (-.0395, .0395)], M, .0055)
        for w in (45, 135, 225, 315): schrauben([(-.0515, .021 * math.cos(math.radians(w)), .021 * math.sin(math.radians(w)), 'Z')], M @ tr(0, 0, 0), .0001) if False else None
        # Buegelgriff
        tube('buegel', [(.0, -.04, 0), (0, -.058, .002), (-.004, -.073, .016), (-.012, -.076, .05), (-.02, -.062, .082), (-.023, -.03, .094), (-.023, .03, .094), (-.02, .062, .082), (-.012, .076, .05), (-.004, .073, .016), (0, .058, .002), (0, .04, 0)], .0085, g, M)
        for sy in (-1, 1): lathe('knopf', [(.011, 0), (.012, .002), (.012, .012), (.010, .014)], s, M @ tr(0, sy * .041, 0) @ ro(-90 * sy, 'X'), 20)
        t0 = .046; ende = -.385
    elif art == 'exz':
        loft('koerper', [(.108, -.012, .006, .008, 2.0), (.104, -.012, .015, .019, 2.1), (.088, -.012, .023, .028, 2.2), (.06, -.013, .0255, .031, 2.3), (.036, -.012, .0285, .034, 2.3), (.008, -.012, .034, .0395, 2.3), (-.03, -.012, .0365, .041, 2.3), (-.065, -.012, .0355, .039, 2.3), (-.105, -.011, .031, .0335, 2.4), (-.15, -.009, .0262, .0275, 2.5), (-.21, -.007, .0252, .0262, 2.5), (-.265, -.007, .0268, .0275, 2.5), (-.30, -.008, .031, .0315, 2.5), (-.338, -.008, .0325, .0325, 2.4), (-.358, -.008, .029, .029, 2.3), (-.366, -.008, .02, .02, 2.1)], s, M, 44, 5, (a, g),
             lambda z, w: 2 if (z > .03 and abs(w - math.pi) < 2.35) or (-.285 < z < -.12 and not unten(w)) else 1 if (-.30 < z < -.287) or (.018 < z < .027) else 0)
        lathe('glocke', [(.030, .008), (.041, .014), (.046, .022), (.049, .036), (.050, .046), (.047, .049), (.040, .049)], g, K, 48); lathe('glocke', [(.0502, .040), (.0508, .041), (.0508, .044), (.0502, .045)], a, K, 48)
        for sy in (-1, 1):
            for i in range(6): box('schlitz', (.024 - .0025 * abs(i - 2), .0018, .0026), (-.014, sy * (.0405 - .0004 * i * i / 3), -.028 - i * .0078), fu, .0006, M @ tr(0, 0, 0))
            for i in range(3): box('schlitz', (.016, .0016, .0024), (-.008, sy * .0322, -.318 - i * .0062), fu, .0006, M)
        extr('schalter', weich([(.017, -.14), (.024, -.148), (.029, -.175), (.03, -.215), (.024, -.245), (.016, -.25), (.014, -.19)], 4), .023, a, M, .003)
        lathe('regler', [(.012, -.008), (.012, .005), (.0105, .0065)], g, M @ tr(-.0385, 0, -.328) @ ro(-90, 'Y'), 18); t0 = .054; ende = -.366
    else:
        loft('koerper', [(.040, -.004, .006, .010, 2), (.036, -.004, .015, .018, 2.1), (.02, -.004, .021, .023, 2.2), (-.005, -.004, .0225, .024, 2.2), (-.03, -.004, .0215, .022, 2.2), (-.055, -.003, .019, .0195, 2.3), (-.09, -.002, .0175, .018, 2.4), (-.14, -.002, .0185, .019, 2.4), (-.19, -.002, .021, .0215, 2.4), (-.222, -.002, .0215, .022, 2.4), (-.236, -.002, .019, .0195, 2.2), (-.24, -.002, .012, .012, 2)], s, M, 36, 5, (a, g), lambda z, w: 1 if -.052 < z < -.046 or -.232 < z < -.205 else 2 if -.2 < z < -.065 and not unten(w) else 0)
        lathe('hals', [(.016, .012), (.018, .016), (.018, .026), (.010, .029), (.010, .034)], al, K, 32); box('schalter', (.004, .011, .024), (.0165, 0, -.10), a, .0018, M); t0 = .034; ende = None
    # Teller und Schwamm
    k = min(1, r / .075); lathe('teller', [(.010, t0 - .004), (.016, t0), (.030 * k + .004, t0 + .003), (.058 * k, t0 + .007), (.0615 * k, t0 + .010), (.0615 * k, t0 + .013)], g, K, 48); lathe('teller', [(.062 * k, t0 + .013), (.062 * k, t0 + .0145)], fu, K, 48)
    pad(K @ tr(0, 0, t0 + .0165), akzent, r, padart)
    if ende and kab: lathe('knick', [(.0085, ende + .004), (.0078, ende - .006), (.0084, ende - .008), (.0068, ende - .018), (.0074, ende - .02), (.0056, ende - .034), (.0048, ende - .04)], g, M @ tr(-.005, 0, 0), 20)

def halter(M):
    """Wandhalter: Blech mit zwei Schrauben und Gabel, auf der der Getriebekopf liegt. Ursprung an der Wand, Maschinenachse 72 mm davor, Kopfmitte z = 0"""
    st = mat('halter', (.05, .052, .056), .38, .7); box('halter', (.004, .11, .075), (.002, 0, -.07), st, .0015, M); schrauben([(.004, y, -.07, 'X') for y in (-.044, .044)], M, .0045)
    for s in (-1, 1):
        tube('gabel', [(.003, s * .052, -.055), (.04, s * .052, -.055), (.075, s * .05, -.054), (.108, s * .049, -.052), (.114, s * .049, -.045), (.115, s * .049, -.034)], .0045, st, M); lathe('kappe', [(.0052, -.04), (.0056, -.038), (.0056, -.026), (.004, -.0235)], mat('gummi'), M @ tr(.115, s * .049, 0), 14)

def schlinge(M, l=.34, b=.05, n=3, z0=0.):
    """aufgewickeltes Kabel an einem Haken, oben gebunden"""
    P = []
    for i in range(n * 14 + 1):
        t = 2 * math.pi * i / 14; P.append((.018 + .0085 * (i / 14) + .004 * math.sin(3 * t), b * (1 + .12 * math.sin(i / 14 * 2.1)) * math.sin(t), -l / 2 + l / 2 * math.cos(t) + .012 * math.sin(i / 14 * 1.7) * (1 - math.cos(t))))
    tube('kabel', P, .0038, mat('gummi'), M); tube('haken', [(-.02, 0, -.006), (.03, 0, -.0065), (.055, 0, -.006), (.06, 0, .008)], .003, mat('chrom', (.75, .76, .78), .12, 1.), M)
    return M @ Vector(P[-1])

def tuch(M, farbe, n=1, br=.21, ti=.155):
    """Mikrofasertuecher, zweimal gefaltet: vorn (+X) runde Falte, an den Seiten vier Lagen mit Kettelnaht"""
    c = int(farbe[0] * 99) * 100 + int(farbe[2] * 99); m = stoff('tuch_%d' % c, farbe, 1., 650, .0016, Sheen_Weight=.6, Sheen_Roughness=.4); k = stoff('naht_%d' % c, tuple(v * .45 for v in farbe), 1., 1400, .001); h = .0046; zz = .001
    for i in range(n):
        dx, dy, w = rnd.uniform(-.006, .005), rnd.uniform(-.006, .006), rnd.uniform(-2.2, 2.2); B = br * rnd.uniform(.975, 1.015); ph = [rnd.uniform(0, 6.3) for _ in range(6)]; T = M @ tr(dx, dy, zz) @ ro(w, 'Z')
        for auss in (1, 0):
            r = h * (1.5 if auss else .5); zm = h * 2; L = ti / 2 - (0 if auss else .009) - r; Q = [(-ti / 2 + (L + ti / 2) * q / 12, zm - r) for q in range(13)] + [(L + r * math.sin(a), zm - r * math.cos(a)) for a in [math.pi * q / 8 for q in range(1, 8)]] + [(L - (L + ti / 2) * q / 12, zm + r) for q in range(13)]
            V = []; S = 26; ys = [0, .02, .024] + [.024 + .952 * q / S for q in range(1, S)] + [.976, .98, 1]
            for u, v in Q:
                for yy in ys:
                    e = min(yy, 1 - yy) * B; y = (yy - .5) * B; f = .0011 * math.sin(38 * y + ph[0]) * math.sin(30 * u + ph[1]) + .0008 * math.sin(90 * u + ph[2] + 60 * y); oben = v / (4 * h)
                    V.append((u + .0016 * math.sin(26 * y + ph[3]) + .001 * math.sin(71 * y + ph[4]), y + .0022 * math.sin(33 * u + ph[5]) * (abs(yy - .5) * 2), v + h / 2 - h * .0 + f * (.35 + oben) - oben * .0032 * max(0, 1 - e / .016) ** 2 - oben * .003 * max(0, 1 - (u + ti / 2) / .014) ** 2))
            g = len(ys); F = gitter(len(Q), g); flaeche('tuch', V, F, m, T, idx=[1 if f % (g - 1) in (0, 1, g - 2, g - 3) else 0 for f in range(len(F))], mats=(k,), dick=h * .93)
        zz += h * 4.05

def haengetuch(M, farbe, br=.3, l1=.3, l2=.24, r=.014):
    """Tuch ueber einer Stange (laengs Y durch den Ursprung), faellt in Falten"""
    c = int(farbe[0] * 99) * 100 + int(farbe[2] * 99); m = stoff('tuch_%d' % c, farbe, 1., 650, .0016, Sheen_Weight=.6, Sheen_Roughness=.4); k = stoff('naht_%d' % c, tuple(v * .45 for v in farbe), 1., 1400, .001); V = []; A, B = 56, 60; Lg = l1 + l2 + math.pi * r
    for i in range(A):
        s = Lg * i / (A - 1)
        for j in range(B):
            v = j / (B - 1) - .5
            if s < l1: x, z, d = r, -(l1 - s), l1 - s
            elif s < l1 + math.pi * r: a = (s - l1) / r; x, z, d = r * math.cos(a), r * math.sin(a), 0
            else: x, z, d = -r, -(s - l1 - math.pi * r), s - l1 - math.pi * r
            e = min(1, d / .16); w = (.013 * math.sin(v * 17 + 1.2 + d * 3) + .006 * math.sin(v * 39 + d * 9)) * e; V.append((x + w + (.004 * e if x > 0 else -.004 * e), v * br * (1 - .13 * e), z + .010 * e * math.sin(v * 5 + 1)))
    F = gitter(A, B); g = B - 1; flaeche('tuch', V, F, m, M, idx=[1 if f % g in (0, g - 1) or f // g in (0, A - 2) else 0 for f in range(len(F))], mats=(k,), dick=.0032)

def buerste(M, farbe):
    """Felgenpinsel"""
    lathe('stiel', [(.005, 0), (.0075, .004), (.0085, .05), (.0065, .1), (.009, .125), (.010, .13)], mat('akz_%d' % int(farbe[0] * 99), farbe, .4), M, 20); lathe('zwinge', [(.0105, .128), (.011, .13), (.011, .145), (.0105, .147)], mat('kappe'), M, 20)
    lathe('borsten', [(.0098, .146), (.011, .165), (.013, .188), (.0118, .195), (.007, .199), (.001, .2)], stoff('borsten', (.05, .045, .04), 1., 700, .003), M, 28)

def steckdosen(M, n=4):
    """Aufbau-Steckdosenleiste, laengs Y, Vorderseite +X"""
    k = mat('dose', (.03, .031, .034), .4); f = mat('fuge'); box('leiste', (.04, n * .056 + .03, .062), (.02, 0, 0), k, .004, M)
    for i in range(n):
        K = M @ tr(.0402, (i - (n - 1) / 2) * .056, 0) @ ro(90, 'Y'); lathe('dose', [(.0225, -.001), (.0235, .0012), (.0205, .0022), (.0195, .001), (.0195, -.002)], k, K, 32); lathe('dose', [(.0193, -.0005), (.0193, .0004)], f, K, 32)

def arbeitsplatz():
    st = mat('stahl', (.045, .047, .052), .34, .75); ko = mat('korpus', (.022, .024, .027), .38, .2, Coat_Weight=.3, Coat_Roughness=.2); al = mat('alu'); hz = gebuerstet('platte', (.075, .078, .084), .30, 'Y'); so = mat('sockel'); fu = mat('fuge'); gu = mat('gummi'); cr = mat('chrom', (.75, .76, .78), .12, 1.)
    x = X0 + .34; y0, y1 = .0, 2.05
    box('platte', (.66, y1 - y0, .04), (x, (y0 + y1) / 2, .93), hz, .004); box('sockelb', (.5, y1 - y0 - .06, .08), (x - .04, (y0 + y1) / 2, .04), so, .003); box('matte', (.40, .86, .004), (x + .06, 1.30, .952), gu, .0015)
    k = (y1 - y0) / 3
    for i in range(3):
        yy = y0 + (i + .5) * k; box('korpus', (.58, k - .004, .82), (x - .02, yy, .495), ko, .004); zz = .1
        for hh in ((.19, .19, .19, .21) if i != 1 else (.4, .38)):
            box('front', (.016, k - .012, hh - .006), (x + .278, yy, zz + hh / 2), ko, .003); box('griff', (.012, k - .10, .003), (x + .291, yy, zz + hh - .022), al, .001); box('griff', (.003, k - .10, .016), (x + .296, yy, zz + hh - .029), al, .001)
            box('schild', (.0014, .07, .022), (x + .2868, yy - k / 2 + .09, zz + hh - .06), mat('papier', (.75, .74, .7), .7), .0004); lathe('schloss', [(.0085, 0), (.0085, .002), (.007, .003), (.0001, .003)], al, tr(x + .286, yy + k / 2 - .05, zz + hh - .055) @ ro(90, 'Y'), 20); zz += hh + .005
    # Lochwand
    pm = bpy.data.materials.new('lochwand'); pm.use_nodes = True; nt = pm.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = .4; op, va, mr, noise, mix = netz(nt); P = N.new('ShaderNodeTexCoord').outputs['Object']
    d = va('LENGTH', va('MULTIPLY', va('SUBTRACT', va('FRACTION', va('SCALE', P, 1 / .038)), (.5, .5, .5)), (0, 1, 1)), wert=True); loch = mr(d, .125, .14)
    L.new(mix(loch, (.0015, .0015, .0015), (.062, .066, .073)), b.inputs['Base Color']); L.new(mr(noise(P, 60, 3), .3, .7, .38, .5), b.inputs['Roughness'])
    u = N.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0015; L.new(mr(d, .11, .16), u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Normal'])
    box('lochwand', (.012, y1 - y0, .86), (X0 + .03, (y0 + y1) / 2, 1.47), pm, .002); schrauben([(X0 + .036, y, z, 'X') for y in (y0 + .03, (y0 + y1) / 2, y1 - .03) for z in (1.07, 1.87)], Matrix(), .005)
    # Maschinen haengen am Getriebekopf in der Gabel, Schwamm nach vorn, Kabel aufgewickelt daneben
    wz = X0 + .036
    for y, z, a, art, pa in ((.24, 1.73, (.72, .13, .015), 'rota', 'wolle'), (.62, 1.73, (.02, .38, .52), 'exz', 'waffel')):
        halter(tr(wz, y, z)); maschine(tr(wz + .078, y, z), a if art == 'exz' else (.72, .13, .015), art, .075, pa)
        E = -.425 if art == 'rota' else -.406; q = schlinge(tr(wz + .012, y + .165, z - .09), .30, .045, 3); q = (q.x, q.y, q.z)
        tube('kabel', [(wz + .073, y, z + E), (wz + .072, y + .002, z + E - .05), (wz + .06, y + .04, z + E - .085), (wz + .04, y + .10, z + E - .05), (wz + .032, y + .15, z - .30), (wz + .03, y + .17, z - .16), (wz + .03, y + .165, z - .092)], .0038, gu)
    halter(tr(wz, .985, 1.76) @ Matrix.Diagonal((.72, .62, .7, 1))); maschine(tr(wz + .052, .985, 1.76), (.55, .03, .2), 'mini', .042)
    # Schwaemme auf Haken, nicht im Raster gestempelt
    for y, z, c, r, art in ((1.24, 1.755, (.74, .2, .02), .080, 'waffel'), (1.44, 1.755, (.74, .5, .03), .080, 'glatt'), (1.64, 1.755, (.02, .3, .45), .080, 'waffel'), (1.86, 1.75, (.72, .7, .64), .083, 'wolle'),
                            (1.21, 1.555, (.62, .03, .2), .066, 'glatt'), (1.385, 1.555, (.025, .025, .028), .066, 'waffel'), (1.56, 1.555, (.66, .66, .66), .066, 'glatt'), (1.21, 1.40, (.74, .5, .03), .042, 'glatt'), (1.32, 1.40, (.02, .3, .45), .042, 'glatt')):
        dick = rnd.choice((0, 0, .034)) if r > .06 else 0; X = tr(wz + .012, y, z) @ ro(90, 'Y') @ ro(rnd.uniform(0, 90), 'Z')
        if dick: pad(X, (c[0] * .8, c[1] * .8, c[2] * .8), r * .98, 'glatt')
        pad(X @ tr(0, 0, dick), c, r, art); lathe('haken', [(.0045, -.014), (.0045, .037 + dick), (.0085, .038 + dick), (.0085, .042 + dick), (.007, .043 + dick)], cr, X, 16)
    for i, (y, a) in enumerate(((1.47, (.72, .13, .015)), (1.52, (.55, .03, .2)), (1.57, (.02, .38, .52)))):
        lathe('ring', [(.0125, -.003), (.0125, .003)], cr, tr(wz + .022, y, 1.418), 20) ; buerste(tr(wz + .022, y, 1.45 + .012 * i) @ ro(180, 'X') @ ro(rnd.uniform(-4, 4), 'X'), a)
        box('halter', (.012, .012, .004), (wz + .006, y, 1.418), cr, .001)
    # Handleuchte und Schere Haken: Klebebandrollen auf einer Stange
    tube('haken', [(wz, 1.70, 1.44), (wz + .09, 1.70, 1.44), (wz + .1, 1.70, 1.45)], .004, cr)
    for i, c in enumerate(((.02, .3, .55), (.75, .55, .05), (.02, .3, .55))): lathe('band', [(.038, 0), (.038, .0008), (.052, .0008), (.052, .0195), (.038, .0195), (.038, 0)], mat('band_%d' % (i % 2), c, .55), tr(wz + .012 + i * .023, 1.70, 1.4055) @ ro(90, 'Y'), 40)
    haengetuch(tr(wz + .05, 1.90, 1.485), (.02, .24, .34), .17, .2, .16, .006); tube('haken', [(wz, 1.90, 1.483), (wz + .05, 1.80, 1.483), (wz + .05, 2.0, 1.483), (wz, 1.90, 1.483)], .003, cr)
    # Regal mit Flaschen und LED
    box('bord', (.24, y1 - y0, .022), (X0 + .14, (y0 + y1) / 2, 1.989), st, .003); box('led', (.012, y1 - y0 - .06, .008), (X0 + .245, (y0 + y1) / 2, 1.974), mat('led_w', (.02,) * 3, .5, em=(1, .9, .8), es=9), 0)
    for y in (y0 + .3, (y0 + y1) / 2, y1 - .3): extr('konsole', [(X0 + .02, 1.978), (X0 + .2, 1.978), (X0 + .2, 1.970), (X0 + .035, 1.905), (X0 + .02, 1.905)], .006, st, tr(0, y, 0), .001)
    tube('reling', [(X0 + .253, y0 + .012, 2.03), (X0 + .253, (y0 + y1) / 2, 2.03), (X0 + .253, y1 - .012, 2.03)], .003, al)
    for y in (y0 + .012, y0 + .68, y0 + 1.36, y1 - .012): lathe('reling', [(.003, 2.0), (.003, 2.031)], al, tr(X0 + .253, y, 0), 10)
    lamp('AREA', (X0 + .22, 1.02, 1.965), (X0 + .1, 1.02, 1.0), 9, .03, 1.9, (1, .92, .84), glossy=False)
    G = (('spray', 0, .215, .035, 0, 4), ('spray', 1, .215, .035, 3, 3), ('kanne', 2, .255, .043, 4, 3), ('spray', 3, .215, .035, 6, 3), ('flach', 4, .20, .037, 8, 3), ('kanne', 5, .235, .040, 9, 2), ('tropf', 5, .085, .016, 11, 4)); y = .075
    for kopf, f, h, r, nr, n in G:
        for i in range(n):
            y += r * (1.12 if kopf == 'flach' else 1.); flasche(tr(X0 + (.17 if kopf != 'tropf' else .2) + rnd.uniform(-.014, .010), y, 2.0) @ ro(rnd.uniform(-22, 22), 'Z'), LIQ[f], h * rnd.uniform(.995, 1.005), r, kopf, nr + (1 if i == n - 1 and kopf == 'kanne' and n == 3 else 0), ((.55, .03, .06), (.02, .02, .022), (.0, .42, .55))[(f + (i == 2)) % 3]); y += r * (1.12 if kopf == 'flach' else 1.) + rnd.choice((.004, .007, .012, .02 if kopf != 'tropf' else .008))
        y += .018
    # Tisch: Tablet, Bondrucker mit Auftrag, Tuecher, offene Politur
    T = tr(x + .06, .44, .95) @ ro(8, 'Z'); lathe('fuss', [(.062, 0), (.064, .002), (.064, .007), (.06, .009), (.001, .009)], al, T, 48); extr('arm', weich([(-.012, .008), (-.05, .08), (-.034, .152), (-.022, .152), (-.036, .08), (.006, .008)], 4), .034, al, T, .0025)
    S = T @ tr(.004, 0, .165) @ ro(-18, 'Y'); box('tablet', (.0085, .262, .182), (0, 0, 0), mat('tabletrand', (.012, .012, .014), .22, .5), .0038, S); box('schirm', (.0008, .256, .176), (.0042, 0, 0), mat('glas_s', (.003, .003, .004), .06), 0, S); bild('schirm', .242, .1667, bildmat('schirm', 'tablet.jpg', .1, 1.1, Coat_Weight=1.), S @ tr(.0048, 0, 0))
    lathe('linse', [(.0016, 0), (.0016, .0004)], fu, S @ tr(.0047, 0, .0852) @ ro(90, 'Y'), 12); tube('kabel', [tuple(S @ Vector((-.002, .03, -.091))), tuple(S @ Vector((-.03, .035, -.13))), (x - .02, .50, .955), (x - .12, .62, .9545), (x - .24, .60, .955), (X0 + .06, .58, .97), (X0 + .05, .58, 1.04)], .0021, mat('kabel_h', (.5, .5, .5), .5))
    drucker(tr(x + .06, .86, .95) @ ro(4, 'Z')); steckdosen(tr(X0 + .036, .62, 1.115), 5)
    stecker(tr(X0 + .1055, .62 + .056, 1.115) @ ro(-90, 'Y')); tube('kabel', [(x - .06, .86, .985), (x - .15, .84, .965), (x - .2, .76, .956), (X0 + .13, .69, .965), (X0 + .15, .676, 1.05), (X0 + .137, .676, 1.115), (X0 + .13, .676, 1.115)], .0032, gu)
    tuch(tr(x + .06, 1.36, .954), (.02, .24, .34), 4); tuch(tr(x + .02, 1.66, .95) @ ro(4, 'Z'), (.27, .28, .3), 6); tuch(tr(x + .07, 1.36, 1.031) @ ro(-6, 'Z'), (.5, .035, .2), 1)
    flasche(tr(x + .12, 1.10, .954) @ ro(-12, 'Z'), LIQ[2], .20, .037, 'flach', 5); pad(tr(x + .10, 1.185, .956), (.74, .5, .03), .042); pad(tr(x - .12, 1.12, .956), (.74, .2, .02), .078, 'waffel'); flasche(tr(x + .17, 1.93, .95) @ ro(18, 'Z'), LIQ[0], .215, .035, 'spray', 1); flasche(tr(x + .10, 1.86, .95) @ ro(-9, 'Z'), LIQ[3], .215, .035, 'spray', 10, (.02, .02, .022))
    lamp('SPOT', (X0 + 1.7, 1.1, 3.05), (X0 + .1, 1.1, 1.2), 230, .06, deg=62, glossy=False)

BON = None
def drucker(P):
    """Bondrucker nach Kassenvorbild: Unterteil, Klappdeckel mit Fuge, Abreisskante, Taste, Leuchte. Der Bon ist leer: Text kommt per HTML"""
    global BON
    g = mat('drucker', (.03, .031, .034), .34); f = mat('fuge'); al = mat('alu')
    extr('drucker', [(-.10, 0), (.085, 0), (.092, .008), (.092, .062), (.080, .078), (-.10, .078)], .142, g, P, .005); extr('drucker', [(-.098, .080), (.024, .080), (.024, .118), (.014, .127), (-.075, .127), (-.098, .108)], .140, g, P, .005)
    extr('drucker', [(.034, .080), (.080, .080), (.082, .085), (.058, .110), (.034, .114)], .140, g, P, .004); box('schlitz', (.012, .084, .03), (.029, 0, .098), f, 0, P); box('kante', (.0012, .084, .004), (.0345, 0, .1155), mat('chrom', (.75, .76, .78), .12, 1.), .0002, P)
    lathe('taste', [(.0075, 0), (.0075, .0025), (.006, .0035), (.0001, .0036)], al, P @ tr(.070, .050, .0975) @ ro(46, 'Y'), 24)
    for i, c in enumerate(((0, .8, .35), (.02, .05, .05))): lathe('lampe', [(.002, 0), (.002, .001), (.0001, .0015)], mat('leuchte_%d' % i, (.02, .02, .02), .3, em=c, es=6 * (1 - i)), P @ tr(.068, .032 - i * .01, .0995) @ ro(46, 'Y'), 10)
    V = []; uv = []; n = 30
    for i in range(n + 1):
        t = i / n; a = math.radians(14 * t + 26 * t ** 3); u = .0295 - .21 * t * math.sin(a) * .55; v = .10 + .235 * t * math.cos(a * .6)
        for j in range(9): y = -.04 + .01 * j; V.append((u - .0035 * t * (y / .04) ** 2, y, v + (.0016 * (j % 2) if i == n else 0)))
    BON = [P @ Vector(V[k]) for k in (n * 9, n * 9 + 8, 6 * 9 + 8, 6 * 9)]
    flaeche('bon', V, gitter(n + 1, 9), mat('bonpapier', (.60, .59, .56), .75), P, dick=.00015)

MARKE = {}; FLAECHE = {}; STIMMEN = ((0, 3), (0, 2), (0, 1), (1, 1), (1, 2), (1, 3))   # Reihenfolge der Kamerafahrt von Schluessel zu Schluessel, geschlossen im Kreis
def schluessel():
    """Schluesselbrett an der Torwand: jeder Anhaenger eine Kundenstimme (Text per HTML)"""
    cx, cz, w, h = -3.78, 1.72, .74, .98; Y = Y0
    box('brett', (w, .024, h), (cx, Y + .014, cz), holz('brett'), .004); al = mat('alu')
    for s, l in (((w + .03, .036, .014), (cx, Y + .018, cz + h / 2 + .007)), ((w + .03, .036, .014), (cx, Y + .018, cz - h / 2 - .007)), ((.014, .036, h), (cx - w / 2 - .007, Y + .018, cz)), ((.014, .036, h), (cx + w / 2 + .007, Y + .018, cz))): box('kante', s, l, al, .002)
    cr = mat('chrom', (.75, .76, .78), .12, 1.); sw = mat('schluesselg', (.016, .016, .018), .35, Coat_Weight=.3); C = ((.74, .72, .66), (.0, .36, .48), (.74, .72, .66), (.68, .05, .3), (.74, .72, .66), (.75, .32, .03)); k = 0
    for r in range(3):
        zl = cz + .392 - r * .31; box('leiste', (w - .06, .010, .030), (cx, Y + .031, zl), al, .002); schrauben([(cx + s * (w / 2 - .05), Y + .036, zl, 'Y') for s in (-1, 1)], Matrix(), .0035)
        for c in range(4):
            x = cx + (c - 1.5) * .165; z = zl; k += 1; lathe('haken', [(.007, 0), (.007, .0015), (.0045, .003)], cr, tr(x, Y + .036, z) @ ro(-90, 'X'), 18)
            tube('haken', [(x, Y + .036, z), (x, Y + .050, z - .001), (x, Y + .060, z - .009), (x, Y + .070, z - .006), (x, Y + .073, z + .006)], .0026, cr)
            sechs = STIMMEN.index((r, c)) if A['schluessel'] == '6' and (r, c) in STIMMEN else -1   # Nahaufnahme: sechs grosse Anhaenger, je eine Kundenstimme
            if (r, c) in ((1, 2), (2, 0)) and sechs < 0: continue
            held = (r, c) == (1, 1) if A['schluessel'] != '6' else sechs >= 0; R = .0135; O = tr(x, Y + .061, z - .0085 - R + .002); wk = (0 if sechs < 1 else (-1.8, 1.2, -1., 2., -1.5)[sechs - 1]) if held else rnd.uniform(1, 8)
            tube('ring', [(R * math.sin(t * math.pi / 6), .0018 * math.cos(t * math.pi / 6 * 2), R * math.cos(t * math.pi / 6)) for t in range(12)], .0011, cr, O, cyc=True)
            # Autoschluessel hinten, seitlich versetzt, Anhaenger davor
            M = O @ tr(.006, -.007, -R + .002) @ ro(-33 + rnd.uniform(-6, 5) - (9 if held else 0), 'Y'); art = k % 3
            if art == 0:   # Klappschluessel
                loft('schluessel', [(-.001, 0, .006, .0035, 2.4), (-.004, 0, .013, .0055, 2.6), (-.02, 0, .0175, .0068, 2.8), (-.042, 0, .0175, .0068, 2.8), (-.054, 0, .013, .006, 2.6), (-.057, 0, .008, .004, 2.4)], sw, M, 32); extr('bart', [(-.0045, -.05), (.0045, -.05), (.0045, -.094), (.0, -.1), (-.0045, -.096), (-.0045, -.088), (-.0028, -.085), (-.0045, -.081), (-.0045, -.074), (-.003, -.071), (-.0045, -.067)], .0022, cr, M, .0002)
            elif art == 1:   # Keyless
                loft('schluessel', [(-.001, 0, .007, .004, 2.6), (-.005, 0, .017, .006, 3), (-.03, 0, .0185, .0075, 3.2), (-.058, 0, .017, .0065, 3), (-.064, 0, .010, .004, 2.6)], sw, M, 32); box('zier', (.026, .0012, .003), (0, .0072, -.014), cr, .0005, M)
            else:
                extr('schluessel', weich([(-.013, -.004), (.013, -.004), (.017, -.018), (.012, -.034), (-.012, -.034), (-.017, -.018)], 4), .009, sw, M, .0022); extr('bart', [(-.004, -.032), (.004, -.032), (.004, -.078), (.0, -.084), (-.004, -.079), (-.004, -.07), (-.0022, -.067), (-.004, -.063), (-.004, -.055), (-.0025, -.052), (-.004, -.048)], .0022, cr, M, .0002)
            if art < 2:
                for q in range(3): box('taste', (.011, .0014, .0075), (0, .0071 + .0004 * (art == 1), -.022 - q * .011), mat('taste', (.05, .05, .055), .5), .0012, M)
            bw, bh = (.094, .140) if held else (.056, .098); T = O @ tr(0, .0045, -R + .001) @ ro(wk, 'Y') @ ro(rnd.uniform(0, 2), 'X'); fa = C[(k * 5) % 6] if not held else ((.80, .78, .73), (.36, .66, .70), (.84, .66, .30), (.82, .50, .56), (.52, .72, .50), (.62, .60, .80))[max(0, sechs)]
            extr('anhaenger', [(-bw / 2 + .012, 0), (bw / 2 - .012, 0), (bw / 2, -.014), (bw / 2, -bh + .003), (bw / 2 - .003, -bh), (-bw / 2 + .003, -bh), (-bw / 2, -bh + .003), (-bw / 2, -.014)], .0014, stoff('tag_%d' % ((k * 5) % 6 if not held else 9 + max(0, sechs)), fa, .7, 900, .00006, .92), T, .0003)
            Oe = T @ tr(0, .0008, -.0085) @ ro(-90, 'X'); lathe('oese', [(.0026, 0), (.0028, .0006), (.0046, .0006), (.005, 0)], cr, Oe, 24); lathe('oese', [(.0024, 0), (.0024, .0003)], mat('fuge'), Oe, 16)
            MARKE[(r, c)] = [T @ Vector(p) for p in ((bw / 2, .001, -.02), (-bw / 2, .001, -.02), (-bw / 2, .001, -bh), (bw / 2, .001, -bh))]
    lamp('SPOT', (cx, Y + 1.5, 3.05), (cx, Y, cz), 120, .05, deg=44, glossy=False)

def torwand():
    # Zeiten-Tafel (Text kommt per HTML), Karte
    nc = mat('led_c'); cx, cz, w, h = -2.62, 1.98, 1.16, .8; al = mat('alu'); sw = mat('kappe', (.014, .014, .016), .42)
    box('tafel', (w, .03, h), (cx, Y0 + .02, cz), mat('tafel', (.008, .009, .011), .18), .004); box('tafelrand', (w + .10, .012, h + .10), (cx, Y0 + .008, cz), mat('gehaeuse', (.02, .021, .024), .40), .004)
    ec = .035; A, B = w / 2 + .02, h / 2 + .02; P = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for q in range(7): a = math.radians(a0 + 15 * q); P.append((cx + sx * (A - ec) + ec * math.cos(a), Y0 + .04, cz + sz * (B - ec) + ec * math.sin(a)))
    c = bpy.data.curves.new('neon', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .008; c.bevel_resolution = 5; s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True
    for q, p in zip(s.points, P): q.co = (*p, 1)
    o = bpy.data.objects.new('neon', c); bpy.context.scene.collection.objects.link(o); c.materials.append(nc)
    for x, z in [(cx + f * w * .32, cz + g * B) for f in (-1, 1) for g in (-1, 1)]: box('klemme', (.014, .034, .024), (x, Y0 + .03, z), sw, .002)
    tube('kabel', [(cx + A - .1, Y0 + .03, cz + B), (cx + A - .1, Y0 + .014, cz + B + .06), (cx + A - .1, Y0 + .008, cz + B + .4), (cx + A - .1, Y0 + .008, GH)], .003, sw)
    FLAECHE['tafel'] = [Vector((cx - q * w / 2, Y0 + .035, cz + u * h / 2)) for q, u in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    # Karte an der linken Wand vor dem Arbeitsplatz: unter Regalhoehe, damit sie vom Eingang aus frei ist
    y, z, w, h = -.47, 1.445, .60, .948; ra = mat('alu')
    for s, l in (((.034, w + .05, .02), (X0 + .02, y, z + h / 2 + .015)), ((.034, w + .05, .02), (X0 + .02, y, z - h / 2 - .015)), ((.034, .02, h + .01), (X0 + .02, y - w / 2 - .015, z)), ((.034, .02, h + .01), (X0 + .02, y + w / 2 + .015, z))): box('rahmen', s, l, ra, .002)
    box('rueck', (.012, w + .02, h + .02), (X0 + .012, y, z), sw, 0); bild('karte', w + .012, h + .012, bildmat('karte', 'karte.jpg', .3, 1.15, Coat_Weight=.6, Coat_Roughness=.05), tr(X0 + .024, y, z))

    FLAECHE['karte'] = [Vector((X0 + .024, y + q * w / 2, z + u * h / 2)) for q, u in ((-1, 1), (1, 1), (1, -1), (-1, -1))]

def folien():
    st = mat('stahl'); al = mat('alu'); sw = mat('kappe'); x, y = X0 + .42, 3.12; cr = mat('chrom', (.75, .76, .78), .12, 1.)
    for s in (-1, 1):
        box('pfosten', (.05, .05, 1.95), (x, y + s * .86, .975), st, .004); box('fuss', (.56, .07, .04), (x + .02, y + s * .86, .032), st, .006); box('kappe', (.052, .052, .008), (x, y + s * .86, 1.953), sw, .002)
        for q in (-.23, .27): lathe('stellfuss', [(.022, 0), (.024, .003), (.02, .009), (.006, .012), (.006, .02)], sw, tr(x + q, y + s * .86, 0), 24)
        for q in (.10, .26): extr('strebe', [(-.03, .05), (.03, .05), (.03, .056), (-.03, .056)], .04, st, tr(x, y + s * .86, 0), .001) if q < .2 else None
    box('quer', (.03, 1.68, .04), (x - .03, y, 1.93), st, .004); box('quer', (.03, 1.68, .04), (x - .03, y, .12), st, .004)
    # (Name, Farbe, Rauheit, Metall, Hoehe, Wickelradius, loses Ende)
    R = (('f_tuerkis', (0, .42, .47), .2, .3, .28, .066, .0), ('f_magenta', (.62, .01, .28), .16, .35, .6, .075, .16), ('f_pistazie', (.36, .48, .27), .5, 0, .92, .060, .0), ('f_chrom', (.8, .78, .8), .1, 1, 1.24, .056, .0), ('f_orange', (.8, .17, .008), .22, .2, 1.56, .078, .11), ('f_schwarz', (.012, .012, .014), .42, 0, 1.84, .070, .0))
    ka = mat('karton', (.27, .19, .12), .85); lin = mat('traeger', (.62, .61, .57), .55)
    for i, (n, c, r, me, z, rr, lose) in enumerate(R):
        m = mat(n, c, r, me, Coat_Weight=.7, Coat_Roughness=.06 if n != 'f_pistazie' else .3); sch = rnd.uniform(-.012, .012); K = tr(x + .05, y + sch, z) @ ro(90, 'X')
        # Wickel: Spirale mit leicht versetzten Kanten, Karton innen hohl
        lathe('rolle', [(.041, -.752), (rr - .0015, -.752 + rnd.uniform(0, .002)), (rr, -.7505), (rr, .7505), (rr - .0015, .752), (.041, .752)], m, K, 72)
        for s in (-1, 1):
            for q in range(4): qq = .046 + (rr - .05) * q / 3.6; lathe('lage', [(qq, s * .7519), (qq, s * .7528), (qq + .0013, s * .7528), (qq + .0013, s * .7519)] if s > 0 else [(qq, s * .7528), (qq, s * .7519), (qq + .0013, s * .7519), (qq + .0013, s * .7528)], lin, K, 56)
            lathe('kern', [(.0385, s * .74), (.0385, s * .785), (.0405, s * .786), (.0415, s * .785), (.0415, s * .74)] if s > 0 else [(.0415, s * .74), (.0415, s * .785), (.0405, s * .786), (.0385, s * .785), (.0385, s * .74)], ka, K, 48); lathe('stopfen', [(.0384, s * .772), (.012, s * .776)] if s > 0 else [(.012, s * .776), (.0384, s * .772)], sw, K, 48)
            extr('gabel', [(-.03, -.022), (.07, -.022), (.078, -.012), (.078, .012), (.066, .012), (.064, -.004), (.038, -.004), (.034, .006), (-.03, .006)], .007, st, tr(x + .0, y + s * .836, z), .0008); schrauben([(x + .026, y + s * .836, z - .012, 'X')], Matrix(), .004) if False else None
        lathe('achse', [(.0115, -.86), (.0115, .86)], al, K, 20)
        for s in (-1, 1): lathe('stellring', [(.0118, -.006), (.019, -.006), (.02, -.004), (.02, .004), (.019, .006), (.0118, .006)], cr, tr(x + .05, y + s * .85, z) @ ro(90, 'X'), 24)
        # Endkante der Folie: Stufe auf dem Wickel, oder loses Ende mit heller Traegerseite
        a0 = math.radians(rnd.uniform(-25, 25)); V = []; N = 26
        for k in range(N + 1):
            t = k / N
            if lose and t > .4: u = (t - .4) / .6 * lose; px, pz = rr + .001 + .16 * u - .9 * u * u, -u
            else: a = a0 * (1 - 0) + 1.2 * (1 - t / (.4 if lose else 1)) if lose else a0 + 1.4 * (1 - t); a = 1.2 * (1 - t / .4) if lose else a; px, pz = (rr + .0008) * math.cos(a), (rr + .0008) * math.sin(a)
            for q in range(33):   # loses Ende: weiche Wellen, untere Ecke rollt sich ein
                v = q / 16 - 1; f = max(0, -pz) / lose if lose and t > .4 else 0; V.append((px + f * (.007 * math.sin(v * 5.1 + i) + .004 * math.sin(v * 13 + 2 * i)) + .035 * f * f * max(0, abs(v) - .82) / .18, v * .7495, pz + f * .010 * math.sin(v * 2.3 + i) + .014 * f * f * max(0, abs(v) - .82) / .18))
        o = flaeche('folienende', V, gitter(N + 1, 33), m, tr(x + .05, y + sch, z), mats=(lin,)); d = o.modifiers.new('s', 'SOLIDIFY'); d.thickness = .0008; d.offset = 1; d.material_offset = 1 if lose else 0
        if not lose:   # Klettband haelt den Wickel
            for s in ((-.45, .45) if i % 2 else (.3,)): lathe('klettband', [(rr + .0004, -.011), (rr + .0024, -.010), (rr + .0024, .010), (rr + .0004, .011)], sw, K @ tr(0, 0, s), 56)
    lamp('SPOT', (X0 + 2.0, y, 3.05), (x, y, .95), 260, .06, deg=62, glossy=False)

def wagen(M):
    """Rollwagen des Detailers mit Maschine, Flaschen, Tuechern"""
    st = mat('wagen', (.05, .052, .057), .36, .55, Coat_Weight=.3, Coat_Roughness=.2); al = mat('alu'); g = mat('gummi'); sw = mat('kappe'); ma = mat('matte', (.014, .014, .016), .8)
    for z in (.2, .52, .86):
        box('boden', (.66, .42, .012), (0, 0, z), st, .003, M); box('matte', (.63, .39, .003), (0, 0, z + .0075), ma, .001, M)
        for s, l in (((.67, .006, .056), (0, .209, z + .02)), ((.67, .006, .056), (0, -.209, z + .02)), ((.006, .42, .056), (.332, 0, z + .02)), ((.006, .42, .056), (-.332, 0, z + .02))): box('rand', s, l, st, .002, M)
    for a in (-1, 1):
        for b in (-1, 1):
            box('saeule', (.026, .026, .79), (a * .322, b * .200, .493), al, .004, M); schrauben([(a * .322, b * .2135, z + .02, 'Y' if b > 0 else '-Y') for z in (.2, .52, .86)], M, .004)
            R = M @ tr(a * .3, b * .18, 0) @ ro(rnd.uniform(0, 360), 'Z'); lathe('rad', [(.012, -.013), (.028, -.012), (.029, -.010), (.041, -.0125), (.0485, -.009), (.05, -.004), (.05, .004), (.0485, .009), (.041, .0125), (.029, .010), (.028, .012), (.012, .013)], g, R @ tr(.022, 0, .05) @ ro(90, 'X'), 36); lathe('nabe', [(.027, -.0128), (.027, .0128)], al, R @ tr(.022, 0, .05) @ ro(90, 'X'), 24)
            for s in (-1, 1): extr('gabel', weich([(-.014, .092), (.02, .092), (.031, .05), (.024, .04), (.014, .045), (-.004, .07)], 3), .0025, al, R @ tr(0, s * .017, 0), .0004)
            lathe('drehkranz', [(.024, .088), (.026, .09), (.026, .098), (.012, .101)], al, R, 28)
    tube('griff', [(-.335, -.17, .86), (-.37, -.17, .862), (-.41, -.17, .88), (-.425, -.17, .93), (-.425, -.165, .957), (-.425, -.14, .965), (-.425, .14, .965), (-.425, .165, .957), (-.425, .17, .93), (-.41, .17, .88), (-.37, .17, .862), (-.335, .17, .86)], .011, al, M)
    haengetuch(M @ tr(-.425, .03, .965), (.5, .035, .2), .22, .25, .2, .0125)
    # Exzenter liegt auf dem Ruecken, Schwamm oben
    A = M @ tr(.10, -.095, .9145) @ ro(4, 'Z') @ ro(-90, 'Y') @ ro(0, 'Z'); maschine(M @ tr(.13, -.10, .918) @ ro(-6, 'Z') @ ro(-90, 'Y'), (.72, .13, .015), 'exz', .075, 'waffel')
    Q = M @ tr(.13, -.10, .918) @ ro(-6, 'Z') @ ro(-90, 'Y'); p = Q @ Vector((-.005, 0, -.40)); I = M.inverted(); p = I @ p
    tube('kabel', [tuple(p), (p.x + .03 * (1 if p.x > 0 else -1), p.y, p.z), (p.x + .06 * (1 if p.x > 0 else -1), p.y + .02, p.z - .03)] if False else [tuple(p), (p.x * 1.12, p.y + .005, .905), (p.x * 1.2, p.y + .03, .885), (p.x * 1.1, p.y + .08, .876), (p.x * .7, p.y + .10, .875), (p.x * .35, p.y + .11, .875), (p.x * .2, p.y + .16, .875), (p.x * .5, p.y + .2, .875), (p.x * .85, p.y + .17, .875), (p.x * .8, p.y + .13, .88)], .0038, g, M)
    for i, (f, nr, kopf, h, r) in enumerate(((0, 0, 'spray', .215, .035), (2, 4, 'kanne', .235, .040), (3, 10, 'spray', .215, .035))): flasche(M @ tr(-.27 + i * .092, .135, .869) @ ro(75 + i * 17, 'Z'), LIQ[f], h, r, kopf, nr)
    tuch(M @ tr(.17, .02, .53) @ ro(90, 'Z'), (.02, .24, .34), 6); tuch(M @ tr(-.12, .01, .53) @ ro(91, 'Z'), (.27, .28, .3), 7)
    for i, (c, a) in enumerate((((.74, .2, .02), 'waffel'), ((.74, .5, .03), 'glatt'), ((.02, .3, .45), 'waffel'))): pad(M @ tr(.215 + .003 * i, .115 - .004 * i, .871 + i * .0345), c, .078, a)
    for i, (f, nr) in enumerate(((4, 8), (5, 9), (1, 3))): kanister(M @ tr(-.2 + i * .19, -.01, .21) @ ro(90 + rnd.uniform(-7, 7), 'Z'), LIQ[f], nr)

def kanister(M, farbe, nr):
    """5-Liter-Kanister mit Griff und Schraubdeckel"""
    m = mat('kan%d' % int(farbe[1] * 99), farbe, .38, Subsurface_Weight=.1, Subsurface_Scale=.01); sw = mat('kappe')
    loft('kanister', [(0, 0, .052, .072, 4.5), (.004, 0, .058, .078, 4.5), (.02, 0, .06, .08, 4.5), (.12, 0, .06, .08, 4.5), (.178, 0, .06, .08, 4.5), (.198, 0, .054, .074, 4), (.206, 0, .044, .062, 3.4), (.208, 0, .03, .04, 3)], m, M, 56)
    tube('griff', [(0, -.052, .198), (0, -.05, .222), (0, -.036, .236), (0, 0, .238), (0, .018, .232), (0, .026, .205)], .0085, m, M); lathe('deckel', [(.017, .2), (.019, .204), (.019, .228), (.017, .231), (.001, .231)], sw, M @ tr(0, .05, 0), 20)
    c, w = nr % 4, nr // 4; flaeche('etikett', [(.0605, -.06, .045), (.0605, .06, .045), (.0605, .06, .135), (.0605, -.06, .135)], [(0, 1, 2, 3)], bildmat('etiketten', 'etiketten.jpg', .38), M, uv=[((c + .1) / 4, 1 - (w + .99) / 3), ((c + .9) / 4, 1 - (w + .99) / 3), ((c + .9) / 4, 1 - (w + .01) / 3), ((c + .1) / 4, 1 - (w + .01) / 3)])

def wandseite():
    """Lange Wand hinter dem Folienstaender, am PC liegt dort das Menue: dunkel und ruhig. Schlauchtrommel, Wascheimer, Rollhocker"""
    sw = mat('kappe'); g = mat('gummi'); al = mat('alu'); ge = mat('gehaeuse', (.02, .021, .024), .40); st = mat('stahl')
    y, z = 5.15, 1.95; T = tr(X0, y, z); box('platte', (.012, .22, .30), (.008, 0, 0), st, .003, T); schrauben([(.014, a, b, 'X') for a in (-.085, .085) for b in (-.12, .12)], T, .006)
    box('arm', (.13, .05, .05), (.07, 0, 0), st, .004, T)
    K = T @ tr(.19, 0, 0) @ ro(90, 'Y')
    for q in (-.085, .085): lathe('trommel', [(.05, q - .004), (.205, q - .004), (.212, q), (.205, q + .004), (.05, q + .004)], ge, K, 64)
    lathe('nabe', [(.045, -.105), (.05, -.10), (.05, .10), (.045, .105)], al, K, 32); P = []
    for i in range(3 * 7 * 20 + 1):
        t = i / 20; w = t / 7; lage = int(w) % 3; q = w % 1; zz = -.070 + .140 * (q if lage % 2 == 0 else 1 - q); r = .118 + .021 * min(2.9, w); P.append((r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t), zz))
    tube('schlauch', P, .0095, g, K); E = K @ Vector(P[-1]); tube('schlauch', [tuple(E), (E.x + .02, y - .19, z - .02), (E.x + .01, y - .20, z - .25), (X0 + .14, y - .19, z - .55), (X0 + .09, y - .15, z - .72), (X0 + .07, y - .11, z - .60), (X0 + .06, y - .10, z - .45)], .0095, g)
    D = tr(X0 + .06, y - .10, z - .45); box('halter', (.05, .03, .03), (-.03, 0, 0), st, .003, D); loft('pistole', [(-.02, 0, .013, .013, 2.2), (.01, 0, .016, .016, 2.4), (.06, 0, .015, .02, 2.6), (.09, 0, .011, .012, 2)], ge, D); lathe('pistole', [(.009, .085), (.009, .24), (.014, .245), (.014, .27), (.008, .275)], al, D, 20)
    for yy, c, r0 in ((4.42, LIQ[5], 8), (4.80, LIQ[5], -20)):   # Wascheimer mit Deckel und Buegel
        B = tr(X0 + .27, yy, 0) @ ro(r0, 'Z'); m = mat('eimer', (.018, .019, .021), .32, Coat_Weight=.3)
        lathe('eimer', [(.125, .004), (.13, 0), (.133, .006), (.152, .30), (.156, .303), (.156, .312), (.153, .315), (.153, .335), (.160, .337), (.160, .350), (.150, .352)], m, B, 64); lathe('deckel', [(.162, .340), (.165, .342), (.165, .356), (.158, .362), (.146, .362), (.142, .356), (.001, .356)], mat('eimerd%d' % (yy > 4.6), ((.02, .30, .42), (.05, .052, .056))[yy > 4.6], .4), B, 64)
        tube('buegel', [(0, -.158, .325), (.05, -.150, .24), (.10, -.10, .165), (.118, 0, .14), (.10, .10, .165), (.05, .150, .24), (0, .158, .325)], .0032, al, B); lathe('griff', [(.0085, -.05), (.0095, -.045), (.0095, .045), (.0085, .05)], sw, B @ tr(.118, 0, .14) @ ro(90, 'X'), 16)
        flaeche('etikett', [((.1475 + .0095 * q) * math.cos(a), (.1475 + .0095 * q) * math.sin(a), .10 + .13 * q) for a in [math.radians(-32 + 4 * i) for i in range(17)] for q in (0, 1)], gitter(17, 2), bildmat('etiketten', 'etiketten.jpg', .38), B @ Matrix.Diagonal((.985, .985, 1, 1)), uv=[((((0, 1)[yy > 4.6]) + .02 + .96 * i / 16) / 4, 1 - (.99 if q == 0 else .01) / 3) for i in range(17) for q in (0, 1)])
    H0 = tr(X0 + .62, 5.62, 0) @ ro(24, 'Z'); lathe('sitz', [(.14, .435), (.165, .44), (.178, .455), (.178, .485), (.168, .50), (.12, .508), (.001, .509)], stoff('leder_s', (.022, .022, .024), .5, 500, .0003), H0, 56); lathe('ring', [(.150, .425), (.17, .427), (.17, .437), (.15, .438)], al, H0, 56); lathe('saeule', [(.028, .10), (.028, .26), (.018, .262), (.018, .43)], al, H0, 28)
    for q in range(5):
        a = 72 * q; A2 = H0 @ ro(a, 'Z'); extr('fuss', [(.02, .115), (.02, .075), (.225, .062), (.235, .066), (.235, .078), (.06, .125)], .034, sw, A2, .004); W = A2 @ tr(.225, 0, 0) @ ro(37 * q, 'Z')
        for sy in (-1, 1): lathe('rad', [(.008, -.008), (.024, -.008), (.027, -.005), (.027, .005), (.024, .008), (.008, .008)], g, W @ tr(.012, sy * .012, .027) @ ro(90, 'X'), 24)
        box('gabel', (.03, .012, .04), (.006, 0, .045), sw, .003, W)

def pruefleuchte(M):
    """Stativ mit LED-Leiste: macht Kratzer sichtbar"""
    st = mat('stahl'); al = mat('alu'); sw = mat('kappe')
    for k in range(3):
        a = k * 2 * math.pi / 3 + .4; c, s = math.cos(a), math.sin(a); tube('bein', [(.02 * c, .02 * s, .56), (.2 * c, .2 * s, .285), (.38 * c, .38 * s, .012)], .010, st, M); tube('strebe', [(.018 * c, .018 * s, .24), (.12 * c, .12 * s, .31), (.205 * c, .205 * s, .278)], .005, al, M); lathe('fuss', [(.012, 0), (.014, .002), (.014, .02), (.011, .024)], sw, M @ tr(.38 * c, .38 * s, 0), 18)
    lathe('saeule', [(.016, .2), (.016, 1.0)], st, M); lathe('saeule', [(.0125, .9), (.0125, 1.56)], al, M)
    for z in (.56, 1.0): lathe('klemme', [(.022, z - .025), (.025, z - .022), (.025, z + .018), (.022, z + .022)], sw, M); lathe('knebel', [(.006, .02), (.006, .035), (.012, .037), (.012, .05), (.01, .052)], sw, M @ tr(0, 0, z) @ ro(90, 'Y'), 12)
    Q = M @ tr(0, 0, 1.58) @ ro(12, 'X'); box('kopf', (.62, .05, .16), (0, 0, 0), st, .008, Q); box('licht', (.57, .004, .11), (0, .027, 0), mat('led_p', (.02,) * 3, .5, em=(1, .97, .92), es=5), 0, Q)
    for i in range(14): box('rippe', (.003, .014, .13), (-.26 + i * .04, -.030, 0), st, .0008, Q)
    for s in (-1, 1): box('buegel', (.006, .03, .10), (s * .314, 0, -.045), al, .001, Q); lathe('knebel', [(.012, 0), (.013, .002), (.013, .012), (.011, .014)], sw, Q @ tr(s * .317, 0, 0) @ ro(90 * s, 'Y'), 16)
    box('buegel', (.634, .03, .006), (0, 0, -.095), al, .001, Q); tube('kabel', [(0, -.03, 1.52), (.02, -.05, 1.3), (-.02, -.03, 1.05), (.022, -.025, .8), (-.01, -.03, .5), (.02, -.08, .2), (.1, -.16, .02), (.3, -.22, .005), (.52, -.2, .005)], .0038, mat('gummi'), M)

def gebuerstet(n, col, r, ax):
    m = bpy.data.materials.get(n)
    if m: return m
    m = mat(n, col, r, .85); nt = m.node_tree; op, va, mr, noise, mix = netz(nt); P = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']; b = nt.nodes['Principled BSDF']
    f = noise(va('MULTIPLY', P, (1600., 14., 1600.) if ax == 'Y' else (14., 1600., 1600.)), 1., 2); nt.links.new(mr(f, .3, .7, r - .03, r + .05), b.inputs['Roughness']); nt.links.new(mix(f, tuple(c * .93 for c in col), tuple(c * 1.06 for c in col)), b.inputs['Base Color']); return m

def holz(n):
    """dunkel gebeizte Eiche, Maserung senkrecht"""
    m = mat(n, (.03, .025, .02), .45, Coat_Weight=.15, Coat_Roughness=.3); nt = m.node_tree; op, va, mr, noise, mix = netz(nt); P = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']; b = nt.nodes['Principled BSDF']
    f = noise(va('MULTIPLY', P, (70., 1., 3.5)), 1., 5); g = noise(va('MULTIPLY', P, (420., 1., 9.)), 1., 2); h = op('MULTIPLY', mr(f, .3, .7), mr(g, .25, .6, .45, 1.)); nt.links.new(mix(h, (.012, .0095, .0075), (.062, .046, .034)), b.inputs['Base Color'])
    u = nt.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0008; u.inputs['Strength'].default_value = .5; nt.links.new(h, u.inputs['Height']); nt.links.new(u.outputs['Normal'], b.inputs['Normal']); return m

def reflektor(loc, br, ho, st, col=(.9, .96, 1), tgt=None):
    """Unsichtbare Lichtwand mit weichem Rand: nur in direkten Spiegelungen zu sehen (nicht noch einmal ueber den Boden), zeichnet die Form der schwarzen Flaechen"""
    m = bpy.data.materials.new('reflektor'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    op, va, mr, noise, mix = netz(nt); s = N.new('ShaderNodeSeparateXYZ'); L.new(va('ADD', va('MULTIPLY', N.new('ShaderNodeTexCoord').outputs['Object'], (1 / br, 1 / ho, 0)), (.5, .5, 0)), s.inputs[0])
    def rand(o, w): return op('MULTIPLY', mr(o, 0, w), mr(o, 1, 1 - w))
    f = op('POWER', op('MULTIPLY', rand(s.outputs['X'], .3), rand(s.outputs['Y'], .5)), 1.4)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); L.new(op('MULTIPLY', op('MULTIPLY', f, st), op('LESS_THAN', N.new('ShaderNodeLightPath').outputs['Glossy Depth'], 1.5)), e.inputs[1]); aus = N.new('ShaderNodeOutputMaterial'); L.new(e.outputs[0], aus.inputs[0])
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x * br / 2, y * ho / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    o = add('reflektor', bm, m, Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4())
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False; return o

# ---------- Auto ----------
STATIONSLICHT = (-2.6, 1.95, 2.55); NETZWEITE = 11.
RILLEN = ((2.7, .0030, .10, .20, .32), (4.3, .0022, .12, .22, .20), (6.3, .0015, .14, .24, .13), (9.1, .0010, .15, .24, .08))   # Feldgroesse, Breite, Dichte, Neigung, Radius
SCHLEIER = .12
# Ansicht, Anfang, Ende (Meter am Auto: x nach vorn, y nach links, z hoch), Bogen, halbe Breite
KRATZER = (('oben', 1.30, -.42, 1.50, -.30, .010, .0011), ('oben', 1.62, .05, 1.52, .26, -.012, .0009), ('oben', 1.12, -.12, 1.21, -.08, .003, .0008), ('oben', 1.72, -.44, 1.86, -.38, .004, .0009),
           ('seite', 1.05, .745, 1.27, .775, .006, .0010), ('seite', -.50, .775, -.37, .748, -.008, .0009), ('seite', -.36, .765, -.30, .752, -.003, .0007), ('seite', .20, .56, .43, .585, .007, .0010), ('seite', 1.93, .47, 2.05, .50, .004, .0010))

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
    K = N.new('ShaderNodeValue'); K.name = 'KRATZ'; K = K.outputs[0]   # Kratzer und Schleier getrennt vom Schmutz: Handwaesche nimmt nur den Schmutz, erst die Politur die Kratzer
    tc = N.new('ShaderNodeTexCoord'); tc.object = car; P = tc.outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(P, sp.inputs[0])
    g = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sn.inputs[0])
    # Rillen: dichte, flache Boegen, deren Mittelpunkt neben dem Feld liegt (sonst Wasserringe). Flach heisst: sie blitzen nur nahe am Reflex einer Lampe
    wob = va('SCALE', va('SUBTRACT', noise(P, 2.1, 1, True), (.5, .5, .5)), .16); Q = va('ADD', P, wob); summe = None; feld = None
    for i, (sc, br, dichte, tiefe, rad) in enumerate(RILLEN):
        v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = sc; L.new(va('ADD', Q, (i * 3.7, i * 1.9, i * 5.3)), v.inputs['Vector'])
        wr = N.new('ShaderNodeTexWhiteNoise'); L.new(v.outputs['Position'], wr.inputs['Vector']); neb = va('SCALE', va('NORMALIZE', va('SUBTRACT', wr.outputs['Color'], (.5, .5, .5))), rad)
        r = va('SUBTRACT', va('ADD', Q, (i * 3.7, i * 1.9, i * 5.3)), va('ADD', v.outputs['Position'], neb)); t = op('DIVIDE', va('LENGTH', r, wert=True), br)
        w = N.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '4D'; L.new(op('FLOOR', t), w.inputs['W']); L.new(v.outputs['Position'], w.inputs['Vector'])
        da = op('LESS_THAN', w.outputs['Value'], dichte); hang = op('MULTIPLY', op('SUBTRACT', op('FRACT', t), .5), 2 * tiefe)
        da = op('MULTIPLY', da, mr(noise(va('ADD', P, (i * 9., 0, 0)), 5 + 4 * i, 1), .40, .54))  # Boegen setzen ab
        k = va('SCALE', va('NORMALIZE', r), op('MULTIPLY', da, hang)); summe = k if summe is None else va('ADD', summe, k); feld = da if feld is None else op('MAXIMUM', feld, da)
    dr = N.new('ShaderNodeVectorRotate'); dr.rotation_type = 'Z_AXIS'; L.new(va('SCALE', summe, K), dr.inputs['Vector'])
    f = dr.inputs['Angle'].driver_add('default_value').driver; f.type = 'SUM'; q = f.variables.new(); q.type = 'TRANSFORMS'; q.targets[0].id = car; q.targets[0].transform_type = 'ROT_Z'; q.targets[0].transform_space = 'WORLD_SPACE'
    L.new(va('NORMALIZE', va('ADD', g.outputs['Normal'], dr.outputs['Vector'])), b.inputs['Coat Normal'])
    # Spinnennetz der Station lack: Boegen genau dort, wo Kratzer quer zur Punktlampe laegen (Halbvektor). Nur fuer Standbilder, stell_kamera schaltet NETZ ein
    NZ = N.new('ShaderNodeValue'); NZ.name = 'NETZ'; NZ.outputs[0].default_value = 0.
    hv = va('NORMALIZE', va('ADD', va('NORMALIZE', va('SUBTRACT', STATIONSLICHT, g.outputs['Position'])), g.outputs['Incoming'])); ab_ = va('SUBTRACT', hv, va('SCALE', g.outputs['Normal'], va('DOT_PRODUCT', hv, g.outputs['Normal'], wert=True))); glanz = None
    for i, (ox, oy, ww, di, kraft) in enumerate(((0., 0., .0026, .30, 1.), (.012, -.007, .0034, .20, .8), (-.009, .012, .0019, .26, .6), (.004, .016, .0030, .16, .8))):
        oo = N.new('ShaderNodeSeparateXYZ'); L.new(va('ADD', va('ADD', ab_, (ox, oy, 0)), va('SCALE', va('SUBTRACT', noise(P, 5 + 3 * i, 1, True), (.5, .5, .5)), .012)), oo.inputs[0]); rr = op('SQRT', op('ADD', op('MULTIPLY', oo.outputs[0], oo.outputs[0]), op('MULTIPLY', oo.outputs[1], oo.outputs[1])))
        t = op('DIVIDE', rr, ww); idx = op('FLOOR', t); w1 = N.new('ShaderNodeTexWhiteNoise'); w1.noise_dimensions = '1D'; L.new(op('ADD', idx, 31.7 * i), w1.inputs['W'])
        seg = op('FLOOR', op('ADD', op('MULTIPLY', op('ARCTAN2', oo.outputs[1], oo.outputs[0]), op('ADD', 1.2, op('MULTIPLY', idx, .10))), op('MULTIPLY', w1.outputs['Value'], 40.))); w2 = N.new('ShaderNodeTexWhiteNoise'); w2.noise_dimensions = '2D'; cb = N.new('ShaderNodeCombineXYZ'); L.new(idx, cb.inputs[0]); L.new(op('ADD', seg, 7.3 * i), cb.inputs[1]); L.new(cb.outputs[0], w2.inputs['Vector'])
        an = op('LESS_THAN', w2.outputs['Value'], di); hell_ = op('ADD', .25, op('MULTIPLY', w2.outputs['Color'], .75)); fein_ = mr(op('ABSOLUTE', op('SUBTRACT', op('FRACT', t), .5)), .30, .10)
        k = op('MULTIPLY', op('MULTIPLY', an, hell_), op('MULTIPLY', fein_, op('MULTIPLY', kraft, op('EXPONENT', op('MULTIPLY', rr, -NETZWEITE))))); glanz = k if glanz is None else op('MAXIMUM', glanz, k)
    b.inputs['Emission Color'].default_value = (1, .97, .93, 1); L.new(op('MULTIPLY', op('MULTIPLY', glanz, K), op('MULTIPLY', op('MULTIPLY', NZ.outputs[0], mr(va('DOT_PRODUCT', va('NORMALIZE', va('SUBTRACT', STATIONSLICHT, g.outputs['Position'])), g.outputs['Normal'], wert=True), .2, .5)), mr(noise(P, 14, 2), .35, .6))), b.inputs['Emission Strength'])
    # Einzelne Kratzer, die man zaehlen kann: Bogen in der Draufsicht (Haube) oder Seitenansicht (rechte Flanke)
    X, Y, Z = sp.outputs; auf = mr(sn.outputs['Z'], .45, .65); seite = op('MULTIPLY', mr(sn.outputs['Z'], .6, .4), op('LESS_THAN', Y, -.5)); zitter = op('SUBTRACT', noise(P, 38, 2), .5); strich = None
    for art, x0, y0, x1, y1, bogen, br in KRATZER:
        l = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / l, (y1 - y0) / l; q = Y if art == 'oben' else Z; dx, dy = op('SUBTRACT', X, x0), op('SUBTRACT', q, y0)
        t = op('DIVIDE', op('ADD', op('MULTIPLY', dx, ux), op('MULTIPLY', dy, uy)), l); quer = op('SUBTRACT', op('MULTIPLY', dy, ux), op('MULTIPLY', dx, uy)); huegel = op('MULTIPLY', op('MULTIPLY', t, op('SUBTRACT', 1., t)), 4.)
        ab = op('ABSOLUTE', op('ADD', op('SUBTRACT', quer, op('MULTIPLY', huegel, bogen)), op('MULTIPLY', zitter, .003))); breit = op('MULTIPLY', op('POWER', op('MAXIMUM', huegel, 0.), .4), br)
        m1 = op('MULTIPLY', op('LESS_THAN', ab, breit), auf if art == 'oben' else seite); strich = m1 if strich is None else op('MAXIMUM', strich, m1)
    strich = op('MULTIPLY', op('MULTIPLY', strich, mr(noise(P, 55, 3), .34, .46)), K)
    # Kalkraender getrockneter Tropfen: wenige Gruppen auf den liegenden Flaechen
    v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 34; L.new(va('ADD', P, va('SCALE', va('SUBTRACT', noise(P, 60, 1, True), (.5, .5, .5)), .008)), v.inputs['Vector']); sc_ = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], sc_.inputs[0]); d = op('SUBTRACT', v.outputs['Distance'], op('ADD', .14, op('MULTIPLY', sc_.outputs[1], .2)))
    rand = op('ADD', mr(op('ABSOLUTE', d), .055, .015), op('MULTIPLY', op('LESS_THAN', d, 0.), .22)); tropfen = op('MULTIPLY', op('MULTIPLY', op('MULTIPLY', rand, op('GREATER_THAN', sc_.outputs[0], .55)), mr(noise(va('ADD', P, (3.3, 1.7, 0)), 3.1, 1), .60, .66)), op('MULTIPLY', auf, D))
    # Staub: unten an Schweller und Tueren, hinter den Raedern, ein Hauch oben
    fein = mr(noise(P, 420, 2), .3, .7, .55, 1.); lauf = mr(noise(va('MULTIPLY', P, (9., 9., 1.6)), 1., 4), .3, .7, .6, 1.)
    unten = op('POWER', mr(Z, .66, .16), 1.35); oben = mr(sn.outputs['Z'], .5, 1.)
    staub = op('MULTIPLY', op('MULTIPLY', op('ADD', op('MULTIPLY', unten, .68), op('MULTIPLY', oben, .035)), lauf), op('MULTIPLY', fein, D), cl=True)
    farbe = mix(op('MULTIPLY', tropfen, .30), mix(staub, (.006, .006, .0075), (.21, .185, .155)), (.40, .40, .39)); L.new(mix(op('MULTIPLY', strich, .85), farbe, (.46, .46, .47)), b.inputs['Base Color'])
    L.new(op('SUBTRACT', .5, op('MULTIPLY', op('MAXIMUM', staub, strich), .5)), b.inputs['Metallic'])
    # Schleier: stumpfer Klarlack loest scharfe Spiegelungen auf, ungleichmaessig; die Rillen selbst bleiben blank und blitzen
    schleier = op('MULTIPLY', op('MULTIPLY', op('ADD', SCHLEIER, op('MULTIPLY', op('SUBTRACT', noise(P, 4.5, 5), .5), SCHLEIER)), op('SUBTRACT', 1., op('MULTIPLY', feld, .72))), op('MULTIPLY', K, mr(sn.outputs['Z'], .55, .93, 2.3, 1.)))   # an der Flanke stumpfer: dort spiegeln die Waben gross und saehen sonst wie Wellen aus
    L.new(op('ADD', .012, op('ADD', schleier, op('ADD', op('MULTIPLY', staub, .5), op('MULTIPLY', tropfen, .25))), cl=True), b.inputs['Coat Roughness'])
    L.new(op('SUBTRACT', 1., op('MAXIMUM', op('MULTIPLY', staub, .75), op('MULTIPLY', strich, .9))), b.inputs['Coat Weight'])

def polar(N, L, op):
    """Radius, Winkel und Tiefe am Rad aus dem Attribut 'rad' (siehe raeder)"""
    t = N.new('ShaderNodeAttribute'); t.attribute_name = 'rad'; x = N.new('ShaderNodeSeparateXYZ'); L.new(t.outputs['Vector'], x.inputs[0]); X, Y, Z = x.outputs
    return op('SQRT', op('ADD', op('MULTIPLY', X, X), op('MULTIPLY', Y, Y))), op('ARCTAN2', Y, X), Z, t.outputs['Vector']

def felge(m):
    """Felge: 0 Graphit mit Glanz, 1 Bremsstaub: im Bett und an der Nabe dicht, nach aussen geschleudert, Kanten blanker"""
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(L):
        if l.to_node == b: L.remove(l)
    op, va, mr, noise, mix = netz(nt); D = N.new('ShaderNodeValue'); D.name = 'DIRT'; D = D.outputs[0]; r, w, tief, P = polar(N, L, op)
    k = N.new('ShaderNodeCombineXYZ'); L.new(op('MULTIPLY', op('COSINE', w), 9.), k.inputs[0]); L.new(op('MULTIPLY', op('SINE', w), 9.), k.inputs[1]); L.new(op('MULTIPLY', r, 7.), k.inputs[2])
    strahl = mr(noise(k.outputs[0], 1.6, 4), .32, .68, .35, 1.); korn = mr(noise(P, 340, 3), .35, .65, .45, 1.); bett = mr(tief, .035, -.03); ge = N.new('ShaderNodeNewGeometry'); kante = mr(ge.outputs['Pointiness'], .505, .56)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = .07; ecke = op('POWER', mr(ao.outputs['AO'], .97, .55), 1.1); mutter = op('ADD', mr(op('ABSOLUTE', op('SUBTRACT', r, .078)), .036, .010), op('MULTIPLY', mr(r, .215, .250), .8)); grob = mr(noise(P, 95, 4), .38, .62, .35, 1.)
    # duenner grauer Film ueberall, dicker brauner Belag in den Winkeln, an den Muttern und im Bett; Speichenkanten blank gerieben
    dick = op('MULTIPLY', op('ADD', op('MULTIPLY', ecke, 1.25), op('ADD', op('MULTIPLY', mutter, .95), op('MULTIPLY', bett, 1.15))), op('ADD', .25, op('MULTIPLY', strahl, .85)), cl=True); film = op('MULTIPLY', op('SUBTRACT', op('ADD', .16, op('MULTIPLY', strahl, .24)), op('MULTIPLY', kante, .32)), korn, cl=True)
    dick = op('MULTIPLY', op('MULTIPLY', op('SUBTRACT', dick, op('MULTIPLY', kante, .6), cl=True), grob), D); film = op('MULTIPLY', film, D); st = op('MAXIMUM', dick, film)
    L.new(mix(dick, mix(film, (.2, .205, .215), (.20, .180, .155)), (.050, .030, .017)), b.inputs['Base Color']); L.new(mr(st, 0, .7, .9, .05), b.inputs['Metallic']); L.new(op('ADD', mr(st, 0, .6, .2, .74), op('MULTIPLY', D, .10)), b.inputs['Roughness'])
    L.new(mr(D, 0, 1, 1., .3), b.inputs['Coat Weight']); L.new(mr(st, 0, .3, .04, .5), b.inputs['Coat Roughness'])

def bremsstaub(m, vorher, farbe=(.075, .055, .040), kraft=.95):
    """Belag auf Sattel und Bremsscheibe: vorher = Farbe oder Ausgang, folgt demselben Regler wie die Felge"""
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; op, va, mr, noise, mix = netz(nt); D = N.new('ShaderNodeValue'); D.name = 'DIRT'; tc = N.new('ShaderNodeTexCoord'); tc.object = bpy.data.objects['Car']; P = tc.outputs['Object']
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 4; ao.inputs['Distance'].default_value = .03; f = op('MULTIPLY', op('MULTIPLY', op('ADD', .62, op('MULTIPLY', mr(ao.outputs['AO'], .97, .5), .6)), mr(noise(P, 45, 5), .3, .7, .45, 1.)), op('MULTIPLY', D.outputs[0], kraft), cl=True)
    L.new(mix(f, vorher, farbe), b.inputs['Base Color']); return f, op, mr, b, L

def reifen():
    """Reifen: 0 satt schwarz gepflegt, 1 ausgeblichen grau. Flanke mit Felgenschutz, Ringen und Riffelband, Laufflaeche mit Profil: alles Relief"""
    m = bpy.data.materials['tire_rubber']; nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    D = N['DIRT'].outputs[0]; op, va, mr, noise, mix = netz(nt); r, w, tief, P = polar(N, L, op)
    GL = N.new('ShaderNodeValue'); GL.name = 'GLANZ'; GL.outputs[0].default_value = 1.; GL = GL.outputs[0]   # Reifenglanz nach Wahl des Kunden
    def ring(r0, br, h): return op('MULTIPLY', mr(op('ABSOLUTE', op('SUBTRACT', r, r0)), br, br * .55), h)
    riffel = op('MULTIPLY', op('MULTIPLY', ring(.3065, .0075, 1.), .55), op('GREATER_THAN', op('SINE', op('MULTIPLY', w, 260)), 0.)); luecke = op('GREATER_THAN', op('SINE', op('ADD', op('MULTIPLY', w, 3.), .6)), -.55)
    hoch = op('ADD', op('ADD', op('ADD', ring(.2805, .0032, 1.), ring(.2965, .0009, .8)), ring(.3165, .0009, .8)), op('MULTIPLY', riffel, luecke))
    lauf = mr(r, .3275, .330); rille = op('MULTIPLY', lauf, op('ADD', op('LESS_THAN', op('ABSOLUTE', op('SINE', op('MULTIPLY', tief, 70.))), .22), op('LESS_THAN', op('FRACT', op('ADD', op('MULTIPLY', w, 11.), op('MULTIPLY', op('ABSOLUTE', tief), 6.))), .07)))
    u = N.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0022; u.inputs['Strength'].default_value = .9; L.new(op('SUBTRACT', hoch, op('MULTIPLY', rille, 3.)), u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Normal'])
    st = op('MULTIPLY', op('ADD', mr(noise(P, 26, 5), .3, .7, .55, .85), op('MULTIPLY', lauf, .15)), op('MULTIPLY', D, mr(noise(P, 500, 2), .3, .7, .75, 1.)))
    L.new(mix(st, mix(rille, mix(op('MULTIPLY', op('SUBTRACT', 1., GL, cl=True), 1.), (.0085, .0085, .0095), (.046, .046, .047)), (.002, .002, .002)), (.135, .125, .11)), b.inputs['Base Color']); L.new(op('ADD', mr(st, 0, .7, .42, .95), op('MULTIPLY', op('SUBTRACT', 1., GL), op('MULTIPLY', .26, op('SUBTRACT', 1., D)))), b.inputs['Roughness']); L.new(op('MULTIPLY', op('SUBTRACT', GL, 1., cl=True), op('SUBTRACT', 1., D)), b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .07

def raeder(car):
    """Attribut 'rad' (Seite, Hoehe, Tiefe nach aussen, in Metern um die Radachse) an Reifen und Felgen; runde gelochte Bremsscheiben statt der vieleckigen"""
    bpy.context.view_layer.update(); I = car.matrix_world.inverted(); Z = []; al = []
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('TYRE')]:
        V = [I @ (o.matrix_world @ v.co) for v in o.data.vertices]; c = sum(V, Vector()) / len(V)
        if c.z < .5 and abs(c.y) > .5: Z.append((c, o))
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(('TYRE', 'Object_7.', 'Object_8.', 'Object_9.')): continue
        T = I @ o.matrix_world; m = sum((T @ Vector(q) for q in o.bound_box), Vector()) / 8; c = min(Z, key=lambda q: (q[0] - m).length)[0]; s = 1 if c.y > 0 else -1; W = []
        if (c - m).length > .4: continue
        for v in o.data.vertices: q = T @ v.co - c; W += (q.x, q.z, q.y * s)
        t = o.data.attributes.new('rad', 'FLOAT_VECTOR', 'POINT'); t.data.foreach_set('vector', W)
    # glatte Nabenkappe ueber dem fremden Zeichen im Modell
    for c, reif in Z:
        si = 1 if c.y > 0 else -1; tief = max((((T @ v.co) - c).y * si for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('Object_7.', 'Object_8.', 'Object_9.')) for T in [I @ o.matrix_world] if ((T @ o.data.vertices[0].co) - c).length < .5 for v in o.data.vertices if math.hypot((T @ v.co).x - c.x, (T @ v.co).z - c.z) < .031), default=0)
        k = lathe('nabenkappe', [(.033, -.012), (.033, .0008), (.0322, .0018), (.0300, .0020), (.0292, .0012), (.0284, .0012), (.0276, .0020), (.012, .0034), (.0001, .0036)], bpy.data.materials['wheel.001'], Matrix(), 64); W = []
        for v in k.data.vertices: W += (v.co.x, v.co.y, 0.)
        k.data.attributes.new('rad', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', W); k.parent = reif.parent; k.matrix_world = car.matrix_world @ tr(c.x, c.y + si * tief, c.z) @ ro(-90 * si, 'X')
    # Bremsscheibe: Reibring mit Loechern (Farbe), Topf in der Mitte
    m = bpy.data.materials['brake_disc']; nt = m.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; op, va, mr, noise, mix = netz(nt); x = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeTexCoord').outputs['Object'], x.inputs[0]); X, Y, _ = x.outputs
    r = op('SQRT', op('ADD', op('MULTIPLY', X, X), op('MULTIPLY', Y, Y))); w = op('ARCTAN2', Y, X); u = op('ADD', op('MULTIPLY', w, 36 / math.tau), op('MULTIPLY', r, 26.)); q = op('MULTIPLY', op('SUBTRACT', op('FRACT', u), .5), op('MULTIPLY', r, math.tau / 36)); n = op('MULTIPLY', r, 55.); v = op('MULTIPLY', op('SUBTRACT', op('FRACT', n), .5), 1 / 55)
    loch = op('MULTIPLY', op('LESS_THAN', op('SQRT', op('ADD', op('MULTIPLY', q, q), op('MULTIPLY', v, v))), .0036), op('MULTIPLY', op('GREATER_THAN', r, .108), op('LESS_THAN', r, .163))); rief = noise(va('MULTIPLY', va('LENGTH', N['Texture Coordinate'].outputs['Object'], wert=True), (900., 0, 0)), 1., 2)
    f, *_ = bremsstaub(m, mix(loch, mix(rief, (.20, .20, .205), (.34, .34, .35)), (.004, .004, .004)), (.12, .075, .048), 1.); L.new(op('ADD', mr(rief, .3, .7, .26, .42), op('MULTIPLY', f, .35)), b.inputs['Roughness']); L.new(op('MULTIPLY', op('SUBTRACT', 1., loch), op('SUBTRACT', 1., op('MULTIPLY', f, .75))), b.inputs['Metallic'])
    for q in ('caliper_rear_0.001',):
        if q in bpy.data.materials: k = bpy.data.materials[q]; kb = [n for n in k.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; bremsstaub(k, tuple(kb.inputs['Base Color'].default_value[:3]), kraft=1.15)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Object_29')]:
        T = I @ o.matrix_world; P = [T @ Vector(q) for q in o.bound_box]; c = sum(P, Vector()) / 8; s = 1 if c.y > 0 else -1
        d = lathe('bremsscheibe', [(.03, .022), (.078, .022), (.084, .018), (.085, .006), (.092, .005), (.093, .0065), (.169, .0065), (.170, .0055), (.170, -.012), (.092, -.012), (.03, -.012)], m, Matrix(), 96)
        d.parent = o.parent; d.matrix_world = car.matrix_world @ tr(c.x, c.y, c.z) @ ro(-90 * s, 'X'); o.hide_render = o.hide_viewport = True

def innenraum(car):
    """Leder mit Poren und Gehfalten (immer); DIRT 1: speckiger Fahrersitz mit Knitterfalten, grauer Belag, Staub auf dem Armaturenbrett, Sand und Kruemel, Wischerschlieren"""
    M = bpy.data.materials; bpy.context.view_layer.update()
    def start(m):
        m['innen'] = True; nt = m.node_tree; N = nt.nodes; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; D = N.new('ShaderNodeValue'); D.name = 'DIRT'; tc = N.new('ShaderNodeTexCoord'); tc.object = car; g = N.new('ShaderNodeNewGeometry'); sn = N.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Normal'], sn.inputs[0]); return nt, N, nt.links, b, D.outputs[0], tc.outputs['Object'], sn.outputs['Z'], netz(nt)
    for n in ('white_int', 'centerconsolebezels_a_SUB1_ID03_stitch_001centerconsolestr__0'):
        nt, N, L, b, D, P, oben, (op, va, mr, noise, mix) = start(M[n]); col = tuple(b.inputs['Base Color'].default_value[:3])
        def fleck(c, r): return mr(va('LENGTH', va('DIVIDE', va('SUBTRACT', P, c), r), wert=True), 1., .45)   # weicher Ellipsoid: hier sitzt der Fahrer
        sitz = op('MAXIMUM', op('MAXIMUM', fleck((-.06, .38, .46), (.30, .25, .16)), fleck((-.40, .38, .74), (.20, .22, .30))), fleck((-.10, .15, .52), (.34, .06, .16)))
        v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 420; L.new(va('ADD', P, va('SCALE', va('SUBTRACT', noise(P, 300, 1, True), (.5, .5, .5)), .0012)), v.inputs['Vector']); pore = mr(v.outputs['Distance'], .0, .16)
        def falte(sc, br): return mr(op('ABSOLUTE', op('SUBTRACT', noise(va('MULTIPLY', va('ADD', P, va('SCALE', noise(P, 9, 2, True), .04)), (1., .27, 1.)), sc, 1), .5)), 0, br)   # feine Kerben entlang der Hoehenlinien
        weich_ = op('SUBTRACT', 1., op('MULTIPLY', op('SUBTRACT', 1., mr(op('ABSOLUTE', op('SUBTRACT', noise(va('MULTIPLY', va('ADD', P, va('SCALE', noise(P, 8, 2, True), .03)), (46., 9., 30.)), 1., 2), .5)), 0, .05)), mr(noise(P, 6, 2), .5, .64))); knitter = op('MINIMUM', falte(26, .04), falte(41, .035)); tief = op('MULTIPLY', op('MULTIPLY', sitz, D), mr(noise(P, 7, 2), .38, .6, .35, 1.))
        h = op('ADD', op('ADD', op('MULTIPLY', pore, .00016), op('MULTIPLY', weich_, .0005)), op('MULTIPLY', op('MULTIPLY', knitter, tief), .0006))
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .8; u.inputs['Distance'].default_value = 1.; L.new(h, u.inputs['Height']); L.new(u.outputs['Normal'], b.inputs['Normal'])
        grund = mix(op('SUBTRACT', 1., op('MULTIPLY', op('ADD', op('MULTIPLY', op('SUBTRACT', 1., pore), .22), op('MULTIPLY', op('SUBTRACT', 1., weich_), .10)), 1.)), tuple(c * .45 for c in col), col); belag = op('MULTIPLY', mr(noise(P, 11, 5), .32, .68, .22, .52), D)
        naht = op('MULTIPLY', op('SUBTRACT', 1., knitter), tief); L.new(mix(op('MULTIPLY', naht, .08), mix(op('MULTIPLY', tief, .40), mix(belag, grund, (.150, .128, .105)), (.085, .062, .044)), (.040, .029, .021)), b.inputs['Base Color'])
        r0 = b.inputs['Roughness'].default_value; L.new(op('SUBTRACT', op('ADD', mr(noise(P, 24, 3), .3, .7, r0 - .02, r0 + .10), op('MULTIPLY', belag, .28)), op('MULTIPLY', tief, .34), cl=True), b.inputs['Roughness'])
    for n in ('interior', 'vents', 'Material.037'):   # schwarzer Kunststoff: Staub auf allem, was nach oben zeigt
        nt, N, L, b, D, P, oben, (op, va, mr, noise, mix) = start(M[n]); f = op('MULTIPLY', op('MULTIPLY', op('ADD', .02, op('MULTIPLY', mr(oben, .25, .95), .12)), mr(noise(P, 13, 5), .32, .68, .5, 1.)), op('MULTIPLY', mr(noise(P, 520, 2), .35, .65, .45, 1.), D)); L.new(mix(f, tuple(b.inputs['Base Color'].default_value[:3]), (.22, .20, .175)), b.inputs['Base Color']); L.new(op('ADD', b.inputs['Roughness'].default_value, op('MULTIPLY', f, .5), cl=True), b.inputs['Roughness'])
    # Teppich bekommt eigenen Stoff: war reines Schwarz
    t = stoff('teppich', (.030, .029, .029), 1., 700, .003, Sheen_Weight=.3); t['innen'] = True; nt = t.node_tree; N = nt.nodes; L = nt.links; b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; op, va, mr, noise, mix = netz(nt); D = N.new('ShaderNodeValue'); D.name = 'DIRT'; tc = N.new('ShaderNodeTexCoord'); tc.object = car; alt = b.inputs['Base Color'].links[0].from_socket
    f = op('MULTIPLY', mr(noise(tc.outputs['Object'], 9, 5), .36, .66, .10, .62), D.outputs[0]); L.new(mix(f, alt, (.17, .145, .115)), b.inputs['Base Color'])
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('floor_a_SUB5')]: o.data.materials.clear(); o.data.materials.append(t)
    # vier schwarze Schlitze (Gurtrahmen) in der Ruecksitzbank entfernen, das Leder darunter ist geschlossen
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('parcelshelf_a_SUB6')]:
        T = car.matrix_world.inverted() @ o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data); weg = [f for f in bm.faces if (T @ f.calc_center_median()).x > -.97 and (T @ f.calc_center_median()).z < .53]; bmesh.ops.delete(bm, geom=weg, context='FACES'); bm.to_mesh(o.data); bm.free()
    # Dachhimmel: grauer Griffrand vorn und an den Seiten, blasse Nikotin- und Wasserflecken
    if 'dachhimmel' in M:
        m = M['dachhimmel']; alt = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0].inputs['Base Color']; quelle = alt.links[0].from_socket if alt.links else tuple(alt.default_value[:3]); nt, N, L, b, D, P, oben, (op, va, mr, noise, mix) = start(m); x = N.new('ShaderNodeSeparateXYZ'); L.new(P, x.inputs[0])
        griff = op('MAXIMUM', mr(x.outputs[0], -.12, .12), mr(op('ABSOLUTE', x.outputs[1]), .38, .56)); w = noise(P, 5.5, 4); rand = mr(op('ABSOLUTE', op('SUBTRACT', w, .60)), .012, .0); f = op('MULTIPLY', op('ADD', op('ADD', op('MULTIPLY', griff, mr(noise(P, 14, 5), .35, .65, .22, .78)), op('MULTIPLY', mr(w, .55, .62), .42)), op('MULTIPLY', rand, .40)), D, cl=True)
        L.new(mix(f, quelle, (.085, .068, .048)), b.inputs['Base Color'])
    kruemel(car); haare(car)
    # Windschutzscheibe: Schlieren in den Boegen der Wischer
    g = M['ID04_paint_2.001'].copy(); g.name = 'frontscheibe'; nt, N, L, b, D, P, oben, (op, va, mr, noise, mix) = start(g); del g['innen']; g['aussen'] = True; a0 = b.inputs['Alpha'].default_value; x = N.new('ShaderNodeSeparateXYZ'); L.new(P, x.inputs[0]); schl = None
    for py in (.50, -.08):   # Drehpunkte unten an der Scheibe, abgewickelt: Laenge entlang der Scheibe = 1.32 * x
        dx = op('MULTIPLY', op('SUBTRACT', .93, x.outputs[0]), 1.12); dy = op('SUBTRACT', x.outputs[1], py); r = op('SQRT', op('ADD', op('MULTIPLY', dx, dx), op('MULTIPLY', dy, dy))); w = op('ARCTAN2', dy, dx); k = N.new('ShaderNodeCombineXYZ'); L.new(op('MULTIPLY', r, 75.), k.inputs[0]); L.new(op('MULTIPLY', w, 1.1), k.inputs[1]); k.inputs[2].default_value = py * 9
        f = op('MULTIPLY', mr(noise(k.outputs[0], 1., 3), .50, .72), op('MULTIPLY', op('LESS_THAN', r, .60), op('GREATER_THAN', r, .12))); rand = op('MULTIPLY', mr(op('ABSOLUTE', op('SUBTRACT', r, .60)), .008, .002), .8); f = op('MAXIMUM', f, rand); schl = f if schl is None else op('MAXIMUM', schl, f)
    L.new(op('ADD', a0, op('MULTIPLY', op('ADD', op('MULTIPLY', schl, .085), op('MULTIPLY', noise(P, 6, 4), .03)), D)), b.inputs['Alpha'])
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('glassf_a_SUB1')]: o.data.materials.clear(); o.data.materials.append(g)

def kruemel(car):
    """Sand und Kruemel auf Teppich, Sitzen und Mittelkonsole: von oben fallen gelassen, ein Netz"""
    z = random.Random(77); d = bpy.context.evaluated_depsgraph_get(); s = bpy.context.scene; T = car.matrix_world; I = T.inverted(); V = []; F = []; idx = []; oct_ = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; fl = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    # Haeufchen: Fussraum Fahrer, Fussraum Beifahrer, Fahrersitz (Falte hinten), Beifahrersitz, Konsole
    for (cx, cy, sx, sy), n, gr in (((.36, .38, .16, .15), 420, 1.), ((.34, -.38, .20, .17), 460, 1.), ((-.22, .38, .10, .17), 90, .8), ((.0, .38, .13, .15), 40, .8), ((-.18, -.38, .13, .17), 60, .8), ((.18, .0, .22, .06), 50, .7), ((-.62, .36, .10, .15), 160, 1.)):
        for _ in range(n):
            x, y = z.gauss(cx, sx * .6), z.gauss(cy, sy * .6); h = s.ray_cast(d, T @ Vector((x, y, .52 if cx > .3 else .9)), T.to_3x3() @ Vector((0, 0, -1)), distance=.75)
            if not h[0] or h[2].z < .45: continue
            p = I @ h[1]; r = gr * (z.uniform(.0010, .0020) if z.random() < .8 else z.uniform(.0024, .0048)); k = len(V); m = z.choice((0, 0, 1)); q = Matrix.Rotation(z.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(z.uniform(0, 3), 3, 'X')
            for o in oct_: V.append(p + q @ (Vector(o) * r * z.uniform(.6, 1.1)) + Vector((0, 0, r * .5)))
            F += [tuple(k + i for i in f) for f in fl]; idx += [m] * 8
    o = flaeche('kruemel', V, F, mat('sand', (.55, .45, .31), .9), idx=idx, mats=(mat('brotkrume', (.50, .27, .09), .85),)); o.parent = car

def haare(car):
    """Hundehaare auf Sitzen und Lehnen: kurze gebogene Haare in Buescheln, helle und dunkle, liegen auf dem Leder"""
    z = random.Random(41); d = bpy.context.evaluated_depsgraph_get(); s = bpy.context.scene; T = car.matrix_world; I = T.inverted(); fo = [o for o in bpy.data.objects if o.name == 'kruemel']; [setattr(o, 'hide_viewport', True) for o in fo]; bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get()
    teil = {'haare_a': ([], [], []), 'haare_b': ([], [], [])}; nest = []
    for cx, cy, sx, sy, n in ((-.05, -.38, .17, .17, 26), (-.08, .38, .16, .17, 14), (-.95, .33, .14, .18, 16), (-.95, -.33, .14, .18, 16), (.20, .0, .15, .05, 4)): nest += [(z.gauss(cx, sx * .55), z.gauss(cy, sy * .55), z.uniform(.012, .05), z.uniform(0, 6.3)) for _ in range(n)]
    def boden(x, y):
        h = s.ray_cast(d, T @ Vector((x, y, .98)), T.to_3x3() @ Vector((0, 0, -1)), distance=.75); return (I @ h[1]).z if h[0] and h[2].z > .3 else None
    for x0, y0, breit, dreh in nest:
        for _ in range(z.randint(9, 24)):
            x, y = z.gauss(x0, breit), z.gauss(y0, breit); w = dreh + z.gauss(0, .9); k = z.uniform(-55, 55); l = z.uniform(.012, .032); n = 6; P = []
            for i in range(n):
                h = boden(x, y)
                if h is None: break
                P.append(Vector((x, y, h + .0005 + .0012 * math.sin(math.pi * i / (n - 1)) * z.random()))); x += math.cos(w) * l / n; y += math.sin(w) * l / n; w += k * l / n
            if len(P) < n or max(abs(a.z - b.z) for a, b in zip(P, P[1:])) > .006: continue
            V, F, idx = teil['haare_b' if z.random() < .3 else 'haare_a']; c = z.choice((0, 0, 1, 1, 1)); b0 = len(V)
            for i, p in enumerate(P):
                q = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); q = Vector((-q.y, q.x, 0)) * (.00017 * (1 - .6 * abs(2 * i / (n - 1) - 1) ** 3)); V += [p + q, p - q]
            for i in range(n - 1): F.append((b0 + 2 * i, b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2)); idx.append(c)
    [setattr(o, 'hide_viewport', False) for o in fo]
    for n, (V, F, idx) in teil.items(): o = flaeche(n, V, F, mat('haar_hell', (.62, .55, .44), .5), idx=idx, mats=(mat('haar_dunkel', (.030, .021, .016), .45),)); o.parent = car

def stell_muede(lack=1., felgen=None, innen=None, kratz=None, reifen=1.):
    """Zustand je Dienstleistung: Lack, Raeder, Innenraum getrennt, 1 muede, 0 fertig"""
    for m in bpy.data.materials:
        if m.use_nodes and 'KRATZ' in m.node_tree.nodes: m.node_tree.nodes['KRATZ'].outputs[0].default_value = lack if kratz is None else kratz
        if m.use_nodes and 'GLANZ' in m.node_tree.nodes: m.node_tree.nodes['GLANZ'].outputs[0].default_value = reifen   # 0 matt, 1 seidig, 2 glaenzend
    felgen = lack if felgen is None else felgen; innen = lack if innen is None else innen
    for m in bpy.data.materials:
        if m.use_nodes and 'DIRT' in m.node_tree.nodes: m.node_tree.nodes['DIRT'].outputs[0].default_value = lack if m.get('is_paint') or m.get('aussen') else innen if m.get('innen') else felgen
    # Innenraum: Kruemel gehen beim Saugen, Haare erst mit Buerste und Druckluft (ein Teil bei Stufe II, alle bei III)
    for n, ab in (('kruemel', .95), ('haare_a', .5), ('haare_b', .1)):
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = innen < ab

def front_schliessen():
    """Deckel der Sensoren und Abschleppoese (im Modell grau) und die schwarzen Schlitze am Radlauf in Wagenfarbe: sonst sieht jede Folie dort aus, als haette sie nicht gehaftet"""
    lk = next(m for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Object_171_') for m in o.data.materials if m and m.get('is_paint'))
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        if o.name.startswith('Object_165_'): o.data.materials.clear(); o.data.materials.append(lk)
        if o.name.startswith('bumperf_a_SUB4_EXT_plastic'):
            me = o.data; me.materials.append(lk); n = len(me.materials) - 1; par = list(range(len(me.vertices))); ort = {}
            def w(i):
                while par[i] != i: par[i] = par[par[i]]; i = par[i]
                return i
            for v in me.vertices: k = tuple(round(c, 4) for c in v.co); par[w(v.index)] = w(ort.setdefault(k, v.index))
            for p in me.polygons:
                for i in p.vertices: par[w(i)] = w(p.vertices[0])
            zahl = {}
            for p in me.polygons: zahl.setdefault(w(p.vertices[0]), []).append(p)
            for t in zahl.values():
                if len(t) < 100:
                    for p in t: p.material_index = n

def aufsetzen(car, druck=.009):
    """Jedes Rad steht auf dem Boden (im Modell hingen die vorderen 3 und 13 mm darueber) und ist ein paar Millimeter eingedrueckt: Aufstandsflaeche wie unter Last"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = [o for o in bpy.data.objects if o.name.startswith('wheel_pivot')]; ort = {p: p.matrix_world.translation.copy() for p in P}
    zangen = [(o, sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8) for o in bpy.data.objects if o.type == 'MESH' and 'caliper' in o.name]; weg = {}
    for p in P:
        z = min((o.matrix_world @ v.co).z for s_ in p.children for o in s_.children if o.type == 'MESH' and o.name.startswith('TYRE') for v in o.data.vertices); weg[p] = -z - druck; p.location.z += weg[p]
    for o, c in zangen: p = min(P, key=lambda q: (ort[q] - c).length); m = o.matrix_world.copy(); m.translation.z += weg[p]; o.matrix_world = m
    bpy.context.view_layer.update()

def auto():
    import car_m6
    car_m6.GLB = os.path.join(H, '..', 'v4', 'assets', 'm6.glb'); car_m6.paint_nodes = lack; car_m6.rim_nodes = felge; car_m6.DROP_MAT += ('red.001',)
    car, spins, meshes, wr = car_m6.import_car(); model = bpy.data.objects['CarModel']
    front_schliessen()
    import verdeck
    R = verdeck.bauen(model)
    for o in R: o.hide_render = o.hide_viewport = False
    verdeck.stellen({'auf': 0., 'zu': 1.}.get(A['dach']) if A['dach'] in ('auf', 'zu') else float(A['dach']))
    car.location = (-.35, 2.7, 0); car.rotation_euler = (0, 0, math.pi / 2 + .38); aufsetzen(car); reifen(); raeder(car); innenraum(car); stell_muede(*(float(A[k] or A['muede']) for k in ('muede_lack', 'muede_felgen', 'muede_innen'))); return car

# ---------- Szene ----------
CAMS = dict(tel=((2.45, 9.25, 1.5), (-1.25, 3.0, .95), 15., 0, 0), pc=((2.55, 8.7, 1.4), (-1.05, 2.7, .95), 26., .135, .03),
            bank=((-2.1, 2.3, 1.75), (-5, 1.0, 1.5), 30., 0, 0), brett=((-3.4, 1.0, 1.75), (-3.78, -1, 1.72), 30., 0, 0), wagen=((.7, 3.9, 1.5), (2.45, 1.6, .7), 34., 0, 0), haube=((-.6, 6.6, 1.55), (-.9, 4.2, .8), 34., 0, 0))
# Stationen der Website: (Ort, Ziel, Brennweite bei 24 mm Sensorhoehe, shift x, shift y). tel: Gegenstand in der oberen Haelfte (unten liegt das Panel), pc: links (rechts liegt das Panel)
CAMS.update(lack_tel=((.75, 6.45, 1.55), (-.72, 4.25, .82), 34., 0, -.20), lack_pc=((.75, 6.45, 1.55), (-.72, 4.25, .82), 34., .15, .02),
            felge_tel=((1.55, 5.45, .72), (-.08, 4.30, .37), 38., 0, -.22), felge_pc=((1.55, 5.45, .72), (-.08, 4.30, .37), 40., .36, 0),
            innen_tel=((1.0, 2.25, 1.95), (-.42, 2.62, .70), 27., 0, -.20), innen_pc=((1.0, 2.25, 1.95), (-.42, 2.62, .70), 30., .30, 0),
            folie_tel=((-1.75, 4.05, 1.35), (X0 + .45, 3.12, 1.06), 19.5, 0, -.22), folie_pc=((-1.75, 4.05, 1.35), (X0 + .45, 3.12, 1.06), 28., .30, 0),
            zeiten_tel=((-2.62, 1.75, 1.98), (-2.62, Y0, 1.98), 21.5, 0, -.24), zeiten_pc=((-2.62, 1.75, 1.98), (-2.62, Y0, 1.98), 40., .36, 0),
            anfahrt_tel=((X0 + 1.9, -.47, 1.445), (X0, -.47, 1.445), 24., 0, -.23), anfahrt_pc=((X0 + 1.9, -.47, 1.445), (X0, -.47, 1.445), 40., .34, 0),
            # Tafel mit allen sechs Stimmen: Bild ist groesser als der Bildschirm, die Website faehrt darin. Ausschnitt (Meter) siehe TAFEL
            **{f'schluessel_{f}': ((x, Y0 + 1.6, 1.865), (x, Y0, 1.865), 24 * 1.54 / .77, 0, 0) for f, x in (('tel', -3.6975), ('pc', -3.7375))},
            auftrag_tel=((X0 + 1.22, .92, 1.36), (X0 + .41, .86, 1.17), 43., 0, -.19), auftrag_pc=((X0 + 1.22, .92, 1.36), (X0 + .41, .86, 1.165), 50., .36, 0))
def wo(x, y, z):
    """Autoraum -> Werkstatt, fuer Kameras im Auto"""
    return tuple(Matrix.Translation((-.35, 2.7, 0)) @ Matrix.Rotation(math.pi / 2 + .38, 4, 'Z') @ Vector((x, y, z)))
# Dachhimmel: nur mit dach=zu. Blick vom Armaturenbrett nach hinten oben
CAMS.update(himmel_tel=(wo(.10, .0, .80), wo(-.62, .0, 1.18), 12.5, 0, -.06), himmel_pc=(wo(.10, .0, .84), wo(-.70, .0, 1.12), 14., .20, 0))
STATIONEN = ('lack', 'felge', 'innen', 'folie', 'zeiten', 'anfahrt', 'schluessel', 'auftrag')

def punkte(s, c):
    """Ecken der Flaechen fuer HTML-Text im Bild, 0..1 von links oben: Tafel, Karte, Bon, Schluesselanhaenger"""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.context.view_layer.update(); F = dict(FLAECHE); F.update({'marke_%d_%d' % k: v for k, v in MARKE.items()})
    if BON: F['bon'] = BON
    r = {}
    for n, P in F.items():
        q = [w2c(s, c, p) for p in P]
        if all(p.z > 0 for p in q) and any(-.1 < p.x < 1.1 and -.1 < p.y < 1.1 for p in q): r[n] = [[round(p.x, 4), round(1 - p.y, 4)] for p in q]
    return r

def szene():
    """baut alles ohne zu rendern (film.py benutzt das); gibt (scene, kamera) zurueck"""
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = int(A['spp']); s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03; s.cycles.sample_clamp_indirect = 6; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = int(A['w']), int(A['h']); s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.004, .005, .008, 1)
    auto(); raum(); waben(); arbeitsplatz(); schluessel(); torwand(); folien(); wandseite(); wagen(tr(2.35, 1.35, 0) @ ro(28, 'Z')); pruefleuchte(tr(2.3, -.25, 0) @ ro(28, 'Z'))
    reflektor((X1 - .08, 1.9, 1.3), 5.2, .5, 7., tgt=(X1 - 1, 1.9, 1.3)); reflektor((X1 - .10, 2.3, .62), 6.4, .34, 3.6, tgt=(X1 - 1, 2.3, .62))
    for l, w in (((2.75, 5.9, 2.35), 60), ((2.75, 3.4, 2.35), 60), ((1.2, -.4, 2.9), 44)): lamp('SPOT', l, (-.3, 2.8, .7), 34, .035, deg=w)  # kleine harte Lampen: um ihren Reflex steht das Netz der Kratzer
    for i, (ort, w) in enumerate((((0, 1.6, 4.1), 14.), ((0, 0, 3.4), 7.))):   # Leselampen, nur fuer himmel_* (Werte aus STAND-dach.md, Koordinaten des Modells)
        il = lamp('POINT', bpy.data.objects['CarModel'].matrix_world @ Vector(ort), (0, 0, 0), w, .06, col=(1, .93, .84)); il.name = 'innenlicht_%d' % i; il.hide_render = True; il.visible_glossy = False
    st = lamp('SPOT', STATIONSLICHT, (-.72, 4.05, .9), 42, .018, deg=40); st.name = 'stationslicht'; st.hide_render = True  # nur bei lack_*
    # Lichtband rechts (zeichnet die Flanke), Streiflicht ueber den Waenden, kuehle Kante von hinten
    lamp('AREA', (X1 - .15, 4.6, 1.75), (-.6, 3.2, .6), 95, 5.2, .1, (.82, .93, 1))
    lamp('AREA', (X0 + .55, 5.0, GH - .06), (X0 + .1, 5.0, 1.0), 120, .06, 8.5, (.75, .9, 1), glossy=False)
    lamp('AREA', (-3.3, Y0 + .5, GH - .06), (-3.3, Y0, 1.2), 34, 3.0, .06, (.8, .92, 1), glossy=False)
    lamp('AREA', (-3.6, 4.6, 2.7), (-.6, 3.0, .5), 70, .3, 2.4, (.35, .85, 1), glossy=False)
    s.view_settings.exposure = .3
    cd = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cd); s.collection.objects.link(c); s.camera = c
    return s, c

def stell_kamera(c, n, station=''):
    station = station or n
    cd = c.data; p, t, f, sx, sy = CAMS[n]; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = f; cd.shift_x = sx; cd.shift_y = sy; c.location = p; c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = .02
    for o in bpy.data.objects:
        if o.name.startswith('innenlicht'): o.hide_render = not station.startswith('himmel')
    if 'stationslicht' in bpy.data.objects: bpy.data.objects['stationslicht'].hide_render = not station.startswith('lack')
    for m in bpy.data.materials:
        if m.use_nodes and 'NETZ' in m.node_tree.nodes: m.node_tree.nodes['NETZ'].outputs[0].default_value = 2.2 if station.startswith('lack') else 0.

def main():
    s, c = szene()
    for n in A['cam'].split(','):
        stell_kamera(c, n)
        if n.endswith('_tel') or n.endswith('_pc'):   # Stationen: Format folgt dem Namen
            a, b = sorted((int(A['w']), int(A['h']))); s.render.resolution_x, s.render.resolution_y = (a, b) if n.endswith('_tel') else (b, a)
        if A['punkte'] == '1': import json; os.makedirs(A['out'], exist_ok=True); json.dump(punkte(s, c), open(f"{A['out']}/{n}.json", 'w'))
        s.render.filepath = f"{A['out']}/{n}{A['name']}.png"; bpy.ops.render.render(write_still=True)
if __name__ == '__main__': main()
