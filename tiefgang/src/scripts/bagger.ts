// Bagger aus Code: Raupenfahrwerk, Oberwagen, Ausleger, Stiel, Löffel. Der Löffel bekommt ein Ziel, alle Gelenke und Zylinder folgen daraus.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';

export type V2 = [number, number];
const LB = 3.65, LS = 1.95, LK = 1.08;           // Ausleger, Stiel, Löffel (Drehpunkt bis Zahnspitze)
export const FUSS: V2 = [0.42, 1.38];            // Auslegerfuß im Oberwagen
const ZB = 0.2;                                  // Auslegerebene, rechts neben der Kabine

/** Umriss von Löffel und Ladung für die Luft zum Arm */
const RAND: V2[] = [[-0.1, 0.3], [0.12, 0.46], [0.42, 0.52], [0.7, 0.45], [0.9, 0.27], [1.0, 0.03], [1.16, -0.01], [0.62, -0.05], [0.3, -0.18], [0.46, -0.24], [0.66, -0.18]];

export type Haltung = { th: number; r: number; y: number; ph: number };

export class Teil {
  geos = new Map<THREE.Material, THREE.BufferGeometry[]>();
  add(m: THREE.Material, g: THREE.BufferGeometry, x = 0, y = 0, z = 0) {
    const n = g.index ? g.toNonIndexed() : g;
    for (const k of Object.keys(n.attributes)) if (k !== 'position' && k !== 'normal') n.deleteAttribute(k);
    n.translate(x, y, z);
    (this.geos.get(m) ?? this.geos.set(m, []).get(m)!).push(n);
    return this;
  }
  box(m: THREE.Material, w: number, h: number, d: number, x: number, y: number, z: number, r = 0.03) { return this.add(m, new RoundedBoxGeometry(w, h, d, Math.min(w, h, d) < 0.07 ? 1 : 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), x, y, z); }
  zyl(m: THREE.Material, r: number, l: number, x: number, y: number, z: number, achse: 'x' | 'y' | 'z' = 'z', r2 = r, n = 24) {
    const g = new THREE.CylinderGeometry(r2, r, l, n);
    if (achse === 'z') g.rotateX(Math.PI / 2); if (achse === 'x') g.rotateZ(Math.PI / 2);
    return this.add(m, g, x, y, z);
  }
  ext(m: THREE.Material, pts: V2[], b: number, z: number, bev = 0.02) {
    const s = new THREE.Shape(pts.map((p) => new THREE.Vector2(...p)));
    const g = new THREE.ExtrudeGeometry(s, { depth: b - 2 * bev, bevelEnabled: bev > 0, bevelSize: bev, bevelThickness: bev, bevelSegments: bev > 0.015 ? 2 : 1, curveSegments: 8 });
    return this.add(m, bev > 0 ? toCreasedNormals(g, 0.75) : g, 0, 0, z - b / 2 + bev);
  }
  /** Haut über Querschnitte: ringe[i] = Punkte eines Schnitts; spiegelt auf Wunsch die z-Seite */
  haut(m: THREE.Material, ringe: [number, number, number][][], spiegeln = false) {
    for (const s of spiegeln ? [1, -1] : [1]) {
      const n = ringe[0].length, p: number[] = [], ix: number[] = []; for (const r of ringe) for (const q of r) p.push(q[0], q[1], q[2] * s);
      for (let i = 0; i < ringe.length - 1; i++) for (let k = 0; k < n - 1; k++) { const a = i * n + k, b = a + 1, c = a + n, d = c + 1; if (s > 0) ix.push(a, c, b, b, c, d); else ix.push(a, b, c, b, d, c); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals();
      if (spiegeln) { const nn = g.attributes.normal, pp = g.attributes.position; for (let i = 0; i < pp.count; i++) if (Math.abs(pp.getZ(i)) < 1e-4) { const x = nn.getX(i), y = nn.getY(i), l = Math.hypot(x, y) || 1; nn.setXYZ(i, x / l, y / l, 0); } }
      this.add(m, g);
    }
    return this;
  }
  rohr(m: THREE.Material, pts: [number, number, number][], r: number) {
    return this.add(m, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p))), 24, r, 6));
  }
  bau(ziel: THREE.Object3D, schatten = true) {
    for (const [m, g] of this.geos) { const o = new THREE.Mesh(mergeGeometries(g)!, m); o.castShadow = schatten && !m.transparent; o.receiveShadow = !m.transparent; ziel.add(o); }
  }
}

