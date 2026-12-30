# verdeck.py: weiches Verdeck des M6 E64 mit Klappmechanik (Koordinaten des rohen glb: -y vorn, z oben, 1 = 26,3 cm).
#   bauen(model) baut alles und haengt es an model. stellen(t): 0 offen und verstaut, 1 geschlossen, reine Funktion von t.
#   Aufbau und Phasen: STAND-dach.md
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
CX = -.108                                   # Fahrzeugmitte
# ---------- Umrisse (y, Wert), x immer ab Mitte ----------
CREST_Z = [(-.5, 4.955), (.3, 5.03), (1.2, 5.07), (2.1, 5.06), (3.0, 4.96), (3.8, 4.80), (4.4, 4.64), (5.2, 4.385), (5.8, 4.185), (6.12, 4.09), (6.25, 4.045)]
CREST_X = [(-.5, 2.36), (.3, 2.36), (1.2, 2.35), (2.1, 2.31), (3.0, 2.21), (3.8, 2.04), (4.4, 1.93), (5.2, 1.99), (5.8, 2.12), (6.25, 2.23)]
MITTE_Z = [(-.5, 5.135), (.3, 5.30), (1.2, 5.385), (2.1, 5.355), (3.0, 5.215), (3.8, 5.02), (4.4, 4.83)]
GLAS = [(-2.75, 3.66, 2.96), (-2.3, 3.97, 2.91), (-2.0, 4.11, 2.85), (-1.6, 4.34, 2.745), (-1.2, 4.58, 2.62), (-.9, 4.72, 2.53), (-.5, 4.82, 2.47),
        (.3, 4.86, 2.45), (1.2, 4.85, 2.46), (2.0, 4.75, 2.50), (2.7, 4.52, 2.59), (3.2, 4.22, 2.71), (3.5, 3.97, 2.79), (3.68, 3.76, 2.83)]
FUSS = [(3.74, 2.86), (4.2, 2.84), (4.7, 2.80), (5.2, 2.73), (5.7, 2.60), (6.05, 2.45), (6.25, 2.25)]   # Stoffkante auf dem Deckel (y, x)
YH = 4.4                                     # hier hoert das Dach auf, dahinter Scheibe und Finnen
# ---------- Mechanik ----------
M0 = np.array((3.62, 3.48)); J0 = np.array((3.15, 4.72)); K0 = np.array((1.3, 4.98)); F0 = np.array((3.55, 4.5))
A_S3, A_S2 = -131., -164.
S = {}

def pch(pts, q, k=1):
    """glatte Kurve durch Punkte ohne Ueberschwingen"""
    X = np.array([p[0] for p in pts], float); Y = np.array([p[k] for p in pts], float); q = np.asarray(q, float)
    h = np.diff(X); d = np.diff(Y) / h; m = np.zeros(len(X)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = np.clip(np.searchsorted(X, q) - 1, 0, len(h) - 1); t = np.clip((q - X[i]) / h[i], 0, 1)
    return (2*t**3 - 3*t*t + 1) * Y[i] + (t**3 - 2*t*t + t) * h[i] * m[i] + (3*t*t - 2*t**3) * Y[i+1] + (t**3 - t*t) * h[i] * m[i+1]

def sm(x, a=0., b=1.):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)

def rot(P, a, c0, c1):
    a = np.radians(a); d = P - c0; c, s = np.cos(a), np.sin(a)
    return np.stack((c1[0] + c * d[:, 0] - s * d[:, 1], c1[1] + s * d[:, 0] + c * d[:, 1]), 1)

# ---------- Phasen: o = Oeffnungsweg 0..1 ----------
def phasen(o):
    f = float(sm(o, .34, .775))
    u = min(1., max(0., (o - .08) / .32)) ** .72                       # zuegiger Anfang, langer Auslauf: geht ins Falten ueber
    return dict(seite=float(sm(o, 0, .24)), heck=float(sm(o, 0, .19)), loesen=float(sm(o, .08, .24)), finne=float(sm(u)),
                deckel=float(sm(o, .29, .45) - sm(o, .655, .95)), f=f)

def lage(p):
    """Gelenkpunkte und Winkel aus dem Phasenstand"""
    f = p['f']; a3 = A_S3 * f; a2 = A_S2 * f
    a1 = -float(pch([(0, 0), (.15, 8), (.5, 15), (.86, 27), (1, 0)], f)) - 5 * p['loesen'] * (1 - float(sm(f, 0, .3)))
    J = rot(J0[None], a3, M0, M0)[0]; K = rot(K0[None], a2, J0, J)[0]
    return a1, a2, a3, J, K

