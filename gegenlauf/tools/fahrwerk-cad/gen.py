# Оси: x влево по машине (сцена -X), y к носу, z вверх. Ноль = ось коленвала над задней осью.
import math,os,glob
P='/home/claude/cad-cd85/project/'
for f in glob.glob(P+'*.part.txt'): os.remove(f)
COL=dict(alu='#a9aeb5',guss='#6b727c',steel='#c9cdd2',black='#5a5d63',titan='#b9a183',feder='#4a5059')
MAT=dict(alu='6061-T6',guss='6061-T6',steel='304 stainless',black='PA12',titan='304 stainless',feder='1018 steel')
HOW=dict(alu='forge then machine',guss='cast then machine',steel='machine',black='injection_mold',titan='bend then weld',feder='"cold coiling" then coat')
parts=[]
def part(name,kind,title,body):
    parts.append(f'{name}_{kind}')
    open(P+f'{name}_{kind}.part.txt','w').write(f'partdown 2\npart "{title}" {{\n  material "{MAT[kind]}"\n  color "{COL[kind]}"\n  made by {HOW[kind]}\n{body}\n  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n}}\n')
def pts(l): return '['+', '.join('['+', '.join(f'{v:.5g}' for v in p)+']' for p in l)+']'
def poly(l): return f'polygon({pts(l)})'
YF,ZF,YR,ZR=2451.5,14,0,18.5
DZ=13.5

# ── Сцепление и коробка ──
part('kupplung','alu','Колокол сцепления','''
  // Литой колокол: фланец к мотору, конус к коробке
  sketch bell_plan on xy { half = polygon([[0, -140], [184, -140], [184, -124], [170, -124], [163, -78], [146, -20], [140, 12], [0, 12]]) }
  bell = revolve(bell_plan, axis: y)
  // Бобышки под болты фланца
  sketch lug_plan on xz(140) { lugs = spin(circle(d: 34, center: [180, 0]), count: 10, step: 36 deg) }
  lugs = extrude(lug_plan, 20, down: true)
  sketch bolt_plan on xz(120) { heads = spin(ngon(6, across: 14), count: 1) }
  // Рёбра жёсткости вдоль конуса
  sketch rib_plan on yz { rib = polygon([[-126, 60], [-126, 176], [8, 146], [8, 60]]) }
  rib = extrude(rib_plan, 8, both: true)
  ribs = spin(rib, count: 10, about: y)
'''.replace("  sketch bolt_plan on xz(120) { heads = spin(ngon(6, across: 14), count: 1) }\n",""))
part('kupplungsscheibe','steel','Диск сцепления','''
  // Нажимной диск с диафрагменной пружиной
  sketch plate_plan on xz(66) { ring = circle(d: 286) - circle(d: 200) }
  plate = extrude(plate_plan, 22, down: true)
  sketch finger_plan on xz(62) { fingers = spin(slot(from: [38, 0], to: [108, 0], width: 9, end_width: 24), count: 16) }
  fingers = extrude(finger_plan, 6, down: true)
  // Ведомый диск со ступицей
  sketch disc_plan on xz(92) { ring = circle(d: 252) - circle(d: 160) }
  disc = extrude(disc_plan, 9, down: true)
  sketch web_plan on xz(90) { web = circle(d: 170) - spin(circle(d: 26, center: [58, 0]), count: 6) }
  web = extrude(web_plan, 32, down: true)
  sketch hub_plan on xz(104) { hub = circle(d: 62) - circle(d: 26) }
  hub = extrude(hub_plan, 70, down: true)
''')
def W(y): # полуразмеры корпуса
    a,b=(12,(132,136)),(400,(104,109)); 
    if y>400: a,b=(400,(98,103)),(690,(74,80))
    t=(y-a[0])/(b[0]-a[0]); return tuple(a[1][i]+(b[1][i]-a[1][i])*t for i in (0,1))
def sec(n,y,off=0,c=44):
    w,h=W(y); return f'  sketch {n} on xz({-y}) {{ outline = rect({2*(w+off):.5g}, {2*(h+off):.5g}, corner: {c+off}) }}\n'
