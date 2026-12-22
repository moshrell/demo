// Кривошипный механизм и колёса турбин: видны, когда корпус мотора становится стеклом.
// Кинематика из kin.js (проверена числами в boxer-lab): поршни одной пары идут навстречу друг другу, отсюда имя Gegenlauf.
// Пять вызовов отрисовки: вал, поршни, шатуны, вспышки, колёса турбин. Единицы: 1 = 100 мм, как в kin.js.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {E, CYL, pose} from './kin.js';

const ni = (g) => (g.index ? g.toNonIndexed() : g);
const zyl = (r, len, x, y, z, seg = 24) => new THREE.CylinderGeometry(r, r, len, seg).rotateX(Math.PI / 2).translate(x, y, z);

export function buildLauf(accent) {
  const group = new THREE.Group(); group.name = 'lauf'; group.scale.setScalar(0.1); group.visible = false;
  const stahl = new THREE.MeshStandardMaterial({color: 0xcfd4da, metalness: 0.95, roughness: 0.28, emissive: 0x2a2d32});
  const alu = new THREE.MeshStandardMaterial({color: 0xe3e6ea, metalness: 0.85, roughness: 0.34, emissive: 0x33363b});
  const mats = [stahl, alu];

  // коленвал: коренные шейки между парами, щёки с противовесами, шатунные шейки
  const g = [zyl(0.28, 0.75, 0, 0, 2.08), zyl(0.28, 0.75, 0, 0, -2.08), zyl(0.3, 0.24, 0, 0, 0.59), zyl(0.3, 0.24, 0, 0, -0.59)];
  for (const c of CYL) {
    const dx = Math.cos(c.a0), dy = Math.sin(c.a0);
    g.push(zyl(0.23, 0.36, E.r * dx, E.r * dy, c.z, 18));
    const seite = Math.sign(c.z - c.zc);
    for (const z of [c.zc + seite * 0.44]) {
      g.push(zyl(0.56, 0.075, -0.16 * dx, -0.16 * dy, z, 28));
      const arm = new RoundedBoxGeometry(0.62, 0.5, 0.075, 2, 0.03).translate(0.3, 0, 0).rotateZ(c.a0).translate(0, 0, z); g.push(arm);
    }
  }
  for (const p of [-1, 0, 1]) { // средняя щека пары
    const [a, b] = CYL.filter((c) => c.pair === p + 1);
    for (const c of [a, b]) g.push(new RoundedBoxGeometry(0.62, 0.5, 0.06, 2, 0.025).translate(0.3, 0, 0).rotateZ(c.a0).translate(0, 0, c.zc));
  }
  const welle = new THREE.Mesh(mergeGeometries(g.map(ni)), stahl); group.add(welle);

  // поршень: вдоль +X, палец в нуле, днище на +0.34
  const R = E.bore / 2 - 0.015, prof = [[0, 0.33], [R - 0.1, 0.33], [R - 0.06, 0.34], [R, 0.32], [R, 0.27], [R - 0.03, 0.27], [R - 0.03, 0.24], [R, 0.24], [R, 0.19], [R - 0.03, 0.19], [R - 0.03, 0.16], [R, 0.16], [R, 0.1], [R - 0.02, -0.26], [R - 0.06, -0.26], [R - 0.06, 0.08], [0, 0.08]];
  const kolbenG = new THREE.LatheGeometry(prof.map(([r, a]) => new THREE.Vector2(r, a)).reverse(), 28).rotateZ(-Math.PI / 2);
  const kolben = new THREE.InstancedMesh(kolbenG, alu, 6); kolben.frustumCulled = false; group.add(kolben);
  // шатун: от шейки (0) к пальцу (E.rod)
  const stangeG = mergeGeometries([zyl(0.34, 0.3, 0, 0, 0, 22), zyl(0.2, 0.34, E.rod, 0, 0, 16), new RoundedBoxGeometry(E.rod - 0.3, 0.26, 0.13, 2, 0.04).translate(E.rod / 2, 0, 0), zyl(0.13, 0.74, E.rod, 0, 0, 12)].map(ni));
  const stange = new THREE.InstancedMesh(stangeG, stahl, 6); stange.frustumCulled = false; group.add(stange);
  // вспышка в камере сгорания
  const blitzM = new THREE.ShaderMaterial({transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,   // мягкое свечение: ярче в середине
    vertexShader: 'varying vec3 vN, vV, vC; void main(){ mat4 m = modelViewMatrix * instanceMatrix; vec4 p = m * vec4(position, 1.0); vN = normalize(mat3(m) * normal); vV = normalize(-p.xyz); vC = instanceColor; gl_Position = projectionMatrix * p; }',
    fragmentShader: 'varying vec3 vN, vV, vC; void main(){ float k = pow(max(dot(normalize(vN), normalize(vV)), 0.0), 1.8); gl_FragColor = vec4(vC * k + vC.r * vec3(0.5, 0.35, 0.2) * pow(k, 4.0), 1.0); }'});
  const blitz = new THREE.InstancedMesh(new THREE.SphereGeometry(0.46, 14, 10).scale(0.6, 1.15, 1.15), blitzM, 6); blitz.frustumCulled = false; blitz.renderOrder = 1; group.add(blitz);
  const glut = new THREE.Color(accent), farbe = new THREE.Color();
  for (let i = 0; i < 6; i++) blitz.setColorAt(i, farbe.setScalar(0));

  // колёса компрессора и турбины: слева и справа крутятся навстречу (зеркальные турбины 992)
  const blatt = []; const n = 10;
  for (let i = 0; i < n; i++) blatt.push(new THREE.BoxGeometry(0.62, 0.05, 0.34).rotateX(0.5).translate(0.62, 0, 0).rotateZ(i * 2 * Math.PI / n));
  blatt.push(new THREE.CylinderGeometry(0.16, 0.36, 0.42, 14).rotateX(Math.PI / 2));
  const rad = new THREE.InstancedMesh(mergeGeometries(blatt.map(ni)), alu, 4); rad.frustumCulled = false; group.add(rad);
  const RAD = [[1, -2.76, 0.4], [1, -3.8, 0.37], [-1, -2.76, 0.4], [-1, -3.8, 0.37]];

  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1), Z = new THREE.Vector3(0, 0, 1);
  function setze(th) {
    welle.rotation.z = th;
    CYL.forEach((c, i) => {
      const p = pose(c, th);
      kolben.setMatrixAt(i, M.compose(P.set(p.wx, 0, c.z), Q.setFromAxisAngle(Z, c.right ? 0 : Math.PI), S.set(1, 1, 1)));
      stange.setMatrixAt(i, M.compose(P.set(p.px, p.py, c.z), Q.setFromAxisAngle(Z, p.rodAng), S.set(1, 1, 1)));
      const k = p.phase < 150 ? Math.exp(-p.phase / 42) : 0;
      blitz.setMatrixAt(i, M.compose(P.set(c.s * 2.16, 0, c.z), Q.identity(), S.setScalar(0.35 + 0.65 * k)));
      blitz.setColorAt(i, farbe.copy(glut).multiplyScalar(k * 1.5));
    });
    RAD.forEach(([s, z, r], i) => rad.setMatrixAt(i, M.compose(P.set(s * 4.76, -0.92, z), Q.setFromAxisAngle(Z, s * th * 2.6), S.set(r, r, r))));
    for (const m of [kolben, stange, blitz, rad]) m.instanceMatrix.needsUpdate = true;
    blitz.instanceColor.needsUpdate = true;
  }
  setze(0.6);
  return {group, setze, mats};
}
