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
  kabine: new THREE.MeshPhysicalMaterial({ color: 0xe9e5da, roughness: 0.34, clearcoat: 0.6, clearcoatRoughness: 0.2 }), gruen: S(0x3c7a35, 0.4), ocker: S(0xc98a3a, 0.45), scheibe: new THREE.MeshPhysicalMaterial({ color: 0x14202a, roughness: 0.03, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.02 }), beton: S(0xb9b7b0, 0.55), glas: S(0x18242a, 0.06, 0.5), licht: S(0xfff2d0, 0.3, 0, { emissive: 0xffe2a8, emissiveIntensity: 0.6 }), rot: S(0xb3140c, 0.35, 0, { emissive: 0x7a0a04, emissiveIntensity: 0.5 }),
  orange: S(0xff5a10, 0.8), hose: S(0x26313d, 0.9), haut: S(0xb98262, 0.7), helm: S(0xf4f3ee, 0.35), reflex: S(0xeef2e2, 0.3, 0, { emissive: 0x9aa08a, emissiveIntensity: 0.25 }), stiefel: S(0x5a3c22, 0.8), handschuh: S(0xd9c08a, 0.85), auge: S(0x1c1512, 0.4), lade: S(0xd8562a, 0.5),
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
function rad(r: number, b: number, pkw = false) {
  const g = new THREE.Group(), t = new Teil(), L = (p: V2[], m: THREE.Material, n = 36) => t.add(m, new THREE.LatheGeometry(p.map(([a, c]) => new THREE.Vector2(a, c)), n).rotateX(Math.PI / 2));
  L([[r * 0.62, -b * 0.46], [r * 0.7, -b / 2], [r * 0.9, -b * 0.48], [r * 0.97, -b * 0.4], [r, -b * 0.3], [r, b * 0.3], [r * 0.97, b * 0.4], [r * 0.9, b * 0.48], [r * 0.7, b / 2], [r * 0.62, b * 0.46]], mat.gummi);
  if (!pkw) for (let k = 0; k < 26; k++) { const a = (k / 26) * Math.PI * 2, q = new THREE.BoxGeometry(r * 0.09, r * 0.05, b * 0.82); q.rotateZ(a - Math.PI / 2); t.add(mat.gummi, q, Math.cos(a) * r * 0.985, Math.sin(a) * r * 0.985, 0); }
  for (const s of [-1, 1]) {
    L(([[r * 0.64, 0.46], [r * 0.6, 0.4], [r * 0.5, 0.26], [r * 0.3, pkw ? 0.34 : 0.3], [r * 0.18, pkw ? 0.36 : 0.44], [0.001, pkw ? 0.36 : 0.45]] as V2[]).map(([a, c]) => [a, c * b * s] as V2)[s > 0 ? 'slice' : 'reverse'](), pkw ? mat.dunkel : mat.stahl);
    if (pkw) for (let k = 0; k < 5; k++) { const q = new THREE.BoxGeometry(r * 0.56, r * 0.15, b * 0.08); q.translate(r * 0.33, 0, 0); q.rotateZ(k * 1.2566); t.add(mat.blank, q, 0, 0, s * b * 0.42); } else for (let k = 0; k < 8; k++) t.zyl(mat.blank, r * 0.045, b * 0.06, Math.cos(k * 0.785) * r * 0.36, Math.sin(k * 0.785) * r * 0.36, s * b * 0.32, 'z', r * 0.045, 8);
  }
  t.bau(g); return g;
}

