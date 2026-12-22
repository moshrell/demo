// Zündfolge: das Instrument im ersten Bild. Alles aus Code (three.js): Lünette, Rändelring, Skala, Zeiger, Glas.
// Bogenmaß im Uhrzeigersinn ab 12 Uhr. Wert v = 0..1 läuft von -120° bis +120°. Einheit: Zifferblatt-Radius ~ 0,8.
import {
  AdditiveBlending, BoxGeometry, CanvasTexture, CircleGeometry, Color, DirectionalLight, DoubleSide, ExtrudeGeometry, Group,
  InstancedMesh, LatheGeometry, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, PerspectiveCamera, PlaneGeometry, PMREMGenerator,
  RingGeometry, Scene, ShaderMaterial, Shape, SRGBColorSpace, ACESFilmicToneMapping, Vector2, WebGLRenderer,
} from 'three';

const BLEED = 1.3; // Leinwand ist höher als der Platz (CSS .stage-3d canvas), damit bei der Kamerafahrt nichts abgeschnitten wird
const RAD = Math.PI / 180;
const START = -120, SWEEP = 240;
const FONT = '"Big Shoulders Display Variable", "Arial Narrow", sans-serif';
const C = { scale: '#fff1d8', amber: '#ffb224', glow: '#ff8a1f', red: '#ff4a36', green: '#4fdc8a', blue: '#52aaff' };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const seg = (t, a, b) => clamp((t - a) / (b - a));

