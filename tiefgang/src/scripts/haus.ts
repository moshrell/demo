// Wohnhaus aus Klinker, links und hinten aufgeschnitten: Keller, Wohnzimmer, Dach. Kellerwand mit allen Schichten der Abdichtung.
import * as THREE from 'three';
import { Teil, type V2 } from './bagger';
import { rnd } from './boden';

export const HAUS = { x0: -5, x1: 0.3, z0: -4, z1: -1.0, keller: -2.2, sohle: -2.45 };
const D = 0.36;

export class Haus {
  g = new THREE.Group();
  private fenster = new THREE.MeshStandardMaterial({ color: 0x24343c, roughness: 0.08, metalness: 0.35, emissive: 0xffc873, emissiveIntensity: 0 });
  private birne = new THREE.MeshStandardMaterial({ color: 0xfff1d0, emissive: 0xffd9a0, emissiveIntensity: 0 });
  private lampe = new THREE.PointLight(0xffcf94, 0, 5, 1.6);
  private nass: THREE.MeshBasicMaterial; private pfuetze: THREE.MeshPhysicalMaterial;
  private bitumen = new THREE.Group(); private daemm: THREE.Mesh[] = []; private noppen = new THREE.Group();
  private tropfen: THREE.InstancedMesh; private tp = Array.from({ length: 34 }, (_, i) => ({ t: (i / 34 + rnd() * 0.02) % 1, y: rnd(), v: 0.75 + rnd() * 0.5 }));

