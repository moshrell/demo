"""Film «Sturm» für den ersten Bildschirm von firstlinie (Hollweg Bedachungen).
Luftbild Dorf im Gewitterlicht → Kamera sinkt zum Haus → der Sturm reißt alte Ziegel und Latten ab → es bleiben genau die vier Sparren,
mit denen «Dach im Schnitt» auf der Website beginnt (gleiche Kamera, gleiche Balken wie ../firstlinie/build.py).
  python3 fetch_assets.py
  python3 build.py out=/tmp/x w=270 h=480 spp=8 frames=0-149:12            # Film
  python3 build.py teil=leer out=/tmp/y w=270 h=480 spp=16 frames=100-118  # nur die Sparren, transparent
cam=tel Hochformat 9:16, cam=pc Querformat 16:9 (Haus links, rechts Platz für Text).
Danach schnitt.py: Regen, überblendet Welt → Seitenfarbe, setzt das MP4 zusammen."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Euler, Matrix, Vector, noise
import filmkit as fk

HERE = os.path.dirname(os.path.abspath(__file__))
AS = os.path.join(HERE, 'assets')
A = fk.args(out='out', w=270, h=480, spp=8, frames='all', gpu=0, teil='film', blur=1, cam='tel')
TOTAL = 140
ANKUNFT = 118                   # ab hier steht die Kamera
sc = fk.reset(seed=11)
R = random.Random(11)
PITCH = math.radians(40)
L, BATTEN, TW = 3.46, 0.34, 0.26
G = -2.75                       # Gelände
XL, XR = -5.45, 1.34            # Dach links / rechts (rechts endet mit dem vierten Sparren)
hell = lambda c, k: tuple(min(1, v * k) for v in c)

# ---------- Materialien
def nodes(m):
    nt = m.node_tree
    return nt, next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

def holz(name, hell_, dunkel, achse, rough=.75):
    """wie in firstlinie/build.py, damit die Balken am Schnitt identisch sind"""
    m = fk.material(name, hell_, rough); nt, b = nodes(m)
    co = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = achse
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1; no.inputs['Detail'].default_value = 5; no.inputs['Distortion'].default_value = .6
    ra = nt.nodes.new('ShaderNodeValToRGB'); e = ra.color_ramp.elements
    e[0].position, e[1].position = .32, .68; e[0].color, e[1].color = (*dunkel, 1), (*hell_, 1)
    nt.links.new(co.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], no.inputs['Vector'])
    nt.links.new(no.outputs['Fac'], ra.inputs['Fac']); nt.links.new(ra.outputs['Color'], b.inputs['Base Color'])
    return m

def foto(name, tex, meter, tint=(1, 1, 1), gross=0.0, box=True, bump=.6):
    """Fototextur in Weltmaß; gross = großflächige Farbwolken gegen sichtbare Wiederholung"""
    m = fk.material(name, (1, 1, 1), .85); nt, b = nodes(m); N, K = nt.nodes, nt.links
    co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / meter,) * 3
    K.new(co.outputs['Object'], mp.inputs['Vector'])
    def bild(s, farbe):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{AS}/{tex}_{s}.jpg')
        if not farbe: t.image.colorspace_settings.name = 'Non-Color'
        if box: t.projection = 'BOX'; t.projection_blend = .1
        K.new(mp.outputs['Vector'], t.inputs['Vector']); return t.outputs['Color']
    mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1
    K.new(bild('diff', 1), mu.inputs[6]); mu.inputs[7].default_value = (*tint, 1); aus = mu.outputs[2]
    if gross:
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = gross; no.inputs['Detail'].default_value = 5
        ra = N.new('ShaderNodeValToRGB'); e = ra.color_ramp.elements
        e[0].position, e[1].position = .35, .68; e[0].color, e[1].color = (.62, .78, .5, 1), (1.25, 1.12, .8, 1)
        K.new(co.outputs['Object'], no.inputs['Vector']); K.new(no.outputs['Fac'], ra.inputs['Fac'])
        m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1
        K.new(aus, m2.inputs[6]); K.new(ra.outputs['Color'], m2.inputs[7]); aus = m2.outputs[2]
    K.new(aus, b.inputs['Base Color']); K.new(bild('rough', 0), b.inputs['Roughness'])
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .02
    K.new(bild('nor', 0), bu.inputs['Height']); K.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m

def altton(name, a, b_, moos):
    """alter Ziegel: Farbe je Ziegel gestreut, Moos in Weltflecken und an der Unterkante"""
    m = fk.material(name, a, .38); nt, b = nodes(m); N, K = nt.nodes, nt.links            # regennass
    oi = N.new('ShaderNodeObjectInfo'); ra = N.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = (*a, 1), (*b_, 1)
    K.new(oi.outputs['Random'], ra.inputs['Fac'])
    ge = N.new('ShaderNodeNewGeometry'); n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.3; n1.inputs['Detail'].default_value = 9; n1.inputs['Roughness'].default_value = .72
    K.new(ge.outputs['Position'], n1.inputs['Vector'])
    r2 = N.new('ShaderNodeMapRange'); r2.inputs['From Min'].default_value, r2.inputs['From Max'].default_value = .52, .66; r2.inputs['To Max'].default_value = moos
    K.new(n1.outputs['Fac'], r2.inputs['Value'])
    mi = N.new('ShaderNodeMix'); mi.data_type = 'RGBA'; K.new(r2.outputs['Result'], mi.inputs[0]); K.new(ra.outputs['Color'], mi.inputs[6]); mi.inputs[7].default_value = (.10, .115, .035, 1)
    co = N.new('ShaderNodeTexCoord'); n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 26; n2.inputs['Detail'].default_value = 6; K.new(co.outputs['Object'], n2.inputs['Vector'])
    r3 = N.new('ShaderNodeMapRange'); r3.inputs['To Min'].default_value, r3.inputs['To Max'].default_value = .45, 1.5; K.new(n2.outputs['Fac'], r3.inputs['Value'])
    hs = N.new('ShaderNodeHueSaturation'); K.new(mi.outputs[2], hs.inputs['Color']); K.new(r3.outputs['Result'], hs.inputs['Value']); K.new(hs.outputs['Color'], b.inputs['Base Color'])
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .008; K.new(n2.outputs['Fac'], bu.inputs['Height']); K.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m

SPARREN = holz('Sparren', (.60, .40, .23), (.42, .25, .13), (26, 1.2, 26))
roof = bpy.data.objects.new('Dach', None); sc.collection.objects.link(roof); roof.rotation_euler = Euler((PITCH, 0, 0))

def balken(name, x0, x1, y0, y1, z0, z1, m, parent=roof, bev=.004):
    return fk.box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bev, parent)

for i, x in enumerate([-.95, -.2, .55, 1.3]):
    balken(f'Sparren{i}', x - .04, x + .04, -.1, L, -.023, .157, SPARREN)

# ---------- Kamera: Endstellung = firstlinie (1440×1200, 35,5 mm, Ausschnitt X 65..1365, Y 25..1125) auf Hochformat erweitert
END, ZIEL = Vector((2.95, -2.6, 1.35)), Vector((-.06, 1.08, .72))
cam = bpy.data.objects.new('Kamera', bpy.data.cameras.new('Kamera')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
# Breite des Bildes in Website-Punkten und wo darin der Ausschnitt der Schichtbilder sitzt (Mitte, Anteil der Breite)
BR, MX = (1300, .5) if A.cam == 'tel' else (2400, .29)
cam.data.lens = 35.5 * 1440 / BR; cam.data.shift_x = -5 / BR + (.5 - MX); cam.data.shift_y = 25 / BR
cam.data.clip_end = 3000

def kamera(f):
    t = min(1, max(0, f / ANKUNFT)); s = t * t * t * (t * (6 * t - 15) + 10) * .55 + (1 - (1 - t) ** 3) * .45   # sofort Bewegung, weiche Landung
    d1 = END - ZIEL; a1, h1 = math.atan2(d1.y, d1.x), d1.z; r1 = math.hypot(d1.x, d1.y)
    a = math.radians(-112) * (1 - s) + a1 * s
    r = math.exp(math.log(31) * (1 - s) + math.log(r1) * s)
    h = 15 * (1 - s) ** 1.7 + h1 * (1 - (1 - s) ** 1.7) + 1.2 * math.sin(math.pi * s) * (1 - s)
    ziel = Vector((-2.2, 3.0, -.5)) * (1 - s) + ZIEL * s
    p = ziel + Vector((r * math.cos(a), r * math.sin(a), h))
    q = (ziel - p).to_track_quat('-Z', 'Y')
    return (END, (ZIEL - END).to_track_quat('-Z', 'Y')) if t >= 1 else (p, q)

cam.rotation_mode = 'QUATERNION'
flieger = []        # (Objekt, Startbild, Art)

if A.teil == 'leer':
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -.6)); p = bpy.context.active_object
    p.data.materials.append(fk.material('Boden', (.90, .86, .80), .9)); p.is_shadow_catcher = True
    s = bpy.data.lights.new('Sonne', 'SUN'); s.energy = 4.5; s.angle = math.radians(24)
    so = bpy.data.objects.new('Sonne', s); so.rotation_euler = Euler((math.radians(62), 0, math.radians(-35))); sc.collection.objects.link(so)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.95, .92, .87, 1); bg.inputs[1].default_value = .35
else:
    exec(open(os.path.join(HERE, 'dorf.py'), encoding='utf-8').read())

fk.setup(sc, A, transparent=A.teil == 'leer', bounces=6)
if A.teil != 'leer':
    sc.view_settings.exposure = BELICHTUNG
    dunst()
fk.bake_modifiers(); fk.check_images()
sc.render.use_motion_blur = bool(A.blur) and A.teil != 'leer'
sc.render.motion_blur_shutter = .45

HEIM = [(o, o.matrix_basis.copy(), f0, art, random.Random(i * 7 + 3)) for i, (o, f0, art) in enumerate(flieger)]
WURF = [(r.uniform(-.8, .8), r.uniform(.6, 1.6), r.uniform(.8, 1.35), Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized(), r.uniform(2.5, 6)) for *_, r in HEIM]

def flug(i, f):
    """Lage eines Teils zum Bild f: ruckelt, hebt ab, wird vom Wind über den First getragen"""
    o, heim, f0, art, _ = HEIM[i]; vx, vy, vz, ax, w = WURF[i]
    t = (f - f0) / 30 * 1.35
    if t <= -.25: return heim, True
    if t < 0:
        return Matrix.Translation((0, 0, .02 * (t / .25 + 1) ** 2)) @ heim, True
    if art == 'rinne':                                      # fällt vor dem Haus auf den Rasen und bleibt liegen
        tb = min(t, .74); welt = Vector((0, -.9 * tb, max(-2.72, -4.9 * tb * tb)))
        weg = Euler((-PITCH, 0, 0)).to_matrix() @ welt
        return Matrix.Translation(weg + heim.to_translation()) @ heim.to_3x3().to_4x4() @ Matrix.Rotation(.1 * math.sin(tb / .74 * math.pi), 4, 'Y'), True
    k = {'ziegel': 1, 'latte': .8}[art]
    # in Dachkoordinaten: z = von der Dachfläche weg, y = hangaufwärts
    weg = Vector((vx * t * (.4 + 1.2 * t) + 1.5 * t * t, vy * 2.6 * t * t * k, .02 + (1.0 * t + 3.4 * t * t) * vz * k))
    lage = Matrix.Translation(weg + heim.to_translation()) @ Matrix.Rotation(w * k * t * min(1, t * 2.2), 4, ax) @ heim.to_3x3().to_4x4()
    return lage, t < 2.6

def pose(f):
    if A.teil != 'leer': wind(f)
    def setze(g):
        cam.location, cam.rotation_quaternion = kamera(g)
        for i, (o, heim, f0, art, _) in enumerate(HEIM):
            if g >= f0 - 9:
                m, da = flug(i, g); o.matrix_basis = m; o.hide_render = not da
            else: o.matrix_basis = heim; o.hide_render = False
    if not sc.render.use_motion_blur: setze(f); return
    aktiv = [cam] + [h[0] for h in HEIM if f - 62 <= h[2] <= f + 10]
    for o in [cam] + [h[0] for h in HEIM]:
        if o.animation_data: o.animation_data_clear()
    for g in (f - .5, f + .5):
        setze(g)
        for o in aktiv:
            o.keyframe_insert('location', frame=g); o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=g)
    for o in aktiv:
        for fc in fk.fcurves(o):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sc.frame_set(f)

for h in HEIM: h[0].rotation_mode = 'QUATERNION'
fk.render(sc, A, TOTAL, pose)