export class Lkw extends Fahrzeug {
  private mulde = new THREE.Group(); private klappe = new THREE.Group(); private last: THREE.Mesh | null = null;
  private trommel = new THREE.Group(); private rutsche = new THREE.Group();
  constructor(public art: 'kipper' | 'mischer', private erde: THREE.Material) {
    super(); this.rad = 0.5; const t = new Teil(), lack = mat.kabine;
    for (const z of [-0.42, 0.42]) t.box(mat.dunkel, 6.0, 0.22, 0.12, -0.1, 0.86, z, 0.02);
    for (const x of [-1.9, -0.9, 2.0]) t.box(mat.dunkel, 0.16, 0.16, 1.9, x, 0.52, 0, 0.03);
    // Fahrerhaus: Haut über Querschnitte, vorn gewölbt, Kanten rund
    const vorn: V2[] = [[2.99, 0.74], [3.05, 1.0], [3.07, 1.35], [3.03, 1.6], [2.93, 1.98], [2.8, 2.4], [2.68, 2.7], [2.56, 2.83], [2.36, 2.9]], hb = 1.07;
    const ring = (x: number, y: number): [number, number, number][] => { const l: [number, number, number][] = []; for (let k = 0; k <= 12; k++) { const u = k / 12, a = Math.min(1, u / 0.62), z = u < 0.62 ? hb * (a - 0.1 * a ** 6) : hb * 0.9 + hb * 0.1 * Math.sin(Math.min(1, (u - 0.62) / 0.16) * Math.PI / 2), zur = u < 0.62 ? 0.11 * a ** 3 : 0.11 + (u - 0.62) / 0.38 * (x - 1.44 - 0.11); l.push([x - Math.max(0, zur), y, z]); } return l; };
    t.haut(lack, vorn.map(([x, y]) => ring(x, y)), true);
    t.box(lack, 1.0, 0.06, 2.0, 1.92, 2.88, 0, 0.03).box(lack, 0.06, 2.14, 2.08, 1.45, 1.82, 0, 0.02).box(mat.dunkel, 1.5, 0.1, 2.0, 2.2, 0.74, 0, 0.02);
    // Frontscheibe mit dunklem Rahmen, Blende, Wischer, Grill
    const sch = (m: THREE.Material, y0: number, y1: number, rand: number, vor: number) => { const X = (y: number) => { let i = 1; while (i < vorn.length - 1 && vorn[i][1] < y) i++; const [a, b] = [vorn[i - 1], vorn[i]]; return a[0] + ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]); }; const r: [number, number, number][][] = []; for (let i = 0; i <= 12; i++) { const y = y0 + ((y1 - y0) * i) / 12, l: [number, number, number][] = []; for (let k = 0; k <= 10; k++) { const a = k / 10; l.push([X(y) + vor - 0.11 * (a * 0.97) ** 3, y, (hb * (a - 0.1 * a ** 6)) * rand]); } r.push(l); } t.haut(m, r, true); };
    sch(mat.dunkel, 1.62, 2.64, 0.97, 0.014); sch(mat.scheibe, 1.67, 2.58, 0.93, 0.022);
    t.box(mat.dunkel, 0.2, 0.04, 1.8, 2.8, 2.72, 0, 0.018); for (const z of [-0.45, 0.35]) t.rohr(mat.dunkel, [[3.05, 1.63, z], [2.99, 1.85, z + 0.2], [2.93, 2.02, z + 0.42]], 0.012);
    t.box(mat.dunkel, 0.05, 0.42, 1.5, 3.055, 1.28, 0, 0.02); for (let k = 0; k < 5; k++) t.box(mat.blank, 0.03, 0.022, 1.42, 3.085, 1.12 + k * 0.08, 0, 0.006); t.box(mat.gruen, 0.02, 0.07, 0.3, 3.09, 1.545, 0, 0.005).box(mat.ocker, 0.02, 0.03, 0.3, 3.09, 1.49, 0, 0.004);
    t.box(mat.dunkel, 0.34, 0.36, 2.16, 2.94, 0.66, 0, 0.09).box(lack, 0.1, 0.12, 1.1, 3.1, 0.82, 0, 0.03).box(mat.weiss, 0.015, 0.11, 0.5, 3.12, 0.6, 0, 0.004);
    t.zyl(mat.dunkel, 0.05, 0.05, 2.0, 2.94, 0.5, 'y').zyl(mat.licht, 0.055, 0.1, 2.0, 3.0, 0.5, 'y', 0.045);
    for (const s of [-1, 1]) {
      const z = s * hb; t.ext(mat.dunkel, [[1.68, 1.58], [2.74, 1.58], [2.7, 1.75], [2.5, 2.56], [1.68, 2.56]], 0.02, z * 1.002, 0.004).ext(mat.scheibe, [[1.74, 1.64], [2.66, 1.64], [2.62, 1.78], [2.45, 2.5], [1.74, 2.5]], 0.024, z * 1.003, 0.004);
      t.box(mat.dunkel, 0.012, 1.42, 0.012, 1.62, 1.68, z * 1.003, 0.003).box(mat.dunkel, 0.012, 0.6, 0.012, 2.82, 1.28, z * 0.985, 0.003).box(mat.dunkel, 0.18, 0.045, 0.03, 1.82, 1.45, z * 1.012, 0.012);
      t.box(mat.gruen, 1.22, 0.1, 0.012, 2.2, 1.24, z * 1.003, 0.004).box(mat.ocker, 1.22, 0.05, 0.012, 2.2, 1.14, z * 1.003, 0.004);
      t.box(mat.dunkel, 0.05, 0.22, 0.4, 3.06, 0.93, s * 0.8, 0.03).box(mat.licht, 0.05, 0.15, 0.2, 3.085, 0.94, s * 0.86, 0.03).box(mat.licht, 0.05, 0.1, 0.1, 3.085, 0.93, s * 0.68, 0.02).box(mat.ocker, 0.05, 0.07, 0.08, 3.05, 0.94, s * 1.01, 0.015).zyl(mat.licht, 0.045, 0.03, 3.12, 0.6, s * 0.82, 'x');
      for (const y of [0.42, 0.66]) t.box(mat.stahl, 0.42, 0.03, 0.16, 1.78, y - 0.02, s * 1.0, 0.008); t.box(mat.dunkel, 0.46, 0.5, 0.1, 1.78, 0.6, s * 0.94, 0.02);
      t.rohr(mat.dunkel, [[2.78, 2.42, s * 1.03], [2.9, 2.44, s * 1.16], [2.92, 2.4, s * 1.22]], 0.02).rohr(mat.dunkel, [[2.8, 1.92, s * 1.05], [2.9, 1.94, s * 1.16], [2.92, 1.98, s * 1.22]], 0.016).box(mat.dunkel, 0.09, 0.5, 0.2, 2.92, 2.18, s * 1.25, 0.04).box(mat.blank, 0.012, 0.42, 0.15, 2.872, 2.18, s * 1.25, 0.01);
      t.ext(mat.dunkel, [[1.42, 0.95], [1.5, 1.1], [2.5, 1.1], [2.6, 0.95], [2.6, 0.88], [2.44, 1.04], [1.56, 1.04], [1.42, 0.88]], 0.3, s * 0.94, 0.01);
      t.box(mat.dunkel, 0.07, 0.2, 0.44, -3.1, 0.78, s * 0.82, 0.02).box(mat.rot, 0.05, 0.13, 0.2, -3.13, 0.78, s * 0.9, 0.015).box(mat.ocker, 0.05, 0.13, 0.1, -3.13, 0.78, s * 0.72, 0.015);
      t.zyl(mat.blank, 0.27, 0.95, 0.72, 0.64, s * 0.8, 'x').zyl(mat.dunkel, 0.275, 0.05, 0.42, 0.64, s * 0.8, 'x').zyl(mat.dunkel, 0.275, 0.05, 1.02, 0.64, s * 0.8, 'x'); // Tank
      t.ext(mat.dunkel, [[-2.62, 0.98], [-2.5, 1.12], [-0.3, 1.12], [-0.18, 0.98], [-0.18, 0.92], [-0.36, 1.05], [-2.44, 1.05], [-2.62, 0.92]], 0.5, s * 0.86, 0.01).box(mat.gummi, 0.02, 0.42, 0.46, -2.66, 0.72, s * 0.84, 0.004);
    }
    t.zyl(mat.blank, 0.06, 1.5, 1.32, 2.1, 0.86, 'y').zyl(mat.dunkel, 0.1, 0.7, 1.32, 1.7, 0.86, 'y').box(mat.dunkel, 0.06, 0.12, 2.0, -3.08, 0.6, 0, 0.02).box(mat.weiss, 0.015, 0.11, 0.5, -3.12, 0.9, 0, 0.004);
    t.bau(this.g);
    for (const x of [-1.9, -0.9]) for (const s of [-1, 1]) { const r = rad(0.5, 0.52); r.position.set(x, 0.5, s * 0.78); this.g.add(r); this.raeder.push(r); }
    for (const s of [-1, 1]) { const r = rad(0.5, 0.3); r.position.set(2.0, 0.5, s * 0.9); this.g.add(r); this.raeder.push(r); }
    if (art === 'kipper') {
      const m = new Teil(), L = 4.15, B = 2.2, H = 0.95, w = mat.lade;                         // Drehpunkt hinten unten
      m.box(mat.dunkel, L, 0.1, B, L / 2, 0.05, 0, 0.02);
      for (const s of [-1, 1]) { m.box(w, L, H, 0.07, L / 2, 0.1 + H / 2, s * (B / 2 - 0.03), 0.02).box(w, L + 0.02, 0.1, 0.14, L / 2, 0.1 + H, s * (B / 2 - 0.03), 0.03); for (let k = 0; k < 6; k++) m.box(w, 0.09, H, 0.06, 0.2 + k * 0.75, 0.1 + H / 2, s * (B / 2 + 0.02), 0.015); }
      m.box(w, 0.08, H + 0.35, B, L - 0.02, 0.1 + H / 2 + 0.17, 0, 0.02).box(w, 0.75, 0.07, B, L + 0.32, 0.45 + H, 0, 0.02);
      m.zyl(mat.dunkel, 0.09, B - 0.1, L + 0.08, H + 0.56, 0).box(mat.gruen, 1.5, 0.24, 0.012, L / 2, 0.12 + H / 2, B / 2 + 0.056, 0.004).box(mat.gruen, 1.5, 0.24, 0.012, L / 2, 0.12 + H / 2, -B / 2 - 0.056, 0.004).box(mat.ocker, 1.5, 0.07, 0.014, L / 2, 0.05 + H / 2 - 0.12, B / 2 + 0.056, 0.004).box(mat.ocker, 1.5, 0.07, 0.014, L / 2, 0.05 + H / 2 - 0.12, -B / 2 - 0.056, 0.004);
      m.bau(this.mulde); this.mulde.position.set(-3.0, 1.02, 0); this.g.add(this.mulde);
      const kl = new Teil(); kl.box(w, 0.07, H, B - 0.1, 0, -H / 2, 0, 0.02); for (const z of [-0.7, 0, 0.7]) kl.box(w, 0.05, H, 0.1, -0.04, -H / 2, z, 0.015);
      kl.bau(this.klappe); this.klappe.position.set(0.02, 0.1 + H, 0); this.mulde.add(this.klappe);
      const lg = new THREE.SphereGeometry(1, 36, 18), p = lg.attributes.position;
      for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), q = (v: number, e: number) => Math.sign(v) * Math.abs(v) ** e, n = 1 + 0.08 * Math.sin(x * 11 + z * 6) * Math.sin(z * 9 + x * 4); p.setXYZ(i, q(x, 0.55) * (L / 2 - 0.12), Math.max(y, 0) * n, q(z, 0.55) * (B / 2 - 0.1)); }
      lg.computeVertexNormals(); this.last = new THREE.Mesh(lg, erde.clone()); this.last.castShadow = this.last.receiveShadow = true; this.last.position.set(L / 2, 0.12, 0); this.mulde.add(this.last);
      this.laden(0);
    } else {
      const b = new Teil(); b.box(mat.dunkel, 0.5, 0.7, 1.6, 0.95, 1.3, 0, 0.06).box(mat.dunkel, 0.4, 0.9, 1.3, -2.55, 1.35, 0, 0.06);
      b.ext(mat.weiss, [[-3.25, 2.95], [-2.65, 2.95], [-2.8, 2.35], [-3.1, 2.35]], 0.7, 0, 0.03); b.zyl(mat.blank, 0.2, 1.2, 1.05, 1.9, 0, 'z').box(mat.dunkel, 0.3, 0.5, 0.12, -2.45, 1.9, 0.62, 0.03).box(mat.dunkel, 0.3, 0.5, 0.12, -2.45, 1.9, -0.62, 0.03); for (let k = 0; k < 6; k++) b.box(mat.stahl, 0.02, 0.025, 0.34, -3.2, 1.15 + k * 0.26, 0.45, 0.005); b.zyl(mat.stahl, 0.018, 1.7, -3.2, 1.8, 0.28, 'y').zyl(mat.stahl, 0.03, 1.8, -3.25, 1.9, 0.62, 'y').box(mat.stahl, 0.35, 0.03, 0.35, -3.15, 1.0, 0.62, 0.01).bau(this.g);
      const pr: V2[] = new THREE.CatmullRomCurve3([[0.42, -1.75], [0.86, -1.4], [1.08, -0.6], [1.12, 0.2], [0.86, 1.15], [0.55, 1.75]].map((v) => new THREE.Vector3(v[0], v[1], 0))).getPoints(26).map((v) => [v.x, v.y] as V2);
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
    for (const s of [-1, 1]) t.zyl(mat.licht, 0.06, 0.04, s * 1.2, 1.0, 0.36, 'x').zyl(mat.licht, 0.06, 0.04, s * 1.2, 1.0, -0.36, 'x').box(mat.stahl, 0.04, 0.1, 1.14, s * 0.4, 0.34, 0, 0.01).box(mat.gruen, 0.9, 0.09, 0.012, s * 0.0 + 0.62, 1.12, s * 0.535, 0.004).box(mat.ocker, 0.9, 0.04, 0.012, 0.62, 1.04, s * 0.535, 0.004); for (let k = 0; k < 6; k++) t.box(mat.dunkel, 0.02, 0.012, 0.5, 0.5 + k * 0.07, 1.4, 0, 0.003); t.zyl(mat.licht, 0.05, 0.09, -0.6, 2.66, 0.3, 'y', 0.04);
    t.box(mat.dunkel, 1.2, 0.3, 0.8, 0, 0.72, 0, 0.05).box(mat.gummi, 0.42, 0.1, 0.5, -0.36, 1.3, 0, 0.04).box(mat.gummi, 0.1, 0.42, 0.48, -0.58, 1.52, 0, 0.04);
    t.rohr(mat.dunkel, [[0.42, 1.3, 0], [0.3, 1.52, 0], [0.2, 1.66, 0]], 0.028); t.add(mat.dunkel, new THREE.TorusGeometry(0.16, 0.02, 8, 24).rotateY(Math.PI / 2).rotateZ(-0.6), 0.18, 1.68, 0);
    for (const s of [-1, 1]) t.rohr(mat.dunkel, [[-0.86, 1.2, s * 0.46], [-0.88, 2.0, s * 0.46], [-0.86, 2.52, s * 0.4]], 0.035);
    t.rohr(mat.dunkel, [[-0.86, 2.52, -0.4], [-0.86, 2.58, 0], [-0.86, 2.52, 0.4]], 0.035); t.box(mat.gelb, 1.25, 0.05, 1.0, -0.42, 2.58, 0, 0.02);
    t.bau(this.g); this.f.sitzen(); this.f.g.position.set(-0.34, 0.5, 0); this.g.add(this.f.g); this.g.scale.setScalar(0.85);
  }
}

