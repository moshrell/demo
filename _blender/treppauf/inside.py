# Treppauf — Innenräume, Dach und Stadt. Wird von build.py per exec() geladen (teilt Helfer und Materialien).
# Koordinaten: Fassade y 0..0.7, Straße -y, Haus +y. Ebenen: Hausflur L0, Obergeschosse L1..L3, Dachboden LA.

L0 = 0.39
LV = [L0, 3.9, 7.25, 10.6]          # Podest-Höhen der Geschosse
LA = 13.95                           # Dachbodenboden
HX = 1.6                             # Hausflur halbe Breite
HY1 = 7.0                            # Ende Hausflur / Beginn Treppenhaus
TX, TY0, TY1 = 2.2, 7.0, 12.0        # Treppenhaus
EYE = (-0.75, 0.75, 8.0, 10.6)       # Treppenauge x0,x1,y0,y1

# ---------- Materialien innen ----------
m, nt, o = newmat('fliese'); p = P(nt, (0.8, 0.78, 0.72), 0.12, **{'Coat Weight': 0.3})
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45))
ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 3.6
ck.inputs['Color1'].default_value = (0.72, 0.69, 0.62, 1); ck.inputs['Color2'].default_value = (0.03, 0.03, 0.035, 1)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ck.inputs['Vector'])
nt.links.new(ck.outputs['Color'], p.inputs['Base Color']); nt.links.new(p.outputs[0], o.inputs[0]); M['fliese'] = m
simple('kachel', (0.06, 0.18, 0.15), 0.12, **{'Coat Weight': 0.7})        # glasierte Wandfliesen, Flaschengrün
surface('wandhell', (0.72, 0.66, 0.55), (0.76, 0.70, 0.59), 0.85, 120, 0.03)
m, nt, o = newmat('holz'); p = P(nt, (0.2, 0.1, 0.05), 0.35, **{'Coat Weight': 0.4})
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 14)
w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 2.2; w.inputs['Detail'].default_value = 8   # liegende Maserung; die alte Wellentextur sah aus wie Wellpappe
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
r = ramp(nt, w.outputs['Fac'], (0.13, 0.065, 0.03), (0.25, 0.13, 0.06)); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
nt.links.new(p.outputs[0], o.inputs[0]); M['holz'] = m
simple('handlauf', (0.06, 0.03, 0.015), 0.25, **{'Coat Weight': 0.8})
surface('balken', (0.16, 0.10, 0.06), (0.24, 0.16, 0.09), 0.8, 30, 0.3, 8)
surface('dielen', (0.20, 0.13, 0.08), (0.28, 0.19, 0.12), 0.7, 40, 0.15, 12)
surface('kork', (0.42, 0.28, 0.15), (0.50, 0.35, 0.20), 0.9, 300, 0.2)
simple('papier', (0.86, 0.85, 0.80), 0.7); simple('papiergelb', (0.92, 0.82, 0.45), 0.7); simple('papierrot', (0.80, 0.18, 0.12), 0.6)
emit('birne', (1.0, 0.72, 0.42), 30); emit('nachtfenster', (0.07, 0.10, 0.20), 0.3); emit('mond', (0.6, 0.7, 1.0), 3)
simple('putzglatt', (0.74, 0.68, 0.57), 0.85)
simple('laeufer', (0.30, 0.04, 0.06), 0.9)
simple('zink', (0.30, 0.33, 0.36), 0.4, 0.8)
glass('bleiglas', (0.75, 0.85, 1.0), 0.12)

# Stadtfenster: Raster aus Ziegel-Textur -> Emission nur auf einem Teil der Fenster
def stadtmat(name, base_col, seed):
    m, nt, o = newmat(name)
    p = P(nt, base_col, 0.8)
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
    nt.links.new(add.outputs[0], cmb.inputs['X']); nt.links.new(sep.outputs['Z'], cmb.inputs['Y'])
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.35; br.offset = 0.0
    br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 3.0
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0, 0, 0, 1)
    br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    nt.links.new(cmb.outputs[0], br.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.62
    nt.links.new(cmb.outputs[0], vo.inputs['Vector'])
    sepv = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vo.outputs['Color'], sepv.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.7   # ca. 30 % der Fenster an
    nt.links.new(sepv.outputs[0], gt.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    sepc = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(br.outputs['Color'], sepc.inputs[0])
    nt.links.new(sepc.outputs[0], mu.inputs[0]); nt.links.new(gt.outputs[0], mu.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission')
    # Farbe pro Fenster: warm bis kühl (Fernseher), Helligkeit variiert
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (1.0, 0.55, 0.25, 1); cr.color_ramp.elements[1].color = (0.65, 0.75, 1.0, 1)
    cr.color_ramp.elements.new(0.75).color = (1.0, 0.78, 0.5, 1)
    nt.links.new(sepv.outputs[1], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], em.inputs['Color'])
    mr2 = nt.nodes.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value = 0.4; mr2.inputs['To Max'].default_value = 2.4 + seed * 0.3
    nt.links.new(sepv.outputs[2], mr2.inputs['Value']); nt.links.new(mr2.outputs['Result'], em.inputs['Strength'])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0]); M[name] = m