export class Bagger {
  wurzel = new THREE.Group();
  ober = new THREE.Group();
  private ausleger = new THREE.Group();
  private stiel = new THREE.Group();
  private loeffel = new THREE.Group();
  private ladung: THREE.Mesh;
  kurs = 0;
  private wippe = new THREE.Group();
  private koppel = new THREE.Group();
  private zyl: { fass: THREE.Object3D; stange: THREE.Object3D; l: number }[] = [];
  private schuhe: THREE.InstancedMesh;
  private weg = [0, 0];
  fuell = 0;
  spitze = new THREE.Vector3();
  h: Haltung = { th: 0.6, r: 4.6, y: 1.8, ph: -3.2 };
  /** bequeme Ruhehaltung, Löffel eingerollt vor der Maschine */
  ruhe(th = this.kurs): Haltung { return { th, r: 2.7 * this.s, y: 1.0 * this.s, ph: -3.1 }; }

  /** s = Größe (1 = etwa 10 t), breite = Löffelbreite in m */
  constructor(erde: THREE.Material, public s = 1, public breite = 0.78) {
    breite /= s; this.wurzel.scale.setScalar(s);
    const S = (c: number, r: number, me = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: me });
    const lack = new THREE.MeshPhysicalMaterial({ color: 0xe79a00, roughness: 0.4, clearcoat: 0.5, clearcoatRoughness: 0.25 });
    const dunkel = S(0x23262a, 0.55, 0.2), gummi = S(0x17181a, 0.85), stahl = S(0x6d6f70, 0.45, 0.75), blank = S(0xd9dcdf, 0.18, 1), rahmen = S(0x15171a, 0.4, 0.3);
    const hell = S(0xf4f3ee, 0.4), rot = new THREE.MeshStandardMaterial({ color: 0xff6a00, emissive: 0xff4a00, emissiveIntensity: 0.5, roughness: 0.3 });
    const glas = new THREE.MeshStandardMaterial({ color: 0x1d2b30, roughness: 0.04, metalness: 0.4, transparent: true, opacity: 0.42, depthWrite: false });

    // Fahrwerk
    const f = new Teil();
    for (const s of [-1, 1]) {
      const z = s * 0.9;
      f.box(dunkel, 2.15, 0.3, 0.3, 0, 0.34, z, 0.05);
      for (const x of [-1.18, 1.18]) f.zyl(stahl, 0.26, 0.2, x, 0.34, z).zyl(dunkel, 0.1, 0.36, x, 0.34, z);
      for (let k = -3; k <= 3; k++) f.zyl(stahl, 0.095, 0.3, k * 0.3, 0.155, z);
      for (const x of [-0.45, 0.45]) f.zyl(stahl, 0.07, 0.3, x, 0.56, z);
    }
    f.box(dunkel, 1.3, 0.26, 1.5, 0, 0.46, 0, 0.05).zyl(dunkel, 0.62, 0.3, 0, 0.72, 0, 'y', 0.58, 40);
    // Räumschild
    f.ext(lack, [[1.62, 0.1], [1.68, 0.1], [1.63, 0.3], [1.68, 0.52], [1.61, 0.52], [1.56, 0.3]], 2.2, 0, 0.006);
    f.box(dunkel, 0.8, 0.1, 0.14, 1.2, 0.3, 0.45).box(dunkel, 0.8, 0.1, 0.14, 1.2, 0.3, -0.45);
    for (const s of [-1, 1]) f.box(lack, 0.5, 0.05, 0.02, 0, 0.42, s * 1.055, 0.006).box(stahl, 0.16, 0.1, 0.32, 0.78, 0.5, s * 0.9, 0.02).box(stahl, 0.16, 0.1, 0.32, -0.78, 0.5, s * 0.9, 0.02);
    f.box(stahl, 0.035, 0.05, 2.2, 1.665, 0.09, 0, 0.004); // Schürfleiste, blank gescheuert
    f.bau(this.wurzel);
    const sg = new Teil().add(gummi, new THREE.BoxGeometry(0.135, 0.045, 0.44)).add(gummi, new THREE.BoxGeometry(0.03, 0.05, 0.44), 0, 0.03, 0);
    this.schuhe = new THREE.InstancedMesh(mergeGeometries([...sg.geos.values()][0])!, gummi, 88);
    this.schuhe.castShadow = this.schuhe.receiveShadow = true; this.schuhe.frustumCulled = false;
    this.wurzel.add(this.schuhe);

