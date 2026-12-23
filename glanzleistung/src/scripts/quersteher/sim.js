// Quersteher-Challenge: Fahrphysik (Draufsicht, Schritt fest 1/120 s). Läuft identisch in Browser und Node,
// damit das aufgezeichnete Geister-Auto zu dem passt, was der Browser rechnet.
import { project, W, WALL, PADS } from './track.js';

export const DT = 1 / 120;
export const P = {
  vmax: 300,        // Höchstgeschwindigkeit (Einheiten/s)
  accel: 230,       // Gas (automatisch), nimmt zu vmax hin ab
  brake: 560,       // Bremsen (beide Daumen)
  revMax: 120, revAcc: 260,
  steerRate: 8,     // wie schnell der Lenkeinschlag zurückgeht (1/s)
  steerAuf: 4,      // wie schnell er sich aufbaut: kurzes Tippen = kleine Korrektur
  steerMax: 0.52,   // rad
  wheelbase: 40,
  yawMax: 3.4,      // rad/s
  ay: 330,          // seitliche Haftgrenze (Einheiten/s²), darüber untersteuert/driftet das Auto
  over: 1.5,        // wie weit die Gierrate über die Haftgrenze hinaus drehen darf
  grip: 7.0,        // Querhaftung (1/s): hoch = klebt, niedrig = driftet
  driftGrip: 3.1,   // Querhaftung im Drift
  driftOver: 1.72,  // Gierrate im Drift (das Heck kommt, enger drehen)
  driftV: 165,      // ab diesem Tempo bricht das Heck beim vollen Einlenken aus
  keep: 0.86,       // Anteil des Tempos, der beim Rutschen erhalten bleibt
  driftMin: 0.17,   // Schwimmwinkel (rad), ab dem ein Drift zählt
  levels: [0.4, 0.8, 1.3],      // Driftzeit (s) für Schub 1, 2, 3
  boostT: [0.45, 0.8, 1.25],      // Schubdauer (s) je Stufe
  coast: 0.28,      // so lange darf man geradeaus nachfassen (s)
  boostAcc: 520, boostVmax: 390,
  drag: 0.05,       // Luftwiderstand ~ v
  grass: 1.5,       // Zusatzbremsung abseits der Fahrbahn (1/s)
  grassMax: 190,
  hilfe: 2.2,       // Lenkhilfe ohne Daumen: richtet die Nase zur Fahrbahn aus (1/s), am Rand stärker
  wandReib: 0.9,    // Tempoverlust beim Schleifen an der Mauer (1/s)
  wandDreh: 5,      // so schnell dreht die Mauer die Nase in Fahrtrichtung (1/s)
  coneHit: 0.9,    // Tempofaktor beim Hütchen-Treffer
  coneR: 7, carR: 13,
};

export function makeCar(tr, cones) {
  const p = tr.pts[0];
  return {
    x: p.x, y: p.y, th: p.th, vx: 0, vy: 0, steer: 0,
    idx: 0, lat: 0, prog: 0,          // prog: aufgerollte Strecke (Einheiten)
    cp: 0, t: 0, brakeT: 0, still: 0, stuck: 0,
    penalty: 0, finished: false, finishT: 0, hits: 0, off: false, wall: false, reverse: false,
    speed: 0, fwd: 0, slip: 0, ang: 0,
    drift: 0, dDir: 0, coast: 0, lastLevel: 0, charge: 0, level: 0, boost: 0, boosts: 0, bestDrift: 0, driftSum: 0, padI: -1, lastCp: { x: p.x, y: p.y, th: p.th, idx: 0, prog: 0 },
    cones,
  };
}