def falten(P, q, p, l, ref=None):
    """verformt Punkte (x, y, z) des geschlossenen Dachs; q = Stelle entlang des Dachs"""
    x, yz = P[:, 0].copy(), P[:, 1:].copy(); a1, a2, a3, J, K = l; f = p['f']
    # Finnen: kippen um F0 bis an die Dachlinie, der Stoff rafft sich, die Kante zieht zur Mitte; dann gehen sie mit dem hinteren Teil weg
    n = p['finne']
    if n > 0:
        R = P if ref is None else ref; d = R[:, 1:] - F0; al = np.degrees(np.arctan2(d[:, 1], d[:, 0])); r = np.hypot(d[:, 0], d[:, 1])
        w = sm(al, -100, -47) * (1 - sm(al, -10, 72)) * sm(q, 3.05, 3.7); w[al < -100] = 0
        rk = np.where(r > .5, .5 + .34 * (1 - np.exp(-np.clip(r - .5, 0, 9))) + .10 * (1 - np.exp(-np.clip(r - .5, 0, 9) / .15)), r)
        g = (1 - n ** .6 * w * (1 - rk / np.maximum(r, 1e-6))) * (1 - .42 * n * np.sin(np.pi * w) * (al < -20))
        xr = np.abs(R[:, 0]); x *= 1 - n * w * sm(r, .3, 1.2) * np.clip(xr - 1.98, 0, 9) / np.maximum(xr, 1e-6)
        d = yz - F0; a = np.radians(48 * n * w); c, s_ = np.cos(a), np.sin(a); k = w > 0; yz[k] = (F0 + g[:, None] * np.stack((c * d[:, 0] - s_ * d[:, 1], s_ * d[:, 0] + c * d[:, 1]), 1))[k]
    b = .3; vorn = q < (K0[0] + J0[0]) / 2; A = np.empty_like(yz)
    A[vorn] = rot(yz[vorn], a1 + (a2 - a1) * sm(q[vorn], K0[0] - b, K0[0] + b), K0, K)
    A[~vorn] = rot(yz[~vorn], a2 + (a3 - a2) * sm(q[~vorn], J0[0] - b, J0[0] + b), J0, J)
    if f > 0:                                # im Kasten: Stoff legt sich an die Waende
        tief = sm(-A[:, 1], -3.95, -3.45) * float(sm(f, .4, .8))
        hi = 6.72; lo = np.maximum(4.35, 4.0 + 0 * A[:, 1]); y = A[:, 0]
        yn = np.where(y > hi - .3, hi - .3 * np.exp(-np.clip(y - hi + .3, 0, 9) / .3), y); yn = np.where(yn < lo + .15, lo + .15 * np.exp(np.clip(yn - lo - .15, -9, 0) / .15), yn)
        A[:, 0] += (yn - y) * tief; z = A[:, 1]; A[:, 1] = np.where(z < 2.6, 2.3 + .3 * np.exp((np.minimum(z, 2.6) - 2.6) / .3), z)
        x = np.where(np.abs(x) > 2.5, np.sign(x) * (2.5 + (np.abs(x) - 2.5) * (1 - .8 * tief)), x)
    return np.column_stack((x, A))

# ---------- Flaechen ----------
def kante(q):
    """untere Dachkante zur Reihe q: erst Glaslinie, dann Bogen, dann Fuss auf dem Deckel. gibt (x, y, z)"""
    q = np.asarray(q, float); s = pch([(-.5, -.5), (1.2, 1.2), (2.2, 2.25), (2.8, 2.98), (3.3, 3.68), (3.55, 3.86), (4.4, 4.5), (5.4, 5.45), (6.25, 6.25)], q)
    g = s <= 3.68; y = s.copy()
    x = np.where(g, pch(GLAS, s, 2) + .025, pch(FUSS, s)); z = np.where(g, pch(GLAS, s) + .02, 0.)
    if S.get('fuss') is not None: z = np.where(g, z, np.interp(s, *S['fuss']))
    return np.stack((x, y, z), -1)

def kamm(q): return np.stack((pch(CREST_X, q), np.asarray(q, float), pch(CREST_Z, q)), -1)

def haut(q, u):
    """aeussere Haut: |u| 0..1 Mitte bis Kamm, 1..2 Kamm bis Unterkante"""
    q = np.asarray(q, float); u = np.asarray(u, float); a = np.abs(u); sg = np.where(u < 0, -1., 1.); C = kamm(q); L = kante(q)
    k = np.clip(a, 0, 1); w = 1 - k ** 2.15; qq = np.minimum(q, YH)
    x = C[..., 0] * k; z = C[..., 2] + (pch(MITTE_Z, qq) - C[..., 2]) * w
    y = q + (-.27 * (1 - sm(q, -.5, 1.0)) + .13 * sm(q, 3.2, YH)) * w
    sag = 0
    for s in (.42, 1.55, 2.6, 3.62): sag = sag + .007 * np.exp(-((q - s) / .06) ** 2) + .012 * np.exp(-((q - s) / .24) ** 2)
    z = z + (sag - .008) * (1 - k ** 6) * sm(q, -.45, 0.)
    v = np.clip(a - 1, 0, 1)
    gs = np.linspace(-.45, .45, 13); gw = np.exp(-(gs / .24) ** 2); gw /= gw.sum(); Lg = sum(g * kante(np.clip(q + d, -.5, 6.25)) for g, d in zip(gw, gs)); Lg = L + (Lg - L) * (sm(q, 2.2, 2.9) * (1 - sm(q, 4.4, 5.2)))[..., None]
    D = Lg - C; h = np.linalg.norm(D, axis=-1); bau = (.05 * np.sin(np.pi * v) + .035 * np.sin(np.pi * v) * sm(h, .3, .9)) * np.clip(h / .5, .25, 1)
    p = np.stack((x, y, z), -1); s2 = C + D * v[..., None] + (L - Lg) * (v ** 5)[..., None]; s2[..., 0] += bau * .8; s2[..., 2] += bau * .45
    p = np.where((a > 1)[..., None], s2, p); p[..., 0] *= sg
    return p