stadtmat('stadtA', (0.05, 0.05, 0.06), 0); stadtmat('stadtB', (0.06, 0.05, 0.05), 1.5)

def lamp_pendant(name, x, y, z, energy=60, drop=0.6):
    cyl(f'{name}_k', 0.006, drop, (x, y, z - drop/2), 'eisen', rot=(0, 0, 0), verts=6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(x, y, z - drop - 0.08)); bpy.context.object.data.materials.append(M['lampe'])
    bpy.ops.object.shade_smooth()
    bpy.ops.object.light_add(type='POINT', location=(x, y, z - drop - 0.12)); l = bpy.context.object
    l.data.energy = energy; l.data.color = (1.0, 0.7, 0.42); l.data.shadow_soft_size = 0.12
    return l

# ================= HAUSFLUR =================
box('hf_boden', (2*HX, HY1 - 0.7, 0.2), (0, (0.7 + HY1)/2, L0 - 0.1), 'fliese')
box('hf_decke', (2*HX + 0.4, HY1 - 0.7, 0.2), (0, (0.7 + HY1)/2, 4.0), 'wandhell')
for sx in (-1, 1):
    box(f'hf_wand{sx}', (0.2, HY1 - 0.75, 3.8), (sx * (HX + 0.1), (0.65 + HY1)/2, L0 + 1.8), 'wandhell')
    # Fliesensockel + Abschlussleiste
    box(f'hf_kach{sx}', (0.03, HY1 - 0.7, 1.35), (sx * (HX - 0.015), (0.7 + HY1)/2, L0 + 0.675), 'kachel', 0.004)
    box(f'hf_leiste{sx}', (0.05, HY1 - 0.7, 0.06), (sx * (HX - 0.03), (0.7 + HY1)/2, L0 + 1.37), 'holz', 0.01)
    box(f'hf_stuck{sx}', (0.12, HY1 - 0.7, 0.14), (sx * (HX - 0.06), (0.7 + HY1)/2, 3.83), 'stuck', 0.02)
    # Fliesenfugen-Raster (horizontale Fugen)
    for k in range(1, 9):
        box(f'hf_fuge{sx}{k}', (0.032, HY1 - 0.7, 0.006), (sx * (HX - 0.017), (0.7 + HY1)/2, L0 + k * 0.15), 'tinte')
box('hf_innen_sturz', (2*HX + 0.4, 0.3, 0.6), (0, 0.85, 3.7), 'wandhell')
for sx in (-1, 1):    # senkrechte Fugen: erst damit sind es Fliesen und keine Bretter
    for k in range(1, 21):
        box(f'hf_fuges{sx}{k}', (0.032, 0.005, 1.35), (sx * (HX - 0.017), 0.7 + k * 0.3, L0 + 0.675), 'tinte')
lamp_pendant('hf_l1', 0, 2.3, 3.9, 55); lamp_pendant('hf_l2', 0, 5.2, 3.9, 55)

# Briefkastenanlage (rechte Wand, x = +HX)
BK_Y0 = 1.75
box('bk_rahmen', (0.06, 1.0, 0.84), (HX - 0.03, BK_Y0 + 0.5, L0 + 1.52), 'messing', 0.01)
for r_ in range(3):
    for c_ in range(3):
        y = BK_Y0 + 0.18 + c_ * 0.32; z = L0 + 1.24 + r_ * 0.27
        box(f'bk{r_}{c_}', (0.02, 0.3, 0.25), (HX - 0.065, y, z), 'messing', 0.006)
        box(f'bk_sl{r_}{c_}', (0.01, 0.2, 0.025), (HX - 0.078, y, z + 0.07), 'tinte')
        box(f'bk_nm{r_}{c_}', (0.006, 0.12, 0.03), (HX - 0.078, y, z - 0.05), 'label')
