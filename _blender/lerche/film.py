"""Der ganze Film «Aufstieg» für lerche, ein Prozess, Bild für Bild: himmel.c + Blender + Farbe → PNG.
T = Zeit in «Schritten»: −1…0 spielt beim Öffnen von selbst (teil=auf), 0…8,3 führt der Finger (Stationen siehe STAT), bis 9 Blick in die Sterne (teil=film).
  python3 film.py teil=film out=/tmp/x w=216 h=384 spp=6 frames=0-304:12
Vorher: python3 fetch_assets.py; python3 boden.py; gcc -O3 -march=native -ffast-math -fopenmp himmel.c -o /tmp/himmel -lm; pip install opencv-python-headless OpenEXR"""
import math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, cv2, numpy as np
import filmkit as fk
import compose
A = fk.args(teil='film', out='out', w=216, h=384, spp=6, frames='all', gpu=0, bild='feld', q=.3, dreh=96., innen=1., lampe=1., x=1.2, y=-15.5, pano='', nur=0, dicht=1)
STAT = [0, 1.1, 3.4, 4.5, 5.6, 7.3, 8.3]                       # Stationen der Seite (flight.json → at)
FPS_T, POST = 34 * A.dicht, 22 * A.dicht                      # Bilder je Schritt, Bilder für den Blick nach oben; die Seite braucht dicht=4 (ein Bild je ~9 px Scrollweg, sonst ruckelt es)
ANZAHL = {'auf': 96, 'film': round(8.3 * FPS_T) + 1 + POST}[A.teil]
def zeit(f): return -1 + f / 96 if A.teil == 'auf' else (f / FPS_T if f <= round(8.3 * FPS_T) else 8.3 + .7 * (f - round(8.3 * FPS_T)) / POST)

class Kurve:
    """monotone kubische Kurve (Fritsch-Carlson): keine Überschwinger; log=1 für Größen über Zehnerpotenzen"""
    def __init__(s, pts, log=0):
        s.x = np.array([p[0] for p in pts], float); y = np.array([p[1] for p in pts], float); s.log = log; s.y = np.log(y) if log else y
        h = np.diff(s.x); d = np.diff(s.y) / h; m = np.zeros(len(s.x))
        for i in range(1, len(d)):
            if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        s.h, s.m = h, m
    def __call__(s, x):
        x = min(max(x, s.x[0]), s.x[-1]); i = min(int(np.searchsorted(s.x, x, 'right')) - 1, len(s.h) - 1); t = (x - s.x[i]) / s.h[i]
        v = (2 * t ** 3 - 3 * t * t + 1) * s.y[i] + (t ** 3 - 2 * t * t + t) * s.h[i] * s.m[i] + (3 * t * t - 2 * t ** 3) * s.y[i + 1] + (t ** 3 - t * t) * s.h[i] * s.m[i + 1]
        return float(math.exp(v) if s.log else v)
