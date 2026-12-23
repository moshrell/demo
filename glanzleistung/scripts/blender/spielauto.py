# Auto für die Quersteher-Challenge: aus m6.glb (obviously.csmx, CC BY 4.0) ein leichtes Modell mit wenigen Gruppen.
# Aufruf: python spielauto.py   (bpy installiert) -> public/media/quersteher/auto.glb
# Gruppen (Objektnamen = Schlüssel in auto.js): paint, glass, lens, chrome, dark, tan, front, rear, felge + reifen (ein Rad, wird 4x gesetzt), lod (geparkte Autos)
import bpy, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(f'{HERE}/../../..')
sys.path.insert(0, f'{ROOT}/_blender/bay-film/v4/scripts')
import car_m6; car_m6.GLB = f'{ROOT}/_blender/bay-film/v4/assets/m6.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
car, spins, meshes, wr = car_m6.import_car()
bpy.context.view_layer.update()
# Regeln nach Bauteil (Namensanfang): Gruppe, Anteil der Flächen (1 = unverändert). Was fehlt, ist unsichtbar (Motor, Instrumente, Verkleidung innen) und fällt weg.
# Früher wurde alles zusammen ausgedünnt: Motor und Armaturen fraßen das Budget, Türen, Reifen und Scheibe zerrissen.
REGEL = [
    ('Object_121_', 'paint', 1), ('Object_40_', 'paint', 1), ('Object_48_', 'paint', 1), ('Object_58_', 'paint', 1), ('Object_90_', 'paint', 1), ('Object_92_', 'paint', 1), ('Object_171_', 'paint', 1),
    ('Object_173_', 'paint', 1), ('Object_195_', 'paint', 1), ('Object_197_', 'paint', 1), ('doorrf_a', 'paint', .5), ('doorhandle', 'paint', .22), ('wingmirrorl_a_SUB1', 'paint', .22), ('wingmirrorr_a_SUB1', 'paint', .22),
    ('hoodliner_a_backfacingGeo_0_body', 'paint', .7),   # heißt Liner, ist aber die Motorhaube
    ('Object_38_', 'dark', 1), ('Object_16_', 'dark', 1), ('Object_80_', 'dark', 1), ('Object_84_', 'dark', 1), ('Object_165_', 'paint', 1), ('body_a_', 'dark', 1), ('bumperf_a_', 'dark', 1), ('fenders_a_', 'dark', 1), ('hood_a_', 'dark', .5),
    ('mirrorbase', 'dark', .3), ('wingmirror', 'dark', .3), ('cooler_', 'dark', 1), ('doorjambrf_a_SUB1', 'dark', 1), ('glassf_a_SUB0', 'dark', 1), ('dashpad_a_SUB8', 'dark', .3), ('dashpad_a_SUB1', 'dark', 1), ('dashstructure_a_SUB9', 'dark', .3),
    ('steeringwheel_a_SUB7', 'dark', .25), ('steeringwheel_a_SUB8', 'dark', 1), ('steeringwheel_a_SUB6', 'chrome', .5), ('centerconsolebezels_a_SUB8', 'dark', .4), ('wipers_a_SUB0', 'dark', .3), ('parcelshelf_a_SUB6', 'dark', 1),
    ('seatl_a_SUB9', 'dark', .3), ('seatl_a_SUB11', 'tan', .5), ('parcelshelf_a_SUB9', 'tan', .8), ('doorcardrf_a_SUB6', 'tan', .8), ('doorcardrf_a_SUB4', 'dark', .6), ('doorcardlf_a_SUB4', 'dark', .5), ('floor_a_SUB5', 'dark', 1), ('floor_a_SUB11', 'tan', 1),
    ('glassf_a_SUB1', 'glass', 1), ('glasslhl_a_SUB0', 'lens', .6), ('glassrhl_a_SUB0', 'lens', .6),
    ('headlightl_a_SUB9', 'front', .8), ('headlightr_a_SUB9', 'front', .8), ('headlightl_a_SUB3', 'front', 1), ('headlightr_a_SUB3', 'front', 1), ('headlightl_a_SUB4', 'front', 1), ('headlightr_a_SUB4', 'front', 1),
    ('headlightl_a_SUB5', 'dark', .6), ('headlightr_a_SUB5', 'dark', .6), ('headlightl_a_SUB7', 'chrome', .4), ('headlightr_a_SUB7', 'chrome', .4),
    ('glassrtl_a_SUB0', 'rear', .6), ('glassctl_a_SUB0', 'rear', 1), ('taillightc_a_SUB0', 'rear', 1), ('Object_183_', 'rear', 1), ('hrom00', 'chrome', 1), ('vehicle_generic', 'chrome', 1), ('Object_169_', 'chrome', .8), ('Object_66_', 'chrome', 1), ('Object_68_', 'chrome', 1), ('car_bmw_m6_2008_Mesh:M_Opaque_Chro', 'chrome', 1),
]
GR = ['paint', 'glass', 'lens', 'chrome', 'dark', 'tan', 'front', 'rear', 'felge', 'reifen']
teile = {g: [] for g in GR}
wheel_objs = {c for s in spins for c in s.children_recursive}
wheels = [[round(v, 3) for v in s.matrix_world.translation] for s in spins]
s0 = min(spins, key=lambda s: (-s.matrix_world.translation.x, s.matrix_world.translation.y)); c0 = s0.matrix_world.translation.copy()   # rechtes Vorderrad, wird viermal gesetzt
def nimm(o, g, r, mitte=None):
    me = o.data; me.calc_loop_triangles(); V = np.array([tuple(o.matrix_world @ v.co) for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles])
    if mitte is not None: V = V - np.array(mitte)
    m2 = bpy.data.meshes.new(g); m2.from_pydata(V.tolist(), [], T.tolist()); m2.update(); n = bpy.data.objects.new('T_' + g, m2); bpy.context.scene.collection.objects.link(n); teile[g].append(n)
    bpy.context.view_layer.objects.active = n; w = n.modifiers.new('w', 'WELD'); w.merge_threshold = .0006; bpy.ops.object.modifier_apply(modifier='w')
    if r < 1: d = n.modifiers.new('d', 'DECIMATE'); d.ratio = r; bpy.ops.object.modifier_apply(modifier='d')