    // Oberwagen
    const o = new Teil();
    o.box(dunkel, 2.75, 0.16, 2.02, -0.12, 0.96, 0, 0.05);
    o.box(lack, 1.35, 0.78, 1.96, -0.82, 1.42, 0, 0.13);                                   // Motorhaube
    const gk: V2[] = []; for (let k = 0; k <= 10; k++) { const a = Math.PI / 2 + (k / 10) * Math.PI; gk.push([-1.36 + Math.cos(a) * 0.36, Math.sin(a) * 0.98]); }
    const gg = new THREE.ExtrudeGeometry(new THREE.Shape([[-1.2, 0.98] as V2, ...gk, [-1.2, -0.98] as V2].map((p) => new THREE.Vector2(...p))), { depth: 0.62, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.04, bevelSegments: 3 });
    gg.rotateX(-Math.PI / 2); o.add(dunkel, gg, 0, 1.02, 0);                                // Gegengewicht
    o.box(lack, 1.05, 0.62, 0.72, 0.5, 1.33, 0.66, 0.1);                                   // Tank rechts vorn
    o.box(dunkel, 0.5, 0.02, 0.5, 0.55, 1.65, 0.66, 0.005);
    for (let k = 0; k < 7; k++) { o.box(rahmen, 0.62, 0.032, 0.02, -0.72, 1.2 + k * 0.062, 0.985, 0.004); o.box(rahmen, 0.62, 0.032, 0.02, -0.72, 1.2 + k * 0.062, -0.985, 0.004); }
    o.zyl(dunkel, 0.05, 0.4, -1.0, 1.95, 0.55, 'y').zyl(blank, 0.056, 0.1, -1.0, 2.17, 0.55, 'y');
    o.box(hell, 1.36, 0.05, 1.975, -0.8, 1.6, 0, 0.01);                                    // Zierstreifen
    // Warnstreifen am Gegengewicht, Hauben-Fugen, Griffe, Leuchten, Trittstufen
    const warn = [S(0xe8e4d8, 0.5), S(0xc9241a, 0.45)]; for (let k = -4; k <= 4; k++) { const a = Math.PI + k * 0.13, x = -1.37 + Math.cos(a) * 0.4, z = -Math.sin(a) * 1.0; const g = new RoundedBoxGeometry(0.012, 0.15, 0.115, 1, 0.003); g.rotateX(0.0); g.rotateY(-(Math.PI - Math.atan2(Math.sin(a) / 0.4, Math.cos(a)))); if (Math.abs(k) > 1) o.add(warn[Math.abs(k) % 2], g, x - 0.004, 1.2, z); }
    for (const z of [-0.985, 0.985]) { o.box(rahmen, 0.012, 0.62, 0.012, -0.3, 1.4, z, 0.002).box(rahmen, 0.14, 0.03, 0.03, -0.42, 1.56, z * 1.01, 0.008); }
    o.box(rahmen, 0.9, 0.012, 0.012, -0.85, 1.812, 0.45, 0.003).box(rahmen, 0.9, 0.012, 0.012, -0.85, 1.812, -0.3, 0.003).box(dunkel, 0.34, 0.03, 0.5, -1.05, 1.82, -0.05, 0.01); for (let k = 0; k < 5; k++) o.box(rahmen, 0.3, 0.012, 0.03, -1.05, 1.838, -0.22 + k * 0.085, 0.003);
    for (const z of [0.42, 0.9]) o.zyl(hell, 0.055, 0.05, 1.04, 1.5, z, 'x').zyl(dunkel, 0.065, 0.05, 1.02, 1.5, z, 'x');
    o.box(dunkel, 0.4, 0.05, 0.16, 0.45, 0.86, -1.02, 0.01).box(stahl, 0.36, 0.015, 0.1, 0.45, 0.89, -1.03, 0.004);
    o.rohr(dunkel, [[1.0, 1.9, -1.0], [1.12, 1.98, -1.1], [1.14, 2.02, -1.16]], 0.014).box(dunkel, 0.05, 0.26, 0.16, 1.14, 2.1, -1.18, 0.02).box(blank, 0.012, 0.22, 0.13, 1.11, 2.1, -1.18, 0.005);
    o.zyl(dunkel, 0.05, 0.03, 0.62, 1.66, 0.8, 'y');
    // Fußlager Ausleger
    for (const s of [-1, 1]) o.ext(dunkel, [[0.1, 1.0], [0.72, 1.0], [0.55, 1.5], [0.32, 1.5]], 0.07, ZB + s * 0.21, 0.008);
    // Handlauf
    o.rohr(dunkel, [[0.95, 1.6, 0.96], [0.95, 2.0, 0.96], [0.5, 2.05, 0.96], [0.1, 2.0, 0.96], [0.1, 1.6, 0.96]], 0.018);
    // Kabine
    const kz = -0.55, kb = 0.88, x0 = -0.12, x1 = 1.12, y0 = 1.04, y1 = 2.62;
    o.box(lack, x1 - x0, 0.42, kb, (x0 + x1) / 2, y0 + 0.2, kz, 0.06);
    const pf = (x: number, z: number, xt = x) => o.rohr(rahmen, [[x, y0 + 0.35, z], [(x + xt) / 2, (y0 + y1) / 2, z], [xt, y1 - 0.02, z]], 0.035);
    for (const s of [-1, 1]) { const z = kz + s * (kb / 2 - 0.04); pf(x1 - 0.04, z, x1 - 0.2); pf(x0 + 0.06, z); pf(0.42, z); o.rohr(rahmen, [[x0 + 0.06, y1 - 0.04, z], [0.4, y1 - 0.02, z], [x1 - 0.2, y1 - 0.04, z]], 0.035); o.box(glas, 0.98, 1.1, 0.012, 0.43, 2.0, z, 0.004); }
    const fs = new RoundedBoxGeometry(0.012, 1.14, kb - 0.12, 2, 0.005); fs.rotateZ(0.13); o.add(glas, fs, x1 - 0.1, 2.0, kz);
    o.box(glas, 0.012, 1.0, kb - 0.12, x0 + 0.06, 2.0, kz, 0.005);
    o.box(lack, 1.16, 0.09, kb + 0.04, 0.42, y1 + 0.02, kz, 0.04).box(dunkel, 0.2, 0.02, kb, 1.02, y1 + 0.0, kz, 0.008).box(rahmen, 0.02, 0.02, 0.5, 1.04, 1.62, kz, 0.004).rohr(rahmen, [[1.03, 1.55, kz + 0.1], [0.98, 1.9, kz + 0.02], [0.95, 2.15, kz - 0.1]], 0.01);
    o.zyl(dunkel, 0.06, 0.05, 0.1, y1 + 0.08, kz, 'y').zyl(rot, 0.05, 0.1, 0.1, y1 + 0.14, kz, 'y', 0.042);
    for (const s of [-0.28, 0.28]) o.box(hell, 0.05, 0.08, 0.14, 1.0, y1 + 0.09, kz + s, 0.015);
    // Fahrer
    const jacke = S(0xff5a10, 0.8), haut = S(0xb98262, 0.7), hose = S(0x26313d, 0.9);
    o.box(gummi, 0.5, 0.12, 0.5, 0.2, 1.52, kz, 0.05).box(gummi, 0.12, 0.7, 0.46, -0.02, 1.85, kz, 0.05);
    o.box(jacke, 0.26, 0.5, 0.42, 0.14, 1.86, kz, 0.1).box(hell, 0.27, 0.045, 0.43, 0.14, 1.8, kz, 0.02).box(hose, 0.46, 0.15, 0.36, 0.38, 1.62, kz, 0.06);
    o.add(haut, new THREE.SphereGeometry(0.115, 20, 14), 0.18, 2.24, kz).add(hell, new THREE.SphereGeometry(0.145, 24, 12, 0, 6.3, 0, 1.6), 0.17, 2.27, kz).zyl(hell, 0.17, 0.015, 0.2, 2.275, kz, 'y');
    for (const s of [-1, 1]) o.rohr(jacke, [[0.16, 2.02, kz + s * 0.22], [0.36, 1.84, kz + s * 0.29], [0.6, 1.82, kz + s * 0.24]], 0.05).rohr(dunkel, [[0.62, 1.5, kz + s * 0.24], [0.62, 1.7, kz + s * 0.24], [0.6, 1.88, kz + s * 0.24]], 0.02);
    o.bau(this.ober);
    this.ober.rotation.order = 'YXZ'; this.wurzel.add(this.ober);