def innen(q, v):
    """Innenwand der Finne vom Kamm zum Deckel"""
    C = kamm(q); t = (np.asarray(q, float) - YH) / (6.25 - YH); yb = 5.10 + (6.25 - 5.10) * t; xb = 1.80 + .38 * t; xb = np.where(t > .97, xb + .04, xb)
    zb = np.interp(yb, *S['fuss_i']); B = np.stack((xb, yb, zb), -1); v = np.asarray(v, float)[..., None]
    p = C + (B - C) * v; p[..., 0] -= .03 * np.sin(np.pi * v[..., 0]) * (1 - t); return p

def scheibe(v, s, off=0.):
    """Heckglas: v 0 oben .. 1 unten, s -1..1"""
    v = np.asarray(v, float); s = np.asarray(s, float); w = 1 - s ** 2
    o = np.stack((s * 1.86, 4.40 + .13 * w, 4.60 + .165 * w), -1); u = np.stack((s * 1.80, 5.08 + .11 * w, 3.95 + .06 * w), -1)
    p = o + (u - o) * v[..., None]; b = .05 * np.sin(np.pi * v); p[..., 1] += b + off * .75; p[..., 2] += b * .7 + off * .65; return p

# ---------- Blender-Helfer ----------
def mat(n, col, ro, **k):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = ro
    for q, v in k.items(): b.inputs[q.replace('_', ' ')].default_value = v
    return m

def knoten(m):
    N = m.node_tree.nodes; L = m.node_tree.links
    def op(o, a, b=0., c=0.):
        n = N.new('ShaderNodeMath'); n.operation = o
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'uv'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
    return N, L, op, sp.outputs['X'], sp.outputs['Y'], uv.outputs[0]

