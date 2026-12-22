# Wird von build.py ausgeführt: Haus, Dorf, Bäume, Himmel, Dunst.
BELICHTUNG = -.05
WOLKEN = -201
HOLZALT = holz('HolzAlt', (.34, .25, .17), (.17, .115, .075), (1.6, 30, 30))
HOLZALT2 = holz('HolzAlt2', (.40, .29, .19), (.22, .15, .09), (26, 1.2, 26))
def rasen(name, a, b_, furchen=0):
    m = fk.material(name, a, .28 if name == 'Asphalt' else .95); nt, b = nodes(m); N, K = nt.nodes, nt.links
    co = N.new('ShaderNodeTexCoord'); f1, f2 = N.new('ShaderNodeTexNoise'), N.new('ShaderNodeTexNoise')
    f1.inputs['Scale'].default_value = .11; f1.inputs['Detail'].default_value = 8; f2.inputs['Scale'].default_value = 9; f2.inputs['Detail'].default_value = 8
    for q in (f1, f2): K.new(co.outputs['Object'], q.inputs['Vector'])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .55; K.new(f2.outputs['Fac'], ad.inputs[0])
    ha = N.new('ShaderNodeMath'); ha.operation = 'MULTIPLY'; ha.inputs[1].default_value = .5; K.new(f1.outputs['Fac'], ha.inputs[0]); K.new(ha.outputs[0], ad.inputs[2]); aus = ad.outputs[0]
    if furchen:
        wa = N.new('ShaderNodeTexWave'); wa.inputs['Scale'].default_value = .35; K.new(co.outputs['Object'], wa.inputs['Vector'])
        a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY_ADD'; a2.inputs[1].default_value = .16; K.new(wa.outputs['Fac'], a2.inputs[0]); K.new(aus, a2.inputs[2]); aus = a2.outputs[0]
    ra = N.new('ShaderNodeValToRGB'); e = ra.color_ramp.elements; e[0].position, e[1].position = .36, .68; e[0].color, e[1].color = (*a, 1), (*b_, 1)
    K.new(aus, ra.inputs['Fac']); K.new(ra.outputs['Color'], b.inputs['Base Color'])
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .6; bu.inputs['Distance'].default_value = .05; K.new(f2.outputs['Fac'], bu.inputs['Height']); K.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m
KLINKER = foto('Klinker', 'red_brick', 1.6, (.92, .80, .74))
TEER = rasen('Asphalt', (.085, .083, .082), (.13, .125, .12))
WIESE = rasen('Wiese', (.038, .072, .014), (.115, .15, .032))
KIES = foto('Kies', 'gravel_floor_02', 1.6, (1, .95, .88), box=False)
PUTZ = fk.material('Putz', (.78, .74, .66), .9)
WEISS = fk.material('Weiss', (.82, .81, .78), .45)
GLAS = fk.material('Glas', (.02, .025, .03), .04, Specular_IOR_Level=.9)
ZINK = fk.material('Zink', (.45, .46, .47), .42, .8)
TUER = fk.material('Tuer', (.05, .12, .10), .4)
DUNKEL = fk.material('Innen', (.10, .075, .055), .95)
ALT = altton('AltTon', (.20, .085, .050), (.115, .066, .050), .85)
ROT = altton('RotTon', (.36, .115, .055), (.24, .085, .05), .25)
GRAU = altton('GrauTon', (.060, .060, .066), (.095, .09, .09), .3)

# ---------- Ziegelform (dieselbe wie auf der Website)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'ziegel.glb'))
quelle = bpy.context.selected_objects[0]; zm = quelle.data
for o in list(bpy.context.selected_objects): bpy.data.objects.remove(o)
def ziegelnetz(m):
    me = zm.copy(); me.materials.clear(); me.materials.append(m); return me
Z_ALT = ziegelnetz(ALT)
ZROT = Euler((math.radians(-94), 0, 0))
ZH = .444 - .221                      # Lattung liegt hier direkt auf den Sparren (altes Dach ohne Dämmung)

