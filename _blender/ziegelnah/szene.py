"""Film «Der erste Ziegel»: Tropfen löst sich, Böe, Ziegel reißen ab, darunter die Latten. 5 s, 30 B/s, Zeitlupe.
  python szene.py out=/tmp/z/pc w=640 h=360 spp=32 frames=0-149:15       (Hochformat: w=360 h=640)
schreibt lineare EXR; danach  python nach.py ORDNER_EXR ORDNER_PNG 1.05"""
import bpy, sys, os, math, time, numpy as np
from scipy.interpolate import PchipInterpolator
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import geo
A = dict(out='/tmp/z/out', frames='0', nur='', w=640, h=360, cam='', los=1, spp=48, moos=1., fein=1., box='', himmel='welt', dreh=290., sonne=12., welt=.30, blende=9., az=90., el=31., regen=1, raum=16.)
for a in sys.argv[1:]: k, v = a.split('=', 1); A[k] = type(A[k])(v)
if A['los'] and (A['frames'] == 'all' or '-' in A['frames'] or ',' in A['frames']):      # Blender gibt den Speicher zwischen den Bildern nicht frei: je 3 Bilder ein eigener Prozess
    import subprocess; L_ = []
    for x in ('0-195' if A['frames'] == 'all' else A['frames']).split(','): a, d, b = x.partition('-'); b, _, st = b.partition(':'); L_ += range(int(a), int(b) + 1, int(st or 1)) if d else [int(a)]
    L_ = [f for f in L_ if not os.path.exists(f"{A['out']}/{f:04d}.exr")]
    for i in range(0, len(L_), 3):
        for versuch in range(2):
            c = subprocess.run([sys.executable, os.path.abspath(__file__)] + [f'{k}={v}' for k, v in A.items() if k not in ('frames', 'los') and v != ''] + ['los=0', 'frames=' + ','.join(map(str, L_[i:i + 3]))]).returncode
            if not c: break
    fehlt = [f for f in L_ if not os.path.exists(f"{A['out']}/{f:04d}.exr")]; print('DONE alle, fehlt:', fehlt, flush=True); sys.exit(1 if fehlt else 0)
t0 = time.time(); g = np.random.default_rng(7); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
PITCH = math.radians(40); ROOF = Matrix.Rotation(PITCH, 4, 'X'); RI = np.array(ROOF.to_3x3()); DOWN = RI.T @ np.array([0, 0, -1.])     # Schwerkraft im Dachsystem
# ------------------------------------------------------------ Hilfen
def mesh(name, v, f, a=None, mat=None):
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); n = f.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, n, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for k, x in (a or {}).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(x, np.float32))
    me.update(); mat and me.materials.append(mat); return me
def obj(me, M=None, an=None):
    o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); M = M or Matrix()
    if an is None: o.matrix_world = ROOF @ M
    else: o.parent = an; o.matrix_basis = M
    return o
RN, CN = range(-2, 9), range(-26, 8)                                                # Reihen, Spalten: Dachfläche von «Dach im Schnitt», nach links verlängert
_q = np.random.default_rng(5); FLUG = {(1, -1): 91.5, (1, 0): 93.5, (0, -1): 95.5, (0, 0): 97.5}      # Bild, in dem der Ziegel abreißt: erst diese vier, dann läuft die Welle über das Dach
for r_ in RN:
    for c_ in CN:
        if (r_, c_) not in FLUG: d_ = math.hypot((c_ + .5) * .2, (r_ + .5) * .312 - .3); FLUG[r_, c_] = 101. + 12.5 * d_ + _q.normal(0, 2.2)
TRAG = {}
def traeger(k): e = bpy.data.objects.new('T' + '_'.join(map(str, k)), None); sc.collection.objects.link(e); e.matrix_world = ROOF; TRAG[k] = e; return e
for k in FLUG: traeger(k)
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
    kr = t.m_('MAXIMUM', f1, f2); fi = t.rng(t.noise(ob, 60, 7, .75, t.m_('ADD', w, 9.)), .33, .56); fi = t.m_('MULTIPLY', fi, t.m_('SUBTRACT', 1., t.m_('MULTIPLY', kr, .85))); c = t.hsv(c, .5, t.rng(fi, 0, 1, 1.08, 1.22), t.rng(fi, 0, 1, .70, .47))
    b = t.bump(mi, .0006, .30); b = t.bump(fe, .0006, .9, b); b = t.bump(sa, .00042, 1., b); b = t.bump(t.m_('SUBTRACT', korn, t.m_('MULTIPLY', loch, 1.4)), .00020, 1., b); film = t.bump(t.noise(ob, 240, 3, .6, w), .0005, .45)
    p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': t.rng(fe, .3, .7, .50, .74), 'Specular IOR Level': .42, 'Normal': b, 'Coat Weight': t.rng(fi, 0, 1, .35, 1.), 'Coat Roughness': t.m_('ADD', t.rng(fi, 0, 1, .28, .06), t.m_('MULTIPLY', fe, .10)), 'Coat IOR': 1.333, 'Coat Normal': t.bump(sa, .00010, .6, t.bump(fe, .00016, .6, film))}); return t.out(p)
def moos():
    t = NT('Moos'); u = t.attr('u'); r = t.n('ObjectInfo').outputs['Random']; r2 = t.m_('FRACT', t.m_('MULTIPLY', r, 13.7)); ps = t.n('ObjectInfo').outputs['Location']; fl = t.noise(ps, 22, 3)
    c = t.n('ValToRGB', {0: u}); e = c.color_ramp; e.elements[0].position = .12; e.elements[0].color = (.045, .026, .010, 1); e.elements[1].position = 1.; e.elements[1].color = (.265, .310, .030, 1); q = e.elements.new(.55); q.color = (.070, .098, .011, 1); q = e.elements.new(.84); q.color = (.150, .200, .018, 1); c = c.outputs[0]
    c = t.hsv(c, t.rng(fl, .3, .7, .478, .515), t.rng(r2, 0, 1, .82, 1.06, False), t.rng(r, 0, 1, .62, 1.28, False)); c = t.mix(t.rng(r2, .90, .93, 0, .8), c, (.23, .135, .045))
    p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .34, 'Specular IOR Level': .5}); tl = t.n('BsdfTranslucent', {0: t.hsv(c, .492, 1.12, 2.0)}); return t.out(t.n('MixShader', {0: .46, 1: p, 2: tl}))
def kapsel():
    t = NT('Kapsel'); u = t.attr('u'); r = t.n('ObjectInfo').outputs['Random']; c = t.mix(u, t.mix(r, (.36, .085, .020), (.46, .22, .045)), t.mix(r, (.20, .075, .022), (.30, .24, .055))); p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .3}); return t.out(t.n('MixShader', {0: .35, 1: p, 2: t.n('BsdfTranslucent', {0: t.hsv(c, .5, 1.1, 1.8)})}))
def wasser(name='Wasser', dicht=1., rau=0.):
    t = NT(name); gl = t.n('BsdfGlass', {'Color': (1, 1, 1, 1), 'Roughness': rau, 'IOR': 1.333})
    if rau: gl = t.n('MixShader', {0: t.n('Fresnel', {'IOR': 1.6}).outputs[0], 1: gl, 2: t.n('BsdfGlossy', {'Roughness': .07})})
    tr = t.n('BsdfTransparent'); lp = t.n('LightPath').outputs; x = t.n('MixShader', {0: t.m_('MAXIMUM', lp['Is Shadow Ray'], lp['Is Diffuse Ray']), 1: gl, 2: tr})
    if dicht < 1: x = t.n('MixShader', {0: dicht, 1: tr, 2: x})
    return t.out(x)
def einfach(name, a, b, f=40, rough=.8, tl=0.):
    t = NT(name); ob = t.n('TexCoord').outputs['Object']; r = t.n('ObjectInfo').outputs['Random']; n = t.noise(ob, f, 4, .6, t.m_('MULTIPLY', r, 30.)); c = t.hsv(t.mix(t.rng(n, .3, .7), a, b), .5, 1., t.rng(r, 0, 1, .6, 1.3, False)); p = t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Normal': t.bump(n, .0006, .6)}); return t.out(p if not tl else t.n('MixShader', {0: tl, 1: p, 2: t.n('BsdfTranslucent', {0: t.hsv(c, .5, 1.1, 1.6)})}))
TON, MOOS, KAPSEL, WASSER, ERDE = ton(), moos(), kapsel(), wasser(), einfach('Erde', (.022, .015, .009), (.060, .042, .022), 300, .9); NADEL = einfach('Nadel', (.10, .045, .018), (.24, .125, .050), 200, .5)
# ------------------------------------------------------------ Dach
NV = 9; ZG = [geo.ziegel(i + 1, A['fein']) for i in range(NV)]; ZM = [mesh(f'Ziegel{i}', z['v'], z['f'], z['a'], TON) for i, z in enumerate(ZG)]; HUB = .0205; NEIG = math.atan(HUB / geo.STEP); BV, BF, BT, M0, VAR, o = [], [], [], {}, {}, 0
g2 = np.random.default_rng(23)
def setz(r, c, g):
    i = int(g.integers(NV)); i = {(0, 0): 0, (0, 1): 3, (0, -1): 5, (1, 0): 2, (1, 1): 6, (0, 2): 4}.get((r, c), i)
    return i, Matrix.Translation((c * geo.COVER + g.normal(0, .0016), r * geo.STEP + g.normal(0, .0028), HUB + g.normal(0, .0006))) @ Matrix.Rotation(-NEIG + g.normal(0, .003), 4, 'X') @ Matrix.Rotation(g.normal(0, .008), 4, 'Z') @ Matrix.Rotation(g.normal(0, .006), 4, 'Y')
LEGE = {(r, c): setz(r, c, g) for r in range(-2, 8) for c in range(-3, 13)}          # Reihenfolge der Zufallszahlen nicht ändern: davon hängt das abgenommene Nahbild ab
for r in RN:
    for c in CN:
        i, M = LEGE.get((r, c)) or setz(r, c, g2); M0[r, c] = M; VAR[r, c] = i; obj(ZM[i], M, TRAG[r, c])
        if r < 3 and -4 < c < 7: z = ZG[i]; m = np.array(M); BV.append(z['v'] @ m[:3, :3].T + m[:3, 3]); BF.append(z['f'] + o); BT += [(r, c)] * len(z['f']); o += len(z['v'])
BV = np.concatenate(BV); BF = np.concatenate(BF); BVH = BVHTree.FromPolygons(BV.tolist(), BF.tolist()); print('Dach', round(time.time() - t0), 's', flush=True)
def lot(x, y, z=.12):
    h = BVH.ray_cast(Vector((x, y, z)), Vector((0, 0, -1))); return (np.array(h[0]), np.array(h[1]) * (1 if h[1].z > 0 else -1), BT[h[2]]) if h[0] else None
