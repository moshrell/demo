// Boden: Höhenfeld (5 cm Raster) mit Schichten, Aushub, Verfüllung und Haufen. Meter, y = 0 ist die Rasenfläche.
import * as THREE from 'three';
import { AUS, RAND_GLSL, mischen } from './kante';
import { X0, X1, Z0, Z1, TIEFE, STRASSE } from './masse';

export { X0, X1, Z0, Z1, TIEFE, STRASSE };
const C = 0.05, NX = Math.round((X1 - X0) / C) + 1, NZ = Math.round((Z1 - Z0) / C) + 1, N = NX * NZ;
export type P2 = { x: number; z: number };
/** Herkunft von losem Material = Tiefe, aus der es stammt */
export const STOFF = { mutter: -0.12, lehm: -0.62, sand: -1.5, schotter: -2.5 };

const f16 = THREE.DataUtils.toHalfFloat, { clamp } = THREE.MathUtils;
let seed = 7;
export const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
export const saat = (n: number) => { seed = n; };

export function segDist(px: number, pz: number, a: P2, b: P2) {
  const dx = b.x - a.x, dz = b.z - a.z, l = dx * dx + dz * dz, t = l ? clamp(((px - a.x) * dx + (pz - a.z) * dz) / l, 0, 1) : 0;
  return Math.hypot(px - a.x - dx * t, pz - a.z - dz * t);
}

const GLSL = /* glsl */ `
  uniform sampler2D tH;
  vec2 hUv(vec2 p){ return ((p - vec2(${X0}., ${Z0}.)) / ${C} + .5) / vec2(${NX}., ${NZ}.); }
`;

/** Schüttkegel oder Wall mit natürlichem Böschungswinkel */
export class Haufen {
  v = 0;
  constructor(private b: Boden, public p: P2, public q: P2 = p, private o = STOFF.lehm) {}
  hoehe(v = this.v) {
    const n = 0.74, L = Math.hypot(this.p.x - this.q.x, this.p.z - this.q.z); let lo = 0, hi = 4;
    for (let i = 0; i < 22; i++) { const h = (lo + hi) / 2; (L * h * h) / n + (Math.PI * h ** 3) / (3 * n * n) < v ? (lo = h) : (hi = h); }
    return lo;
  }
  setze(v: number, o = this.o) { const alt = this.hoehe(); this.v = Math.max(0, v); this.b.haufen(this, Math.max(alt, this.hoehe()), o); }
}

export class Boden {
  H = new Float32Array(N);
  /** 0 gewachsen, 1 lose */
  L = new Float32Array(N);
  O = new Float32Array(N);
  /** Markierungsspray */
  P = new Float32Array(N);
  /** Plan (Sohle) */
  T = new Float32Array(N);
  /** tiefster je erreichter Stand: darüber liegt Verfüllung */
  U = new Float32Array(N);
  /** Oberkante der eingebauten Schicht (Sandbett, Kies) und ihr Stoff */
  B = new Float32Array(N); Bo = new Float32Array(N);
  /** Oberfläche: 0 Rasen, 1 Asphalt, 2 unter dem Haus */
  S = new Float32Array(N);
  private J = new Float32Array(N);
  private dH = new Uint16Array(N * 4); private dF = new Uint16Array(N * 4);
  tex = new THREE.DataTexture(this.dH, NX, NZ, THREE.RGBAFormat, THREE.HalfFloatType);
  texF = new THREE.DataTexture(this.dF, NX, NZ, THREE.RGBAFormat, THREE.HalfFloatType);
  gruppe = new THREE.Group();
  wind = { value: 0 };
  dirty = true; dirtyF = true;