for o in meshes:
    if o.name not in bpy.data.objects or not len(o.data.vertices): continue
    if o in wheel_objs:
        if o in set(s0.children_recursive):
            if o.name.startswith('TYRE'): nimm(o, 'reifen', .5, c0)
            elif o.name.startswith('Object_7'): nimm(o, 'felge', .055, c0)
            elif o.name.startswith('Object_9'): nimm(o, 'felge', .02, c0)
            elif o.name.startswith('Object_29'): nimm(o, 'felge', 1, c0)
        continue
    for pre, g, r in REGEL:
        if o.name.startswith(pre): nimm(o, g, r); break
import bmesh
def loecher(o):   # kleine offene Löcher im Blech (Sensoren, Abschleppöse) schließen
    bm = bmesh.new(); bm.from_mesh(o.data); rand = {e for e in bm.edges if e.is_boundary}; n = 0
    while rand:
        e0 = rand.pop(); grp = {e0}; st = [e0]
        while st:
            e = st.pop()
            for v in e.verts:
                for f in v.link_edges:
                    if f in rand: rand.discard(f); grp.add(f); st.append(f)
        if len(grp) < 60 and sum(e.calc_length() for e in grp) < .3:
            try: bmesh.ops.triangle_fill(bm, use_beauty=True, edges=list(grp)); n += 1
            except Exception as ex: print('Loch offen', ex)
    bm.to_mesh(o.data); bm.free(); return n
print('Löcher gefüllt', sum(loecher(o) for o in teile['paint']))
def bogen(cx, cz, s, y0=.50, y1=.90, r=.395, n=14):   # Innenkotflügel: halbe dunkle Trommel über jedem Rad
    V, F = [], []
    for i in range(n + 1):
        a = math.radians(-12 + 204 * i / n); V += [(cx + r * math.cos(a), s * y0, cz + r * math.sin(a)), (cx + r * math.cos(a), s * y1, cz + r * math.sin(a))]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    k = len(V); V.append((cx, s * y0, cz)); F += [(k, 2 * i, 2 * i + 2) for i in range(n)]
    me = bpy.data.meshes.new('b'); me.from_pydata(V, [], F); o = bpy.data.objects.new('T_dark', me); bpy.context.scene.collection.objects.link(o); teile['dark'].append(o)
for w in wheels: bogen(w[0], .345, 1 if w[1] > 0 else -1, y1=.86)
def klotz(x0, x1, y1, z0, z1):   # dunkle Füllkörper: Boden, Radhäuser, Motorraum, Kühlergitter (sonst sieht man hindurch)
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, -y1), (x1, -y1), (x1, y1), (x0, y1))]; F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new('k'); me.from_pydata(V, [], F); o = bpy.data.objects.new('T_dark', me); bpy.context.scene.collection.objects.link(o); teile['dark'].append(o)
klotz(-1.25, .95, .74, .20, .30); klotz(-2.25, -1.0, .60, .20, .62); klotz(.8, 2.08, .58, .18, .66); klotz(1.9, 2.17, .43, .22, .37)
# Lage für Emblem (Haube) und Kennzeichen (Heck): Strahl auf das Blech
bpy.context.view_layer.update()
def treffer(p, d):
    best = None
    for o in teile['paint']:
        ok, l, n, _ = o.ray_cast(p, d)
        if ok and (best is None or (l - Vector(p)).length < (best[0] - Vector(p)).length): best = (l, n)
    return best