# ------------------------------------------------------------ Streuen über Geometry Nodes
_gn = None
def baum():
    global _gn
    if _gn: return _gn
    G = bpy.data.node_groups.new('streu', 'GeometryNodeTree'); G.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); G.interface.new_socket('Set', in_out='INPUT', socket_type='NodeSocketCollection'); G.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = G.nodes; L = G.links; gi, go = n.new('NodeGroupInput'), n.new('NodeGroupOutput'); ci = n.new('GeometryNodeCollectionInfo'); ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; L.new(gi.outputs[1], ci.inputs['Collection'])
    def na(k, ty): d = n.new('GeometryNodeInputNamedAttribute'); d.data_type = ty; d.inputs['Name'].default_value = k; return d.outputs[0]
    e = n.new('FunctionNodeEulerToRotation'); L.new(na('rot', 'FLOAT_VECTOR'), e.inputs[0]); ip = n.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; L.new(gi.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance']); L.new(na('idx', 'INT'), ip.inputs['Instance Index']); L.new(e.outputs[0], ip.inputs['Rotation']); L.new(na('scl', 'FLOAT_VECTOR'), ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0]); _gn = G; return G
def achsen(Z, X):
    Z = np.asarray(Z, float); Z = Z / np.linalg.norm(Z, axis=1, keepdims=True); X = X - Z * (X * Z).sum(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(Z, X)
    return np.stack([np.arctan2(Y[:, 2], Z[:, 2]), -np.arcsin(np.clip(X[:, 2], -1, 1)), np.arctan2(X[:, 1], X[:, 0])], 1)
def setze(ob, pos=None, rot=None, scl=None):
    me = ob.data
    if pos is not None: me.vertices.foreach_set('co', np.asarray(pos, np.float32).ravel())
    if rot is not None: me.attributes['rot'].data.foreach_set('vector', np.asarray(rot, np.float32).ravel())
    if scl is not None: me.attributes['scl'].data.foreach_set('vector', np.asarray(scl, np.float32).ravel())
    me.update(); ob.update_tag()
def streu(name, ms, pos, Z, scl, X=None, ids=None):
    """Z: Achse nach oben je Punkt; X: Längsrichtung (sonst zufällig); ids: Ziegel, auf dem der Punkt sitzt. Liefert [(Objekt, Punkte, Z, X)]"""
    pos = np.asarray(pos, float); n = len(pos); Z = np.asarray(Z, float); X = g.normal(size=(n, 3)) if X is None else np.asarray(X, float); eul = achsen(Z, X); scl = np.asarray(scl, float); scl = np.repeat(scl[:, None], 3, 1) if scl.ndim == 1 else scl; wahl = g.integers(0, len(ms), n)
    co = bpy.data.collections.new(name); [co.objects.link(bpy.data.objects.new(f'{name}_{i:03d}', m)) for i, m in enumerate(ms)]; gr = {}
    for i in range(n): gr.setdefault(ids[i] if ids is not None and ids[i] in TRAG else None, []).append(i)
    aus = []
    for k, i in gr.items():
        i = np.array(i); me = bpy.data.meshes.new(name + 'P'); me.vertices.add(len(i)); me.vertices.foreach_set('co', pos[i].astype(np.float32).ravel())
        for q, v in (('rot', eul), ('scl', scl)): me.attributes.new(q, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v[i].astype(np.float32).ravel())
        me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', wahl[i].astype(np.int32)); ob = obj(me, None, TRAG.get(k)); m = ob.modifiers.new('s', 'NODES'); m.node_group = baum(); m[[s for s in m.node_group.interface.items_tree if s.name == 'Set'][0].identifier] = co; aus.append((ob, pos[i], Z[i], X[i]))
    return aus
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
    C += [(.045, .009, .012), (.060, .010, .014), (.075, .011, .014), (.090, .010, .013), (.104, .008, .010), (.052, -.006, .015), (.070, -.010, .019), (.090, -.006, .013), (.106, -.012, .009), (.036, -.014, .008), (.262, -.007, .014), (.282, -.010, .018), (.301, -.006, .011)]      # im Schärfebereich
    return C
kp = geo.kuppe(); KUM = mesh('Kuppe', kp['v'] * [1, 1, 1.25], kp['f'], mat=wasser('Kuppe', 1., .02))
MT = [mesh(f'Trieb{i}', **{**geo.trieb(i), 'mat': MOOS}) for i in range(8)]; MK = [mesh(f'Sporn{i}', **{**geo.sporn(i), 'mat': KAPSEL}) for i in range(6)]; b = geo.kuppe(16, 8); ME = [mesh('Erde', b['v'] * [1, 1, 1.8], b['f'], mat=ERDE)]
def wachse(POL, lot, dicht=1., lang=1.):
    """Moospolster auf der Fläche, die lot(x, y, z) trifft"""
    P, Z, S, KP, KZ, KS, EP, EZ, ES, PI, KI, EI = ([] for _ in range(12))
    for x, y, R in POL:
        h0 = lot(x, y)
        if h0 is None: continue
        c, n0, id0 = h0; EI.append(id0); hoch = n0 * .75 + -DOWN * .45; hoch /= np.linalg.norm(hoch); H = R * g.uniform(.5, .85); EP.append(c - hoch * H * .1); EZ.append(hoch); ES.append((R * .84, R * .84, H * .72)); nn = int(1.05e6 * dicht * R * R * np.pi); q = R * np.sqrt(g.random(nn)); a = g.uniform(0, 6.283, nn); wob = 1 + .16 * np.sin(3 * a + g.uniform(0, 6)) + .10 * np.sin(5 * a + g.uniform(0, 6)); e1 = np.cross(hoch, [1., .2, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(hoch, e1)
        for qq, aa, ww in zip(q, a, wob):
            f = qq / R; off = (e1 * np.cos(aa) + e2 * np.sin(aa)) * qq * ww; h = lot(c[0] + off[0], c[1] + off[1], c[2] + .025)
            if h is None or abs(h[0][2] - c[2]) > R * 1.3 + .004: continue
            dom = H * math.sqrt(max(0, 1 - f * f)); l = g.uniform(.0030, .0050) * (1 - .25 * f) * lang; d = hoch + off / (R + 1e-9) * .75 * f + g.normal(0, .14, 3); P.append(h[0] + hoch * max(-.0006, dom - l * .55)); Z.append(d); S.append(l); PI.append(h[2])
            if R > .006 and g.random() < .028 / max(dicht, .3) * min(1, dicht * 1.4): KP.append(P[-1] + hoch * l * .3); KZ.append(hoch + g.normal(0, .16, 3)); KS.append(g.uniform(.008, .017)); KI.append(h[2])
    return P, Z, S, PI, KP, KZ, KS, KI, EP, EZ, ES, EI
SPORN = []
if A['moos'] > 0:
    POL = polster(); P, Z, S, PI, KP, KZ, KS, KI, EP, EZ, ES, EI = wachse(POL, lot, A['moos']); streu('Moos', MT, P, Z, S, None, PI); SPORN = streu('Sporn', MK, KP, KZ, KS, None, KI); streu('Erde', ME, EP, EZ, ES, None, EI); print('Moos', len(P), 'Triebe', len(KP), 'Kapseln', round(time.time() - t0), 's', flush=True)
    NAHR = lambda r, c: -3 < c < 6 and r < 3
    g1, g = g, g2
    for i in range(NV):                                                    # übriges Dach: je Ziegelform ein Bewuchs, der mitfliegt
        bv = BVHTree.FromPolygons(ZG[i]['v'].tolist(), ZG[i]['f'].tolist())
        def lk(x, y, z=.12):
            h = bv.ray_cast(Vector((x, y, z)), Vector((0, 0, -1))); return (np.array(h[0]), np.array(h[1]) * (1 if h[1].z > 0 else -1), None) if h[0] else None
        k = g.uniform(.5, 1.2); PO = [(.078 + g.normal(0, .034), geo.STEP - .010 - abs(g.normal(0, .012)), g.uniform(.006, .017) * (.6 + .4 * k)) for _ in range(int(7 * k))] + [(.040 + g.normal(0, .005), g.uniform(.02, .29), g.uniform(.003, .009)) for _ in range(5)] + [(g.uniform(.03, .2), g.uniform(.02, .28), g.uniform(.002, .007)) for _ in range(3)]
        P, Z, S, _, KP, KZ, KS, _, EP, EZ, ES, _ = wachse(PO, lk, .34, 1.7); fern = streu(f'MoosF{i}', MT, P, Z, S) + streu(f'ErdeF{i}', ME, EP, EZ, ES)
        P, Z, S = [], [], []
        for _ in range(60):
            x, y = g.uniform(.02, .22), g.uniform(.01, .30); h = lk(x, y)
            if h and h[1][2] > .3: r = .0008 + .0034 * g.random() ** 3; P.append(h[0]); Z.append(h[1]); S.append((r, r, r))
        KUPF = P, Z, S; fern += streu(f'KuppF{i}', [KUM], P, Z, S)
        for (r, c), v in VAR.items():
            if v != i or NAHR(r, c): continue
            for o_ in fern: q = o_[0].copy(); sc.collection.objects.link(q); q.parent = TRAG[r, c]; q.matrix_basis = M0[r, c]
        for o_ in fern: o_[0].hide_render = True
    g = g1; print('Moos fern', round(time.time() - t0), 's', flush=True)
# ------------------------------------------------------------ Wasser: Kuppen auf dem Ton, Perlen im Moos, hängende Tropfen an der Kante
kp = geo.kuppe(); MP = np.array(POL) if A['moos'] > 0 else np.zeros((0, 3)); KU = KUM; tp = geo.tropfen(); TR = mesh('Tropfen', tp['v'], tp['f'], mat=WASSER); bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12); KG = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); KG.materials.append(WASSER); KG.polygons.foreach_set('use_smooth', np.ones(len(KG.polygons), bool))
P, Z, S, I = [], [], [], []
for _ in range(3400):
    x, y = g.uniform(-.25, .75), g.uniform(-.30, .75); h = lot(x, y)
    if h is None or h[1][2] < .3 or (len(MP) and (np.linalg.norm(MP[:, :2] - [x, y], axis=1) < MP[:, 2] * 1.25).any()): continue
    r = .0005 + .0034 * g.random() ** 4; P.append(h[0] - h[1] * r * .05); Z.append(h[1]); S.append((r * g.uniform(.85, 1.3), r * g.uniform(.85, 1.3), r * g.uniform(.8, 1.2))); I.append(h[2])
streu('Kuppen', [KU], P, Z, S, None, I)
P, Z, S, I = [], [], [], []                                                     # tiefster Punkt der Vorderkante, je Ziegel gesucht
for r in range(-1, 3):
    for c in range(-1, 5):
        for x in c * .2 + np.concatenate([.078 + g.normal(0, .020, 3), g.uniform(.02, .22, 3)] + ([[.147, .171]] if (r, c) == (0, 0) else [])):
            s = Vector((x, r * geo.STEP - .03, geo.profil(x - c * .2) + HUB - .0116)); h = BVH.ray_cast(s, Vector((0, 1, 0)), .06)
            if not h[0]: continue
            R = g.uniform(.0019, .0033); P.append(np.array(h[0]) + DOWN * .0006 + [0, .0003, 0]); Z.append(-DOWN); S.append((R, R, R * g.uniform(.8, 1.15))); I.append((r, c))
streu('Haenger', [TR], P, Z, S, None, I)
# ------------------------------------------------------------ Kleinkram: Nadeln, Krümel
s = np.linspace(-.5, .5, 14); NM = [mesh(f'Nadel{i}', *geo.rohr(np.stack([s, g.uniform(-.25, .25) * (s * s - .25), .04 * np.sin(5 * s)], -1), .011 * np.sqrt(np.clip(1.02 - (2 * s) ** 6, .02, 1)), 6), mat=NADEL) for i in range(5)]; P, Z, S, X, I = [], [], [], [], []
for _ in range(120):
    c = g.integers(-1, 5); x, y = c * .2 + .078 + g.normal(0, .032), g.integers(-1, 3) * geo.STEP + g.uniform(.02, .31); h = lot(x, y)
    if h: P.append(h[0] + h[1] * .0007); Z.append(h[1]); S.append(g.uniform(.012, .030)); X.append((g.normal(0, .5), 1, 0)); I.append(h[2])
streu('Nadeln', NM, P, Z, S, X, I); P, Z, S, I = [], [], [], []; b = geo.kuppe(9, 6); BR = mesh('Brocken', b['v'] * [1, .8, 1.3] + g.normal(0, .12, b['v'].shape), b['f'], mat=ERDE)
for _ in range(1500):
    c = g.integers(-1, 5); x, y = c * .2 + .078 + g.normal(0, .036), (g.integers(-1, 3) + 1) * geo.STEP - .002 - abs(g.normal(0, .05)); h = lot(x, y)
    if h: P.append(h[0]); Z.append(h[1]); S.append(.0003 + .0016 * g.random() ** 3); I.append(h[2])
streu('Kruemel', [BR], P, Z, S, None, I)
az, el = math.radians(A['az']), math.radians(A['el']); SV = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))); l = bpy.data.lights.new('Sonne', 'SUN'); l.energy = A['sonne']; l.angle = math.radians(.9); l.color = (1, .73, .44); so = bpy.data.objects.new('Sonne', l); so.rotation_euler = SV.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so)
W = bpy.data.worlds.new('W'); W.use_nodes = True; sc.world = W; nt = W.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); im = nt.nodes.new('ShaderNodeTexEnvironment'); im.image = bpy.data.images.load(f"{HERE}/assets/{A['himmel']}.hdr"); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(A['dreh']); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], im.inputs[0]); nt.links.new(im.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = A['welt']
im2 = nt.nodes.new('ShaderNodeTexEnvironment'); im2.image = bpy.data.images.load(f'{HERE}/assets/farm_field_puresky.hdr'); nt.links.new(mp.outputs[0], im2.inputs[0]); b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[1].default_value = A['welt']; nt.links.new(im2.outputs[0], b2.inputs[0]); lp_ = nt.nodes.new('ShaderNodeLightPath'); mi_ = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp_.outputs['Is Camera Ray'], mi_.inputs[0]); nt.links.new(b2.outputs[0], mi_.inputs[1]); nt.links.new(bg.outputs[0], mi_.inputs[2]); nt.links.new(mi_.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD').inputs[0])
# ------------------------------------------------------------ Unterbau: Latten, Sparren, dunkler Dachraum
def altholz():
    t = NT('Altholz'); ob = t.n('TexCoord').outputs['Object']; r = t.n('ObjectInfo').outputs['Random']; w = t.m_('MULTIPLY', r, 40.); la = t.n('VectorMath', {0: ob, 1: t.n('CombineXYZ', {0: t.n('Attribute', attribute_name='lx').outputs['Fac'], 1: 1., 2: 1.})}, operation='MULTIPLY').outputs[0]
    f = t.noise(la, 260, 5, .6, w); gr = t.noise(la, 45, 4, .6, w); fl = t.noise(ob, 14, 5, .65, w); c = t.mix(t.rng(f, .35, .65), (.085, .050, .027), (.235, .150, .085)); c = t.mix(t.rng(gr, .40, .68, 0, .6), c, (.150, .115, .080)); c = t.mix(t.rng(fl, .50, .66, 0, .75), c, (.040, .027, .018)); c = t.mix(t.rng(t.noise(ob, 1400, 2, .6), .60, .70, 0, .4), c, (.30, .25, .20))
    b = t.bump(f, .0012, .8); return t.out(t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .82, 'Specular IOR Level': .25, 'Normal': b}))