// input: { l, r } (Daumen links/rechts gedrückt)
export function step(car, tr, inp, dt = DT) {
  if (car.finished) return;
  const hx = Math.cos(car.th), hy = Math.sin(car.th);
  let vf = car.vx * hx + car.vy * hy;                 // Längsgeschwindigkeit
  let vl = -car.vx * hy + car.vy * hx;                // Quergeschwindigkeit
  const both = inp.l && inp.r;
  const s = both ? 0 : (inp.r ? 1 : inp.l ? -1 : 0);  // rechts = im Uhrzeigersinn

  // Bremsen / Rückwärts
  car.reverse = false;
  if (both) {
    car.brakeT += dt;
    if (vf > 4) vf = Math.max(0, vf - P.brake * dt);
    else if (car.brakeT > 0.25 + 0.0) { car.reverse = true; vf = Math.max(-P.revMax, vf - P.revAcc * dt); }
    else vf = Math.max(0, vf - P.brake * dt);
  } else {
    car.brakeT = 0;
    if (vf < 0) vf = Math.min(0, vf + P.brake * dt);                 // Rückwärts ausrollen, dann vorwärts
    else vf += P.accel * Math.max(0, 1 - vf / P.vmax) * dt;
    if (car.boost > 0) { car.boost -= dt; if (vf < P.boostVmax) vf = Math.min(P.boostVmax, vf + P.boostAcc * dt); }
    else if (vf > P.vmax) vf -= (vf - P.vmax) * 1.6 * dt;               // Schub klingt aus
  }
  vf -= vf * P.drag * dt;

  // Lenkung (weicher Einschlag), Gierrate ~ v·tan(δ)/L, begrenzt
  car.steer += (s - car.steer) * Math.min(1, (s && s * car.steer >= 0 ? P.steerAuf : P.steerRate) * dt);
  const dlt = car.steer * P.steerMax;
  let yaw = (vf * Math.tan(dlt)) / P.wheelbase;
  // Drift: voll eingelenkt und schnell genug, dann verliert das Heck Haftung
  const wants = !both && Math.abs(car.steer) > 0.72 && vf > P.driftV && !car.off;
  car.drift += ((wants ? 1 : 0) - car.drift) * Math.min(1, (wants ? 4 : 6) * dt);
  const cap = P.ay / Math.max(Math.abs(vf), 40);
  const lim = Math.min(P.yawMax, cap * (P.over + (P.driftOver - P.over) * car.drift));
  yaw = Math.max(-lim, Math.min(lim, yaw));
  // Lenkhilfe: Daumen weg = das Auto findet sanft zur Fahrbahnrichtung zurück (ein Handy hat kein Lenkrad zum Zentrieren)
  if (!s && !both && vf > 40) {
    const q = tr.pts[(car.idx + 6) % tr.N]; let e = Math.atan2(q.hy, q.hx) - Math.max(-0.5, Math.min(0.5, car.lat / (W / 2) * 0.32)) - car.th;
    while (e > Math.PI) e -= 2 * Math.PI; while (e < -Math.PI) e += 2 * Math.PI;
    if (Math.abs(e) < 1.3) yaw += Math.max(-1, Math.min(1, e * P.hilfe * (car.off ? 1.6 : 1)));
  }
  car.th += yaw * dt;

  // Die Bahn dreht nicht mit der Nase mit: in die neue Richtung zerlegen, dann baut die Haftung das Rutschen ab
  const cy = Math.cos(yaw * dt), sy = Math.sin(yaw * dt);
  const f0 = vf * cy + vl * sy, l0 = -vf * sy + vl * cy, v0 = Math.hypot(f0, l0);
  const l1 = l0 * Math.exp(-(P.grip + (P.driftGrip - P.grip) * car.drift) * dt);
  const f1 = f0 + Math.sign(f0 || 1) * P.keep * (v0 - Math.hypot(f0, l1));
  vf = f1; vl = l1; car.slip = vl; car.ang = vf > 40 ? Math.atan2(vl, vf) : 0;

  // Drift zählen, am Ende gibt es Schub (je länger quer, desto mehr). Kurzes Nachfassen (coast) unterbricht nicht,
  // ein Richtungswechsel schon.
  const quer = !car.off && vf > 110 && Math.abs(car.ang) > P.driftMin, dir = Math.sign(car.ang);
  if (quer && (car.charge === 0 || dir === car.dDir)) {
    car.dDir = dir; car.coast = 0; car.charge += dt; car.driftSum += dt; if (car.charge > car.bestDrift) car.bestDrift = car.charge;
    car.level = car.charge >= P.levels[2] ? 3 : car.charge >= P.levels[1] ? 2 : car.charge >= P.levels[0] ? 1 : 0;
  } else if (car.charge > 0) {
    car.coast += dt;
    if (car.coast > P.coast || quer || car.off || both) {
      if (car.level && !car.off && !both) { car.boost = Math.max(car.boost, P.boostT[car.level - 1]); car.boosts++; car.lastLevel = car.level; }
      car.charge = 0; car.level = 0; car.coast = 0;
    }
  }

  // zurück in Weltkoordinaten
  const c = Math.cos(car.th), sn = Math.sin(car.th);
  car.vx = vf * c - vl * sn; car.vy = vf * sn + vl * c;

  // Position
  car.x += car.vx * dt; car.y += car.vy * dt;

  // Strecke: Fortschritt, Querabstand
  const pr = project(tr, car.x, car.y, car.idx);
  let di = pr.i - car.idx; if (di > tr.N / 2) di -= tr.N; if (di < -tr.N / 2) di += tr.N;
  car.prog += di * tr.ds; car.idx = pr.i; car.lat = pr.lat;
  const a = Math.abs(pr.lat);
  car.off = a > W / 2;
  car.wall = false;
  if (car.off) {                                    // Gras: bremst und begrenzt
    const sp = Math.hypot(car.vx, car.vy);
    const k = Math.exp(-P.grass * dt);
    car.vx *= k; car.vy *= k;
    if (sp > P.grassMax) { const f = P.grassMax / sp; car.vx *= f; car.vy *= f; }
  }
  if (a > W / 2 + WALL) {                           // unsichtbare Wand: zurückschieben, Tempo dämpfen
    const p = tr.pts[pr.i];
    const sgn = Math.sign(pr.lat);
    const lim = W / 2 + WALL;
    const along = (car.x - p.x) * p.hx + (car.y - p.y) * p.hy;
    car.x = p.x + p.nx * sgn * lim + p.hx * along;
    car.y = p.y + p.ny * sgn * lim + p.hy * along;
    // Geschwindigkeit in Wandnormale entfernen, Rest dämpfen
    const vn = car.vx * p.nx + car.vy * p.ny;
    if (vn * sgn > 0) { car.vx -= vn * p.nx; car.vy -= vn * p.ny; }
    // Mauer: am Rand entlangschleifen statt kleben bleiben, die Nase dreht in Fahrtrichtung
    const f = Math.exp(-P.wandReib * dt); car.vx *= f; car.vy *= f; car.wall = true;
    if (!car.reverse) {
      let e = Math.atan2(p.hy, p.hx) - sgn * 0.12 - car.th; while (e > Math.PI) e -= 2 * Math.PI; while (e < -Math.PI) e += 2 * Math.PI;
      car.th += e * Math.min(1, P.wandDreh * dt);
      const vh = car.vx * p.hx + car.vy * p.hy; if (vh < 95) { car.vx += p.hx * 380 * dt; car.vy += p.hy * 380 * dt; }
    }
  }

  // Schub-Felder auf der Fahrbahn
  let on = -1;
  for (let i = 0; i < PADS.length; i++) {
    const q = PADS[i], ds = car.idx * tr.ds - q.s;
    if (ds >= 0 && ds < q.len && Math.abs(car.lat - q.lat) < q.w / 2 + 6) { on = i; break; }
  }
  if (on >= 0 && car.padI !== on) { car.boost = Math.max(car.boost, 0.75); car.boosts++; }
  car.padI = on;

  // Hütchen
  const cones = car.cones;
  const rr = P.coneR + P.carR;
  for (let i = 0; i < cones.length; i++) {
    const cn = cones[i];
    if (cn.hit) { cn.t += dt; cn.ox += cn.vx * dt; cn.oy += cn.vy * dt; cn.vx *= 0.97; cn.vy *= 0.97; cn.rot += cn.vx * 0.01; continue; }
    const dx = cn.x - car.x, dy = cn.y - car.y;
    if (dx * dx + dy * dy < rr * rr) {
      cn.hit = true; cn.t = 0; cn.vx = car.vx * 0.9 + dx * 2; cn.vy = car.vy * 0.9 + dy * 2;
      car.vx *= P.coneHit; car.vy *= P.coneHit; car.hits++; car.charge = 0; car.level = 0; car.lastHit = car.t;
    }
  }

  // Kontrollpunkte (16 Tore) und Ziel
  const N = 16, seg = tr.len / N;
  const nextProg = (car.cp + 1) * seg;
  if (car.prog >= nextProg && car.cp < N - 1) {
    car.cp++;
    const q = tr.pts[car.idx];
    car.lastCp = { x: q.x, y: q.y, th: q.th, idx: car.idx, prog: car.prog };
  }
  if (car.prog >= tr.len && car.cp >= N - 1) {
    car.finished = true; car.finishT = car.t + car.penalty;
  }

  car.speed = Math.hypot(car.vx, car.vy);
  car.fwd = vf; car.gier = yaw;
  // Festgefahren? Nach 1,8 s Stillstand (außer Rückwärtsfahrt) zurück zum letzten Tor, +3 s
  if (car.speed < 8 && !car.reverse) car.still += dt; else car.still = 0;
  if (car.still > 1.8) { respawn(car); }
  car.t += dt;
}

export function respawn(car) {
  const q = car.lastCp;
  car.x = q.x; car.y = q.y; car.th = q.th; car.vx = 0; car.vy = 0; car.steer = 0; car.still = 0;
  car.drift = 0; car.charge = 0; car.level = 0; car.boost = 0;
  car.idx = q.idx; car.prog = q.prog; car.penalty += 3; car.respawned = (car.respawned || 0) + 1; car.brakeT = 0;
}
