// Szene: Licht, Kamera, Zeichnen mit dem Finger, Grabzyklen des Baggers, Rohr verlegen.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Boden, W, D, TIEFE, rnd, type Art, type P2 } from './boden';
import { Bagger, type Haltung } from './bagger';

export type ArtUI = Art & { farbe: number; radius: number };
export type Stand = { laenge: number; volumen: number; arbeitet: boolean; fertig: boolean; beispiel: boolean; offen: number; gas: boolean };
type Strich = { pts: P2[]; proben: P2[] };
const { clamp, lerp, smoothstep } = THREE.MathUtils;
const ZM = -2.35, HAUFEN: P2 = { x: 2.72, z: -2.2 }, ZMIN = -0.45, GAS_Z = 1.55, GAS_Y = -0.86;

/** monotone Interpolation, damit die Bewegung fließt und nicht überschwingt */
function bahn(k: [number, number][]) {
  const n = k.length, m = new Array(n).fill(0), s = (i: number) => (k[i + 1][1] - k[i][1]) / (k[i + 1][0] - k[i][0]);
  for (let i = 1; i < n - 1; i++) { const a = s(i - 1), b = s(i); m[i] = a * b <= 0 ? 0 : (2 * a * b) / (a + b); }
  return (t: number) => {
    if (t <= k[0][0]) return k[0][1]; if (t >= k[n - 1][0]) return k[n - 1][1];
    let i = 0; while (t > k[i + 1][0]) i++;
    const h = k[i + 1][0] - k[i][0], u = (t - k[i][0]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * k[i][1] + (u3 - 2 * u2 + u) * h * m[i] + (3 * u2 - 2 * u3) * k[i + 1][1] + (u3 - u2) * h * m[i + 1];
  };
}

export async function starte(canvas: HTMLCanvasElement, basis: string, opt: {
  art: ArtUI; software: boolean; ruhig: boolean; frei: () => { x: number; y: number; w: number; h: number };
  melden: (s: Stand) => void; hinweis: HTMLElement;
}) {
  const klein = Math.min(innerWidth, innerHeight) < 600;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  let dpr = opt.software ? 1 : Math.min(devicePixelRatio, klein ? 1.75 : 2);
  renderer.setPixelRatio(dpr);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 1, 80);

  const tl = new THREE.TextureLoader(), lade = async (n: string, srgb = false) => {
    const t = await tl.loadAsync(`${basis}tex/${n}`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
  };
  const [erde, kies, gras, himmel] = await Promise.all([lade('erde.webp'), lade('kies.webp'), lade('gras.webp'), new HDRLoader().loadAsync(`${basis}tex/himmel.hdr`)]);
  himmel.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(himmel).texture; scene.environmentIntensity = 1.15; pm.dispose(); himmel.dispose();

  const sonne = new THREE.DirectionalLight(0xffdcae, 3.9);
  sonne.position.set(-5.2, 8.6, 6.4); sonne.castShadow = true;
  sonne.shadow.mapSize.setScalar(klein ? 1536 : 2048); sonne.shadow.normalBias = 0.035; sonne.shadow.bias = -0.0004; sonne.shadow.radius = 2.5;
  Object.assign(sonne.shadow.camera, { left: -7.5, right: 7.5, top: 6.5, bottom: -6.5, near: 1, far: 26 });
  scene.add(sonne, new THREE.HemisphereLight(0xdfeaf2, 0x8a6f52, 0.35));

  const boden = new Boden({ erde, kies, gras }, klein ? 11000 : 17000);
  for (const s of [-1, 1]) boden.fahrspur(ZM + s * 0.9, -3.4, 2.0, 0.5);
  scene.add(boden.gruppe);
  const losMat = new THREE.MeshStandardMaterial({ color: 0x7a4c28, roughness: 1 });
  const bagger = new Bagger(losMat); bagger.wurzel.position.set(-0.7, 0, ZM); scene.add(bagger.wurzel);

  // ── Kulisse ──
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), eu = new THREE.Euler(), v = new THREE.Vector3(), eins = new THREE.Vector3(1, 1, 1), col = new THREE.Color();
  { // Zaun hinten
    const holz = new THREE.MeshStandardMaterial({ roughness: 0.9 }), n = 62;
    const z = new THREE.InstancedMesh(new THREE.BoxGeometry(0.095, 0.82, 0.022), holz, n);
    for (let i = 0; i < n; i++) { m4.compose(v.set(-W / 2 + 0.1 + (i * (W - 0.2)) / (n - 1), 0.44 + rnd() * 0.012, -D / 2 + 0.05), q.setFromEuler(eu.set(0, 0, (rnd() - 0.5) * 0.02)), eins); z.setMatrixAt(i, m4); z.setColorAt(i, col.setHSL(0.075, 0.2 + rnd() * 0.08, 0.36 + rnd() * 0.1)); }
    z.castShadow = z.receiveShadow = true; scene.add(z);
    const r = new THREE.Mesh(mergeGeometries([0.22, 0.66].map((y) => new THREE.BoxGeometry(W - 0.1, 0.07, 0.035).translate(0, y, -D / 2 + 0.085)))!, new THREE.MeshStandardMaterial({ color: 0x6d5a47, roughness: 0.9 }));
    r.castShadow = r.receiveShadow = true; scene.add(r);
  }
  { // Baum hinten links
    const bx = -W / 2 + 0.42, bz = -D / 2 + 0.55, rinde = new THREE.MeshStandardMaterial({ color: 0x5b4a3a, roughness: 1 });
    const ast = (p: number[][], r: number) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p.map((a) => new THREE.Vector3(...(a as [number, number, number])))), 10, r, 7);
    const st = new THREE.Mesh(mergeGeometries([ast([[0, -0.1, 0], [0.03, 0.9, 0.02], [-0.02, 1.9, 0], [0.04, 2.9, 0]], 0.075), ast([[0, 1.5, 0], [0.3, 2.0, 0.15], [0.55, 2.6, 0.2]], 0.035), ast([[0, 1.7, 0], [-0.3, 2.2, 0.1], [-0.4, 2.8, 0.2]], 0.032), ast([[0, 1.6, 0], [0.05, 2.1, 0.35], [0.1, 2.5, 0.6]], 0.03)])!, rinde);
    st.position.set(bx, 0, bz); st.castShadow = true; scene.add(st);
    const lg = new THREE.BufferGeometry();
    lg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0.045, 0.012, 0.05, 0, 0, 0.13, 0, 0, 0, 0, 0, 0.13, -0.045, 0.012, 0.05], 3)); lg.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3));
    const lm = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    lm.onBeforeCompile = (s) => { // Blätter werfen Licht wie eine runde Krone, nicht wie Papierschnipsel
      s.vertexShader = s.vertexShader.replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalize((viewMatrix * vec4(instanceMatrix[3].xyz * vec3(1., .8, 1.) + vec3(0., .25, 0.), 0.)).xyz);');
      s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;');
    };
    const n = klein ? 2600 : 4200, l = new THREE.InstancedMesh(lg, lm, n), k = [[0, 3.0, 0, 0.75], [0.5, 2.7, 0.2, 0.55], [-0.42, 2.85, 0.15, 0.55], [0.1, 2.55, 0.55, 0.5], [0.1, 3.5, 0.05, 0.5], [0.05, 2.7, -0.45, 0.5]];
    l.position.set(bx, 2.95, bz);
    for (let i = 0; i < n; i++) {
      const c = k[i % k.length], a = rnd() * 6.283, u = rnd() * 2 - 1, r = c[3] * Math.pow(rnd(), 0.28), w = Math.sqrt(1 - u * u);
      m4.compose(v.set(c[0] + Math.cos(a) * w * r, c[1] - 2.95 + u * r * 0.85, c[2] + Math.sin(a) * w * r), q.setFromEuler(eu.set(rnd() * 1.6 - 0.8, rnd() * 6.28, rnd() * 1.6 - 0.8)), new THREE.Vector3().setScalar(0.85 + rnd() * 0.6));
      l.setMatrixAt(i, m4); l.setColorAt(i, col.setHSL(0.245 + rnd() * 0.05, 0.5 + rnd() * 0.12, 0.09 + rnd() * 0.07 + (r / c[3]) * 0.035));
    }
    l.castShadow = true; scene.add(l);
  }
  const kegel: THREE.Object3D[] = [];
  { // Leitkegel
    const o = new THREE.MeshStandardMaterial({ color: 0xff4d0d, roughness: 0.55 }), w = new THREE.MeshStandardMaterial({ color: 0xf6f6f2, roughness: 0.4 });
    const og = mergeGeometries([new THREE.BoxGeometry(0.34, 0.035, 0.34).translate(0, 0.018, 0), new THREE.CylinderGeometry(0.028, 0.125, 0.5, 20).translate(0, 0.28, 0)])!, wg = mergeGeometries([new THREE.CylinderGeometry(0.063, 0.087, 0.12, 20).translate(0, 0.3, 0), new THREE.CylinderGeometry(0.036, 0.05, 0.07, 20).translate(0, 0.45, 0)])!;
    for (const [x, z] of [[-3.75, 3.1], [3.8, 0.1]]) { const g = new THREE.Group(); for (const [ge, ma] of [[og, o], [wg, w]] as const) { const a = new THREE.Mesh(ge, ma); a.castShadow = a.receiveShadow = true; g.add(a); } g.position.set(x, 0, z); g.rotation.y = rnd() * 2; kegel.push(g); scene.add(g); }
  }
  { // vorhandene Gasleitung mit Trassenwarnband
    const g = new THREE.CylinderGeometry(0.065, 0.065, W + 0.1, 20).rotateZ(Math.PI / 2), a = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0xf5c400, roughness: 0.4 }));
    a.position.set(0, GAS_Y, GAS_Z); a.castShadow = a.receiveShadow = true;
    const innen = new THREE.Mesh(new THREE.CircleGeometry(0.048, 20).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x14120c })); innen.position.set(W / 2 + 0.052, GAS_Y, GAS_Z);
    const c = document.createElement('canvas'); c.width = 512; c.height = 48; const x = c.getContext('2d')!; x.fillStyle = '#ffd400'; x.fillRect(0, 0, 512, 48); x.fillStyle = '#1a1a1a'; x.font = '700 32px sans-serif'; x.fillText('ACHTUNG GASLEITUNG', 40, 36);
    const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.repeat.x = 6; t.colorSpace = THREE.SRGBColorSpace;
    const b = new THREE.Mesh(new THREE.PlaneGeometry(W + 0.02, 0.13, 60, 1).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: t, roughness: 0.5, side: THREE.DoubleSide }));
    b.position.set(0, -0.56, GAS_Z); b.castShadow = true;
    scene.add(a, innen, b);
  }
  // Tiefenskala auf der Schnittfläche
  const skala = (() => {
    const c = document.createElement('canvas'), k = 256; c.width = 2.6 * k; c.height = TIEFE * k; const x = c.getContext('2d')!;
    x.fillStyle = 'rgba(255,251,240,.97)'; x.fillRect(26, 0, 9, c.height);
    for (let d = 0.5; d < TIEFE; d += 0.5) x.fillRect(26, d * k - 4, d % 1 ? 34 : 66, 8);
    x.shadowColor = 'rgba(28,14,0,.8)'; x.shadowBlur = 14; x.font = '720 76px "Archivo Variable", sans-serif';
    x.fillText('1 m', 108, 1 * k + 27); x.fillText('2 m', 108, 2 * k + 27);
    for (const [t, d] of [['Lehm', 0.66], ['Sand', 1.5], ['Kies', 2.42]] as const) x.fillText(t, 330, d * k + 27);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const o = new THREE.Mesh(new THREE.PlaneGeometry(2.6, TIEFE), new THREE.MeshBasicMaterial({ map: t, transparent: true, toneMapped: false })); o.position.set(-W / 2 + 1.36, -TIEFE / 2, D / 2 + 0.012); scene.add(o); return o;
  })();
  { // Schatten auf dem Untergrund
    const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; x.filter = 'blur(16px)'; x.fillStyle = 'rgba(30,24,18,.75)'; x.fillRect(52, 52, 152, 152);
    const o = new THREE.Mesh(new THREE.PlaneGeometry(W * 1.62, D * 1.62).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, toneMapped: false })); o.position.set(0.12, -TIEFE - 0.01, 0); scene.add(o);
    const s = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ color: 0x2a2018, opacity: 0.22 })); s.position.y = -TIEFE - 0.005; s.receiveShadow = true; scene.add(s);
  }
  // Erdkrümel
  const KN = 260, krMat = losMat, kr = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.034, 0), krMat, KN); kr.frustumCulled = false; kr.castShadow = true;
  const kp = Array.from({ length: KN }, () => ({ p: new THREE.Vector3(0, -99, 0), v: new THREE.Vector3(), s: 0, a: false })); let kn = 0;
  scene.add(kr);
  const kruemel = (p: THREE.Vector3, n: number, streu: number, runter = 0) => { for (let i = 0; i < n; i++) { const k = kp[kn++ % KN]; k.a = true; k.s = 0.5 + rnd() * rnd() * 2.2; k.p.set(p.x + (rnd() - 0.5) * streu, p.y + (rnd() - 0.5) * 0.25, p.z + (rnd() - 0.5) * streu); k.v.set((rnd() - 0.5) * 0.9, -runter * rnd(), (rnd() - 0.5) * 0.9); } };

  // ── Zustand ──
  let art = opt.art, striche: Strich[] = [], beispiel = true, zeichnet: P2 | null = null;
  let modus: 'graben' | 'glatt' | 'fertig' | 'zu' = 'fertig', nachZu: (() => void) | null = null;
  let z: null | { t: number; f: Record<keyof Haltung, (t: number) => number>; spot: P2; rc: number; unten: boolean; v: number; ladung: number; ab: number; fahrt: number; tempo: number; grub: boolean; q: number } = null;
  let beruehrt = false;
  let parken = 1, parkY = 0.04, hp: Haltung = { th: 0, r: 4, y: 2, ph: -3 };
  let rohre: { m: THREE.Mesh; t: number }[] = [], gasPunkt: P2 | null = null, uhr = 0, vol = 0, lang = 0;

  const proben = (pts: P2[]) => { // gleichmäßige Grabpunkte entlang der Linie
    const out: P2[] = [], s = 0.62; let rest = 0;
    if (pts.length < 2) return pts.slice();
    for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], l = Math.hypot(b.x - a.x, b.z - a.z); let d = rest; for (; d <= l; d += s) out.push({ x: lerp(a.x, b.x, d / l), z: lerp(a.z, b.z, d / l) }); rest = d - l; }
    const e = pts[pts.length - 1]; out.push(e);
    return out.map((p) => ({ x: p.x, z: Math.min(p.z, D / 2 - 0.05) }));
  };
  const messen = () => {
    lang = 0; gasPunkt = null;
    for (const s of striche) for (let i = 1; i < s.pts.length; i++) {
      const a = s.pts[i - 1], b = s.pts[i]; lang += Math.hypot(Math.min(b.z, D / 2) - Math.min(a.z, D / 2), b.x - a.x);
      if ((a.z - GAS_Z) * (b.z - GAS_Z) <= 0 && a.z !== b.z) gasPunkt = { x: lerp(a.x, b.x, (GAS_Z - a.z) / (b.z - a.z)), z: GAS_Z };
    }
    vol = boden.volumen();
  };
  const melden = () => { let offen = 0, n = 0; if (modus === 'graben') for (const s of striche) for (const p of s.proben) { n++; if (boden.offen(p.x, p.z) > 0.08) offen++; } opt.melden({ laenge: lang, volumen: vol, arbeitet: modus !== 'fertig', fertig: modus === 'fertig' && striche.length > 0, beispiel, offen: n ? offen / n : 0, gas: !!gasPunkt && boden.h(gasPunkt.x, gasPunkt.z) < GAS_Y }); };
  const planen = () => { boden.planLeeren(false); for (const s of striche) { if (s.pts.length === 1) boden.planSegment(s.pts[0], s.pts[0], art); for (let i = 1; i < s.pts.length; i++) boden.planSegment(s.pts[i - 1], s.pts[i], art); } messen(); };
  const rohreWeg = () => { for (const r of rohre) { scene.remove(r.m); r.m.geometry.dispose(); (r.m.material as THREE.Material).dispose(); } rohre = []; };
  const verlegen = () => {
    rohreWeg();
    for (const s of striche) {
      if (s.pts.length < 2) continue;
      const pts = s.pts.filter((_, i) => i % 3 === 0 || i === s.pts.length - 1).map((p) => new THREE.Vector3(p.x, -art.tiefe + art.radius + 0.035, Math.min(p.z, D / 2 + 0.05)));
      const uniq = pts.filter((p, i) => !i || p.distanceTo(pts[i - 1]) > 0.03); if (uniq.length < 2) continue;
      const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(uniq), Math.min(220, uniq.length * 8), art.radius, 16);
      const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: art.farbe, roughness: 0.38, side: THREE.DoubleSide })); m.castShadow = m.receiveShadow = true; g.setDrawRange(0, 0); scene.add(m); rohre.push({ m, t: 0 });
    }
  };

  const naechster = () => { for (const s of striche) for (const p of s.proben) if (boden.offen(p.x, p.z) > 0.08) return p; return null; };
  const zyklus = (p: P2) => {
    const h0 = bagger.h, x0 = bagger.wurzel.position.x, wunsch = clamp(p.x * 0.6 - 0.5, -1.7, 0.3), x1 = Math.abs(wunsch - x0) > 0.75 || Math.hypot(p.x - x0, p.z - ZM) > 6.7 ? wunsch : x0;
    const th = Math.atan2(p.z - ZM, p.x - x1), rs = Math.hypot(p.z - ZM, p.x - x1), rh = Math.hypot(HAUFEN.x - x1, HAUFEN.z - ZM) + (rnd() - 0.5) * 0.5, thH = Math.atan2(HAUFEN.z - ZM, HAUFEN.x - x1) + (rnd() - 0.5) * 0.16;
    const oben = boden.h(p.x, p.z), so = boden.sohle(p.x, p.z), yd = Math.max(so, oben - 0.72), ho = boden.h(HAUFEN.x, HAUFEN.z);
    const rein = Math.max(3.1, rs - 0.55), anfahrt = Math.max(0.45, Math.min(0.8, Math.abs(h0.th - th) * 0.5));
    let last = 0; for (const s of striche) for (const a of s.proben) last += Math.ceil(boden.offen(a.x, a.z) / 0.72);
    const a = anfahrt;
    z = {
      t: 0, spot: p, rc: Math.max(0.6, Boden.rand(art) * (-yd / art.tiefe) + 0.3), unten: yd <= so + 0.02, v: 0, ladung: 0, ab: 0, fahrt: x1 - x0, grub: false, q: a, tempo: clamp(0.95 + last * 0.035, 1, 1.75),
      f: {
        th: bahn([[0, h0.th], [a, th], [a + 0.95, th], [a + 1.75, thH], [a + 2.15, thH]]),
        r: bahn([[0, h0.r], [a, rs + 0.42], [a + 0.25, rs + 0.4], [a + 0.65, Math.max(2.5, rs - 0.38)], [a + 0.95, rein], [a + 1.7, rh + 0.1], [a + 2.15, rh]]),
        y: bahn([[0, h0.y], [a * 0.5, Math.max(h0.y * 0.7, 1.0)], [a, Math.max(oben, yd) + 0.28], [a + 0.25, yd + 0.06], [a + 0.65, yd], [a + 0.95, Math.max(yd + 0.95, 0.35)], [a + 1.3, 1.7], [a + 1.75, ho + 1.35], [a + 2.15, ho + 1.25]]),
        ph: bahn([[0, h0.ph], [a, -1.3], [a + 0.25, -1.5], [a + 0.65, -2.35], [a + 0.92, -3.25], [a + 1.72, -3.25], [a + 2.12, -0.75]]),
      },
    };
  };

  const schritt = (dt: number) => {
    uhr += dt; boden.wind.value = uhr;
    if (modus === 'zu') { const m = boden.angleichen(1 - Math.exp(-dt * 5), true); if (m < 0.01) { boden.angleichen(1, true); modus = 'fertig'; const n = nachZu; nachZu = null; n?.(); melden(); } }
    if (modus === 'graben' && !z) { const p = naechster(); if (p) zyklus(p); else if (!zeichnet) { modus = 'glatt'; parken = 0; hp = { ...bagger.h }; const px = bagger.wurzel.position.x + Math.cos(0.62) * 4.1, pz = ZM + Math.sin(0.62) * 4.1; parkY = 0.04; for (let i = -4; i <= 4; i++) parkY = Math.max(parkY, boden.T[boden.i(px + i * 0.12, pz)] < -0.1 ? 0.7 : 0.04, boden.h(px + i * 0.12, pz) + 0.05); } }
    if (!z && parken < 1 && modus !== 'zu') { parken = Math.min(1, parken + dt / 1.6); const u = smoothstep(parken, 0, 1), b = smoothstep(parken, 0.3, 1); bagger.setze({ th: lerp(hp.th, 0.62, u), r: lerp(hp.r, 4.1, u), y: lerp(hp.y, parkY, b), ph: lerp(hp.ph, -2.0, u) }); }
    if (modus === 'glatt') { const m = boden.angleichen(1 - Math.exp(-dt * 7), false); if (m < 0.03) { modus = 'fertig'; verlegen(); melden(); } }
    if (z) {
      const c = z, t0 = c.t; c.t += dt * c.tempo; const t = c.t, a = c.q;
      if (c.fahrt) { const u = (x: number) => smoothstep(x, 0, a); bagger.fahren(c.fahrt * (u(t) - u(t0))); }
      // Zug in kleinen Teilschritten, damit die Schneide keine Löcher lässt
      const n = Math.max(1, Math.ceil((t - t0) / 0.03));
      for (let i = 1; i <= n; i++) {
        const ti = t0 + ((t - t0) * i) / n;
        bagger.setze({ th: c.f.th(ti), r: c.f.r(ti), y: c.f.y(ti), ph: c.f.ph(ti) });
        if (ti > a && ti < a + 0.8 && !zuSperre()) { const s = bagger.spitze; c.ladung += boden.graben(s.x, s.z, s.y, c.rc); }
      }
      const s = bagger.spitze;
      if (t > a + 0.1 && t < a + 0.7) kruemel(s, 1, 0.5);
      if (t < a + 1.7) bagger.fuell = Math.max(bagger.fuell, smoothstep(t, a + 0.2, a + 0.75) * clamp(0.45 + c.ladung * 1.6, 0.45, 1));
      if (t > a && t < a + 0.7) losMat.color.lerp(col.setHex(s.y < -1.05 ? 0xa9824f : s.y < -0.35 ? 0x855227 : 0x4a3322), 0.12);
      if (!c.grub && t > a + 0.82) { c.grub = true; if (c.unten) boden.putzen(c.spot.x, c.spot.z, 0.5, 0.7); melden(); }
      if (t > a + 0.75 && t < a + 1.6 && rnd() < 0.3) kruemel(v.set(s.x, s.y + 0.2, s.z), 1, 0.4);
      if (t > a + 1.78 && t < a + 2.15) {
        const f = Math.min(1, (t - a - 1.78) / 0.34), d = f - c.ab; c.ab = f; bagger.fuell = Math.max(0, bagger.fuell * (1 - f));
        const soll = clamp(vol * 1.15, 0.3, 2.7), rest = Math.max(0, soll - boden.haufen);
        boden.schuetten(HAUFEN.x, HAUFEN.z, Math.min(c.ladung * 1.2, rest) * d, Math.max(-1.3, c.f.y(a + 0.5) * 0.62));
        kruemel(v.set(s.x, s.y + 0.15, s.z), 5, 0.55, 1.5);
      }
      if (t >= a + 2.15) { bagger.fuell = 0; z = null; }
      bagger.wurzel.rotation.z = lerp(bagger.wurzel.rotation.z, t > a && t < a + 0.7 ? 0.006 * Math.sin(uhr * 40) : 0, 0.3);
    }
    // Krümel
    for (let i = 0; i < KN; i++) { const k = kp[i]; if (k.a) { k.v.y -= 9.8 * dt; k.p.addScaledVector(k.v, dt); if (k.p.y < boden.h(clamp(k.p.x, -W / 2, W / 2), clamp(k.p.z, -D / 2, D / 2)) || k.p.y < -TIEFE) { k.a = false; k.p.y = -99; } } m4.compose(k.p, q.setFromEuler(eu.set(k.p.y * 9, i, k.p.x * 7)), eins.setScalar(k.a ? k.s : 0.001)); kr.setMatrixAt(i, m4); }
    eins.setScalar(1); kr.instanceMatrix.needsUpdate = true;
    for (const r of rohre) if (r.t < 1) { r.t = Math.min(1, r.t + dt / 1.1); const g = r.m.geometry as THREE.TubeGeometry; g.setDrawRange(0, Math.floor((g.index!.count / 96) * smoothstep(r.t, 0, 1)) * 96); }
    for (const k of kegel) k.position.y += (boden.h(k.position.x, k.position.z) - k.position.y) * Math.min(1, dt * 9);
    // Skala weicht einem Graben an der Kante
    let frei = true; for (let x = -W / 2 + 0.1; x < -W / 2 + 2.4; x += 0.1) if (boden.h(x, D / 2) < -0.05) frei = false;
    const sm = skala.material as THREE.MeshBasicMaterial; sm.opacity += ((frei ? 1 : 0) - sm.opacity) * Math.min(1, dt * 6);
  };
  const zuSperre = () => modus === 'zu';

  // ── Kamera ──
  let az = 0.42, el = 0.6, azZ = 0.42, elZ = 0.6, breite = 1, hoehe = 1;
  const ecken: THREE.Vector3[] = []; for (const x of [-W / 2, W / 2]) for (const y of [-TIEFE, 0]) for (const zz of [-D / 2, D / 2]) ecken.push(new THREE.Vector3(x, y, zz));
  ecken.push(new THREE.Vector3(-W / 2 + 0.45, 3.95, -D / 2 + 0.55), new THREE.Vector3(-0.8, 3.7, ZM), new THREE.Vector3(1.2, 3.3, 0));
  const richten = () => {
    const f = opt.frei(), hoch = breite < hoehe, ziel = new THREE.Vector3(0, -0.6, 0);
    cam.aspect = breite / hoehe; cam.clearViewOffset();
    const dir = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
    let lo = 8, hi = 70, bb = [0, 0, 0, 0];
    const p = new THREE.Vector3();
    for (let i = 0; i < 18; i++) {
      const d = (lo + hi) / 2; cam.position.copy(ziel).addScaledVector(dir, d); cam.lookAt(ziel); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      bb = [9, 9, -9, -9]; for (const e of ecken) { p.copy(e).project(cam); bb = [Math.min(bb[0], p.x), Math.min(bb[1], p.y), Math.max(bb[2], p.x), Math.max(bb[3], p.y)]; }
      const w = ((bb[2] - bb[0]) / 2) * breite, h = ((bb[3] - bb[1]) / 2) * hoehe;
      if (w > f.w * (hoch ? 1.07 : 1) || h > f.h) lo = d; else hi = d;
    }
    const cx = ((bb[0] + bb[2]) / 4 + 0.5) * breite, cy = (0.5 - (bb[1] + bb[3]) / 4) * hoehe;
    cam.setViewOffset(breite, hoehe, cx - (f.x + f.w / 2), cy - (f.y + f.h / 2), breite, hoehe);
    cam.updateMatrixWorld();
  };
  const groesse = () => { breite = canvas.clientWidth; hoehe = canvas.clientHeight; renderer.setSize(breite, hoehe, false); richten(); };
  new ResizeObserver(groesse).observe(canvas); addEventListener('resize', groesse);

  // ── Finger ──
  let flug = !opt.ruhig; // Auftakt: vom Schnitt mit der Tiefenskala zum offenen Graben
  const strahl = new THREE.Raycaster(), ebene = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), ndc = new THREE.Vector2();
  const treffer = (e: PointerEvent) => { const r = canvas.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2); strahl.setFromCamera(ndc, cam); const p = strahl.ray.intersectPlane(ebene, new THREE.Vector3()); return p ? { x: p.x, z: p.z } : null; };
  const imFeld = (p: P2 | null) => !!p && Math.abs(p.x) < W / 2 + 0.1 && p.z > ZMIN - 0.25 && p.z < D / 2 + 0.55;
  const kappen = (p: P2) => ({ x: clamp(p.x, -W / 2 + 0.35, W / 2 - 0.35), z: clamp(p.z, ZMIN, D / 2 + 0.12) });
  let dreh: null | { x: number; y: number; az: number; el: number } = null, aktiv = -1;
  const beginnen = (p: P2) => {
    zeichnet = p; striche.push({ pts: [p], proben: [p] }); boden.planSegment(p, p, art); boden.sprayen(p, p); rohreWeg(); modus = 'graben'; messen(); melden();
  };
  canvas.addEventListener('pointerdown', (e) => {
    if (aktiv >= 0) return; beruehrt = true; aktiv = e.pointerId; try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetisches Ereignis */ }
    if (flug) { flug = false; azZ = az; elZ = el; } // wer zeichnet, dem dreht sich nichts mehr weg
    const p = treffer(e);
    if (!imFeld(p) || e.button === 2) { dreh = { x: e.clientX, y: e.clientY, az: azZ, el: elZ }; return; }
    if (beispiel || lang > 16) { // Beispiel räumen, eigene Linie beginnt sofort
      beispiel = false; striche = []; boden.planLeeren(); rohreWeg(); z = null; bagger.fuell = 0; modus = 'zu'; const g = kappen(p!); zeichnet = g; const warte: P2[] = [g];
      wartet = warte; boden.sprayen(g, g); nachZu = () => { wartet = null; boden.planLeeren(false); zeichnet = null; beginnen(warte[0]); for (const w of warte.slice(1)) weiter(w); if (!gedrueckt) ende(); };
      gedrueckt = true; lang = vol = 0; melden();
    } else { gedrueckt = true; if (modus === 'zu') return; beginnen(kappen(p!)); }
  });
  let wartet: P2[] | null = null, gedrueckt = false;
  const weiter = (p: P2) => {
    const s = striche[striche.length - 1]; if (!s || !zeichnet) return;
    const l = s.pts[s.pts.length - 1]; const g = { x: lerp(l.x, p.x, 0.75), z: lerp(l.z, p.z, 0.75) };
    if (Math.hypot(g.x - l.x, g.z - l.z) < 0.1 || lang > 16) return;
    s.pts.push(g); s.proben = proben(s.pts); boden.planSegment(l, g, art); boden.sprayen(l, g); zeichnet = g; messen(); melden();
  };
  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerId !== aktiv) return;
    if (dreh) { azZ = clamp(dreh.az - (e.clientX - dreh.x) * 0.0055, -0.75, 1.15); elZ = clamp(dreh.el + (e.clientY - dreh.y) * 0.004, 0.3, 1.05); return; }
    const p = treffer(e); if (!p) return; const g = kappen(p);
    if (wartet) { const l = wartet[wartet.length - 1]; if (Math.hypot(g.x - l.x, g.z - l.z) > 0.1) { wartet.push(g); boden.sprayen(l, g); } } else weiter(g);
  });
  const ende = () => { zeichnet = null; };
  const los = (e: PointerEvent) => { if (e.pointerId !== aktiv) return; aktiv = -1; dreh = null; gedrueckt = false; if (!wartet) ende(); };
  canvas.addEventListener('pointerup', los); canvas.addEventListener('pointercancel', los);
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());

  // ── Beispielgraben: halb fertig, der Bagger ist mitten in der Arbeit ──
  {
    const k = new THREE.CatmullRomCurve3([[1.55, 3.72], [1.35, 2.4], [0.45, 1.3], [-0.9, 0.7], [-2.5, 0.55]].map(([x, zz]) => new THREE.Vector3(x, 0, zz)));
    const pts = k.getSpacedPoints(48).map((p) => ({ x: p.x, z: p.z }));
    striche = [{ pts, proben: proben(pts) }]; for (let i = 1; i < pts.length; i++) boden.sprayen(pts[i - 1], pts[i]);
    planen(); modus = 'graben';
    const bis = opt.ruhig ? 999 : 5; let n = 0;
    while (n++ < 4000) { schritt(1 / 30); if (!z && striche[0].proben.filter((p) => boden.offen(p.x, p.z) > 0.08).length <= striche[0].proben.length - bis) break; if (modus !== 'graben') break; }
    if (opt.ruhig) for (let i = 0; i < 120; i++) schritt(1 / 30); else for (let i = 0; i < 10; i++) schritt(1 / 30);
  }

  // ── Bild ──
  const pv = new THREE.Vector3();
  const zeichne = () => {
    boden.hochladen(); renderer.render(scene, cam);
    const sichtbar = !!gasPunkt && boden.h(gasPunkt.x, gasPunkt.z) < GAS_Y - 0.02 && modus !== 'zu';
    opt.hinweis.classList.toggle('an', sichtbar);
    if (gasPunkt && sichtbar) { pv.set(gasPunkt.x, GAS_Y + 0.05, gasPunkt.z).project(cam); opt.hinweis.style.transform = `translate(${(((pv.x + 1) / 2) * breite).toFixed(1)}px, ${(((1 - pv.y) / 2) * hoehe).toFixed(1)}px)`; }
  };
  groesse(); boden.hochladen(); if (opt.software) renderer.compile(scene, cam); else await renderer.compileAsync(scene, cam); zeichne();
  let vorher = 0, mittel = 16, lauf = true, letztes = 0; if (flug && !opt.software) { az = -0.5; el = 0.42; }
  const bild = (t: number) => {
    if (!lauf) return; requestAnimationFrame(bild);
    if (opt.software && (!beruehrt || t - letztes < 400)) { vorher = t; return; } letztes = t; // ohne Grafikchip: Standbild, bis jemand zeichnet
    const roh = t - vorher; vorher = t; if (roh > 1000) return;
    mittel += (roh - mittel) * 0.04; // zu langsam: Auflösung senken statt ruckeln
    if (!opt.software && mittel > 27 && dpr > 1) { dpr = Math.max(1, dpr - 0.25); renderer.setPixelRatio(dpr); renderer.setSize(breite, hoehe, false); mittel = 18; }
    const dt = Math.min(roh / 1000, 0.05);
    if (Math.abs(azZ - az) > 1e-4 || Math.abs(elZ - el) > 1e-4) { const k = 1 - Math.exp(-dt * (dreh ? 14 : flug ? 1.1 : 5)); az += (azZ - az) * k; el += (elZ - el) * k; richten(); }
    schritt(dt); zeichne();
  };
  const an = () => { if (!lauf) return; vorher = performance.now(); requestAnimationFrame(bild); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) lauf = false; else { lauf = true; an(); } });
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lauf = false; }); canvas.addEventListener('webglcontextrestored', () => { lauf = true; boden.dirty = true; an(); });
  const api = {
    art(a: ArtUI) { // andere Leitung: dieselbe Linie, neue Tiefe
      beruehrt = true; art = a; if (wartet) return; rohreWeg(); planen(); z = null; bagger.fuell = 0;
      boden.angleichenHoch(); modus = 'graben'; melden();
    },
    zuschuetten() { beruehrt = true; beispiel = false; striche = []; z = null; bagger.fuell = 0; boden.planLeeren(); rohreWeg(); modus = 'zu'; nachZu = null; messen(); melden(); },
    /** nur für die Bildprüfung */
    test: { scharf: (d: number) => { dpr = d; renderer.setPixelRatio(d); renderer.setSize(breite, hoehe, false); }, schritt, zeichne, halt: () => { lauf = false; }, blick: (a: number, b: number) => { az = azZ = a; el = elZ = b; richten(); }, zustand: () => ({ modus, lang, vol, haufen: boden.haufen, zyklus: !!z }), pixel: (x: number, zz: number) => { pv.set(x, 0, zz).project(cam); return [((pv.x + 1) / 2) * breite, ((1 - pv.y) / 2) * hoehe]; } },
    los: an,
  };
  melden();
  return api;
}
