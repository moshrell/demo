// Fuhrpark aus Code: Kipper, Fahrmischer, Tandemwalze, Rüttelplatte, Arbeiter, Auto. Vorne ist überall +x, Räder stehen auf y = 0.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Teil, type V2 } from './bagger';
import { X0, X1 } from './boden';

// Was von der Straße kommt, wird an der Kante des Modells abgeschnitten
const kante = [new THREE.Plane(new THREE.Vector3(1, 0, 0), -X0), new THREE.Plane(new THREE.Vector3(-1, 0, 0), X1)];
const S = (color: number, roughness: number, metalness = 0, extra: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra });
const mat = {
  weiss: S(0xf1efe9, 0.38), gelb: S(0xe79a00, 0.42), dunkel: S(0x23262a, 0.55, 0.2), gummi: S(0x17181a, 0.85), stahl: S(0x777a7c, 0.42, 0.75), blank: S(0xc9cdd0, 0.24, 0.95),
  blau: S(0x20405e, 0.36, 0.25), beton: S(0xb9b7b0, 0.55), glas: S(0x18242a, 0.06, 0.5), licht: S(0xfff2d0, 0.3, 0, { emissive: 0xffe2a8, emissiveIntensity: 0.6 }), rot: S(0xb3140c, 0.35, 0, { emissive: 0x7a0a04, emissiveIntensity: 0.5 }),
  orange: S(0xff5a10, 0.8), hose: S(0x26313d, 0.9), haut: S(0xb98262, 0.7), helm: S(0xf4f3ee, 0.35), reflex: S(0xe8ecd8, 0.4), lade: S(0xd8562a, 0.5),
};
const kanteMat = new Map<THREE.Material, THREE.Material>();
export const geschnitten = (g: THREE.Object3D) => g.traverse((o) => {
  const m = o as THREE.Mesh; if (!m.isMesh) return; const a = m.material as THREE.Material;
  if (!kanteMat.has(a)) { const c = a.clone(); c.clippingPlanes = kante; c.clipShadows = true; kanteMat.set(a, c); kanteMat.set(c, c); }
  m.material = kanteMat.get(a)!;
});

class Fahrzeug {
  g = new THREE.Group();
  protected raeder: THREE.Object3D[] = [];
  protected rad = 0.4;
  x = 0; z = 0; k = 0;
  stelle(x: number, z: number, k: number, y = 0, nick = 0) {
    const d = (x - this.x) * Math.cos(k) + (z - this.z) * Math.sin(k);
    if (Math.abs(d) < 1) for (const r of this.raeder) r.rotation.z -= d / (this.rad * this.g.scale.x);
    this.x = x; this.z = z; this.k = k; this.g.position.set(x, y, z); this.g.rotation.set(0, -k, nick, 'YXZ');
  }
}
function rad(r: number, b: number) {
  const g = new THREE.Group(), t = new Teil();
  const pr: THREE.Vector2[] = [[r * 0.6, -b / 2], [r * 0.93, -b / 2], [r, -b * 0.36], [r, b * 0.36], [r * 0.93, b / 2], [r * 0.6, b / 2]].map(([a, c]) => new THREE.Vector2(a, c));
  t.add(mat.gummi, new THREE.LatheGeometry(pr, 32).rotateX(Math.PI / 2));
  t.zyl(mat.stahl, r * 0.6, b * 0.8, 0, 0, 0).zyl(mat.dunkel, r * 0.42, b * 0.86, 0, 0, 0).zyl(mat.stahl, r * 0.2, b * 0.98, 0, 0, 0, 'z', r * 0.2, 12);
  for (let k = 0; k < 6; k++) t.zyl(mat.blank, r * 0.05, b * 0.92, Math.cos(k * 1.047) * r * 0.32, Math.sin(k * 1.047) * r * 0.32, 0, 'z', r * 0.05, 8);
  t.bau(g); return g;
}

