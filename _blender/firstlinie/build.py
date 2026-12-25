"""Dach im Schnitt (Hollweg Bedachungen, Demo firstlinie): das Dach baut sich Schicht für Schicht auf.

Lauf (Cloud, bpy aus pip):  python build.py [still|frames] [breite höhe samples] [bild]; START/ENDE = Teilstück
LEER=tel|pc: nur die Sparren im Ausschnitt des Films (Schlussbild für ../ziegelnah/schluss.py)
Endgültige Bilder: GitHub Actions «Rendern firstlinie» (.github/workflows/render-firstlinie.yml)
Ziegel: ../ziegelnah/geo.py (dieselbe Form wie im Film, nur neu gebrannt). Schichten treppenförmig abgeschnitten, damit man jede sieht.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../ziegelnah'))
import geo  # noqa: E402
OUT = os.path.join(HERE, 'out')
mode = sys.argv[1] if len(sys.argv) > 1 else 'still'
W, H, SPP = (int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (540, 450, 32)

PITCH = math.radians(40)
BATTEN = 0.34          # Lattabstand = Deckhöhe des Ziegels
ZS = BATTEN / geo.STEP  # Ziegel aus dem Film auf diesen Lattabstand gebracht
TILE_W = geo.COVER * ZS
ROWS, COLS = 10, 7
FRAMES = 168
# Erstes Bild je Schicht (Blender zählt ab 1, die Website ab 0). Jede Schicht liegt fertig, bevor die nächste kommt:
# Text und Preisliste nennen genau das, was gerade entsteht. Dieselben Zahlen: firstlinie/src/scripts/schnitt-daten.ts
S = dict(abriss=0, sparren=3, schalung=16, bremse=32, daemm=46, folie=62, latt=80, ziegel=109, anschluss=150)
AB = {k: v + 2 for k, v in S.items()}
APPEAR = []  # (objekt, startbild, versatz)
FALL = Vector((0, 0.04, 0.32))
rng = np.random.default_rng(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


class NT:
    """Kurzschrift für Materialknoten"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear()
        s.ob = s.n('TexCoord').outputs['Object']; s.r = s.n('ObjectInfo').outputs['Random']; s.w = s.op('MULTIPLY', s.r, 40.)
    def n(s, t, i=None, **p):
        d = s.nt.nodes.new('ShaderNode' + t)
        for k, v in p.items(): setattr(d, k, v)
        for k, v in (i or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, d.inputs[k])
            else: d.inputs[k].default_value = v
        return d
    def op(s, o, a, b=0.): return s.n('Math', {0: a, 1: b}, operation=o).outputs[0]
    def rng(s, v, a, b, c=0., d=1.): return s.n('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b):
        d = s.n('Mix', data_type='RGBA')
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, d.inputs[i])
            else: d.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) else v
        return d.outputs[2]
    def zug(s, sk): return s.n('VectorMath', {0: s.ob, 1: sk}, operation='MULTIPLY').outputs[0]
    def noise(s, f, v=None, det=4., r=.55, dz=0.): return s.n('TexNoise', {'Vector': v or s.ob, 'W': s.op('ADD', s.w, dz), 'Scale': f, 'Detail': det, 'Roughness': r}, noise_dimensions='4D').outputs[0]
    def hsv(s, c, h=.5, sa=1., v=1.): return s.n('HueSaturation', {'Hue': h, 'Saturation': sa, 'Value': v, 'Color': c}).outputs[0]
    def bump(s, h, d, n=None, st=1.):
        i = {'Height': h, 'Distance': d, 'Strength': st}
        if n: i['Normal'] = n
        return s.n('Bump', i).outputs[0]
    def fertig(s, c, rau, n=None, **p):
        i = {'Base Color': c, 'Roughness': rau, **{k.replace('_', ' '): v for k, v in p.items()}}
        if n: i['Normal'] = n
        s.n('OutputMaterial', {0: s.n('BsdfPrincipled', i).outputs[0]}); return s.m


