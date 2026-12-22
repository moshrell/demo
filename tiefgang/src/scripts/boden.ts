// Boden: Höhenfeld (5 cm Raster), Schichten, Planung des Grabens, Haufen. Einheiten in Metern, y = 0 ist die Rasenfläche.
import * as THREE from 'three';

export const W = 8.4, D = 7.2, TIEFE = 2.9;
const C = 0.05, NX = Math.round(W / C) + 1, NZ = Math.round(D / C) + 1, N = NX * NZ;
export type P2 = { x: number; z: number };
export type Art = { id: string; tiefe: number; breite: number };

const f16 = THREE.DataUtils.toHalfFloat;
const clamp = THREE.MathUtils.clamp;
let seed = 7;
export const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

function segDist(px: number, pz: number, a: P2, b: P2) {
  const dx = b.x - a.x, dz = b.z - a.z, l = dx * dx + dz * dz;
  const t = l ? clamp(((px - a.x) * dx + (pz - a.z) * dz) / l, 0, 1) : 0;
  return Math.hypot(px - a.x - dx * t, pz - a.z - dz * t);
}

const GLSL = /* glsl */ `
  uniform sampler2D tH;
  vec2 hUv(vec2 p){ return ((p / vec2(${W.toFixed(2)}, ${D.toFixed(2)}) + .5) * vec2(${NX - 1}., ${NZ - 1}.) + .5) / vec2(${NX}., ${NZ}.); }
`;

export class Boden {
  H = new Float32Array(N);
  /** 0 gewachsener Boden, 1 loses Material */
  L = new Float32Array(N);
  /** aus welcher Tiefe das lose Material stammt (für die Farbe) */
  O = new Float32Array(N);
  /** Markierungsspray */
  P = new Float32Array(N);
  /** geplante Sohle */
  T = new Float32Array(N);
  private J = new Float32Array(N);
  private data = new Uint16Array(N * 4);
  tex: THREE.DataTexture;
  gruppe = new THREE.Group();
  wind = { value: 0 };
  haufen = 0;
  dirty = true;