from mathutils import Vector
for nm, p, d in [('Haube', (x, 0, 2), (0, 0, -1)) for x in (2.0, 2.05, 2.1, 2.15)] + [('Heck', (-4, 0, z), (1, 0, 0)) for z in (.42, .48, .54, .6, .66, .75, .8, .85, .9)]:
    t = treffer(p, Vector(d)); print('LAGE', nm, p, t and [round(v, 3) for v in t[0]], t and [round(v, 2) for v in t[1]])
alt = [o for o in bpy.data.objects if not o.name.startswith('T_')]
for o in alt: bpy.data.objects.remove(o, do_unlink=True)
out = []; ges = 0
for g in GR:
    if not teile[g]: print('LEER', g); continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in teile[g]: o.select_set(True)
    bpy.context.view_layer.objects.active = teile[g][0]
    if len(teile[g]) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = g
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    o.select_set(False); out.append(o); o.data.calc_loop_triangles(); n = len(o.data.loop_triangles); ges += n; print(g, len(teile[g]), 'Teile ->', n)
print('Hauptauto', ges)
# Geparktes Auto: schlichtes Coupé aus Querschnitten (Ausdünnen des M6 auf so wenige Flächen zerreißt die Karosserie)
W1, D, G, RED, LT = (1, 1, 1), (.02, .02, .025), (.05, .07, .09), (.6, .02, .03), (.85, .85, .8)
V, F, K = [], [], []
def loft(secs, col, dach=None):   # secs: (x, halbe Breite unten/oben, z unten, z oben)
    for i, (x, w0, w1, z0, z1) in enumerate(secs):
        k = len(V); V.extend([(x, -w0, z0), (x, -w1, z1), (x, w1, z1), (x, w0, z0)])
        if i:
            for q in range(3): F.append((k - 4 + q, k + q, k + q + 1, k - 3 + q)); K.append((dach or col) if q == 1 else col)
    k = len(V); F.append((k - 4, k - 1, k - 2, k - 3)); K.append(col); k0 = k - 4 * len(secs); F.append((k0, k0 + 1, k0 + 2, k0 + 3)); K.append(col)
loft([(-2.4, .72, .70, .42, .70), (-2.32, .86, .80, .26, .92), (-1.9, .92, .86, .22, .98), (-1.0, .93, .88, .20, .96), (.6, .93, .88, .20, .93), (1.3, .92, .85, .20, .88), (2.05, .88, .78, .22, .78), (2.38, .78, .68, .28, .62)], W1)
loft([(-1.75, .80, .72, .95, .98), (-1.0, .80, .60, .95, 1.30), (-.2, .80, .62, .93, 1.36), (.35, .80, .60, .92, 1.30), (1.05, .80, .72, .88, .92)], G)
loft([(-.95, .58, .57, 1.30, 1.335), (-.2, .60, .59, 1.355, 1.385), (.3, .58, .57, 1.30, 1.335)], W1)
def kiste(x, y, z, sx, sy, sz, col):
    k = len(V); V.extend([(x + a * sx, y + b_ * sy, z + c * sz) for c in (-1, 1) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): F.append(tuple(k + i for i in f)); K.append(col)
for y in (-.58, .58): kiste(-2.36, y, .74, .05, .2, .07, RED); kiste(2.24, y, .64, .08, .18, .06, LT)
for w in wheels:
    n = 10; k = len(V); V.extend([(w[0] + .335 * math.cos(i * math.tau / n), (1 if w[1] > 0 else -1) * dy, .335 + .335 * math.sin(i * math.tau / n)) for dy in (.70, .955) for i in range(n)])
    for i in range(n): F.append((k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i)); K.append(D)
    F.append(tuple(k + n + i for i in range(n))); K.append((.16, .17, .18))
me = bpy.data.meshes.new('lod'); me.from_pydata(V, [], F); me.update()
a = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for p in me.polygons:
    for l in p.loop_indices: a.data[l].color = (*K[p.index], 1)
o = bpy.data.objects.new('lod', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32)); [bpy.ops.object.modifier_apply(modifier=m.name) for m in list(o.modifiers)]; o.select_set(False); out.append(o); print('lod', len(o.data.polygons))
for o in out: o.data.validate()
print('Räder', wheels, 'Radius', wr)
for o in out: o.select_set(True)
dst = sys.argv[-1] if sys.argv[-1].endswith('.glb') else f'{ROOT}/glanzleistung/public/media/quersteher/auto.glb'
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_materials='NONE', export_texcoords=False, export_vertex_color='ACTIVE', export_yup=True)
os.system(f'npx --yes @gltf-transform/cli@4 quantize "{dst}" "{dst}"')   # kleinere Zahlenformate, kein Decoder nötig
print('OK', os.path.getsize(dst))
