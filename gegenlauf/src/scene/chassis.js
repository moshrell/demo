// Узлы под кузовом, построенные кодом. Схематичное изображение: расположение и пропорции по замерам модели
// (центры колёс, диаметры дисков, профиль кузова — public/models/fahrzeug.json) и открытым данным о компоновке
// 911 (мотор за задней осью, коробка перед ним, аккумулятор и бак спереди). Это не копия реальных деталей.
// Единицы: метры. Нос машины в +Z, центр колёсной базы в нуле, пол y = 0.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';

export const ACCENT = 0xff9d1c; // янтарный, цвет указателя поворота

const AMBER = new THREE.Color(ACCENT);
const KIND = {
  anod:  {color: 0x30343a, metalness: 0.7, roughness: 0.5},
  guss:  {color: 0x5d646e, metalness: 0.78, roughness: 0.46},  // тёмное литьё мотора: рёбра и головки должны читаться
  alu:   {color: 0x9aa0a8, metalness: 0.9, roughness: 0.48},
  grau:  {color: 0x747a83, metalness: 0.8, roughness: 0.5},    // корпус коробки и колокол: литьё светлее мотора
  eisen: {color: 0x6a5646, metalness: 0.72, roughness: 0.58},  // литой чугун коллекторов и турбин, лёгкая побежалость
  kern:  {color: 0x14161a, metalness: 0.6, roughness: 0.55},   // сердцевина интеркулера
  feder: {color: 0x434a54, metalness: 0.55, roughness: 0.42},  // пружины серые: красные бывают только у тюнинга
  steel: {color: 0xb9bec5, metalness: 1.0, roughness: 0.36},
  black: {color: 0x101114, metalness: 0.1, roughness: 0.75},
  pan:   {color: 0x1b1d21, metalness: 0.5, roughness: 0.65},
};

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const ni = (g) => (g.index ? g.toNonIndexed() : g);
function box(w, h, d, x, y, z, r = 0.012, rot) {
  const g = new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01));
  if (rot) g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...rot)));
  g.translate(x, y, z); return g;
}
function cyl(r, len, axis, x, y, z, seg = 20, r2 = r) {
  const g = new THREE.CylinderGeometry(r2, r, len, seg);
  if (axis === 'x') g.rotateZ(Math.PI / 2); else if (axis === 'z') g.rotateX(Math.PI / 2);
  g.translate(x, y, z); return g;
}
function tube(pts, r, radial = 8, per = 10) {
  const c = new THREE.CatmullRomCurve3(pts.map((p) => V(...p)), false, 'centripetal');
  return new THREE.TubeGeometry(c, Math.max(4, Math.round(c.getLength() * per * 4)), r, radial, false);
}
function rod(a, b, r, seg = 8) { // прямой стержень между двумя точками
  const A = V(...a), B = V(...b), len = A.distanceTo(B);
  const g = new THREE.CylinderGeometry(r, r, len, seg);
  g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), B.clone().sub(A).normalize())));
  g.translate((A.x + B.x) / 2, (A.y + B.y) / 2, (A.z + B.z) / 2); return g;
}
// что становится стеклом, когда мотор показан в работе: корпуса да, навеска и крепёж остаются металлом
const GLAS = {motor_block: ['alu', 'guss'], ventildeckel_l: ['alu'], ventildeckel_r: ['alu'], turbolader: ['alu', 'eisen'], ansaugung: ['alu']};

