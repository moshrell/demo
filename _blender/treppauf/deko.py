# Treppauf — Schmuck (Deko). Wird von build.py nach inside.py per exec() geladen (teilt Helfer, Materialien, Konstanten).
# Außen: Lichterketten, Blumenkästen, Efeu, Bäume, Autos, Räder. Innen: Läufer, Bilder, Pflanzen, Kranz, Katze.
# Dachboden: Lichterketten, Teppich, Sessel, Wäscheleine. Dach: Blick über Hannover bei Nacht (stadt.py).
import bmesh
from mathutils import Matrix

R = random.Random(23)

# ---------- schnelle Erzeuger (ohne bpy.ops: jeder ops-Aufruf kostet in großen Szenen ~0.1 s) ----------
from mathutils import Euler
def _mk(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p_ in me.polygons: p_.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot; me.materials.append(M[mat]); return ob
def fbox(name, size, loc, mat, bevel=0.0, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _mk(name, bm, mat, loc)
    if bevel and min(size) > 0.08:
        md = ob.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    return ob
def fcone(name, r1, r2, depth, loc, mat, verts=16, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=depth)
    return _mk(name, bm, mat, loc, rot, smooth=verts > 8)
def fcyl(name, r, d, loc, mat, rot=(math.pi / 2, 0, 0), verts=40): return fcone(name, r, r, d, loc, mat, verts, rot)
def cone_ops(vertices=8, radius1=1.0, radius2=0.0, depth=1.0, location=(0, 0, 0), rotation=(0, 0, 0), mat='eisen'):
    return fcone('kegel', radius1, radius2, depth, location, mat, vertices, rotation)
def plight(loc, energy, color=(1.0, 0.72, 0.45), size=0.1, kind='POINT'):
    ld = bpy.data.lights.new('l', kind); ld.energy = energy; ld.color = color
    if kind == 'POINT': ld.shadow_soft_size = size
    ob = bpy.data.objects.new('l', ld); bpy.context.collection.objects.link(ob); ob.location = loc; return ob

# ---------- Materialien ----------
simple('laeufer_rand', (0.70, 0.50, 0.20), 0.5)
simple('teppich', (0.20, 0.045, 0.045), 0.95); simple('teppich2', (0.05, 0.08, 0.17), 0.95); simple('teppich3', (0.36, 0.22, 0.10), 0.95)
simple('topf', (0.36, 0.16, 0.08), 0.7); simple('erde', (0.03, 0.02, 0.015), 0.9)
simple('blatt2', (0.04, 0.13, 0.04), 0.5); simple('blatt3', (0.08, 0.22, 0.05), 0.45); simple('blatt4', (0.02, 0.09, 0.05), 0.5)
simple('geranie', (0.80, 0.03, 0.06), 0.6); simple('geranie2', (0.95, 0.30, 0.45), 0.6); simple('blume_w', (0.92, 0.92, 0.85), 0.6)
simple('blume_g', (0.95, 0.65, 0.1), 0.6)
simple('bild_a', (0.10, 0.36, 0.40), 0.6); simple('bild_b', (0.85, 0.60, 0.18), 0.6); simple('bild_c', (0.62, 0.22, 0.14), 0.6)
simple('bild_d', (0.88, 0.84, 0.74), 0.6); simple('bild_e', (0.12, 0.14, 0.30), 0.6)
simple('rad', (0.04, 0.34, 0.33), 0.35, 0.3); simple('leder', (0.22, 0.11, 0.05), 0.55)
simple('sessel', (0.06, 0.26, 0.22), 0.95); simple('katze', (0.025, 0.025, 0.03), 0.9)
simple('auto1', (0.03, 0.05, 0.15), 0.22, 0.4, **{'Coat Weight': 1.0}); simple('auto2', (0.45, 0.46, 0.48), 0.25, 0.6, **{'Coat Weight': 1.0})
simple('autoglas', (0.01, 0.012, 0.02), 0.05); simple('wasche1', (0.9, 0.9, 0.88), 0.9); simple('wasche2', (0.7, 0.25, 0.2), 0.9)
simple('wasche3', (0.2, 0.35, 0.6), 0.9); simple('rinde', (0.04, 0.03, 0.025), 0.9)
emit('kette', (1.0, 0.78, 0.45), 11); emit('kette2', (1.0, 0.55, 0.28), 9); emit('kette3', (0.75, 0.88, 1.0), 8)
emit('schirm', (1.0, 0.75, 0.45), 5); emit('augen', (0.55, 0.9, 0.3), 1.6); emit('rotlicht', (1.0, 0.04, 0.02), 14)
emit('scheinw', (1.0, 0.95, 0.8), 25); emit('schlusslicht', (1.0, 0.04, 0.03), 12); emit('quai', (1.0, 0.7, 0.4), 14)
emit('gold', (1.0, 0.75, 0.3), 3)

def lit(name, base, emis, estr, rough=0.7, metal=0.0):
    m, nt, o = newmat(name); p = P(nt, base, rough, metal)
    p.inputs['Emission Color'].default_value = (*emis, 1); p.inputs['Emission Strength'].default_value = estr
    nt.links.new(p.outputs[0], o.inputs[0]); M[name] = m
lit('anstein', (0.14, 0.11, 0.08), (1.0, 0.70, 0.40), 0.16)              # angestrahlter Naturstein
lit('anziegel', (0.12, 0.03, 0.02), (1.0, 0.42, 0.22), 0.28)             # angestrahlter Backstein
lit('kupfer', (0.05, 0.20, 0.16), (0.08, 0.45, 0.34), 0.22, 0.35, 0.5)   # Patina-Kupfer, Flutlicht
lit('anschiefer', (0.05, 0.055, 0.065), (0.5, 0.55, 0.7), 0.12)

# ---------- Helfer ----------
def blob(name, loc, r, mat, scale=(1, 1, 1), rot=(0, 0, 0), sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Diagonal((*scale, 1.0)))
    return _mk(name, bm, mat, loc, rot, smooth=True)

def rod(name, p0, p1, r, mat, verts=8):
    a, b = Vector(p0), Vector(p1); d = b - a
    return fcone(name, r, r, d.length, (a + b) / 2, mat, verts, d.to_track_quat('Z', 'Y').to_euler())

def wire(name, pts, r=0.005, mat='eisen'):
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = r; cd.bevel_resolution = 1
    sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts): sp.points[i].co = (x, y, z, 1)
    ob = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(ob); cd.materials.append(M[mat]); return ob

def bulbs(name, pts, r=0.035, mat='kette', sub=3):
    bm = bmesh.new()
    for p_ in pts: bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Translation(p_))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(M[mat]); return ob