ALT = Kurve([(-1, 0), (0, 0), (.13, 5), (.27, 42), (.5, 230), (1.1, 1500), (1.235, 1815), (1.36, 1895), (1.48, 2420), (1.6, 2800), (1.79, 2985), (1.95, 3120), (2.25, 3750), (3.4, 5000), (4.5, 11000), (5.6, 18000), (7.3, 22000), (8.3, 25000), (9, 25000)])
#        T      x      y      z     yaw   pitch  fov
KAM = [(-1,    8,    -47,   26,    -9,   33,    56),
       (-.62,  6,    -39,   21,    -8,   19,    57),
       (-.28,  2.8,  -23,   7,     -6,   8,     60),
       (0,     1.2,  -15.5, -.35,  -3,   11,    64),
       (.13,   1.3,  -15.8, -5.0,  -3.5, 27,    64),
       (.27,   2.6,  -18,   -11,   -7,   40,    64),
       (.52,   4.5,  -20,   1.5,   -11,  6,     64),
       (.80,   4,    -16,   8.5,   -12,  -27,   64),
       (1.1,   3,    -13.5, 9.5,   -11,  -41,   64),
       (1.4,   2.4,  -16,   5,     -8,   -8,    64),
       (1.75,  .4,   -36,   9,     -3,   11,    63),
       (2.0,   -2.0, -66,   16,    0,    10,    62),
       (2.2,   -3,   -80,   19,    2,    9,     62),
       (2.46,  -1.8, -36,   9,     2,    3,     62),
       (2.66,  -.7,  -14.5, 3.9,   1.5,  -2,    64),
       (2.84,  .05,  -6.2,  2.2,   .7,   -4,    67),
       (3.00,  .19,  -3.1,  1.75,  .2,   -6,    71),
       (3.10,  .19,  -2.25, 1.74,  0,    -10,   75),
       (3.22,  .10,  -1.55, 1.74,  0,    -21,   79),
       (3.4,   .02,  -1.02, 1.66,  0,    -28,   82),
       (3.75,  .12,  -.62,  1.60,  6,    -18,   80),
       (4.5,   .60,  1.28,  1.50,  22,   -14,   70),
       (5.0,   .30,  .35,   1.55,  10,   -10,   76),
       (5.6,   -.30, -1.22, 1.64,  8,    -15,   84),
       (5.80,  -.05, -1.75, 1.74,  5,    -12,   81),
       (5.98,  .18,  -2.6,  1.74,  2,    -9,    76),
       (6.14,  .4,   -4.6,  1.95,  0,    -6,    71),
       (6.32,  1.0,  -10,   2.0,   -2,   -2,    67),
       (6.6,   3,    -30,   1,     -4,   8,     64),
       (7.3,   7,    -80,   -7,    -5,   19,    64),
       (8.3,   6,    -120,  42,    -3,   2.4,   66),
       (9,     6,    -120,  42,    -3,   46,    66)]
if A.w > A.h: KAM = eval(open(HERE + '/kamera_pc.py').read())
BAHN = [Kurve([(k[0], k[i]) for k in KAM]) for i in range(1, 7)]
lin = lambda *p: Kurve(p)
SONNE = lin((-1, -7), (0, -5.6), (1.1, -3.8), (1.42, -3.1), (1.8, .5), (2.3, 1.7), (3.4, 2.7), (4.5, 6), (5.6, 10), (7.3, 13), (8.3, 14)); SAZ = lin((-1, 7), (0, 7), (2, 13), (3.4, 9), (4.5, -14), (5.6, -30), (7.3, -86), (8.3, -98))
COV = lin((0, -.25), (.45, -.2), (1.0, .88), (4.2, .86), (7.3, .60)); CIR = lin((0, .55), (2, .42)); GROSS = lin((4.0, .35), (7.0, 1.5)); RP = Kurve([(4.5, 2200), (7.6, 480)], 1)
EV = Kurve([(-1, 8), (0, 6.2), (.7, 6.0), (1.1, 7.5), (1.4, 4.0), (1.66, 1.9), (1.9, .95), (2.25, .66), (3.0, .70), (3.4, .76), (4.5, .50), (5.6, .48), (6.1, .34), (7.3, .28), (8.3, .27)], 1)
LAMPE = lin((-1, .62), (0, .62), (3, .8), (5.6, .6), (8.3, .4)); STERN = lin((4.5, 0), (6.5, 1), (9, 1))
CX, CZ = 14.8, -28.8                                         # Ort im Wolkenfeld: hier ist die Decke geschlossen (1,9–2,8 km dicht, durch Probieren gefunden)
def dichte(m):
    T = 288.15 - .0065 * m if m <= 11000 else 216.65 if m <= 20000 else 216.65 + .001 * (m - 20000)
    p = 1013.25 * (1 - .0065 * m / 288.15) ** 5.2559 if m <= 11000 else 226.32 * math.exp(-(m - 11000) / 6341.6) if m <= 20000 else 54.75 * (1 + .001 * (m - 20000) / 216.65) ** -34.163
    return p / 1013.25 * 288.15 / T
