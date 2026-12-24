// Die vier Arbeiten als Ablauf: jeder Schritt ist ein Generator, der pro Bild ein Stück weiterarbeitet.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Boden, Haufen, STOFF, STRASSE, rnd, segDist, type P2 } from './boden';
import type { Bagger, Haltung } from './bagger';
import type { Lkw, Walze, Verdichter, Arbeiter, Auto, Dumper } from './fahrzeuge';
import { HAUS, type Haus } from './haus';

export type Leitung = 'wasser' | 'strom' | 'glasfaser' | 'abwasser';
export type Wahl = {
  leitungen: Leitung[]; weg: P2[] | null;
  stein: 'grau' | 'anthrazit' | 'natur';
  daemmung: boolean;
  keller: boolean; platte: boolean;
};
export type Kamera = { az: number; el: number; x: number; y: number; z: number; b: number; h: number };
export type Lauf = Generator<void, void, number>;
export type Welt = {
  boden: Boden; haus: Haus; wahl: Wahl; tmp: THREE.Group; uhr: number; los: THREE.MeshStandardMaterial;
  bagger(art: 'mini' | 'mittel' | 'gross'): Bagger; kipper: Lkw; mischer: Lkw; walze: Walze; platte: Verdichter; stampfer: Verdichter; mann: Arbeiter; auto: Auto; dumper: Dumper;
  /** Zeitraffer: Schritt wird nur gerechnet, nicht gezeigt */ schnell: boolean; /** Kamera sanft anders ausrichten */ blick(k: Partial<Kamera>): void;
  kruemel(p: THREE.Vector3, n: number, streu: number, runter?: number): void;
  immer: ((dt: number) => void)[]; merk: Record<string, unknown>; hinweis(t: string | null, x?: number, y?: number, z?: number): void;
};
export type Schritt = { kam: Kamera; lauf: (w: Welt) => Lauf };
export type Arbeit = { haus: boolean; aufbau: (w: Welt) => void; /** Antwort geändert, bevor sie zu sehen ist: Pläne nachziehen, der laufende Schritt geht einfach weiter */ anpassen?: (w: Welt, nr: number) => void; schritte: (w: Wahl) => Schritt[] };

const { clamp, lerp, smoothstep } = THREE.MathUtils, PI = Math.PI, RUNTER = -PI / 2, RAUF = PI / 2;
const weich = (u: number) => u * u * (3 - 2 * u);
export const PFAD: P2[] = [{ x: -2.5, z: HAUS.z1 }, { x: -2.5, z: -0.2 }, { x: -2.35, z: 0.9 }, { x: -2.1, z: 1.9 }, { x: -2.05, z: STRASSE }];
export const LEITUNG: Record<Leitung, { name: string; tiefe: number; r: number; farbe: number }> = {
  abwasser: { name: 'Abwasser', tiefe: 1.5, r: 0.085, farbe: 0xc2561c }, wasser: { name: 'Wasser', tiefe: 1.2, r: 0.05, farbe: 0x1c6fd0 },
  strom: { name: 'Strom', tiefe: 0.8, r: 0.042, farbe: 0xc4261d }, glasfaser: { name: 'Glasfaser', tiefe: 0.8, r: 0.03, farbe: 0x7a3fb0 },
};
export const EINFAHRT = { x0: 1.1, x1: 4.1, z0: -2.9 };
const GAS = { y: -0.62, z: 1.25 };

// ── Bausteine ──
function* dauer(T: number, f: (u: number, dt: number) => void): Lauf { let t = 0; while (t < T) { const dt = yield; t += dt; f(Math.min(1, t / T), dt); } }
function* zugleich(...l: Lauf[]): Lauf { const a = l.map((g) => { g.next(); return g; }); let offen = a; while (offen.length) { const dt = yield; offen = offen.filter((g) => !g.next(dt).done); } }
function* nach(T: number, l: Lauf): Lauf { yield* dauer(T, () => {}); yield* l; }