# Aushang (Schwarzes Brett) rechts daneben
AH_Y = 3.55; AH_Z = L0 + 1.55
box('ah_rahmen', (0.05, 1.05, 0.8), (HX - 0.025, AH_Y, AH_Z), 'holz', 0.012)
box('ah_kork', (0.02, 0.95, 0.7), (HX - 0.055, AH_Y, AH_Z), 'kork')
ZETTEL = [  # (id, dy, dz, w, h, mat, Titel)
    ('notdienst', -0.27, 0.12, 0.30, 0.36, 'papierrot', 'NOTDIENST'),
    ('buero',      0.08, 0.17, 0.26, 0.24, 'papier', 'Bürozeiten'),
    ('versamml',   0.33, 0.12, 0.22, 0.30, 'papiergelb', 'Versammlung'),
    ('hausord',    0.03, -0.17, 0.30, 0.22, 'papier', 'Hausordnung'),
    ('muell',      0.33, -0.2, 0.2, 0.18, 'papier', 'Müll'),
]
for zi_, (zid, dy, dz, zw, zh, zm, ztitle) in enumerate(ZETTEL):
    zx_ = HX - 0.068 - zi_ * 0.005   # jeder Zettel liegt eine Lage höher, sonst schwarze Flecken bei Überlappung
    ob = box(f'zettel_{zid}', (0.004, zw, zh), (zx_, AH_Y + dy, AH_Z + dz), zm)
    ob.rotation_euler = (math.radians(random.uniform(-3, 3)), 0, 0)
    t = txt(ztitle, (zx_ - 0.004, AH_Y + dy, AH_Z + dz + zh/2 - 0.045), 0.032 if len(ztitle) < 10 else 0.026,
            'weiss' if zm == 'papierrot' else 'tinte', rot=(math.pi/2, 0, -math.pi/2))
    cyl(f'pin_{zid}', 0.008, 0.01, (zx_ - 0.005, AH_Y + dy, AH_Z + dz + zh/2 - 0.015), 'led_rot', rot=(0, math.pi/2, 0), verts=12)
# Fußmatte innen, Heizkörper links
box('hz', (0.08, 1.0, 0.6), (-HX + 0.06, 3.0, L0 + 0.55), 'fenster', 0.01)
for k in range(12):
    box(f'hz_r{k}', (0.1, 0.04, 0.56), (-HX + 0.08, 2.56 + k * 0.08, L0 + 0.55), 'fenster', 0.01)

# ================= TREPPENHAUS =================
LTOP = LA
for sx in (-1, 1):
    box(f'th_wand{sx}', (0.2, TY1 - TY0 + 0.4, LTOP - L0 + 0.4), (sx * (TX + 0.1), (TY0 + TY1)/2, (L0 + LTOP)/2), 'wandhell')
box('th_rueck', (2*TX + 0.4, 0.2, LTOP - L0 + 0.4), (0, TY1 + 0.1, (L0 + LTOP)/2), 'wandhell')
box('th_vorne', (2*TX + 0.4, 0.2, LTOP - 4.1), (0, TY0 - 0.1, (4.1 + LTOP)/2), 'wandhell')   # über dem Flur
for sx in (-1, 1):  # Flur-Seitenwände bis ins Treppenhaus anschließen
    box(f'th_vstk{sx}', ((TX - HX), 0.2, 3.7), (sx * (HX + (TX - HX)/2), TY0 - 0.1, L0 + 1.85), 'wandhell')
box('th_boden0', (2*TX, TY1 - TY0, 0.2), (0, (TY0 + TY1)/2, L0 - 0.1), 'fliese')

path = [(-1.475, 8.0), (-1.475, 11.3), (1.475, 11.3), (1.475, 8.0)]
seglen = [math.dist(path[i], path[i+1]) for i in range(3)]; PL = sum(seglen)
def onpath(sv):
    for i in range(3):
        if sv <= seglen[i] or i == 2:
            t = min(1, sv / seglen[i]); (ax_, ay_), (bx_, by_) = path[i], path[i+1]
            return ax_ + (bx_ - ax_) * t, ay_ + (by_ - ay_) * t, math.atan2(by_ - ay_, bx_ - ax_)
        sv -= seglen[i]
inner = [(-0.775, 8.0), (-0.775, 10.625), (0.775, 10.625), (0.775, 8.0)]     # Mitte der Wange, darauf steht das Geländer
ilen = [math.dist(inner[i], inner[i+1]) for i in range(3)]; IL = sum(ilen)
def oninner(sv):
    for i in range(3):
        if sv <= ilen[i] or i == 2:
            t = min(1, sv / ilen[i]); (ax_, ay_), (bx_, by_) = inner[i], inner[i+1]
            return ax_ + (bx_ - ax_) * t, ay_ + (by_ - ay_) * t
        sv -= ilen[i]

def handrail(name, pts):
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = 0.028; cd.bevel_resolution = 3
    sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts): sp.points[i].co = (x, y, z, 1)
    ob = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(ob); cd.materials.append(M['handlauf']); return ob

NST = 22
def ecken(pts):
    ls = [math.dist(pts[i], pts[i+1]) for i in range(len(pts) - 1)]; g = sum(ls); acc = 0; out = [0]
    for l_ in ls: acc += l_; out.append(acc / g)
    return out
def auf(pts, s):
    e = ecken(pts); s = min(1, max(-0.02, s))    # leicht vor dem Anfang erlaubt: Überstand der ersten Stufe
    for i in range(len(pts) - 1):
        if s <= e[i+1] or i == len(pts) - 2:
            t = (s - e[i]) / (e[i+1] - e[i]); return pts[i][0] + (pts[i+1][0] - pts[i][0]) * t, pts[i][1] + (pts[i+1][1] - pts[i][1]) * t
