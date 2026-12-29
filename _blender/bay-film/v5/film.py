# film.py: Intro zu Glanzleistung v5. Ein Zug, Kamera steht in der Werkstatt, das muede Auto faehrt herein.
#   ~/bpy/bin/python film.py out=/tmp/film/tel w=216 h=384 spp=10 cam=tel|pc frames=0-213[:8]|3,40,90 [dach=klapp|auf] [ref=1]
# Jedes Bild ist eine reine Funktion seiner Nummer (24 B/s). Das letzte Bild ist das Standbild von garage.py
# (muede=1, dach=auf): alles aus dieser Datei ist dort ausgeblendet. ref=1 rendert zum Vergleich garage.py pur.
import sys, os, math, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
A = dict(out='/tmp/film/x', w='216', h='384', spp='10', cam='tel', frames='0-213', dach='klapp', ref='0', blur='1')
A.update(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
sys.argv = ['garage.py', f"w={A['w']}", f"h={A['h']}", f"spp={A['spp']}", 'muede=1', 'dach=auf']
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import garage as G, verdeck
FPS, N = 24, 214
T_END = (N - 1) / FPS
TEL = A['cam'] == 'tel'

# ---------- Zeitkurven ----------
def cl(x): return min(1., max(0., x))
def ss(a, b, t): u = cl((t - a) / (b - a)); return u * u * (3 - 2 * u)
def s5(a, b, t): u = cl((t - a) / (b - a)); return u ** 3 * (u * (6 * u - 15) + 10)
DICHTE = .004, .013              # Dunst drinnen, draussen
KRATZ = 1.                        # Kratzer der Nahaufnahme
T_STOP = 4.35
TOR_AUF = (-.62, 1.7); TOR_ZU = (4.45, 5.85)
DACH = (4.5, 8.0)               # Dach faltet (nur dach=klapp); die Phasen in verdeck.py bremsen selbst
T_WELLE = (4.6, 5.65)
def tor(t): return (G.DH - .1) * (s5(*TOR_AUF, t) if t < 3 else 1 - s5(*TOR_ZU, t))

# ---------- Fahrt: Hinterachse faehrt die Spur, Vorderraeder lenken (Einspurmodell) ----------
RAD0, RAD = 1.395, .337            # halber Radstand, Rollradius
POS, KURS = Vector((-.35, 2.7)), math.pi / 2 + .38
DS = .01; LEN = 14.
def _kr(s):                        # Kruemmung nach Restweg s: Linksbogen kurz vor dem Halt
    b = lambda a, c: math.sin(math.pi * (s - a) / (c - a)) ** 2 if a < s < c else 0.
    return K1 * b(.0, 3.0)
K1, RUTSCH = .28, .3              # das Tor ist fuer den Endwinkel zu eng: 30 cm seitlicher Versatz ueber 4 m Fahrt
def _spur():
    h = KURS; p = POS - RAD0 * Vector((math.cos(h), math.sin(h))); out = []
    for i in range(int(LEN / DS) + 1):
        out.append((p.x, p.y, h, _kr(i * DS))); h -= _kr(i * DS) * DS; p = p - DS * Vector((math.cos(h), math.sin(h)))
    return np.array(out)
SPUR = _spur()
def _tempo(t):                     # m/s: rollt an, faehrt zuegig herein, bremst weich aus
    if t >= T_STOP: return 0.
    v = .55 + 3.05 * ss(.1, 1.7, t)
    return v * (1 - ss(2.35, T_STOP, t) ** 1.0)
_dt = 1 / 480; _T = np.arange(-.5, T_END + .5, _dt); _V = np.array([_tempo(t) for t in _T]); _S = np.cumsum(_V) * _dt; _S = _S[-1] - _S
def rest(t): return float(np.interp(t, _T, _S))
def lage(t):
    """(x, y, kurs, lenkwinkel, restweg, bremsung, querbeschl.)"""
    s = rest(t); x, y, h, k = (float(np.interp(s / DS, np.arange(len(SPUR)), SPUR[:, i])) for i in range(4)); v = _tempo(t); a = (_tempo(t + .04) - _tempo(t - .04)) / .08
    return x + RAD0 * math.cos(h) - RUTSCH * ss(.2, 4.2, s), y + RAD0 * math.sin(h), h, math.atan(2 * RAD0 * k), s, a, v * v * k
def nicken(t):                     # Karosserie: taucht beim Bremsen ein, federt nach dem Halt einmal nach; gefilterte Beschleunigung
    p = r = 0.
    for i in range(24):
        q = t - i * .025; w = math.exp(-i * .025 / .13) * math.cos(i * .025 * 9.5); _, _, _, _, _, a, qa = lage(q); p += w * a; r += w * qa
    e = 1 - ss(5.6, 6.4, t); return -p * .0011 * e, r * .0016 * e

# ---------- Kamera ----------
# t: (Ort, Blickpunkt, Brennweite, Blende); letzter Punkt kommt aus garage.CAMS
KAM = dict(
    tel=[(0.0, (.66, 7.75, .33), (.30, -1., 1.05), 26, 2.8), (1.3, (.62, 7.1, .37), (.34, -.5, .92), 23, 2.8), (2.45, (.64, 6.9, .45), (.52, 2.2, .76), 21.5, 2.4), (2.95, (.74, 6.85, .52), (.22, 3.5, .68), 19.6, 2.4),
         (3.45, (.92, 6.50, .66), (-.50, 4.40, .60), 18.8, 2.2), (4.0, (.98, 6.22, .80), (-.64, 4.42, .64), 18.8, 2.2), (4.65, (1.06, 6.12, .95), (-.69, 4.40, .68), 18.5, 2.4), (5.75, (2.30, 8.35, 1.74), (-.62, 2.70, .98), 15.6, 6), (6.9, (2.36, 8.42, 1.78), (-.62, 2.70, .98), 15.8, 6)],
    pc=[(0.0, (1.0, 7.5, .33), (.10, -1., 1.04), 42, 2.8), (1.3, (.94, 6.85, .37), (.16, -.5, .98), 39, 2.8), (2.5, (.90, 6.5, .46), (.10, 2.4, .74), 32, 2.4),
        (3.45, (1.02, 6.25, .62), (-.40, 4.30, .64), 29, 2.2), (4.0, (1.02, 5.74, .82), (-.46, 4.28, .66), 30, 2.4), (4.65, (1.10, 5.60, .94), (-.46, 4.20, .70), 30, 2.8), (5.75, (2.25, 7.45, 1.66), (-.50, 2.75, .92), 32.5, 6), (6.9, (2.32, 7.54, 1.70), (-.50, 2.75, .92), 33, 6)])
T_KAM = 8.6
def _spline(T, Y):                 # kubisch, an beiden Enden Tempo 0
    n = len(T); h = np.diff(T); M = np.zeros((n, n)); R = np.zeros((n, Y.shape[1])); d = np.diff(Y, axis=0) / h[:, None]
    M[0, 0] = 2 * h[0]; M[0, 1] = h[0]; R[0] = 6 * d[0]; M[-1, -1] = 2 * h[-1]; M[-1, -2] = h[-1]; R[-1] = -6 * d[-1]
    for i in range(1, n - 1): M[i, i - 1], M[i, i], M[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; R[i] = 6 * (d[i] - d[i - 1])
    m = np.linalg.solve(M, R)
    def f(t):
        t = min(max(t, T[0]), T[-1]); i = min(np.searchsorted(T, t, 'right') - 1, n - 2); a, b, k = T[i + 1] - t, t - T[i], h[i]
        return m[i] * a ** 3 / (6 * k) + m[i + 1] * b ** 3 / (6 * k) + (Y[i] / k - m[i] * k / 6) * a + (Y[i + 1] / k - m[i + 1] * k / 6) * b
    return f
def _kamera():
    p, z, f, sx, sy = G.CAMS[A['cam']]; k = KAM[A['cam']]
    return _spline(np.array([q[0] for q in k] + [T_KAM]), np.array([[*q[1], *q[2], math.log(q[3]), 0, 0] for q in k] + [[*p, *z, math.log(f), sx, sy]], float))
def blende(t):
    k = KAM[A['cam']]; return float(np.exp(np.interp(t, [q[0] for q in k] + [7.6], [math.log(q[4]) for q in k] + [math.log(40)])))

# ---------- Aufbau ----------
class S: pass
def _ahnen(o):
    while o: yield o; o = o.parent
def leer(n, eltern=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(o); o.parent = eltern; o.location = loc; return o

def _asphalt():
    m = G.mat('asphalt', (.012, .0125, .014), .5); nt = m.node_tree; Nn = nt.nodes; L = nt.links; b = Nn['Principled BSDF']; g = Nn.new('ShaderNodeNewGeometry')
    n = Nn.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .75; n.inputs['Detail'].default_value = 5; L.new(g.outputs['Position'], n.inputs['Vector'])
    r = Nn.new('ShaderNodeMapRange'); [r.inputs[k].__setattr__('default_value', v) for k, v in (('From Min', .42), ('From Max', .6), ('To Min', .03), ('To Max', .38))]; L.new(n.outputs['Fac'], r.inputs['Value']); L.new(r.outputs['Result'], b.inputs['Roughness'])
    k = Nn.new('ShaderNodeTexNoise'); k.inputs['Scale'].default_value = 90; L.new(g.outputs['Position'], k.inputs['Vector']); mu = Nn.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(k.outputs['Fac'], mu.inputs[0]); L.new(r.outputs['Result'], mu.inputs[1])
    bu = Nn.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .012; L.new(mu.outputs[0], bu.inputs['Height']); L.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m

def _bokeh(n, loc, r, col, e):
    """unscharfes Licht draussen: Scheibe mit weichem Rand, nur fuer die Kamera und Spiegelungen"""
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; Nn = nt.nodes; L = nt.links; Nn.clear(); o = Nn.new('ShaderNodeOutputMaterial'); em = Nn.new('ShaderNodeEmission'); tr = Nn.new('ShaderNodeBsdfTransparent'); mx = Nn.new('ShaderNodeMixShader')
    tc = Nn.new('ShaderNodeTexCoord'); ln = Nn.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0]); mr = Nn.new('ShaderNodeMapRange'); [mr.inputs[k].__setattr__('default_value', v) for k, v in (('From Min', r), ('From Max', r * .86), ('To Min', 0), ('To Max', .8))]
    L.new(ln.outputs['Value'], mr.inputs['Value']); L.new(mr.outputs['Result'], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs['Surface']); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = e
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=r); q = G.add(n, bm, m, G.tr(*loc) @ G.ro(90, 'X')); q.visible_diffuse = False; q.visible_shadow = False; q.visible_volume_scatter = False; return q