def stoff(n, hell, dunkel, faden, tiefe):
    """Koeper: Kett- und Schussfaeden als Hoehe, dazu Melange und Staubflusen"""
    m = mat(n, hell, .92, Sheen_Weight=.12, Sheen_Roughness=.45, Specular_IOR_Level=.25); N, L, op, U, V, uv = knoten(m); b = N['Principled BSDF']
    u = op('MULTIPLY', U, faden); v = op('MULTIPLY', V, faden)
    k = op('LESS_THAN', op('FRACT', op('DIVIDE', op('ADD', op('FLOOR', u), op('FLOOR', v)), 3.)), .6)
    fu = op('ABSOLUTE', op('SINE', op('MULTIPLY', u, math.pi))); fv = op('ABSOLUTE', op('SINE', op('MULTIPLY', v, math.pi)))
    h = op('ADD', op('MULTIPLY', k, op('MULTIPLY', fu, op('ADD', .75, op('MULTIPLY', fv, .25)))), op('MULTIPLY', op('SUBTRACT', 1., k), op('MULTIPLY', op('MULTIPLY', fv, .7), op('ADD', .75, op('MULTIPLY', fu, .25)))))
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3.2; no.inputs['Detail'].default_value = 5; L.new(uv, no.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = faden * .45; n2.inputs['Detail'].default_value = 1; L.new(uv, n2.inputs['Vector'])
    cd = N.new('ShaderNodeCameraData'); na = N.new('ShaderNodeMapRange'); na.inputs['From Min'].default_value = .75; na.inputs['From Max'].default_value = 1.6; na.inputs['To Min'].default_value = 1; na.inputs['To Max'].default_value = 0; L.new(cd.outputs['View Distance'], na.inputs['Value'])
    h2 = op('ADD', .47, op('MULTIPLY', na.outputs['Result'], op('SUBTRACT', h, .47))); f = op('ADD', op('MULTIPLY', h2, .55), op('ADD', op('MULTIPLY', no.outputs['Fac'], .16), op('MULTIPLY', n2.outputs['Fac'], .30)))
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .22; r.color_ramp.elements[0].color = (*dunkel, 1); r.color_ramp.elements[1].position = .85; r.color_ramp.elements[1].color = (*hell, 1)
    L.new(f, r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
    cd = N.new('ShaderNodeCameraData'); mr = N.new('ShaderNodeMapRange'); [mr.inputs[k].__setattr__('default_value', w) for k, w in (('From Min', .75), ('From Max', 1.7), ('To Min', .6), ('To Max', .04))]; L.new(cd.outputs['View Distance'], mr.inputs['Value'])   # Gewebe nur nah, sonst Moire
    bu = N.new('ShaderNodeBump'); L.new(mr.outputs['Result'], bu.inputs['Strength']); bu.inputs['Distance'].default_value = tiefe; L.new(h, bu.inputs['Height'])
    b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .10; b2.inputs['Distance'].default_value = .02; L.new(no.outputs['Fac'], b2.inputs['Height']); L.new(bu.outputs['Normal'], b2.inputs['Normal']); L.new(b2.outputs['Normal'], b.inputs['Normal'])
    return m

def glas(n, ton, heck=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L, op, U, V, uv = knoten(m); N.remove(N['Principled BSDF'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*ton, 1); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .012; gl.inputs[0].default_value = (1, 1, 1, 1)
    fr = N.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.62; mx = N.new('ShaderNodeMixShader'); L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); aus = mx.outputs[0]
    if heck:                                 # schwarzer Siebdruckrand mit Punktraster und Heizdraehte
        sw = N.new('ShaderNodeBsdfPrincipled'); sw.inputs['Base Color'].default_value = (.004, .004, .004, 1); sw.inputs['Roughness'].default_value = .08
        a = op('ABSOLUTE', op('SUBTRACT', op('MULTIPLY', U, 2.), 1.)); c = op('ABSOLUTE', op('SUBTRACT', op('MULTIPLY', V, 2.), 1.))
        # Abstand zum gerundeten Rechteck (Einheiten: halbe Hoehe .55)
        px = op('MAXIMUM', op('SUBTRACT', op('MULTIPLY', a, 1.83), 1.42), 0.); py = op('MAXIMUM', op('SUBTRACT', op('MULTIPLY', c, .55), .20), 0.)
        d = op('SUBTRACT', op('SQRT', op('ADD', op('MULTIPLY', px, px), op('MULTIPLY', py, py))), .245)
        rand = op('GREATER_THAN', d, 0.)
        dx = op('SUBTRACT', op('FRACT', op('MULTIPLY', U, 150.)), .5); dy = op('SUBTRACT', op('FRACT', op('MULTIPLY', V, 45.)), .5)
        punkt = op('LESS_THAN', op('SQRT', op('ADD', op('MULTIPLY', dx, dx), op('MULTIPLY', dy, dy))), op('ADD', .5, op('MULTIPLY', d, 9.)))
        rand = op('MAXIMUM', rand, op('MULTIPLY', punkt, op('GREATER_THAN', d, -.05)))
        dr = op('MULTIPLY', op('LESS_THAN', op('ABSOLUTE', op('SUBTRACT', op('FRACT', op('MULTIPLY', V, 13.)), .5)), .022), op('LESS_THAN', a, .83))
        m2 = N.new('ShaderNodeMixShader'); L.new(op('MAXIMUM', rand, op('MULTIPLY', dr, .75)), m2.inputs[0]); L.new(aus, m2.inputs[1]); L.new(sw.outputs[0], m2.inputs[2]); aus = m2.outputs[0]
    L.new(aus, N['Material Output'].inputs[0]); return m

def netz(n, V, F, m, uv=None, par=None, glatt=True):
    me = bpy.data.meshes.new(n); W = np.asarray(V, float).copy(); W[:, 0] += CX; me.from_pydata(W.tolist(), [], [tuple(f) for f in F]); me.materials.append(m)
    if uv is not None:
        l = me.uv_layers.new(name='uv'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    if glatt: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o.parent = par or S['model']; return o

def gitter(a, b, um=False):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if um else b - 1), indexing='ij'); j2 = (j + 1) % b
    return np.stack((i * b + j, (i + 1) * b + j, (i + 1) * b + j2, i * b + j2), -1).reshape(-1, 4)

def dach(n, V, q, F, m, uv=None, dick=0., innenseite=1, ref=None):
    """Teil, das mitgefaltet wird"""
    V = np.asarray(V, float).reshape(-1, 3); q = np.broadcast_to(np.asarray(q, float), (len(V),)).copy() if np.ndim(q) == 0 else np.asarray(q, float).ravel()
    o = netz(n, V, F, m, uv); S['falt'].append((o, V, q, None if ref is None else ref.reshape(-1, 3)))
    if dick: d = o.modifiers.new('dick', 'SOLIDIFY'); d.thickness = dick; d.offset = innenseite
    return o

def schlauch(P, r, n=8, flach=1., quer=None):
    """Rohr um Linie P; gibt Punkte, Flaechen, Index der Linie"""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    up = np.tile(np.array((0, 0, 1.)), (len(P), 1)) if quer is None else np.asarray(quer, float); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; B = np.cross(A, T)
    w = np.linspace(0, 2 * np.pi, n, endpoint=False); V = (P[:, None] + r * (np.cos(w)[None, :, None] * A[:, None] + flach * np.sin(w)[None, :, None] * B[:, None])).reshape(-1, 3)
    F = [tuple(x) for x in gitter(len(P), n, True)] + [tuple(range(n))[::-1], tuple(range((len(P) - 1) * n, len(P) * n))]
    return V, F, np.repeat(np.arange(len(P)), n)

# ---------- Aufbau ----------
def _finde(n): return next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(n) and 'CarModel' in _ahnen(o))
def _ahnen(o):
    r = []
    while o.parent: o = o.parent; r.append(o.name)
    return r

def _abtrennen(o, waehle, name):
    """verschiebt Flaechen (Test auf Modellkoordinaten) in ein neues Objekt am Deckel"""
    mi = S['model'].matrix_world.inverted(); M = mi @ o.matrix_world
    neu = o.copy(); neu.data = o.data.copy(); neu.name = name; bpy.context.scene.collection.objects.link(neu)
    for ob, behalten in ((o, False), (neu, True)):
        bm = bmesh.new(); bm.from_mesh(ob.data); weg = [f for f in bm.faces if bool(waehle(M @ f.calc_center_median())) != behalten]
        bmesh.ops.delete(bm, geom=weg, context='FACES'); bm.to_mesh(ob.data); bm.free()
    return neu

def deckel():
    """Verdeckkastendeckel: vorhandene Teile (Blende, Lackfeld, Ablage) loesen, Unterseite und Kasten bauen"""
    mo = S['model']; mi = mo.matrix_world.inverted(); achse = bpy.data.objects.new('deckel_achse', None); bpy.context.scene.collection.objects.link(achse); achse.parent = mo; S['achse'] = achse
    bl = _finde('Object_38'); lack = _abtrennen(_finde('Object_40'), lambda c: abs(c.x - CX) < 2.6 and c.z > 3.7 and c.y > 4.5, 'deckel_lack')
    ab = _finde('Object_113.001'); M = mi @ ab.matrix_world; bm = bmesh.new(); bm.from_mesh(ab.data)
    g = [f for f in bm.faces if (M @ f.calc_center_median()).z > 3.8 and abs((M @ f.calc_center_median()).x - CX) < 2.45 and (M @ f.calc_center_median()).y > 4.0 and max((M @ v.co).z for v in f.verts) < 4.02]
    ge = set(g) | {e for f in g for e in f.edges} | {v for f in g for v in f.verts}; Mi = M.inverted()
    bmesh.ops.bisect_plane(bm, geom=list(ge), plane_co=Mi @ Vector((0, 4.56, 3.9)), plane_no=(M.to_3x3().transposed() @ Vector((0, 1, 0))).normalized()); bm.to_mesh(ab.data); bm.free()
    ablage = _abtrennen(ab, lambda c: c.y > 4.56 and c.z > 3.8 and abs(c.x - CX) < 2.6, 'deckel_ablage')
    teile = [bl, lack, ablage]; tm = mat('deckel_innen', (.012, .012, .013), .7)
    V = []; F = []
    for o in teile:                          # Unterseite: Blech nach innen versetzt, Rand geschlossen
        L = mi @ o.matrix_world; o.parent = achse; o.matrix_parent_inverse = Matrix(); o.matrix_basis = L
        b = len(V); V += [L @ v.co for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); 
    for v in bm.verts: v.co.z -= .05; v.co.x = CX + (v.co.x - CX) * .992
    me = bpy.data.meshes.new('deckel_unter'); bm.to_mesh(me); bm.free(); me.materials.append(tm); u = bpy.data.objects.new('deckel_unter', me); bpy.context.scene.collection.objects.link(u); u.parent = achse; S['nur_offen'].append(u)
    d = u.modifiers.new('dick', 'SOLIDIFY'); d.thickness = .05; d.offset = 0
    # Innenverkleidung: dunkelgraue Polsterplatte, Rahmen, Rippen, heller Keder ringsum
    fz = stoff('deckel_filz', (.15, .154, .163), (.085, .088, .095), 90., .003); rp = mat('deckel_rippe', (.045, .046, .05), .45); kd = mat('deckel_keder', (.60, .60, .61), .5)
    U = np.array([(0, 4.66), (1.95, 4.66), (2.14, 4.55), (2.26, 4.07), (2.74, 4.07), (2.78, 4.8), (2.72, 5.5), (2.54, 6.25), (2.30, 6.80), (0, 6.84)]); U = np.concatenate((U, (U * (-1, 1))[-2:0:-1]))
    def rund(P, a=.07, n=5):                 # Ecken abrunden
        o = []
        for k in range(len(P)):
            p, v, w = P[k], P[k - 1], P[(k + 1) % len(P)]; e = p + (v - p) * min(.45, a / np.linalg.norm(v - p)); g = p + (w - p) * min(.45, a / np.linalg.norm(w - p)); t = np.linspace(0, 1, n)[:, None]; o.append((1 - t) ** 2 * e + 2 * t * (1 - t) * p + t * t * g)
        return np.concatenate(o)
    zu = lambda y: 3.795 + .028 * (np.asarray(y) - 4.1)
    def platte(n, U, dz, h, m):
        U = rund(U); N = len(U); mi_ = U.mean(0); V = [(x, y, zu(y) + dz) for x, y in U] + [(*(c + (mi_ - c) * .012), float(zu(c[1])) + dz - h) for c in U]
        o = netz(n, V, [tuple(range(N, 2 * N))] + [(k, (k + 1) % N, N + (k + 1) % N, N + k) for k in range(N)], m, np.array(V)[:, :2], achse, False); S['nur_offen'].append(o); return U
    U2 = platte('verkleidung', U, .02, .03, fz)
    def ring(n, U, dz, r, m):
        P = np.column_stack((U, zu(U[:, 1]) + dz)); P = np.concatenate((P, P[:1])); V, F, _ = schlauch(P, r, 8); o = netz(n, V, F, m, par=achse); S['nur_offen'].append(o)
    ring('keder_deckel', U2, -.004, .021, kd)
    for sg in (-1, 1):                       # zwei abgesteppte Felder je Seite, Rahmen aus Kunststoff
        for a, b in ((.10, 1.02), (1.16, 2.06)): ring('feldrand', rund(np.array([(sg * a, 4.86), (sg * b, 4.86), (sg * min(b, 2.02), 6.62), (sg * a, 6.62)]), .12, 7), -.013, .013, rp)
    for x in (-1.09, 0, 1.09): kasten('rippe', (x, 5.74, float(zu(5.74)) - .022), (.085, 1.86, .035), rp, achse)
    kasten('rippe', (0, 4.76, float(zu(4.76)) - .022), (4.1, .07, .035), rp, achse); kasten('rippe', (0, 6.71, float(zu(6.71)) - .022), (4.1, .07, .035), rp, achse)
    al = mat('gelenk', (.10, .10, .11), .38, Metallic=.9)
    for sg in (-1, 1): kasten('gelenkarm', (sg * 2.18, 6.35, 3.80), (.07, 1.1, .12), al, achse)
    # Kasten: offene Wanne
    fi = mat('kasten_filz', (.010, .010, .011), .95); a = np.array([(-2.55, 4.40), (2.55, 4.40), (2.55, 6.88), (-2.55, 6.88)]); ob = np.array([(-2.62, 4.52), (2.62, 4.52), (2.62, 6.9), (-2.62, 6.9)])
    V = [(x, y, 2.05) for x, y in a] + [(x, y, 3.72) for x, y in ob]; o = netz('verdeckkasten', V, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], fi, glatt=False); S['nur_offen'].append(o)