wandweg = [(-TX, 8.0), (-TX, TY1), (TX, TY1), (TX, 8.0)]
BRUCH = sorted(set(ecken(inner)[1:-1] + ecken(wandweg)[1:-1]))
def quer(s, f):     # Punkt auf der Treppe: s = Weg 0..1, f = 0 am Auge, 1 an der Wand
    a, b = auf(inner, s), auf(wandweg, s); return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
def netz(name, v, f, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(M[mat]); me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def platte(v, f, s0, s1, f0, f1, zu, zo):   # Stück Treppenbreite zwischen zwei Wegpunkten als geschlossener Körper
    ss = [s0] + [b for b in BRUCH if s0 + 1e-4 < b < s1 - 1e-4] + [s1]
    b0 = len(v)
    for s in ss:
        for ff in (f0, f1):
            x, y = quer(s, ff); v += [(x, y, zu), (x, y, zo)]
    n = len(ss)
    for i in range(n - 1):
        a = b0 + i * 4; b = a + 4
        f += [(a+1, a+3, b+3, b+1), (a, b, b+2, a+2), (a, a+1, b+1, b), (a+2, b+2, b+3, a+3)]
    a = b0; f += [(a, a+2, a+3, a+1)]; a = b0 + (n-1) * 4; f += [(a, a+1, a+3, a+2)]
def treppenlauf(n, za, zb_):
    """Ein Lauf als richtige Treppe: Trittstufen, Setzstufen, glatte verputzte Unterseite, Wange am Auge, Läufer."""
    H_ = zb_ - za; rise = H_ / NST
    v, f = [], []; lv, lf = [], []
    for k in range(NST):
        s0, s1 = k / NST, (k + 1) / NST; top = za + (k + 1) * rise
        platte(v, f, s0 - 0.004, s1 + 0.002, 0, 1, top - 0.035, top)            # Tritt mit Überstand
        platte(v, f, s0, s0 + 0.003, 0, 1, top - rise - 0.01, top - 0.03)               # Setzstufe
        platte(lv, lf, s0 - 0.0052, s1, 0.22, 0.78, top, top + 0.01)            # Läufer: Tritt
        platte(lv, lf, s0 - 0.0052, s0 + 0.001, 0.22, 0.78, top - rise + 0.008, top + 0.004)
    netz(f'stufen_{n}', v, f, 'holz'); netz(f'lauf_{n}', lv, lf, 'laeufer')
    # Unterseite
    ss = sorted(set([i / 88 for i in range(89)] + BRUCH)); v = []; f = []
    for s in ss:
        z = za + s * H_ - 0.15
        for ff in (0.02, 1.0): x, y = quer(s, ff); v.append((x, y, z))
    for i in range(len(ss) - 1): f.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    us = netz(f'unterseite_{n}', v, f, 'putzglatt')
    for p_ in us.data.polygons: p_.use_smooth = True     # sonst Rippen im Streiflicht
    # Wange (Brett am Auge): deckt die Stirnseiten der Stufen
    aussen = [(-0.75, 8.0), (-0.75, 10.6), (0.75, 10.6), (0.75, 8.0)]; innen_ = [(-0.80, 8.0), (-0.80, 10.65), (0.80, 10.65), (0.80, 8.0)]
    e = ecken(aussen); v = []; f = []
    for (xa, ya), (xi, yi), s in zip(aussen, innen_, e):
        z = za + s * H_; v += [(xa, ya, z - 0.2), (xa, ya, z + 0.2), (xi, yi, z + 0.2), (xi, yi, z - 0.2)]
    for i in range(3):
        a = 4 * i; b = a + 4; f += [(a, b, b+1, a+1), (a+1, b+1, b+2, a+2), (a+2, b+2, b+3, a+3), (a+3, b+3, b, a)]
    f += [(0, 1, 2, 3), (12, 15, 14, 13)]
    wg = netz(f'wange_{n}', v, f, 'holz')
def pfosten(name, x, y, z, h=1.12):
    box(name, (0.075, 0.075, h), (x, y, z + h/2), 'handlauf', 0.008)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.052, segments=20, ring_count=12, location=(x, y, z + h + 0.035)); bpy.context.object.data.materials.append(M['messing']); bpy.ops.object.shade_smooth()
