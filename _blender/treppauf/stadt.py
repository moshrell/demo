# Treppauf — Blick über Hannover bei Nacht (stilisiert). Wird von build.py nach deko.py per exec() geladen.
# Kamera am Dachfenster schaut nach -y. Von links nach rechts: Neues Rathaus (Kupferkuppel), Fluss + Brücken,
# Marktkirche (hoher Backsteinturm). Dazwischen Blockrand-Stadt mit Fensterraster, Straßenlichtern, Hochhäusern mit Warnlicht, Mond.
R2 = random.Random(5)
C = 50.0   # Blockraster

emit('fenster_l', (1.0, 0.72, 0.42), 3.2)
emit('mond2', (0.82, 0.88, 1.0), 9)
# Straßenlicht-Material: warmes Natriumlicht, ungleichmäßig (Rauschen entlang der Straße)
m, nt, o = newmat('strasse_l')
nz = tex_noise(nt, 0.35, 3); mr_ = nt.nodes.new('ShaderNodeMapRange'); mr_.inputs['To Min'].default_value = 0.12; mr_.inputs['To Max'].default_value = 0.85
mr_.inputs['From Min'].default_value = 0.35; mr_.inputs['From Max'].default_value = 0.65
nt.links.new(nz.outputs['Fac'], mr_.inputs['Value'])
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.5, 0.2, 1)
nt.links.new(mr_.outputs['Result'], em.inputs['Strength']); nt.links.new(em.outputs[0], o.inputs[0]); M['strasse_l'] = m
# Wasser: dunkel, glatt -> Spiegelung der Lichter
simple('wasser', (0.012, 0.03, 0.055), 0.06, 0.0, **{'Specular IOR Level': 1.0})
emit('refl', (1.0, 0.55, 0.25), 1.4)

# ---- Boden + Straßen ----
fbox('boden_fern', (4200, 4200, 0.2), (0, -1400, -0.45), 'asphalt')
for i in range(-26, 27):
    fbox(f'sx{i}', (6.5, 1500, 0.1), (i * C + C / 2, -800, -0.3), 'strasse_l')
for j in range(0, 20):
    if j == 1: continue
    fbox(f'sy{j}', (3000, 6.5, 0.1), (0, -50 - j * C + C / 2, -0.3), 'strasse_l')

# ---- Fluss mit Kais und Brücken (Band y -115 .. -85) ----
RY, RW = -100.0, 30.0
fbox('fluss', (4000, RW, 0.1), (0, RY, -0.38), 'wasser')
for s_ in (-1, 1):
    fbox(f'quai{s_}', (4000, 3.0, 1.2), (0, RY + s_ * (RW / 2 + 1.5), 0.2), 'nachbarA')
    pts = [(x_, RY + s_ * (RW / 2 + 0.6), 1.9) for x_ in range(-700, 701, 14)]
    bulbs(f'quailicht{s_}', pts, 0.35, 'quai', 1)
    fbox(f'quaistr{s_}', (4000, 7, 0.1), (0, RY + s_ * (RW / 2 + 8), -0.3), 'strasse_l')