ringys=[120,205,290]; ringys2=[480,555,630]
b='\n  // Корпус коробки сужается к носу\n'+sec('body_low',12)+sec('body_high',400)+'  body = loft([body_low, body_high])\n'
b+=sec('tail_low',400)+sec('tail_high',690)+'  tail = loft([tail_low, tail_high])\n'
b+='  // Фланцы разъёма корпуса\n'+sec('seam_plan',392,14,44)+'  seam = extrude(seam_plan, 26, down: true)\n'+sec('end_plan',684,9,40)+'  end_cover = extrude(end_plan, 16, down: true)\n'+sec('nose_plan',698,-14,30)+'  nose = extrude(nose_plan, 10, down: true)\n'
b+='  // Поперечные рёбра литья\n'
for i,y in enumerate(ringys+ringys2): b+=sec(f'ring_plan_{i}',y,11,44)+f'  ring_{i} = extrude(ring_plan_{i}, 7, down: true)\n'
b+='''  // Продольные рёбра сверху и снизу
  sketch spine_plan on yz { spine = polygon([[12, -144], [400, -117], [686, -88], [686, 88], [400, 117], [12, 144]]) }
  spine = extrude(spine_plan, 8, both: true)
  spine_l = repeat(spine, count: 2, by: [56, 0, 0])
  spine_r = repeat(spine, count: 2, by: [-56, 0, 0])
  // Продольные рёбра по бокам
  sketch side_plan on xy { side = polygon([[-140, 12], [140, 12], [112, 400], [82, 686], [-82, 686], [-112, 400]]) }
  side = extrude(side_plan, 8, both: true)
  side_up = repeat(side, count: 2, by: [0, 0, 52])
  side_down = repeat(side, count: 2, by: [0, 0, -52])
'''
b+=f'''  // Дифференциал поперёк машины
  sketch diff_plan on xy({DZ}) {{ half = polygon([[0, 0], [176, 0], [176, 58], [160, 62], [120, 124], [120, 134], [104, 134], [104, 122], [0, 130]]) }}
  diff = revolve(diff_plan, axis: x)
  sketch web_plan on yz(112) {{ webs = move(spin(rect(236, 7), count: 5, step: 36 deg), by: [0, {DZ}]) - circle(d: 90, center: [0, {DZ}]) }}
  webs = extrude(web_plan, 44)
  other = mirror(diff + webs, across: yz)
'''
b+='''  // Поддон снизу на болтах, рёбра вдоль
  sketch pan_plan on xy(-118) { outline = rect(236, 330, center: [0, 236], corner: 26) }
  pan = extrude(pan_plan, 34, down: true)
  sketch pan_rib_plan on xy(-150) { ribs = repeat(rect(6, 280), at: row(from: [-80, 236], to: [80, 236], count: 7)) }
  pan_ribs = extrude(pan_rib_plan, 12, down: true)
  // Теплообменник масла сверху
  sketch cooler_plan on xy(120) { outline = rect(120, 190, center: [0, 200], corner: 14) }
  cooler = extrude(cooler_plan, 46)
  sketch groove_plan on yz { grooves = repeat(rect(260, 4), at: row(from: [200, 138], to: [200, 158], count: 3)) - rect(178, 60, center: [200, 148]) }
  grooves = cut(groove_plan)
  // Выход на карданный вал передней оси
  sketch out_plan on xz(-700) { disc = circle(d: 104) }
  out = extrude(out_plan, 34, down: true)
'''
part('getriebe','alu','Корпус коробки передач',b)
hb=[(122*math.cos(math.radians(a)),DZ+122*math.sin(math.radians(a))) for a in range(18,378,36)]
w,h=W(400); sb=[(sx*(w+6),z) for sx in (-1,1) for z in (-60,0,60)]+[(x,s*(h+6)) for s in (-1,1) for x in (-50,50)]
w,h=W(686); eb=[(sx*(w-4),z) for sx in (-1,1) for z in (-42,42)]+[(x,s*(h-4)) for s in (-1,1) for x in (-36,36)]
part('getriebe','steel','Крепёж и пробки коробки',f'''
  // Болты боковых крышек дифференциала
  sketch side_plan on yz(119) {{ heads = repeat(ngon(6, across: 13), at: {pts(hb)}) }}
  side_bolts = extrude(side_plan, 9)
  other_bolts = mirror(side_bolts, across: yz)
  // Болты разъёма корпуса и задней крышки
  sketch seam_plan on xz(-417) {{ heads = repeat(ngon(6, across: 13), at: {pts(sb)}) }}
  seam_bolts = extrude(seam_plan, 10, down: true)
  sketch end_plan on xz(-699) {{ heads = repeat(ngon(6, across: 12), at: {pts(eb)}) }}
  end_bolts = extrude(end_plan, 9, down: true)
  // Пробки: сливная снизу, заливная сбоку
  sketch drain_plan on xy(-150) {{ hex = move(ngon(6, across: 24), by: [92, 340]) }}
  drain = extrude(drain_plan, 16, down: true)
  sketch pan_bolt_plan on xy(-150) {{ heads = repeat(ngon(6, across: 11), at: {pts([(sx*106,y) for sx in (-1,1) for y in (90,163,236,309,382)])}) }}
  pan_bolts = extrude(pan_bolt_plan, 8, down: true)
  // Болты колокола
  sketch bell_plan on xz(121) {{ heads = spin(move(ngon(6, across: 14), by: [180, 0]), count: 10) }}
  bell_bolts = extrude(bell_plan, 11, down: true)
''')
# ── Приводные валы ──
part('antriebswellen','steel','Приводные валы',f'''
  // Внутренний шарнир, вал и наружный шарнир: одно тело вращения
  sketch half_plan on xy(16) {{ half = polygon([[174, 0], [174, 54], [186, 54], [186, 47], [244, 47], [248, 40], [262, 17], [420, 15], [580, 17], [672, 17], [680, 42], [692, 47], [724, 47], [734, 30], [762, 26], [762, 0]]) }}
  shaft = revolve(half_plan, axis: x)
  sketch bolt_plan on yz(185) {{ heads = move(spin(ngon(6, across: 11), count: 1) , by: [0, 0]) }}
  other = mirror(shaft, across: yz)
'''.replace("  sketch bolt_plan on yz(185) { heads = move(spin(ngon(6, across: 11), count: 1) , by: [0, 0]) }\n",""))
DF=2451.5
part('allrad','alu','Передний дифференциал',f'''
  // Корпус переднего редуктора с рубашкой охлаждения
  sketch body_plan on xy({ZF}) {{ half = polygon([[0, {DF}], [96, {DF}], [96, {DF+52}], [84, {DF+56}], [66, {DF+86}], [0, {DF+90}]]) }}
  body = revolve(body_plan, axis: x, at: {DF})
  other = mirror(body, across: yz)
  sketch neck_plan on xy({ZF}) {{ half = polygon([[0, {DF-196}], [58, {DF-196}], [58, {DF-180}], [46, {DF-170}], [70, {DF-60}], [0, {DF-60}]]) }}
  neck = revolve(neck_plan, axis: y)
  sketch web_plan on yz({{-90}}) {{ webs = move(spin(rect(180, 7), count: 4, step: 45 deg), by: [{DF}, {ZF}]) }}
  webs = extrude(web_plan, 180)
'''.replace('{-90}','-90'))
part('allrad','steel','Карданный вал и передние валы',f'''
  // Карданный вал в туннеле, один шарнир у коробки
  shaft = tube(along: [[0, 796, 0], [0, {DF-196}, {ZF}]], d: 62)
  sketch cardan_plan on xy {{ half = polygon([[0, 732], [46, 732], [46, 744], [26, 750], [26, 762], [40, 766], [40, 796], [31, 812], [0, 812]]) }}
  cardan = revolve(cardan_plan, axis: y)
  sketch flange_plan on xz({-(DF-208)}) {{ disc = circle(d: 96, center: [0, {ZF}]) }}
  flange = extrude(flange_plan, 12)
  // Передние приводные валы с шарнирами
  sketch half_plan on xy({ZF}) {{ half = polygon([[94, {DF}], [94, {DF+44}], [146, {DF+44}], [152, {DF+36}], [168, {DF+14}], [590, {DF+14}], [600, {DF+38}], [650, {DF+42}], [690, {DF+42}], [690, {DF}]]) }}
  axle = revolve(half_plan, axis: x, at: {DF})
  other = mirror(axle, across: yz)
''')
def boot(x0,x1,r0,r1,n,ri=12):
    p=[(x0,ri),(x0,r0)]; 
    for i in range(n):
        t0=(i+.25)/n;t1=(i+.75)/n;rr=lambda t:r0+(r1-r0)*t
        p+= [(x0+(x1-x0)*t0,rr(t0)+4),(x0+(x1-x0)*t1,rr(t1)-6)]
    return p+[(x1,r1),(x1,ri)]