export class Lkw extends Fahrzeug {
  private mulde = new THREE.Group(); private klappe = new THREE.Group(); private last: THREE.Mesh | null = null;
  private trommel = new THREE.Group(); private rutsche = new THREE.Group();
  constructor(public art: 'kipper' | 'mischer', private erde: THREE.Material) {
    super(); this.rad = 0.5; const t = new Teil(), lack = mat.blau;
    for (const z of [-0.42, 0.42]) t.box(mat.dunkel, 6.0, 0.22, 0.12, -0.1, 0.86, z, 0.02);
    for (const x of [-1.9, -0.9, 2.0]) t.box(mat.dunkel, 0.16, 0.16, 1.9, x, 0.52, 0, 0.03);
    // Fahrerhaus
    const kab: V2[] = [[1.42, 0.72], [3.0, 0.72], [3.06, 1.35], [2.98, 1.62], [2.72, 2.72], [2.5, 2.82], [1.42, 2.82]];
    t.ext(lack, kab, 2.14, 0, 0.09);
    t.box(mat.dunkel, 0.3, 0.42, 2.2, 2.96, 0.68, 0, 0.08);                                   // Stoßstange
    for (let k = 0; k < 4; k++) t.box(mat.dunkel, 0.03, 0.055, 1.35, 3.14, 1.05 + k * 0.11, 0, 0.01);
    const fs = new RoundedBoxGeometry(0.03, 1.0, 1.86, 2, 0.012); fs.rotateZ(0.235); t.add(mat.glas, fs, 2.965, 2.17, 0);
    for (const s of [-1, 1]) {
      t.ext(mat.glas, [[1.78, 1.66], [2.84, 1.66], [2.66, 2.5], [1.78, 2.5]], 0.03, s * 1.085, 0.005);
      t.box(mat.dunkel, 0.02, 1.5, 0.012, 1.7, 1.7, s * 1.078, 0.004).box(mat.dunkel, 0.16, 0.03, 0.03, 1.9, 1.5, s * 1.09, 0.01);
      t.box(mat.licht, 0.04, 0.17, 0.34, 3.12, 0.72, s * 0.82, 0.02).box(mat.dunkel, 0.1, 0.42, 0.2, 2.86, 2.2, s * 1.26, 0.04).box(mat.dunkel, 0.06, 0.05, 0.2, 2.8, 2.36, s * 1.14, 0.01);
      t.box(mat.rot, 0.05, 0.12, 0.34, -3.08, 0.82, s * 0.8, 0.02);
      t.box(mat.dunkel, 0.72, 0.42, 0.5, 0.7, 0.66, s * 0.82, 0.08);                          // Tank, Kasten
      t.ext(mat.dunkel, [[-2.62, 0.98], [-2.5, 1.12], [-0.3, 1.12], [-0.18, 0.98], [-0.18, 0.92], [-0.36, 1.05], [-2.44, 1.05], [-2.62, 0.92]], 0.5, s * 0.86, 0.01);
    }
    t.bau(this.g);
    for (const x of [-1.9, -0.9]) for (const s of [-1, 1]) { const r = rad(0.5, 0.52); r.position.set(x, 0.5, s * 0.78); this.g.add(r); this.raeder.push(r); }
    for (const s of [-1, 1]) { const r = rad(0.5, 0.3); r.position.set(2.0, 0.5, s * 0.9); this.g.add(r); this.raeder.push(r); }
    if (art === 'kipper') {
      const m = new Teil(), L = 4.15, B = 2.2, H = 0.95, w = mat.lade;                         // Drehpunkt hinten unten
      m.box(mat.dunkel, L, 0.1, B, L / 2, 0.05, 0, 0.02);
      for (const s of [-1, 1]) { m.box(w, L, H, 0.07, L / 2, 0.1 + H / 2, s * (B / 2 - 0.03), 0.02).box(w, L + 0.02, 0.1, 0.14, L / 2, 0.1 + H, s * (B / 2 - 0.03), 0.03); for (let k = 0; k < 6; k++) m.box(w, 0.09, H, 0.06, 0.2 + k * 0.75, 0.1 + H / 2, s * (B / 2 + 0.02), 0.015); }
      m.box(w, 0.08, H + 0.35, B, L - 0.02, 0.1 + H / 2 + 0.17, 0, 0.02).box(w, 0.75, 0.07, B, L + 0.32, 0.45 + H, 0, 0.02);
      m.bau(this.mulde); this.mulde.position.set(-3.0, 1.02, 0); this.g.add(this.mulde);
      const kl = new Teil(); kl.box(w, 0.07, H, B - 0.1, 0, -H / 2, 0, 0.02); for (const z of [-0.7, 0, 0.7]) kl.box(w, 0.05, H, 0.1, -0.04, -H / 2, z, 0.015);
      kl.bau(this.klappe); this.klappe.position.set(0.02, 0.1 + H, 0); this.mulde.add(this.klappe);
      const lg = new THREE.SphereGeometry(1, 36, 18), p = lg.attributes.position;
      for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), q = (v: number, e: number) => Math.sign(v) * Math.abs(v) ** e, n = 1 + 0.08 * Math.sin(x * 11 + z * 6) * Math.sin(z * 9 + x * 4); p.setXYZ(i, q(x, 0.55) * (L / 2 - 0.12), Math.max(y, 0) * n, q(z, 0.55) * (B / 2 - 0.1)); }
      lg.computeVertexNormals(); this.last = new THREE.Mesh(lg, erde.clone()); this.last.castShadow = this.last.receiveShadow = true; this.last.position.set(L / 2, 0.12, 0); this.mulde.add(this.last);
      this.laden(0);
    } else {
      const b = new Teil(); b.box(mat.dunkel, 0.5, 0.7, 1.6, 0.95, 1.3, 0, 0.06).box(mat.dunkel, 0.4, 0.9, 1.3, -2.55, 1.35, 0, 0.06);
      b.ext(mat.weiss, [[-3.25, 2.95], [-2.65, 2.95], [-2.8, 2.35], [-3.1, 2.35]], 0.7, 0, 0.03); b.zyl(mat.stahl, 0.03, 1.8, -3.25, 1.9, 0.62, 'y').box(mat.stahl, 0.35, 0.03, 0.35, -3.15, 1.0, 0.62, 0.01).bau(this.g);
      const pr: V2[] = [[0.42, -1.75], [0.86, -1.35], [1.1, -0.55], [1.12, 0.3], [0.8, 1.25], [0.55, 1.75], [0.5, 1.75]];
      const dg = new Teil(); dg.add(mat.weiss, new THREE.LatheGeometry(pr.map((v) => new THREE.Vector2(...v)), 40)); dg.zyl(mat.dunkel, 0.42, 0.05, 0, -1.75, 0, 'y');
      const spi: [number, number, number][] = []; for (let k = 0; k <= 60; k++) { const u = k / 60, y = -1.2 + u * 2.7, rr = y < -0.55 ? 0.86 + ((y + 1.35) / 0.8) * 0.24 : y < 0.3 ? 1.12 : 1.12 - ((y - 0.3) / 1.45) * 0.55; spi.push([Math.cos(u * 11) * rr, y, Math.sin(u * 11) * rr]); }
      dg.add(mat.lade, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(spi.map((v) => new THREE.Vector3(...v))), 160, 0.045, 6));
      const dreh = new THREE.Group(); dg.bau(dreh); this.trommel.add(dreh); this.trommel.position.set(-0.85, 2.05, 0); this.trommel.rotation.z = Math.PI / 2 - 0.24; this.g.add(this.trommel);
      const ru = new Teil(); ru.ext(mat.stahl, [[-0.24, 0.16], [-0.2, 0], [0.2, 0], [0.24, 0.16], [0.2, 0.16], [0.17, 0.04], [-0.17, 0.04], [-0.2, 0.16]], 3.1, 1.5, 0.004); ru.bau(this.rutsche); this.rutsche.position.set(-3.0, 2.1, 0); this.g.add(this.rutsche);
    }
    this.g.scale.setScalar(0.78); geschnitten(this.g);
  }
  /** Ladung: eigene, an der Modellkante geschnittene Farbe, folgt dem Material im Löffel */
  laden(v: number) { if (this.last) { (this.last.material as THREE.MeshStandardMaterial).color.copy((this.erde as THREE.MeshStandardMaterial).color); this.last.visible = v > 0.02; this.last.scale.y = 0.2 + v * 1.15; } }
  /** Winkel der Mulde */
  kippen(a: number) { this.mulde.rotation.z = a; this.klappe.rotation.z = -Math.min(1.1, a * 1.7); }
  drehen(dt: number) { this.trommel.children[0].rotation.y += dt * 1.6; }
  /** Rutsche seitlich ausschwenken: 0 hinten, 1 quer nach rechts (+z im Fahrzeug) */
  schwenken(u: number) { this.rutsche.scale.z = 0.4 + 0.6 * Math.min(1, u * 2); this.rutsche.rotation.set(0.42, Math.PI * 1.5 + (Math.PI / 2) * u, 0, 'YXZ'); }
}

