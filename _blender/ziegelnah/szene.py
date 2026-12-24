"""Film «Der erste Ziegel»: Tropfen löst sich, Böe, Ziegel reißen ab, darunter die Latten. 5 s, 30 B/s, Zeitlupe.
  python szene.py out=/tmp/z/pc w=640 h=360 spp=32 frames=0-149:15       (Hochformat: w=360 h=640)
schreibt lineare EXR; danach  python nach.py ORDNER_EXR ORDNER_PNG 1.05"""
import bpy, sys, os, math, time, numpy as np
from scipy.interpolate import PchipInterpolator
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import geo
A = dict(out='/tmp/z/out', frames='0', nur='', w=640, h=360, spp=48, moos=1., fein=1., box='', himmel='farm_field_puresky', dreh=290., sonne=12., welt=.30, blende=9., az=90., el=31., regen=1, raum=7.)
for a in sys.argv[1:]: k, v = a.split('=', 1); A[k] = type(A[k])(v)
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
FLUG = {(1, -1): 91.5, (1, 0): 93.5, (0, -1): 95.5, (0, 0): 97.5}                      # Bild, in dem der Ziegel abreißt
KLAPP = {(0, 1): .8, (1, 1): 1.0, (2, -1): 1.1, (2, 0): 1.3, (1, -2): .8, (0, -2): .6}   # klappern nur (Grad)
TRAG = {}
for k in (*FLUG, *KLAPP): e = bpy.data.objects.new('T%d_%d' % k, None); sc.collection.objects.link(e); e.matrix_world = ROOF; TRAG[k] = e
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
NV = 9; ZG = [geo.ziegel(i + 1, A['fein']) for i in range(NV)]; ZM = [mesh(f'Ziegel{i}', z['v'], z['f'], z['a'], TON) for i, z in enumerate(ZG)]; HUB = .0205; NEIG = math.atan(HUB / geo.STEP); BV, BF, BT, M0, o = [], [], [], {}, 0
for r in range(-2, 8):
    for c in range(-3, 13):
        i = int(g.integers(NV)); i = {(0, 0): 0, (0, 1): 3, (0, -1): 5, (1, 0): 2, (1, 1): 6, (0, 2): 4}.get((r, c), i)
        M = Matrix.Translation((c * geo.COVER + g.normal(0, .0016), r * geo.STEP + g.normal(0, .0028), HUB + g.normal(0, .0006))) @ Matrix.Rotation(-NEIG + g.normal(0, .003), 4, 'X') @ Matrix.Rotation(g.normal(0, .008), 4, 'Z') @ Matrix.Rotation(g.normal(0, .006), 4, 'Y'); M0[r, c] = M; obj(ZM[i], M, TRAG.get((r, c)))
        if r < 3 and c < 7: z = ZG[i]; m = np.array(M); BV.append(z['v'] @ m[:3, :3].T + m[:3, 3]); BF.append(z['f'] + o); BT += [(r, c)] * len(z['f']); o += len(z['v'])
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
if A['moos'] > 0:
    P, Z, S, KP, KZ, KS, EP, EZ, ES, PI, KI, EI = ([] for _ in range(12))
    POL = polster()
    for x, y, R in POL:
        h0 = lot(x, y)
        if h0 is None: continue
        c, n0, id0 = h0; EI.append(id0); hoch = n0 * .75 + -DOWN * .45; hoch /= np.linalg.norm(hoch); H = R * g.uniform(.5, .85); EP.append(c - hoch * H * .1); EZ.append(hoch); ES.append((R * .84, R * .84, H * .72)); nn = int(1.05e6 * A['moos'] * R * R * np.pi); q = R * np.sqrt(g.random(nn)); a = g.uniform(0, 6.283, nn); wob = 1 + .16 * np.sin(3 * a + g.uniform(0, 6)) + .10 * np.sin(5 * a + g.uniform(0, 6)); e1 = np.cross(hoch, [1., .2, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(hoch, e1)
        for qq, aa, ww in zip(q, a, wob):
            f = qq / R; off = (e1 * np.cos(aa) + e2 * np.sin(aa)) * qq * ww; h = lot(c[0] + off[0], c[1] + off[1], c[2] + .025)
            if h is None or abs(h[0][2] - c[2]) > R * 1.3 + .004: continue
            dom = H * math.sqrt(max(0, 1 - f * f)); l = g.uniform(.0030, .0050) * (1 - .25 * f); d = hoch + off / (R + 1e-9) * .75 * f + g.normal(0, .14, 3); P.append(h[0] + hoch * max(-.0006, dom - l * .55)); Z.append(d); S.append(l); PI.append(h[2])
            if R > .006 and g.random() < .028: KP.append(P[-1] + hoch * l * .3); KZ.append(hoch + g.normal(0, .16, 3)); KS.append(g.uniform(.008, .017)); KI.append(h[2])
    streu('Moos', [mesh(f'Trieb{i}', **{**(q := geo.trieb(i)), 'mat': MOOS}) for i in range(8)], P, Z, S, None, PI); SPORN = streu('Sporn', [mesh(f'Sporn{i}', **{**geo.sporn(i), 'mat': KAPSEL}) for i in range(6)], KP, KZ, KS, None, KI)
    b = geo.kuppe(16, 8); streu('Erde', [mesh('Erde', b['v'] * [1, 1, 1.8], b['f'], mat=ERDE)], EP, EZ, ES, None, EI); print('Moos', len(P), 'Triebe', len(KP), 'Kapseln', round(time.time() - t0), 's', flush=True)
# ------------------------------------------------------------ Wasser: Kuppen auf dem Ton, Perlen im Moos, hängende Tropfen an der Kante
kp = geo.kuppe(); MP = np.array(POL) if A['moos'] > 0 else np.zeros((0, 3)); KU = mesh('Kuppe', kp['v'] * [1, 1, 1.25], kp['f'], mat=wasser('Kuppe', 1., .02)); tp = geo.tropfen(); TR = mesh('Tropfen', tp['v'], tp['f'], mat=WASSER); bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12); KG = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); KG.materials.append(WASSER); KG.polygons.foreach_set('use_smooth', np.ones(len(KG.polygons), bool))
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
# ------------------------------------------------------------ Unterbau: Latten, Sparren, dunkler Dachraum
def altholz():
    t = NT('Altholz'); ob = t.n('TexCoord').outputs['Object']; r = t.n('ObjectInfo').outputs['Random']; w = t.m_('MULTIPLY', r, 40.); la = t.n('VectorMath', {0: ob, 1: t.n('CombineXYZ', {0: t.n('Attribute', attribute_name='lx').outputs['Fac'], 1: 1., 2: 1.})}, operation='MULTIPLY').outputs[0]
    f = t.noise(la, 260, 5, .6, w); gr = t.noise(la, 45, 4, .6, w); fl = t.noise(ob, 14, 5, .65, w); c = t.mix(t.rng(f, .35, .65), (.085, .050, .027), (.235, .150, .085)); c = t.mix(t.rng(gr, .40, .68, 0, .6), c, (.150, .115, .080)); c = t.mix(t.rng(fl, .50, .66, 0, .75), c, (.040, .027, .018)); c = t.mix(t.rng(t.noise(ob, 1400, 2, .6), .60, .70, 0, .4), c, (.30, .25, .20))
    b = t.bump(f, .0012, .8); return t.out(t.n('BsdfPrincipled', {'Base Color': c, 'Roughness': .82, 'Specular IOR Level': .25, 'Normal': b}))
