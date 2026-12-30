# stills.py: alle Standbilder der Website aus garage.py, durchnummeriert, damit render.yml sie auf viele Server verteilt.
#   python stills.py liste=1 | python stills.py out=/tmp/x frames=0-5 [spp=64] [mass=1.0] [nur=box_tel_nordlicht-glanz,...] [satz=kern]
# Namen: box_<tel|pc>_<muede|fertig|farbe-finish>, box_<f>_rad / _innen (Teile sauber) + maske_<f>_rad / _innen,
#        lack_<f>_<...>, felge/innen/himmel_<f>_<muede|fertig>, Stationen <name>_<f>. Mit punkte=1-JSON fuer HTML-Texte.
import sys, os, json, hashlib, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
A = dict(out='/tmp/stills', frames='', spp='64', mass='1', nur='', liste='0', satz=''); A.update(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
FARBEN = {   # Farben wie in glanzleistung/src/data/services.json: Verlauf von frontal nach streifend, Metallanteil
    'nordlicht': (('#19e6d3', '#5b4bff', '#c43dff'), .55), 'chromrose': (('#ffd9e6', '#f29ab6', '#d77d9c'), .82), 'perlmutt': (('#f4f7ff', '#cfe3ff', '#ffe1f6'), .1), 'pistazie': (('#a9cf8e',), 0.),
    'kirsch': (('#d0103f',), .35), 'tiefsee': (('#0f4b55',), 0.), 'giftgruen': (('#a8f02a',), 0.), 'graphit': (('#3a3d44',), .3)}
FINISH = {'matt': (.62, 0., 0.), 'satin': (.34, .35, .26), 'glanz': (.24, 1., .012)}   # Rauheit, Klarlack, Klarlack-Rauheit
def liste():
    L = []; W = ['muede', 'fertig'] + [f'{c}-{f}' for c in FARBEN for f in FINISH]
    for fo in ('tel', 'pc'):
        L += [('box', fo, w) for w in W] + [('box', fo, 'rad'), ('box', fo, 'innen'), ('maske', fo, 'rad'), ('maske', fo, 'innen')] + [('lack', fo, w) for w in W]
        L += [(s, fo, w) for s in ('felge', 'innen', 'himmel') for w in ('muede', 'fertig')] + [(s, fo, '') for s in ('folie', 'zeiten', 'anfahrt', 'schluessel', 'auftrag')]
    if A['satz'] == 'extra':   # Ebenen fuer die Nahaufnahmen: saubere Raeder im Lackbild, Karosserie in jeder Farbe im Innenraumbild
        L = [(s, fo, w) for fo in ('tel', 'pc') for s, w in [('lack', 'rad'), ('maske', 'lackrad'), ('maske', 'innenlack'), ('innen', 'lack'), ('himmel', 'muede')] + [('innen', f'{c}-glanz') for c in FARBEN]]
    _nah = lambda: [(a, f, w) for f in ('tel', 'pc') for a, W_ in (('vorn', W + ['I']), ('box', ['I']), ('lack', ['muede', 'I', 'II', 'III']), ('felge', list(GLANZ)), ('maske', ['vornrad']), ('innen', ['I', 'II'])) for w in W_]
    if A['satz'] == 'nah': L = _nah()
    if A['satz'] == 'rad': L = [e for e in _nah() if e[0] != 'innen']   # alles, was Raeder zeigt
    if A['satz'] == 'auto': L = [(a, f, w) for f in ('tel', 'pc') for a, W_ in (('box', W + ['I', 'rad', 'innen']), ('vorn', W + ['I']), ('lack', ['muede', 'I', 'II', 'III']), ('felge', list(GLANZ)), ('innen', ['muede', 'I', 'II', 'fertig']), ('himmel', ['muede', 'fertig']), ('maske', ['rad', 'innen', 'vornrad', 'stoff'])) for w in W_]   # alles, was das Auto zeigt
    if A['satz'] == 'schluessel': L = [('schluessel', f, '') for f in ('tel', 'pc')]
    if A['satz'] == 'kern':   # erst das, was jeder Besucher sieht: Zustaende, Stationen, je Farbe das uebliche Finish
        std = {'pistazie': 'satin', 'tiefsee': 'matt', 'graphit': 'matt'}; L = [e for e in L if '-' not in e[2] or (e[0] == 'box' and e[2].split('-')[1] == std.get(e[2].split('-')[0], 'glanz'))]; L = [e for e in L if e[0] != 'folie']
    return sorted(L, key=lambda e: hashlib.md5('_'.join(e).encode()).hexdigest())   # gemischt: jeder Server bekommt schwere und leichte
# Nahaufnahmen am Auto: gleiche Kamera wie die Box, nur ein Ausschnitt in hoher Aufloesung (x, y, Breite, Hoehe im Box-Bild, Faktor).
# So ist die Anfahrt auf der Website ein reiner Zoom ohne Versatz (Stepan, 29.12.2026: vorher andere Kamera, die Fahrt hatte einen Bruch)
_v = {'tel': (400, 1040, 800, 700, 2.4), 'pc': (700, 520, 960, 700, 2.)}
NAH = {f'{a}_{f}': _v[f] for a in ('vorn', 'lack', 'felge') for f in _v}   # vorn: jeder Lackzustand ohne Zusatzlicht; lack: mit Prueflampe, je Stufe; felge: je Reifenglanz
KRATZ = {'I': .85, 'II': .22, 'III': 0.}; INNEN = {'I': .8, 'II': .2, 'muede': 1., 'fertig': 0.}; GLANZ = {'matt': 0., 'seidig': 1., 'glanz': 2.}
def name(e): return '_'.join(x for x in e if x)
def lin(h): return tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5))