def swagpt(p0, p1, sag, t):
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t))

def kette(name, p0, p1, sag, spacing=0.4, mats=('kette', 'kette2'), r=0.035, light=0, wire_r=0.004):
    n = max(2, int(math.dist(p0, p1) / spacing)); pts = [swagpt(p0, p1, sag, i / n) for i in range(n + 1)]
    wire(name + '_w', pts, wire_r)
    for mi, mt in enumerate(mats): bulbs(f'{name}_{mi}', pts[mi::len(mats)], r, mt)
    if light:
        mid = swagpt(p0, p1, sag, 0.5)
        l_ = plight((mid[0], mid[1], mid[2] - 0.2), light, (1.0, 0.7, 0.4), 0.3)

def plant(name, x, y, z, h=0.5, ls=0.14, n=12, pot_r=0.18, mats=('blatt2', 'blatt3')):
    fcyl(f'{name}_t', pot_r, 0.3, (x, y, z + 0.15), 'topf', rot=(0, 0, 0), verts=16)
    fcyl(f'{name}_e', pot_r * 0.9, 0.02, (x, y, z + 0.3), 'erde', rot=(0, 0, 0), verts=16)
    if h > 0.6: rod(f'{name}_s', (x, y, z + 0.3), (x, y, z + h * 0.8), 0.018, 'rinde')
    for k in range(n):
        a = 2 * math.pi * k / n + R.uniform(-0.2, 0.2); up = R.uniform(0.3, 1.0); rr = pot_r * (0.7 + 0.8 * (1 - up) + h * 0.15)
        zc = z + 0.3 + h * (0.25 + 0.75 * up)
        blob(f'{name}_l{k}', (x + math.cos(a) * rr, y + math.sin(a) * rr, zc), ls, R.choice(mats), (1.5, 0.45, 0.14), (0, -(0.3 + 0.9 * (1 - up)), a), 1)