fuell = lambda m: min(1, max(.3, (dichte(25000) / dichte(m)) ** .34))

A.lampe = 1.0
vorher = None
exec(open(HERE + '/aerostat.py', encoding='utf-8').read().split("if A.bild != 'kabine'")[0])
alt_ = set(bpy.data.objects); mat_ = set(bpy.data.materials); exec(open(HERE + '/feld.py', encoding='utf-8').read())
FELD = bpy.data.objects.new('Feld', None); sc.collection.objects.link(FELD); FO = [o for o in bpy.data.objects if o not in alt_ and o is not FELD]
for o in FO:
    if o.parent is None: o.parent = FELD
if 1:                                                        # der vordere Scheinwerfermast stünde im Breitbild mitten im Bild und huscht im Hochformat beim Abheben dicht an der Kamera vorbei
    bpy.context.view_layer.update(); VORN = [o for o in FO if o.type == 'MESH' and not o.name.startswith(('Wiese', 'g', 'Nebel') + (() if A.w > A.h else ('t',))) and max(abs(c[0]) for c in o.bound_box) < 6 and o.matrix_world.translation.y < -9]; VORN += [c for o in FO if A.w > A.h and o.type == 'EMPTY' and o.name.split('.')[0] == 'M' and o.location.x > 3 for c in o.children]; print('vorn weg:', [o.name for o in VORN][:12])
    for o in VORN: FO.remove(o); bpy.data.objects.remove(o)