HOLZ = altholz()
def mesh_t(name, V, F, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [tuple(dict.fromkeys(f)) for f in F.tolist()]); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.attributes.new('lx', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(V), .045, np.float32)); me.update(); me.materials.append(mat); return me
def bohle(name, L, b, h, ort, laengs):
    """Balken mit runder, unregelmäßig gewetzter Kante; laengs: 0 = x, 1 = y"""
    n = int(L / .006); s = np.linspace(-L / 2, L / 2, n); k = 28; a = np.linspace(0, 2 * np.pi, k, endpoint=False) + np.pi / k; e = .14; q = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * b / 2, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * h / 2], 1); V = np.stack([np.repeat(s, k), np.tile(q[:, 0], n), np.tile(q[:, 1], n)], 1); sd = g.uniform(0, 50)
    V[:, 1:] *= 1 + .035 * geo.fbm(V * [1, 1, 1] + sd, 9, 3, 2)[:, None] + .012 * geo.fbm(V * [.1, 1, 1] + sd, 160, 2, 5)[:, None]; m = np.arange(n * k).reshape(n, k); F = np.stack([m[:-1], m[1:], np.roll(m, -1, 1)[1:], np.roll(m, -1, 1)[:-1]], -1).reshape(-1, 4); V = np.concatenate([V, V[:k], V[-k:], [V[:k].mean(0)], [V[-k:].mean(0)]]); e0 = n * k; j = np.arange(k); jn = (j + 1) % k; c0 = np.full(k, e0 + 2 * k); F = np.concatenate([F, np.stack([e0 + jn, e0 + j, c0, c0], 1), np.stack([e0 + k + j, e0 + k + jn, c0 + 1, c0 + 1], 1)]); me = mesh_t(name, V, F, HOLZ); return obj(me, Matrix.Translation(ort) @ Matrix.Rotation(math.pi / 2 * laengs + g.normal(0, .004), 4, 'Z'))
LZ = min(BV[(np.abs(BV[:, 1] - .325) < .01) & (BV[:, 0] > .03) & (BV[:, 0] < .15)][:, 2]) - .001
# ab hier zusätzlich das System von «Dach im Schnitt» (firstlinie/build.py): theirs = unser Dachsystem + VS
VS = Vector((-.325, .52, .157 - (LZ - .031))); OW = (ROOF.to_3x3() @ (-VS)); FL = 3.46
def lage(M): return ROOF.inverted() @ Matrix.Translation(OW) @ M                    # Weltmaß von firstlinie -> Dachsystem hier
def dl(x, y, z): return Vector((x, y, z)) - VS                                       # Dachmaß von firstlinie -> Dachsystem hier
LATTEN = {}
for r in range(-2, 9):                                                               # Latten in Stücken gestoßen, jedes reißt für sich ab
    y = r * geo.STEP + geo.LEN - .042; x = -5.1; st = 0
    if r == 8: y -= .02
    while x < 1.66:
        l = min(g.uniform(1.0, 1.9), 1.665 - x); l = 1.665 - x if 1.665 - x - l < .4 else l; o_ = bohle('Latte', l - .003, .050, .030, (x + l / 2, y, LZ - .015), 0); k = ('L', r, st); M = ROOF.inverted() @ o_.matrix_world; o_.parent = traeger(k); o_.matrix_basis = M
        fr0 = max(FLUG[q] for q in FLUG if q[0] in (r, r + 1) and x - .1 < (q[1] + .5) * .2 < x + l + .1); LATTEN[k] = (Vector((x + l / 2, y, LZ - .015)), (lambda v: 128 + (v - 128) * .62 if x + l > -1.2 and v > 128 else v)(max(fr0, 118) + g.uniform(3, 13))); x += l; st += 1
X_SP = [-.95 + .75 * i for i in range(-6, 4)]
HOLZ2 = HOLZ.copy(); HOLZ2.name = 'Sparrenholz'; h_ = HOLZ2.node_tree; b_ = next(x for x in h_.nodes if x.type == 'BSDF_PRINCIPLED'); q_ = b_.inputs['Base Color'].links[0].from_socket; n_ = h_.nodes.new('ShaderNodeHueSaturation'); n_.inputs['Saturation'].default_value = .74; n_.inputs['Value'].default_value = .72; h_.links.new(q_, n_.inputs['Color']); h_.links.new(n_.outputs[0], b_.inputs['Base Color'])
for x in X_SP: bohle('Sparren', FL + .1, .080, .180, dl(x, (FL - .1) / 2, .067), 1).data.materials[0] = HOLZ2
FM = NT('Klinker'); ob_ = FM.n('TexCoord').outputs['Object']; mp_ = FM.n('Mapping', {'Vector': ob_, 'Scale': (1 / 1.6,) * 3})
def klink(n, cs): im = bpy.data.images.load(f'{HERE}/assets/klinker_{n}.jpg'); im.colorspace_settings.name = cs; return FM.n('TexImage', {0: mp_}, image=im, projection='BOX', projection_blend=.05).outputs[0]
kf = FM.hsv(FM.mix(FM.rng(FM.noise(ob_, 1.3, 6, .65), .40, .68, 0, .55), FM.mix(1., klink('diff', 'sRGB'), (.70, .62, .58), 'MULTIPLY'), (.045, .036, .028)), .5, .86, .70); FM.out(FM.n('BsdfPrincipled', {'Base Color': kf, 'Roughness': .8, 'Specular IOR Level': .3, 'Normal': FM.bump(klink('disp', 'Non-Color'), .010, 1.)})); KLINKER = FM.m
def koerper(name, pts, dicke, achse, mat):
    """ebenes Vieleck pts (3D), entlang achse um dicke ausgezogen"""
    n = len(pts); a = np.array(pts, float); b = a + np.array(achse, float) * dicke; me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in np.concatenate([a, b])], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.update(); me.materials.append(mat); return obj(me, lage(Matrix()))