class Part {
  constructor(id, zone, explode = [0, 0, 0], opts = {}) {
    this.id = id; this.zone = zone; this.explode = V(...explode); this.inside = !!opts.inside;
    this.group = new THREE.Group(); this.group.name = id; this.geo = {}; this.mats = [];
    this.e = 0; this.d = 0; this.x = 0;           // подсветка, приглушение, выдвижение (текущие 0..1)
    this.te = 0; this.td = 0; this.tx = 0;        // цели
  }
  add(kind, ...geos) { (this.geo[kind] ??= []).push(...geos.map(ni)); return this; }
  material(kind) {
    const m = new THREE.MeshStandardMaterial({...KIND[kind], emissive: ACCENT, emissiveIntensity: 0});
    m.userData.base = new THREE.Color(KIND[kind].color); this.mats.push(m);
    // корпуса мотора умеют становиться стеклом; transparent включён сразу, чтобы шейдер не пересобирался на ходу
    if (this.inside) m.transparent = true;   // рисуется после прозрачных корпусов, иначе они её закроют
    if (GLAS[this.id]?.includes(kind)) { m.transparent = true; m.userData.glas = true; }
    return m;
  }
  adopt(kind, mesh, at) {                                       // готовый меш из glb: сдвиг и масштаб сжатия остаются на нём
    mesh.position.add(at); mesh.material = this.material(kind); this.group.add(mesh); return this;
  }
  finish() {
    for (const [kind, list] of Object.entries(this.geo)) {
      const g = mergeGeometries(list, false); list.forEach((x) => x.dispose());
      const mesh = new THREE.Mesh(g, this.material(kind)); mesh.name = `${this.id}_${kind}`; this.group.add(mesh);
    }
    this.geo = null;
    this.box = new THREE.Box3().setFromObject(this.group); this.apply();
    return this;
  }
  apply() {
    this.group.position.copy(this.explode).multiplyScalar(this.x);
    for (const m of this.mats) {
      m.color.copy(m.userData.base).multiplyScalar(1 - 0.62 * this.d).lerp(AMBER, this.e * 0.72);
      m.emissiveIntensity = this.e * 0.42;
      if (this.inside) { const on = this.e > 0.3; m.depthTest = !on; }
    }
    if (this.id === 'ims') this.group.visible = this.e > 0.02;   // в моторе 992 промежуточного вала нет: виден только в своей услуге
    if (this.inside) this.group.renderOrder = this.e > 0.3 ? 20 : 0;
  }
}

