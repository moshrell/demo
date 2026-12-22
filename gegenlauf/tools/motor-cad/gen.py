import math,os,glob
P='/home/claude/cad-c862/project/'
COL=dict(eisen='#6d5c50',alu='#a9aeb5',anod='#565c66',steel='#c9cdd2',black='#2b2d31')
MAT=dict(eisen='1018 steel',alu='6061-T6',anod='6061-T6',steel='1018 steel',black='PA12')
parts=[]
for f in glob.glob(P+'*.part.txt'): os.remove(f)
def part(name,kind,title,body,how='cast then machine'):
    parts.append(f'{name}_{kind}')
    if kind=='black': how='injection_mold'
    if kind=='steel' and how.startswith('cast'): how='machine'
    open(P+f'{name}_{kind}.part.txt','w').write(f'partdown 2\npart "{title}" {{\n  material "{MAT[kind]}"\n  color "{COL[kind]}"\n  made by {how}\n{body}\n  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n}}\n')
YS='[-152, 0, 152]'
def pts(l): return '['+', '.join('['+', '.join(f'{v:g}' for v in p)+']' for p in l)+']'
PI=118
cyl6=pts([(y,0) for y in (-PI,0,PI)])
Y3=(-PI,0,PI)

part('motor_block','alu','Картер и цилиндры',f'''
  // Литой картер: гранёный профиль вдоль коленвала
  let section = [[-150, -70], [-110, -150], [110, -150], [150, -70], [150, 70], [105, 138], [-105, 138], [-150, 70]]
  sketch case_plan on xz {{ outline = polygon(section, corner: 14) }}
  crankcase = extrude(case_plan, 540, both: true)
  // Рёбра жёсткости у коренных опор
  sketch web_plan on xz(-236) {{
    core = polygon(section, corner: 14)
    outline = offset(core, 9)
  }}
  web = extrude(web_plan, 16)
  webs = repeat(web, count: 4, by: [0, -152, 0])
  // Фланец разъёма половин картера
  sketch flange_plan on xz {{ outline = rect(20, 320, center: [0, 5]) }}
  seam_flange = extrude(flange_plan, 536, both: true)
  // Водяная рубашка: цилиндры залиты в общий блок, рёбер охлаждения нет
  sketch jacket_plan on yz {{ outline = rect(430, 168, center: [-12, 0], corner: 34) }}
  jacket = extrude(jacket_plan, 452, both: true)
  // Заглушки каналов и рёбра жёсткости литья
  sketch rib_plan on yz {{ ribs = repeat(rect(9, 184), at: row(from: [-190, 0], to: [166, 0], count: 7)) }}
  ribs = extrude(rib_plan, 440, both: true)
  // Крышка цепей ГРМ через оба ряда
  sketch timing_plan on xz(262) {{
    middle = circle(d: 214)
    arms = slot(from: [-322, 0], to: [322, 0], width: 132)
    outline = round(middle + arms, 26)
  }}
  timing = extrude(timing_plan, 24)
  timing_edge = fillet(edges(timing.end, timing.sides), 5)
  // Бобышки распредвалов и сальника коленвала
  sketch cam_plan on xz(284) {{ bosses = repeat(circle(d: 84), at: [[-318, 0], [318, 0]]) }}
  cam_bosses = extrude(cam_plan, 12)
  sketch seal_plan on xz(284) {{ boss = circle(d: 118) }}
  seal_boss = extrude(seal_plan, 10)
  // Углубления в крышке облегчают вид литья
  sketch relief_plan on xz(286) {{
    left = polygon([[-262, -34], [-128, -46], [-128, 46], [-262, 34]], corner: 12)
    right = polygon([[262, -34], [128, -46], [128, 46], [262, 34]], corner: 12)
  }}
  relief = cut(relief_plan, depth: 8)
  // Кронштейны генератора и компрессора
  sketch bracket_plan on xz(206) {{
    a = polygon([[-60, 120], [-120, 90], [-232, 142], [-232, 176], [-168, 190]], corner: 8)
    b = polygon([[60, 120], [120, 90], [240, 140], [240, 172], [180, 180]], corner: 8)
  }}
  brackets = extrude(bracket_plan, 18)
''')
part('motor_block','anod','Головки и генератор',f'''
  // Головка блока с водяной рубашкой
  sketch head_plan on yz(226) {{ outline = rect(452, 176, center: [-24, 0], corner: 22) }}
  head = extrude(head_plan, 106)
  sketch seam_plan on yz(222) {{ outline = rect(462, 190, center: [-24, 0], corner: 26) }}
  seam = extrude(seam_plan, 10)
  sketch cam_plan on yz(330) {{ outline = rect(470, 196, center: [-24, 0], corner: 30) }}
  cam_box = extrude(cam_plan, 28)
  // Корпуса регуляторов фаз у крышки цепей
  sketch phaser_plan on xz(238) {{ caps = repeat(circle(d: 76), at: [[318, 46], [318, -46]]) }}
  phasers = extrude(phaser_plan, 58)
  // Впускные приливы сверху
  sketch intake_plan on xy(60) {{ bosses = repeat(rect(54, 78, corner: 14), at: [[272, -118], [272, 0], [272, 118]]) }}
  intake_boss = extrude(intake_plan, 52)
  sketch exhaust_plan on xy(-60) {{ bosses = repeat(rect(58, 72, corner: 20), at: [[290, -118], [290, 0], [290, 118]]) }}
  exhaust_boss = extrude(exhaust_plan, 46, down: true)
  // Второй ряд
  bank = mirror(head + seam + cam_box + phasers + intake_boss + exhaust_boss, across: yz)
  // Генератор с вентиляционными окнами
  sketch alt_plan on xz(186) {{ disc = circle(d: 104, center: [-200, 170]) }}
  alternator = extrude(alt_plan, 104)
  alt_edge = fillet(edges(alternator.end, alternator.sides), 12)
  sketch vent_plan on xz(290) {{
    vent = slot(from: [28, 0], to: [40, 5], width: 6)
    vents = move(spin(vent, count: 14), by: [-200, 170])
  }}
  vents = cut(vent_plan, depth: 14)
''')
tb=[(-318+58*math.cos(a),58*math.sin(a)) for a in (math.radians(d) for d in (90,150,210,270))]
tb+= [(-x,y) for x,y in tb]+[(97*math.cos(a),97*math.sin(a)) for a in (math.radians(d) for d in (60,120,240,300))]+[(-205,57),(205,57),(-205,-57),(205,-57)]
part('motor_block','steel','Шкивы и крепёж картера',f'''
  // Шкив коленвала с ручьями под ремень
  sketch pulley_plan on xy {{ half = polygon([[0, -292], [30, -292], [30, -300], [58, -300], [58, -304], [75, -304], [75, -307], [71, -308.5], [75, -310], [71, -311.5], [75, -313], [71, -314.5], [75, -316], [75, -320], [60, -320], [56, -310], [32, -310], [28, -322], [0, -322]]) }}
  pulley = revolve(pulley_plan, axis: y)
  sketch window_plan on xz(322) {{ windows = spin(circle(d: 17, center: [44, 0]), count: 6) }}
  windows = cut(window_plan)
  sketch bolt_plan on xz(320) {{ hex = ngon(6, across: 30) }}
  crank_bolt = extrude(bolt_plan, 12)
  // Шкив генератора
  sketch alt_plan on xy(170) {{ half = polygon([[-200, -286], [-184, -286], [-184, -303], [-168, -303], [-168, -320], [-184, -320], [-184, -328], [-200, -328]]) }}
  alt_pulley = revolve(alt_plan, axis: y, at: -200)
  // Болты крышки ГРМ
  sketch timing_bolt_plan on xz(284) {{ heads = repeat(ngon(6, across: 11), at: {pts(tb)}) }}
  timing_bolts = extrude(timing_bolt_plan, 8)
  // Болты разъёма картера
  sketch seam_plan on yz {{ heads = repeat(ngon(6, across: 13), at: row(from: [-196, 153], to: [252, 153], count: 7)) }}
  seam_bolts = extrude(seam_plan, 38, both: true)
''')
# belt hull
C=[(0,0,73),(215,165,48),(-200,170,31)]
def tang(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];d=math.hypot(dx,dy);th=math.atan2(dy,dx);ph=math.acos((a[2]-b[2])/d);n=th-ph
    return (a[0]+a[2]*math.cos(n),a[1]+a[2]*math.sin(n)),(b[0]+b[2]*math.cos(n),b[1]+b[2]*math.sin(n))