def bild(name, loc, w, h, art, sx=1):
    """Bilderrahmen an einer Seitenwand (Normale ±x); sx = Richtung in den Raum (+1 / -1)."""
    x, y, z = loc
    fbox(f'{name}_r', (0.035, w, h), (x, y, z), 'holz', 0.008)
    fbox(f'{name}_p', (0.03, w - 0.07, h - 0.07), (x + sx * 0.006, y, z), 'bild_d')
    a1, a2, a3 = art
    fbox(f'{name}_a', (0.03, (w - 0.07) * 0.9, (h - 0.07) * 0.5), (x + sx * 0.012, y, z - h * 0.12), a1)
    fcyl(f'{name}_s', min(w, h) * 0.17, 0.03, (x + sx * 0.014, y + w * 0.13, z + h * 0.2), a2, rot=(0, math.pi / 2, 0), verts=24)
    fbox(f'{name}_b', (0.03, (w - 0.07) * 0.5, (h - 0.07) * 0.14), (x + sx * 0.015, y - w * 0.08, z - h * 0.2), a3)

# =============== AUSSEN ===============
# --- Girlanden an der Fassade (zwischen den Fensterachsen), Aufhänger-Haken ---
for sgn in (-1, 1):
    for (xa, xb) in [(6.3, 4.05), (4.05, 1.8)]:
        p0 = (sgn * xa, -0.45, 3.58); p1 = (sgn * xb, -0.45, 3.58)
        kette(f'gir{sgn}{xa}', p0, p1, 0.32, 0.26, r=0.03)
    for xh in (6.3, 4.05, 1.8): blob(f'hak{sgn}{xh}', (sgn * xh, -0.4, 3.62), 0.025, 'messing', sub=1)
# --- Ketten quer über die Straße ---
kette('str1', (-4.2, -0.55, 8.9), (-4.2, -14.4, 7.3), 1.3, 0.45, ('kette', 'kette2', 'kette3'), 0.04, 260)
kette('str2', (4.6, -0.55, 8.9), (4.6, -14.4, 7.2), 1.4, 0.45, ('kette', 'kette2', 'kette3'), 0.04, 260)
kette('str3', (-9.5, -0.55, 8.2), (-9.5, -14.4, 7.0), 1.2, 0.45, ('kette', 'kette2', 'kette3'), 0.04, 200)
kette('str4', (9.8, -0.55, 8.2), (9.8, -14.4, 7.0), 1.2, 0.45, ('kette', 'kette2', 'kette3'), 0.04, 200)
# --- Blumenkästen (EG, 1.–2. OG) ---
def blumenkasten(name, x, zb, w):
    fbox(f'{name}_k', (w, 0.2, 0.17), (x, -0.13, zb + 0.085), 'topf', 0.01)
    for i in range(int(w / 0.12)):
        bx = x - w / 2 + 0.07 + i * 0.12 + R.uniform(-0.02, 0.02)
        blob(f'{name}_b{i}', (bx, -0.12 + R.uniform(-0.04, 0.04), zb + 0.22 + R.uniform(0, 0.05)), 0.07, 'blatt2', (1.1, 1.0, 0.7), sub=1)
        blob(f'{name}_f{i}', (bx + R.uniform(-0.03, 0.03), -0.14 + R.uniform(-0.04, 0.02), zb + 0.30 + R.uniform(0, 0.06)), 0.05,
             R.choice(['geranie', 'geranie', 'geranie2', 'blume_w', 'blume_g']), sub=1)
    for i in range(int(w / 0.22)):   # hängende Ranken
        blob(f'{name}_h{i}', (x - w / 2 + 0.1 + i * 0.22, -0.2, zb + 0.06), 0.045, 'blatt3', (0.8, 0.7, 2.0), sub=1)
for ax in (-5.0, -2.5, 2.5, 5.0): blumenkasten(f'bkE{ax}', ax, WZ, 1.15)
for ax in AX:
    blumenkasten(f'bk1_{ax}', ax, Z1 + 0.85, 1.05)
    if ax != 0: blumenkasten(f'bk2_{ax}', ax, Z2 + 0.85, 1.0)
# --- Efeu an den Außenkanten ---
for sgn in (-1, 1):
    for k in range(70):
        zc = R.uniform(0.3, 6.0 if sgn < 0 else 8.3) ** 1.0
        xc = sgn * (6.15 + R.uniform(-0.28, 0.28) + 0.1 * math.sin(zc * 1.7))
        blob(f'efeu{sgn}_{k}', (xc, -0.1 - R.uniform(0, 0.06), zc), R.uniform(0.07, 0.12), R.choice(['blatt2', 'blatt3', 'blatt4']),
             (1.0, 0.35, 0.8), (0, 0, R.uniform(0, 3)), 1)