  constructor(tx: Record<'erde' | 'kies' | 'gras' | 'asphalt', THREE.Texture>, halme: number) {
    for (const t of [this.tex, this.texF]) t.minFilter = t.magFilter = THREE.LinearFilter;
    const roh = Float32Array.from({ length: N }, () => rnd() - 0.5);
    for (let z = 0; z < NZ; z++) for (let x = 0; x < NX; x++) {
      let s = 0, n = 0;
      for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) { const X = x + a, Z = z + b; if (X >= 0 && Z >= 0 && X < NX && Z < NZ) { s += roh[Z * NX + X]; n++; } }
      this.J[z * NX + x] = (s / n) * 5;
    }
    this.bauen(tx, halme);
  }
  neu(haus: null | { x1: number; z1: number; y: number }) {
    for (const a of [this.H, this.L, this.O, this.P, this.T, this.U, this.Bo, this.S]) a.fill(0);
    this.B.fill(-9);
    for (let i = 0; i < N; i++) {
      const x = this.x(i), z = this.z(i);
      if (z > STRASSE) { this.S[i] = 1; this.H[i] = -0.07; }
      if (haus && x < haus.x1 && z < haus.z1) { this.S[i] = 2; this.H[i] = haus.y; this.L[i] = 1; }
    }
    this.dirty = this.dirtyF = true;
  }
  x(i: number) { return (i % NX) * C + X0; }
  z(i: number) { return Math.floor(i / NX) * C + Z0; }
  i(x: number, z: number) { return clamp(Math.round((z - Z0) / C), 0, NZ - 1) * NX + clamp(Math.round((x - X0) / C), 0, NX - 1); }
  h(x: number, z: number) { return this.H[this.i(x, z)]; }
  hOder0(x: number, z: number) { return x < X0 || x > X1 || z > Z1 || z < Z0 ? (z > STRASSE ? -0.07 : 0) : this.h(x, z); }

  feld(x0: number, z0: number, x1: number, z1: number, f: (i: number, x: number, z: number) => void) {
    const a = clamp(Math.floor((x0 - X0) / C), 0, NX - 1), b = clamp(Math.ceil((x1 - X0) / C), 0, NX - 1), c = clamp(Math.floor((z0 - Z0) / C), 0, NZ - 1), d = clamp(Math.ceil((z1 - Z0) / C), 0, NZ - 1);
    for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) f(j * NX + i, i * C + X0, j * C + Z0);
  }
  private rund(x: number, z: number, r: number, f: (i: number, d: number) => void) { this.feld(x - r, z - r, x + r, z + r, (i, a, b) => { const d = Math.hypot(a - x, b - z); if (d <= r) f(i, d); }); }

  /** Höhe über der Sohle im Abstand d vom Rand: bis 1,25 m senkrecht, bis 1,75 m oben 45°, tiefer 60° (DIN 4124, steifer Lehm) */
  static wand(t: number, d: number) { return d <= 0 ? 0 : t <= 1.25 ? d * 9 : t <= 1.75 ? (d < 0.14 ? d * 9 : 1.25 + (d - 0.14)) : d * 1.73; }
  planSegment(a: P2, b: P2, t: number, breite: number) {
    const R = breite / 2 + 1;
    this.feld(Math.min(a.x, b.x) - R, Math.min(a.z, b.z) - R, Math.max(a.x, b.x) + R, Math.max(a.z, b.z) + R, (i, x, z) => {
      if (this.S[i]) return;
      const j = this.J[i], y = -t + Boden.wand(t, segDist(x, z, a, b) + j * 0.035 - breite / 2) + j * 0.03;
      if (y < this.T[i] && y < -0.03) this.T[i] = y;
    });
  }
  /** Rechteck; steil = Seiten ohne Böschung */
  planRechteck(x0: number, z0: number, x1: number, z1: number, t: number, steil = { l: false, r: false, h: false, v: false }) {
    const w = (d: number, s: boolean) => Boden.wand(s ? 1 : t, d);
    this.feld(x0 - 2, z0 - 2, x1 + 2, z1 + 2, (i, x, z) => {
      if (this.S[i]) return;
      const j = this.J[i], k = j * 0.035, y = -t + Math.max(w(x0 - x + k, steil.l), w(x - x1 + k, steil.r), w(z0 - z + k, steil.h), w(z - z1 + k, steil.v)) + j * 0.03;
      if (y < this.T[i] && y < -0.03) this.T[i] = y;
    });
  }
  sprayen(a: P2, b: P2, v = 1) {
    this.feld(Math.min(a.x, b.x) - 0.2, Math.min(a.z, b.z) - 0.2, Math.max(a.x, b.x) + 0.2, Math.max(a.z, b.z) + 0.2, (i, x, z) => {
      const p = clamp(1.45 - segDist(x, z, a, b) / 0.055, 0, 1); if (p > Math.abs(this.P[i])) this.P[i] = p * v;
    });
    this.dirty = true;
  }
  sprayWeg() { this.P.fill(0); this.dirty = true; }
  offen(x: number, z: number, r = 0.22) { let m = 0; this.rund(x, z, r, (i) => { if (!this.S[i]) m = Math.max(m, this.H[i] - this.T[i]); }); return m; }
  sohle(x: number, z: number, r = 0.15) { let m = 0; this.rund(x, z, r, (i) => { m = Math.min(m, this.T[i]); }); return m; }

  graben(x: number, z: number, y: number, r: number, breit = 0.32) {
    let v = 0;
    this.rund(x, z, r, (i, d) => {
      if (this.S[i]) return;
      const ziel = Math.max(this.T[i], y + Math.max(0, d - breit) * 0.95 + this.J[i] * 0.05);
      if (this.H[i] > ziel) { v += this.H[i] - ziel; this.H[i] = ziel; this.L[i] *= 0.2; if (ziel < this.U[i]) { this.U[i] = ziel; this.dirtyF = true; } }
      else if (this.T[i] > -0.02 && this.H[i] < 0.06 && this.J[i] > 0.12 && d < r * 0.9) { this.L[i] = Math.min(0.9, this.L[i] + 0.12); this.O[i] = -0.2; }
    });
    if (v) this.dirty = true;
    return v * C * C;
  }
  /** Sohle und Wände sauber abziehen */
  putzen(x: number, z: number, r: number, k: number) { this.rund(x, z, r, (i) => { if (this.H[i] > this.T[i] && this.T[i] < 0) { this.H[i] += (this.T[i] - this.H[i]) * k; this.U[i] = Math.min(this.U[i], this.H[i]); } }); this.dirty = this.dirtyF = true; }
  allesPutzen(k: number) { for (let i = 0; i < N; i++) if (this.T[i] < 0 && this.H[i] > this.T[i]) { this.H[i] += (this.T[i] - this.H[i]) * k; this.U[i] = Math.min(this.U[i], this.H[i]); this.L[i] *= 1 - k; } this.dirty = this.dirtyF = true; }

  /** Ausgehobenes bis zur Höhe y(x, z) auffüllen; schicht = bleibt als Bett im Schnitt sichtbar */
  fuellen(x0: number, z0: number, x1: number, z1: number, y: (x: number, z: number) => number, stoff: number, schicht = false) {
    this.feld(x0, z0, x1, z1, (i, x, z) => {
      if (this.S[i] || this.U[i] > -0.03) return;
      const h = y(x, z) + this.J[i] * 0.012;
      if (h > this.H[i]) { this.H[i] = h; this.L[i] = 1; this.O[i] = stoff + (schicht ? 0 : this.J[i] * 0.25); if (schicht) { this.B[i] = h; this.Bo[i] = stoff; this.dirtyF = true; } }
    });
    this.dirty = true;
  }
  /** Oberfläche schließen: eben, Rasen wächst; u(x, z) 0…1 */
  rasen(u: (x: number, z: number) => number, ausser?: (x: number, z: number) => boolean) {
    for (let i = 0; i < N; i++) {
      if (this.S[i] || (!this.L[i] && !this.H[i])) continue;
      const x = this.x(i), z = this.z(i); if (ausser?.(x, z)) continue;
      const k = u(x, z); if (k <= 0) continue;
      this.H[i] *= 1 - k * 0.35; if (k > 0.98) this.H[i] = 0;
      this.L[i] = Math.min(this.L[i], 1 - k); this.P[i] *= 1 - k;
    }
    this.dirty = true;
  }
  druecken(x: number, z: number, r: number, y: number) { this.rund(x, z, r, (i) => { if (this.U[i] < -0.03 && this.H[i] > y) { this.H[i] += (y - this.H[i]) * 0.4; } }); this.dirty = true; }
  haufen(h: Haufen, hoehe: number, o: number) {
    const n = 0.74, R = hoehe / n + 0.35, jetzt = h.hoehe();
    this.feld(Math.min(h.p.x, h.q.x) - R, Math.min(h.p.z, h.q.z) - R, Math.max(h.p.x, h.q.x) + R, Math.max(h.p.z, h.q.z) + R, (i, x, z) => {
      if (this.S[i] || this.T[i] < 0) return;
      const d = segDist(x, z, h.p, h.q), y = h.v > 0 ? jetzt - (Math.sqrt(d * d + 0.04) - 0.11) * n + this.J[i] * 0.09 + 0.05 * Math.sin(Math.atan2(z - h.p.z, x - h.p.x) * 5) * Math.min(1, d) : 0;
      if (y > 0.004) { const a = y - this.H[i]; if (a > 0) this.O[i] += (o + this.J[i] * 0.5 - this.O[i]) * Math.min(1, a * 9); this.H[i] = y; this.L[i] = Math.min(1, this.L[i] + 0.35 + Math.max(0, a) * 8); }
      else if (this.H[i] > 0) { this.H[i] = 0; this.L[i] = Math.min(this.L[i], 0.55); }
    });
    this.dirty = true;
  }

  hochladen() {
    if (this.dirty) { const d = this.dH; for (let i = 0, k = 0; i < N; i++, k += 4) { d[k] = f16(this.H[i]); d[k + 1] = f16(this.L[i]); d[k + 2] = f16(this.O[i]); d[k + 3] = f16(this.P[i]); } this.tex.needsUpdate = true; this.dirty = false; }
    if (this.dirtyF) { const d = this.dF; for (let i = 0, k = 0; i < N; i++, k += 4) { d[k] = f16(this.U[i]); d[k + 1] = f16(this.B[i]); d[k + 2] = f16(this.Bo[i]); d[k + 3] = f16(this.S[i]); } this.texF.needsUpdate = true; this.dirtyF = false; }
  }

  private bauen(tx: Record<'erde' | 'kies' | 'gras' | 'asphalt', THREE.Texture>, halme: number) {
    const tH = { value: this.tex }, tF = { value: this.texF };
    const kopf = /* glsl */ `
      ${GLSL}
      uniform sampler2D tF, tErde, tKies, tGras, tAsphalt;
      varying vec3 vW; varying vec3 vNW; float gBuckel; float gAo; float gRau;
      vec3 tri(sampler2D t, vec3 p, vec3 w){ return texture2D(t, p.zy).rgb * w.x + texture2D(t, p.xz).rgb * w.y + texture2D(t, p.xy).rgb * w.z; }
      vec3 farbe(vec3 c){ return pow(c, vec3(2.2)); }
      vec3 buckel(vec3 pos, vec3 n, float h, float s){
        vec3 sx = dFdx(pos), sy = dFdy(pos); vec3 r1 = cross(sy, n), r2 = cross(n, sx);
        float det = dot(sx, r1); vec3 g = sign(det) * (dFdx(h) * s * r1 + dFdy(h) * s * r2);
        return normalize(abs(det) * n - g);
      }`;
    const mat = (seite: boolean, fluegel = false) => {
      const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, { tH, tF, tErde: { value: tx.erde }, tKies: { value: tx.kies }, tGras: { value: tx.gras }, tAsphalt: { value: tx.asphalt } });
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
          .replace('#include <common>', `#include <common>\n${kopf}`)
          .replace('#include <map_fragment>', /* glsl */ `
            vec3 p = vW; vec4 s0 = texture2D(tH, hUv(p.xz)); vec4 f0 = texture2D(tF, hUv(p.xz));
            vec3 nw = normalize(vNW); vec3 w = pow(abs(nw), vec3(5.)); w /= w.x + w.y + w.z;
            float lose = s0.g, herkunft = s0.b;
            ${seite ? `
            float gestoert = smoothstep(-.01, .02, p.y - f0.r) * step(f0.r, -.03);
            float bett = gestoert * step(p.y, f0.g);
            lose = max(gestoert, s0.g * smoothstep(-.02, .04, p.y));
            herkunft = mix(p.y > 0. ? s0.b : -.5 + .25 * sin(p.x * 5. + p.z * 4. + p.y * 7.), f0.b, bett);` : ''}
            float yc = mix(p.y, herkunft, clamp(lose * 1.2, 0., 1.));
            float q = .055 * sin(p.x * 1.3 + p.z * .8) + .04 * sin(p.x * 2.9 - p.z * 2.1 + 1.) + .018 * sin(p.x * 8.1 + p.z * 6.3);
            vec3 er = tri(tErde, p * .62, w) * 2.; vec3 grob = tri(tErde, p * .17 + .3, w) * 2.; vec3 ki = tri(tKies, p * .8, w);
            float ll = dot(er, vec3(.333)); yc += (q + (ll - 1.) * .05) * (1. - lose * .5);
            vec3 mutter = farbe(vec3(.285, .205, .150)) * er;
            vec3 lehm = farbe(vec3(.640, .430, .245)) * mix(vec3(1.), er, .85) * mix(vec3(1.), grob, .35);
            vec3 sand = farbe(vec3(.835, .690, .465)) * mix(vec3(1.), er, .45) * (1. + .05 * sin(yc * 70. + q * 30.) * (1. - lose));
            vec3 kies = farbe(ki * vec3(1.02, .95, .86)) * .95;
            vec3 schotter = farbe(tri(tKies, p * 1.9, w) * vec3(.93, .96, 1.)) * 1.02;
            float ub = .035 + lose * .42;
            vec3 col = mix(mutter, lehm, smoothstep(-.335 + ub, -.335 - ub, yc));
            col = mix(col, sand, smoothstep(-1.015 + min(ub, .3), -1.015 - min(ub, .3), yc));
            float kiesig = smoothstep(-1.86, -1.93 - lose * .2, yc); col = mix(col, mix(kies, schotter, lose), kiesig);
            gRau = 1.;
            ${seite ? `
            float strasse = smoothstep(.4, .6, f0.a) * step(f0.a, 1.4);
            col = mix(col, farbe(vec3(.24,.25,.11)) * er, smoothstep(-.055, -.01, p.y) * (1. - max(s0.g, strasse)));
            col = mix(col, schotter, strasse * smoothstep(-.56, -.53, p.y)); col = mix(col, texture2D(tAsphalt, p.xy * .8).rgb * .22, strasse * smoothstep(-.21, -.2, p.y));
            col *= mix(.72, 1., smoothstep(-${TIEFE.toFixed(2)}, -1.7, p.y));` : /* glsl */ `
            float strasse = step(.5, f0.a) * step(f0.a, 1.5);
            float wiese = smoothstep(-.05, -.012, p.y) * (1. - smoothstep(.15, .55, lose + (ll - 1.) * .4)) * smoothstep(.55, .85, nw.y) * (1. - strasse);
            col = mix(col, farbe(vec3(.27, .38, .11)) * texture2D(tGras, p.xz * .5).rgb * 2., wiese);
            float flick = .9 + .1 * sin(p.x * .9 + 2.) * sin(p.z * 1.7);
            col = mix(col, texture2D(tAsphalt, p.xz * .45).rgb * .27 * flick, strasse);
            col = mix(col, s0.a < 0. ? vec3(1., .62, .0) : vec3(1., .13, .015), clamp(abs(s0.a), 0., 1.) * max(wiese, .0) * .95);`}
            diffuseColor.rgb = col; gBuckel = mix(ll, dot(ki, vec3(.6)), kiesig)${seite ? '' : ' * (1. - strasse * .8)'};
            gAo = 1.;
            ${seite ? '' : /* glsl */ `
            float oc = 0.;
            for (int k = 0; k < 6; k++) { float a = float(k) * 1.0472 + .4; vec2 d = vec2(cos(a), sin(a));
              oc += clamp((texture2D(tH, hUv(p.xz + d * .22)).r - p.y) / .22 - .1, 0., 2.2) + clamp((texture2D(tH, hUv(p.xz + d * .7)).r - p.y) / .7 - .1, 0., 2.); }
            gAo = 1. / (1. + oc * .26); diffuseColor.rgb *= mix(1., gAo, .35);`}`)
          .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = buckel(-vViewPosition, normal, gBuckel, .022);')
          .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAo; reflectedLight.indirectSpecular *= gAo * .3;');
      };
      if (fluegel) { const f = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { f(s, r); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${RAND_GLSL}`).replace('#include <dithering_fragment>', '#include <dithering_fragment>\nfloat rs = randSicht(vec3(vW.xy, 9.)); if (rs < .004) discard; gl_FragColor = vec4(gl_FragColor.rgb * rs, rs);'); }; }
      m.customProgramCacheKey = () => 'boden' + seite + fluegel;
      return m;
    };
    const g = new THREE.BufferGeometry(), pos = new Float32Array(N * 3), nor = new Float32Array(N * 3), idx: number[] = [];
    for (let i = 0; i < N; i++) { pos.set([this.x(i), 0, this.z(i)], i * 3); nor[i * 3 + 1] = 1; }
    for (let z = 0; z < NZ - 1; z++) for (let x = 0; x < NX - 1; x++) { const a = z * NX + x, b = a + 1, c = a + NX, d = c + 1; (x + z) & 1 ? idx.push(a, c, b, b, c, d) : idx.push(a, c, d, a, d, b); }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(idx);
    const boden = new THREE.Mesh(g, mat(false)); boden.frustumCulled = false; boden.receiveShadow = boden.castShadow = true;
    const schatten = (seite: boolean) => {
      const t = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); t.customProgramCacheKey = () => 'tiefe' + seite;
      t.onBeforeCompile = (s) => { s.uniforms.tH = tH; s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${GLSL}`).replace('#include <begin_vertex>', `#include <begin_vertex>\ntransformed.y = ${seite ? `mix(-${TIEFE.toFixed(2)}, texture2D(tH, hUv(position.xz)).r, position.y)` : 'texture2D(tH, hUv(position.xz)).r'};`); };
      return t;
    };
    boden.customDepthMaterial = schatten(false); this.gruppe.add(boden);
    const sp: number[] = [], sn: number[] = [], si: number[] = [];
    const wand = (n: number, f: (k: number) => [number, number], nx: number, nz: number) => {
      const o = sp.length / 3; for (let k = 0; k < n; k++) { const [x, z] = f(k); sp.push(x, 0, z, x, 1, z); sn.push(nx, 0, nz, nx, 0, nz); }
      for (let k = 0; k < n - 1; k++) { const a = o + k * 2; si.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    };
    wand(NX, (k) => [k * C + X0, Z1], 0, 1); wand(NZ, (k) => [X1, Z1 - k * C], 1, 0); wand(NX, (k) => [X1 - k * C, Z0], 0, -1); wand(NZ, (k) => [X0, k * C + Z0], -1, 0);
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sg.setAttribute('normal', new THREE.Float32BufferAttribute(sn, 3)); sg.setIndex(si);
    const seiten = new THREE.Mesh(sg, mat(true)); seiten.frustumCulled = false; seiten.receiveShadow = seiten.castShadow = true; seiten.customDepthMaterial = schatten(true); this.gruppe.add(seiten);

    // Straße läuft über die Kante hinaus weiter, darunter läuft das Erdreich schräg aus; beides blendet weich aus
    for (const r of [-1, 1]) {
      const x0 = r < 0 ? X0 : X1, n = 14, op: number[] = [], on: number[] = [], oi: number[] = [], wp: number[] = [], wn: number[] = [], wi: number[] = [];
      for (let k = 0; k <= n; k++) { const x = x0 + (r * AUS * k) / n; op.push(x, 0, STRASSE + 0.08, x, 0, Z1); on.push(0, 1, 0, 0, 1, 0); const u = k / n, unten = 0.86 * Math.pow(u, 0.7); wp.push(x, unten, Z1, x, 1, Z1); wn.push(0, 0, 1, 0, 0, 1); }
      for (let k = 0; k < n; k++) { const a = k * 2, v = r > 0; for (const [ix, f] of [[oi, !v], [wi, v]] as [number[], boolean][]) f ? ix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3) : ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
      for (const [p, nn, ix, s] of [[op, on, oi, false], [wp, wn, wi, true]] as [number[], number[], number[], boolean][]) { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); q.setAttribute('normal', new THREE.Float32BufferAttribute(nn, 3)); q.setIndex(ix); const o = new THREE.Mesh(q, mischen(mat(s, true))); o.renderOrder = 1; (o.material as THREE.Material).side = THREE.DoubleSide; o.frustumCulled = false; o.receiveShadow = true; this.gruppe.add(o); }
    }

    const hp: number[] = [], hc: number[] = [];
    for (let b = 0; b < 4; b++) {
      const a = rnd() * 6.28, h = 0.055 + rnd() * 0.055, wx = Math.cos(a) * 0.013, wz = Math.sin(a) * 0.013, ox = (rnd() - 0.5) * 0.09, oz = (rnd() - 0.5) * 0.09, lx = (rnd() - 0.5) * 0.08, lz = (rnd() - 0.5) * 0.08;
      const v = [[ox - wx, 0, oz - wz], [ox + wx, 0, oz + wz], [ox + lx * 0.4 - wx * 0.7, h * 0.6, oz + lz * 0.4 - wz * 0.7], [ox + lx * 0.4 + wx * 0.7, h * 0.6, oz + lz * 0.4 + wz * 0.7], [ox + lx, h, oz + lz]];
      for (const k of [0, 1, 2, 2, 1, 3, 2, 3, 4]) { hp.push(...v[k]); hc.push(v[k][1] / 0.11); }
    }
    const hg = new THREE.BufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(hp, 3)); hg.setAttribute('hoch', new THREE.Float32BufferAttribute(hc, 1)); hg.setAttribute('normal', new THREE.Float32BufferAttribute(hp.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    const hm = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    hm.onBeforeCompile = (s) => {
      s.uniforms.tH = tH; s.uniforms.uWind = this.wind;
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${GLSL}\nuniform float uWind; attribute float hoch; varying vec2 vHalm;`)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0.,1.,0.);').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalMatrix * objectNormal;')
        .replace('#include <begin_vertex>', /* glsl */ `
          vec3 wurzel = instanceMatrix[3].xyz; vec4 s0 = texture2D(tH, hUv(wurzel.xz));
          float da = smoothstep(-.04, -.018, s0.r) * (1. - smoothstep(.15, .6, s0.g)) * step(wurzel.z, ${STRASSE - 0.05});
          vec3 transformed = position * da; vHalm = vec2(hoch, s0.a);
          transformed.xz += (sin(uWind * 1.7 + wurzel.x * 1.1 + wurzel.z * .8) * .012 + sin(uWind * 3.1 + wurzel.x * 3.) * .005) * hoch;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vHalm;')
        .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(.38, 1.3, clamp(vHalm.x, 0., 1.)); diffuseColor.rgb = mix(diffuseColor.rgb, vHalm.y < 0. ? vec3(1., .62, 0.) : vec3(1., .13, .015), clamp(abs(vHalm.y) * 1.3, 0., 1.) * .95);');
    };
    const gras = new THREE.InstancedMesh(hg, hm, halme), m4 = new THREE.Matrix4(), qn = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
    for (let k = 0; k < halme; k++) {
      const s = 0.75 + rnd() * 0.6, x = X0 + 0.03 + rnd() * (X1 - X0 - 0.06), z = Z0 + 0.03 + rnd() * (STRASSE - Z0 - 0.08), fleck = 0.5 + 0.5 * Math.sin(x * 1.7 + 0.6) * Math.cos(z * 1.4 - 0.4);
      m4.compose(new THREE.Vector3(x, 0, z), qn.setFromAxisAngle(up, rnd() * 6.28), new THREE.Vector3(s, s * (0.8 + rnd() * 0.5), s)); gras.setMatrixAt(k, m4);
      gras.setColorAt(k, col.setHSL(0.235 + rnd() * 0.045 - fleck * 0.03, 0.62 + rnd() * 0.12, 0.17 + rnd() * 0.06 + fleck * 0.035));
    }
    gras.receiveShadow = true; gras.frustumCulled = false; this.gruppe.add(gras);
  }
}