c4, s4 = math.cos(PITCH), math.sin(PITCH); GR = -2.75; XR_, XL_ = 1.335, -5.45; yv = .10; fy, fz = FL * c4, FL * s4; un = -.035                           # Hausmaße in Weltmaß firstlinie; un = Mauer endet knapp unter den Sparren
kante = lambda y: y * s4 / c4 + un / c4
xg = XR_ - .008; ga, gb, gc, gd = fy - .42, fy + .42, .30, 1.30
for pg in ([(yv, GR), (2 * fy - yv, GR), (2 * fy - yv, kante(yv)), (yv, kante(yv))], [(yv, kante(yv)), (ga, kante(yv)), (ga, kante(ga))], [(gb, kante(yv)), (2 * fy - yv, kante(yv)), (gb, kante(ga))], [(ga, kante(yv)), (gb, kante(yv)), (gb, gc), (ga, gc)], [(ga, gd), (gb, gd), (gb, kante(ga)), (fy, kante(fy)), (ga, kante(ga))]): koerper('Giebel', [(xg, y_, z_) for y_, z_ in pg], -.23, (1, 0, 0), KLINKER)
koerper('GiebelL', [(XL_, yv, GR), (XL_, 2 * fy - yv, GR), (XL_, 2 * fy - yv, kante(yv)), (XL_, fy, kante(fy)), (XL_, yv, kante(yv))], .24, (1, 0, 0), KLINKER)
GLAS = NT('Glas'); GLAS.out(GLAS.n('BsdfPrincipled', {'Base Color': (.012, .015, .018, 1), 'Roughness': .03, 'Specular IOR Level': .8})); LACK = NT('Lack'); LACK.out(LACK.n('BsdfPrincipled', {'Base Color': LACK.hsv(LACK.mix(LACK.rng(LACK.noise(LACK.n('TexCoord').outputs['Object'], 9, 6, .7), .45, .70, 0, .5), (.62, .60, .54), (.30, .27, .22)), .5, 1., .9), 'Roughness': .45})); ZN = NT('Zink'); ZN.out(ZN.n('BsdfPrincipled', {'Base Color': ZN.mix(ZN.rng(ZN.noise(ZN.n('TexCoord').outputs['Object'], 7, 6, .7), .35, .65), (.16, .17, .18), (.34, .35, .35)), 'Metallic': .8, 'Roughness': ZN.rng(ZN.noise(ZN.n('TexCoord').outputs['Object'], 14, 5, .7), .3, .7, .35, .62)}))
def wand(x0, x1, z0, z1, d=.24, y=None, m=None): koerper('Front', [(x0, yv if y is None else y, z0), (x1, yv if y is None else y, z0), (x1, yv if y is None else y, z1), (x0, yv if y is None else y, z1)], d, (0, 1, 0), m or KLINKER)
FUGE_ = KLINKER; FE = [(-3.75, -2.60), (-1.00, .15)]; ZT = kante(yv) - .02; Z0, Z1 = -1.85, -.62; yk = yv + .008; wand(XL_, XR_ - .24, GR, Z0, y=yk); wand(XL_, XR_ - .24, Z1, ZT, y=yk); xs = [XL_] + [v for p in FE for v in p] + [XR_ - .24]
for i in range(0, len(xs), 2): wand(xs[i], xs[i + 1], Z0, Z1, y=yk)
a_ = np.linspace(math.pi, 2 * math.pi, 22); n_ = 160; lx_ = np.linspace(XL_, XR_ + .05, n_); V = np.concatenate([np.stack([np.repeat(lx_, 22), np.tile(-.165 + q * np.cos(a_), n_), np.tile(-.005 + q * np.sin(a_), n_) + .004 * np.repeat(geo.fbm(np.stack([lx_, 0 * lx_, 0 * lx_], 1), 1.4, 2, 3), 22)], 1) for q in (.070, .066)]); q = np.arange(n_ * 22).reshape(n_, 22); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); F2 = np.stack([q[:-1, 0], q[1:, 0], q[1:, 0] + n_ * 22, q[:-1, 0] + n_ * 22], -1); obj(mesh('Rinne', V, np.concatenate([F, F[:, ::-1] + n_ * 22, F2]), mat=ZN.m), lage(Matrix()))
DU = einfach('Dunkel', (.050, .036, .024), (.115, .085, .058), 6, .95)
hy = lambda t: (fy + t * c4, fz - t * s4 + .15); koerper('Rueckseite', [(XL_, *hy(0)), (XR_ + .03, *hy(0)), (XR_ + .03, *hy(FL + .1)), (XL_, *hy(FL + .1))], .03, (0, s4, c4), HOLZ); koerper('Hinten', [(XL_, 2 * fy - yv - .24, GR), (XR_ - .24, 2 * fy - yv - .24, GR), (XR_ - .24, 2 * fy - yv - .24, kante(yv) + .16), (XL_, 2 * fy - yv - .24, kante(yv) + .16)], .24, (0, 1, 0), KLINKER)
for i, x in enumerate(X_SP): koerper('SpH', [(x - .04, *hy(0)), (x + .04, *hy(0)), (x + .04, *hy(FL + .1)), (x - .04, *hy(FL + .1))], -.17, (0, s4, c4), HOLZ)
for i in range(int(2 * fy / .175)):                                                 # Dielen des Dachbodens, waagerecht
    o_ = bohle('Diele', 6.5, .172, .026, (0, 0, 0), 0); o_.matrix_world = Matrix.Translation(OW) @ Matrix.Translation((-2.05, .30 + i * .175, -.32 + g.normal(0, .002)))
