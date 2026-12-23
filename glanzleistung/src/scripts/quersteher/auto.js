// Auto-Modell der Challenge: Gruppen aus auto.glb (scripts/blender/spielauto.py), Materialien und Bewegung.
import { Group, Vector3, BufferAttribute, Mesh, MeshStandardMaterial, MeshPhysicalMaterial, ShaderMaterial, CylinderGeometry, MeshBasicMaterial, Color, PlaneGeometry, SphereGeometry, CapsuleGeometry, SpotLight, Object3D, AdditiveBlending, FrontSide, DoubleSide } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { U } from './welt.js';
import * as T from './texturen.js';

const R = 0.335, RAEDER = [[1.392, 0.765, 1], [1.392, -0.765, -1], [-1.397, 0.765, 1], [-1.397, -0.765, -1]];   // x, z (+ = rechts), Seite
export async function ladeAuto(url) {
  const g = await new GLTFLoader().loadAsync(url); const T0 = {};
  // Die Datei speichert Ganzzahlen, Maßstab und Lage stehen am Knoten: hier in echte Meter umrechnen
  g.scene.updateMatrixWorld(true); const v = new Vector3();
  g.scene.traverse((o) => {
    if (!o.isMesh) return; const a = o.geometry.attributes, n = a.position.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(o.matrixWorld).toArray(P, i * 3); v.fromBufferAttribute(a.normal, i).normalize().toArray(N, i * 3); }
    o.geometry.setAttribute('position', new BufferAttribute(P, 3)); o.geometry.setAttribute('normal', new BufferAttribute(N, 3)); o.geometry.computeBoundingSphere(); T0[o.name] = o.geometry;
  });
  return T0;
}
function karosse(G, mats, rad) {
  const auto = new Group(), body = new Group(); auto.add(body); const wheels = [];
  for (const [k, m] of Object.entries(mats)) if (G[k]) body.add(new Mesh(G[k], m));
  for (const [x, z, s] of RAEDER) { const st = new Group(); st.position.set(x, R, z); const sp = new Group(); if (rad.felge) sp.add(new Mesh(G.felge, rad.felge)); sp.add(new Mesh(G.reifen, rad.reifen)); const seite = new Group(); seite.rotation.y = s > 0 ? 0 : Math.PI; seite.add(sp); st.add(seite); auto.add(st); wheels.push({ st, sp, s, vorn: x > 0 }); }
  return { auto, body, wheels };
}
function fahrer() {
  const g = new Group(), anzug = new MeshStandardMaterial({ color: '#2a3038', roughness: 0.75 }), streif = new MeshStandardMaterial({ color: '#35f2ff', emissive: '#35f2ff', emissiveIntensity: 0.35, roughness: 0.6 });
  const helm = new MeshStandardMaterial({ color: '#f3f1ec', roughness: 0.22, metalness: 0.1 }), visier = new MeshStandardMaterial({ color: '#0a0d12', roughness: 0.06, metalness: 0.7, envMapIntensity: 2 });
  const add = (geo, m, x, y, z, sx = 1, sy = 1, sz = 1) => { const o = new Mesh(geo, m); o.position.set(x, y, z); o.scale.set(sx, sy, sz); g.add(o); return o; };
  const glied = (a, b, r, m) => { const A = new Vector3(...a), B = new Vector3(...b), d = B.clone().sub(A), o = add(new CapsuleGeometry(r, d.length(), 3, 8), m, 0, 0, 0); o.position.copy(A.add(B).multiplyScalar(0.5)); o.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), d.normalize()); };
  const z = -0.38;
  add(new CapsuleGeometry(0.15, 0.24, 4, 12), anzug, -0.36, 0.84, z, 0.85, 1, 1.18); add(new CapsuleGeometry(0.075, 0.27, 4, 10), anzug, -0.35, 1.0, z).rotation.x = Math.PI / 2;
  add(new CylinderGeometry(0.052, 0.06, 0.12, 10), anzug, -0.335, 1.07, z);
  add(new SphereGeometry(0.133, 20, 14), helm, -0.32, 1.19, z, 1.08, 1.04, 0.94); add(new SphereGeometry(0.133, 20, 8, Math.PI * 0.62, Math.PI * 0.76, Math.PI * 0.36, Math.PI * 0.22), visier, -0.315, 1.19, z, 1.1, 1.05, 0.965);
  add(new CylinderGeometry(0.1335, 0.1335, 0.022, 20, 1, true), streif, -0.32, 1.255, z, 0.95, 1, 0.83);
  for (const s of [-1, 1]) { glied([-0.35, 0.99, z + s * 0.2], [-0.1, 0.83, z + s * 0.25], 0.05, anzug); glied([-0.1, 0.83, z + s * 0.25], [0.19, 0.92, z + s * 0.15], 0.042, anzug); add(new SphereGeometry(0.05, 10, 8), streif, 0.2, 0.93, z + s * 0.15); }
  return g;
}
export function baueAuto(G, farbe, schein) {
  const lack = new MeshPhysicalMaterial({ color: farbe, metalness: 0.55, roughness: 0.4, clearcoat: 0.35, clearcoatRoughness: 0.35, envMapIntensity: 0.9, side: DoubleSide });
  const mats = {
    paint: lack, chrome: new MeshStandardMaterial({ color: '#cfd6da', metalness: 1, roughness: 0.2, side: DoubleSide }), dark: new MeshStandardMaterial({ color: '#0d0f13', roughness: 0.6, side: DoubleSide }),
    tan: new MeshStandardMaterial({ color: '#a87a4c', roughness: 0.7, side: DoubleSide }), glass: new MeshStandardMaterial({ color: '#16303a', metalness: 0.5, roughness: 0.05, transparent: true, opacity: 0.34, envMapIntensity: 1.8, side: DoubleSide, depthWrite: false }),
    lens: new MeshStandardMaterial({ color: '#cfeaf5', metalness: 0.3, roughness: 0.04, transparent: true, opacity: 0.2, envMapIntensity: 2, side: DoubleSide, depthWrite: false }),
    front: new MeshBasicMaterial({ color: '#fff6e2', side: DoubleSide }), rear: new MeshStandardMaterial({ color: '#7a0a18', emissive: '#ff1030', emissiveIntensity: 0.7, roughness: 0.15, side: DoubleSide }),
  };
  const rad = { felge: new MeshStandardMaterial({ color: '#aab2b8', metalness: 0.8, roughness: 0.3, side: DoubleSide }), reifen: new MeshStandardMaterial({ color: '#17191d', roughness: 0.85, side: DoubleSide }) };
  const k = karosse(G, mats, rad), sp = karosse(G, mats, rad);   // zweites Exemplar für die Spiegelung im Boden
  const kennz = new MeshStandardMaterial({ map: T.kennzeichen(), roughness: 0.5, emissive: '#fff', emissiveMap: T.kennzeichen(), emissiveIntensity: 0.35 });
  const wabe = new MeshStandardMaterial({ color: '#0b2b33', emissive: '#35f2ff', emissiveIntensity: 0.55, metalness: 0.6, roughness: 0.25 });
  for (const b of [k.body, sp.body]) {
    b.add(fahrer());
    const sch = new Mesh(new PlaneGeometry(0.5, 0.115), kennz); sch.position.set(-2.535, 0.565, 0); sch.rotation.y = -Math.PI / 2; b.add(sch);
    for (const [x, y, n] of [[2.135, 0.745, 0.42], [-2.41, 0.80, Math.PI / 2 + 0.1]]) { const e = new Mesh(new CylinderGeometry(0.043, 0.043, 0.014, 6), mats.chrome), i = new Mesh(new CylinderGeometry(0.031, 0.031, 0.018, 6), wabe); const g = new Group(); g.add(e, i); g.position.set(x, y, 0); g.rotation.z = x > 0 ? -n : n; b.add(g); }   // Firmenzeichen: Wabe
  }
  const boden = (w, h, map, col, op, x, add = true) => { const m = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ map, color: col, transparent: true, opacity: op, depthWrite: false, blending: add ? AdditiveBlending : 1, side: FrontSide })); m.rotation.x = -Math.PI / 2; m.position.set(x, 0.03, 0); m.renderOrder = 3; k.auto.add(m); return m; };
  const schatten = boden(5.7, 2.75, T.autoschatten(), '#000', 0.94, -0.03, false); schatten.position.y = 0.032; schatten.renderOrder = 4;
  boden(26, 15, T.kegel(), '#ffe9bf', 1, 15.2);
  const unter = boden(7.6, 4.6, schein, '#35f2ff', 0.2, 0);
  const licht = new SpotLight('#ffe6b8', 260, 60, 0.42, 0.9, 1.4); licht.position.set(1.8, 1.1, 0); const ziel = new Object3D(); ziel.position.set(16, 0, 0); k.auto.add(licht, ziel); licht.target = ziel;
  const flare = (x, y, z, s, c, o) => { const m = new Mesh(new PlaneGeometry(s, s), new MeshBasicMaterial({ map: schein, color: c, transparent: true, opacity: o, depthWrite: false, blending: AdditiveBlending })); m.position.set(x, y, z); m.rotation.y = -Math.PI / 2; m.renderOrder = 7; k.auto.add(m); return m; };
  const rueck = [flare(-2.46, 0.72, 0.62, 1.1, '#ff2a44', 0.7), flare(-2.46, 0.72, -0.62, 1.1, '#ff2a44', 0.7)], flamme = [flare(-2.55, 0.34, 0.52, 0.66, '#5ff4ff', 0), flare(-2.55, 0.34, -0.52, 0.66, '#5ff4ff', 0)];
  for (const z of [0.7, -0.7]) { const f = flare(2.2, 0.6, z, 0.9, '#fff0cf', 0.75); f.rotation.y = Math.PI / 2; }   // Scheinwerfer von vorn
  let roll = 0, pitch = 0, dreh = 0, v0 = 0, glanz = 0;
  return {
    auto: k.auto, spiegel: sp.auto, farbe: lack.color,
    // 0 = staubig (Start), 1 = nach der Waschstraße
    setGlanz(g) { glanz = g; lack.roughness = 0.4 - 0.12 * g; lack.clearcoat = 0.35 + 0.65 * g; lack.clearcoatRoughness = 0.35 - 0.32 * g; lack.envMapIntensity = 0.9 + 0.7 * g; },
    get glanz() { return glanz; },
    update(c, dt, t, bremst, stufe) {
      const vf = c.fwd * U, a = dt > 0 ? (vf - v0) / dt : 0; v0 = vf; const f = 1 - Math.exp(-7 * dt);
      roll += (Math.max(-0.075, Math.min(0.075, c.slip * U * 0.012 - c.steer * vf * 0.0016)) - roll) * f; pitch += (Math.max(-0.035, Math.min(0.045, a * 0.0014)) - pitch) * f; dreh += vf * dt / R;
      for (const q of [k, sp]) {
        q.auto.position.set(c.x * U, 0, c.y * U); q.auto.rotation.y = -c.th; q.body.rotation.x = roll; q.body.rotation.z = pitch; q.body.position.y = Math.sin(t * 31) * 0.004 * Math.min(1, vf / 20);
        for (const w of q.wheels) { w.st.rotation.y = w.vorn ? -c.steer * 0.42 + Math.max(-0.45, Math.min(0.45, -c.ang * 0.7)) : 0; w.sp.rotation.z = -dreh * w.s; }
      }
      const b = bremst ? 1 : 0; for (const m of rueck) { m.material.opacity = 0.5 + 0.5 * b; m.scale.setScalar(1 + 0.28 * b); } mats.rear.emissiveIntensity = b ? 2.2 : 0.7;
      const an = c.boost > 0 ? 0.75 + 0.25 * Math.sin(t * 60) : 0; for (const m of flamme) { m.material.opacity = an; m.scale.setScalar(0.8 + an * 0.22); }
      const fc = STUFE[stufe] ?? STUFE[0]; unter.material.color.set(fc); unter.material.opacity += ((stufe ? 0.95 : c.boost > 0 ? 0.8 : 0.16) - unter.material.opacity) * f;
    },
  };
}
export const STUFE = ['#35f2ff', '#35f2ff', '#ff4fb8', '#ffffff'];
// Geist: geschlossene Lichtform. Erst nur Tiefe schreiben, dann den Umriss leuchten lassen, so sieht man keine Innereien.
export function baueGeist(G) {
  const tiefe = new MeshBasicMaterial({ colorWrite: false, side: DoubleSide });
  const licht = new ShaderMaterial({
    uniforms: { a: { value: 1 }, c: { value: new Color('#ff4fb8') } }, transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
    vertexShader: 'varying vec3 n; varying vec3 v; varying float y; void main(){ vec4 m = modelViewMatrix * vec4(position,1.); n = normalMatrix * normal; v = -m.xyz; y = (modelMatrix * vec4(position,1.)).y; gl_Position = projectionMatrix * m; }',
    fragmentShader: 'uniform float a; uniform vec3 c; varying vec3 n; varying vec3 v; varying float y; void main(){ float f = 1. - abs(dot(normalize(n), normalize(v))); float s = .82 + .18 * sin(y * 90.); gl_FragColor = vec4(mix(c, vec3(1.), .55 * f * f), (.16 + .95 * f * f) * s * a); }',
  });
  const hell = new MeshBasicMaterial({ color: '#ffd9ef', transparent: true, opacity: 0.95, side: DoubleSide });
  const t = karosse(G, { paint: tiefe, dark: tiefe }, { felge: null, reifen: tiefe }), l = karosse(G, { paint: licht, tan: licht, front: hell, rear: hell }, { felge: licht, reifen: licht });
  t.auto.traverse((o) => { o.renderOrder = 5.4; }); l.auto.traverse((o) => { o.renderOrder = 5.5; });
  // Tiefenbild liegt im selben Durchgang wie das Licht (transparent), sonst verdeckt es den Boden
  tiefe.transparent = true; tiefe.depthWrite = true;
  const auto = new Group(); auto.add(t.auto, l.auto); let dreh = 0, x0 = null, y0 = 0;
  return {
    auto,
    setz(g) { auto.position.set(g.x * U, 0, g.y * U); auto.rotation.y = -g.th; const d = x0 === null ? 0 : Math.hypot(g.x - x0, g.y - y0); x0 = g.x; y0 = g.y; if (d < 40) dreh += d * U / R; for (const q of [t, l]) for (const w of q.wheels) w.sp.rotation.z = -dreh * w.s; },
    blende(a) { licht.uniforms.a.value = a; hell.opacity = 0.95 * a; auto.visible = a > 0.02; },
  };
}