  constructor(klinker: THREE.Texture) {
    const S = (color: number, roughness: number, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
    const kl = new THREE.MeshStandardMaterial({ map: klinker, bumpMap: klinker, bumpScale: 1.4, roughness: 0.82 }), putz = S(0xa9a59b, 0.95), stoff = S(0xefe9dc, 0.9), terra = S(0xb0623c, 0.85), blatt = S(0x3f6f2a, 0.9), blume = S(0xd23a52, 0.7), sturz = S(0x8a4a3c, 0.85), sturz2 = S(0x743a31, 0.85), glas = new THREE.MeshPhysicalMaterial({ color: 0xbfd4dc, roughness: 0.02, transparent: true, opacity: 0.22, clearcoat: 1, depthWrite: false }), innen = S(0xe9e3d6, 0.95), beton = S(0x8f8d86, 0.9), holz = S(0x9a6b3f, 0.6), weiss = S(0xf2f0ea, 0.45), ziegel = S(0x4a4547, 0.5), dunkel = S(0x2b2e31, 0.6), zink = S(0x9aa0a4, 0.4, 0.7), kellerputz = S(0xc9c4b6, 0.95);
    const { x0, x1, z0, z1, keller, sohle } = HAUS, eg = 0.28, og = 2.72, traufe = 2.95, dach = 0.82;
    const wandMit = (pts: V2[], loch: V2[][], m: THREE.Material, dicke: number) => {
      const s = new THREE.Shape(pts.map((p) => new THREE.Vector2(...p))); for (const l of loch) s.holes.push(new THREE.Path(l.map((p) => new THREE.Vector2(...p))));
      const g = new THREE.ExtrudeGeometry(s, { depth: dicke, bevelEnabled: false }); const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o;
    };
    const rk = (a: number, b: number, c: number, d: number): V2[] => [[a, b], [c, b], [c, d], [a, d]];
    // Vorderwand: Klinker außen, Mauer innen
    const f1 = rk(-4.35, 1.1, -3.05, 2.35), f2 = rk(-1.75, 1.1, -0.65, 2.35);
    for (const [m, z, d] of [[kl, z1 - 0.12, 0.12], [innen, z1 - D, D - 0.121]] as const) { const o = wandMit(rk(x0, eg, m === innen ? x1 - 0.13 : x1, traufe), [f1, f2], m, d); o.position.z = z; this.g.add(o); }
    // rechte Wand mit Giebel und Haustür (Ortsachse u = -z)
    const eck = -z1 + 0.121, giebel: V2[] = [[eck, eg], [-z0, eg], [-z0, traufe + (z1 - z0) * dach], [eck, traufe + 0.121 * dach]], tuer = rk(2.1, eg + 0.001, 3.05, 2.42);
    for (const [m, x, d] of [[kl, x1 - 0.12, 0.12], [innen, x1 - D, D - 0.121]] as const) { const o = wandMit(giebel, [tuer], m, d); o.rotation.y = Math.PI / 2; o.position.x = x; this.g.add(o); }
    { const g = new THREE.PlaneGeometry(0.124, traufe - eg), uv = g.attributes.uv, p = g.attributes.position; for (let i = 0; i < uv.count; i++) uv.setXY(i, 1 - p.getX(i), p.getY(i) + (traufe + eg) / 2); g.rotateY(Math.PI / 2); const o = new THREE.Mesh(g, kl); o.position.set(x1 + 0.0025, (traufe + eg) / 2, z1 - 0.0605); o.castShadow = false; o.receiveShadow = true; this.g.add(o); }
    const t = new Teil();
    // Keller und Decken
    t.box(beton, x1 - x0, 0.25, z1 - z0, (x0 + x1) / 2, sohle + 0.125, (z0 + z1) / 2, 0.004);
    t.box(putz, x1 - x0, eg - keller, D, (x0 + x1) / 2, (eg + keller) / 2, z1 - D / 2, 0.004).box(putz, D, eg - keller, z1 - z0, x1 - D / 2, (eg + keller) / 2, (z0 + z1) / 2, 0.004);
    t.box(kellerputz, 0.012, eg - keller - 0.2, z1 - z0 - D, x1 - D - 0.006, (eg + keller) / 2 - 0.1, (z0 + z1 - D) / 2, 0.002);
    t.box(beton, x1 - x0 - D, 0.2, z1 - z0 - D, (x0 + x1 - D) / 2, eg - 0.1, (z0 + z1 - D) / 2, 0.004).box(holz, x1 - x0 - D, 0.02, z1 - z0 - D, (x0 + x1 - D) / 2, eg + 0.01, (z0 + z1 - D) / 2, 0.004);
    t.box(beton, x1 - x0 - 0.12, 0.2, z1 - z0 - 0.12, (x0 + x1 - 0.12) / 2, og + 0.1, (z0 + z1 - 0.12) / 2, 0.004);
    t.box(kellerputz, x1 - x0, eg - 0.2 - keller, 0.05, (x0 + x1) / 2, (eg - 0.2 + keller) / 2, z0 + 0.025, 0.002).box(innen, x1 - x0, og - eg, 0.05, (x0 + x1) / 2, (og + eg) / 2, z0 + 0.025, 0.002);
    // Fenster
    for (const [a, , c, d2, b] of [[-4.35, 0, -3.05, 2.35, 1.1], [-1.75, 0, -0.65, 2.35, 1.1]]) {
      const m = (a + c) / 2, h = (b + d2) / 2, z = z1 - 0.1;
      t.box(this.fenster, c - a - 0.06, d2 - b - 0.06, 0.02, m, h, z - 0.075, 0.004); t.box(glas, c - a - 0.1, d2 - b - 0.1, 0.008, m, h, z + 0.012, 0.002);
      for (const s of [-1, 1]) for (let k = 0; k < 4; k++) t.zyl(stoff, 0.032, d2 - b - 0.16, m + s * ((c - a) / 2 - 0.1 - k * 0.05), h, z - 0.045 + (k % 2) * 0.012, 'y', 0.032, 8);
      for (const s of [-1, 1]) t.box(weiss, 0.05, d2 - b - 0.12, 0.05, m + s * 0.062, h, z + 0.022, 0.012).box(weiss, 0.05, d2 - b - 0.12, 0.05, m + s * ((c - a) / 2 - 0.085), h, z + 0.022, 0.012); t.box(zink, 0.02, 0.12, 0.03, m + 0.06, h, z + 0.06, 0.006);
      for (let k = 0; k * 0.082 < c - a + 0.14; k++) t.box(k % 3 ? sturz : sturz2, 0.068, 0.235, 0.05, a - 0.035 + k * 0.082, d2 + 0.125, z1 - 0.018, 0.005); // Rollschicht über dem Fenster
      t.zyl(terra, 0.075, 0.13, m - 0.33, b + 0.07, z1 + 0.05, 'y', 0.06, 18).zyl(terra, 0.075, 0.13, m + 0.33, b + 0.07, z1 + 0.05, 'y', 0.06, 18); for (const q of [-0.33, 0.33]) for (let k = 0; k < 9; k++) { const w = k * 2.4, rr = 0.05 * Math.sqrt(k / 9) + 0.01; t.add(k % 3 ? blatt : blume, new THREE.SphereGeometry(k % 3 ? 0.045 : 0.032, 8, 6), m + q + Math.cos(w) * rr, b + 0.165 + (k % 3 ? 0 : 0.035), z1 + 0.05 + Math.sin(w) * rr); }
      for (const y of [b + 0.04, d2 - 0.04]) t.box(weiss, c - a, 0.08, 0.08, m, y, z, 0.012); for (const x of [a + 0.04, c - 0.04, m]) t.box(weiss, 0.08, d2 - b, 0.08, x, h, z, 0.012);
      t.box(zink, c - a + 0.16, 0.03, 0.2, m, b - 0.01, z1 + 0.02, 0.008);
    }
    // Haustür, Stufe, Vordach
    t.box(dunkel, 0.08, 2.1, 0.92, x1 - 0.1, eg + 1.06, -2.575, 0.02).box(this.fenster, 0.09, 1.3, 0.16, x1 - 0.095, eg + 1.2, -2.32, 0.01).zyl(zink, 0.014, 0.5, x1 - 0.03, eg + 1.1, -2.9, 'y');
    for (const z of [-2.095, -3.055]) t.box(weiss, 0.12, 2.16, 0.07, x1 - 0.045, eg + 1.07, z, 0.012); t.box(weiss, 0.12, 0.07, 1.03, x1 - 0.045, eg + 2.15, -2.575, 0.012);
    for (const y of [0.5, 1.15, 1.8]) t.box(zink, 0.012, 0.012, 0.5, x1 - 0.055, eg + y, -2.72, 0.003); t.box(zink, 0.05, 0.24, 0.32, x1 + 0.03, 1.5, -1.75, 0.012).box(dunkel, 0.012, 0.02, 0.24, x1 + 0.058, 1.56, -1.75, 0.003).zyl(dunkel, 0.05, 0.16, x1 + 0.09, 2.05, -1.75, 'y', 0.05, 18).zyl(this.birne, 0.042, 0.06, x1 + 0.09, 1.95, -1.75, 'y', 0.042, 18);
    t.box(S(0x5a4a3a, 1), 0.4, 0.02, 0.75, x1 + 0.34, eg + 0.012, -2.575, 0.004).box(zink, 0.012, 0.012, 1.4, x1 + 0.62, 2.62, -2.575, 0.003); for (const z of [-1.95, -3.2]) t.rohr(zink, [[x1 + 0.02, 2.98, z], [x1 + 0.6, 2.7, z]], 0.012);
    t.box(beton, 0.62, eg + 0.3, 1.3, x1 + 0.31, (eg - 0.3) / 2, -2.575, 0.02).box(zink, 0.7, 0.05, 1.4, x1 + 0.3, 2.68, -2.575, 0.02);
    // Einrichtung
    const sofa = S(0x4b6a6e, 0.9), kisten = [S(0xb0764a, 0.8), S(0xd9cdb4, 0.8), S(0x7d8c86, 0.8)];
    t.box(sofa, 0.85, 0.36, 1.7, -3.6, eg + 0.26, -2.7, 0.08).box(sofa, 0.24, 0.72, 1.7, -3.2, eg + 0.46, -2.7, 0.09).box(S(0xb99a6d, 0.95), 1.5, 0.02, 2.0, -4.2, eg + 0.03, -2.6, 0.005).box(holz, 0.5, 0.05, 0.9, -4.45, eg + 0.36, -2.7, 0.02).box(holz, 0.06, 0.32, 0.6, -4.45, eg + 0.18, -2.7, 0.01);
    for (const y of [keller + 0.5, keller + 1.0, keller + 1.5]) t.box(holz, 1.5, 0.04, 0.42, -2.6, y, z0 + 0.3, 0.01); for (const x of [-3.33, -1.87]) t.box(holz, 0.05, 1.75, 0.42, x, keller + 0.88, z0 + 0.3, 0.01);
    for (let k = 0; k < 9; k++) t.box(kisten[k % 3], 0.3, 0.24, 0.3, -3.05 + (k % 3) * 0.45, keller + 0.65 + Math.floor(k / 3) * 0.5, z0 + 0.3, 0.02);
    t.box(weiss, 0.6, 0.85, 0.6, -4.3, keller + 0.43, z0 + 0.36, 0.03).add(S(0x30383d, 0.2), new THREE.TorusGeometry(0.19, 0.035, 10, 28), -4.3, keller + 0.45, z0 + 0.67);
    t.zyl(dunkel, 0.008, 0.34, -3.4, eg - 0.36, -2.4, 'y').add(this.birne, new THREE.SphereGeometry(0.07, 16, 12), -3.4, eg - 0.56, -2.4);
    t.zyl(dunkel, 0.008, 0.4, -3.7, og - 0.2, -2.6, 'y').add(this.birne, new THREE.SphereGeometry(0.13, 18, 12), -3.7, og - 0.46, -2.6);
    this.lampe.position.set(-3.6, eg - 0.7, -2.3); this.g.add(this.lampe);
    // Dach
    const l = Math.hypot(z1 - z0 + 0.45, (z1 - z0 + 0.45) * dach), w = Math.atan(dach);
    const da = new Teil(); da.box(holz, x1 - x0 + 0.18, 0.14, l, 0, 0, 0, 0.01).bau(this.g);
    const platte = this.g.children[this.g.children.length - 1] as THREE.Mesh; const cy = traufe + ((z1 - z0) / 2 - 0.225) * dach + 0.06, cz = (z0 + z1 + 0.45) / 2; platte.position.set((x0 + x1) / 2 + 0.09, cy, cz); platte.rotation.x = w;
    const zg = new THREE.CylinderGeometry(0.16, 0.16, 0.36, 10, 1, true, -1.15, 2.3); zg.rotateX(-Math.PI / 2); zg.scale(1, 0.62, 1); zg.translate(0, -0.03, 0);
    const nx = 25, nz = Math.floor(l / 0.29), z = new THREE.InstancedMesh(zg, ziegel, nx * nz), m = new THREE.Matrix4(), c = new THREE.Color();
    (ziegel as THREE.MeshStandardMaterial).side = THREE.DoubleSide;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { m.makeRotationX(0.06); m.setPosition(-(x1 - x0 + 0.18) / 2 + 0.11 + i * 0.219, 0.085, l / 2 - 0.15 - j * 0.29); z.setMatrixAt(j * nx + i, m); const v = 0.78 + rnd() * 0.5; z.setColorAt(j * nx + i, c.setRGB(v * 1.03, v * 0.98, v * 0.98)); }
    z.castShadow = z.receiveShadow = true; platte.add(z);
    { // Aufbauten in Dachkoordinaten: x längs, y senkrecht zur Fläche, z zur Traufe
      const a = new Teil(), L = x1 - x0 + 0.18, klink = S(0x7a4236, 0.9); for (const s of [1]) a.box(zink, 0.05, 0.2, l + 0.02, s * (L / 2 + 0.01), 0.04, 0, 0.01);
      a.box(dunkel, 1.0, 0.13, 1.35, -1.25, 0.15, 0.15, 0.02).box(this.fenster, 0.84, 0.02, 1.18, -1.25, 0.212, 0.15, 0.005).box(glas, 0.86, 0.008, 1.2, -1.25, 0.226, 0.15, 0.002).box(zink, 1.1, 0.02, 0.16, -1.25, 0.17, 0.9, 0.006);
      for (let k = 0; k < 6; k++) a.box(zink, 0.02, 0.16, 0.02, -2.4 + k * 0.96, 0.18, l / 2 - 0.5, 0.004); for (const y of [0.17, 0.24]) a.zyl(zink, 0.011, L - 0.3, 0, y, l / 2 - 0.5, 'x', 0.011, 8);
      a.bau(platte); const sk = new Teil(), sx = 1.35, sz = -l / 2 + 0.85; void klink; const kg = new THREE.Group(); kg.position.set(sx, 0, sz); kg.rotation.x = -w;
      const kb = new THREE.BoxGeometry(0.52, 1.5, 0.46), uv = kb.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 0.5, uv.getY(i) * 1.5); const km = new THREE.Mesh(kb, kl); km.position.y = 0.45; km.castShadow = km.receiveShadow = true; kg.add(km);
      sk.box(beton, 0.64, 0.07, 0.58, 0, 1.23, 0, 0.015).zyl(terra, 0.1, 0.2, 0, 1.36, 0, 'y', 0.09, 20).box(zink, 0.6, 0.12, 0.54, 0, -0.02, 0, 0.01); sk.bau(kg); platte.add(kg);
    }
    const rin = new THREE.CylinderGeometry(0.075, 0.075, x1 - x0 + 0.2, 14, 1, true, Math.PI / 2, Math.PI); rin.rotateZ(Math.PI / 2); rin.rotateX(Math.PI / 2 * 0);
    const rz = zink.clone(); rz.side = THREE.DoubleSide; const ro = new THREE.Mesh(rin, rz); ro.rotation.x = Math.PI / 2; ro.position.set((x0 + x1) / 2 + 0.1, traufe - 0.38, z1 + 0.5); ro.castShadow = true; this.g.add(ro);
    t.rohr(zink, [[x1 + 0.06, traufe - 0.42, z1 + 0.5], [x1 + 0.06, traufe - 0.6, z1 + 0.16], [x1 + 0.06, traufe - 0.9, z1 + 0.07], [x1 + 0.06, 0.1, z1 + 0.07]], 0.04);
    t.bau(this.g);

    // Feuchte im Schnitt der Kellerwand, Pfütze
    const cv = document.createElement('canvas'); cv.width = 64; cv.height = 256; const q = cv.getContext('2d')!, gr = q.createLinearGradient(64, 0, 0, 0); gr.addColorStop(0, 'rgba(18,58,92,.95)'); gr.addColorStop(1, 'rgba(18,58,92,.35)'); q.fillStyle = gr; q.beginPath(); q.moveTo(64, 70); q.bezierCurveTo(30, 90, 20, 130, 0, 150); q.lineTo(0, 256); q.lineTo(64, 256); q.fill();
    this.nass = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, depthWrite: false, toneMapped: false });
    const nf = new THREE.Mesh(new THREE.PlaneGeometry(D, -sohle).rotateY(-Math.PI / 2), this.nass); nf.position.set(x0 - 0.012, sohle / 2, z1 - D / 2); this.g.add(nf);
    this.pfuetze = new THREE.MeshPhysicalMaterial({ color: 0x1b4560, roughness: 0.04, transparent: true, opacity: 0.75, depthWrite: false });
    const pf = new THREE.Mesh(new THREE.CircleGeometry(1, 40).rotateX(-Math.PI / 2).scale(1.15, 1, 0.55), this.pfuetze); pf.position.set(-4.05, keller + 0.006, z1 - D - 0.42); this.g.add(pf);
    // Schichten außen
    const zw = z1 + 0.012, hU = sohle + 0.06, hO = -0.02, hoehe = hO - hU;
    const bt = new Teil(); bt.box(S(0x0f1012, 0.32), x1 - x0 + 0.01, hoehe, 0.022, (x1 - x0) / 2, hU + hoehe / 2, 0, 0.004).bau(this.bitumen); this.bitumen.position.set(x0 - 0.004, 0, zw); this.g.add(this.bitumen);
    const xps = S(0x9fc7d8, 0.8); for (let r = 0; r < 4; r++) for (let k = 0; k < 5; k++) { const b = 1.06, h = hoehe / 4, o = new THREE.Mesh(new THREE.BoxGeometry(b - 0.008, h - 0.008, 0.1), xps); o.position.set(x0 + b * (k + 0.5) - 0.004, hU + h * (r + 0.5), zw + 0.064); o.castShadow = o.receiveShadow = true; this.daemm.push(o); this.g.add(o); }
    const nb = new Teil(), nm = S(0x3a2418, 0.6); nb.box(nm, x1 - x0 + 0.01, hoehe, 0.012, (x1 - x0) / 2, hU + hoehe / 2, 0, 0.002).bau(this.noppen);
    const ng = new THREE.CylinderGeometry(0.016, 0.026, 0.02, 8).rotateX(Math.PI / 2), nn = 48 * 21, ni = new THREE.InstancedMesh(ng, nm, nn); for (let i = 0; i < nn; i++) { m.makeTranslation(0.05 + (i % 48) * 0.11 + (Math.floor(i / 48) % 2) * 0.055, hU + 0.06 + Math.floor(i / 48) * 0.112, 0.014); ni.setMatrixAt(i, m); }
    ni.castShadow = true; this.noppen.add(ni); this.noppen.position.set(x0 - 0.004, 0, zw + 0.13); this.g.add(this.noppen);
    // Tropfen im Schnitt: laufen durch den Boden zur Wand
    const tg = new THREE.SphereGeometry(0.034, 12, 10); tg.scale(1, 1.35, 1); this.tropfen = new THREE.InstancedMesh(tg, new THREE.MeshPhysicalMaterial({ color: 0x1580d8, roughness: 0.08, clearcoat: 1, emissive: 0x0a4a86, emissiveIntensity: 0.45 }), 34); this.tropfen.name = 'tropfen'; this.tropfen.frustumCulled = false; this.g.add(this.tropfen);
    this.neu();
  }
  neu() { this.feucht(0); this.licht(0); this.dichten(0); this.daemmen(0); this.noppe(0); this.tropfen.visible = false; }
  licht(v: number) { this.fenster.emissiveIntensity = v * 0.95; this.birne.emissiveIntensity = v * 3; this.lampe.intensity = v * 9; }
  feucht(v: number) { this.nass.opacity = v; this.pfuetze.opacity = v * 0.75; }
  dichten(u: number) { this.bitumen.visible = u > 0.001; this.bitumen.scale.x = Math.max(0.001, u); }
  daemmen(u: number) { this.daemm.forEach((o, i) => { const k = THREE.MathUtils.clamp(u * (this.daemm.length + 3) - i, 0, 3) / 3; o.visible = k > 0; o.userData.y ??= o.position.y; o.position.set(o.position.x, o.userData.y + (1 - k) ** 2 * 0.7, HAUS.z1 + 0.076); }); }
  /** z-Versatz: ohne Dämmung liegt die Noppenbahn direkt auf dem Bitumen */
  noppe(u: number, ohneDaemmung = false) { this.noppen.visible = u > 0.001; this.noppen.scale.x = Math.max(0.001, u); this.noppen.position.z = HAUS.z1 + 0.012 + (ohneDaemmung ? 0.024 : 0.13); }
  /** wand: 1 = Wasser drückt in die Wand, 0 = läuft außen zur Drainage */
  regnen(dt: number, an: boolean, wand: number, bodenBei: (z: number) => number) {
    this.tropfen.visible = an; if (!an) return; const m = new THREE.Matrix4(), v = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    this.tp.forEach((d, i) => {
      d.t += dt * 0.24 * d.v; if (d.t > 1) { d.t -= 1; d.y = rnd(); }
      const ziel = -0.75 - d.y * 1.5, zs = 1.5 - d.y * 0.5, u = d.t; let z: number, y: number;
      if (wand > 0.5) { z = THREE.MathUtils.lerp(zs, HAUS.z1 - 0.2, Math.min(1, u * 1.15)); y = THREE.MathUtils.lerp(-0.12, ziel, Math.min(1, u * 1.15) ** 0.8); }
      else { const a = Math.min(1, u / 0.55), b = Math.max(0, (u - 0.55) / 0.45), rz = HAUS.z1 + 0.24; z = THREE.MathUtils.lerp(zs, rz, a); y = THREE.MathUtils.lerp(-0.12, ziel * 0.7, a ** 0.8); y = THREE.MathUtils.lerp(y, -2.22, b * b); }
      const k = Math.min(1, u * 8, (1 - u) * 6) * (y < bodenBei(z) - 0.03 || z < HAUS.z1 ? 1 : 0);
      m.compose(v.set(HAUS.x0 - 0.03, y, z), q, s.setScalar(Math.max(0.001, k))); this.tropfen.setMatrixAt(i, m);
    });
    this.tropfen.instanceMatrix.needsUpdate = true;
  }
}