/** monotone Interpolation, damit Bewegungen fließen und nicht überschwingen */
function bahn(roh: [number, number][]) {
  const k: [number, number][] = []; for (const q of [...roh].sort((a, b) => a[0] - b[0])) if (!k.length || q[0] - k[k.length - 1][0] > 0.06) k.push(q); else if (k.length > 1) k[k.length - 1] = [k[k.length - 1][0], q[1]];
  const n = k.length, m = new Array(n).fill(0), s = (i: number) => (k[i + 1][1] - k[i][1]) / (k[i + 1][0] - k[i][0]);
  for (let i = 1; i < n - 1; i++) { const a = s(i - 1), b = s(i); m[i] = a * b <= 0 ? 0 : (2 * a * b) / (a + b); }
  return (t: number) => {
    if (t <= k[0][0]) return k[0][1]; if (t >= k[n - 1][0]) return k[n - 1][1];
    let i = 0; while (t > k[i + 1][0]) i++;
    const h = k[i + 1][0] - k[i][0], u = (t - k[i][0]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * k[i][1] + (u3 - 2 * u2 + u) * h * m[i] + (3 * u2 - 2 * u3) * k[i + 1][1] + (u3 - u2) * h * m[i + 1];
  };
}
const naheWinkel = (a: number, ref: number) => ref + Math.atan2(Math.sin(a - ref), Math.cos(a - ref));

type Punkt = [number, number];
const an = (u: number) => 1 - (1 - u) ** 2, ab = (u: number) => u * u, flach = (z: number) => lerp(0, -0.07, smoothstep(z, STRASSE - 0.15, STRASSE + 0.15));
/** folgt einem Weg, Blick in Fahrtrichtung (rueck: fährt rückwärts); k0 = Blick am Anfang, wird weich übernommen */
function* folge(pts: Punkt[], T: number, f: (x: number, z: number, k: number, u: number, dt: number) => void, o: { rueck?: boolean; e?: (u: number) => number; k0?: number } = {}): Lauf {
  const n = 140, q = new THREE.CatmullRomCurve3(pts.map((a) => new THREE.Vector3(a[0], 0, a[1])), false, 'centripetal').getSpacedPoints(n), e = o.e ?? weich;
  yield* dauer(T, (u, dt) => {
    const s = e(u) * n, i = Math.min(n - 1, Math.floor(s)), v = s - i, a = q[Math.max(0, i - 4)], b = q[Math.min(n, i + 5)]; let k = Math.atan2(b.z - a.z, b.x - a.x) + (o.rueck ? PI : 0);
    if (o.k0 !== undefined) k = lerp(o.k0, naheWinkel(k, o.k0), smoothstep(e(u), 0, 0.18)); f(lerp(q[i].x, q[i + 1].x, v), lerp(q[i].z, q[i + 1].z, v), k, u, dt);
  });
}

/** Standhöhe des Baggers, weich über den Bordstein; Straßenspur der Bagger */
const stand = (z: number) => lerp(0.01, -0.07, smoothstep(z, 2.2, 3.4)), SPUR = 3.62, LKW = 4.15, LX = -2.3, spur = (b: Bagger) => (b.s > 0.9 ? 3.42 : SPUR);
/** Wie weit darf der Arm in Richtung th reichen, ohne ans Haus zu kommen? tief = Löffel vor der Wand, hoch = Gelenk unter der Traufe */
function platz(w: Welt, x: number, z: number, th: number, halb: number, hoch: boolean) {
  if (!w.haus.g.visible) return 99; const X = HAUS.x1 + (hoch ? 0.32 : 0.16), Z = HAUS.z1 + (hoch ? 0.74 : 0.26), c = Math.cos(th), s = Math.sin(th); let m = 99;
  for (const o of [-halb, 0, halb]) { const a = x - s * o, b = z + c * o, tx = a < X ? 0 : c < -1e-4 ? (X - a) / c : 99, tz = b < Z ? 0 : s < -1e-4 ? (Z - b) / s : 99; m = Math.min(m, Math.max(tx, tz)); }
  return m;
}
function einziehen(w: Welt, b: Bagger, x: number, z: number, h: Haltung) {
  if (w.schnell) return 0;
  const t = platz(w, x, z, h.th, b.breite / 2 + 0.06, h.y > 1.5), o = platz(w, x, z, h.th, 0.2, true); if (t > 90 && o > 90) return 0; let best = 0, note = 99;
  for (let k = 0; h.r - k > 1.6 * b.s; k += 0.05) { const a = b.ausladung({ ...h, r: h.r - k }), f = Math.max(a.unten - t, 0) + Math.max(a.gelenk - o, 0) + Math.max(0.02 - b.luft({ ...h, r: h.r - k }), 0); if (f + k * 0.3 < note - 1e-3) { note = f + k * 0.3; best = k; } if (!f) break; } return best;
}

type Stand = { x: number; z: number; k: number };
type Holen = { x: number; z: number; tief: number; r: number; breit?: number; nehmen?: (u: number) => void };
type Geben = { x: number; z: number; y: () => number; geben: (du: number, ladung: number) => void };
/** Ein Baggerspiel: anfahren, eintauchen, ziehen, einrollen, schwenken, abkippen */
function* spiel(w: Welt, b: Bagger, st: Stand, A: Holen, B: Geben, tempo = 1.35): Lauf {
  { const q = b.wurzel.position, dx = st.x - q.x, dz = st.z - q.z, quer = Math.abs(-Math.sin(b.kurs) * dx + Math.cos(b.kurs) * dz); if (quer > 0.12 || Math.abs(naheWinkel(st.k, b.kurs) - b.kurs) > 0.5 || Math.hypot(dx, dz) > 1.9) yield* rolle(b, [[st.x, st.z]], st.k, { flott: Math.max(1, tempo * 0.8) }); }
  const s = b.s, p0 = b.wurzel.position.clone(), k0 = b.kurs, k1 = naheWinkel(st.k, k0), h0 = b.h, bod = w.boden;
  const th = naheWinkel(Math.atan2(A.z - st.z, A.x - st.x), h0.th), rs = Math.min(6.4 * b.s, Math.hypot(A.z - st.z, A.x - st.x)), thB = naheWinkel(Math.atan2(B.z - st.z, B.x - st.x), th), rB = Math.min(6.6 * b.s, Math.hypot(B.z - st.z, B.x - st.x)); // weiter reicht kein Arm
  // Dauer jeder Phase aus dem Weg: so schnell, wie Hydraulik wirkt, nicht so schnell, wie es geht
  const weg = Math.hypot(st.x - p0.x, st.z - p0.z), oben = bod.h(A.x, A.z), yd = A.tief, hoch = Math.max(oben, yd), d0 = Math.abs(h0.th - th), dB = Math.abs(thB - th), gross = d0 > 1.5, uebers = B.y() > 1, dreht = d0 > 0.7;
  const a = Math.max(0.6, (Math.abs(h0.r - rs) / s) * 0.24, d0 * 0.5, weg * 0.6, Math.abs(h0.y - hoch) * 0.42), P = a + 0.3 + Math.max(0, hoch + 0.25 * s - yd) * 0.34, Z = P + 0.75, frei = Math.max(1.0 * s, hoch + 0.8 * s, uebers ? B.y() + (s > 0.9 ? 1.3 : 0.75) : -9), rc = clamp(rB - 1.5 * s, 2.45 * s, 3.25 * s), rh = clamp(rs - 0.6 * s, 2.45 * s, (uebers ? 2.6 : 3.25) * s), H = Z + 0.35 + (frei - yd) * 0.3, los = Z + (H - Z) * (uebers ? 0.6 : Math.max(0.45, clamp((hoch + 0.35 * s - yd) / (frei - yd), 0, 0.85))), e = Math.max(los + clamp(dB * 0.5, 0.6, 1.5), H + 0.15 + Math.abs(B.y() + 1.15 * s - frei) * 0.34), ende = e + 0.78 + Math.max(0, (rB - rc) / s - 1.5) * 0.22;
  const weit = smoothstep(rs / s - 0.45, 3.4, 4.5); // weit draußen liegt der Stiel flach: Löffel erst beim Heranholen ganz einrollen
  const f = {
    th: bahn([[0, h0.th], ...(gross && h0.y > 2 ? [[a * 0.22, h0.th] as [number, number]] : []), [a * (dreht ? 0.92 : 1), th], [los, th], [e, thB], [ende, thB]]),
    r: bahn([[0, h0.r], ...(gross ? [[a * 0.5, Math.min(h0.r, Math.max(2.3 * s, 0.6 * h0.r))] as [number, number]] : []), [a, rs + 0.42 * s], [P, rs + 0.36 * s], [Z, Math.max(2.0 * s, rs - 0.45 * s)], [Math.min(H, los + (e - los) * 0.2), rh], [e, rc], ...((rB - rc) / s > 1.8 ? [[e + (ende - e) * 0.45, lerp(rc, rB, 0.25)] as [number, number]] : []), [ende, rB]]),
    y: bahn([[0, h0.y], ...(gross ? [[a * 0.3, Math.max(h0.y, hoch + 0.8 * s) + (h0.y > 2 ? (s > 0.9 ? 1.6 : 0.7) : 0.5)] as [number, number]] : []), [a * 0.62, Math.max(h0.y * 0.7 + (gross && h0.y > 2 ? (s > 0.9 ? 1.9 : 1.1) : 0), hoch + 0.9 * s)], [a, hoch + 0.25 * s], [P, yd + 0.04], [Z, yd], [H, frei], ...(uebers ? [[los + (e - los) * 0.6, frei] as [number, number]] : []), [e, B.y() + (uebers ? 0.6 : 1.15 * s)], [ende, B.y() + (uebers ? 0.5 : 0.95 * s)]]),
    ph: bahn([[0, h0.ph], ...(gross ? [[a * 0.55, -2.2] as [number, number]] : []), [a, -1.3], [P, -1.5], [P + 0.4, -2.0], [Z, lerp(-2.6, -2.0, weit)], [lerp(Z + (H - Z) * 0.6, H + (e - H) * 0.45, weit), -2.9], [e - 0.1, -2.9], [ende - 0.05, -0.75]]),
  };
  // Arm vor dem Haus rechtzeitig einziehen: Bedarf im Voraus rechnen und nach beiden Seiten weich auslaufen lassen
  const N = Math.ceil(ende / 0.05), roh = Array.from({ length: N + 1 }, (_, i) => { const ti = i * 0.05, u = weich(Math.min(1, ti / a)); return einziehen(w, b, lerp(p0.x, st.x, u), lerp(p0.z, st.z, u), { th: f.th(ti), r: f.r(ti), y: f.y(ti), ph: f.ph(ti) }); });
  const kurz = (ti: number) => { let m = 0; for (let i = Math.max(0, Math.floor(ti / 0.05) - 14); i <= Math.min(N, Math.ceil(ti / 0.05) + 14); i++) if (roh[i]) m = Math.max(m, roh[i] * smoothstep(0.7 - Math.abs(ti - i * 0.05), 0, 0.62)); return m * smoothstep(ti, 0, 0.5); };
  let t = 0, ladung = 0, ab = 0;
  while (t < ende) {
    const dt = yield, t0 = t; t += dt * tempo;
    if (t0 < a) { const u = weich(Math.min(1, t / a)); b.stelle(lerp(p0.x, st.x, u), lerp(p0.z, st.z, u), lerp(k0, k1, u), stand(lerp(p0.z, st.z, u))); }
    const n = Math.max(1, Math.ceil((t - t0) / 0.03));
    for (let i = 1; i <= n; i++) {
      const ti = t0 + ((t - t0) * i) / n; b.setze({ th: f.th(ti), r: f.r(ti) - kurz(ti), y: f.y(ti), ph: f.ph(ti) });
      if (ti > a && ti < Z + 0.12) { if (A.nehmen) { if (ti < Z) A.nehmen((t - t0) / n / (Z - a)); ladung = 0.35; } else ladung += kurz(ti) > 0.08 ? bod.graben(A.x, A.z, Math.max(yd, b.spitze.y), A.r, A.breit) : bod.graben(b.spitze.x, b.spitze.z, b.spitze.y, A.r, A.breit); }
    }
    const q = b.spitze;
    if (t > P - 0.15 && t < Z) { w.kruemel(q, 1, 0.45 * s); w.los.color.lerp(new THREE.Color(q.y < -1.05 ? 0xa9824f : q.y < -0.3 ? 0x855227 : 0x4a3322), 0.12); }
    if (t < e) b.fuell = Math.max(t < a ? 0 : b.fuell, smoothstep(t, P, Z) * clamp(0.5 + ladung * 1.4, 0.5, 1));
    if (t > e + 0.2) { const u = Math.min(1, (t - e - 0.2) / (ende - e - 0.25)), du = u - ab; ab = u; b.fuell *= 1 - u; if (du > 0) { B.geben(du, ladung); w.kruemel(new THREE.Vector3(q.x, q.y + 0.1, q.z), 4, 0.4 * s, 1.5); } }
  }
  b.fuell = 0;
}
function* ruhe(b: Bagger, T = 0.9, th = b.kurs): Lauf { const a = b.h, z = b.ruhe(naheWinkel(th, a.th)); yield* dauer(T, (u) => { const k = weich(u); b.setze({ th: lerp(a.th, z.th, k), r: lerp(a.r, z.r, weich(Math.min(1, u * 2))), y: lerp(a.y, z.y, k), ph: lerp(a.ph, z.ph, k) } as Haltung); }); }
/** Fährt wie eine Raupe: auf der Stelle drehen, gerade fahren (vor- oder rückwärts, was näher liegt), am Ende in Richtung k drehen. Nie seitlich. */
function* rolle(b: Bagger, ziele: Punkt[], k?: number, o: { arm?: Haltung; flott?: number } = {}): Lauf {
  const v = o.flott ?? 1, h0 = b.h, rel0 = naheWinkel(h0.th, b.kurs) - b.kurs, z = o.arm ?? b.ruhe(0), wege = ziele.map((q) => q), dabei = { t: 0 };
  const arm = (dt: number) => { dabei.t += dt * v; const u = weich(Math.min(1, dabei.t / 0.8)), e = weich(Math.min(1, dabei.t / 0.5)); b.setze({ th: b.kurs + lerp(rel0, z.th, u), r: lerp(h0.r, z.r, e), y: lerp(h0.y, z.y, e), ph: lerp(h0.ph, z.ph, e) }); };
  const drehe = function* (k1: number): Lauf { const k0 = b.kurs, d = Math.abs(k1 - k0), p = b.wurzel.position; if (d < 1e-3) return; yield* dauer((0.22 + d * 0.42) / v, (u, dt) => { b.stelle(p.x, p.z, lerp(k0, k1, weich(u)), p.y); arm(dt); }); };
  for (const q of wege) {
    const p = b.wurzel.position.clone(), dx = q[0] - p.x, dz = q[1] - p.z, d = Math.hypot(dx, dz); if (d < 0.02) continue;
    const vor = naheWinkel(Math.atan2(dz, dx), b.kurs), rueck = naheWinkel(Math.atan2(dz, dx) + PI, b.kurs), k1 = Math.abs(vor - b.kurs) - Math.abs(rueck - b.kurs) < 1.2 ? vor : rueck;
    yield* drehe(k1); yield* dauer((0.4 + d * 0.3) / v, (u, dt) => { const e = weich(u), zz = lerp(p.z, q[1], e); b.stelle(lerp(p.x, q[0], e), zz, k1, stand(zz)); arm(dt); });
  }
  if (k !== undefined) yield* drehe(naheWinkel(k, b.kurs)); while (dabei.t < 0.8) { const dt = yield; arm(dt); }
}
/** kommt auf der Straße von rechts; steht er schon da, fährt er von dort weiter */
function* kommt(b: Bagger, x: number, z: number, k: number): Lauf {
  if (!b.wurzel.visible) {
    const x0 = 8.1 + 3.7 * b.s, y = stand(9); b.stelle(x0, spur(b), PI, y); b.setze(b.ruhe(PI)); b.wurzel.visible = true;
    const xs = Math.abs(Math.sin(k)) > 0.7 ? x : Math.max(3.7, x + 2.5) + (b.s > 0.9 ? 0.8 : 0); // schräg auf das Grundstück, mit Abstand zum Kipper
    yield* dauer(1.7 + b.s * 0.7, (u) => { b.stelle(lerp(x0, xs, an(u)), spur(b), PI, y); b.setze(b.ruhe(PI)); });
  }
  yield* rolle(b, Math.abs(Math.sin(k)) > 0.7 ? [[x, spur(b)], [x, z]] : [[x, z]], k);
}
/** Der wartende Kompaktbagger rückt vor, damit der Mini hinter ihm auf die Straße kommt, und wartet, bis er vorbei ist */
function* platzMachen(w: Welt, b: Bagger): Lauf { const m = w.bagger('mini').wurzel; if (!m.visible || !b.wurzel.visible) return; yield* rolle(b, [[b.wurzel.position.x, 1.1]], RUNTER, { flott: 1.5 }); while (m.visible && m.position.x < 3.6) yield; }
/** fährt auf die Straße und nach rechts ab */
function* geht(b: Bagger, flott = 1): Lauf {
  const p = b.wurzel.position, x1 = 8.2 + 2.0 * b.s, laengs = Math.abs(Math.cos(b.kurs)) > 0.7, zs = spur(b) + (laengs ? 0 : 0.2);
  yield* rolle(b, Math.abs(p.z - zs) < 0.03 ? [] : [[laengs ? Math.max(p.x + 2.2, 3.7) : p.x, zs]], laengs ? PI : 2 * PI, { flott });
  const x = p.x, k = b.kurs, T = 2.2 / flott; yield* dauer(T, (u) => { b.stelle(lerp(x, x1 + (laengs ? 1.6 * b.s : 0), u * u), zs, k, stand(9)); b.setze(b.ruhe(k)); }); b.wurzel.visible = false;
}
function* lkwKommt(l: Lkw, x: number, T = 1.8, z = LKW): Lauf { if (l.g.visible) return; l.stelle(10.8, z, PI, -0.07); l.g.visible = true; yield* dauer(T, (u) => l.stelle(lerp(10.8, x, 1 - (1 - u) ** 2), z, PI, -0.07)); }
function* lkwGeht(l: Lkw, T = 1.8): Lauf { const x = l.x, z = l.z; yield* dauer(T, (u) => l.stelle(lerp(x, -11.1, u * u), z, PI, -0.07)); l.g.visible = false; }

export function rohr(w: Welt, p: THREE.Vector3[], r: number, farbe: number, u0 = 0) {
  const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), Math.max(24, p.length * 8), r, 14), n = g.index!.count, m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: farbe, roughness: 0.36, side: THREE.DoubleSide }));
  m.castShadow = m.receiveShadow = true; w.tmp.add(m); const zeige = (u: number) => g.setDrawRange(0, Math.floor((n / 84) * u) * 84); zeige(u0); return zeige;
}
const dose = (w: Welt, g: THREE.BufferGeometry, farbe: number, rau = 0.8, metall = 0) => { const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: farbe, roughness: rau, metalness: metall })); m.castShadow = m.receiveShadow = true; w.tmp.add(m); return m; };