def holz(name, hell, dunkel, laengs, alt=0., aeste=1.):
    """Sägeraues Nadelholz: Jahresringe und Fasern längs (0 = x, 1 = y), Äste, jedes Brett etwas anders. alt: vergraut"""
    t = NT(name); q = (1., .035, 1.) if laengs else (.035, 1., 1.)
    wob = t.n('VectorMath', {0: t.zug(q), 1: t.n('CombineXYZ', {0: t.op('MULTIPLY', t.noise(5, det=2), .02), 2: 0.}).outputs[0]}, operation='ADD').outputs[0]
    ring = t.noise(34, wob, 2, .4); faser = t.noise(330, wob, 4, .65); fein = t.noise(900, t.zug((1., .12, 1.) if laengs else (.12, 1., 1.)), 2)
    c = t.mix(t.rng(ring, .38, .62), dunkel, hell); c = t.mix(t.rng(faser, .52, .70, 0, .55), c, tuple(x * .62 for x in dunkel)); c = t.mix(t.rng(fein, .55, .75, 0, .35), c, tuple(min(1, x * 1.25) for x in hell))
    vo = t.n('TexVoronoi', {'Vector': t.zug((1., .42, 1.) if laengs else (.42, 1., 1.)), 'W': t.w, 'Scale': 7.}, voronoi_dimensions='4D'); ast = t.rng(vo.outputs['Distance'], .115, .06, 0, aeste); hof = t.rng(vo.outputs['Distance'], .24, .08, 0, .5 * aeste)
    c = t.mix(hof, c, dunkel); c = t.mix(ast, c, tuple(x * .34 for x in dunkel))
    if alt: c = t.mix(t.rng(t.noise(3.5, det=5, r=.65), .35, .7, 0, alt), c, (.20, .165, .13)); c = t.mix(t.rng(t.noise(14, det=5, dz=3.), .52, .68, 0, alt * .8), c, (.085, .060, .042))
    c = t.hsv(c, t.rng(t.r, 0, 1, .494, .506), 1., t.rng(t.r, 0, 1, .74, 1.14))
    return t.fertig(c, t.rng(faser, .3, .7, .62, .85), t.bump(fein, .0004, t.bump(faser, .0009)), Specular_IOR_Level=.3)


def ton_neu():
    """Neuer Tonziegel, naturrot: Brennfarbe wandert, feines Korn, matt"""
    t = NT('Ton'); gr = t.noise(7, det=4, r=.6); mi = t.noise(60, det=5, r=.6); fe = t.noise(520, det=3, r=.65); zieh = t.noise(210, t.zug((1., .04, 1.)), 3)
    c = t.mix(t.rng(gr, .3, .7), (.330, .082, .030), (.470, .150, .060)); c = t.mix(t.rng(mi, .45, .72, 0, .45), c, (.235, .062, .030)); c = t.mix(t.rng(fe, .56, .70, 0, .45), c, (.60, .29, .16)); c = t.mix(t.rng(fe, .44, .32, 0, .5), c, (.17, .045, .024))
    c = t.hsv(c, t.rng(t.r, 0, 1, .492, .507), t.rng(t.r, 0, 1, 1.04, .94), t.rng(t.op('FRACT', t.op('MULTIPLY', t.r, 7.7)), 0, 1, .74, 1.14))
    return t.fertig(c, t.rng(fe, .3, .7, .50, .72), t.bump(fe, .0006, t.bump(zieh, .0005, t.bump(mi, .0008))), Specular_IOR_Level=.4)


def alu():
    """Kaschierung der Dämmplatte: gewalkte Alufolie mit Prägung und feinen Knittern"""
    t = NT('Kaschierung'); kn = t.n('TexVoronoi', {'Vector': t.ob, 'Scale': 60.}, feature='F1').outputs['Distance']; we = t.noise(5, det=3, r=.5); fe = t.noise(260, det=2); walz = t.noise(120, t.zug((1., .02, 1.)), 2)
    c = t.mix(t.rng(we, .3, .7), (.63, .635, .64), (.70, .705, .71)); return t.fertig(c, t.rng(walz, .3, .7, .34, .42), t.bump(fe, .0002, t.bump(kn, .0006, t.bump(we, .002), .4)), Metallic=.8)