for x in X_SP[1:-1]: o_ = bohle('Kehlbalken', 2.0, .08, .15, (0, 0, 0), 1); o_.matrix_world = Matrix.Translation(OW) @ Matrix.Translation((x + .081, fy, 1.25)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
fl = bpy.data.lights.new('Dachraum', 'AREA'); fl.energy = A['raum']; fl.size = 1.8; fl.color = (1, .80, .58); fo = bpy.data.objects.new('Dachraum', fl); sc.collection.objects.link(fo); fo.matrix_world = Matrix.Translation(OW) @ Matrix.Translation((-1.2, 1.9, .15)) @ Vector((0, .5, 1.)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); fo.visible_camera = False
# First: halbrunde Ziegel, gehen mit der Welle
FIRST = {}
a_ = np.linspace(-.06, math.pi + .06, 40); lx = np.linspace(0, .40, 60)
def firstz(i):
    ro = .115 + .010 * np.clip((lx - .34) / .02, 0, 1); O = np.stack([np.repeat(lx, 40), np.outer(ro, np.cos(a_)).ravel(), np.outer(ro, np.sin(a_)).ravel()], 1); I = O * [1, .87, .87]; O = O + .0009 * geo.fbm(O + i * 2.3, 60, 4, 3)[:, None] * np.stack([0 * O[:, 0], O[:, 1], O[:, 2]], 1) / .115; V = np.concatenate([O, I]); q = np.arange(2400).reshape(60, 40); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    R = [np.stack([w[:-1], w[1:], w[1:] + 2400, w[:-1] + 2400], -1) for w in (q[0], q[-1], q[:, 0], q[:, -1])]; F = np.concatenate([F, F[:, ::-1] + 2400, *R]); return mesh('First', V, F, {'alge': .5 + .4 * geo.fbm(V + i, 20, 4, 7), 'flechte': np.clip(geo.fbm(V + i, 45, 3, 8) * 2 - .5, 0, 1)}, TON)
FZ = [firstz(i) for i in range(3)]; x = XL_; i = 0
while x < XR_ - .05:
    M = lage(Matrix.Translation((x, fy + .02, fz + .235))) @ Matrix(); k = ('F', i, 0); obj(FZ[i % 3], M, traeger(k)); m_ = M @ Vector((.2, 0, 0)); FIRST[k] = (m_, max([FLUG[8, c] for c in CN if abs((c + .5) * .2 - m_.x) < .3] or [150]) + g.uniform(-1.5, 1.0)); x += .36; i += 1
# ------------------------------------------------------------ Haus im Detail: jeder Stein ein eigener Körper
ss = geo.ss
def dachp(P): return np.asarray(P, float) @ np.array(LH.to_3x3()).T + np.array(LH.translation)
LH = lage(Matrix()); LR = np.array(LH.to_3x3()).T; gh = np.random.default_rng(77)
def stein(i):
    """Klinker 240 x 71 x 60 (sichtbare Tiefe), Kanten gerundet und bestoßen; x Länge, y Höhe, z nach außen"""
    x = np.linspace(-.5, .5, 26); y = np.linspace(-.5, .5, 12); X, Y = np.meshgrid(x, y, indexing='ij'); X, Y = X.ravel(), Y.ravel(); a, h = .24, .071; dx, dy = (.5 - np.abs(X)) * a, (.5 - np.abs(Y)) * h; r = .006; e = np.minimum(dx, dy); z = np.where(e < r, -(r - np.sqrt(np.maximum(0, r * r - (r - e) ** 2))), 0); P = np.stack([X * a, Y * h, z], 1); S = P + i * 1.7
    z = z + .0011 * geo.fbm(S, 28, 3, 1) + .0006 * geo.fbm(S, 170, 3, 4) - .006 * ss(.35, .75, geo.fbm(S, 60, 3, 9)) * (e < .012); P[:, 2] = z; q = np.arange(26 * 12).reshape(26, 12); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    rand = np.concatenate([q[:, 0], q[-1, 1:], q[-2::-1, -1], q[0, -2:0:-1]]); n = len(P); T = P[rand].copy(); T[:, 2] = -.05; k = len(rand); W_ = np.stack([rand, n + np.arange(k), n + (np.arange(k) + 1) % k, np.roll(rand, -1)], 1); return mesh(f'Stein{i}', np.concatenate([P, T]), np.concatenate([F, W_]), mat=STEIN)
def steinton():
    t = NT('Steinton'); oi = t.n('ObjectInfo').outputs; r = oi['Random']; r2 = t.m_('FRACT', t.m_('MULTIPLY', r, 17.3)); ob = t.n('TexCoord').outputs['Object']; w = t.m_('MULTIPLY', r, 60.); po = t.n('NewGeometry').outputs['Position']; n1 = t.noise(ob, 24, 5, .62, w); n2 = t.noise(ob, 260, 4, .7, w); gr = t.noise(po, 1.1, 6, .68)
    c = t.n('ValToRGB', {0: r}); e = c.color_ramp; e.elements[0].color = (.060, .026, .018, 1); e.elements[1].color = (.265, .105, .055, 1); q = e.elements.new(.30); q.color = (.135, .048, .028, 1); q = e.elements.new(.72); q.color = (.205, .072, .038, 1); c = c.outputs[0]
    c = t.hsv(c, t.rng(r2, 0, 1, .488, .512, False), t.rng(r2, 0, 1, .80, 1.02, False), t.rng(n1, .3, .7, .68, 1.22)); c = t.mix(t.rng(n1, .52, .72, 0, .55), c, (.045, .030, .024)); c = t.mix(t.rng(n2, .56, .70, 0, .4), c, (.33, .22, .15)); c = t.mix(t.rng(gr, .46, .70, 0, .55), c, (.040, .033, .027))
    z = t.n('SeparateXYZ', {0: po}).outputs[2]; c = t.mix(t.m_('MULTIPLY', t.rng(t.m_('ADD', z, t.m_('MULTIPLY', gr, -1.1)), GR + OW.z + .0, GR + OW.z - .75, 0, .8), 1.), c, (.052, .062, .024)); lauf = t.noise(t.n('Mapping', {'Vector': po, 'Scale': (7., 7., .35)}), 1., 5, .6); c = t.mix(t.rng(lauf, .55, .72, 0, .45), c, (.030, .024, .020))
    b = t.bump(n1, .0012, .6); b = t.bump(n2, .0007, .9, b); return t.out(t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': t.rng(lauf, .40, .65, .74, .42), 'Specular IOR Level': .38, 'Normal': b}))
STEIN = steinton(); STE = [stein(i) for i in range(12)]
FU = NT('Fuge'); fo_ = FU.n('NewGeometry').outputs['Position']; FUGE = FU.out(FU.n('BsdfPrincipled', {'Base Color': FU.mix(FU.rng(FU.noise(fo_, 2.2, 7, .7), .38, .66), (.170, .155, .132), (.050, .045, .038)), 'Roughness': .92, 'Normal': FU.bump(FU.noise(fo_, 420, 4, .7), .0016, .9)}))
SP_, SX_, SZ_, SS_ = [], [], [], []
def mauer(o, eu, aussen, u0, u1, z0, z1, loch=(), oben=None):
    """Läuferverband ab o entlang eu; Löcher (u0, u1, z0, z1); oben(u) = schräge Oberkante"""
    o, eu, au = (np.array(v, float) for v in (o, eu, aussen)); i = 0; z = z0 + .0355
    while z < z1:
        u = u0 - (.125 if i % 2 else 0)
        while u < u1:
            a, b = max(u, u0), min(u + .24, u1); st = [(a, b)]
            for p, q, r, s in loch:
                if r - .02 < z < s + .02: st = [t for a_, b_ in st for t in ((a_, min(b_, p - .004)), (max(a_, q + .004), b_)) if t[1] - t[0] > .035]
            for a_, b_ in st:
                if b_ - a_ > .035 and (oben is None or z + .02 < oben((a_ + b_) / 2)): SP_.append(o + eu * (a_ + b_) / 2 + np.array([0, 0, z]) + au * gh.normal(0, .0011)); SX_.append(eu + gh.normal(0, .004, 3)); SZ_.append(au + gh.normal(0, .006, 3)); SS_.append(((b_ - a_) / .24, 1, 1))
            u += .25
        z += .081; i += 1
def rahmen(o, eu, aussen, a, b, z0, z1, tief=.10, kreuz=True):
    """Holzfenster in der Laibung, Glas, Sims aus gestellten Steinen"""
    o, eu, au = (np.array(v, float) for v in (o, eu, aussen)); q = lambda u, z, t: tuple(o + eu * u + np.array([0, 0, z]) + au * t); br = lambda p, r, s, t, d0, d, m: koerper('Fenster', [q(p, s, d0), q(r, s, d0), q(r, t, d0), q(p, t, d0)], d, tuple(-au), m)
    br(a, b, z0, z1, -tief - .035, .01, GLAS.m); mi = (a + b) / 2
    for p, r, s, t in ((a, a + .065, z0, z1), (b - .065, b, z0, z1), (a, b, z0, z0 + .075), (a, b, z1 - .065, z1)) + (((mi - .05, mi + .05, z0, z1), (a, b, z1 - .42, z1 - .375)) if kreuz else ((mi - .018, mi + .018, z0, z1),)): br(p, r, s, t, -tief + gh.uniform(0, .001), .06, LACK.m)
    for p, r, s, t in ((a, a + .004, z0, z1), (b - .004, b, z0, z1), (a, b, z1 - .004, z1)): br(p, r, s, t, -.002, .2, KLINKER)
    u = a - .04
    while u < b + .02: SP_.append(o + eu * (u + .036) + np.array([0, 0, z0 - .055]) + au * .035); SX_.append(np.array([0, 0, 1.]) + au * .22); SZ_.append(au + np.array([0, 0, .1])); SS_.append((.5, 1, 1.3)); u += .081
    u = a - .02
    while u < b: SP_.append(o + eu * (u + .036) + np.array([0, 0, z1 + .118]) + au * .004); SX_.append(np.array([0, 0, 1.]) + gh.normal(0, .01, 3)); SZ_.append(au); SS_.append((1, 1, 1)); u += .081
FO, FE_, FA = (0, yv, 0), (1, 0, 0), (0, -1, 0); loch = [(a, b, Z0 - .10, Z1 + .24) for a, b in FE]; mauer(FO, FE_, FA, XL_, XR_, GR - .1, ZT, loch)
for a, b in FE: rahmen(FO, FE_, FA, a, b, Z0, Z1)
GO, GE, GA = (XR_, 0, 0), (0, 1, 0), (1, 0, 0); GF = (fy - .42, fy + .42, .30, 1.30); ob_ = lambda u: kante(min(u, 2 * fy - u)) + .02; mauer(GO, GE, GA, yv, 2 * fy - yv, GR - .1, kante(fy), [(GF[0], GF[1], GF[2] - .10, GF[3] + .24)], ob_); rahmen(GO, GE, GA, *GF, kreuz=False)
CX0, CY0 = -2.9, fy + .30; ck = [((CX0, CY0, 0), (1, 0, 0), (0, -1, 0), .62), ((CX0 + .62, CY0, 0), (0, 1, 0), (1, 0, 0), .5)]      # Schornstein hinter dem First
for o_, e_, a__, l_ in ck: mauer(o_, e_, a__, 0, l_, fz - .5, fz + 1.05)
koerper('Kaminkern', [(CX0 + .008, CY0 + .008, fz - .6), (CX0 + .612, CY0 + .008, fz - .6), (CX0 + .612, CY0 + .008, fz + 1.05), (CX0 + .008, CY0 + .008, fz + 1.05)], .49, (0, 1, 0), FUGE); koerper('Kaminkopf', [(CX0 - .05, CY0 - .05, fz + 1.05), (CX0 + .67, CY0 - .05, fz + 1.05), (CX0 + .67, CY0 - .05, fz + 1.12), (CX0 - .05, CY0 - .05, fz + 1.12)], .60, (0, 1, 0), FUGE)
[o.data.materials.__setitem__(0, FUGE) for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('Giebel', 'Front', 'GiebelL', 'Hinten')]
streu('Steine', STE, dachp(SP_), np.array(SZ_) @ LR, SS_, np.array(SX_) @ LR); print('Steine', len(SP_), flush=True)
# Ortgangbretter, Fallrohr
for sg in (1, -1):
    y = lambda t: fy - sg * (fy + .13 - t * (fy + .13)); p = [(XR_ + .012, y(0), kante(-.13) - .02 + .0), (XR_ + .012, y(1), kante(fy) - .02), (XR_ + .012, y(1), kante(fy) + .285), (XR_ + .012, y(0), kante(-.13) + .285)]; koerper('Ortgang', p, .024, (1, 0, 0), LACK.m)
fx = 1.12; pf = np.array([(fx, -.165, -.07), (fx, -.165, -.16), (fx, -.14, -.22), (fx, -.02, -.36), (fx, yv - .065, -.44), (fx, yv - .065, -.55), (fx, yv - .065, -1.6), (fx, yv - .065, GR + .1)]); tt = np.linspace(0, 1, 90); pf = PchipInterpolator(np.linspace(0, 1, 8), pf, axis=0)(tt); V, F = geo.rohr(pf, .042, 20); obj(mesh('Fallrohr', V, F, mat=ZN.m), LH)
for z in (-.62, -1.5, -2.4): V, F = geo.rohr(np.array([(fx, yv - .065, z - .014), (fx, yv - .065, z), (fx, yv - .065, z + .014)]), .048, 20); obj(mesh('Schelle', V, F, mat=ZN.m), LH)
# Efeu: Ranken klettern an der rechten Hausecke, Blätter mit fünf Lappen
def blatt(i):
    g_ = np.random.default_rng(300 + i); th = np.linspace(-math.pi, math.pi, 61); r = .30 + .70 * np.exp(-(th / .34) ** 2) + sum(.44 * np.exp(-((np.abs(th) - m) / .30) ** 2) for m in (1.05,)) + .22 * np.exp(-((np.abs(th) - 2.1) / .33) ** 2); r *= 1 - .24 * np.exp(-((np.abs(th) - math.pi) / .28) ** 2); R = np.linspace(0, 1, 7); P = np.stack([np.outer(R, r * np.cos(th)).ravel(), np.outer(R, r * np.sin(th)).ravel()], 1); z = .16 * np.abs(P[:, 1]) - .22 * P[:, 0] ** 2 + .05 * np.sin(P[:, 0] * 7 + g_.uniform(0, 6)) * P[:, 1] + g_.normal(0, .06) * P[:, 1]
    adr = np.min([np.abs(((th[None, :] - m + math.pi) % (2 * math.pi)) - math.pi) * R[:, None] for m in (0, 1.05, -1.05, 2.1, -2.1)], 0).ravel(); q = np.arange(7 * 61).reshape(7, 61); return mesh(f'Efeu{i}', np.column_stack([P, z]), np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4), {'ader': adr, 'u': np.repeat(R, 61)}, EFEU)
t = NT('Efeu'); rn = t.n('ObjectInfo').outputs['Random']; ad = t.attr('ader'); c = t.mix(rn, (.020, .048, .012), (.052, .092, .020)); c = t.mix(t.rng(t.m_('FRACT', t.m_('MULTIPLY', rn, 9.1)), .86, .97), c, (.17, .055, .022)); c = t.mix(t.rng(ad, .055, .0, 0, .55), c, (.15, .19, .085)); EFEU = t.out(t.n('MixShader', {0: .30, 1: t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .30, 'Specular IOR Level': .5}), 2: t.n('BsdfTranslucent', {0: t.hsv(c, .49, 1.1, 1.9)})})); EB = [blatt(i) for i in range(7)]
P, Z, X, S, RV_, RF_, ro = [], [], [], [], [], [], 0
def ranke(u, v, ri, n, dick, tiefe=0):
    """u: Abwicklung um die Ecke (negativ = Front, positiv = Giebel), v: Höhe"""
    global ro; pk = []
    for i in range(n):
        ri += gh.normal(0, .20) - .10 * ri; u += .034 * math.sin(ri); v += .034 * math.cos(ri); fr_ = u < 0; p = np.array([XR_ + u, yv - .012, v]) if fr_ else np.array([XR_ + .012, yv + u, v]); au = np.array([0, -1., 0]) if fr_ else np.array([1., 0, 0]); la_ = np.array([1., 0, 0]) if fr_ else np.array([0, 1., 0])
        if v > (ZT - .10 if fr_ else ob_(yv + u) - .3) or u < -1.32 or u > 2.0: break
        pk.append(p)
        for _ in range(gh.poisson(2.3 if tiefe else 1.9)):
            s_ = gh.uniform(.028, .056) * (1 - .35 * i / n); P.append(p + la_ * gh.normal(0, .034) + np.array([0, 0, gh.normal(0, .03)]) + au * gh.uniform(.012, .060)); Z.append(au + np.array([0, 0, .55]) + gh.normal(0, .30, 3)); X.append(np.array([0, 0, -1.]) + la_ * gh.normal(0, .7) + au * .35); S.append(s_)
        if tiefe < 2 and gh.random() < .085: ranke(u, v, ri + gh.choice([-1, 1]) * gh.uniform(.5, 1.1), int(n * .5), dick * .6, tiefe + 1)
    if len(pk) > 4: V, F = geo.rohr(np.array(pk), np.linspace(dick, dick * .35, len(pk)), 5); RV_.append(V); RF_.append(F + ro); ro += len(V)
