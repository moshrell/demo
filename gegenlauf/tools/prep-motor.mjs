// Узлы из 3D-проекта (STL по узлам и материалам) → public/models/*.glb
// node tools/prep-motor.mjs <папка со STL> public/models/motor.glb        (мотор, исходники tools/motor-cad/)
// node tools/prep-motor.mjs <папка со STL> public/models/fahrwerk.glb     (выпуск, коробка, подвеска, tools/fahrwerk-cad/)
// Имена файлов: <узел>_<материал>.stl, материал = ключ KIND в chassis.js
// Что делает: мм → м, оси проекта (Z вверх, корма -Y) → оси сцены (Y вверх, нос +Z), сварка вершин, облегчение
// с допуском в миллиметрах, нормали с порогом излома (плоскости ровные, скругления гладкие), сжатие meshopt.
// Начало координат модели сохраняется, место в машине задаёт chassis.js.
import {NodeIO, Document} from '@gltf-transform/core';
import {EXTMeshoptCompression} from '@gltf-transform/extensions';
import {meshopt} from '@gltf-transform/functions';
import {MeshoptEncoder, MeshoptSimplifier, MeshoptDecoder} from 'meshoptimizer';
import fs from 'node:fs';
import path from 'node:path';

const SRC = process.argv[2], OUT = process.argv[3] || 'public/models/motor.glb';
const TOL = {default: 0.6, ansaugung_alu: 0.8, motor_block_anod: 0.6, luftfilter_alu: 0.3,
  federbeine_feder: 1.2, federbeine_steel: 1.0, federbeine_black: 1.0, kruemmer_titan: 1.3, endschalldaempfer_steel: 0.9, kat_steel: 1.0, kupplung_alu: 0.7,
  kupplungsscheibe_steel: 1.0, getriebe_alu: 0.7, antriebswellen_black: 1.0, antriebswellen_steel: 0.8, spurstangen_steel: 1.0, spurstangen_black: 1.2,
  hilfsrahmen_guss: 0.9, hilfsrahmen_alu: 0.9, querlenker_alu: 0.8, querlenker_black: 1.0};   // мм
const CREASE = Math.cos(38 * Math.PI / 180);
await MeshoptEncoder.ready; await MeshoptSimplifier.ready; await MeshoptDecoder.ready;

function readStl(f) {
  const b = fs.readFileSync(f), n = b.readUInt32LE(80), pos = [], idx = new Uint32Array(n * 3), map = new Map();
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) {
    const o = 84 + i * 50 + 12 + k * 12, x = b.readFloatLE(o), y = b.readFloatLE(o + 4), z = b.readFloatLE(o + 8);
    const key = `${Math.round(x * 500)},${Math.round(y * 500)},${Math.round(z * 500)}`;
    let v = map.get(key); if (v === undefined) { v = pos.length / 3; map.set(key, v); pos.push(-x / 1000, z / 1000, y / 1000); }
    idx[i * 3 + k] = v;
  }
  return {pos: new Float32Array(pos), idx};
}
function creased(pos, idx) {                                     // нормали по углам треугольников с порогом излома
  const n = idx.length / 3, fn = new Float32Array(n * 3), at = Array.from({length: pos.length / 3}, () => []);
  for (let i = 0; i < n; i++) {
    const [a, b, c] = [idx[i * 3] * 3, idx[i * 3 + 1] * 3, idx[i * 3 + 2] * 3];
    const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2];
    fn[i * 3] = uy * vz - uz * vy; fn[i * 3 + 1] = uz * vx - ux * vz; fn[i * 3 + 2] = ux * vy - uy * vx;
    for (let k = 0; k < 3; k++) at[idx[i * 3 + k]].push(i);
  }
  const len = (i) => Math.hypot(fn[i * 3], fn[i * 3 + 1], fn[i * 3 + 2]) || 1e-20;
  const P = [], N = [], I = [], seen = new Map();
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) {
    const v = idx[i * 3 + k], li = len(i); let x = 0, y = 0, z = 0;
    for (const j of at[v]) if ((fn[i * 3] * fn[j * 3] + fn[i * 3 + 1] * fn[j * 3 + 1] + fn[i * 3 + 2] * fn[j * 3 + 2]) / (li * len(j)) > CREASE) { x += fn[j * 3]; y += fn[j * 3 + 1]; z += fn[j * 3 + 2]; }
    const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l;
    const key = `${v},${Math.round(x * 100)},${Math.round(y * 100)},${Math.round(z * 100)}`;
    let id = seen.get(key); if (id === undefined) { id = P.length / 3; seen.set(key, id); P.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); N.push(x, y, z); }
    I.push(id);
  }
  return {P: new Float32Array(P), N: new Float32Array(N), I: new Uint32Array(I)};
}

const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene('teile'); let total = 0;
for (const f of fs.readdirSync(SRC).filter((f) => f.endsWith('.stl')).sort()) {
  const name = f.slice(0, -4), {pos, idx} = readStl(path.join(SRC, f));
  const err = (TOL[name] ?? TOL.default) / 1000;
  const [low] = MeshoptSimplifier.simplify(idx, pos, 3, 0, err, ['ErrorAbsolute']);
  const {P, N, I} = creased(pos, low); total += I.length / 3;
  const prim = doc.createPrimitive().setIndices(doc.createAccessor().setType('SCALAR').setArray(P.length / 3 < 65536 ? new Uint16Array(I) : I).setBuffer(buf))
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(P).setBuffer(buf)).setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(N).setBuffer(buf));
  scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
  console.log(name.padEnd(24), idx.length / 3, '→', I.length / 3);
}
await doc.transform(meshopt({encoder: MeshoptEncoder, level: 'high', quantizePosition: 14, quantizeNormal: 8}));
await new NodeIO().registerExtensions([EXTMeshoptCompression, ...(await import('@gltf-transform/extensions')).KHRONOS_EXTENSIONS]).registerDependencies({'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder}).write(OUT, doc);
console.log('всего', total, 'треугольников,', (fs.statSync(OUT).size / 1024).toFixed(0), 'КБ');