# --- Bäume am Gehweg mit Lichterkette ---
def baum(name, x, y):
    fcyl(f'{name}_st', 0.13, 3.4, (x, y, 1.7), 'rinde', rot=(0, 0, 0), verts=10)
    pts = []
    for k in range(10):
        a = k * 2.4; rr = R.uniform(0.2, 1.1); zc = 4.2 + R.uniform(-0.2, 2.0)
        blob(f'{name}_k{k}', (x + math.cos(a) * rr, y + math.sin(a) * rr, zc), R.uniform(0.9, 1.3), 'blatt4', sub=2)
    for k in range(42):
        a = R.uniform(0, 6.28); b = R.uniform(0.0, 1.0); rr = 1.2 + R.uniform(0, 0.8)
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr, 3.7 + b * 2.4))
    bulbs(f'{name}_li', pts, 0.04, 'kette')
    l_ = plight((x, y, 4.6), 220, (1.0, 0.72, 0.4), 0.8)
baum('baumL', -8.8, -4.0); baum('baumR', 9.2, -4.0)
# --- Autos ---
def auto(name, x, y, d, mat):
    fbox(f'{name}_k', (4.3, 1.8, 0.62), (x, y, 0.62), mat, 0.18, 4)
    fbox(f'{name}_d', (2.3, 1.62, 0.52), (x - d * 0.25, y, 1.15), mat, 0.2, 4)
    fbox(f'{name}_g', (2.34, 1.64, 0.36), (x - d * 0.25, y, 1.17), 'autoglas', 0.1, 3)
    for sx_ in (-1, 1):
        for sy_ in (-1, 1): fcyl(f'{name}_w{sx_}{sy_}', 0.32, 0.22, (x + sx_ * 1.4, y + sy_ * 0.85, 0.32), 'eisen', verts=20)
        fbox(f'{name}_h{sx_}', (0.06, 0.3, 0.12), (x + d * 2.17, y + sx_ * 0.6, 0.72), 'scheinw', 0.02)
        fbox(f'{name}_t{sx_}', (0.06, 0.34, 0.1), (x - d * 2.17, y + sx_ * 0.6, 0.76), 'schlusslicht', 0.02)
    l_ = plight((x - d * 2.4, y, 0.7), 25, (1.0, 0.1, 0.05), 0.1)
auto('autoA', -7.2, -6.1, 1, 'auto1'); auto('autoB', 8.0, -6.3, -1, 'auto2')
# --- Fahrräder an der Fassade ---
def fahrrad(name, x, y, d=1):
    for wx in (-0.55, 0.55):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.016, major_segments=28, minor_segments=6, location=(x + wx, y, 0.35), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(M['eisen'])
    bb = (x, y, 0.3); st = (x - 0.12, y, 0.95); hd = (x + 0.45, y, 0.9); rh = (x - 0.55, y, 0.35); fh = (x + 0.55, y, 0.35)
    for a_, b_ in [(bb, st), (bb, hd), (st, hd), (st, rh), (bb, rh), (hd, fh)]: rod(f'{name}_r', a_, b_, 0.016, 'rad')
    rod(f'{name}_lb', (hd[0] + 0.02, y - 0.3, hd[2] + 0.12), (hd[0] + 0.02, y + 0.3, hd[2] + 0.12), 0.012, 'eisen')
    fbox(f'{name}_sa', (0.26, 0.12, 0.05), (st[0] - 0.02, y, st[2] + 0.06), 'leder', 0.01)
    fbox(f'{name}_ko', (0.3, 0.36, 0.2), (x + 0.68, y, 0.78), 'leder', 0.01)
    for i in range(5): blob(f'{name}_bl{i}', (x + 0.6 + 0.04 * i, y - 0.12 + 0.06 * i, 0.93), 0.06, R.choice(['blume_g', 'geranie2', 'blume_w']), sub=1)
fahrrad('rad1', -3.95, -0.7); fahrrad('rad2', 3.9, -0.65)