export class Arbeiter {
  g = new THREE.Group();
  static alle: Arbeiter[] = [];
  private bein: THREE.Group[] = []; private arm: THREE.Group[] = []; private phase = 0; private gang = 0; private schwung = 1; private los = false; private armZiel = 0.12; private y0 = 0; private fest = false;
  x = 0; z = 0;
  private knie: THREE.Group[] = []; private ellen: THREE.Group[] = []; private kniet = false;
  constructor() {
    const t = new Teil(), M = (l: [number, number, number, number?][], n = 22) => (l[0][0] < l[l.length - 1][0] ? [...l].reverse() : l).map(([y, rx, rz, vx = 0]) => Array.from({ length: n + 1 }, (_, k): [number, number, number] => { const a = -(k / n) * Math.PI * 2, c = Math.cos(a), q = Math.sin(a), e = 0.86; return [vx + Math.sign(c) * Math.abs(c) ** e * rx, y, Math.sign(q) * Math.abs(q) ** e * rz]; }));
    // Rumpf: Hose, Gürtel, Warnjacke mit Reflexstreifen, Kragen
    t.haut(mat.hose, M([[0.82, 0.02, 0.05], [0.84, 0.1, 0.14], [0.92, 0.118, 0.165], [1.0, 0.112, 0.155]])).haut(mat.dunkel, M([[0.965, 0.118, 0.163], [0.97, 0.122, 0.168], [1.0, 0.122, 0.168], [1.005, 0.115, 0.16]]));
    const rumpf: [number, number, number, number?][] = [[0.95, 0.11, 0.15], [0.955, 0.132, 0.178], [1.08, 0.13, 0.176], [1.22, 0.138, 0.19, 0.004], [1.34, 0.136, 0.205, 0.004], [1.42, 0.118, 0.2], [1.47, 0.09, 0.15, -0.004], [1.5, 0.066, 0.08, -0.004], [1.53, 0.055, 0.06]];
    t.haut(mat.orange, M(rumpf)); const band = (y: number) => { const f = (yy: number) => { let k = 1; while (rumpf[k][0] < yy) k++; const a = rumpf[k - 1], b = rumpf[k], u = (yy - a[0]) / (b[0] - a[0]); return [THREE.MathUtils.lerp(a[1], b[1], u) + 0.004, THREE.MathUtils.lerp(a[2], b[2], u) + 0.004] as const; }; const a = f(y), b = f(y + 0.045); t.haut(mat.reflex, M([[y - 0.001, a[0] - 0.006, a[1] - 0.006], [y, ...a], [y + 0.045, ...b], [y + 0.046, b[0] - 0.006, b[1] - 0.006]])); };
    band(1.06); band(1.2); for (const s of [-1, 1]) t.rohr(mat.reflex, [[0.137, 1.24, s * 0.085], [0.13, 1.36, s * 0.09], [0.075, 1.455, s * 0.092], [-0.02, 1.475, s * 0.092], [-0.1, 1.42, s * 0.09], [-0.132, 1.3, s * 0.085], [-0.134, 1.24, s * 0.085]], 0.014);
    t.box(mat.dunkel, 0.008, 0.4, 0.012, 0.139, 1.18, 0, 0.002).box(mat.dunkel, 0.05, 0.12, 0.05, -0.02, 0.93, 0.185, 0.012);
    // Kopf: Hals, Kiefer, Nase, Ohren, Augen, Haar, Helm mit Schirm und Rippe
    t.zyl(mat.haut, 0.05, 0.1, 0, 1.53, 0, 'y'); const kopf = new THREE.SphereGeometry(0.1, 26, 20); { const p = kopf.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 0.1, x = p.getX(i), z = p.getZ(i), u = y < 0 ? 1 + y * 0.22 : 1; p.setXYZ(i, x * u * 1.04 + (y < -0.2 && x > 0 ? 0.008 : 0), p.getY(i) * 1.18, z * u * 0.86); } kopf.computeVertexNormals(); }
    t.add(mat.haut, kopf, 0.012, 1.655, 0).add(mat.haut, new THREE.SphereGeometry(0.018, 10, 8).scale(1.1, 1.2, 0.8), 0.118, 1.645, 0); for (const s of [-1, 1]) t.add(mat.haut, new THREE.SphereGeometry(0.022, 10, 8).scale(0.8, 1.3, 0.5), 0.005, 1.65, s * 0.088).add(mat.auge, new THREE.SphereGeometry(0.0095, 8, 6), 0.105, 1.672, s * 0.034);
    t.add(mat.stiefel, new THREE.SphereGeometry(0.097, 20, 12, 0, 6.3, 0.9, 1.0).scale(0.98, 1.1, 0.9), -0.008, 1.655, 0);
    t.add(mat.helm, new THREE.SphereGeometry(0.128, 28, 12, 0, 6.3, 0, 1.57).scale(1.08, 0.86, 0.96), 0.005, 1.695, 0).add(mat.helm, new THREE.CylinderGeometry(0.15, 0.152, 0.012, 30).scale(1.05, 1, 0.92), 0.022, 1.694, 0).box(mat.helm, 0.2, 0.02, 0.03, 0.0, 1.803, 0, 0.009); t.bau(this.g);
    for (const s of [-1, 1]) {
      const b = new THREE.Group(), bt = new Teil(), k = new THREE.Group(), kt = new Teil();
      bt.haut(mat.hose, M([[0.02, 0.05, 0.05], [0, 0.088, 0.082], [-0.2, 0.078, 0.076], [-0.42, 0.064, 0.063], [-0.45, 0.04, 0.04]], 14)); bt.bau(b);
      kt.haut(mat.hose, M([[0.04, 0.03, 0.03], [0.01, 0.063, 0.062], [-0.16, 0.066, 0.06, -0.006], [-0.34, 0.062, 0.06], [-0.35, 0.05, 0.05]], 14)).haut(mat.reflex, M([[-0.2, 0.066, 0.061, -0.006], [-0.2, 0.069, 0.064, -0.006], [-0.235, 0.068, 0.0635, -0.005], [-0.235, 0.063, 0.06, -0.005]], 14)).zyl(mat.stiefel, 0.056, 0.12, 0, -0.37, 0, 'y').box(mat.stiefel, 0.245, 0.075, 0.1, 0.045, -0.425, 0, 0.034).box(mat.dunkel, 0.255, 0.022, 0.104, 0.045, -0.457, 0, 0.008); kt.bau(k);
      k.position.y = -0.43; b.add(k); b.position.set(0, 0.9, s * 0.088); this.g.add(b); this.bein.push(b); this.knie.push(k);
      const a = new THREE.Group(), at = new Teil(), e = new THREE.Group(), et = new Teil();
      at.add(mat.orange, new THREE.SphereGeometry(0.066, 16, 12), 0, -0.01, 0).haut(mat.orange, M([[0.0, 0.064, 0.06], [-0.14, 0.055, 0.052], [-0.28, 0.048, 0.047], [-0.3, 0.03, 0.03]], 12)); at.bau(a);
      et.haut(mat.orange, M([[0.03, 0.03, 0.03], [0, 0.048, 0.047], [-0.14, 0.046, 0.044], [-0.23, 0.04, 0.038], [-0.232, 0.03, 0.03]], 12)).haut(mat.reflex, M([[-0.13, 0.046, 0.044], [-0.13, 0.05, 0.048], [-0.165, 0.048, 0.046], [-0.165, 0.042, 0.04]], 12)).add(mat.handschuh, new THREE.SphereGeometry(0.043, 12, 10).scale(0.95, 1.25, 0.7), 0.004, -0.275, 0).add(mat.handschuh, new THREE.CapsuleGeometry(0.013, 0.035, 3, 8).rotateZ(0.5), 0.034, -0.262, 0); et.bau(e);
      e.position.y = -0.285; a.add(e); a.position.set(0, 1.415, s * 0.212); a.rotation.x = -s * 0.07; this.g.add(a); this.arm.push(a); this.ellen.push(e);
    }
    this.arme(0.12); Arbeiter.alle.push(this);
  }
  /** Armwinkel; bei 0.12 hängen die Arme und schwingen beim Gehen mit */
  arme(w: number) { this.armZiel = w; const e = w === 0.12 ? 0.22 : 0.75; this.arm.forEach((a, i) => { a.rotation.z = w === 0.12 ? 0.02 : w - e * 0.48; this.ellen[i].rotation.z = e; }); }
  /** kniet (Pflastern) */
  knien(an: boolean) { this.kniet = an; }
  steh() { this.phase = this.gang = 0; this.bein.forEach((b, i) => { b.rotation.z = 0; this.knie[i].rotation.z = 0; }); this.arme(0.12); }
  /** Wie weit die Beine gerade auseinander sind (Prüfwerkzeug) */
  get spreiz() { return this.kniet ? 0 : Math.abs(this.bein[0].rotation.z - this.bein[1].rotation.z); }
  /** jedes Bild: wer nicht mehr geht, stellt die Füße zusammen */
  lebe(dt: number) {
    if (this.fest) return; if (this.kniet) { this.bein.forEach((b, i) => { b.rotation.z = i ? 0.15 : 1.35; this.knie[i].rotation.z = i ? -1.62 : -1.4; }); this.g.position.y = this.y0 - 0.415; this.los = false; this.gang = 0; return; } this.gang += ((this.los ? 1 : 0) - this.gang) * (1 - Math.exp(-dt * (this.los ? 14 : 9))); this.los = false; const w = Math.sin(this.phase) * 0.5 * this.gang * this.schwung;
    this.bein[0].rotation.z = w; this.bein[1].rotation.z = -w; const kn = Math.cos(this.phase) * this.gang * this.schwung; this.knie[0].rotation.z = -Math.max(0, kn) * 0.75 - 0.05 * this.gang; this.knie[1].rotation.z = -Math.max(0, -kn) * 0.75 - 0.05 * this.gang; this.g.position.y = this.y0 + Math.abs(Math.sin(this.phase)) * 0.02 * this.gang; if (this.armZiel === 0.12) { this.arm[0].rotation.z = 0.02 - w * 0.75; this.arm[1].rotation.z = 0.02 + w * 0.75; }
  }
  festStehen() { this.fest = true; }
  sitzen() { this.fest = true; this.bein.forEach((b, i) => { b.rotation.z = 1.4; this.knie[i].rotation.z = -1.25; }); this.arme(1.0); }
  stelle(x: number, z: number, k: number, y = 0, schwung = 1) {
    const d = Math.hypot(x - this.x, z - this.z); if (d > 1e-3) { this.phase += Math.min(0.5, d) * 4.2; this.los = true; } this.x = x; this.z = z; this.y0 = y; this.schwung = schwung; this.g.position.set(x, y, z); this.g.rotation.y = -k;
  }
}

