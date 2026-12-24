// Bühne: Licht, Kamera, Kulisse, Ablaufsteuerung der vier Arbeiten, Leitungsweg zeichnen.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Boden, X0, X1, Z0, Z1, TIEFE, STRASSE, rnd, saat, type P2 } from './boden';
import { Bagger } from './bagger';
import { Lkw, Walze, Verdichter, Arbeiter, Auto, Dumper } from './fahrzeuge';
import { ausblenden } from './kante';
import { Haus, HAUS } from './haus';
import { RUHE, texte } from './texte';
import { ARBEITEN, PFAD, abfahrt, dauern, type ArbeitId, type Kamera, type Lauf, type Schritt, type Wahl, type Welt } from './arbeiten';

export type { ArbeitId, Wahl } from './arbeiten';
export type Meldung = { arbeit: ArbeitId; titel: string[]; schritt: number; text: string; fertig: boolean; anteil: number };
const { lerp, clamp } = THREE.MathUtils;

/** In welchem Schritt man eine Antwort im Modell zuerst sieht */
const SICHTBAR: Record<ArbeitId, Partial<Record<keyof Wahl, number>>> = { ruhe: {}, hausanschluss: { leitungen: 2 }, einfahrt: { stein: 3 }, keller: { daemmung: 2 }, baugrube: { keller: 1, platte: 3 } };
/** Zeitraffer: so viel schneller als gerechnet läuft eine Arbeit auf der Seite */
const TEMPO = 1.4;