# =============== INNEN: HAUSFLUR ===============
fbox('hf_laeufer', (1.15, HY1 - 1.2, 0.014), (0, (1.0 + HY1) / 2, L0 + 0.007), 'laeufer')
for sx in (-1, 1): fbox(f'hf_lr{sx}', (0.06, HY1 - 1.2, 0.016), (sx * 0.5, (1.0 + HY1) / 2, L0 + 0.008), 'laeufer_rand')
for k, ya in enumerate((1.7, 3.5, 5.3)):
    pic = [('bild_a', 'bild_b', 'bild_c'), ('bild_c', 'bild_d', 'bild_e'), ('bild_b', 'bild_e', 'bild_a')][k]
    bild(f'hfb{k}', (-HX + 0.02, ya + 0.35, L0 + 2.15), 0.6, 0.78, pic, 1)
fbox('hf_spiegel_r', (0.04, 0.7, 1.05), (-HX + 0.02, 5.95, L0 + 1.6), 'messing', 0.012)
fbox('hf_spiegel', (0.03, 0.6, 0.95), (-HX + 0.035, 5.95, L0 + 1.6), 'glas')
for sx in (-1, 1):
    for ys in (1.2, 4.7, 6.5) if sx < 0 else (4.7, 6.5):
        x = sx * (HX - 0.04)
        fbox(f'hfs{sx}{ys}', (0.04, 0.08, 0.2), (x, ys, L0 + 2.3), 'messing', 0.01)
        cone_ops(vertices=12, radius1=0.1, radius2=0.04, depth=0.16, location=(x - sx * 0.1, ys, L0 + 2.42), rotation=(0, 0, 0), mat='schirm')
    for ys in (1.2, 4.7, 6.5):
        l_ = plight((sx * (HX - 0.15), ys, L0 + 2.4), 14, (1.0, 0.72, 0.45), 0.1)
for ly in (2.3, 5.2): fcyl(f'hf_ros{ly}', 0.42, 0.03, (0, ly, 3.88), 'stuck', rot=(0, 0, 0), verts=24)
plant('hf_gummi', -1.22, 0.9, L0, h=1.15, ls=0.17, n=18, pot_r=0.19)  # Ecke am Eingang, nicht vor der Treppe
# Bild + Leuchten über der Briefkasten-/Aushang-Wand (Stopp 2 sieht diese Wand frontal)
bild('hfb_r', (HX - 0.02, 3.1, L0 + 2.62), 0.95, 0.62, ('bild_c', 'bild_b', 'bild_e'), -1)
for ys in (2.2, 4.0):
    fbox(f'hfr{ys}', (0.04, 0.08, 0.2), (HX - 0.04, ys, L0 + 2.55), 'messing', 0.01)
    cone_ops(12, 0.1, 0.04, 0.16, (HX - 0.14, ys, L0 + 2.67), (0, 0, 0), 'schirm')
    plight((HX - 0.25, ys, L0 + 2.6), 16, (1.0, 0.72, 0.45), 0.1)
# Katze auf dem Läufer
cx, cy = 0.45, 5.7; cz = L0 + 0.014
blob('katze_k', (cx, cy, cz + 0.16), 0.15, 'katze', (0.85, 0.95, 1.25), sub=2)
blob('katze_h', (cx, cy - 0.04, cz + 0.37), 0.085, 'katze', (1, 0.95, 0.9), sub=2)
for ex in (-1, 1):
    cone_ops(vertices=4, radius1=0.032, radius2=0.004, depth=0.07, location=(cx + ex * 0.05, cy - 0.03, cz + 0.455), mat='katze')
    blob(f'katze_a{ex}', (cx + ex * 0.034, cy - 0.118, cz + 0.385), 0.012, 'augen', sub=2).visible_glossy = False   # sonst zwei grüne Punkte in den Fliesen
wire('katze_tail', [(cx + 0.1, cy + 0.05, cz + 0.02), (cx + 0.25, cy + 0.04, cz + 0.015), (cx + 0.3, cy - 0.1, cz + 0.02), (cx + 0.26, cy - 0.2, cz + 0.03)], 0.022, 'katze')