const TOTAL: Kamera = { az: 0.44, el: 0.56, x: -0.1, y: 0.5, z: 0.2, b: 14.4, h: 12.4 };

// ── 0. Noch nichts gewählt: die Maschinen fahren vor und warten ──
// Mini auf dem Rasen, Kipper und Kompaktbagger auf der Straße: wer gebraucht wird, bleibt stehen
const ruhe0: Arbeit = {
  haus: true, aufbau(w) { w.merk = {}; },
  schritte: () => [{
    kam: { ...TOTAL, az: 0.3, y: 0.42, b: 14.7, h: 15.1 },
    *lauf(w) {
      const mini = w.bagger('mini'), b = w.bagger('mittel'), l = w.kipper, m = w.mann; l.laden(0); l.kippen(0); w.haus.licht(1);
      const setzt = function* (c: Bagger, z: Haltung, T: number): Lauf { const h = c.h, th = naheWinkel(z.th, h.th); yield* dauer(T, (u) => { const k = weich(u); c.setze({ th: lerp(h.th, th, k), r: lerp(h.r, z.r, k), y: lerp(h.y, z.y, weich(clamp(u * 1.6 - 0.6, 0, 1))), ph: lerp(h.ph, z.ph, k) }); }); };
      l.stelle(LX, LKW, PI, -0.07); mini.stelle(1.35, 1.75, RUNTER, stand(1.75)); mini.setze(mini.ruhe(RUNTER)); b.stelle(3.5, 1.95, RUNTER, stand(1.95)); b.setze(b.ruhe(RUNTER)); l.g.visible = mini.wurzel.visible = b.wurzel.visible = true;
      yield* zugleich(nach(0.5, setzt(b, { th: RUNTER + 0.12, r: 3.1 * b.s, y: 0.1, ph: -2.2 }, 1.9)), nach(1.1, setzt(mini, { th: RUNTER - 0.6, r: 3.0 * mini.s, y: 0.06, ph: -2.2 }, 1.7)), folge([[-6.2, 0.9], [-4.4, 0.7], [-3.0, 0.75]], 2.4, (x, z, k) => { m.stelle(x, z, k); m.arme(0.12); m.g.visible = true; }, { e: an }), dauer(16, (u) => w.blick({ az: 0.3 + 0.3 * Math.sin(u * PI * 1.5) * smoothstep(1 - u, 0, 0.25) })));
    },
  }],
};

/** Eine Arbeit wurde gewählt: was sie nicht braucht, fährt ab, während sie schon anfängt */
export function* abfahrt(w: Welt, a: 'hausanschluss' | 'einfahrt' | 'keller' | 'baugrube'): Lauf {
  const mini = w.bagger('mini'), b = w.bagger('mittel'), l = w.kipper, m = w.mann, weg: Lauf[] = [], aus = function* (g: THREE.Object3D, l: Lauf): Lauf { yield* l; g.visible = false; };
  if (a === 'hausanschluss' || a === 'keller') weg.push(aus(l.g, lkwGeht(l, 2.1)));
  if (a === 'hausanschluss') weg.push(aus(b.wurzel, geht(b)));
  if (a !== 'hausanschluss') {
    weg.push(aus(mini.wurzel, function* (): Lauf { yield* dauer(0.35, () => {}); yield* rolle(mini, [[mini.wurzel.position.x, 4.0]], 0, { flott: 1.5, arm: { ...mini.ruhe(0), r: 2.35 * mini.s } }); const p = mini.wurzel.position, x = p.x, k = mini.kurs; yield* dauer(1.8, (u) => mini.stelle(lerp(x, 8.1 + 1.9 * mini.s, ab(u)), p.z, k, p.y)); }()));
    const mz: Punkt[] = [[m.x, m.z], ...([[-4.2, 0.4], [-6.2, 0.4]] as Punkt[]).filter((q) => q[0] < m.x - 0.4)]; if (m.g.visible && mz.length > 1) weg.push(aus(m.g, folge(mz, 1.5, (x, z, k) => m.stelle(x, z, k))));
  }
  yield* zugleich(...weg);
}

// ── 1. Hausanschluss ──
function weg(pts: P2[]) {
  const l = [0]; for (let i = 1; i < pts.length; i++) l.push(l[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z)); const L = l[l.length - 1];
  const an = (s: number) => { let i = 1; while (i < pts.length - 1 && s > l[i]) i++; const a = pts[i - 1], b = pts[i], u = (s - l[i - 1]) / Math.max(0.001, l[i] - l[i - 1]); return s > L ? { x: pts[pts.length - 1].x, z: pts[pts.length - 1].z + s - L, dx: 0, dz: 1 } : { x: lerp(a.x, b.x, u), z: lerp(a.z, b.z, u), dx: (b.x - a.x) / (l[i] - l[i - 1] || 1), dz: (b.z - a.z) / (l[i] - l[i - 1] || 1) }; };
  const s = (x: number, z: number) => { let m = 9, r = 0; for (let i = 1; i < pts.length; i++) { const d = segDist(x, z, pts[i - 1], pts[i]); if (d < m) { m = d; const a = pts[i - 1], b = pts[i], ll = l[i] - l[i - 1] || 1; r = l[i - 1] + clamp(((x - a.x) * (b.x - a.x) + (z - a.z) * (b.z - a.z)) / ll, 0, ll); } } return r; };
  return { L, an, s, pts };
}
/** Standplatz auf der Trasse, mindestens 2,7 m vor der Hauswand, damit der Arm Platz hat */
const abstand = (p: ReturnType<typeof weg>, s: number, d: number) => { let f = p.an(s + d); while (f.z < HAUS.z1 + 2.7 && d < 3.7) { d += 0.05; f = p.an(s + d); } return f; };
const glatt = (p: P2[]) => new THREE.CatmullRomCurve3(p.map((a) => new THREE.Vector3(a.x, 0, a.z)), false, 'centripetal').getSpacedPoints(26).map((v) => ({ x: v.x, z: v.z }));

/** Anschlussstutzen unter der Straße */
function stutzen(w: Welt) {
  const p = w.merk.p as ReturnType<typeof weg>, art = w.merk.art as Leitung[]; for (const o of w.tmp.children.filter((o) => o.name === 'stutzen')) { w.tmp.remove(o); ((o as THREE.Mesh).geometry).dispose(); }
  [...art].sort((a, b) => LEITUNG[b].tiefe - LEITUNG[a].tiefe).forEach((a, i) => { const e = p.pts[p.pts.length - 1], x = e.x + versatz(i, art.length), y = -LEITUNG[a].tiefe + 0.12 + LEITUNG[a].r; const m = dose(w, new THREE.CylinderGeometry(LEITUNG[a].r, LEITUNG[a].r, 5.05 - STRASSE - 0.05, 16).rotateX(PI / 2), LEITUNG[a].farbe, 0.4); m.name = 'stutzen'; m.position.set(x, y, (5.05 + STRASSE + 0.05) / 2); });
}
const graben = (art: Leitung[]) => { const t = Math.max(...art.map((a) => LEITUNG[a].tiefe)); return { t, breite: art.length > 2 || t > 1.3 ? 0.62 : 0.48 }; };
const planen = (w: Welt) => { const p = w.merk.p as ReturnType<typeof weg>; for (let i = 1; i < p.pts.length; i++) w.boden.planSegment(p.pts[i - 1], { x: p.pts[i].x, z: Math.min(p.pts[i].z, STRASSE) }, w.merk.t as number, w.merk.breite as number); };

