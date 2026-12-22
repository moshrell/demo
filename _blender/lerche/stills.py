"""Einzelbilder für die Seite unter dem Film: Etappen der Fahrt, Kabine von oben, Blick von jedem Platz, Morgenhimmel je Startfenster.
  python3 stills.py wahl=kabine,platz1 out=/tmp/st q=1      (q = Auflösungsfaktor, spp= Abtastung)
Szene, Himmel und Farbe kommen aus film.py/himmel.c; Vorbereitung wie dort."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import filmkit as fk
B_ = fk.args(wahl='alle', out='/tmp/st', q=1., spp=48); sys.argv = sys.argv[:1] + ['teil=film', 'w=900', 'h=1200', f'spp={B_.spp}', 'out=' + B_.out]
exec(open(HERE + '/film.py', encoding='utf-8').read().split("os.makedirs(A.out")[0])
AUSSEN = [o for o in kapsel.children if o.name.split('.')[0] in ('Dach', 'Decke', 'DeckeMitte', 'Kante', 'Lichtfuge', 'Tragring', 'Schirm', 'Stab', 'Rahmen')]

# ---- Flächenfallschirm, Pilotenpult, WC, Bodenluke: nur für die Einzelbilder
STOFF = fk.material('Stoff', (.88, .80, .66), .75, Sheen_Weight=.4); STOFF2 = fk.material('Stoff2', (.90, .30, .06), .75, Sheen_Weight=.4)
schirm = bpy.data.objects.new('Gleitschirm', None); sc.collection.objects.link(schirm); schirm.parent = kapsel
def gleitschirm(n=17, R_=10.5, w=58, t_=4.6):
    pr = [(0, 0), (.02, .09), (.10, .155), (.28, .17), (.55, .13), (.8, .065), (1, 0), (.7, -.012), (.3, -.02), (.06, -.03)]; k = len(pr); q = 6
    for z in range(n):
        V = []; 
        for j in range(q + 1):
            f = j / q; a = rad(-w + 2 * w * (z + f) / n); b = 1 + .55 * math.sin(math.pi * f); s = 1 - .28 * abs(a / rad(w)) ** 2.4
            for u, h in pr: V.append((math.sin(a) * (R_ + h * t_ * b * s), (.32 - u) * t_ * s, math.cos(a) * (R_ + h * t_ * b * s) - R_ + 13.5))
        F_ = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(q) for i in range(k)]; me = bpy.data.meshes.new('Zelle'); me.from_pydata(V, [], F_); me.materials.append(STOFF2 if z in (3, 4, 12, 13) else STOFF)
        for p in me.polygons: p.use_smooth = True
        neu('Zelle', me, schirm)
        for u in (.1, .45, .8):
            a = rad(-w + 2 * w * z / n); s = 1 - .28 * abs(a / rad(w)) ** 2.4; stab((math.sin(a) * R_, (.32 - u) * t_ * s, math.cos(a) * R_ - R_ + 13.5), (.5 * (1 if a > 0 else -1), 0, 3.4), .012, DUNKEL, schirm)
gleitschirm()
extra = bpy.data.objects.new('Einbau', None); sc.collection.objects.link(extra); extra.parent = kapsel
def wand(name, a0, a1, r, h, m, z=.01):
    n = 24; W = [rad(a0 + (a1 - a0) * i / n) for i in range(n + 1)]; V = [(q * math.sin(a), q * math.cos(a), y) for q in r for a in W for y in (z, z + h)]; k = 2 * (n + 1); F_ = []
    for i in range(n): a, b = 2 * i, 2 * i + 2; F_ += [(a, b, b + 1, a + 1), (k + a, k + a + 1, k + b + 1, k + b), (a + 1, b + 1, k + b + 1, k + a + 1)]
    F_ += [(0, 1, k + 1, k), (k - 2, 2 * k - 2, 2 * k - 1, k - 1)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F_); me.materials.append(m); return neu(name, me, extra)
P0 = 0                                                       # Kabinenwinkel des Piloten; Sitze bei 52, 96, 140, 220, 264, 308 wie auf der Seite
wand('Pult', -26, 26, (1.86, 2.26), .74, NUSS); wand('Pultplatte', -26, 26, (1.84, 2.28), .03, FILZ, .74)
SCHIRMGL = licht('Anzeige', (.45, .75, 1), 1.6)
for a in (-15, 0, 15): s_, c_ = math.sin(rad(a)), math.cos(rad(a)); o = fk.box('Anzeige', (.36, .02, .22), (2.12 * s_, 2.12 * c_, .93), SCHIRMGL, .01, extra); o.rotation_euler = (rad(-28), 0, rad(-a))
g = bpy.data.objects.new('Sessel', None); sc.collection.objects.link(g); g.parent = extra; g.location = (0, 1.28, .003); g.rotation_euler = (0, 0, math.pi)
for k_, (me, mi, ma) in stuhl.items(): neu('St', me, g)
wand('WC', 158, 202, (1.38, 2.32), 1.75, FILZ); wand('WCinnen', 160.5, 199.5, (1.44, 2.30), .012, fk.material('Fliese', (.30, .36, .40), .3), 1.752)
torus('Luke', .30, .012, .014, MESSING, extra).location = (0, -.98, 0); dreh('Lukendeckel', [(0, .012), (.29, .012)], NUSS, extra).location = (0, -.98, 0)
SITZMESH = [o for o in kapsel.children if o.name.startswith('Sessel')]

def still(ziel, w, h, alt, kam, sun, saz, ev, cov=-.25, cir=.4, gross=.35, rp=2200, stern=0, lampe=.5, boden=0, grund=(0, 0), wolke=(CX, CZ), t=0, schirmda=0, huelleda=1, offen=0, innen=0, dreh_=96, neig=0, licht_=1, spiegel=1, kap=1, nach=None, spp=None, cb=1.7, ct=3.6, aufboden=0):
    W_, H_ = int(w * B_.q) // 4 * 4, int(h * B_.q) // 4 * 4; x, y, z, yaw, pitch, fov = kam; sc.render.resolution_x, sc.render.resolution_y = W_, H_; hoch = max(.0012, alt + z / 1000)
    hk = [f'{k}={v:.5f}' for k, v in dict(sun=sun, saz=saz, cov=cov, cir=cir, gross=gross, rp=rp, stern=stern, cx=wolke[0], cz=wolke[1], t=t, boden=boden, bx=grund[0] + x, bz=grund[1] + y, licht=licht_, cb=cb, ct=ct).items()]
    son = subprocess.run([compose.BIN, TMP + '.raw', f'w={W_}', f'h={H_}', 'ss=3', f'alt={hoch}', f'yaw={yaw}', f'pitch={pitch}', f'fov={fov}', *hk], check=True, capture_output=True, text=True).stdout.strip(); him = np.fromfile(TMP + '.raw', 'f4').reshape(H_, W_, 3)
    if not kap: cv2.imwrite(ziel, compose.ton(him, ev)[..., ::-1]); return
    subprocess.run([compose.BIN, TMP + 'p.raw', 'w=2048', 'h=1024', 'ss=1', 'pano=1', 'scheibe=0', f'alt={hoch}', *hk], check=True, capture_output=True); lade(en, TMP + '.hdr', np.roll(np.fromfile(TMP + 'p.raw', 'f4').reshape(1024, 2048, 3), -512, 1))
    c = [float(v) for v in son.split(',')]; mc = max(c); SL.energy = 20 * mc; SL.color = [v / mc for v in c] if mc > 0 else (1, 1, 1); SO.hide_render = mc < .003
    d = Vector((math.sin(rad(saz)) * math.cos(rad(sun)), math.cos(rad(saz)) * math.cos(rad(sun)), math.sin(rad(sun)))); SO.rotation_quaternion = d.to_track_quat('Z', 'Y')
    cam.location = (x, y, z); cam.rotation_euler = (rad(90 + pitch), 0, rad(-yaw)); cam.data.lens = 12 / math.tan(rad(fov) / 2)
    form(fuell(alt * 1000)); H.hide_render = not huelleda; kapsel.rotation_euler = (rad(neig), 0, rad(dreh_))
    for o in FO + FLUG: o.hide_render = True
    for o in schirm.children: o.hide_render = not schirmda
    for o in extra.children_recursive: o.hide_render = not innen
    for o in AUSSEN: o.hide_render = bool(offen) and not (o.name.startswith('Rahmen') and o.data.vertices[0].co.z < 1)
    for n, e in LM: n.inputs[1].default_value = e * lampe
    for l, e in LL: l.energy = e * lampe
    for l, e in LS: l.energy = 0
    SPIEGEL.outputs[0].default_value = spiegel; sc.render.film_transparent = False; mx.inputs[0].default_value = 0
    if not mx.inputs[0].is_linked: nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    lade(bi, TMP + 'b.hdr', him); sc.cycles.samples = spp or B_.spp
    alle_sessel(); WHS.inputs['Value'].default_value = .40
    if nach: nach()
    sc.render.filepath = TMP + '.exr'; bpy.ops.render.render(write_still=True); fg, a = compose.exr(TMP + '.exr')
    ab_ = np.abs(fg - him).max(-1) / (him.max(-1) + .004); g_ = cv2.GaussianBlur((cv2.dilate(ab_, np.ones((5, 5))) < .10).astype('f4'), (0, 0), 1.2)[..., None]; x_ = fg * (1 - g_) + him * g_
    cv2.imwrite(ziel, compose.ton(x_, ev)[..., ::-1])
SITZ = dict(zip(range(1, 7), (52, 96, 140, 220, 264, 308)))
def frei(n):
    """der eigene Sessel steht hinter der Kamera"""
    def f():
        a = rad(SITZ[n])
        for o in SITZMESH:
            weg = math.hypot(o.location.x - 1.5 * math.sin(a), o.location.y - 1.5 * math.cos(a)) < .3
            for c in o.children: c.hide_render = weg
    return f
def alle_sessel():
    for o in SITZMESH:
        for c in o.children: c.hide_render = False
WHS = next(n for n in wiese.node_tree.nodes if n.type == 'HUE_SAT')
def gelandet():
    """Mittag auf der Wiese: echtes Gras vorn, der Schirm liegt dahinter, der Wagen der Bodenmannschaft wartet"""
    alle_sessel(); FELD.location = (0, 0, 0)
    for v in wf: v.outputs[0].default_value = 1
    WHS.inputs['Hue'].default_value = .585; WHS.inputs['Value'].default_value = .85; WHS.inputs['Saturation'].default_value = 1.35
    mr = next(n for n in wiese.node_tree.nodes if n.type == 'MAP_RANGE'); mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 70, 190      # dahinter das Luftbild mit echten Baumreihen
    Q = random.Random(8)
    for k in range(26000):
        d = 1.2 + 75 * Q.random() ** 1.7; w_ = rad(-13 + Q.uniform(-34, 34)); x, y = 4.2 + d * math.sin(w_), -12.5 + d * math.cos(w_); me, h = Q.choice(G)
        if math.hypot(x, y) < 1.75: continue
        o = neu('g', me, None, (x, y, BZ), (0, 0, Q.uniform(0, 6.3))); s_ = Q.uniform(.07, .19) / h * (1 + d / 60); o.scale = (s_ * 2.6, s_ * 2.6, s_)
    for o in FO: o.hide_render = not (o.name.startswith('Wiese') or (o.parent and o.parent.name.startswith('Laster') and o.parent.location.x > 0))
    for o in FO:
        if o.parent and o.parent.name.startswith('Laster') and o.parent.location.x > 0: o.parent.location = (13, 46, BZ); o.parent.rotation_euler = (0, 0, rad(-68))
    for o in kapsel.children:
        if o.name.startswith(('Stab', 'Schirm')) and o.type == 'MESH' and max((o.matrix_world @ v.co).z for v in o.data.vertices) > 3.6: o.hide_render = True      # ohne Hülle hängt nichts mehr in der Luft
    schirm.parent = None; schirm.location = (-11, 15, BZ - 1.9); schirm.rotation_euler = (rad(4), 0, rad(24)); schirm.scale = (1.15, 1.3, .17)
    for o in schirm.children: o.hide_render = not o.name.startswith('Zelle')
def platz(n):
    a = rad(SITZ[n] + 0); wo = {1: 25, 2: 70, 3: 118, 4: 200, 5: 250, 6: 312}[n]; dr = SITZ[n] - wo          # Kabine so gedreht, dass Platz n nach Himmelsrichtung wo schaut
    r = 1.28; return dict(nach=frei(n), w=1200, h=800, alt=25, kam=(r * math.sin(rad(wo)), r * math.cos(rad(wo)), 1.30, wo, -9, 62), dreh_=dr)
B = {
 'abheben': dict(w=1200, h=900, alt=.42, kam=(5, -17, 5, -13, -9, 46), sun=-4.6, saz=7, ev=6.0, cov=-.2, cir=.55, boden=2, grund=(0, -180), lampe=.7),
 'schweben': dict(w=1200, h=900, alt=25, kam=(9, -74, 30, -6, -1, 46), sun=14, saz=-60, ev=.27, cov=.60, gross=1.5, rp=480, stern=1, lampe=.4, dreh_=0),
 'abstieg': dict(w=1200, h=900, alt=21, kam=(.1, -1.35, 1.62, 6, -10, 58), sun=24, saz=46, ev=.27, cov=.55, gross=1.5, rp=560, stern=1, lampe=.5, spiegel=.28, huelleda=0),
 'fallschirm': dict(w=1200, h=900, alt=.95, kam=(9, -25, 9, -16, -8, 50), sun=34, saz=62, ev=.30, cov=-.02, cir=.30, boden=2, grund=(120, -500), lampe=.3, schirmda=1, huelleda=0, licht_=0),
'landung': dict(w=1200, h=1000, alt=.0016, kam=(4.2, -12.5, -.35, -13, 3.5, 50), sun=46, saz=128, ev=.35, cov=-.02, cir=.45, boden=2, lampe=.3, huelleda=0, licht_=0, nach=gelandet),
 'kabine': dict(w=1200, h=1200, alt=6, kam=(0, 0, 11.5, 0, -90, 26.5), sun=38, saz=-40, ev=.50, cov=.86, lampe=.9, offen=1, innen=1, huelleda=0, dreh_=0, spiegel=.3),
 **{f'platz{n}': dict(platz(n), sun=16, saz=62, ev=.27, cov=.58, gross=1.5, rp=480, stern=1, lampe=.35, spiegel=.22, huelleda=0) for n in SITZ},
 **{f'morgen{i}': dict(w=900, h=420, alt=.12, kam=(0, 0, 0, yaw, pi, fo), sun=s, saz=7, ev=ev, cov=co, cir=ci, boden=2, kap=0, wolke=(wx, wz)) for i, (yaw, pi, fo, s, ev, co, ci, wx, wz) in enumerate((
    (-4, 7, 30, -5.6, 6.2, -.3, .62, 14.8, -28.8), (4, 5, 24, .7, .80, .10, .40, 60, 12), (-8, 8, 32, -3.0, 5.0, .62, .3, 33, 80), (2, 6, 28, -1.6, 2.0, .34, .55, 120, -44), (6, 8, 34, -7.4, 15, -.4, .05, -70, 31)), 1)},
}
if __name__ == '__main__':
    os.makedirs(B_.out, exist_ok=True)
    for n in sorted(B if B_.wahl == 'alle' else B_.wahl.split(','), key=lambda n: n == 'landung'):   # die Landung baut die Szene um, deshalb zuletzt
        still(f'{B_.out}/{n}.png', **B[n]); print('BILD', n, flush=True)