for s_ in (-1, 1):   # Spiegelungen der Kailampen im Wasser (Streifen)
    for x_ in range(-700, 701, 14): fbox(f'rf{s_}{x_}', (0.5 + 0.3 * ((x_ // 14) % 3), 10 + (x_ // 14) % 4 * 2, 0.02), (x_, RY + s_ * (RW / 2 - 6.0), -0.3), 'refl')
for bx_, bw_ in ((-40.0, 11.0), (95.0, 14.0)):
    fbox(f'brk{bx_}', (bw_, RW + 8, 1.0), (bx_, RY, 2.3), 'nachbarA')
    for s_ in (-1, 1):
        fbox(f'brp{bx_}{s_}', (1.8, RW * 0.35, 2.4), (bx_ + s_ * (bw_ / 2 - 1.2), RY, 0.7), 'nachbarA')
        fbox(f'brg{bx_}{s_}', (0.4, RW + 8, 0.9), (bx_ + s_ * (bw_ / 2), RY, 3.2), 'nachbarA')
        bulbs(f'brl{bx_}{s_}', [(bx_ + s_ * (bw_ / 2 + 0.2), RY - RW / 2 - 3 + k * 4.0, 4.4) for k in range(int((RW + 6) / 4))], 0.3, 'quai', 1)

# ---- Blockrand-Stadt ----
LMS = [(-62, -235, 52, 38), (36, -290, 60, 28)]    # Platz für Wahrzeichen (cx, cy, halbe Breite, halbe Tiefe)
def frei(cx, cy): return not any(abs(cx - a) < w_ + 20 and abs(cy - b) < d_ + 20 for a, b, w_, d_ in LMS)
HOCH = {(-7, 9): 105, (5, 12): 88, (-12, 14): 124, (10, 7): 72, (14, 15): 96, (-3, 16): 110}
cnt = 0
for j in range(0, 19):
    if j == 1: continue
    cy = -50.0 - j * C
    dist = -cy
    for i in range(int(-(1.5 * dist + 60) / C), int((1.5 * dist + 60) / C) + 1):
        cx = i * C
        if not frei(cx, cy): continue
        if j == 0: continue   # Park (siehe unten): freier Blick auf den Fluss
        if (i, j) in HOCH: bh = HOCH[(i, j)]
        elif j in (0, 2): bh = R2.uniform(6, 10)
        elif dist < 420 and abs(cx) < 260: bh = R2.uniform(14, 30) * (1.5 if R2.random() < 0.12 else 1.0)
        else: bh = R2.uniform(11, 26)
        if R2.random() < 0.06 and (i, j) not in HOCH: continue   # Parks / Lücken
        bw = C - 9 - R2.uniform(0, 8); bd = C - 9 - R2.uniform(0, 8)
        fbox(f'st{i}_{j}', (bw, bd, bh), (cx + R2.uniform(-2, 2), cy + R2.uniform(-2, 2), bh / 2 - 0.3), R2.choice(['stadtA', 'stadtB']))
        if (i, j) in HOCH:
            blob(f'warn{i}_{j}', (cx, cy, bh + 1.4), 1.4, 'rotlicht', sub=1)
            plight((cx, cy + 4, bh + 2), 9000, (1.0, 0.1, 0.05))
        cnt += 1

# ---- Neues Rathaus (Kupferkuppel) ----
def pyramid(name, cx, cy, z, hw, hd, h, mat):
    o_ = fcone(name, 1.41421, 0.0, 1.0, (cx, cy, z + h / 2), mat, 4, (0, 0, math.pi / 4)); o_.scale = (hw, hd, h); return o_

def rathaus(cx, cy):
    fbox('rh_sockel', (72, 44, 7), (cx, cy, 3.5), 'anstein'); fbox('rh_haus', (68, 40, 26), (cx, cy, 20), 'anstein')
    for row, z0 in enumerate((9.5, 18.5, 27)):
        for i in range(-14, 15):
            if row == 0 and abs(i) < 2: continue
            fbox(f'rh_w{row}_{i}', (1.5, 0.3, 2.8), (cx + i * 2.3, cy - 20.1, z0), 'fenster_l')
    pyramid('rh_dach', cx, cy, 33, 34, 20, 9, 'anschiefer')
    fcyl('rh_trommel', 11.5, 17, (cx, cy, 42.5), 'anstein', rot=(0, 0, 0), verts=40)
    for k in range(16):
        a = 2 * math.pi * k / 16
        fbox(f'rh_tw{k}', (1.3, 0.3, 4.2), (cx + math.sin(a) * 11.6, cy - math.cos(a) * 11.6, 43), 'fenster_l').rotation_euler = (0, 0, a)
    blob('rh_kuppel', (cx, cy, 51), 11.5, 'kupfer', (1, 1, 1.45), sub=4)
    fcyl('rh_laterne', 2.6, 8, (cx, cy, 70), 'gold', rot=(0, 0, 0), verts=16)
    cone_ops(vertices=12, radius1=2.3, radius2=0.1, depth=20, location=(cx, cy, 84), mat='kupfer')
    blob('rh_ball', (cx, cy, 94.5), 0.9, 'gold', sub=1)
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            tx_, ty_ = cx + sx_ * 30, cy + sy_ * 15
            fbox(f'rh_t{sx_}{sy_}', (9, 9, 18), (tx_, ty_, 41), 'anstein')
            blob(f'rh_td{sx_}{sy_}', (tx_, ty_, 50), 5.4, 'kupfer', (1, 1, 1.35), sub=3)
            cone_ops(vertices=8, radius1=0.9, radius2=0.05, depth=8, location=(tx_, ty_, 60), mat='gold')
    for sx_ in (-1, 1):
        sl = plight((cx + sx_ * 30, cy - 90, 4), 220000, (1.0, 0.8, 0.55), kind='SPOT'); sl.data.spot_size = math.radians(24); sl.data.spot_blend = 0.6
        sl.rotation_euler = (Vector((cx, cy, 55)) - Vector((cx + sx_ * 30, cy - 90, 4))).to_track_quat('-Z', 'Y').to_euler()

# ---- Marktkirche (Backstein, hoher Westturm) ----
def prism(name, x, hw, z0, h, mat):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in [(0, -hw, z0), (0, hw, z0), (0, 0, z0 + h), (0.8, -hw, z0), (0.8, hw, z0), (0.8, 0, z0 + h)]]
    for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]: bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob); ob.location = (x, 0, 0); me.materials.append(M[mat]); return ob

def kirche(cx, cy):
    nx_ = cx + 30
    fbox('mk_schiff', (52, 18, 20), (nx_, cy, 10), 'anziegel')
    for i in range(10):
        fbox(f'mk_f{i}', (1.5, 0.3, 7), (cx + 8 + i * 5, cy - 9.1, 12), 'fenster_l')
    for s_ in (-1, 1):
        o_ = fbox(f'mk_dach{s_}', (54, 17.4, 0.9), (nx_, cy + s_ * 5.0, 27), 'anschiefer'); o_.rotation_euler = (-s_ * math.radians(54.5), 0, 0)
    for xe in (nx_ - 26.4, nx_ + 25.6):
        ob = prism(f'mk_giebel{xe}', xe, 9.2, 20, 14, 'anziegel'); ob.location.y = cy
    fbox('mk_turm', (11, 11, 62), (cx, cy, 31), 'anziegel')
    for k in range(4):
        for dz in (0, 1):
            fbox(f'mk_tf{k}{dz}', (1.6, 0.3, 5.5), (cx - 3.0 + k * 2.0, cy - 5.6, 42 + dz * 9), 'fenster_l')
    fcyl('mk_uhr', 2.4, 0.4, (cx, cy - 5.7, 54), 'gold', verts=24)
    pyramid('mk_spitze', cx, cy, 62, 5.9, 5.9, 38, 'anschiefer')
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            cone_ops(vertices=4, radius1=1.6, radius2=0.05, depth=9, location=(cx + sx_ * 5.0, cy + sy_ * 5.0, 66.5), mat='anschiefer')
    blob('mk_warn', (cx, cy, 101), 0.9, 'rotlicht', sub=1)
    sl = plight((cx - 10, cy - 90, 4), 200000, (1.0, 0.7, 0.45), kind='SPOT'); sl.data.spot_size = math.radians(22); sl.data.spot_blend = 0.6
    sl.rotation_euler = (Vector((cx, cy, 52)) - Vector((cx - 10, cy - 90, 4))).to_track_quat('-Z', 'Y').to_euler()
rathaus(-62, -235); kirche(36, -290)

# ---- Mond ----
blob('mond', (560, -1750, 820), 40, 'mond2', sub=4)

# ---- Park zwischen Häuserzeile und Fluss: dunkle Baumkronen mit Lichterketten, Wegelampen ----
for k in range(34):
    tx_, ty_ = R2.uniform(-70, 70), R2.uniform(-76, -36)
    blob(f'park{k}', (tx_, ty_, R2.uniform(2.4, 3.6)), R2.uniform(1.8, 3.0), 'blatt4', (1, 1, 0.8), sub=2)
    if k % 3 == 0:
        bulbs(f'parkl{k}', [(tx_ + R2.uniform(-3, 3), ty_ + R2.uniform(-3, 3), R2.uniform(3.0, 6.0)) for _ in range(14)], 0.14, R2.choice(['kette', 'kette2']), 1)
bulbs('parkweg', [(x_, -56 + 6 * math.sin(x_ * 0.09), 3.4) for x_ in range(-70, 71, 9)], 0.3, 'quai', 1)