def schaum():
    """Schnittkante der Hartschaumplatte: blassgelb, feinporig"""
    t = NT('Daemmung'); po = t.noise(420, det=3, r=.7); fl = t.noise(8, det=4); c = t.mix(t.rng(fl, .3, .7), (.66, .50, .20), (.78, .63, .30)); c = t.mix(t.rng(po, .50, .36, 0, .7), c, (.42, .29, .10)); return t.fertig(c, .88, t.bump(po, .0016, t.bump(fl, .003)))


def vlies():
    """Unterdeckbahn: dreilagiges Vlies, Prägepunkte, heller Klebestreifen und Überlappungslinie am unteren Rand"""
    t = NT('Unterdeckbahn'); fa = t.noise(700, det=3, r=.7); fl = t.noise(5, det=4); y = t.n('SeparateXYZ', {0: t.ob}).outputs; pkt = t.n('TexVoronoi', {'Vector': t.ob, 'Scale': 190., 'Randomness': .1}).outputs['Distance']
    c = t.mix(t.rng(fl, .3, .7), (.070, .125, .175), (.100, .165, .220)); c = t.mix(t.rng(fa, .48, .70, 0, .55), c, (.21, .30, .37)); c = t.mix(t.rng(pkt, .30, .18, 0, .35), c, (.045, .085, .125))
    rand = t.op('SUBTRACT', y[1], -.392); st = t.op('MULTIPLY', t.rng(rand, .050, .052), t.rng(rand, .064, .062)); c = t.mix(st, c, (.55, .60, .62)); return t.fertig(c, .78, t.bump(pkt, .0005, t.bump(fa, .0007)), Specular_IOR_Level=.3)


def folie_dampf():
    """Dampfbremse: grünliche, leicht glänzende Folie"""
    t = NT('Dampfbremse'); fa = t.noise(4.5, t.zug((1., .35, 1.)), 3, .45); lang = t.op('ABSOLUTE', t.op('SUBTRACT', fa, .5)); kn = t.noise(26, det=3, r=.5); fl = t.noise(3, det=3)
    c = t.mix(t.rng(fl, .3, .7), (.105, .245, .155), (.135, .290, .190)); c = t.mix(t.rng(lang, .02, .0, 0, .12), c, (.26, .44, .32))
    return t.fertig(c, .30, t.bump(kn, .0012, t.bump(t.rng(lang, 0, .07), .006)), Specular_IOR_Level=.5)


def blech(name, farbe, rau):
    t = NT(name); fl = t.noise(9, det=6, r=.65); fe = t.noise(300, t.zug((.05, 1., 1.)), 2); c = t.mix(t.rng(fl, .3, .7), tuple(x * .78 for x in farbe), farbe); return t.fertig(c, t.rng(fl, .3, .7, rau, rau + .16), t.bump(fe, .0002, t.bump(fl, .0015)), Metallic=.9)


M = {
    'sparren': holz('Sparren', (.400, .235, .120), (.235, .125, .060), 1, alt=.55),
    'neu': holz('Neuholz', (.640, .420, .215), (.440, .245, .105), 1),
    'schalung': holz('Schalung', (.640, .430, .235), (.450, .255, .115), 0, aeste=1.),
    'latte': holz('Latte', (.620, .400, .200), (.420, .230, .100), 1),
    'latte_q': holz('LatteQuer', (.620, .400, .200), (.420, .230, .100), 0),
    'bremse': folie_dampf(), 'daemm': schaum(), 'alu': alu(), 'folie': vlies(), 'ziegel': ton_neu(),
    'zink': blech('Zink', (.60, .63, .66), .30), 'stahl': blech('Stahl', (.55, .54, .52), .28),
}

roof = bpy.data.objects.new('Dach', None)
sc.collection.objects.link(roof)
roof.rotation_euler = Euler((PITCH, 0, 0))  # lokale y = hangaufwärts, z = Normale