const hausanschluss: Arbeit = {
  haus: true,
  anpassen(w, nr) {
    const art = w.wahl.leitungen, g = graben(art); w.merk.art = art; stutzen(w);
    // Beim Graben wird die Sohle nur noch tiefer: was schon offen ist, zieht das Putzen am Ende nach
    w.merk.t = nr ? Math.max(g.t, w.merk.t as number) : g.t; w.merk.breite = nr ? Math.max(g.breite, w.merk.breite as number) : g.breite; if (nr) planen(w);
  },
  aufbau(w) {
    const p = weg(glatt(w.wahl.weg ?? PFAD)), art = w.wahl.leitungen.length ? w.wahl.leitungen : (['wasser'] as Leitung[]), { t, breite } = graben(art), mx = Math.max(...p.pts.map((a) => a.x));
    // Haufen läuft neben dem Graben her, 60 cm am Rand bleiben frei (DIN 4124); rechts, wenn dort Platz ist
    const weit = (t > 1.3 ? 0.6 : 0.3) + 1.6, neben = (z: number, r: number) => { const q = p.an(p.s(mx, z)); let a = p.pts[0]; for (const e of p.pts) if (Math.abs(e.z - z) < Math.abs(a.z - z)) a = e; const d = p.an(p.s(a.x, a.z)); void q; return { x: a.x + r * weit * Math.hypot(1, d.dx / Math.max(0.35, d.dz)), z }; };
    const re = Math.max(neben(0.2, 1).x, neben(1.55, 1).x) < 3.7 ? 1 : -1, hf = new Haufen(w.boden, neben(0.2, re), neben(1.55, re));
    w.merk = { p, t, hf, art, breite };
    const gas = dose(w, new THREE.CylinderGeometry(0.055, 0.055, 10.08, 18).rotateZ(PI / 2), 0xf5c400, 0.4); gas.position.set(0, GAS.y, GAS.z);
    stutzen(w);
  },
  schritte: (o) => [
    {
      kam: { az: 0.5, el: 0.62, x: -1.5, y: 0, z: 0.8, b: 8.4, h: 7.6 },
      *lauf(w) {
        const p = w.merk.p as ReturnType<typeof weg>, m = w.mann, e = p.an(p.L); let vor = e; if (w.kipper.g.visible) yield* dauer(0.9, () => {}); // erst fährt der Kipper vom Bordstein weg
        yield* folge(m.g.visible && m.x > -5 ? [[m.x, m.z], [e.x - 0.62, e.z - 0.6], [e.x - 0.42, e.z + 0.25]] : [[-8.3, 3.2], [Math.min(-4.6, e.x - 0.8), 3.2], [e.x - 0.42, e.z + 0.25]], 1.6, (x, z, k) => { m.stelle(x, z, k, flach(z)); m.arme(0.12); m.g.visible = true; });
        yield* dauer(3.4, (u) => { const s = p.L * (1 - Math.min(1, u * 1.08)), a = p.an(s); m.stelle(a.x - 0.42, Math.max(a.z + 0.25, HAUS.z1 + 0.62), Math.atan2(-a.dz, -a.dx), flach(a.z)); m.arme(0.5); w.boden.sprayen(vor, a); vor = a; if (a.z < GAS.z) { const k = clamp((GAS.z - a.z) * 1.6, 0, 1); w.boden.sprayen({ x: a.x - 0.3 - k * 1.3, z: GAS.z }, { x: a.x + 0.3 + k * 1.3, z: GAS.z }, -1); } });
      },
    },
    {
      kam: { az: 0.42, el: 0.66, x: -1.5, y: 0, z: 1.2, b: 7.8, h: 8 },
      *lauf(w) {
        const p = w.merk.p as ReturnType<typeof weg>, hf = w.merk.hf as Haufen, b = w.bagger('mini'), m = w.mann, mx = m.x, mz = m.z;
        planen(w);
        let vol = 0; for (let i = 0; i < w.boden.T.length; i++) vol -= w.boden.T[i]; vol *= 0.0025; const ziel = Math.min(1.8, vol * 1.05); w.merk.vol = ziel;
        m.arme(0.12); { const s0 = 0.55, f0 = abstand(p, s0, 2.75), da = b.wurzel.visible, k0 = Math.atan2(-f0.dz, -f0.dx); yield* zugleich(da ? nach(0.5, rolle(b, [[f0.x, f0.z]], k0)) : kommt(b, p.an(p.L).x, SPUR, RUNTER), folge([[mx, mz], [mx - 0.8, mz + 0.05], [-6.2, mz + 0.1]], 1.9, (x, z, k) => m.stelle(x, z, k))); } m.g.visible = false;
        const n = Math.max(3, Math.ceil((p.L - 0.2) / 1.25)); let k = 0;
        for (let i = 0; i < n; i++) {
          const s = 0.55 + ((p.L - 0.73) * i) / (n - 1), a = p.an(s), f = abstand(p, s, 2.75);
          const st = f.z > SPUR ? { x: p.an(p.L).x, z: SPUR, k: RUNTER } : { x: f.x, z: f.z, k: Math.atan2(-f.dz, -f.dx) };
          if (Math.abs(a.z - GAS.z) < 0.5) w.hinweis('Gasleitung: hier von Hand', p.an(p.s(a.x, GAS.z)).x, GAS.y, GAS.z);
          { k++; const t = w.merk.t as number, br = w.merk.breite as number, v = (ziel * k) / n, v0 = hf.v; yield* spiel(w, b, st, { x: a.x, z: a.z, tief: Math.max(a.z > GAS.z - 0.85 && a.z < GAS.z + 1.3 ? (a.z < GAS.z + 0.8 ? -0.33 : -0.75) : -t, -t), r: br / 2 + 0.95 }, { x: hf.p.x, z: lerp(hf.p.z, hf.q.z, clamp((a.z + 0.6) / 2.6, 0, 1)), y: () => hf.hoehe(), geben: (du) => hf.setze(hf.v + (v - v0) * du) }, 1.45); }
          w.boden.putzen(a.x, a.z, i ? 0.95 : 1.1, 0.85);
        }
        w.hinweis(null); yield* zugleich(ruhe(b, 0.6), dauer(0.7, (_, dt) => w.boden.allesPutzen(1 - Math.exp(-dt * 7)))); yield* rolle(b, [[b.wurzel.position.x, SPUR], [2.6, SPUR]], undefined, { flott: 1.7 });
      },
    },
    {
      kam: { az: 0.12, el: 1.0, x: -2.0, y: -0.5, z: 0.9, b: 4.7, h: 5.0 },
      *lauf(w) {
        const p = w.merk.p as ReturnType<typeof weg>, t = w.merk.t as number, art = [...(w.merk.art as Leitung[])].sort((a, b) => LEITUNG[b].tiefe - LEITUNG[a].tiefe), xs = p.pts.map((a) => a.x), x0 = Math.min(...xs) - 1.2, x1 = Math.max(...xs) + 1.2;
        // Sand in Stufen: zur Straße hin bleibt jede tiefere Leitung ein Stück offen, bis alle liegen
        const sand = (bis: number, T: number, stufe = 0) => dauer(T, (u) => w.boden.fuellen(x0, HAUS.z1, x1, STRASSE, (x, z) => { const s = p.s(x, z); return Math.min(bis, -t + (u * (p.L + 1.2) - s) * 0.9, stufe ? -t + (p.L * (1 - 0.33 * stufe) - s) * 1.6 : 9); }, STOFF.sand, true));
        const lage = [...new Set(art.map((a) => LEITUNG[a].tiefe))];
        for (const d of lage) {
          yield* sand(-d + 0.1, d === lage[0] ? 1.3 : 1.0, lage.indexOf(d));
          yield* zugleich(...art.filter((a) => LEITUNG[a].tiefe === d).map((a, k) => {
            const i = art.indexOf(a), l = LEITUNG[a], y = -d + 0.12 + l.r, v = versatz(i, art.length), pts: THREE.Vector3[] = [];
            for (let s = p.L + 0.05; s > 0; s -= 0.3) { const q = p.an(s); pts.push(new THREE.Vector3(q.x + v * q.dz, y, q.z - v * q.dx)); }
            pts.push(new THREE.Vector3(p.an(0).x + v, y, HAUS.z1 - 0.1), new THREE.Vector3(p.an(0).x + v, y, HAUS.z1 - 0.34)); const z = rohr(w, pts, l.r, l.farbe);
            return nach(k * 0.35, dauer(1.5, (u) => z(weich(u))));
          }));
        }
        w.merk.schau = true; yield* dauer(0.9, () => {}); w.merk.sand = -Math.min(...art.map((a) => LEITUNG[a].tiefe)) + 0.32; yield* sand(w.merk.sand as number, 1.2);
      },
    },
    {
      kam: { az: 0.46, el: 0.62, x: -1.4, y: 0, z: 1.1, b: 7.6, h: 7.4 },
      *lauf(w) {
        const p = w.merk.p as ReturnType<typeof weg>, hf = w.merk.hf as Haufen, b = w.bagger('mini'), xs = p.pts.map((a) => a.x), x0 = Math.min(...xs) - 1.3, x1 = Math.max(...xs) + 1.3, sand = w.merk.sand as number;
        const pos: number[] = []; for (const [i, q] of p.pts.entries()) { const d = p.an((p.L * i) / (p.pts.length - 1)); for (const e of [-0.07, 0.07]) pos.push(q.x + e * d.dz, sand + 0.05, q.z - e * d.dx); }
        const bg = new THREE.BufferGeometry(), ix: number[] = []; for (let i = 0; i < p.pts.length - 1; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } bg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); bg.setIndex(ix); bg.computeVertexNormals();
        const band = dose(w, bg, 0xffd000, 0.5); (band.material as THREE.MeshStandardMaterial).side = THREE.DoubleSide;
        yield* dauer(0.9, (u) => bg.setDrawRange(0, Math.floor((ix.length / 6) * u) * 6));
        const n = 3, v0 = hf.v; let stand = 0; // von der Straße zum Haus: der Bagger steht immer auf schon Verfülltem
        for (let k = 0; k < n; k++) {
          const s = lerp(p.L - 0.3, 0.95, k / (n - 1)), a = p.an(s), f = abstand(p, s, 2.6), st = f.z > SPUR ? { x: p.an(p.L).x, z: SPUR, k: RUNTER } : { x: f.x, z: f.z, k: Math.atan2(-f.dz, -f.dx) }, hz = lerp(hf.p.z, hf.q.z, clamp((a.z + 0.4) / 2.4, 0, 1));
          yield* spiel(w, b, st, { x: hf.p.x, z: hz, tief: Math.max(0.06, hf.hoehe() - 0.35), r: 0.4, nehmen: (du) => hf.setze(hf.v - (v0 / n) * du) }, { x: a.x, z: a.z, y: () => 0, geben: (du) => { stand += du / n; w.boden.fuellen(x0, HAUS.z1, x1, STRASSE, (x, z) => Math.min(0.06, sand + (stand * (p.L + 1.7) - (p.L - p.s(x, z))) * 0.85), STOFF.lehm); } }, 1.35);
        }
        hf.setze(0); w.boden.fuellen(x0, HAUS.z1, x1, STRASSE, () => 0.05, STOFF.lehm);
        const v = w.stampfer, e = p.an(p.L), hin = p.pts.filter((_, i) => i % 5 === 0).reverse().map((q): Punkt => [q.x, q.z]).filter((q) => q[1] > HAUS.z1 + 0.45); hin.push([p.an(0.42).x, HAUS.z1 + 0.42]); w.merk.hin = hin;
        const st = (x: number, z: number, k: number) => { v.stelle(x, z, k, flach(z), w.uhr); v.g.visible = true; if (z < STRASSE) w.boden.druecken(x, z, 0.42, -0.005); };
        yield* zugleich(geht(b, 1.3), nach(1.9, folge([[-8.9, 3.3], [Math.min(-4.6, e.x - 0.8), 3.3], [e.x - 0.25, 3.2], ...hin], 2.6, st))); yield* folge([...hin].reverse(), 1.4, st, { rueck: true });
      },
    },
    {
      kam: { ...TOTAL, x: -0.6 },
      *lauf(w) {
        const p = w.merk.p as ReturnType<typeof weg>, v = w.stampfer, h0 = (w.merk.hin as Punkt[])[0], d = p.an(p.L), k0 = Math.atan2(-d.dz, -d.dx);
        yield* zugleich(dauer(2.6, (u) => { w.boden.rasen((x, z) => smoothstep(u * 1.5 - p.s(x, z) / p.L * 0.45, 0, 1)); if (u > 0.5) w.boden.sprayWeg(); }), folge([h0, [h0[0] - 0.7, 3.25], [-8.9, 3.3]], 2.3, (x, z, k) => v.stelle(x, z, k, flach(z), 0), { k0: naheWinkel(k0, PI) }), nach(1.2, dauer(1.1, (u) => w.haus.licht(u))));
        v.g.visible = false; w.boden.rasen(() => 1); w.boden.sprayWeg(); yield* dauer(0.6, () => {});
      },
    },
  ],
};
const versatz = (i: number, n: number) => (i - (n - 1) / 2) * 0.17;

