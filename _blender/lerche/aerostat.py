"""Film «Aufstieg» für lerche: Hülle, Kapsel, Kabine, Startfeld (Blender) vor Himmel und Wolken aus himmel.c.
Gleiche Kamera für beide: yaw/pitch/fov wie in himmel.c (yaw 0 = +y, nach rechts positiv). Ausgabe EXR linear mit Alpha, compose.py setzt zusammen.
  python3 aerostat.py bild=kabine pano=/tmp/p.hdr sonne=r,g,b out=/tmp/x.exr w=540 h=960 spp=64"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Euler, Matrix, Vector
import filmkit as fk
HERE = os.path.dirname(os.path.abspath(__file__)); AS = HERE + '/assets'
A = globals().get('A') or fk.args(bild='kabine', out='x.exr', pano='', sonne='1,.8,.6', w=360, h=640, spp=32, q=1.0, yaw=0., pitch=0., fov=60., x=0., y=0., z=0., sun=3., saz=20., dreh=0., esun=20., gpu=0, innen=1., lampe=1., frames='all')
sc = fk.reset(5); R = random.Random(5); rad = math.radians
def nodes(m): return m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def neu(name, me, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o
kapsel = bpy.data.objects.new('Kapsel', None); sc.collection.objects.link(kapsel); kapsel.rotation_euler = (0, 0, rad(A.dreh))

# ---------- Materialien
SCHALE = fk.material('Schale', (.80, .78, .74), .22, .0, Coat_Weight=.6, Coat_Roughness=.05)
METALL = fk.material('Metall', (.62, .60, .57), .28, 1.0)
MESSING = fk.material('Messing', (.83, .58, .30), .24, 1.0)
DUNKEL = fk.material('Dunkel', (.035, .036, .04), .45)
FILZ = fk.material('Filz', (.70, .68, .64), .95, Sheen_Weight=.4)
LEINEN = fk.material('Leinen', (.80, .77, .71), .9, Sheen_Weight=.3)
NUSS = fk.material('Nuss', (.105, .055, .030), .32, Coat_Weight=.3)
TEPPICH = fk.material('Teppich', (.045, .062, .115), 1.0)      # ohne Schimmer: der machte den Teppich in der Höhensonne zur weißen Platte
TEPPICH.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08
def licht(name, c, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = s; o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m
WARM = licht('Warm', (1, .62, .30), 5 * A.lampe)
def glas():
    """Scheibe: spiegelt in der Mitte kaum, zum flachen Winkel hin weich zunehmend. Der Fresnel-Knoten taugt hier nicht: auf der Rückseite rechnet er Totalreflexion, ab 46° wird die Scheibe schlagartig zum Spiegel."""
    m = bpy.data.materials.new('Glas'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
    t, g, x, o, ge, do = N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfGlossy'), N('ShaderNodeMixShader'), N('ShaderNodeOutputMaterial'), N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath')
    def ma(op, a, b=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: K(q, n.inputs[i])
        return n.outputs[0]
    do.operation = 'DOT_PRODUCT'; K(ge.outputs['Incoming'], do.inputs[0]); K(ge.outputs['Normal'], do.inputs[1]); c = ma('ABSOLUTE', do.outputs['Value']); f = ma('ADD', ma('MULTIPLY', ma('POWER', ma('SUBTRACT', 1, c, True), 5), .96), .04); f = ma('DIVIDE', ma('MULTIPLY', f, 2), ma('ADD', f, 1))   # Schlick, zwei Flächen
    global SPIEGEL, GLANZ; SPIEGEL = N('ShaderNodeValue'); SPIEGEL.outputs[0].default_value = 1; f = ma('MULTIPLY', f, SPIEGEL.outputs[0]); GLANZ = g.inputs['Roughness']
    t.inputs[0].default_value = (.95, .97, .975, 1); g.inputs['Roughness'].default_value = .0
    K(f, x.inputs[0]); K(t.outputs[0], x.inputs[1]); K(g.outputs[0], x.inputs[2]); K(x.outputs[0], o.inputs[0]); return m
TRINKGLAS = glas(); GLAS = glas()                              # Trinkgläser glänzen immer, die Scheiben steuert film.py
def folie():
    """dünne Ballonfolie: glänzt am Rand, leuchtet im Gegenlicht, lässt den Himmel durch"""
    m = bpy.data.materials.new('Folie'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
    tr, tl, df, gl = N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfTranslucent'), N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfGlossy')
    tl.inputs[0].default_value = df.inputs[0].default_value = (.92, .93, .95, 1); gl.inputs['Roughness'].default_value = .24
    a, b, c, lw, o = N('ShaderNodeMixShader'), N('ShaderNodeMixShader'), N('ShaderNodeMixShader'), N('ShaderNodeLayerWeight'), N('ShaderNodeOutputMaterial')
    a.inputs[0].default_value = .68; K(df.outputs[0], a.inputs[1]); K(tl.outputs[0], a.inputs[2])
    lw.inputs[0].default_value = .35; mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = .30, .93; K(lw.outputs['Facing'], mr.inputs[0])
    uv = N('ShaderNodeUVMap'); se = N('ShaderNodeSeparateXYZ'); K(uv.outputs[0], se.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 44; fr = N('ShaderNodeMath'); fr.operation = 'PINGPONG'; fr.inputs[1].default_value = .5; K(se.outputs[0], mu.inputs[0]); K(mu.outputs[0], fr.inputs[0])
    na = N('ShaderNodeMapRange'); na.inputs['From Max'].default_value = .035; na.inputs['To Min'].default_value, na.inputs['To Max'].default_value = .5, 0; K(fr.outputs[0], na.inputs[0]); ad = N('ShaderNodeMath'); ad.use_clamp = True; K(mr.outputs[0], ad.inputs[0]); K(na.outputs[0], ad.inputs[1])
    K(ad.outputs[0], b.inputs[0]); K(tr.outputs[0], b.inputs[1]); K(a.outputs[0], b.inputs[2])
    f2 = N('ShaderNodeFresnel'); f2.inputs[0].default_value = 1.16; hb = N('ShaderNodeMath'); hb.operation = 'MULTIPLY'; hb.inputs[1].default_value = .42; K(f2.outputs[0], hb.inputs[0]); K(hb.outputs[0], c.inputs[0]); K(b.outputs[0], c.inputs[1]); K(gl.outputs[0], c.inputs[2])
    w = N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 1; w.inputs['Detail'].default_value = 6; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (150, 9, 1); K(uv.outputs[0], mp.inputs[0]); K(mp.outputs[0], w.inputs[0]); bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .25; K(w.outputs[0], bu.inputs['Height'])
    for q in (tl, df, gl): K(bu.outputs[0], q.inputs['Normal'])
    K(c.outputs[0], o.inputs[0]); return m
def dreh(name, pts, m, parent=kapsel, n=160, dicke=0):
    me = bpy.data.meshes.new(name); V = [(r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n), z) for r, z in pts for i in range(n)]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pts) - 1) for i in range(n)]
    me.from_pydata(V, [], F); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o = neu(name, me, parent)
    if dicke: o.modifiers.new('s', 'SOLIDIFY').thickness = dicke
    return o
def bogen(pts, k=6):
    P = [Vector(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for q in range(k): t = q / k; out.append(tuple(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-1])]
def torus(name, r, z, t, m, parent=kapsel): return dreh(name, [(r + t * math.cos(a), z + t * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(15)]], m, parent)
def stab(a, b, t, m, parent=kapsel):
    a, b = Vector(a), Vector(b); bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=16, radius1=t, radius2=t, depth=(b - a).length, cap_ends=True); me = bpy.data.meshes.new('Stab'); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    o = neu('Stab', me, parent, (a + b) / 2); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a); return o

# ---------- Kapsel außen: Ø 5 m, Fensterband ringsum 1,9 m
RG = lambda z: 2.47 + .13 * math.sin(math.pi * min(1, max(0, (z - .28) / 1.9)))      # Glasradius je Höhe
dreh('Wanne', bogen([(0, -1.12), (.7, -1.08), (1.5, -.88), (2.1, -.5), (2.40, -.05), (2.50, .28)]), SCHALE)
dreh('Dach', bogen([(2.50, 2.18), (2.36, 2.42), (1.9, 2.68), (1.2, 2.86), (.5, 2.95), (0, 2.96)]), SCHALE)
dreh('Glas', [(RG(.28 + 1.9 * i / 16), .28 + 1.9 * i / 16) for i in range(17)], GLAS)
for z in (.28, 2.18): torus('Rahmen', 2.50, z, .045, METALL)
for i in range(12):
    a = rad(15 + 30 * i); pts = [(RG(.28 + 1.9 * k / 10), .28 + 1.9 * k / 10) for k in range(11)]
    me = bpy.data.meshes.new('Pfosten'); n_ = 12; s_, c_ = math.sin(a), math.cos(a)      # ein Rohr in einem Stück, sonst Ringelmuster an den Stößen
    me.from_pydata([((r + .024 * math.cos(q)) * s_ + .024 * math.sin(q) * c_, (r + .024 * math.cos(q)) * c_ - .024 * math.sin(q) * s_, z) for r, z in pts for q in [2 * math.pi * k / n_ for k in range(n_)]], [], [(j * n_ + k, j * n_ + (k + 1) % n_, (j + 1) * n_ + (k + 1) % n_, (j + 1) * n_ + k) for j in range(len(pts) - 1) for k in range(n_)]); me.materials.append(METALL)
    for p in me.polygons: p.use_smooth = True
    neu('Pfosten', me, kapsel)
torus('Landering', 1.55, -1.42, .06, METALL)
for i in range(8): a = rad(22.5 + 45 * i); s, c = math.sin(a), math.cos(a); stab((1.7 * s, 1.7 * c, -.8), (1.55 * s, 1.55 * c, -1.42), .035, METALL)
torus('Tragring', .55, 3.35, .05, METALL)
seile = bpy.data.objects.new('Seile', None); sc.collection.objects.link(seile); seile.parent = kapsel
for i in range(8): a = rad(45 * i); s, c = math.sin(a), math.cos(a); stab((.55 * s, .55 * c, 3.35), (1.15 * s, 1.15 * c, 2.86), .022, METALL); stab((.55 * s, .55 * c, 3.35), (0, 0, 6.4), .010, DUNKEL)
dreh('Schirm', bogen([(0, 6.3), (.30, 6.35), (.34, 6.6), (.34, 7.6), (.30, 7.85), (0, 7.9)], 4), SCHALE); stab((0, 0, 7.8), (0, 0, 9.0), .02, DUNKEL)

# ---------- Kabine innen
if A.innen:
    par = fk.material('Parkett', (.5, .3, .15), .4); nt, b = nodes(par); co = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.55,) * 3; nt.links.new(co.outputs['Object'], mp.inputs[0])
    for k, inp in (('diff', 'Base Color'), ('rough', 'Roughness')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{AS}/herringbone_parquet_{k}.jpg'); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs[inp])
        if k != 'diff': t.image.colorspace_settings.name = 'Non-Color'
    dreh('Boden', [(0, .002), (2.40, .002)], par); dreh('Teppich', [(0, .016), (1.02, .016), (1.03, .004)], TEPPICH)
    dreh('Bruestung', [(2.40, 0), (2.40, .27), (2.44, .28)], NUSS); torus('Handlauf', 2.30, .92, .022, MESSING)
    for i in range(12): a = rad(15 + 30 * i); stab((2.30 * math.sin(a), 2.30 * math.cos(a), .92), (2.52 * math.sin(a), 2.52 * math.cos(a), .92), .012, MESSING)
    dreh('Decke', bogen([(2.44, 2.19), (2.28, 2.24), (1.7, 2.30), (1.05, 2.34)], 5), FILZ); dreh('DeckeMitte', [(1.0, 2.44), (0, 2.46)], FILZ); dreh('Kante', [(1.05, 2.34), (1.05, 2.40), (1.12, 2.42), (1.12, 2.44), (1.0, 2.44)], NUSS)
    dreh('Lichtfuge', [(1.10, 2.405), (1.10, 2.435)], WARM)
    for a_ in (0, 120, 240): s = bpy.data.lights.new('Decke', 'AREA'); s.shape = 'DISK'; s.size = .7; s.energy = 16 * A.lampe; s.color = (1, .90, .78); q = neu('Decke', s, kapsel, (.55 * math.sin(rad(a_)), .55 * math.cos(rad(a_)), 2.42)); q.visible_camera = q.visible_glossy = False
    dreh('Lichtfuge2', [(2.36, .285), (2.385, .285)], WARM)
    def modell(n):
        alt = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/{n}/{n}.gltf'); bpy.context.view_layer.update(); aus = {}
        for o in [o for o in bpy.data.objects if o not in alt]:
            if o.type == 'MESH':
                w = o.matrix_world.copy(); me = o.data; me.transform(w); xs = [v.co for v in me.vertices]; mi = Vector([min(v[i] for v in xs) for i in range(3)]); ma = Vector([max(v[i] for v in xs) for i in range(3)]); aus[o.name] = (me, mi, ma)
            bpy.data.objects.remove(o)
        return aus
    stuhl = modell('mid_century_lounge_chair'); print('STUHL', {k: (tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in b)) for k, (_, a, b) in stuhl.items()}, flush=True)
    for m in {s for k, (me, *_) in stuhl.items() for s in me.materials if s}:      # cognacfarbenes Leder, Sperrholzschale heller
        nt, b = nodes(m); l = b.inputs['Base Color'].links
        if l: h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value, h.inputs['Saturation'].default_value = 2.1, .88; q = l[0].from_socket; nt.links.new(q, h.inputs['Color']); nt.links.new(h.outputs[0], b.inputs['Base Color'])
    SITZE = (52, 96, 140, 220, 264, 308)
    for w in SITZE:
        a = rad(w); g = bpy.data.objects.new('Sessel', None); sc.collection.objects.link(g); g.parent = kapsel; g.location = (1.50 * math.sin(a), 1.50 * math.cos(a), .003); g.rotation_euler = (0, 0, math.pi - a + rad(R.uniform(-9, 9) + {52: 128, 140: -132, 96: 14}.get(w, 0)))
        for k, (me, mi, ma) in stuhl.items(): neu('St', me, g)
    # Tisch mit Frühstück
    TZ = .66; dreh('Platte', bogen([(0, TZ), (.56, TZ), (.585, TZ - .012), (.57, TZ - .03), (.5, TZ - .036), (0, TZ - .036)], 3), NUSS); dreh('Fuss', bogen([(.05, TZ - .03), (.045, .3), (.06, .12), (.2, .035), (.3, .02)], 6), MESSING)
    dreh('Laeufer', [(0, TZ + .003), (.40, TZ + .003), (.402, TZ + .0005)], LEINEN)
    tee = modell('tea_set_01'); print('TEE', {k: (tuple(round(v, 3) for v in a), tuple(round(v, 3) for v in b)) for k, (_, a, b) in tee.items()}, flush=True)
    cr, bi, br = modell('croissant'), modell('food_pears_asian_01'), modell('brass_vase_04')
    def setz(teile, namen, x, y, rz=0, s=1, z=TZ + .004):
        T = [v for k, v in teile.items() if not namen or any(n in k for n in namen)]
        if not T: return
        mi = Vector([min(t[1][i] for t in T) for i in range(3)]); ma = Vector([max(t[2][i] for t in T) for i in range(3)]); m = Vector(((mi.x + ma.x) / 2, (mi.y + ma.y) / 2, mi.z))
        g = bpy.data.objects.new('g', None); sc.collection.objects.link(g); g.parent = kapsel; g.location = (x, y, z); g.rotation_euler = (0, 0, rz); g.scale = (s,) * 3
        for me, *_ in T: neu('t', me, g, -m)
    exec(open(HERE + '/tisch.py').read()) if os.path.exists(HERE + '/tisch.py') else None

# ---------- Hülle: Form nach Füllung q (0,3 am Boden … 1 in 25 km), wie in lerche/src/scripts/scene.ts
def huelle(q, U=4.8, NT=44 * 8, NS=200, unten=9.0):
    GORE, RM = 14, 4.4; s0, rb = 1 - q, RM * q ** .9; y = 0; V, F, pr = [], [], None
    for j in range(NS + 1):
        s = j / NS; u = max(0, (s - s0) / q); neck = (.05 + .1 * s) * (1 - u); ri = rb * math.sin(math.pi * u ** 1.25) if u > 0 else 0; r = math.hypot(neck, ri)
        if pr is not None: dr, ds = r - pr, GORE / NS; y += math.sqrt(max(ds * ds * .0025, ds * ds - dr * dr))
        pr = r; fl = ri / (ri + .35)
        for i in range(NT):
            a = 2 * math.pi * i / NT; g = (i % 8) / 8; bauch = 1 + .017 * fl * (math.sin(math.pi * g) - .6) + (1 - fl) * .16 * math.sin(a * 11 + s * 9) * math.sin(a * 5 - s * 14)
            V.append((math.sin(a) * r * bauch * U, math.cos(a) * r * bauch * U, unten + y * U))
    F = [(j * NT + i, j * NT + (i + 1) % NT, (j + 1) * NT + (i + 1) % NT, (j + 1) * NT + i) for j in range(NS) for i in range(NT)]
    me = bpy.data.meshes.new('Huelle'); me.from_pydata(V, [], F); uv = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True; j, i = divmod(p.index, NT)
        for li, (a, b) in zip(p.loop_indices, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): uv.data[li].uv = (a / NT, b / NS)
    me.materials.append(folie()); return neu('Huelle', me)
if A.bild != 'kabine': huelle(A.q)
if A.bild == 'feld': exec(open(HERE + '/feld.py').read())

# ---------- Licht: Panorama aus himmel.c (ohne Sonnenscheibe) + Sonne
w = bpy.data.worlds.new('W'); w.use_nodes = True; sc.world = w; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(A.pano); nt.links.new(en.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1
c = [float(v) for v in A.sonne.split(',')]
if max(c) > .003:
    s = bpy.data.lights.new('Sonne', 'SUN'); s.angle = rad(1.0); m = max(c); s.color = [v / m for v in c]; s.energy = A.esun * m
    d = Vector((math.sin(rad(A.saz)) * math.cos(rad(A.sun)), math.cos(rad(A.saz)) * math.cos(rad(A.sun)), math.sin(rad(A.sun)))); o = neu('Sonne', s); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
cam = neu('Kamera', bpy.data.cameras.new('K'), None, (A.x, A.y, A.z), (rad(90 + A.pitch), 0, rad(-A.yaw))); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 12 / math.tan(rad(A.fov) / 2); cam.data.clip_start = .03; cam.data.clip_end = 5000
fk.setup(sc, A, transparent=True, bounces=10); sc.cycles.transparent_max_bounces = 24
sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw' if False else sc.view_settings.view_transform
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'
sc.render.filepath = A.out; bpy.ops.render.render(write_still=True); print('FERTIG', A.out, flush=True)