for n in range(3):
    za, zb_ = LV[n], LV[n + 1]; rise = (zb_ - za) / NST
    treppenlauf(n, za, zb_)
    pfosten(f'pf{n}a', -0.775, 7.97, za); pfosten(f'pf{n}b', 0.775, 7.97, zb_)
    # Podest oben (Vorderseite) mit Geländerkante
    box(f'podest{n+1}', (2*TX, 1.0, 0.3), (0, 7.5, zb_ - 0.15), 'dielen')
    box(f'podestputz{n+1}', (2*TX, 1.0, 0.02), (0, 7.5, zb_ - 0.311), 'wandhell')
    for sx in (-1, 1): box(f'podeststirn{n+1}{sx}', (TX - 0.8, 0.02, 0.32), (sx * (0.8 + (TX - 0.8)/2), 8.006, zb_ - 0.165), 'wandhell')
    box(f'podestkante{n+1}', (1.5, 0.03, 0.36), (0, 8.012, zb_ - 0.15), 'holz')
    # Geländer: Handlauf entlang Treppenauge
    pts = []; NB = 34
    for k in range(NB + 1):
        sv = k / NB * IL; x, y = oninner(sv); z = za + (sv / IL) * (zb_ - za) + 0.95
        pts.append((x, y, z))
        if k % 1 == 0:
            cyl(f'bal_{n}_{k}', 0.011, 0.77, (x, y, z - 0.77/2), 'eisen', rot=(0, 0, 0), verts=6)
    handrail(f'hl_{n}', pts)
    # Podestgeländer (gerade, vorne am Auge)
    handrail(f'hlp_{n}', [(0.75, 8.0, zb_ + 0.95), (-0.75, 8.0, zb_ + 0.95)])
    for k in range(10):
        cyl(f'balp_{n}_{k}', 0.011, 0.95, (-0.75 + k * 0.1667, 8.0, zb_ + 0.475), 'eisen', rot=(0, 0, 0), verts=6)
    # Treppenhausfenster (Rückwand) zwischen den Geschossen
    wz = za + 3.15      # über den Stufen und unter dem nächsten Lauf
    box(f'thf_nacht_{n}', (1.0, 0.02, 1.44), (0, TY1 - 0.008, wz), 'nachtfenster')
    for sx in (-1, 1): box(f'thf_rs{n}{sx}', (0.08, 0.06, 1.56), (sx * 0.52, TY1 - 0.03, wz), 'fenster', 0.008)   # echter Rahmen, früher eine volle Platte vor dem Glas
    for sz in (-1, 1): box(f'thf_rq{n}{sz}', (0.96, 0.058, 0.08), (0, TY1 - 0.03, wz + sz * 0.74), 'fenster', 0.008)
    for k in range(1, 4):
        box(f'thf_spr_{n}{k}', (1.0, 0.03, 0.02), (0, TY1 - 0.05, wz - 0.7 + k * 0.35), 'fenster')
    box(f'thf_sprv_{n}', (0.025, 0.028, 1.4), (0, TY1 - 0.05, wz), 'fenster')
    # Wohnungstüren am Podest (Vorderwand, Blick vom Auge)
    for sx in (-1, 1):
        dx = sx * 1.3
        box(f'wt_{n}{sx}', (0.95, 0.06, 2.15), (dx, TY0 + 0.03, zb_ + 1.075), 'lack', 0.008)
        box(f'wt_rahmen_{n}{sx}', (1.15, 0.05, 2.3), (dx, TY0 + 0.01, zb_ + 1.15), 'stuck', 0.01)
        cyl(f'wt_knauf_{n}{sx}', 0.025, 0.06, (dx - sx * 0.35, TY0 + 0.08, zb_ + 1.05), 'messing', rot=(math.pi/2, 0, 0), verts=24)
        box(f'wt_schild_{n}{sx}', (0.16, 0.01, 0.05), (dx, TY0 + 0.065, zb_ + 1.55), 'messing', 0.004)
        box(f'wt_matte_{n}{sx}', (0.8, 0.5, 0.012), (dx, TY0 + 0.32, zb_ + 0.006), 'tinte')
    lamp = lamp_pendant(f'th_l{n+1}', 0, 7.6, zb_ + 3.0, 110, 0.4)
# letzter Lauf L3 -> Dachboden als einfache Treppe ohne Fenster
za, zb_ = LV[3], LA; rise = (zb_ - za) / NST
treppenlauf(3, za, zb_); pfosten('pf3a', -0.775, 7.97, za); pfosten('pf3b', 0.775, 7.97, zb_)
pts = []
for k in range(35):
    sv = k / 34 * IL; x, y = oninner(sv); pts.append((x, y, za + (sv / IL) * (zb_ - za) + 0.95))
    cyl(f'bal_3_{k}', 0.011, 0.77, (x, y, pts[-1][2] - 0.385), 'eisen', rot=(0, 0, 0), verts=6)
handrail('hl_3', pts)
# Geländer oben rund um die Öffnung (vorn bis zum Austritt, links, rechts)
for nm_, a_, b_ in [('v', (-0.75, 7.97), (0.75, 7.97)), ('l', (-0.79, 8.0), (-0.79, 11.95))]:
    handrail(f'hlo_{nm_}', [(*a_, LA + 0.95), (*b_, LA + 0.95)]); nb_ = int(math.dist(a_, b_) / 0.16)
    for k in range(nb_ + 1):
        t_ = k / nb_; cyl(f'balo_{nm_}{k}', 0.011, 0.95, (a_[0] + (b_[0] - a_[0]) * t_, a_[1] + (b_[1] - a_[1]) * t_, LA + 0.475), 'eisen', rot=(0, 0, 0), verts=6)