// ── 2. Einfahrt ──
const PFLASTER = { grau: { b: 0.3, l: 0.2, f: [0x9b9a95, 0xa9a8a3, 0x8e8d89] }, anthrazit: { b: 0.4, l: 0.2, f: [0x47494c, 0x3e4043, 0x505256] }, natur: { b: 0.15, l: 0.15, f: [0x8d8177, 0x6f6a68, 0xa39586, 0x7d7a80, 0x958b7e] } };
/** Pflasterdecke, die von hinten zur Straße wächst: u = Anteil, fall = Höhe, aus der ein Stein kommt */
function pflastern(w: Welt, art: Wahl['stein']) {
  const E = EINFAHRT, P = PFLASTER[art], x0 = E.x0 + 0.1, x1 = E.x1 - 0.1, z0 = E.z0 + 0.1, nz = Math.round((STRASSE - z0) / P.l), nx = Math.ceil((x1 - x0) / P.b) + 1, liste: { x: number; z: number; b: number; d: number }[] = [];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = Math.max(x0, x0 + (i - (j % 2) * 0.5) * P.b), e = Math.min(x1, x0 + (i + 1 - (j % 2) * 0.5) * P.b); if (e - a > 0.03) liste.push({ x: (a + e) / 2, z: z0 + (j + 0.5) * P.l, b: e - a, d: j / nz + rnd() * 0.05 + (i / nx) * 0.05 }); }
  const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 0.08, P.l - 0.012), new THREE.MeshStandardMaterial({ roughness: 0.88 }), liste.length), c = new THREE.Color(), m4 = new THREE.Matrix4(), v = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  im.name = 'pflaster'; im.castShadow = im.receiveShadow = true; im.frustumCulled = false; liste.forEach((_, i) => im.setColorAt(i, c.setHex(P.f[Math.floor(rnd() * P.f.length)]).multiplyScalar(0.92 + rnd() * 0.16))); w.tmp.add(im);
  const wackel = art === 'natur' ? 0.012 : 0.002, hw = liste.map(() => (rnd() - 0.5) * wackel);
  const lege = (f: (d: number) => number, fall: number) => { liste.forEach((p, i) => { const k = f(p.d); m4.compose(v.set(p.x, -0.037 + hw[i] + (1 - k) ** 2 * fall, p.z), q, s.set(k > 0 ? p.b - 0.012 : 0.0001, k > 0 ? 1 : 0.0001, k > 0 ? 1 : 0.0001)); im.setMatrixAt(i, m4); }); im.instanceMatrix.needsUpdate = true; };
  return { setze: (u: number, fall = 0.9) => lege((d) => clamp((u * 1.28 - d) / 0.16, 0, 1), fall), /** alles abräumen, was die neue Decke schon belegt */ bis: (u: number) => lege((d) => (u * 1.28 > d ? 0 : 1), 0), weg: () => { w.tmp.remove(im); im.geometry.dispose(); (im.material as THREE.Material).dispose(); } };
}
const einfahrt: Arbeit = {
  haus: true,
  aufbau(w) { w.merk = {}; },
  schritte: (o) => [
    {
      kam: { az: 0.36, el: 0.62, x: 0.9, y: 0, z: 0.9, b: 10.2, h: 9 },
      *lauf(w) {
        const E = EINFAHRT, b = w.bagger('mittel'), l = w.kipper, x = (E.x0 + E.x1) / 2;
        w.boden.planRechteck(E.x0, E.z0, E.x1, STRASSE, 0.45, { l: true, r: true, h: true, v: true });
        for (const a of [[E.x0, E.z0, E.x0, STRASSE], [E.x1, E.z0, E.x1, STRASSE], [E.x0, E.z0, E.x1, E.z0]]) w.boden.sprayen({ x: a[0], z: a[1] }, { x: a[2], z: a[3] - 0.05 });
        l.laden(0); l.kippen(0); { const da = b.wurzel.visible; yield* platzMachen(w, b); if (da && b.wurzel.position.x > x + 0.3) yield* rolle(b, [[x, 2.6]], RUNTER, { flott: 1.6, arm: { th: 0, r: 2.5 * b.s, y: 2.1 * b.s, ph: -3 } }); yield* zugleich(kommt(b, x, 0.55, RUNTER), da ? dauer(0.1, () => {}) : nach(3.4, lkwKommt(l, LX, 2.0))); }
        const reihen = 2; let ladung = 0;
        for (let i = 0; i < reihen; i++) for (const sx of [E.x0 + 0.72, E.x1 - 0.72]) {
          const z = lerp(E.z0 + 0.35, STRASSE - 0.55, i / (reihen - 1)), sz = Math.min(z + 3.1, 3.85);
          yield* spiel(w, b, { x, z: sz, k: RUNTER }, { x: sx, z, tief: -0.45, r: 2.3, breit: 1.4 }, { x: LX + 1.55, z: LKW - 0.1, y: () => 1.6, geben: (du) => { ladung += du / (reihen * 2); l.laden(ladung); } }, 1.55);
          w.boden.putzen(sx, z, 1.9, 0.85);
        }
        yield* zugleich(dauer(0.6, (_, dt) => w.boden.allesPutzen(1 - Math.exp(-dt * 8))), geht(b), nach(0.8, lkwGeht(l)));
      },
    },
    {
      kam: { az: 0.3, el: 0.58, x: 1.6, y: 0, z: 0.6, b: 8.6, h: 8.2 },
      *lauf(w) {
        // Vor-Kopf-Schüttung: der Dumper fährt immer auf schon eingebautem Schotter
        const E = EINFAHRT, d = w.dumper, x = (E.x0 + E.x1) / 2, n = 2, zs = 3.82, q = new THREE.Vector3(), fahrt = (z: number) => lerp(-0.1, -0.07, smoothstep(z, 2.0, STRASSE + 0.6)), alt = w.los.color.clone(); w.los.color.set(0x9a9791); d.kippen(0);
        for (let i = 0; i < n; i++) {
          const von = lerp(STRASSE, E.z0, i / n), bis = lerp(STRASSE, E.z0, (i + 1) / n) - (i === n - 1 ? 0.5 : 0), halt = Math.min(zs, von + 1.35); d.laden(1);
          d.stelle(9.1, zs, PI, -0.07); d.g.visible = true; yield* dauer(1.3, (u) => d.stelle(lerp(9.1, x, an(u)), zs, PI, -0.07)); yield* dauer(0.45, (u) => d.stelle(x, zs, lerp(PI, PI * 1.5, weich(u)), -0.07));
          if (zs - halt > 0.05) yield* dauer(0.3 + (zs - halt) * 0.14, (u) => { const z = lerp(zs, halt, weich(u)); d.stelle(x, z, PI * 1.5, fahrt(z)); });
          yield* dauer(1.35, (u) => {
            d.kippen(smoothstep(u, 0, 0.45) - smoothstep(u, 0.8, 1)); d.laden(1 - smoothstep(u, 0.2, 0.65)); const f = lerp(von, bis, smoothstep(u, 0.18, 1)), eng = 0.55 * (1 - smoothstep(u, 0.5, 1));
            w.boden.fuellen(E.x0 - 0.1, E.z0 - 0.1, E.x1 + 0.1, STRASSE, (px, pz) => Math.min(-0.1, -0.45 + (pz - f - Math.abs(px - x) * eng) * 0.8), STOFF.schotter, true); if (u > 0.2 && u < 0.7) { q.set(x, 0.35, halt - 1.3); w.kruemel(q, 4, 0.9, 1.2); }
          });
          if (zs - halt > 0.05) yield* dauer(0.3 + (zs - halt) * 0.12, (u) => { const z = lerp(halt, zs, weich(u)); d.stelle(x, z, PI * 1.5, fahrt(z)); });
          yield* dauer(0.4, (u) => d.stelle(x, zs, lerp(PI * 1.5, PI * 2, weich(u)), -0.07)); yield* dauer(1.1, (u) => d.stelle(lerp(x, 9.1, ab(u)), zs, 0, -0.07));
        }
        d.g.visible = false; w.los.color.copy(alt);
      },
    },
    {
      kam: { az: 0.5, el: 0.55, x: 2.2, y: 0, z: 0.4, b: 6.6, h: 6.4 },
      *lauf(w) {
        const E = EINFAHRT, g = w.walze, L = [E.x1 - 0.72, E.x0 + 0.72], zb = E.z0 + 1.0, y = (z: number) => lerp(-0.12, -0.07, smoothstep(z, 2.3, 3.1));
        const st = (x: number, z: number, k: number) => { g.stelle(x, z, k, y(z)); g.g.visible = true; w.boden.druecken(x, z, 0.75, -0.13); };
        yield* folge([[9.3, 3.75], [5.2, 3.75], [L[0] + 0.45, 3.35], [L[0], 2.1], [L[0], zb]], 2.3, st, { e: an });
        for (const i of [1]) { yield* folge([[L[i - 1], zb], [L[i - 1], 0.6], [L[i], 2.5], [L[i], 3.5]], 1.4, st, { rueck: true }); yield* folge([[L[i], 3.5], [L[i], 1.5], [L[i], zb]], 1.2, st); }
        yield* folge([[L[1], zb], [L[1], 1.4], [L[1] - 0.35, 3.1], [L[1] - 1.5, 3.72]], 1.7, st, { rueck: true }); yield* folge([[L[1] - 1.5, 3.72], [2, 3.75], [9.3, 3.75]], 1.8, st, { e: ab }); g.g.visible = false;
      },
    },
    {
      kam: { az: 0.34, el: 0.7, x: 2.4, y: 0, z: 0.1, b: 5.8, h: 6.6 },
      *lauf(w) {
        const E = EINFAHRT, rand: THREE.Mesh[] = [], stein = new THREE.MeshStandardMaterial({ color: 0xb4b2ab, roughness: 0.85 });
        for (let i = 0; i < 6; i++) for (const x of [E.x0 + 0.05, E.x1 - 0.05]) { const L = (STRASSE - E.z0) / 6, m = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.3, L - 0.012), stein); m.position.set(x, 0, E.z0 + L * (i + 0.5)); rand.push(m); }
        for (let i = 0; i < 3; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry((E.x1 - E.x0 - 0.2) / 3 - 0.012, 0.3, 0.1), stein); m.position.set(E.x0 + 0.1 + ((E.x1 - E.x0 - 0.2) / 3) * (i + 0.5), 0, E.z0 + 0.05); rand.unshift(m); }
        for (const m of rand) { m.castShadow = m.receiveShadow = true; m.visible = false; w.tmp.add(m); }
        const mitte = (E.x0 + E.x1) / 2, m = w.mann; w.boden.sprayWeg(); m.arme(0.12); w.merk.offen = true;
        yield* zugleich(folge([[8.3, 3.4], [4.2, 3.4], [mitte + 0.2, 2.5], [mitte, 0], [mitte, -3.42]], 2.6, (x, z, k) => { m.stelle(x, z, k, z > -2.7 && z < STRASSE ? -0.075 : z < 0 ? 0.03 : flach(z)); m.g.visible = true; }), dauer(2.4, (u) => { w.boden.fuellen(E.x0, E.z0, E.x1, STRASSE, () => -0.075, STOFF.sand, true); rand.forEach((m, i) => { const k = clamp(u * (rand.length + 4) - i, 0, 4) / 4; m.visible = k > 0; m.position.y = -0.115 + (1 - k) ** 2 * 0.7; }); }));
        const z0 = E.z0 + 0.1; let decke = pflastern(w, w.wahl.stein), stand = 0; w.merk.offen = false;
        const setze = (u: number) => { stand = u; decke.setze(u); };
        // Anderer Stein gewählt: beim Pflastern gleich mit dem neuen weiter, auf der fertigen Fläche Reihe für Reihe getauscht
        w.merk.steinWechsel = function* (): Lauf { const alt = decke, neu = pflastern(w, w.wahl.stein); decke = neu; if (stand < 1) { alt.weg(); neu.setze(stand); return; } neu.setze(0, 0); yield* dauer(1.3, (u) => { neu.setze(u, 0.12); alt.bis(u); }); neu.setze(1); alt.weg(); };
        // Er steht immer auf dem, was schon liegt, und arbeitet sich zur Straße vor
        // Kniet, legt, steht auf, geht zwei Schritte vor und kniet wieder
        const halt = [[-3.42, 0, 1.45], [-1.55, 2.3, 3.7], [0.25, 4.6, 9]], T = 6; let zeit = 0;
        yield* dauer(T, (u, dt) => { zeit += dt; setze(u); let k = 0; while (k < 2 && zeit >= halt[k][2]) k++;
          const h = halt[k], g = k ? clamp((zeit - halt[k - 1][2] - 0.12) / (h[1] - halt[k - 1][2] - 0.12), 0, 1) : 1, zz = k ? lerp(halt[k - 1][0], h[0], g) : h[0], kniet = zeit >= h[1] - 0.05 && u < 0.95;
          m.stelle(mitte, zz, RAUF, -0.012 + 0.08 * clamp((-2.1 - zz) / 0.25, 0, 1)); m.knien(kniet); m.arme(kniet ? 0.72 + 0.28 * Math.sin(zeit * 8) : 0.12); });
        setze(1); m.knien(false);
        const v2 = w.platte, st = (x: number, z: number, k: number) => { v2.stelle(x, z, k, flach(z), w.uhr); v2.g.visible = true; }; m.arme(0.12);
        yield* folge([[mitte, m.z], [mitte + 0.4, 3.2], [8.3, 3.45]], 1.7, (x, z, k) => m.stelle(x, z, k, flach(z))); m.g.visible = false;
        yield* folge([[8.9, 3.4], [5.0, 3.4], [E.x1 - 0.7, 2.6], [E.x1 - 0.8, 0], [E.x1 - 0.95, -1.55], [mitte, -1.95], [E.x0 + 0.95, -1.5], [E.x0 + 0.8, 0], [E.x0 + 0.8, 2.2], [mitte, 3.4], [5.0, 3.5], [9.6, 3.5]], 5, st, { e: (u) => u }); v2.g.visible = false;
      },
    },
    {
      kam: { ...TOTAL, x: 0.4 },
      *lauf(w) {
        const E = EINFAHRT, a = w.auto, x = (E.x0 + E.x1) / 2, r = 2.0; a.stelle(10.6, 3.8, PI); a.g.visible = true; w.boden.sprayWeg();
        const L1 = 6.0, L2 = r * RAUF, L3 = 2.75, L = L1 + L2 + L3;
        yield* zugleich(dauer(1.6, (u) => { w.boden.rasen(() => u, (px, pz) => px > E.x0 && px < E.x1 && pz > E.z0); }), dauer(3.8, (u) => {
          const s = L * (1 - (1 - u) ** 1.8); let px: number, pz: number, k: number;
          if (s < L1) { px = x + r + L1 - s; pz = 3.8; k = PI; } else if (s < L1 + L2) { const an = (s - L1) / r; px = x + r - r * Math.sin(an); pz = 3.8 - r + r * Math.cos(an); k = PI + an; } else { px = x; pz = 3.8 - r - (s - L1 - L2); k = PI + RAUF; }
          a.stelle(px, pz, k, lerp(0.0, -0.07, smoothstep(pz, 2.4, 3)));
        }), nach(3.2, dauer(0.8, (u) => w.haus.licht(u))));
      },
    },
  ],
};