export class Walze extends Fahrzeug {
  private f = new Arbeiter();
  constructor() {
    super(); this.rad = 0.4; const t = new Teil();
    for (const x of [-0.82, 0.82]) { const w = new THREE.Group(), a = new Teil(); a.zyl(mat.stahl, 0.4, 1.16, 0, 0, 0, 'z', 0.4, 48).zyl(mat.dunkel, 0.3, 1.17, 0, 0, 0, 'z', 0.3, 6); a.bau(w); w.position.set(x, 0.4, 0); this.g.add(w); this.raeder.push(w); for (const s of [-1, 1]) t.box(mat.dunkel, 0.16, 0.5, 0.05, x, 0.56, s * 0.62, 0.02); t.box(mat.gelb, 0.34, 0.16, 1.3, x, 0.9, 0, 0.05); }
    t.ext(mat.gelb, [[-1.15, 0.86], [1.15, 0.86], [1.22, 1.1], [0.95, 1.38], [0.32, 1.4], [0.24, 1.0], [-0.3, 1.0], [-0.42, 1.24], [-1.1, 1.24], [-1.2, 1.05]], 1.06, 0, 0.05);
    t.box(mat.dunkel, 1.2, 0.3, 0.8, 0, 0.72, 0, 0.05).box(mat.gummi, 0.42, 0.1, 0.5, -0.36, 1.3, 0, 0.04).box(mat.gummi, 0.1, 0.42, 0.48, -0.58, 1.52, 0, 0.04);
    t.rohr(mat.dunkel, [[0.42, 1.3, 0], [0.3, 1.52, 0], [0.2, 1.66, 0]], 0.028); t.add(mat.dunkel, new THREE.TorusGeometry(0.16, 0.02, 8, 24).rotateY(Math.PI / 2).rotateZ(-0.6), 0.18, 1.68, 0);
    for (const s of [-1, 1]) t.rohr(mat.dunkel, [[-0.86, 1.2, s * 0.46], [-0.88, 2.0, s * 0.46], [-0.86, 2.52, s * 0.4]], 0.035);
    t.rohr(mat.dunkel, [[-0.86, 2.52, -0.4], [-0.86, 2.58, 0], [-0.86, 2.52, 0.4]], 0.035); t.box(mat.gelb, 1.25, 0.05, 1.0, -0.42, 2.58, 0, 0.02);
    t.bau(this.g); this.f.sitzen(); this.f.g.position.set(-0.34, 0.5, 0); this.g.add(this.f.g); this.g.scale.setScalar(0.85);
  }
}

