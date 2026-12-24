# Startfeld vor Sonnenaufgang (von aerostat.py ausgeführt): Wiese, Lichterkreis, Strahler, Bodennebel, Helium-Laster, Waldrand
BZ = -1.5
wiese = fk.material('Wiese', (.05, .07, .025), .95); nt, b = nodes(wiese); co = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.35,) * 3; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{AS}/grass_ground_diff.jpg'); nt.links.new(co.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = .40; nt.links.new(t.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs['Base Color'])
dreh('Wiese', [(0, BZ), (60, BZ), (400, BZ), (1500, BZ)], wiese, None)
BETON = fk.material('Platte', (.16, .155, .15), .5); dreh('Pad', [(0, BZ + .06), (8.4, BZ + .06), (8.5, BZ)], BETON, None)
PUNKT = licht('Punkt', (1, .58, .26), 12)
for i in range(28): a = rad(360 / 28 * i); fk.box('Lampe', (.14, .14, .10), (8.0 * math.sin(a), 8.0 * math.cos(a), BZ + .12), PUNKT, .02)
for i in range(5):                                            # Strahler auf Masten, Kegel im Nebel sichtbar
    a = rad(36 + 72 * i); x, y = 19 * math.sin(a), 19 * math.cos(a); stab((x, y, BZ), (x, y, BZ + 2.4), .05, DUNKEL, None); fk.box('Kopf', (.5, .5, .4), (x, y, BZ + 2.5), DUNKEL, .04)
    s = bpy.data.lights.new('Strahler', 'SPOT'); s.energy = 4200 if i % 2 else 8000; s.color = (1, .74, .48); s.spot_size = rad(26); s.spot_blend = .5; s.shadow_soft_size = .18; o = neu('Strahler', s, None, (x * .985, y * .985, BZ + 2.7)); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector((x, y, BZ + 2.7)) - Vector((0, 0, 9 + 34 * (i % 2)))).to_track_quat('Z', 'Y')
def laster(x, y, rz):
    g = bpy.data.objects.new('Laster', None); sc.collection.objects.link(g); g.location = (x, y, BZ); g.rotation_euler = (0, 0, rad(rz))
    WEI = fk.material('Lack', (.55, .55, .53), .35); fk.box('Koffer', (2.4, 6.2, 2.5), (0, -.9, 2.05), WEI, .06, g); fk.box('Haus', (2.3, 1.9, 1.9), (0, 3.3, 1.55), WEI, .22, g); fk.box('Scheibe', (2.05, .1, .75), (0, 4.26, 1.95), DUNKEL, .03, g); fk.box('Rahmen', (2.0, 8, .25), (0, 0, .75), DUNKEL, .03, g)
    for yy in (3.1, -1.6, -2.8):
        for s in (-1, 1): stab((s * 1.15, yy, .5), (s * .85, yy, .5), .5, DUNKEL, g)
    for s in (-.8, .8): fk.box('Licht', (.32, .06, .2), (s, 4.29, .95), licht('Sch', (1, .86, .66), 22), .02, g); fk.box('Rueck', (.14, .05, .1), (s, -4.03, .95), licht('Rot', (1, .05, .02), 14), .01, g)
laster(-15.5, 9, 128); laster(17, 14, -118)
def mensch(x, y, h=1.78):                                     # nur Silhouetten von weitem
    m = fk.material('Jacke', (.05, .045, .04), .8); g = bpy.data.objects.new('M', None); sc.collection.objects.link(g); g.location = (x, y, BZ + .06); g.scale = (h / 1.78,) * 3
    dreh('Rumpf', bogen([(0, .82), (.17, .84), (.18, 1.1), (.22, 1.38), (.12, 1.50), (.06, 1.53), (.055, 1.56), (.10, 1.62), (.105, 1.70), (.07, 1.78), (0, 1.79)], 4), m, g, 20)
    for s in (-1, 1): stab((s * .09, 0, .85), (s * .12, .03, 0), .075, m, g); stab((s * .23, 0, 1.4), (s * .28, .05, .88), .05, m, g)
for x, y, h in ((-5.6, -3.4, 1.8), (-6.5, -3.0, 1.7), (6.6, 1.2, 1.84), (-9.5, 6, 1.76)): mensch(x, y, h)
def pfl(n):
    alt = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/{n}/{n}.gltf'); bpy.context.view_layer.update(); aus = []
    for o in [o for o in bpy.data.objects if o not in alt]:
        if o.type == 'MESH': wm = o.matrix_world.copy(); wm.translation = (0, 0, wm.translation.z); me = o.data; me.transform(wm); aus.append((me, max(v.co.z for v in me.vertices)))
        bpy.data.objects.remove(o)
    return aus
G = pfl('grass_medium_01'); T = pfl('fir_sapling_medium')
for k in range(12000 if A.w > A.h else 5200):                                         # Halme vor der Kamera, nach hinten dünner
    d = 1.1 + 46 * R.random() ** 1.9; x = A.x + d * R.uniform(*((-1.5, .75) if A.w > A.h else (-.62, .62))); y = A.y + d; me, h = R.choice(G)
    if math.hypot(x, y) < 8.9: continue
    o = neu('g', me, None, (x, y, BZ), (0, 0, R.uniform(0, 6.3))); s = R.uniform(.16, .38) / h; o.scale = (s * 1.3, s * 1.3, s)
R2 = random.Random(7)
for k in range(3600):                                          # auch hinter der Kamera: das Feld treibt beim Abheben nach vorn, sonst endet die Wiese an einer kahlen Kante
    x, y = A.x + R2.uniform(*((-13, 8) if A.w > A.h else (-5, 5))), A.y + 1.6 - 15 * R2.random(); me, h = R2.choice(G); o = neu('g', me, None, (x, y, BZ), (0, 0, R2.uniform(0, 6.3))); s = R2.uniform(.16, .38) / h; o.scale = (s * 1.3, s * 1.3, s)
for k in range(1500):
    a = rad(R.uniform(-62, 62) if k < 620 else R.uniform(0, 360)); d = 210 + 90 * R.random(); me, h = R.choice(T); o = neu('t', me, None, (d * math.sin(a), d * math.cos(a), BZ - .3), (0, 0, R.uniform(0, 6.3))); s = R.uniform(10, 19) / h; o.scale = (s * 1.2, s * 1.2, s)
vm = bpy.data.materials.new('Nebel'); vm.use_nodes = True; nt = vm.node_tree; nt.nodes.clear(); vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (.92, .94, 1, 1); vs.inputs['Anisotropy'].default_value = .35; o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vs.outputs[0], o_.inputs['Volume'])
vs.inputs['Density'].default_value = .0028; fk.box('Nebel', (700, 700, 26), (0, 200, BZ + 12.9), vm)
vm2 = vm.copy(); vm2.node_tree.nodes[0].inputs['Density'].default_value = .010; fk.box('Nebel2', (690, 660, 1.7), (0, 205, BZ + .95), vm2)