    // Ausleger (Bananenform)
    const mitte = (t: number): V2 => [t * LB, 0.62 * Math.sin(Math.PI * Math.pow(t, 0.82))];
    const dick = (t: number) => 0.17 + 0.13 * Math.sin(Math.PI * Math.min(1, t * 1.05)) - 0.045 * t;
    const oben: V2[] = [], unten: V2[] = [];
    for (let k = 0; k <= 22; k++) { const t = k / 22, a = mitte(Math.max(0, t - 0.01)), b = mitte(Math.min(1, t + 0.01)), l = Math.hypot(b[0] - a[0], b[1] - a[1]), n: V2 = [-(b[1] - a[1]) / l, (b[0] - a[0]) / l], m = mitte(t), d = dick(t); oben.push([m[0] + n[0] * d, m[1] + n[1] * d]); unten.push([m[0] - n[0] * d, m[1] - n[1] * d]); }
    const a = new Teil().ext(lack, [...unten, ...oben.reverse()], 0.3, 0, 0.022);
    a.zyl(dunkel, 0.13, 0.42, 0, 0, 0).zyl(stahl, 0.07, 0.46, 0, 0, 0).zyl(dunkel, 0.11, 0.4, LB, 0, 0).zyl(stahl, 0.06, 0.46, LB, 0, 0);
    const am = mitte(0.44); a.zyl(stahl, 0.055, 0.56, am[0], am[1] - 0.1, 0);
    a.box(dunkel, 0.09, 0.1, 0.14, am[0] - 0.28, am[1] + 0.02, 0.21, 0.02).box(hell, 0.012, 0.075, 0.11, am[0] - 0.232, am[1] + 0.02, 0.21, 0.01); // Arbeitsscheinwerfer
    const st = mitte(0.4); a.box(dunkel, 0.24, 0.22, 0.12, st[0], st[1] + 0.34, 0, 0.03);
    for (const s of [-0.04, 0.04]) a.rohr(gummi, [[0.1, 0.24, s], [0.7, 0.78, s], [st[0] - 0.1, st[1] + 0.37, s]], 0.02);
    for (const s of [-1, 1]) a.rohr(gummi, [[0.2, 0.1, s * 0.17], [1.2, 0.62, s * 0.17], [2.4, 0.62, s * 0.17], [3.4, 0.2, s * 0.17]], 0.016);
    a.bau(this.ausleger); this.ausleger.name = 'arm'; this.stiel.name = 'stiel'; this.ober.name = 'ober'; this.wippe.name = this.koppel.name = 'gelenk'; this.ausleger.position.set(FUSS[0], FUSS[1], ZB); this.ober.add(this.ausleger);