export class Arbeiter {
  g = new THREE.Group();
  private bein: THREE.Group[] = []; private arm: THREE.Group[] = []; private phase = 0;
  x = 0; z = 0;
  constructor() {
    const t = new Teil();
    t.add(mat.orange, new THREE.CapsuleGeometry(0.17, 0.34, 6, 16), 0, 1.2, 0); t.box(mat.reflex, 0.36, 0.05, 0.36, 0, 1.1, 0, 0.02).box(mat.reflex, 0.36, 0.05, 0.36, 0, 1.3, 0, 0.02);
    t.zyl(mat.haut, 0.055, 0.12, 0, 1.49, 0, 'y').add(mat.haut, new THREE.SphereGeometry(0.11, 20, 14), 0, 1.6, 0).add(mat.helm, new THREE.SphereGeometry(0.142, 24, 12, 0, 6.3, 0, 1.6), -0.005, 1.63, 0).zyl(mat.helm, 0.165, 0.015, 0.03, 1.635, 0, 'y');
    t.box(mat.hose, 0.26, 0.16, 0.32, 0, 0.93, 0, 0.06); t.bau(this.g);
    for (const s of [-1, 1]) {
      const b = new THREE.Group(), bt = new Teil(); bt.add(mat.hose, new THREE.CapsuleGeometry(0.075, 0.68, 4, 12), 0, -0.42, 0).box(mat.dunkel, 0.25, 0.1, 0.11, 0.04, -0.86, 0, 0.04); bt.bau(b); b.position.set(0, 0.91, s * 0.09); this.g.add(b); this.bein.push(b);
      const a = new THREE.Group(), at = new Teil(); at.add(mat.orange, new THREE.CapsuleGeometry(0.052, 0.44, 4, 12), 0, -0.24, 0).add(mat.haut, new THREE.SphereGeometry(0.055, 12, 8), 0, -0.54, 0); at.bau(a); a.position.set(0, 1.4, s * 0.22); this.g.add(a); this.arm.push(a);
    }
    this.arme(0.1);
  }
  arme(w: number) { this.arm.forEach((a) => { a.rotation.z = w; }); }
  steh() { this.phase = 0; this.bein.forEach((b) => { b.rotation.z = 0; }); this.g.position.y = 0; this.arme(0.12); }
  sitzen() { this.bein.forEach((b) => { b.rotation.z = 1.35; }); this.arme(1.0); }
  stelle(x: number, z: number, k: number, y = 0, schwung = 1) {
    this.phase += Math.min(0.5, Math.hypot(x - this.x, z - this.z)) * 4.2; this.x = x; this.z = z;
    this.g.position.set(x, y + Math.abs(Math.sin(this.phase)) * 0.02, z); this.g.rotation.y = -k;
    const w = Math.sin(this.phase) * 0.5; this.bein[0].rotation.z = w * schwung; this.bein[1].rotation.z = -w * schwung;
  }
}