part('antriebswellen','black','Пыльники валов',f'''
  // Гофры внутреннего и наружного шарниров
  sketch in_plan on xy(16) {{ half = {poly(boot(242,340,46,22,4))} }}
  inner = revolve(in_plan, axis: x)
  sketch out_plan on xy(16) {{ half = {poly(boot(690,596,46,22,4))} }}
  outer = revolve(out_plan, axis: x)
  // Передняя ось
  sketch fin_plan on xy({ZF}) {{ half = {poly([(x,DF+r) for x,r in boot(146,232,42,18,4)])} }}
  finner = revolve(fin_plan, axis: x, at: {DF})
  sketch fout_plan on xy({ZF}) {{ half = {poly([(x,DF+r) for x,r in boot(606,520,40,18,4)])} }}
  fouter = revolve(fout_plan, axis: x, at: {DF})
  other = mirror(inner + outer + finner + fouter, across: yz)
''')
# ── Выпуск: турбина → катализатор → один поперечный глушитель (схема по NHTSA MC-11002868, рис. 7) ──
KY,KZ=-896,-104
part('kat','steel','Катализаторы',f'''
  // Колено от турбины внутрь
  inlet = tube(along: [[476, -826, -92], [476, {KY}, {KZ}], [420, {KY}, {KZ}]], d: 62, bend: 40)
  sketch vband_plan on xz(832) {{ ring = circle(d: 78, center: [476, -92]) }}
  vband = extrude(vband_plan, 12)
  // Банка катализатора поперёк машины
  sketch can_plan on xy({KZ}) {{ half = polygon([[432, {KY}], [432, {KY+33}], [416, {KY+56}], [404, {KY+56}], [404, {KY+59}], [396, {KY+59}], [396, {KY+56}], [336, {KY+56}], [336, {KY+59}], [328, {KY+59}], [328, {KY+56}], [316, {KY+56}], [298, {KY+35}], [232, {KY+35}], [232, {KY}]]) }}
  can = revolve(can_plan, axis: x, at: {KY})
  // Датчик кислорода
  sketch sensor_plan on xy({KZ+54}) {{ hex = move(ngon(6, across: 22), by: [372, {KY-8}]) }}
  boss = extrude(sensor_plan, 12)
  sketch probe_plan on xy({KZ+64}) {{ disc = circle(d: 14, center: [372, {KY-8}]) }}
  probe = extrude(probe_plan, 30)
  other = mirror(inlet + vband + can + boss + probe, across: yz)
''')
MY,MZ=-880,-66
def drum(n,x,l,off): return f'  sketch {n}_plan on yz({x}) {{ outline = rect({186+2*off}, {168+2*off}, corner: {72+off}, center: [{MY}, {MZ}]) }}\n  {n} = extrude({n}_plan, {l}, both: true)\n'
part('endschalldaempfer','steel','Глушитель',f'''
  // Один глушитель поперёк машины, торцы завальцованы
'''+drum('body',0,424,0)+drum('ends',0,452,-14)+f'''  sketch seam_plan on yz(203) {{ outline = rect(196, 178, corner: 77, center: [{MY}, {MZ}]) }}
  seam = extrude(seam_plan, 7)
  // Муфты к катализаторам
  sketch sleeve_plan on yz(226) {{ ring = circle(d: 82, center: [{KY}, {KZ}]) }}
  sleeve = extrude(sleeve_plan, 62)
  // Выходы к четырём насадкам, заслонки с приводом
  out_a = tube(along: spline([[196, -930, -24], [262, -934, 4], [326, -930, 10], [352, -950, -6], [352, -990, -20]]), d: 54)
  out_b = tube(along: spline([[190, -872, -4], [270, -866, 34], [390, -872, 44], [462, -900, 26], [474, -950, -12], [474, -990, -20]]), d: 54)
  sketch act_plan on yz(262) {{ box = rect(44, 40, center: [-852, 74], corner: 8) }}
  act = extrude(act_plan, 52)
  other = mirror(seam + sleeve + out_a + out_b + act, across: yz)
''')
part('endschalldaempfer','black','Бандажи глушителя',f'''
  // Два стяжных бандажа
  sketch strap_plan on yz(104) {{ ring = rect(196, 178, corner: 77, center: [{MY}, {MZ}]) - rect(186, 168, corner: 72, center: [{MY}, {MZ}]) }}
  strap = extrude(strap_plan, 24)
  sketch lug_plan on yz(108) {{ lug = rect(30, 40, center: [{MY+70}, {MZ+92}], corner: 5) }}
  lug = extrude(lug_plan, 16)
  other = mirror(strap + lug, across: yz)
''')
# ── Подвеска ──
def frame(y0,z,rear):
    s=''; t='r' if rear else 'f'
    a,b=(-148,205) if rear else (-190,200)
    s+=f'''  // Лонжерон {'заднего' if rear else 'переднего'} подрамника
  sketch rail_{t}_plan on xy({z-20}) {{ rail = polygon([[312, {y0+a}], [352, {y0+a}], [360, {y0-60}], [360, {y0+60}], [352, {y0+b}], [312, {y0+b}]], corner: 8) }}
  rail_{t} = extrude(rail_{t}_plan, 40)
'''
    s+=f'  rail_{t}_other = mirror(rail_{t}, across: yz)\n'
    if rear:
        bars=[(178,-172),(78,-176)]
        for i,(dy,dz) in enumerate(bars):
            s+=f'''  sketch cross_{t}{i}_plan on xz({-(y0+dy+26)}) {{ bar = stroke([[-335, {z}], [-236, {dz}], [236, {dz}], [335, {z}]], width: 30) }}
  cross_{t}{i} = extrude(cross_{t}{i}_plan, 52)
'''
    else:
        for i,dy in enumerate((-168,172)):
            s+=f'''  sketch cross_{t}{i}_plan on xy({z-17}) {{ bar = rect(640, 54, center: [0, {y0+dy}]) }}
  cross_{t}{i} = extrude(cross_{t}{i}_plan, 34)
'''
        s+=f'''  // Диагональные распорки
  sketch brace_plan on xy({z-7}) {{ brace = slot(from: [-300, {y0-150}], to: [300, {y0+150}], width: 34) + slot(from: [300, {y0-150}], to: [-300, {y0+150}], width: 34) + circle(d: 110, center: [0, {y0}]) }}
  brace = extrude(brace_plan, 14)
'''
    ys=[y0+178,y0+78] if rear else [y0-168,y0+172]
    s+=f'''  // Окна облегчения в поперечинах
  sketch cwin_{t}_plan on xy {{ wins = repeat(slot(from: [-34, 0], to: [34, 0], width: 26), at: {pts([(x,y) for y in ys for x in (-165,-55,55,165)])}) }}
  cwin_{t} = cut(cwin_{t}_plan)
'''
    return s