    // Stiel
    const sl = new Teil().ext(lack, [[-0.56, -0.1], [-0.1, -0.23], [0.4, -0.17], [LS - 0.1, -0.1], [LS + 0.05, 0], [LS - 0.1, 0.1], [0.5, 0.21], [0.05, 0.27], [-0.56, 0.08]], 0.24, 0, 0.018);
    sl.zyl(stahl, 0.055, 0.36, LS, 0, 0).zyl(dunkel, 0.09, 0.3, LS, 0, 0).zyl(stahl, 0.05, 0.34, -0.48, 0, 0).box(dunkel, 0.2, 0.16, 0.1, 0.22, 0.28, 0, 0.02).zyl(stahl, 0.04, 0.4, LS - 0.4, 0.02, 0);
    sl.bau(this.stiel); this.ausleger.add(this.stiel); this.stiel.position.set(LB, 0, 0);

    // Löffel: x zur Zahnspitze, y zum Rücken
    const prof: V2[] = [[-0.12, 0.05], [-0.1, 0.3], [0.12, 0.46], [0.42, 0.52], [0.7, 0.45], [0.9, 0.27], [1.0, 0.03]];
    const B = breite, lf = new Teil();
    const seite: V2[] = [...prof, [0.62, -0.05], [0.1, -0.12]];
    for (const z of [-1, 1]) lf.ext(dunkel, seite, 0.035, z * (B / 2 - 0.018), 0.004);
    const innen = prof.map(([x, y]) => [0.4 + (x - 0.4) * 0.93, y * 0.93 - 0.002] as V2).reverse();
    lf.ext(dunkel, [...prof, ...innen], B - 0.02, 0, 0);
    const zn = Math.max(3, Math.round(B / 0.2)); for (let k = 0; k < zn; k++) lf.ext(stahl, [[0.93, 0.07], [1.02, 0.06], [1.16, -0.01], [1.02, -0.03], [0.93, -0.01]], 0.085, (k / (zn - 1) - 0.5) * (B - 0.16), 0.008);
    for (const z of [-0.13, 0.13]) lf.ext(dunkel, [[-0.1, -0.08], [0.12, -0.08], [0.2, 0.4], [-0.06, 0.36], [-0.14, 0.2]], 0.045, z, 0.006);
    lf.zyl(stahl, 0.05, 0.36, 0, 0, 0).zyl(stahl, 0.04, 0.36, -0.04, 0.27, 0);
    this.loeffel.name = 'loeffel'; lf.bau(this.loeffel); this.stiel.add(this.loeffel); this.loeffel.position.set(LS, 0, 0);
    const lg = new THREE.SphereGeometry(1, 28, 18), lp = lg.attributes.position;
    for (let i = 0; i < lp.count; i++) { const x = lp.getX(i), y = lp.getY(i), z = lp.getZ(i), n = 1 + 0.09 * Math.sin(x * 9 + z * 7) * Math.sin(y * 8 + z * 11); lp.setXYZ(i, x * 0.43 * n, y * 0.3 * n, Math.sign(z) * Math.pow(Math.abs(z), 0.6) * B * 0.44); }
    lg.computeVertexNormals();
    this.ladung = new THREE.Mesh(lg, erde); this.ladung.position.set(0.46, 0.06, 0); this.ladung.castShadow = true; this.loeffel.add(this.ladung);

