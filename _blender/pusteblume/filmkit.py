"""filmkit: общие функции для Blender-сцен из кода. Проверено на bpy 5.0.1 (как на ПК Степана) и 5.3.1.

Подключение в build.py сцены (путь считается от файла, работает в облаке и на ПК):
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import filmkit as fk
Файл скопировать рядом с build.py: на ПК уходит только папка сцены, а не весь репозиторий.

    A = fk.args(out='out', w=540, h=960, spp=16, frames='all', gpu=0)   # key=value после «--» или просто key=value
    sc = fk.reset(seed=7)
    ... сцена ...
    fk.setup(sc, A)
    fk.bake_modifiers()
    fk.check_images()
    fk.render(sc, A, total=150, pose=lambda f: ...)
"""
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector


OUT = None


def fail(msg):
    """Остановиться и оставить причину рядом с кадрами: на ПК лог окна Claude не видит, а файл видит."""
    if OUT:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, 'fehler.txt'), 'w', encoding='utf-8').write(msg)
    print('Error:', msg, flush=True)
    raise SystemExit(1)


def _hook(tp, val, tb):
    import traceback
    s = ''.join(traceback.format_exception(tp, val, tb))
    print(s, flush=True)
    if OUT:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, 'fehler.txt'), 'w', encoding='utf-8').write(s)


def args(**defaults):
    """key=value с типом из значения по умолчанию. Опечатка в ключе = ошибка, а не тихий рендер не того."""
    global OUT
    sys.excepthook = _hook
    raw = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = dict(defaults)
    for a in raw:
        k, eq, v = a.partition('=')
        if not eq or k not in out:
            fail(f'неизвестный аргумент {a!r}; есть: {", ".join(out)}')
        out[k] = type(defaults[k])(v)
    if 'out' in out:
        OUT = out['out'] = os.path.abspath(out['out'])   # относительный путь Blender на Windows понимает как C:\...
    return type('Args', (), out)()


def reset(seed=7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)                              # одинаковая сцена в облаке и на ПК, при каждом запуске
    return bpy.context.scene


def material(name, rgb, rough=0.6, metal=0.0, **inputs):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) or nt.nodes.new('ShaderNodeBsdfPrincipled')
    o = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
    if not o.inputs['Surface'].is_linked:
        nt.links.new(p.outputs[0], o.inputs['Surface'])
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    for k, v in inputs.items():                    # material(..., Transmission_Weight=1, IOR=1.47)
        p.inputs[k.replace('_', ' ')].default_value = v
    return m


def box(name, size, loc, mat=None, bevel=0.0, parent=None):
    """Брусок без bpy.ops: в большой сцене каждый bpy.ops стоит около 0,1 с, сборка растягивается на минуты."""
    x, y, z = (s / 2 for s in size)
    v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if bevel:                                      # без фаски край не ловит блик и предмет выглядит пластиковым
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments = bevel, 3
    if parent:
        o.parent = parent
    return o


def camera(sc, loc, target, lens=35, portrait=None):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(c)
    c.data.lens = lens
    if portrait is not None:
        c.data.sensor_fit = 'VERTICAL' if portrait else 'HORIZONTAL'
    aim(c, loc, target)
    sc.camera = c
    return c


def aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def fcurves(o):
    """Кривые анимации: в Blender 5 у action нет .fcurves, они в слоях."""
    a = o.animation_data.action
    if getattr(a, 'layers', None):
        return [fc for st in a.layers[0].strips for cb in st.channelbags for fc in cb.fcurves]
    return list(a.fcurves)


def use_gpu(sc):
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try:
                pr.compute_device_type = t
            except TypeError:
                continue
            pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == t
                sc.cycles.device = 'GPU'
                print('DEVICE', t, flush=True)
                return True
    except Exception as e:
        print('GPU', e, flush=True)
    fail('Видеокарта не найдена. Чистовой рендер на процессоре не запускаю: это часы впустую.')


def setup(sc, A, transparent=False, look='AgX - Medium High Contrast', exposure=0.0, bounces=6):
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    if getattr(A, 'gpu', 0):
        use_gpu(sc)
    cy.samples = A.spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03 if A.spp <= 64 else 0.012
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = bounces
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8                   # одиночные яркие точки
    cy.seed = 0                                    # одинаковый шум во всех кадрах: неподвижное не мерцает
    cy.use_animated_seed = False
    r = sc.render
    r.use_persistent_data = True                   # не собирать сцену заново на каждый кадр
    r.resolution_x, r.resolution_y, r.resolution_percentage = A.w, A.h, 100
    r.film_transparent = transparent
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    r.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure


def data_pass(sc):
    """Маски, номера деталей, порядок появления: один сэмпл, без сглаживания цвета и шумодава, иначе числа портятся."""
    cy = sc.cycles
    cy.samples, cy.max_bounces = 1, 0
    cy.use_denoising = cy.use_adaptive_sampling = False
    sc.render.filter_size = 0.01
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'Standard', 'None', 0
    if sc.world and sc.world.node_tree:
        for n in sc.world.node_tree.nodes:
            if n.type == 'BACKGROUND':
                n.inputs['Strength'].default_value = 0