# Feld blendet mit der Höhe in den Boden aus himmel.c über, außen sowieso
wf = []
for m in [m for m in bpy.data.materials if m not in mat_ and m.node_tree]:
    N, L_ = m.node_tree.nodes, m.node_tree.links; o = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].is_linked), None)
    if not o or any(n.type == 'EMISSION' for n in N): continue
    q = o.inputs['Surface'].links[0].from_socket; t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); va = N.new('ShaderNodeValue'); fac = va.outputs[0]
    if m.name.startswith('Wiese'):
        co = N.new('ShaderNodeTexCoord'); ve = N.new('ShaderNodeVectorMath'); ve.operation = 'LENGTH'; L_.new(co.outputs['Object'], ve.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value, mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 330, 1150, 1, 0; L_.new(ve.outputs['Value'], mr.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L_.new(mr.outputs[0], mu.inputs[0]); L_.new(va.outputs[0], mu.inputs[1]); fac = mu.outputs[0]
    L_.new(fac, mx.inputs[0]); L_.new(t.outputs[0], mx.inputs[1]); L_.new(q, mx.inputs[2]); L_.new(mx.outputs[0], o.inputs['Surface']); wf.append(va)
NEBEL = [(o, n, n.inputs['Density'].default_value) for o in FO if o.name.startswith('Nebel') for n in o.data.materials[0].node_tree.nodes if n.type == 'VOLUME_SCATTER']
LICHTER = [o for o in FO if o.type == 'LIGHT' or (o.type == 'MESH' and o.data.materials and any(n.type == 'EMISSION' for n in o.data.materials[0].node_tree.nodes))]
REST = [o for o in FO if o not in LICHTER and not o.name.startswith('Nebel')]

# Flugzeug mit Kondensstreifen, das bei 11 km unter dem Fenster durchzieht
flug = bpy.data.objects.new('Flug', None); sc.collection.objects.link(flug)
JET = fk.material('Jet', (.85, .86, .88), .3, .1); STRICH = bpy.data.materials.new('Streifen'); STRICH.use_nodes = True; nt = STRICH.node_tree; nt.nodes.clear(); n_ = nt.nodes.new
spur = bpy.data.objects.new('Spur', None); sc.collection.objects.link(spur)                 # das Muster steht in der Luft, nicht am Flugzeug
def rech(op, *a, **k):
    n = n_('ShaderNodeMath'); n.operation = op; n.use_clamp = k.get('klemm', False)
    for i, q in enumerate(a):
        if isinstance(q, (int, float)): n.inputs[i].default_value = q
        else: nt.links.new(q, n.inputs[i])
    return n.outputs[0]
def rampe(q, a, b):
    n = n_('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; nt.links.new(q, n.inputs[0]); n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = a, b; return n.outputs[0]
co = n_('ShaderNodeTexCoord'); co.object = spur; se = n_('ShaderNodeSeparateXYZ'); nt.links.new(n_('ShaderNodeUVMap').outputs[0], se.inputs[0]); u_, v_ = se.outputs[0], se.outputs[1]   # u: −1 unten … 1 oben, v = Deckung
def rausch(s, d):
    n = n_('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; nt.links.new(co.outputs['Object'], n.inputs[0]); return n.outputs[0]
bausch, fein, lang = rausch(.085, 3), rausch(.34, 4), rausch(.011, 2)
# Rand: Bauschen verschieben die Kante, feines Rauschen franst sie aus; längs wechselt die Dichte
kante = rech('ADD', rech('POWER', rech('ABSOLUTE', rech('ADD', u_, rech('MULTIPLY', rech('SUBTRACT', bausch, .5), .9))), 1.6), rech('MULTIPLY', rech('SUBTRACT', fein, .5), 1.5))
deck = rech('MULTIPLY', rech('MULTIPLY', rech('SUBTRACT', 1, rampe(kante, .10, .95)), rech('ADD', .5, rech('MULTIPLY', rampe(lang, .35, .65), .5))), v_)
hell = rech('ADD', 1.45, rech('MULTIPLY', rampe(rech('ADD', u_, rech('MULTIPLY', rech('SUBTRACT', bausch, .5), 3.2)), -.9, .8), 1.5))   # Unterseite im eigenen Schatten
tr, em, mx, o_ = (n_('ShaderNode' + x) for x in ('BsdfTransparent', 'Emission', 'MixShader', 'OutputMaterial')); em.inputs[0].default_value = (1, .975, .94, 1); nt.links.new(hell, em.inputs[1])
nt.links.new(deck, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
def streifen(x0):
    """Band zur Kabine gedreht (die liegt rechts oberhalb); Röhren gehen nicht: Strahlen verfangen sich in kilometerlangen Dreiecken und werden schwarz"""
    P = [((i / 90) ** 1.7 * 3200, .8 + 15 * (i / 90) ** .8) for i in range(91)]; V = [(x0 * (1 - min(1, d / 260)) - .34 * q * r, -21 - d, -1.4 + .94 * q * r) for d, r in P for q in (-1, 1)]; me = bpy.data.meshes.new('Streifen'); me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(90)]); u_ = me.uv_layers.new()
    for l in me.loops: i, q = divmod(l.vertex_index, 2); d = P[i][0]; u_.data[l.index].uv = (2 * q - 1, min(1, d / 14) * (.92 - .5 * min(1, d / 1500)))
    me.materials.append(STRICH); neu('Streifen', me, flug)
rumpf = dreh('Rumpf', bogen([(0, -19), (.9, -18.4), (1.7, -16.6), (1.95, -13), (1.95, 8), (1.5, 14), (.5, 19), (0, 19.6)], 4), JET, flug, 24); rumpf.rotation_euler = (rad(90), 0, 0)   # Nase +y
def flaeche(P, d=.28): me = bpy.data.meshes.new('F'); me.from_pydata([(x, y, z + s * d) for s in (-.5, .5) for x, y, z in P], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(JET); return neu('F', me, flug)
for s in (-1, 1):
    flaeche([(s * 1.6, 4.5, -.6), (s * 17.5, -5.2, .9), (s * 17.5, -6.8, .9), (s * 1.6, -3.2, -.6)]); flaeche([(s * .6, -14.4, .7), (s * 6.4, -18, 1.1), (s * 6.4, -19.2, 1.1), (s * .6, -17.8, .7)])
    t = dreh('Triebwerk', [(0, -1.9), (.8, -1.9), (1.05, 0), (1.0, 1.8), (.8, 1.9), (0, 1.5)], JET, flug, 20); t.rotation_euler = (rad(90), 0, 0); t.location = (s * 5.6, 2.8, -1.6)
    streifen(s * 5.6)
me = bpy.data.meshes.new('L'); me.from_pydata([(dx, y, z) for dx in (-.16, .16) for y, z in ((-12.5, 1.6), (-17, 7.2), (-19.2, 7.2), (-18, 1.4))], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)]); me.materials.append(JET); neu('Leitwerk', me, flug)
FLUG = [o for o in bpy.data.objects if o.parent is flug]

# Hülle: Netz einmal, Punkte je Bild
NT, NS, U = 44 * 8, 200, 4.8; H = huelle(1.0); HM = H.data
def form(q):
    s = np.arange(NS + 1) / NS; s0, rb = 1 - q, 4.4 * q ** .9; u = np.clip((s - s0) / q, 0, 1); neck = (.05 + .1 * s) * (1 - u); ri = np.where(u > 0, rb * np.sin(math.pi * u ** 1.25), 0); r = np.hypot(neck, ri); ds = 14 / NS; dr = np.diff(r); y = np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(ds * ds * .0025, ds * ds - dr * dr)))])
    i = np.arange(NT); a = 2 * math.pi * i / NT; g = (i % 8) / 8; fl = (ri / (ri + .35))[:, None]; b = 1 + .017 * fl * (np.sin(math.pi * g) - .6) + (1 - fl) * .16 * np.sin(a * 11 + s[:, None] * 9) * np.sin(a * 5 - s[:, None] * 14); R_ = r[:, None] * b * U
    V = np.stack([np.sin(a) * R_, np.cos(a) * R_, np.repeat((9 + y * U)[:, None], NT, 1)], -1); HM.vertices.foreach_set('co', V.astype('f4').ravel()); HM.update()