hinten = bpy.data.objects.new('DachHinten', None); sc.collection.objects.link(hinten)
hinten.location = (0, 2 * L * math.cos(PITCH), 0); hinten.rotation_euler = Euler((PITCH, 0, math.pi))

def neu(name, me, parent, loc, rot=None):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = parent; o.location = loc
    if rot: o.rotation_euler = rot
    return o

# ---------- unser Haus
x = 1.3 - .75 * 4
while x > XL: balken('Sp', x - .04, x + .04, -.1, L, -.023, .157, HOLZALT2); x -= .75
x = -1.3
while x < -XL: balken('SpH', x - .04, x + .04, -.1, L, -.023, .157, HOLZALT2, hinten); x += .75
SP = int((XR - XL) / TW)
for r in range(10):
    for c in range(SP):
        xx = XR - .13 - c * TW
        o = neu(f'Z{r}_{c}', Z_ALT, roof, (xx, -.1 + r * BATTEN, ZH), ZROT)
        # Welle vom First nach unten und von rechts nach links, mit Unruhe
        flieger.append((o, 27 + (9 - r) * 1.9 + c * 1.0 + R.uniform(-4, 4), 'ziegel'))
        neu('ZH', Z_ALT, hinten, (-xx, -.1 + r * BATTEN, ZH), ZROT)
for r in range(11):
    y = -.07 if r == 0 else -.1 + (r - 1) * BATTEN + .35
    n = 3
    for k in range(n):
        a, b = XL + (XR - XL) * k / n, XL + (XR - XL) * (k + 1) / n
        o = balken(f'Latte{r}{k}', a + .004, b - .004, y, y + .05, .157, .187, HOLZALT)
        flieger.append((o, 62 + (10 - r) * 1.5 + (n - 1 - k) * 3 + R.uniform(-2, 2), 'latte'))
    balken('LatteH', -XR, -XL, y, y + .05, .157, .187, HOLZALT, hinten)
import bmesh
T = 2 * L * math.cos(PITCH)            # Haustiefe Traufe bis Traufe
def kappe(xf, m, l=.36):
    bm = bmesh.new(); n = 24; P = []                        # hohle Halbschale, oben rund
    for xx, ra in ((-l / 2, .165), (l / 2, .150)): P.append([bm.verts.new((xx, ra * math.cos(math.pi * (1.14 * k_ / n - .07)), ra * math.sin(math.pi * (1.14 * k_ / n - .07)))) for k_ in range(n + 1)])
    for k_ in range(n): bm.faces.new((P[0][k_], P[0][k_ + 1], P[1][k_ + 1], P[1][k_]))
    me = bpy.data.meshes.new('K'); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o = neu('First', me, None, (xf, T / 2, T / 2 * math.tan(PITCH) + .19)); o.modifiers.new('s', 'SOLIDIFY').thickness = .016; return o
i = 0; x = XL + .17
while x < XR - .1:
    flieger.append((kappe(x, ALT), 24 + (XR - x) * 3.6 + R.uniform(-2, 2), 'ziegel')); x += .32
def rinne(a, b, parent):
    bm = bmesh.new(); n = 20; P = []
    for xx in (a, b): P.append([bm.verts.new((xx, .075 * math.cos(math.pi + math.pi * j / n), .075 * math.sin(math.pi + math.pi * j / n))) for j in range(n + 1)])
    for j in range(n): bm.faces.new((P[0][j], P[0][j + 1], P[1][j + 1], P[1][j]))
    me = bpy.data.meshes.new('Rinne'); bm.to_mesh(me); bm.free(); me.materials.append(ZINK)
    for p in me.polygons: p.use_smooth = True
    o = neu('Rinne', me, parent, (0, -.17, .1), Euler((-PITCH, 0, 0))); o.modifiers.new('s', 'SOLIDIFY').thickness = .006; return o
flieger.append((rinne(XL - .05, XR + .05, roof), 70, 'rinne')); rinne(-XR - .05, -XL + .05, hinten)

