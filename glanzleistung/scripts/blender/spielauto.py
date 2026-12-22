# Auto für die Quersteher-Challenge: aus m6.glb (obviously.csmx, CC BY 4.0) ein leichtes Modell mit wenigen Gruppen.
# Aufruf: python spielauto.py   (bpy installiert) -> public/media/quersteher/auto.glb
# Gruppen (Objektnamen = Schlüssel in car.js): paint, glass, chrome, dark, tan, front, rear, wheel (ein Rad, wird 4x gesetzt)
import bpy, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(f'{HERE}/../../..')
sys.path.insert(0, f'{ROOT}/_blender/bay-film/v4/scripts')
import car_m6; car_m6.GLB = f'{ROOT}/_blender/bay-film/v4/assets/m6.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
car, spins, meshes, wr = car_m6.import_car()
bpy.context.view_layer.update()
TARGET = dict(paint=11000, glass=700, chrome=1600, dark=5200, tan=2200, front=900, rear=700, wheel=2600)
def group(o, m):
    n = (m.name if m else '').lower(); on = o.name.lower()
    if m and m.get('is_paint'): return 'paint'
    if 'glass' in n: return 'glass'
    if any(k in n for k in ('dlr_lights', 'whitelight', 'lightbulb')): return 'front'
    if n.startswith(('red', 'colored', 'cover', 'gls_redrear')): return 'rear'
    if any(k in n for k in ('chrome', 'steel', 'material.030')): return 'chrome'
    if m and m.node_tree and m.node_tree.nodes.get('Principled BSDF'):
        c = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        if c[0] > .25 and c[0] < .4 and c[2] < .2: return 'tan'
    return 'dark'
wheel_objs = set()
for s in spins:
    for c in s.children_recursive: wheel_objs.add(c)
buckets = {k: [] for k in TARGET}; roh = {k: [] for k in TARGET}   # roh: große glatte Flächen, die das Ausdünnen zerreißen würde (Verdeckkasten, Heckklappe); report = {}
def tris(o, only=None):
    me = o.data; me.calc_loop_triangles(); return me
wheels = []
for s in spins:
    p = s.matrix_world.translation; wheels.append([round(p.x, 3), round(p.y, 3), round(p.z, 3)])
s0 = min(spins, key=lambda s: (-s.matrix_world.translation.x, s.matrix_world.translation.y))
c0 = s0.matrix_world.translation.copy()
import collections
stat = collections.Counter(); ext = {}
for o in meshes:
    if o.name not in bpy.data.objects: continue
    me = o.data; me.calc_loop_triangles()
    V = np.array([tuple(o.matrix_world @ v.co) for v in me.vertices])
    if not len(V): continue
    if o in wheel_objs:
        if o not in set(s0.children_recursive): continue
        T = np.array([t.vertices for t in me.loop_triangles]); isT = o.name.startswith('TYRE')
        buckets['wheel'].append((V - np.array(c0), T, 0.0 if isT else 1.0)); continue
    by = {}
    for t in me.loop_triangles:
        m = me.materials[t.material_index] if me.materials else None
        g = group(o, m)
        if g in ('front', 'rear'):   # Leuchten nach Lage trennen, rote Teile im Innenraum zählen nicht
            x = float(V[list(t.vertices), 0].mean()); g = 'front' if x > 1.6 and g == 'front' else 'rear' if x < -1.7 and float(V[list(t.vertices), 2].mean()) > .5 else 'chrome' if x < -1.7 else 'dark'
        by.setdefault(g, []).append(t.vertices[:])
        stat[(group(o, m), m.name if m else '-')] += 1
    for g, T in by.items():
        T = np.array(T); u, inv = np.unique(T, return_inverse=True)
        ist = o.name.startswith(('Object_38_', 'Object_195_'))
        if o.name.startswith('Object_195_'): g = 'paint'   # Heckklappe
        (roh if ist else buckets)[g].append((V[u], inv.reshape(-1, 3), 0.0))
        if ist: print('ROH', o.name, len(T), V[u].min(0).round(2), V[u].max(0).round(2))
for (g, m), n in stat.most_common(70): print(g, m, n)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
out = []
for g, parts in buckets.items():
    if not parts: print('LEER', g); continue
    vs, fs, cs, k = [], [], [], 0
    for V, T, c in parts: vs.append(V); fs.append(T + k); k += len(V); cs += [c] * len(V)
    me = bpy.data.meshes.new(g); me.from_pydata(np.vstack(vs).tolist(), [], np.vstack(fs).tolist()); me.update()
    if g == 'wheel':
        a = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
        for i, c in enumerate(cs): a.data[i].color = (c, c, c, 1)
    o = bpy.data.objects.new(g, me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    w = o.modifiers.new('w', 'WELD'); w.merge_threshold = 0.0015
    n0 = len(fs) and sum(len(f) for f in fs)
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, TARGET[g] / n0)
    for m in ('w', 'd'): bpy.ops.object.modifier_apply(modifier=m)
    for V, T, _ in roh[g]:   # unausgedünnte Flächen anhängen
        m2 = bpy.data.meshes.new('roh'); m2.from_pydata(V.tolist(), [], T.tolist()); m2.update(); o2 = bpy.data.objects.new('roh', m2); bpy.context.scene.collection.objects.link(o2); o2.select_set(True)
    if roh[g]: bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    # (Modifikator «Smooth by Angle» fest rechnen)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    o.select_set(False); out.append(o); print(g, n0, '->', len(o.data.polygons), [round(x, 2) for x in o.dimensions])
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
print('OK', os.path.getsize(dst))