LM = [(n, n.inputs[1].default_value) for n in WARM.node_tree.nodes if n.type == 'EMISSION']; LS = [(l, l.energy) for l in bpy.data.lights if l.name.startswith('Strahler')]; LL = [(l, l.energy) for l in bpy.data.lights if l.name.startswith('Decke')]
# Welt: Panorama als Licht; am Feld zusätzlich das gerechnete Bild direkt hinter der Szene, damit der Nebel davor liegt
w_ = bpy.data.worlds.new('W'); w_.use_nodes = True; sc.world = w_; nt = w_.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); TMP = f'/tmp/lf_{os.getpid()}'
en = nt.nodes.new('ShaderNodeTexEnvironment'); nt.links.new(en.outputs[0], bg.inputs[0]); tc = nt.nodes.new('ShaderNodeTexCoord'); bi = nt.nodes.new('ShaderNodeTexImage'); bi.extension = 'EXTEND'; nt.links.new(tc.outputs['Window'], bi.inputs[0]); b2 = nt.nodes.new('ShaderNodeBackground'); nt.links.new(bi.outputs[0], b2.inputs[0]); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); aw = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD'); nt.links.new(mx.outputs[0], aw.inputs[0])
SL = bpy.data.lights.new('Sonne', 'SUN'); SL.angle = rad(1.0); SO = neu('Sonne', SL); SO.rotation_mode = 'QUATERNION'
cam = neu('Kamera', bpy.data.cameras.new('K')); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = .02; cam.data.clip_end = 6000
fk.setup(sc, A, transparent=True, bounces=8); sc.cycles.transparent_max_bounces = 24; fk.bake_modifiers()
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'
LADE = [0]
def lade(knoten, pfad, x):
    """jedes Mal ein neues Bild: reload() reicht nicht, Cycles behält mit persistent_data die alte Textur"""
    LADE[0] += 1; p = f'{pfad[:-4]}_{LADE[0]}.hdr'; cv2.imwrite(p, x[..., ::-1]); alt = knoten.image; knoten.image = bpy.data.images.load(p); knoten.image.colorspace_settings.name = 'Linear Rec.709'
    if alt: q = alt.filepath; bpy.data.images.remove(alt); os.path.exists(q) and os.remove(q)