    // Umlenkung
    const wi = new Teil(), ko = new Teil();
    for (const z of [-0.16, 0.16]) { wi.box(dunkel, 0.44, 0.09, 0.03, 0.19, 0, z, 0.02); ko.box(dunkel, 0.46, 0.09, 0.03, 0.2, 0, z * 0.8, 0.02); }
    wi.bau(this.wippe); ko.bau(this.koppel); this.stiel.add(this.wippe, this.koppel);

    // Zylinder: 0/1 Ausleger, 2 Stiel, 3 Löffel
    const neu = (r: number, l: number) => {
      const fass = new THREE.Group(), stange = new THREE.Group();
      new Teil().zyl(dunkel, r, l, l / 2, 0, 0, 'x').zyl(stahl, r * 1.12, 0.07, l, 0, 0, 'x').bau(fass);
      new Teil().zyl(blank, r * 0.52, l, -l / 2, 0, 0, 'x').zyl(stahl, r * 0.9, 0.1, 0, 0, 0).bau(stange);
      this.zyl.push({ fass, stange, l }); return [fass, stange];
    };
    this.ober.add(...neu(0.075, 1.15), ...neu(0.075, 1.15));
    this.ausleger.add(...neu(0.075, 1.3));
    this.stiel.add(...neu(0.06, 0.8));
    this.fahren(0); this.setze(this.h);
  }

  private zylinder(k: number, a: V2, b: V2, z: number) {
    const { fass, stange } = this.zyl[k], w = Math.atan2(b[1] - a[1], b[0] - a[0]);
    fass.position.set(a[0], a[1], z); stange.position.set(b[0], b[1], z); fass.rotation.z = stange.rotation.z = w;
  }

  /** Maschine hinstellen; die Ketten laufen den Weg mit */
  stelle(x: number, z: number, kurs = this.kurs, y = 0) {
    const p = this.wurzel.position, d = (x - p.x) * Math.cos(kurs) + (z - p.z) * Math.sin(kurs);
    p.set(x, y, z); this.wurzel.rotation.y = -kurs; const dk = Math.atan2(Math.sin(kurs - this.kurs), Math.cos(kurs - this.kurs)) * 0.9; if (Math.abs(d) < 1) this.fahren(d / this.s + dk, d / this.s - dk); this.tempo = Math.abs(d) < 1 ? d : 0; this.kurs = kurs; this.setze(this.h);
  }
  private tempo = 0; private v0 = 0; private th0 = 0; private vt0 = 0; private fed = { x: 0, vx: 0, z: 0, vz: 0 };
  /** Trägheit: beim Anfahren, Bremsen und Schwenken nickt und wankt der Oberwagen ein wenig nach */
  schwinge(dt: number) {
    if (dt < 1e-3) return; // Handys liefern auch Nullschritte: 0 / 0 = NaN ließ den Oberwagen für immer verschwinden
    const v = this.tempo / dt, vt = Math.atan2(Math.sin(this.h.th - this.th0), Math.cos(this.h.th - this.th0)) / dt, k = Math.cos(this.h.th - this.kurs), c = (n: number, m: number) => THREE.MathUtils.clamp(n, -m, m), F = this.fed;
    const az = c(((v - this.v0) / dt) * 0.0009 * k, 0.02), ax = c(((vt - this.vt0) / dt) * 0.0008, 0.016); this.v0 = v; this.vt0 = vt; this.th0 = this.h.th; this.tempo = 0;
    F.vz += ((az - F.z) * 170 - F.vz * 11) * dt; F.z += F.vz * dt; F.vx += ((ax - F.x) * 170 - F.vx * 11) * dt; F.x += F.vx * dt; this.ober.rotation.z = c(F.z, 0.02); this.ober.rotation.x = c(F.x, 0.02);
  }
  private fahren(links: number, rechts = links) {
    this.weg[0] += links; this.weg[1] += rechts;
    const n = 44, r = 0.315, l = 1.18, um = 4 * l + 2 * Math.PI * r, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
    for (let s = 0; s < 2; s++) for (let k = 0; k < n; k++) {
      let u = (((k / n) * um + this.weg[s]) % um + um) % um, x: number, y: number, w: number;
      if (u < 2 * l) { x = l - u; y = 0.34 - r; w = Math.PI; }
      else if ((u -= 2 * l) < Math.PI * r) { const a = u / r; x = -l - Math.sin(a) * r; y = 0.34 - Math.cos(a) * r; w = Math.PI - a; }
      else if ((u -= Math.PI * r) < 2 * l) { x = -l + u; y = 0.34 + r - 0.02 * Math.sin((u / (2 * l)) * Math.PI); w = 0; }
      else { const a = (u - 2 * l) / r; x = l + Math.sin(a) * r; y = 0.34 + Math.cos(a) * r; w = -a; }
      m.compose(new THREE.Vector3(x, y + 0.01, s ? 0.9 : -0.9), q.setFromEuler(e.set(0, 0, w)), new THREE.Vector3(1, 1, 1));
      this.schuhe.setMatrixAt(s * n + k, m);
    }
    this.schuhe.instanceMatrix.needsUpdate = true;
  }

  /** Ausladung einer Haltung in m vom Drehkranz: Löffel samt Rücken und Gelenk zwischen Ausleger und Stiel */
  ausladung(h: Haltung) {
    const c = Math.cos(h.ph), n = Math.sin(h.ph), p = h.r / this.s - LK * c, q = p - FUSS[0], y = (h.y - this.wurzel.position.y) / this.s - LK * n - FUSS[1], dd = Math.hypot(q, y), d = THREE.MathUtils.clamp(dd, 1.9, LB + LS - 0.03), al = Math.atan2(y, q) + Math.acos((LB * LB + d * d - LS * LS) / (2 * LB * d));
    const pp = FUSS[0] + (q / dd) * d; let u = pp + 0.16; for (const [a, b] of [[0.12, 0.46], [0.42, 0.52], [0.7, 0.45], [1.0, 0.27], [1.16, 0]]) u = Math.max(u, pp + a * c - b * n);
    const bx = Math.cos(al) * LB, be = Math.atan2((y / dd) * d - Math.sin(al) * LB, (q / dd) * d - bx); // Stielende ragt hinter dem Gelenk heraus
    return { unten: u * this.s, gelenk: (FUSS[0] + Math.max(bx + 0.3, bx - 0.6 * Math.cos(be) + 0.28 * Math.abs(Math.sin(be)))) * this.s };
  }

  /** Luft in m zwischen Löffel (samt Ladung) und Ausleger oder Stiel in dieser Haltung; negativ = steckt drin */
  luft(h: Haltung) {
    const px = h.r / this.s - LK * Math.cos(h.ph) - FUSS[0], py = (h.y - this.wurzel.position.y) / this.s - LK * Math.sin(h.ph) - FUSS[1], dd = Math.hypot(px, py), d = THREE.MathUtils.clamp(dd, 1.9, LB + LS - 0.03);
    const al = Math.atan2(py, px) + Math.acos((LB * LB + d * d - LS * LS) / (2 * LB * d)), Qx = (px / dd) * d, Qy = (py / dd) * d, be = Math.atan2(Qy - Math.sin(al) * LB, Qx - Math.cos(al) * LB);
    const c = Math.cos(h.ph), n = Math.sin(h.ph), ca = Math.cos(al), sa = Math.sin(al), cb = Math.cos(be), sb = Math.sin(be); let m = 9;
    for (const [x, y] of RAND) {
      const X = Qx + x * c - y * n, Y = Qy + x * n + y * c, u = X * ca + Y * sa, v = -X * sa + Y * ca, t = u / LB;
      if (t > 0 && t < 1) m = Math.min(m, Math.abs(v - 0.62 * Math.sin(Math.PI * Math.pow(t, 0.82))) - (0.17 + 0.13 * Math.sin(Math.PI * Math.min(1, t * 1.05)) - 0.045 * t));
      if (Math.hypot(x, y) > 0.5) { const sx = (X - ca * LB) * cb + (Y - sa * LB) * sb, sy = -(X - ca * LB) * sb + (Y - sa * LB) * cb; if (sx > -0.56 && sx < LS) m = Math.min(m, Math.abs(sy) - 0.2); }
    }
    return m * this.s;
  }

  /** th Schwenkwinkel, r/y Zahnspitze in der Auslegerebene (vom Drehkranz, Höhe über Rasen), ph Richtung des Löffels */
  setze(h: Haltung) {
    this.h = h; const R0 = h.r / this.s, Y0 = (h.y - this.wurzel.position.y) / this.s;
    const qx = R0 - LK * Math.cos(h.ph) - FUSS[0], qy = Y0 - LK * Math.sin(h.ph) - FUSS[1];
    const dd = Math.hypot(qx, qy), d = THREE.MathUtils.clamp(dd, 1.9, LB + LS - 0.03);
    const al = Math.atan2(qy, qx) + Math.acos((LB * LB + d * d - LS * LS) / (2 * LB * d));
    const bx = Math.cos(al) * LB, by = Math.sin(al) * LB, Qx = (qx / dd) * d, Qy = (qy / dd) * d, be = Math.atan2(Qy - by, Qx - bx);
    // seitlicher Versatz der Auslegerebene ausgleichen
    this.ober.rotation.y = -(h.th - this.kurs - Math.asin(THREE.MathUtils.clamp(ZB / Math.max(R0, 1), -1, 1)));
    this.ausleger.rotation.z = al; this.stiel.rotation.z = be - al; this.loeffel.rotation.z = h.ph - be;
    const c = Math.cos(al), s = Math.sin(al), im = (x: number, y: number): V2 => [FUSS[0] + x * c - y * s, FUSS[1] + x * s + y * c];
    const m = im(0.44 * LB, 0.62 * Math.sin(Math.PI * Math.pow(0.44, 0.82)) - 0.1);
    this.zylinder(0, [0.86, 1.06], m, ZB - 0.23); this.zylinder(1, [0.86, 1.06], m, ZB + 0.23);
    const g = be - al, tx = LB - 0.48 * Math.cos(g), ty = -0.48 * Math.sin(g);
    this.zylinder(2, [0.4 * LB, 0.62 * Math.sin(Math.PI * Math.pow(0.4, 0.82)) + 0.36], [tx, ty], 0);
    // Umlenkhebel: Schnitt zweier Kreise
    const R: V2 = [LS - 0.4, 0.02], k = h.ph - be, lx = LS - 0.04 * Math.cos(k) - 0.27 * Math.sin(k), ly = -0.04 * Math.sin(k) + 0.27 * Math.cos(k);
    const ex = lx - R[0], ey = ly - R[1], e = THREE.MathUtils.clamp(Math.hypot(ex, ey), 0.06, 0.77), A = (0.38 * 0.38 - 0.4 * 0.4 + e * e) / (2 * e), H = Math.sqrt(Math.max(0, 0.38 * 0.38 - A * A));
    const ux = ex / e, uy = ey / e, K: V2 = [R[0] + ux * A - uy * H, R[1] + uy * A + ux * H];
    this.wippe.position.set(R[0], R[1], 0); this.wippe.rotation.z = Math.atan2(K[1] - R[1], K[0] - R[0]);
    this.koppel.position.set(K[0], K[1], 0); this.koppel.rotation.z = Math.atan2(ly - K[1], lx - K[0]);
    this.zylinder(3, [0.22, 0.32], K, 0);
    this.ladung.visible = this.fuell > 0.03; this.ladung.scale.set(0.75 + this.fuell * 0.25, this.fuell, 0.98);
    const p = this.wurzel.position;
    this.spitze.set(p.x + Math.cos(h.th) * h.r, h.y, p.z + Math.sin(h.th) * h.r);
  }
}