HOLZ = altholz()
def bohle(name, L, b, h, ort, laengs):
    """Balken mit runder, unregelmäßig gewetzter Kante; laengs: 0 = x, 1 = y"""
    n = int(L / .006); s = np.linspace(-L / 2, L / 2, n); k = 28; a = np.linspace(0, 2 * np.pi, k, endpoint=False) + np.pi / k; e = .14; q = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * b / 2, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * h / 2], 1); V = np.stack([np.repeat(s, k), np.tile(q[:, 0], n), np.tile(q[:, 1], n)], 1); sd = g.uniform(0, 50)
    V[:, 1:] *= 1 + .035 * geo.fbm(V * [1, 1, 1] + sd, 9, 3, 2)[:, None] + .012 * geo.fbm(V * [.1, 1, 1] + sd, 160, 2, 5)[:, None]; m = np.arange(n * k).reshape(n, k); F = np.stack([m[:-1], m[1:], np.roll(m, -1, 1)[1:], np.roll(m, -1, 1)[:-1]], -1).reshape(-1, 4); me = mesh(name, V, F, {'lx': np.full(len(V), .045)}, HOLZ); return obj(me, Matrix.Translation(ort) @ Matrix.Rotation(math.pi / 2 * laengs + g.normal(0, .004), 4, 'Z'))