def box(name, x0, x1, y0, y1, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = ((x1 - x0), (y1 - y0), (z1 - z0))
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    bpy.ops.object.modifier_add(type='BEVEL')
    o.modifiers[-1].width = min(0.004, (z1 - z0) / 4)
    o.modifiers[-1].segments = 2
    o.parent = roof
    return o


def kommt(o, bild, versatz=FALL): APPEAR.append((o, bild, versatz)); return o


def netz(name, v, f, m, ort=(0, 0, 0), glatt=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f).tolist()); me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), glatt)); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = roof; o.location = ort; return o


def bahn(name, x0, x1, y0, y1, z, m, welle):
    """Folie als feines Netz: liegt satt auf, wirft aber flache Falten und hat keine schnurgerade Kante"""
    a, b = x1 - x0, y1 - y0; nx, ny = int(a / .012), int(b / .012); X, Y = np.meshgrid(np.linspace(-a / 2, a / 2, nx), np.linspace(-b / 2, b / 2, ny), indexing='ij'); P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3); sd = rng.uniform(0, 90)
    h = np.abs(geo.fbm(P * [1, .45, 1] + sd, 3.2, 3, 3)); P[:, 2] = welle * h * np.clip((b / 2 - np.abs(P[:, 1]) - .09) / .10, 0, 1) ** 2; am_rand = np.clip(1 - np.abs(P[:, 0] - a / 2) / .02, 0, 1); P[:, 0] += .004 * geo.fbm(P * [0, 1, 0] + sd, 6, 2, 8) * am_rand
    q = np.arange(nx * ny).reshape(nx, ny); o = netz(name, P, np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), m, ((x0 + x1) / 2, (y0 + y1) / 2, z)); d = o.modifiers.new('d', 'SOLIDIFY'); d.thickness = .0012; return o


def schraube(x, y, z, r=.0055, achse='Z'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=r, depth=.004, location=(x, y, z), rotation=(0, math.pi / 2 if achse == 'X' else 0, 0)); o = bpy.context.active_object; o.name = 'Schraube'; o.data.materials.append(M['stahl']); o.parent = roof; return o


L = 3.46
UEBERSTAND = 0.10       # Ziegel stehen so weit über die Traufe in die Rinne
# Treppe: jede Schicht endet weiter links (x_max), damit alle sichtbar sind
XMAX = {'sparren': 1.45, 'schalung': 1.22, 'bremse': 1.12, 'daemm': 1.0, 'folie': 0.82, 'konter': 0.82, 'latte': 0.62, 'ziegel': 0.4}
X0 = -1.15
for i, x in enumerate([-0.95, -0.2, 0.55, 1.3]):
    box(f'Sparren{i}', x - 0.04, x + 0.04, -0.1, L, -0.023, 0.157, M['sparren'])  # Dachstuhl steht ab Bild 1 (nach dem Abriss)
# Sparren ausbessern: neues Holz seitlich an die morsche Stelle geschraubt
RECHTS = Vector((.34, 0, .06))
for n, (x, ya, yb) in enumerate([(0.59, 1.35, 2.75), (1.34, .50, 1.95)]):
    kommt(box(f'Beiholz{n}', x + .0005, x + .0405, ya, yb, -.012, .150, M['neu']), AB['sparren'] + n * 3, RECHTS)
    for j in range(5):
        kommt(schraube(x + .043, ya + .12 + j * (yb - ya - .24) / 4, .040 if j % 2 else .105, .011, 'X'), AB['sparren'] + n * 3, RECHTS)
# Schalung und Dampfbremse: ohne luftdichte Schicht unter der Dämmung wäre der Aufbau fachlich falsch
SB = 24
for j in range(SB):
    yb = -0.1 + j * (L + 0.1) / SB
    e = float(rng.normal(0, .003))
    kommt(box(f'Schalung{j}', X0, XMAX['schalung'] + e, yb + 0.0025, yb + (L + 0.1) / SB - 0.0025, 0.157, 0.177, M['schalung']), AB['schalung'] + j * 0.34)
for j in range(3):
    yb = -0.1 + j * (L + 0.1) / 3
    kommt(bahn(f'Bremse{j}', X0, XMAX['bremse'], yb, min(L, yb + (L + 0.1) / 3 + 0.08), 0.1785 + j * 0.0016, M['bremse'], .0035), AB['bremse'] + j * 3)