def kasten(n, c, s, m, par, fase=.02):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=s, verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(fase, min(s) * .4), segments=2, affect='EDGES')
    bmesh.ops.translate(bm, vec=(c[0] + CX, c[1], c[2]), verts=bm.verts); me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o.parent = par; S['nur_offen'].append(o); return o

def bogenlaenge(P): return np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))

def bauen(model):
    S.clear(); S.update(model=model, falt=[], glas=[], nur_offen=[], heck=[]); bpy.context.view_layer.update()
    # Hoehe der Auflage auf der Blende abtasten
    bl = _finde('Object_38'); L = model.matrix_world.inverted() @ bl.matrix_world; Li = L.inverted()
    def hoehe(x, y):
        a = Li @ Vector((x + CX, y, 8)); b = Li @ Vector((x + CX, y, 0)); h, p, _, _ = bl.ray_cast(a, (b - a).normalized()); return (L @ p).z if h else None
    ys = np.linspace(3.68, 6.25, 60); z = [max((h for h in (hoehe(s * float(pch(FUSS, y)) * k, y) for k in (1, .985) for s in (1, -1)) if h), default=np.nan) for y in ys]; z = np.array(z, float); g = ~np.isnan(z); z = np.interp(ys, ys[g], z[g])
    S['fuss'] = (ys, z + .012); yi = np.linspace(5.1, 6.25, 30); zi = np.array([hoehe(1.95 + .25 * (y - 5.1), y) or np.nan for y in yi]); g = ~np.isnan(zi); S['fuss_i'] = (yi, np.interp(yi, yi[g], zi[g]) + .01)
    deckel()
    st = stoff('verdeckstoff', (.020, .020, .022), (.004, .004, .0048), 230., .0035); hi = stoff('dachhimmel', (.23, .205, .175), (.13, .115, .098), 230., .0006)
    gu = mat('dichtung', (.0065, .0065, .007), .5); al = mat('gestaenge', (.045, .046, .05), .42, Metallic=.7); fa = mat('faden', (.042, .042, .046), .6)
    # Haut: Dachflaeche und Seiten bis zur Scheibe, dann Finnen aussen
    qd = np.linspace(-.5, YH, 150); ud = np.linspace(-1, 1, 61)
    Q, U = np.meshgrid(qd, ud, indexing='ij'); P = haut(Q, U)
    vorne = P[:1].copy(); vorne[..., 2] -= .10; vorne[..., 1] += .012; P = np.concatenate((vorne, P)); Q = np.concatenate((Q[:1], Q))
    quer = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P[70], axis=0), axis=1)))); lang = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P[:, 30], axis=0), axis=1))))
    uv = np.stack(np.broadcast_arrays(quer[None, :], lang[:, None]), -1); dach('Verdeck', P, Q, gitter(*Q.shape), st, uv.reshape(-1, 2), .035)
    # Himmel
    qh = np.linspace(-.42, YH - .06, 90); uh = np.linspace(-1.93, 1.93, 70); Qh, Uh = np.meshgrid(qh, uh, indexing='ij'); H = haut(Qh, Uh); H0 = H.copy(); du = haut(Qh, Uh + .01) - haut(Qh, Uh - .01); dq = haut(Qh + .01, Uh) - haut(Qh - .01, Uh)
    N = np.cross(dq, du); N /= np.linalg.norm(N, axis=-1)[..., None] + 1e-9; N *= np.where(N[..., 2:] > 0, -1, 1); aus = np.abs(Uh) > 1; N[aus] *= np.where(np.sign(N[aus][:, :1]) == np.sign(Uh[aus])[:, None], -1, 1)
    H = H + N * (.13 - .05 * sm(np.abs(Uh), 1.4, 1.93))[..., None]; dach('Dachhimmel', H, Qh, gitter(*Qh.shape), hi, np.stack((Uh * 2.3, Qh), -1).reshape(-1, 2), ref=H0)
    # Querspriegel unter dem Himmel (nur Andeutung als Naht mit Wulst)
    for s in (.42, 1.55, 2.6, 3.62):
        i = np.argmin(abs(qh - s)); L2 = H[i, 6:-6].copy(); L2[:, 2] -= .006; V, F, ix = schlauch(L2, .02, 6); dach('spriegel', V, qh[i], F, hi, V[:, :2], ref=H0[i, 6:-6][ix])
    ae = np.linspace(YH, 6.25, 70); vv = np.linspace(0, 1, 26)
    for sg in (-1, 1):
        qs = np.concatenate((qd, ae[1:])); Qs, Vs = np.meshgrid(qs, vv, indexing='ij'); A = haut(Qs, 1 + Vs); A[..., 0] *= sg; vo = A[:1].copy(); vo[..., 2] -= .10 * (1 - vv) ** .5; vo[..., 1] += .012; A = np.concatenate((vo, A)); Qs = np.concatenate((Qs[:1], Qs)); lw = np.concatenate((np.zeros((len(A), 1)), np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2), 1)), 1)
        dach('Seite', A, Qs, gitter(*Qs.shape), st, np.stack((lw + 7, Qs * 1.05), -1).reshape(-1, 2), .035, sg)
        Qf, Vf = np.meshgrid(ae, vv, indexing='ij'); I = innen(Qf, Vf); I[..., 0] *= sg
        uf = np.stack((Vf * 1.1 + 4, Qf * 1.05), -1).reshape(-1, 2); dach('Finne_innen', I, Qf, gitter(*Qf.shape), st, uf + 3)
        # Kappnaht auf dem Kamm mit zwei Stichreihen
        qn = np.concatenate((qd[:1], qd, ae[1:-1])); C = kamm(qn); C[0] += (0, .005, -.09); no = np.tile(np.array((.45, 0, .9)), (len(qn), 1)); no[0] = no[1] = (.3, -.9, .4); no[2] = (.45, -.4, .8); C = C + no * .001; C[:, 0] *= sg; no[:, 0] *= sg
        V, F, ix = schlauch(C, .036, 12, .30, no); dach('kappnaht', V, qn[ix], F, st, np.stack((V[:, 0] * 1. + V[:, 2], V[:, 1]), 1) + 9)
        for off in (-.018, .018):
            quer_ = np.cross(np.gradient(C, axis=0), no); quer_ /= np.linalg.norm(quer_, axis=1)[:, None]; D = C + quer_ * off + no * .0105; s = bogenlaenge(D); m = np.arange(.02, s[-1] - .02, .030)
            stiche(D, s, m, qn, fa)
        # Dichtung an der Unterkante bis zum Bogenfuss, danach Keder auf dem Deckel
        qk = np.linspace(-.5, 3.3, 130); E = kante(qk); E[:, 0] -= .012; E[:, 2] -= .008; E[:, 0] *= sg; V, F, ix = schlauch(E, .040, 10, 1.0); dach('dichtung', V, qk[ix], F, gu)
        qk = np.linspace(3.26, 6.25, 90); E = kante(qk); E[:, 0] *= sg; E[:, 2] += .004; V, F, ix = schlauch(E, .022, 8); V = V.reshape(90, 8, 3); c = V.mean(1, keepdims=True); V = c + (V - c) * (.3 + .55 * sm(qk, 3.26, 3.45) - .15 * sm(qk, 3.6, 4.2))[:, None, None]; dach('keder', V, qk[ix], F, gu)
        # Gummispitze der Finne
        E = np.array([(2.17, 6.12, 4.100), (2.20, 6.19, 4.075), (2.225, 6.25, 4.050), (2.235, 6.285, 4.03)]) * (sg, 1, 1); E = np.stack([pch([(0, a), (.33, b), (.7, c), (1, d)], np.linspace(0, 1, 14)) for a, b, c, d in E.T], 1); V, F, ix = schlauch(E, .033, 12, .8); V = V.reshape(14, 12, 3); c = V.mean(1, keepdims=True); u = np.linspace(-.9, 1, 14); V = c + (V - c) * np.sqrt(1.02 - u ** 2)[:, None, None]; dach('finnenspitze', V, 6.2, F, gu)
        # Dachrahmen innen
        qr = np.linspace(-.35, 3.0, 80); E = kante(qr); E[:, 0] -= .10; E[:, 2] += .012; E[:, 0] *= sg; V, F, ix = schlauch(E, .055, 8, .8); dach('rahmen', V, qr[ix], F, al)
        # Hauptstuetze
        a = np.linspace(0, 1, 12)[:, None]; E = np.array((2.60, *M0)) * (1 - a) + np.array((2.40, J0[0], J0[1] - .06)) * a; E[:, 0] *= sg; V, F, ix = schlauch(E, .055, 8, .5); dach('stuetze', V, 3.9, F, al); S['stuetze'] = S.get('stuetze', []) + [S['falt'][-1]]
    # Hinterkante des Dachs mit Saum
    E = haut(np.full(61, YH), np.linspace(-1, 1, 61)); E[:, 1] += .004; E[:, 2] -= .012; V, F, ix = schlauch(E, .034, 8); dach('saum', V, YH, F, st, V[:, :2] * 1.)
    # Frontspriegel (Kontaktkante zum Scheibenrahmen)
    E = haut(np.full(61, -.5), np.linspace(-1.5, 1.5, 61)); E[:, 1] += .05; E[:, 2] -= .10; V, F, ix = schlauch(E, .05, 8, 1.0); dach('frontdichtung', V, -.5, F, gu)
    # Heckscheibe
    a, b = np.linspace(0, 1, 22), np.linspace(-1, 1, 44); Vg, Sg = np.meshgrid(a, b, indexing='ij'); G = scheibe(Vg, Sg, -.02)
    hg = netz('Heckscheibe', G.reshape(-1, 3), gitter(*Vg.shape), glas('heckglas', (.50, .54, .53), True), np.stack(((Sg + 1) / 2, Vg), -1).reshape(-1, 2)); S['heck'].append((hg, G.reshape(-1, 3)))
    R = np.concatenate([scheibe(np.linspace(1, 0, 16), np.full(16, -1.), .0), scheibe(np.zeros(44), b, .0)[1:-1], scheibe(np.linspace(0, 1, 16), np.ones(16), .0), scheibe(np.ones(44), b[::-1], .0)[1:]])
    R[:, 0] *= .985; V, F, ix = schlauch(R, .034, 8, 1.0, np.tile(np.array((0, .75, .65)), (len(R), 1))); hr = netz('Heckrahmen', V, F, gu); S['heck'].append((hr, V))
    # Seitenscheiben
    sg_mat = glas('seitenglas', (.70, .76, .74))
    def rand(y): return pch(GLAS, y, 1), pch(GLAS, y, 2)
    def fuss(y): return np.interp(y, (-2.75, -1, 1.8, 3.0, 3.68), (3.48, 3.55, 3.66, 3.72, 3.74)), np.interp(y, (-2.75, -2, 0, 2.2, 3.0, 3.68), (2.985, 2.965, 2.955, 2.91, 2.86, 2.83))
    for sg in (-1, 1):
        for n, y0, y1 in (('Tuerglas', -1.97, 2.0), ('Dreiecksglas', 2.03, 3.68)):
            u, v = np.meshgrid(np.linspace(0, 1, 64), np.linspace(0, 1, 18), indexing='ij'); ya, yb = (y0, y1) if n == 'Tuerglas' else (y0, y1)
            s0 = .55 if n == 'Dreiecksglas' else 0.; s1 = .55 if n == 'Tuerglas' else 0.      # Trennfuge oben nach hinten geneigt
            y = (ya + (yb - ya) * u); y = np.minimum(y + v * (s0 * (1 - u) + s1 * u), 3.68); zt, xt = rand(y); zb, xb = fuss(y); zb = np.minimum(zb, zt)
            V = np.stack((xb + (xt - xb) * v + .055 * np.sin(np.pi * v) * np.clip((zt - zb), 0, 1), y, zb + (zt - zb) * v), -1).reshape(-1, 3)
            o = netz(n, V * (sg, 1, 1), gitter(*u.shape), sg_mat, np.zeros((len(V), 2))); S['glas'].append((o, V * (sg, 1, 1), sg))
            if n == 'Dreiecksglas':
                E = V.reshape(64, 18, 3)[0].copy(); E[:, 0] += .004; E[:, 1] -= .012; V2, F, ix = schlauch(E, .026, 8, .7, np.tile(np.array((1., 0, 0)), (18, 1))); o = netz('fugenprofil', V2 * (sg, 1, 1), F, gu); S['glas'].append((o, V2 * (sg, 1, 1), sg))
    global TEILE; TEILE = [t[0] for t in S['falt'] + S['heck'] + S['glas']]; stellen(1.); return TEILE