for i in range(34): ranke(gh.normal(.12, .42), GR + gh.uniform(-.05, .1), gh.normal(0, .35), int(gh.uniform(38, 92)), gh.uniform(.004, .009))
streu('Efeu', EB, dachp(P), np.array(Z) @ LR, S, np.array(X) @ LR); obj(mesh('Ranken', np.concatenate(RV_), np.concatenate(RF_), mat=NADEL), LH); print('Efeu', len(P), flush=True)
# Gras, Brennnesseln und Sträucher (Poly Haven, CC0)
def pflanze(n):
    vor = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{HERE}/assets/{n}/{n}.gltf'); neu = [o for o in bpy.data.objects if o not in vor]; ms = []
    for o in neu:
        if o.type != 'MESH': continue
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, 2] -= v[:, 2].min(); me.vertices.foreach_set('co', v.ravel()); me.update(); ms.append(me)
    for m in {x for me in ms for x in me.materials if x}:                             # an die Wiese angleichen
        nt_ = m.node_tree; b_ = next(x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED'); l_ = b_.inputs['Base Color'].links
        if l_: h_ = nt_.nodes.new('ShaderNodeHueSaturation'); h_.inputs['Hue'].default_value = .535 if 'grass' in n else .51; h_.inputs['Saturation'].default_value = 1.1; h_.inputs['Value'].default_value = 1.25 if 'grass' in n else .9; q_ = l_[0].from_socket; nt_.links.new(q_, h_.inputs['Color']); nt_.links.new(h_.outputs[0], b_.inputs['Base Color'])
    for o in neu: bpy.data.objects.remove(o)
    return ms
def setzen(name, ms, xy, s, neig=.10):
    xy = np.asarray(xy, float); n = len(xy); z = np.tile([0, 0, 1.], (n, 1)) + gh.normal(0, neig, (n, 3)) + np.array([.12, .07, 0]); a = gh.uniform(0, 6.283, n); return streu(name, ms, dachp(np.column_stack([xy, np.full(n, GR - .02)])), z @ LR, s, np.column_stack([np.cos(a), np.sin(a), 0 * a]) @ LR)
def draussen(p): return ~((p[:, 0] > XL_ - .08) & (p[:, 0] < XR_ + .06) & (p[:, 1] > yv - .06) & (p[:, 1] < 2 * fy - yv + .1))
p = np.concatenate([gh.uniform([-6.5, -5.5], [8.5, 8.5], (5200, 2)), np.column_stack([gh.uniform(XL_, XR_ + .2, 420), yv - np.abs(gh.normal(.10, .16, 420))]), np.column_stack([XR_ + np.abs(gh.normal(.10, .16, 420)), gh.uniform(yv, 2 * fy, 420)])]); p = p[draussen(p)]; GRM = pflanze('grass_medium_02'); setzen('Gras', GRM, p, gh.uniform(.8, 1.7, len(p)), .13)
rw = gh.uniform(0, 1, 15000) ** .75 * 34 + 5; aw = gh.uniform(math.radians(28), math.radians(150), 15000); p = np.column_stack([2.95 + rw * np.cos(aw), -2.6 + rw * np.sin(aw)]); hz_ = geo.fbm(np.column_stack([p, 0 * p[:, 0]]), .16, 3, 5); q = draussen(p) & (gh.uniform(-1, 1, len(p)) < .35 + 1.6 * hz_); p = p[q]; setzen('GrasFern', GRM, p, (.9 + .07 * rw[q]) * gh.uniform(.7, 1.5, len(p)), .16)
p = np.concatenate([np.column_stack([gh.uniform(-5.2, .9, 46), yv - .12 - np.abs(gh.normal(0, .30, 46))]), np.column_stack([XR_ + .12 + np.abs(gh.normal(0, .34, 44)), gh.uniform(1.2, 2 * fy, 44)])]); setzen('Strauch', pflanze('shrub_03') + pflanze('shrub_04'), p, gh.uniform(.9, 1.7, len(p)), .16)
p = np.concatenate([np.column_stack([gh.uniform(-5, 1.0, 16), yv - gh.uniform(.15, .55, 16)]), np.column_stack([XR_ + gh.uniform(.15, .6, 14), gh.uniform(.9, 5, 14)])]); setzen('Nessel', pflanze('nettle_plant'), p, gh.uniform(2.6, 4.2, len(p)))
x = XL_; i = 0                                                                        # Firstlatte mit Mörtelbrocken: darauf sitzen die Firstziegel
while x < XR_ - .05:
    l = min(g.uniform(1.3, 2.2), XR_ - x); o_ = bohle('Firstlatte', l - .003, .045, .075, (0, 0, 0), 0); o_.matrix_world = Matrix.Translation(OW) @ Matrix.Translation((x + l / 2, fy + .02, fz + .262)); k = ('L', 40 + i, 0); M = ROOF.inverted() @ o_.matrix_world; o_.parent = traeger(k); o_.matrix_basis = M; m_ = M.to_translation(); LATTEN[k] = (m_, max(v[1] for v in FIRST.values() if abs(v[0].x - m_.x) < l / 2 + .2) + g.uniform(3, 8)); x += l; i += 1
# Wiese: Foto von oben auf den Boden gelegt, im selben Licht wie das Haus
WI = NT('Wiese'); po = WI.n('NewGeometry').outputs['Position']; CPJ = Matrix.Translation(OW) @ Vector((2.95, -2.6, 1.35)); ri = WI.n('VectorMath', {0: po, 1: tuple(CPJ)}, operation='SUBTRACT').outputs[0]; ma = WI.n('Mapping', {'Vector': ri, 'Rotation': (0, 0, math.radians(A['dreh']))}); im = bpy.data.images.load(f'{HERE}/assets/welt.hdr'); wt = WI.n('TexEnvironment', {0: ma}, image=im).outputs[0]
WI.out(WI.n('BsdfDiffuse', {'Color': WI.mix(1., WI.hsv(wt, .5, .74, .17), (.92, .95, 1.), 'MULTIPLY')})); r_ = np.concatenate([[0], np.geomspace(.5, 400, 60)]); th = np.linspace(0, 2 * np.pi, 48, endpoint=False); v = np.stack([np.outer(r_, np.cos(th)).ravel(), np.outer(r_, np.sin(th)).ravel(), 0 * np.outer(r_, th).ravel()], 1); q = np.arange(len(v)).reshape(-1, 48); wi_ = obj(mesh('Wiese', v, np.stack([q[:-1], q[1:], np.roll(q, -1, 1)[1:], np.roll(q, -1, 1)[:-1]], -1).reshape(-1, 4), mat=WI.m), lage(Matrix.Translation((0, 0, GR)))); wi_.visible_diffuse = wi_.visible_glossy = False      # der Boden soll das abgenommene Licht der Nahaufnahme nicht verändern
# ------------------------------------------------------------ Zeit: Bild -> echte Sekunden (Zeitlupe)
NF = 196; FPS = 30.; fr = np.arange(-1, NF + 1, .05); rate = PchipInterpolator([-1, 30, 40, 52, 64, 74, 86, 95, 106, 122, 150, 170, 196], [.40, .28, .10, .10, .50, .85, .75, .27, .32, .72, .85, .6, .5])(fr); TA = np.concatenate([[0], np.cumsum((rate[1:] + rate[:-1]) / 2 * .05 / FPS)])
tau = lambda f: np.interp(f, fr, TA); rt = lambda f: np.interp(f, fr, rate); ss = geo.ss
def wackel(t, f, s, n=4): q = np.random.default_rng(s); return sum(np.sin(2 * np.pi * f * q.uniform(.6, 1.6) * t + q.uniform(0, 6.283)) for _ in range(n)) / n ** .5
T1, T2 = tau(60), tau(84)
T3, T4 = tau(168), tau(188)
def boe(t): return .10 + ss(T1, T2, t) * (.85 + .22 * wackel(t, 3.1, 5))                                       # Windstärke 0..~1.2
TT = np.linspace(-.1, TA[-1] + .1, 4000); WEG = np.cumsum(boe(TT)) * (TT[1] - TT[0])                             # zurückgelegter Wind
WR = np.array([.80, .42, .10]); WR /= np.linalg.norm(WR)                                                          # Windrichtung im Dachsystem: von links unten nach rechts oben
# ------------------------------------------------------------ Kamerabahn
END = RI.T @ np.array(OW + Vector((2.95, -2.6, 1.35))); ZIEL = RI.T @ np.array(OW + Vector((-.06, 1.08, .72)))        # letztes Bild = erstes Bild von «Dach im Schnitt»
HOCH = (A['cam'] == 'tel') if A['cam'] else A['h'] > A['w']; BRW, MX = (1300, .5) if HOCH else (2400, .29)              # wie _blender/dachfilm/build.py
KF = [0, 40, 70, 92, 106, 124, 144, 166, NF - 1]; KP_ = np.array([(.026, -.160, .046), (.016, -.178, .055), (-.030, -.225, .085), (-.090, -.292, .130), (-.070, -.400, .270), (.75, -.98, 1.02), (2.35, -1.52, 2.05), END, END]); KT = np.array([(.108, 0, -.006), (.112, 0, -.003), (.114, .002, .006), (.112, .020, .020), (.13, .16, .03), (.30, .62, -.02), (.29, .80, -.22), ZIEL, ZIEL])
from scipy.ndimage import gaussian_filter1d
ff = np.arange(-12, NF + 12); glatt = lambda K, si=4.: gaussian_filter1d(PchipInterpolator(KF, K, axis=0)(np.clip(ff, 0, NF - 1)), si, axis=0)[11:-11]
CPs, CTs = glatt(KP_), glatt(KT); foc = np.linalg.norm(PchipInterpolator(KF, np.array([(.119, 0, -.012)] * 3 + [(.115, 0, .0), (.11, .10, .0), (.25, .5, -.03), (.3, .8, -.05), ZIEL, ZIEL]), axis=0)(np.clip(np.arange(-1, NF + 1), 0, NF - 1)) - CPs, axis=1); foc = gaussian_filter1d(foc, 2.5)
# ------------------------------------------------------------ alles, was abreißt
TR_Y = -.62                                                                          # Traufe im Dachsystem
def riss(t, t0, P, art, sd, key):
    """Lage eines Stücks mit Drehachse P (Dachsystem). art: 'erst' die vier abgenommenen, 'ziegel', 'latte', 'first'. Klappert in der Böe, hebt ab; jedes mit eigener Bahn, manche rutschen nur ab"""
    q_ = np.random.default_rng(abs(hash_(key))); b = max(0., float(boe(min(t, t0))) - .35); s = max(0., t - t0); hebel = art in ('erst', 'ziegel')
    if art == 'erst': steig = float(np.clip((t - t0 + .11) / .11, 0, 1)) ** 2.2; ruck = (2.6 if key == (0, 0) else 1.5) * (.35 + .65 * abs(float(wackel(min(t, t0), 8, sd)))) + 2.2 * steig * abs(float(wackel(min(t, t0), 16, sd + 5))); th = -math.radians(ruck * b + 6 * steig)
    elif hebel: steig = float(ss(t0 - .10, t0, t)); th = -math.radians(.9 * b * (.35 + .65 * abs(float(wackel(min(t, t0), 8, sd)))) + 6 * steig ** 2)
    else: steig = float(ss(t0 - .06, t0, t)); th = -math.radians(1.0 * steig)
    if s <= 0: D = P; return Matrix.Translation(D) @ Matrix.Rotation(th, 4, 'X') @ Matrix.Translation(-D)
    if art == 'erst':
        u1, u2 = math.sin(sd * 2.1), math.cos(sd * 1.3); th -= (5.5 + 1.5 * u1) * s + 26 * s * s * (1 if s < .25 else .25 / s); wo = Vector((17 * s * s, -.055 * float(ss(0, .05, s)) + 10 * s * s, 31 * s * s + .25 * s)); gier = (3.2 + u1) * s * s * 5; roll = -2.6 * s * float(ss(.02, .1, s)) * (1 + .4 * u2)
        D = P + Vector((0, -geo.LEN * .5 * float(ss(.02, .14, s)), 0)); return Matrix.Translation(wo) @ Matrix.Translation(D) @ Matrix.Rotation(gier, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(th, 4, 'X') @ Matrix.Translation(-D)
    C = Vector((0, -geo.LEN * .5 * float(ss(.0, .10, s)), 0)) if hebel else Vector((0, 0, 0)); D = P + C; ein = float(ss(0, .12, s))
    if art == 'ziegel' and t0 > float(tau(112)) and q_.random() < .20:                 # rutscht über die Latten ab und fällt über die Rinne
        a_ = q_.uniform(3.5, 5.5); y0_ = P.y - .3; weg = .5 * a_ * s * s; bis = max(.05, y0_ - TR_Y); sT = math.sqrt(2 * bis / a_); z_ = .05 * ein + .05 * abs(math.sin(s * 13 + sd)) * ein; wo = Vector((q_.normal(0, .35) * s, -min(weg, bis), z_))
        if s > sT: r_ = s - sT; v_ = a_ * sT; wo += Vector(RI.T @ np.array([0, -v_ * .766 * r_, -v_ * .643 * r_ - 4.9 * r_ * r_]))
        return Matrix.Translation(wo) @ Matrix.Translation(D) @ Matrix.Rotation(q_.normal(0, 2.2) * s, 4, 'Z') @ Matrix.Rotation(th - q_.uniform(.2, 1.4) * s - 5 * max(0., s - sT), 4, 'X') @ Matrix.Translation(-D)
    lt = art == 'latte'; k_ = q_.uniform(.45, 1.25); wi = np.array([q_.normal(30, 13), q_.normal(16, 15), q_.uniform(26, 70)]) * k_ * (.62 if lt else 1.); v0 = np.array([q_.normal(.3, .9), q_.normal(0, .8), q_.uniform(.5, 2.2)]) * (.5 if lt else 1.); lw = q_.uniform(.9, 2.2)      # lw: Luftwiderstand, danach nur noch Wind und Schwerkraft
    e_ = (1 - math.exp(-lw * s)) / lw; vt = wi / lw * .55; wo = Vector(vt * s + (v0 + vt * 0 - vt) * e_ + np.array(DOWN) * 2.2 * s * s)
    ax = Vector(q_.normal(0, 1, 3) * ([.5, 1., .7] if lt else [1.3, .6, .6])).normalized(); w_ = (q_.choice([-1, 1]) * (q_.uniform(1.5, 5) if q_.random() < .30 else q_.uniform(6, 19))) * (.45 if lt else 1.); dreh = Matrix.Rotation(w_ * s * ein, 4, ax)
    return Matrix.Translation(wo) @ Matrix.Translation(D) @ dreh @ Matrix.Rotation(th - (4.5 * s * ein if hebel else 0), 4, 'X') @ Matrix.Translation(-D)
def hash_(k): return int(sum((ord(c) if isinstance(c, str) else c + 500) * m for c, m in zip(k, (7919, 104729, 1299709))))
def tpose(k, t):
    if k[0] == 'L': m, f0 = LATTEN[k]; return riss(t, float(tau(f0)), m, 'latte', 31 + k[1] * 3.7 + k[2] * 1.9, k)
    if k[0] == 'F': m, f0 = FIRST[k]; return riss(t, float(tau(f0)), m, 'first', 77 + k[1] * 2.3, k)
    return riss(t, float(tau(FLUG[k])), M0[k] @ Vector((geo.W / 2, geo.LEN, 0)), 'erst' if FLUG[k] < 99 else 'ziegel', int(11 + k[0] * 7 + k[1]) % 97 + 40 * (k[1] < 0), k)
from bpy_extras import anim_utils
def kurven(o, frames, loc, quat):
    """alle Schlüssel auf einmal, linear; Nachbar-Quaternionen auf derselben Halbkugel"""
    s_ = np.sign((quat[1:] * quat[:-1]).sum(1)); s_[s_ == 0] = 1; quat = quat.copy(); quat[1:] *= np.cumprod(s_)[:, None]; o.rotation_mode = 'QUATERNION'; ad = o.animation_data_create(); act = bpy.data.actions.new(o.name); slot = act.slots.new(id_type='OBJECT', name=o.name); ad.action = act; ad.action_slot = slot; cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for pf, v in (('location', loc), ('rotation_quaternion', quat)):
        for k in range(v.shape[1]): fc = cb.fcurves.new(pf, index=k); fc.keyframe_points.add(len(frames)); fc.keyframe_points.foreach_set('co', np.stack([frames, v[:, k]], 1).ravel()); fc.keyframe_points.foreach_set('interpolation', np.full(len(frames), 1, np.int32)); fc.update()
def schluessel(o, f, M): q0 = o.rotation_quaternion.copy(); o.location, q, _ = M.decompose(); q.make_compatible(q0); o.rotation_quaternion = q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; BF_ = np.arange(-1, NF + 1); BT_ = tau(BF_)
for k, e in TRAG.items():
    Tm = [tpose(k, float(t)) for t in BT_]
    if FLUG.get(k, 200) > 99:                                                        # nichts fliegt durch das Objektiv: weicher Bogen um die Kamera
        m_ = LATTEN[k][0] if k[0] == 'L' else FIRST[k][0] if k[0] == 'F' else M0[k] @ Vector((.11, .18, 0)); ab_ = .95 if k[0] == 'L' else .62
        for i_, (T_, f_) in enumerate(zip(Tm, BF_)):
            d_ = np.array(T_ @ m_) - CPs[i_]; r_ = float(np.linalg.norm(d_)); an_ = float(ss(0, 5, f_ - (LATTEN[k][1] if k[0] == 'L' else FIRST[k][1] if k[0] == 'F' else FLUG[k])))
            if r_ < 3 and an_ > 0: Tm[i_] = Matrix.Translation(Vector(d_ / r_ * ((r_ ** 4 + ab_ ** 4) ** .25 - r_) * an_)) @ T_
    Ms = [(ROOF @ T_).decompose() for T_ in Tm]; kurven(e, BF_, np.array([m[0] for m in Ms]), np.array([list(m[1]) for m in Ms]))
for f in range(-1, NF + 1): so.data.energy = A['sonne'] * (1 - .52 * float(ss(108, 150, f))); so.data.keyframe_insert('energy', frame=f)      # eine Wolke zieht vor die Sonne
print('Flug', len(TRAG), 'Teile', round(time.time() - t0), 's', flush=True)
# ------------------------------------------------------------ der eine Tropfen
DX = .119; h = BVH.ray_cast(Vector((DX, -.03, geo.profil(DX) + HUB - .0116)), Vector((0, 1, 0)), .06); DP = np.array(h[0]) + DOWN * .0006 + [0, .0003, 0]; h = BVH.ray_cast(Vector(DP + DOWN * .0075), Vector(DOWN), .2); AUF = np.array(h[0]); AN = np.array(h[1]) * (1 if h[1].z > 0 else -1); print('Tropfen fällt', round(1000 * float(np.linalg.norm(AUF - DP))), 'mm', flush=True)
FA = 38; tF = tau(FA); R0 = .0033; fall = float(np.linalg.norm(AUF - DP)) - .0062 - .0024; TD = tF + math.sqrt(2 * fall / 9.81); Rz = Vector(-DOWN).to_track_quat('Z', 'Y').to_matrix().to_4x4()
haeng = obj(TR); frei = obj(KG.copy() if 0 else KG); fleck = obj(KU); Qz = Vector(AN).to_track_quat('Z', 'Y').to_matrix().to_4x4()
def tropfenpose(f):
    t = tau(f)
    if f < FA: u = max(0, f / FA); R = .0021 + (R0 - .0021) * u ** .7; z = 1. + .30 * float(ss(.72, 1., u)); haeng.matrix_basis = ROOF @ Matrix.Translation(DP) @ Rz @ Matrix.Diagonal((R * (1 - .10 * float(ss(.72, 1, u))), R * (1 - .10 * float(ss(.72, 1, u))), R * z, 1))
    else: s = t - tF; R = .0015 + .0004 * s; z = .80 + 1.5 * math.exp(-s * 75) + .25 * math.exp(-s * 22) * math.cos(s * 150); haeng.matrix_basis = ROOF @ Matrix.Translation(DP) @ Rz @ Matrix.Diagonal((R, R, R * z, 1))
    s = max(0., t - tF); weg = .5 * 9.81 * s * s; da = f >= FA and t < TD; e = .10 * math.exp(-s * 25) * math.cos(s * 170); R = R0 * .93; frei.matrix_basis = ROOF @ Matrix.Translation(DP + DOWN * (.0062 + weg) if da else (0, 0, -1.2)) @ Rz @ Matrix.Diagonal((R * (1 - e), R * (1 - e), R * (1 + 2 * e), 1))
    s = t - TD; R = .0012 + .0052 * float(ss(0, .035, s)); fleck.matrix_basis = ROOF @ Matrix.Translation(AUF if s > 0 else (0, 0, -1.2)) @ Qz @ Matrix.Diagonal((R, R, .0009 + .0016 * math.exp(-max(s, 0) * 40), 1))
# ------------------------------------------------------------ fliegendes Wasser und Krümel: Punkte je Bild gesetzt, Streifen = Weg in der Verschlusszeit
SH = .5; q = np.random.default_rng(91); KR = KG.copy(); KR.materials.clear(); KR.materials.append(wasser('Regen', .30)); FP = np.array([.1, .1, 0])
def wolke(name, ms, n, X=None): return streu(name, ms, np.zeros((n, 3)) + [0, 0, -1.2], np.tile([0, 0, 1.], (n, 1)), np.full(n, 1e-6), q.normal(size=(n, 3)))[0][0]
NR = 1300 + 6500; RL, RH = np.array([-.9, -.7, -.02]), np.array([1.9, 1.7, 1.5]); RP = q.uniform(RL, RH, (NR, 3)); RV = 6.4 * q.uniform(.85, 1.1, NR); RO = wolke('RegenF', [KR], NR)
def spritzer(n, m, orte, normalen, zeiten, v, rad):
    """n Ereignisse mit je m Tröpfchen"""
    P = np.repeat(orte, m, 0); Nn = np.repeat(normalen, m, 0); V = Nn * q.uniform(.35, 1., (n * m, 1)) * v + q.normal(size=(n * m, 3)) * v * .42; return P, V, np.repeat(zeiten, m) + q.uniform(0, .004, n * m), rad * q.uniform(.45, 1.2, n * m)
E = [(lot(*q.uniform([-.25, -.3], [.75, .75])), q.uniform(0, TA[-1])) for _ in range(int(330 * TA[-1]))]; E = [(h, t) for h, t in E if h and t < tau(FLUG[h[2]]) - .05]
SP = [spritzer(len(E), 7, np.array([h[0] for h, _ in E]), np.array([h[1] for h, _ in E]), np.array([t for _, t in E]), .62, .00033), spritzer(1, 34, AUF[None], AN[None], np.array([TD]), .50, .00052)]
ERST = [(1, -1), (1, 0), (0, -1), (0, 0)]; SICHT = [k for k in FLUG if k[1] > -9]; nw, nx = 520, 3600; kk = np.concatenate([np.array(ERST)[q.integers(0, 4, nw)], np.array(SICHT)[q.integers(0, len(SICHT), nx)]]); nw += nx; ort = np.stack([kk[:, 1] * .2 + q.uniform(0, .22, nw), kk[:, 0] * geo.STEP + q.uniform(0, .33, nw), q.uniform(-.01, .02, nw)], 1); zt = np.array([tau(FLUG[tuple(a)]) for a in kk]) + q.exponential(.035, nw); vv = WR * q.uniform(.6, 3.2, (nw, 1)) + [0, 0, 1.4] * q.uniform(.3, 1.6, (nw, 1)) + q.normal(0, .5, (nw, 3)); SP.append((ort, vv, zt, .00042 * q.uniform(.4, 1.5, nw) * np.where(np.arange(nw) < 520, 1, 2.6)))
SP = [np.concatenate(a) for a in zip(*SP)]; SO = wolke('Spritzer', [KG], len(SP[0]))
nd, nx = 420, 850; kk = np.concatenate([np.array(ERST)[q.integers(0, 4, nd)], np.array(SICHT)[q.integers(0, len(SICHT), nx)]]); nd += nx; ort = np.stack([kk[:, 1] * .2 + q.uniform(0, .22, nd), kk[:, 0] * geo.STEP + q.choice([0., .31], nd) + q.normal(0, .02, nd), q.uniform(-.03, .015, nd)], 1); BR2 = BR.copy(); BR2.materials.clear(); BR2.materials.append(einfach('Splitter', (.20, .075, .035), (.42, .19, .09), 300, .85)); MB = mesh('Moosflocke', *(lambda z: (np.concatenate([(z['v'] - [0, 0, .5]) @ np.array(Matrix.Rotation(a, 3, b)) + d for a, b, d in ((0, 'X', (0, 0, 0)), (1.2, 'X', (.3, .1, 0)), (-1.1, 'Y', (-.2, .2, .1)), (2.2, 'X', (0, -.3, .2)))]), np.concatenate([z['f'] + i * len(z['v']) for i in range(4)])))(geo.trieb(3)), {'u': np.tile(geo.trieb(3)['a']['u'], 4)}, MOOS)
DB = (ort, WR * q.uniform(.5, 2.6, (nd, 1)) + [0, 0, 1.2] * q.uniform(.2, 1.7, (nd, 1)) + q.normal(0, .45, (nd, 3)), np.array([tau(FLUG[tuple(a)]) for a in kk]) + q.exponential(.03, nd), (.0006 + .0034 * q.random(nd) ** 3) * np.where(np.arange(nd) < 420, 1, q.uniform(.5, 6., nd) ** 1.15)); DO = wolke('Splitter', [BR2, BR, MB], nd); DR = (q.normal(size=(nd, 3)), q.normal(size=(nd, 3)), q.normal(0, 14, nd))
G_ = DOWN * 9.81
def flug(o, d, f, zieh, leben, streif=True):
    P, V, t0, r = d; s = tau(f) - t0; an = (s > 0) & (s < leben); s = np.clip(s, 0, leben)[:, None]; w = WR * 7. * float(boe(tau(f))); e = (1 - np.exp(-zieh * s)) / zieh; vt = w + G_ / zieh; pos = P + vt * s + (V - vt) * e; v = vt + (V - vt) * np.exp(-zieh * s); L = np.linalg.norm(v, axis=1) * rt(f) / FPS * SH / 2; cp = np.array(RI.T @ np.array(CAM[f][0])); an &= np.linalg.norm(pos - cp, axis=1) > .13; rr = np.where(an, r, 1e-6); return pos * an[:, None] + (1 - an[:, None]) * [0, 0, -1.2], v, rr, L * an
def fluessig(f):
    t = float(tau(f)); wg = np.interp(t, TT, WEG); P = RP + DOWN * (RV * t)[:, None] + WR * 5.5 * wg; cp = np.array(RI.T @ np.array(CAM[f][0])); lo = np.tile(RL, (NR, 1)); hi = np.tile(RH, (NR, 1)); lo[1300:] = cp - [3.4, 1.2, 2.6]; hi[1300:] = cp + [1.6, 5., 2.4]; P[1300:] *= [1.8, 3., 3.]; P = lo + (P - lo) % (hi - lo); v = DOWN * RV[:, None] + WR * 5.5 * float(boe(t)); L = np.linalg.norm(v, axis=1) * rt(f) / FPS * SH / 2; cp = np.array(RI.T @ np.array(CAM[f][0])); ab = np.linalg.norm(P - cp, axis=1); nah = (ab > .14) & ((P[:, 2] > -.01) | (P[:, 1] < -.75)); nah[1300:] &= (ab[1300:] > .5) & (f > 96); dick = .00042 * np.clip(ab / .9, 1, 2.2)
    setze(RO, P, achsen(v, np.tile([.3, .9, .2], (NR, 1))), np.where(nah[:, None], np.stack([dick, dick, L + .0004], 1), 1e-6))
    P, v, r, L = flug(SO, SP, f, 2.2, .16); setze(SO, P, achsen(v + 1e-6, np.tile([.3, .9, .2], (len(P), 1))), np.stack([r, r, r + L], 1))
    P, v, r, L = flug(DO, DB, f, 1.7, .8); a = DR[2] * (t - DB[2]); Zd = DR[0] * np.cos(a)[:, None] + DR[1] * np.sin(a)[:, None]; setze(DO, P, achsen(Zd, DR[1] - DR[0] * .3), np.repeat(r[:, None], 3, 1))
    for ob, P, Z, X in SPORN:                                                # Sporenstiele biegen sich im Wind, die Böe läuft über das Dach
        tt = t - P @ WR / 7.; w = boe(tt); a = w * .62 + w * .26 * np.sin(2 * np.pi * 11 * tt + P[:, 0] * 300) + .05 * np.sin(2 * np.pi * 5 * t + P[:, 1] * 900); setze(ob, None, achsen(Z / np.linalg.norm(Z, axis=1, keepdims=True) + WR * a[:, None], X))
# ------------------------------------------------------------ Kamera
cd = bpy.data.cameras.new('K'); cam = bpy.data.objects.new('K', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_start = .005; cd.clip_end = 2000; cd.dof.use_dof = True; cd.dof.aperture_blades = 9; CAM = {}
L0 = 35 * 16 / 9 if HOCH else 35.; L1 = 35.5 * 1440 / BRW; SX, SY = -5 / BRW + (.5 - MX), 25 / BRW; zo = ss(96, 160, np.arange(-1, NF + 1))
for i, f in enumerate(range(-1, NF + 1)):
    t = float(tau(f)); b = max(0, float(boe(t)) - .1) * (1 - float(ss(140, 164, f))); st = (.0006 + .0022 * b) * (1 - float(ss(140, 164, f))) * (1 + 3 * float(ss(104, 125, f))); cp = ROOF @ Vector(CPs[i]) + Vector((float(wackel(t, 1.3, 61)), float(wackel(t, 1.1, 62)), float(wackel(t, 1.5, 63)))) * st; ct = ROOF @ Vector(CTs[i]) + Vector((float(wackel(t, 7, 64)), float(wackel(t, 8, 65)), float(wackel(t, 7, 66)))) * .0009 * b * (1 + 5 * float(ss(104, 130, f)))
    rq = (ct - cp).to_track_quat('-Z', 'Y') @ Matrix.Rotation(.006 * b * float(wackel(t, 4, 67)), 3, 'Z').to_quaternion(); schluessel(cam, f, Matrix.Translation(cp) @ rq.to_matrix().to_4x4()); CAM[f] = (cp, ct)
    cd.dof.focus_distance = float(foc[i]); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.aperture_fstop = float(np.exp(np.interp(f, [0, 60, 100, 128, 160], np.log([13, 10, 9, 4, 1.8 if HOCH else 1.2])))); cd.dof.keyframe_insert('aperture_fstop', frame=f)
    cd.lens = float(np.exp(np.log(L0) * (1 - zo[i]) + np.log(L1) * zo[i])); cd.keyframe_insert('lens', frame=f); cd.shift_x, cd.shift_y = (SX * float(zo[i]) if HOCH else SX * (.86 + .14 * float(zo[i]))), SY * float(zo[i])   # quer: das Geschehen immer links, rechts steht der Text; cd.keyframe_insert('shift_x', frame=f); cd.keyframe_insert('shift_y', frame=f)
# ------------------------------------------------------------ Rechnen
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = A['spp']; c.use_adaptive_sampling = True; c.adaptive_threshold = .012 if A['spp'] > 60 else .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; c.blur_glossy = .3
r = sc.render; r.resolution_x, r.resolution_y = A['w'], A['h']; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = SH; r.motion_blur_position = 'CENTER'; vk = r.motion_blur_shutter_curve; vk.curves[0].points[0].location = (0, 0); vk.curves[0].points[-1].location = (1, 0); [vk.curves[0].points.new(a_, b_) for a_, b_ in ((.22, .75), (.5, 1), (.78, .75))]; vk.update(); os.makedirs(A['out'], exist_ok=True)
if A['box']: r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, A['box'].split(','))
L = []
for x in (f'0-{NF - 1}' if A['frames'] == 'all' else A['frames']).split(','): a, d, b = x.partition('-'); b, _, st = b.partition(':'); L += range(int(a), int(b) + 1, int(st or 1)) if d else [int(a)]
L = [f for f in L if f < NF and not os.path.exists(f"{A['out']}/{f:04d}.exr")]; print('Aufbau', round(time.time() - t0), 's', flush=True); t1 = time.time()
for n, f in enumerate(L, 1):
    sc.frame_set(f); tropfenpose(f); fluessig(f); bpy.context.view_layer.update(); r.filepath = f"{A['out']}/{f:04d}.part.exr"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, f"{A['out']}/{f:04d}.exr"); p = (time.time() - t1) / n; print(f'FRAME {n}/{len(L)} #{f} {p:.0f} s/kadr', flush=True)
import resource; print('DONE Speicher', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'MB', flush=True)