/** Raupendumper mit Kippmulde vorn, Fahrer steht hinten auf dem Tritt */
export class Dumper extends Fahrzeug {
  private mulde = new THREE.Group(); private last: THREE.Mesh; private f = new Arbeiter(); private stollen: THREE.InstancedMesh; private weg = 0;
  constructor(erde: THREE.Material) {
    super(); const t = new Teil(), oval = (l: number, r: number): V2[] => [...Array.from({ length: 11 }, (_, i): V2 => { const a = Math.PI / 2 + (i / 10) * Math.PI; return [-l + Math.cos(a) * r, r + Math.sin(a) * r]; }), ...Array.from({ length: 11 }, (_, i): V2 => { const a = -Math.PI / 2 + (i / 10) * Math.PI; return [l + Math.cos(a) * r, r + Math.sin(a) * r]; })];
    for (const s of [-1, 1]) { t.ext(mat.gummi, oval(0.62, 0.2), 0.24, s * 0.4, 0.012); for (const x of [-0.62, 0.62]) t.zyl(mat.stahl, 0.13, 0.27, x, 0.2, s * 0.4); for (const x of [-0.3, 0, 0.3]) t.zyl(mat.stahl, 0.08, 0.27, x, 0.13, s * 0.4); }
    t.box(mat.dunkel, 1.5, 0.2, 0.56, 0, 0.36, 0, 0.04).ext(mat.gelb, [[-0.72, 0.42], [-0.12, 0.42], [-0.12, 0.86], [-0.3, 0.98], [-0.72, 0.98]], 0.86, 0, 0.05).box(mat.dunkel, 0.03, 0.26, 0.5, -0.1, 0.66, 0, 0.01).box(mat.dunkel, 0.36, 0.05, 0.7, -0.95, 0.24, 0, 0.02).box(mat.dunkel, 0.16, 0.16, 0.5, -0.62, 1.05, 0, 0.03);
    for (const s of [-1, 1]) t.rohr(mat.dunkel, [[-0.62, 1.05, s * 0.16], [-0.68, 1.2, s * 0.18], [-0.74, 1.26, s * 0.2]], 0.018); t.bau(this.g);
    const m = new Teil(); for (const s of [-1, 1]) m.ext(mat.lade, [[-1.0, 0.1], [-0.05, 0], [0.32, 0.42], [0.28, 0.5], [-1.06, 0.56]], 0.045, s * 0.5, 0.008);
    m.ext(mat.lade, [[-1.0, 0.1], [-0.05, 0], [0.32, 0.42], [0.28, 0.44], [-0.07, 0.05], [-0.97, 0.15], [-1.03, 0.56], [-1.07, 0.56]], 0.98, 0, 0.004); m.bau(this.mulde); this.mulde.position.set(0.82, 0.5, 0); this.g.add(this.mulde);
    const lg = new THREE.SphereGeometry(1, 28, 14), p = lg.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), q = (v: number) => Math.sign(v) * Math.abs(v) ** 0.6, n = 1 + 0.08 * Math.sin(x * 11 + z * 6) * Math.sin(z * 9 + x * 4); p.setXYZ(i, q(x) * 0.56 - 0.4, 0.34 + Math.max(y, 0) * n * 0.34, q(z) * 0.44); } lg.computeVertexNormals();
    this.last = new THREE.Mesh(lg, (erde as THREE.MeshStandardMaterial).clone()); (this.last.material as THREE.MeshStandardMaterial).color.set(0x9a9791); this.last.castShadow = this.last.receiveShadow = true; this.mulde.add(this.last);
    this.stollen = new THREE.InstancedMesh(new THREE.BoxGeometry(0.035, 0.03, 0.24), mat.gummi, 60); this.stollen.frustumCulled = false; this.stollen.castShadow = true; this.g.add(this.stollen); this.ketten();
    this.f.steh(); this.f.arme(0.75); this.f.g.position.set(-0.98, 0.27, 0); this.g.add(this.f.g);
  }
  private ketten() {
    const l = 0.62, r = 0.215, um = 4 * l + 2 * Math.PI * r, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
    for (let s = 0; s < 2; s++) for (let k = 0; k < 30; k++) { let u = (((k / 30) * um + this.weg) % um + um) % um, x: number, y: number, w: number; if (u < 2 * l) { x = l - u; y = 0; w = 0; } else if ((u -= 2 * l) < Math.PI * r) { const a = u / r; x = -l - Math.sin(a) * r; y = r - Math.cos(a) * r; w = -a; } else if ((u -= Math.PI * r) < 2 * l) { x = -l + u; y = 2 * r; w = 0; } else { const a = (u - 2 * l) / r; x = l + Math.sin(a) * r; y = r + Math.cos(a) * r; w = -a; } m.compose(new THREE.Vector3(x, y - 0.01, s ? 0.4 : -0.4), q.setFromEuler(e.set(0, 0, w)), new THREE.Vector3(1, 1, 1)); this.stollen.setMatrixAt(s * 30 + k, m); }
    this.stollen.instanceMatrix.needsUpdate = true;
  }
  stelle(x: number, z: number, k: number, y = 0, nick = 0) { const d = (x - this.x) * Math.cos(k) + (z - this.z) * Math.sin(k); if (Math.abs(d) < 1) { this.weg += d; this.ketten(); } super.stelle(x, z, k, y, nick); }
  laden(v: number) { this.last.visible = v > 0.02; this.last.scale.y = 0.55 + 0.45 * v; }
  /** 0 flach, 1 ganz nach vorn gekippt */
  kippen(u: number) { this.mulde.rotation.z = -u * 1.05; }
}