def stiche(D, s, m, qn, mt):
    """einzelne Stiche als kleine Faeden"""
    V = []; F = []; q = []
    for a in m:
        P = np.stack([np.interp((a + d, ), s, D[:, k]) for k in range(3) for d in ()] or [np.array([np.interp(a + d, s, D[:, k]) for k in range(3)]) for d in (0, .006, .015, .021)])
        P[0, 2] -= .005; P[-1, 2] -= .005; b = len(V); v, f, ix = schlauch(P, .0034, 5); V += v.tolist(); F += [tuple(b + i for i in g) for g in f]; q += [np.interp(a, s, qn)] * len(v)
    dach('stiche', V, np.array(q), F, mt)

TEILE = []

def _setze(o, P):
    W = P.copy(); W[:, 0] += CX; o.data.vertices.foreach_set('co', W.astype(np.float32).ravel()); o.data.update()

def _heckweg(P, h):
    """Heckscheibe gleitet durch den Schlitz vor dem Deckel nach unten und dreht dabei auf"""
    if h <= 0: return P
    U0 = np.array((5.08, 3.95)); O0 = np.array((4.40, 4.60)); lg = np.linalg.norm(O0 - U0); w0 = math.degrees(math.atan2(*(O0 - U0)[::-1]))
    s = 2.1 * h; dreh = -48 * float(sm(h, 0, .75)); P = P.copy(); unten = np.array((5.08, 3.95)) - s * np.array((-math.cos(math.radians(w0 + dreh)), math.sin(math.radians(w0 + dreh)))) * (-1, 1) * (-1, 1)
    r = math.radians(w0 + dreh); unten = U0 - s * np.array((math.cos(r), math.sin(r))); P[:, 1:] = rot(P[:, 1:], dreh, U0, unten); return P