lamp_pendant('th_l4', 0, 7.6, LA - 0.4, 90, 0.3)
bpy.ops.object.light_add(type='POINT', location=(0, 9.3, 1.4)); _l = bpy.context.object; _l.data.energy = 60; _l.data.color = (1.0, 0.7, 0.45)
# Stopp-3-Punkt: Treppenhauslampe am 1. OG
bpy.ops.object.empty_add(location=(0, 7.6, LV[1] + 3.0 - 0.4 - 0.08)); bpy.context.object.name = 'hs_lampe'
bpy.ops.object.empty_add(location=(0.35, 8.0, LV[1] + 0.95)); bpy.context.object.name = 'hs_gelaender'
bpy.ops.object.empty_add(location=(-1.3, TY0 + 0.06, LV[1] + 1.2)); bpy.context.object.name = 'hs_tuer'
bpy.ops.object.empty_add(location=(-1.3, 8.7, LV[1] + 0.35)); bpy.context.object.name = 'hs_treppe'

# ================= DACHBODEN + DACH =================
RIDGE_Y, RIDGE_Z = 6.0, EAVE_Z + 4.6
EY = -0.35
slope = (RIDGE_Z - EAVE_Z) / (RIDGE_Y - EY)
def roof_z(y): return EAVE_Z + (y - EY) * slope if y <= RIDGE_Y else RIDGE_Z - (y - RIDGE_Y) * slope
# Dachboden-Boden mit Luke über dem Treppenauge
x0_, x1_, y0_, y1_ = EYE[0], TX, 8.0, TY1      # offen über dem ganzen letzten Lauf: vorher lief die Treppe gegen die Decke
WB = W/2 - 0.1
for nm, sz, lc in [('db_bv', (2*WB, (y0_ - 0.7), 0.2), (0, (0.7 + y0_)/2, LA - 0.1)),
                   ('db_bh', (2*WB, (TY1 + 0.5 - y1_), 0.2), (0, (y1_ + TY1 + 0.5)/2, LA - 0.1)),
                   ('db_bl', ((x0_ + WB), (y1_ - y0_), 0.2), ((x0_ - WB)/2, (y0_ + y1_)/2, LA - 0.1)),
                   ('db_br', ((WB - x1_), (y1_ - y0_), 0.2), ((x1_ + WB)/2, (y0_ + y1_)/2, LA - 0.1))]:
    box(nm, sz, lc, 'dielen')
box('luke_putz_v', (2*TX, 1.0, 0.02), (0, 7.5, LA - 0.211), 'wandhell'); box('luke_putz_l', (TX + x0_, TY1 - 8.0, 0.02), ((x0_ - TX)/2, 10.0, LA - 0.211), 'wandhell')
box('luke_kante_v', (1.5, 0.03, 0.26), (0, 8.012, LA - 0.1), 'holz'); box('luke_kante_l', (0.03, TY1 - 8.0, 0.26), (x0_ + 0.012, 10.0, LA - 0.1), 'holz')
# Dachflächen (Schiefer, mit Dicke)
def roofplane(name, ya, yb):
    za_, zb2 = roof_z(ya), roof_z(yb)
    L_ = math.hypot(yb - ya, zb2 - za_); ang = math.atan2(zb2 - za_, yb - ya)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (ya + yb)/2, (za_ + zb2)/2 + 0.12), rotation=(ang, 0, 0))
    ob = bpy.context.object; ob.name = name; ob.scale = (W + 0.4, L_, 0.18); ob.data.materials.append(M['schiefer']); return ob
rf = roofplane('dach_v', EY, RIDGE_Y); rb = roofplane('dach_h', RIDGE_Y, TY1 + 0.6)
# Dachfenster (vorne, Mitte) — Ausschnitt + Rahmen + aufklappbarer Flügel
SKY_Y = 1.85; SKY_Z = roof_z(SKY_Y); ang_v = math.atan(slope)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, SKY_Y, SKY_Z + 0.12), rotation=(ang_v, 0, 0))
skc = bpy.context.object; skc.scale = (1.35, 1.6, 1.0)
md = rf.modifiers.new('sky', 'BOOLEAN'); md.object = skc; md.operation = 'DIFFERENCE'; skc.hide_render = True; skc.hide_viewport = True
# Scharnier oben am Dachfenster
hy = SKY_Y + 0.8 * math.cos(ang_v); hz = SKY_Z + 0.8 * math.sin(ang_v) + 0.24
bpy.ops.object.empty_add(location=(0, hy, hz)); SKYH = bpy.context.object; SKYH.name = 'sky_hinge'; SKYH.rotation_euler = (ang_v, 0, 0)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, SKY_Y, SKY_Z + 0.24), rotation=(ang_v, 0, 0))
sash = bpy.context.object; sash.name = 'sky_sash'; sash.scale = (1.38, 1.63, 0.06); sash.data.materials.append(M['eisen'])
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, SKY_Y, SKY_Z + 0.25), rotation=(ang_v, 0, 0))
sg = bpy.context.object; sg.name = 'sky_glas'; sg.scale = (1.26, 1.49, 0.02); sg.data.materials.append(M['glas'])
gc = box('sky_gcut', (1.26, 1.49, 0.3), (0, 0, 0), 'glas'); gc.location = sash.location; gc.rotation_euler = sash.rotation_euler
md = sash.modifiers.new('g', 'BOOLEAN'); md.object = gc; md.operation = 'DIFFERENCE'; gc.hide_render = True; gc.hide_viewport = True
bpy.context.view_layer.update()
for ob in (sash, sg, gc):
    ob.parent = SKYH; ob.matrix_parent_inverse = SKYH.matrix_world.inverted()