# Dämmplatten (Aufsparren), Platte für Platte von unten, im Verband versetzt
PL = 1.2
for j in range(int(math.ceil((L + 0.1) / PL))):
    y0 = -0.1 + j * PL
    y1 = min(L, y0 + PL)
    xs = -.25 if j % 2 else .1
    for k, (xa, xb) in enumerate([(X0, xs), (xs, XMAX['daemm'])]):
        kommt(box(f'Daemm{j}{k}', xa + 0.0015, xb - 0.0015, y0 + 0.0015, y1 - 0.0015, 0.185, 0.3405, M['daemm']), AB['daemm'] + j * 3 + k * 1.5)
        kommt(box(f'Kasch{j}{k}', xa + 0.001, xb - 0.001, y0 + 0.001, y1 - 0.001, 0.3400, 0.342, M['alu']), AB['daemm'] + j * 3 + k * 1.5)
# Unterdeckbahn in Bahnen von der Traufe nach oben
for j in range(5):
    y0 = -0.1 + j * (L + 0.1) / 5
    kommt(bahn(f'Bahn{j}', X0, XMAX['folie'], y0, min(L + .02, y0 + (L + 0.1) / 5 + 0.08), 0.3435 + j * 0.0016, M['folie'], .003), AB['folie'] + j * 2.5)
for i, x in enumerate([-0.95, -0.2, 0.55]):
    kommt(box(f'Konter{i}', x - 0.025, x + 0.025, -0.1, L, 0.348, 0.378, M['latte']), AB['latt'] + i * 2)
    for j in range(6): kommt(schraube(x, .1 + j * .64, .3785), AB['latt'] + i * 2)
for r in range(ROWS + 1):
    # unterste Latte an der Traufe, jede weitere trägt die Nase einer Ziegelreihe
    y = -0.07 if r == 0 else -UEBERSTAND + (r - 1) * BATTEN + 0.35
    kommt(box(f'Latte{r}', X0, XMAX['latte'] + float(rng.normal(0, .004)), y, y + 0.05, 0.378, 0.408, M['latte_q']), AB['latt'] + 7 + r * 1.4)
    for x in (-.95, -.2, .55): kommt(schraube(x, y + .025, .4085, .0045), AB['latt'] + 7 + r * 1.4)

# Ziegel: Form aus dem Film, neu gebrannt, sechs verschiedene
HUB = .0205 * ZS; NEIG = math.atan(HUB / BATTEN); ZM = []
if not os.environ.get('LEER'):
    for i in range(6):
        z = geo.ziegel(i + 1, .5, neu=True); o = netz(f'Muster{i}', z['v'] * ZS, z['f'], M['ziegel']); ZM.append(o.data); bpy.data.objects.remove(o)
    for r in range(ROWS):
        for c in range(COLS):
            t = bpy.data.objects.new(f'Z{r}_{c}', ZM[int(rng.integers(6))]); sc.collection.objects.link(t); t.parent = roof
            # Kopf hängt auf der Latte, Fuß liegt auf der unteren Reihe (deshalb unten höher): so läuft Wasser ab
            t.rotation_euler = Euler((-NEIG + float(rng.normal(0, .002)), float(rng.normal(0, .004)), float(rng.normal(0, .005))))
            t.location = Vector((X0 + c * TILE_W + float(rng.normal(0, .0012)), -UEBERSTAND + r * BATTEN + float(rng.normal(0, .002)), 0.408 + .0475 + float(rng.normal(0, .0005))))
            kommt(t, AB['ziegel'] + r * 3.4 + c * 0.45)

# Anschlüsse: Rinne an der Traufe, Traufblech, Firstziegel oben
zink = M['zink']
XZ = XMAX['ziegel']
RA = AB['anschluss']
hoch = Vector((0, math.sin(PITCH), math.cos(PITCH)))  # Welt-oben in Dachkoordinaten
vorn = Vector((0, -math.cos(PITCH), math.sin(PITCH)))  # waagrecht vom Haus weg
RY, RZ, R_ = -0.195, 0.375, 0.085
xa, xb = X0 - 0.04, XZ + 0.12


