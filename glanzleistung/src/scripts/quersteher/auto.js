// Auto-Modell der Challenge: Gruppen aus auto.glb (scripts/blender/spielauto.py), Materialien und Bewegung.
import { Group, Vector3, BufferAttribute, Mesh, MeshStandardMaterial, MeshBasicMaterial, Color, PlaneGeometry, SphereGeometry, CapsuleGeometry, SpotLight, Object3D, AdditiveBlending, FrontSide, DoubleSide } from 'three';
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
  for (const [x, z, s] of RAEDER) { const st = new Group(); st.position.set(x, R, z); const sp = new Group(); sp.add(new Mesh(G.felge, rad.felge), new Mesh(G.reifen, rad.reifen)); const seite = new Group(); seite.rotation.y = s > 0 ? 0 : Math.PI; seite.add(sp); st.add(seite); auto.add(st); wheels.push({ st, sp, s, vorn: x > 0 }); }
  return { auto, body, wheels };
}
export function baueAuto(G, farbe, schein) {
  const lack = new MeshStandardMaterial({ color: farbe, metalness: 0.62, roughness: 0.62, envMapIntensity: 0.5, side: DoubleSide });
  const mats = {
    paint: lack, chrome: new MeshStandardMaterial({ color: '#cfd6da', metalness: 1, roughness: 0.2, side: DoubleSide }), dark: new MeshStandardMaterial({ color: '#0d0f13', roughness: 0.6, side: DoubleSide }),
    tan: new MeshStandardMaterial({ color: '#a87a4c', roughness: 0.7, side: DoubleSide }), glass: new MeshStandardMaterial({ color: '#16303a', metalness: 0.5, roughness: 0.05, transparent: true, opacity: 0.34, envMapIntensity: 1.8, side: DoubleSide, depthWrite: false }),
    lens: new MeshStandardMaterial({ color: '#cfeaf5', metalness: 0.3, roughness: 0.04, transparent: true, opacity: 0.2, envMapIntensity: 2, side: DoubleSide, depthWrite: false }),
    front: new MeshBasicMaterial({ color: '#fff6e2', side: DoubleSide }), rear: new MeshStandardMaterial({ color: '#7a0a18', emissive: '#ff1030', emissiveIntensity: 0.7, roughness: 0.15, side: DoubleSide }),
  };
  const rad = { felge: new MeshStandardMaterial({ color: '#aab2b8', metalness: 0.8, roughness: 0.3, side: DoubleSide }), reifen: new MeshStandardMaterial({ color: '#17191d', roughness: 0.85, side: DoubleSide }) };
  const k = karosse(G, mats, rad), sp = karosse(G, mats, rad);   // zweites Exemplar für die Spiegelung im Boden
  for (const b of [k.body, sp.body]) { // Fahrer mit Helm
    const h = new Mesh(new SphereGeometry(0.155, 14, 10), new MeshStandardMaterial({ color: '#35f2ff', emissive: '#0f6e78', roughness: 0.25, metalness: 0.3 })); h.position.set(-0.32, 1.2, -0.37); const t = new Mesh(new CapsuleGeometry(0.2, 0.26, 3, 10), new MeshStandardMaterial({ color: '#15181d', roughness: 0.8 })); t.position.set(-0.38, 0.86, -0.37); t.scale.z = 1.15; b.add(h, t);
  }
  const boden = (w, h, map, col, op, x, add = true) => { const m = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ map, color: col, transparent: true, opacity: op, depthWrite: false, blending: add ? AdditiveBlending : 1, side: FrontSide })); m.rotation.x = -Math.PI / 2; m.position.set(x, 0.03, 0); m.renderOrder = 3; k.auto.add(m); return m; };
  const schatten = boden(6.4, 3.4, schein, '#000', 0.75, 0, false); schatten.position.y = 0.016;
  boden(26, 15, T.kegel(), '#ffe9bf', 1, 15.2);
  const unter = boden(7.6, 4.6, schein, '#35f2ff', 0.4, 0);
  const licht = new SpotLight('#ffe6b8', 260, 60, 0.42, 0.9, 1.4); licht.position.set(1.8, 1.1, 0); const ziel = new Object3D(); ziel.position.set(16, 0, 0); k.auto.add(licht, ziel); licht.target = ziel;
  const flare = (x, y, z, s, c, o) => { const m = new Mesh(new PlaneGeometry(s, s), new MeshBasicMaterial({ map: schein, color: c, transparent: true, opacity: o, depthWrite: false, blending: AdditiveBlending })); m.position.set(x, y, z); m.rotation.y = -Math.PI / 2; m.renderOrder = 7; k.auto.add(m); return m; };
  const rueck = [flare(-2.46, 0.72, 0.62, 1.1, '#ff2a44', 0.7), flare(-2.46, 0.72, -0.62, 1.1, '#ff2a44', 0.7)], flamme = [flare(-2.55, 0.34, 0.52, 0.66, '#5ff4ff', 0), flare(-2.55, 0.34, -0.52, 0.66, '#5ff4ff', 0)];
  for (const z of [0.7, -0.7]) { const f = flare(2.2, 0.6, z, 0.9, '#fff0cf', 0.75); f.rotation.y = Math.PI / 2; }   // Scheinwerfer von vorn
  let roll = 0, pitch = 0, dreh = 0, v0 = 0, glanz = 0;
  return {
    auto: k.auto, spiegel: sp.auto, farbe: lack.color,
    // 0 = staubig (Start), 1 = nach der Waschstraße
    setGlanz(g) { glanz = g; lack.roughness = 0.62 - 0.44 * g; lack.envMapIntensity = 0.5 + 1.5 * g; },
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
      const fc = STUFE[stufe] ?? STUFE[0]; unter.material.color.set(fc); unter.material.opacity += ((stufe ? 0.95 : c.boost > 0 ? 0.8 : 0.32) - unter.material.opacity) * f;
    },
  };
}
export const STUFE = ['#35f2ff', '#35f2ff', '#ff4fb8', '#ffffff'];
export function baueGeist(G) {
  const m = new MeshBasicMaterial({ color: '#ff5fc0', transparent: true, opacity: 0.2, depthWrite: false, blending: AdditiveBlending });
  const mats = { paint: m, dark: m, glass: m, front: new MeshBasicMaterial({ color: '#ffd9ef', transparent: true, opacity: 0.8 }), rear: new MeshBasicMaterial({ color: '#ff5fc0', transparent: true, opacity: 0.9 }) };
  const k = karosse(G, mats, { felge: m, reifen: m }); k.auto.traverse((o) => { o.renderOrder = 6; });
  return { auto: k.auto, setz(g) { k.auto.position.set(g.x * U, 0, g.y * U); k.auto.rotation.y = -g.th; }, blende(a) { m.opacity = 0.2 * a; mats.front.opacity = 0.8 * a; mats.rear.opacity = 0.9 * a; k.auto.visible = a > 0.02; } };
}