/** Raupendumper mit Kippmulde vorn, Fahrer steht hinten auf dem Tritt */
export class Dumper extends Fahrzeug {
  private mulde = new THREE.Group(); private last: THREE.Mesh; private f = new Arbeiter(); private stollen: THREE.InstancedMesh; private weg = 0;
  constructor(erde: THREE.Material) {
    super(); const t = new Teil(), oval = (l: number, r: number): V2[] => [...Array.from({ length: 11 }, (_, i): V2 => { const a = Math.PI / 2 + (i / 10) * Math.PI; return [-l + Math.cos(a) * r, r + Math.sin(a) * r]; }), ...Array.from({ length: 11 }, (_, i): V2 => { const a = -Math.PI / 2 + (i / 10) * Math.PI; return [l + Math.cos(a) * r, r + Math.sin(a) * r]; })];
    for (const s of [-1, 1]) { t.ext(mat.gummi, oval(0.62, 0.2), 0.24, s * 0.4, 0.012); for (const x of [-0.62, 0.62]) t.zyl(mat.stahl, 0.13, 0.27, x, 0.2, s * 0.4); for (const x of [-0.3, 0, 0.3]) t.zyl(mat.stahl, 0.08, 0.27, x, 0.13, s * 0.4); }
    t.box(mat.dunkel, 1.5, 0.2, 0.56, 0, 0.36, 0, 0.04).ext(mat.gelb, [[-0.74, 0.44], [-0.12, 0.44], [-0.1, 0.74], [-0.16, 0.86], [-0.3, 0.95], [-0.62, 0.99], [-0.72, 0.94], [-0.76, 0.8]], 0.82, 0, 0.07).box(mat.gruen, 0.5, 0.07, 0.01, -0.44, 0.76, 0.412, 0.003).box(mat.gruen, 0.5, 0.07, 0.01, -0.44, 0.76, -0.412, 0.003).zyl(mat.blank, 0.028, 0.22, -0.2, 1.02, 0.28, 'y').zyl(mat.licht, 0.05, 0.03, -0.12, 0.8, 0.3, 'x').zyl(mat.licht, 0.05, 0.03, -0.12, 0.8, -0.3, 'x').zyl(mat.blank, 0.03, 0.5, 0.2, 0.52, 0, 'x').box(mat.dunkel, 0.03, 0.26, 0.5, -0.1, 0.66, 0, 0.01).box(mat.dunkel, 0.36, 0.05, 0.7, -0.95, 0.24, 0, 0.02).box(mat.dunkel, 0.16, 0.16, 0.5, -0.62, 1.05, 0, 0.03);
    for (const s of [-1, 1]) t.rohr(mat.dunkel, [[-0.62, 1.05, s * 0.16], [-0.68, 1.2, s * 0.18], [-0.74, 1.26, s * 0.2]], 0.018);
    for (let k = 0; k < 6; k++) for (const s of [-1, 1]) t.box(mat.dunkel, 0.2, 0.014, 0.012, -0.5, 0.54 + k * 0.035, s * 0.412, 0.003);
    t.bau(this.g);
    const m = new Teil(); for (const s of [-1, 1]) m.ext(mat.lade, [[-1.0, 0.1], [-0.05, 0], [0.32, 0.42], [0.28, 0.5], [-1.06, 0.56]], 0.045, s * 0.5, 0.008);
    m.ext(mat.lade, [[-1.0, 0.1], [-0.05, 0], [0.32, 0.42], [0.28, 0.44], [-0.07, 0.05], [-0.97, 0.15], [-1.03, 0.56], [-1.07, 0.56]], 0.98, 0, 0.004); m.bau(this.mulde); this.mulde.position.set(0.82, 0.5, 0); this.g.add(this.mulde);
    const lg = new THREE.SphereGeometry(1, 28, 14), p = lg.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), q = (v: number) => Math.sign(v) * Math.abs(v) ** 0.6, n = 1 + 0.08 * Math.sin(x * 11 + z * 6) * Math.sin(z * 9 + x * 4); p.setXYZ(i, q(x) * 0.56 - 0.4, 0.34 + Math.max(y, 0) * n * 0.34, q(z) * 0.44); } lg.computeVertexNormals();
    this.last = new THREE.Mesh(lg, (erde as THREE.MeshStandardMaterial).clone()); (this.last.material as THREE.MeshStandardMaterial).color.set(0x9a9791); this.last.castShadow = this.last.receiveShadow = true; this.mulde.add(this.last);
    this.stollen = new THREE.InstancedMesh(new THREE.BoxGeometry(0.035, 0.03, 0.24), mat.gummi, 60); this.stollen.frustumCulled = false; this.stollen.castShadow = true; this.g.add(this.stollen); this.ketten();
    this.f.steh(); this.f.arme(0.75); this.f.festStehen(); this.f.g.position.set(-0.98, 0.27, 0); this.g.add(this.f.g);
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
    super(); this.rad = 0.33; const lack = new THREE.MeshPhysicalMaterial({ color: 0x7d1f1c, roughness: 0.3, metalness: 0.3, clearcoat: 1, clearcoatRoughness: 0.06 }), t = new Teil(), { smoothstep: st, lerp: lp } = THREE.MathUtils, R = [-1.24, 1.27];
    const linie = (k: V2[]) => { const c = new THREE.SplineCurve(k.map((v) => new THREE.Vector2(...v))).getPoints(80); return (x: number) => { for (let i = 1; i < c.length; i++) if (c[i].x >= x) { const u = (x - c[i - 1].x) / (c[i].x - c[i - 1].x || 1); return lp(c[i - 1].y, c[i].y, u); } return c[c.length - 1].y; }; };
    const oben = linie([[-2.06, 0.72], [-1.98, 0.9], [-1.8, 0.985], [-1.2, 1.0], [0, 0.975], [0.95, 0.94], [1.5, 0.86], [1.85, 0.76], [2.02, 0.62], [2.08, 0.5]]), breit = (x: number) => 0.885 * (1 - 0.16 * Math.max(0, (Math.abs(x) - 1.2) / 0.88) ** 2.2) , unten = (x: number) => 0.235 + 0.1 * st(Math.abs(x), 1.7, 2.08);
    const xs: number[] = []; for (let i = 0; i <= 74; i++) xs.push(-2.06 + (4.14 * i) / 74);
    t.haut(lack, xs.map((x) => { const o = oben(x), w = breit(x); let u = unten(x); for (const c of R) { const d = Math.abs(x - c); if (d < 0.41) u = Math.max(u, 0.33 + Math.sqrt(0.41 ** 2 - d * d)); } const sch = o - 0.1, q = (y: number) => Math.max(u, y); return [[x, u, w * 0.965], [x, q(0.36), w * 0.985], [x, q(0.52), w], [x, q(0.62), w * 0.998], [x, q(0.72 * (sch / 0.88)), w * 0.985], [x, Math.max(u, sch), w * 0.965], [x, o - 0.045, w * 0.93], [x, o - 0.012, w * 0.84], [x, o, w * 0.6], [x, o + 0.008, w * 0.3], [x, o + 0.01, 0]].map((v) => v as [number, number, number]); }), true);
    const kappe = (x: number, s: number) => t.haut(lack, [0, 1].map((k) => { const o = oben(x), w = breit(x), u = unten(x); return [[0, u], [0.5, u], [1, u + 0.02]].map(([z, y]) => (k ? [x, y, z * w * 0.965] : [x, o, z * w * 0.6]) as [number, number, number])[s > 0 ? 'reverse' : 'slice'](); }), true); kappe(-2.06, 1); kappe(2.08, -1);
    // Glashaus: Scheiben, darüber Dachhaut und Säulen
    const dach = linie([[-1.92, 0.97], [-1.62, 1.22], [-1.3, 1.4], [-0.7, 1.475], [-0.1, 1.465], [0.3, 1.36], [0.72, 1.13], [1.06, 0.93]]), gh = (x: number, y: number) => lp(0.8, 0.585, st(y, 0.95, 1.5) * 0.55 + 0.45 * Math.max(0, (y - 0.95) / 0.53)), gx: number[] = []; for (let i = 0; i <= 40; i++) gx.push(-1.9 + (2.94 * i) / 40);
    const schnitt = (x: number, dy: number, ab: number): [number, number, number][] => { const h = dach(x) + dy, l: [number, number, number][] = [[x, h + 0.012, 0], [x, h + 0.008, 0.3], [x, h - 0.008, 0.5]]; for (const f of [0.965, 0.9, 0.7, 0.45, 0.2, 0]) { const y = lp(0.93, h, f); if (y >= ab) l.push([x, y, gh(x, y) + dy * 0.6]); else l.push([x, Math.max(ab, Math.min(h - 0.03, ab)), gh(x, ab) + dy * 0.6]); } return l.reverse(); };
    t.haut(mat.scheibe, gx.map((x) => schnitt(x, 0, 0.9)), true); t.haut(lack, gx.filter((x) => x > -1.42 && x < 0.24).map((x) => schnitt(x, 0.014, dach(x) - 0.055)), true);
    for (const s of [-1, 1]) {
      const saeule = (a: V2, b: V2, r: number, r2 = r) => { const p: [number, number, number][] = []; for (let i = 0; i <= 6; i++) { const u = i / 6, x = lp(a[0], b[0], u), y = lp(a[1], b[1], u); p.push([x, y, s * (gh(x, y) + 0.004)]); } t.rohr(lack, p, r); void r2; };
      saeule([1.0, 0.95], [0.2, 1.4], 0.026); saeule([-0.28, 0.95], [-0.38, 1.46], 0.024); saeule([-1.3, 0.96], [-1.22, 1.42], 0.03); saeule([-1.86, 1.0], [-1.34, 1.385], 0.036);
      t.box(lack, 0.17, 0.12, 0.16, 0.74, 1.03, s * 0.93, 0.05).box(mat.blank, 0.012, 0.09, 0.12, 0.655, 1.03, s * 0.93, 0.01);
      t.box(mat.licht, 0.16, 0.09, 0.32, 1.93, 0.665, s * 0.58, 0.04).box(mat.dunkel, 0.14, 0.12, 0.36, 1.92, 0.665, s * 0.58, 0.045).box(mat.rot, 0.1, 0.13, 0.34, -2.01, 0.8, s * 0.6, 0.035);
      for (const [x, l] of [[0.78, 0.5], [-0.3, 0.5], [-0.86, 0.3]]) t.box(mat.dunkel, 0.008, l, 0.01, x, 0.7, s * 0.883, 0.002); for (const x of [0.02, -0.78]) t.box(lack, 0.16, 0.028, 0.03, x, 0.82, s * 0.88, 0.01); t.box(mat.dunkel, 1.72, 0.09, 0.05, 0.02, 0.28, s * 0.85, 0.02);
      for (const c of R) t.zyl(mat.gummi, 0.4, 0.26, c, 0.33, s * 0.7, 'z', 0.4, 28);
    }
    t.box(mat.dunkel, 0.1, 0.13, 1.1, 2.03, 0.42, 0, 0.04).box(mat.blank, 0.02, 0.03, 0.5, 2.07, 0.57, 0, 0.008).box(mat.weiss, 0.02, 0.1, 0.46, -2.075, 0.62, 0, 0.005).box(mat.dunkel, 0.1, 0.14, 1.3, -2.02, 0.36, 0, 0.04).box(mat.dunkel, 3.5, 0.12, 1.4, 0, 0.29, 0, 0.03);
    t.bau(this.g);
    for (const x of R) for (const s of [-1, 1]) { const r = rad(0.33, 0.21, true); r.position.set(x, 0.33, s * 0.765); this.g.add(r); this.raeder.push(r); }
    geschnitten(this.g);
  }
}