def rinne_schale(name, x0, x1, r, dicke, m, grad=(180, 360)):
    """halbrunde Schale entlang x, oben (Welt) offen"""
    w = np.radians(np.linspace(*grad, 41)); q = np.concatenate([np.stack([np.cos(w), np.sin(w)], 1) * r, np.stack([np.cos(w), np.sin(w)], 1)[::-1] * (r - dicke)]); n = len(q); v = [Vector((x, 0, 0)) + vorn * -a + hoch * b for x in (x0, x1) for a, b in q]
    f = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[i, i + 1, n - 2 - i, n - 1 - i] for i in range(40)] + [[n + n - 1 - i, n + n - 2 - i, n + i + 1, n + i] for i in range(40)]
    o = netz(name, v, f, m, (0, RY, RZ)); o.modifiers.new('k', 'EDGE_SPLIT'); return o


def stange(name, a, b, r, m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=(b - a).length, location=(a + b) / 2, rotation=(b - a).to_track_quat('Z', 'Y').to_euler()); o = bpy.context.active_object; o.name = name; bpy.ops.object.shade_smooth(); o.modifiers.new('k', 'EDGE_SPLIT'); o.data.materials.append(m); o.parent = roof; return o


mitte_ = Vector((0, RY, RZ))
kommt(rinne_schale('Rinne', xa, xb, R_, .003, zink), RA)
for n, x in enumerate((xa, xb)):                     # Rinnenböden: halbrunde Scheiben
    w = np.radians(np.linspace(180, 360, 33)); v = [Vector((d, 0, 0)) + vorn * -math.cos(a) * R_ + hoch * math.sin(a) * R_ for d in (-.0015, .0015) for a in w]; k = 33
    kommt(netz(f'Boden{n}', v, [], zink, (x, RY, RZ)), RA); me = bpy.data.objects[f'Boden{n}'].data; me.clear_geometry(); me.from_pydata(v, [], [list(range(k)), list(range(2 * k - 1, k - 1, -1))] + [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)])
kommt(stange('Wulst', mitte_ + vorn * (R_ + .004) + Vector((xa, 0, 0)), mitte_ + vorn * (R_ + .004) + Vector((xb, 0, 0)), .009, zink), RA)
for x in (-.95, -.2, .35): kommt(rinne_schale(f'Halter{x}', x - .0125, x + .0125, R_ + .005, .004, zink), RA)
kommt(box('Traufblech', X0, XZ + 0.1, -0.2, -0.075, 0.396, 0.3975, zink), RA + 2)
kommt(box('Firstlatte', X0, XMAX['latte'], L - .085, L - .035, .408, .452, M['latte_q']), RA + 3)


def first(i):
    """Firstziegel: halbrunde Schale mit Wulst am weiten Ende, greift über den vorigen"""
    lg = .40; s = np.linspace(0, lg, 60); r = .128 - .018 * s / lg + .011 * np.exp(-((s - .022) / .013) ** 2); w = np.radians(np.linspace(-12, 192, 48)); D = .013; P = []
    for rr in (r, r - D): P.append(np.stack([np.repeat(s[:, None], 48, 1), rr[:, None] * np.cos(w), rr[:, None] * np.sin(w)], -1))
    v = np.concatenate([p.reshape(-1, 3) for p in P]); v += .0008 * geo.fbm(v + i * 3.1, 14, 3, i)[:, None] * [0, 1, 1]; n, k = 60, 48; q = np.arange(n * k).reshape(n, k); u = q + n * k; F = [np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), np.stack([u[:-1, :-1], u[:-1, 1:], u[1:, 1:], u[1:, :-1]], -1).reshape(-1, 4)]
    for a, b in ((q[0], u[0]), (u[-1], q[-1])): F.append(np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1))
    for a, b in ((q[:, 0], u[:, 0]), (u[:, -1], q[:, -1])): F.append(np.stack([b[:-1], b[1:], a[1:], a[:-1]], 1))
    o = netz(f'First{i}', v, np.concatenate(F), M['ziegel'], (X0 - .02 + i * .30, L - .06, .425)); o.modifiers.new('k', 'EDGE_SPLIT'); return o