# Futter (weiße Laibung) + Zinkblech außen: ohne sie fliegt die Kamera an nackten schwarzen Schnittflächen vorbei
def dfb(name, u, v, sx, sy, h0, h1, mat):    # u quer, v entlang der Dachneigung (0 = Fenstermitte), h senkrecht zum Dach
    ca, sa = math.cos(ang_v), math.sin(ang_v); hm = (h0 + h1) / 2
    ob = box(name, (sx, sy, h1 - h0), (0, 0, 0), mat, 0.008); ob.location = (u, SKY_Y + v * ca - hm * sa, SKY_Z + 0.12 + v * sa + hm * ca); ob.rotation_euler = (ang_v, 0, 0)
for s_ in (-1, 1):
    dfb(f'df_l{s_}', s_ * 0.665, 0, 0.03, 1.6, -0.33, 0.13, 'fenster'); dfb(f'df_q{s_}', 0, s_ * 0.79, 1.36, 0.03, -0.33, 0.128, 'fenster')
    dfb(f'df_zl{s_}', s_ * 0.78, 0, 0.2, 1.98, 0.085, 0.11, 'zink'); dfb(f'df_zq{s_}', 0, s_ * 0.90, 1.36, 0.2, 0.085, 0.108, 'zink')
# Sparren, Kehlbalken, Pfetten
SKY_H = 0.86 * math.cos(ang_v)   # halbe Fensterlänge entlang y
for s_ in (-1, 1):
    yw_ = SKY_Y + s_ * SKY_H
    wb_ = box(f'wechsel{s_}', (1.9, 0.12, 0.18), (0, 0, 0), 'balken'); wb_.location = (0, yw_, roof_z(yw_) - 0.12); wb_.rotation_euler = (ang_v, 0, 0)
for i in range(-6, 7):
    x = i * 0.95
    # Mittlerer Sparren vorn endet am Dachfenster (Auswechslung), sonst fliegt die Kamera durch das Holz
    teile_ = [(0.75, RIDGE_Y), (RIDGE_Y, TY1 + 0.4)] if i else [(0.75, SKY_Y - SKY_H), (SKY_Y + SKY_H, RIDGE_Y), (RIDGE_Y, TY1 + 0.4)]
    for (ya, yb) in teile_:
        za_, zb2 = roof_z(ya) - 0.12, roof_z(yb) - 0.12
        L_ = math.hypot(yb - ya, zb2 - za_); ang = math.atan2(zb2 - za_, yb - ya)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, (ya + yb)/2, (za_ + zb2)/2), rotation=(ang, 0, 0))
        sp_ = bpy.context.object; sp_.scale = (0.12, L_, 0.18); sp_.data.materials.append(M['balken'])
    if i % 2 == 0 and i:      # kein Kehlbalken in der Mitte: er hing quer im Bild und ragte ins offene Dachfenster
        kz = LA + 2.3; yk0 = EY + (kz - EAVE_Z) / slope; yk1 = 2*RIDGE_Y - yk0
        box(f'kehl{i}', (0.1, yk1 - yk0, 0.16), (x, (yk0 + yk1)/2, kz), 'balken')
for py, pz in [(3.2, LA + 2.3 - 0.13), (8.8, LA + 2.3 - 0.13)]:
    box(f'pfette{py}', (W, 0.16, 0.16), (0, py, pz), 'balken')
box('first', (W, 0.2, 0.2), (0, RIDGE_Y, RIDGE_Z - 0.25), 'balken')
for i in (-4, 4):
    box(f'stuetze{i}', (0.16, 0.16, 2.3), (i * 0.95, 3.2, LA + 1.15), 'balken')
