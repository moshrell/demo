# Anfahrtskarte: kleine Nachtstadt (erfunden), orthografisch von schräg oben gerendert.
# Aufruf: python karte.py aus.png [Breite=1240] [Samples=96]. Beschriftung kommt danach aus karte-text.mjs.
# Alle Lagen in Kartenpunkten (620 x 980, wie im Overlay auf der Seite), Umrechnung mit G().
import bpy, sys, math, random, os
from mathutils import Vector
out = sys.argv[1]; RW = int(sys.argv[2]) if len(sys.argv) > 2 else 1240; SMP = int(sys.argv[3]) if len(sys.argv) > 3 else 96
random.seed(65); T = math.radians(36); CT, ST = math.cos(T), math.sin(T)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def G(u, v, z=0): return Vector(((u - 310) / 10, (490 - v) / 10 / CT, z))
def mat(name, col, rough=.7, metal=0, em=None, es=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if em: b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = es
    return m
M = dict(ground=mat('ground', (.030, .062, .062), .9), road=mat('road', (.115, .135, .15), .5), main=mat('main', (.13, .15, .165), .45),
    walk=mat('walk', (.20, .235, .24), .8), grass=mat('grass', (.04, .15, .08), 1), tree=mat('tree', (.035, .16, .085), 1), tree2=mat('tree2', (.06, .19, .08), 1),
    wall=mat('wall', (.23, .25, .26), .85), wall2=mat('wall2', (.17, .19, .22), .85), roof=mat('roof', (.26, .12, .095), .8), roof2=mat('roof2', (.12, .15, .18), .7), roof3=mat('roof3', (.32, .17, .12), .8),
    win=mat('win', (0, 0, 0), .5, 0, (1, .62, .25), 7), win2=mat('win2', (0, 0, 0), .5, 0, (.7, .9, 1), 4), dark=mat('dark', (.02, .025, .03), .3),
    lamp=mat('lamp', (0, 0, 0), .5, 0, (1, .78, .48), 22), lot=mat('lot', (.07, .092, .108), .2), line=mat('line', (.75, .8, .8), .7), rubber=mat('rubber', (.004, .004, .005), .6),
    cyan=mat('cyan', (0, 0, 0), .5, 0, (.05, .88, 1), 9), cyanS=mat('cyanS', (0, 0, 0), .5, 0, (.35, .95, 1), 14), pink=mat('pink', (0, 0, 0), .5, 0, (1, .06, .55), 9), hexw=mat('hexw', (0, 0, 0), .5, 0, (.85, .97, 1), 16),
    tw=mat('tw', (0, 0, 0), .5, 0, (1, .85, .6), 5), tr=mat('tr', (0, 0, 0), .5, 0, (1, .10, .05), 5), water=mat('water', (.01, .05, .07), .05), garage=mat('garage', (.05, .055, .065), .5), metal=mat('metal', (.35, .4, .42), .3, .9))
buf = {}
def add(m, V, F):
    b = buf.setdefault(m, ([], [])); k = len(b[0]); b[0].extend(tuple(v) for v in V); b[1].extend(tuple(i + k for i in f) for f in F)
def box(m, c, sx, sy, z0, z1, a=0):
    ca, sa = math.cos(a), math.sin(a); V = []
    for z in (z0, z1):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            X, Y = x * sx / 2, y * sy / 2; V.append((c[0] + X * ca - Y * sa, c[1] + X * sa + Y * ca, z))
    add(m, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
def smooth(P, n=14):
    P = [Vector((*p, 0)) for p in P]; O = []
    Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(n):
            t = k / n; O.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    O.append(P[-1]); return [(p.x, p.y) for p in O]
def strip(m, uv, w, z, off=0):
    P = [G(*p, z) for p in uv]; V = []; F = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); d.normalize(); n = Vector((-d.y, d.x, 0))
        V += [p + n * (off + w / 2), p + n * (off - w / 2)]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    add(m, V, F)
def tube(m, uv, r, z, off=0):   # flacher leuchtender Streifen mit Dicke
    strip(m, uv, r * 2, z, off)
ROADS = {'bahnhof': ([(150, -40), (128, 200), (112, 330), (128, 560), (104, 790), (96, 1020)], 3.6), 'b65': ([(-40, 930), (104, 870), (330, 735), (560, 610), (680, 545)], 5.0),
    'muster': ([(112, 322), (330, 326), (560, 316), (680, 306)], 3.4), 'deister': ([(136, 98), (380, 84), (680, 60)], 2.8), 'park': ([(556, 316), (548, 460), (560, 610)], 3.0), 'park2': ([(545, 70), (556, 316)], 2.4), 'sued': ([(330, 735), (352, 860), (340, 1020)], 2.6), 'sued2': ([(346, 880), (660, 850)], 2.4), 'west': ([(118, 480), (-40, 470)], 2.4), 'west2': ([(135, 170), (-40, 180)], 2.4)}
RP = {k: (smooth(p), w) for k, (p, w) in ROADS.items()}
def roadDist(u, v):
    best = 1e9; q = G(u, v)
    for uv, w in RP.values():
        for a in uv[::2]: best = min(best, (G(*a) - q).length - w / 2)
    return best
box('ground', (0, 0), 90, 150, -1, 0)
for k, (uv, w) in RP.items(): strip('walk', uv, w + 1.5, .03)
for i, (k, (uv, w)) in enumerate(RP.items()): strip('main' if k == 'b65' else 'road', uv, w, .06 + .004 * i)
# Mittelstriche
for k, (uv, w) in RP.items():
    if w < 3: continue
    d = smooth(ROADS[k][0], 40)
    for i in range(0, len(d) - 4, 7): strip('line', d[i:i + 4], .12, .11)
# Lichtspuren auf der Bundesstraße
b = RP['b65'][0]
for o, m, r in ((1.55, 'tw', .07), (1.05, 'tw', .05), (1.85, 'tw', .035), (-1.0, 'tr', .06), (-1.5, 'tr', .05), (-1.75, 'tr', .03)): tube(m, b, r, .35, o)
# Route: Hannover → B65 → Parkstraße → Musterweg
R = [p for p in RP['b65'][0] if p[0] > 566][::-1] + [p for p in RP['park'][0]][::-1][1:-1] + [p for p in RP['muster'][0] if 338 < p[0] < 548][::-1]
tube('pink', R, .34, .5)
# Parkplatz: nass, Reifenspuren, Linien
LOT = (330, 432, 330, 158)   # Mitte u, v, Breite, Höhe
box('walk', G(LOT[0], LOT[1]), LOT[2] / 10 + .8, LOT[3] / 10 / CT + .8, 0, .09)
box('lot', G(LOT[0], LOT[1]), LOT[2] / 10, LOT[3] / 10 / CT, 0, .12)
L0, L1 = LOT[0] - LOT[2] / 2, LOT[0] + LOT[2] / 2; V0, V1 = LOT[1] - LOT[3] / 2, LOT[1] + LOT[3] / 2
for i in range(13):
    u = L0 + 8 + i * 26
    strip('line', [(u, V1 - 4), (u, V1 - 30)], .14, .135)
    if u < 300 or u > 380: strip('line', [(u, V0 + 4), (u, V0 + 28)], .14, .135)
C = (340, 432)
for r, w, a0, a1, du, dv in ((5.0, .34, 0, 6.28, 0, 0), (4.4, .3, .4, 5.9, 3, 1), (5.7, .22, 1.2, 5.2, -4, 2), (3.9, .26, 2, 7.6, 6, -3), (6.3, .2, 3.3, 5.4, 2, 0)):
    c = G(C[0] + du, C[1] + dv); P = []
    for i in range(49):
        a = a0 + (a1 - a0) * i / 48; P.append((310 + 10 * (c.x + r * math.cos(a)), 490 - 10 * CT * (c.y + r * math.sin(a))))
    strip('rubber', P, w, .14)
strip('rubber', smooth([(390, 440), (430, 470), (470, 425), (505, 380), (530, 350)]), .28, .14); strip('rubber', smooth([(384, 446), (430, 478), (476, 430), (511, 386), (537, 352)]), .28, .14)
# Leuchtende Hütchen rund um den Kreis
for i in range(16):
    a = i / 16 * math.tau; c = G(*C); p = (c.x + 7.7 * math.cos(a), c.y + 6.5 * math.sin(a))
    if abs(p[1] - G(0, V1).y) < 3: pass
    V = [(p[0] + .42 * math.cos(k * 1.047), p[1] + .42 * math.sin(k * 1.047), .14) for k in range(6)] + [(p[0], p[1], 1.35)]
    add('cyan' if i % 2 else 'pink', V, [(k, (k + 1) % 6, 6) for k in range(6)])
# Glanzleistung: flache Halle, Schaufront nach Süden, Sechseck-Licht auf dem Dach
g = G(338, 262); gw, gd, gh = 17, 7.5, 4.2
box('garage', g, gw, gd, 0, gh); box('dark', g, gw - .8, gd - .8, gh, gh + .02)
fy = g.y - gd / 2
for i in range(3):
    x = g.x - 5.4 + i * 5.4; box('hexw' if i == 1 else 'win2', (x, fy - .02), 4.2, .06, .2, 3.0)
for z, m in ((gh + .15, 'cyanS'), (3.45, 'pink')):
    box(m, (g.x, fy - .08), gw + .1, .16, z - .10, z + .10)
box('cyanS', (g.x - gw / 2 - .02, g.y), .16, gd, gh + .05, gh + .25); box('cyanS', (g.x + gw / 2 + .02, g.y), .16, gd, gh + .05, gh + .25); box('cyanS', (g.x, g.y + gd / 2), gw, .16, gh + .05, gh + .25)
hr = 1.25
for i in range(-3, 4):
    for j in range(-1, 2):
        c = Vector((g.x + i * hr * 1.5 * 1.12, g.y + (j + (.5 if i % 2 else 0)) * hr * 1.732 * 1.0, 0))
        if abs(c.y - g.y) > gd / 2 - 1.1: continue
        for k in range(6):
            a, b2 = k * math.pi / 3, (k + 1) * math.pi / 3
            p, q = c + Vector((math.cos(a), math.sin(a), 0)) * hr, c + Vector((math.cos(b2), math.sin(b2), 0)) * hr
            m = (p + q) / 2; d = q - p; box('hexw', m, d.length * .82, .13, gh + .1, gh + .2, math.atan2(d.y, d.x))
# Häuser
used = [(338, 262, 118, 78), (LOT[0], LOT[1], LOT[2] + 16, LOT[3] + 14)]
PARK = (448, 192, 150, 84); used.append(PARK); CH = (222, 205); used.append((222, 205, 86, 70)); used.append((470, 262, 60, 50))
def free(u, v, w, h):
    for a, b, c, d in used:
        if abs(u - a) < (w + c) / 2 and abs(v - b) < (h + d) / 2: return False
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            if roadDist(u + du * w / 2, v + dv * h / 2) < 1.0: return False
    return True
def windows(c, a, w, d, h, n):
    ca, sa = math.cos(a), math.sin(a)
    for face, W, D in ((-1, w, d), (1, w, d)):
        for i in range(n):
            for fl in range(int(h // 1.5)):
                r = random.random()
                if r > .62: continue
                X = -W / 2 + (i + .5) * W / n; Y = face * (D / 2 + .015); z = .55 + fl * 1.5
                box('win' if r < .52 else 'win2', (c.x + X * ca - Y * sa, c.y + X * sa + Y * ca), .42, .03, z, z + .62, a)
    for i in range(2):
        if random.random() < .8:
            for sgn in (-1, 1):
                X = sgn * (w / 2 + .015); Y = (-.25 + i * .5) * d; box('win', (c.x + X * ca - Y * sa, c.y + X * sa + Y * ca), .03, .42, .55, 1.17, a)
def house(u, v, a):
    w, d, h = random.uniform(3.2, 5.2), random.uniform(2.6, 3.4), random.choice((1.9, 2.3, 3.2)); c = G(u, v)
    wm = random.choice(('wall', 'wall', 'wall2')); rm = random.choice(('roof', 'roof2', 'roof3', 'roof2')); box(wm, c, w, d, 0, h, a); windows(c, a, w, d, h, int(w // 1.05))
    ca, sa = math.cos(a), math.sin(a); W, D, rh = w / 2 + .25, d / 2 + .3, d * .42
    V = [(c.x + X * ca - Y * sa, c.y + X * sa + Y * ca, z) for X, Y, z in ((-W, -D, h - .1), (W, -D, h - .1), (W, D, h - .1), (-W, D, h - .1), (-W, 0, h + rh), (W, 0, h + rh))]
    add(rm, V, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (3, 2, 1, 0)])
    if random.random() < .6: X = random.uniform(-.3, .3) * w; box('wall2', (c.x + X * ca - .5 * sa, c.y + X * sa + .5 * ca), .4, .4, h, h + rh + .5, a)
def block(u, v):
    w, d, h = random.uniform(6, 8.5), random.uniform(3.6, 4.6), random.choice((4.6, 6.1)); c = G(u, v); a = near(u, v)
    box('wall2', c, w, d, 0, h, a); box('roof2', c, w + .2, d + .2, h, h + .18, a); windows(c, a, w, d, h, int(w // 1.1))
def near(u, v):
    q = G(u, v); best = (1e9, 0)
    for uv, w in RP.values():
        for i in range(0, len(uv) - 1, 2):
            p = G(*uv[i]); d = (p - q).length
            if d < best[0]: e = G(*uv[i + 1]) - p; best = (d, math.atan2(e.y, e.x))
    return best[1]
def tree(u, v, s=None):
    s = s or random.uniform(.7, 1.25); c = G(u, v); m = random.choice(('tree', 'tree', 'tree2')); V = []; F = []; n, r = 9, 5
    for j in range(r + 1):
        ph = math.pi * j / r
        for i in range(n):
            q = random.uniform(.88, 1.08); a = math.tau * i / n; V.append((c.x + s * q * math.sin(ph) * math.cos(a), c.y + s * q * math.sin(ph) * math.sin(a), s * 1.5 + s * 1.15 * q * math.cos(ph)))
    for j in range(r):
        for i in range(n): F.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    add(m, V, F); box('dark', c, .16, .16, 0, s)
# Park mit Teich
c = G(*PARK[:2]); box('grass', c, PARK[2] / 10, PARK[3] / 10 / CT, 0, .08)
pv = [(c.x + 1.2 + (3.4 + .5 * math.sin(3 * a)) * math.cos(a), c.y - .6 + (2.0 + .3 * math.cos(2 * a)) * math.sin(a), .1) for a in [i / 40 * math.tau for i in range(40)]]; add('water', pv, [tuple(range(40))])
for i in range(200):
    u, v = random.uniform(PARK[0] - 70, PARK[0] + 70), random.uniform(PARK[1] - 38, PARK[1] + 38); p = G(u, v)
    if ((p.x - c.x - 1.2) / 4.3) ** 2 + ((p.y - c.y + .6) / 2.9) ** 2 < 1 or roadDist(u, v) < .7 or random.random() < .72: continue
    tree(u, v)
# Kirche
c = G(*CH); box('wall', (c.x + 1, c.y), 5.5, 3.4, 0, 3.4); V = [(c.x + 1 + X, c.y + Y, z) for X, Y, z in ((-2.9, -2, 3.3), (2.9, -2, 3.3), (2.9, 2, 3.3), (-2.9, 2, 3.3), (-2.9, 0, 5.6), (2.9, 0, 5.6))]; add('roof2', V, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)])
box('wall', (c.x - 2.9, c.y), 2.4, 2.4, 0, 6.4); V = [(c.x - 2.9 + X, c.y + Y, z) for X, Y, z in ((-1.4, -1.4, 6.4), (1.4, -1.4, 6.4), (1.4, 1.4, 6.4), (-1.4, 1.4, 6.4), (0, 0, 12))]; add('roof2', V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
for i in range(3): box('win', (c.x + i * 1.5 - .5, c.y - 1.72), .4, .04, 1, 2.6)
box('win', (c.x - 2.9, c.y - 1.22), .8, .04, 4.7, 5.5)
# Reihen entlang der Straßen, dann Rest
n = 0
for k, (uv, w) in RP.items():
    d = smooth(ROADS[k][0], 30)
    for side in (1, -1):
        for row in (0, 1):
            for i in range(0, len(d) - 1):
                p = G(*d[i]); e = G(*d[i + 1]) - p; e.normalize(); nrm = Vector((-e.y, e.x, 0)) * side; q = p + nrm * (w / 2 + 3.1 + row * 5.4); u, v = 310 + 10 * q.x, 490 - 10 * CT * q.y
                vert = abs(e.y) > abs(e.x); fw, fh = (36, 46) if vert else (50, 36)
                if not (-60 < u < 680 and -60 < v < 1040) or not free(u, v, fw, fh): continue
                if (k in ('b65', 'bahnhof') and random.random() < .3 and free(u, v, *((54, 80) if vert else (86, 50)))): block(u, v); used.append((u, v, *((56, 82) if vert else (88, 52))))
                else: house(u, v, math.atan2(e.y, e.x) + (math.pi / 2 if random.random() < .15 else 0)); used.append((u, v, fw + 4, fh + 5))
                n += 1
for i in range(2600):
    u, v = random.uniform(-20, 640), random.uniform(-20, 1000)
    if free(u, v, 14, 12) and random.random() < .4: tree(u, v)
print('Häuser', n)
# geparkte Autos: Parkplatz unten + Straßenrand
def pcar(u, v, a, col):
    c = G(u, v); box(col, c, 2.0, .9, .25, .65, a); box('dark', c, 1.15, .8, .65, .98, a)
for nm, cl in (('c1', (.5, .52, .55)), ('c2', (.3, .02, .03)), ('c3', (.02, .08, .2)), ('c4', (.01, .16, .16))): M[nm] = mat(nm, cl, .25, .3)
for i in range(12):
    u = L0 + 21 + i * 26
    if random.random() < .6: pcar(u, V1 - 16, math.pi / 2, random.choice(('c1', 'c2', 'c3', 'c4')))
    if (u < 290 or u > 400) and random.random() < .6: pcar(u, V0 + 15, math.pi / 2, random.choice(('c1', 'c2', 'c3', 'c4')))
# Laternen
def light(p, col, e, r=.25):
    l = bpy.data.lights.new('l', 'POINT'); l.color = col; l.energy = e; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = p; sc.collection.objects.link(o)
for k, (uv, w) in RP.items():
    P = [G(*p) for p in uv]; acc = 4; s = 1
    for i in range(1, len(P)):
        acc += (P[i] - P[i - 1]).length
        if acc < 9.5: continue
        acc = 0; s = -s; d = P[i] - P[i - 1]; d.normalize(); q = P[i] + Vector((-d.y, d.x, 0)) * s * (w / 2 + .5)
        box('dark', q, .10, .10, 0, 3); box('lamp', q, .24, .24, 3, 3.12); light(q + Vector((0, 0, 2.8)), (1, .72, .42), 210)
for u, v in ((L0 + 6, 432), (L1 - 6, 432)):
    q = G(u, v); box('dark', q, .16, .16, 0, 5); box('hexw', q, .5, .2, 5, 5.12); light(q + Vector((0, 0, 4.7)), (.75, .93, 1), 1500, .4)
light(G(338, 306, 2.5), (.4, .95, 1), 260, .6); light(G(268, 302, 2), (1, .25, .7), 110, .4); light(G(410, 302, 2), (1, .25, .7), 110, .4)
for m, (V, F) in buf.items():
    me = bpy.data.meshes.new(m); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(M[m]); me.update(); o = bpy.data.objects.new(m, me); sc.collection.objects.link(o)
    if m.startswith('tree'):
        for p in me.polygons: p.use_smooth = True
# Mond + Himmel
s = bpy.data.lights.new('mond', 'SUN'); s.energy = 1.15; s.color = (.55, .82, 1); s.angle = .05; o = bpy.data.objects.new('mond', s); o.rotation_euler = (math.radians(38), math.radians(-32), 0); sc.collection.objects.link(o)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (.05, .17, .20, 1); bg.inputs[1].default_value = .8
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 98; co = bpy.data.objects.new('c', cam); co.location = (0, -200 * ST, 200 * CT); co.rotation_euler = (T, 0, 0); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 500
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = RW; r.resolution_y = round(RW * 980 / 620); r.filepath = out; r.image_settings.file_format = 'PNG'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = SMP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.max_bounces = 4; cy.sample_clamp_indirect = 3
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .38
bpy.ops.render.render(write_still=True)