  constructor(tx: { erde: THREE.Texture; kies: THREE.Texture; gras: THREE.Texture }, halme: number) {
    this.tex = new THREE.DataTexture(this.data, NX, NZ, THREE.RGBAFormat, THREE.HalfFloatType);
    this.tex.minFilter = this.tex.magFilter = THREE.LinearFilter;
    // weiches Rauschen für Kanten und Sohle
    const roh = Float32Array.from({ length: N }, () => rnd() - 0.5);
    for (let z = 0; z < NZ; z++) for (let x = 0; x < NX; x++) {
      let s = 0, n = 0;
      for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) {
        const X = x + a, Z = z + b;
        if (X >= 0 && Z >= 0 && X < NX && Z < NZ) { s += roh[Z * NX + X]; n++; }
      }
      this.J[z * NX + x] = (s / n) * 5;
    }
    this.bauen(tx, halme);
  }

  i(x: number, z: number) {
    return clamp(Math.round((z + D / 2) / C), 0, NZ - 1) * NX + clamp(Math.round((x + W / 2) / C), 0, NX - 1);
  }
  h(x: number, z: number) { return this.H[this.i(x, z)]; }
  t(x: number, z: number) { return this.T[this.i(x, z)]; }

  private rund(x: number, z: number, r: number, f: (i: number, d: number) => void) {
    const x0 = clamp(Math.floor((x - r + W / 2) / C), 0, NX - 1), x1 = clamp(Math.ceil((x + r + W / 2) / C), 0, NX - 1);
    const z0 = clamp(Math.floor((z - r + D / 2) / C), 0, NZ - 1), z1 = clamp(Math.ceil((z + r + D / 2) / C), 0, NZ - 1);
    for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) {
      const d = Math.hypot(i * C - W / 2 - x, j * C - D / 2 - z);
      if (d <= r) f(j * NX + i, d);
    }
  }

  static neigung(a: Art) { return a.tiefe <= 1.25 ? 9 : 1.73; } // bis 1,25 m senkrecht, darüber 60° geböscht
  static rand(a: Art) { return a.breite / 2 + a.tiefe / Boden.neigung(a); }

  /** ein Linienstück in den Plan aufnehmen */
  planSegment(a: P2, b: P2, art: Art) {
    const n = Boden.neigung(art), R = Boden.rand(art) + 0.12;
    const cx = (a.x + b.x) / 2, cz = (a.z + b.z) / 2, r = Math.hypot(a.x - b.x, a.z - b.z) / 2 + R;
    this.rund(cx, cz, r, (i) => {
      const x = (i % NX) * C - W / 2, z = Math.floor(i / NX) * C - D / 2, j = this.J[i];
      const d = segDist(x, z, a, b) + j * 0.035;
      const y = -art.tiefe + Math.max(0, d - art.breite / 2) * n + j * 0.03;
      if (y < this.T[i] && y < -0.03) this.T[i] = y;
    });
  }
  sprayen(a: P2, b: P2) {
    const r = Math.hypot(a.x - b.x, a.z - b.z) / 2 + 0.2;
    this.rund((a.x + b.x) / 2, (a.z + b.z) / 2, r, (i) => {
      const x = (i % NX) * C - W / 2, z = Math.floor(i / NX) * C - D / 2;
      this.P[i] = Math.max(this.P[i], clamp(1.45 - segDist(x, z, a, b) / 0.055, 0, 1));
    });
    this.dirty = true;
  }
  planLeeren(auchSpray = true) { this.T.fill(0); if (auchSpray) this.P.fill(0); this.dirty = true; }
  volumen() { let v = 0; for (let i = 0; i < N; i++) v -= this.T[i]; return v * C * C; }
  offen(x: number, z: number, r = 0.22) { let m = 0; this.rund(x, z, r, (i) => { m = Math.max(m, this.H[i] - this.T[i]); }); return m; }
  sohle(x: number, z: number) { let m = 0; this.rund(x, z, 0.12, (i) => { m = Math.min(m, this.T[i]); }); return m; }

  /** Schaufel zieht durch: nimmt weg, was über der Schneide und über dem Plan liegt */
  graben(x: number, z: number, y: number, r: number) {
    let v = 0;
    this.rund(x, z, r, (i, d) => {
      const ziel = Math.max(this.T[i], y + Math.max(0, d - 0.32) * 0.95 + this.J[i] * 0.05);
      if (this.H[i] > ziel) { v += this.H[i] - ziel; this.H[i] = ziel; this.L[i] *= 0.2; }
      else if (this.T[i] > -0.02 && this.H[i] < 0.06 && this.J[i] > 0.12 && d < r * 0.9) { this.L[i] = Math.min(0.9, this.L[i] + 0.12); this.O[i] = -0.2; }
    });
    if (v) this.dirty = true;
    return v * C * C;
  }
  putzen(x: number, z: number, r: number, k: number) {
    this.rund(x, z, r, (i) => { if (this.H[i] > this.T[i] && this.T[i] < 0) this.H[i] += (this.T[i] - this.H[i]) * k; });
    this.dirty = true;
  }
  /** alles in Richtung Plan (auch zuschütten); liefert die größte Abweichung */
  angleichen(k: number, haufenWeg: boolean) {
    let m = 0;
    for (let i = 0; i < N; i++) {
      const loseHoch = this.H[i] > 0;
      if (loseHoch && !haufenWeg) continue;
      const d = this.T[i] - this.H[i];
      if (d) { if (Math.abs(d) < 0.004) this.H[i] = this.T[i]; else { this.H[i] += d * k; m = Math.max(m, Math.abs(d)); } }
      if (haufenWeg && this.L[i] && !this.spur(i)) this.L[i] = Math.max(0, this.L[i] - k * 0.9);
    }
    if (haufenWeg) this.haufen = 0;
    this.dirty = true;
    return m;
  }
  /** neuer Plan ist flacher: Boden sofort bis zum Plan auffüllen */
  angleichenHoch() { for (let i = 0; i < N; i++) if (this.H[i] < this.T[i]) this.H[i] = this.T[i]; this.dirty = true; }
  private spur(i: number) { return this.S[i] > 0; }
  private S = new Float32Array(N);
  /** Fahrspur der Ketten: niedergedrücktes Gras, etwas Erde */
  fahrspur(z: number, x0: number, x1: number, b: number) {
    for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) {
      const X = i * C - W / 2, Z = j * C - D / 2, k = j * NX + i;
      if (Math.abs(Z - z) < b / 2 && X > x0 && X < x1) { this.S[k] = 1; this.L[k] = clamp(0.6 + this.J[k] * 0.7, 0.1, 1); this.O[k] = -0.15; this.H[k] = -0.015 + this.J[k] * 0.012; this.T[k] = 0; }
    }
  }

  /** Haufen als Schüttkegel mit natürlichem Böschungswinkel: wächst mit dem Volumen, neues Material liegt oben */
  schuetten(x: number, z: number, vol: number, y: number) {
    this.haufen += vol;
    const n = 0.74, h = Math.cbrt((3 * this.haufen * n * n) / Math.PI);
    this.rund(x, z, h / n + 0.25, (i, d) => {
      const kuppe = Math.sqrt(d * d + 0.05) - 0.12, y1 = h - kuppe * n + this.J[i] * 0.09 + 0.05 * Math.sin(Math.atan2(Math.floor(i / NX) * C - D / 2 - z, (i % NX) * C - W / 2 - x) * 5) * Math.min(1, d);
      if (y1 > this.H[i] && y1 > 0.004) { const a = y1 - this.H[i]; this.H[i] = y1; this.L[i] = Math.min(1, this.L[i] + 0.35 + a * 8); this.O[i] += (y + this.J[i] * 0.55 - this.O[i]) * Math.min(1, a * 9); }
    });
    this.dirty = true;
  }

  hochladen() {
    if (!this.dirty) return;
    this.dirty = false;
    const d = this.data;
    for (let i = 0, k = 0; i < N; i++, k += 4) { d[k] = f16(this.H[i]); d[k + 1] = f16(this.L[i]); d[k + 2] = f16(this.O[i]); d[k + 3] = f16(this.P[i]); }
    this.tex.needsUpdate = true;
  }

  private bauen(tx: { erde: THREE.Texture; kies: THREE.Texture; gras: THREE.Texture }, halme: number) {
    const tH = { value: this.tex };
    const fragDefs = /* glsl */ `
      ${GLSL}
      uniform sampler2D tErde, tKies, tGras;
      varying vec3 vW; varying vec3 vNW; float gBuckel; float gAo;
      vec3 tri(sampler2D t, vec3 p, vec3 w){ return texture2D(t, p.zy).rgb * w.x + texture2D(t, p.xz).rgb * w.y + texture2D(t, p.xy).rgb * w.z; }
      vec3 farbe(vec3 c){ return pow(c, vec3(2.2)); }
      vec3 buckel(vec3 pos, vec3 n, float h, float s){
        vec3 sx = dFdx(pos), sy = dFdy(pos); vec3 r1 = cross(sy, n), r2 = cross(n, sx);
        float det = dot(sx, r1); vec3 g = sign(det) * (dFdx(h) * s * r1 + dFdy(h) * s * r2);
        return normalize(abs(det) * n - g);
      }`;
    const mat = (seite: boolean) => {
      const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, { tH, tErde: { value: tx.erde }, tKies: { value: tx.kies }, tGras: { value: tx.gras } });
        s.vertexShader = s.vertexShader
          .replace('#include <common>', `#include <common>\n${GLSL}\nvarying vec3 vW; varying vec3 vNW;`)
          .replace('#include <beginnormal_vertex>', seite ? '#include <beginnormal_vertex>\nvNW = objectNormal;' : /* glsl */ `
            vec2 e = vec2(${C}, 0.);
            float hx = texture2D(tH, hUv(position.xz + e.xy)).r - texture2D(tH, hUv(position.xz - e.xy)).r;
            float hz = texture2D(tH, hUv(position.xz + e.yx)).r - texture2D(tH, hUv(position.xz - e.yx)).r;
            vec3 objectNormal = normalize(vec3(-hx, ${(2 * C).toFixed(3)}, -hz)); vNW = objectNormal;`)
          .replace('#include <begin_vertex>', `#include <begin_vertex>
            float hh = texture2D(tH, hUv(position.xz)).r;
            transformed.y = ${seite ? `mix(-${TIEFE.toFixed(2)}, hh, position.y)` : 'hh'}; vW = transformed;`);
        s.fragmentShader = s.fragmentShader
          .replace('#include <common>', `#include <common>\n${fragDefs}`)
          .replace('#include <map_fragment>', /* glsl */ `
            vec3 p = vW; vec4 s0 = texture2D(tH, hUv(p.xz));
            vec3 nw = normalize(vNW); vec3 w = pow(abs(nw), vec3(5.)); w /= w.x + w.y + w.z;
            float lose = ${seite ? 's0.g * smoothstep(-.02, .04, p.y)' : 's0.g'};
            float yc = mix(p.y, s0.b, clamp(lose * 1.2, 0., 1.));
            float q = .055 * sin(p.x * 1.3 + p.z * .8) + .04 * sin(p.x * 2.9 - p.z * 2.1 + 1.) + .018 * sin(p.x * 8.1 + p.z * 6.3);
            vec3 er = tri(tErde, p * .62, w) * 2.; vec3 grob = tri(tErde, p * .17 + .3, w) * 2.;
            vec3 ki = tri(tKies, p * .8, w);
            float ll = dot(er, vec3(.333));
            yc += q + (ll - 1.) * .05;
            vec3 mutter = farbe(vec3(.285, .205, .150)) * er;
            vec3 lehm = farbe(vec3(.640, .430, .245)) * mix(vec3(1.), er, .85) * mix(vec3(1.), grob, .35);
            vec3 sand = farbe(vec3(.835, .690, .465)) * mix(vec3(1.), er, .45) * (1. + .05 * sin(yc * 70. + q * 30.));
            vec3 kies = farbe(ki * vec3(1.02, .95, .86)) * .95;
            float ub = .035 + lose * .42; // loses Material ist gemischt, gewachsener Boden scharf geschichtet
            vec3 col = mix(mutter, lehm, smoothstep(-.335 + ub, -.335 - ub, yc));
            col = mix(col, sand, smoothstep(-1.015 + ub, -1.015 - ub, yc) * (1. - lose * .35));
            col = mix(col, kies, smoothstep(-1.86, -1.93, yc));
            float kiesig = smoothstep(-1.86, -1.93, yc);
            ${seite ? `col = mix(col, farbe(vec3(.24,.25,.11)) * er, smoothstep(-.055, -.01, p.y) * (1. - lose)); col *= mix(.72, 1., smoothstep(-${TIEFE.toFixed(2)}, -1.6, p.y));` : /* glsl */ `
            float wiese = smoothstep(-.05, -.012, p.y) * (1. - smoothstep(.15, .55, lose + (ll - 1.) * .4)) * smoothstep(.55, .85, nw.y);
            vec3 gr = farbe(vec3(.27, .38, .11)) * texture2D(tGras, p.xz * .5).rgb * 2.; 
            col = mix(col, gr, wiese);
            col = mix(col, vec3(1., .13, .015), clamp(s0.a, 0., 1.) * wiese * .95);`}
            diffuseColor.rgb = col; gBuckel = mix(ll, dot(ki, vec3(.6)), kiesig);
            gAo = 1.;
            ${seite ? '' : /* glsl */ `
            float oc = 0.;
            for (int k = 0; k < 6; k++) { float a = float(k) * 1.0472 + .4; vec2 d = vec2(cos(a), sin(a));
              oc += clamp((texture2D(tH, hUv(p.xz + d * .22)).r - p.y) / .22 - .1, 0., 2.2) + clamp((texture2D(tH, hUv(p.xz + d * .7)).r - p.y) / .7 - .1, 0., 2.); }
            gAo = 1. / (1. + oc * .26);
            diffuseColor.rgb *= mix(1., gAo, .35);`}`)
          .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = buckel(-vViewPosition, normal, gBuckel, .022);')
          .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAo; reflectedLight.indirectSpecular *= gAo * .3;');
      };
      m.customProgramCacheKey = () => 'boden' + seite;
      return m;
    };
    // Oberfläche
    const g = new THREE.BufferGeometry(), pos = new Float32Array(N * 3), idx: number[] = [];
    for (let z = 0; z < NZ; z++) for (let x = 0; x < NX; x++) pos.set([x * C - W / 2, 0, z * C - D / 2], (z * NX + x) * 3);
    for (let z = 0; z < NZ - 1; z++) for (let x = 0; x < NX - 1; x++) {
      const a = z * NX + x, b = a + 1, c = a + NX, d = c + 1;
      (x + z) & 1 ? idx.push(a, c, b, b, c, d) : idx.push(a, c, d, a, d, b);
    }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx);
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N * 3).fill(0).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    const boden = new THREE.Mesh(g, mat(false));
    boden.frustumCulled = false; boden.receiveShadow = boden.castShadow = true;
    const schatten = (seite: boolean) => { const t = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
    t.customProgramCacheKey = () => 'tiefe' + seite;
    t.onBeforeCompile = (s) => {
      s.uniforms.tH = tH;
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${GLSL}`)
        .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y = ' + (seite ? `mix(-${TIEFE.toFixed(2)}, texture2D(tH, hUv(position.xz)).r, position.y);` : 'texture2D(tH, hUv(position.xz)).r;'));
    }; return t; };
    boden.customDepthMaterial = schatten(false);
    this.gruppe.add(boden);
    // vier Schnittflächen
    const sp: number[] = [], sn: number[] = [], si: number[] = [];
    const wand = (n: number, f: (k: number) => [number, number], nx: number, nz: number) => {
      const o = sp.length / 3;
      for (let k = 0; k < n; k++) { const [x, z] = f(k); sp.push(x, 0, z, x, 1, z); sn.push(nx, 0, nz, nx, 0, nz); }
      for (let k = 0; k < n - 1; k++) { const a = o + k * 2; si.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    };
    wand(NX, (k) => [k * C - W / 2, D / 2], 0, 1);
    wand(NZ, (k) => [W / 2, D / 2 - k * C], 1, 0);
    wand(NX, (k) => [W / 2 - k * C, -D / 2], 0, -1);
    wand(NZ, (k) => [-W / 2, k * C - D / 2], -1, 0);
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sg.setAttribute('normal', new THREE.Float32BufferAttribute(sn, 3)); sg.setIndex(si);
    const seiten = new THREE.Mesh(sg, mat(true)); seiten.frustumCulled = false; seiten.receiveShadow = seiten.castShadow = true; seiten.customDepthMaterial = schatten(true);
    this.gruppe.add(seiten);
    // Rasen
    const hp: number[] = [], hc: number[] = [];
    for (let b = 0; b < 5; b++) {
      const a = rnd() * 6.28, h = 0.06 + rnd() * 0.06, wx = Math.cos(a) * 0.011, wz = Math.sin(a) * 0.011, ox = (rnd() - 0.5) * 0.09, oz = (rnd() - 0.5) * 0.09, lx = (rnd() - 0.5) * 0.08, lz = (rnd() - 0.5) * 0.08;
      const v = [[ox - wx, 0, oz - wz], [ox + wx, 0, oz + wz], [ox + lx * 0.4 - wx * 0.7, h * 0.6, oz + lz * 0.4 - wz * 0.7], [ox + lx * 0.4 + wx * 0.7, h * 0.6, oz + lz * 0.4 + wz * 0.7], [ox + lx, h, oz + lz]];
      for (const k of [0, 1, 2, 2, 1, 3, 2, 3, 4]) { hp.push(...v[k]); hc.push(v[k][1] / 0.12); }
    }
    const hg = new THREE.BufferGeometry();
    hg.setAttribute('position', new THREE.Float32BufferAttribute(hp, 3));
    hg.setAttribute('hoch', new THREE.Float32BufferAttribute(hc, 1));
    hg.setAttribute('normal', new THREE.Float32BufferAttribute(hp.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    const hm = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    hm.onBeforeCompile = (s) => {
      s.uniforms.tH = tH; s.uniforms.uWind = this.wind;
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${GLSL}\nuniform float uWind; attribute float hoch; varying vec2 vHalm;`)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0.,1.,0.);')
        .replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalMatrix * objectNormal;')
        .replace('#include <begin_vertex>', /* glsl */ `
          vec3 wurzel = instanceMatrix[3].xyz; vec4 s0 = texture2D(tH, hUv(wurzel.xz));
          float da = smoothstep(-.04, -.018, s0.r) * (1. - smoothstep(.2, .5, s0.g));
          vec3 transformed = position * da; vHalm = vec2(hoch, s0.a);
          float wi = sin(uWind * 1.7 + wurzel.x * 1.1 + wurzel.z * .8) * .012 + sin(uWind * 3.1 + wurzel.x * 3.) * .005;
          transformed.xz += wi * hoch;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vHalm;')
        .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(.38, 1.3, clamp(vHalm.x, 0., 1.)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1., .13, .015), clamp(vHalm.y * 1.3, 0., 1.) * .95);');
    };
    const gras = new THREE.InstancedMesh(hg, hm, halme), m4 = new THREE.Matrix4(), qn = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
    for (let k = 0; k < halme; k++) {
      const s = 0.75 + rnd() * 0.6, x = (rnd() - 0.5) * (W - 0.06), z = (rnd() - 0.5) * (D - 0.06);
      m4.compose(new THREE.Vector3(x, 0, z), qn.setFromAxisAngle(up, rnd() * 6.28), new THREE.Vector3(s, s * (0.8 + rnd() * 0.5), s));
      gras.setMatrixAt(k, m4);
      const fleck = 0.5 + 0.5 * Math.sin(x * 1.7 + 0.6) * Math.cos(z * 1.4 - 0.4);
      gras.setColorAt(k, col.setHSL(0.235 + rnd() * 0.045 - fleck * 0.03, 0.62 + rnd() * 0.12, 0.17 + rnd() * 0.06 + fleck * 0.035));
    }
    gras.receiveShadow = true; gras.frustumCulled = false; this.gruppe.add(gras);
  }
}