for i in range(5): kommt(first(i), RA + 4 + i * 1.2, Vector((0, .02, .19)))
if os.environ.get('LEER'):                            # nur Sparren
    for o, *_ in APPEAR: o.hide_render = True
    APPEAR = []

# Animation: jedes Teil fällt kurz auf seinen Platz (entlang der Dachnormale), vorher unsichtbar
def fcurves(o):
    a = o.animation_data.action
    if hasattr(a, 'layers') and a.layers:
        return [fc for st in a.layers[0].strips for cb in st.channelbags for fc in cb.fcurves]
    return a.fcurves

for o, f0, versatz in APPEAR:
    home = o.location.copy()
    o.location = home + versatz
    o.hide_render = True
    o.keyframe_insert('hide_render', frame=f0 - 1)
    o.keyframe_insert('location', frame=f0)
    o.hide_render = False
    o.keyframe_insert('hide_render', frame=f0)
    o.location = home
    o.keyframe_insert('location', frame=f0 + 6)
    for fc in fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'BEZIER'
            k.easing = 'EASE_OUT'

# Boden, Licht, Kamera
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.6))
bo = bpy.data.materials.new('Boden'); bo.use_nodes = True; bo.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.90, .86, .80, 1)
bpy.context.active_object.data.materials.append(bo)
bpy.context.active_object.is_shadow_catcher = True  # transparenter Hintergrund, nur der Schatten bleibt
sun = bpy.data.lights.new('Sonne', 'SUN')
sun.energy = 4.5
sun.angle = math.radians(13)
sun.color = (1, .93, .83)
so = bpy.data.objects.new('Sonne', sun)
so.rotation_euler = Euler((math.radians(62), math.radians(0), math.radians(-35)))
sc.collection.objects.link(so)
w = bpy.data.worlds.new('Welt')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.86, 0.91, 1.0, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
sc.world = w

cam = bpy.data.cameras.new('Kamera')
cam.lens = float(os.environ.get('LENS', 35.5))
co = bpy.data.objects.new('Kamera', cam)
sc.collection.objects.link(co)
co.location = tuple(map(float, os.environ['CAM'].split(','))) if os.environ.get('CAM') else (2.95, -2.6, 1.35)
target = bpy.data.objects.new('Ziel', None)
sc.collection.objects.link(target)
target.location = tuple(map(float, os.environ['TGT'].split(','))) if os.environ.get('TGT') else (-0.06, 1.08, 0.72)
tr = co.constraints.new('TRACK_TO')
tr.target = target
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'
sc.camera = co
if os.environ.get('LEER'):                            # Ausschnitt des Films, siehe BR und MX in ../ziegelnah/schluss.py
    BR, MX, hh = {'tel': (1300, .5, 1300 * 16 / 9), 'pc': (2400, .29, 1350)}[os.environ['LEER']]
    cam.lens = 35.5 * 1440 / BR; cam.sensor_fit = 'HORIZONTAL'; cam.shift_x = (BR / 2 - (MX * BR + 5)) / BR; cam.shift_y = 25 / BR

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 15
sc.frame_start, sc.frame_end = int(os.environ.get('START', 1)), int(os.environ.get('ENDE', FRAMES))  # Teilstücke für parallele Läufe
os.makedirs(OUT, exist_ok=True)
# Für den Regentest: fertiges Dach ohne Ziegel und Firstziegel (Lattung und Unterdeckbahn sichtbar)
if os.environ.get('OHNE_ZIEGEL'):
    for o in sc.objects:
        if o.name.startswith('Z') or o.name.startswith('First') and o.name != 'Firstlatte':
            o.animation_data_clear()  # sonst schaltet die Animation sie wieder ein
            o.hide_render = True
if mode == 'still':
    for f in (int(sys.argv[5]) if len(sys.argv) > 5 else FRAMES,):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f'still_{f:03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