/* ---------- Hilfen ---------- */
function canvasTex(w, h, draw, aniso = 8) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  draw(g, w, h);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = aniso;
  t.userData = { g, w, h };
  return t;
}
const lathe = (pts, mat, n = 160) => {
  const m = new Mesh(new LatheGeometry(pts.map(([r, z]) => new Vector2(r, z)), n), mat);
  m.rotation.x = Math.PI / 2;
  return m;
};
/* Licht für das Metall: Studio aus Leuchtflächen, wird einmal in eine Umgebungskarte gerechnet */
function studio(renderer) {
  const s = new Scene();
  s.background = new Color(0x05080c);
  const panel = (w, h, x, y, z, color, k) => {
    const m = new Mesh(new PlaneGeometry(w, h), new MeshBasicMaterial({ color: new Color(color).multiplyScalar(k), side: DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(9, 1.6, 0, 6, 3.5, '#dfeaf5', 9);
  panel(1.1, 7, -6.5, 1, 2.5, '#9fc3e6', 6);
  panel(0.8, 5, 6.5, -0.5, 2, '#ffb56a', 7);
  panel(7, 0.7, 0, -6, 2, '#ff9a40', 2.4);
  panel(2.2, 2.2, 2.5, 3, 7, '#ffffff', 1.6);
  const p = new PMREMGenerator(renderer);
  const env = p.fromScene(s, 0.012).texture;
  p.dispose();
  return env;
}

/* ---------- Ein Rundinstrument ---------- */
function makeDial({ max, major, minor, redFrom = null, labels, unit, jewels = false, display = false }) {
  const g = new Group();
  const lit = []; // [Material, Farbe] mit Helligkeit nach Beleuchtung
  const ang = (v) => START + (v / max) * SWEEP;

  const chrome = new MeshStandardMaterial({ color: 0xaab2ba, metalness: 1, roughness: 0.2, side: DoubleSide });
  const dark = new MeshStandardMaterial({ color: 0x39424b, metalness: 1, roughness: 0.42, side: DoubleSide });
  const black = new MeshStandardMaterial({ color: 0x0b1016, metalness: 0.2, roughness: 0.62, envMapIntensity: 0.6, side: DoubleSide });

  // Lünette: polierte Kante, dann Fase, dann Rändelring
  g.add(lathe([[0.9, 0.1], [0.902, 0.15], [0.91, 0.172], [0.925, 0.182], [0.945, 0.182], [0.962, 0.172]], chrome));
  g.add(lathe([[0.962, 0.172], [1.004, 0.13], [1.008, 0.12]], dark));
  g.add(lathe([[1.008, 0.12], [1.02, 0.112], [1.026, 0.1], [1.026, 0.082], [1.012, 0.074]], chrome));
  g.add(lathe([[1.012, 0.074], [1.012, -0.06], [0.99, -0.34], [0.9, -0.36]], black));
  const N = 132, o = new Object3D();
  const knurl = new InstancedMesh(new BoxGeometry(0.03, 0.03, 0.105), dark, N);
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2;
    o.position.set(Math.sin(a) * 1.017, Math.cos(a) * 1.017, 0.015);
    o.rotation.set(0, 0, -a + Math.PI / 4); o.updateMatrix(); knurl.setMatrixAt(i, o.matrix);
  }
  g.add(knurl);

  // Skalenring (schräg) und Zifferblatt mit feinen Rillen
  g.add(lathe([[0.9, 0.1], [0.798, 0]], new MeshStandardMaterial({ color: 0x11171e, metalness: 0.35, roughness: 0.5, side: DoubleSide })));
  const faceTex = canvasTex(1024, 1024, (x, w) => {
    const r = x.createRadialGradient(w / 2, w * 0.42, 0, w / 2, w / 2, w / 2);
    r.addColorStop(0, '#26303a'); r.addColorStop(0.55, '#151c24'); r.addColorStop(1, '#0a0e13');
    x.fillStyle = r; x.fillRect(0, 0, w, w);
    for (let i = 0; i < 150; i++) {
      x.strokeStyle = i % 2 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.22)';
      x.lineWidth = 1.5; x.beginPath(); x.arc(w / 2, w / 2, 70 + i * 2.95, 0, 7); x.stroke();
    }
  });
  g.add(new Mesh(new CircleGeometry(0.8, 128), new MeshStandardMaterial({ map: faceTex, metalness: 0.55, roughness: 0.46, envMapIntensity: 0.8 })));

  // Skalenstriche: eigene Körper auf der Schräge
  const n = Math.round(max / minor);
  const tickMat = new MeshBasicMaterial({ toneMapped: false });
  const ticks = new InstancedMesh(new BoxGeometry(1, 1, 0.008), tickMat, n + 1);
  const tilt = new Object3D(), pivot = new Object3D(); pivot.add(tilt);
  for (let i = 0; i <= n; i++) {
    const v = i * minor;
    const M = Math.abs(v / major - Math.round(v / major)) < 1e-6;
    pivot.rotation.z = -ang(v) * RAD;
    tilt.position.set(0, M ? 0.846 : 0.857, M ? 0.053 : 0.064);
    tilt.rotation.x = 44.4 * RAD;
    tilt.scale.set(M ? 0.021 : 0.008, M ? 0.118 : 0.078, 1);
    pivot.updateMatrixWorld(true);
    ticks.setMatrixAt(i, tilt.matrixWorld);
    ticks.setColorAt(i, new Color(redFrom !== null && v >= redFrom - 1e-6 ? C.red : C.scale));
  }
  g.add(ticks);
  lit.push([tickMat, 0.2, 1]);

  // Druck: Zahlen und Einheit, dazu dieselbe Schicht weich als Lichthof
  const S = 1536, u = S / 1.6;
  const print = (blur) => (x) => {
    x.textAlign = 'center'; x.textBaseline = 'middle';
    const put = (t, px, py, size, col, weight = 700) => {
      x.font = `${weight} ${size * u}px ${FONT}`;
      x.fillStyle = col;
      if (blur) { x.shadowColor = C.glow; x.shadowBlur = 0.07 * u; }
      x.fillText(t, S / 2 + px * u, S / 2 - py * u);
    };
    labels.forEach(([v, t]) => {
      const a = ang(v) * RAD, r = 0.625;
      put(t, Math.sin(a) * r, Math.cos(a) * r - 0.008, String(t).length > 2 ? 0.125 : 0.18, redFrom !== null && v >= redFrom ? C.red : C.scale);
    });
    put(unit, 0, display ? -0.235 : -0.3, 0.066, '#c9b99c', 600);
    if (jewels) [1, 2, 3, 4].forEach((k, i) => put(String(k), (i - 1.5) * 0.115, 0.235, 0.062, '#c9b99c', 600));
    if (redFrom !== null) {
      x.shadowBlur = blur ? 0.05 * u : 0; x.shadowColor = C.red; x.strokeStyle = C.red; x.lineWidth = 0.014 * u;
      x.beginPath(); x.arc(S / 2, S / 2, 0.775 * u, (ang(redFrom) - 90) * RAD, (ang(max) - 90) * RAD); x.stroke();
    }
  };
  const layer = (tex, z, extra = {}) => {
    const m = new MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, ...extra });
    const q = new Mesh(new PlaneGeometry(1.6, 1.6), m); q.position.z = z; g.add(q); return m;
  };
  lit.push([layer(canvasTex(S, S, print(true)), 0.004, { blending: AdditiveBlending }), 0, 0.5]);
  lit.push([layer(canvasTex(S, S, print(false)), 0.006), 0.22, 1]);

  // Licht, das unter dem Skalenring hervorkommt, und Hof um das ganze Instrument
  const ringTex = canvasTex(512, 512, (x, w) => {
    const r = x.createRadialGradient(w / 2, w / 2, w * 0.24, w / 2, w / 2, w * 0.5);
    r.addColorStop(0, 'rgba(0,0,0,0)'); r.addColorStop(0.7, 'rgba(150,70,14,.32)'); r.addColorStop(1, 'rgba(255,146,40,.95)');
    x.fillStyle = r; x.beginPath(); x.arc(w / 2, w / 2, w / 2, 0, 7); x.fill();
  });
  lit.push([layer(ringTex, 0.003, { blending: AdditiveBlending }), 0, 0.54]);

  // Lichtspur vom Nullpunkt bis zum Zeiger
  const trail = new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false,
    uniforms: { v: { value: 0 }, k: { value: 0 }, red: { value: redFrom === null ? 2 : redFrom / max } },
    vertexShader: 'varying vec2 p; void main(){ p = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 p; uniform float v, k, red;
      void main(){
        float t = (degrees(atan(p.x, p.y)) + 120.0) / 240.0, r = length(p);
        float on = smoothstep(v + 0.002, v - 0.002, t) * step(0.0, t);
        float edge = exp(-(v - t) * 9.0) * 0.75 + 0.25;
        float band = smoothstep(0.44, 0.79, r); band = band * band;
        float line = smoothstep(0.772, 0.778, r);
        vec3 c = mix(vec3(1.0, 0.56, 0.14), vec3(1.0, 0.2, 0.13), smoothstep(red - 0.02, red + 0.02, v));
        gl_FragColor = vec4(c * on * k * (band * edge * 0.6 + line * 0.42), 1.0);
      }`,
  });
  const tr = new Mesh(new RingGeometry(0.42, 0.798, 128, 1), trail); tr.position.z = 0.005; g.add(tr);

  // Vier Zylinder: zünden 1-3-4-2
  const cyl = [];
  if (jewels) {
    const gt = canvasTex(64, 64, (x) => {
      const r = x.createRadialGradient(32, 32, 0, 32, 32, 32);
      r.addColorStop(0, 'rgba(255,214,140,1)'); r.addColorStop(0.3, 'rgba(255,150,40,.75)'); r.addColorStop(1, 'rgba(0,0,0,0)');
      x.fillStyle = r; x.fillRect(0, 0, 64, 64);
    });
    for (let i = 0; i < 4; i++) {
      const x = (i - 1.5) * 0.115;
      const rim = lathe([[0.024, 0.004], [0.027, 0.014], [0.033, 0.014], [0.037, 0]], chrome, 32); rim.position.set(x, 0.32, 0); g.add(rim);
      const lens = new MeshBasicMaterial({ color: 0x3a240c, toneMapped: false });
      const d = new Mesh(new CircleGeometry(0.026, 24), lens); d.position.set(x, 0.32, 0.007); g.add(d);
      const gm = new MeshBasicMaterial({ map: gt, transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false });
      const h = new Mesh(new PlaneGeometry(0.2, 0.2), gm); h.position.set(x, 0.32, 0.016); g.add(h);
      cyl.push({ lens, gm, k: 0 });
    }
  }

  // Anzeige im unteren Feld
  let screen = null;
  if (display) {
    const w = 0.8, h = 0.29, cy = -0.485;
    const rr = (W, H, r) => {
      const s = new Shape(), a = W / 2, b = H / 2;
      s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0); s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2);
      s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI); s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5);
      return s;
    };
    const fr = rr(w, h, 0.05); fr.holes.push(rr(w - 0.022, h - 0.022, 0.04));
    const f = new Mesh(new ExtrudeGeometry(fr, { depth: 0.008, bevelEnabled: true, bevelSize: 0.003, bevelThickness: 0.004, bevelSegments: 2, curveSegments: 10 }), dark);
    f.position.set(0, cy, 0.003); g.add(f);
    const tex = canvasTex(1120, 400, () => {});
    const m = new MeshBasicMaterial({ map: tex, toneMapped: false });
    const q = new Mesh(new PlaneGeometry(w - 0.022, h - 0.022), m); q.position.set(0, cy, 0.0045); g.add(q);
    screen = { tex, m };
  }

  // Zeiger mit Schatten und Nabe
  const blade = new Shape();
  blade.moveTo(-0.02, -0.17); blade.lineTo(0.02, -0.17); blade.lineTo(0.0165, 0); blade.lineTo(0.0045, 0.79); blade.lineTo(-0.0045, 0.79); blade.lineTo(-0.0165, 0);
  const bg = new ExtrudeGeometry(blade, { depth: 0.008, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.006, bevelSegments: 2 });
  const needleMat = new MeshStandardMaterial({ color: 0xff3a22, emissive: 0xff3316, emissiveIntensity: 0.1, metalness: 0, roughness: 0.35 });
  const needle = new Group(); needle.position.z = 0.085; needle.add(new Mesh(bg, needleMat));
  const glowTex = canvasTex(64, 512, (x) => {
    const r = x.createLinearGradient(0, 0, 64, 0);
    r.addColorStop(0, 'rgba(0,0,0,0)'); r.addColorStop(0.5, 'rgba(255,72,30,.8)'); r.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = r; x.fillRect(0, 0, 64, 512);
    x.globalCompositeOperation = 'destination-in';
    const f = x.createLinearGradient(0, 0, 0, 512);
    f.addColorStop(0, 'rgba(0,0,0,0)'); f.addColorStop(0.12, '#000'); f.addColorStop(0.7, '#000'); f.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = f; x.fillRect(0, 0, 64, 512);
  });
  const ng = new MeshBasicMaterial({ map: glowTex, transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false });
  const nq = new Mesh(new PlaneGeometry(0.17, 0.95), ng); nq.position.set(0, 0.38, -0.004); needle.add(nq);
  lit.push([ng, 0, 0.55]);
  g.add(needle);
  const shTex = canvasTex(64, 512, (x) => {
    x.shadowColor = '#000'; x.shadowBlur = 14; x.fillStyle = '#000';
    x.beginPath(); x.moveTo(29, 24); x.lineTo(35, 24); x.lineTo(42, 490); x.lineTo(22, 490); x.fill();
  });
  const shadow = new Group(); shadow.position.set(0.016, -0.034, 0.012);
  const sq = new Mesh(new PlaneGeometry(0.12, 1), new MeshBasicMaterial({ map: shTex, transparent: true, depthWrite: false, opacity: 0.62 }));
  sq.position.y = 0.31; shadow.add(sq); g.add(shadow);
  g.add(lathe([[0.125, 0.01], [0.125, 0.09], [0.12, 0.106], [0.108, 0.114], [0.086, 0.116]], chrome, 96));
  g.add(lathe([[0.086, 0.116], [0.08, 0.108], [0.05, 0.112], [0.0001, 0.114]], dark, 96));

  // Glas: nur Spiegelungen, sie wandern mit der Kamera
  const glass = new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, side: DoubleSide,
    uniforms: { k: { value: 1 } },
    vertexShader: 'varying vec3 n, w; void main(){ vec4 q = modelMatrix * vec4(position, 1.0); w = q.xyz; n = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * q; }',
    fragmentShader: `varying vec3 n, w; uniform float k;
      float box(vec2 p, vec2 c, vec2 s, float f){ vec2 d = abs(p - c) - s; return smoothstep(f, -f, max(d.x, d.y)); }
      void main(){
        vec3 v = normalize(w - cameraPosition), r = reflect(v, normalize(n));
        vec2 p = r.xy / max(r.z, 0.15);
        p = mat2(0.94, 0.34, -0.34, 0.94) * p;
        float a = box(p, vec2(-0.1, 0.42), vec2(0.62, 0.1), 0.02) * (0.55 + 0.6 * p.x + 0.3);
        a += box(p, vec2(-0.1, 0.25), vec2(0.62, 0.025), 0.012) * 0.45;
        float fr = pow(1.0 - max(dot(-v, normalize(n)), 0.0), 3.0);
        gl_FragColor = vec4((vec3(0.72, 0.84, 1.0) * max(a, 0.0) * 0.13 + vec3(0.5, 0.7, 0.95) * fr * 0.5) * k, 1.0);
      }`,
  });
  const cap = [];
  for (let i = 0; i <= 14; i++) { const r = 0.902 * (1 - i / 14); cap.push([Math.max(r, 0.0001), 0.135 + 0.1 * (1 - (r / 0.902) ** 2)]); }
  const gl = lathe(cap, glass, 96); gl.renderOrder = 5; g.add(gl);

  let L = -1;
  return {
    group: g, cyl, screen, trail,
    set(v) { const a = -(START + v * SWEEP) * RAD; needle.rotation.z = a; shadow.rotation.z = a; trail.uniforms.v.value = v; },
    light(k) {
      if (Math.abs(k - L) < 0.002) return;
      L = k;
      lit.forEach(([m, a, b]) => m.color.setScalar(a + (b - a) * k));
      trail.uniforms.k.value = k; needleMat.emissiveIntensity = 0.1 + 0.95 * k;
      if (screen) screen.m.color.setScalar(k);
    },
  };
}

/* ---------- Szene ---------- */
export async function startCockpit(host, { reduce = false, readout = null, onFire, onPhase, freeze = null } = {}) {
  await Promise.all(['600 60px', '700 60px', '800 60px'].map((f) => document.fonts.load(`${f} ${FONT}`, '0123 Öl €')));
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  // Ohne Grafikchip (Software-Rendering) ruckelt jede 3D-Szene: dann bleibt das fertige Standbild. Tests setzen window.__standbild.
  const gl = renderer.getContext(), info = gl.getExtension('WEBGL_debug_renderer_info');
  const chip = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  if (!('__standbild' in window) && /swiftshader|llvmpipe|software|basic render/i.test(chip)) {
    renderer.dispose(); renderer.forceContextLoss();
    throw new Error('kein Grafikchip');
  }
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.setClearColor(0, 0);
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-hidden', 'true');
  const scene = new Scene();
  scene.environment = studio(renderer);
  const key = new DirectionalLight(0xe6f0ff, 1.6); key.position.set(-1.5, 3, 4); scene.add(key);
  const cam = new PerspectiveCamera(24, 1, 0.1, 40);
  const world = new Group(); scene.add(world);

  const tacho = makeDial({ max: 8, major: 1, minor: 0.25, redFrom: 6.5, labels: Array.from({ length: 9 }, (_, i) => [i, String(i)]), unit: '1/min × 1000', jewels: true, display: true });
  world.add(tacho.group);
  let speedo = null;
  const wide = matchMedia('(min-width: 640px) and (min-height: 501px)'); // gleiche Bedingung wie <picture> in index.astro
  const wantSpeedo = () => wide.matches;

  /* Anzeige */
  let msg = { a: 'Selbsttest', b: 'Alle Lampen an', c: C.amber };
  function drawScreen() {
    const { tex } = tacho.screen, { g: x, w, h } = tex.userData;
    x.shadowBlur = 0; x.fillStyle = '#07090c'; x.fillRect(0, 0, w, h);
    x.textAlign = 'center'; x.textBaseline = 'alphabetic';
    const fit = (t, size, weight) => { x.font = `${weight} ${size}px ${FONT}`; const m = x.measureText(t).width; if (m > w - 90) x.font = `${weight} ${(size * (w - 90)) / m}px ${FONT}`; };
    fit(msg.a, 190, 700); x.fillStyle = '#fff4e0'; x.fillText(msg.a, w / 2, 188);
    fit(msg.b, 134, 700); x.fillStyle = msg.c; x.shadowColor = msg.c; x.shadowBlur = 12; x.fillText(msg.b, w / 2, 338);
    tex.needsUpdate = true;
  }
  drawScreen();
  const show = (a, b, tone = 'amber') => { msg = { a, b, c: C[tone] ?? tone }; drawScreen(); };

  /* Größe: Instrument füllt den Platz, der Rest bleibt Lichthof */
  let base = 8, dpr = Math.min(devicePixelRatio || 1, 2), box = { w: 2.16, h: 2.12, x: 0 };
  function resize() {
    const w = host.clientWidth, h = Math.round(host.clientHeight * BLEED);
    if (!w || !h) return;
    if (wantSpeedo() && !speedo) {
      speedo = makeDial({ max: 240, major: 20, minor: 10, labels: Array.from({ length: 7 }, (_, i) => [i * 40, String(i * 40)]), unit: 'km/h' });
      speedo.group.position.set(1.66, -0.16, -0.55); speedo.group.scale.setScalar(0.86); speedo.group.rotation.y = -0.2;
      world.add(speedo.group);
    }
    if (speedo) speedo.group.visible = wantSpeedo();
    box = wantSpeedo() ? { w: 3.68, h: 2.16, x: 0.73 } : { w: 2.2, h: 2.14, x: 0 };
    renderer.setPixelRatio(dpr); renderer.setSize(w, h, false);
    cam.aspect = w / h;
    const t = Math.tan((cam.fov / 2) * RAD);
    base = Math.max((box.h * BLEED) / 2 / t, box.w / 2 / (t * cam.aspect)) + 0.15;
    cam.updateProjectionMatrix();
    // Tippfläche genau über die Anzeige legen (bei zwei Instrumenten sitzt sie nicht in der Mitte)
    if (readout) {
      const u = h / 2 / (t * base), H = host.clientHeight; // Pixel je Einheit
      const bw = Math.max(0.8 * u, 44), bh = Math.max(0.29 * u, 44);
      Object.assign(readout.style, { left: `${host.offsetLeft + w / 2 - box.x * u - bw / 2}px`, top: `${host.offsetTop + H / 2 + 0.485 * u - bh / 2}px`, width: `${bw}px`, height: `${bh}px` });
    }
  }
  resize();
  new ResizeObserver(() => { resize(); if (!running) frame(performance.now(), true); }).observe(host);

  /* Eingaben: Druck auf das Instrument gibt Gas, Zeiger/Neigung bewegen das Licht */
  let gas = false, tx = 0, ty = 0, sx = 0, sy = 0;
  if (!reduce) {
    host.addEventListener('pointerdown', (e) => { if (e.isPrimary) gas = true; });
    ['pointerup', 'pointercancel', 'blur'].forEach((n) => addEventListener(n, () => (gas = false)));
    host.addEventListener('contextmenu', (e) => e.preventDefault());
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
      addEventListener('pointermove', (e) => { tx = (e.clientX / innerWidth - 0.5) * 2; ty = (e.clientY / innerHeight - 0.5) * 2; }, { passive: true });
    }
  }

  /* Ablauf */
  const ORDER = [1, 3, 4, 2];
  let t = 0, last = 0, rpm = 0, vel = 0, spd = 0, fireT = 0, fireI = 0, phase = '', running = false;
  const go = (p) => { if (p !== phase) { phase = p; onPhase?.(p); } };
  const fire = () => { const n = ORDER[fireI++ % 4]; tacho.cyl[n - 1].k = 1; onFire?.(n); };

  function step(dt) {
    t += dt;
    // Drehzahl: 0..8
    let target, k = 90, d = 13;
    if (t < 0.35) { target = 0; go('test'); }
    else if (t < 1.3) { target = 8; k = 55; d = 13; }
    else if (t < 2.05) { target = 0; k = 60; d = 14; }
    else if (t < 2.45) { target = 2.7; k = 130; d = 17; go('start'); }
    else {
      go('run');
      target = gas ? 7.15 + Math.sin(t * 46) * 0.22 : 0.72 + Math.sin(t * 7.3) * 0.022 + Math.sin(t * 17.9) * 0.016;
      k = gas ? 26 : 30; d = gas ? 8 : 9.5;
    }
    const sub = 4, h = dt / sub;
    for (let i = 0; i < sub; i++) { vel += ((target - rpm) * k - vel * d) * h; rpm += vel * h; }
    rpm = clamp(rpm, 0, 8);
    spd += ((t > 0.35 && t < 1.3 ? 1 : 0) - spd) * Math.min(1, dt * 4.6);
    // Zündung
    fireT -= dt;
    if (fireT <= 0 && t > 0.3) { fire(); fireT = t < 2.05 ? 0.16 : clamp(0.24 / Math.max(rpm, 0.8), 0.055, 0.26); }
    tacho.cyl.forEach((c) => { c.k *= Math.exp(-dt * 9); });
    sx += (tx - sx) * Math.min(1, dt * 4); sy += (ty - sy) * Math.min(1, dt * 4);
  }
  function apply() {
    const lightUp = ease(seg(t, 0.1, 0.8));
    // kurzes Einbrechen der Bordspannung beim Anlassen
    const crank = t > 2.05 && t < 2.4 ? 0.62 + 0.2 * Math.sin(t * 60) : 1;
    tacho.light(lightUp * crank); speedo?.light(lightUp * crank);
    tacho.set(rpm / 8); speedo?.set(spd);
    tacho.cyl.forEach((c) => { c.gm.color.setScalar(c.k); c.lens.color.setRGB(0.1 + 0.9 * c.k, 0.05 + 0.6 * c.k, 0.02 + 0.2 * c.k); });
    // Kamerafahrt: aus der Schräge nach vorn, danach langsames Wiegen
    const c = 1 - ease(seg(t, 0, 2.2));
    const drift = reduce ? 0 : seg(t, 2, 4);
    const sc = clamp(scrollY / Math.max(innerHeight, 1));
    const yaw = -0.92 * c + drift * Math.sin(t * 0.42) * 0.075 + sx * 0.16;
    const pitch = 0.42 * c + drift * Math.cos(t * 0.33) * 0.045 - sy * 0.09 + sc * 0.5;
    const shake = (t > 2.05 && t < 2.6 ? 0.006 : 0) + Math.max(0, rpm - 3) * 0.0011;
    const dist = base * (1 - 0.1 * c);
    cam.position.set(box.x + Math.sin(yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist * -1, Math.cos(yaw) * Math.cos(pitch) * dist);
    cam.lookAt(box.x, 0, 0.03);
    world.position.set(Math.sin(t * 71) * shake, Math.cos(t * 83) * shake, 0);
  }

  /* Tempo: erst volle Auflösung, bei zu langen Bildern schrittweise weniger */
  let slow = 0, seen = 0;
  function frame(now, once = false) {
    if (!once) requestAnimationFrame(loop);
    const raw = (now - last) / 1000; last = now;
    if (!once) {
      step(Math.min(raw, 0.05));
      if (++seen > 20 && raw < 0.3) {
        slow = slow * 0.95 + raw * 0.05;
        if (slow > 0.024 && dpr > 1 && seen % 45 === 0) { dpr = Math.max(1, dpr - 0.35); resize(); }
      }
    }
    apply();
    renderer.render(scene, cam);
  }
  function loop(now) { if (running) frame(now); }
  const play = (on) => { if (on === running) return; running = on; if (on) { last = performance.now(); requestAnimationFrame(loop); } };

  if (reduce || freeze !== null) {
    const at = (end) => { while (t < end) step(1 / 60); apply(); renderer.render(scene, cam); };
    host.append(canvas); at(freeze ?? 6);
    return { at, gas: (on) => (gas = on), canvas, show(...a) { show(...a); renderer.render(scene, cam); } };
  }
  renderer.compile(scene, cam);
  apply(); renderer.render(scene, cam);
  host.append(canvas);
  let vis = true, lost = false;
  const sync = () => play(vis && !lost && !document.hidden);
  new IntersectionObserver(([e]) => { vis = e.isIntersecting; sync(); }).observe(host);
  document.addEventListener('visibilitychange', sync);
  canvas.addEventListener('webglcontextlost', () => { lost = true; play(false); canvas.remove(); host.dispatchEvent(new CustomEvent('cockpit-lost')); });
  sync();
  return { show };
}
