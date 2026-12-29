// Quersteher-Challenge: die 3D-Welt (three.js). Nasser Nachtparkplatz mit Neonkante, Sechseck-Toren und Waschstraße.
// Maße: Simulation × U = Meter. Simulation x → x, Simulation y → z, Höhe → y.
import {
  BufferGeometry, Float32BufferAttribute, Mesh, Group, Scene, InstancedMesh, Object3D, Color, Points, Vector2, Vector3,
  MeshBasicMaterial, MeshStandardMaterial, ShaderMaterial, AdditiveBlending, NormalBlending, DoubleSide, BackSide, FogExp2,
  PlaneGeometry, BoxGeometry, ConeGeometry, CylinderGeometry, TorusGeometry, SphereGeometry, ShapeGeometry, Shape, Path,
  HemisphereLight, DirectionalLight, PMREMGenerator, DynamicDrawUsage, ShapeUtils,
} from 'three';
import { edge, W, WALL, PADS, TUNNEL, rand } from './track.js';
import * as T from './texturen.js';

export const U = 0.11;
export const CYAN = '#35f2ff', PINK = '#ff4fb8', HEXW = '#e9fbff';
const V3 = (x, y, z) => new Vector3(x, y, z);

/* ---------- kleine Bauhelfer ---------- */
function geo(pos, uv, idx) { const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(pos, 3)); if (uv) g.setAttribute('uv', new Float32BufferAttribute(uv, 2)); if (idx) g.setIndex(idx); g.computeVertexNormals(); return g; }
// Band um die ganze Strecke: zwei Kanten (Querlage a/b, Höhe ya/yb), v läuft mit der Strecke
function band(tr, a, b, ya, yb, vScale = 0.1, uSpan = 1) {
  const pos = [], uv = [], idx = [];
  const an = (o, i) => (typeof o === 'function' ? o((i % tr.N) * tr.ds) : o);   // Querlage fest oder abhängig von der Strecke
  for (let i = 0; i <= tr.N; i++) {
    const [x1, y1] = edge(tr, i, 1, an(a, i)), [x2, y2] = edge(tr, i, 1, an(b, i)), v = i * tr.ds * U * vScale;
    pos.push(x1 * U, ya, y1 * U, x2 * U, yb, y2 * U); uv.push(0, v, uSpan, v);
    if (i) { const k = i * 2; idx.push(k - 2, k, k - 1, k - 1, k, k + 1); }
  }
  return geo(pos, uv, idx);
}
// Punkte mit eigener Größe, Farbe und Deckkraft (Rauch, Funken, Lichtscheine)
class Punkte {
  constructor(n, tex, additive, order = 6) {
    this.n = n; this.p = new Float32Array(n * 3); this.s = new Float32Array(n); this.c = new Float32Array(n * 4);
    const g = new BufferGeometry(); this.g = g;
    g.setAttribute('position', new Float32BufferAttribute(this.p, 3)); g.setAttribute('gr', new Float32BufferAttribute(this.s, 1)); g.setAttribute('fa', new Float32BufferAttribute(this.c, 4));
    this.p = g.attributes.position.array; this.s = g.attributes.gr.array; this.c = g.attributes.fa.array;
    this.mat = new ShaderMaterial({
      uniforms: { t: { value: tex }, h: { value: 800 } }, transparent: true, depthWrite: false, blending: additive ? AdditiveBlending : NormalBlending,
      vertexShader: 'attribute float gr; attribute vec4 fa; varying vec4 f; uniform float h; void main(){ vec4 m = modelViewMatrix * vec4(position,1.); f = fa; f.a *= smoothstep(.6, 2.6, -m.z) * exp(m.z * .009); gl_PointSize = clamp(gr * h / max(.1,-m.z), 0., 420.); gl_Position = projectionMatrix * m; }',
      fragmentShader: 'uniform sampler2D t; varying vec4 f; void main(){ vec4 q = texture2D(t, gl_PointCoord); gl_FragColor = vec4(f.rgb, f.a * q.a); if (gl_FragColor.a < .004) discard; }',
    });
    this.o = new Points(g, this.mat); this.o.frustumCulled = false; this.o.renderOrder = order;
  }
  set(i, x, y, z, size, col, a) { this.p[i * 3] = x; this.p[i * 3 + 1] = y; this.p[i * 3 + 2] = z; this.s[i] = size; this.c[i * 4] = col.r; this.c[i * 4 + 1] = col.g; this.c[i * 4 + 2] = col.b; this.c[i * 4 + 3] = a; }
  flush() { for (const k of ['position', 'gr', 'fa']) this.g.attributes[k].needsUpdate = true; }
}
// Partikel mit Lebensdauer
export class Wolke {
  constructor(n, tex, additive) { this.P = new Punkte(n, tex, additive, additive ? 8 : 7); this.o = this.P.o; this.l = Array.from({ length: n }, () => ({ t: 1, d: 0 })); this.k = 0; }
  add(x, y, z, vx, vy, vz, d, s0, s1, col, a, g = 0) { const q = this.l[this.k]; this.k = (this.k + 1) % this.l.length; Object.assign(q, { x, y, z, vx, vy, vz, t: 0, d, s0, s1, col, a, g }); }
  step(dt) {
    this.l.forEach((q, i) => {
      if (q.t >= q.d) { this.P.s[i] = 0; this.P.c[i * 4 + 3] = 0; return; }
      q.t += dt; const u = Math.min(1, q.t / q.d); q.vy -= q.g * dt; q.x += q.vx * dt; q.y = Math.max(0.03, q.y + q.vy * dt); q.z += q.vz * dt; const f = Math.exp(-1.6 * dt); q.vx *= f; q.vz *= f;
      this.P.set(i, q.x, q.y, q.z, q.s0 + (q.s1 - q.s0) * u, q.col, q.a * (1 - u) * Math.min(1, u * 8));
    });
    this.P.flush();
  }
  clear() { for (const q of this.l) q.t = q.d; }
}