// ── 3. Trockener Keller ──
const KT = { t: 2.35, z: -0.12, x1: 0.42 };
const keller: Arbeit = {
  haus: true,
  aufbau(w) {
    const hf = new Haufen(w.boden, { x: 3.05, z: 0.35 }, { x: 3.05, z: 1.15 }); w.merk = { hf, wand: 1 };
    w.haus.feucht(1); w.immer.push((dt) => w.haus.regnen(dt, w.merk.regen !== false, w.merk.wand as number, (z) => w.boden.h(-4.95, z)));
  },
  schritte: (o) => [
    {
      kam: { az: -0.86, el: 0.3, x: -4.2, y: -0.75, z: -0.6, b: 5.6, h: 5.4 },
      *lauf(w) { w.haus.licht(0.35); yield* zugleich(dauer(2.8, () => {}), function* (): Lauf { yield* platzMachen(w, w.bagger('mittel')); yield* kommt(w.bagger('mittel'), -0.5, 2.9, PI); }()); }, // der Bagger stellt sich schon zurecht
    },
    {
      kam: { az: -0.5, el: 0.52, x: -1.6, y: -0.2, z: 0.7, b: 8.8, h: 8.2 },
      *lauf(w) {
        const b = w.bagger('mittel'), hf = w.merk.hf as Haufen; w.boden.planRechteck(-5.2, HAUS.z1, KT.x1, KT.z, KT.t, { l: true, r: true, h: true, v: false });
        yield* kommt(b, -0.5, 2.9, PI);
        const n = 3, V = 4.4;
        for (let i = 0; i < n; i++) {
          const x = lerp(0.25, -4.6, i / (n - 1)), z = -0.1;
          yield* spiel(w, b, { x: clamp(x + 0.9, -2.35, -0.5), z: 2.9, k: PI }, { x, z, tief: -KT.t, r: 2.3, breit: 1.35 }, { x: hf.p.x, z: hf.p.z, y: () => hf.hoehe(), geben: (du) => hf.setze(hf.v + (V / n) * du) }, 1.5);
          w.boden.putzen(x, -0.35, 1.9, 0.85);
        }
        yield* zugleich(ruhe(b, 0.7, b.h.th), dauer(0.8, (_, dt) => w.boden.allesPutzen(1 - Math.exp(-dt * 7)))); w.merk.regen = false; yield* rolle(b, [[2.2, SPUR]], PI);
      },
    },
    {
      kam: { az: -0.62, el: 0.42, x: -3.2, y: -1.0, z: -0.5, b: 6.0, h: 5.4 },
      *lauf(w) {
        const m = w.mann, h = w.haus, yk = -KT.t + 0.02, zw = HAUS.z1 + 0.72; // kommt am Fuß der Grube von links, an der Schnittkante des Modells
        w.merk.offen = true; yield* dauer(2.4, (u) => { h.dichten(u); m.stelle(lerp(-6.2, -0.1, u), zw, RUNTER + 0.8, yk, 0.8); m.g.visible = true; m.arme(1.1 + 0.35 * Math.sin(w.uhr * 9)); h.feucht(1 - 0.35 * u); }); const d = w.wahl.daemmung; w.merk.offen = false; if (!d) { w.merk.schau = true; yield* dauer(0.2, () => {}); }
        if (d) yield* dauer(2.2, (u) => { h.daemmen(u); m.stelle(lerp(-0.1, -4.6, u), zw, RUNTER - 0.8, yk, 0.8); m.arme(0.85); }); else yield* folge([[-0.1, zw], [-4.6, zw]], 1.4, (x, z, k) => { m.stelle(x, z, k, yk); m.arme(0.12); }); if (d) { w.merk.schau = true; yield* dauer(0.2, () => {}); }
        yield* dauer(2.0, (u) => { h.noppe(u, !d); m.stelle(lerp(-4.6, -0.1, u), zw, RUNTER + 0.8, yk, 0.8); m.arme(0.85); }); m.arme(0.12); yield* folge([[-0.1, zw], [-2, zw], [-6.2, zw]], 1.5, (x, z, k) => m.stelle(x, z, k, yk)); m.g.visible = false;
      },
    },
    {
      kam: { az: -0.95, el: 0.36, x: -4.3, y: -1.3, z: -0.4, b: 4.4, h: 4.2 },
      *lauf(w) {
        const f = (bis: number, T: number) => dauer(T, (u) => w.boden.fuellen(-5, HAUS.z1, 1, 1.2, (x, z) => (z < KT.z + 0.35 ? Math.min(bis, -KT.t + (u * 7 - (x + 5)) * 0.6) : -9), STOFF.schotter, true));
        yield* f(-KT.t + 0.1, 0.9); const pts: THREE.Vector3[] = []; for (let x = -5.04; x <= 0.2; x += 0.35) pts.push(new THREE.Vector3(x, -KT.t + 0.19, HAUS.z1 + 0.42));
        const z = rohr(w, pts, 0.075, 0xe8b400); yield* dauer(1.5, (u) => z(weich(u))); yield* dauer(0.4, () => {}); yield* f(-KT.t + 0.62, 1.5); w.merk.wand = 0; w.merk.regen = true; yield* dauer(1.4, () => {});
      },
    },
    {
      kam: { az: -0.72, el: 0.36, x: -2.9, y: -0.4, z: -0.2, b: 8.2, h: 7.4 },
      *lauf(w) {
        const b = w.bagger('mittel'), hf = w.merk.hf as Haufen, h = w.haus, n = 3, v0 = hf.v; let stand = 0; w.merk.regen = false;
        const fuelle = () => w.boden.fuellen(-5, HAUS.z1, 2.2, 2.2, (x) => Math.min(0.05, -1.75 + stand * 2.6 - (stand < 1 ? (x + 5) * 0.12 : 0)), STOFF.lehm);
        for (let k = 0; k < n; k++) { const x = lerp(-0.4, -4.2, k / (n - 1)); yield* spiel(w, b, { x: clamp(x + 0.9, -2.35, -0.5), z: 2.9, k: PI }, { x: hf.p.x, z: 0.7, tief: Math.max(0.08, hf.hoehe() - 0.45), r: 0.5, nehmen: (du) => hf.setze(hf.v - (v0 / n) * du) }, { x, z: 0.1, y: () => 0, geben: (du) => { stand += du / n; fuelle(); } }, 1.45); }
        hf.setze(0); stand = 1.2; fuelle(); const p = w.platte, pl = (x: number, z: number, k: number) => { p.stelle(x, z, k, 0, w.uhr); p.g.visible = true; w.boden.druecken(x, z, 0.6, 0); };
        yield* zugleich(geht(b, 1.3), nach(0.5, folge([[-7.2, -0.3], [-4, -0.3], [-2, -0.3], [0, -0.3]], 2.0, pl)), nach(2.5, folge([[0, -0.3], [-1, -0.25], [-2.6, 0.5], [-4.2, 0.65], [-7.8, 0.65]], 2.4, pl, { rueck: true })));
        p.g.visible = false; w.merk.wand = 0; w.merk.regen = true;
        yield* dauer(2.0, (u) => { w.boden.rasen((x) => smoothstep(u * 1.6 - (x + 5) * 0.08, 0, 1)); h.feucht(0.65 * (1 - u)); h.licht(0.35 + 0.65 * u); }); w.boden.rasen(() => 1); h.feucht(0);
      },
    },
  ],
};

