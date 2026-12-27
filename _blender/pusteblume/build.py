"""Pusteblume: янтарная сахарная паста касается одуванчика, пушинки отпускают и улетают, остаётся гладкая янтарная «жемчужина».
Для hautnahtur-original (одуванчик из её логотипа). 1 единица сцены = 1 см. Поза зависит только от номера кадра.
  ~/bpy/bin/python build.py out=/tmp/p w=640 h=640 spp=48 frames=0,60 cam=quadrat
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import filmkit as fk
from mathutils import Matrix, Quaternion, Vector
from skimage.measure import marching_cubes

A = fk.args(out='out', w=640, h=640, spp=48, frames='all', gpu=0, cam='quadrat', res=0.034, ohne=0, ab=0, mess=0)
FPS, TOTAL = 24, 320
sc = fk.reset(seed=7)
rng = np.random.default_rng(11)
C = sc.collection

# ---------- материалы ----------
def shader(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); build(nt, o); return m
def flaum(nt, o):
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.96, .93, .88, 1)
    t = nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = (1, .95, .86, 1)
    g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs[0].default_value = (1, .97, .92, 1); g.inputs['Roughness'].default_value = .35
    a = nt.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value = .55
    b = nt.nodes.new('ShaderNodeMixShader'); b.inputs[0].default_value = .12
    nt.links.new(d.outputs[0], a.inputs[1]); nt.links.new(t.outputs[0], a.inputs[2])
    nt.links.new(a.outputs[0], b.inputs[1]); nt.links.new(g.outputs[0], b.inputs[2]); nt.links.new(b.outputs[0], o.inputs[0])
M_FLAUM = shader('flaum', flaum)
M_KORN = fk.material('korn', (.20, .105, .045), .55)
M_STIEL = fk.material('stiel', (.36, .40, .13), .42, Subsurface_Weight=.35, Subsurface_Scale=.12)
M_BODEN = fk.material('boden', (.80, .70, .50), .6, Subsurface_Weight=.4, Subsurface_Scale=.08)
M_PASTE = fk.material('paste', (1, .90, .66), .035, Transmission_Weight=1, IOR=1.46)
nt = M_PASTE.node_tree
va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (1, .70, .07, 1); va.inputs['Density'].default_value = 2.3
nt.links.new(va.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Volume'])

def mesh(name, v, f, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    return me
def obj(name, me, parent=None):
    o = bpy.data.objects.new(name, me); C.objects.link(o); o.parent = parent; return o

def tube(pts, rad, n, V, F, cap=True):
    """Трубка вдоль точек в общие списки V, F."""
    pts = [Vector(p) for p in pts]; b0 = len(V); ref = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if ref is None: ref = d.orthogonal().normalized()
        ref = (ref - d * ref.dot(d)).normalized(); q = d.cross(ref); r = rad[i]
        for k in range(n):
            a = 2 * math.pi * k / n; V.append(p + (ref * math.cos(a) + q * math.sin(a)) * r)
    for i in range(len(pts) - 1):
        for k in range(n):
            a, b = b0 + i * n + k, b0 + i * n + (k + 1) % n; F.append((a, b, b + n, a + n))
    if cap: F.append(tuple(b0 + (len(pts) - 1) * n + k for k in range(n))); F.append(tuple(b0 + k for k in reversed(range(n))))

# ---------- семянка: зерно, ножка, зонтик (ось +Z, начало координат у основания зерна) ----------
BEAK = 1.12
def samen(seed):
    r = np.random.default_rng(seed); V, F, mi = [], [], []
    tube([(0, 0, z) for z in np.linspace(0, .36, 9)], [.012, .035, .05, .058, .056, .048, .036, .022, .009], 8, V, F); mi += [1] * (len(F) - len(mi))
    bx, by = r.normal(0, .03, 2)
    tube([(bx * math.sin(u * 3.1), by * math.sin(u * 3.1), .34 + u * (BEAK - .34)) for u in np.linspace(0, 1, 7)], [.0075] * 7, 5, V, F); mi += [0] * (len(F) - len(mi))
    n = 74
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-.4, .4)) / n
        el = math.radians(r.normal(27, 7)); L = r.uniform(.56, .72); sag = r.uniform(.03, .13)
        P = []
        for u in np.linspace(0, 1, 6):
            rad_ = L * u * math.cos(el); z = BEAK + L * u * math.sin(el) - sag * u * u + .05 * u * (1 - u)
            P.append((rad_ * math.cos(a + .05 * u), rad_ * math.sin(a + .05 * u), z))
        tube(P, [.0050, .0048, .0044, .0038, .0030, .0016], 3, V, F, cap=False)
    mi += [0] * (len(F) - len(mi))
    me = mesh(f'samen{seed}', V, F, [M_FLAUM, M_KORN]); me.polygons.foreach_set('material_index', mi); return me
SAMEN = [samen(s) for s in range(5)]

# ---------- стебель, цветоложе, прицветники ----------
R0 = .56                                      # цветоложе
wurzel = bpy.data.objects.new('wurzel', None); C.objects.link(wurzel); wurzel.location = (0, 0, -13)
kopf = bpy.data.objects.new('kopf', None); C.objects.link(kopf)
def stiel_x(z): return -.9 * ((-z) / 13) ** 1.6 * 1.0   # лёгкий изгиб, как в логотипе
V, F = [], []
Z = np.linspace(-13, -.42, 40)
tube([(stiel_x(z), 0, z) for z in Z], [.20 + .035 * math.exp(-((z + .42) / .5) ** 2) for z in Z], 28, V, F)
obj('stiel', mesh('stiel', V, F, M_STIEL), kopf)
V, F = [], []; nu, nv = 96, 56
for j in range(nv + 1):
    th = math.pi * j / nv
    for i in range(nu):
        ph = 2 * math.pi * i / nu
        V.append(Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th) * (.94 if th < 1.57 else .82))) * R0)
for j in range(nv):
    for i in range(nu): F.append((j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu))
# ямки на местах семянок
N = 158; GA = math.pi * (3 - math.sqrt(5)); DIR = []
for i in range(N):
    z = 1 - 1.80 * (i + .5) / N; r = math.sqrt(1 - z * z); DIR.append((r * math.cos(GA * i), r * math.sin(GA * i), z))
DIR = np.array(DIR) + rng.normal(0, .018, (N, 3)); DIR /= np.linalg.norm(DIR, axis=1)[:, None]
Va = np.array(V); nn = Va / np.linalg.norm(Va, axis=1)[:, None]
d = np.arccos(np.clip(nn @ DIR.T, -1, 1)).min(1); Va *= (1 - .055 * np.exp(-(d / .045) ** 2))[:, None]
obj('boden', mesh('boden', Va, F, M_BODEN), kopf)
V, F = [], []                                  # отогнутые вниз прицветники
for i in range(15):
    a = 2 * math.pi * i / 15 + rng.uniform(-.08, .08); L = rng.uniform(.95, 1.25); b0 = len(V)
    for j, u in enumerate(np.linspace(0, 1, 9)):
        rr = .30 + .40 * math.sin(u * 2.2); z = -.40 - L * u ** 1.5; w = .105 * (1 - u) ** .6 * (1 + .6 * u)
        c = Vector((rr * math.cos(a), rr * math.sin(a), z)); t = Vector((-math.sin(a), math.cos(a), 0)); n_ = Vector((math.cos(a), math.sin(a), .3)) * .018
        V += [c - t * w, c + n_, c + t * w, c - n_]
    for j in range(8):
        for k in range(4): p = b0 + j * 4; F.append((p + k, p + (k + 1) % 4, p + 4 + (k + 1) % 4, p + 4 + k))
obj('huelle', mesh('huelle', V, F, M_STIEL), kopf)

# ---------- пушинки: отпускают волной от места касания, летят вправо-вверх, как в логотипе ----------
T_TOUCH, T_HEAD = 1.32, 2.35                  # 1.32 с: низ капли доходит до верхних зонтиков
seeds = []
for i in range(N):
    o = obj(f's{i}', SAMEN[i % 5]); n = Vector(DIR[i]); ang = math.acos(max(-1, min(1, n.z)))
    side = .32 * n.x                           # с наветренной (левой) стороны держатся чуть дольше
    rel = T_TOUCH + .05 + 1.95 * (ang / 2.7) ** 1.15 - side + rng.normal(0, .13)
    if rng.random() < .05: rel += rng.uniform(.5, 1.1)
    seeds.append(dict(o=o, n=n, rel=max(T_TOUCH, rel), spin=rng.uniform(0, 6.28), w=rng.uniform(-1.3, 1.3), v=rng.uniform(.8, 1.25),
                      ph=rng.uniform(0, 6.28, 6), ty=rng.normal(0, .55), up=rng.uniform(.75, 1.3), s=rng.uniform(.93, 1.06)))
Zq = Vector((0, 0, 1))

def feder(t, t0, f, damp):
    return 0 if t < t0 else fk.ease((t - t0) / .3) * math.exp(-damp * (t - t0)) * math.sin(2 * math.pi * f * (t - t0))
def kopf_pose(t):
    """До касания полный покой (Степан, 27.12.2026), потом короткое мягкое проседание. Возвращает матрицу головки."""
    neig = math.radians(-.45 * feder(t, T_TOUCH, .8, 1.5) - .95 * feder(t, T_HEAD, .7, 1.3))
    M = Matrix.Translation((0, 0, -13)) @ Matrix.Rotation(-neig, 4, 'Y') @ Matrix.Translation((0, 0, 13))
    return Matrix.Translation((0, 0, -.03 * feder(t, T_TOUCH, .9, 2) - .08 * feder(t, T_HEAD, .9, 1.6) - .05 * fk.ease((t - T_HEAD) / 1))) @ M

def samen_pose(s, t):
    M = kopf_pose(min(t, s['rel'])); q0 = M.to_quaternion() @ Zq.rotation_difference(s['n']) @ Quaternion(Zq, s['spin'])
    p0 = M @ (s['n'] * (R0 * .93)); tau = t - s['rel']
    if tau <= 0:
        near = max(0, 1 - (s['rel'] - t) / .25)   # перед отрывом чуть дрожит
        return p0, Quaternion((0, 1, 0), .03 * near * fk.ease((t - T_TOUCH) / .1) * math.sin(t * 40 + s['ph'][0])) @ q0
    nrm = M.to_quaternion() @ s['n']; a = s['ph']
    ramp = tau - .55 * (1 - math.exp(-tau / .55))      # ветер подхватывает не мгновенно
    p = p0 + nrm * (.75 * (1 - math.exp(-tau / .35))) + Vector((1.75 * s['v'], s['ty'], 1.35 * s['up'])) * ramp
    p += Vector((1.6, 0, .75)) * .30 * max(0, t - 7.0) ** 2 * s['v']     # порыв в конце: уносит всех из кадра (первые 7 с не меняет)
    p += Vector((math.sin(tau * 1.9 + a[0]) - math.sin(a[0]), math.sin(tau * 1.5 + a[1]) - math.sin(a[1]), math.sin(tau * 2.3 + a[2]) - math.sin(a[2]))) * .20 * fk.ease(tau / 1.2)
    # в полёте зерно тянет вниз, зонтик сверху и слегка качается
    k = fk.ease(tau / 1.5)
    q1 = Quaternion((0, 1, 0), .30 + .22 * math.sin(tau * 2.1 + a[3])) @ Quaternion((1, 0, 0), .20 * math.sin(tau * 1.7 + a[4])) @ Quaternion(Zq, s['spin'] + s['w'] * tau)
    piv = Vector((0, 0, BEAK * .8)); q = q0.slerp(q1, k)
    return p + q0 @ piv - q @ piv, q

# ---------- паста: поле расстояний с мягким слиянием, сетка на каждый кадр ----------
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
RES = A.res; X = np.arange(-1.15, 1.151, RES); Zg = np.arange(-1.25, 8.2, RES)
GX, GY, GZ = np.meshgrid(X, X, Zg, indexing='ij')
paste = obj('paste', bpy.data.meshes.new('paste'))
T_RISS = 4.15
def paste_pose(t):
    M = kopf_pose(t); c = M @ Vector((0, 0, 0)); gx, gy, gz = GX, GY, GZ - c.z
    x, y = gx - c.x, gy - c.y
    u = fk.ease((t + .7) / (T_HEAD + .7)); zd = 6.6 + (.62 - 6.6) * u            # капля опускается
    zd = max(zd, .62) if t < T_HEAD else .62
    k = fk.ease((t - T_HEAD + .12) / 1.5)                                         # растекание по цветоложу
    rd = .40 * (1 - k) + .16 * k
    sway = .04 * np.sin(gz * .7 + .8) * np.clip(gz / 3, 0, 1)
    D = np.sqrt((x - sway) ** 2 + y ** 2 + (gz - zd) ** 2) - rd
    # нить: у капли толще, выше тоньше; потом истончается и рвётся
    dun = fk.ease((t - T_HEAD - .5) / (T_RISS - T_HEAD - .5))
    hz = np.clip(gz - zd, 0, None)
    rt = (.085 + .13 * np.exp(-hz / .55) + .012 * hz) * (1 - dun * np.exp(-((hz - 1.7) / 1.5) ** 2)) - .02 * dun
    faden = np.sqrt((x - sway) ** 2 + y ** 2) - rt
    faden = -smin(-faden, -(zd - .12 - gz), .12)                                    # мягкий срез: острый давал тёмное пятно в преломлении
    if t > T_RISS:                                                                # концы втягиваются
        q = fk.ease((t - T_RISS) / .9); lo, hi = 1.7 * (1 - q), 1.9 + 7 * fk.ease((t - T_RISS) / 1.3)
        cut = np.minimum(hz - lo, hi - hz); faden = np.maximum(faden, cut)
    D = smin(D, faden, .22)
    if k > 0:
        ph = np.arctan2(y, x); rr = np.sqrt(x * x + y * y + (gz / .97) ** 2)
        dick = .05 + .17 * k + .06 * k * np.clip(gz / R0, -1, 1)
        huelle = rr - (R0 + dick)
        rand = .62 - 1.13 * k + .075 * np.sin(3 * ph + .6) + .05 * np.sin(5 * ph + 2) # неровный стекающий край
        huelle = -smin(-huelle, -(rand - gz), .16)
        D = smin(D, huelle, .20)
    if D.min() >= 0: return
    v, f, _, _ = marching_cubes(D, 0.0, spacing=(RES,) * 3)
    v += (X[0], X[0], Zg[0])
    old = paste.data; me = bpy.data.meshes.new('paste')
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    p = v[f]; vol = np.einsum('ij,ij->', p[:, 0], np.cross(p[:, 1], p[:, 2]))
    if vol < 0: f = f[:, ::-1]                       # нормали наружу, иначе паста выглядит пустой стеклянной скорлупой
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update(calc_edges=True); me.materials.append(M_PASTE)
    paste.data = me; bpy.data.meshes.remove(old)

def pose(f):
    t = (f + A.ab) / FPS; kopf             # ab=-17: разбег до появления капли
    kopf.matrix_world = kopf_pose(t)
    for s in seeds:
        p, q = samen_pose(s, t); s['o'].matrix_world = Matrix.LocRotScale(p, q, (s['s'],) * 3)
    paste_pose(t)
    if A.ohne:                                       # проверка пасты без пушинок
        for s in seeds: s['o'].hide_render = True

# ---------- фон: медово-кремовый градиент, позади головки темнее, чтобы белый пух читался ----------
def hintergrund(nt, o):
    e = nt.nodes.new('ShaderNodeEmission'); ge = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; cr = nt.nodes.new('ShaderNodeValToRGB')
    mp.inputs['Location'].default_value = (-.36, -.30, 0); mp.inputs['Scale'].default_value = (.95, .95, 1)
    el = cr.color_ramp.elements; el[0].position = 0; el[0].color = (.58, .27, .06, 1); el[1].position = 1; el[1].color = (1.0, .80, .42, 1)
    m = el.new(.45); m.color = (.90, .55, .17, 1)
    nt.links.new(ge.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0]); nt.links.new(gr.outputs[1], cr.inputs[0])
    nt.links.new(cr.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.55; nt.links.new(e.outputs[0], o.inputs[0])
bg = obj('hintergrund', mesh('hg', [(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [(0, 1, 2, 3)], shader('hg', hintergrund), False))
bg.scale = (13, 13, 1); bg.rotation_euler = (math.pi / 2, 0, 0); bg.location = (0, 16, 0)
bg.visible_shadow = bg.visible_diffuse = False

def area(name, loc, ziel, w, h, power, col, spread=180):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = w, h, power, col; l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l); C.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(ziel) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('sonne', (9, 12, 10), (0, 0, 0), 5, 5, 15000, (1, .86, .66), 90)
area('kante', (-11, 8, 4), (0, 0, 0), 3, 9, 4200, (1, .80, .58))
area('fenster', (-8, -11, 9), (0, 0, 0), 5, 10, 2300, (1, .95, .88))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (1, .86, .70, 1); b.inputs[1].default_value = .55

# ---------- камера ----------
KAM = dict(quadrat=((-1.2, -27, 1.5), (.75, 0, .95), 100), breit=((-1.2, -27, 1.5), (1.6, 0, .75), 78))
loc, ziel, lens = KAM[A.cam]
cam = fk.camera(sc, loc, ziel, lens); cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (Vector((0, -1.0, .3)) - Vector(loc)).length; cam.data.dof.aperture_fstop = .13
fk.setup(sc, A, bounces=14, exposure=0.0, look='AgX - Medium High Contrast')
cy = sc.cycles; cy.transmission_bounces = 14; cy.transparent_max_bounces = 12; cy.volume_bounces = 0; cy.diffuse_bounces = 5
cy.caustics_refractive = True; cy.blur_glossy = .6
if A.mess:                                            # сколько семянок ещё в кадре
    bpy.context.view_layer.update()
    for f in range(150, TOTAL, 6):
        t = f / FPS; n = 0
        for s in seeds:
            p, q = samen_pose(s, t); a, b = fk.project(sc, p), fk.project(sc, p + q @ Vector((0, 0, BEAK + .3)))
            n += min(a[0], b[0]) < 1.09 and max(a[1], b[1]) > -.09
        print('MESS', f, round(t, 2), n)
    raise SystemExit
fk.render(sc, A, TOTAL, pose)