def bild(f, ziel):
    T = zeit(f); m = ALT(T); x, y, z, yaw, pitch, fov = (k(T) for k in BAHN); s = SONNE(T); az = SAZ(T); W_, H_ = A.w, A.h
    hoch = max(.004, (m + z + (1.5 if T < .7 else 0)) / 1000)
    PW = 1024 if 1.7 < T < 3.1 or T > 5.85 else 512               # von außen spiegelt sich die Welt in den Scheiben
    ab = math.sqrt(x * x + y * y + z * z) / 1000; nah = 1.3 < m / 1000 < 3.3
    hk = [f'{k}={v:.5f}' for k, v in dict(sun=s, saz=az, cov=COV(T), cir=CIR(T), gross=GROSS(T), rp=RP(T), stern=STERN(T), cx=CX + x / 1000, cz=CZ + y / 1000, t=T * 3, boden=2 if T < 2 else 0, bx=x, bz=y - 500 * (m / 1500) ** .8).items()]
    son = subprocess.run([compose.BIN, TMP + '.raw', f'w={W_}', f'h={H_}', 'ss=2', f'alt={hoch}', f'yaw={yaw}', f'pitch={pitch}', f'fov={fov}', *hk] + ([f'nah={ab}'] if nah else []), check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run([compose.BIN, TMP + 'p.raw', f'w={PW}', f'h={PW // 2}', 'ss=1', 'pano=1', 'scheibe=0', f'alt={hoch}', *hk], check=True, capture_output=True)
    lade(en, TMP + '.hdr', np.roll(np.fromfile(TMP + 'p.raw', 'f4').reshape(PW // 2, PW, 3), -PW // 4, 1))
    him = np.fromfile(TMP + '.raw', 'f4').reshape(H_, W_, 3)
    c = [float(v) for v in son.split(',')]; mc = max(c); SL.energy = 20 * mc * (fk.ease((m - 2620) / 330) if m > 1700 else 1); SL.color = [v / mc for v in c] if mc > 0 else (1, 1, 1); SO.hide_render = mc < .003
    d = Vector((math.sin(rad(az)) * math.cos(rad(s)), math.cos(rad(az)) * math.cos(rad(s)), math.sin(rad(s)))); SO.rotation_quaternion = d.to_track_quat('Z', 'Y')
    cam.location = (x, y, z); cam.rotation_euler = (rad(90 + pitch), 0, rad(-yaw)); cam.data.lens = 12 / math.tan(rad(fov) / 2)
    form(fuell(m)); kapsel.rotation_euler = (0, 0, rad(96)); H.hide_render = 3.06 < T < 5.93
    fe = 1 - fk.ease((m - 45) / 330); feld = m < 375
    FY = 500 * (m / 1500) ** .8; FELD.location = (0, FY, -m)      # Wind: das Startfeld bleibt vorn unter uns, dahinter die Vorstadt
    for v in wf: v.outputs[0].default_value = fe
    for o in REST: o.hide_render = not feld
    for o, n, de in NEBEL: n.inputs['Density'].default_value = de * fe ** 2; o.hide_render = fe < .1
    for o in LICHTER: o.hide_render = m > 1900
    la = LAMPE(T)
    for n, e in LM: n.inputs[1].default_value = e * la
    for l, e in LL: l.energy = e * la
    for l, e in LS: l.energy = e * (1 - fk.ease(m / 7))
    pc = A.w > A.h; da = (3.45 if pc else 3.85) < T < 6.6                                          # Flugzeug kommt links außerhalb des Bildes, zieht bei T 4,5 vorbei, rechts hinaus; der Streifen bleibt stehen und sinkt unter uns weg
    for o in FLUG: o.hide_render = not da
    u = (440 if pc else 340) * (T - 4.5); z_ = -50 + 60 * max(0, 4.5 - T) - 110 * max(0, T - 4.6) ** 1.15; flug.location = (80 + .990 * u, 247 - .139 * u, z_); flug.rotation_euler = (0, 0, rad(-98)); spur.location = (80, 247, z_); spur.rotation_euler = (0, 0, rad(-98))
    # innen ganz entspiegelt: Lichtring und Pfosten lägen sonst als Kratzer auf dem Himmel; beim Hinausfliegen (Scheibe bei T 5,96) wächst der Spiegel erst draußen und bleibt weich, sonst sehen die gespiegelten Wolken wie Schmutz aus
    SPIEGEL.outputs[0].default_value = 1 - fk.ease((T - 2.86) / .22) if T < 5.97 else fk.ease((T - 5.97) / .6); GLANZ.default_value = 0 if T < 4 else .22 * (1 - fk.ease((T - 6.3) / .4))
    voll = not nah                                               # Himmel gleich mitrendern: über die Deckung würde Glas und Nebel rauschen
    sc.render.film_transparent = not voll; mx.inputs[0].default_value = 0
    if voll:
        if not mx.inputs[0].is_linked: nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
        lade(bi, TMP + 'b.hdr', him)
    else:
        for l in list(mx.inputs[0].links): nt.links.remove(l)
    sc.render.filepath = TMP + '.exr'; bpy.ops.render.render(write_still=True); fg, a = compose.exr(TMP + '.exr')
    if voll:                                                     # wo nichts davor ist, den ungefilterten Himmel nehmen (Wolkendetail)
        ab_ = np.abs(fg - him).max(-1) / (him.max(-1) + .004); g_ = cv2.GaussianBlur((cv2.dilate(ab_, np.ones((5, 5))) < .10).astype('f4'), (0, 0), 1.2)[..., None]; m_ = cv2.erode((ab_ < .24).astype('f4'), np.ones((3, 3)))
        if T > 5.7 and not feld:                                     # zwei Scheiben tönen den Himmel um rund 10 %: genau an der Schwelle, das gab Flecken. Darum Himmel mal weich gezeichnete Tönung statt entweder/oder
            k_ = lambda b: cv2.GaussianBlur(b, (0, 0), max(1.5, W_ / 160)); r_ = np.clip((fg + 1e-4) / (him + 1e-4), .7, 1.4) * m_[..., None]; n_ = k_(m_)[..., None]; him = him * (k_(r_) / np.maximum(n_, 1e-3)); g_ = cv2.GaussianBlur((cv2.dilate(ab_, np.ones((5, 5))) < .24).astype('f4'), (0, 0), 1.2)[..., None]
        x_ = fg if feld else fg * (1 - g_) + him * g_
    elif nah:
        a = cv2.bilateralFilter(a.astype("f4").squeeze(), 7, .45, 2.5)[..., None]   # Hülle ist durchscheinend: die Deckung kommt ungefiltert und punktiert
        n4 = cv2.resize(np.fromfile(TMP + '.raw.nah', 'f4').reshape(H_ // 4, W_ // 4, 4), (W_, H_), interpolation=cv2.INTER_CUBIC); x_ = him * (1 - a) + fg * n4[..., 3:4] + n4[..., :3] * a
    else: x_ = fg + him * (1 - a)
    cv2.imwrite(ziel, compose.ton(x_, EV(T))[..., ::-1])

os.makedirs(A.out, exist_ok=True); import time; todo = [f for f in fk.pick(A.frames, ANZAHL) if not os.path.exists(f'{A.out}/{f:04d}.png')]; t0 = time.time()
for n, f in enumerate(todo, 1):
    bild(f, f'{A.out}/{f:04d}.part.png'); os.replace(f'{A.out}/{f:04d}.part.png', f'{A.out}/{f:04d}.png'); per = (time.time() - t0) / n
    print(f'FRAME {n}/{len(todo)}  #{f}  T={zeit(f):.2f}  {per:.1f} s/kadr  ostalos {per * (len(todo) - n) / 60:.0f} min', flush=True)
print('DONE', A.out, flush=True)