def glow(sc, strength=0.3, threshold=1.0, size=0.4):
    """Мягкое свечение ламп. В Blender 5 scene.node_tree и узел Composite убраны: старый код 4.x здесь падает."""
    t = bpy.data.node_groups.new('post', 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl, gl, out = (t.nodes.new(n) for n in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'NodeGroupOutput'))
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Threshold'].default_value = threshold
    gl.inputs['Strength'].default_value = strength
    gl.inputs['Size'].default_value = size
    t.links.new(rl.outputs['Image'], gl.inputs['Image'])
    t.links.new(gl.outputs['Image'], out.inputs[0])
    sc.compositing_node_group = t


def bake_modifiers():
    """Булевы операции и фаски превратить в готовую сетку, иначе Blender считает их на каждом кадре (было 50 с вместо 9)."""
    dg = bpy.context.evaluated_depsgraph_get()
    todo = [o for o in bpy.data.objects if o.type == 'MESH' and o.modifiers]
    done = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for o in todo]
    for o, me in done:
        o.modifiers.clear()
        o.data = me
    print('BAKED', len(done), flush=True)


def check_images():
    """Потерянная текстура даёт чёрный или розовый материал и чужую яркость всей сцены. Лучше упасть сразу."""
    bad = []
    for i in bpy.data.images:
        if i.source == 'FILE' and not i.packed_file and not os.path.isfile(bpy.path.abspath(i.filepath)):
            bad.append(i.filepath)
    if bad:
        fail('Нет текстур:\n  ' + '\n  '.join(bad))


def project(sc, co):
    """Точка сцены -> доли кадра (x вправо, y вниз). Для кнопок и подписей поверх рендера."""
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(sc, sc.camera, Vector(co))
    return [round(v.x, 4), round(1 - v.y, 4)]


def rect(sc, o):
    p = [project(sc, o.matrix_world @ Vector(c)) for c in o.bound_box]
    x, y = [a[0] for a in p], [a[1] for a in p]
    return [min(x), min(y), max(x), max(y)]


def pick(sel, total):
    if sel == 'all':
        return list(range(total))
    r = []
    for s in sel.split(','):
        a, d, b = s.partition('-')
        b, _, st = b.partition(':')
        r += range(int(a), int(b) + 1, int(st or 1)) if d else [int(a)]
    return [f for f in r if f < total]             # 'all' | '0,75,149' | '0-149:10'


def render(sc, A, total, pose, prefix=''):
    """Кадры 0..total-1. pose(f) полностью ставит сцену: кадр зависит только от номера, поэтому считается в любом порядке.
    Готовые пропускаются. Пишем в .part и переименовываем: оборванный кадр не примут за готовый."""
    os.makedirs(A.out, exist_ok=True)
    if os.path.exists(os.path.join(A.out, 'fehler.txt')):
        os.remove(os.path.join(A.out, 'fehler.txt'))
    todo = [f for f in pick(A.frames, total) if not os.path.exists(os.path.join(A.out, f'{prefix}{f:04d}.png'))]
    t0 = time.time()
    for n, f in enumerate(todo, 1):
        fp = os.path.join(A.out, f'{prefix}{f:04d}.png')
        pose(f)
        bpy.context.view_layer.update()
        sc.render.filepath = fp[:-4] + '.part.png'
        bpy.ops.render.render(write_still=True)
        os.replace(sc.render.filepath, fp)
        per = (time.time() - t0) / n
        line = f'FRAME {n}/{len(todo)}  #{f}  {per:.1f} s/kadr  ostalos {per * (len(todo) - n) / 60:.0f} min'
        print(line, flush=True)
        open(os.path.join(A.out, 'status.txt'), 'w').write(line)
    print('DONE', A.out, flush=True)


def dump(path, data):
    json.dump(data, open(path, 'w'), indent=1)


def equal_steps(total, pose, points, sc, w, h, grid=400):
    """Время каждого кадра так, чтобы картинка между соседними кадрами менялась одинаково (а не время).
    pose(t), t в 0..1; points() -> список точек сцены, за которыми следит глаз. Возвращает t[0..total-1]; сохранить рядом с кадрами."""
    acc, prev = [0.0], None
    for i in range(grid + 1):
        pose(i / grid)
        bpy.context.view_layer.update()
        cur = [(x * w, y * h) for x, y in (project(sc, p) for p in points())]
        if prev:
            d = sorted(math.dist(a, b) for a, b in zip(prev, cur))
            acc.append(acc[-1] + d[int(len(d) * 0.9)] + 1e-6)
        prev = cur
    out, j = [], 0
    for f in range(total):
        s = acc[-1] * f / (total - 1)
        while j < grid - 1 and acc[j + 1] < s:
            j += 1
        out.append(round(min(1.0, (j + (s - acc[j]) / (acc[j + 1] - acc[j])) / grid), 5))
    print(f'STEP {acc[-1] / (total - 1):.1f} px na kadr', flush=True)
    return out