RZ,FZ=ZR-115,ZF-115
part('hilfsrahmen','guss','Подрамники и стабилизаторы',frame(YF,FZ,False)+frame(0,RZ,True)+f'''  // Стойки верхних рычагов сзади
  sketch tower_plan on yz(334) {{ tower = polygon([[20, {RZ}], [92, {RZ}], [74, 150], [40, 150]], corner: 10) + polygon([[-140, {RZ}], [-70, {RZ}], [-80, 142], [-114, 142]], corner: 10) - circle(d: 26, center: [57, 60]) }}
  tower = extrude(tower_plan, 18)
  tower_other = mirror(tower, across: yz)
  // Стабилизаторы поперечной устойчивости
  bar_front = tube(along: [[600, {YF+48}, -22], [600, {YF+236}, -58], [-600, {YF+236}, -58], [-600, {YF+48}, -22]], d: 24, bend: 50)
  bar_rear = tube(along: [[610, 62, -30], [600, 252, -60], [300, 252, -172], [-300, 252, -172], [-600, 252, -60], [-610, 62, -30]], d: 22, bend: 40)
''')
def kn(y0,z0,t,strut,tie):
    return f'''  // Поворотный кулак: ступица, стойка, проушины
  sketch kn_{t}_plan on yz(690) {{
    hub = circle(d: 136, center: [{y0}, {z0}])
    up = slot(from: [{y0}, {z0}], to: [{strut[0]}, {strut[1]}], width: 84, end_width: 54)
    low = slot(from: [{y0}, {z0}], to: [{y0}, {z0-112}], width: 84, end_width: 46)
    arm = slot(from: [{y0}, {z0}], to: [{tie[0]}, {tie[1]}], width: 60, end_width: 30)
    bore = circle(d: 98, center: [{y0}, {z0}])
    outline = round(hub + up + low + arm, 10) - bore
  }}
  kn_{t} = extrude(kn_{t}_plan, 34)
  sketch ring_{t}_plan on yz(684) {{ ring = circle(d: 122, center: [{y0}, {z0}]) - circle(d: 98, center: [{y0}, {z0}]) }}
  ring_{t} = extrude(ring_{t}_plan, 52)
  kn_{t}_other = mirror(kn_{t} + ring_{t}, across: yz)
'''
part('hilfsrahmen','alu','Поворотные кулаки',kn(YF,ZF,'f',(YF,ZF+118),(YF+98,ZF-34))+kn(0,ZR,'r',(-62,ZR+96),(62,ZR-60))+f'''  // Ступичный подшипник спереди
  sketch hub_plan on xy({ZF}) {{ half = polygon([[676, {YF}], [676, {YF+44}], [690, {YF+50}], [752, {YF+50}], [752, {YF}]]) }}
  hub = revolve(hub_plan, axis: x, at: {YF})
  hub_other = mirror(hub, across: yz)
''')
part('querlenker','alu','Рычаги подвески',f'''
  // Спереди: поперечный рычаг и продольная тяга (McPherson)
  sketch arm_f_plan on xy({FZ-13}) {{ arm = slot(from: [700, {YF}], to: [372, {YF+24}], width: 62, end_width: 46) }}
  arm_f = extrude(arm_f_plan, 26)
  sketch pocket_f_plan on xy({FZ+13}) {{ p = slot(from: [628, {YF+5}], to: [436, {YF+19}], width: 34, end_width: 26) }}
  pocket_f = cut(pocket_f_plan, depth: 9)
  trail_f = tube(along: [[652, {YF-6}, {FZ}], [372, {YF-172}, {FZ}]], d: 30)
  // Сзади пять рычагов на колесо: два нижних, два верхних и тяга схождения
  sketch arm_r_plan on xy({RZ-13}) {{ arm = slot(from: [700, -20], to: [372, -112], width: 58, end_width: 46) }}
  arm_r = extrude(arm_r_plan, 26)
  sketch pocket_r_plan on xy({RZ+13}) {{ p = slot(from: [630, -39.6], to: [440, -93], width: 32, end_width: 26) }}
  pocket_r = cut(pocket_r_plan, depth: 9)
  trail_r = tube(along: [[690, 16, {RZ}], [372, 164, {RZ}]], d: 30)
  upper_a = tube(along: [[352, 57, 128], [540, 48, 146], [690, 14, 116]], d: 25, bend: 60)
  upper_b = tube(along: [[352, -96, 120], [540, -84, 140], [690, -30, 114]], d: 25, bend: 60)
  other = mirror(arm_f + pocket_f + trail_f + arm_r + pocket_r + trail_r + upper_a + upper_b, across: yz)
''')
bs=[(YF+24,FZ),(YF-172,FZ),(164,RZ),(-112,RZ)]
part('querlenker','black','Сайлентблоки и пыльники',f'''
  // Сайлентблоки на подрамнике
'''+''.join(f'''  sketch bush_{i}_plan on xz({-y+24}) {{ disc = circle(d: 50, center: [362, {z}]) }}
  bush_{i} = extrude(bush_{i}_plan, 48, down: true)
''' for i,(y,z) in enumerate(bs))+f'''  // Шаровые опоры и верхние шарниры
  sketch ball_f_plan on xy({FZ-20}) {{ disc = circle(d: 44, center: [700, {YF}]) }}
  ball_f = extrude(ball_f_plan, 44)
  sketch ball_r_plan on xy({RZ-20}) {{ disc = circle(d: 44, center: [700, 0]) }}
  ball_r = extrude(ball_r_plan, 44)
  sketch top_plan on xz(-37) {{ disc = circle(d: 38, center: [350, 128]) }}
  top = extrude(top_plan, 40, down: true)
  sketch top_b_plan on xz(76) {{ disc = circle(d: 38, center: [350, 120]) }}
  top_b = extrude(top_b_plan, 40)
  other = mirror({' + '.join(f'bush_{i}' for i in range(4))} + ball_f + ball_r + top + top_b, across: yz)
''')
ST=dict(f=((676,YF,ZF+34),(585,YF,425)),r=((676,-74,ZR+40),(585,-74,465)))
def fr(t):
    (x0,y0,z0),(x1,_,z1)=ST[t]; dx,dz=x1-x0,z1-z0; L=math.hypot(dx,dz); u=(dx/L,0,dz/L)
    return L,f'  frame strut_{t} = place(origin: [{x0}, {y0}, {z0:g}], z: [0, -1, 0], x: [{u[2]:.8f}, 0, {-u[0]:.8f}])\n',u,(x0,y0,z0)