# Giebelwände: ohne sie sieht man am PC seitlich die Stadt durch den offenen Dachboden
for s_ in (-1, 1):
    gx_ = s_ * (W/2 - 0.12); gp_ = [(gx_, 0.7, LA - 0.05), (gx_, TY1 + 0.5, LA - 0.05), (gx_, TY1 + 0.5, roof_z(TY1 + 0.5) + 0.1), (gx_, RIDGE_Y, RIDGE_Z + 0.1), (gx_, 0.7, roof_z(0.7) + 0.1)]
    gm_ = bpy.data.meshes.new(f'giebel{s_}'); gm_.from_pydata(gp_, [], [(0, 1, 2, 3, 4)]); gm_.materials.append(M['wandhell'])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'giebel{s_}', gm_))
# Dachboden-Inventar
box('truhe', (0.9, 0.5, 0.5), (-2.6, 4.0, LA + 0.25), 'holz', 0.02)
box('truhe_d', (0.92, 0.52, 0.06), (-2.6, 4.0, LA + 0.53), 'handlauf', 0.02)
for i, (bx_, by_, s_) in enumerate([(2.4, 4.6, 0.5), (2.9, 4.3, 0.4), (2.6, 4.4, 0.35)]):
    box(f'karton{i}', (s_, s_, s_ * 0.8), (bx_, by_, LA + s_ * 0.4 + (0.4 if i == 2 else 0)), 'kork', 0.01)
db_lamp = lamp_pendant('db_l', 0, 4.4, RIDGE_Z - 0.6, 140, 1.4)
bpy.ops.object.light_add(type='AREA', location=(0, 7.5, LA + 2.0)); _a = bpy.context.object
_a.data.energy = 90; _a.data.size = 3.0; _a.data.color = (1.0, 0.72, 0.48); _a.rotation_euler = (math.radians(-70), 0, 0)
bpy.ops.object.light_add(type='AREA', location=(0, SKY_Y - 0.6, SKY_Z + 1.2)); ml = bpy.context.object
ml.data.energy = 260; ml.data.size = 1.0; ml.data.color = (0.5, 0.62, 1.0); ml.rotation_euler = (math.radians(-140), 0, 0)
for _l in (_a, ml): _l.visible_glossy = False; _l.visible_transmission = False   # sonst spiegeln sich die Lichtflächen als weiße Quadrate im Dachfenster
# Schornsteine
for cx_, cy_ in [(-4.0, 5.2), (4.3, 7.4)]:
    zc = roof_z(cy_)
    box(f'schorn{cx_}', (0.6, 0.6, RIDGE_Z + 1.2 - zc), (cx_, cy_, (RIDGE_Z + 1.2 + zc)/2), 'nachbarB', 0.01)
    box(f'schornk{cx_}', (0.7, 0.7, 0.1), (cx_, cy_, RIDGE_Z + 1.25), 'stuck', 0.01)

# ================= STADT GEGENÜBER =================
SY = -14.6
box('gehweg2', (60, 4.0, 0.12), (0, SY + 2.0 + 0.1, -0.14), 'pflaster')
random.seed(11)
x = -34.0; k = 0
while x < 34:
    bw = random.uniform(9, 14); bh = random.choice([8.6, 9.8, 11.2, 10.2])
    bx = box(f'geg{k}', (bw - 0.2, 10, bh), (x + bw/2, SY - 5, bh/2 - 0.3), random.choice(['nachbarA', 'nachbarB', 'putz']))
    # Fensterreihen als Flächen vor der Fassade
    for fz in [1.6, 5.0, 8.3, 11.6][: int(bh // 3.35)]:
        nx_ = int((bw - 1) // 2.4)
        for i in range(nx_):
            wx = x + 1.3 + i * 2.4
            rm = random.choice(['raum_warm', 'raum_dunkel', 'raum_dunkel', 'raum_kalt', 'raum_warm'])
            box(f'gw{k}_{fz}_{i}', (1.05, 0.04, 1.8), (wx + 0.5, SY - 0.0, fz + 0.9), rm)
    # Dach
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + bw/2, SY - 3.0, bh + 0.7), rotation=(math.radians(22), 0, 0))
    o_ = bpy.context.object; o_.scale = (bw - 0.1, 6.4, 0.15); o_.data.materials.append(M['schiefer'])
    x += bw; k += 1
# Straßenlaternen
for lx in (-15, 0, 15):
    for ly, side in [(-4.4, 1), (SY + 0.4, -1)]:
        px = lx + (7.5 if side < 0 else 7.0)   # eigene Seite: zwischen den Häusern, nicht vor der Tür
        cyl(f'lp{lx}{ly}', 0.06, 4.6, (px, ly, 2.1), 'eisen', rot=(0, 0, 0), verts=10)
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.22, radius2=0.08, depth=0.45, location=(px, ly, 4.6))
        bpy.context.object.data.materials.append(M['lampe'])
        bpy.ops.object.light_add(type='POINT', location=(px, ly, 4.4)); l_ = bpy.context.object
        l_.data.energy = 350; l_.data.color = (1.0, 0.72, 0.45); l_.data.shadow_soft_size = 0.2