// ── 4. Baugrube und Bodenplatte ──
const grube = (k: boolean) => (k ? { t: 2.4, x1: 0.7, z1: -1.15, box: { l: true, r: false, h: true, v: false } } : { t: 0.8, x1: 2.2, z1: 0.18, box: { l: true, r: true, h: true, v: true } });
/** Schnurgerüst: zeigt die Hausecke */
function schnur(w: Welt) {
  for (const o of w.tmp.children.filter((o) => o.name === 'schnur')) { w.tmp.remove(o); (o as THREE.Mesh).geometry.dispose(); }
  const G = grube(w.wahl.keller), e = { x: w.wahl.keller ? 2.45 : 2.55, z: w.wahl.keller ? 0.55 : 0.62 }, g: THREE.BufferGeometry[] = [];
  for (const [dx, dz] of [[0, 0], [-0.4, 0], [0, -0.4]]) g.push(new THREE.BoxGeometry(0.05, 0.62, 0.05).translate(e.x + dx, 0.31, e.z + dz)); g.push(new THREE.BoxGeometry(0.46, 0.09, 0.025).translate(e.x - 0.2, 0.5, e.z + 0.03), new THREE.BoxGeometry(0.025, 0.09, 0.46).translate(e.x + 0.03, 0.5, e.z - 0.2));
  for (const q of g) dose(w, q, 0xb98d57).name = 'schnur';
  const s = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-5, 0.54, G.z1 - 0.25), new THREE.Vector3(e.x + 0.03, 0.54, G.z1 - 0.25), new THREE.Vector3(G.x1 - 0.25, 0.54, -4), new THREE.Vector3(G.x1 - 0.25, 0.54, e.z + 0.03)]), new THREE.LineBasicMaterial({ color: 0xff4b12 })); s.name = 'schnur'; w.tmp.add(s);
}
const baugrube: Arbeit = {
  haus: false,
  aufbau(w) {
    w.merk = { hf: new Haufen(w.boden, { x: 3.88, z: -1.8 }, { x: 3.88, z: 0.3 }, STOFF.mutter) }; schnur(w);
  },
  anpassen(w) { schnur(w); }, // Mutterboden kommt mit und ohne Keller gleich herunter, nur die Schnur rückt um
  schritte: (o) => {
    const k = o.keller, T = grube(k).t, l: Schritt[] = [
      {
        kam: { az: 0.4, el: 0.6, x: -0.2, y: 0, z: 0.3, b: 11.4, h: 9.6 },
        *lauf(w) {
          const b = w.bagger('mittel'), hf = w.merk.hf as Haufen, G = grube(w.wahl.keller), rx = w.wahl.keller ? 1.0 : 0, zm = Math.min(-1.1, G.z1 + rx * 1.2 - 1.2); w.merk.plan = () => { const G = grube(w.wahl.keller); w.boden.planRechteck(-5.2, -4.2, G.x1, G.z1, G.t, G.box); };
          w.boden.planRechteck(-5.2, -4.2, G.x1 + rx * 1.35, G.z1 + rx * 1.35, 0.3, { l: true, r: true, h: true, v: true });
          const t = w.kipper; t.laden(0); t.kippen(0); yield* zugleich(lkwKommt(t, LX, 2.0), t.g.visible ? function* (): Lauf { yield* platzMachen(w, b); if (b.wurzel.visible) yield* rolle(b, [[3.5, 1.9], [0.9, 1.9]], undefined, { flott: 1.4 }); yield* kommt(b, 0.3, 1.34, PI); }() : nach(1.6, kommt(b, 0.3, 1.34, PI)));
          const xs = [1.3, -1.4, -4.1], n = xs.length; for (const x of xs) { yield* spiel(w, b, { x: clamp(x + 1.0, -1.1, 0.3), z: 1.34, k: PI }, { x, z: zm, tief: -0.3, r: 3.0, breit: 2.4 }, { x: hf.p.x, z: -0.7, y: () => hf.hoehe(), geben: (du) => hf.setze(hf.v + (2.3 / n) * du, STOFF.mutter) }, 1.5); w.boden.putzen(x, zm, 2.9, 0.8); }
          yield* dauer(0.5, (_, dt) => w.boden.allesPutzen(1 - Math.exp(-dt * 9)));
        },
      },
      {
        kam: { az: k ? -0.3 : 0.2, el: 0.6, x: -0.7, y: -0.2, z: 0.6, b: 11.6, h: 9.6 },
        *lauf(w) {
          const b = w.bagger('gross'), t = w.kipper, G = grube(w.wahl.keller); (w.merk.plan as () => void)(); t.laden(0); t.kippen(0);
          const lagen = w.wahl.keller ? 2 : 1, xs = w.wahl.keller ? [-0.9, -3.7] : [0.7, -1.8, -4.1], z = w.wahl.keller ? -2.2 : -1.4, n = lagen * xs.length; let f = 0;
          yield* zugleich(geht(w.bagger('mittel'), 1.9), nach(2.7, kommt(b, 0.25, 1.34, PI)));
          for (let j = 0; j < lagen; j++) for (const x of xs) {
            const tief = -0.3 - ((G.t - 0.3) * (j + 1)) / lagen;
            yield* spiel(w, b, { x: clamp(x + 1.2, -1.2, 0.25), z: 1.34, k: PI }, { x, z, tief, r: 3.2, breit: 2.5 }, { x: LX + 1.1, z: 3.85, y: () => 1.6, geben: (du) => { f += du / n; t.laden(Math.min(1, f)); } }, 1.6); if (j === lagen - 1) w.boden.putzen(x, z, 3.0, 0.8);
          }
          yield* zugleich(lkwGeht(t, 1.5), nach(1.0, geht(b)), dauer(0.9, (_, dt) => w.boden.allesPutzen(1 - Math.exp(-dt * 7))));
        },
      },
      {
        kam: { az: -0.34, el: 0.56, x: -2.0, y: -0.7, z: -0.7, b: 9, h: 8 },
        *lauf(w) {
          const G = grube(w.wahl.keller), p = w.platte, y1 = -G.t + 0.3;
          yield* dauer(1.9, (u) => w.boden.fuellen(-5, -4, G.x1 + 0.1, G.z1 + 0.1, (x) => Math.min(y1, -G.t + (u * 9.2 - (x + 5)) * 0.5), STOFF.schotter, true));
          const za = G.z1 - 0.95, zc = -3.0, xr = G.x1 - 1.0; yield* folge([[-7.2, za], [-4, za], [-2, za], [xr - 1, za], [xr - 0.4, za - 0.15], [xr, (za + zc) / 2], [xr - 0.4, zc + 0.15], [xr - 1, zc], [-2, zc], [-4, zc], [-7.2, zc]], 4.2, (x, z, k) => { p.stelle(x, z, k, y1, w.uhr); p.g.visible = true; w.boden.druecken(x, z, 0.9, y1 - 0.02); }, { e: (u) => u }); p.g.visible = false;
        },
      },
    ];
    if (o.platte) l.push({
      kam: { az: k ? -0.36 : 0.34, el: 0.58, x: -1.3, y: 0.5, z: 0.6, b: 12, h: 10.6 },
      *lauf(w) {
        const G = grube(w.wahl.keller), y0 = -G.t + 0.3, h = 0.25, x1 = G.x1 - 0.55, z1 = G.z1 - 0.55, bretter: THREE.Mesh[] = [];
        bretter.push(dose(w, new THREE.BoxGeometry(x1 + 5, h + 0.06, 0.035), 0xc79b62), dose(w, new THREE.BoxGeometry(0.035, h + 0.06, z1 + 4), 0xc79b62)); bretter[0].position.set((x1 - 5) / 2, y0 + h / 2, z1 + 0.02); bretter[1].position.set(x1 + 0.02, y0 + h / 2, (z1 - 4) / 2);
        const gitter: THREE.BufferGeometry[] = []; for (let x = -4.9; x < x1; x += 0.3) gitter.push(new THREE.CylinderGeometry(0.011, 0.011, z1 + 3.95, 5).rotateX(PI / 2).translate(x, 0, (z1 - 4) / 2)); for (let z = -3.9; z < z1; z += 0.3) gitter.push(new THREE.CylinderGeometry(0.011, 0.011, x1 + 4.95, 5).rotateZ(PI / 2).translate((x1 - 5) / 2, 0.02, z));
        const st = new THREE.Group(); w.tmp.add(st); const sm = new THREE.MeshStandardMaterial({ color: 0x8a5c46, roughness: 0.6, metalness: 0.5 }); for (const g of gitter) { const m = new THREE.Mesh(g, sm); m.castShadow = true; st.add(m); }
        const t = w.mischer; t.schwenken(0); st.visible = false;
        yield* zugleich(lkwKommt(t, -2.2, 2.2, 3.9), dauer(1.0, (u) => bretter.forEach((b, i) => { b.position.y = y0 + h / 2 + (1 - weich(u)) * (0.6 + i * 0.3); })), nach(0.8, dauer(1.0, (u) => { st.visible = true; st.position.y = y0 + 0.11 + (1 - weich(u)) * 1.1; })));
        // Pumpenmast des Fahrmischers: drei Glieder, am Ende der Schlauch
        const qx = -1.7, qz = (z1 - 4) / 2 + 0.7, A = new THREE.Vector3(-2.95, 1.5, 3.9), V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
        const auf = [A, V3(-2.9, 4.1, 3.3), V3(-2.2, 4.5, lerp(3.3, qz, 0.6)), V3(qx, y0 + h + 1.5, qz), V3(qx, y0 + h + 0.55, qz)], zu = [A, V3(-1.3, 2.25, 3.9), V3(-2.7, 2.45, 3.9), V3(-1.4, 2.65, 3.9), V3(-1.4, 2.5, 3.9)];
        const mastMat = new THREE.MeshStandardMaterial({ color: 0xd8562a, roughness: 0.5 }), gummi = new THREE.MeshStandardMaterial({ color: 0x222426, roughness: 0.8 }), glied = [0.085, 0.07, 0.058, 0.05].map((rr, i) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rr, rr, 1, 12), i < 3 ? mastMat : gummi); m.castShadow = true; m.name = 'mast'; w.tmp.add(m); return m; }), hoch = V3(0, 1, 0), d = V3(0, 0, 0);
        const mast = (u: number) => { const p = auf.map((q, i) => zu[i].clone().lerp(q, weich(u))); glied.forEach((m, i) => { d.subVectors(p[i + 1], p[i]); const len = Math.max(0.05, d.length()); m.position.addVectors(p[i], p[i + 1]).multiplyScalar(0.5); m.scale.y = len; m.quaternion.setFromUnitVectors(hoch, d.divideScalar(len)); m.visible = u > 0.001; }); };
        yield* dauer(1.4, mast);
        // Beton fließt als flacher Fladen auseinander
        const nx = 64, nz = 34, g = new THREE.PlaneGeometry(x1 + 5, z1 + 4, nx, nz).rotateX(-PI / 2).translate((x1 - 5) / 2, 0, (z1 - 4) / 2), p = g.attributes.position as THREE.BufferAttribute, bt = new THREE.MeshPhysicalMaterial({ color: 0x9b9a94, roughness: 0.42, clearcoat: 0.35, clearcoatRoughness: 0.4 }), be = new THREE.Mesh(g, bt); be.receiveShadow = be.castShadow = true; w.tmp.add(be);
        const kante = dose(w, new THREE.BoxGeometry(0.01, h, z1 + 4), 0x8f8e88); kante.position.set(-5.0, y0 + h / 2, (z1 - 4) / 2); kante.scale.y = 0.001;
        const guss = dose(w, new THREE.CylinderGeometry(0.045, 0.1, 1, 10), 0x9b9a94, 0.4), oben = y0 + h + 0.56; guss.position.set(qx, (oben + y0 + 0.05) / 2, qz); guss.scale.y = oben - y0 - 0.05; const setze = (u: number) => { let links = 0; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x - qx, (z - qz) * 1.25) + 0.16 * Math.sin(x * 3.1 + z * 4.3), y = clamp((u * 6.2 - d) * 0.5, -0.05, h); p.setY(i, y0 + y); if (x < -4.95) links = Math.max(links, y); } kante.scale.y = Math.max(0.001, links / h); kante.position.y = y0 + links / 2; p.needsUpdate = true; };
        yield* dauer(3.6, (u, dt) => { setze(u); t.drehen(dt); guss.visible = u < 0.94; g.computeVertexNormals(); });
        setze(1.2); g.computeVertexNormals(); guss.visible = false; yield* zugleich(dauer(1.2, (u) => mast(1 - u)), dauer(2.2, (u) => { bt.roughness = lerp(0.42, 0.8, u); bt.clearcoat = 0.35 * (1 - u); bt.color.lerp(new THREE.Color(0xb5b3ab), 0.03); })); yield* lkwGeht(t, 1.5);
      },
    });
    l.push({
      kam: { ...TOTAL, az: k ? -0.42 : 0.36, el: 0.46, x: -0.6, y: 1.1 },
      *lauf(w) {
        const G = grube(w.wahl.keller), y0 = -G.t + (w.wahl.platte ? 0.55 : 0.3), x1 = G.x1 - 0.55, z1 = G.z1 - 0.55, m = new THREE.MeshBasicMaterial({ color: 0x12659c, transparent: true, opacity: 0 });
        const eg = 0.3, tr = 3.0, fi = tr + (z1 + 4) * 0.8, P = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), L: THREE.Vector3[] = [], li = (...a: THREE.Vector3[]) => { for (let i = 1; i < a.length; i++) L.push(a[i - 1], a[i]); };
        li(P(-5, eg, z1), P(x1, eg, z1), P(x1, eg, -4)); li(P(-5, tr, z1), P(x1, tr, z1), P(x1, fi, -4)); li(P(-5, tr, z1), P(-5, fi, -4), P(x1, fi, -4)); li(P(x1, y0, z1), P(x1, tr, z1)); li(P(-5, y0, z1), P(-5, tr, z1)); li(P(x1, y0, -4), P(x1, fi, -4));
        for (const a of [-4.2, -1.9]) if (a + 1.2 < x1) li(P(a, 1.1, z1), P(a + 1.2, 1.1, z1), P(a + 1.2, 2.3, z1), P(a, 2.3, z1), P(a, 1.1, z1)); if (w.wahl.keller) li(P(-5, eg, z1), P(-5, eg, -4));
        const kg: THREE.BufferGeometry[] = [], o = new THREE.Vector3(0, 1, 0); for (let i = 0; i < L.length; i += 2) { const d = L[i + 1].clone().sub(L[i]), len = d.length(); if (len < 0.02) continue; kg.push(new THREE.CylinderGeometry(0.028, 0.028, len + 0.03, 6).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(o, d.divideScalar(len))).translate((L[i].x + L[i + 1].x) / 2, (L[i].y + L[i + 1].y) / 2, (L[i].z + L[i + 1].z) / 2)); } w.tmp.add(new THREE.Mesh(mergeGeometries(kg)!, m));
        const fl = new THREE.Mesh(new THREE.BufferGeometry().setFromPoints([P(-5, y0, z1), P(x1, y0, z1), P(x1, tr, z1), P(-5, tr, z1), P(x1, fi, -4), P(-5, fi, -4), P(x1, y0, -4)]), new THREE.MeshBasicMaterial({ color: 0x3d9bd6, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })); fl.geometry.setIndex([0, 1, 2, 0, 2, 3, 3, 2, 4, 3, 4, 5, 1, 6, 4, 1, 4, 2]); w.tmp.add(fl);
        yield* dauer(2.2, (u) => { w.mann.g.visible = true; m.opacity = weich(u) * 0.95; (fl.material as THREE.MeshBasicMaterial).opacity = weich(u) * 0.2; w.mann.stelle(lerp(6.2, 2.75, an(u)), 1.75, PI + 0.2); }); w.mann.steh();
      },
    });
    void T; return l;
  },
};

export const ARBEITEN = { ruhe: ruhe0, hausanschluss, einfahrt, keller, baugrube };
export type ArbeitId = keyof typeof ARBEITEN;
/** Sekunden je Schritt (Modellzeit), für die Balken; tools/dauer.mjs misst nach */
export const dauern = (a: ArbeitId, o: Wahl): number[] => a === 'hausanschluss' ? [6, 14, 2.2 + 2.75 * new Set(o.leitungen.map((l) => LEITUNG[l].tiefe)).size, 17.4, 3.2] : a === 'einfahrt' ? [23, 10.6, 8.4, 15.2, 4.1] : a === 'keller' ? [6, 15.5, o.daemmung ? 8.3 : 7.5, 5.8, 17] : a === 'baugrube' ? [15.3, o.keller ? 28.3 : 23.6, 6.1, ...(o.platte ? [10.9] : []), 2.2] : [16];