// dims: замеры модели (fahrzeuge.json → masse)
// motor, fahrwerk: сцены из public/models/motor.glb и fahrwerk.glb
export function buildChassis(dims, motor, fahrwerk) {
  const root = new THREE.Group(); root.name = 'chassis';
  const parts = {};
  const P = (id, zone, explode, opts) => (parts[id] = new Part(id, zone, explode, opts));
  const zf = dims.achseVorn.z, yf = dims.achseVorn.y, zr = dims.achseHinten.z, yr = dims.achseHinten.y;

  // ───────── MOTOR (оппозитная «шестёрка» за задней осью; шаг цилиндров из boxer-lab/kin.js) ─────────
  const ez = zr - 0.42, ey = 0.335;    // центр мотора, ось коленвала
  // Детали мотора смоделированы в CAD (tools/motor-cad/), здесь только место, выдвижение и материалы.
  // Имя меша в motor.glb = <узел>_<материал>; начало координат модели = ось коленвала.
  const MOTOR = {
    motor_block: [0, 0, 0], ventildeckel_l: [-0.07, 0, 0], ventildeckel_r: [0.07, 0, 0], zuendkerzen_l: [-0.13, 0, 0], zuendkerzen_r: [0.13, 0, 0],
    ansaugung: [0, 0, 0], luftfilter: [0, 0, 0], ladeluftkuehler: [0, 0, 0], turbolader: [0, 0, 0], oelfilter: [0, 0.10, 0], oelwanne: [0, -0.09, 0], ims: [0, 0, 0],
  };
  for (const [id, explode] of Object.entries(MOTOR)) P(id, 'motor', explode, {inside: id === 'ims'});
  P('kruemmer', 'abgas', [0, 0, 0]);
  const ac = P('klima', 'elektrik', [0, 0, 0]);
  for (const mesh of [...motor.children]) {
    const cut = mesh.name.lastIndexOf('_'), id = mesh.name.slice(0, cut), kind = mesh.name.slice(cut + 1);
    parts[id].adopt(kind !== 'anod' ? kind : id === 'ladeluftkuehler' ? 'kern' : 'guss', mesh, V(0, ey, ez));
  }

  // ───────── KUPPLUNG, GETRIEBE, ABGAS, FAHRWERK (CAD: tools/fahrwerk-cad/) ─────────
  // Начало координат модели: центр машины по ширине, задняя ось по длине, высота оси коленвала.
  const FAHRWERK = {
    kupplung: ['getriebe', [0, 0, 0]], kupplungsscheibe: ['getriebe', [0, 0, 0], {inside: true}], getriebe: ['getriebe', [0, 0, 0]], antriebswellen: ['getriebe', [0, 0, 0]],
    allrad: ['getriebe', [0, 0, 0]], kat: ['abgas', [0, 0, 0]], endschalldaempfer: ['abgas', [0, 0, 0]],
    hilfsrahmen: ['fahrwerk', [0, 0, 0]], querlenker: ['fahrwerk', [0, -0.035, 0]], federbeine: ['fahrwerk', [0, 0.06, 0]], spurstangen: ['fahrwerk', [0, 0, 0]],
  };
  for (const [id, args] of Object.entries(FAHRWERK)) P(id, ...args);
  for (const mesh of [...fahrwerk.children]) {
    const cut = mesh.name.lastIndexOf('_');
    const id = mesh.name.slice(0, cut), kind = mesh.name.slice(cut + 1);
    parts[id].adopt(kind === 'alu' && parts[id].zone === 'getriebe' ? 'grau' : kind, mesh, V(0, ey, zr));
  }

  // ───────── BREMSEN (диски и суппорты — из модели; здесь бачок и магистрали) ─────────
  const lines = P('bremsleitung', 'bremsen', [0, 0, 0]);
  const ly = 0.205;
  lines.add('steel', cyl(0.04, 0.2, 'z', 0.3, 0.6, zf - 0.36, 14), cyl(0.022, 0.1, 'z', 0.3, 0.6, zf - 0.22, 10));        // главный цилиндр с усилителем
  lines.add('black', box(0.09, 0.07, 0.08, 0.3, 0.675, zf - 0.33, 0.015), cyl(0.022, 0.014, 'y', 0.3, 0.717, zf - 0.33, 12)); // бачок
  const hose = (pts) => lines.add('steel', tube(pts, 0.0048, 5, 8));
  hose([[0.3, 0.58, zf - 0.2], [0.3, 0.42, zf - 0.21], [0.3, 0.3, zf - 0.24], [0.25, ly, zf - 0.3], [0.16, ly, zf - 0.4], [0.105, ly, 0.6], [0.105, ly, -0.45], [0.2, ly, zr + 0.42], [0.36, ly + 0.02, zr + 0.3]]);
  for (const s of [-1, 1]) {
    hose([[0.3, 0.3, zf - 0.24], [s * 0.36, 0.26, zf - 0.27], [s * 0.6, 0.3, zf - 0.2], [s * dims.sattelVorn.x, dims.sattelVorn.y, dims.sattelVorn.z + 0.03]]);
    hose([[s > 0 ? 0.36 : 0.2, ly + 0.02, zr + (s > 0 ? 0.3 : 0.42)], [s * 0.42, 0.25, zr + 0.28], [s * 0.6, 0.27, zr + 0.24], [s * dims.sattelHinten.x, dims.sattelHinten.y, dims.sattelHinten.z + 0.03]]);
  }

  // ───────── ELEKTRIK & DIAGNOSE ─────────
  const batt = P('batterie', 'elektrik', [0, 0.09, 0]);
  batt.add('black', box(0.27, 0.18, 0.17, -0.27, 0.565, zf - 0.33, 0.012));
  batt.add('steel', cyl(0.011, 0.02, 'y', -0.36, 0.662, zf - 0.33, 8), cyl(0.011, 0.02, 'y', -0.18, 0.662, zf - 0.33, 8));
  batt.add('anod', box(0.29, 0.016, 0.03, -0.27, 0.657, zf - 0.39, 0.004));
  const ecu = P('steuergeraet', 'elektrik', [0, 0.08, 0]);
  ecu.add('alu', box(0.2, 0.038, 0.15, 0.0, 0.565, zr + 0.36, 0.008));
  for (let i = 0; i < 6; i++) ecu.add('anod', box(0.19, 0.008, 0.008, 0, 0.588, zr + 0.3 + i * 0.024, 0.002));
  ecu.add('black', box(0.09, 0.026, 0.03, 0.0, 0.565, zr + 0.45, 0.005));
  const loom = P('kabelbaum', 'elektrik', [0, 0, 0]);
  const wire = (pts, r = 0.0075) => loom.add('black', tube(pts, r, 6, 8));
  wire([[-0.27, 0.48, zf - 0.33], [-0.27, 0.3, zf - 0.4], [-0.105, 0.215, zf - 0.55], [-0.105, 0.215, -0.4], [-0.09, 0.3, zr + 0.56], [-0.03, 0.5, zr + 0.5], [0, 0.56, zr + 0.46]]);
  wire([[0.04, 0.565, zr + 0.3], [0.1, 0.57, zr + 0.1], [0.12, 0.6, ez + 0.3], [0.1, ey + 0.21, ez + 0.2]], 0.006);
  wire([[-0.105, 0.215, 0.3], [-0.3, 0.2, 0.32], [-0.52, 0.22, 0.36]], 0.005);                    // к диагностическому разъёму
  loom.add('anod', box(0.05, 0.022, 0.03, -0.54, 0.225, 0.365, 0.004));
  for (const s of [-1, 1]) {
    ac.add('alu', box(0.3, 0.2, 0.022, s * 0.5, 0.37, zf + 0.72, 0.004, [0.0, s * 0.5, 0]));
    for (let i = 0; i < 7; i++) ac.add('anod', box(0.29, 0.005, 0.026, s * 0.5, 0.29 + i * 0.027, zf + 0.72, 0.001, [0, s * 0.5, 0]));
  }
  ac.add('steel', tube([[-0.215, ey + 0.2, ez - 0.2], [-0.25, 0.5, ez + 0.1], [-0.44, 0.3, zr + 0.5], [-0.5, 0.2, -0.5], [-0.5, 0.2, 0.7], [-0.5, 0.3, zf + 0.5], [-0.5, 0.36, zf + 0.7]], 0.006, 6, 6),
    tube([[-0.42, 0.37, zf + 0.76], [0, 0.33, zf + 0.84], [0.42, 0.37, zf + 0.76]], 0.006, 6, 8));

  // ───────── охлаждение: радиаторы в углах носа и посередине, трубы к мотору через туннель ─────────
  const kuehler = P('kuehler', 'basis', [0, 0, 0]);
  for (const s of [-1, 1]) {
    kuehler.add('kern', box(0.34, 0.24, 0.036, s * 0.52, 0.37, zf + 0.66, 0.004, [0, s * 0.5, 0]));
    kuehler.add('black', box(0.03, 0.25, 0.05, s * 0.375, 0.37, zf + 0.74, 0.006, [0, s * 0.5, 0]), box(0.03, 0.25, 0.05, s * 0.665, 0.37, zf + 0.58, 0.006, [0, s * 0.5, 0]));
    kuehler.add('steel', tube([[s * 0.36, 0.3, zf + 0.72], [s * 0.3, 0.24, zf + 0.45], [s * 0.4, 0.2, zf + 0.1], [s * 0.34, 0.2, 0.75], [s * 0.15, 0.2, 0.55], [s * 0.15, 0.2, -0.45], [s * 0.2, 0.2, zr + 0.42], [s * 0.2, 0.24, zr - 0.1]], 0.017, 7, 4));
  }
  kuehler.add('kern', box(0.5, 0.15, 0.034, 0, 0.3, zf + 0.83, 0.004));
  kuehler.add('black', box(0.03, 0.16, 0.05, -0.265, 0.3, zf + 0.83, 0.006), box(0.03, 0.16, 0.05, 0.265, 0.3, zf + 0.83, 0.006));

  // ───────── основа: днище с туннелем, лонжероны, бак ─────────
  const pan = P('boden', 'basis', [0, 0, 0]);
  pan.add('pan', box(1.36, 0.022, 1.46, 0, 0.165, 0.11, 0.008), box(0.2, 0.085, 1.46, 0, 0.215, 0.11, 0.03));
  for (const s of [-1, 1]) {
    pan.add('pan', box(0.075, 0.1, 1.5, s * 0.715, 0.2, 0.11, 0.02));
    pan.add('pan', rod([s * 0.42, 0.21, 0.82], [s * 0.3, yf - 0.1, zf - 0.2], 0.026, 8), rod([s * 0.5, 0.21, -0.6], [s * 0.33, yr - 0.1, zr + 0.2], 0.026, 8));
  }
  pan.add('black', box(0.62, 0.17, 0.3, 0, 0.485, 0.72, 0.05));                                // топливный бак над карданным валом

  for (const p of Object.values(parts)) { p.finish(); root.add(p.group); }
  return {root, parts, motorMitte: V(0, ey, ez)};
}

// группы деталей для услуг и зон (ключи = "teile" в src/data/preise.json)
export const ZONE_PARTS = {
  motor: ['motor_block', 'ventildeckel_l', 'ventildeckel_r', 'zuendkerzen_l', 'zuendkerzen_r', 'ansaugung', 'luftfilter', 'ladeluftkuehler', 'turbolader', 'oelfilter', 'oelwanne', 'ims'],
  getriebe: ['kupplung', 'kupplungsscheibe', 'getriebe', 'antriebswellen', 'allrad'],
  bremsen: ['bremse_vorn', 'bremse_hinten', 'bremsleitung'],
  fahrwerk: ['hilfsrahmen', 'querlenker', 'federbeine', 'spurstangen'],
  abgas: ['turbolader', 'kruemmer', 'kat', 'endschalldaempfer', 'endrohre'],
  elektrik: ['batterie', 'steuergeraet', 'kabelbaum', 'klima'],
};