def stellen(t):
    """0 = offen (verstaut, Fahrzeug wie im Original), 1 = geschlossen"""
    o = 1 - min(1., max(0., float(t))); p = phasen(o); l = lage(p)
    for ob, V, q, rf in S['falt']: _setze(ob, falten(V, q, p, l, rf))
    for ob, V, q, rf in S.get('stuetze', []): V2 = V.copy(); V2[:, 1:] = rot(V[:, 1:], A_S3 * p['f'], M0, M0); _setze(ob, V2)
    for ob, V in S['heck']: _setze(ob, _heckweg(V, p['heck']))
    d = 1.36 * p['seite']
    for ob, V, sg in S['glas']:
        W = V.copy(); W[:, 2] -= d; x = np.abs(W[:, 0]); zb = 3.66; unter = np.clip(zb - W[:, 2], 0, 2); xb = np.interp(W[:, 1], (-2, 0, 2.2, 3.0, 3.68), (2.965, 2.955, 2.91, 2.86, 2.83))
        k = np.clip((V[:, 2] - W[:, 2]) / 1.36, 0, 1); ziel = np.where(W[:, 2] < zb, xb + .02 * unter, xb - (W[:, 2] - zb) * .33); W[:, 0] = sg * (x + (ziel - x) * sm(k)); _setze(ob, W)
    w = p['deckel']; H = Vector((0, 6.98, 3.96)); v = Vector((0, .50 * float(sm(w, 0, .25)), .10 * math.sin(math.pi * min(1, w)) + .10 * w))
    S['achse'].matrix_basis = Matrix.Translation(H + v) @ Matrix.Rotation(math.radians(-66 * w), 4, 'X') @ Matrix.Translation(-H)
    zu = o >= 1                              # ganz offen: alles liegt unsichtbar im Kasten und in den Tueren
    for ob in TEILE: ob.hide_render = ob.hide_viewport = zu
    for ob in S['nur_offen']: ob.hide_render = ob.hide_viewport = p['deckel'] <= 0
