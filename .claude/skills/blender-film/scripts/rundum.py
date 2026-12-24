"""Осмотр предмета со всех сторон одним листом: 4 стороны, сверху, снизу, два угла. Сцену менять не нужно.
python rundum.py <build.py | модель.glb/.blend/.obj/.fbx> [лист.jpg] [teil=turm*,dach*] [ohne=boden*] [art=form|farbe] [bild=45]
                 [vorn=0] [px=420] [spp=12] [-- аргументы самой сцены]
  teil / ohne  какие объекты показать / убрать (маски имён); без teil всё видимое, кроме земли
  art=form     серый материал, ИЗНАНКА КРАСНАЯ: видно дыры и вывернутые грани. art=farbe: свои материалы, тот же ровный свет
  bild         кадр фильма, в позе которого смотреть (по умолчанию последний)
  vorn         на сколько градусов повёрнут фасад против часовой, 0 = смотрит в -Y
Шесть прямых видов без перспективы и в одном масштабе: размеры между ними можно сравнивать.
build.py должен рендерить через fk.render. Тот же Python, что для сцены (bpy, numpy, pillow)."""
import fnmatch, math, os, runpy, sys, tempfile, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

ART = {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT'}
SEITEN = [('vorne', 0, 0), ('rechts', 90, 0), ('hinten', 180, 0), ('links', 270, 0),
          ('oben', 0, 90), ('unten', 0, -90), ('Ecke vorne rechts', 40, 28), ('Ecke hinten links', 220, 28)]


def sichtbar(o):
    return o.type in ART and not o.hide_render and not (o.users_collection and all(c.hide_render for c in o.users_collection))


def boxen(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    return {o: np.array([o.matrix_world @ Vector(c) for c in o.evaluated_get(dg).bound_box]) for o in objs}


def auswahl(alle, B, teil, ohne):
    def passt(o, m):
        return any(fnmatch.fnmatchcase(o.name.lower(), x.strip().lower()) for x in m.split(','))
    if teil:
        s = [o for o in alle if passt(o, teil)]
    else:                                           # земля: плоская и намного больше всего остального
        fl = {o: float(np.prod(np.ptp(B[o], 0)[:2])) for o in alle}
        s = []
        for o in alle:
            d = np.ptp(B[o], 0)
            rest = [B[p] for p in alle if p is not o and fl[p] < fl[o] / 3]
            r = np.ptp(np.concatenate(rest), 0) if rest else d
            if rest and d[2] < .03 * max(d[:2]) and fl[o] > 3 * r[0] * r[1]:
                print('убрана земля:', o.name)
            else:
                s.append(o)
    if ohne:
        s = [o for o in s if not passt(o, ohne)]
    if not s:
        raise SystemExit('нет таких объектов. Есть: ' + ', '.join(sorted(o.name for o in alle)[:80]))
    return s


def schwebend(s, alle, B):
    """Детали, рядом с которыми (3 мм + 0,1 % размера) нет ни одной другой: висят в воздухе."""
    lo, hi = np.array([B[o].min(0) for o in alle]), np.array([B[o].max(0) for o in alle])
    t = .003 + .001 * float(np.ptp(np.concatenate([B[o] for o in s]), 0).max())
    r = []
    for o in s:
        i = alle.index(o)
        nah = ((lo <= hi[i] + t) & (hi >= lo[i] - t)).all(1)
        nah[i] = False
        if not nah.any():
            r.append(o.name)
    return r


def tonmaterial():
    m = bpy.data.materials.new('rundum')
    if not m.node_tree:
        m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    g, d, e, x, o = (n.new('ShaderNode' + k) for k in ('NewGeometry', 'BsdfDiffuse', 'Emission', 'MixShader', 'OutputMaterial'))
    d.inputs['Color'].default_value = (.55, .55, .55, 1)
    e.inputs['Color'].default_value = (1, .02, .02, 1)
    l.new(g.outputs['Backfacing'], x.inputs[0]); l.new(d.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0])
    return m


def blatt(sc, aus, teil='', ohne='', art='form', vorn=0.0, px=420, spp=12):
    """Последний шаг скрипта: свет, камера и видимость сцены после него не восстанавливаются."""
    bpy.context.view_layer.update()
    alle = [o for o in sc.objects if sichtbar(o)]
    B = boxen(alle)
    s = auswahl(alle, B, teil, ohne)
    P = np.concatenate([B[o] for o in s])
    lo, hi = P.min(0), P.max(0)
    mitte, d = Vector((lo + hi) / 2), hi - lo
    print(f'{len(s)} объектов из {len(alle)}; ширина X {d[0]:.2f}, глубина Y {d[1]:.2f}, высота Z {d[2]:.2f} м; низ на z = {lo[2]:.3f}')
    los = schwebend(s, alle, B)
    if los and len(alle) > 1:
        print(f'ни к чему не примыкают ({len(los)}):', ', '.join(los[:25]))
    for o in sc.objects:                            # чужое и весь свет сцены прочь
        if o not in s and o.type != 'EMPTY':
            o.hide_render = True
        elif o.type == 'EMPTY' and o.instance_type != 'NONE':
            o.hide_render = True
    if getattr(sc, 'compositing_node_group', None):
        sc.compositing_node_group = None
    r, cy, vl = sc.render, sc.cycles, bpy.context.view_layer
    r.engine = 'CYCLES'
    cy.device, cy.samples, cy.use_denoising, cy.max_bounces = 'CPU', spp, True, 4 if art == 'form' else 8
    r.resolution_x = r.resolution_y = px
    r.resolution_percentage, r.use_border, r.film_transparent, r.use_motion_blur = 100, False, False, False
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'Standard', 'None', 0
    vl.material_override = tonmaterial() if art == 'form' else None
    w = sc.world = bpy.data.worlds.new('rundum')
    if not w.node_tree:
        w.use_nodes = True
    h = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    h.inputs[0].default_value, h.inputs[1].default_value = (.75, .82, .92, 1), .3
    cam = bpy.data.objects.new('rundum', bpy.data.cameras.new('rundum'))
    so = bpy.data.objects.new('rundum_licht', bpy.data.lights.new('rundum', 'SUN'))
    so.data.energy, so.data.angle = 3.6, .05
    for o in (cam, so):
        sc.collection.objects.link(o)
    sc.camera = cam
    R = max(float(np.linalg.norm(d)) / 2, 1e-3)
    cam.data.sensor_fit, cam.data.clip_start, cam.data.clip_end = 'HORIZONTAL', R * .01, R * 20

    def lage(az, el):                               # азимут против часовой от фасада
        return Matrix.Rotation(math.radians(az + vorn), 4, 'Z') @ Matrix.Rotation(math.radians(90 - el), 4, 'X')
    Q = P - np.array(mitte)
    gerade = [np.array(lage(a, e).to_3x3()) for _, a, e in SEITEN[:6]]
    skala = max(float(np.abs(Q @ m[:, :2]).max()) for m in gerade) * 2.12
    tmp, bilder, t0 = tempfile.mkdtemp(), [], time.time()
    for i, (name, az, el) in enumerate(SEITEN):
        m = lage(az, el)
        if i < 6:
            cam.data.type, cam.data.ortho_scale, ab = 'ORTHO', skala, R * 4
        else:
            cam.data.type, cam.data.lens = 'PERSP', 50
            ab = R / math.sin(math.atan(18 / 50)) * 1.03
        cam.matrix_world = Matrix.Translation(mitte + (m @ Vector((0, 0, ab)))) @ m
        so.matrix_world = m @ Matrix.Rotation(math.radians(-48), 4, 'X') @ Matrix.Rotation(math.radians(-42), 4, 'Y')
        r.filepath = os.path.join(tmp, f'{i}.png')
        bpy.ops.render.render(write_still=True)
        im = Image.open(r.filepath).convert('RGB')
        z = ImageDraw.Draw(im)
        z.rectangle((0, 0, 8 + 7 * len(name), 17), fill=(20, 20, 20))
        z.text((5, 3), name, fill=(255, 235, 120))
        if i < 6:                                   # мерная линейка, круглое число метров
            e = 10 ** math.floor(math.log10(skala / 3))
            e *= next(k for k in (5, 2, 1) if k * e <= skala / 3)
            b = e / skala * px
            z.line((10, px - 12, 10 + b, px - 12), fill=(20, 20, 20), width=3)
            z.text((14 + b, px - 19), f'{e:g} m', fill=(20, 20, 20))
        a = np.asarray(im).astype(int)
        rot = float(((a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] < 60)).mean() * 100)
        if art == 'form' and rot > .02:
            print(f'{name}: изнанка видна на {rot:.2f} % кадра')
        bilder.append(im)
    S = Image.new('RGB', (4 * (px + 4), 2 * (px + 4)), (255, 255, 255))
    for i, im in enumerate(bilder):
        S.paste(im, (i % 4 * (px + 4), i // 4 * (px + 4)))
    S.save(aus, quality=90)
    print(f'лист: {aus} ({time.time() - t0:.0f} с)', flush=True)


def main():
    v = sys.argv[1:]
    v, szene = (v[:v.index('--')], v[v.index('--') + 1:]) if '--' in v else (v, [])
    if not v:
        raise SystemExit(__doc__)
    quelle = os.path.abspath(v[0])
    opt = dict(teil='', ohne='', art='form', vorn=0.0, px=420, spp=12)
    bild, aus = -1, '/tmp/rundum.jpg'
    for a in v[1:]:
        k, g, w = a.partition('=')
        if not g:
            aus = os.path.abspath(a)
        elif k == 'bild':
            bild = int(w)
        elif k in opt:
            opt[k] = type(opt[k])(w)
        else:
            raise SystemExit(f'неизвестно: {a}\n{__doc__}')
    if opt['art'] not in ('form', 'farbe'):
        raise SystemExit('art=form или art=farbe')
    if quelle.endswith('.py'):
        sys.path.insert(0, os.path.dirname(quelle))
        import filmkit as fk
        fertig = []

        def statt(sc, A, total, pose, prefix=''):   # вместо кадров фильма: поза и осмотр
            pose(bild if bild >= 0 else total - 1)
            blatt(sc, aus, **opt)
            fertig.append(1)
            raise SystemExit(0)
        fk.render = statt
        sys.argv = [quelle] + szene
        if not any(a.startswith('out=') for a in szene):
            sys.argv.append('out=' + tempfile.mkdtemp())
        os.chdir(os.path.dirname(quelle))
        try:
            runpy.run_path(quelle, run_name='__main__')
        finally:
            if not fertig:
                print('осмотра нет: сцена не дошла до fk.render (ошибка выше или свой рендер)')
        return
    if quelle.endswith('.blend'):
        bpy.ops.wm.open_mainfile(filepath=quelle)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        e = quelle.rsplit('.', 1)[-1].lower()
        lade = {'glb': bpy.ops.import_scene.gltf, 'gltf': bpy.ops.import_scene.gltf, 'obj': bpy.ops.wm.obj_import, 'fbx': bpy.ops.import_scene.fbx}
        if e not in lade:
            raise SystemExit(f'не умею .{e}')
        try:
            lade[e](filepath=quelle)
        except RuntimeError as f:
            raise SystemExit(f'не открылось: {str(f).strip()}\nСжатые модели из public/ (meshopt) Blender не читает: взять исходный файл.')
    blatt(bpy.context.scene, aus, **opt)


if __name__ == '__main__':
    main()