LZ = min(BV[(np.abs(BV[:, 1] - .325) < .01) & (BV[:, 0] > .03) & (BV[:, 0] < .15)][:, 2]) - .001
for r in range(-2, 8): bohle('Latte', 3.6, .050, .030, (1.0, r * geo.STEP + geo.LEN - .042, LZ - .015), 0)
for x in (-.62, .125, .87, 1.6): bohle('Sparren', 3.4, .085, .16, (x, .9, LZ - .030 - .081), 1)
DU = einfach('Dunkel', (.035, .026, .018), (.085, .062, .042), 6, .95); X0, X1, Y0, Y1, ZU = -.95, 2.55, -.70, 2.5, -1.25
v = np.array([[x, y, z] for x in (X0, X1) for y in (Y0, Y1) for z in (ZU, LZ - .035)]); obj(mesh('Dachraum', v, [[0, 2, 6, 4], [0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6]], mat=DU))
for i in range(14): bohle('Diele', 3.4, .172, .024, (-.86 + i * .18, .9, -.98 + g.normal(0, .003)), 1)                       # Dielenboden des Dachbodens, alt und staubig
bohle('Kehlbalken', 3.4, .10, .14, (.8, .62, -.72), 0)
fl = bpy.data.lights.new('Dachraum', 'AREA'); fl.energy = A['raum']; fl.size = 1.2; fl.color = (1, .80, .58); fo = bpy.data.objects.new('Dachraum', fl); sc.collection.objects.link(fo); fo.matrix_world = ROOF @ Matrix.Translation((1.5, 1.6, -.35)) @ Vector((1.4, 1.3, .6)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); fo.visible_camera = False   # Gaubenfenster irgendwo rechts
# ------------------------------------------------------------ Zeit: Bild -> echte Sekunden (Zeitlupe)
NF = 150; FPS = 30.; fr = np.arange(-1, NF + 1, .05); rate = PchipInterpolator([-1, 30, 40, 52, 64, 74, 86, 95, 150], [.40, .28, .10, .10, .50, .85, .75, .27, .30])(fr); TA = np.concatenate([[0], np.cumsum((rate[1:] + rate[:-1]) / 2 * .05 / FPS)])
tau = lambda f: np.interp(f, fr, TA); rt = lambda f: np.interp(f, fr, rate); ss = geo.ss
def wackel(t, f, s, n=4): q = np.random.default_rng(s); return sum(np.sin(2 * np.pi * f * q.uniform(.6, 1.6) * t + q.uniform(0, 6.283)) for _ in range(n)) / n ** .5
T1, T2 = tau(60), tau(84)
def boe(t): return .10 + ss(T1, T2, t) * (.85 + .22 * wackel(t, 3.1, 5))                                       # Windstärke 0..~1.2
TT = np.linspace(-.1, TA[-1] + .1, 4000); WEG = np.cumsum(boe(TT)) * (TT[1] - TT[0])                             # zurückgelegter Wind
WR = np.array([.80, .42, .10]); WR /= np.linalg.norm(WR)                                                          # Windrichtung im Dachsystem: von links unten nach rechts oben
# ------------------------------------------------------------ Ziegel
def ziegelpose(k, f):
    t = tau(f); M = M0[k]; b = max(0., float(boe(t)) - .35); sd = 11 + k[0] * 7 + k[1]
    if k in KLAPP: th = -math.radians(KLAPP[k]) * b * (.6 + .4 * abs(float(wackel(t, 9, sd)))); return Matrix.Translation(M @ Vector((0, geo.LEN, 0))) @ Matrix.Rotation(th, 4, 'X') @ Matrix.Translation(-(M @ Vector((0, geo.LEN, 0))))
    t0 = tau(FLUG[k]); s = max(0., t - t0); amp = 1.5 if k != (0, 0) else 2.6; steig = float(ss(t0 - .16, t0, t)); th = -math.radians(amp * b * (.35 + .65 * abs(float(wackel(min(t, t0), 8, sd)))) + 7 * steig ** 2); P = M @ Vector((geo.W / 2, geo.LEN, 0)); w0 = 5.5 + 1.5 * math.sin(sd * 2.1); th -= w0 * s + 26 * s * s
    wo = Vector((.5 * 34 * s * s, -.055 * float(ss(0, .05, s)) + .5 * 20 * s * s, .5 * 62 * s * s + .25 * s)); C = Vector((0, -geo.LEN * .5 * float(ss(.02, .14, s)), 0)); gier = (3.2 + math.sin(sd)) * s * s * 5; roll = -2.6 * s * float(ss(.02, .1, s)) * (1 + .4 * math.cos(sd))
    D = P + C; return Matrix.Translation(wo) @ Matrix.Translation(D) @ Matrix.Rotation(gier, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(th, 4, 'X') @ Matrix.Translation(-D)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
def schluessel(o, f, M=None):
    if M is not None: q0 = o.rotation_quaternion.copy(); o.location, q, _ = M.decompose(); q.make_compatible(q0); o.rotation_quaternion = q
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
for k, e in TRAG.items():
    e.rotation_mode = 'QUATERNION'
    for f in range(-1, NF + 1): schluessel(e, f, ROOF @ ziegelpose(k, f))
# ------------------------------------------------------------ der eine Tropfen
DX = .119; h = BVH.ray_cast(Vector((DX, -.03, geo.profil(DX) + HUB - .0116)), Vector((0, 1, 0)), .06); DP = np.array(h[0]) + DOWN * .0006 + [0, .0003, 0]; h = BVH.ray_cast(Vector(DP + DOWN * .0075), Vector(DOWN), .2); AUF = np.array(h[0]); AN = np.array(h[1]) * (1 if h[1].z > 0 else -1); print('Tropfen fällt', round(1000 * float(np.linalg.norm(AUF - DP))), 'mm', flush=True)
FA = 38; tF = tau(FA); R0 = .0033; fall = float(np.linalg.norm(AUF - DP)) - .0065; TD = tF + math.sqrt(2 * fall / 9.81); Rz = Vector(-DOWN).to_track_quat('Z', 'Y').to_matrix().to_4x4()
haeng = obj(TR); frei = obj(KG.copy() if 0 else KG); fleck = obj(KU); Qz = Vector(AN).to_track_quat('Z', 'Y').to_matrix().to_4x4()
def tropfenpose(f):
    t = tau(f)
    if f < FA: u = max(0, f / FA); R = .0021 + (R0 - .0021) * u ** .7; z = 1. + .30 * float(ss(.72, 1., u)); haeng.matrix_basis = ROOF @ Matrix.Translation(DP) @ Rz @ Matrix.Diagonal((R * (1 - .10 * float(ss(.72, 1, u))), R * (1 - .10 * float(ss(.72, 1, u))), R * z, 1))
    else: s = t - tF; R = .0015 + .0004 * s; z = .75 + .5 * math.exp(-s * 22) * math.cos(s * 150); haeng.matrix_basis = ROOF @ Matrix.Translation(DP) @ Rz @ Matrix.Diagonal((R, R, R * z, 1))
    s = max(0., t - tF); weg = .5 * 9.81 * s * s; da = f >= FA and t < TD; e = .10 * math.exp(-s * 25) * math.cos(s * 170); R = R0 * .93; frei.matrix_basis = ROOF @ Matrix.Translation(DP + DOWN * (.0052 + weg) if da else (0, 0, -1.2)) @ Rz @ Matrix.Diagonal((R * (1 - e), R * (1 - e), R * (1 + 2 * e), 1))
    s = t - TD; R = .0012 + .0052 * float(ss(0, .035, s)); fleck.matrix_basis = ROOF @ Matrix.Translation(AUF if s > 0 else (0, 0, -1.2)) @ Qz @ Matrix.Diagonal((R, R, .0009 + .0016 * math.exp(-max(s, 0) * 40), 1))
# ------------------------------------------------------------ fliegendes Wasser und Krümel: Punkte je Bild gesetzt, Streifen = Weg in der Verschlusszeit
SH = .5; q = np.random.default_rng(91); KR = KG.copy(); KR.materials.clear(); KR.materials.append(wasser('Regen', .30)); FP = np.array([.1, .1, 0])
def wolke(name, ms, n, X=None): return streu(name, ms, np.zeros((n, 3)) + [0, 0, -1.2], np.tile([0, 0, 1.], (n, 1)), np.full(n, 1e-6), q.normal(size=(n, 3)))[0][0]
NR = 1300; RL, RH = np.array([-.9, -.7, -.02]), np.array([1.9, 1.7, 1.5]); RP = q.uniform(RL, RH, (NR, 3)); RV = 6.4 * q.uniform(.85, 1.1, NR); RO = wolke('RegenF', [KR], NR)
def spritzer(n, m, orte, normalen, zeiten, v, rad):
    """n Ereignisse mit je m Tröpfchen"""
    P = np.repeat(orte, m, 0); Nn = np.repeat(normalen, m, 0); V = Nn * q.uniform(.35, 1., (n * m, 1)) * v + q.normal(size=(n * m, 3)) * v * .42; return P, V, np.repeat(zeiten, m) + q.uniform(0, .004, n * m), rad * q.uniform(.45, 1.2, n * m)
E = [(lot(*q.uniform([-.25, -.3], [.75, .75])), q.uniform(0, TA[-1])) for _ in range(int(330 * TA[-1]))]; E = [(h, t) for h, t in E if h and (h[2] not in FLUG or t < tau(FLUG[h[2]]) - .05)]
SP = [spritzer(len(E), 7, np.array([h[0] for h, _ in E]), np.array([h[1] for h, _ in E]), np.array([t for _, t in E]), .62, .00033), spritzer(1, 34, AUF[None], AN[None], np.array([TD]), .50, .00052)]
nw = 520; k = np.array(list(FLUG)); kk = k[q.integers(0, 4, nw)]; ort = np.stack([kk[:, 1] * .2 + q.uniform(0, .22, nw), kk[:, 0] * geo.STEP + q.uniform(0, .33, nw), q.uniform(-.01, .02, nw)], 1); zt = np.array([tau(FLUG[tuple(a)]) for a in kk]) + q.exponential(.035, nw); vv = WR * q.uniform(.6, 3.2, (nw, 1)) + [0, 0, 1.4] * q.uniform(.3, 1.6, (nw, 1)) + q.normal(0, .5, (nw, 3)); SP.append((ort, vv, zt, .00042 * q.uniform(.4, 1.5, nw)))
SP = [np.concatenate(a) for a in zip(*SP)]; SO = wolke('Spritzer', [KG], len(SP[0]))
nd = 420; kk = k[q.integers(0, 4, nd)]; ort = np.stack([kk[:, 1] * .2 + q.uniform(0, .22, nd), kk[:, 0] * geo.STEP + q.choice([0., .31], nd) + q.normal(0, .02, nd), q.uniform(-.03, .015, nd)], 1); BR2 = BR.copy(); BR2.materials.clear(); BR2.materials.append(einfach('Splitter', (.20, .075, .035), (.42, .19, .09), 300, .85)); MB = mesh('Moosflocke', *(lambda z: (np.concatenate([(z['v'] - [0, 0, .5]) @ np.array(Matrix.Rotation(a, 3, b)) + d for a, b, d in ((0, 'X', (0, 0, 0)), (1.2, 'X', (.3, .1, 0)), (-1.1, 'Y', (-.2, .2, .1)), (2.2, 'X', (0, -.3, .2)))]), np.concatenate([z['f'] + i * len(z['v']) for i in range(4)])))(geo.trieb(3)), {'u': np.tile(geo.trieb(3)['a']['u'], 4)}, MOOS)
DB = (ort, WR * q.uniform(.5, 2.6, (nd, 1)) + [0, 0, 1.2] * q.uniform(.2, 1.7, (nd, 1)) + q.normal(0, .45, (nd, 3)), np.array([tau(FLUG[tuple(a)]) for a in kk]) + q.exponential(.03, nd), .0006 + .0034 * q.random(nd) ** 3); DO = wolke('Splitter', [BR2, BR, MB], nd); DR = (q.normal(size=(nd, 3)), q.normal(size=(nd, 3)), q.normal(0, 14, nd))
G_ = DOWN * 9.81
def flug(o, d, f, zieh, leben, streif=True):
    P, V, t0, r = d; s = tau(f) - t0; an = (s > 0) & (s < leben); s = np.clip(s, 0, leben)[:, None]; w = WR * 7. * float(boe(tau(f))); e = (1 - np.exp(-zieh * s)) / zieh; vt = w + G_ / zieh; pos = P + vt * s + (V - vt) * e; v = vt + (V - vt) * np.exp(-zieh * s); L = np.linalg.norm(v, axis=1) * rt(f) / FPS * SH / 2; cp = np.array(RI.T @ np.array(CAM[f][0])); an &= np.linalg.norm(pos - cp, axis=1) > .13; rr = np.where(an, r, 1e-6); return pos * an[:, None] + (1 - an[:, None]) * [0, 0, -1.2], v, rr, L * an
def fluessig(f):
    t = float(tau(f)); wg = np.interp(t, TT, WEG); P = RP + DOWN * (RV * t)[:, None] + WR * 5.5 * wg; P = RL + (P - RL) % (RH - RL); v = DOWN * RV[:, None] + WR * 5.5 * float(boe(t)); L = np.linalg.norm(v, axis=1) * rt(f) / FPS * SH / 2; cp = np.array(RI.T @ np.array(CAM[f][0])); nah = np.linalg.norm(P - cp, axis=1) > .14
    setze(RO, P, achsen(v, np.tile([.3, .9, .2], (NR, 1))), np.where(nah[:, None], np.stack([0 * L + .00042, 0 * L + .00042, L + .0004], 1), 1e-6))
    P, v, r, L = flug(SO, SP, f, 2.2, .16); setze(SO, P, achsen(v + 1e-6, np.tile([.3, .9, .2], (len(P), 1))), np.stack([r, r, r + L], 1))
    P, v, r, L = flug(DO, DB, f, 3.5, 1.2); a = DR[2] * (t - DB[2]); Zd = DR[0] * np.cos(a)[:, None] + DR[1] * np.sin(a)[:, None]; setze(DO, P, achsen(Zd, DR[1] - DR[0] * .3), np.repeat(r[:, None], 3, 1))
    for ob, P, Z, X in SPORN:                                                # Sporenstiele biegen sich im Wind, die Böe läuft über das Dach
        tt = t - P @ WR / 7.; w = boe(tt); a = w * .62 + w * .26 * np.sin(2 * np.pi * 11 * tt + P[:, 0] * 300) + .05 * np.sin(2 * np.pi * 5 * t + P[:, 1] * 900); setze(ob, None, achsen(Z / np.linalg.norm(Z, axis=1, keepdims=True) + WR * a[:, None], X))
# ------------------------------------------------------------ Kamera
KF = [0, 40, 70, 92, 112, 132, 149]; KP_ = np.array([(.026, -.160, .046), (.016, -.178, .055), (-.030, -.225, .085), (-.090, -.292, .130), (-.090, -.300, .205), (-.045, -.235, .325), (-.010, -.175, .385)]); KT = np.array([(.108, 0, -.006), (.112, 0, -.003), (.114, .002, .006), (.112, .020, .020), (.105, .120, .040), (.075, .230, -.030), (.065, .260, -.050)]); KS_ = [.119, .119, .119, .12, .2, .3, .3]
from scipy.ndimage import gaussian_filter1d
ff = np.arange(-12, NF + 12); glatt = lambda K: gaussian_filter1d(PchipInterpolator(KF, K, axis=0)(np.clip(ff, 0, NF - 1)), 4., axis=0)[11:-11]
CPs, CTs = glatt(KP_), glatt(KT); foc = np.linalg.norm(PchipInterpolator(KF, np.array([(.119, 0, -.012)] * 3 + [(.115, 0, .0), (.11, .06, .03), (.08, .25, LZ), (.07, .27, LZ)]), axis=0)(np.clip(np.arange(-1, NF + 1), 0, NF - 1)) - CPs, axis=1); foc = gaussian_filter1d(foc, 2.5)
cd = bpy.data.cameras.new('K'); cam = bpy.data.objects.new('K', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.lens = 35; cd.sensor_width = 36; cd.clip_start = .005; cd.dof.use_dof = True; cd.dof.aperture_blades = 9; CAM = {}
for i, f in enumerate(range(-1, NF + 1)):
    t = float(tau(f)); b = max(0, float(boe(t)) - .1); st = .0006 + .0022 * b; cp = ROOF @ Vector(CPs[i]) + Vector((float(wackel(t, 1.3, 61)), float(wackel(t, 1.1, 62)), float(wackel(t, 1.5, 63)))) * st; ct = ROOF @ Vector(CTs[i]) + Vector((float(wackel(t, 7, 64)), float(wackel(t, 8, 65)), float(wackel(t, 7, 66)))) * .0009 * b
    rq = (ct - cp).to_track_quat('-Z', 'Y') @ Matrix.Rotation(.006 * b * float(wackel(t, 4, 67)), 3, 'Z').to_quaternion(); schluessel(cam, f, Matrix.Translation(cp) @ rq.to_matrix().to_4x4()); cd.dof.focus_distance = float(foc[i]); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.aperture_fstop = float(np.interp(f, [0, 60, 110], [13, 10, 9])); cd.dof.keyframe_insert('aperture_fstop', frame=f); CAM[f] = (cp, ct)
# ------------------------------------------------------------ Rechnen
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = A['spp']; c.use_adaptive_sampling = True; c.adaptive_threshold = .012 if A['spp'] > 60 else .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; c.blur_glossy = .3
r = sc.render; r.resolution_x, r.resolution_y = A['w'], A['h']; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = SH; r.motion_blur_position = 'CENTER'; os.makedirs(A['out'], exist_ok=True)
if A['box']: r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, A['box'].split(','))
L = []
for x in ('0-149' if A['frames'] == 'all' else A['frames']).split(','): a, d, b = x.partition('-'); b, _, st = b.partition(':'); L += range(int(a), int(b) + 1, int(st or 1)) if d else [int(a)]
L = [f for f in L if f < NF and not os.path.exists(f"{A['out']}/{f:04d}.exr")]; print('Aufbau', round(time.time() - t0), 's', flush=True); t1 = time.time()
for n, f in enumerate(L, 1):
    sc.frame_set(f); tropfenpose(f); fluessig(f); bpy.context.view_layer.update(); r.filepath = f"{A['out']}/{f:04d}.part.exr"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, f"{A['out']}/{f:04d}.exr"); p = (time.time() - t1) / n; print(f'FRAME {n}/{len(L)} #{f} {p:.0f} s/kadr', flush=True)
print('DONE', flush=True)