s1=s2=s3=''
for t in 'fr':
    L,f,u,o=fr(t)
    thr=[]
    y=150
    while y<208: thr+=[(28.5,y),(26,y+4.5)]; y+=9
    prof=[(0,-10),(24,-10),(33,0),(33,62),(28.5,66)]+thr+[(28.5,212),(40,212),(40,222),(58,226),(58,234),(26,236),(26,246),(10,248),(10,L-6),(0,L-6)]
    s1+=f+f'''  // Амортизатор с резьбой, опорой пружины и штоком
  sketch damper_{t}_plan on strut_{t} {{ half = {poly(prof)} }}
  damper_{t} = revolve(damper_{t}_plan, axis: y)
  // Верхняя опора и гайка
  sketch cup_{t}_plan on strut_{t} {{ half = {poly([(0,L-4),(66,L-4),(66,L+3),(46,L+5),(14,L+6),(14,L+22),(0,L+22)])} }}
  cup_{t} = revolve(cup_{t}_plan, axis: y)
'''
    n=5.25; g=L-18-240
    ax=[o[i]+u[i]*241 for i in range(3)]
    s2+=f'''  // Пружина {'передняя' if t=='f' else 'задняя'}
  spring_{t} = tube(along: helix(d: 98, pitch: {g/n:.5g}, turns: {n}, about: place(origin: [{ax[0]:.6g}, {ax[1]:.6g}, {ax[2]:.6g}], z: [{u[0]:.8f}, 0, {u[2]:.8f}])), d: 13)
'''
    s3+=f+f'''  // Резиновая опора и отбойник
  sketch mount_{t}_plan on strut_{t} {{ half = {poly([(11,L-86),(19,L-82),(22,L-70),(17,L-62),(22,L-52),(17,L-44),(24,L-32),(60,L-22),(60,L-4),(11,L-4)])} }}
  mount_{t} = revolve(mount_{t}_plan, axis: y)
'''
part('federbeine','steel','Амортизаторы',s1+'  other = mirror(damper_f + cup_f + damper_r + cup_r, across: yz)\n')
part('federbeine','feder','Пружины',s2+'  other = mirror(spring_f + spring_r, across: yz)\n')
part('federbeine','black','Опоры и отбойники',s3+'  other = mirror(mount_f + mount_r, across: yz)\n')
RY,RKZ=YF+150,ZF-46
part('spurstangen','steel','Рулевая рейка и тяги',f'''
  // Корпус рейки с фланцами
  sketch rack_plan on xy({RKZ}) {{ half = polygon([[0, {RY}], [0, {RY+25}], [120, {RY+25}], [120, {RY+31}], [136, {RY+31}], [136, {RY+25}], [246, {RY+25}], [246, {RY+31}], [262, {RY+31}], [262, {RY}]]) }}
  rack = revolve(rack_plan, axis: x, at: {RY})
  // Электроусилитель рядом с рейкой
  sketch motor_plan on yz(28) {{ disc = circle(d: 78, center: [{RY-58}, {RKZ+34}]) }}
  motor = extrude(motor_plan, 122)
  sketch belt_plan on yz(6) {{ outline = slot(from: [{RY}, {RKZ}], to: [{RY-58}, {RKZ+34}], width: 70, end_width: 88) }}
  belt_case = extrude(belt_plan, 26)
  // Рулевая тяга с наконечником
  rod_f = tube(along: [[250, {RY}, {RKZ}], [704, {YF+98}, {ZF-34}]], d: 17)
  sketch end_f_plan on xy({ZF-54}) {{ disc = circle(d: 34, center: [690, {YF+99.6}]) }}
  end_f = extrude(end_f_plan, 40)
  // Тяга схождения сзади
  rod_r = tube(along: [[338, 118, {RZ+30}], [704, 62, {ZR-60}]], d: 18)
  sketch end_r_plan on xy({ZR-78}) {{ disc = circle(d: 32, center: [690, 64]) }}
  end_r = extrude(end_r_plan, 36)
  // Привод подруливания задней оси на каждой стороне
  ras = tube(along: [[196, 128, {RZ+30}], [330, 118, {RZ+30}]], d: 58)
  ras_motor = tube(along: [[214, 176, {RZ+34}], [300, 170, {RZ+34}]], d: 50)
  // Стойки стабилизаторов
  link_f = tube(along: [[612, {YF+48}, -24], [640, {YF+32}, 150]], d: 12)
  link_r = tube(along: [[614, 62, -32], [622, 46, 134]], d: 12)
  other = mirror(rack + rod_f + end_f + rod_r + end_r + ras + ras_motor + link_f + link_r, across: yz)
''')
part('spurstangen','black','Пыльники рейки',f'''
  // Гофра рейки
  sketch boot_plan on xy({RKZ}) {{ half = {poly([(x,RY+r) for x,r in boot(258,352,28,13,5,4)])} }}
  boot = revolve(boot_plan, axis: x, at: {RY})
  other = mirror(boot, across: yz)
''')
a='partdown 2\nassembly "Выпуск, коробка, подвеска" {\n'
a+=''.join(f'  use {p} = part("{p}.part")\n' for p in parts)
a+=''.join(f'  joint j_{p} = fixed(world, {p}.base, same_way: true)\n' for p in parts)+'}\n'
open(P+'main.asm.txt','w').write(a); print(len(parts),*parts)