def lackfilm():
    """Feine Kratzer fuer die Nahaufnahme: lange, leicht gebogene Rillen ueber dem Lack von garage.py. Nur im Film; am Ende auf 0 und abgehaengt."""
    S.lack = []; S.kratzer = []; import random; rr = random.Random(11)
    for m in [m for m in bpy.data.materials if m.get('is_paint')]:
        nt = m.node_tree; Nn = nt.nodes; L = nt.links; tc = Nn.new('ShaderNodeTexCoord'); tc.object = S.kar; tausch = []
        b = [n for n in Nn if n.type == 'BSDF_PRINCIPLED'][0]; v0 = b.inputs['Coat Normal'].links[0].from_socket if b.inputs['Coat Normal'].links else None
        wn = Nn.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 5; L.new(tc.outputs['Object'], wn.inputs['Vector']); ws = Nn.new('ShaderNodeVectorMath'); ws.operation = 'MULTIPLY_ADD'; ws.inputs[1].default_value = (.09,) * 3; L.new(wn.outputs['Color'], ws.inputs[0]); L.new(tc.outputs['Object'], ws.inputs[2])
        def saetze(seite):                                # Scharen feiner, leicht gebogener Linien in der Blechebene
            aus = None
            for k in range(5):
                q = Nn.new('ShaderNodeMapping'); q.vector_type = 'TEXTURE'; w = k * math.pi / 5 + rr.uniform(-.25, .25); q.inputs['Rotation'].default_value = (0, w, 0) if seite else (0, 0, w)
                q.inputs['Scale'].default_value = (.4, .9, .0034) if seite else (.4, .0034, .9); q.inputs['Location'].default_value = (k * 1.7, k * .9, 0); L.new(ws.outputs[0], q.inputs['Vector'])
                n = Nn.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 0; L.new(q.outputs[0], n.inputs['Vector']); a = Nn.new('ShaderNodeMapRange'); a.inputs['From Min'].default_value = .66; a.inputs['From Max'].default_value = .8; L.new(n.outputs['Fac'], a.inputs['Value'])
                if aus is None: aus = a.outputs['Result']
                else: x = Nn.new('ShaderNodeMath'); x.operation = 'MAXIMUM'; L.new(aus, x.inputs[0]); L.new(a.outputs['Result'], x.inputs[1]); aus = x.outputs[0]
            return aus
        oben, flanke = saetze(0), saetze(1); g = Nn.new('ShaderNodeNewGeometry'); sz = Nn.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sz.inputs[0]); mr = Nn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .55; mr.inputs['From Max'].default_value = .75; L.new(sz.outputs['Z'], mr.inputs['Value'])
        mi = Nn.new('ShaderNodeMix'); L.new(mr.outputs['Result'], mi.inputs['Factor']); L.new(flanke, mi.inputs['A']); L.new(oben, mi.inputs['B']); summe = mi.outputs['Result']
        bu = Nn.new('ShaderNodeBump'); bu.name = 'KRATZER'; bu.inputs['Distance'].default_value = .00045; bu.inputs['Strength'].default_value = 0; L.new(summe, bu.inputs['Height'])
        if v0: L.new(v0, bu.inputs['Normal'])
        tausch.append((v0, b.inputs['Coat Normal'], bu.outputs['Normal'])); S.kratzer.append(bu)
        S.lack.append((L, tausch))