/* ---------- Welt ---------- */
export function baueWelt(tr, renderer, deko) {
  const scene = new Scene(); const spiegel = new Group(); spiegel.scale.y = -1; scene.add(spiegel);
  const nebel = new Color('#0c1a24'); scene.background = nebel; scene.fog = new FogExp2(nebel, 0.0085);
  const both = (m) => { scene.add(m); const c = m.clone(); spiegel.add(c); return m; };
  const mitte = V3(1280 * U, 0, 380 * U), freiHalten = [];
  const r = T.rng(4711);
  const tex = { schein: T.schein(), verlauf: T.verlauf(), auslauf: T.auslauf(), winkel: T.winkel(), nass: T.naesse() };

  // Himmel (untere Hälfte = Spiegelbild) und Sterne
  const sky = new Mesh(new SphereGeometry(420, 24, 24), new MeshBasicMaterial({ map: T.himmel(), side: BackSide, fog: false, depthWrite: false })); sky.renderOrder = -5; scene.add(sky);

  // Umgebung für Lack-Reflexe: dunkler Raum mit Lichtbändern
  {
    const s = new Scene(); s.background = new Color('#0a1218');
    const lm = (c, k) => new MeshBasicMaterial({ color: new Color(c).multiplyScalar(k), side: DoubleSide });
    const add = (c, k, w, h, x, y, z) => { const m = new Mesh(new PlaneGeometry(w, h), lm(c, k)); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    for (let i = -3; i <= 3; i++) add(HEXW, 9, 0.7, 9, i * 3.2, 8, 0);
    add(CYAN, 9, 16, 0.32, 0, 0.9, -9); add(PINK, 9, 16, 0.32, 0, 0.9, 9); add('#dfeaf2', 1.3, 22, 2.2, 0, 5.2, -9); add('#dfeaf2', 1.3, 22, 2.2, 0, 5.2, 9); add('#ffb46a', 3, 6, 1.2, 10, 2.5, 3); add('#4a7488', 0.9, 30, 5, -12, 2, 0);
    const pm = new PMREMGenerator(renderer); scene.environment = pm.fromScene(s, 0.03).texture; scene.environmentIntensity = 0.75; pm.dispose();
  }
  scene.add(new HemisphereLight('#8fc4dc', '#1a1420', 0.9)); const mond = new DirectionalLight('#9fd6ff', 0.9); mond.position.set(-60, 90, -40); scene.add(mond, mond.target);

  /* Boden: Fahrbahn und Platz stoßen aneinander, beide leicht durchsichtig, darunter liegt die gespiegelte Szene */
  const uvWelt = (g, k) => { const p = g.attributes.position, a = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { a[i * 2] = p.getX(i) * k; a[i * 2 + 1] = p.getZ(i) * k; } g.setAttribute('uv', new Float32BufferAttribute(a, 2)); return g; };
  const boden = (hell, rough) => new MeshStandardMaterial({ map: T.asphalt(hell), alphaMap: tex.nass, transparent: true, roughness: rough, metalness: 0, envMapIntensity: 0.25 });
  const fahr = new Mesh(uvWelt(band(tr, W / 2, -W / 2, 0, 0), 1 / 26), boden(48, 0.5)); fahr.renderOrder = 1; scene.add(fahr);
  {
    const ring = (side) => tr.pts.map((_, i) => { const [x, y] = edge(tr, i, side, W / 2); return new Vector2(x * U, -y * U); });
    const aussen = ring(-1), innen = ring(1); const gross = Math.abs(ShapeUtils.area(aussen)) > Math.abs(ShapeUtils.area(innen)) ? aussen : innen; const klein = gross === aussen ? innen : aussen;
    const sh = new Shape(); const S = 330; sh.moveTo(mitte.x - S, -mitte.z - S); sh.lineTo(mitte.x + S, -mitte.z - S); sh.lineTo(mitte.x + S, -mitte.z + S); sh.lineTo(mitte.x - S, -mitte.z + S); sh.closePath(); sh.holes.push(new Path(gross));
    const mat = boden(30, 0.62);
    for (const s of [sh, new Shape(klein)]) { const g = new ShapeGeometry(s); g.rotateX(-Math.PI / 2); const m = new Mesh(uvWelt(g, 1 / 26), mat); m.renderOrder = 1; scene.add(m); }
  }
  const farb = (c, o = {}) => new MeshBasicMaterial({ color: c, ...o });
  const auf = (c, map, o = {}) => new MeshBasicMaterial({ color: c, map, transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide, ...o });
  const flach = (m, ord = 3) => { m.renderOrder = ord; scene.add(m); return m; };
  // Linien
  flach(new Mesh(band(tr, W / 2 - 5, W / 2 - 8, 0.012, 0.012), farb('#c9d6da', { transparent: true, opacity: 0.55 })), 2);
  flach(new Mesh(band(tr, -W / 2 + 5, -W / 2 + 8, 0.012, 0.012), farb('#c9d6da', { transparent: true, opacity: 0.55, side: DoubleSide })), 2);
  { // Mittelstriche
    const pos = [], idx = []; let k = 0; for (let i = 0; i < tr.N; i += 7) { for (const j of [i, i + 3]) for (const o of [1.6, -1.6]) { const [x, y] = edge(tr, j, 1, o); pos.push(x * U, 0.013, y * U); } idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); k += 4; }
    flach(new Mesh(geo(pos, null, idx), farb('#c9d6da', { transparent: true, opacity: 0.4, side: DoubleSide })), 2);
  }
  // Neonkante: Leuchtband, Schein auf dem Asphalt; links Cyan, rechts Pink (in Fahrtrichtung)
  for (const [seite, col] of [[-1, CYAN], [1, PINK]]) {
    const o = seite * (W / 2 + 6);
    both(new Mesh(band(tr, o, o, 0.1, 0.2), farb(new Color(col).lerp(new Color('#fff'), 0.35), { side: DoubleSide })));
    scene.add(new Mesh(band(tr, o, o, 0, 0.1), farb('#0a1016', { side: DoubleSide })));
    flach(new Mesh(band(tr, o, o - seite * 52, 0.02, 0.02), auf(col, tex.auslauf, { opacity: 0.9 })));
    flach(new Mesh(band(tr, o, o + seite * 34, 0.02, 0.02), auf(col, tex.auslauf, { opacity: 0.4 })));
    flach(new Mesh(band(tr, o, o, -0.3, 0.6), auf(col, tex.verlauf, { opacity: 0.5 })), 5);
    // Mauer am Ende des Auslaufs
    const w2 = (s) => seite * (rand(s) + 12); scene.add(new Mesh(band(tr, w2, w2, 0, 0.85), new MeshStandardMaterial({ color: '#26323a', roughness: 0.9, side: DoubleSide })));
    both(new Mesh(band(tr, w2, w2, 0.85, 0.92), farb('#3b5a68', { side: DoubleSide })));
  }

  /* Sechseck-Tore (wie die Decke in der Box) */
  const stuetzen = [];   // alles, was am Boden steht: der Test prüft, dass nichts davon befahrbar ist
  const balken = [], halo = [], O = new Object3D();
  const quer = (s) => { const i = Math.round(s / tr.ds) % tr.N, p = tr.pts[i]; return { p, i, x: p.x * U, z: p.y * U, rot: -p.th - Math.PI / 2 }; };
  function tor(s, col, unten, seit, oben, h, dick = 0.17, hell = 1) {
    const q = quer(s); const pts = [[-unten, 0], [-seit, h * 0.5], [-oben, h], [oben, h], [seit, h * 0.5], [unten, 0]];
    for (const e of [-1, 1]) stuetzen.push(['Tor ' + s, q.x + q.p.nx * e * unten, q.z + q.p.ny * e * unten]);
    const g = new Group(); g.position.set(q.x, 0, q.z); g.rotation.y = q.rot; g.updateMatrixWorld();
    for (let i = 0; i < 5; i++) { const [a, b] = pts[i], [c, d] = pts[i + 1]; const L = Math.hypot(c - a, d - b); O.position.set((a + c) / 2, (b + d) / 2, 0); O.rotation.set(0, 0, Math.atan2(d - b, c - a)); O.scale.set(L * 0.955, dick, dick); O.updateMatrix(); balken.push([O.matrix.clone().premultiply(g.matrixWorld), col]); O.scale.set(L * 1.02, dick * 11, 1); O.updateMatrix(); halo.push([O.matrix.clone().premultiply(g.matrixWorld), new Color(col).multiplyScalar(hell)]); }
    return g;
  }
  const start = tor(250, HEXW, 15.6, 17, 9.4, 8, 0.26);
  const torS = [700, 1290, 2060, 2560, 2980, 4120, 4700, 5120, 5560]; torS.forEach((s, i) => tor(s, i % 3 === 0 ? HEXW : i % 3 === 1 ? CYAN : PINK, 15.6, 16.8, 9.6, 7.4, 0.2));
  for (let s = TUNNEL[0], i = 0; s <= TUNNEL[1]; s += 31, i++) tor(s, i % 4 === 2 ? PINK : i % 4 === 0 ? CYAN : HEXW, 10.7, 11.5, 8, 6.4, 0.13, 0.4);
  const inst = (g, m, list, ord) => { const im = new InstancedMesh(g, m, list.length); list.forEach(([mx, c], i) => { im.setMatrixAt(i, mx); if (c) im.setColorAt(i, new Color(c)); }); im.frustumCulled = false; if (ord) im.renderOrder = ord; return im; };
  both(inst(new BoxGeometry(1, 1, 1), farb('#fff'), balken));
  { const t = tex.verlauf.clone(); t.rotation = Math.PI / 2; t.center.set(0.5, 0.5); t.needsUpdate = true; scene.add(inst(new PlaneGeometry(1, 1), auf('#fff', t, { opacity: 0.5 }), halo, 5)); }
  const schild = (tx, w, h, x, y, z, rot, ord) => { const m = new Mesh(new PlaneGeometry(w, h), farb('#fff', { map: tx })); m.position.set(x, y, z); m.rotation.y = rot; if (ord) m.renderOrder = ord; both(m); const h2 = new Mesh(new PlaneGeometry(w, h), farb('#0b1218')); h2.position.copy(m.position); h2.rotation.y = rot + Math.PI; both(h2); return m; };
  { const q = quer(250); schild(T.schrift('GLANZLEISTUNG', { farbe: '#ffd9ef', kante: PINK }), 13.4, 2.1, q.x, 5.9, q.z, q.rot); }
  { const q = quer(TUNNEL[0] - 14); schild(T.schrift('WASCHSTRASSE'), 9.4, 1.47, q.x, 7.3, q.z, q.rot); }

  /* Waschstraße: Bürsten, Glaswände, Schaum */
  const buersten = [];
  { const g = new CylinderGeometry(0.75, 0.75, 4.2, 14, 1, true); const m1 = farb('#fff', { map: T.buerste('#ff5fc0', '#8a1c62') }), m2 = farb('#fff', { map: T.buerste('#35e6f5', '#0d5f78') });
    for (const m of [m1, m2]) { m.map.repeat.set(3, 3); }
    let n = 0; for (let s = TUNNEL[0] + 60; s < TUNNEL[1] - 30; s += 62, n++) for (const side of [1, -1]) { const [x, y] = edge(tr, Math.round(s / tr.ds), side, W / 2 + 15); const b = new Mesh(g, n % 2 ? m1 : m2); b.position.set(x * U, 2.1, y * U); both(b); buersten.push(b); }
    const glas = auf('#2d8aa0', null, { opacity: 0.16 }); const i0 = Math.round(TUNNEL[0] / tr.ds), i1 = Math.round(TUNNEL[1] / tr.ds);
    for (const side of [1, -1]) { const pos = [], idx = []; for (let i = i0, k = 0; i <= i1; i++, k++) { const [x, y] = edge(tr, i, side, W / 2 + 18); pos.push(x * U, 0, y * U, x * U, 4.6, y * U); if (k) idx.push(2 * k - 2, 2 * k, 2 * k - 1, 2 * k - 1, 2 * k, 2 * k + 1); } const m = new Mesh(geo(pos, null, idx), glas); m.renderOrder = 5; scene.add(m); }
  }

  /* Schub-Felder */
  const padMat = auf('#7df7ff', tex.winkel, { opacity: 0.95 }); tex.winkel.repeat.set(1, 1);
  for (const p of PADS) { const q = quer(p.s + p.len / 2); const m = new Mesh(new PlaneGeometry(p.len * U, p.w * U), padMat); const [x, y] = edge(tr, q.i, 1, p.lat); m.position.set(x * U, 0.03, y * U); m.rotation.set(-Math.PI / 2, 0, -q.p.th); m.renderOrder = 4; const uv = m.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * 2.4); scene.add(m);
    const g = new Mesh(new PlaneGeometry(p.len * U * 1.5, p.w * U * 2.2), auf(CYAN, tex.schein, { opacity: 0.45 })); g.position.copy(m.position); g.position.y = 0.025; g.rotation.copy(m.rotation); g.renderOrder = 3; scene.add(g); }
  { const q = quer(0); const m = new Mesh(new PlaneGeometry(W * U, 2), farb('#fff', { map: T.karo() })); m.position.set(q.x, 0.015, q.z); m.rotation.set(-Math.PI / 2, 0, q.rot, 'YXZ'); m.rotation.order = 'YXZ'; m.rotation.set(-Math.PI / 2, q.rot, 0); m.renderOrder = 3; m.material.transparent = true; m.material.opacity = 0.9; scene.add(m); }

  /* Laternen */
  const lampen = new Punkte(deko.lamps.length * 2 + 2, tex.schein, true, 6); const warm = new Color('#ffc27a'), kalt = new Color('#bfeaff');
  { const M = [], K = [], Pz = []; deko.lamps.forEach((l, i) => { const x = l.x * U, z = l.y * U, c = i % 4 === 0 ? kalt : warm; O.rotation.set(0, 0, 0); O.position.set(x, 3.4, z); O.scale.set(0.12, 6.8, 0.12); O.updateMatrix(); M.push([O.matrix.clone()]); O.position.set(x, 6.8, z); O.scale.set(0.9, 0.14, 0.4); O.updateMatrix(); K.push([O.matrix.clone(), c]); O.rotation.set(-Math.PI / 2, 0, 0); O.position.set(x, 0.022, z); O.scale.set(17, 17, 1); O.updateMatrix(); Pz.push([O.matrix.clone(), c]); lampen.set(i * 2, x, 6.7, z, 3.4, c, 0.75); lampen.set(i * 2 + 1, x, -6.7, z, 3.2, c, 0.6); });
    scene.add(inst(new BoxGeometry(1, 1, 1), new MeshStandardMaterial({ color: '#39464e', roughness: 0.6 }), M)); both(inst(new BoxGeometry(1, 1, 1), farb('#fff'), K)); scene.add(inst(new PlaneGeometry(1, 1), auf('#fff', tex.schein, { opacity: 0.34 }), Pz, 3)); lampen.flush(); scene.add(lampen.o); }

  /* Kurventafeln, Reifenstapel */
  { const L = [], R = []; for (let i = 0; i < tr.N; i += 5) { const k = tr.pts[i].k; if (Math.abs(k) < 1 / 400) continue; const p = tr.pts[i], s = k > 0 ? -1 : 1, off = W / 2 + WALL + 18; const kx = p.x + p.nx * s * off, ky = p.y + p.ny * s * off; if (!tr.pts.every((q, j) => Math.hypot(q.x - kx, q.y - ky) > rand(j * tr.ds) + 14)) continue; stuetzen.push(['Kurventafel', kx * U, ky * U]); O.position.set((p.x + p.nx * s * off) * U, 1.5, (p.y + p.ny * s * off) * U); O.rotation.set(0, -p.th - Math.PI / 2 + s * 0.35, 0); O.scale.set(k > 0 ? 1.25 : -1.25, 1.25, 1); O.updateMatrix(); (k > 0 ? R : L).push([O.matrix.clone()]); }
    const m = farb('#fff', { map: T.tafel(), side: DoubleSide }), all = [...L, ...R]; both(inst(new PlaneGeometry(1, 1), m, all)); }
  { const g = new TorusGeometry(0.42, 0.2, 6, 12); g.rotateX(Math.PI / 2); const M = []; for (const t of deko.tires) for (let k = 0; k < 3; k++) { O.position.set(t.x * U, 0.2 + k * 0.38, t.y * U); O.rotation.set(0, 0, 0); O.scale.setScalar(1); O.updateMatrix(); M.push([O.matrix.clone(), (t.w + k) % 2 ? '#c9ced2' : '#22272c']); } scene.add(inst(g, new MeshStandardMaterial({ roughness: 0.9 }), M)); }

  /* Leuchttafeln: am Ende der Geraden, quer zur Blickrichtung */
  const tafel = (s, vor, seit, text, o = {}, w = 15) => { const q = quer(s), x = q.x + q.p.hx * vor + q.p.nx * seit, z = q.z + q.p.hy * vor + q.p.ny * seit; freiHalten.push([x, z], [x - q.p.hx * 16, z - q.p.hy * 16]); schild(T.schrift(text, { h: 256, size: 150, ...o }), w, w / 4, x, 7.2, z, q.rot); for (const e of [-1, 1]) { const m = new Mesh(new BoxGeometry(0.3, 6, 0.3), farb('#16222a')); m.position.set(x - q.p.nx * e * w * 0.36, 2.8, z - q.p.ny * e * w * 0.36); stuetzen.push([text, m.position.x, m.position.z]); scene.add(m); } };
  tafel(2180, 58, -2, 'FELGEN'); tafel(2950, 44, -22, 'LACK', { farbe: '#ffd9ef', kante: PINK }); tafel(4300, 36, -18, 'INNENRAUM'); tafel(4950, 58, -2, 'FOLIE', { farbe: '#ffd9ef', kante: PINK }); tafel(1000, 52, -22, 'OZON');

  /* Häuser ringsum */
  {
    const pos = [], uv = [], idx = []; let n = 0; const dach = [], dIdx = [];
    const nah = (x, z) => { let m = 1e9; for (let i = 0; i < tr.N; i += 6) { const p = tr.pts[i]; m = Math.min(m, Math.hypot(p.x * U - x, p.y * U - z)); } return m; };
    for (let gx = -150; gx < 440; gx += 21) for (let gz = -150; gz < 250; gz += 21) {
      const x = gx + (r() - 0.5) * 8, z = gz + (r() - 0.5) * 8, d = nah(x, z); if (d < 38 || d > 124 || r() < 0.18 || freiHalten.some(([a, b]) => Math.hypot(a - x, b - z) < 19)) continue;
      const sx = 5 + r() * 5, sz = 5 + r() * 5, h = (d > 60 ? 12 : 7) + r() * r() * 34, c = [[-sx, -sz], [sx, -sz], [sx, sz], [-sx, sz]], u0 = Math.floor(r() * 8) / 8, v0 = Math.floor(r() * 16) / 16;
      for (let f = 0; f < 4; f++) { const a = c[f], b = c[(f + 1) % 4], w = Math.hypot(b[0] - a[0], b[1] - a[1]); const uu = Math.round(w / 2.6) / 8, vv = Math.round(h / 3) / 16; pos.push(x + a[0], 0, z + a[1], x + b[0], 0, z + b[1], x + b[0], h, z + b[1], x + a[0], h, z + a[1]); uv.push(u0, v0, u0 + uu, v0, u0 + uu, v0 + vv, u0, v0 + vv); idx.push(n, n + 2, n + 1, n, n + 3, n + 2); n += 4; }
      const k = dach.length / 3; for (const a of c) dach.push(x + a[0], h, z + a[1]); dIdx.push(k, k + 2, k + 1, k, k + 3, k + 2);
    }
    both(new Mesh(geo(pos, uv, idx), farb('#cfe3ee', { map: T.fenster(), side: DoubleSide }))); scene.add(new Mesh(geo(dach, null, dIdx), farb('#0c151c', { side: DoubleSide })));
  }
  /* Hütchen */
  const nC = Math.ceil(tr.N / 8) * 2 + 8; const hut = [[new ConeGeometry(0.24, 0.72, 10), '#ff6a1f', 0.42], [new CylinderGeometry(0.135, 0.175, 0.14, 10, 1, true), '#fff', 0.46], [new BoxGeometry(0.56, 0.06, 0.56), '#d9480f', 0.03]].map(([g, c, y]) => { g.translate(0, y, 0); const m = new InstancedMesh(g, new MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: c === '#fff' ? 0.75 : 0.42, roughness: 0.6 }), nC); m.instanceMatrix.setUsage(DynamicDrawUsage); m.frustumCulled = false; scene.add(m); return m; });
  function setHut(i, x, y, z, a, b) { O.position.set(x, y, z); O.rotation.set(a, 0, b); O.scale.setScalar(1); O.updateMatrix(); for (const m of hut) m.setMatrixAt(i, O.matrix); }
  function huetchen(cones, alle) {
    let neu = false; for (const m of hut) m.count = Math.min(nC, cones.length);
    cones.forEach((c, i) => { if (!alle && (!c.hit || c.ruht)) return; neu = true; if (!c.hit) { setHut(i, c.x * U, 0, c.y * U, 0, 0); return; } const y = Math.max(0.2, 0.3 + 3.4 * c.t - 5.2 * c.t * c.t); if (c.t > 1.6) c.ruht = true; const k = Math.min(1.1, c.t); setHut(i, c.ox * U, y, c.oy * U, k * 7, 1.45 * Math.min(1, c.t * 3)); });
    if (neu) for (const m of hut) m.instanceMatrix.needsUpdate = true;
  }

  /* Reifenspuren: Ringpuffer aus Vierecken */
  const NS = 520, sg = new BufferGeometry(); sg.setAttribute('position', new Float32BufferAttribute(new Float32Array(NS * 12), 3)); { const ix = []; for (let i = 0; i < NS; i++) ix.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2); sg.setIndex(ix); }
  const spur = new Mesh(sg, farb('#020304', { transparent: true, opacity: 0.55, side: DoubleSide, depthWrite: false })); spur.frustumCulled = false; spur.renderOrder = 2; scene.add(spur); let sk = 0;
  function spurAdd(x0, z0, x1, z1) { const dx = x1 - x0, dz = z1 - z0, l = Math.hypot(dx, dz) || 1, nx = -dz / l * 0.13, nz = dx / l * 0.13, a = sg.attributes.position.array; a.set([x0 + nx, 0.018, z0 + nz, x0 - nx, 0.018, z0 - nz, x1 + nx, 0.018, z1 + nz, x1 - nx, 0.018, z1 - nz], sk * 12); sk = (sk + 1) % NS; sg.attributes.position.needsUpdate = true; }
  function spurClear() { sg.attributes.position.array.fill(0); sg.attributes.position.needsUpdate = true; }

  const rauch = new Wolke(110, tex.schein, false), funken = new Wolke(150, tex.schein, true); scene.add(rauch.o, funken.o);
  const schaumFarbe = new Color('#dffaff'), schaumPink = new Color('#ffc4ea');
  function tick(t, dt, camPos, prog) {
    sky.position.set(camPos.x, 0, camPos.z); for (const b of buersten) b.rotation.y = t * 5; tex.winkel.offset.x = -t * 2.2;
    const s = ((prog % tr.len) + tr.len) % tr.len; if (s > TUNNEL[0] - 420 && s < TUNNEL[1] + 60) for (let k = 0; k < 2; k++) { const i = Math.round((TUNNEL[0] + r() * (TUNNEL[1] - TUNNEL[0])) / tr.ds), [x, y] = edge(tr, i, r() < 0.5 ? 1 : -1, W / 2 * (0.35 + r() * 0.65)); funken.add(x * U, 3 + r() * 1.6, y * U, (r() - 0.5) * 1.5, -0.4, (r() - 0.5) * 1.5, 1.2 + r() * 0.8, 0.14 + r() * 0.2, 0.08, r() < 0.6 ? schaumFarbe : schaumPink, 0.75, 2.2); }
    rauch.step(dt); funken.step(dt);
  }
  function setHoehe(h, fov) { const k = h / Math.tan(fov * Math.PI / 360) / 2; for (const P of [lampen, rauch.P, funken.P]) P.mat.uniforms.h.value = k; }
  deko.lamps.forEach((l) => stuetzen.push(['Laterne', l.x * U, l.y * U])); deko.tires.forEach((l) => stuetzen.push(['Reifen', l.x * U, l.y * U])); deko.cars.forEach((l) => stuetzen.push(['Auto', l.x * U, l.y * U]));
  return { scene, spiegel, stuetzen, tex, start, both, huetchen, spurAdd, spurClear, rauch, funken, tick, setHoehe, inst, auf, farb };
}