# =============== INNEN: TREPPENHAUS ===============
for n in range(4):
    za = LV[n]; zb_ = LV[n + 1] if n < 3 else LA; rise = (zb_ - za) / NST
    # Bilder an beiden Seitenwänden, folgen der Treppe
    for side, ys in ((-1, (8.9, 10.5)), (1, (9.3, 10.9))):
        for j, y in enumerate(ys):
            sv = (y - 8.0) if side < 0 else (3.3 + 2.95 + (11.3 - y))
            zc = za + sv / PL * (zb_ - za) + 1.95
            pic = [('bild_a', 'bild_b', 'bild_c'), ('bild_c', 'bild_d', 'bild_e'), ('bild_b', 'bild_e', 'bild_a'), ('bild_e', 'bild_b', 'bild_d')][(n + j + (side > 0)) % 4]
            bild(f'thb{n}{side}{j}', (side * (TX - 0.02), y, zc), 0.5 + 0.1 * ((n + j) % 3), 0.66 + 0.08 * ((n + j) % 2), pic, -side)
    if n < 3:
        plant(f'thp{n}a', -1.95, 7.55, zb_, h=0.55, ls=0.15, n=12)
        plant(f'thp{n}b', 1.95, 7.55, zb_, h=0.35 + 0.2 * (n % 2), ls=0.13, n=10, mats=('blatt3', 'blatt2'))
        for sx in (-1, 1):   # Kranz an manchen Wohnungstüren + Schuhe
            dx = sx * 1.3
            if (n + (sx > 0)) % 2 == 0:
                bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.032, major_segments=20, minor_segments=6, location=(dx, TY0 + 0.1, zb_ + 1.86), rotation=(math.pi / 2, 0, 0))
                bpy.context.object.data.materials.append(M['blatt2'])
                for q in range(6): blob(f'kr{n}{sx}{q}', (dx + math.cos(q) * 0.13, TY0 + 0.12, zb_ + 1.86 + math.sin(q) * 0.13), 0.022, 'geranie', sub=1)
                fbox(f'krs{n}{sx}', (0.1, 0.02, 0.05), (dx, TY0 + 0.12, zb_ + 1.72), 'geranie', 0.005)
            else:
                fbox(f'sch{n}{sx}a', (0.12, 0.28, 0.08), (dx + 0.25, TY0 + 0.3, zb_ + 0.05), 'leder', 0.03)
                fbox(f'sch{n}{sx}b', (0.12, 0.28, 0.08), (dx + 0.4, TY0 + 0.32, zb_ + 0.05), 'leder', 0.03)
# Wandleuchten im Treppenhaus
for n in range(4):
    zb_ = LV[n + 1] if n < 3 else LA
    for sx in (-1, 1):
        x = sx * (TX - 0.04)
        fbox(f'ths{n}{sx}', (0.04, 0.08, 0.2), (x, 10.0, LV[n] + 3.2), 'messing', 0.01)
        cone_ops(vertices=12, radius1=0.1, radius2=0.04, depth=0.16, location=(x - sx * 0.1, 10.0, LV[n] + 3.32), mat='schirm')
        l_ = plight((x - sx * 0.2, 10.0, LV[n] + 3.3), 22, (1.0, 0.72, 0.45), 0.1)

# =============== DACHBODEN ===============
for py in (3.2, 8.8):
    for i in range(-3, 3):
        mitte = i in (-1, 0)      # in der Mitte straff an der Pfette, sonst hängt sie der Kamera vor der Linse
        kette(f'dbk{py}{i}', (i * 1.9, py + (0.1 if mitte else 0.02), LA + 2.12), ((i + 1) * 1.9, py + (0.1 if mitte else 0.02), LA + 2.12), 0.02 if mitte else 0.34, 0.3, ('kette', 'kette2'), 0.028 if mitte else 0.032, 14)