/** Rüttelplatte oder Stampfer mit dem, der sie führt */
export class Verdichter {
  g = new THREE.Group(); mann = new Arbeiter(); private geraet = new THREE.Group();
  constructor(stampfer = false) {
    const t = new Teil();
    if (stampfer) t.box(mat.stahl, 0.34, 0.06, 0.28, 0, 0.03, 0, 0.02).zyl(mat.gummi, 0.09, 0.34, -0.02, 0.24, 0, 'y', 0.11).box(mat.gelb, 0.26, 0.26, 0.24, -0.02, 0.52, 0, 0.05).box(mat.dunkel, 0.2, 0.16, 0.2, 0.06, 0.72, 0, 0.04).rohr(mat.dunkel, [[-0.05, 0.6, -0.16], [-0.3, 0.9, -0.17], [-0.5, 0.98, -0.12], [-0.5, 0.98, 0.12], [-0.3, 0.9, 0.17], [-0.05, 0.6, 0.16]], 0.018);
    else t.ext(mat.stahl, [[-0.36, 0], [0.34, 0], [0.46, 0.12], [0.42, 0.13], [0.32, 0.05], [-0.34, 0.05], [-0.42, 0.13], [-0.46, 0.12]], 0.56, 0, 0.004).box(mat.gelb, 0.46, 0.24, 0.42, 0, 0.24, 0, 0.05).box(mat.dunkel, 0.34, 0.22, 0.32, 0.03, 0.45, 0, 0.05).zyl(mat.blank, 0.03, 0.12, 0.2, 0.5, 0.18).rohr(mat.dunkel, [[-0.2, 0.34, -0.16], [-0.6, 0.86, -0.18], [-0.78, 1.0, -0.12], [-0.78, 1.0, 0.12], [-0.6, 0.86, 0.18], [-0.2, 0.34, 0.16]], 0.02);
    t.bau(this.geraet); this.g.add(this.geraet, this.mann.g); this.mann.arme(0.85); this.off = stampfer ? 0.78 : 1.12;
  }
  private off: number;
  stelle(x: number, z: number, k: number, y: number, t: number) { this.geraet.position.set(x, y + Math.abs(Math.sin(t * 34)) * 0.018, z); this.geraet.rotation.y = -k; this.mann.stelle(x - Math.cos(k) * this.off, z - Math.sin(k) * this.off, k, y); }
}