WY0, WY1, WX0, WX1 = .30, T - .30, XL + .22, XR - .10
WH = WY0 * math.tan(PITCH) - .035      # Wandhöhe unter den Sparren
def wand(p0, u, breite, z0, z1, oeffn, m, dicke=.26):
    """Wand aus Feldern um Öffnungen (x, z, b, h); u = Richtung, Außenseite rechts davon. Dazu Fenster/Tür mit Laibung."""
    n = Vector((u.y, -u.x, 0)); rz = math.atan2(u.y, u.x)
    def q(a, b, c, d, tief, dick, mat, bev=0):
        o = fk.box('W', (b - a, dick, d - c), p0 + u * (a + b) / 2 + Vector((0, 0, (c + d) / 2)) - n * (tief + dick / 2), mat, bev); o.rotation_euler = (0, 0, rz); return o
    xs = sorted({0, breite, *[o[0] for o in oeffn], *[o[0] + o[2] for o in oeffn]}); zs = sorted({z0, z1, *[o[1] for o in oeffn], *[o[1] + o[3] for o in oeffn]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(o[0] <= (a + b) / 2 <= o[0] + o[2] and o[1] <= (c + d) / 2 <= o[1] + o[3] for o in oeffn): q(a, b, c, d, 0, dicke, m)
    for ox, oz, b, h, *art in oeffn:
        if art: q(ox, ox + b, oz, oz + h, .10, .06, TUER, .004); q(ox + b * .3, ox + b * .7, oz + h * .55, oz + h * .88, .09, .02, GLAS); q(ox - .15, ox + b + .15, oz - .16, oz, -.5, .7, PUTZ, .01); continue
        q(ox, ox + b, oz, oz + h, .15, .02, GLAS); r_ = .065
        for nr, f_ in enumerate(((0, r_, 0, h), (b - r_, b, 0, h), (0, b, 0, r_), (0, b, h - r_, h), (b / 2 - .04, b / 2 + .04, 0, h), (0, b, h * .68, h * .68 + .035))):
            q(ox + f_[0], ox + f_[1], oz + f_[2], oz + f_[3], .09 - .003 * nr, .08, WEISS, .004)
        q(ox - .05, ox + b + .05, oz - .05, oz + .012, -.05, .24, PUTZ, .006)
def haus(m):
    B, Ti = WX1 - WX0, WY1 - WY0
    wand(Vector((WX0, WY0, 0)), Vector((1, 0, 0)), B, G, WH, [(.7, G + .95, 1.15, 1.3), (2.55, G + .16, 1.0, 2.1, 1), (4.35, G + .95, 1.35, 1.3)], m)
    wand(Vector((WX1, WY1, 0)), Vector((-1, 0, 0)), B, G, WH, [(1, G + .95, 1.15, 1.3), (4, G + .95, 1.15, 1.3)], m)
    wand(Vector((WX1 + .004, WY0 - .004, 0)), Vector((0, 1, 0)), Ti, G, WH, [(.7, G + .95, 1.1, 1.3), (2.75, G + .95, 1.1, 1.3)], m)
    wand(Vector((WX0 - .004, WY1 + .004, 0)), Vector((0, -1, 0)), Ti, G, WH, [(1.6, G + .95, 1.3, 1.3)], m)
    for xa, xb, s in ((WX1 - .26, WX1 + .004, 1), (WX0 - .004, WX0 + .26, -1)):   # Giebeldreiecke
        h = T / 2 * math.tan(PITCH) - .035
        v = [(xx, y, z) for xx in (xa, xb) for y, z in ((WY0, WH), (WY1, WH), (T / 2, h))]
        me = bpy.data.meshes.new('G'); me.from_pydata(v, [], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]); me.materials.append(m); neu('Giebel', me, None, (0, 0, 0))
        xg = xb + .01 if s > 0 else xa - .01
        for dy, dz, hh, mm, d in ((.42, .55, 0, WEISS, .04), (.34, .47, 0, GLAS, .055)): fk.box('GF', (d, dy * 2, dz * 2), (xg, T / 2, WH + .95), mm, .004)
        fk.box('GF', (.06, .05, .95), (xg, T / 2, WH + .95), WEISS)
vor = set(sc.objects); haus(KLINKER)
fk.box('Decke', (WX1 - WX0 - .4, WY1 - WY0 - .4, .1), ((WX0 + WX1) / 2, T / 2, -.16), HOLZALT2)
for j in range(9): fk.box('Kehl', (.07, T * .5, .14), (1.3 - .75 * j + .075, T / 2, 1.28), HOLZALT2, .004) if j > 3 else None
fk.box('Pfette', (WX1 - WX0, .12, .16), ((WX0 + WX1) / 2, T / 2, T / 2 * math.tan(PITCH) - .2), HOLZALT2, .004)
def schornstein(loc):
    fk.box('Schornstein', (.55, .55, 2.0), loc, KLINKER); fk.box('Kopf', (.68, .68, .08), loc + Vector((0, 0, 1.03)), PUTZ, .01); fk.box('Rohr', (.24, .24, .2), loc + Vector((0, 0, 1.15)), ALT)
schornstein(Vector((-3.6, T / 2 + .75, 2.0)))
for s, par in ((XR + .015, roof), (XL - .015, roof), (-XR - .015, hinten), (-XL + .015, hinten)):   # Ortgangbretter
    o = balken('Ortgang', s - .012, s + .012, -.12, L + .05, -.03, .24, WEISS, par)
    if par is roof: flieger.append((o, 64 if s > 0 else 80, 'latte'))
fk.box('Fallrohr', (.08, .08, 2.6), (XL + .12, .22, G + 1.4), ZINK, .02)

# ---------- Nachbarhäuser: Sammlungen mit ganzem Dach, als Instanzen verteilt
def nachbar(name, dach, wandm):
    c = bpy.data.collections.new(name); alt = set(sc.objects); netz = ziegelnetz(dach)
    haus(wandm); schornstein(Vector((-1.8, T / 2 + .7, 2.0)))
    for par, si in ((roof, 1), (hinten, -1)):
        balken('Unterdach', min(si * XL, si * XR), max(si * XL, si * XR), -.1, L, .12, .15, DUNKEL, par, 0)
        for r in range(10):
            for k in range(SP): neu('n', netz, par, (si * (XR - .13 - k * TW), -.1 + r * BATTEN, ZH), ZROT)
        for s in (XR + .015, XL - .015): balken('O', si * s - .012, si * s + .012, -.12, L + .05, -.03, .24, WEISS, par, 0)
        rinne(min(si * XL, si * XR), max(si * XL, si * XR), par)
    xx = XL + .17
    while xx < XR: kappe(xx, dach); xx += .32
    bpy.context.view_layer.update()
    # zu einem Netz je Haus zusammenfassen: Weltlage einbacken
    for o in set(sc.objects) - alt:
        w_ = o.matrix_world.copy(); o.parent = None; o.matrix_world = w_
        sc.collection.objects.unlink(o); c.objects.link(o)
    return c
NB = [nachbar('NRot', ROT, KLINKER), nachbar('NGrau', GRAU, PUTZ), nachbar('NRot2', ROT, PUTZ)]
def instanz(c, loc, rz=0, s=1, name='I'):
    o = bpy.data.objects.new(name, None); o.instance_type = 'COLLECTION'; o.instance_collection = c
    o.location, o.rotation_euler, o.scale = loc, (0, 0, rz), (s,) * 3 if not isinstance(s, tuple) else s
    sc.collection.objects.link(o); return o
haeuser = []
def nh(px, py, rz, s=1.12, c=None):
    c = c or R.choice(NB); m = Vector(((XL + XR) / 2, T / 2, 0)); m.rotate(Euler((0, 0, rz)))
    instanz(c, (px - m.x * s, py - m.y * s, G - G * s), rz, s); haeuser.append((px, py))
STR_Y = -9.5                            # Straße entlang x
for k in range(-6, 7):
    px = -2 + k * 15.5
    if k: nh(px + R.uniform(-1.5, 1.5), 3 + R.uniform(-1, 1.5), R.choice([0, 0, math.pi / 2]) + R.uniform(-.04, .04))
    nh(px + 6 + R.uniform(-2, 2), -21 + R.uniform(-1.5, 1.5), math.pi + R.choice([0, math.pi / 2]) + R.uniform(-.05, .05))
    if k % 4 != 1: nh(px + 3 + R.uniform(-2, 2), 33 + R.uniform(-2, 2), R.choice([0, math.pi / 2]) + R.uniform(-.1, .1))
    if k % 3: nh(px + R.uniform(-3, 3), 56 + R.uniform(-3, 3), R.uniform(-.3, .3) + R.choice([0, math.pi / 2]))
# ---------- Gelände
def flaeche(name, pts, z, m):
    me = bpy.data.meshes.new(name); me.from_pydata([(a, b, 0) for a, b in pts], [], [tuple(range(len(pts)))]); me.materials.append(m); return neu(name, me, None, (0, 0, z))
def gelaende():
    n = 150; V, F = [], []
    for j in range(n + 1):
        for i_ in range(n + 1):
            a, b = -900 + 1800 * i_ / n, -300 + 1800 * j / n
            d = max(0, (b - 190) / 420); h = 62 * fk.ease(d) * (.55 + .6 * noise.noise(Vector((a * .0042, b * .003, 3)))) if d else 0
            V.append((a, b, h))
    F = [(j * (n + 1) + i_, j * (n + 1) + i_ + 1, (j + 1) * (n + 1) + i_ + 1, (j + 1) * (n + 1) + i_) for j in range(n) for i_ in range(n)]
    me = bpy.data.meshes.new('Gelaende'); me.from_pydata(V, [], F); me.materials.append(WIESE)
    for p in me.polygons: p.use_smooth = True
    neu('Gelaende', me, None, (0, 0, G)); return lambda a, b: G + (62 * fk.ease(max(0, (b - 190) / 420)) * (.55 + .6 * noise.noise(Vector((a * .0042, b * .003, 3)))) if b > 190 else 0)
hoehe = gelaende()
flaeche('Strasse', [(-300, STR_Y - 2.6), (300, STR_Y - 2.6), (300, STR_Y + 2.6), (-300, STR_Y + 2.6)], G + .02, TEER)
for s in (-1, 1): fk.box('Bord', (600, .14, .12), (0, STR_Y + s * 2.68, G + .03), PUTZ); flaeche('Gehweg', [(-300, STR_Y + s * 3.4 - .7), (300, STR_Y + s * 3.4 - .7), (300, STR_Y + s * 3.4 + .7), (-300, STR_Y + s * 3.4 + .7)], G + .05, KIES)
flaeche('Strasse2', [(-300, 19), (300, 19), (300, 22.5), (-300, 22.5)], G + .02, TEER)
flaeche('Weg', [(-2.75, STR_Y + 4), (-1.55, STR_Y + 4), (-1.55, .3), (-2.75, .3)], G + .03, KIES)
flaeche('Einfahrt', [(2.6, STR_Y + 4), (5.4, STR_Y + 4), (5.4, 6), (2.6, 6)], G + .03, KIES)
FELD = [rasen(f'Feld{i_}', a_, b_, 1) for i_, (a_, b_) in enumerate([((.34, .25, .07), (.46, .34, .11)), ((.05, .11, .02), (.09, .17, .03)), ((.17, .10, .05), (.24, .15, .08))])]
for i_, (a, b, w_, d_) in enumerate([(-170, 78, 130, 100), (-30, 80, 95, 108), (75, 78, 150, 95), (-300, 60, 120, 120), (235, 70, 120, 110)]):
    flaeche('Feld', [(a, b), (a + w_, b + 6), (a + w_ - 8, b + d_), (a + 5, b + d_ - 4)], G + .05, FELD[i_ % 3])

# ---------- Pflanzen
def pflanzen(n):
    alt = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/{n}/{n}.gltf'); bpy.context.view_layer.update(); aus = []
    for o in [o for o in bpy.data.objects if o not in alt]:
        if o.type == 'MESH':
            c = bpy.data.collections.new(o.name); w_ = o.matrix_world.copy(); w_.translation = (0, 0, w_.translation.z); o.parent = None; o.matrix_world = w_
            for k in list(o.users_collection): k.objects.unlink(o)
            c.objects.link(o); aus.append((c, o.dimensions.z))
    return aus
BAUM, TANNE, BUSCH, GRAS = (pflanzen(n) for n in ('island_tree_01', 'fir_sapling_medium', 'searsia_burchellii', 'grass_medium_01'))
def gruen(g, val, sat, hue=.5):
    for m in {s.material for c, _ in g for o in c.objects for s in o.material_slots if s.material}:
        nt, b = nodes(m); l = b.inputs['Base Color'].links
        if l:
            h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value, h.inputs['Saturation'].default_value, h.inputs['Hue'].default_value = val, sat, hue
            q = l[0].from_socket; nt.links.new(q, h.inputs['Color']); nt.links.new(h.outputs['Color'], b.inputs['Base Color'])
gruen(BAUM, 1.7, 1.1, .515); gruen(TANNE, 1.5, 1.05); gruen(BUSCH, 2.6, 1.25, .53); gruen(GRAS, 2.4, 1.1, .5)
print('PFLANZEN', [[round(h, 2) for _, h in g] for g in (BAUM, TANNE, BUSCH, GRAS)], flush=True)
biegsam = []
def pflanze(g, a, b, h, z=None):
    c, h0 = R.choice(g); s = h / max(h0, .01); o = instanz(c, (a, b, hoehe(a, b) if z is None else z), R.uniform(0, 6.28), (s * R.uniform(.9, 1.15), s * R.uniform(.9, 1.15), s))
    if h > .8 and math.hypot(a, b) < 75: biegsam.append((o, a * .22 + b * .13, o.rotation_euler.z, .19 if g is BAUM else .11))
frei = lambda a, b, r=6.0: all(math.hypot(a - x_, b - y_) > r for x_, y_ in haeuser + [(-2, 2.6)]) and not (STR_Y - 4.5 < b < STR_Y + 4.5) and not (18 < b < 23.5)
sicht = lambda a, b: math.hypot(a - 1, b + 8) > 9      # Flugweg der Kamera frei halten
n = 0
while n < 150:
    a, b = R.uniform(-105, 105), R.uniform(-45, 74)
    if frei(a, b) and sicht(a, b) and not (-14 < a < 6 and -20 < b < 10): pflanze(BAUM if R.random() < .72 else TANNE, a, b, R.uniform(4.5, 9)); n += 1
for a, b, h in ((-10.5, 9.5, 7.5), (-6, 13, 8.5), (3.5, 14, 7), (-13, -2, 5.5)): pflanze(BAUM, a, b, h)
for k in range(26): pflanze(BUSCH, -9.6 + R.uniform(-.2, .2), -5 + k * .55, R.uniform(1.1, 1.6), G)
for k in range(20): pflanze(BUSCH, -9.4 + k * .6 if k < 11 else -1.1 + (k - 11) * .42, -5.2 + R.uniform(-.1, .1), R.uniform(.9, 1.15), G)
for k in range(26): pflanze(BUSCH, -9 + k * .62, 11 + R.uniform(-.2, .2), R.uniform(1.3, 1.9), G)
n = 0
while n < 1500:                          # Wald am Hang und Baumreihen an den Feldern
    a, b = R.uniform(-420, 420), 186 + 330 * R.random() ** 1.5
    if noise.noise(Vector((a * .008, b * .01, 0))) > -.28: pflanze(TANNE if R.random() < .6 else BAUM, a, b, R.uniform(8, 15)); n += 1
for k in range(90): pflanze(BAUM, R.uniform(-260, 260), R.choice([76, 184]) + R.uniform(-2, 2), R.uniform(5, 9))
n = 0
while n < 15000:                          # Halme nur dort, wo die Kamera nah kommt
    a, b = R.gauss(-1, 5.5), R.gauss(-1, 5)
    if -9 < a < 8 and STR_Y + 4.3 < b < 11 and not (XL - .1 < a < XR + .1 and .1 < b < T) and not (-2.85 < a < -1.45 and b < .4) and not (2.5 < a < 5.5 and b < 6.1): pflanze(GRAS, a, b, R.uniform(.09, .2), G); n += 1

# ---------- Himmel: Sonne streift von links (Azimut −165°, Höhe 26°), auf der Website steht sie 40° weiter vorn; die Überblendung gleicht das aus
w = bpy.data.worlds.new('Himmel'); w.use_nodes = True; sc.world = w; nt = w.node_tree
bg = next(n_ for n_ in nt.nodes if n_.type == 'BACKGROUND')
co = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(10.9 + 165)); en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(f'{AS}/himmel.hdr')
nt.links.new(co.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], en.inputs['Vector']); kl = nt.nodes.new('ShaderNodeMix'); kl.data_type = 'RGBA'; kl.blend_type = 'MULTIPLY'; kl.inputs[0].default_value = 1; kl.inputs[7].default_value = (.72, .86, 1.25, 1); nt.links.new(en.outputs['Color'], kl.inputs[6]); nt.links.new(kl.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = .5
# Wolkenschatten: eine Lücke in den Wolken lässt die Sonne auf unser Haus, das Dorf liegt fleckig im Schatten
qs = Euler((math.radians(64), 0, math.radians(-75))).to_quaternion(); mitte = Vector((-1.5, 0, -1)); V, F = [], []; z_ = 7.0
for i in range(-70, 71):
    for j in range(-70, 71):
        a, b = i * z_, j * z_; d = math.hypot(a * .8, b * 1.7)
        if d < 17 or noise.noise(Vector((a * .021, b * .034, 5.3))) > .13: continue
        k = len(V); V += [(a, b, 0), (a + z_, b, 0), (a + z_, b + z_, 0), (a, b + z_, 0)]; F.append((k, k + 1, k + 2, k + 3))
me = bpy.data.meshes.new('Wolkenschatten'); me.from_pydata(V, [], F); me.materials.append(DUNKEL); ws = neu('Wolkenschatten', me, None, mitte + qs @ Vector((-z_ / 2, -z_ / 2, 420)), qs.to_euler())
ws.visible_camera = ws.visible_diffuse = ws.visible_glossy = ws.visible_transmission = False
s_ = bpy.data.lights.new('Sonne', 'SUN'); s_.energy = 9.5; s_.angle = math.radians(1.2); s_.color = (1, .74, .46)
so = bpy.data.objects.new('Sonne', s_); so.rotation_euler = Euler((math.radians(64), 0, math.radians(-75))); sc.collection.objects.link(so)

# Kamera sieht einen Himmel mit Wolken, zum Horizont in Dunst übergehend; das Licht kommt weiter vom ersten Himmel
DUNST = (.30, .27, .42, 1)            # Gewitterdunst: violett statt grau
N, K = nt.nodes, nt.links
e2 = N.new('ShaderNodeTexEnvironment'); e2.image = bpy.data.images.load(f'{AS}/wolken.hdr')
m2 = N.new('ShaderNodeMapping'); m2.inputs['Rotation'].default_value = (0, 0, math.radians(WOLKEN)); K.new(co.outputs['Generated'], m2.inputs['Vector']); K.new(m2.outputs['Vector'], e2.inputs['Vector'])
se = N.new('ShaderNodeSeparateXYZ'); K.new(co.outputs['Generated'], se.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -.02, .13; K.new(se.outputs['Z'], mr.inputs['Value'])
# Helligkeit der Wolken neu eingefärbt: Schatten tief indigo, Mitte violettblau, Lücken golden. Gewitter ohne Grau
bw = N.new('ShaderNodeRGBToBW'); K.new(e2.outputs['Color'], bw.inputs[0])
lg = N.new('ShaderNodeMath'); lg.operation = 'LOGARITHM'; lg.inputs[1].default_value = 2; K.new(bw.outputs[0], lg.inputs[0])
m4 = N.new('ShaderNodeMapRange'); m4.inputs['From Min'].default_value, m4.inputs['From Max'].default_value = -.75, 2.3; K.new(lg.outputs[0], m4.inputs['Value'])
gr = N.new('ShaderNodeValToRGB'); e = gr.color_ramp.elements; e[0].position, e[0].color = 0, (.045, .055, .125, 1); e[1].position, e[1].color = 1, (1.9, 1.15, .62, 1)
for po, fa in ((.28, (.085, .092, .185, 1)), (.52, (.26, .23, .40, 1)), (.74, (.80, .55, .50, 1))): q = e.new(po); q.color = fa
K.new(m4.outputs[0], gr.inputs['Fac'])
hm = N.new('ShaderNodeMix'); hm.data_type = 'RGBA'; hm.inputs[6].default_value = DUNST; K.new(mr.outputs[0], hm.inputs[0]); K.new(gr.outputs[0], hm.inputs[7])
b2 = N.new('ShaderNodeBackground'); K.new(hm.outputs[2], b2.inputs['Color'])
lp, ms = N.new('ShaderNodeLightPath'), N.new('ShaderNodeMixShader'); aus_ = next(n_ for n_ in N if n_.type == 'OUTPUT_WORLD')
K.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); K.new(bg.outputs[0], ms.inputs[1]); K.new(b2.outputs[0], ms.inputs[2]); K.new(ms.outputs[0], aus_.inputs['Surface'])

def dunst():
    """Morgendunst als Teil jedes Materials nach Entfernung: saubere Kanten, kein teures Volumen, keine Säume"""
    for m in bpy.data.materials:
        if not m.node_tree: continue
        N, K = m.node_tree.nodes, m.node_tree.links
        o = next((n_ for n_ in N if n_.type == 'OUTPUT_MATERIAL' and n_.inputs['Surface'].is_linked), None)
        if not o: continue
        alt = o.inputs['Surface'].links[0].from_socket
        cd, lp = N.new('ShaderNodeCameraData'), N.new('ShaderNodeLightPath')
        mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value, mr.inputs['To Max'].default_value = -20, 640, .92
        K.new(cd.outputs['View Distance'], mr.inputs['Value'])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; K.new(mr.outputs[0], mu.inputs[0]); K.new(lp.outputs['Is Camera Ray'], mu.inputs[1])
        m.cycles.emission_sampling = 'NONE'                 # sonst hält Cycles jedes Blatt für eine Lampe: 5× langsamer
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = DUNST
        mi = N.new('ShaderNodeMixShader'); K.new(mu.outputs[0], mi.inputs[0]); K.new(alt, mi.inputs[1]); K.new(em.outputs[0], mi.inputs[2]); K.new(mi.outputs[0], o.inputs['Surface'])
    fk.glow(sc, .16, 1.2, .5)

# ---------- Wind: Bäume neigen sich nach rechts und schwingen, Blätter jagen durchs Bild
BLATT = fk.material('Blatt', (.42, .26, .05), .7); BLATT2 = fk.material('Blatt2', (.20, .26, .05), .7)
blaetter = []
for i in range(480):
    s = R.uniform(.035, .08); me = bpy.data.meshes.new('B'); me.from_pydata([(-s, 0, 0), (0, -s * .45, s * .2), (s, 0, 0), (0, s * .45, s * .2)], [], [(0, 1, 2, 3)]); me.materials.append(R.choice((BLATT, BLATT, BLATT2)))
    o = neu('Blatt', me, None, (0, 0, 0)); blaetter.append((o, R.uniform(0, 26), R.uniform(-9, 6), R.uniform(-2.4, 4.5), R.uniform(7, 13), R.uniform(0, 6.3), R.uniform(6, 14)))
def wind(f):
    t = f / 30; m2.inputs['Rotation'].default_value[2] = math.radians(WOLKEN + 54 * (1 - fk.ease(f / ANKUNFT)) - 2 * t)   # Wolken ziehen, die dunkle Front bleibt im Bild
    for o, ph, rz, k in biegsam:
        n_ = k * (1 + .55 * math.sin(t * 7 - ph) + .3 * math.sin(t * 17 - ph * 3))
        o.rotation_euler = (Euler((0, n_, 0)).to_matrix() @ Euler((0, 0, rz)).to_matrix()).to_euler()
    for o, x0, y0, z0, v, ph, w_ in blaetter:
        o.location = ((x0 + v * t) % 26 - 14, y0 + .5 * math.sin(t * 3 + ph), z0 + .45 * math.sin(t * 5 + ph)); o.rotation_euler = (ph + w_ * t, w_ * .7 * t, ph)