fbox('db_teppich', (2.4, 3.4, 0.018), (0, 4.3, LA + 0.009), 'teppich')
fbox('db_teppich_i', (2.0, 3.0, 0.02), (0, 4.3, LA + 0.01), 'teppich2')
fbox('db_teppich_m', (1.5, 2.5, 0.022), (0, 4.3, LA + 0.011), 'teppich3')
# Sessel + Stehlampe + Pflanze am Fenster
SX_, SY_ = -2.0, 2.9
fbox('sess_s', (0.75, 0.75, 0.3), (SX_, SY_, LA + 0.3), 'sessel', 0.06, 3)
fbox('sess_r', (0.18, 0.75, 0.7), (SX_ - 0.3, SY_, LA + 0.65), 'sessel', 0.06, 3)
for sy_ in (-1, 1): fbox(f'sess_a{sy_}', (0.7, 0.14, 0.45), (SX_ - 0.02, SY_ + sy_ * 0.4, LA + 0.45), 'sessel', 0.05, 3)
for sx_, sy_ in [(-1, -1), (-1, 1), (1, -1), (1, 1)]: fcyl(f'sess_f{sx_}{sy_}', 0.03, 0.15, (SX_ + sx_ * 0.3, SY_ + sy_ * 0.3, LA + 0.075), 'holz', rot=(0, 0, 0), verts=8)
rod('lampe_stab', (-3.1, 2.4, LA), (-3.1, 2.4, LA + 1.55), 0.015, 'messing')
cone_ops(vertices=20, radius1=0.24, radius2=0.14, depth=0.3, location=(-3.1, 2.4, LA + 1.65), mat='schirm')
l_ = plight((-3.1, 2.4, LA + 1.6), 90, (1.0, 0.7, 0.42), 0.2)
plant('db_pf', -2.6, 4.0, LA + 0.53, h=0.45, ls=0.13, n=10)
# Koffer
for i, (kx, ky, kz, ks) in enumerate([(2.7, 2.2, 0, 1.0), (2.75, 2.25, 0.2, 0.8), (1.9, 2.0, 0, 0.7)]):
    fbox(f'koffer{i}', (0.7 * ks, 0.45 * ks, 0.2 * ks), (kx, ky, LA + 0.1 * ks + kz), 'leder', 0.03)
    for cs in (-1, 1): fbox(f'kofferc{i}{cs}', (0.04, 0.02, 0.04), (kx + cs * 0.2 * ks, ky - 0.23 * ks, LA + 0.12 * ks + kz), 'messing')
# Wäscheleine (links)
kette('wasch', (-5.7, 6.2, LA + 2.18), (-1.9, 6.2, LA + 2.18), 0.22, 0.38, ('eisen',), 0.004, 0, 0.007)
for i, (wx, wm, ww, wh) in enumerate([(-5.2, 'wasche1', 0.5, 0.65), (-4.6, 'wasche2', 0.42, 0.55), (-3.95, 'wasche3', 0.9, 0.85), (-3.0, 'wasche1', 0.45, 0.6), (-2.45, 'wasche2', 0.4, 0.5)]):
    t_ = (wx + 5.7) / 3.8; zz_ = LA + 2.18 - 0.22 * 4 * t_ * (1 - t_)
    o_ = fbox(f'wasche{i}', (ww, 0.025, wh), (wx, 6.2, zz_ - wh / 2 - 0.02), wm, 0.008); o_.rotation_euler = (0, 0, R.uniform(-0.1, 0.1))
# angelehnte Bilder
for i, (bx_, by_, bw_, bh_) in enumerate([(4.7, 8.3, 0.7, 0.9), (5.2, 8.0, 0.55, 0.7), (-5.0, 8.4, 0.8, 1.0)]):
    o_ = fbox(f'lehn{i}', (bw_, 0.04, bh_), (bx_, by_, LA + bh_ / 2), 'holz', 0.01); o_.rotation_euler = (math.radians(-12), 0, math.radians(R.uniform(-6, 6)))
    o_ = fbox(f'lehnb{i}', (bw_ - 0.1, 0.03, bh_ - 0.1), (bx_, by_ + 0.01, LA + bh_ / 2 + 0.01), ['bild_a', 'bild_b', 'bild_c'][i]); o_.rotation_euler = (math.radians(-12), 0, math.radians(R.uniform(-6, 6)))
# kleine Lichterkette am unteren Futter des Dachfensters: die Kamera fliegt dicht darüber, eine leere weiße Fläche wäre langweilig
_ca, _sa = math.cos(ang_v), math.sin(ang_v)
def _df(u, v, h): return (u, SKY_Y + v * _ca - h * _sa, SKY_Z + 0.12 + v * _sa + h * _ca)
_p = [_df(-0.62 + k * 0.1033, -0.755, -0.05 - 0.05 * abs(math.sin(k * math.pi / 4))) for k in range(13)]
wire('df_kette_w', _p, 0.003); bulbs('df_kette', _p, 0.013, 'kette')
for k in range(46):
    a_ = Vector(_p[k % 12]).lerp(Vector(_p[k % 12 + 1]), R.random())
    blob(f'df_z{k}', a_, 0.03, R.choice(['blatt2', 'blatt4']), (1.5, 0.35, 0.12), (R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(0, 6)), 1)