def loop(e):
    c=[(x,y,r+e) for x,y,r in C]; T=[tang(c[i],c[(i+1)%3]) for i in range(3)]
    s=f'path([{T[0][0][0]:.4f}, {T[0][0][1]:.4f}]'
    for i in range(3):
        b=c[(i+1)%3];p=T[i][1];q=T[(i+1)%3][0]
        s+=f', line([{p[0]:.4f}, {p[1]:.4f}]), arc([{q[0]:.4f}, {q[1]:.4f}], center: [{b[0]}, {b[1]}], way: ccw)'
    return s+')'
part('motor_block','black','Приводной ремень',f'''
  // Ремень охватывает коленвал, компрессор и генератор
  sketch belt_plan on xz(305) {{
    outer = {loop(5)}
    inner = {loop(0)}
    outline = outer - inner
  }}
  belt = extrude(belt_plan, 14)
''')
for n,s in (('l',1),('r',-1)):   # l = нос машины вперёд, сцена x<0 = CAD +X
    f='right' if s>0 else 'left'; dn='' if s>0 else ', down: true'
    bp=pts([(y,z) for y in (-238,-96,48,190) for z in (-83,83)])
    part(f'ventildeckel_{n}','alu','Клапанная крышка '+('левая' if s>0 else 'правая'),f'''
  // Фланец с приливами под болты
  sketch flange_plan on yz({358*s}) {{
    plate = rect(456, 172, center: [-24, 0], corner: 26)
    ears = repeat(circle(d: 27), at: {bp})
    outline = round(plate + ears, 5)
  }}
  flange = extrude(flange_plan, 9{dn})
  // Корпус крышки с литейным уклоном
  sketch body_plan on yz({365*s}) {{ outline = rect(428, 136, center: [-24, 0], corner: 26) }}
  body = extrude(body_plan, 38, draft: 5 deg{dn})
  body_edge = fillet(edges(body.end, body.sides), 9)
  // Колодцы катушек, рёбра и марка мастерской
  sketch well_plan on body.end {{ wells = repeat(circle(d: 58), at: [[{-118*1}, 18], [0, 18], [{118*1}, 18]]) }}
  wells = extrude(well_plan, 7)
  sketch label_plan on body.end {{ label = text("GEGENLAUF", height: 26, font: bold, at: [{-24*s}, -52], align: center) }}
  label = extrude(label_plan, 4)
''')
    part(f'ventildeckel_{n}','steel','Болты крышки '+('левой' if s>0 else 'правой'),f'''
  // Восемь болтов с буртиком
  sketch washer_plan on yz({366*s}) {{ washers = repeat(circle(d: 19), at: {bp}) }}
  washers = extrude(washer_plan, 3{dn})
  sketch head_plan on yz({368*s}) {{ heads = repeat(ngon(6, across: 13), at: {bp}) }}
  heads = extrude(head_plan, 9{dn})
''')
for n,s in (('l',1),('r',-1)):
    dn='' if s>0 else ', down: true'; at=lambda dy,dz: pts([(y+dy,18+dz) for y in Y3])
    part(f'zuendkerzen_{n}','steel','Свечи и болты катушек '+('слева' if s>0 else 'справа'),f'''
  // Свеча стоит вдоль цилиндра, шестигранник внутри колодца
  sketch hex_plan on yz({372*s}) {{ hexes = repeat(ngon(6, across: 20), at: {at(0,0)}) }}
  hexes = extrude(hex_plan, 20{dn})
  sketch body_plan on yz({340*s}) {{ bodies = repeat(circle(d: 14), at: {at(0,0)}) }}
  bodies = extrude(body_plan, 40{dn})
  sketch bolt_plan on yz({430*s}) {{ bolts = repeat(ngon(6, across: 9), at: {at(-30,0)}) }}
  bolts = extrude(bolt_plan, 13{dn})
''')
    part(f'zuendkerzen_{n}','black','Катушки зажигания '+('слева' if s>0 else 'справа'),f'''
  // Наконечник уходит в колодец, корпус катушки снаружи
  sketch boot_plan on yz({388*s}) {{ boots = repeat(circle(d: 30), at: {at(0,0)}) }}
  boots = extrude(boot_plan, 36{dn})
  sketch tab_plan on yz({423*s}) {{ tabs = repeat(slot(from: [0, 0], to: [-30, 0], width: 20), at: {at(0,0)}) }}
  tabs = extrude(tab_plan, 10{dn})
  sketch coil_plan on yz({420*s}) {{ coils = repeat(rect(44, 36, corner: 9), at: {at(4,0)}) }}
  coils = extrude(coil_plan, 34{dn})
  coil_edge = fillet(edges(coils.end, coils.sides), 4)
  sketch plug_plan on yz({430*s}) {{ plugs = repeat(rect(26, 20, corner: 3), at: {at(34,0)}) }}
  plugs = extrude(plug_plan, 16{dn})
''')
runner='\n'.join(f'  runner_{i} = tube(along: spline([[30, {y}, 250], [110, {y}, 266], [190, {y}, 244], [252, {y}, 184], [272, {y}, 116]]), d: 42)' for i,y in enumerate(Y3))
part('ansaugung','alu','Впускной коллектор',f'''
  // Ресивер над картером
  sketch plenum_plan on xz(178) {{ outline = rect(126, 88, corner: 38, center: [0, 250]) }}
  plenum = extrude(plenum_plan, 396, down: true)
  plenum_ends = fillet(edges(plenum.start + plenum.end, plenum.sides), 18)
  // Пояски ресивера между каналами
  sketch band_plan on xz(-190) {{ outline = rect(133, 95, corner: 41, center: [0, 250]) }}
  band = extrude(band_plan, 7)
  bands = repeat(band, at: [[0, 0, 0], [0, -90, 0], [0, -118, 0], [0, -208, 0], [0, -236, 0], [0, -328, 0]])
  // Каналы к цилиндрам
{runner}
  // Фланцы каналов на головке
  sketch foot_plan on xy(112) {{ feet = repeat(rect(54, 80, corner: 14), at: [[272, -118], [272, 0], [272, 118]]) }}
  feet = extrude(foot_plan, 9)
  bank = mirror(runner_0 + runner_1 + runner_2 + feet, across: yz)
''')
part('ansaugung','anod','Дроссельная заслонка',f'''
  // Корпус дросселя с фланцем
  sketch body_plan on xz(174) {{ disc = circle(d: 78, center: [0, 250]) }}
  body = extrude(body_plan, 66)
  sketch flange_plan on xz(178) {{ plate = rect(92, 92, corner: 18, center: [0, 250]) }}
  flange = extrude(flange_plan, 10)
  // Привод заслонки сбоку
  sketch motor_plan on yz(20) {{ box = rect(38, 44, center: [-214, 250], corner: 7) }}
  motor = extrude(motor_plan, 44)
''')
fb=pts([(s*272,y+d) for s in (-1,1) for y in Y3 for d in (-32,32)])
inj='\n'.join(f'  injector_{i}_{j} = tube(along: [[{s*322}, {y}, 122], [{s*322}, {y}, 76]], d: 17)' for i,s in enumerate((-1,1)) for j,y in enumerate(Y3))
part('ansaugung','steel','Топливные рампы и крепёж',f'''
  // Топливные рампы вдоль рядов
  sketch rail_plan on xz {{ rails = repeat(circle(d: 18), at: [[-322, 124], [322, 124]]) }}
  rails = extrude(rail_plan, 330, both: true)
  // Форсунки
{inj}
  // Болты фланцев
  sketch bolt_plan on xy(120) {{ bolts = repeat(ngon(6, across: 11), at: {fb}) }}
  bolts = extrude(bolt_plan, 9)
  sketch throttle_plan on xz(186) {{ bolts = repeat(ngon(6, across: 9), at: [[-36, 214], [36, 214], [-36, 286], [36, 286]]) }}
  throttle_bolts = extrude(throttle_plan, 8)
''')
part('luftfilter','black','Корпуса воздушных фильтров','''
  // Коробка в задней арке, за колесом
  sketch box_plan on xy(150) { outline = rect(150, 230, corner: 28, center: [640, -190]) }
  tub = extrude(box_plan, 96)
  tub_edge = fillet(edges(tub.start, tub.sides), 14)
  sketch lip_plan on xy(240) { outline = rect(162, 242, corner: 32, center: [640, -190]) }
  lip = extrude(lip_plan, 10)
  sketch lid_plan on xy(249) { outline = rect(146, 226, corner: 26, center: [640, -190]) }
  lid = extrude(lid_plan, 62, draft: 9 deg)
  lid_edge = fillet(edges(lid.end, lid.sides), 8)
  sketch rib_plan on xy(170) { ribs = repeat(rect(157, 6), at: row(from: [640, -280], to: [640, -100], count: 6)) }
  ribs = extrude(rib_plan, 64)
  // Впускной патрубок к компрессору
  hose = tube(along: spline([[628, -150, 156], [612, -140, 70], [560, -148, -30], [500, -168, -78], [476, -206, -92], [476, -246, -92]]), d: 76)
  other = mirror(tub + lip + lid + ribs + hose, across: yz)
''')
part('luftfilter','steel','Хомуты и защёлки фильтров','''
  // Хомут у компрессора и защёлки крышки
  sketch ring_plan on xz(232) { ring = circle(d: 86, center: [476, -92]) }
  ring = extrude(ring_plan, 13)
  sketch clip_plan on yz(556) { clips = repeat(rect(20, 34, corner: 4), at: [[-260, 244], [-190, 244], [-120, 244]]) }
  clips = extrude(clip_plan, 10)
  other = mirror(ring + clips, across: yz)
''')
part('ladeluftkuehler','anod','Сердцевины интеркулеров','''
  // Две сердцевины рядом, лежат за мотором с наклоном к корме
  frame tilt = place(origin: [0, -330, 312], z: [0, -0.3, 0.954], x: [1, 0, 0])
  sketch core_plan on tilt { core = rect(212, 176, center: [156, 0]) }
  core = extrude(core_plan, 66, both: true)
  other = mirror(core, across: yz)
''')
part('ladeluftkuehler','steel','Пластины интеркулеров','''
  // Ряды пластин видны сверху и снизу
  frame tilt = place(origin: [0, -330, 312], z: [0, -0.3, 0.954], x: [1, 0, 0])
  sketch bar_plan on tilt { bars = repeat(rect(3.4, 172), at: row(from: [60, 0], to: [252, 0], count: 21)) }
  bars = extrude(bar_plan, 73, both: true)
  other = mirror(bars, across: yz)
''')
part('ladeluftkuehler','black','Бачки и воздуховод интеркулеров','''
  // Пластиковые бачки по бокам, рамка и перемычка
  frame tilt = place(origin: [0, -330, 312], z: [0, -0.3, 0.954], x: [1, 0, 0])
  sketch tank_plan on tilt { tanks = rect(54, 188, center: [284, 0], corner: 16) + rect(46, 188, center: [34, 0], corner: 14) }
  tanks = extrude(tank_plan, 84, both: true)
  tank_edge = fillet(edges(tanks.end, tanks.sides), 9)
  sketch rim_plan on tilt { rim = rect(640, 206, corner: 22) - rect(208, 168, center: [156, 0], corner: 6) - rect(208, 168, center: [-156, 0], corner: 6) }
  rim = extrude(rim_plan, 12, both: true)
  other = mirror(tanks, across: yz)
''')
part('ladeluftkuehler','alu','Наддувные трубы','''
  // Горячая сторона: от компрессора вверх к наружному бачку
  hot = tube(along: spline([[430, -292, -84], [398, -330, -40], [396, -352, 60], [392, -350, 190], [352, -336, 276], [300, -332, 300]]), d: 54)
  // Холодная сторона: из внутренних бачков через тройник к дросселю
  cold = tube(along: spline([[34, -330, 352], [34, -270, 352], [20, -226, 318], [4, -214, 262]]), d: 44)
  sketch bead_plan on xy(120) { ring = circle(d: 63, center: [395, -353]) }
  bead = extrude(bead_plan, 12)
  other = mirror(hot + cold + bead, across: yz)
''')
part('turbolader','alu','Корпуса компрессоров','''
  // Улитка компрессора: спираль растёт к выходу
  volute = tube(along: spline([[476, -286, -44], [510, -287, -56], [526, -288, -92], [511, -289, -128], [476, -290, -144], [438, -291, -130], [424, -292, -92]]), d: 42)
  sketch body_plan on xy(-92) { half = polygon([[476, -240], [516, -240], [518, -256], [532, -270], [536, -310], [510, -318], [476, -318]]) }
  body = revolve(body_plan, axis: y, at: 476)
  sketch rim_plan on xz(238) { ring = circle(d: 90, center: [476, -92]) }
  rim = extrude(rim_plan, 8)
  other = mirror(volute + body + rim, across: yz)
''')
part('turbolader','eisen','Корпуса турбин','''
  // Улитка турбины
  volute = tube(along: spline([[470, -374, -142], [508, -375, -130], [525, -376, -94], [512, -377, -56], [476, -378, -42], [440, -379, -56], [428, -380, -92]]), d: 44)
  sketch body_plan on xy(-92) { half = polygon([[476, -346], [508, -346], [512, -356], [522, -360], [522, -394], [506, -402], [506, -416], [476, -416]]) }
  body = revolve(body_plan, axis: y, at: 476)
  other = mirror(volute + body, across: yz)
''')
part('kruemmer','eisen','Литые выпускные коллекторы','''
  // Литой коллектор под головкой собирает три цилиндра
  sketch flange_plan on xy(-104) { flanges = repeat(rect(76, 64, corner: 18), at: [[290, 118], [290, 0], [290, -118]]) }
  flanges = extrude(flange_plan, 10, down: true)
  log = tube(along: spline([[304, 128, -152], [312, 20, -158], [326, -100, -158], [366, -220, -154], [424, -330, -146], [470, -374, -142]]), d: 50)
  port_0 = tube(along: spline([[290, 118, -108], [294, 116, -132], [304, 100, -154]]), d: 42)
  port_1 = tube(along: spline([[290, 0, -108], [296, -6, -134], [314, -26, -157]]), d: 42)
  port_2 = tube(along: spline([[290, -118, -108], [300, -126, -134], [330, -140, -157]]), d: 42)
  other = mirror(flanges + log + port_0 + port_1 + port_2, across: yz)
''')
bv=[(476+30*math.cos(math.radians(a)),-92+30*math.sin(math.radians(a))) for a in range(0,360,60)]
part('turbolader','steel','Подшипниковый корпус и привод VTG',f'''
  // Средний корпус между компрессором и турбиной
  sketch mid_plan on xy(-92) {{ half = polygon([[476, -316], [508, -316], [508, -322], [498, -324], [498, -338], [510, -340], [510, -348], [476, -348]]) }}
  mid = revolve(mid_plan, axis: y, at: 476)
  // Электропривод изменяемой геометрии и тяга
  sketch act_plan on yz(520) {{ outline = rect(62, 50, corner: 12, center: [-318, -20]) }}
  act = extrude(act_plan, 38)
  sketch act_cap_plan on yz(556) {{ disc = circle(d: 38, center: [-326, -20]) }}
  act_cap = extrude(act_cap_plan, 10)
  rod = tube(along: [[546, -340, -30], [532, -384, -58]], d: 9)
  other = mirror(mid + act + act_cap + rod, across: yz)
''')
part('oelfilter','steel','Масляный фильтр','''
  // Корпус фильтра с завальцовкой
  sketch can_plan on xz(238) { half = polygon([[118, 154], [161, 154], [161, 163], [158, 166], [158, 238], [152, 248], [140, 254], [118, 254]]) }
  can = revolve(can_plan, axis: y, at: 118)
''')
part('oelfilter','anod','Основание и колпак фильтра','''
  // Основание на картере
  sketch foot_plan on xy(130) { disc = circle(d: 100, center: [118, -238]) }
  foot = extrude(foot_plan, 25)
  // Рифлёный колпак под ключ
  sketch cap_plan on xy(236) { disc = circle(d: 92, center: [118, -238]) - move(spin(circle(d: 9, center: [47, 0]), count: 16), by: [118, -238]) }
  cap = extrude(cap_plan, 24)
  sketch hex_plan on xy(258) { hex = move(ngon(6, across: 30), by: [118, -238]) }
  hex = extrude(hex_plan, 14)
''')
part('oelwanne','anod','Масляный поддон','''
  // Фланец и ванна
  sketch flange_plan on xy(-150) { outline = rect(286, 512, corner: 22) }
  flange = extrude(flange_plan, 9, down: true)
  sketch tub_plan on xy(-156) { outline = rect(244, 470, corner: 24) }
  tub = extrude(tub_plan, 24, down: true, draft: 8 deg)
  // Рёбра охлаждения вдоль машины
  sketch rib_plan on xy(-178) { ribs = repeat(rect(5, 420), at: row(from: [-96, 0], to: [96, 0], count: 9)) }
  ribs = extrude(rib_plan, 13, down: true)
''')
sb=pts([(s*132,y) for s in (-1,1) for y in (-232,-116,0,116,232)])
part('oelwanne','steel','Болты поддона',f'''
  // Болты фланца и сливная пробка
  sketch bolt_plan on xy(-157) {{ bolts = repeat(ngon(6, across: 11), at: {sb}) }}
  bolts = extrude(bolt_plan, 10, down: true)
  sketch drain_plan on xy(-178) {{ hex = move(ngon(6, across: 24), by: [-60, -100]) }}
  drain = extrude(drain_plan, 24, down: true)
''')
part('ims','steel','Промежуточный вал','''
  // Вал под коленвалом
  sketch shaft_plan on xz { disc = circle(d: 28, center: [0, -75]) }
  shaft = extrude(shaft_plan, 510, both: true)
  // Звёздочки на концах
  sketch big_plan on xz(-250) { teeth = move(gear(22, module: 3), by: [0, -75]) }
  big_gear = extrude(big_plan, 26, down: true)
  sketch small_plan on xz(230) { teeth = move(gear(18, module: 3), by: [0, -75]) }
  small_gear = extrude(small_plan, 24)
  sketch collar_plan on xz(-90) { disc = circle(d: 42, center: [0, -75]) }
  collar = extrude(collar_plan, 20)
''')
part('klima','anod','Компрессор климата','''
  // Корпус компрессора с рёбрами и фланцами
  sketch body_plan on xz(200) { disc = circle(d: 88, center: [215, 165]) }
  body = extrude(body_plan, 88)
  sketch rib_plan on xz(208) { ribs = move(spin(rect(98, 9), count: 4, step: 45 deg), by: [215, 165]) }
  ribs = extrude(rib_plan, 66)
  sketch port_plan on xy(195) { ports = repeat(circle(d: 26), at: [[202, -226], [226, -258]]) }
  ports = extrude(port_plan, 28)
''')
part('klima','steel','Шкив компрессора','''
  // Шкив с ручьями и ступицей муфты
  sketch pulley_plan on xy(165) { half = polygon([[215, -286], [240, -286], [240, -303], [263, -303], [263, -307], [260, -308.5], [263, -310], [260, -311.5], [263, -313], [260, -314.5], [263, -316], [263, -320], [250, -320], [247, -312], [232, -312], [232, -325], [215, -325]]) }
  pulley = revolve(pulley_plan, axis: y, at: 215)
''')
a='partdown 2\nassembly "Оппозитный мотор" {\n'
a+=''.join(f'  use {p} = part("{p}.part")\n' for p in parts)
a+=''.join(f'  joint j_{p} = fixed(world, {p}.base, same_way: true)\n' for p in parts)+'}\n'
open(P+'main.asm.txt','w').write(a)
print(' '.join(parts))