export async function starte(canvas: HTMLCanvasElement, basis: string, opt: { software: boolean; ruhig: boolean; melden: (m: Meldung) => void; hinweis: HTMLElement; gezeichnet: (p: P2[] | null) => void; gedreht?: () => void; /** Anteil des laufenden Schritts, 0 bis 1 */ fort?: (u: number) => void }) {
  const klein = Math.min(innerWidth, innerHeight) < 600;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  // Schärfe: in Bewegung bis 2,5-fach (großer Schirm 2-fach), jedes stehende Bild so scharf, wie der Bildschirm kann
  const voll = opt.software ? 1 : Math.min(devicePixelRatio, klein ? 3 : 2), mind = Math.min(voll, klein ? 1.75 : 1.25); let dpr = Math.min(voll, klein ? 2.5 : 2);
  renderer.setPixelRatio(dpr); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 1, 90);

  const tl = new THREE.TextureLoader(), lade = async (n: string, srgb = false) => { const t = await tl.loadAsync(`${basis}tex/${n}.webp`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  const [erde, kies, gras, asphalt, klinker, himmel] = await Promise.all([lade('erde'), lade('kies'), lade('gras'), lade('asphalt'), lade('klinker', true), new HDRLoader().loadAsync(`${basis}tex/himmel.hdr`)]);
  himmel.mapping = THREE.EquirectangularReflectionMapping;
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(himmel).texture; scene.environmentIntensity = 1.15; pm.dispose(); himmel.dispose();
  const sonne = new THREE.DirectionalLight(0xffdcae, 3.9); sonne.position.set(-5.6, 9.6, 8.2); sonne.target.position.set(0, -0.6, 0.4); sonne.castShadow = true;
  sonne.shadow.mapSize.setScalar(klein ? 1536 : 2048); sonne.shadow.normalBias = 0.035; sonne.shadow.bias = -0.0004; sonne.shadow.radius = 2.5;
  Object.assign(sonne.shadow.camera, { left: -8.2, right: 8.2, top: 7.6, bottom: -7.2, near: 1, far: 30 });
  scene.add(sonne, sonne.target, new THREE.HemisphereLight(0xdfeaf2, 0x8a6f52, 0.35));

  const boden = new Boden({ erde, kies, gras, asphalt }, klein ? 11500 : 18000); scene.add(boden.gruppe);
  const haus = new Haus(klinker); scene.add(haus.g);
  const los = new THREE.MeshStandardMaterial({ color: 0x7a4c28, roughness: 1 });

  // ── Kulisse ──
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), eu = new THREE.Euler(), v = new THREE.Vector3(), eins = new THREE.Vector3(1, 1, 1), col = new THREE.Color();
  const garten = new THREE.Group(); scene.add(garten);
  {
    const holz = new THREE.MeshStandardMaterial({ roughness: 0.9 }), x0 = HAUS.x1 + 0.05, n = 34, z = new THREE.InstancedMesh(new THREE.BoxGeometry(0.105, 0.9, 0.022), holz, n + 30);
    for (let i = 0; i < n; i++) { m4.compose(v.set(x0 + 0.06 + (i * (X1 - x0 - 0.12)) / (n - 1), 0.48 + rnd() * 0.012, Z0 + 0.05), q.setFromEuler(eu.set(0, 0, (rnd() - 0.5) * 0.02)), eins); z.setMatrixAt(i, m4); z.setColorAt(i, col.setHSL(0.075, 0.2 + rnd() * 0.08, 0.3 + rnd() * 0.16)); }
    for (let i = 0; i < 30; i++) { m4.compose(v.set(X1 - 0.05, 0.48 + rnd() * 0.012, Z0 + 0.14 + i * 0.138), q.setFromEuler(eu.set((rnd() - 0.5) * 0.02, Math.PI / 2, 0)), eins); z.setMatrixAt(n + i, m4); z.setColorAt(n + i, col.setHSL(0.075, 0.2 + rnd() * 0.08, 0.36 + rnd() * 0.1)); }
    const g: THREE.BufferGeometry[] = []; for (const y of [0.24, 0.72]) g.push(new THREE.BoxGeometry(X1 - x0, 0.07, 0.035).translate((X1 + x0) / 2, y, Z0 + 0.085), new THREE.BoxGeometry(0.035, 0.07, 4.2).translate(X1 - 0.085, y, Z0 + 2.1));
    for (const [px, pz] of [[x0 + 0.04, Z0 + 0.1], [(x0 + X1) / 2 - 0.75, Z0 + 0.1], [(x0 + X1) / 2 + 0.75, Z0 + 0.1], [X1 - 0.09, Z0 + 0.1], [X1 - 0.09, Z0 + 1.5], [X1 - 0.09, Z0 + 2.9], [X1 - 0.09, Z0 + 4.18]]) g.push(new THREE.BoxGeometry(0.085, 1.12, 0.085).translate(px, 0.52, pz), new THREE.ConeGeometry(0.075, 0.06, 4, 1).rotateY(Math.PI / 4).translate(px, 1.11, pz));
    const r = new THREE.Mesh(mergeGeometries(g.map((e) => { const n = e.toNonIndexed(); n.deleteAttribute('uv'); return n; }))!, new THREE.MeshStandardMaterial({ color: 0x6d5a47, roughness: 0.9 })); for (const o of [z, r]) { o.castShadow = o.receiveShadow = true; garten.add(o); }
  }
  {
    const bx = X1 - 0.5, bz = Z0 + 0.6, rinde = new THREE.MeshStandardMaterial({ color: 0x5b4a3a, roughness: 1 }), ast = (p: [number, number, number][], r: number) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p.map((a) => new THREE.Vector3(...a))), 10, r, 7);
    const st = new THREE.Mesh(mergeGeometries([ast([[0, -0.1, 0], [0.03, 0.9, 0.02], [-0.02, 1.9, 0], [0.04, 2.9, 0]], 0.075), ast([[0, 1.5, 0], [0.3, 2.0, 0.15], [0.55, 2.6, 0.2]], 0.035), ast([[0, 1.7, 0], [-0.3, 2.2, 0.1], [-0.4, 2.8, 0.2]], 0.032), ast([[0, 1.6, 0], [0.05, 2.1, 0.35], [0.1, 2.5, 0.6]], 0.03)])!, rinde); st.position.set(bx, 0, bz); st.castShadow = true; garten.add(st);
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0.045, 0.012, 0.05, 0, 0, 0.13, 0, 0, 0, 0, 0, 0.13, -0.045, 0.012, 0.05], 3)); lg.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3));
    const lm = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    lm.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalize((viewMatrix * vec4(instanceMatrix[3].xyz * vec3(1., .8, 1.) + vec3(0., .25, 0.), 0.)).xyz);'); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;'); };
    const n = klein ? 2400 : 4000, l = new THREE.InstancedMesh(lg, lm, n), k = [[0, 3.0, 0, 0.75], [0.35, 2.7, 0.2, 0.5], [-0.42, 2.85, 0.15, 0.55], [0.1, 2.55, 0.55, 0.5], [0.1, 3.5, 0.05, 0.5], [0.05, 2.7, -0.35, 0.45]]; l.position.set(bx, 2.95, bz);
    for (let i = 0; i < n; i++) { const c = k[i % k.length], a = rnd() * 6.283, u = rnd() * 2 - 1, r = c[3] * Math.pow(rnd(), 0.28), w = Math.sqrt(1 - u * u); m4.compose(v.set(c[0] + Math.cos(a) * w * r, c[1] - 2.95 + u * r * 0.85, c[2] + Math.sin(a) * w * r), q.setFromEuler(eu.set(rnd() * 1.6 - 0.8, rnd() * 6.28, rnd() * 1.6 - 0.8)), new THREE.Vector3().setScalar(0.85 + rnd() * 0.6)); l.setMatrixAt(i, m4); l.setColorAt(i, col.setHSL(0.245 + rnd() * 0.05, 0.5 + rnd() * 0.12, 0.09 + rnd() * 0.07 + (r / c[3]) * 0.035)); }
    l.name = 'laub'; l.castShadow = true; garten.add(l);
    // dunkler Kern, damit die Krone nicht durchsichtig wirkt; Büsche am Zaun aus denselben Blättern
    const kern = new THREE.Mesh(mergeGeometries(k.map((c) => new THREE.IcosahedronGeometry(c[3] * 0.6, 2).scale(1, 0.85, 1).translate(c[0], c[1] - 2.95, c[2])))!, new THREE.MeshLambertMaterial({ color: 0x2f5c1a })); kern.position.copy(l.position); kern.name = 'laub'; garten.add(kern);
    const nb = klein ? 900 : 1500, bu = new THREE.InstancedMesh(lg, lm, nb), kb = [[4.6, 0.3, -2.55, 0.33], [4.62, 0.34, -1.95, 0.38], [4.63, 0.27, -1.4, 0.29]]; for (let i = 0; i < nb; i++) { const c = kb[i % 3], a = rnd() * 6.283, u = rnd() * 1.5 - 0.5, r = c[3] * Math.pow(rnd(), 0.22), wu = Math.sqrt(Math.max(0, 1 - u * u)); m4.compose(v.set(c[0] + Math.cos(a) * wu * r * 0.8, c[1] + u * r, c[2] + Math.sin(a) * wu * r), q.setFromEuler(eu.set(rnd() * 1.6 - 0.8, rnd() * 6.28, rnd() * 1.6 - 0.8)), new THREE.Vector3().setScalar(0.6 + rnd() * 0.5)); bu.setMatrixAt(i, m4); bu.setColorAt(i, i % 13 === 0 ? col.setHSL(0.93 + rnd() * 0.05, 0.6, 0.42) : col.setHSL(0.27 + rnd() * 0.05, 0.45 + rnd() * 0.12, 0.08 + rnd() * 0.07)); }
    bu.name = 'laub'; bu.castShadow = bu.receiveShadow = true; garten.add(bu); const bk = new THREE.Mesh(mergeGeometries(kb.map((c) => new THREE.IcosahedronGeometry(c[3] * 0.75, 2).scale(0.8, 1, 1).translate(c[0], c[1], c[2])))!, new THREE.MeshLambertMaterial({ color: 0x16300d })); bk.name = 'laub'; garten.add(bk);
  }
  { // Tiefborde an der Grundstücksgrenze
    const n = 10, b = new THREE.InstancedMesh(new THREE.BoxGeometry(0.988, 0.24, 0.1), new THREE.MeshStandardMaterial({ color: 0xaaa8a1, roughness: 0.9 }), n); for (let i = 0; i < n; i++) b.setMatrixAt(i, m4.makeTranslation(X0 + 0.5 + i, -0.095, STRASSE + 0.045)); b.castShadow = b.receiveShadow = true; scene.add(b);
  }
  { // Straße: Schachtdeckel, Rinne, Einlauf
    const g = new THREE.Group(), eisen = new THREE.MeshStandardMaterial({ color: 0x4a4c4e, roughness: 0.55, metalness: 0.6 }), rinne = new THREE.MeshStandardMaterial({ color: 0x8f8d87, roughness: 0.95 }), y = -0.066, ge: THREE.BufferGeometry[] = [new THREE.CylinderGeometry(0.33, 0.33, 0.012, 40).translate(4.1, y, 4.35), new THREE.TorusGeometry(0.345, 0.016, 8, 44).rotateX(Math.PI / 2).translate(4.1, y, 4.35), new THREE.BoxGeometry(0.42, 0.012, 0.26).translate(0.6, y, STRASSE + 0.25)];
    for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) if (Math.hypot(a, b) < 3.4) ge.push(new THREE.BoxGeometry(0.055, 0.012, 0.055).translate(4.1 + a * 0.088, y + 0.008, 4.35 + b * 0.088)); for (let k = 0; k < 6; k++) ge.push(new THREE.BoxGeometry(0.03, 0.012, 0.2).translate(0.45 + k * 0.06, y + 0.008, STRASSE + 0.25));
    const e = new THREE.Mesh(mergeGeometries(ge.map((q) => { const n = q.toNonIndexed(); n.deleteAttribute('uv'); return n; }))!, eisen); e.receiveShadow = true; g.add(e); const r = new THREE.Mesh(new THREE.BoxGeometry(10, 0.012, 0.16).translate(0, y - 0.002, STRASSE + 0.18), rinne); r.receiveShadow = true; g.add(r); scene.add(g);
  }
  { // Schatten unter dem Modell
    // zuerst gezeichnet, damit die ausblendende Straße sie nicht verdeckt
    const unten = { transparent: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor } as const;
    const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; x.filter = 'blur(16px)'; x.fillStyle = 'rgba(30,24,18,.75)'; x.fillRect(52, 52, 152, 152);
    const o = new THREE.Mesh(new THREE.PlaneGeometry((X1 - X0) * 1.62, (Z1 - Z0) * 1.62).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), ...unten, depthWrite: false, toneMapped: false })); o.position.set(0.12, -TIEFE - 0.01, 0.5); scene.add(o);
    const s = new THREE.Mesh(new THREE.PlaneGeometry(50, 50).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ color: 0x2a2018, opacity: 0.2, ...unten, depthWrite: false })); s.position.y = -TIEFE - 0.005; s.receiveShadow = true; o.renderOrder = -2; s.renderOrder = -1; scene.add(s);
  }
  // ── Krümel ──
  const KN = 260, kr = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.03, 0), los, KN); kr.frustumCulled = false; kr.castShadow = true; scene.add(kr);
  const kp = Array.from({ length: KN }, () => ({ p: new THREE.Vector3(0, -99, 0), v: new THREE.Vector3(), s: 0, a: false })); let kn = 0;

  // ── Fuhrpark, erst bei Bedarf gebaut ──
  const gebaut: THREE.Object3D[] = [];
  const spart = <T extends object>(name: string, f: () => T, g: (o: T) => THREE.Object3D) => { let o: T | null = null; return () => { if (!o) { o = f(); const k = g(o); k.name = name; k.visible = false; ausblenden(k); gebaut.push(k); scene.add(k); } return o; }; };
  const bagger: Partial<Record<string, Bagger>> = {}, MASS = { mini: [0.6, 0.42], mittel: [0.78, 1.0], gross: [0.98, 1.05] } as const;
  const lKipper = spart('kipper', () => new Lkw('kipper', los), (o) => o.g), lMischer = spart('mischer', () => new Lkw('mischer', los), (o) => o.g), lWalze = spart('walze', () => new Walze(), (o) => o.g), lPlatte = spart('platte', () => new Verdichter(), (o) => o.g), lStampfer = spart('stampfer', () => new Verdichter(true), (o) => o.g), lMann = spart('mann', () => new Arbeiter(), (o) => o.g), lAuto = spart('auto', () => new Auto(), (o) => o.g), lDumper = spart('dumper', () => new Dumper(los), (o) => o.g);
  const tmp = new THREE.Group(); scene.add(tmp);
  const w: Welt = {
    boden, haus, tmp, los, uhr: 0, immer: [], merk: {}, schnell: false, wahl: { leitungen: ['wasser', 'strom', 'glasfaser'], weg: null, stein: 'grau', daemmung: true, keller: false, platte: true },
    bagger(a) { if (!bagger[a]) { const [s, b] = MASS[a], o = new Bagger(los, s, b); ausblenden(o.wurzel); o.wurzel.visible = false; scene.add(o.wurzel); bagger[a] = o; } return bagger[a]!; },
    get kipper() { return lKipper(); }, get mischer() { return lMischer(); }, get walze() { return lWalze(); }, get platte() { return lPlatte(); }, get stampfer() { return lStampfer(); }, get mann() { return lMann(); }, get auto() { return lAuto(); }, get dumper() { return lDumper(); }, blick(k) { ziel = { ...ziel, ...k }; },
    kruemel(p, n, streu, runter = 0) { if (w.schnell) return; for (let i = 0; i < n; i++) { const k = kp[kn++ % KN]; k.a = true; k.s = 0.5 + rnd() * rnd() * 2.2; k.p.set(p.x + (rnd() - 0.5) * streu, p.y + (rnd() - 0.5) * 0.25, p.z + (rnd() - 0.5) * streu); k.v.set((rnd() - 0.5) * 0.9, -runter * rnd(), (rnd() - 0.5) * 0.9); } },
    hinweis(t, x = 0, y = 0, z = 0) { hText = t; hOrt.set(x, y, z); },
  };
  let hText: string | null = null; const hOrt = new THREE.Vector3();
  const verstecke = () => { for (const b of Object.values(bagger)) b!.wurzel.visible = false; for (const g of gebaut) g.visible = false; };

  // ── Ablauf ──
  let id: ArbeitId = 'ruhe', schritte: (Schritt & { titel: string; text: string })[] = [], nr = 0, lauf: Lauf | null = null, fertig = false, t0 = 0;
  /** was nebenher läuft: Maschinen, die die Arbeit nicht braucht, fahren ab; Steine werden getauscht */
  let neben: Lauf | null = null;
  const melden = () => opt.melden({ arbeit: id, titel: schritte.map((s) => s.titel), schritt: nr, text: schritte[nr].text, fertig, anteil: 0 });
  const aufbau = () => {
    saat(4711); w.immer = []; w.uhr = 0; w.merk = {}; hText = null;
    for (const o of [...tmp.children]) { tmp.remove(o); o.traverse((k) => { const m = k as THREE.Mesh; m.geometry?.dispose(); (m.material as THREE.Material)?.dispose?.(); }); }
    const A = ARBEITEN[id]; boden.neu(A.haus ? { x1: HAUS.x1 - 0.05, z1: HAUS.z1 - 0.05, y: HAUS.sohle } : null); haus.g.visible = garten.visible = A.haus; haus.neu(); verstecke(); for (const k of kp) { k.a = false; k.p.y = -99; }
    los.color.set(0x7a4c28); A.aufbau(w); bauplan();
  };
  const bauplan = () => { const tx = id === 'ruhe' ? [RUHE] : texte(id, w.wahl); schritte = ARBEITEN[id].schritte(w.wahl).map((x, i) => ({ ...x, ...tx[i] })); };
  const beginne = (i: number) => { nr = i; lauf = schritte[i].lauf(w); lauf.next(); ziel = schritte[i].kam; t0 = 0; ruhend = 0; };
  const durch = (schau = false) => { w.schnell = true; let n = 0; w.merk.schau = false; while (lauf && n++ < 4000 && !(schau && w.merk.schau)) { w.uhr += 1 / 14; if (lauf.next(1 / 14).done) lauf = null; } w.schnell = false; };
  /** zu einem Schritt springen: alles davor im Zeitraffer rechnen */
  const springe = (i: number, bisEnde: boolean | 'schau' = false) => { aufbau(); fertig = false; neben = null; if (i >= schritte.length) { nr = schritte.length; lauf = null; return; } for (let k = 0; k < i; k++) { beginne(k); durch(); } beginne(Math.min(i, schritte.length - 1)); if (bisEnde) { durch(bisEnde === 'schau'); fertig = !lauf && nr === schritte.length - 1; } melden(); };
  const schritt = (dt: number) => {
    w.uhr += dt; t0 += dt; boden.wind.value = w.uhr;
    if (neben && neben.next(dt).done) neben = null;
    if (lauf && lauf.next(dt).done) { lauf = null; if (nr < schritte.length - 1 && !opt.ruhig) beginne(nr + 1); else fertig = nr === schritte.length - 1; melden(); }
    for (const f of w.immer) f(dt); for (const b of Object.values(bagger)) if (b!.wurzel.visible) b!.schwinge(dt); Arbeiter.alle.forEach((a) => a.lebe(dt));
    for (let i = 0; i < KN; i++) { const k = kp[i]; if (k.a) { k.v.y -= 9.8 * dt; k.p.addScaledVector(k.v, dt); if (k.p.y < boden.hOder0(k.p.x, k.p.z) || k.p.y < -TIEFE) { k.a = false; k.p.y = -99; } } m4.compose(k.p, q.setFromEuler(eu.set(k.p.y * 9, i, k.p.x * 7)), v.setScalar(k.a ? k.s : 0.001)); kr.setMatrixAt(i, m4); }
    kr.instanceMatrix.needsUpdate = true;
  };

  // ── Kamera: jeder Schritt hat seinen Ausschnitt, seitlich wischen dreht ──
  let ziel: Kamera = { az: 0.44, el: 0.6, x: 0, y: -0.5, z: 0.5, b: 13, h: 11 }; const ist: Kamera = { ...ziel }; let dreh = 0, drehIst = 0, breite = 1, hoehe = 1;
  const richten = () => {
    cam.aspect = breite / hoehe; const th = Math.tan((cam.fov * Math.PI) / 360), d = Math.max(ist.h / 2 / th, ist.b / 2 / (th * cam.aspect)), az = ist.az + drehIst;
    cam.position.set(ist.x + Math.sin(az) * Math.cos(ist.el) * d, ist.y + Math.sin(ist.el) * d, ist.z + Math.cos(az) * Math.cos(ist.el) * d); cam.lookAt(ist.x, ist.y, ist.z); cam.far = d + 60; cam.near = Math.max(1, d - 26); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  };
  const kamera = (k: number) => { let m = 0; for (const a of ['az', 'el', 'x', 'y', 'z', 'b', 'h'] as const) { const dd = ziel[a] - ist[a]; m = Math.max(m, Math.abs(dd)); ist[a] += dd * k; } const dd = dreh - drehIst; drehIst += dd * Math.min(1, k * 4); richten(); return Math.max(m, Math.abs(dd)); };
  const groesse = () => { breite = canvas.clientWidth || 1; hoehe = canvas.clientHeight || 1; renderer.setSize(breite, hoehe, false); richten(); wecken(); };

  const pv = new THREE.Vector3();
  const zeichne = () => {
    boden.hochladen(); renderer.render(scene, cam);
    opt.hinweis.classList.toggle('an', !!hText);
    if (hText) { if (opt.hinweis.dataset.t !== hText) { opt.hinweis.dataset.t = hText; opt.hinweis.firstElementChild!.textContent = hText; } pv.copy(hOrt).project(cam); opt.hinweis.style.transform = `translate(${clamp(((pv.x + 1) / 2) * breite, 8, breite - 200).toFixed(1)}px, ${(((1 - pv.y) / 2) * hoehe).toFixed(1)}px)`; }
  };

  // ── Schleife: läuft nur, wenn sichtbar und etwas passiert ──
  // Bremse nur, wenn das Gerät dauerhaft unter 30 Bildern bleibt: erst Schatten jedes zweite Bild, dann Schärfe in Stufen. Bringt eine Stufe nichts, geht sie zurück.
  let ruck: number[] = [], schonen = 0, vorStufe = 0, stufen = 0, gerade = false, istVoll = false;
  const schaerfe = (d: number) => { if (renderer.getPixelRatio() === d) return; renderer.setPixelRatio(d); renderer.setSize(breite, hoehe, false); };
  const bremse = (ms: number) => {
    if (schonen > 0) { schonen -= ms; return; } if (ms > 250) return; ruck.push(ms); if (ruck.length < 70) return;
    const m = ruck.sort((a, b) => a - b)[35]; ruck = []; schonen = 500;
    if (vorStufe) { if (m > vorStufe * 0.92) { dpr = Math.min(voll, dpr + 0.25); stufen = 99; } vorStufe = 0; schaerfe(dpr); return; }
    if (m < 35 || stufen >= 99) return; if (!stufen) { stufen = 1; renderer.shadowMap.autoUpdate = false; return; }
    if (dpr > mind) { vorStufe = m; dpr = Math.max(mind, dpr - 0.25); schaerfe(dpr); }
  };
  /** Steht alles still, einmal in voller Schärfe zeichnen */
  const standbild = () => { if (istVoll) return; istVoll = true; schaerfe(voll); renderer.shadowMap.needsUpdate = true; zeichne(); };
  let vorher = 0, an = false, sichtbar = true, wartend = 0, ruhend = 0, halt = false;
  const bild = (t: number) => {
    wartend = 0; if (!an || !sichtbar || document.hidden || halt) { an = false; return; }
    const roh = t - vorher; vorher = t; const dt = Math.min(Math.max(roh, 0) / 1000, 0.05);
    if (!opt.software) bremse(roh);
    schritt(dt * (id === 'ruhe' ? 1 : TEMPO)); if (id !== 'ruhe') opt.fort?.(fertig ? 1 : Math.min(0.98, t0 / dauern(id, w.wahl)[nr])); const m = kamera(1 - Math.exp(-dt * 1.9)), steht = !lauf && !neben && m < 0.004 && !zeichnet && !wisch;
    if (steht && ruhend > 0.25 && !w.immer.length) { istVoll = false; standbild(); an = false; return; } // Regen im Keller hält die Schleife wach
    { if (istVoll) { istVoll = false; schaerfe(dpr); schonen = Math.max(schonen, 300); } gerade = !gerade; if (gerade) renderer.shadowMap.needsUpdate = true; zeichne(); }
    ruhend = steht ? ruhend + dt : 0;
    wartend = requestAnimationFrame(bild);
  };
  const wecken = () => { if (opt.software) { if (!wartend) wartend = requestAnimationFrame(() => { wartend = 0; if (breite > 1 && sichtbar) { kamera(1); zeichne(); } }); return; } ruhend = 0; if (an || !sichtbar || halt) return; an = true; vorher = performance.now(); schonen = Math.max(schonen, 700); ruck = []; vorStufe = 0; if (!wartend) wartend = requestAnimationFrame(bild); };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) wecken(); });
  new IntersectionObserver((e) => { sichtbar = e[e.length - 1].isIntersecting; if (sichtbar) wecken(); }, { rootMargin: '80px' }).observe(canvas);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); an = false; }); canvas.addEventListener('webglcontextrestored', () => { boden.dirty = boden.dirtyF = true; wecken(); });

  // ── Finger: waagerecht wischen dreht; im Zeichenmodus entsteht der Leitungsweg ──
  const strahl = new THREE.Raycaster(), ebene = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), ndc = new THREE.Vector2();
  const treffer = (e: PointerEvent): P2 | null => { const r = canvas.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2); strahl.setFromCamera(ndc, cam); const p = strahl.ray.intersectPlane(ebene, new THREE.Vector3()); return p ? { x: clamp(p.x, -4.4, -0.55), z: clamp(p.z, HAUS.z1, STRASSE) } : null; };
  let modus = false, vorMalen = 0, zeichnet: P2[] | null = null, wisch: null | { x: number; d: number; id: number } = null;
  canvas.addEventListener('pointerdown', (e) => {
    if (modus) { const p = treffer(e); if (!p) return; try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetisch */ } boden.sprayWeg(); zeichnet = [p]; boden.sprayen(p, p); wecken(); return; }
    wisch = { x: e.clientX, d: dreh, id: e.pointerId };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (zeichnet) { const p = treffer(e), l = zeichnet[zeichnet.length - 1]; if (!p) return; const n = { x: lerp(l.x, p.x, 0.7), z: lerp(l.z, p.z, 0.7) }; if (Math.hypot(n.x - l.x, n.z - l.z) > 0.12 && zeichnet.length < 90) { zeichnet.push(n); boden.sprayen(l, n); wecken(); } return; }
    if (wisch && e.pointerId === wisch.id) { const d = e.clientX - wisch.x; if (Math.abs(d) > 24) opt.gedreht?.(); if (Math.abs(d) > 6) { dreh = clamp(wisch.d - d * 0.0055, -1.3 - ziel.az, 1.2 - ziel.az); wecken(); } }
  });
  const los2 = () => {
    wisch = null; if (!zeichnet) return; const p = zeichnet; zeichnet = null;
    // Haus zur Straße, egal in welche Richtung gezogen wurde; Enden an Wand und Grenze
    let g = p[0].z > p[p.length - 1].z ? p.slice().reverse() : p; const lang = g[g.length - 1].z - g[0].z;
    if (lang < 1.2) { opt.gezeichnet(null); return; }
    const mono: P2[] = [{ x: g[0].x, z: HAUS.z1 }]; for (const a of g) if (a.z > mono[mono.length - 1].z + 0.22) mono.push(a); g = mono; g.push({ x: g[g.length - 1].x, z: STRASSE }); if (g[g.length - 1].z - g[g.length - 2].z < 0.05) g.splice(g.length - 2, 1);
    opt.gezeichnet(g.filter((_, i) => i === 0 || i === g.length - 1 || i % 2 === 0));
  };
  canvas.addEventListener('pointerup', los2); canvas.addEventListener('pointercancel', () => { wisch = null; if (zeichnet) los2(); });

  const api = {
    /** Eine Antwort geändert. Nie vorspulen: ist ihr Ergebnis noch nicht dran, läuft die Arbeit mit der neuen Antwort weiter; war es schon dran, wird genau dieser Schritt noch einmal gezeigt.
     *  Rückgabe: Schritt, in dem man die Antwort später sieht, oder null */
    aendern(wahl: Partial<Wahl>): { schritt: number; titel: string } | null {
      const neu = (Object.keys(SICHTBAR[id]) as (keyof Wahl)[]).filter((k) => k in wahl && String(wahl[k]) !== String(w.wahl[k])); if (!neu.length) return null;
      Object.assign(w.wahl, wahl); const i = Math.min(...neu.map((k) => SICHTBAR[id][k]!)), spaeter = () => { ARBEITEN[id].anpassen?.(w, nr); bauplan(); melden(); wecken(); return { schritt: i, titel: schritte[i].titel }; };
      if (opt.ruhig || opt.software) { springe(i, neu.includes('leitungen') || neu.includes('daemmung') ? 'schau' : true); wecken(); return null; }
      if (nr < i || (nr === i && w.merk.offen)) return spaeter();
      const tausch = w.merk.steinWechsel as (() => Lauf) | undefined; if (neu.includes('stein') && tausch) { bauplan(); melden(); while (neben && !neben.next(1).done); neben = tausch(); if (neben.next().done) neben = null; wecken(); return null; }
      if (!halt) canvas.animate([{ opacity: 0.25 }, { opacity: 1 }], { duration: 320, easing: 'ease-out' }); springe(i); wecken(); return null;
    },
    zeige(a: ArbeitId, wahl: Partial<Wahl>, i = 0, bisEnde = false) {
      const bewegt = !opt.ruhig && !opt.software, wartet = id === 'ruhe' && a !== 'ruhe' && !i && bewegt ? ([w.bagger('mini').wurzel, w.bagger('mittel').wurzel, w.kipper.g, w.mann.g].filter((o) => o.visible)) : [];
      if (wartet.length) { // wer gebraucht wird, bleibt und fängt an, die anderen fahren sichtbar ab
        const haus0 = haus.g.visible; id = a; Object.assign(w.wahl, wahl); dreh = 0; aufbau(); fertig = false; for (const o of wartet) o.visible = true; neben = abfahrt(w, a as 'keller'); beginne(0); neben.next();
        if (haus0 !== haus.g.visible && !halt) canvas.animate([{ opacity: 0.2 }, { opacity: 1 }], { duration: 420, easing: 'ease-out' }); melden(); wecken(); return;
      }
      if (a !== id && bewegt && !halt) canvas.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 420, easing: 'ease-out' }); id = a; Object.assign(w.wahl, wahl); dreh = 0; springe(i, bisEnde || opt.ruhig || opt.software); wecken(); },
    schritt(i: number) { springe(i,  opt.ruhig || opt.software); dreh = 0; wecken(); },
    zeichnen(anAus: boolean) { modus = anAus; canvas.classList.toggle('zeichnen', anAus); if (anAus) { vorMalen = nr; springe(0); durch(); boden.sprayWeg(); w.mann.g.visible = false; lauf = null; fertig = false; ziel = { az: 0.16, el: 0.95, x: -2.2, y: 0, z: 0.7, b: 5.6, h: 6.2 }; dreh = 0; wecken(); } },
    /** Zeichnen abgebrochen: dort weiter, wo man war */ zurueck() { springe(vorMalen); wecken(); },
    pfad: PFAD, groesse,
    test: {
      welt: w, id: () => id, szene: scene, renderer,
      /** alles, was sich nicht durchdringen darf (tools/kollision.mjs) */
      koerper: () => [...Object.entries(bagger).map(([n, b]) => ['bagger-' + n, b!.wurzel]), ...gebaut.map((g) => [g.name, g]), ['haus', haus.g], ['garten', garten], ['material', tmp]] as [string, THREE.Object3D][],
      /** Frontansicht einer Maschine, freigestellt, für „Passt der Bagger durch?“ */
      portraet(n: string) {
        const S2 = new THREE.Scene(); S2.environment = scene.environment; S2.environmentIntensity = 1.2; const l = new THREE.DirectionalLight(0xfff0dc, 3.4); l.position.set(6, 7, 4); S2.add(l, new THREE.HemisphereLight(0xdfeaf2, 0x6b5a48, 0.8));
        let o: THREE.Object3D; if (n in MASS) { const b = w.bagger(n as 'mini'); b.stelle(0, 0, 0, 0); b.setze({ th: 0, r: 3.0 * b.s, y: 0.55 * b.s, ph: -3.3 }); o = b.wurzel; } else if (n === 'kipper') { w.kipper.laden(0.8); w.kipper.kippen(0); w.kipper.stelle(0, 0, 0); o = w.kipper.g; } else if (n === 'walze') { w.walze.stelle(0, 0, 0, 0); o = w.walze.g; } else { w.platte.stelle(0, 0, 0, 0, 0); o = w.platte.g; }
        const eltern = o.parent!; o.visible = true; S2.add(o); o.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(o, true), g = bb.getSize(new THREE.Vector3()), m = bb.getCenter(new THREE.Vector3()), px = 640, hoch = Math.round((px * g.y) / g.z), k = new THREE.OrthographicCamera(-g.z / 2, g.z / 2, g.y / 2, -g.y / 2, 0.1, 60); k.position.set(30, m.y, m.z); k.lookAt(0, m.y, m.z);
        renderer.setPixelRatio(1); renderer.setSize(px, hoch, false); renderer.render(S2, k); const u = canvas.toDataURL('image/png'); eltern.add(o); o.visible = false; renderer.setPixelRatio(dpr); renderer.setSize(breite, hoehe, false); return { u, breite: g.z, hoch };
      },
      dauern: () => dauern(id, w.wahl), tempo: TEMPO, nur: schritt, laeuft: () => !!lauf || !!neben, takt: () => ({ dpr, voll, stufen, an, echt: renderer.getPixelRatio() }), tickt: bremse, scharf: (d: number) => { dpr = d; renderer.setPixelRatio(d); groesse(); }, halt: () => { halt = true; }, zeichne: () => { kamera(1); zeichne(); }, blick: (k: Partial<Kamera>) => { Object.assign(ziel, k); Object.assign(ist, ziel); },
      lauf: (s: number, f = 30) => { for (let i = 0; i < s * f; i++) { schritt(1 / f); kamera(1 - Math.exp(-1.9 / f)); } return { nr, fertig, uhr: +w.uhr.toFixed(1) }; }, bisSchritt: (i: number) => { let n = 0; while (nr < i && n++ < 9000) schritt(1 / 30); return n / 30; },
      dauerSchritt: () => { if (nr >= schritte.length || !lauf) return null; const a = nr; let n = 0; while (nr === a && lauf && n++ < 4000) schritt(1 / 30); return n / 30; },
      ende: () => { let n = 0; while (!fertig && n++ < 9000) schritt(1 / 30); return +(n / 30).toFixed(1); }, pixel: (x: number, z: number) => { pv.set(x, 0, z).project(cam); return [((pv.x + 1) / 2) * breite, ((1 - pv.y) / 2) * hoehe]; }, info: () => ({ nr, titel: schritte[nr]?.titel, fertig, calls: renderer.info.render.calls, dreiecke: renderer.info.render.triangles, dpr }),
    },
  };
  new ResizeObserver(groesse).observe(canvas); breite = canvas.clientWidth || 1; hoehe = canvas.clientHeight || 1; renderer.setSize(breite, hoehe, false);
  return { ...api, async bereit() { Object.assign(ist, ziel); richten(); boden.hochladen(); if (opt.software) renderer.compile(scene, cam); else await renderer.compileAsync(scene, cam); zeichne(); } };
}
