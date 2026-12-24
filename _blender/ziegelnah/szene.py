"""Probebild «Ziegel aus nächster Nähe»: nasser alter Hohlziegel, Moos, Flechten, Tropfen, tiefe Sonne nach dem Regen.
  python szene.py out=/tmp/z/a.exr w=640 h=360 spp=48        dann  python nach.py /tmp/z/a.exr /tmp/z/a.png"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import geo
A = dict(out='/tmp/z/a.exr', w=640, h=360, spp=48, moos=1., fein=1., box='', himmel='farm_field_puresky', dreh=290., sonne=12., welt=.30, blende=9., az=90., el=31., regen=1)
for a in sys.argv[1:]: k, v = a.split('=', 1); A[k] = type(A[k])(v)
t0 = time.time(); g = np.random.default_rng(7); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
PITCH = math.radians(40); ROOF = Matrix.Rotation(PITCH, 4, 'X'); RI = np.array(ROOF.to_3x3()); DOWN = RI.T @ np.array([0, 0, -1.])     # Schwerkraft im Dachsystem
# ------------------------------------------------------------ Hilfen
def mesh(name, v, f, a=None, mat=None):
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); n = f.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, n, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for k, x in (a or {}).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(x, np.float32))
    me.update(); mat and me.materials.append(mat); return me
def obj(me, M=None): o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); o.matrix_world = ROOF @ (M or Matrix()); return o
class NT:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear()
    def n(s, t, i=None, **p):
        d = s.nt.nodes.new('ShaderNode' + t)
        for k, v in p.items(): setattr(d, k, v)
        for k, v in (i or {}).items():
            if isinstance(v, bpy.types.Node): v = v.outputs[0]
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, d.inputs[k])
            else: d.inputs[k].default_value = v
        return d
    def attr(s, k): return s.n('Attribute', attribute_name=k).outputs['Fac']
    def m_(s, op, a, b=0., c=0., clamp=False): return s.n('Math', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def rng(s, v, a, b, c=0., d=1., glatt=True): return s.n('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP' if glatt else 'LINEAR').outputs[0]
    def mix(s, f, a, b, t='MIX'):
        d = s.n('Mix', data_type='RGBA', blend_type=t)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, d.inputs[i])
            else: d.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) else v
        return d.outputs[2]
    def noise(s, v, f, det=4., r=.55, w=0.): return s.n('TexNoise', {'Vector': v, 'W': w, 'Scale': f, 'Detail': det, 'Roughness': r}, noise_dimensions='4D').outputs[0]
    def hsv(s, c, h=.5, sa=1., v=1.): return s.n('HueSaturation', {'Hue': h, 'Saturation': sa, 'Value': v, 'Color': c}).outputs[0]
    def bump(s, h, d, st=1., n=None): i = {'Height': h, 'Distance': d, 'Strength': st}; n and i.update(Normal=n); return s.n('Bump', i).outputs[0]
    def out(s, x): s.n('OutputMaterial', {0: x}); return s.m
# ------------------------------------------------------------ Stoffe
def ton():
    t = NT('Ton'); ob = t.n('TexCoord').outputs['Object']; rnd = t.n('ObjectInfo').outputs['Random']; w = t.m_('MULTIPLY', rnd, 50.); gr = t.noise(ob, 13, 5, .6, w); mi = t.noise(ob, 95, 5, .62, w); fe = t.noise(ob, 900, 4, .7, w); sa = t.noise(ob, 2600, 2, .6, w)
    al, fl, fo, br, po = (t.attr(k) for k in ('alge', 'flechte', 'orange', 'bruch', 'poren'))
    c = t.mix(t.rng(gr, .3, .7), (.250, .088, .044), (.395, .165, .085)); c = t.mix(t.rng(mi, .42, .68, 0, .55), c, (.150, .060, .036)); c = t.hsv(c, t.rng(rnd, 0, 1, .488, .508, False), t.rng(rnd, 0, 1, 1.05, .82, False), t.rng(t.m_('FRACT', t.m_('MULTIPLY', rnd, 7.7)), 0, 1, .62, 1.18, False))
    vo = t.n('TexVoronoi', {'Vector': ob, 'Scale': 1150., 'Randomness': 1.}); ko = t.rng(vo.outputs['Distance'], .42, .16); kz = t.n('SeparateColor', {0: vo.outputs['Color']}).outputs; korn = t.m_('MULTIPLY', ko, t.rng(kz[0], .62, .80)); loch = t.m_('MULTIPLY', ko, t.rng(kz[1], .70, .85))
    c = t.mix(t.rng(sa, .53, .64, 0, .55), c, (.47, .27, .165)); c = t.mix(t.rng(sa, .47, .37, 0, .55), c, (.090, .040, .025)); c = t.mix(t.m_('MULTIPLY', korn, t.rng(kz[2], .3, .9, .15, .8)), c, (.55, .42, .31)); c = t.mix(t.m_('MULTIPLY', loch, .75), c, (.050, .026, .018))                     # Sandkorn hell und dunkel
    schm = t.m_('ADD', al, t.m_('ADD', t.m_('MULTIPLY', t.m_('SUBTRACT', mi, .5), 1.3), t.m_('MULTIPLY', t.m_('SUBTRACT', fe, .5), .9))); c = t.mix(t.rng(schm, .48, 1.12, 0, .80), c, (.040, .034, .022)); c = t.mix(t.rng(t.m_('ADD', schm, t.m_('MULTIPLY', t.m_('SUBTRACT', fe, .5), .8)), .78, 1.12, 0, .45), c, (.058, .062, .022))   # Algenschleier
    c = t.mix(t.rng(t.m_('ADD', po, t.m_('MULTIPLY', fe, .3)), .5, 1.0, 0, .75), c, (.040, .022, .015)); c = t.mix(br, c, t.mix(t.rng(fe, .35, .65), (.42, .150, .062), (.56, .27, .14)))
    f1 = t.rng(t.m_('ADD', fl, t.m_('MULTIPLY', t.m_('SUBTRACT', fe, .5), .9)), .42, .62); c = t.mix(f1, c, t.mix(t.rng(sa, .35, .65), (.17, .172, .120), (.50, .485, .385))); f2 = t.rng(t.m_('ADD', fo, t.m_('MULTIPLY', t.m_('SUBTRACT', fe, .5), .8)), .42, .62); c = t.mix(f2, c, t.mix(t.rng(sa, .35, .65), (.40, .155, .012), (.72, .36, .035)))
    # Wasserfilm: Flecken, in denen das Wasser steht; darunter ist der Ton dunkler und glatt
    kr = t.m_('MAXIMUM', f1, f2); fi = t.rng(t.noise(ob, 60, 7, .75, t.m_('ADD', w, 9.)), .40, .66); fi = t.m_('MULTIPLY', fi, t.m_('SUBTRACT', 1., t.m_('MULTIPLY', kr, .85))); c = t.hsv(c, .5, t.rng(fi, 0, 1, 1.08, 1.22), t.rng(fi, 0, 1, .74, .56))
    b = t.bump(mi, .0006, .30); b = t.bump(fe, .0006, .9, b); b = t.bump(sa, .00042, 1., b); b = t.bump(t.m_('SUBTRACT', korn, t.m_('MULTIPLY', loch, 1.4)), .00020, 1., b); film = t.bump(t.noise(ob, 240, 3, .6, w), .0005, .45)
    p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': t.rng(fe, .3, .7, .50, .74), 'Specular IOR Level': .42, 'Normal': b, 'Coat Weight': t.rng(fi, 0, 1, .35, .9), 'Coat Roughness': t.m_('ADD', t.rng(fi, 0, 1, .30, .13), t.m_('MULTIPLY', fe, .10)), 'Coat IOR': 1.333, 'Coat Normal': t.bump(sa, .00016, .8, t.bump(fe, .00022, .7, film))}); return t.out(p)
def moos():
    t = NT('Moos'); u = t.attr('u'); r = t.n('ObjectInfo').outputs['Random']; r2 = t.m_('FRACT', t.m_('MULTIPLY', r, 13.7)); ps = t.n('ObjectInfo').outputs['Location']; fl = t.noise(ps, 22, 3)
    c = t.n('ValToRGB', {0: u}); e = c.color_ramp; e.elements[0].position = .12; e.elements[0].color = (.045, .026, .010, 1); e.elements[1].position = 1.; e.elements[1].color = (.265, .310, .030, 1); q = e.elements.new(.55); q.color = (.070, .098, .011, 1); q = e.elements.new(.84); q.color = (.150, .200, .018, 1); c = c.outputs[0]
    c = t.hsv(c, t.rng(fl, .3, .7, .478, .515), t.rng(r2, 0, 1, .82, 1.06, False), t.rng(r, 0, 1, .62, 1.28, False)); c = t.mix(t.rng(r2, .90, .93, 0, .8), c, (.23, .135, .045))
    p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .34, 'Specular IOR Level': .5}); tl = t.n('BsdfTranslucent', {0: t.hsv(c, .492, 1.12, 2.0)}); return t.out(t.n('MixShader', {0: .46, 1: p, 2: tl}))
def kapsel():
    t = NT('Kapsel'); u = t.attr('u'); r = t.n('ObjectInfo').outputs['Random']; c = t.mix(u, t.mix(r, (.36, .085, .020), (.46, .22, .045)), t.mix(r, (.20, .075, .022), (.30, .24, .055))); p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .3}); return t.out(t.n('MixShader', {0: .35, 1: p, 2: t.n('BsdfTranslucent', {0: t.hsv(c, .5, 1.1, 1.8)})}))
def wasser(name='Wasser', dicht=1.):
    t = NT(name); gl = t.n('BsdfGlass', {'Color': (1, 1, 1, 1), 'Roughness': 0., 'IOR': 1.333}); tr = t.n('BsdfTransparent'); lp = t.n('LightPath').outputs; x = t.n('MixShader', {0: t.m_('MAXIMUM', lp['Is Shadow Ray'], lp['Is Diffuse Ray']), 1: gl, 2: tr})
    if dicht < 1: x = t.n('MixShader', {0: dicht, 1: tr, 2: x})
    return t.out(x)
def einfach(name, a, b, f=40, rough=.8, tl=0.):
    t = NT(name); ob = t.n('TexCoord').outputs['Object']; r = t.n('ObjectInfo').outputs['Random']; n = t.noise(ob, f, 4, .6, t.m_('MULTIPLY', r, 30.)); c = t.hsv(t.mix(t.rng(n, .3, .7), a, b), .5, 1., t.rng(r, 0, 1, .6, 1.3, False)); p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Normal': t.bump(n, .0006, .6)}); return t.out(p if not tl else t.n('MixShader', {0: tl, 1: p, 2: t.n('BsdfTranslucent', {0: t.hsv(c, .5, 1.1, 1.6)})}))
TON, MOOS, KAPSEL, WASSER, ERDE = ton(), moos(), kapsel(), wasser(), einfach('Erde', (.022, .015, .009), (.060, .042, .022), 300, .9); NADEL = einfach('Nadel', (.10, .045, .018), (.24, .125, .050), 200, .5)
# ------------------------------------------------------------ Dach
NV = 9; ZG = [geo.ziegel(i + 1, A['fein']) for i in range(NV)]; ZM = [mesh(f'Ziegel{i}', z['v'], z['f'], z['a'], TON) for i, z in enumerate(ZG)]; HUB = .0205; NEIG = math.atan(HUB / geo.STEP); BV, BF, o = [], [], 0
for r in range(-2, 8):
    for c in range(-3, 13):
        i = int(g.integers(NV)); i = {(0, 0): 0, (0, 1): 3, (0, -1): 5, (1, 0): 2, (1, 1): 6, (0, 2): 4}.get((r, c), i)
        M = Matrix.Translation((c * geo.COVER + g.normal(0, .0016), r * geo.STEP + g.normal(0, .0028), HUB + g.normal(0, .0006))) @ Matrix.Rotation(-NEIG + g.normal(0, .003), 4, 'X') @ Matrix.Rotation(g.normal(0, .008), 4, 'Z') @ Matrix.Rotation(g.normal(0, .006), 4, 'Y'); obj(ZM[i], M)
        if r < 3 and c < 7: z = ZG[i]; m = np.array(M); BV.append(z['v'] @ m[:3, :3].T + m[:3, 3]); BF.append(z['f'] + o); o += len(z['v'])
BV = np.concatenate(BV); BF = np.concatenate(BF); BVH = BVHTree.FromPolygons(BV.tolist(), BF.tolist()); print('Dach', round(time.time() - t0), 's', flush=True)
def lot(x, y, z=.12):
    h = BVH.ray_cast(Vector((x, y, z)), Vector((0, 0, -1))); return (np.array(h[0]), np.array(h[1]) * (1 if h[1].z > 0 else -1)) if h[0] else None
# ------------------------------------------------------------ Streuen über Geometry Nodes
_gn = None
def baum():
    global _gn
    if _gn: return _gn
    G = bpy.data.node_groups.new('streu', 'GeometryNodeTree'); G.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); G.interface.new_socket('Set', in_out='INPUT', socket_type='NodeSocketCollection'); G.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = G.nodes; L = G.links; gi, go = n.new('NodeGroupInput'), n.new('NodeGroupOutput'); ci = n.new('GeometryNodeCollectionInfo'); ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; L.new(gi.outputs[1], ci.inputs['Collection'])
    def na(k, ty): d = n.new('GeometryNodeInputNamedAttribute'); d.data_type = ty; d.inputs['Name'].default_value = k; return d.outputs[0]
    e = n.new('FunctionNodeEulerToRotation'); L.new(na('rot', 'FLOAT_VECTOR'), e.inputs[0]); ip = n.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; L.new(gi.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance']); L.new(na('idx', 'INT'), ip.inputs['Instance Index']); L.new(e.outputs[0], ip.inputs['Rotation']); L.new(na('scl', 'FLOAT_VECTOR'), ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0]); _gn = G; return G
def streu(name, ms, pos, Z, scl, X=None):
    """Z: Achse nach oben je Punkt; X: gewünschte Längsrichtung (sonst zufällig)"""
    pos = np.asarray(pos, float); n = len(pos); Z = np.asarray(Z, float); Z = Z / np.linalg.norm(Z, axis=1, keepdims=True); X = g.normal(size=(n, 3)) if X is None else np.asarray(X, float); X = X - Z * (X * Z).sum(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(Z, X)
    eul = np.stack([np.arctan2(Y[:, 2], Z[:, 2]), -np.arcsin(np.clip(X[:, 2], -1, 1)), np.arctan2(X[:, 1], X[:, 0])], 1); scl = np.asarray(scl, float); scl = np.repeat(scl[:, None], 3, 1) if scl.ndim == 1 else scl
    co = bpy.data.collections.new(name); [co.objects.link(bpy.data.objects.new(f'{name}_{i:03d}', m)) for i, m in enumerate(ms)]; me = bpy.data.meshes.new(name + 'P'); me.vertices.add(n); me.vertices.foreach_set('co', pos.astype(np.float32).ravel())
    for k, v in (('rot', eul), ('scl', scl)): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', g.integers(0, len(ms), n).astype(np.int32)); ob = obj(me); m = ob.modifiers.new('s', 'NODES'); m.node_group = baum(); m[[s for s in m.node_group.interface.items_tree if s.name == 'Set'][0].identifier] = co; return ob
# ------------------------------------------------------------ Moospolster
SOFF = lambda: g.normal(0, 1, 3)
def polster():
    """Mittelpunkte: vor allem in der Mulde direkt vor der Kante des oberen Ziegels, dazu an der Wulstfuge und verstreut"""
    C = []
    for r in range(-2, 3):
        for c in range(-2, 6):
            k = g.uniform(.35, 1.25)
            for _ in range(int(15 * k)): C.append((c * .2 + .078 + g.normal(0, .034), (r + 1) * geo.STEP - .004 - abs(g.normal(0, .013)), g.uniform(.004, .019) * (.6 + .4 * k)))
            for _ in range(int(7 * k)): C.append((c * .2 + .008 + g.normal(0, .005), r * geo.STEP + g.uniform(.0, .30), g.uniform(.0025, .010)))
            for _ in range(g.integers(1, 5)): C.append((c * .2 + g.uniform(.02, .2), r * geo.STEP + g.uniform(.01, .3), g.uniform(.002, .0065)))
    C += [(.052, -.006, .015), (.070, -.010, .019), (.090, -.006, .013), (.106, -.012, .009), (.036, -.014, .008), (.262, -.007, .014), (.282, -.010, .018), (.301, -.006, .011)]      # im Schärfebereich
    return C
if A['moos'] > 0:
    P, Z, S, KP, KZ, KS, EP, EZ, ES = ([] for _ in range(9))
    for x, y, R in polster():
        h0 = lot(x, y)
        if h0 is None: continue
        c, n0 = h0; hoch = n0 * .75 + -DOWN * .45; hoch /= np.linalg.norm(hoch); H = R * g.uniform(.5, .85); EP.append(c - hoch * H * .1); EZ.append(hoch); ES.append((R * .84, R * .84, H * .72)); nn = int(1.05e6 * A['moos'] * R * R * np.pi); q = R * np.sqrt(g.random(nn)); a = g.uniform(0, 6.283, nn); wob = 1 + .16 * np.sin(3 * a + g.uniform(0, 6)) + .10 * np.sin(5 * a + g.uniform(0, 6)); e1 = np.cross(hoch, [1., .2, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(hoch, e1)
        for qq, aa, ww in zip(q, a, wob):
            f = qq / R; off = (e1 * np.cos(aa) + e2 * np.sin(aa)) * qq * ww; h = lot(c[0] + off[0], c[1] + off[1], c[2] + .025)
            if h is None or abs(h[0][2] - c[2]) > R * 1.3 + .004: continue
            dom = H * math.sqrt(max(0, 1 - f * f)); l = g.uniform(.0030, .0050) * (1 - .25 * f); d = hoch + off / (R + 1e-9) * .75 * f + g.normal(0, .14, 3); P.append(h[0] + hoch * max(-.0006, dom - l * .55)); Z.append(d); S.append(l)
            if R > .006 and g.random() < .028: KP.append(P[-1] + hoch * l * .3); KZ.append(hoch + g.normal(0, .16, 3)); KS.append(g.uniform(.008, .017))
    streu('Moos', [mesh(f'Trieb{i}', **{**(q := geo.trieb(i)), 'mat': MOOS}) for i in range(8)], P, Z, S); streu('Sporn', [mesh(f'Sporn{i}', **{**geo.sporn(i), 'mat': KAPSEL}) for i in range(6)], KP, KZ, KS)
    b = geo.kuppe(16, 8); streu('Erde', [mesh('Erde', b['v'] * [1, 1, 1.8], b['f'], mat=ERDE)], EP, EZ, ES); print('Moos', len(P), 'Triebe', len(KP), 'Kapseln', round(time.time() - t0), 's', flush=True)
# ------------------------------------------------------------ Wasser: Kuppen auf dem Ton, Perlen im Moos, hängende Tropfen an der Kante
kp = geo.kuppe(); KU = mesh('Kuppe', kp['v'], kp['f'], mat=WASSER); tp = geo.tropfen(); TR = mesh('Tropfen', tp['v'], tp['f'], mat=WASSER); bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12); KG = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); KG.materials.append(WASSER); KG.polygons.foreach_set('use_smooth', np.ones(len(KG.polygons), bool))
P, Z, S = [], [], []
for _ in range(3400):
    x, y = g.uniform(-.25, .75), g.uniform(-.30, .75); h = lot(x, y)
    if h is None or h[1][2] < .3: continue
    r = .0005 + .0034 * g.random() ** 4; P.append(h[0] - h[1] * r * .05); Z.append(h[1]); S.append((r * g.uniform(.85, 1.3), r * g.uniform(.85, 1.3), r * g.uniform(.75, 1.1)))
streu('Kuppen', [KU], P, Z, S)
P, Z, S = [], [], []                                                     # tiefster Punkt der Vorderkante, je Ziegel gesucht
for r in range(-1, 3):
    for c in range(-1, 5):
        for x in c * .2 + np.concatenate([.078 + g.normal(0, .020, 3), g.uniform(.02, .22, 3)] + ([[.119, .147, .171]] if (r, c) == (0, 0) else [])):
            s = Vector((x, r * geo.STEP - .03, geo.profil(x - c * .2) + HUB - .0116)); h = BVH.ray_cast(s, Vector((0, 1, 0)), .06)
            if not h[0]: continue
            R = g.uniform(.0019, .0033); P.append(np.array(h[0]) + DOWN * .0006 + [0, .0003, 0]); Z.append(-DOWN); S.append((R, R, R * g.uniform(.8, 1.15)))
streu('Haenger', [TR], P, Z, S)
# ------------------------------------------------------------ Kleinkram: Nadeln, Krümel
s = np.linspace(-.5, .5, 14); NM = [mesh(f'Nadel{i}', *geo.rohr(np.stack([s, g.uniform(-.25, .25) * (s * s - .25), .04 * np.sin(5 * s)], -1), .011 * np.sqrt(np.clip(1.02 - (2 * s) ** 6, .02, 1)), 6), mat=NADEL) for i in range(5)]; P, Z, S, X = [], [], [], []
for _ in range(120):
    c = g.integers(-1, 5); x, y = c * .2 + .078 + g.normal(0, .032), g.integers(-1, 3) * geo.STEP + g.uniform(.02, .31); h = lot(x, y)
    if h: P.append(h[0] + h[1] * .0007); Z.append(h[1]); S.append(g.uniform(.012, .030)); X.append((g.normal(0, .5), 1, 0))
streu('Nadeln', NM, P, Z, S, X); P, Z, S = [], [], []; b = geo.kuppe(9, 6); BR = mesh('Brocken', b['v'] * [1, .8, 1.3] + g.normal(0, .12, b['v'].shape), b['f'], mat=ERDE)
for _ in range(1500):
    c = g.integers(-1, 5); x, y = c * .2 + .078 + g.normal(0, .036), (g.integers(-1, 3) + 1) * geo.STEP - .002 - abs(g.normal(0, .05)); h = lot(x, y)
    if h: P.append(h[0]); Z.append(h[1]); S.append(.0003 + .0016 * g.random() ** 3)
streu('Kruemel', [BR], P, Z, S)
# ------------------------------------------------------------ Kamera, Licht, Himmel
CP, CT = Vector((-.105, -.285, .128)), Vector((.115, .004, .008)); cd = bpy.data.cameras.new('K'); cam = bpy.data.objects.new('K', cd); sc.collection.objects.link(cam); sc.camera = cam; cp, ct = ROOF @ CP, ROOF @ CT; cam.location = cp; cam.rotation_euler = (ct - cp).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 35; cd.sensor_width = 36; cd.clip_start = .005; cd.shift_y = .06; cd.dof.use_dof = True; cd.dof.focus_distance = (ct - cp).length; cd.dof.aperture_fstop = A['blende']; cd.dof.aperture_blades = 9
az, el = math.radians(A['az']), math.radians(A['el']); SV = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))); l = bpy.data.lights.new('Sonne', 'SUN'); l.energy = A['sonne']; l.angle = math.radians(.9); l.color = (1, .73, .44); so = bpy.data.objects.new('Sonne', l); so.rotation_euler = SV.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so)
W = bpy.data.worlds.new('W'); W.use_nodes = True; sc.world = W; nt = W.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); im = nt.nodes.new('ShaderNodeTexEnvironment'); im.image = bpy.data.images.load(f"{HERE}/assets/{A['himmel']}.hdr"); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(A['dreh']); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0]); nt.links.new(im.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = A['welt']
if A['regen']:                                                            # letzte Tropfen des Schauers, Streifen in der Verschlusszeit
    RG = mesh('Regen', np.array(KG.vertices[0].co)[None].repeat(3, 0), [[0, 1, 2]]); fw = np.array((ct - cp).normalized()); re = np.cross(fw, [0, 0, 1.]); re /= np.linalg.norm(re); up = np.cross(re, fw); n = 80; d = .16 + 2.4 * g.random(n) ** 1.6; P = np.array(cp) + fw * d[:, None] + re * (g.uniform(-.6, .6, n) * d)[:, None] + up * (g.uniform(-.35, .5, n) * d)[:, None]; ax = np.array([.16, .02, 1.]) + g.normal(0, .025, (n, 3)); KR = KG.copy(); KR.materials.clear(); KR.materials.append(wasser('Regen', .22)); ob = streu('Regen', [KR], P @ RI, ax @ RI, np.stack([.0003 + 0 * d, .0003 + 0 * d, g.uniform(.012, .026, n)], 1))
# ------------------------------------------------------------ Rechnen
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = A['spp']; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; c.blur_glossy = .3
r = sc.render; r.resolution_x, r.resolution_y = A['w'], A['h']; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.filepath = A['out']; os.makedirs(os.path.dirname(A['out']) or '.', exist_ok=True)
if A['box']: r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, A['box'].split(','))
t1 = time.time(); bpy.ops.render.render(write_still=True); print('Bild', round(time.time() - t1), 's, gesamt', round(time.time() - t0), 's')