def folie_bauen(bpy):
    """zweites Shaderpaar neben dem Lack; geschaltet wird nur am Ausgang"""
    S = []; k = {}   # Das Modell nimmt den Aussenlack auch fuer Mittelkonsole und Tasten: innen bleibt es Klavierlack, dort wird nichts foliert
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(('centerconsole', 'centerstack', 'dashpad', 'dashstructure', 'HAZARD', 'overheadconsole')):
            for i, m in enumerate(o.data.materials):
                if m and m.get('is_paint'):
                    if m.name not in k: k[m.name] = m.copy(); del k[m.name]['is_paint']
                    o.data.materials[i] = k[m.name]
    for m in [m for m in bpy.data.materials if m.get('is_paint')]:
        nt = m.node_tree; N = nt.nodes; L = nt.links; aus = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]; alt = aus.inputs['Surface'].links[0].from_socket
        b = N.new('ShaderNodeBsdfPrincipled'); w = N.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .42; r = N.new('ShaderNodeValToRGB'); L.new(w.outputs['Facing'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
        S.append((L, aus, alt, b, r))
    return S
def folie_an(S, w):
    for L, aus, alt, b, r in S:
        if '-' not in w: L.new(alt, aus.inputs['Surface']); continue
        c, f = w.split('-'); cols, met = FARBEN[c]; ro, co, cr = FINISH[f]; e = r.color_ramp.elements
        while len(e) > 1: e.remove(e[-1])
        e[0].position = 0; e[0].color = (*lin(cols[0]), 1)
        for i, h in enumerate(cols[1:]): q = e.new((.42, .85)[i]); q.color = (*lin(h), 1)
        b.inputs['Metallic'].default_value = met * (1 if f != 'matt' else .8); b.inputs['Roughness'].default_value = (.06 if f == 'glanz' else .2 if f == 'satin' else .42) if c == 'chromrose' else ro
        b.inputs['Coat Weight'].default_value = co; b.inputs['Coat Roughness'].default_value = cr; L.new(b.outputs[0], aus.inputs['Surface'])

def main():
    L = liste()
    if A['liste'] == '1': print(len(L)); [print(i, name(e)) for i, e in enumerate(L)]; return
    if A['nur']: J = [e for e in L if name(e) in A['nur'].split(',')]
    else: a, _, b = A['frames'].partition('-'); J = L[int(a):int(b or a) + 1]
    sys.argv = ['garage.py', f"spp={A['spp']}", 'muede=1', 'dach=auf'] + (['schluessel=6'] if A['satz'] == 'schluessel' else [])   # die grossen Anhaenger nur fuer die Tafel-Nahaufnahme
    import bpy, garage as G, verdeck
    s, c = G.szene(); F = folie_bauen(bpy); os.makedirs(A['out'], exist_ok=True); k = float(A['mass']); car = bpy.data.objects['Car']; vl = bpy.context.view_layer
    def unter(o):
        while o:
            if o == car: return True
            o = o.parent
        return False
    mm = bpy.data.materials.new('maske'); mm.use_nodes = True; n = mm.node_tree.nodes; n.clear(); oi = n.new('ShaderNodeObjectInfo'); em = n.new('ShaderNodeEmission'); ou = n.new('ShaderNodeOutputMaterial'); mm.node_tree.links.new(oi.outputs['Color'], em.inputs['Color']); mm.node_tree.links.new(em.outputs[0], ou.inputs['Surface'])
    for e in J:
        t0 = time.time(); art, fo, w = e; p = f"{A['out']}/{name(e)}.png"
        if os.path.exists(p): continue
        nah = {'lackrad': 'lack', 'innenlack': 'innen', 'vornrad': 'vorn', 'stoff': 'himmel'}.get(w); gross = art in ('box', 'maske') and not nah; q = (1440, 2560) if gross else (1080, 1920); q = q if fo == 'tel' else q[::-1]; q = {'schluessel_tel': (2412, 2772), 'schluessel_pc': (3040, 2560)}.get(name(e), q); s.render.resolution_x, s.render.resolution_y = (int(v * k) for v in q)
        R = NAH.get(f'{nah or art}_{fo}'); s.render.use_border = s.render.use_crop_to_border = bool(R)
        if R:
            x, y, b, h, f = R; X, Y = (1440, 2560) if fo == 'tel' else (2560, 1440); s.render.resolution_x, s.render.resolution_y = int(X * f * k), int(Y * f * k)
            s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x / X, (x + b) / X, 1 - (y + h) / Y, 1 - y / Y
        verdeck.stellen(1. if 'himmel' in (art, nah) else 0.); folie_an(F, w); G.stell_kamera(c, fo if gross or R else f'{nah or art}_{fo}', nah or art)
        folie = '-' in w; sauber = folie or w in ('fertig', 'lack', *KRATZ); lack = 0. if art == 'felge' or (sauber and art in ('box', 'vorn', 'lack')) or (art == 'innen' and (folie or w == 'lack')) else 1.
        # Vor dem Folieren wird alles gewaschen; Handwaesche spuelt auch die Raeder ab, den eingebrannten Bremsstaub loest erst die Felgenreinigung
        raeder = 0. if folie or w == 'rad' or art == 'felge' else .5 if sauber and art in ('box', 'vorn', 'lack') else 1.
        innen = 0. if (folie and art in ('box', 'vorn')) or w == 'innen' else INNEN.get(w, 1.) if art in ('innen', 'himmel') else 1.
        kr = KRATZ.get(w) if art in ('lack', 'vorn', 'box') else None; G.stell_muede(lack, raeder, innen, kr, GLANZ.get(w, 1.))
        if art == 'lack': bpy.data.objects['stationslicht'].data.energy = 20 * (.07 + .93 * (lack if kr is None else kr))   # polierter Lack zeigt die Lampe als scharfen Punkt, nicht als milchigen Hof
        s.cycles.adaptive_threshold = .012 if art == 'himmel' else .03
        if art == 'lack' and '-' in w:
            for m in bpy.data.materials:
                if m.use_nodes and 'NETZ' in m.node_tree.nodes: m.node_tree.nodes['NETZ'].outputs[0].default_value = 0.
        if art == 'maske':
            aus = []; ex = s.view_settings.exposure
            for o in bpy.data.objects:
                if o.type not in ('MESH', 'CURVE'): continue
                da = unter(o); rad = da and any(a.name.startswith('wheel_') for a in _ahnen(o)); ma = [x for x in o.data.materials if x]; inn = da and any(x.get('innen') for x in ma)
                o.color = (1, 1, 1, 1) if (da and any(x.get('is_paint') for x in ma) if w == 'innenlack' else rad if w in ('rad', 'lackrad', 'vornrad') else (da and any(x.name.startswith('dachhimmel') for x in ma)) if w == 'stoff' else inn) else (0, 0, 0, 1)
                if da and any('glas' in x.name.lower() or 'window' in x.name.lower() for x in ma) and not o.hide_render: o.hide_render = True; aus.append(o)
            s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.view_settings.exposure = 0; s.cycles.samples = 24; s.cycles.use_denoising = False; vl.material_override = mm
        s.render.filepath = p; bpy.ops.render.render(write_still=True)
        if art == 'maske': vl.material_override = None; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = ex; s.cycles.samples = int(A['spp']); s.cycles.use_denoising = True; [setattr(o, 'hide_render', False) for o in aus]
        else: json.dump(G.punkte(s, c), open(p[:-3] + 'json', 'w'))
        print('FRAME', name(e), round(time.time() - t0), 's', flush=True)
    print('DONE', flush=True)
def _ahnen(o):
    while o: yield o; o = o.parent
if __name__ == '__main__': main()