def aufbau():
    s, c = G.szene(); s.render.fps = FPS; s.frame_start = 0; s.frame_end = N; car = bpy.data.objects['Car']; model = bpy.data.objects['CarModel']; bpy.context.view_layer.update()
    S.s, S.c, S.car, S.model = s, c, car, model; S.neu = []; vorher = set(bpy.data.objects)
    S.lampen = [(o, o.data.energy, o.data.type) for o in bpy.data.objects if o.type == 'LIGHT' and not o.hide_render]
    S.refl = [(n, tuple(n.inputs[0].default_value)) for m in bpy.data.materials if m.name.startswith('reflektor') for n in m.node_tree.nodes if n.type == 'EMISSION']
    # Karosserie federt fuer sich, Raeder bleiben am Boden
    S.kar = leer('Karosserie', car); model.parent = S.kar
    lackfilm()
    # Raeder: Lenkung vorn, Bremssattel lenkt mit
    S.piv = [o for o in bpy.data.objects if o.name.startswith('wheel_pivot')]; S.spin = [o for o in bpy.data.objects if o.name.startswith('wheel_spin')]; S.neig = {o.name: o.rotation_euler.x for o in S.piv}
    S.vorn = [o for o in S.piv if o.location.x > 0]
    I = car.matrix_world.inverted()
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'caliper' in o.name]:
        p = sum((I @ o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8; z = min(S.piv, key=lambda v: (v.location - p).length); mw = o.matrix_world.copy(); o.parent = z; o.matrix_parent_inverse = Matrix(); o.matrix_world = mw
    # Tor: rollt hoch und verschwindet ueber dem Sturz (Schnitt im Material, damit die Bewegungsunschaerfe stimmt)
    S.tor = bpy.data.objects['tor']; S.leiste = bpy.data.objects['torleiste']; S.z0 = S.tor.location.z, S.leiste.location.z; m = S.tor.data.materials[0].copy(); m.name = 'tor_film'; S.torm = (S.tor.data.materials[0], m); nt = m.node_tree; Nn = nt.nodes; L = nt.links
    o = [n for n in Nn if n.type == 'OUTPUT_MATERIAL'][0]; b = Nn['Principled BSDF']; g = Nn.new('ShaderNodeNewGeometry'); sp = Nn.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sp.inputs[0]); gt = Nn.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = G.DH + .02; L.new(sp.outputs['Z'], gt.inputs[0])
    mx = Nn.new('ShaderNodeMixShader'); tp = Nn.new('ShaderNodeBsdfTransparent'); L.new(gt.outputs[0], mx.inputs['Fac']); L.new(b.outputs[0], mx.inputs[1]); L.new(tp.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs['Surface'])
    # Waben: Welle vom Auto nach aussen
    m = bpy.data.materials['wabe']; nt = m.node_tree; Nn = nt.nodes; L = nt.links; S.wabe = m; b = Nn['Principled BSDF']; S.wabe_e = b.inputs['Emission Strength'].default_value; g = Nn.new('ShaderNodeNewGeometry'); d = Nn.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = (-.6, 3.2, G.GH - .09); L.new(g.outputs['Position'], d.inputs[0])
    r = Nn.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0; L.new(d.outputs['Value'], r.inputs['Value']); mu = Nn.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = S.wabe_e; L.new(r.outputs['Result'], mu.inputs[0]); S.wr, S.wm = r, mu
    # Rueckwand des Raums hat nur im Film ein Loch fuer das Tor
    S.kern = bpy.data.objects['kern_v']; F = bpy.data.materials['fuge']; y = G.Y0 - .12; hw = G.DW / 2 + .02
    G.box('fk', (-hw - G.X0, .2, G.GH), ((G.X0 - hw) / 2, y, G.GH / 2), F, 0); G.box('fk', (G.X1 - hw, .2, G.GH), ((G.X1 + hw) / 2, y, G.GH / 2), F, 0); G.box('fk', (2 * hw, .2, G.GH - G.DH), (0, y, (G.GH + G.DH) / 2), F, 0)
    G.box('strasse', (40, 40, .1), (0, G.Y0 - .2 - 20, -.0505), _asphalt(), 0)
    G.box('schwelle', (G.DW, .12, .02), (0, G.Y0 - .2, -.0088), G.mat('alu'), .004)
    # Gasse gegenueber: zwei dunkle Haeuser, dazwischen heller Dunst; Mast mit Lichtkegel, Bordstein, ferne Lichter nie ueber dem Autodach
    dk = G.mat('haus', (.012, .012, .014), .85)
    G.box('haus_r', (9, 3, 3.7), (-7.2, -12.6, 1.85), dk, .02); G.box('haus_r2', (5, 2, 6.2), (-7.4, -13.2, 3.1), dk, .02); G.box('haus_l', (8, 4, 5.2), (6.1, -13.0, 2.6), dk, .02); G.box('sims', (9.2, .3, .14), (-7.2, -11.05, 3.72), dk, .01)
    G.box('bord', (30, .3, .13), (0, -9.4, .06), G.mat('bordstein', (.05, .05, .052), .5), .02); G.box('gehweg', (30, 6, .1), (0, -12.5, .05), G.mat('bordstein'), 0)
    mx, my = -2.35, -9.9; G.box('mast', (.1, .1, 4.3), (mx, my, 2.15), dk, .03); G.box('arm', (.85, .06, .06), (mx + .4, my, 4.28), dk, .02); G.box('leuchte', (.42, .16, .07), (mx + .8, my, 4.25), G.mat('leuchte', (.02,) * 3, .5, em=(1, .72, .42), es=9.), .01)
    S.mast = G.lamp('SPOT', (mx + .8, my, 4.18), (mx + .8, my, 0), 1, .06, deg=66, col=(1, .7, .42), glossy=False)
    for i, (x, yy, z, r, col, e) in enumerate(((-3.3, -10.95, 1.75, .15, (1, .6, .28), 1.5), (-4.0, -10.95, 2.5, .09, (1, .75, .45), .9), (-2.95, -10.95, 2.95, .06, (.6, .82, 1), 1.1), (2.35, -10.9, 1.5, .10, (1, .55, .25), 1.1), (2.6, -10.9, 2.7, .07, (1, .8, .55), .8), (-1.7, -30, 1.4, .20, (1, .18, .1), 1.6), (.9, -34, 1.2, .14, (.8, .9, 1), 1.4), (-.7, -36, 1.6, .11, (1, .6, .3), 1.2))): _bokeh(f'bokeh{i}', (x, yy, z), r, col, e)
    # Nieselregen vor dem Tor: ein hoher Block duenner Tropfen, der als Ganzes faellt
    import random; rr = random.Random(5); bm = bmesh.new()
    for _ in range(5200):
        x, yy, z = rr.uniform(-3.4, 2.6), rr.uniform(-8.5, -1.7), rr.uniform(0, 30); bm.faces.new([bm.verts.new(q) for q in ((x - .0016, yy, z), (x + .0016, yy, z), (x + .0016, yy, z + .05), (x - .0016, yy, z + .05))])
    S.regen = G.add('regen', bm, G.mat('tropfen', (.8, .85, .9), .2, Transmission_Weight=.0)); S.regen.visible_shadow = False; S.regen.visible_volume_scatter = False
    # Scheinwerfer: Ringe und Linsen im Glas, Lichtkegel davor
    ring = G.mat('ring', (.02,) * 3, .5, em=(1, .96, .9), es=1.); lin = G.mat('linse', (.02,) * 3, .5, em=(.93, .97, 1), es=1.); S.sw_m = (ring, lin); lw = lin.node_tree.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; ra = lin.node_tree.nodes.new('ShaderNodeMapRange'); ra.inputs['To Min'].default_value = 1; ra.inputs['To Max'].default_value = .12; lin.node_tree.links.new(lw.outputs['Facing'], ra.inputs['Value']); S.lin = lin.node_tree.nodes.new('ShaderNodeMath'); S.lin.operation = 'MULTIPLY'; lin.node_tree.links.new(ra.outputs[0], S.lin.inputs[0]); lin.node_tree.links.new(S.lin.outputs[0], lin.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']); S.sw = []; S.sw_o = []
    for sg in (-1, 1):
        for x, yy, z, r in ((2.004, .70, .585, .043), (2.072, .592, .595, .038)):
            M = G.tr(x, sg * yy, z) @ G.ro(90, 'Y'); q = G.tube('ring', [(r * math.cos(a * math.pi / 8), r * math.sin(a * math.pi / 8), 0) for a in range(16)], .0045, ring, cyc=True); q.parent = S.kar; q.matrix_local = M; S.sw_o.append(q)
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r * .5); bmesh.ops.scale(bm, vec=(1, 1, .7), verts=bm.verts); q = G.add('linse', bm, lin, smooth=True); q.parent = S.kar; q.matrix_local = M @ G.tr(0, 0, -.022); S.sw_o.append(q)
            G_ = G.lathe('topf', [(r * .5, -.03), (r * .8, -.016), (r * .96, .0)], G.mat('topf', (.012, .012, .014), .35), M); G_.parent = S.kar; G_.matrix_local = M; S.sw_o.append(G_)
        l = bpy.data.lights.new('scheinwerfer', 'SPOT'); l.spot_size = math.radians(70); l.spot_blend = 1; l.shadow_soft_size = .035; l.color = (.93, .97, 1); q = bpy.data.objects.new('scheinwerfer', l); s.collection.objects.link(q); q.parent = S.kar; q.location = (2.24, sg * .64, .585); q.visible_glossy = False
        q.rotation_euler = Vector((1, sg * .035, -.085)).to_track_quat('-Z', 'Y').to_euler(); S.sw.append(q)
    S.drl = bpy.data.materials['material'].node_tree.nodes['Principled BSDF'] if 'material' in bpy.data.materials else None
    if S.drl: S.drl0 = S.drl.inputs['Emission Strength'].default_value
    # Licht: Gegenlicht von der Strasse, Ruecklicht, wandernde Lichtlinie, schwacher Grund
    L_ = G.lamp
    S.gegen = L_('SPOT', (.6, -11.5, 7.6), (.1, -.5, .3), 1, .25, deg=80, col=(.62, .82, 1), glossy=False)
    S.gegen2 = L_('AREA', (-5.4, -5.2, 2.8), (.4, -2.2, .5), 1, 1.2, 1.2, (1, .6, .32), glossy=False)
    S.rot = L_('AREA', (0, 0, 0), (0, 0, 1), 1, 1.3, .1, (1, .02, .015), glossy=False); S.rot.parent = S.kar; S.rot.location = (-2.42, 0, .78); S.rot.rotation_euler = Vector((-1, 0, -.12)).to_track_quat('-Z', 'Y').to_euler()
    S.linie = L_('AREA', (0, 0, 2), (0, 0, 0), 1, 3.4, .07, (.9, .97, 1)); S.linie.visible_camera = False
    nur = bpy.data.collections.new('nur_auto'); [nur.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and car in _ahnen(o)]; S.linie.light_linking.receiver_collection = nur
    S.harte = [L_('SPOT', (0, 0, 2), (0, 0, 0), 1, .012, deg=75, col=c) for c in ((1, .97, .93), (.88, .95, 1))]     # kleine harte Lampen: um ihren Reflex zeigt sich das Kratzernetz
    lk = bpy.data.collections.new('nur_lack'); [lk.objects.link(o) for o in nur.objects if any(m and m.get('is_paint') for m in o.data.materials)]; S.lack_o = list(lk.objects)
    for o in S.harte: o.visible_camera = False; o.light_linking.receiver_collection = lk
    S.mag = L_('AREA', (0, G.Y0 + .1, G.DH + .03), (0, G.Y0 + .035, 0), 1, 3.3, .02, (1, .05, .6), glossy=False)
    # Dunst
    m = bpy.data.materials.new('dunst'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); v = nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Anisotropy'].default_value = .45; v.inputs['Color'].default_value = (.9, .95, 1, 1); nt.links.new(v.outputs[0], o.inputs['Volume']); S.dunst = v
    m2 = m.copy(); S.dunst = (v, [n for n in m2.node_tree.nodes if n.type == 'VOLUME_SCATTER'][0]); yy = G.Y0 - .1
    S.dunst_o = (G.box('dunst', (G.X1 - G.X0 + .06, G.Y1 - yy + .02, G.GH + .02), ((G.X0 + G.X1) / 2, (G.Y1 + yy) / 2, G.GH / 2 - .03), m, 0), G.box('dunst2', (16, 13, 5), (0, yy - 6.54, 2.4), m2, 0))
    S.neu = [o for o in bpy.data.objects if o not in vorher and o.type != 'EMPTY']
    S.kf = _kamera(); S.glanz = _glanzwege(); _bewegung()

def _glanzwege():
    """Wege der harten Lampen rueckwaerts gerechnet: ihr Spiegelbild wandert ueber Kotfluegel und Haube, von der Filmkamera aus gesehen"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); I = S.car.matrix_world.inverted(); V, F = [], []
    for o in S.lack_o: n = len(V); V += [I @ o.matrix_world @ v.co for v in o.data.vertices]; F += [tuple(n + i for i in q.vertices) for q in o.data.polygons]
    B = BVHTree.FromPolygons(V, F); out = []
    for (a, e), y, z, ab in (((1.72, .55), -.80, .74, 1.5), ((1.55, .75), -.42, .88, 1.3)):
        Q = []
        for f in range(N):
            t = min(max(f / FPS, 3.0), 5.6); x0, y0, h, *_ = lage(t); M = Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(h, 4, 'Z'); c = M.inverted() @ Vector(S.kf(t)[:3]); u = ss(3.2, 5.3, t); n = Vector(); p = Vector()
            for i in range(-2, 3):
                for j in range(-2, 3):
                    d = Vector((a + (e - a) * u + i * .035, y, z + j * .025)) - c; tr = B.ray_cast(c, d.normalized())
                    if tr[0] is None: continue
                    m = tr[1] if tr[1].dot(d) < 0 else -tr[1]; n += m; p += tr[0] / 25
            n.normalize(); v = (p - c).normalized(); Q.append((M @ (p + (v - 2 * v.dot(n) * n) * ab), M @ p))
        W = [math.exp(-(i / 5) ** 2) for i in range(-9, 10)]; g = lambda f, k: sum((Q[min(max(f + i - 9, 0), N - 1)][k] * w for i, w in enumerate(W)), Vector()) / sum(W); out.append([(g(f, 0), g(f, 1)) for f in range(N)])
    return out

def _bewegung():
    """alles, was sich bewegt, als Schluesselbilder je Bild: nur so kennt Cycles die Bewegung fuer die Unschaerfe"""
    d = Vector((math.cos(KURS), math.sin(KURS), 0)); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; G.stell_kamera(S.c, A['cam']); R = S.c.rotation_euler.copy()   # Startwert: sonst springt der Winkel am Ende um eine volle Drehung und verwischt das Bild
    for f in range(-1, N + 1):
        t = min(f / FPS, T_END); x, y, h, lk, sr, a, qa = lage(t); S.car.location = (x, y, 0); S.car.rotation_euler = (0, 0, h); p, r = nicken(t); S.kar.rotation_euler = (r, p, 0); key = [(S.car, 'location'), (S.car, 'rotation_euler'), (S.kar, 'rotation_euler')]
        for o in S.vorn: o.rotation_euler = (S.neig[o.name], 0, lk); key.append((o, 'rotation_euler'))
        for o in S.spin: o.rotation_euler = (0, -sr / RAD, 0); key.append((o, 'rotation_euler'))
        S.regen.location.z = -5.5 * t; key.append((S.regen, 'location'))
        z = tor(t); S.tor.location.z = S.z0[0] + z; S.leiste.location.z = S.z0[1] + z; key += [(S.tor, 'location'), (S.leiste, 'location')]
        u = ss(3.1, 5.5, t); q = Vector((-.35, 2.7, 0)) + d * (3.6 - 5.0 * u); S.linie.location = (q.x, q.y, 2.45); S.linie.rotation_euler = (0, 0, KURS - math.pi / 2); key.append((S.linie, 'location'))
        for o, P in zip(S.harte, S.glanz): q, z = P[max(0, min(f, N - 1))]; o.location = q; o.rotation_euler = (z - q).to_track_quat('-Z', 'Y').to_euler(); key += [(o, 'location'), (o, 'rotation_euler')]
        k = S.kf(t); w = Vector(k[3:6]) - Vector(k[:3]); S.c.location = k[:3]; e = w.to_track_quat('-Z', 'Y').to_euler('XYZ', R); R = e; S.c.rotation_euler = e
        if t >= T_KAM: G.stell_kamera(S.c, A['cam'])         # auf den letzten Bildern Bit fuer Bit die Kamera des Standbilds
        key += [(S.c, 'location'), (S.c, 'rotation_euler')]
        for o, q in key: o.keyframe_insert(q, frame=f)

def stelle(f):
    t = f / FPS; s = S.s; ende = f >= N - 1; s.frame_set(f); G.stell_kamera(S.c, A['cam']) if ende else None; cd = S.c.data
    s.render.use_motion_blur = bool(int(A['blur'])) and not ende; s.render.motion_blur_shutter = .5 - .42 * ss(3.4, 3.8, t) * (1 - ss(4.6, 5.0, t))
    if not ende:
        k = S.kf(t); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = math.exp(k[6]); cd.shift_x, cd.shift_y = k[7], k[8]; cd.clip_start = .02
        fb = blende(t); cd.dof.use_dof = fb < 30; cd.dof.aperture_fstop = fb
        x, y, h, *_ = lage(t); nah = Vector((x + 1.95 * math.cos(h) + .7 * math.sin(h), y + 1.95 * math.sin(h) - .7 * math.cos(h), .62)); cd.dof.focus_distance = max(.6, (nah - Vector(k[:3])).dot((Vector(k[3:6]) - Vector(k[:3])).normalized()))
    else: cd.dof.use_dof = False
    for o in S.neu: o.hide_render = ende
    S.kern.hide_render = not ende; S.tor.data.materials[0] = S.torm[0 if tor(t) == 0 and t > 3 else 1]
    # Dach (spaeter: faehrt mit geschlossenem Dach ein, faltet beim Hellwerden)
    verdeck.stellen(1 - cl((t - DACH[0]) / (DACH[1] - DACH[0])) if A['dach'] == 'klapp' else 0.)
    s.cycles.sample_clamp_indirect = 6 if ende else 1.5 + 4.5 * ss(4.7, 6.0, t)
    # Raumlicht: Grundstimmung, dann mit der Welle hoch
    w = s5(T_WELLE[0], T_WELLE[1], t); wa = ss(T_WELLE[0] - .2, T_WELLE[1] + .15, t)
    for o, e, a in S.lampen: g = 0. if o.visible_glossy else .03 if a == 'AREA' else .05; g *= 1 + 7 * ss(2.9, 3.6, t); o.data.energy = e if ende else e * (g + (1 - g) * wa); o.hide_render = False
    k = .5 * ss(2.9, 3.8, t); k += (1 - k) * wa
    for n, c in S.refl: n.inputs[0].default_value = c if ende else (c[0] * k, c[1] * k, c[2] * k, 1)
    L = S.wabe.node_tree.links; b = S.wabe.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    if ende: [L.remove(l) for l in list(b.links)]; b.default_value = S.wabe_e
    else: L.new(S.wm.outputs[0], b); R = -1.2 + 8.2 * ss(T_WELLE[0], T_WELLE[1], t) if t > T_WELLE[0] else -2; S.wr.inputs['From Min'].default_value = R; S.wr.inputs['From Max'].default_value = R + .9
    for L, T in S.lack:
        for a, z, n in T:
            if not ende: L.new(n, z)
            elif a: L.new(a, z)
    for b in S.kratzer: b.inputs['Strength'].default_value = KRATZ * (1 - ss(5.0, 6.4, t))
    # Scheinwerfer
    an = 1 - ss(4.6, 5.1, t); [setattr(o.data, 'energy', (210 + 200 * ss(2.4, 3.0, t) - 250 * ss(3.1, 3.7, t)) * an) for o in S.sw]
    nah = 1 - .93 * ss(3.0, 3.6, t)                              # nah am Auto blendet er sonst
    S.sw_m[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 20 * an * (1 - .9985 * ss(3.0, 3.6, t)); S.lin.inputs[1].default_value = 60 * an * (1 - .997 * ss(3.0, 3.6, t))   # aus der Naehe glimmt er nur, sonst zieht er den Blick vom Lack
    if S.drl: S.drl.inputs['Emission Strength'].default_value = S.drl0 * (1 + 1.2 * an * nah)   # Tagfahrlicht
    S.mast.data.energy = 1300 * (1 - ss(4.4, 5.6, t)); S.gegen.data.energy = 6000 * (1 - ss(4.4, 5.6, t)); S.gegen2.data.energy = 260 * (1 - ss(4.4, 5.6, t))
    S.mag.data.energy = 18 * (1 - ss(5.3, 6.6, t))
    hell = ss(2.9, 3.4, t) * (1 - ss(4.7, 5.4, t))
    for o in S.harte: o.data.energy = 62 * ss(2.9, 3.4, t) * (1 - ss(4.7, 5.5, t))
    S.rot.data.energy = 34 * ss(2.4, 2.6, t) * (1 - ss(4.6, 4.9, t))
    S.linie.data.energy = 70 * ss(2.8, 3.3, t) * (1 - ss(5.0, 6.1, t))
    for v, o, d in zip(S.dunst, S.dunst_o, (DICHTE[0] + .012 * (1 - ss(.5, 2.0, t)) - .0018 * ss(2.0, 2.6, t), DICHTE[1])): v.inputs['Density'].default_value = d * (1 - ss(4.3, 6.3, t)); o.hide_render = ende or t >= 6.3 or (o is S.dunst_o[1] and t > TOR_ZU[1])

def nach(p, f):
    """Lichthof um Scheinwerfer und LED, im letzten Bild 0"""
    from PIL import Image, ImageFilter
    t = f / FPS; g = 1 - ss(5.2, 6.5, t)
    if f >= N - 1 or g <= 0: return
    im = Image.open(p).convert('RGB'); a = np.asarray(im, np.float32) / 255; hl = np.clip((a - .62) / .38, 0, 1) ** 1.5 * a; h = im.height; out = a
    for r, k in ((.008, .35), (.03, .28), (.09, .22)):
        b = np.stack([np.asarray(Image.fromarray(hl[..., i], 'F').filter(ImageFilter.GaussianBlur(r * h)) if False else Image.fromarray((hl[..., i] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * h)), np.float32) / 255 for i in range(3)], -1); out = 1 - (1 - out) * (1 - np.clip(b * k * g * 1.6, 0, 1))
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(p)

def bilder(s):
    out = []
    for q in s.split(','):
        q, _, st = q.partition(':'); a, _, b = q.partition('-'); out += list(range(int(a), int(b or a) + 1, int(st or 1)))
    return [f for f in out if 0 <= f < N]

def main():
    os.makedirs(A['out'], exist_ok=True)
    if A['ref'] == '1':
        s, c = G.szene(); G.stell_kamera(c, A['cam']); s.render.filepath = A['out'] + '/ref.png'; bpy.ops.render.render(write_still=True); return
    aufbau()
    for f in bilder(A['frames']):
        p = f"{A['out']}/f_{f:04d}.png"
        if os.path.exists(p) and os.path.getsize(p) > 500: continue
        t0 = time.time(); stelle(f); S.s.render.filepath = A['out'] + '/_teil.png'; bpy.ops.render.render(write_still=True); nach(S.s.render.filepath, f); os.replace(S.s.render.filepath, p); print(f'FRAME {f} {time.time() - t0:.1f}s', flush=True)
    print('DONE', flush=True)
if __name__ == '__main__': main()