/* ---------- Dekor-Lagen (feste Zufallswerte) ---------- */
export function planeDeko(tr) {
  const rnd = T.rng(20261011), N = tr.N, clear = W / 2 + WALL;
  const minDist = (x, y) => { let m = 1e9; for (let i = 0; i < N; i += 2) { const p = tr.pts[i], d = Math.hypot(p.x - x, p.y - y); if (d < m) m = d; } return m; };
  // frei = steht hinter der sichtbaren Mauer, und zwar hinter der von JEDEM Streckenteil (in engen Kurven liegt innen schnell die Gegenseite)
  const frei = (x, y, luft = 14) => tr.pts.every((p, i) => Math.hypot(p.x - x, p.y - y) > rand(i * tr.ds) + luft);
  const cars = [], lamps = [], tires = [];
  for (let i = 0; i < N; i += 4) for (const side of [1, -1]) {
    if (rnd() < 0.6) continue;
    const p = tr.pts[i], off = clear + 48, x = p.x + p.nx * side * off, y = p.y + p.ny * side * off;
    if (minDist(x, y) < clear + 34 || cars.some((c) => Math.hypot(c.x - x, c.y - y) < 30)) continue;
    cars.push({ x, y, a: p.th + (rnd() < 0.5 ? 1 : -1) * Math.PI / 2 + (rnd() - 0.5) * 0.06, c: Math.floor(rnd() * 8) });
  }
  for (let i = 8; i < N; i += 32) { const side = (i / 32 | 0) % 2 ? 1 : -1, p = tr.pts[i], off = clear + 20; for (const [s, o] of [[side, off], [-side, off], [side, off + 20]]) { const x = p.x + p.nx * s * o, y = p.y + p.ny * s * o; if (frei(x, y)) { lamps.push({ x, y }); break; } } }
  for (let i = 0; i < N; i += 1) { const k = tr.pts[i].k; if (Math.abs(k) < 1 / 200) continue; const side = k > 0 ? -1 : 1, p = tr.pts[i], off = clear + 20, x = p.x + p.nx * side * off, y = p.y + p.ny * side * off; if (frei(x, y, 16)) tires.push({ x, y, w: i % 2 }); }
  return { cars, lamps, tires };
}