export class Auto extends Fahrzeug {
  constructor() {
    super(); this.rad = 0.32; const lack = new THREE.MeshPhysicalMaterial({ color: 0x8f1d1a, roughness: 0.32, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.08 }), t = new Teil();
    const bogen = (cx: number, r = 0.4): V2[] => Array.from({ length: 13 }, (_, k) => { const a = Math.PI - (k / 12) * Math.PI; return [cx + Math.cos(a) * r, 0.27 + Math.sin(a) * r] as V2; });
    const unten: V2[] = [[-1.98, 0.3], ...bogen(-1.24), ...bogen(1.26), [1.98, 0.27]];
    const form = (g: THREE.BufferGeometry, y0: number, y1: number, ein: number, spitz: number) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), u = THREE.MathUtils.smoothstep(y, y0, y1), e = Math.max(0, Math.abs(x) - 1.35) / 0.65; p.setZ(i, z * (1 - ein * u) * (1 - spitz * e * e)); } g.computeVertexNormals(); return g; };
    const ext = (pts: V2[], b: number, bev: number) => { const g = new THREE.ExtrudeGeometry(new THREE.Shape(pts.map((v) => new THREE.Vector2(...v))), { depth: b - 2 * bev, bevelEnabled: true, bevelSize: bev, bevelThickness: bev, bevelSegments: 5, curveSegments: 12, steps: 1 }); g.translate(0, 0, -b / 2 + bev); return g; };
    t.add(lack, form(ext([...unten, [2.02, 0.55], [1.9, 0.76], [1.1, 0.93], [-1.9, 0.98], [-2.03, 0.8], [-2.02, 0.45]], 1.76, 0.1), 0.5, 1.0, 0.08, 0.13));
    t.add(mat.glas, form(ext([[1.0, 0.9], [0.2, 1.38], [-1.2, 1.42], [-1.86, 0.95]], 1.62, 0.08), 0.9, 1.45, 0.24, 0));
    t.add(lack, form(ext([[0.16, 1.4], [-0.1, 1.475], [-1.2, 1.48], [-1.42, 1.38], [-1.2, 1.43], [-0.1, 1.42]], 1.62, 0.04), 0.9, 1.45, 0.22, 0));
    for (const s of [-1, 1]) { t.ext(lack, [[-0.26, 0.93], [-0.18, 0.93], [-0.32, 1.42], [-0.4, 1.42]], 0.05, s * 0.725, 0.01).box(mat.dunkel, 0.18, 0.12, 0.14, 0.72, 1.0, s * 0.9, 0.04).box(mat.licht, 0.1, 0.12, 0.34, 1.94, 0.68, s * 0.58, 0.04).box(mat.rot, 0.08, 0.13, 0.34, -2.02, 0.78, s * 0.6, 0.03).box(mat.dunkel, 0.01, 0.42, 0.006, -0.24, 0.7, s * 0.878, 0.002); }
    t.box(mat.dunkel, 0.1, 0.16, 1.0, 2.02, 0.42, 0, 0.04).box(mat.weiss, 0.02, 0.1, 0.46, -2.12, 0.6, 0, 0.005).box(mat.dunkel, 3.4, 0.1, 1.4, 0, 0.26, 0, 0.03);
    t.bau(this.g);
    for (const x of [-1.24, 1.26]) for (const s of [-1, 1]) { const r = rad(0.32, 0.2); r.position.set(x, 0.32, s * 0.76); this.g.add(r); this.raeder.push(r); }
    geschnitten(this.g);
  }
}
